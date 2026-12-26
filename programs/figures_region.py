"""Every figure of the 2006 paper and its supplement, for one data set in the paper's region.

  python3 programs/figures_region.py original            the earthquakes and stations of the paper
  python3 programs/figures_region.py modern              every record since 1991 that samples the same place
  python3 programs/figures_region.py original 2 S5 S11   only some of them (1 2 3 4 S1 S2 ... S12)

"2" is Figure 2 of the paper and "S5" its Supplementary Figure 5. The figures go to figures/original and
figures/modern. The captions are in captions_region.py. S7 to S9 need the synthetics of wavefield.py.
"""
from functools import lru_cache
import json
import sys

import numpy as np
from obspy.taup import TauPyModel
from scipy.interpolate import make_interp_spline

from style import HERE, INK, SOFT, STACK_COLORS, STACK_NORM, STACK_TICKS, WIDTH, ccrs, cfeature, distance_scale, map_axes, panel, plt, save
import figures_compare as F
import migrate as M
import process as P
import tomography
import travel_times as TT
from stations import RAW, distance_azimuth
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patheffects import withStroke

FLAT = ccrs.PlateCarree()
BOX = (-103.0, -77.0, -6.0, 20.0)                  # imaging grid of the paper: west, east, south, north
HEIGHTS = TT.EARTH - TT.CORE - M.DEPTHS            # km above the core
MODELS = [(None, "PREM"), ("UT", "UT"), ("UCB", "UCB"), ("CIT", "CIT")]          # in the order of the paper
GROUPS = ("South", "Central", "North")
HITS = LinearSegmentedColormap.from_list("hits", ["#f4f7fb", "#c5d8ee", "#86b0dc", "#3f7fc1", "#1c4f8f", "#0a2547"])
VS = LinearSegmentedColormap.from_list("vs", ["#7a1410", "#d0472f", "#f3a582", "#f7f7f7", "#92c5de", "#2f7fbc", "#0b2f66"])
SYNTHETIC = RAW.parent / "processed/synthetic"
REFLECTION_GRID = np.arange(62, 88.01, 0.25)       # degrees
MEAN_SCALE = 17 / 9.0                              # the top color (17) stands for a mean amplitude of 9% of S
STEP_AT = 690.0                                    # km along A-A': where the reflector steps in the paper


def earthquake_group(event):
    """The three groups of Supplementary Figure 2, by latitude."""
    return "South" if event["lat"] < -25 else "Central" if event["lat"] < -17 else "North"


def load(name):
    """Seismograms of a data set and what the figures say about it."""
    if name == "original":
        rows = M.load_traces("original", F.EVENTS)
    else:
        rows = [r for r in M.load_traces("expanded", F.EVENTS) if inside(r)]
    for r in rows:
        r["group"] = earthquake_group(F.EVENTS[r["event"]])
    n = {g: sum(r["group"] == g for r in rows) for g in GROUPS} | {"All": len(rows)}
    # Sums grow with the number of seismograms. They are scaled to the 270 of the paper, so that colors compare.
    return dict(name=name, rows=rows, n=n, scale=M.PAPER_SIZE / len(rows), ready={}, late={})


def inside(r):
    """Does ScS touch the core inside the paper's imaging grid?"""
    if "bounce" not in r:
        lat, lon = F.bounce_points(r["elat"], r["elon"], r["depth"], np.array([r["lat"]]), np.array([r["lon"]]), np.array([r["distance"]]), share(r["depth"]))
        r["bounce"] = float(lat[0]), float(lon[0])
    return BOX[2] <= r["bounce"][0] <= BOX[3] and BOX[0] <= r["bounce"][1] <= BOX[1]


_shares = {}


def share(depth):
    if depth not in _shares:
        _shares[depth] = F.scs_share(depth)
    return _shares[depth]


def images(d, names, reference="ScS", hide=False, model=None, group="All", aperture=None, mean=False):
    """Cross-sections along profiles of Supplementary Figure 1: [(km along the core, image value, count)].

    The image value is that of the paper: the sum weighted by the hit count. mean: the average amplitude instead.
    aperture (s): use a seismogram only at points where a scattered wave arrives at most this much later than a
    mirror reflection from the same depth. None: use it everywhere, as the paper does.
    """
    lines = [M.great_circle(*a, *b) for a, b in (M.SUPPLEMENT[n] for n in names)]
    lat, lon = np.concatenate([x[0] for x in lines]), np.concatenate([x[1] for x in lines])
    key = (reference, hide, model, aperture)
    if key not in d["ready"]:
        d["ready"][key] = M.prepare(d["rows"], *key[:2], model=model, aperture=aperture)
    if model and (model, names) not in d["late"]:
        d["late"][model, names] = M.delays(d["ready"][key], lat, lon)
    w = np.array([group in ("All", r["group"]) for r in d["rows"]], float)
    total, count = M.stack(d["ready"][key], lat, lon, w, d["late"].get((model, names)))
    value = M.mean_amplitude(total, count) if mean else M.weighted(total, count) * d["scale"]
    ends = np.cumsum([0] + [len(x[0]) for x in lines])
    return [(x[2] * M.KM_PER_DEGREE, value[a:b], count[a:b]) for x, a, b in zip(lines, ends[:-1], ends[1:])]


def section(ax, x, values, hits=None):
    """One cross-section, true to scale: the summed amplitudes, or the number of seismograms (hits: top of the scale)."""
    look = dict(cmap=HITS, vmin=0, vmax=hits) if hits else dict(cmap=STACK_COLORS, norm=STACK_NORM)
    im = ax.pcolormesh(x, HEIGHTS, values.T, shading="nearest", rasterized=True, **look)
    ax.set_aspect("equal")
    ax.set_xlim(0, 1690)
    ax.set_ylim(0, 579)
    ax.set_xticks([0, 500, 1000, 1500])
    ax.set_yticks([0, 200, 400])
    return im


def bars(fig, im, box, label, ticks=None, extend="neither"):
    """Color scale, upright on the right or lying below, by the shape of the box. extend="max": values above the scale occur."""
    bar = fig.colorbar(im, cax=fig.add_axes(box), ticks=ticks, orientation="vertical" if box[3] > box[2] else "horizontal", extend=extend)
    bar.set_label(label, labelpad=4)
    bar.outline.set_linewidth(0.5)


def top_hits(count):
    """Round number at the top of the hit-count scale."""
    top = max(c.max() for c in count)
    step = 10 ** np.floor(np.log10(top)) / 2
    return float(np.ceil(top / step) * step)


@lru_cache(maxsize=None)
def _synthetics(name):
    return dict(np.load(SYNTHETIC / f"{name}.npz"))


def synthetic(name, distances):
    """Deconvolved synthetic seismograms at the given distances (degrees): time after S, traces."""
    z = _synthetics(name)
    k = [int(np.argmin(np.abs(z["distance"] - x))) for x in np.atleast_1d(distances)]
    return P.DT * np.arange(z["deconvolved"].shape[1]) - P.BEFORE, z["deconvolved"][k].astype(float)


# ---------------------------------------------------------------- the paper's main figures

