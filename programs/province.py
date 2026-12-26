"""Can the edge of a slow province at the base of the mantle broaden S as much as observed at the coast of British Columbia?

  python3 programs/province.py            all models (two to three minutes each with 24 CPUs), then the figure
  python3 programs/province.py figure     only the figure, from the stored seismograms

SH seismograms are calculated with the finite-difference program of wavefield.py. The model is PREM with a slow province above
the core on the side of the earthquake: S is slower by a constant percentage from the core up to a flat top, and the province
ends at a given distance from the earthquake. Tonga-Fiji earthquakes lie above the Pacific low-velocity province, and the waves
to North America leave it at its northern edge, about 50 degrees from the earthquakes in the tomography model UT.
The edge is a wall ("sharp") or spread over 10 degrees ("smooth").

The slice cannot show waves that go around the province sideways. The paths to the coast also run along its western edge, so
the true effect can be larger than the calculated one.

The seismograms are processed like the data and measured like them: the level between S and ScS is the mean amplitude from 3 s
after S to 3 s before ScS (S = 1). Observed values: data/edge.json, from figures_edge.py.
Writes processed/synthetic_province/*.npz, data/province.json and figures/expanded/province.png and .pdf.
"""
import json
import os
import sys
import time

import numba
import numpy as np

import process as P
import travel_times as TT
import wavefield as W
from style import HERE, INK, NEW, SOFT, WIDTH, panel, plt, save

FOLDER = HERE.parent / "processed/synthetic_province"
DEPTH = 580.0                                    # km: mean depth of the Tonga-Fiji earthquakes seen at the coast
TOPS, SLOWER, EDGES = (300, 600, 800), (1.5, 3.0), (42, 50)       # km above the core; percent; degrees from the earthquake
SMOOTH = ((600, 3.0, 50, 10.0),)                 # one model with an edge spread over 10 degrees
PARTS = 20                                       # steps that make the smooth edge
MODELS = {"PREM": (0, 0.0, 180, 0.0)} | {f"top{a}_slow{b}_edge{c}": (a, b, c, 0.0) for a in TOPS for b in SLOWER for c in EDGES} | {f"top{a}_slow{b}_edge{c}_smooth": (a, b, c, d) for a, b, c, d in SMOOTH}


def model(top, slower, edge, width):
    """(radius, velocity of every part, density), and the distances (degrees) at which one part gives way to the next."""
    radius, both, rho = W.profile("prem")
    height = radius - TT.CORE
    share = np.r_[1.0, np.linspace(1, 0, PARTS + 2)[1:-1], 0.0] if width else np.array([1.0, 0.0])
    v = np.array([np.where(height < top, both[0] * (1 - slower / 100 * s), both[0]) for s in share])
    at = np.linspace(edge - width / 2, edge + width / 2, len(share) - 1) if width else np.array([float(edge)])
    return (radius, v, rho), at


def make(name):
    kind, at = model(*MODELS[name])
    t, velocity = W.run(name, DEPTH, at, kind)
    raw = W.aligned(t, velocity, DEPTH)
    shell = TT.Shells(*TT.read_model(), extra=[DEPTH])
    s = TT.s_time(shell, DEPTH, W.DISTANCES)
    around = np.arange(-15, 15.01, P.DT)
    shift = np.cumsum(velocity, 1) * W.DTIME
    late = np.array([around[np.argmax(np.interp(around + a, t, x))] for a, x in zip(s, shift)])          # s: peak of S minus PREM
    FOLDER.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(FOLDER / f"{name}.npz", distance=W.DISTANCES, deconvolved=np.float32(W.like_data(raw)), late=np.float32(late))


