"""The data supplement of one data set: a table of its earthquakes and one page of seismograms per earthquake.

  python3 programs/supplement.py original      the paper's 15 earthquakes, all recovered seismograms
  python3 programs/supplement.py avants        the seismograms of Avants et al. (2006), as far as they were found
  python3 programs/supplement.py modern        all earthquakes that sample the paper's region, stations that reflect there
  python3 programs/supplement.py expanded      every earthquake, all stations of North America
  python3 programs/supplement.py world         every earthquake, stations of the other continents, one page for each part of the world
  python3 programs/supplement.py middle        the same for the earthquakes 100-218 km deep, stations of all continents

Each page shows, on one time scale:
  top      the traces used for the deconvolution (average ScS, one for each high-pass corner), and what the division
           makes of such a trace itself: the sharpest pulse that can be expected
  middle   ground displacement (SH, corrected for splitting) and the same records after deconvolution, from 60 s before S
           to 80 s after it, so that the noise ahead of S and both S and ScS can be judged by eye
  bottom   when there are more than 45 seismograms: all good ones as colored lines
The filter bands and the water level stand in the heading, the high-pass corner of each seismogram at its right end.

Writes one picture per page to supplements/NAME/, a page with the table and the links (supplements/NAME/README.md), and all of
it as one document, supplements/data_NAME.pdf, with the TeX program tectonic.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import os
import subprocess
import sys
import textwrap

import numpy as np

from style import HERE, INK, SOFT, plt
import figures_compare as F
import figures_region as R
import make_traces as MT
import process as P
from stations import RAW

MOST = 45                                            # wiggles on one page
WORK = HERE.parent / "work/supplement"
T = P.DT * np.arange(int(P.LENGTH / P.DT)) - P.BEFORE
BAD, GOOD, PULSE, SCS = "#c9826f", INK, "#0b6e4f", "#1f6fd0"
LISTING = {"original": "original", "avants": "avants", "modern": "expanded", "expanded": "expanded", "world": "world", "middle": "middle"}
WHAT = {"original": "the original data set", "avants": "the seismograms of Avants et al. (2006)", "modern": "the modern data in the region of the paper",
        "expanded": "the expanded data set", "world": "stations outside North America", "middle": "earthquakes 100 to 218 km deep, all continents"}
SEVERAL = "world", "middle"                          # sets with a group for each part of the world
LEAST_GOOD = 5                                       # in these sets, groups with fewer good seismograms get no page
RECIPE = (f"High-pass {MT.CORNERS[0]:g} Hz or higher (number at the right end), low-pass {P.LOWPASS:g} Hz; 2 poles, forward and backward. "
          f"Water level: {MT.WATER:g} of the largest power of the wavelet.")


def title(event):
    return f"{event['place']}, {event['time'][:10]} {event['time'][11:19]} UTC, M {event['mag']:.1f}, depth {event['depth']:.0f} km"


def picture_name(group):
    """File name of a page: date, name of the earthquake in the USGS catalog, part of the world."""
    event = F.EVENTS[P.event_of(group)]
    return f"{event['time'][:10]}_{group}.png"


def rows_of(name, group):
    """Processed file of a group and its seismograms: (station, distance, used, S time, ScS time, displacement, deconvolved, high-pass corner)."""
    path = RAW.parent / "processed" / LISTING[name] / f"{group}.npz"
    if not path.is_file():
        return None, []
    z, e = dict(np.load(path)), F.EVENTS[P.event_of(group)]
    if name == "modern":
        lat, lon = F.bounce_points(e["lat"], e["lon"], e["depth"], z["lat"], z["lon"], z["distance"], F.scs_share(e["depth"]))
        keep = (lat >= R.BOX[2]) & (lat <= R.BOX[3]) & (lon >= R.BOX[0]) & (lon <= R.BOX[1])
    else:
        keep = np.ones(len(z["station"]), bool)
    out = [(str(z["station"][k]), float(z["distance"][k]), bool(z["used"][k]), float(z["s"][k]), float(z["scs"][k]), z["displacement"][k], z["deconvolved"][k], float(z["highpass"][k]))
           for k in np.flatnonzero(keep)]
    return z, sorted(out, key=lambda r: r[1])


def shifted(y, s):
    """Seismogram on a time axis with S at zero, scaled to its largest swing near S."""
    y = np.interp(T, P.DT * np.arange(len(y)) - s, y, 0, 0)
    near = np.abs(T) < 6
    return (y - y[(T > -60) & (T < -12)].mean()) / max(np.abs(y[near]).max(), 1e-30)


def page(job):
    """Picture of one earthquake (in one part of the world)."""
    name, group, reasons = job
    z, rows = rows_of(name, group)
    if not rows:
        return group, 0, 0, None
    used = [r for r in rows if r[2]]
    many = len(rows) > MOST
    # Wiggles: all when they fit, otherwise good ones spread evenly over distance
    source = rows if not many else (used or rows)
    show = [source[k] for k in np.unique(np.linspace(0, len(source) - 1, min(MOST, len(source))).astype(int))]
    corners = [(k, c) for k, c in enumerate(z["corners"]) if any(r[7] == c for r in (used or rows))]
    top, middle, bottom = 0.30 + 0.24 * len(corners), 0.30 + 0.155 * len(show), 1.9 if many else 0
    if many:
        middle = 6.4 - 0.24 * len(corners)
    left_out = ", ".join(f"{k} {v}" for k, v in reasons if k != "used")
    text = f"{len(rows)} processed seismograms, {len(used)} good (black)." + (f" Not used (red or not processed): {left_out}." if left_out and name != "modern" else "")
    text = textwrap.wrap(text, 165) + [RECIPE]
    head, gap, foot = 0.48 + 0.12 * len(text), 0.34, 0.42
    height = head + top + gap + middle + (gap + bottom if many else 0) + foot
    fig = plt.figure(figsize=(7.08, height))

    def box(column, above, size):
        """Axes in the left or right column whose top lies `above` inches below the top of the page."""
        return fig.add_axes([(0.125, 0.545)[column], 1 - (above + size) / height, 0.405, size / height])

    fig.text(0.008, 1 - 0.09 / height, title(F.EVENTS[P.event_of(group)]) + (f" \u2013 {z_name(group)}" if "__" in group else ""), fontsize=8, fontweight="bold", va="top")
    for n, line in enumerate(text):
        fig.text(0.008, 1 - (0.255 + 0.12 * n) / height, line, fontsize=6, va="top")
    makers = {str(s) for s in z["wavelet_stations"]}
    for c in range(2):
        ax = box(c, head, top)
        for n, (k, corner) in enumerate(corners):
            trace = MT.divisor(z["wavelets"][k], corner)[c]
            ax.plot(T, -n + 0.85 * trace / max(trace.max(), 1e-30), color=PULSE, lw=0.9)
        ax.set_xlim(-60, 80)
        ax.set_ylim(-len(corners) + 0.45, 1.25)
        ax.set_xticks(range(-40, 61, 20), [""] * 6)
        ax.set_yticks([-n for n in range(len(corners))], [f"{q:g} Hz" for _, q in corners] if c == 0 else [""] * len(corners), fontsize=5.5)
        ax.set_title(("Traces used for the deconvolution (average ScS)", "The same traces, deconvolved with themselves")[c], fontsize=7.5)
        if c:
            for n, (_, q) in enumerate(corners):
                ax.text(82, -n, f"{sum(r[7] == q for r in used)} good", fontsize=5, va="center")
    for c, what in enumerate((5, 6)):
        ax = box(c, head + top + gap, middle)
        for k, r in enumerate(show):
            ax.plot(T, k + np.clip(0.85 * shifted(r[what], r[3]), -0.9, 1.3), color=GOOD if r[2] else BAD, lw=0.55)
            ax.plot([r[4] - r[3]] * 2, [k + 0.5, k + 0.85], color=SCS, lw=0.8)
            if c:
                ax.text(82, k, f"{r[7]:g}", fontsize=5, va="center")
        ax.set_xlim(-60, 80)
        ax.set_xticks(range(-40, 61, 20))
        ax.set_ylim(-1, len(show) + 0.6)
        ax.set_title(("Ground displacement, SH, high-pass only", "Deconvolved")[c], fontsize=7.5)
        labels = [f"{'* ' if r[0] in makers else ''}{r[0]}  {r[1]:.1f}\u00b0" for r in show]
        ax.set_yticks(range(len(show)), labels if c == 0 else [""] * len(show), fontsize=5)
        if many:
            low = box(c, head + top + gap + middle + gap, bottom)
            some = used or rows
            picture = np.array([shifted(r[what], r[3])[(T >= -60) & (T <= 80)] for r in some])
            low.imshow(picture, cmap="RdBu_r", vmin=-0.6, vmax=0.6, extent=(-60, 80, 0, len(some)), origin="lower", aspect="auto", interpolation="nearest")
            low.set_ylabel((f"All {len(some)} good seismograms,\nby distance" if used else f"All {len(some)} seismograms\n(none good), by distance") if c == 0 else "")
            low.set_yticks([])
            low.set_xticks(range(-40, 61, 20))
            low.set_xlabel("Time after S (s)")
        else:
            ax.set_xlabel("Time after S (s)")
    path = HERE / "supplements" / name / picture_name(group)
    fig.savefig(path, dpi=150, pil_kwargs=dict(compress_level=9))
    plt.close(fig)
    subprocess.run(["convert", str(path), "-colors", "40", "-depth", "8", "-define", "png:compression-level=9", f"PNG8:{path}"], check=True)      # a third of the size
    return group, len(rows), len(used), [r[1] for r in used] or None


def z_name(group):
    """Part of the world of a group."""
    return group.split("__")[1].replace("-", " ")


def tex(text):
    return "".join({"&": r"\&", "%": r"\%", "_": r"\_", "#": r"\#", "\u2013": "--"}.get(c, c) for c in text)


def minus(x):
    """A coordinate with a true minus sign."""
    return f"{x:.2f}".replace("-", "\u2212")


def spread(d):
    """Smallest and largest distance of the good seismograms."""
    return f"{min(d):.0f}\u2013{max(d):.0f}\u00b0" if d else "\u2013"


EXPLAINED = ("Time is counted from the peak of S; the short blue line marks ScS. Green, at the top: the traces used for the deconvolution, one for each high-pass "
             "corner. Each is the average ScS pulse of the stations marked with an asterisk (for the lowest corner), cropped to one positive pulse and high-passed like the records. "
             "Beside them is the result when such a trace is deconvolved with itself: no arrival can become sharper. Left: ground displacement (transverse component, corrected for "
             "shear-wave splitting below the station), high-passed. Right: after the deconvolution and the low-pass. The number at the right end is the high-pass corner in Hz. Each seismogram is "
             f"scaled to its S peak. Black seismograms passed the checks and went into the images, red ones did not. At most {MOST} seismograms are drawn as lines; where there are "
             "more, the lower panels show all good ones as colored rows (red up, blue down).")


def main():
    name = sys.argv[1]
    lines = list(csv.DictReader(open(HERE / f"data/traces_{LISTING[name]}.csv")))
    several = name in SEVERAL
    reasons = {}
    for r in lines:
        reasons.setdefault(r["event"] + ("__" + r["array"].replace(" ", "-") if several else ""), Counter())[r["reason"] or "used"] += 1
    groups = sorted(reasons, key=lambda g: (F.EVENTS[P.event_of(g)]["time"], g))
    few = [g for g in groups if several and reasons[g]["used"] < LEAST_GOOD]
    groups = [g for g in groups if g not in set(few)]
    folder = HERE / "supplements"
    (folder / name).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(min(24, int(os.environ.get("PROJECT_CPUS", 24)))) as pool:
        made = {g: (n, u, d) for g, n, u, d in pool.map(page, [(name, g, reasons[g].most_common()) for g in groups]) if n}
    groups = [g for g in groups if g in made]
    names = {picture_name(g) for g in groups}
    for old in (folder / name).glob("*.png"):           # pictures of an earlier list of earthquakes
        if old.name not in names:
            old.unlink()
    total, quakes = sum(made[g][1] for g in groups), len({P.event_of(g) for g in groups})
    count = f"{quakes} earthquakes, {sum(made[g][0] for g in groups):,} processed seismograms, {total:,} good ones."
    if several:
        count += (f" {len(few)} more groups of an earthquake and a continent have fewer than {LEAST_GOOD} good seismograms ({sum(reasons[g]['used'] for g in few):,} in all). "
                  "They have no page here, but their seismograms are used.")
    if name == "middle":
        count += " The arrival 20 s or more after ScS is sS, the wave reflected at the surface above the earthquake."
    credit = ("Data: EarthScope, NCEDC, SCEDC" + (", NRCan and the data centers of the other continents (see the page on the data)" if several else " and NRCan") + "; earthquake locations: U.S. Geological Survey.")
    # Page with the table and links to the pictures; a small set shows them too
    page_text = [f"# Data supplement: {WHAT[name]}", "", f"[All supplements](../README.md) \u00b7 [the same as one PDF](../data_{name}.pdf) \u00b7 [Landing page](../../README.md)", "",
                 f"**{count}** Each date opens the page of that earthquake.", "", EXPLAINED + " " + RECIPE, "", credit, "",
                 "| Date and time (UTC) | Place |" + (" Stations in |" if several else "") + " Latitude | Longitude | Depth (km) | Magnitude | Processed | Good | Distance |",
                 "|---|---|" + ("---|" if several else "") + "---:|---:|---:|---:|---:|---:|---|"]
    for g in groups:
        x, (n, u, d) = F.EVENTS[P.event_of(g)], made[g]
        page_text.append(f"| [{x['time'][:10]} {x['time'][11:19]}]({picture_name(g)}) | {x['place']} |" + (f" {z_name(g)} |" if several else "")
                         + f" {minus(x['lat'])} | {minus(x['lon'])} | {x['depth']:.0f} | {x['mag']:.1f} | {n} | {u} | {spread(d)} |")
    if len(groups) <= 60:
        for g in groups:
            page_text += ["", f"### {title(F.EVENTS[P.event_of(g)])}", "", f"![Seismograms of the earthquake {title(F.EVENTS[P.event_of(g)])}]({picture_name(g)})"]
    (folder / name / "README.md").write_text("\n".join(page_text) + "\n")
    # The same as one document
    body = [r"""\documentclass[9pt]{extarticle}
