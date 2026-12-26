"""Figures of the expanded data set: every part of the core-mantle boundary that the good seismograms reach.

  python3 programs/figures_expanded.py                 all of them
  python3 programs/figures_expanded.py map heights     one of: map records reading heights stacks sections step slope central

The paper's stations stood close together, so its image could add every seismogram to every point. Here the
reflection points spread over thousands of kilometers. Two changes make the images local:

  flat-reflector stacks   seismograms whose ScS reflection point lies within RADIUS of a place are stacked along
                          the times of flat reflectors at all heights (double-array stacking, as in the paper's
                          Supplementary Figure 11), on a grid of places
  images                  a seismogram adds to a point only when the wave arrives less than APERTURE seconds after
                          a mirror reflection from the same depth (see prepare in migrate.py)

One check is added. A weak band follows S by 3 to 5 s at all distances (and ScS too): it is the end of the source pulse,
which the short wavelet of the papers leaves in the seismograms. A flat-reflector stack can take it for a high
reflector. The band is measured at stations where ScS comes long after S, and taken off (without_tail). A reflector
counts only when it is still there, at the same height and with at least half of its strength, in the readings at least
CLEAR seconds after S (clear_of_s). With only one or two earthquakes, an error in the source pulse looks like a
reflector too. A place on the map therefore needs at least LEAST_EVENTS earthquakes.
"""
from collections import Counter
from functools import lru_cache
from multiprocessing import get_context
import csv
import json
import os
import sys

import numpy as np

from style import HERE, INK, NEW, SOFT, STACK_COLORS, STACK_NORM, WIDTH, ccrs, distance_scale, map_axes, panel, plt, save
import figures_compare as F
import figures_region as R
import make_traces as MT
import migrate as M
import process as P
import responses
import splitting
import travel_times as TT
from matplotlib.colors import FuncNorm, LinearSegmentedColormap

FLAT = ccrs.PlateCarree()
VIEW = ccrs.LambertAzimuthalEqualArea(central_longitude=-135, central_latitude=22)
EXTENT = (-205, -62, -22, 71)
READING = "us7000ip8h"                             # the earthquake of the figure "reading": Tonga, 12 November 2022
RADIUS = 2.5                                       # degrees at the core (150 km)
SPACING = 1.5                                      # degrees between the places
LATITUDES = [-30, 80]                              # range of the places; figures_world.py takes the whole globe
LEAST = 30                                         # seismograms needed for a stack
LEAST_EVENTS = 3                                   # earthquakes needed for a place on the map, each with at least five of the seismograms
RESAMPLES = 200
WINDOW = (110, 450)                                # km above the core: where a reflector is looked for
STEADY = 0.95                                      # share of random resamplings that must find the same height (+-30 km)
STANDS_OUT = 0.7                                   # on both sides of a reflector the stack must fall below this share of its peak
APERTURE = 3.0                                     # s: half of a period of 6 s, one Fresnel zone
FAR = 32.0                                         # s: least time between S and ScS where the tail of S is measured
TAIL = (2.0, 2.5, 10.0, 13.0)                      # s after S: the tail is taken off from the second to the third time, with ramps
CLEAR = 6.0                                        # s after S: a reflector must also be seen in later readings alone
STAYS = 0.5                                        # share of its strength that a reflector must keep in these readings
SAME_SOURCE = 15.0                                 # degrees: earthquakes that may share a tail
KM = np.arange(-200, 601, 5.0)                     # heights of the stacks
# Mean amplitudes on the paper's color scale: its sums divided by the 190 seismograms of its best covered points
MEAN_TICKS = [-1.2, -0.8, 0, 6, 9]                 # % of the S peak
HEIGHT_COLORS = LinearSegmentedColormap.from_list("height", ["#352a87", "#1f6fd0", "#17a2b8", "#2fae6b", "#a8a71f", "#e0852a", "#c22f1f", "#7a1031"])
# Three regions: name, box (west, east, south, north), two crossing sections (latitude, longitude of the ends). C1 runs along the
# paper's A-A'; the Pacific lines are those with the longest stretch over places with enough seismograms.
REGIONS = {
    "Cocos\u2013Caribbean": ((-105, -65, -8, 32), {"C1": ((-4.0, -82.0), (27.0, -102.0)), "C2": ((0.0, -97.0), (17.0, -68.0))}),
    "Central Pacific": ((-178, -135, -8, 28), {"P1": ((-10.0, -150.0), (29.0, -157.0)), "P2": ((22.0, -169.0), (1.0, -134.0))}),
    "North Pacific\u2013Alaska": ((-200, -130, 35, 68), {"N1": ((40.0, -198.0), (61.0, -142.0)), "N2": ((33.0, -173.0), (71.0, -173.0))}),
}

MORE_REGIONS = {"Northern Japan": (-222, -208, 34, 50)}                 # counted, but without sections
CENTERS = {}                                       # figures_world.py: names of all other parts of the globe, by the nearest of these points


SETS = ["expanded"]                                # data sets in the figures; figures_world.py adds the other continents


@lru_cache(maxsize=None)
def data():
    """Good seismograms with their reflection points."""
    rows = [r for name in SETS for r in M.load_traces(name, F.EVENTS)]
    by = {}
    for r in rows:
        by.setdefault(r["event"], []).append(r)
    for part in by.values():
        lat, lon = F.bounce_points(part[0]["elat"], part[0]["elon"], part[0]["depth"], *(np.array([r[k] for r in part]) for k in ("lat", "lon", "distance")), R.share(part[0]["depth"]))
        for r, a, b in zip(part, lat, lon):
            r["bounce"] = float(a), float(b)
    return rows


@lru_cache(maxsize=None)
def tails():
    """Mean seismogram behind S for each earthquake (and part of the world): {group: amplitude at 0, 0.1, 0.2 ... 14 s after S}.

    Only stations where ScS comes at least FAR after S, so that no reflection from D'' is in this stretch. With fewer
    than ten of them, all earthquakes within SAME_SOURCE degrees are averaged.
    """
    t, own, place = np.arange(0, 14, P.DT), {}, {}
    for r in data():
        place[r["group"]] = r["elat"], r["elon"]
        if r["scs"] - r["s"] >= FAR:
            own.setdefault(r["group"], []).append(np.interp(r["s"] + t, P.DT * np.arange(len(r["trace"])), r["trace"]))
    ramp, out = np.interp(t, TAIL, (0, 1, 1, 0)), {}
    for event, (lat, lon) in place.items():
        part = own.get(event, [])
        if len(part) < 10:
            part = [x for other, v in own.items() if R.distance_azimuth(lat, lon, *map(np.array, place[other]))[0] <= SAME_SOURCE for x in v]
        if len(part) >= 10:
            out[event] = np.mean(part, 0) * ramp
    return out


