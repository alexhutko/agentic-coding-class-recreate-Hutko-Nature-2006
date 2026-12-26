"""Earthquakes 100 to 218 km deep, for the parts of the core-mantle boundary that the deeper ones do not cover.

  python3 programs/middle_events.py       writes data/events_middle.json and data/pairs_middle.csv

Hutko et al. (2006) used earthquakes 218-610 km deep. Avants et al. (2006) went up to 100 km. Between these depths there are
many more earthquakes, in more places, but two things need care:

  sS   the wave reflected at the surface above the earthquake follows S by 43 s (depth 100 km) to 85 s (218 km). A pair is taken
       only when sS comes at least 20 s after ScS, so that it cannot be mistaken for ScS or for a reflection from D''.
       The checks for ringing after ScS then end 6 s ahead of sS (column t_sS, see quality in make_traces.py).
  number   82,000 pairs would fit. Only those are taken that reflect within 2.5 degrees of a place where the other lists leave
       fewer than 100 good seismograms or fewer than 5 earthquakes, and where 30 seismograms from 3 earthquakes can be reached.
       Half of the pairs of the other lists turned out good; 45% is expected here.

Magnitudes (6.0-7.2), distances (65-85 degrees), smallest radiation and spacing of the stations are those of the other lists.
"""
from concurrent.futures import ProcessPoolExecutor
import collections
import csv
import json

import numpy as np
from obspy.taup import TauPyModel

import catalog
import world_stations as W
from stations import FIELDS, HERE, HOME, REGION, channel_table

DEPTHS = (100.0, 217.99)           # km
AFTER_SCS = 20.0                   # s: least time from ScS to sS
ENOUGH, ENOUGH_EVENTS = 100, 5     # expected good seismograms and earthquakes that a place needs no more data beyond
SHARES = (0.5, 0.5, 0.45)          # expected share of good seismograms: North America, other continents, this list
SPACING = 1.5                      # degrees between places, as in figures_expanded.py


def surface_reflection(rows, depths):
    """PREM time of sS (s) for every pair, from a table with one line for every 2 km of depth."""
    model, tables, grid = TauPyModel("prem"), {}, np.arange(64, 86.1, 1.0)
    out = []
    for r in rows:
        z = round(depths[r["event"]] / 2) * 2
        if z not in tables:
            tables[z] = [min(a.time for a in model.get_travel_times(z, d, ["sS"])) for d in grid]
        out.append(round(float(np.interp(r["distance"], grid, tables[z])), 2))
    return out


def reflection_points(rows, events):
    """ScS reflection points of all pairs as unit vectors, and a number for the earthquake of each."""
    import figures_compare as F
    import figures_region as R
    by, out = collections.defaultdict(list), np.empty((len(rows), 2))
    for k, r in enumerate(rows):
        by[r["event"]].append(k)
    for name, k in by.items():
        e = events[name]
        where = (np.array([float(rows[i][c]) for i in k]) for c in ("lat", "lon", "distance"))
        out[k] = np.transpose(F.bounce_points(e["lat"], e["lon"], e["depth"], *where, R.share(e["depth"])))
    return W.unit(*out.T), np.unique([r["event"] for r in rows], return_inverse=True)[1]


def helpful(sets):
    """Which pairs of the last set reflect near a place that needs them. sets: [(unit vectors, earthquake numbers)], one for each of SHARES."""
    good, cosine = np.zeros(len(sets[-1][0]), bool), np.cos(np.radians(W.RADIUS))
    for lat in np.arange(-88.5, 89, SPACING):
        lon = np.arange(0, 360, SPACING / np.cos(np.radians(lat)))
        for place in W.unit(np.full(len(lon), lat), lon):
            near = [np.flatnonzero(x @ place > cosine) for x, _ in sets]
            if not len(near[-1]) or good[near[-1]].all():
                continue
            number = [len(k) * share for k, share in zip(near, SHARES)]
            quakes = [int((np.bincount(event[k]) * share >= W.LEAST_EACH).sum()) for k, (_, event), share in zip(near, sets, SHARES)]
            needs = sum(number[:-1]) < ENOUGH or sum(quakes[:-1]) < ENOUGH_EVENTS
            if needs and sum(number) >= W.LEAST and sum(quakes) >= W.LEAST_EVENTS:
                good[near[-1]] = True
    return good


def main():
    events = []
    for a, b in ((1991, 1999), (2000, 2008), (2009, 2017), (2018, 2026)):
        events += catalog.usgs_events(starttime=f"{a}-01-01", endtime=f"{b}-12-01T00:00:00" if b == 2026 else f"{b}-12-31T23:59:59", minmagnitude=6.0, maxmagnitude=7.2, mindepth=DEPTHS[0], maxdepth=DEPTHS[1])
    others = {e["id"]: e for e in json.loads((HERE / "data/events.json").read_text())}
    events = [dict(e, original=0) for e in catalog.add_tensors(events) if "tensor" in e and e["id"] not in others]
    channels, home = channel_table(), {}                   # North America first, then the other centers
    for c in channels:
        home.setdefault((c["net"], c["sta"]), [HOME.get(c["net"], "EarthScope")])
    for center in list(W.ORDER):
        rows = W.open_channels(center)
        channels += [r for r in rows if (r["net"], r["sta"]) not in home]
        for r in rows:
            if center not in home.setdefault((r["net"], r["sta"]), []):
                home[r["net"], r["sta"]].append(center)
    W.ORDER += ["NCEDC", "SCEDC"]
    jobs = [(e, [c for c in channels if c["start"] <= e["time"][:19] <= c["end"]], home) for e in events]
    with ProcessPoolExecutor(W.WORKERS) as pool:
        rows = [r for part in pool.map(W.one_event, jobs, chunksize=2) for r in part]
    everything = len(rows)
    for r, t in zip(rows, surface_reflection(rows, {e["id"]: e["depth"] for e in events})):
        r["t_sS"] = t
        if REGION["minlatitude"] <= r["lat"] <= REGION["maxlatitude"] and REGION["minlongitude"] <= r["lon"] <= REGION["maxlongitude"]:
            r["array"] = "North America"
    rows = [r for r in rows if r["t_sS"] - r["t_ScS"] >= AFTER_SCS]
    clear = len(rows)
    table = others | {e["id"]: e for e in events}
    lists = [list(csv.DictReader(open(HERE / f"data/{name}.csv"))) for name in ("pairs_all", "pairs_world")]
    good = helpful([reflection_points(part, table) for part in (*lists, rows)])
    rows = [r for r, g in zip(rows, good) if g]
    used = {r["event"] for r in rows}
    with open(HERE / "data/pairs_middle.csv", "w", newline="") as f:
        out = csv.DictWriter(f, FIELDS + ["second", "array", "t_sS"])
        out.writeheader()
        out.writerows(rows)
    (HERE / "data/events_middle.json").write_text(json.dumps([e for e in events if e["id"] in used], indent=0))
    print(f"{len(events)} earthquakes, {everything:,} pairs; {clear:,} with sS at least {AFTER_SCS:g} s after ScS; {len(rows):,} of them can help, from {len(used)} earthquakes")
    for key in ("array", "center"):
        print(", ".join(f"{n} {k:,}" for n, k in collections.Counter(r[key] for r in rows).most_common()))


if __name__ == "__main__":
    main()
