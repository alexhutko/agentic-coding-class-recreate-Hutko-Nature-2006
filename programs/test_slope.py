"""Step or slope? Reflections of boundaries that rise over different widths, at the real earthquakes and stations.

The paper finds two flat reflectors, the northern one 100 km higher. Its supplement says that the jump between them is
only resolved to be less than about 100 km wide. This test asks how wide the rise can be. It uses the earthquakes that
the paper did not use, with reflection points between 92 and 88 W.

1. The reflection from a boundary of any shape is a sum over its points (Kirchhoff integral). Every point sends the
   pulse of S back, late by the travel times of the two legs. The derivative of the sum over time is the reflection.
   For a flat boundary this gives the pulse itself, at the time of a mirror reflection.
2. The boundary has one height in the south and one in the north, and rises evenly over a given width.
   Level sides:  flat on both sides of the rise; the strength changes over the same width as the height.
   Tilted sides: each side may also tilt, by its own amount, within 600 km of the rise, and the strength may change
                 over another width.
3. The synthetic seismograms are read and stacked in strips of latitude like the data, with S as the reference phase.
   The height and the strength of the highest peak are compared with the data.
4. All other settings (heights, strengths, place and direction of the rise, tilt) are chosen for the best fit, for every
   width by itself. So every width is judged at its best.
5. With tilted sides the best sharp step can be a small one on a slope. How high can it be? Steps of at least a given
   height (ABRUPT) within at most 100 km are tested by themselves, with any tilt. The paper found 100 km.

Not in the test: noise, the wave that turns below the boundary, bends of the edge.

  python3 programs/test_slope.py          writes data/slope_test.json (about four minutes)
  python3 programs/test_slope.py check    only the comparison with finite differences, for the step of Supplementary Figure 9
"""
import itertools
import json
import sys

import numba
import numpy as np

from style import HERE
import figures_compare as F
import figures_expanded as E
import figures_region as R
import migrate as M
import process as P
import travel_times as TT
from stations import distance_azimuth

WIDTHS = (0, 100, 200, 300, 400, 500, 600, 800)               # km along the core
MIDDLES, HALF = np.arange(2.25, 11.76, 0.5), 0.75             # strips of latitude (degrees north), 1.5 degrees wide, overlapping
KM = np.arange(110.0, 451.0, 5.0)                             # heights where the peak is looked for, as in the map of heights
LATE = (4.0, 30.0)                                            # s after the mirror reflection: points count less from the first to the second time
STEP, SPAN = 0.1, 60.0                                        # s: sampling and length of the sums over time
AROUND = np.arange(-6, 6.001, STEP)                           # s: part of the S arrival that is used as the pulse
SPACING = 0.4                                                 # degrees between the points of the boundary
RESAMPLES = 200
ABRUPT = (20, 40, 60, 80, 100)                                # km: smallest height of an abrupt step (at most 100 km wide)
LEAST_ERROR = (5.0, 0.015)                                    # smallest error of a height (km) and of a strength (S peak = 1)


@numba.njit(parallel=True, fastmath=True, cache=True)
def _delays(d_source, d_station, event, station, legs, up, mirror, level, step):
    """Seconds between the scattered wave of every point and the mirror reflection, for a flat boundary: (seismogram, point)."""
    out = np.full((len(event), d_source.shape[1]), np.float32(np.inf))
    for k in numba.prange(len(event)):
        for i in range(d_source.shape[1]):
            a, b = d_source[event[k], i] / step, d_station[station[k], i] / step
            ia, ib = int(a), int(b)
            if ia < up.shape[1] - 1 and ib < up.shape[1] - 1:
                time = legs[event[k], level, ia] * (1 - a + ia) + legs[event[k], level, ia + 1] * (a - ia) + up[level, ib] * (1 - b + ib) + up[level, ib + 1] * (b - ib)
                if time > 0:
                    out[k, i] = time - mirror[k, level]
    return out


