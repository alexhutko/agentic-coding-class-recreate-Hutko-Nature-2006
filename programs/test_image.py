"""Which processing comes closest to what the paper printed? Two judges: five seismograms and two cross-sections.

  python3 programs/test_image.py

The papers give most settings, but not all, and some only as a range. Here one choice changes at a time, all 15
earthquakes are processed and migrated again, and the result is compared with
  - the five published deconvolved seismograms (data/published_wiggles.json): rms difference, S peak = 1
  - Figure 2a of the paper, sections A-A' and B-B', from 45 to 560 km above the core: rms difference in parts of the
    printed color scale (from -2.2 = 0 to 17 = 1; no signal = 0.5). This counts what the eye sees: the scale stretches
    negative values seven times. The correlation and the rms difference of the amplitudes are kept too
Images are sums weighted by the hit count and scaled to 270 seismograms, as in the paper. The printed colors are turned into numbers for this
comparison only. The panels are not in the repository, because Nature Publishing Group holds the copyright, so this
program runs only where references/published_panels exists. Its result is kept in data/test_image.json.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "4")          # several choices are tested at the same time

import numpy as np
from PIL import Image

import figures_compare as F
import migrate as M
import process as P
import test_choices as T
import travel_times as TT
from style import HERE, STACK_COLORS, STACK_NORM

CASES = {
    "Version 2 recipe": T.V2,
    "pulses cropped, then averaged": dict(T.V2, wavelet="each"),
    "wavelet not high-passed": dict(T.V2, filtered=False, corners=T.PRINTED),
    "high-pass 0.005\u20130.02 Hz": dict(T.V2, corners=T.PRINTED),
    "high-pass 0.02 Hz for all": dict(T.V2, corners=(0.02,)),
    "high-pass 0.03 Hz for all": dict(T.V2, corners=(0.03,)),
    "water level 0.0001": dict(T.V2, water=1e-4),
    "water level 0.01": dict(T.V2, water=1e-2),
    "level ahead of S kept": dict(T.V2, level=False),
    "no splitting correction": dict(T.V2, splitting=False),
    "every seismogram, unchecked": dict(T.V2, check=False),
    "sum not weighted by hit count": dict(T.V2, plain=True),
    "wavelet of version 1": dict(T.V2, wavelet="old"),
    "Version 1 recipe": T.V1,
}
KEEP = HERE.parent / "processed/published_section_{}.npy"


def grid(name):
    lat, lon, d = M.great_circle(*M.PROFILES[name][0], *M.PROFILES[name][1])
    return lat, lon, d * M.KM_PER_DEGREE, TT.EARTH - TT.CORE - M.DEPTHS


def read_published(name):
    """Values of a printed cross-section on the grid of the migration (km along the core, height)."""
    _, _, x, h = grid(name)
    picture = np.array(Image.open(F.PANELS / f"figure2a_{name}.png").convert("RGB")).astype(int)
    colors = STACK_COLORS(np.linspace(0, 1, 256))[:, :3] * 255
    values = np.asarray(STACK_NORM.inverse(np.linspace(0, 1, 256)))
    off = ((picture[:, :, None] - colors[None, None]) ** 2).sum(3)
    v = np.where(off.min(2) < 45 ** 2, values[np.argmin(off, 2)], np.nan)      # letters and lines have no value
    xx, hh = np.arange(v.shape[1]) / F.DOTS, (v.shape[0] - F.CORE_LINE - np.arange(v.shape[0])) / F.DOTS
    out = np.full((len(x), len(h)), np.nan)
    for i, a in enumerate(x):
        part = v[:, np.abs(xx - a) < 6]
        for j, b in enumerate(h):
            q = part[np.abs(hh - b) < 5]
            if np.isfinite(q).sum() > 5:
                out[i, j] = np.nanmedian(q)
    np.save(str(KEEP).format(name), out)


def section_misfit(rows, name, plain=False):
    """Difference from a printed section. plain: the sum is not weighted by the hit count."""
    lat, lon, x, h = grid(name)
    total, count = M.stack(M.prepare(rows, "ScS"), lat, lon)
    value = total if plain else M.weighted(total, count)
    mine, goal = np.clip(value * M.PAPER_SIZE / len(rows), -2.2, 17), np.load(str(KEEP).format(name))
    ok = np.isfinite(goal) & (h[None] > 45) & (h[None] < 560)
    a, b = (np.asarray(STACK_NORM(np.clip(q[ok], -2.2, 17))) for q in (mine, goal))
    return dict(color=round(float(np.sqrt(np.mean((a - b) ** 2))), 3), correlation=round(float(np.corrcoef(goal[ok], mine[ok])[0, 1]), 3),
                rms=round(float(np.sqrt(np.mean((goal[ok] - mine[ok]) ** 2))), 3), points=int(ok.sum()))


def one(name):
    events, pairs = [e for e in P.load_events().values() if e["original"]], P.load_pairs("data/pairs_original.csv")
    goal = json.loads((HERE / "data/published_wiggles.json").read_text())["wiggles"]
    day = {e["id"]: e["time"][:10] for e in events}
    rows = T.run(events, pairs, dict(CASES[name], check=False), 5)
    good = [r for r in rows if r["ok"] or not CASES[name]["check"]]
    off = {k: round(T.difference(r, goal[k]), 3) for r in rows for k in [f"{day[r['event']]} {r['station'].split('.')[1]}"] if k in goal}
    made = {s: section_misfit(good, s, CASES[name].get("plain", False)) for s in "AB"}
    image = np.sqrt(np.average([made[s]["color"] ** 2 for s in "AB"], weights=[made[s]["points"] for s in "AB"]))
    return dict(name=name, image=round(float(image), 3), passed={g: sum(r["number"] in T.GROUPS[g] for r in good) for g in T.GROUPS} | dict(All=len(good)),
                seismograms=round(float(np.mean(list(off.values()))), 3), by_seismogram=off, **made)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "one":
        return print(json.dumps(one(sys.argv[2])))
    for name in "AB":
        read_published(name)
    def start(name):                                     # each case in a program of its own
        made = subprocess.run([sys.executable, __file__, "one", name], capture_output=True, text=True, check=True)
        r = json.loads(made.stdout.strip().splitlines()[-1])
        print(f"{name:34s} pass {r['passed']['All']:3d}  seismograms {r['seismograms']:.3f}  image {r['image']:.3f}  A-A' {r['A']}  B-B' {r['B']}", flush=True)
        return r
    with ThreadPoolExecutor(max(1, int(os.environ.get("PROJECT_CPUS", 20)) // 5)) as pool:
        out = list(pool.map(start, CASES))
    (HERE / "data/test_image.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
