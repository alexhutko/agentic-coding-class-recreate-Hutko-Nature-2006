"""Stations outside North America: which of them record the same earthquakes 65-85 degrees away.

  python3 programs/world_stations.py          writes data/pairs_world.csv

stations.py lists the permanent stations of North America. This program adds the rest of the world: all broadband
stations, permanent and temporary, that any of the open data centers offers without an account. The earthquakes, the
distances and the smallest radiation of S and ScS are the same as for North America.

  1. Every center is asked once for its open broadband channels (kept in ../raw/stations/world_CENTER.json).
  2. For every earthquake the stations 65-85 degrees away are found. Of stations closer together than 0.3 degrees one is
     kept: a permanent one if there is one, because temporary networks are here only to fill gaps.
  3. A pair is kept only when it can help. Its ScS reflection point must lie within 2.5 degrees of a place that can
     reach the least numbers of the map of heights (30 seismograms, 3 earthquakes with 5 seismograms each).

Column "array" is the part of the world that holds the station. The stations of one array share a source wavelet. S leaves
the earthquake towards Europe in another direction than towards Australia, and its pulse differs.
Column "second" is another center that lists the station. It is asked when the first one has no record.
"""
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import csv
import json
import os

import numpy as np

import fdsn
from stations import CELL, DISTANCE, FIELDS, HERE, RADIATION, RAW, REGION, horizontal_pairs, pair_rows, permanent

# When several centers list a station, the first of this order is asked. The British and the Catalan center come first, because
# EarthScope lists many of their stations, but holds only part of the records.
ORDER = ["BGS", "ICGC", "EarthScope", "GEOFON", "EPOS-France", "ORFEUS", "INGV", "ETH", "BGR", "LMU", "NOA", "NIEP", "KOERI", "IGN", "Bergen", "AusPass", "GeoNet"]
SPANS = [("1991-01-01", "2002-12-31"), ("2003-01-01", "2008-12-31"), ("2009-01-01", "2014-12-31"), ("2015-01-01", "2026-12-01")]
RADIUS, LEAST, LEAST_EVENTS, LEAST_EACH = 2.5, 30, 3, 5        # as in figures_expanded.py
WORKERS = min(24, int(os.environ.get("PROJECT_CPUS", 24)))


def open_channels(center):
    """Broadband horizontal channels of a center that everybody may use."""
    path = RAW / f"stations/world_{center}.json"
    if not path.is_file():
        rows = {}
        for a, b in SPANS:
            wish = dict(channel="BHN,BHE,BH1,BH2,HHN,HHE,HH1,HH2", startbefore=b, endafter=a, nodata=404)
            if center != "GeoNet":                 # its service does not know this word; all its data are open
                wish["includerestricted"] = "false"
            for r in fdsn.channel_list(center, wish):
                rows[r["net"], r["sta"], r["loc"], r["cha"], r["start"]] = r
        path.write_text(json.dumps(list(rows.values())))
    return [r for r in json.loads(path.read_text()) if not (REGION["minlatitude"] <= r["lat"] <= REGION["maxlatitude"]
                                                             and REGION["minlongitude"] <= r["lon"] <= REGION["maxlongitude"])]


def array_of(lat, lon):
    """Part of the world that holds a station."""
    if lat < -60:
        return "Antarctica"
    if lon < -30:
        return "South America" if lat < 13 else "Arctic"
    if lat < -8 and lon > 110:
        return "Australia"
    if lat > 34 and lon < 45:
        return "Europe"
    if lon < 34 or lon < 60 and lat < 12:
        return "Africa"
    if lon < 60 and lat < 38:
        return "Middle East"
    return "West Asia" if lon < 95 else "East Asia"


