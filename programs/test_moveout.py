"""Reflector, or something that follows S at a fixed delay? A test of every place on the world map.

  python3 programs/test_moveout.py           data/moveout_places.csv, data/test_moveout.json, figures/world/moveout (about 4 minutes)
  python3 programs/test_moveout.py sections  only the cross-sections: data/moveout_sections.json (strips on top of them) and the control
                                             images figures/expanded/control and figures/world/control
  python3 programs/test_moveout.py step      only the two sides of the step beneath the Cocos plate: data/moveout_step.json, figures/expanded/step_moveout
  python3 programs/test_moveout.py figure    only the figures, from the stored results

Why. The tail of S, echoes beneath the station and sidelobes of the deconvolution follow S (or ScS) at a fixed delay. A reflection
from the top of D" does not: its delay is a nearly fixed share of the time between S and ScS, which grows from about 5 s at 85 degrees
to 65 s at 65 degrees. A stack over many distances should therefore keep the reflection and lose the rest. Whether it does is tested here.

How. At each place the reading times are mixed: every seismogram is read at the delays that belong to the distance of another
seismogram of the same place, drawn at random. A true reflection then falls apart. Anything with a fixed delay after the reference
phase stays as it was, because the same set of delays is used, only by other seismograms.

  1. Share kept   = amplitude of the peak with mixed times, divided by its amplitude with the right times. Near 0 for a clear reflector,
                    near 1 for something with a fixed delay. It is also near 1 where all stations have the same distance: there the
                    test cannot tell.
  2. Confirmed    = with the right times the peak is higher than in at least 95 of 100 mixed stacks.
  3. False alarms = the rules of the map (figures_expanded.reflector) are applied to the mixed stacks. The number of places that pass
                    tells how often the tail of S and the noise pass for a reflector.

ScS itself is muted in the readings above 90 km, in the mixed stacks and in those with the right times.
"""
import csv
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

import figures_compare as F
import figures_expanded as X
import figures_region as R
import figures_world as W
import migrate as M
import process as P
import step_height as H
from style import HERE, INK, SOFT, WIDTH, panel, plt, save

MIXED = 100                       # mixed stacks for each place
ALARMS = 4                        # of these, the number to which the complete rules of the map are applied
ABOVE = X.KM >= 90                # km: heights that are read with mixed times; below, ScS sets the scale of the stack
CONFIRMED = 0.95
RED, BLUE, CALCULATED = "#c22f1f", "#1f6fd0", "#8e44ad"
# Places of the example stacks: name, region (its best covered place) or latitude and longitude
EXAMPLES = (("Cocos\u2013Caribbean", "Cocos\u2013Caribbean"), ("Siberia", "Siberia"), ("Red band, central Pacific", (18.0, -160.5)))
MODELS = dict(south="south210", north="north310")          # layered models with reflectors near the true heights (step_height.py)
AFTER = np.arange(-6, 32.01, 0.2)                          # s after S: averaged seismograms of both sides of the step
GAPS = np.arange(8, 27, 2)                                 # s between S and ScS: centers of the averages
SCALE = 3.5                                                # their size in the figure: s on the vertical axis for the S peak
STATE = {}


def delays(rows, reference):
    """Delay (s) after the reference phase of a flat reflection from each height, for the distance and depth of each seismogram."""
    out = np.full((len(rows), len(X.KM)), np.nan, np.float32)
    by = {}
    for k, r in enumerate(rows):
        by.setdefault(r["depth"], []).append(k)
    names = list(by)
    for depth, table in zip(names, M.tables(names, 16)):
        distance = np.array([rows[k]["distance"] for k in by[depth]])
        zero = np.interp(distance, M.REACH, table["s" if reference == "S" else "scs"])
        for j, times in enumerate(R.reflection_times(depth, tuple(float(h) for h in X.KM))):
            out[by[depth], j] = np.interp(distance, R.REFLECTION_GRID, times) - zero
    return out