def fig_1(d):
    """Map of earthquakes, stations, paths and reflection points; paths in a slice of the Earth; one synthetic seismogram."""
    fig = plt.figure(figsize=(WIDTH, 5.9))
    ax = map_axes(fig, [0.055, 0.345, 0.387, 0.62], ccrs.Mercator(central_longitude=-95), (-128, -56, -33, 48))
    near = map_axes(fig, [0.515, 0.345, 0.475, 0.62], ccrs.Mercator(central_longitude=-90), (-105, -75, -8, 22), 5, detail="50m")
    for r in d["rows"]:
        inside(r)
    pairs = {(r["event"], r["station"]): r for r in d["rows"]}
    many = len(pairs) > 500
    for r in pairs.values():
        ax.plot([r["elon"], r["lon"]], [r["elat"], r["lat"]], color="#b9b9b5", lw=0.08 if many else 0.25, alpha=0.5 if many else 1, transform=ccrs.Geodetic(), zorder=1, rasterized=many)
    for g in GROUPS:
        part = [r for r in pairs.values() if r["group"] == g]
        color, mark = F.GROUP_LOOK[g]
        y, x = np.array([r["bounce"] for r in part]).T
        near.plot(x, y, mark, ms=1.6 if many else 3.2, color=color, mec="white", mew=0.1 if many else 0.25, transform=FLAT, zorder=4, rasterized=many)
        ax.plot(x, y, ".", ms=0.8 if many else 1.6, color=color, transform=FLAT, zorder=3, rasterized=many)
        near.plot([], [], mark, ms=3.6, color=color, label=f"{g} ({len(part):,})")
        for e in {r["event"] for r in part}:
            ax.plot(F.EVENTS[e]["lon"], F.EVENTS[e]["lat"], "*", ms=6, color=color, mec=INK, mew=0.35, transform=FLAT, zorder=5)
    places = np.array(sorted({(r["lon"], r["lat"]) for r in d["rows"]}))
    ax.plot(places[:, 0], places[:, 1], "^", ms=1.6 if many else 3, color=INK, mew=0, transform=FLAT, zorder=4, rasterized=many)
    for name, letter in (("D", "A"), ("Z", "B")):
        a, b = M.SUPPLEMENT[name]
        lat, lon, _ = M.great_circle(*a, *b)
        for where in (ax, near):
            where.plot(lon, lat, color=INK, lw=0.9, transform=FLAT, zorder=6)
        for (y, x), text, side in ((a, letter, -1), (b, letter + "\u2032", 1)):
            near.text(x + 0.7, y + 0.1 * side, text, ha="left", va="center", fontsize=8, fontweight="bold", transform=FLAT, zorder=7)
    west, east, south, north = BOX
    for where in (ax, near):
        where.plot([west, east, east, west, west], [south, south, north, north, south], color=INK, lw=0.6, ls=(0, (4, 2)), transform=FLAT, zorder=2)
    near.legend(loc="center left", bbox_to_anchor=(0.075, 0.55), handletextpad=0.2, borderpad=0.4, title="Earthquake group", title_fontsize=7, alignment="left")
    distance_scale(ax, -80, -31, 1000)
    distance_scale(near, -95.5, -5.0, 500, "core")
    panel(ax, "a", "Earthquakes, stations and paths")
    panel(near, "b", "Reflection points of ScS at the core")
    earth_slice(fig.add_axes([0.03, 0.0, 0.41, 0.265]))
    wiggle = fig.add_axes([0.53, 0.06, 0.45, 0.19])
    t, y = synthetic("bin1", 78.0)
    wiggle.plot(t, y[0], color=INK, lw=1)
    wiggle.set_xlim(-15, 45)
    wiggle.set_ylim(-0.4, 1.35)
    for name, x, h in (("S", 0, 1.05), ("Scd", 9.7, 0.27), ("Sbc", 12.0, -0.27), ("ScS", 20.1, 0.29)):
        wiggle.text(x, h, name, ha="center", fontsize=7)
    wiggle.set_yticks([])
    wiggle.spines[["left", "right", "top"]].set_visible(False)
    wiggle.set_xlabel("Time after S (s)")
    panel(ax=wiggle, letter="d", title="Synthetic seismogram at 78\u00b0")
    save(fig, f"{d['name']}/figure1")


def mirror_path(depth, distance, height):
    """Path in PREM of a reflection at a height above the core (km): two upward legs with the same ray parameter.

    Returns the angle (radians) from the reflection point and the radius (km) along a leg, and the angle to the source.
    """
    r = TT.CORE + height
    shells = TT.Shells(*TT.read_model(), extra=[depth, TT.EARTH - r])
    p = shells.nb[np.argmin(np.abs(shells.rb - r))] * np.sin(np.linspace(0, np.pi / 2, 4000))
    a, b = shells.up(p, r, TT.EARTH - depth)[0], shells.up(p, r, TT.EARTH)[0]
    k = int(np.argmin(np.abs(np.degrees(a + b) - distance)))
    use = shells.rb >= r - 1e-6
    return np.array([0.0] + [shells.up(p[k], r, q)[0][0] for q in shells.rt[use]]), np.r_[r, shells.rt[use]], a[k]


def earth_slice(ax, depth=500.0, distance=78.0):
    """Paths of S, ScS and the reflection from D'' in a slice through the center of the Earth."""
    model = TauPyModel("prem")
    turn = np.radians(distance / 2)
    def place(angle, radius):
        return radius * np.sin(angle - turn), radius * np.cos(angle - turn)
    for r, look in ((TT.EARTH, dict(lw=0.9, color=INK)), (TT.CORE, dict(lw=0.9, color=INK)), (TT.CORE + 270, dict(lw=0.6, color=SOFT, ls=(0, (4, 2))))):
        ax.plot(*place(np.radians(np.linspace(-6, distance + 6, 200)), r), **look)
    colors = {"S": "#1f6fd0", "ScS": "#111111"}
    for name, color in colors.items():
        path = min(model.get_ray_paths(depth, distance, [name]), key=lambda a: a.time).path
        ax.plot(*place(path["dist"], TT.EARTH - path["depth"]), color=color, lw=1.2)
    angle, radius, source = mirror_path(depth, distance, 270)
    low = radius <= TT.EARTH - depth + 1e-6
    ax.plot(*place(source - angle[low], radius[low]), color="#d0472f", lw=1.2)
    ax.plot(*place(source + angle, radius), color="#d0472f", lw=1.2)
    ax.plot(*place(0, TT.EARTH - depth), "*", ms=8, color=INK)
    ax.plot(*place(np.radians(distance), TT.EARTH + 90), "v", ms=6, color=INK)
    for text, angle, radius, color, to in (("S", 25, 4950, colors["S"], (28, 4115)), ("Scd", 45, 4900, "#d0472f", (43, 3800)), ("ScS", 67, 4130, INK, None), ("mantle", 39, 5600, SOFT, None), ("core", 39, 3200, SOFT, None)):
        ax.annotate(text, place(np.radians(to[0]), to[1]) if to else place(np.radians(angle), radius), place(np.radians(angle), radius), color=color, fontsize=7, ha="center", va="center",
                    arrowprops=dict(arrowstyle="-", lw=0.6, color=color, shrinkA=1, shrinkB=0) if to else None)
    ax.set_aspect("equal")
    ax.axis("off")
    panel(ax, "c", f"Paths from an earthquake {depth:.0f} km deep, 78\u00b0 away", dx=8, dy=-2)


def fig_2(d):
    """Cross-sections A-A' and B-B' with ScS as reference: ScS kept, and ScS removed."""
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 2.95), sharex=True, sharey=True)
    for r, hide in enumerate((False, True)):
        for c, (x, total, count) in enumerate(images(d, "DZ", "ScS", hide)):
            im = section(axes[r, c], x, total)
            panel(axes[r, c], "abcd"[2 * r + c], f"{'AB'[c]}\u2013{'AB'[c]}\u2032, ScS {'removed' if hide else 'kept'}")
            a, b = (M.great_circle(*p, *q) for p, q in (M.SUPPLEMENT["DZ"[c]], M.SUPPLEMENT["ZD"[c]]))
            apart = np.array([distance_azimuth(y, z, b[0], b[1])[0].min() for y, z in zip(a[0], a[1])])
            axes[r, c].plot([x[np.argmin(apart)]] * 2, [500, 579], color=INK, lw=1)
        axes[r, 0].set_ylabel(F.HEIGHT)
    for ax in axes[1]:
        ax.set_xlabel(F.ALONG)
    for ax in axes[:, 0]:
        F.published_box(ax, "southeast")
        F.published_box(ax, "northwest")
    fig.subplots_adjust(hspace=0.16, wspace=0.06, left=0.08, right=0.9, top=0.93, bottom=0.13)
    bars(fig, im, [0.915, 0.13, 0.014, 0.8], F.AMPLITUDE, STACK_TICKS)
    save(fig, f"{d['name']}/figure2")