def measure(name, shell):
    """Level between S and ScS (S = 1) and ScS-S minus PREM (s), at distances of 76 to 84 degrees."""
    z = np.load(FOLDER / f"{name}.npz")
    t = P.DT * np.arange(z["deconvolved"].shape[1]) - P.BEFORE
    s, scs = TT.s_time(shell, DEPTH, z["distance"]), TT.scs_time(shell, DEPTH, z["distance"])
    out = []
    for d, x, gap in zip(z["distance"], z["deconvolved"], scs - s):
        if not 76 <= d <= 84:
            continue
        near = (t > max(gap - 3, 4)) & (t < gap + 8)                      # ScS: highest point near its time in PREM
        found = t[near][np.argmax(x[near])]
        part = (t > 3) & (t < found - 3)
        out.append((d, x[part].mean() if part.sum() > 5 else np.nan, found - gap))
    return np.array(out)


def figure():
    data, shell = json.loads((HERE / "data/edge.json").read_text()), TT.Shells(*TT.read_model(), extra=[DEPTH])
    level = {n: measure(n, shell) for n in MODELS if (FOLDER / f"{n}.npz").is_file()}
    mean = {n: (float(np.nanmean(v[:, 1])), float(np.nanmedian(v[:, 2]))) for n, v in level.items()}
    coast, inside = data["parts_level"]["coast"], data["parts_level"]["interior"]
    fig = plt.figure(figsize=(WIDTH, 5.6))
    # a: the model
    ax = fig.add_axes([0.075, 0.71, 0.5, 0.235])
    ax.fill_between([0, 50], 0, 600, color="#efe0c4", lw=0)
    ax.plot([0, 50, 50], [600, 600, 0], color="#8a6d3b", lw=1.0)
    ax.text(3, 300, "slow province", fontsize=7, color="#6b5227", va="center")
    from obspy.taup import TauPyModel
    paths = TauPyModel("prem").get_ray_paths(DEPTH, 80, ["S", "ScS"])
    for p in paths:
        ax.plot(np.degrees(p.path["dist"]), 2891 - p.path["depth"], color=NEW if p.name == "S" else INK, lw=1.2)
        k = np.argmin(np.abs(np.degrees(p.path["dist"]) - (62 if p.name == "S" else 60)))
        ax.text(np.degrees(p.path["dist"][k]) + 1.8, 2891 - p.path["depth"][k] - 40, p.name, fontsize=7, color=NEW if p.name == "S" else INK, va="top")
    ax.set_xlim(0, 80)
    ax.set_ylim(0, 1400)
    ax.set_xlabel("Distance from the earthquake (degrees)")
    ax.set_ylabel("Height above\nthe core (km)")
    panel(ax, "a", "Model, and paths in PREM to a station at 80\u00b0")
    # b: ScS-S times against azimuth
    ax = fig.add_axes([0.67, 0.71, 0.32, 0.235])
    ax.axvspan(*data["coast_azimuth"], color="#f6e3df", lw=0)
    for q in data["times"]:
        ax.plot([q["azimuth"]] * 2, [q["low"], q["high"]], color=NEW, lw=1.4)
        ax.plot(q["azimuth"], q["median"], "o", color=NEW, ms=3.6)
    ax.set_xlabel("Azimuth from the earthquake (degrees)")
    ax.set_ylabel("ScS\u2013S minus PREM (s)")
    ax.set_ylim(2, 6.3)
    ax.text(28, 6.15, "coast", fontsize=6.5, color="#9c3a2c", ha="center", va="top")
    panel(ax, "b", "Data: ScS is late where S is broad")
    # c: seismograms
    ax = fig.add_axes([0.075, 0.09, 0.5, 0.49])
    show = [("PREM", "PREM"), ("top300_slow3.0_edge50", "top at 300 km, 3% slower"), ("top600_slow1.5_edge50", "600 km, 1.5% slower"), ("top600_slow3.0_edge50", "600 km, 3% slower"), ("top600_slow3.0_edge50_smooth", "the same, smooth edge"), ("top800_slow3.0_edge50", "800 km, 3% slower")]
    lines = [("data, interior of Alaska", np.array(data["mean_trace"]["t"]), np.array(data["mean_trace"]["interior"]), INK), ("data, coast", np.array(data["mean_trace"]["t"]), np.array(data["mean_trace"]["coast"]), INK)]
    for name, text in show:
        if (FOLDER / f"{name}.npz").is_file():
            z = np.load(FOLDER / f"{name}.npz")
            t = P.DT * np.arange(z["deconvolved"].shape[1]) - P.BEFORE
            k = (z["distance"] >= 78) & (z["distance"] <= 80.05)
            lines.append((text, t, z["deconvolved"][k].mean(0), NEW))
    for i, (text, t, x, color) in enumerate(lines):
        y = -0.62 * i
        q = (t > 2.2) & (t < 12.5)
        ax.axhline(y, color=SOFT, lw=0.5)
        ax.fill_between(t[q], y, y + np.maximum(x[q], 0), color="#d4695c", lw=0)
        ax.plot(t, y + x, color=color, lw=1.1)
        ax.text(-20.6, y + 0.03, text, fontsize=6.5, va="bottom", color=color)
    ax.set_xlim(-21, 25)
    ax.set_xticks(np.arange(-5, 26, 5))
    ax.set_ylim(-0.62 * (len(lines) - 1) - 0.35, 1.3)
    ax.set_yticks([])
    ax.text(0, 1.06, "S", ha="center", fontsize=7)
    ax.set_xlabel("Time after S (s)")
    panel(ax, "c", "Seismograms (S peak = 1): data (black), calculated (blue)")
    # d: level against the height of the province
    ax = fig.add_axes([0.67, 0.09, 0.32, 0.49])
    ax.axhspan(100 * coast["low"], 100 * coast["high"], color="#f6e3df", lw=0)
    ax.text(810, 100 * coast["high"] - 0.6, "data, coast (95% range)", fontsize=6.5, color="#9c3a2c", ha="right", va="top")
    ax.axhspan(100 * inside["low"], 100 * inside["high"], color="#dfe9f7", lw=0)
    ax.text(810, 100 * inside["low"] - 0.5, "data, interior of Alaska", fontsize=6.5, color="#2a5f9e", ha="right", va="top")
    for slower, color in zip(SLOWER, ("#7f8a94", NEW)):
        for edge, mark, style in zip(EDGES, "so", (":", "-")):
            y = [100 * mean["PREM"][0]] + [100 * mean[f"top{a}_slow{slower}_edge{edge}"][0] for a in TOPS]
            ax.plot((0, *TOPS), y, color=color, marker=mark, ms=4, lw=1.1, ls=style, label=f"{slower}% slower, edge at {edge}\u00b0")
    for a, b, c, w in SMOOTH:
        ax.plot(a, 100 * mean[f"top{a}_slow{b}_edge{c}_smooth"][0], "o", mfc="white", mec=NEW, ms=5, label=f"{b}%, smooth edge at {c}\u00b0", ls="none")
    ax.set_xlabel("Top of the slow province above the core (km)")
    ax.set_ylabel("Level between S and ScS (% of S)")
    ax.legend(loc="upper left", fontsize=6, handlelength=2.4, bbox_to_anchor=(0.0, 0.86))
    panel(ax, "d", "How much S is broadened")
    save(fig, "expanded/province")
    out = {n: dict(level=round(a, 3), scs_minus_s=round(b, 1)) for n, (a, b) in mean.items()}
    (HERE / "data/province.json").write_text(json.dumps(out, indent=1))
    for n, v in out.items():
        print("  ", n, v)


def main():
    numba.set_num_threads(min(numba.config.NUMBA_NUM_THREADS, int(os.environ.get("PROJECT_CPUS", 24)), 40))
    if sys.argv[1:] != ["figure"]:
        for name in sys.argv[1:] or MODELS:
            start = time.time()
            make(name)
            print(f"synthetics ready: {name}, {time.time() - start:.0f} s", flush=True)
    if not sys.argv[1:] or sys.argv[1:] == ["figure"]:
        figure()


if __name__ == "__main__":
    main()