def read(which, near, delay, start, first=None):
    """Amplitudes of the seismograms near a place at start + delay (seismograms, heights); nan where muted, outside, or earlier than first."""
    traces, live = STATE[which]
    n = np.round((start[:, None] + delay) / P.DT)
    ok = np.isfinite(n) & (n > 0) & (n < traces.shape[1])
    if first is not None:
        ok &= start[:, None] + delay >= first[:, None]
    m = np.where(ok, n, 0).astype(int)
    row = np.broadcast_to(near[:, None], m.shape)
    return np.where(ok & (live[row, m] > 0), traces[row, m], np.nan).astype(np.float32)


def one_place(job):
    i, lat, lon = job
    near, random, out = X.nearby(lat, lon), np.random.default_rng(i), {}
    if X.one_place(job) is None:                                   # not enough earthquakes: not on the map
        return None
    s = STATE["s"][near]
    out["spread"] = float(np.std(STATE["scs"][near] - s))          # s: how different the times between S and ScS are
    for ref in ("ScS", "S"):
        start, delay = STATE["scs" if ref == "ScS" else "s"][near], STATE[ref][near]
        plain, clear = X.flat(ref)[near], X.flat(ref, clear=True)[near]
        right = np.where(ABOVE, read("plain", near, delay, start), plain)
        c, k = X.curve(right), X.highest(X.curve(plain))
        if k is None or not np.isfinite(c[k]):
            continue
        window = np.abs(X.KM - X.KM[k]) <= 30
        window &= ABOVE
        top, high, alarms = np.nanmax(c[window]), [], []
        for n in range(MIXED):
            mixed = delay[random.permutation(len(near))]
            v = np.where(ABOVE, read("plain", near, mixed, start), plain)
            peak = X.curve(v)[window]
            high.append(np.nanmax(peak) if np.isfinite(peak).any() else np.nan)
            if n < ALARMS:
                w = np.where(ABOVE, read("clear", near, mixed, start, s + X.CLEAR), clear)
                q = X.reflector(v, random, w)
                alarms.append(bool(q and q["found"]))
        high = np.array(high)
        out[ref] = dict(height=float(X.KM[k]), amplitude=float(top), mixed=float(np.nanmean(high)), below=float(np.mean(high < top)), alarms=float(np.mean(alarms)))
    return i, lat, lon, len(near), out


def reflection_keeps(delay, traces, scs, random):
    """Share of its amplitude that a true reflection would keep with mixed times.

    Its pulse is taken to be the mean pulse of ScS. A seismogram read at the delay of another one misses the pulse by the difference of the
    two delays. Near 1: all stations have nearly the same distance, and the test cannot tell a reflection from the tail of S.
    """
    lag, t = np.arange(-15, 15.01, P.DT), P.DT * np.arange(traces.shape[1])
    some = random.permutation(len(traces))[:250]
    pulse = np.mean([np.interp(scs[k] + lag, t, traces[k]) for k in some], 0)
    pulse = np.where(np.abs(lag) < 8, pulse / pulse[np.abs(lag) < 1.5].max(), 0)
    at = delay[np.isfinite(delay)]
    return float(np.mean([np.interp(at[random.permutation(len(at))] - at, lag, pulse, 0, 0).mean() for _ in range(30)]))


