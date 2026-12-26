"""Instrument responses: poles and zeros of the sensor, scaled by the total sensitivity.

Downloaded as StationXML and kept in a short table, ../raw/stations/responses.json. EarthScope is asked
for its own stations and for the California networks, which it lists too. The other data centers are
asked for theirs. The digital filters behind the sensor are left out: they are flat below 1 Hz, far
above the 0.3 Hz used here.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import sys
import xml.etree.ElementTree as ET

import numpy as np

import fdsn
from stations import HERE, RAW

TABLE = RAW / "stations/responses.json"
NS = "{http://www.fdsn.org/xml/station/1}"
TO_DISPLACEMENT = {"M": 0, "M/S": 1, "M/S**2": 2, "M/S^2": 2}      # ground motion the sensor measures: times (i omega) to this power


def number(node, name, default=np.nan):
    child = node.find(NS + name) if node is not None else None
    return float(child.text) if child is not None else default


def read_xml(text):
    """One entry per channel epoch, or none when the sensor stage has no poles and zeros."""
    out = []
    for net in ET.fromstring(text).iter(NS + "Network"):
        for sta in net.iter(NS + "Station"):
            for cha in sta.iter(NS + "Channel"):
                total = cha.find(f"{NS}Response/{NS}InstrumentSensitivity")
                sensor = cha.find(f"{NS}Response/{NS}Stage/{NS}PolesZeros")
                if total is None or sensor is None:
                    continue
                # Units of the whole channel, or of the sensor when the channel entry has none. A channel
                # without units, or with others (pressure, strain), is left out: it counts as "no response".
                units = [u.text.strip().upper() for u in (total.find(f"{NS}InputUnits/{NS}Name"), sensor.find(f"{NS}InputUnits/{NS}Name"))
                         if u is not None and u.text]
                if not units or units[0] not in TO_DISPLACEMENT:
                    print("left out, units", units or "missing:", net.get("code"), sta.get("code"), cha.get("code"), cha.get("startDate")[:10])
                    continue
                scale = 2 * np.pi if "HERTZ" in sensor.find(NS + "PzTransferFunctionType").text.upper() else 1.0
                roots = {kind: [[scale * number(x, "Real"), scale * number(x, "Imaginary")] for x in sensor.iter(NS + kind)]
                         for kind in ("Zero", "Pole")}
                out.append(dict(id=".".join((net.get("code"), sta.get("code"), cha.get("locationCode").strip() or "--", cha.get("code"))),
                                start=cha.get("startDate")[:19], end=(cha.get("endDate") or "2599-12-31T23:59:59")[:19],
                                azimuth=number(cha, "Azimuth"), unit=units[0],
                                sensitivity=number(total, "Value"), at=number(total, "Frequency"),
                                zeros=roots["Zero"], poles=roots["Pole"]))
    return out


def table():
    return json.loads(TABLE.read_text()) if TABLE.is_file() else []


def by_channel():
    out = {}
    for r in table():
        out.setdefault(r["id"], []).append(r)
    return out


def displacement_response(r, freq):
    """Counts per meter of ground displacement at each frequency (Hz)."""
    def sensor(f):
        s = 2j * np.pi * np.asarray(f, float)
        h = np.ones_like(s)
        for a, b in r["zeros"]:
            h = h * (s - complex(a, b))
        for a, b in r["poles"]:
            h = h / (s - complex(a, b))
        return h
    h = sensor(freq) * r["sensitivity"] / np.abs(sensor(r["at"]))
    return h * (2j * np.pi * np.asarray(freq, float)) ** TO_DISPLACEMENT[r["unit"]]


def main():
    rows = table()
    have = {r["id"] for r in rows}
    wanted = {}                              # channel -> data center
    for name in sys.argv[1:] or ["data/pairs_original.csv", "data/pairs_all.csv", "data/pairs_avants.csv", "data/pairs_world.csv", "data/pairs_middle.csv"]:
        for r in csv.DictReader(open(HERE / name)):
            center = "EarthScope" if r["center"] in ("NCEDC", "SCEDC") else r["center"]
            for part in r["cha"][2:]:
                wanted.setdefault((r["net"], r["sta"], r["loc"], r["cha"][:2] + part), center)
    todo = sorted((center, w) for w, center in wanted.items() if ".".join(w) not in have)
    groups = []
    for center in sorted({c for c, _ in todo}):
        mine = [w for c, w in todo if c == center]
        size = 120 if center == "EarthScope" else 40
        groups += [(center, mine[k:k + size]) for k in range(0, len(mine), size)]
    groups.sort(key=lambda g: hash(g[1][0]))                 # the centers in turn, so that no one waits for another

    def get(job):
        center, group = job
        lines = "level=response\nformat=xml\n" + "".join(" ".join(w) + " 1989-01-01T00:00:00 2026-12-24T00:00:00\n" for w in group)
        try:
            text = fdsn.ask(center, "station", lines, silence=120)
        except fdsn.CenterStopped as error:
            print("not received:", error)
            return []
        except ConnectionError as error:
            if len(group) == 1:
                print("not received:", ".".join(group[0]), error)
                return []
            half = len(group) // 2                           # often one station spoils the whole answer
            return get((center, group[:half])) + get((center, group[half:]))
        return read_xml(text) if text else []

    with ThreadPoolExecutor(12) as pool:                     # fdsn.py keeps to 3 or 4 requests at one time per center
        for k, got in enumerate(pool.map(get, groups), 1):
            rows += got
            if k % 10 == 0 or k == len(groups):
                TABLE.write_text(json.dumps(rows))
                print(f"{k}/{len(groups)} response requests", flush=True)
    have = {r["id"] for r in rows}
    print(len(wanted), "channels wanted;", len([w for w in wanted if ".".join(w) not in have]), "without a response")


if __name__ == "__main__":
    main()