@numba.njit(parallel=True, fastmath=True, cache=True)
def _sums(near, start, d_source, d_station, event, station, legs, up, mirror, zero, level, strength, step, first, last, dt, bins):
    """Strength of the boundary by delay after S: (seismogram, part of the boundary, time). strength: (part, point).

    near[start[k]:start[k + 1]]: points that can matter for seismogram k.
    """
    columns = up.shape[1]
    out = np.zeros((len(event), strength.shape[0], bins))
    for k in numba.prange(len(event)):
        for i in near[start[k]:start[k + 1]]:
            a, b = d_source[event[k], i] / step, d_station[station[k], i] / step
            ia, ib = int(a), int(b)
            if ia >= columns - 1 or ib >= columns - 1:
                continue
            fa, fb, z = a - ia, b - ib, int(level[i])
            fz, time, flat = level[i] - z, 0.0, 0.0
            for q, w in ((z, 1 - fz), (z + 1, fz)):
                time += w * (legs[event[k], q, ia] * (1 - fa) + legs[event[k], q, ia + 1] * fa + up[q, ib] * (1 - fb) + up[q, ib + 1] * fb)
                flat += w * mirror[k, q]
            late = time - flat
            if not time > 0 or late > last:
                continue
            count = 1.0 if late < first else 0.5 + 0.5 * np.cos(np.pi * (late - first) / (last - first))
            x = (time - zero[k]) / dt
            j = int(x)
            if j < 0 or j >= bins - 1:
                continue
            for m in range(strength.shape[0]):
                out[k, m, j] += strength[m, i] * count * (1 - x + j)
                out[k, m, j + 1] += strength[m, i] * count * (x - j)
    return out


@numba.njit(parallel=True, fastmath=True, cache=True)
def _read(sums, when, change, dt):
    """Reads the reflection (sums over time, folded with the derivative of the pulse) at the times 'when' after S."""
    half, bins = len(change) // 2, sums.shape[2]
    out = np.zeros((sums.shape[0], sums.shape[1], when.shape[1]))
    for k in numba.prange(sums.shape[0]):
        for h in range(when.shape[1]):
            x = when[k, h] / dt
            j = int(x)
            if x < 0 or j >= bins - 1:
                continue
            f = x - j
            for m in range(sums.shape[1]):
                for i in range(len(change)):
                    n = j + half - i
                    if 0 <= n < bins - 1:
                        out[k, m, h] += change[i] * (sums[k, m, n] * (1 - f) + sums[k, m, n + 1] * f)
    return out


def geometry(rows, lat, lon):
    """What stays the same for all boundaries: travel times to its points, reading times, and the pulse of S."""
    ready = M.prepare(rows, "S", aperture=1e-6)               # its 'latest' is then the time of a mirror reflection
    distance = np.array([r["distance"] for r in rows])
    of_event = [np.flatnonzero(ready["event"] == e) for e in range(len(ready["source"]))]
    depths = [rows[part[0]]["depth"] for part in of_event]
    s, when = np.zeros(len(rows)), np.zeros((len(rows), len(KM)))
    for part, depth, table in zip(of_event, depths, M.tables(depths)):
        s[part] = np.interp(distance[part], M.REACH, table["s"])
        for j, t in enumerate(R.reflection_times(depth, tuple(float(h) for h in KM))):
            when[part, j] = np.interp(distance[part], R.REFLECTION_GRID, t) - s[part]
    # The pulse: mean of all S arrivals, cut off smoothly 6 s from the peak
    t = P.DT * np.arange(len(rows[0]["trace"]))
    pulse = np.mean([np.interp(r["s"] + AROUND, t, r["trace"]) for r in rows], 0) * (0.5 + 0.5 * np.cos(np.pi * AROUND / 6))
    legs, up = (np.nan_to_num(ready[name], nan=-1e9) for name in ("legs", "up"))
    d_source, d_station = (np.array([distance_azimuth(q[0], q[1], lat, lon)[0] for q in ready[name]]) for name in ("source", "station"))
    middle = int(round((TT.EARTH - TT.CORE - 250.0 - M.DEPTHS[0]) / 10.0))
    late = _delays(d_source, d_station, ready["event"], ready["number"], legs, up, ready["latest"], middle, TT.GRID[1]) < 1.5 * LATE[1]      # with a margin for other heights
    return dict(near=np.nonzero(late)[1], start=np.append(0, np.cumsum(late.sum(1))), event=ready["event"], station=ready["number"], mirror=ready["latest"], s=s,
                legs=legs, up=up, d_source=d_source, d_station=d_station,
                area=np.cos(np.radians(lat)), change=np.gradient(pulse, STEP),
                when=np.nan_to_num(when, nan=-1.0))           # s after S; negative where no such reflection exists