def column(job):
    """Test at one point of a cross-section: stacks with the right and with mixed times (% of S), and the share that stays.

    share    = mixed stack divided by the right one at the strongest amplitude 110-450 km above the core (mean within 15 km of it):
               near 0 for a reflection, near 1 for the tail of S.
    expected = the same for a true reflection from that height with the pulse of ScS, at the distances of these seismograms.
               Near 1 where all stations have nearly the same distance: there the test cannot tell.
    """
    lat, lon = job
    near, random = X.nearby(lat, lon), np.random.default_rng(1)
    if len(near) < X.LEAST:
        return None
    start, delay = STATE["s"][near], STATE["S"][near]
    mean = lambda v: np.where(np.isfinite(v).sum(0) >= 10, np.nansum(v, 0) / np.maximum(np.isfinite(v).sum(0), 1), np.nan)
    right = mean(read("plain", near, delay, start))
    mixed = np.nanmean([mean(read("plain", near, delay[random.permutation(len(near))], start)) for _ in range(30)], 0)
    inside = (X.KM > X.WINDOW[0]) & (X.KM < X.WINDOW[1]) & np.isfinite(right) & np.isfinite(mixed)
    if inside.sum() < 10:
        return None
    k = np.flatnonzero(inside)[np.argmax(right[inside])]
    level = np.abs(X.KM - X.KM[k]) <= 15
    some = near[random.permutation(len(near))[:250]]
    expected = reflection_keeps(delay[:, k], STATE["unmuted"][some], STATE["scs"][some], random)
    return float(np.nanmean(mixed[level]) / np.nanmean(right[level])), expected, len(near), 100 * float(right[k]), 100 * right[ABOVE], 100 * mixed[ABOVE]


def along_sections(pool):
    """The test every 30 km along each cross-section of the figures expanded/sections and world/sections."""
    lines = {name: (*ends, region) for region, (_, two) in X.REGIONS.items() for name, ends in two.items()}
    path = HERE / "data/world_sections.json"
    if path.is_file():
        lines |= {q["name"]: (q["start"], q["end"], q["region"]) for q in json.loads(path.read_text())}
    out, images = {}, dict(heights=X.KM[ABOVE])
    for name, (a, b, region) in lines.items():
        lat, lon, d = M.great_circle(*a, *b, step=0.5)
        done = pool.map(column, list(zip(lat, lon)), chunksize=1)
        empty = np.full(ABOVE.sum(), np.nan)
        images[f"{name}_km"] = d * M.KM_PER_DEGREE
        images[f"{name}_right"], images[f"{name}_mixed"] = (np.array([q[k] if q else empty for q in done], np.float16) for k in (4, 5))
        part = [(x * M.KM_PER_DEGREE, *q[:4]) for x, q in zip(d, done) if q]
        out[name] = dict(region=region, start=list(map(float, a)), end=list(map(float, b)), km=[round(q[0]) for q in part], share_kept=[round(q[1], 2) for q in part], reflection_would_keep=[round(q[2], 2) for q in part],
                         seismograms=[q[3] for q in part], strongest_percent_of_S=[round(q[4], 1) for q in part])
        print(f"  section {name:4s} median share kept {np.median(out[name]['share_kept']):.2f}, a reflection would keep {np.median(out[name]['reflection_would_keep']):.2f}")
    (HERE / "data/moveout_sections.json").write_text(json.dumps(out, indent=1))
    np.savez_compressed(HERE / "data/control_sections.npz", **images)


