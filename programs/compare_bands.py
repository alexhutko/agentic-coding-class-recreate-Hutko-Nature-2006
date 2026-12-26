"""Height of the two reflectors, measured in the same way on the published image and on that of version 2.

  python3 programs/compare_bands.py

In every column of cross-section A-A' the band is the range of heights with a value above 6 (yellow
to red), and its middle is the height. The medians over the columns go to data/test_bands.json.
Columns: 350-650 km for the southeast reflector, 700-1100 km for the northwest one. The published
values are read from the colors of the paper's Figure 2a, only for this comparison. For PREM and
the three tomography models, data/test_models.json gets the heights of the largest mean amplitude in the
same columns, because their bands merge with the haze above. The printed panel is not
in the repository, because Nature Publishing Group holds its copyright. data/test_bands.json keeps the
heights that were read from it.
"""
import json

import numpy as np
from PIL import Image

import figures_compare as F
import figures_region as R
from style import HERE, STACK_COLORS, STACK_NORM

LEVEL = 6
WHERE = {"southeast": (350, 650, 120, 235), "northwest": (700, 1100, 205, 350)}      # km along A-A', km above the core


def published_values():
    """Distance (km), height above the core (km) and value of every dot of the printed cross-section."""
    picture = np.array(Image.open(F.PANELS / "figure2a_A.png").convert("RGB")).astype(int)
    colors = STACK_COLORS(np.linspace(0, 1, 256))[:, :3] * 255
    values = np.asarray(STACK_NORM.inverse(np.linspace(0, 1, 256)))
    nearest = np.argmin(((picture[:, :, None] - colors[None, None]) ** 2).sum(3), 2)
    rows, columns = nearest.shape
    return np.arange(columns) / F.DOTS, (rows - F.CORE_LINE - np.arange(rows)) / F.DOTS, values[nearest]


def main():
    x, h, total, count, n = F.profile("A", "ScS", False)
    out = {}
    for who, (xx, hh, v) in {"published": published_values(), "version 2": (x, h, total.T)}.items():
        for name, (x1, x2, h1, h2) in WHERE.items():
            z, got = (hh > h1) & (hh < h2), []
            for c in np.flatnonzero((xx > x1) & (xx < x2)):
                high = hh[z][v[z, c] > LEVEL]
                if len(high) > 1:
                    got.append(((high.min() + high.max()) / 2, high.max() - high.min(), v[z, c].max()))
            middle, width, top = np.median(np.array(got), 0)
            out.setdefault(who, {})[name] = dict(middle=float(middle), width=float(width), largest=float(top))
            print(f"{who:10s} {name:10s} middle {middle:.0f} km, width {width:.0f} km, largest value {top:.1f}")
        out[who]["step"] = out[who]["northwest"]["middle"] - out[who]["southeast"]["middle"]
    (HERE / "data/test_bands.json").write_text(json.dumps(out, indent=1))
    d, peaks = R.load("original"), {}
    for ref in ("ScS", "S"):
        for model, name in R.MODELS:
            x, mean, count = R.images(d, "D", ref, False, model, mean=True)[0]
            at = {}
            for side, (x1, x2, h1, h2) in WHERE.items():
                curve = np.nanmean(mean[(x > x1) & (x < min(x2, 590 if side == "southeast" else x2))], 0)      # the northwest reflector begins at 600 km
                k = np.flatnonzero((R.HEIGHTS > 110) & (R.HEIGHTS < 480))
                k = k[np.argmax(curve[k])]
                at[side] = float(R.HEIGHTS[k])
            peaks[f"{name} {ref}"] = dict(at, step=at["northwest"] - at["southeast"])
            print(f"{name:5s} {ref:3s} largest mean amplitude: southeast {at['southeast']:.0f} km, northwest {at['northwest']:.0f} km, step {at['northwest'] - at['southeast']:.0f} km")
    (HERE / "data/test_models.json").write_text(json.dumps(peaks, indent=1))


if __name__ == "__main__":
    main()