def readings(g, height, strength):
    """Readings of the synthetic seismograms: (seismogram, part of the boundary, height of KM).

    height: km above the core at every point of the boundary. strength: (part of the boundary, point).
    """
    level = np.clip((TT.EARTH - TT.CORE - height - M.DEPTHS[0]) / 10.0, 0, len(M.DEPTHS) - 1.001)
    sums = _sums(g["near"], g["start"], g["d_source"], g["d_station"], g["event"], g["station"], g["legs"], g["up"], g["mirror"], g["s"],
                 level, strength * g["area"], TT.GRID[1], *LATE, STEP, int(SPAN / STEP))
    return _read(sums, g["when"], g["change"], STEP)


def stack(v, live, strips):
    """Mean reading (strip, height). live: 1 where the data are read. strips: how often each seismogram counts (strip, seismogram)."""
    count = strips @ live
    return (strips @ np.nan_to_num(v * live)) / np.maximum(count, 1e-9) + np.where(count >= 10, 0, np.nan)


def peaks(c):
    """Height (km) and strength of the highest true maximum in every strip."""
    top = np.full(c.shape, -np.inf)
    inner = c[:, 1:-1]
    top[:, 1:-1] = np.where((inner >= c[:, :-2]) & (inner > c[:, 2:]) & np.isfinite(c[:, :-2] + c[:, 2:]), inner, -np.inf)
    k = np.argmax(top, 1)
    best = top[np.arange(len(c)), k]
    return np.where(np.isfinite(best), KM[k], np.nan), np.where(np.isfinite(best), best, np.nan)


def compare(seen, made, error):
    """Mean square difference in units of the errors: (heights with strengths, heights alone). A missing peak counts as 3 errors."""
    one, two = (np.minimum(np.nan_to_num(np.abs(a - b) / e, nan=3.0), 6.0) ** 2 for a, b, e in zip(seen, made, error))
    return float((one.mean() + two.mean()) / 2), float(one.mean())


def boundary(north, east, width, place, azimuth, low, high, tilt_south, tilt_north, fade):
    """Height of the boundary (km), and strength of its southern and its northern part, at points north and east (km) of the step.

    width: km over which it rises. place: km from the step of the paper to the middle of the rise. azimuth: direction of
    the rise, degrees from north. low, high: heights south and north of the middle of the rise. tilt_south, tilt_north: km
    per 100 km on each side, positive if the boundary rises northward.
    fade: km over which the strength changes from the southern to the northern value.
    """
    x = north * np.cos(np.radians(azimuth)) + east * np.sin(np.radians(azimuth)) - place
    rise, change = (np.clip(x / w + 0.5, 0, 1) if w else (x > 0).astype(float) for w in (width, fade))
    return low + (high - low) * rise + (tilt_south * np.clip(x, -600, 0) + tilt_north * np.clip(x, 0, 600)) / 100, np.array([1 - change, change])


def search(kind, misfit, known, widths=WIDTHS, least=0):
    """The best settings of every width: {width: (misfit, settings)}.

    Settings that can replace each other (place and direction, height and tilt of a side) are changed together, one
    group after the other, until nothing improves: first every second value, then only the neighbors of the best one.
    Every width starts from two places. Then it starts again from the best boundary of the next width and from the
    best one tried so far (known), until no width improves any more.
    least: smallest difference between the northern and the southern height (km).
    """
    fit = lambda x: misfit(x)[0] if x["high"] - x["low"] >= least else np.inf
    tilts = [0] if kind == "level" else list(range(-16, 21, 4))
    groups = [dict(place=list(range(-300, 301, 50)), azimuth=[-60, -40, -20, 0, 20, 40]), dict(low=list(range(195, 256, 10)), tilt_south=tilts), dict(high=list(range(265, 336, 10)), tilt_north=tilts)]

    def descend(now, width, rounds):
        now = now | dict(width=width) | (dict(fade=width) if kind == "level" else {})
        fades = dict(fade=[width] if kind == "level" else list(range(0, 601, 100)))
        for every_second in rounds:
            before = None
            while now != before:
                before = dict(now)
                for group in groups + [fades]:
                    choices = [v[::2] if every_second else v[max(v.index(now[name]) - 1, 0):v.index(now[name]) + 2] for name, v in group.items()]
                    now = min([now] + [now | dict(zip(group, choice)) for choice in itertools.product(*choices)], key=fit)
        return fit(now), now

    first = dict(azimuth=-20, low=225, high=max(305, 225 + least), tilt_south=0, tilt_north=0, fade=300)
    found = {width: min((descend(first | dict(place=x), width, (True, False)) for x in (-150, 0)), key=lambda f: f[0]) for width in widths}
    better = True
    while better:
        better = False
        for k, width in enumerate(widths):
            tried = [x for x in map(dict, known) if x["width"] == width and x["high"] - x["low"] >= least and (kind != "level" or x["fade"] == width and x["tilt_south"] == x["tilt_north"] == 0)]
            for start in [found[w][1] for w in widths[max(k - 1, 0):k + 2] if w != width] + [min(tried, key=fit)]:
                result = descend(start, width, (False,))
                if result[0] < found[width][0] - 1e-9:
                    found[width], better = result, True
    return found