def both_sides():
    """The test on both sides of the step beneath the Cocos plate (boxes of step_height.py), for the paper's earthquakes and for all others."""
    paper = set(F.NUMBER.values())
    sets = {"paper": [r for r in M.load_traces("original", F.EVENTS) if R.inside(r)], "newer": [r for r in X.data() if r["event"] not in paper]}
    sets["calculated"] = sets["newer"]
    out, pulses = dict(heights=X.KM.tolist()), X.all_pulses()
    for label, rows in sets.items():
        for side in H.BOXES:
            part, random = H.in_box(rows, side), np.random.default_rng(1)
            if label == "calculated":                       # not data: seismograms of the layered model of this side, at the stations of the newer earthquakes
                part = H.synthetic_rows(MODELS[side], side, part)
            if label == "newer":                            # the traces that divided these seismograms: mean, and range of 80% of them
                traces = np.array([pulses[r["group"], r["highpass"]] for r in part])
                at = lambda v: np.interp(AFTER, P.DT * np.arange(len(v)) - P.BEFORE, v).round(3).tolist()
                out[f"pulse {side}"] = dict(mean=at(traces.mean(0)), low=at(np.percentile(traces, 10, 0)), high=at(np.percentile(traces, 90, 0)))
            ready = M.prepare(part, "S", hide_scs=True)
            STATE["step"], near = (ready["traces"], ready["live"]), np.arange(len(part))
            for ref in ("S", "ScS"):
                start, delay, plain = np.array([r["s" if ref == "S" else "scs"] for r in part]), delays(part, ref), R.reflection_amplitudes(part, ref, X.KM)
                right = X.curve(np.where(ABOVE, read("step", near, delay, start), plain))
                mixed = np.array([X.curve(np.where(ABOVE, read("step", near, delay[random.permutation(len(part))], start), plain)) for _ in range(MIXED)])
                k = X.highest(X.curve(plain))
                close = np.abs(X.KM - X.KM[k]) <= 15
                keeps = reflection_keeps(delay[:, k], np.array([r["trace"] for r in part]), np.array([r["scs"] for r in part]), random)
                top, peaks = float(np.nanmean(right[close])), np.nanmean(mixed[:, close], 1)
                low, high = np.nanpercentile(mixed, [2.5, 97.5], 0)
                clean = lambda v: [None if not np.isfinite(x) else round(float(x), 4) for x in v]
                out[f"{label} {side} {ref}"] = dict(seismograms=len(part), earthquakes=len({r["event"] for r in part}), height=float(X.KM[k]), amplitude=round(top, 3), mixed=round(float(np.mean(peaks)), 3),
                                                    share_kept=round(float(np.mean(peaks)) / top, 2), reflection_would_keep=round(keeps, 2), higher_than_mixed=round(float(np.mean(peaks < top)), 2),
                                                    right=clean(right), mean=clean(np.nanmean(mixed, 0)), low=clean(low), high=clean(high))
                q = out[f"{label} {side} {ref}"]
                print(f"  {label:6s} {side:6s} {ref:4s} {q['seismograms']:5d} seismograms, {q['height']:.0f} km: {q['amplitude']:.2f} of ScS, mixed {q['mixed']:.2f}, share {q['share_kept']:.2f}, a reflection would keep {q['reflection_would_keep']:.2f}, higher than {100 * q['higher_than_mixed']:.0f}% of the mixed stacks")
            if label != "paper":
                out[f"averages {label} {side}"] = averages(part, out[f"newer {side} S"]["height"] if label == "newer" else None)
    (HERE / "data/moveout_step.json").write_text(json.dumps(out))


def two_curves(ax, heights, q, mean="mean"):
    """Stack with the right times (black) and with mixed times (red, with the 95% range) in one panel."""
    use = (heights >= 90) & (heights <= 500)
    curve = {k: np.array([np.nan if v is None else v for v in q[k]])[use] for k in ("right", mean, "low", "high")}
    ax.fill_between(heights[use], curve["low"], curve["high"], color=RED, alpha=0.2, lw=0)
    ax.plot(heights[use], curve[mean], color=RED, lw=1.1, label="mixed times")
    ax.plot(heights[use], curve["right"], color=INK, lw=1.3, label="right times")
    ax.axhline(0, color=SOFT, lw=0.5)
    ax.set_xlim(90, 500)


def averages(part, height=None):
    """Mean seismograms after S in steps of 2 s of the time between S and ScS, their 95% ranges, and the time of a reflection from a height."""
    gap = np.array([r["scs"] - r["s"] for r in part])
    after = np.array([np.interp(AFTER, P.DT * np.arange(len(r["trace"])) - r["s"], r["trace"]) for r in part])
    when = delays(part, "S")[:, X.KM == height][:, 0] if height else None
    out = []
    for g in GAPS:
        k = np.abs(gap - g) <= 1
        if k.sum() >= 15:
            mean, error = after[k].mean(0), 1.96 * after[k].std(0) / np.sqrt(k.sum())
            out.append(dict(gap=float(gap[k].mean()), seismograms=int(k.sum()), mean=mean.round(3).tolist(), error=error.round(3).tolist(), reflection=round(float(np.nanmedian(when[k])), 2) if height and np.isfinite(when[k]).any() else None))
    return out