\usepackage[a4paper,margin=15mm]{geometry}\usepackage{graphicx,longtable,booktabs,fontspec}\usepackage[hidelinks]{hyperref}
\setmainfont{Liberation Sans}\setlength{\parindent}{0pt}\pagestyle{plain}
\begin{document}
{\Large\bfseries Data supplement: """ + tex(WHAT[name]) + r"""}\\[2mm]
""" + tex(EXPLAINED + " " + RECIPE) + r"\\[1mm] " + tex(credit) + r"\\[1mm] " + tex(count) + "\n\n" + r"\small\begin{longtable}{ll" + ("l" if several else "") + r"rrrrrrr}\toprule" + "\n"
            "Date & Time (UTC) & " + ("Stations in & " if several else "") + r"Latitude & Longitude & Depth (km) & Magnitude & Processed & Good & Distance (°)\\\midrule\endhead"]
    for g in groups:
        x, (n, u, d) = F.EVENTS[P.event_of(g)], made[g]
        body.append(f"\\hyperlink{{{g}}}{{{x['time'][:10]}}} & {x['time'][11:19]} & " + (f"{z_name(g)} & " if several else "") + f"{minus(x['lat'])} & {minus(x['lon'])} & {x['depth']:.0f} & {x['mag']:.1f} & {n} & {u} & {spread(d)}\\\\")
    body.append(r"\bottomrule\end{longtable}")
    for g in groups:
        body.append(r"\par\vspace{5mm}\noindent\begin{minipage}{\textwidth}\hypertarget{" + g + r"}{}\includegraphics[width=\textwidth,height=0.97\textheight,keepaspectratio]{" + str((folder / name / picture_name(g)).resolve()) + r"}\end{minipage}")
    body.append(r"\end{document}")
    source = WORK / f"data_{name}.tex"
    source.write_text("\n".join(body))
    cache = HERE.parent / ".cache"
    subprocess.run([str(HERE.parent / "envs/tex/bin/tectonic"), "--outdir", str(folder), str(source)], check=True,
                   env=dict(os.environ, XDG_CACHE_HOME=str(cache), TECTONIC_CACHE_DIR=str(cache / "tectonic")), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pdf = folder / f"data_{name}.pdf"
    print(f"supplement ready: {pdf.name}, {quakes} earthquakes, {total:,} good seismograms, {pdf.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