def check():
    """The same sums against finite differences, for the step from 170 to 270 km of Supplementary Figure 9, a ring around the source.

    As the distance grows, the reflection point passes the step, and the highest peak changes from one height to the other.
    Returns the distance where it does, and the largest difference in height elsewhere.
    """
    z = np.load(R.RAW.parent / "processed/synthetic/step_Central.npz")
    depth, step_at = round(float(z["depth"]), 1), float(z["step_at"])
    keep = np.flatnonzero((z["distance"] >= 64) & (z["distance"] <= 80.01))[::5]
    x, traces = z["distance"][keep], z["deconvolved"][keep]
    t, table = P.DT * np.arange(traces.shape[1]) - P.BEFORE, M.tables([depth])[0]
    scs = P.BEFORE + np.interp(x, M.REACH, table["scs"] - table["s"])
    rows = [dict(event="", elat=0.0, elon=0.0, depth=depth, lat=0.0, lon=float(d), distance=float(d), trace=y, s=P.BEFORE, scs=float(c))
            for d, y, c in zip(x, traces, scs)]                            # source at 0 N, 0 E, stations along the equator
    lat, lon = (q.ravel() for q in np.meshgrid(np.arange(-20, 20.01, SPACING), np.arange(5, 80.01, SPACING), indexing="ij"))
    g = geometry(rows, lat, lon)
    away = np.where(np.abs(g["when"]) > 3.5, 1.0, np.nan)                  # not where S is
    v = {"finite differences": np.array([np.interp(w, t, y) for w, y in zip(g["when"], traces)]),
         "sums": readings(g, np.where(g["d_source"][0] < step_at, 170.0, 270.0), np.ones((1, len(lat))))[:, 0]}
    heights = {name: peaks(q * away)[0] for name, q in v.items()}
    out = {name: float(x[np.flatnonzero(h > 220)[0]]) for name, h in heights.items()}
    same = (heights["sums"] > 220) == (heights["finite differences"] > 220)
    out["largest difference in height (km)"] = float(np.abs(heights["sums"] - heights["finite differences"])[same].max())
    print("check with a step: distance (degrees) where the highest peak moves to the upper side, and heights:", out, flush=True)
    return out


