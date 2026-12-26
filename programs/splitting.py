"""One published shear-wave splitting value per station: fast direction and delay time.

Source: the Shear-wave Splitting Database of Geosciences Montpellier, distributed by EarthScope
(https://ds.iris.edu/ds/products/sws-dbs/). The papers used values of Silver (1996) and Polet &
Kanamori (2002), whose tables are not printed in full, so the exact numbers of 2006 are unknown.

Measurements at a station are averaged as vectors with twice the fast angle, so 1 degree and
179 degrees average to 0. A station without a measurement takes the nearest one within 50 km,
and the table says so. Farther than that, no correction is made.

Writes data/splitting.csv.
"""
from collections import defaultdict
import csv
import json

import numpy as np

from stations import HERE, RAW, distance_azimuth

NEAREST = 0.45          # degrees


def measurements():
    out = defaultdict(list)
    for f in json.loads((RAW / "splitting/splittingDB.geojson").read_text())["features"]:
        p, g = f["properties"], f["geometry"]
        if not g or p["phi"] is None or not p["dt"]:
            continue
        lon, lat = g["coordinates"]
        lon = (lon + 180) % 360 - 180
        out[p["Station"].strip(), round(lat, 1), round(lon, 1)].append((lat, lon, float(p["phi"]), float(p["dt"])))
    places = []
    for (name, _, _), rows in out.items():
        lat, lon, phi, dt = np.array(rows).T
        z = np.mean(dt * np.exp(2j * np.radians(phi)))
        places.append((name, lat.mean(), lon.mean(), np.degrees(np.angle(z)) / 2 % 180, abs(z), len(rows)))
    return places


def main():
    places = measurements()
    lat, lon = np.array([p[1] for p in places]), np.array([p[2] for p in places])
    stations = {}
    for name in ("data/pairs_original.csv", "data/pairs_avants.csv", "data/pairs_all.csv", "data/pairs_world.csv", "data/pairs_middle.csv"):
        if not (HERE / name).is_file():
            continue
        for r in csv.DictReader(open(HERE / name)):
            stations[f"{r['net']}.{r['sta']}"] = float(r["lat"]), float(r["lon"])
    count = [0, 0, 0]
    with open(HERE / "data/splitting.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow("station fast_degrees delay_s measurements measured_at distance_degrees".split())
        for name, (a, b) in sorted(stations.items()):
            d = distance_azimuth(a, b, lat, lon)[0]
            same = [k for k in np.flatnonzero(d < 0.15) if places[k][0] == name.split(".")[1]]
            k = same[0] if same else int(np.argmin(d))
            if d[k] > NEAREST:
                count[2] += 1
                continue
            count[0 if same else 1] += 1
            p = places[k]
            out.writerow([name, round(p[3]), round(p[4], 2), p[5], p[0], round(float(d[k]), 2)])
    print("splitting values:", count[0], "at the station,", count[1], "from a neighbor,", count[2], "stations without")


def load():
    path = HERE / "data/splitting.csv"
    return {r["station"]: (float(r["fast_degrees"]), float(r["delay_s"])) for r in csv.DictReader(open(path))}


if __name__ == "__main__":
    main()