def without_tail(rows):
    """The same seismograms with the tail of S taken off."""
    out = []
    for r in rows:
        tail = tails().get(r["group"])
        if tail is not None:
            after = P.DT * np.arange(len(r["trace"])) - r["s"]
            r = dict(r, trace=r["trace"] - np.interp(after, P.DT * np.arange(len(tail)), tail, 0, 0).astype(np.float32))
        out.append(r)
    return out


def clear_of_s(rows, reference):
    """Readings that S cannot disturb: the tail of S is taken off, and readings less than CLEAR s after S are left out."""
    return R.reflection_amplitudes(without_tail(rows), reference, KM, later=CLEAR)


@lru_cache(maxsize=None)
def flat(reference, clear=False):
    """Reading of every seismogram for a flat reflector at each height of KM (seismograms, heights). clear: see clear_of_s."""
    return (clear_of_s(data(), reference) if clear else R.reflection_amplitudes(data(), reference, KM)).astype(np.float32)


def nearby(lat, lon, radius=RADIUS):
    """Seismograms whose ScS reflection point lies within radius (degrees) of a place."""
    b = np.array([r["bounce"] for r in data()])
    return np.flatnonzero(R.distance_azimuth(lat, lon, b[:, 0], b[:, 1])[0] <= radius)


def curve(v):
    """Mean reading at each height as a share of ScS, nan where fewer than ten seismograms contribute."""
    n = np.isfinite(v).sum(0)
    mean = np.nansum(v, 0) / np.maximum(n, 1)
    return np.where(n >= 10, mean / mean[np.abs(KM) < 60].max(), np.nan)


def highest(c):
    """Highest true maximum inside WINDOW: (index, amplitude), or none."""
    inside = np.flatnonzero((KM > WINDOW[0]) & (KM < WINDOW[1]))
    peaks = [k for k in inside if np.isfinite(c[k - 1:k + 2]).all() and c[k] >= c[k - 1] and c[k] > c[k + 1]]
    return max(peaks, key=lambda k: c[k]) if peaks else None


def stands_out(c, k):
    """Whether the stack c has a peak at k, and not a plateau: it falls off towards ScS and within 120 km above."""
    below, above = c[(KM > 40) & (KM < KM[k])], c[(KM > KM[k]) & (KM <= KM[k] + 120)]
    return max(np.nanmin(below), np.nanmin(above)) <= STANDS_OUT * c[k]


def reflector(v, random, check=None):
    """Height, amplitude and 95% range of the reflector in one stack, and whether random resamplings find it too.

    check: only the readings that S cannot disturb (clear_of_s). The reflector counts only when their stack has it as well.
    """
    c = curve(v)
    k = highest(c)
    if k is None or c[k] <= 0:
        return None
    # Resampling with weights (how often each seismogram is drawn) lets one matrix product do all stacks at once.
    w = np.array([np.bincount(random.integers(0, len(v), len(v)), minlength=len(v)) for _ in range(RESAMPLES)], np.float32)
    live = np.isfinite(v).astype(np.float32)
    n, total = w @ live, w @ np.where(live > 0, v, 0).astype(np.float32)
    heights = []
    for q, m in zip(total, n):
        mean = q / np.maximum(m, 1)
        q = np.where(m >= 10, mean / mean[np.abs(KM) < 60].max(), np.nan)
        j = highest(q)
        heights.append(KM[j] if j is not None and q[j] > 0 else np.nan)
    heights = np.array(heights)
    same = np.mean(np.abs(heights - KM[k]) <= 30)
    low, high = np.nanpercentile(heights, [2.5, 97.5]) if np.isfinite(heights).any() else (np.nan, np.nan)
    found = same >= STEADY and stands_out(c, k)
    if check is not None:
        clear = curve(check)
        j = highest(clear)
        found = found and j is not None and abs(KM[j] - KM[k]) <= 30 and clear[j] >= STAYS * c[k]
    return dict(height=float(KM[k]), amplitude=float(c[k]), low=float(low), high=float(high), same=float(same), found=bool(found))


def fig_map():
    """Earthquakes, stations and reflection points, and the number of seismograms around each place."""
    rows = data()
    fig = plt.figure(figsize=(WIDTH, 3.5))
    ax = map_axes(fig, [0.05, 0.08, 0.43, 0.85], ccrs.Robinson(central_longitude=-150), (110, 310, -45, 72), 30)
    b = np.array([r["bounce"] for r in rows])
    ax.plot(b[:, 1], b[:, 0], ".", ms=0.7, mew=0, color=NEW, transform=FLAT, rasterized=True, zorder=2)
    places = np.array(sorted({(r["lon"], r["lat"]) for r in rows}))
    ax.plot(places[:, 0], places[:, 1], "^", ms=1.1, mew=0, color=INK, transform=FLAT, rasterized=True, zorder=3)
    sources = np.array(sorted({(r["elon"], r["elat"]) for r in rows}))
    ax.plot(sources[:, 0], sources[:, 1], "*", ms=5, color="#c22f1f", mec="white", mew=0.25, transform=FLAT, zorder=4)
    panel(ax, "a", f"{len(sources)} earthquakes, {len(places):,} stations, {len(rows):,} seismograms")
    distance_scale(ax, -135, -38, 4000)
    near = map_axes(fig, [0.55, 0.14, 0.44, 0.79], VIEW, EXTENT, 20)
    lat, lon, n = grid_counts(b)
    ok = n >= 1
    im = near.scatter(lon[ok], lat[ok], c=n[ok], s=5.5, marker="s", lw=0, cmap=R.HITS, norm="log", vmin=3, vmax=max(1000, n.max()), transform=FLAT, rasterized=True, zorder=2)
    west, east, south, north = R.BOX
    near.plot([west, east, east, west, west], [south, south, north, north, south], color=INK, lw=0.9, transform=FLAT, zorder=5)
    near.text(west - 1.5, 14, "2006\npaper", fontsize=6.5, ha="right", va="center", transform=FLAT, zorder=5)
    distance_scale(near, -118, -16, 2000, "core")
    panel(near, "b", f"Seismograms reflecting within {RADIUS}\u00b0")
    R.bars(fig, im, [0.62, 0.075, 0.3, 0.018], "Seismograms")
    save(fig, "expanded/map")