def fig_2_near(d, aperture=3.0):
    """Figure 2 again as a mean over the seismograms that can reflect near each point (S peak = 100%)."""
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 2.95), sharex=True, sharey=True)
    for r, ref in enumerate(("ScS", "S")):
        for c, (x, mean, count) in enumerate(images(d, "DZ", ref, False, aperture=aperture, mean=True)):
            mean = np.where(count >= 10, 100 * mean, np.nan)
            axes[r, c].set_facecolor("#e4e5e0")
            im = section(axes[r, c], x, mean * MEAN_SCALE)
            panel(axes[r, c], "abcd"[2 * r + c], f"{'AB'[c]}\u2013{'AB'[c]}\u2032, {ref} as reference")
        axes[r, 0].set_ylabel(F.HEIGHT)
    for ax in axes[1]:
        ax.set_xlabel(F.ALONG)
    fig.subplots_adjust(hspace=0.16, wspace=0.06, left=0.08, right=0.9, top=0.93, bottom=0.13)
    box = fig.add_axes([0.915, 0.13, 0.014, 0.8])
    bar = fig.colorbar(im, cax=box, ticks=STACK_TICKS)
    bar.ax.set_yticklabels([f"{q / MEAN_SCALE:.1f}".replace("-", "\u2212") for q in STACK_TICKS])
    bar.set_label("Mean amplitude (% of S)", labelpad=4)
    bar.outline.set_linewidth(0.5)
    save(fig, f"{d['name']}/figure2_near")


def fig_3(d):
    """A-A' relative to ScS in PREM and in three tomography models."""
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 2.95), sharex=True, sharey=True)
    for k, (model, name) in enumerate(MODELS):
        ax = axes.flat[k]
        x, total, count = images(d, "D", "ScS", False, model)[0]
        im = section(ax, x, total)
        panel(ax, "abcd"[k], f"A\u2013A\u2032, {name}")
    for ax in axes[1]:
        ax.set_xlabel(F.ALONG)
    for ax in axes[:, 0]:
        ax.set_ylabel(F.HEIGHT)
    fig.subplots_adjust(hspace=0.16, wspace=0.06, left=0.08, right=0.9, top=0.93, bottom=0.13)
    bars(fig, im, [0.915, 0.13, 0.014, 0.8], F.AMPLITUDE, STACK_TICKS)
    save(fig, f"{d['name']}/figure3")


def fig_4(d):
    """Drawing of the paper's interpretation above the image it explains. The drawing holds no data."""
    fig = plt.figure(figsize=(4.8, 4.35))
    ax = fig.add_axes([0.13, 0.465, 0.74, 0.483])
    # A slab that sinks from above and folds back and forth on the core
    turns = np.array([(1010, 1040), (930, 760), (880, 560), (760, 430), (700, 370), (760, 325), (1130, 300), (1190, 262), (1130, 228), (760, 205), (700, 168), (760, 132), (1130, 108), (1190, 72), (1130, 44), (720, 40)], float)
    s = np.linspace(0, len(turns) - 1, 600)
    x, y = (make_interp_spline(np.arange(len(turns)), turns[:, k], 2)(s) for k in (0, 1))
    ax.plot(x, np.maximum(y, 40), color="#2f6db5", lw=11.5, solid_capstyle="round", solid_joinstyle="round", zorder=2)
    ax.plot([0, 640], [172, 172], color=INK, lw=1.3, ls=(0, (5, 2)), zorder=4)
    ax.plot([660, 1690], [272, 272], color=INK, lw=1.3, ls=(0, (5, 2)), zorder=4)
    for x0, y0, text in ((575, 75, "S*1"), (1315, 75, "S*2")):
        ax.plot([x0], [y0], "o", ms=15, color="#d0472f", mew=0, zorder=5)
        ax.text(x0, y0, text, color="white", ha="center", va="center", fontsize=6.5, zorder=6)
    ax.text(1000, 700, "cold slab, folded\non the core", color="#2f6db5", fontsize=7, va="center")
    ax.text(30, 205, "perovskite above,\npost-perovskite below", fontsize=7, va="bottom")
    ax.text(1280, 300, "boundary 100 km\nhigher in the slab", fontsize=7, va="bottom")
    ax.set_xlim(0, 1690)
    ax.set_ylim(0, 1000)
    ax.set_aspect("equal")
    ax.set_xticks([0, 500, 1000, 1500], [])
    ax.set_yticks([0, 200, 400, 600, 800])
    ax.set_ylabel("Height above the core (km)")
    panel(ax, "a", "Drawing of the interpretation of 2006 (not data)")
    low = fig.add_axes([0.13, 0.115, 0.74, 0.28])
    km, total, count = images(d, "D")[0]
    im = section(low, km, total)
    low.set_xlabel(F.ALONG)
    low.set_ylabel(F.HEIGHT)
    panel(low, "b", "Image along A\u2013A\u2032 (data)")
    bars(fig, im, [0.89, 0.13, 0.02, 0.25], "Weighted sum", STACK_TICKS)
    save(fig, f"{d['name']}/figure4")


# ---------------------------------------------------------------- supplementary figures

def fresnel(depth, distance, period, z=2650.0):
    """Half axes (km along and across the path) of the zone where a reflection at depth z is late by less than half a period.

    Along the path the direct legs end about 400 km from the middle, where the wave is only 1 s late. The delay grows
    with the square of the offset, which gives the length beyond.
    """
    model = TT.Shells(*TT.read_model(), extra=[depth, z])
    down, up = (np.where(TT.GRID <= upward[0], legs[0], np.nan) for legs, upward in (TT.leg_table(model, np.array([z]), h) for h in (depth, 0.0)))
    grid = TT.GRID[1] * np.arange(len(down))
    time = lambda q: np.interp(q, grid, np.nan_to_num(down, nan=1e9)) + 0
    back = lambda q: np.interp(q, grid, np.nan_to_num(up, nan=1e9)) + 0
    along = np.arange(-15, 15.01, 0.05)
    first = np.arange(20, distance - 20, 0.05)
    x0 = first[np.argmin(time(first) + back(distance - first))]
    a, b = np.radians(x0), np.radians(distance - x0)
    least = time(x0) + back(distance - x0)
    line = time(x0 + along) + back(distance - x0 - along) - least
    w = np.radians(along)
    side = time(np.degrees(np.arccos(np.cos(a) * np.cos(w)))) + back(np.degrees(np.arccos(np.cos(b) * np.cos(w)))) - least
    size = np.pi / 180 * (TT.EARTH - z)
    direct = (line < 100) & (np.abs(along) > 1)
    growth = np.median(line[direct] / along[direct] ** 2)                    # s per square degree
    return [np.sqrt(period / 2 / growth) * size, np.abs(along[side < period / 2]).max() * size], x0 / distance


