"""Which station records which earthquake, and what to ask each data center for.

Two lists are made, one line per earthquake-station pair:
  data/pairs_original.csv   the pairs read from Figure 1 of Hutko et al. (2006)
  data/pairs_all.csv        every permanent broadband station of North America (USArray's
                            Transportable Array included) 65-85 degrees from each earthquake
"""
import csv
import json
from pathlib import Path

import numpy as np
from obspy.taup import TauPyModel

import fdsn

HERE = Path(__file__).resolve().parents[1]
RAW = HERE.parent / "raw"
REGION = dict(minlatitude=10, maxlatitude=75, minlongitude=-180, maxlongitude=-50)
DISTANCE = (65.0, 85.0)        # degrees, as in the paper
RADIATION = 0.45              # smallest SH radiation of S and ScS. The paper prints 0.6; with Global CMT tensors
                              # its own pairs reach down to 0.46 (all but one earthquake)
CELL = 0.3                     # degrees: of stations closer together than this, one is kept
BEFORE_S, AFTER_SCS = 240, 160  # seconds of record around the two phases
FIELDS = "event net sta loc cha lat lon distance azimuth t_S t_ScS rad_S rad_ScS center".split()


def geocentric(lat):
    """Geocentric latitude (radians) of a map latitude (degrees): allows for the flattening of the
    Earth, which moves places near 45 degrees by 0.19 degrees."""
    return np.arctan(0.99330562 * np.tan(np.radians(np.asarray(lat, float))))


def distance_azimuth(lat1, lon1, lat2, lon2):
    """Distance and azimuth in degrees from point 1 to points 2, with geocentric latitudes."""
    a, c = geocentric(lat1), geocentric(lat2)
    b, d = np.radians(np.asarray(lon1, float)), np.radians(np.asarray(lon2, float))
    x = np.cos(a) * np.sin(c) - np.sin(a) * np.cos(c) * np.cos(d - b)
    y = np.cos(c) * np.sin(d - b)
    z = np.sin(a) * np.sin(c) + np.cos(a) * np.cos(c) * np.cos(d - b)
    return np.degrees(np.arctan2(np.hypot(x, y), z)), np.degrees(np.arctan2(y, x)) % 360


def sh_radiation(tensor, azimuth, takeoff):
    """SH amplitude leaving the source, 1 for the best direction of a double couple.

    tensor: Mrr Mtt Mpp Mrt Mrp Mtp (up, south, east), any unit. Angles in degrees.
    """
    rr, tt, pp, rt, rp, tp = tensor
    # north, east, down
    m = np.array([[tt, -tp, rt], [-tp, pp, -rp], [rt, -rp, rr]])
    moment = np.sqrt((m * m).sum() / 2)
    az, i = np.radians(azimuth), np.radians(takeoff)
    ray = np.array([np.sin(i) * np.cos(az), np.sin(i) * np.sin(az), np.cos(i)])
    sh = np.array([-np.sin(az), np.cos(az), np.zeros_like(az)])
    return np.einsum("i...,ij,j...->...", sh, m, ray) / moment


_model = TauPyModel("prem")
_curves = {}


def s_and_scs(depth):
    """Distance grid with PREM times (s) and takeoff angles (degrees) of S and ScS."""
    depth = round(depth, 1)
    if depth not in _curves:
        grid = np.arange(63, 89.01, 0.5)
        rows = []
        for d in grid:
            first = {}
            for a in _model.get_travel_times(depth, d, ["S", "ScS"]):
                first.setdefault(a.name, a)
            rows.append([first["S"].time, first["S"].takeoff_angle, first["ScS"].time, first["ScS"].takeoff_angle])
        _curves[depth] = grid, np.array(rows).T
    return _curves[depth]


def pair_rows(event, stations):
    """Rows of the pair list for the stations 65-85 degrees from one earthquake."""
    lat, lon = np.array([s["lat"] for s in stations]), np.array([s["lon"] for s in stations])
    dist, az = distance_azimuth(event["lat"], event["lon"], lat, lon)
    grid, curves = s_and_scs(event["depth"])
    rows = []
    for s, d, a in zip(stations, dist, az):
        t_s, up_s, t_c, up_c = (np.interp(d, grid, c) for c in curves)
        rad = (sh_radiation(event["tensor"], a, up_s), sh_radiation(event["tensor"], a, up_c)) if "tensor" in event else (np.nan, np.nan)
        rows.append(dict(event=event["id"], net=s["net"], sta=s["sta"], loc=s["loc"], cha=s["cha"], lat=s["lat"], lon=s["lon"],
                         distance=round(float(d), 3), azimuth=round(float(a), 2), t_S=round(float(t_s), 2), t_ScS=round(float(t_c), 2),
                         rad_S=round(float(rad[0]), 2), rad_ScS=round(float(rad[1]), 2), center=s["center"]))
    return rows