def grid_counts(b):
    """Number of reflection points within RADIUS of every place of a grid (whole map)."""
    place = []
    for a in np.arange(LATITUDES[0], LATITUDES[1] + 0.1, SPACING):
        for o in np.arange(0, 360, SPACING / np.cos(np.radians(a))):
            place.append((a, o))
    place = np.array(place)
    x = np.stack([np.cos(np.radians(b[:, 0])) * np.cos(np.radians(b[:, 1])), np.cos(np.radians(b[:, 0])) * np.sin(np.radians(b[:, 1])), np.sin(np.radians(b[:, 0]))], 1)
    y = np.stack([np.cos(np.radians(place[:, 0])) * np.cos(np.radians(place[:, 1])), np.cos(np.radians(place[:, 0])) * np.sin(np.radians(place[:, 1])), np.sin(np.radians(place[:, 0]))], 1)
    n = np.array([(x @ q > np.cos(np.radians(RADIUS))).sum() for q in y])
    return place[:, 0], place[:, 1], n


def region_of(lat, lon):
    """Name of the region that holds a place, or "other"."""
    west = lon - 360 if lon > 0 else lon
    boxes = {name: box for name, (box, _) in REGIONS.items()} | MORE_REGIONS
    inside = next((name for name, box in boxes.items() if box[0] < west < box[1] and box[2] < lat < box[3]), None)
    return inside or nearest_name(CENTERS, lat, lon) or "other"


def nearest_name(centers, lat, lon):
    """Name of the nearest point in a list {name: [(latitude, longitude), ...]}, or none."""
    near = [(R.distance_azimuth(lat, lon, *np.transpose(places))[0].min(), name) for name, places in centers.items()]
    return min(near)[1] if near else None


def one_place(job):
    """Flat-reflector stacks at one place with both reference phases, or none when too few earthquakes contribute."""
    number, a, o = job
    k = nearby(a, o)
    events = Counter(data()[i]["event"] for i in k)
    if sum(x >= 5 for x in events.values()) < LEAST_EVENTS:
        return None
    random = np.random.default_rng([1, number])
    east = round((float(o) + 180) % 360 - 180, 2)
    line = dict(region=region_of(a, east), lat=round(float(a), 2), lon=east, seismograms=len(k), earthquakes=len(events))
    for ref in ("ScS", "S"):
        q = reflector(flat(ref)[k], random, flat(ref, clear=True)[k])
        for key in ("height", "low", "high", "amplitude", "same", "found"):
            value = q[key] if q else ""
            line[f"{ref}_{key}"] = round(value, 3) if isinstance(value, float) else value
    return line