def step_figure():
    """Both sides of the step: averaged seismograms, in which a reflection moves with ScS, and stacks with right and with mixed times."""
    d = json.loads((HERE / "data/moveout_step.json").read_text())
    heights = np.array(d["heights"])
    fig = plt.figure(figsize=(WIDTH, 6.6))
    for n, side in enumerate(("south", "north")):
        ax = fig.add_axes([0.075 + 0.47 * n, 0.44, 0.44, 0.53])
        for label, color in (("calculated", CALCULATED), ("newer", INK)):
            for q in d[f"averages {label} {side}"]:
                y = q["gap"] - SCALE * np.array(q["mean"])
                if label == "newer":
                    e = SCALE * np.array(q["error"])
                    ax.fill_between(AFTER, y - e, y + e, color="#c9c9c5", lw=0, zorder=2)
                    ax.text(31.5, q["gap"] - 0.3, f"{q['seismograms']}", fontsize=6.3, ha="right", va="bottom", color=INK)
                ax.plot(AFTER, y, color=color, lw=1.2 if label == "newer" else 0.8, zorder=3 if label == "newer" else 2.5)
        line = [(q["reflection"], q["gap"]) for q in d[f"averages newer {side}"] if q["reflection"] is not None]
        ax.plot(*zip(*line), color=BLUE, lw=1.1, ls=(0, (4, 2)), zorder=4)
        ax.plot([5, 28], [5, 28], color=SOFT, lw=0.8, ls=(0, (1, 1.5)), zorder=1)
        height = d[f"newer {side} S"]["height"]
        ax.text(line[-1][0], line[-1][1] + 0.35, f"{height:.0f} km", color=BLUE, fontsize=7, ha="center", va="top")
        ax.text(28.4, 28.0, "ScS", color=SOFT, fontsize=7, ha="left", va="center")
        if n == 0:
            for name, color, y in (("data", INK, 26.4), ("calculated, not data", CALCULATED, 27.4)):
                ax.plot([-4.8, -2.3], [y, y], color=color, lw=1.2)
                ax.text(-1.6, y, name, fontsize=7, va="center")
        ax.set_xlim(-6, 32)
        q, base = d.get(f"pulse {side}"), 30.7                 # at the bottom: the mean of the traces that divided the seismograms
        if q:
            ax.fill_between(AFTER, *(base - 0.5 * SCALE * np.array(q[k]) for k in ("low", "high")), color="#b9dccd", lw=0)
            ax.plot(AFTER, base - 0.5 * SCALE * np.array(q["mean"]), color=F.PULSE, lw=1.1)
            ax.text(31.5, base - 0.35, "trace used for the deconvolution", fontsize=6.3, ha="right", va="bottom", color=F.PULSE)
        ax.set_yticks([5, 10, 15, 20, 25])
        ax.set_ylim(31.3, 3.2)
        ax.set_xlabel("Time after S (s)")
        if n == 0:
            ax.set_ylabel("Time between S and ScS (s)")
        else:
            ax.tick_params(labelleft=False)
        panel(ax, "ab"[n], ("South" if side == "south" else "North") + " of the step, newer earthquakes")
    for n, (label, side, title) in enumerate((("paper", "south", "Paper's, south"), ("paper", "north", "Paper's, north"), ("newer", "south", "Newer, south"), ("newer", "north", "Newer, north"))):
        q = d[f"{label} {side} S"]
        ax = fig.add_axes([0.075 + 0.235 * n, 0.075, 0.205, 0.25])
        two_curves(ax, heights, q)
        ax.set_ylim(-0.45, 1.6)
        k = int(np.argmin(np.abs(heights - q["height"])))
        ax.plot(q["height"], q["right"][k] + 0.08, "v", ms=4, color=INK)
        ax.text(q["height"], q["right"][k] + 0.16, f"{q['height']:.0f} km", ha="center", fontsize=6.8)
        ax.tick_params(labelleft=n == 0)
        if n == 0:
            ax.set_ylabel("Mean amplitude (ScS = 1)")
        ax.set_xlabel("Height above the core (km)")
        if n == 1:
            ax.legend(loc="upper right")
        panel(ax, "cdef"[n], f"{title} ({q['seismograms']:,})")
    save(fig, "expanded/step_moveout")