def main():
    # The data: readings of the seismograms at the times of flat reflectors, in strips of latitude
    paper = set(F.NUMBER.values())
    rows = [r for r in E.data() if r["event"] not in paper and -92 <= r["bounce"][1] <= -88 and MIDDLES[0] - HALF <= r["bounce"][0] < MIDDLES[-1] + HALF]
    latitude = np.array([r["bounce"][0] for r in rows])
    strips = np.array([np.abs(latitude - m) < HALF for m in MIDDLES], float)
    observed = R.reflection_amplitudes(E.without_tail(rows), "S", KM, later=E.CLEAR)             # not disturbed by S
    live = np.isfinite(observed).astype(float)
    random, count = np.random.default_rng(1), len(rows)
    draws = [strips * np.bincount(random.integers(0, count, count), minlength=count) for _ in range(RESAMPLES)]
    seen = peaks(stack(observed, live, strips))
    many = [peaks(stack(observed, live, w)) for w in draws]
    error = [np.maximum(np.nanstd([m[i] for m in many], 0), LEAST_ERROR[i]) for i in (0, 1)]
    print("seismograms:", count, "| in the strips:", strips.sum(1).astype(int).tolist())
    print("heights:  ", seen[0].astype(int).tolist(), "\nerrors:   ", error[0].round().astype(int).tolist(), "\nstrengths:", seen[1].round(2).tolist(), flush=True)

    # Points of the boundary, and their distance from the step of the paper (690 km along its line A-A')
    lat, lon = (q.ravel() for q in np.meshgrid(np.arange(-14, 28.01, SPACING), np.arange(-114, -65.99, SPACING), indexing="ij"))
    line_lat, line_lon, far = M.great_circle(*M.PROFILES["A"][0], *M.PROFILES["A"][1])
    k = int(np.argmin(np.abs(far * M.KM_PER_DEGREE - 690)))
    north, east = (lat - line_lat[k]) * M.KM_PER_DEGREE, (lon - line_lon[k]) * M.KM_PER_DEGREE * np.cos(np.radians(line_lat[k]))
    g = geometry(rows, lat, lon)
    flat = readings(g, np.full(len(lat), 250.0), np.ones((1, len(lat))))[:, 0]
    full = np.where((KM > 200) & (KM < 300), flat, -np.inf).max(1)[:, None, None]      # reading of a flat boundary of strength one

    out = dict(widths_km=list(WIDTHS), latitudes=MIDDLES.tolist(), seismograms=strips.sum(1).astype(int).tolist(), total=count, heights=seen[0].tolist(), strengths=seen[1].round(4).tolist(),
               range_95={name: np.nanpercentile([m[i] for m in many], [2.5, 97.5], 0).round(4).tolist() for i, name in enumerate(("heights", "strengths"))}, check=check())
    known = {}

    def misfit(settings):
        """(misfit of heights and strengths, of heights alone, strength in the south, in the north), for the best strengths."""
        key = tuple(sorted(settings.items()))
        if key not in known:
            v = readings(g, *boundary(north, east, **settings)) / full
            south, other = stack(v[:, 0], live, strips), stack(v[:, 1], live, strips)
            known[key] = min((*compare(seen, peaks(a * south + b * other), error), float(a), float(b)) for a in np.arange(0.15, 0.51, 0.05) for b in np.arange(0.06, 0.19, 0.02))
        return known[key]

    for kind in ("level", "tilted"):
        models, made = {}, {}
        for width, (_, x) in sorted(search(kind, misfit, known).items()):
            both, heights, a, b = misfit(x)
            v = readings(g, *boundary(north, east, **x)) / full
            made[width] = a * v[:, 0] + b * v[:, 1]
            top = peaks(stack(made[width], live, strips))
            models[str(width)] = {name: float(value) for name, value in x.items()} | dict(misfit=both, misfit_heights=heights, south=a, north=b, heights=top[0].tolist(), strengths=top[1].round(4).tolist())
            print(f"{kind}, rise over {width:4d} km: misfit {both:.2f} (heights {heights:.2f}), middle at {x['place']:+d} km, direction {x['azimuth']:+d}, heights {x['low']} and {x['high']} km, "
                  f"tilts {x['tilt_south']} and {x['tilt_north']}, strength changes over {x['fade']} km, strengths {a:.2f} and {b:.2f}", flush=True)
        # Which width fits best when the seismograms are drawn at random?
        winners = [min(made, key=lambda width: compare(m, peaks(stack(made[width], live, w)), error)[0]) for w, m in zip(draws, many)]
        share = {str(width): float(np.mean(np.array(winners) == width)) for width in WIDTHS}
        limits = np.percentile(winners, [2.5, 97.5]).tolist()
        print(kind, "share of random resamplings in which each width fits best:", share, "| 95% range (km):", limits, flush=True)
        out[kind] = dict(share=share, range_95_km=limits, models=models)
    models, made = {}, {}
    for least in ABRUPT:
        _, x = min(search("tilted", misfit, known, (0, 100), least).values(), key=lambda f: f[0])
        both, heights, a, b = misfit(x)
        v = readings(g, *boundary(north, east, **x)) / full
        made[least] = a * v[:, 0] + b * v[:, 1]
        top = peaks(stack(made[least], live, strips))
        models[str(least)] = {name: float(value) for name, value in x.items()} | dict(misfit=both, misfit_heights=heights, south=a, north=b, heights=top[0].tolist(), strengths=top[1].round(4).tolist())
        print(f"abrupt step of at least {least:3d} km: misfit {both:.2f} (heights {heights:.2f}), width {x['width']} km, middle at {x['place']:+d} km, heights {x['low']} and {x['high']} km, "
              f"tilts {x['tilt_south']} and {x['tilt_north']}, strength changes over {x['fade']} km, strengths {a:.2f} and {b:.2f}", flush=True)
    winners = [min(made, key=lambda least: compare(m, peaks(stack(made[least], live, w)), error)[0]) for w, m in zip(draws, many)]
    share = {str(least): float(np.mean(np.array(winners) == least)) for least in ABRUPT}
    print("abrupt: share of random resamplings in which each height fits best:", share)
    out["abrupt"] = dict(share=share, models=models)
    (HERE / "data/slope_test.json").write_text(json.dumps(out, indent=1).replace("NaN", "null"))
    print("slope test ready")


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check()
    else:
        main()
