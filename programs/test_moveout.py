"""Reflector, or something that follows S at a fixed delay? A test of every place on the world map.

  python3 programs/test_moveout.py           data/moveout_places.csv, data/test_moveout.json, figures/world/moveout (about 4 minutes)
  python3 programs/test_moveout.py figure    only the figure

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

import figures_expanded as X
import figures_region as R
import figures_world as W
import migrate as M
import process as P
from style import HERE, INK, SOFT, WIDTH, panel, plt, save

MIXED = 100                       # mixed stacks for each place
ALARMS = 4                        # of these, the number to which the complete rules of the map are applied
ABOVE = X.KM >= 90                # km: heights that are read with mixed times; below, ScS sets the scale of the stack
CONFIRMED = 0.95
RED, BLUE = "#c22f1f", "#1f6fd0"
# Places of the example stacks: name, region (its best covered place) or latitude and longitude
EXAMPLES = (("Cocos\u2013Caribbean", "Cocos\u2013Caribbean"), ("Siberia", "Siberia"), ("Red band, central Pacific", (18.0, -160.5)))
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
        curve = {k: np.array([np.nan if v is None else v for v in q[k]]) for k in ("right", "mixed", "low", "high")}
        use = (X.KM >= 90) & (X.KM <= 500)
        ax.fill_between(X.KM[use], curve["low"][use], curve["high"][use], color=RED, alpha=0.2, lw=0)
        ax.plot(X.KM[use], curve["mixed"][use], color=RED, lw=1.1, label="mixed times")
        ax.plot(X.KM[use], curve["right"][use], color=INK, lw=1.3, label="right times")
        ax.axhline(0, color=SOFT, lw=0.5)
        ax.set_xlim(90, 500)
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


def main():
    X.SETS[:] = ["expanded", "world"] + ["middle"] * (HERE / "data/traces_middle.csv").is_file()
    X.LATITUDES[:] = [-85.5, 85.5]
    X.CENTERS.update(W.CENTERS)
    rows = X.data()
    STATE["s"], STATE["scs"] = (np.array([r[k] for r in rows]) for k in ("s", "scs"))
    for which, part in (("plain", rows), ("clear", X.without_tail(rows))):
        ready = M.prepare(part, "S", hide_scs=True)
        STATE[which] = ready["traces"], ready["live"]
    for ref in ("ScS", "S"):
        STATE[ref] = delays(rows, ref)
        X.flat(ref), X.flat(ref, clear=True)                       # made once, before the work is spread over the CPUs
    lat, lon, n = X.grid_counts(np.array([r["bounce"] for r in rows]))
    jobs = [(i, lat[i], lon[i]) for i in np.flatnonzero(n >= X.LEAST)]
    with get_context("fork").Pool(min(24, int(os.environ.get("PROJECT_CPUS", 24)))) as pool:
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
    figure() if sys.argv[1:] == ["figure"] else main()