def control(where):
    """Control images: each section with the right times (left) and with mixed times (right). A reflector is only in the left one.

    All panels have the same scale. Short sections stand side by side.
    """
    images, norm = np.load(HERE / "data/control_sections.npz"), X.section_norm()
    if where == "expanded":
        names = [(name, f"{name}\u2013{name}\u2032", region) for region, (_, two) in X.REGIONS.items() for name in two]
    else:
        names = [(q["name"], q["name"], q["region"]) for q in json.loads((HERE / "data/world_sections.json").read_text())]
    inch_per_km, room, gap, row, tall = 2.86 / 2450, 5.95, 0.17, 0.98, 490 * 2.86 / 2450
    slots, used = [], [0.0]
    for name, _, _ in names:
        width = max(images[f"{name}_km"][-1] * inch_per_km, 1.0)
        if used[-1] and used[-1] + 2 * width + gap > room:
            used.append(0.0)
        slots.append((len(used) - 1, used[-1], width))
        used[-1] += 2 * width + gap + 0.3
    high = row * len(used) + 0.42
    fig, letter = plt.figure(figsize=(WIDTH, high)), iter("abcdefghijklmnopqrstuvwxyz")
    for (name, label, region), (line, left, width) in zip(names, slots):
        km = images[f"{name}_km"]
        for side, part in enumerate(("right", "mixed")):
            q = fig.add_axes([(0.52 + left + (width + gap) * side) / WIDTH, 1 - (0.25 + row * line + tall) / high, width / WIDTH, tall / high])
            q.set_facecolor("#e4e4e1")
            im = q.pcolormesh(km, images["heights"], images[f"{name}_{part}"].astype(float).T, cmap=X.STACK_COLORS, norm=norm, shading="nearest", rasterized=True)
            q.set_xlim(0, width / inch_per_km)
            q.set_ylim(90, 580)
            q.set_xticks(np.arange(0, width / inch_per_km, 400))
            q.set_yticks([200, 400])
            q.tick_params(labelleft=side == 0 and left == 0)
            if side == 0 and left == 0:
                q.set_ylabel("Height (km)")
            if line == len(used) - 1 and side == 0 and left == 0:
                q.set_xlabel("Distance (km)")
            title = f"{label}, {part} times" if width < 2.1 else f"{label}, {region}: {part} times"
            panel(q, next(letter), title)
    R.bars(fig, im, [6.62 / WIDTH, 0.45 / high, 0.09 / WIDTH, (high - 0.75) / high], "Mean amplitude (% of S)", X.MEAN_TICKS)
    save(fig, f"{where}/control")


def example(lat, lon, radius=X.RADIUS):
    """Stacks at one place with S as reference: right times, and mean and 95% range of the mixed ones."""
    near, random = X.nearby(lat, lon, radius), np.random.default_rng(1)
    start, delay, plain = STATE["s"][near], STATE["S"][near], X.flat("S")[near]
    right = X.curve(np.where(ABOVE, read("plain", near, delay, start), plain))
    mixed = np.array([X.curve(np.where(ABOVE, read("plain", near, delay[random.permutation(len(near))], start), plain)) for _ in range(MIXED)])
    clean = lambda x: [None if not np.isfinite(v) else round(float(v), 4) for v in x]
    low, high = np.nanpercentile(mixed, [2.5, 97.5], 0)
    return dict(lat=round(float(lat), 1), lon=round((float(lon) + 180) % 360 - 180, 1), seismograms=len(near), right=clean(right), mixed=clean(np.nanmean(mixed, 0)), low=clean(low), high=clean(high))


