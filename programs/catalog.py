"""Earthquakes and stations for all three data sets.

Earthquakes: USGS catalog, M6.0-7.2 and depth 218-610 km, the ranges printed in the caption of
Supplementary Figure 1 of Hutko et al. (2006), worldwide, 1991 to now. The 15 earthquakes of the
paper are added whatever magnitude the present catalog gives them.
Moment tensors: Global CMT catalog (Dziewonski et al., 1981; Ekstrom et al., 2012).
"""
import json
from pathlib import Path
import time

import numpy as np
import requests

HERE = Path(__file__).resolve().parents[1]
RAW = HERE.parent / "raw"
GCMT = "https://www.ldeo.columbia.edu/~gcmt/projects/CMT/catalog/"


# The catalog sends "?" for letters with a bar above them.
LETTERS = {"?yama": "\u014cyama", "Shing?": "Shing\u016b", "Farkh?r": "Farkh\u0101r", "Ashk?sham": "Ashk\u0101sham", "Honch?": "Honch\u014d", "W?ngjing": "W\u0101ngjing",
           "P?r?n": "P\u0101r\u016bn", "It?,": "It\u014d,"}


def readable(place):
    """Name of a place with its lost letters."""
    for damaged, right in LETTERS.items():
        place = place.replace(damaged, right)
    return place


def usgs_events(**limits):
    reply = requests.get("https://earthquake.usgs.gov/fdsnws/event/1/query", timeout=60,
                         params=dict(format="geojson", orderby="time-asc", **limits))
    reply.raise_for_status()
    events = []
    for f in reply.json()["features"]:
        lon, lat, depth = f["geometry"]["coordinates"]
        t = np.datetime64(int(f["properties"]["time"]), "ms")
        events.append(dict(id=f["id"], time=str(t)[:21], lat=lat, lon=lon, depth=depth,
                           mag=f["properties"]["mag"], place=readable(f["properties"]["place"])))
    return events


def gcmt_text():
    """The Global CMT files, kept on disk after the first download."""
    folder = RAW / "gcmt"
    folder.mkdir(parents=True, exist_ok=True)
    names = [("jan76_dec20.ndk", GCMT + "jan76_dec20.ndk")]
    months = "jan feb mar apr may jun jul aug sep oct nov dec".split()
    for year in range(2021, 2027):
        names += [(f"{m}{year % 100}.ndk", f"{GCMT}NEW_MONTHLY/{year}/{m}{year % 100}.ndk") for m in months]
    text = []
    for name, url in names:
        path = folder / name
        if not path.is_file():
            for wait in (2, 20, 60):          # this server often drops a connection
                try:
                    reply = requests.get(url, timeout=60)
                    break
                except requests.RequestException:
                    time.sleep(wait)
            else:
                print("not received:", name, "and later months")
                break
            if reply.status_code != 200:      # not published yet, and neither are the months after it
                break
            path.write_bytes(reply.content)
            time.sleep(1)
        text += path.read_text(errors="replace").splitlines()
    return text


def moment_tensors():
    """[time, lat, lon, depth, Mw, (Mrr, Mtt, Mpp, Mrt, Mrp, Mtp)] of every Global CMT solution."""
    lines, out = gcmt_text(), []
    for i in range(0, len(lines) - 4, 5):
        a, d, e = lines[i], lines[i + 3], lines[i + 4]
        try:
            clock = a[16:26].strip().replace(" ", "0")
            if clock[6:8] == "60":
                clock = clock[:6] + "59.9"
            t = np.datetime64(a[5:15].replace("/", "-") + "T" + clock)
            power = int(d[:2])
            tensor = [float(d[2 + 13 * k: 9 + 13 * k]) for k in range(6)]
            moment = float(e[49:56]) * 10.0 ** power
            out.append((t, float(a[27:33]), float(a[34:41]), float(a[42:47]),
                        2 / 3 * (np.log10(moment) - 16.1), tensor))
        except ValueError:
            continue
    return out


def add_tensors(events):
    """Attach the Global CMT solution within 60 s and 1.5 degrees of each earthquake."""
    cmt = moment_tensors()
    times = np.array([c[0] for c in cmt])
    for e in events:
        near = np.flatnonzero(np.abs((times - np.datetime64(e["time"])) / np.timedelta64(1, "s")) < 60)
        near = [i for i in near if abs(cmt[i][1] - e["lat"]) < 1.5 and abs((cmt[i][2] - e["lon"] + 180) % 360 - 180) < 1.5]
        if near:
            e["mw"], e["tensor"] = round(cmt[near[0]][4], 2), cmt[near[0]][5]
    return events


if __name__ == "__main__":
    events = usgs_events(starttime="1991-01-01", endtime="2026-12-01", minmagnitude=6.0, maxmagnitude=7.2,
                         mindepth=218, maxdepth=610)
    for e in events:
        e["original"] = 0
    # The 15 earthquakes of the paper: the catalog earthquake at each star of its Figure 1.
    for k, line in enumerate((HERE / "data/original_events.txt").read_text().splitlines(), 1):
        t = np.datetime64(line.split()[0])
        hit = [e for e in events if abs((np.datetime64(e["time"]) - t) / np.timedelta64(1, "s")) < 5]
        if not hit:
            hit = usgs_events(starttime=str(t - np.timedelta64(5, "s")), endtime=str(t + np.timedelta64(5, "s")),
                              mindepth=150)
            events += hit
        hit[0]["original"] = k
    events.sort(key=lambda e: e["time"])
    add_tensors(events)
    (HERE / "data/events.json").write_text(json.dumps(events, indent=0))
    print(len(events), "earthquakes;", sum("tensor" in e for e in events), "with a moment tensor;",
          sum(e["original"] > 0 for e in events), "from the paper")