def heights_table(name="reflector_heights"):
    """Stacks at every place with enough seismograms and earthquakes: data/NAME.csv."""
    lat, lon, n = grid_counts(np.array([r["bounce"] for r in data()]))
    jobs = [(i, lat[i], lon[i]) for i in np.flatnonzero(n >= LEAST)]
    for ref in ("ScS", "S"):                               # made once, before the work is spread over the CPUs
        flat(ref), flat(ref, clear=True)
    with get_context("fork").Pool(min(16, int(os.environ.get("PROJECT_CPUS", 16)))) as pool:
        out = [line for line in pool.map(one_place, jobs, chunksize=4) if line]
    with open(HERE / f"data/{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, out[0].keys())
        w.writeheader()
        w.writerows(out)
    return out


def fig_heights():
    """Height of the reflector above the core with both reference phases, its strength, and the agreement of the two."""
    table = heights_table()
    fig = plt.figure(figsize=(WIDTH, 6.5))
    for k, ref in enumerate(("ScS", "S")):
        ax = map_axes(fig, [0.05 + 0.5 * k, 0.6, 0.44, 0.37], VIEW, EXTENT, 20)
        good = [t for t in table if t[f"{ref}_found"] is True]
        rest = [t for t in table if t[f"{ref}_found"] is not True]
        ax.scatter([t["lon"] for t in rest], [t["lat"] for t in rest], s=3, marker="s", color="#b4b4b0", lw=0, transform=FLAT, zorder=2)
        im = ax.scatter([t["lon"] for t in good], [t["lat"] for t in good], c=[t[f"{ref}_height"] for t in good], s=9, marker="s", lw=0, cmap=HEIGHT_COLORS, vmin=120, vmax=400, transform=FLAT, zorder=3)
        panel(ax, "ab"[k], f"Height, {ref} as reference ({len(good)} of {len(table)} places)")
        distance_scale(ax, -118, -16, 2000, "core")
    ax = map_axes(fig, [0.05, 0.1, 0.44, 0.37], VIEW, EXTENT, 20)
    good = [t for t in table if t["ScS_found"] is True]
    dots = ax.scatter([t["lon"] for t in good], [t["lat"] for t in good], c=[t["ScS_amplitude"] for t in good], s=9, marker="s", lw=0, cmap=R.HITS, vmin=0, vmax=0.8, transform=FLAT, zorder=3)
    panel(ax, "c", "Strength of the reflection (ScS = 1)")
    distance_scale(ax, -118, -16, 2000, "core")
    q = fig.add_axes([0.61, 0.135, 0.33, 0.31])
    both = [t for t in table if t["ScS_found"] is True and t["S_found"] is True]
    x, y = np.array([t["ScS_height"] for t in both]), np.array([t["S_height"] for t in both])
    q.plot([100, 450], [100, 450], color=SOFT, lw=0.6, ls=(0, (4, 2)))
    q.plot(x, y, "o", ms=2.6, color=NEW, mec="white", mew=0.25)
    q.set_xlim(100, 450)
    q.set_ylim(100, 450)
    q.set_aspect("equal")
    q.set_xlabel("Height with ScS (km)")
    q.set_ylabel("Height with S (km)")
    panel(q, "d", "Both reference phases")
    R.bars(fig, im, [0.3, 0.56, 0.4, 0.012], "Height of the reflector above the core (km)", extend="max")
    R.bars(fig, dots, [0.12, 0.06, 0.3, 0.012], "Amplitude (ScS = 1)", extend="max")
    print(f"  {len(table)} places; reflector found with ScS {len(good)}, with S {sum(t['S_found'] is True for t in table)}, with both {len(both)};",
          f"median height {np.median(x):.0f} and {np.median(y):.0f} km" if len(both) else "")
    save(fig, "expanded/heights")


def fig_stacks():
    """Stacks at the best covered place of each region, with 95% ranges."""
    fig, axes = plt.subplots(len(REGIONS), 2, figsize=(WIDTH, 1.75 * len(REGIONS) + 0.5), sharex=True, sharey=True, squeeze=False)
    b, random = np.array([r["bounce"] for r in data()]), np.random.default_rng(1)
    lat, lon, n = grid_counts(b)
    for r, (name, (box, _)) in enumerate(REGIONS.items()):
        east = (lon + 180) % 360 - 180
        west = np.where(east > 0, east - 360, east)
        here = (west > box[0]) & (west < box[1]) & (lat > box[2]) & (lat < box[3])
        if not here.any() or n[here].max() < LEAST:
            continue
        k = np.flatnonzero(here)[np.argmax(n[here])]
        part = nearby(lat[k], lon[k])
        for c, ref in enumerate(("S", "ScS")):
            v = flat(ref)[part]
            mean, some = curve(v), np.array([curve(v[random.integers(0, len(v), len(v))]) for _ in range(RESAMPLES)])
            low, high = np.nanpercentile(some, [2.5, 97.5], 0)
            ax = axes[r, c]
            ax.fill_between(KM, low, high, color="#c9c9c5", lw=0)
            ax.plot(KM, mean, color=NEW, lw=1.3)
            ax.plot(KM, curve(flat(ref, clear=True)[part]), color="#c22f1f", lw=0.9, ls=(0, (3, 2)))
            ax.axhline(0, color=INK, lw=0.5)
            q = reflector(v, random, flat(ref, clear=True)[part])
            if q and q["found"]:
                ax.plot(q["height"], q["amplitude"], "v", ms=5, color=INK, mew=0)
                ax.text(q["height"], q["amplitude"] + 0.1, f"{q['height']:.0f} km", ha="center", va="bottom", fontsize=7)
            ax.set_xlim(-200, 600)
            ax.set_xticks(range(-100, 501, 100))
            ax.set_ylim(-0.6, 1.45)
            ax.grid(axis="y")
            ax.set_axisbelow(True)
            panel(ax, "abcdef"[2 * r + c], f"{name}, {ref} as reference")
            if c == 0:
                ax.set_ylabel("Amplitude (ScS = 1)")
                ax.text(-190, 1.22, f"{len(part):,} seismograms within {RADIUS}\u00b0 of\n{abs(lat[k]):.0f}\u00b0{'N' if lat[k] >= 0 else 'S'}, {abs(west[k]) % 360:.0f}\u00b0W" if west[k] > -180 else f"{len(part):,} seismograms within {RADIUS}\u00b0 of\n{abs(lat[k]):.0f}\u00b0N, {360 + west[k]:.0f}\u00b0E", fontsize=6.5, va="center")
    for ax in axes[-1]:
        ax.set_xlabel("Height of the reflector above the core (km)")
    fig.subplots_adjust(hspace=0.24, wspace=0.06, left=0.08, right=0.99, top=0.95, bottom=0.1)
    save(fig, "expanded/stacks")


@lru_cache(maxsize=None)
def all_pulses():
    """The trace that divided the records, for every group of stations and high-pass corner: {(group, corner): trace with its peak at BEFORE}."""
    out = {}
    for name in SETS:
        for path in sorted((HERE.parent / "processed" / name).glob("*.npz")):
            z = np.load(path)
            for corner, pulse in zip(z["corners"], z["wavelets"]):
                if pulse.max() > 0:
                    out[path.stem, float(corner)] = MT.divisor(pulse, corner)[0]
    return out


def averaged_records(top, ax, letter, name, here):
    """One region (here: which seismograms): the traces that divided its records (top), and the seismograms averaged in bins of the time between S and ScS (ax)."""
    rows, pulses = data(), all_pulses()
    gap = np.array([r["scs"] - r["s"] for r in rows])
    t, bins = np.arange(-15, 60.01, 0.1), np.arange(4, 42.01, 1.0)
    picture = np.full((len(bins) - 1, len(t)), np.nan)
    for k in range(len(bins) - 1):
        part = np.flatnonzero(here & (gap >= bins[k]) & (gap < bins[k + 1]))
        if len(part) >= 10:
            picture[k] = np.mean([np.interp(t + rows[i]["s"], P.DT * np.arange(len(rows[i]["trace"])), rows[i]["trace"]) for i in part], 0)
    mine = np.array([pulses[rows[i]["group"], rows[i]["highpass"]] for i in np.flatnonzero(here)])
    top.fill_between(np.arange(len(mine[0])) * P.DT - P.BEFORE, *np.percentile(mine, [10, 90], 0), color="#b9dccd", lw=0)
    F.draw_pulses(top, [("", np.arange(len(mine[0])) * P.DT - P.BEFORE, mine.mean(0) / 0.8)], 49)
    im = ax.pcolormesh(t, (bins[1:] + bins[:-1]) / 2, picture, cmap="RdBu_r", vmin=-0.4, vmax=0.4, shading="nearest", rasterized=True)
    ax.plot(bins, bins, color=INK, lw=0.7, ls=(0, (4, 2)))
    ax.set_xlim(-12, 50)
    ax.set_ylim(4, 42)
    end = bins[1 + np.flatnonzero(np.isfinite(picture[:, 0])).max()]              # the names stand at the upper end of the data
    ax.text(1.5, end - 1.7, "S", fontsize=7)
    ax.text(end - 0.5, end - 3.4, "ScS", fontsize=7, ha="left")
    panel(top, letter, f"{name} ({here.sum():,})")
    return im


def fig_records():
    """Averaged seismograms of each region, sorted by the time between S and ScS."""
    fig, (top, axes) = plt.subplots(2, len(REGIONS), figsize=(WIDTH, 4.3), sharex=True, sharey="row", height_ratios=[0.5, 3.0])
    b = np.array([r["bounce"] for r in data()])
    west = np.where(b[:, 1] > 0, b[:, 1] - 360, b[:, 1])
    for c, (name, (box, _)) in enumerate(REGIONS.items()):
        im = averaged_records(top[c], axes[c], "abc"[c], name, (west > box[0]) & (west < box[1]) & (b[:, 0] > box[2]) & (b[:, 0] < box[3]))
        axes[c].set_xlabel("Time after S (s)")
    top[0].set_ylabel("Divided\nby", fontsize=6.5)
    axes[0].set_ylabel("Time between S and ScS (s)")
    fig.text(0.012, 0.992, f"Filters: {F.NEW_BANDS}.", fontsize=6.5, va="top")
    fig.subplots_adjust(left=0.07, right=0.91, top=0.905, bottom=0.105, wspace=0.07, hspace=0.07)
    R.bars(fig, im, [0.925, 0.2, 0.013, 0.5], "Mean amplitude (S peak = 1)")
    save(fig, "expanded/records")


@lru_cache(maxsize=None)
def ready(reference="ScS"):
    return M.prepare(data(), reference, aperture=APERTURE)


# Strip on top of each section (test_moveout.py): white where the image moves out like a reflection, purple where it follows S
# at a fixed delay, like the tail of a broadened S wave, and must not be read as a reflector.
STAYS_COLORS = LinearSegmentedColormap.from_list("stays", ["#ffffff", "#ffffff", "#c9a3dc", "#8e44ad", "#5b1f78"])
NOTHING = 3.0                                      # % of S: where the strongest amplitude is smaller, there is nothing to test
CANNOT_TELL = 0.6                                  # a true reflection would keep more than this share: the test says nothing
CONTOURS = (20, 30, 40, 50, 60, 70, 80)            # % of S: white lines, so that the image can be read where the color scale ends


def section_norm():
    """Color scale of the sections: that of the paper's Figure 2 for the mean amplitude in percent of S."""
    return FuncNorm((lambda v: STACK_NORM(v * 1.9), lambda q: STACK_NORM.inverse(q) / 1.9), vmin=-2.2 / 1.9, vmax=17 / 1.9)


def uncertain(lat, lon, groups=10):
    """Half width of the 95% range (% of S) at every point of a section: the earthquakes are split into ten groups, and one group
    after the other is left out (delete-a-group jackknife)."""
    events = np.array([r["event"] for r in data()])
    names = np.unique(events)
    member = dict(zip(names, np.random.default_rng(1).permutation(len(names)) % groups))
    group = np.array([member[e] for e in events])
    parts = [M.stack(ready(), lat, lon, (group == k).astype(float)) for k in range(groups)]
    total, count = np.array([q[0] for q in parts]), np.array([q[1] for q in parts])
    left = (total.sum(0) - total) / np.maximum(count.sum(0) - count, 1)
    return 196 * np.sqrt((groups - 1) / groups * ((left - left.mean(0)) ** 2).sum(0))


def strip(q, name, lat, lon, longest):
    """Result of the mixed-times test in a strip on top of a section, when it was made for the same line."""
    path = HERE / "data/moveout_sections.json"
    t = json.loads(path.read_text()).get(name) if path.is_file() else None
    away = lambda a, b: R.distance_azimuth(*a, np.array([b[0]]), np.array([b[1]]))[0][0]
    if t is None or max(away((lat[0], lon[0]), t["start"]), away((lat[-1], lon[-1]), t["end"])) > 0.5:          # degrees
        return
    x, share = np.arange(0, longest + 5, 5.0), np.full(int(longest / 5) + 1, np.nan)
    for km, part, true, top in zip(t["km"], t["share_kept"], t["reflection_would_keep"], t["strongest_percent_of_S"]):
        if true <= CANNOT_TELL and top >= NOTHING:
            share[max(round(km / 5) - 3, 0):round(km / 5) + 4] = np.clip(part, 0, 1)
    q.add_patch(plt.Rectangle((0, 535), longest, 44, fc="#b9b9b4", ec="none", zorder=4))             # gray: no result
    q.imshow(share[None], extent=(0, longest, 535, 579), cmap=STAYS_COLORS, vmin=0, vmax=1, aspect="auto", interpolation="nearest", zorder=5)
    q.plot([0, longest], [535, 535], color=INK, lw=0.5, zorder=6)


def strip_key(fig, box):
    """Color key of the strips."""
    ax = fig.add_axes(box)
    ax.pcolormesh(np.linspace(0, 1, 101), [0, 1], np.linspace(0.005, 0.995, 100)[None], cmap=STAYS_COLORS, vmin=0, vmax=1, rasterized=True)
    ax.set_xlim(0, 1)
    ax.set_yticks([])
    ax.set_xticks([0, 0.5, 1], ["0", "0.5", "1"])
    ax.tick_params(length=2)
    ax.set_xlabel("Strip: share that follows S", labelpad=2)


def one_section(q, lat, lon, d, norm, longest=2450, name=None):
    """The image along one line (places at d degrees from its start) in the axes q. name: of the section, for the strip on top."""
    total, count = M.stack(ready(), lat, lon)
    x, mean = d * M.KM_PER_DEGREE, 100 * M.mean_amplitude(total, count, LEAST)
    im = q.pcolormesh(x, R.HEIGHTS, mean.T, cmap=STACK_COLORS, norm=norm, shading="nearest", rasterized=True)
    q.set_facecolor("#e4e4e1")
    wide = np.where(np.isfinite(mean), uncertain(lat, lon), 0)             # crosses: the 95% range is wider than 5% of S to both sides
    with plt.rc_context({"hatch.linewidth": 0.35, "hatch.color": "#333333"}):
        q.contourf(x, R.HEIGHTS, (wide > 5).T.astype(float), levels=[0.5, 1.5], colors="none", hatches=["xxxxxx"])
    q.contour(x, R.HEIGHTS, np.where(np.isfinite(mean) & (R.HEIGHTS[None, :] > 110), mean, np.nan).T, levels=CONTOURS, colors="white", linewidths=0.6)
    strip(q, name, lat, lon, min(longest, x[-1]))
    q.set_xlim(0, longest)
    q.set_ylim(0, 579)
    q.set_yticks([0, 200, 400])
    q.set_xticks(np.arange(0, longest, 400))
    q.set_aspect("equal")
    return im


def fig_sections():
    """Two crossing sections through each region, and their places."""
    lines = [(region, name, *ends) for region, (_, two) in REGIONS.items() for name, ends in two.items()]
    fig = plt.figure(figsize=(WIDTH, 6.4))
    ax = map_axes(fig, [0.2, 0.56, 0.6, 0.41], VIEW, EXTENT, 20)
    b = np.array([r["bounce"] for r in data()])
    ax.plot(b[:, 1], b[:, 0], ".", ms=0.6, mew=0, color="#9db9dc", transform=FLAT, rasterized=True, zorder=2)
    norm = section_norm()
    for k, (region, name, a, z) in enumerate(lines):
        lat, lon, d = M.great_circle(*a, *z)
        ax.plot(np.degrees(np.unwrap(np.radians(lon))), lat, color=INK, lw=1.1, transform=FLAT, zorder=4)
        for (y, x), text in ((a, name), (z, name + "\u2032")):
            ax.text(x, y + 2.6 * np.sign(y - (a[0] + z[0]) / 2), text, fontsize=6.5, fontweight="bold", ha="center", va="center", transform=FLAT, zorder=5)
        q = fig.add_axes([0.075 + 0.435 * (k % 2), 0.375 - 0.155 * (k // 2), 0.415, 0.118])
        im = one_section(q, lat, lon, d, norm, name=name)
        panel(q, "bcdefg"[k], f"{name}\u2013{name}\u2032, {region}")
        if k % 2 == 0:
            q.set_ylabel(F.HEIGHT)
        else:
            q.set_yticklabels([])
        if k // 2 == 2:
            q.set_xlabel(F.ALONG)
        else:
            q.set_xticklabels([])
    panel(ax, "a", "Places of the sections")
    distance_scale(ax, -118, -16, 2000, "core")
    R.bars(fig, im, [0.94, 0.08, 0.012, 0.4], "Mean amplitude (% of S)", MEAN_TICKS)
    strip_key(fig, [0.80, 0.60, 0.16, 0.014])
    save(fig, "expanded/sections")


def strips(rows, reference, edges, random):
    """Reflector in strips of latitude inside the paper's boxes (92 to 88 W): [(middle, number, result)]."""
    part = [r for r in rows if -92 <= r["bounce"][1] <= -88 and edges[0] <= r["bounce"][0] < edges[-1]]
    v, check = R.reflection_amplitudes(part, reference, KM), clear_of_s(part, reference)
    lat = np.array([r["bounce"][0] for r in part])
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        k = (lat >= a) & (lat < b)
        q = reflector(v[k], random, check[k]) if k.sum() >= 15 else None
        out.append(((a + b) / 2, int(k.sum()), q))
    return out


def fig_step():
    """The step of the paper against latitude: its own seismograms, and only earthquakes it did not use."""
    paper, random = set(F.NUMBER.values()), np.random.default_rng(1)
    new = [r for r in data() if r["event"] not in paper]
    old = [r for r in M.load_traces("original", F.EVENTS) if R.inside(r)]
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.7), sharey=True)
    lines = []
    for c, ref in enumerate(("ScS", "S")):
        ax = axes[c]
        for k, (label, rows, color, mark, edges) in enumerate((("paper's 15 earthquakes", old, SOFT, "s", np.arange(1.5, 15.1, 3.0)), ("other earthquakes", new, NEW, "o", np.arange(1.5, 13.6, 1.5)))):
            for middle, n, q in strips(rows, ref, edges, random):
                if q is None:
                    continue
                x = middle + (0.12 if k else -0.12)
                ax.plot([x, x], [q["low"], q["high"]], color=color, lw=1.2 if q["found"] else 0.6)
                ax.plot(x, q["height"], mark, ms=4.5, color=color if q["found"] else "white", mec="white" if q["found"] else color, mew=0.4 if q["found"] else 0.8, zorder=3)
                lines.append(dict(set=label, reference=ref, latitude=middle, seismograms=n, height=q["height"], low=q["low"], high=q["high"], amplitude=round(q["amplitude"], 3), steady=int(q["found"])))
            ax.plot([], [], mark, ms=4.5, color=color, label=f"{label} ({sum(-92 <= r['bounce'][1] <= -88 and 1.5 <= r['bounce'][0] < 15 for r in rows):,} seismograms)")
        ax.set_xlabel("Latitude of the reflection point (\u00b0N), 92\u00b0 to 88\u00b0W")
        ax.set_xlim(1, 15)
        ax.set_ylim(100, 460)
        ax.grid(axis="y")
        ax.set_axisbelow(True)
        panel(ax, "ab"[c], f"{ref} as reference")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper right", bbox_to_anchor=(0.99, 1.01), ncol=2, handletextpad=0.3, columnspacing=1.5)
    axes[0].set_ylabel("Height of the reflector (km)")
    with open(HERE / "data/step_by_latitude.csv", "w", newline="") as f:
        w = csv.DictWriter(f, lines[0].keys())
        w.writeheader()
        w.writerows(lines)
    fig.subplots_adjust(left=0.075, right=0.99, top=0.86, bottom=0.16, wspace=0.05)
    save(fig, "expanded/step")


# The nine bins of Avants et al. (2006): west, east, south, north (degrees, read from their Figure 2a), and the reflector of their
# model for each bin (Table 1): height above the core (km) and velocity jump (%)
AVANTS = {"A": (205, 207, 12, 14, 189, 1.7), "B": (204, 206, 10, 12, 323, 1.5), "C": (206, 208, 10, 12, 172, 0.8),
          "D": (205, 207, 8, 10, 339, 1.6), "E": (207, 209, 8, 10, 239, 0.7), "F": (209, 211, 8, 10, 156, 0.9),
          "G": (206, 208.4, 6, 8, 401, 2.3), "H": (208.4, 210.5, 6, 8, 199, 0.5), "I": (210.5, 213, 6, 8, 181, 0.5)}
# Velocity just above the top of D'' (km/s), and the layers below: top (km above the core), velocity (km/s). Table 1 of that paper.
AVANTS_LAYERS = {"A": (7.164, ((189, 7.286), (100, 7.199), (29, 6.875))), "B": (7.127, ((323, 7.234), (31, 7.096))),
                 "C": (7.169, ((172, 7.226), (80, 7.104), (39, 6.962))), "D": (7.122, ((339, 7.236), (61, 7.215), (17, 6.940))),
                 "E": (7.150, ((239, 7.200), (88, 7.107), (29, 6.872))), "F": (7.174, ((156, 7.238), (75, 7.072))),
                 "G": (7.105, ((401, 7.268), (94, 7.217), (28, 7.116))), "H": (7.162, ((199, 7.197), (83, 7.089), (24, 6.898))),
                 "I": (7.167, ((181, 7.202), (47, 6.684), (11, 5.013)))}


def seen_in_prem(above, layers, distance, depth=580.0):
    """Height (km) at which the top of a layered D'' model appears in a stack with PREM as reference model and ScS as reference phase.

    above: velocity just above the top; from there up to 2000 km depth it goes back to PREM. layers: see AVANTS_LAYERS.
    Mean over the given distances (degrees).
    """
    z, v = TT.read_model()
    bottom = TT.EARTH - TT.CORE
    between = np.arange(2000.0, bottom - layers[0][0], 50.0)
    slower = 1 + (above / np.interp(bottom - layers[0][0], z, v) - 1) * (between - 2000) / (bottom - layers[0][0] - 2000)
    depths, speeds = [*z[z < 2000], *between, bottom - layers[0][0]], [*v[z < 2000], *np.interp(between, z, v) * slower, above]
    for (height, speed), below in zip(layers, [q[0] for q in layers[1:]] + [0]):
        depths += [bottom - height, bottom - below]
        speeds += [speed, speed]
    heights = np.arange(20.0, 561.0, 20.0)
    model, prem = TT.Shells(depths, speeds, extra=[depth]), TT.Shells(z, v, extra=[depth, *(bottom - heights)])

    def mirror(shells, height):
        """Times of the reflection from this height."""
        use = shells.rb >= TT.CORE + height - 1e-6
        p = np.linspace(200, min(shells.nb[use].min(), shells.nt[use].min()) * (1 - 1e-7), 4000)            # rays that come down to it
        (a, ta), (b, tb) = (shells.up(p, TT.CORE + height, r) for r in (TT.EARTH - depth, TT.EARTH))
        return np.interp(distance, np.degrees(a + b), ta + tb, right=np.nan)

    ahead = mirror(model, 0) - mirror(model, layers[0][0])                                                  # s before ScS
    scs, times = mirror(prem, 0), np.array([mirror(prem, h) for h in heights])
    seen = [np.interp(a, (t0 - t)[np.isfinite(t)], heights[np.isfinite(t)], np.nan, np.nan) for a, t0, t in zip(ahead, scs, times.T)]
    return float(np.nanmean(seen))


def fig_reading():
    """One earthquake deconvolved with its first and with its chosen wavelet, and the ScS times used for each."""
    corner = MT.CORNERS[0]
    event, rows = P.load_events()[READING], P.load_pairs(HERE / "data/pairs_all.csv")[READING]
    records, _ = P.event_records(event, rows, responses.by_channel(), corner)
    split = splitting.load()
    for r in records:
        r["sh"] = P.sh(r, event, split)
    s, scs = P.align_on_s(records)
    pulse = P.source_wavelet(records, s, scs, P.clear_arrivals(records, s, scs)[:10])
    first, best = MT.deconvolve_all(records, s, scs, pulse, corner), MT.best_wavelet(records, corner)
    chosen = best["made"]
    again = P.scs_again(records, first, s)
    order = np.argsort([float(r["distance"]) for r in records])
    distance = np.array([float(records[k]["distance"]) for k in order])
    fig, (top, axes) = plt.subplots(2, 2, figsize=(WIDTH, 4.8), sharex=True, sharey="row", height_ratios=[0.5, 3.4])
    counts = []
    for ax, x in zip(top, (pulse, best["pulse"])):
        F.draw_pulses(ax, [("trace used for the deconvolution", P.DT * np.arange(int(P.LENGTH / P.DT)) - P.BEFORE, MT.divisor(x, corner)[0])], 49)
    for ax, letter, made, times, name in ((axes[0], "a", first, scs, "First wavelet"), (axes[1], "b", chosen, again, "Chosen wavelet")):
        picture = np.array([P.window(made[k]["trace"], made[k]["s"], 15, 50)[:650] if made[k] else np.zeros(650) for k in order])
        im = ax.imshow(picture, aspect="auto", cmap="RdBu_r", vmin=-0.6, vmax=0.6, extent=(-15, 50, len(order), 0), interpolation="nearest", rasterized=True)
        ax.plot([times[k] - s[k] for k in order], np.arange(len(order)) + 0.5, ".", color=INK, ms=1.6, mew=0)
        counts.append(MT.passed(made))
        ax.set_xlim(-15, 50)
        panel(top["ab".index(letter)], letter, f"{name}: {counts[-1]} of {len(order)} pass")
        ax.set_xlabel("Time after S (s)")
    marks = np.arange(np.ceil(distance[0]), distance[-1])
    marks = marks[np.diff(np.searchsorted(distance, marks), prepend=-99) > 0.04 * len(order)]          # labels must not touch
    axes[0].set_yticks(np.searchsorted(distance, marks), [f"{v:.0f}\u00b0" for v in marks])
    axes[0].set_ylabel("Seismograms in order of distance")
    fig.text(0.012, 0.992, f"{F.headline(event)}. High-pass {corner:g} Hz, low-pass {P.LOWPASS:g} Hz, water level {MT.WATER:g}.", fontsize=6.5, va="top")
    fig.subplots_adjust(left=0.08, right=0.9, top=0.91, bottom=0.095, wspace=0.05, hspace=0.07)
    R.bars(fig, im, [0.92, 0.2, 0.013, 0.5], "Amplitude (S peak = 1)", extend="both")
    save(fig, "expanded/reading")
    (HERE / "data/reading.json").write_text(json.dumps(dict(event=READING, date=event["time"][:10], place=event["place"], magnitude=event["mag"], records=len(order), first=counts[0], chosen=counts[1], corner_hz=corner), indent=1))


def tops(c):
    """Heights (km) of the peaks of a stack between 120 and 450 km: the largest value within 30 km, and above 0.02."""
    return [KM[i] for i in range(6, len(KM) - 6) if 120 <= KM[i] <= 450 and c[i] > 0.02 and c[i] >= np.nanmax(c[i - 6:i + 7])]


def fig_central():
    """The central Pacific in the nine bins of Avants et al. (2006), from Tonga-Fiji earthquakes, with ScS as reference as in their paper."""
    rows, random = data(), np.random.default_rng(1)
    b = np.array([r["bounce"] for r in rows])
    east = b[:, 1] % 360
    tonga = np.array([r["elat"] < 0 and 160 < r["elon"] % 360 < 200 for r in rows])
    fig, axes = plt.subplots(3, 3, figsize=(WIDTH, 5.0), sharex=True, sharey=True)
    out = {}
    for ax, (name, (w, e, s, n, height, jump)) in zip(axes.flat, AVANTS.items()):
        part = np.flatnonzero(tonga & (east >= w) & (east < e) & (b[:, 0] >= s) & (b[:, 0] < n))
        v, bare = flat("ScS")[part], flat("ScS", clear=True)[part]
        near_s = (np.isfinite(bare).sum(0) < 0.5 * np.isfinite(v).sum(0)) & (KM > 100)                     # most readings here come too soon after S
        if near_s.any():
            ax.axvspan(KM[near_s].min() - 2.5, 500, color="#f3e3d6", lw=0, zorder=0)
        here = seen_in_prem(*AVANTS_LAYERS[name], np.percentile([rows[i]["distance"] for i in part], range(5, 100, 10)))
        ax.plot(here, 0.56, "v", color=INK, ms=4.5, clip_on=False, zorder=5)
        some = np.array([curve(v[random.integers(0, len(v), len(v))]) for _ in range(RESAMPLES)])
        ax.fill_between(KM, *np.nanpercentile(some, [2.5, 97.5], 0), color="#c9c9c5", lw=0)
        ax.plot(KM, curve(v), color=NEW, lw=1.3)
        ax.plot(KM, curve(bare), color="#c22f1f", lw=0.9, ls=(0, (3, 2)))
        ax.axhline(0, color=INK, lw=0.5)
        ax.axvline(height, color=INK, lw=0.4 + jump, alpha=0.35)
        ax.text(height + (12 if height < 330 else -12), 0.47, f"{height} km, {jump}%", fontsize=6.5, ha="left" if height < 330 else "right", va="center")
        q, plain = reflector(v, random), reflector(bare, random)
        # Amplitude at the height where the published model should appear, from readings at least CLEAR s after S, with the end of S
        # left in ("late") and taken off ("clear"). And is a peak within 30 km of that height, and how likely is this by chance?
        late, at, there = R.reflection_amplitudes([rows[i] for i in part], "ScS", KM, later=CLEAR), int(np.argmin(np.abs(KM - here))), {}
        for key, x in (("late", late), ("clear", bare)):
            few = [curve(x[random.integers(0, len(x), len(x))])[at] for _ in range(RESAMPLES)]
            there[f"expected_{key}"] = [round(float(y), 3) for y in (curve(x)[at], *np.nanpercentile(few, [2.5, 97.5]))]
        found = tops(curve(bare))
        nearest = min(found, key=lambda k: abs(k - here)) if found else None
        there["peak_near_km"] = float(nearest) if found and abs(nearest - here) <= 30 else None
        there["chance_of_a_near_peak"] = round(float(np.mean([any(abs(k - h) <= 30 for k in found) for h in range(150, 421, 5)])), 2)
        out[name] = dict(seismograms=len(part), earthquakes=len({rows[i]["event"] for i in part}), published_km=height, published_jump=jump, published_seen_in_prem_km=round(here), **there,
                         disturbed_from_km=float(KM[near_s].min()) if near_s.any() else None,
                         **{f"{k}{key}": (round(r[k], 3) if r else None) for key, r in (("", q), ("_clear", plain)) for k in ("height", "low", "high", "amplitude")})
        ax.set_xlim(-60, 500)
        ax.set_ylim(-0.3, 0.6)
        ax.set_xticks([0, 100, 200, 300, 400, 500])
        ax.grid(axis="y")
        ax.set_axisbelow(True)
        panel(ax, name, f"{len(part):,} seismograms")
    for ax in axes[-1]:
        ax.set_xlabel("Height above the core (km)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Amplitude (ScS = 1)")
    fig.subplots_adjust(hspace=0.24, wspace=0.07, left=0.075, right=0.99, top=0.95, bottom=0.085)
    (HERE / "data/central_bins.json").write_text(json.dumps(out, indent=1))
    print("  " + "; ".join(f"{k}: {q['height']} km, {q['amplitude']}, clear of S {q['height_clear']} km, {q['amplitude_clear']} ({q['low_clear']} to {q['high_clear']}); published {q['published_km']} km, {q['published_jump']}%, with PREM {q['published_seen_in_prem_km']}, there {q['expected_late']} and {q['expected_clear']}, peak near it {q['peak_near_km']}, chance {q['chance_of_a_near_peak']}\n " for k, q in out.items()))
    save(fig, "expanded/central")


def fig_slope():
    """Step or slope: heights and strengths against latitude, observed and for boundaries that rise over different widths."""
    q = json.loads((HERE / "data/slope_test.json").read_text())
    x, widths = np.array(q["latitudes"]), q["widths_km"]
    number = lambda v: np.array([np.nan if a is None else a for a in v], float)
    best = {kind: min(widths, key=lambda w: q[kind]["models"][str(w)]["misfit"]) for kind in ("level", "tilted")}
    lines = [(q["abrupt"]["models"]["80"], "#c22f1f", "-", "80 km within 100 km, tilted sides")]
    lines += [(q[kind]["models"][str(best[kind])], NEW, dash, f"rise over {best[kind]} km, {kind} sides") for kind, dash in (("tilted", "-"), ("level", (0, (4, 2))))]
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 4.9))
    axes = axes.ravel()
    for ax, name, unit in ((axes[0], "heights", 1), (axes[1], "strengths", 1)):
        low, high = (number(v) for v in q["range_95"][name])
        ax.fill_between(x, low, high, color="#c9c9c5", lw=0)
        ax.plot(x, number(q[name]), "o", ms=3.2, color=INK, label="observed", zorder=4)
        for model, color, dash, label in lines:
            ax.plot(x, number(model[name]), color=color, ls=dash, lw=1.2, label=label)
        ax.set_xlabel("Latitude of the reflection point (\u00b0N)")
        ax.grid(axis="y")
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Height read from the stack (km)")
    axes[0].set_ylim(180, 380)
    axes[1].set_ylabel("Strength (S peak = 1)")
    axes[1].set_ylim(0, 0.4)
    for kind, color, dash, label in (("level", SOFT, (0, (4, 2)), "level sides"), ("tilted", INK, "-", "tilted sides")):
        axes[2].plot(widths, [q[kind]["models"][str(w)]["misfit"] for w in widths], marker="o", ms=3, color=color, ls=dash, lw=1.2, label=label)
    axes[2].set_xlabel("Width of the rise (km)")
    axes[2].set_ylabel("Misfit (mean square, in errors)")
    axes[2].set_ylim(0, None)
    axes[2].legend(loc="upper center", handlelength=2.2)
    heights = [int(h) for h in q["abrupt"]["models"]]
    axes[3].plot(heights, [q["abrupt"]["models"][str(h)]["misfit"] for h in heights], "o-", ms=3, color="#c22f1f", lw=1.2)
    axes[3].set_xlabel("Least height of a rise within 100 km (km)")
    axes[3].set_ylabel("Misfit (mean square, in errors)")
    axes[3].set_ylim(axes[2].get_ylim())
    for ax in axes[2:]:
        ax.grid(axis="y")
    for ax, letter, title in zip(axes, "abcd", ("Height", "Strength", "Fit for each width", "Fit of rises within 100 km")):
        panel(ax, letter, title)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, handlelength=2.4, columnspacing=1.5, bbox_to_anchor=(0.5, 0.0))
    fig.subplots_adjust(left=0.075, right=0.99, top=0.95, bottom=0.16, wspace=0.22, hspace=0.42)
    save(fig, "expanded/slope")


DRAW = dict(map=fig_map, records=fig_records, reading=fig_reading, heights=fig_heights, stacks=fig_stacks, sections=fig_sections, step=fig_step, slope=fig_slope, central=fig_central)

if __name__ == "__main__":
    for name in sys.argv[1:] or DRAW:
        DRAW[name]()