def one_event(job):
    """The wanted pairs of one earthquake, thinned."""
    event, channels, home = job
    running = horizontal_pairs(channels, event["time"][:19])
    for s in running:
        s["center"] = home[s["net"], s["sta"]][0]
    rows = [r for r in pair_rows(event, running) if DISTANCE[0] <= r["distance"] <= DISTANCE[1]
            and min(abs(r["rad_S"]), abs(r["rad_ScS"])) >= RADIATION and r["rad_S"] * r["rad_ScS"] > 0]
    rows.sort(key=lambda r: (not permanent(r["net"]), r["cha"][:2] != "BH", ORDER.index(r["center"]), r["net"], r["sta"]))
    taken, keep = set(), []
    for r in rows:
        cell = (int(r["lat"] // CELL), int(r["lon"] // (CELL / np.cos(np.radians(r["lat"])))))
        if cell not in taken:
            taken.add(cell)
            r["second"], r["array"] = (home[r["net"], r["sta"]] + [""])[1], array_of(r["lat"], r["lon"])
            keep.append(r)
    return keep


def unit(lat, lon):
    lat, lon = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], 1)


def helpful(rows, others, events):
    """Whether each pair reflects near a place that can reach the least numbers. others: the pairs of North America."""
    import figures_compare as F
    import figures_region as R
    points = {}
    for part in (rows, others):
        by = {}
        for k, r in enumerate(part):
            by.setdefault(r["event"], []).append(k)
        out = np.empty((len(part), 2))
        for name, k in by.items():
            e = events[name]
            where = (np.array([float(part[i][c]) for i in k]) for c in ("lat", "lon", "distance"))
            out[k] = np.transpose(F.bounce_points(e["lat"], e["lon"], e["depth"], *where, R.share(e["depth"])))
        points[id(part)] = unit(*out.T)
    number = {name: k for k, name in enumerate(events)}
    mine, theirs = (np.array([number[r["event"]] for r in part]) for part in (rows, others))
    good = np.zeros(len(rows), bool)
    for lat in np.arange(-88.5, 89, 1.5):
        lon = np.arange(0, 360, 1.5 / np.cos(np.radians(lat)))
        for place in unit(np.full(len(lon), lat), lon):
            near = points[id(rows)] @ place > np.cos(np.radians(RADIUS))
            if not near.any() or good[near].all():
                continue
            each = np.bincount(mine[near], minlength=len(events)) + np.bincount(theirs[points[id(others)] @ place > np.cos(np.radians(RADIUS))], minlength=len(events))
            if each.sum() >= LEAST and (each >= LEAST_EACH).sum() >= LEAST_EVENTS:
                good |= near
    return good


def main():
    with ThreadPoolExecutor(len(ORDER)) as pool:           # one request at a time at each center
        lists = dict(zip(ORDER, pool.map(open_channels, ORDER)))
    channels, home = [], {}
    for center in ORDER:
        names = {(r["net"], r["sta"]) for r in lists[center]}
        channels += [r for r in lists[center] if (r["net"], r["sta"]) not in home]
        for name in names:
            home.setdefault(name, []).append(center)
        print(f"{center}: {len(names)} stations, {sum(len(home[n]) == 1 for n in names)} of them not listed before", flush=True)
    events = {e["id"]: e for e in json.loads((HERE / "data/events.json").read_text())}
    jobs = [(e, [c for c in channels if c["start"] <= e["time"][:19] <= c["end"]], home) for e in events.values() if "tensor" in e]
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = [r for part in pool.map(one_event, jobs, chunksize=2) for r in part]
    others = list(csv.DictReader(open(HERE / "data/pairs_all.csv")))
    good = helpful(rows, others, events)
    print(len(rows), "pairs 65-85 degrees apart with clear S and ScS;", good.sum(), "of them can help")
    rows = [r for r, g in zip(rows, good) if g]
    with open(HERE / "data/pairs_world.csv", "w", newline="") as f:
        out = csv.DictWriter(f, FIELDS + ["second", "array"])
        out.writeheader()
        out.writerows(rows)
    for key in ("array", "center"):
        names = sorted({r[key] for r in rows}, key=lambda n: -sum(r[key] == n for r in rows))
        print(", ".join(f"{n} {sum(r[key] == n for r in rows):,}" for n in names))
    print(len({r["event"] for r in rows}), "earthquakes,", len({(r["net"], r["sta"]) for r in rows}), "stations")


if __name__ == "__main__":
    main()
