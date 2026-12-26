"""Look shared by all figures: journal width (180 mm), one typeface, panel letters, colors, maps."""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(HERE.parent / ".cache/matplotlib"))
import cartopy
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import FuncNorm, LinearSegmentedColormap
from matplotlib.patheffects import withStroke

cartopy.config["data_dir"] = str(HERE.parent / ".cache/cartopy")     # coastlines: Natural Earth, public domain

WIDTH = 7.08                                            # inches = 180 mm, two journal columns
INK, SOFT, GRID = "#111111", "#4d4d4d", "#dcdcdc"
OLD, NEW = "#e2621b", "#1f6fd0"                         # version 1, version 2
SOUTH, CENTRAL, NORTH = "#00906f", "#7a4fd0", "#c98500"  # earthquake groups
LAND = "#ebebe8"
plt.rcParams.update({
    "font.family": ["Liberation Sans", "DejaVu Sans"], "font.size": 7.5, "mathtext.default": "regular",
    "axes.titlesize": 7.5, "axes.titlelocation": "left", "axes.titlepad": 4, "axes.labelsize": 7.5, "axes.labelpad": 2.5,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "legend.frameon": False,
    "xtick.major.size": 2.5, "ytick.major.size": 2.5, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.pad": 2.5, "ytick.major.pad": 2.5, "axes.linewidth": 0.6, "axes.edgecolor": "#333333", "axes.labelcolor": INK,
    "text.color": INK, "xtick.color": "#333333", "ytick.color": "#333333", "grid.color": GRID, "grid.linewidth": 0.5,
    "savefig.dpi": 400, "pdf.fonttype": 42, "ps.fonttype": 42})

# The color scale of the 2006 paper, so that new images can be compared with the printed ones. It is not
# linear: the negative side is stretched about seven times (blue starts at -1.6, red at +12).
STACK_TICKS = [-2.2, -1.6, 0, 12, 17]
STACK_COLORS = LinearSegmentedColormap.from_list("hutko2006", [
    "#32379d", "#323691", "#323b9a", "#1556a6", "#0077bb", "#009cd6", "#03b2eb", "#02b7ee", "#03b4dd", "#53c1b6",
    "#95cc8b", "#cadb68", "#fde634", "#ffd62a", "#fbb726", "#f19834", "#f3713d", "#e73c28", "#da3927", "#b02b30"], 256)
STACK_NORM = FuncNorm((lambda v: np.interp(v, STACK_TICKS, [0, .25, .5, .75, 1]), lambda q: np.interp(q, [0, .25, .5, .75, 1], STACK_TICKS)),
                      vmin=-2.2, vmax=17)


def save(fig, name, folder=HERE / "figures"):
    """Write NAME.png (400 dots per inch) and NAME.pdf (lines and text as vectors) and say so."""
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path.with_suffix(".png"), bbox_inches="tight", pad_inches=0.03, facecolor="white")
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight", pad_inches=0.03, facecolor="white")
    plt.close(fig)
    print("figure ready:", name, flush=True)


def panel(ax, letter, title="", dx=0.0, dy=0.0):
    """Bold panel letter and a short title above the upper left corner."""
    ax.annotate(letter, (0, 1), (dx, 4 + dy), xycoords="axes fraction", textcoords="offset points", fontsize=9, fontweight="bold", va="bottom", ha="left")
    if title:
        ax.annotate(title, (0, 1), (dx + 11, 4.6 + dy), xycoords="axes fraction", textcoords="offset points", fontsize=7.5, va="bottom", ha="left")


def map_axes(fig, place, projection, extent, step=10, left=True, detail="110m"):
    """A map with land in gray and labeled grid lines."""
    ax = fig.add_subplot(place, projection=projection) if not isinstance(place, (list, tuple)) else fig.add_axes(place, projection=projection)
    ax.set_extent(extent, ccrs.PlateCarree())
    ax.add_feature(cfeature.LAND.with_scale(detail), facecolor=LAND, edgecolor="#9b9b97", linewidth=0.35)
    lines = ax.gridlines(draw_labels=True, linewidth=0.35, color="#cfcfcf", xlocs=np.arange(-180, 181, step), ylocs=np.arange(-90, 91, step))
    lines.top_labels = lines.right_labels = False
    lines.left_labels = left
    lines.xlabel_style = lines.ylabel_style = {"size": 6.5, "color": "#333333"}
    ax.spines["geo"].set_linewidth(0.6)
    return ax


def distance_scale(ax, lon, lat, km, where="surface"):
    """A straight bar of the given length centered at a place. One degree is 111 km at the surface but only 61 km at the core, so the label says where it holds."""
    half = np.degrees(km / 2 / {"surface": 6371.0, "core": 3480.0}[where]) / np.cos(np.radians(lat))
    flat = ccrs.PlateCarree()
    (x0, y0), (x1, y1), (x, y) = (ax.projection.transform_point(q, lat, flat) for q in (lon - half, lon + half, lon))
    length = np.hypot(x1 - x0, y1 - y0)
    ax.plot([x - length / 2, x + length / 2], [y, y], color=INK, lw=1.6, solid_capstyle="butt", zorder=9)
    ax.annotate(f"{km:,} km at the {where}", (x, y), xytext=(0, 2.5), textcoords="offset points", ha="center", va="bottom", fontsize=6.5, zorder=9,
                path_effects=[withStroke(linewidth=1.5, foreground="white")])