HOME = {"BK": "NCEDC", "NC": "NCEDC", "CI": "SCEDC"}


def horizontal_pairs(channels, when):
    """One horizontal pair per station running at the time: BH before HH, location -- or 00 first."""
    best = {}
    for c in channels:
        if not (c["start"] <= when <= c["end"]) or c["cha"][2] not in "NE12" or c["rate"] < 10:
            continue
        key = (c["net"], c["sta"], c["loc"], c["cha"][:2])
        best.setdefault(key, {})[c["cha"][2]] = c
    out = {}
    for (net, sta, loc, band), parts in best.items():
        pair = "NE" if "N" in parts and "E" in parts else "12" if "1" in parts and "2" in parts else None
        if pair is None:
            continue
        rank = (band != "BH", {"--": 0, "00": 1, "01": 2, "10": 3}.get(loc, 4), loc)
        if (net, sta) not in out or rank < out[net, sta][0]:
            c = parts[pair[0]]
            out[net, sta] = rank, dict(net=net, sta=sta, loc=loc, cha=band + pair, lat=c["lat"], lon=c["lon"],
                                       center=HOME.get(net, "EarthScope"))
    return [v[1] for v in out.values()]


def permanent(net):
    return not (net[0].isdigit() or net[0] in "XYZ")


def channel_table():
    """All BH and HH channels of the region, from EarthScope (which also lists BK and CI)."""
    path = RAW / "stations/channels.json"
    if not path.is_file():
        rows = []
        for a, b in ((1991, 2003), (2004, 2009), (2010, 2015), (2016, 2026)):
            rows += fdsn.channel_list("EarthScope", dict(REGION, channel="BH?,HH?", startbefore=f"{b}-12-31T23:59:59",
                                                         endafter=f"{a}-01-01T00:00:00"))
        unique = {(r["net"], r["sta"], r["loc"], r["cha"], r["start"]): r for r in rows}
        path.write_text(json.dumps(list(unique.values())))
    return json.loads(path.read_text())


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)


def main():
    events = json.loads((HERE / "data/events.json").read_text())
    channels = channel_table()
    lines = [x.split() for x in (HERE / "data/original_events.txt").read_text().splitlines()]
    paper = {k: x[2:] for k, x in enumerate(lines, 1)}
    known = {s for x in paper.values() for s in x}
    keep, original = [], []
    for e in events:
        when = e["time"][:19]
        running = horizontal_pairs([c for c in channels if permanent(c["net"])], when)
        if e["original"]:
            by_name = {f"{s['net']}.{s['sta']}": s for s in running}
            # Pinon Flat was run under several network codes. The figure shows only its place.
            # For two earthquakes no center has CI.PFO records any more, but EarthScope has II.PFO.
            other = by_name.get("II.PFO") or by_name.get("AZ.PFO")
            if other and ("CI.PFO" not in by_name or e["time"][:10] in ("1994-04-29", "1997-07-20")):
                by_name["CI.PFO"] = other
            found = [by_name[n] for n in paper[e["original"]] if n in by_name]
            lost = [n for n in paper[e["original"]] if n not in by_name]
            if lost:
                print("no channel listed for", e["time"][:10], lost)
            original += pair_rows(e, found)
        if "tensor" not in e:
            continue
        rows = [r for r in pair_rows(e, running) if DISTANCE[0] <= r["distance"] <= DISTANCE[1]
                and min(abs(r["rad_S"]), abs(r["rad_ScS"])) >= RADIATION and r["rad_S"] * r["rad_ScS"] > 0]
        # Of close neighbors keep one: a station of the paper, then the denser permanent networks, then the rest.
        order = {"TA": 0, "US": 1, "IU": 1, "II": 1, "BK": 2, "CI": 2, "N4": 2}
        rows.sort(key=lambda r: (f"{r['net']}.{r['sta']}" not in known, r["cha"][:2] != "BH", order.get(r["net"], 3), r["sta"]))
        taken = set()
        for r in rows:
            cell = (int(r["lat"] // CELL), int(r["lon"] // (CELL / np.cos(np.radians(r["lat"])))))
            if cell not in taken or (e["original"] and f"{r['net']}.{r['sta']}" in known):
                taken.add(cell)
                keep.append(r)
    write(HERE / "data/pairs_original.csv", original)
    write(HERE / "data/pairs_all.csv", keep)
    print(len(original), "pairs of the paper;", len(keep), "pairs in all from", len({r["event"] for r in keep}), "earthquakes")


if __name__ == "__main__":
    main()