def fig_S1(d):
    """Map of the twelve profiles, focal mechanisms, reflection points, Fresnel zone and imaging grid."""
    from obspy.imaging.beachball import beach
    projection = ccrs.Mercator(central_longitude=-95)
    fig = plt.figure(figsize=(5.2, 6.1))
    ax = map_axes(fig, [0.08, 0.05, 0.9, 0.9], projection, (-128, -52, -36, 48))
    for r in d["rows"]:
        inside(r)
    many = len(d["rows"]) > 500
    y, x = np.array([r["bounce"] for r in d["rows"]]).T
    ax.plot(x, y, ".", ms=0.9 if many else 2.2, color="#1f6fd0", transform=FLAT, zorder=3, rasterized=many)
    places = np.array(sorted({(r["lon"], r["lat"]) for r in d["rows"]}))
    ax.plot(places[:, 0], places[:, 1], "^", ms=1.8 if many else 3, color="#c22f1f", mew=0, transform=FLAT, zorder=4, rasterized=many)
    for name, (a, b) in M.SUPPLEMENT.items():
        lat, lon, _ = M.great_circle(*a, *b)
        ax.plot(lon, lat, color="#00906f", lw=1.2 if name in "DZ" else 0.6, transform=FLAT, zorder=5)
        for (y0, x0), text, shift in ((a, name, -1.2), (b, name + "\u2032", 1.2)):
            if name in "AFUZ":
                ax.text(x0, y0 + shift, text, fontsize=7, ha="center", va="center", transform=FLAT, zorder=6, path_effects=[withStroke(linewidth=2, foreground="white")])
    west, east, south, north = BOX
    ax.plot([west, east, east, west, west], [south, south, north, north, south], color=INK, lw=0.7, ls=(0, (4, 2)), transform=FLAT, zorder=2)
    events = sorted({r["event"] for r in d["rows"]}, key=lambda i: F.EVENTS[i]["lat"])
    # Mechanisms stand in three blocks in the Pacific, one per group of earthquakes, with their dates
    if len(events) <= 40:
        for g, west_side, top in (("Central", -121, -8.0), ("North", -101, -12.0), ("South", -101, -20.5)):
            part = [i for i in events if earthquake_group(F.EVENTS[i]) == g]
            ax.text(west_side - 3, top + 3.6, f"{g} earthquakes", fontsize=6.5, color=F.GROUP_LOOK[g][0], fontweight="bold", transform=FLAT, va="center")
            for k, i in enumerate(sorted(part)):
                e = F.EVENTS[i]
                lon0, lat0 = west_side + 8.5 * (k % 2), top - 5.6 * (k // 2)
                ax.add_collection(beach(e["tensor"], xy=projection.transform_point(lon0, lat0, FLAT), width=370000, linewidth=0.4, facecolor=F.GROUP_LOOK[g][0], zorder=7))
                ax.text(lon0, lat0 - 2.6, e["time"][:10], fontsize=5.2, ha="center", va="center", transform=FLAT)
    for i in events:
        ax.plot(F.EVENTS[i]["lon"], F.EVENTS[i]["lat"], "*", ms=6, color=F.GROUP_LOOK[earthquake_group(F.EVENTS[i])][0], mec=INK, mew=0.35, transform=FLAT, zorder=6)
    depth, distance = float(np.mean([r["depth"] for r in d["rows"]])), float(np.mean([r["distance"] for r in d["rows"]]))
    direction = np.radians(np.median([distance_azimuth(*r["bounce"], r["lat"], r["lon"])[1] for r in d["rows"][::max(1, len(d["rows"]) // 200)]]))
    lat0, lon0 = 5.0, -114.0                                 # beside the profiles, so that nothing is covered
    ax.text(lon0, lat0 + 11.2, "Fresnel zones at 2,650 km,\nperiods 6 s and 3 s", fontsize=6.5, ha="center", va="center", transform=FLAT)
    sizes = {}
    for period, look in ((6.0, "-"), (3.0, "-")):
        (along, across), _ = fresnel(depth, distance, period)
        w = np.linspace(0, 2 * np.pi, 100)
        n = (along * np.cos(w) * np.cos(direction) - across * np.sin(w) * np.sin(direction)) / M.KM_PER_DEGREE
        e = (along * np.cos(w) * np.sin(direction) + across * np.sin(w) * np.cos(direction)) / M.KM_PER_DEGREE
        ax.plot(lon0 + e / np.cos(np.radians(lat0)), lat0 + n, look, color=INK, lw=0.9, transform=FLAT, zorder=8)
        sizes[f"{period:.0f}"] = [round(2 * float(along)), round(2 * float(across))]
    print("  Fresnel zones at 2650 km, km along and across the path, by period (s):", sizes)
    (HERE / f"data/fresnel_{d['name']}.json").write_text(json.dumps(sizes))
    distance_scale(ax, -80, -31, 1000)
    save(fig, f"{d['name']}/supplementary1")


def fig_S2(d):
    """A-A' for each group of earthquakes, with ScS and with S as reference, and the number of seismograms."""
    fig, axes = plt.subplots(5, 2, figsize=(WIDTH, 6.9), sharex=True, sharey=True)
    kept = []
    for c, ref in enumerate(("ScS", "S")):
        for r, name in enumerate((*GROUPS, "All")):
            x, total, count = images(d, "D", ref, False, None, name)[0]
            im = section(axes[r, c], x, total)
            panel(axes[r, c], "abcdefghij"[2 * r + c], f"{name} ({d['n'][name]:,} seismograms), {ref} as reference")
        kept.append((x, count))
    top = top_hits([k[1] for k in kept])
    for c, (x, count) in enumerate(kept):
        dots = section(axes[4, c], x, count, top)
        panel(axes[4, c], "ij"[c], "Number of seismograms, all earthquakes")
        axes[4, c].set_xlabel(F.ALONG)
    for ax in axes[:, 0]:
        ax.set_ylabel(F.HEIGHT)
    fig.subplots_adjust(hspace=0.16, wspace=0.06, left=0.08, right=0.9, top=0.965, bottom=0.06)
    bars(fig, im, [0.915, 0.36, 0.014, 0.5], F.AMPLITUDE, STACK_TICKS)
    bars(fig, dots, [0.915, 0.075, 0.014, 0.13], "Seismograms", np.linspace(0, top, 3))
    save(fig, f"{d['name']}/supplementary2")


def many_sections(d, columns, names, file, model_columns=False):
    """Profiles down, choices across. columns: (title, reference, ScS removed, model)."""
    fig, axes = plt.subplots(len(names), len(columns), figsize=(WIDTH, 0.35 + 0.66 * len(names)), sharex=True, sharey=True)
    for c, (title, ref, hide, model) in enumerate(columns):
        for r, (x, total, count) in enumerate(images(d, names, ref, hide, model)):
            ax = axes[r, c]
            im = section(ax, x, total)
            ax.set_xticks([0, 800, 1600])
            ax.set_yticks([0, 400])
            ax.tick_params(labelsize=6)
            if c == 0:
                ax.set_ylabel(f"{names[r]}\u2013{names[r]}\u2032", rotation=0, ha="right", va="center", labelpad=6, fontweight="bold")
        panel(axes[0, c], "abcd"[c], title)
    fig.subplots_adjust(hspace=0.1, wspace=0.06, left=0.085, right=0.905, top=0.95, bottom=0.095)
    fig.text(0.495, 0.012, "Distance along the core\u2013mantle boundary (km), and height above the core (km)", ha="center", fontsize=7.5)
    bars(fig, im, [0.92, 0.2, 0.013, 0.6], F.AMPLITUDE, STACK_TICKS)
    save(fig, f"{d['name']}/{file}")


def fig_S3(d):
    """The twelve profiles in PREM with both reference phases, ScS kept and removed."""
    columns = [("ScS as reference", "ScS", False, None), ("ScS removed", "ScS", True, None), ("S as reference", "S", False, None), ("S reference, ScS removed", "S", True, None)]
    many_sections(d, columns, "ABCDEF", "supplementary3a")
    many_sections(d, columns, "UVWXYZ", "supplementary3b")


def fig_S4(d):
    """Six profiles in PREM and three tomography models, for both reference phases, ScS kept and removed."""
    for letter, ref, hide in (("a", "ScS", False), ("b", "ScS", True), ("c", "S", False), ("d", "S", True)):
        many_sections(d, [(name, ref, hide, model) for model, name in MODELS], "ABCDEF", f"supplementary4{letter}")


def fig_S5(d):
    """Horizontal slices at seven depths: images and numbers of seismograms, ScS removed and kept."""
    lon, lat = np.arange(BOX[0], BOX[1] + 0.01, 0.2), np.arange(BOX[2], BOX[3] + 0.01, 0.2)
    points = [q.ravel() for q in np.meshgrid(lat, lon, indexing="ij")]
    depths = (2560, 2610, 2670, 2710, 2760, 2810, 2860)
    fig = plt.figure(figsize=(5.9, 9.3))
    out = {}
    for hide in (True, False):
        total, count = M.stack(M.prepare(d["rows"], "ScS", hide), *points)
        out[hide] = [q.reshape(len(lat), len(lon), -1) for q in (M.weighted(total, count) * d["scale"], count)]
    top = top_hits([out[h][1] for h in out])
    for r, z in enumerate(depths):
        k = int(np.argmin(np.abs(M.DEPTHS - z)))
        for c, (hide, what) in enumerate(((True, 0), (False, 0), (True, 1), (False, 1))):
            ax = fig.add_axes([0.095 + 0.215 * c, 0.885 - 0.1325 * r, 0.205, 0.13], projection=ccrs.Mercator(central_longitude=-90))
            ax.set_extent((BOX[0], BOX[1], BOX[2], BOX[3]), FLAT)
            look = dict(cmap=HITS, vmin=0, vmax=top) if what else dict(cmap=STACK_COLORS, norm=STACK_NORM)
            im = ax.pcolormesh(lon, lat, out[hide][what][:, :, k], transform=FLAT, shading="nearest", rasterized=True, **look)
            ax.add_feature(cfeature.COASTLINE.with_scale("50m"), linewidth=0.35, edgecolor=INK)
            for name in "DZ":
                a, b = M.SUPPLEMENT[name]
                y, x, _ = M.great_circle(*a, *b)
                ax.plot(x, y, color=INK, lw=0.5, transform=FLAT)
            ax.spines["geo"].set_linewidth(0.5)
            lines = ax.gridlines(draw_labels=False, linewidth=0.2, color="#777777", xlocs=np.arange(-100, -70, 10), ylocs=np.arange(0, 21, 10))
            lines.bottom_labels, lines.right_labels = r == len(depths) - 1, c == 3
            lines.xlabel_style = lines.ylabel_style = {"size": 6}
            if r == c == 0:
                distance_scale(ax, -94.5, -4.6, 500, "core")
            if r == 0:
                panel(ax, "abcd"[c], ("ScS removed", "ScS kept")[c % 2] + (", hits" if what else ""))
            if c == 0:
                ax.text(-0.06, 0.5, f"{TT.EARTH - TT.CORE - z:.0f} km", transform=ax.transAxes, ha="right", va="center", rotation=90, fontsize=7)
            if what:
                hits = im
            else:
                image = im
    fig.text(0.02, 0.555, "Height above the core", rotation=90, va="center", fontsize=7.5)
    bars(fig, image, [0.13, 0.035, 0.35, 0.011], F.AMPLITUDE if d["scale"] == 1 else "Sum of amplitudes, scaled", STACK_TICKS)
    bars(fig, hits, [0.56, 0.035, 0.35, 0.011], "Number of seismograms", np.linspace(0, top, 3))
    save(fig, f"{d['name']}/supplementary5")


def pulse(t):
    """Gaussian with peak 1, 1 s wide at half its height: in print the scatterers are only 10 to 20 km thick."""
    return np.exp(-4 * np.log(2) * t ** 2)


@lru_cache(maxsize=None)
def one_leg(depth, z):
    return np.nan_to_num(TT.leg_table(TT.Shells(*TT.read_model(), extra=[depth, z]), np.array([z]), depth)[0][0], nan=-1e9)


def leg_times(depth, z, distance):
    """Travel time (s) of a leg from a point at depth z to depth 'depth' at each distance (degrees)."""
    table = one_leg(depth, z)
    return np.interp(distance, TT.GRID[1] * np.arange(len(table)), table)


def fig_S6(d):
    """What the image makes of two point scatterers, seen by the real earthquakes and stations."""
    lat, lon, x = M.great_circle(*M.SUPPLEMENT["D"][0], *M.SUPPLEMENT["D"][1])
    x = x * M.KM_PER_DEGREE
    points = [(490, 240), (900, 340)]                        # km along D-D', km above the core
    t = P.DT * np.arange(len(d["rows"][0]["trace"])) - P.BEFORE
    rows, model = [], {}
    for r in d["rows"]:
        h = r["depth"]
        if h not in model:
            s = TT.Shells(*TT.read_model(), extra=[h])
            grid = np.arange(60, 90.01, 0.1)
            model[h] = grid, TT.s_time(s, h, grid), TT.scs_time(s, h, grid)
        grid, s, scs = model[h]
        s, scs = np.interp(r["distance"], grid, s), np.interp(r["distance"], grid, scs)
        y = pulse(t) + 0.3 * pulse(t - scs + s)
        for km, height in points:
            k, z = int(np.argmin(np.abs(x - km))), TT.EARTH - TT.CORE - height
            a = leg_times(h, z, distance_azimuth(r["elat"], r["elon"], lat[k], lon[k])[0])
            b = leg_times(0.0, z, distance_azimuth(r["lat"], r["lon"], lat[k], lon[k])[0])
            if a > 0 and b > 0:
                y += 0.15 * pulse(t - a - b + s)
        rows.append(dict(r, trace=y, s=P.BEFORE, scs=P.BEFORE + scs - s))
    made = dict(d, rows=rows, ready={}, late={})
    fig, axes = plt.subplots(8, 2, figsize=(6.3, 9.4), sharex=True, sharey=True)
    out = [(line, g, *images(made, line, "ScS", False, None, g)[0]) for line in "DU" for g in (*GROUPS, "All")]
    top = top_hits([q[4] for q in out])
    for r, (line, g, km, total, count) in enumerate(out):
        im = section(axes[r, 0], km, total)
        hits = section(axes[r, 1], km, count, top)
        panel(axes[r, 0], "abcdefgh"[r], f"{line}\u2013{line}\u2032, {g} ({d['n'][g]:,} synthetic seismograms)")
        panel(axes[r, 1], "", f"   {line}\u2013{line}\u2032, {g}: number of seismograms", dx=-11)
        for ax in axes[r]:
            for where, height in (points if line == "D" else [(850, 240)]):
                ax.plot(where, height, "o", ms=4.5, mfc="none", mec=INK, mew=0.8)
        axes[r, 0].set_ylabel(F.HEIGHT)
    for ax in axes[-1]:
        ax.set_xlabel(F.ALONG)
    fig.subplots_adjust(hspace=0.3, wspace=0.08, left=0.09, right=0.89, top=0.975, bottom=0.045)
    bars(fig, im, [0.915, 0.55, 0.014, 0.35], F.AMPLITUDE, STACK_TICKS)
    bars(fig, hits, [0.915, 0.12, 0.014, 0.3], "Number of seismograms", np.linspace(0, top, 3))
    save(fig, f"{d['name']}/supplementary6")


def slanted(ax, t, traces, offsets, shift, height, **look):
    for y, o, s in zip(traces, offsets, shift):
        ax.plot(t + s, o + height * y, **look)


def fig_S7(d):
    """Three observed seismograms with a negative phase; synthetics for a slow layer at the base; their velocity models."""
    import wavefield as W
    fig = plt.figure(figsize=(WIDTH, 5.2))
    ax = fig.add_axes([0.07, 0.6, 0.55, 0.36])
    event = F.NUMBER[2]                                       # 23-24 May 1993
    t = P.DT * np.arange(int(P.LENGTH / P.DT)) - P.BEFORE
    for r in M.load_traces("original", F.EVENTS, only=[event], everything=True):
        name = r["station"].split(".")[-1]
        if name in ("MHC", "PKD1", "ISA"):
            time = t + P.BEFORE - r["scs"]
            ax.plot(time, r["distance"] + 0.7 * r["trace"], color=INK, lw=0.9)
            ax.plot([r["s"] - r["scs"]] * 2, [r["distance"] + 0.72, r["distance"] + 0.86], color="#1f6fd0", lw=1.2)
            ax.text(64, r["distance"], f"{name}", fontsize=7, va="center")
    # Upper left: the traces that divided these seismograms, on the same time scale
    z = np.load(RAW.parent / f"processed/original/{event}.npz")
    corners = {float(c) for s, c in zip(z["station"], z["highpass"]) if str(s).split(".")[-1] in ("MHC", "PKD1", "ISA")}
    ax.text(-73.5, 80.72, "divided by", fontsize=6.5, color=F.PULSE, va="center")
    for k, (label, time, x) in enumerate(q for q in F.new_pulses(z) if float(q[0].split()[0]) in corners):
        near = np.abs(time) <= 14
        ax.plot(time[near] - 59, 80.1 - 0.5 * k + 0.4 * x[near], color=F.PULSE, lw=1.0)
        ax.text(-43.5, 80.1 - 0.5 * k, label, fontsize=6.5, color=F.PULSE, va="center")
    ax.axvline(0, color=SOFT, lw=0.6, ls=(0, (4, 2)), zorder=0)
    ax.axvline(-7.3, color="#c22f1f", lw=0.6, ls=(0, (4, 2)), zorder=0)
    ax.text(0.6, 80.35, "ScS", fontsize=7)
    ax.text(-8, 80.35, "S*2", fontsize=7, color="#c22f1f", ha="right")
    ax.set_xlim(-75, 62)
    ax.set_ylim(75.6, 80.9)
    ax.set_xlabel("Time after ScS (s)")
    ax.set_ylabel("Distance (degrees)")
    panel(ax, "a", "Observed, 24 May 1993, depth 221 km")
    low = fig.add_axes([0.07, 0.075, 0.55, 0.415])
    names = ("bin1", "lvz1", "lvz2", "lvz3", "lvz4")
    first = []                                                 # time of S before ScS in every model
    for k, name in enumerate(names):
        time, y = synthetic(name, 80.0)
        late = time[np.argmax(np.where((time > 12) & (time < 32), y[0], -9))]
        first.append(-late)
        low.plot(time - late, 4 - k + 0.75 * y[0], color=INK, lw=0.9, zorder=3)
        low.text(12.6, 4.1 - k, "Bin 1" if name == "bin1" else f"LVZ {name[-1]}", fontsize=7, ha="right", va="bottom")
    first = np.array(first)
    # Everything above the slow layer is the same in all models, so these waves follow S equally late.
    for text, after, where, up in (("S", 0, slice(0, 5), 0.93), ("Scd", 6.5, slice(0, 5), 0.42), ("Sbc", 8.6, slice(0, 5), 0.42), ("SdS", 11.2, slice(1, 5), 0.38), ("ScS", None, slice(0, 5), 0.42)):
        x = (first + after if after is not None else 0 * first)[where]
        level = 4.0 - np.arange(5)[where]
        low.plot(np.r_[x[0], x], np.r_[level[0] + up - 0.08, level], color=SOFT, lw=0.6, ls=(0, (4, 2)), zorder=1)
        low.text(x[0] + (0.9 if text == "Sbc" else 0), level[0] + up, text, fontsize=7, ha="center", va="bottom", color=INK)
    low.set_xlim(-32, 13)
    low.set_ylim(-0.45, 5.25)
    low.set_yticks([])
    low.set_xlabel("Time after ScS (s)")
    panel(low, "b", "Synthetic seismograms at 80\u00b0")
    v = fig.add_axes([0.73, 0.075, 0.25, 0.885])
    z, vs = TT.read_model()
    v.plot(vs, z, color=SOFT, lw=0.9, ls=(0, (4, 2)), label="PREM")
    for name, color, width in (("bin1", INK, 1.8), ("lvz1", "#1f6fd0", 1.2), ("lvz2", "#00906f", 1.2), ("lvz3", "#c98500", 1.2), ("lvz4", "#c22f1f", 1.2)):
        radius, both, _ = W.profile(name)
        v.plot(both[0], TT.EARTH - radius, color=color, lw=width, label="Bin 1" if name == "bin1" else f"LVZ {name[-1]}", zorder=5 if name != "bin1" else 4)
    v.set_xlim(6.5, 7.5)
    v.set_ylim(2891, 2200)
    v.set_xlabel("S velocity (km/s)")
    v.set_ylabel("Depth (km)")
    v.legend(loc="upper left", handlelength=1.6)
    panel(v, "c", "Models")
    save(fig, f"{d['name']}/supplementary7")


def step_model(ax, colors=True):
    """The step model: 1.5% jump in velocity, 170 km above the core before the step and 270 km behind it."""
    z, vs = TT.read_model()
    km = np.arange(0, 1691, 10.0)
    v = np.array([np.interp(TT.EARTH - TT.CORE - HEIGHTS, z, vs) * np.where(HEIGHTS < (170 if x < STEP_AT else 270), 1.015, 1) for x in km])
    im = ax.pcolormesh(km, HEIGHTS, v.T, cmap=VS, vmin=6.7, vmax=7.5, shading="nearest", rasterized=True)
    ax.text(300, 120, "170 km", ha="center", va="center", fontsize=7)
    ax.text(1250, 215, "270 km", ha="center", va="center", fontsize=7)
    ax.set_aspect("equal")
    ax.set_xlim(0, 1690)
    ax.set_ylim(0, 579)
    ax.set_yticks([0, 200, 400])
    return im


def step_events():
    """Mean source of each group of the paper's earthquakes: {group: (lat, lon, depth)}."""
    out = {}
    for g, numbers in F.GROUPS.items():
        e = [F.EVENTS[F.NUMBER[n]] for n in numbers]
        out[g] = tuple(float(np.mean([x[q] for x in e])) for q in ("lat", "lon", "depth"))
    return out


def fig_S8(d):
    """The step model with the paths of two reflections, and three synthetic seismograms at 78 degrees."""
    fig = plt.figure(figsize=(WIDTH, 2.7))
    ax = fig.add_axes([0.07, 0.36, 0.4, 0.5])
    im = step_model(ax)
    source = float(_synthetics("step_South")["depth"])
    for name, km, height in (("1", 500, 170), ("2", 960, 270)):
        angle, radius, _ = mirror_path(source, 78.0, height)
        for side in (-1, 1):
            ax.plot(km + side * angle * TT.CORE, radius - TT.CORE, color=INK, lw=0.9)
        ax.text(km, height + 35, name, ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.set_ylabel(F.HEIGHT)
    ax.set_xlabel(F.ALONG)
    panel(ax, "a", "Model: velocity 1.5% higher below the step")
    bars(fig, im, [0.12, 0.09, 0.3, 0.035], "S velocity (km/s)", [6.8, 7.0, 7.2, 7.4])
    low = fig.add_axes([0.55, 0.19, 0.43, 0.7])
    times = {}
    for k, (name, text) in enumerate((("step_South", "1: reflector at 170 km"), ("step_second", "2: reflector at 270 km"), ("jump2", "layered model, 2% jump"))):
        t, y = synthetic(name, 78.0)
        y = y[0]
        low.plot(t, 2 - k + 0.8 * y, color=INK, lw=1)
        low.text(-9, 2.12 - k, text, fontsize=7, ha="right", va="bottom")
        scd = np.argmax(np.where((t > 5) & (t < 12), y, -9))
        sbc = np.argmin(np.where((t > t[scd]) & (t < t[scd] + 4), y, 9))
        scs = np.argmax(np.where((t > 14) & (t < 25), y, -9))
        times[name] = dict(Scd=round(float(t[scd]), 1), Sbc=round(float(t[sbc]), 1), ScS=round(float(t[scs]), 1))      # s after S
        for phase, j, up in (("S", int(np.argmin(np.abs(t))), 0.04), ("Scd", scd, 0.05), ("Sbc", sbc, -0.05), ("ScS", scs, 0.05)):
            low.text(t[j] + (1.6 if phase == "S" else 0), 2 - k + 0.8 * y[j] + (up if phase != "S" else -0.12), phase, fontsize=6.5, ha="left" if phase == "S" else "center", va="bottom" if up > 0 else "top", color=SOFT)
    low.set_xlim(-45, 40)
    low.set_ylim(-0.35, 3.0)
    low.set_yticks([])
    low.set_xlabel("Time after S (s)")
    panel(low, "b", "Synthetic seismograms at 78\u00b0")
    print("  s after S:", times)
    (HERE / "data/synthetic_times.json").write_text(json.dumps(times, indent=1))
    save(fig, f"{d['name']}/supplementary8")


STRONGER = 1.7            # the synthetic reflections are weaker than the observed ones, and the paper prints no numbers on its scale


def fig_S9(d):
    """Images of synthetic seismograms for the step model, one mean source per group of earthquakes."""
    rows = []
    for g, (lat, lon, depth) in step_events().items():
        model = TT.Shells(*TT.read_model(), extra=[depth])
        part = [r for r in d["rows"] if r["group"] == g]
        distances = distance_azimuth(lat, lon, np.array([r["lat"] for r in part]), np.array([r["lon"] for r in part]))[0]
        gaps = TT.scs_time(model, depth, distances) - TT.s_time(model, depth, distances)
        for r, x, gap in zip(part, distances.tolist(), gaps):
            t, y = synthetic(f"step_{g}", x)
            near, late = np.abs(t) < 4, np.abs(t - gap) < 3
            rows.append(dict(event=g, elat=lat, elon=lon, depth=depth, station=r["station"], lat=r["lat"], lon=r["lon"], distance=x, group=g, trace=y[0],
                             s=P.BEFORE + t[near][np.argmax(y[0][near])], scs=P.BEFORE + t[late][np.argmax(y[0][late])]))
    made = dict(d, rows=rows, ready={}, late={})
    found = {}                      # height of the largest mean amplitude between 110 and 420 km, where each group sees its reflector
    fig = plt.figure(figsize=(WIDTH, 6.9))
    ax = fig.add_axes([0.29, 0.85, 0.4, 0.12])
    im = step_model(ax)
    panel(ax, "a", "Model")
    ax.set_ylabel(F.HEIGHT)
    bars(fig, im, [0.72, 0.855, 0.012, 0.11], "S velocity (km/s)", [6.8, 7.2])
    for c, ref in enumerate(("ScS", "S")):
        for r, g in enumerate(("North", "Central", "South", "All")):
            ax = fig.add_axes([0.08 + 0.42 * c, 0.64 - 0.192 * r, 0.4, 0.135])
            x, total, count = images(made, "D", ref, False, None, g)[0]
            im = section(ax, x, STRONGER * total)
            if g in ("Central", "South"):
                part = (x > 800) & (x < 1100) if g == "Central" else (x > 350) & (x < 650)
                mean, km = np.nanmean(images(made, "D", ref, False, None, g, mean=True)[0][1][part], 0), HEIGHTS
                area = (km > 110) & (km < 420)
                found[f"{g} {ref}"] = float(km[area][np.nanargmax(mean[area])])
            panel(ax, "bcdefghi"[2 * r + c], f"{g}, {ref} as reference")
            ax.plot([0, STEP_AT, STEP_AT, 1690], [170, 170, 270, 270], color=INK, lw=0.6, ls=(0, (4, 2)))
            if c:
                ax.set_yticklabels([])
            else:
                ax.set_ylabel(F.HEIGHT)
            if r == 3:
                ax.set_xlabel(F.ALONG)
            else:
                ax.set_xticklabels([])
    bar = fig.colorbar(im, cax=fig.add_axes([0.92, 0.2, 0.014, 0.45]), ticks=STACK_TICKS)
    bar.ax.set_yticklabels([f"{q / STRONGER:.1f}".replace("-", "\u2212") for q in STACK_TICKS])
    bar.set_label(F.AMPLITUDE, labelpad=4)
    bar.outline.set_linewidth(0.5)
    (HERE / f"data/synthetic_step_{d['name']}.json").write_text(json.dumps(found, indent=1))
    save(fig, f"{d['name']}/supplementary9")


def fig_S10(d):
    """The southern earthquakes moved by 40 km up, down, toward and away from the stations."""
    south = np.degrees(40 / TT.EARTH)
    cases = [("as cataloged", {}), ("40 km shallower", dict(depth=-40)), ("40 km deeper", dict(depth=40)), ("40 km closer", dict(move=south)), ("40 km farther", dict(move=-south))]
    fig, axes = plt.subplots(5, 2, figsize=(WIDTH, 6.9), sharex=True, sharey=True)
    center = np.mean([(r["lat"], r["lon"]) for r in d["rows"]], 0)
    for k, (text, change) in enumerate(cases):
        rows = []
        for r in d["rows"]:
            if r["group"] == "South" and change:
                r = dict(r, depth=r["depth"] + change.get("depth", 0))
                if "move" in change:
                    az = np.radians(distance_azimuth(r["elat"], r["elon"], *center)[1])
                    r["elat"] += change["move"] * np.cos(az)
                    r["elon"] += change["move"] * np.sin(az) / np.cos(np.radians(r["elat"]))
                r["distance"] = float(distance_azimuth(r["elat"], r["elon"], r["lat"], r["lon"])[0])
            rows.append(r)
        made = dict(d, rows=rows, ready={}, late={})
        for c, ref in enumerate(("ScS", "S")):
            x, total, count = images(made, "D", ref)[0]
            im = section(axes[k, c], x, total)
            panel(axes[k, c], "abcdefghij"[2 * k + c], f"South earthquakes {text}, {ref} as reference")
        axes[k, 0].set_ylabel(F.HEIGHT)
    for ax in axes[-1]:
        ax.set_xlabel(F.ALONG)
    fig.subplots_adjust(hspace=0.16, wspace=0.06, left=0.08, right=0.9, top=0.965, bottom=0.06)
    bars(fig, im, [0.915, 0.25, 0.014, 0.5], F.AMPLITUDE, STACK_TICKS)
    save(fig, f"{d['name']}/supplementary10")


@lru_cache(maxsize=None)
def reflection_times(depth, heights):
    """Times (s) of a flat reflector at each height, for an earthquake at the given depth: (heights, distances).

    Velocities below the core-mantle boundary, needed for heights below zero, continue those of the lowermost mantle.
    """
    z, vs = TT.read_model()
    z, vs = np.r_[z, z[-1] + 400], np.r_[vs, vs[-1]]
    model = TT.Shells(z, vs, extra=[depth, *(TT.EARTH - TT.CORE - h for h in heights)])
    # Every ray is followed once through all shells. A leg is then a difference of running sums from the top down.
    p = np.linspace(330, 600, 5000)
    x, t = tomography._pieces(model, p, 0, TT.EARTH)
    x, t = (np.cumsum(q[:, ::-1], 1)[:, ::-1] for q in (x, t))
    top = int(np.argmin(np.abs(model.rb - (TT.EARTH - depth))))        # first shell above the earthquake
    out = []
    for h in heights:
        k = int(np.argmin(np.abs(model.rb - TT.CORE - h)))
        ok = p < model.nb[k]                                           # rays that reach the depth of the reflector
        out.append(np.interp(REFLECTION_GRID, (2 * x[ok, k] - x[ok, top]), 2 * t[ok, k] - t[ok, top], right=np.nan))
    return np.array(out)


def reflection_amplitudes(rows, reference, heights, later=None):
    """Reading of every seismogram at the time of a flat reflector at each height above the core (seismograms, heights).

    later: leave out readings less than this many seconds after S.
    """
    ready = M.prepare(rows, reference)
    first = np.array([r["s"] + later for r in rows]) if later else np.zeros(len(rows))
    out = np.full((len(rows), len(heights)), np.nan)
    for i in range(len(ready["source"])):
        part = np.flatnonzero(ready["event"] == i)
        times = reflection_times(rows[part[0]]["depth"], tuple(float(h) for h in heights))
        distance = np.array([rows[k]["distance"] for k in part])
        for j in range(len(heights)):
            when = np.interp(distance, REFLECTION_GRID, times[j]) + ready["zero"][part]
            n = np.round(when / P.DT)
            ok = np.isfinite(n) & (n > 0) & (n < ready["traces"].shape[1]) & (when >= first[part])
            m = n[ok].astype(int)
            out[part[ok], j] = np.where(ready["live"][part[ok], m] > 0, ready["traces"][part[ok], m], np.nan)
    return out


def fig_S11(d):
    """Stacks for flat reflectors on the two sides of the step, with 95% ranges."""
    split, west, east, south, north = 5.0, -92.0, -88.0, 1.5, 14.0
    for r in d["rows"]:
        inside(r)
    parts = {"North": [r for r in d["rows"] if split <= r["bounce"][0] <= north and west <= r["bounce"][1] <= east],
             "South": [r for r in d["rows"] if south <= r["bounce"][0] < split and west <= r["bounce"][1] <= east]}
    heights = np.arange(-200, 601, 5.0)
    fig = plt.figure(figsize=(WIDTH, 3.9))
    ax = map_axes(fig, [0.05, 0.1, 0.24, 0.83], ccrs.Mercator(central_longitude=-90), (-98, -80, -3, 18), 5, detail="50m")
    y, x = np.array([r["bounce"] for r in d["rows"]]).T
    ax.plot(x, y, ".", ms=1.5 if len(x) < 500 else 0.6, color="#9a9a96", transform=FLAT, rasterized=True)
    result, random = {}, np.random.default_rng(1)
    for k, (name, rows) in enumerate(parts.items()):
        y, x = np.array([r["bounce"] for r in rows]).T
        color = F.GROUP_LOOK["Central" if name == "North" else "South"][0]
        ax.plot(x, y, ".", ms=2.4 if len(x) < 300 else 0.9, color=color, transform=FLAT, rasterized=True)
        a, b = (split, north) if name == "North" else (south, split)
        ax.plot([west, east, east, west, west], [a, a, b, b, a], color=INK, lw=0.7, transform=FLAT)
        ax.text(east + 0.6, (a + b) / 2, name, transform=FLAT, fontsize=7, va="center")
        for c, ref in enumerate(("S", "ScS")):
            v = reflection_amplitudes(rows, ref, heights)
            n = np.isfinite(v).sum(0)
            mean = np.nansum(v, 0) / np.maximum(n, 1)
            some = np.array([np.nansum(v[q], 0) / np.maximum(np.isfinite(v[q]).sum(0), 1) for q in random.integers(0, len(v), (300, len(v)))])
            unit = np.nanmax(np.where(np.abs(heights) < 60, mean, np.nan))      # amplitude of ScS = 1
            low, high = np.percentile(some, [2.5, 97.5], 0) / unit
            mean = np.where(n >= 5, mean / unit, np.nan)
            low, high = np.where(n >= 5, low, np.nan), np.where(n >= 5, high, np.nan)
            q = fig.add_axes([0.37 + 0.325 * c, 0.565 - 0.455 * k, 0.29, 0.365])
            q.fill_between(heights, low, high, color="#c9c9c5", lw=0)
            q.plot(heights, n / len(v), color=SOFT, lw=0.7, ls=(0, (4, 2)))
            q.plot(heights, mean, color=color, lw=1.3)
            q.axhline(0, color=INK, lw=0.5)
            area = (heights > 110) & (heights < 420)
            top = int(np.nanargmax(np.where(area, mean, np.nan)))
            q.plot(heights[top], mean[top], "v", ms=5, color=INK, mew=0)
            q.text(heights[top], mean[top] + 0.13, f"{heights[top]:.0f} km", ha="center", va="bottom", fontsize=7, path_effects=[withStroke(linewidth=2, foreground="white")])
            core = int(np.nanargmax(np.where(np.abs(heights) < 80, mean, np.nan)))     # ScS itself
            q.text(heights[core], mean[core] + 0.13, "ScS", ha="center", va="bottom", fontsize=7, color=SOFT, path_effects=[withStroke(linewidth=2, foreground="white")])
            q.set_xlim(-200, 600)
            q.set_ylim(-1.05, 1.95)
            q.set_yticks([-1, -0.5, 0, 0.5, 1])
            q.grid(axis="y")
            q.set_axisbelow(True)
            panel(q, "bcde"[2 * k + c], f"{name} ({len(rows):,} seismograms), {ref} as reference")
            if c == 0:
                q.set_ylabel("Amplitude (ScS = 1)")
            else:
                q.set_yticklabels([])
            if k:
                q.set_xlabel("Height of the reflector above the core (km)")
            else:
                q.set_xticklabels([])
            result[f"{name} {ref}"] = dict(seismograms=len(rows), height_km=float(heights[top]), scs_km=float(heights[core]), amplitude=round(float(mean[top]), 3), low=round(float(low[top]), 3), high=round(float(high[top]), 3))
    panel(ax, "a", "Reflection points")
    distance_scale(ax, -93.2, -1.5, 300, "core")
    (HERE / f"data/double_array_{d['name']}.json").write_text(json.dumps(result, indent=1))
    print("  double-array stacks:", {k: (v["height_km"], v["amplitude"], v["low"], v["high"]) for k, v in result.items()})
    save(fig, f"{d['name']}/supplementary11")


# Ends of the three sections of Supplementary Figure 12 (latitude, longitude), measured on its globe.
SLAB_LINES = {"A": ((-15.0, -118.0), (36.0, -52.0)), "B": ((-17.5, -116.5), (33.5, -50.0)), "C": ((-20.0, -114.5), (31.0, -48.0))}


def fig_S12(d):
    """Three sections through the mantle in tomography model UT."""
    v = tomography.load("UT")
    fig = plt.figure(figsize=(WIDTH, 5.6))
    globe = fig.add_axes([0.0, 0.33, 0.38, 0.5], projection=ccrs.Orthographic(-80, 10))
    globe.set_global()
    globe.add_feature(cfeature.LAND.with_scale("110m"), facecolor="#d9d9d4", edgecolor="#8b8b87", linewidth=0.35)
    globe.gridlines(linewidth=0.3, color="#bdbdb9", xlocs=np.arange(-180, 181, 30), ylocs=np.arange(-90, 91, 30))
    for k, (name, (a, b)) in enumerate(SLAB_LINES.items()):
        lat, lon, dist = M.great_circle(*a, *b, step=0.5)
        globe.plot(lon, lat, color=INK, lw=1.3, transform=FLAT)
        globe.text(lon[0] - (6, 7, 4)[k], lat[0] + (4, -2.5, -7)[k], name, fontsize=7.5, fontweight="bold", transform=FLAT, ha="center", va="center")
        ax = fig.add_axes([0.42, 0.675 - 0.33 * k, 0.57, 0.32])
        z = np.arange(35, 2891, 20.0)
        values = np.array([[tomography._value(v, y, x, q) for q in z] for y, x in zip(lat, lon)]) * 100
        w = np.radians(dist - dist[-1] / 2)[:, None]
        r = (TT.EARTH - z)[None]
        im = ax.pcolormesh(r * np.sin(w), r * np.cos(w), values, cmap="RdBu", vmin=-2, vmax=2, shading="gouraud", rasterized=True)
        for q in (TT.EARTH, TT.EARTH - 670, TT.CORE + 300, TT.CORE):
            ax.plot(q * np.sin(w), q * np.cos(w), color=INK, lw=0.8 if q in (TT.EARTH, TT.CORE) else 0.4)
        # where the paper's imaging grid begins and ends along the section
        near = (lat > BOX[2]) & (lat < BOX[3]) & (lon > BOX[0]) & (lon < BOX[1])
        ax.plot((TT.CORE - 130) * np.sin(w[near]), (TT.CORE - 130) * np.cos(w[near]), color="#00906f", lw=2.2)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.text(0.02, 0.78, name, transform=ax.transAxes, fontsize=9, fontweight="bold")
    bars(fig, im, [0.07, 0.25, 0.24, 0.018], "S velocity, difference from layer mean (%)", [-2, -1, 0, 1, 2])
    save(fig, f"{d['name']}/supplementary12")


DRAW = {"1": fig_1, "2": fig_2, "2near": fig_2_near, "3": fig_3, "4": fig_4, **{f"S{k}": globals()[f"fig_S{k}"] for k in range(1, 13)}}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("original", "modern"):
        sys.exit(__doc__)
    tomography.download()
    data = load(sys.argv[1])
    print(f"{data['name']}: {data['n']}")
    for name in sys.argv[2:] or DRAW:
        DRAW[name](data)