def figure():
    """Three example stacks with right and mixed times, the share kept at every place, and the number of places that pass."""
    d = json.loads((HERE / "data/test_moveout.json").read_text())
    table = list(csv.DictReader(open(HERE / "data/moveout_places.csv")))
    fig = plt.figure(figsize=(WIDTH, 4.6))
    for n, (name, q) in enumerate(d["examples"].items()):
        ax = fig.add_axes([0.075 + 0.32 * n, 0.6, 0.275, 0.31])
        two_curves(ax, X.KM, q, "mixed")
        ax.set_ylim(-0.35, 1.55)
        ax.set_xlabel("Height above the core (km)")
        if n == 0:
            ax.set_ylabel("Mean amplitude (ScS = 1)")
            ax.legend(loc="upper left")
        panel(ax, "abc"[n], f"{name} ({q['seismograms']:,})")
    ax = fig.add_axes([0.075, 0.1, 0.45, 0.36])
    for found, color, size, label in ((False, "#a9a9a4", 5, "no reflector"), (True, BLUE, 7, "reflector")):
        part = [t for t in table if (t["S_found"] == "True") == found and t["S_share_kept"] != ""]
        ax.scatter([float(t["spread_of_ScS_minus_S"]) for t in part], np.clip([float(t["S_share_kept"]) for t in part], -0.2, 1.4), s=size, color=color, lw=0, alpha=0.75, label=f"{label} ({len(part):,} places)")
    ax.axhline(1, color=SOFT, lw=0.6, ls=(0, (4, 2)))
    ax.set_ylim(-0.25, 1.85)
    ax.set_xlabel("Spread of the times between S and ScS (standard deviation, s)")
    ax.set_ylabel("Share kept with mixed times")
    ax.legend(loc="upper right", handletextpad=0.2, markerscale=2.2)
    panel(ax, "d", "Every place, S as reference")
    ax = fig.add_axes([0.66, 0.1, 0.325, 0.36])
    for n, ref in enumerate(("S", "ScS")):
        q = d["all"][ref]
        for k, (value, color) in enumerate(((q["found"], INK), (q["false_alarms"], RED))):
            ax.barh(n + 0.19 * (2 * k - 1), value, 0.34, color=color)
            ax.text(value + 8, n + 0.19 * (2 * k - 1), f"{value:.0f} with {'right' if k == 0 else 'mixed'} times", va="center", fontsize=6.8)
    ax.set_yticks([0, 1], ["S", "ScS"])
    ax.set_ylim(1.5, -0.5)
    ax.set_xlim(0, 1.75 * max(d["all"][r]["found"] for r in ("S", "ScS")))
    ax.set_xlabel(f"Places that pass the rules (of {d['all']['places']:,})")
    ax.set_ylabel("Reference phase")
    panel(ax, "e", "How often a reflector is found")
    save(fig, "world/moveout")


