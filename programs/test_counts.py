"""Which paths, and which parts of the seismograms, did the paper use? Its printed numbers of seismograms tell.

  python3 programs/test_counts.py

Supplementary Figure 2 of the paper shows, for every point along A-A', how many seismograms contribute. The same is
counted here for the recovered earthquake-station pairs, and compared at all heights above the core, for both reference
phases. Two choices are tested:
  - the longest leg of a scattered path: the same at all depths, or ending where a ray leaves the point horizontally
  - the width of the parts removed around S, sS and SS. A reading in a removed part is not counted
The printed colors are turned into numbers for this comparison only. The picture is not in the repository, because Nature
Publishing Group holds the copyright, so this program runs only where references/published_panels exists. The numbers
are kept in data/test_counts.json.
"""
import json

import numpy as np
from PIL import Image

import figures_compare as F
import migrate as M
import test_image as I
import travel_times as TT
from style import HERE

PANEL = {"ScS": (63.4, 346.6), "S": (364.8, 646.6)}       # columns of the picture at 0 and 1,700 km
CORE_ROW, ROWS_PER_KM, TOP_ROW = 819.4, 0.1653, 724
BAR = (889, 205, 509)                                      # row and columns of the color bar, 0 to 250 seismograms
HEIGHTS = (100, 300, 400, 500)
WIDTHS = (1, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6)                 # s


def printed(picture, reference, x, h):
    """The printed number of seismograms at the points (x, h), scaled to 270; nan under letters and lines."""
    bar = picture[BAR[0], BAR[1]:BAR[2]]
    value, (left, right) = np.linspace(0, 250, len(bar)), PANEL[reference]
    out = np.full((len(x), len(h)), np.nan)
    for i, a in enumerate(x):
        for j, b in enumerate(h):
            column, row = left + (right - left) * a / 1700, CORE_ROW - b * ROWS_PER_KM
            if left + 1 < column < right - 1 and row > TOP_ROW:
                off = ((bar - picture[int(round(row)), int(round(column))]) ** 2).sum(1)
                if off.min() < 900:
                    out[i, j] = value[np.argmin(off)]
    return out


def main():
    path = F.PANELS / "supplementary2.png"
    if not path.is_file():
        return print("the printed figure is not here; data/test_counts.json is kept")
    picture = np.array(Image.open(path).convert("RGB")).astype(float)
    rows = M.load_traces("original", F.EVENTS, everything=True)
    lat, lon, x, h = I.grid("A")
    goal = {ref: printed(picture, ref, x, h) for ref in PANEL}
    ok = {ref: np.isfinite(goal[ref]) & (h[None] > 20) for ref in PANEL}

    def count(ref):
        return M.stack(M.prepare(rows, ref), lat, lon)[1] * M.PAPER_SIZE / len(rows)

    def rms(new, ref):
        return round(float(np.sqrt(np.mean((new - goal[ref])[ok[ref]] ** 2))), 1)

    new = {ref: count(ref) for ref in PANEL}
    off = {ref: rms(new[ref], ref) for ref in PANEL}
    every_leg, M.rays = M.rays, lambda table, aperture: np.where(TT.GRID <= table["upward"][:, None], table["legs"], np.nan)
    upward = {ref: count(ref) for ref in PANEL}
    M.rays, kept = every_leg, (M.MUTE_FLAT, M.MUTE_RAMP)
    widths = []
    for w in WIDTHS:
        M.MUTE_FLAT, M.MUTE_RAMP = w, 0.01
        widths.append(dict(seconds=w, **{ref: rms(count(ref), ref) for ref in PANEL}))
    M.MUTE_FLAT, M.MUTE_RAMP = kept
    at = lambda v, height: [None if np.isnan(q) else round(float(q), 1) for q in v[:, np.argmin(np.abs(h - height))]]
    column = lambda v: [None if np.isnan(q) else round(float(q), 1) for q in v[np.argmin(np.abs(x - 900))]]
    together = float(np.sqrt(np.mean(np.concatenate([(new[r] - goal[r])[ok[r]] for r in PANEL]) ** 2)))
    out = dict(note="Seismograms contributing to points along A-A', recovered pairs scaled to 270. published: read from the colors of Supplementary Figure 2 of the paper, for comparison only.",
               pairs=len(rows), km=[round(float(q)) for q in x], height=[round(float(q)) for q in h], rms=round(together, 1), rms_by_reference=off,
               rms_upward_rays_only={ref: rms(upward[ref], ref) for ref in PANEL}, rms_by_width=widths,
               published={f"{ref} {z} km": at(goal[ref], z) for ref in PANEL for z in HEIGHTS}, new={f"{ref} {z} km": at(new[ref], z) for ref in PANEL for z in HEIGHTS},
               upward={f"{ref} {z} km": at(upward[ref], z) for ref in PANEL for z in HEIGHTS},
               column_900km=dict(published={ref: column(goal[ref]) for ref in PANEL}, new={ref: column(new[ref]) for ref in PANEL}, upward={ref: column(upward[ref]) for ref in PANEL}))
    (HERE / "data/test_counts.json").write_text(json.dumps(out))
    print(f"counts agree within {together:.1f} of 270 (ScS {off['ScS']}, S {off['S']}); with upward rays only: {out['rms_upward_rays_only']}")
    for q in widths:
        print(f"  removed within {q['seconds']} s: rms ScS {q['ScS']}, S {q['S']}")


if __name__ == "__main__":
    main()