def main(only_sections=False):
    X.SETS[:] = ["expanded", "world"] + ["middle"] * (HERE / "data/traces_middle.csv").is_file()
    X.LATITUDES[:] = [-85.5, 85.5]
    X.CENTERS.update(W.CENTERS)
    rows = X.data()
    STATE["s"], STATE["scs"] = (np.array([r[k] for r in rows]) for k in ("s", "scs"))
    for which, part in (("plain", rows), ("clear", X.without_tail(rows))):
        ready = M.prepare(part, "S", hide_scs=True)
        STATE[which] = ready["traces"], ready["live"]
    STATE["unmuted"] = np.array([r["trace"] for r in rows], np.float32)
    for ref in ("ScS", "S"):
        STATE[ref] = delays(rows, ref)
        X.flat(ref), X.flat(ref, clear=True)                       # made once, before the work is spread over the CPUs
    lat, lon, n = X.grid_counts(np.array([r["bounce"] for r in rows]))
    jobs = [(i, lat[i], lon[i]) for i in np.flatnonzero(n >= X.LEAST)]
    with get_context("fork").Pool(min(24, int(os.environ.get("PROJECT_CPUS", 24)))) as pool:
        along_sections(pool)
        both_sides()
        step_figure()
        for where in ("expanded", "world"):
            control(where)
        if only_sections:
            return
        done = [q for q in pool.map(one_place, jobs, chunksize=4) if q]
    table = {(round(float(t["lat"]), 2), round(float(t["lon"]), 2)): t for t in csv.DictReader(open(HERE / "data/reflector_heights_world.csv"))}
    lines, missing = [], 0
    for _, a, b, count, q in done:
        t = table.get((round(float(a), 2), round((float(b) + 180) % 360 - 180, 2)))          # longitudes of the table run from -180 to 180
        if t is None:
            missing += 1
            continue
        line = dict(region=t["region"], lat=t["lat"], lon=t["lon"], seismograms=count, spread_of_ScS_minus_S=round(q["spread"], 1))
        for ref in ("ScS", "S"):
            p = q.get(ref)
            found = t[f"{ref}_found"] == "True"
            line |= {f"{ref}_found": found, f"{ref}_share_kept": round(p["mixed"] / p["amplitude"], 2) if p and p["amplitude"] > 0 else "",
                     f"{ref}_confirmed": bool(found and p and p["below"] >= CONFIRMED), f"{ref}_false_alarms": p["alarms"] if p else 0.0}
        lines.append(line)
    with open(HERE / "data/moveout_places.csv", "w", newline="") as f:
        w = csv.DictWriter(f, lines[0].keys())
        w.writeheader()
        w.writerows(lines)
    out = {}
    for name in ["all"] + sorted({t["region"] for t in lines}, key=lambda g: -sum(t["region"] == g for t in lines)):
        part = [t for t in lines if name in ("all", t["region"])]
        q = out[name] = dict(places=len(part))
        for ref in ("ScS", "S"):
            good = [t for t in part if t[f"{ref}_found"]]
            kept = [t[f"{ref}_share_kept"] for t in good if t[f"{ref}_share_kept"] != ""]
            q[ref] = dict(found=len(good), confirmed=sum(t[f"{ref}_confirmed"] for t in good), false_alarms=round(sum(t[f"{ref}_false_alarms"] for t in part), 1),
                          median_share_kept=round(float(np.median(kept)), 2) if kept else None)
        if len(part) >= 15:
            print(f"  {name:26s} {len(part):5d} places;", "; ".join(f"{ref}: {q[ref]['found']} found, {q[ref]['confirmed']} confirmed, {q[ref]['false_alarms']:.0f} with mixed times, share kept {q[ref]['median_share_kept']}" for ref in ("S", "ScS")))
    out["mixed_stacks"], out["heights_missing"] = MIXED, missing
    best = lambda region: max((t for t in lines if t["region"] == region), key=lambda t: t["seismograms"])
    out["examples"] = {}
    for name, where in EXAMPLES:
        a, b = where if isinstance(where, tuple) else (float(best(where)["lat"]), float(best(where)["lon"]))
        out["examples"][name] = example(a, b)
    (HERE / "data/test_moveout.json").write_text(json.dumps(out, indent=1))
    print("places not in the table of heights:", missing)
    figure()


if __name__ == "__main__":
    if sys.argv[1:] == ["step"]:
        both_sides()
        step_figure()
    elif sys.argv[1:] == ["figure"]:
        figure(), step_figure(), control("expanded"), control("world")
    else:
        main(only_sections=sys.argv[1:] == ["sections"])
