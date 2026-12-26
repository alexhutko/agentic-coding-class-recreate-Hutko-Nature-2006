"""The data supplement of one data set: a table of its earthquakes and one page of seismograms per earthquake.

  python3 programs/supplement.py original      the paper's 15 earthquakes, all recovered seismograms
  python3 programs/supplement.py modern        all earthquakes that sample the paper's region, stations that reflect there
  python3 programs/supplement.py expanded      every earthquake, all stations

Each page shows ground displacement (SH, corrected for splitting) and the same records after deconvolution, from 60 s
before S to 80 s after it, so that the noise ahead of S and both S and ScS can be judged by eye. Up to 45 seismograms
are drawn as wiggles; when there are more, all of them are drawn below as colored lines.
Writes supplements/data_NAME.pdf with the TeX program tectonic. The pictures are kept in ../work/supplement.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import os
import subprocess
import sys

import numpy as np

from style import HERE, INK, SOFT, plt
import figures_compare as F
import figures_region as R
import process as P
from stations import RAW

MOST = 45                                            # wiggles on one page
WORK = HERE.parent / "work/supplement"
T = P.DT * np.arange(int(P.LENGTH / P.DT)) - P.BEFORE
BAD, GOOD = "#c9826f", INK


def title(event):
    return f"{event['place']}, {event['time'][:10]} {event['time'][11:19]} UTC, M {event['mag']:.1f}, depth {event['depth']:.0f} km"


def rows_of(name, event):
    """Seismograms of one earthquake: (station, distance, used, S time, ScS time, displacement, deconvolved)."""
    path = RAW.parent / "processed" / ("original" if name == "original" else "expanded") / f"{event}.npz"
    if not path.is_file():
        return []
    z, e = dict(np.load(path)), F.EVENTS[event]
    if name == "modern":
        lat, lon = F.bounce_points(e["lat"], e["lon"], e["depth"], z["lat"], z["lon"], z["distance"], F.scs_share(e["depth"]))
        keep = (lat >= R.BOX[2]) & (lat <= R.BOX[3]) & (lon >= R.BOX[0]) & (lon <= R.BOX[1])
    else:
        keep = np.ones(len(z["station"]), bool)
    out = [(str(z["station"][k]), float(z["distance"][k]), bool(z["used"][k]), float(z["s"][k]), float(z["scs"][k]), z["displacement"][k], z["deconvolved"][k])
           for k in np.flatnonzero(keep)]
    return sorted(out, key=lambda r: r[1])


def shifted(y, s):
    """Seismogram on a time axis with S at zero, scaled to its largest swing near S."""
    y = np.interp(T, P.DT * np.arange(len(y)) - s, y, 0, 0)
    near = np.abs(T) < 6
    return (y - y[(T > -60) & (T < -12)].mean()) / max(np.abs(y[near]).max(), 1e-30)


def page(job):
    """Picture of one earthquake."""
    name, event = job
    rows = rows_of(name, event)
    if not rows:
        return event, 0, 0, None
    used = [r for r in rows if r[2]]
    many = len(rows) > MOST
    # Wiggles: all when they fit, otherwise good ones spread evenly over distance
    source = rows if not many else (used or rows)
    show = [source[k] for k in np.unique(np.linspace(0, len(source) - 1, min(MOST, len(source))).astype(int))]
    fig, axes = plt.subplots(2 if many else 1, 2, figsize=(7.08, 9.3 if many else max(2.6, 1.2 + 0.155 * len(show))), squeeze=False,
                             gridspec_kw=dict(height_ratios=[3, 1.5]) if many else None)
    for c, what in enumerate((5, 6)):
        ax = axes[0, c]
        for k, r in enumerate(show):
            ax.plot(T, k + 0.85 * shifted(r[what], r[3]), color=GOOD if r[2] else BAD, lw=0.55)
            ax.plot([r[4] - r[3]] * 2, [k + 0.5, k + 0.85], color="#1f6fd0", lw=0.8)
        ax.set_xlim(-60, 80)
        ax.set_xticks(range(-40, 61, 20))
        ax.set_ylim(-1, len(show) + 0.6)
        ax.set_title(("Ground displacement, SH", "Deconvolved, below 0.3 Hz")[c])
        labels = [f"{r[0]}  {r[1]:.1f}\u00b0" for r in show]
        ax.set_yticks(range(len(show)), labels if c == 0 else [""] * len(show), fontsize=5)
        if many:
            low = axes[1, c]
            some = used or rows
            picture = np.array([shifted(r[what], r[3])[(T >= -60) & (T <= 80)] for r in some])
            low.imshow(picture, cmap="RdBu_r", vmin=-0.6, vmax=0.6, extent=(-60, 80, 0, len(some)), origin="lower", aspect="auto", interpolation="nearest")
            low.set_ylabel(f"All {len(some)} good seismograms,\nby distance" if c == 0 else "")
            low.set_yticks([])
            low.set_xticks(range(-40, 61, 20))
            low.set_xlabel("Time after S (s)")
        else:
            ax.set_xlabel("Time after S (s)")
    fig.subplots_adjust(left=0.125, right=0.99, top=0.965 if many else 1 - 0.25 / fig.get_figheight(), bottom=0.05 if many else 0.42 / fig.get_figheight(), wspace=0.04, hspace=0.08)
    path = WORK / name / f"{event}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=170, pil_kwargs=dict(compress_level=9))
    plt.close(fig)
    subprocess.run(["convert", str(path), "-colors", "48", "-depth", "8", f"PNG8:{path}"], check=True)      # a third of the size
    return event, len(rows), len(used), [r[1] for r in used] or None


def tex(text):
    return "".join({"&": r"\&", "%": r"\%", "_": r"\_", "#": r"\#", "\u2013": "--"}.get(c, c) for c in text)


def minus(x):
    """A coordinate with a true minus sign."""
    return f"{x:.2f}".replace("-", "\u2212")


def main():
    name = sys.argv[1]
    listing = {"original": "original", "modern": "expanded", "expanded": "expanded"}[name]
    lines = list(csv.DictReader(open(HERE / f"data/traces_{listing}.csv")))
    wanted, reasons = Counter(r["event"] for r in lines), {}
    for r in lines:
        reasons.setdefault(r["event"], Counter())[r["reason"] or "used"] += 1
    events = sorted(wanted, key=lambda i: F.EVENTS[i]["time"])
    with ProcessPoolExecutor(min(24, int(os.environ.get("PROJECT_CPUS", 24)))) as pool:
        made = {e: (n, u, d) for e, n, u, d in pool.map(page, [(name, e) for e in events]) if n}
    events = [e for e in events if e in made]
    what = {"original": "the original data set", "modern": "the modern data in the region of the paper", "expanded": "the expanded data set"}[name]
    total = sum(made[e][1] for e in events)
    body = [r"""\documentclass[9pt]{extarticle}
\usepackage[a4paper,margin=15mm]{geometry}\usepackage{graphicx,longtable,booktabs,fontspec}\usepackage[hidelinks]{hyperref}
\setmainfont{Liberation Sans}\setlength{\parindent}{0pt}\pagestyle{plain}
\begin{document}
{\Large\bfseries Data supplement: """ + what + r"""}\\[2mm]
Every page after the table shows one earthquake: ground displacement (transverse component, corrected for shear-wave splitting below
the station) on the left, and the same records after deconvolution on the right. Time is counted from the peak of S; the short blue
line marks ScS. Each seismogram is scaled to its S peak. Black seismograms passed the checks and went into the images, red ones did
not. At most """ + str(MOST) + r""" seismograms are drawn as lines; where there are more, the lower panels show all good ones as colored
rows (red up, blue down). Data: EarthScope, NCEDC and SCEDC; earthquake locations: U.S. Geological Survey.\\[1mm]
""" + f"{len(events)} earthquakes, {sum(made[e][0] for e in events):,} processed seismograms, {total:,} good ones.\n\n" + r"""
\small\begin{longtable}{llrrrrrrr}\toprule
Date & Time (UTC) & Latitude & Longitude & Depth (km) & Magnitude & Processed & Good & Distance (°)\\\midrule\endhead"""]
    for e in events:
        x, (n, u, d) = F.EVENTS[e], made[e]
        body.append(f"\\hyperlink{{{e}}}{{{x['time'][:10]}}} & {x['time'][11:19]} & {minus(x['lat'])} & {minus(x['lon'])} & {x['depth']:.0f} & {x['mag']:.1f} & {n} & {u} & {f'{min(d):.0f}--{max(d):.0f}' if d else '--'}\\\\")
    body.append(r"\bottomrule\end{longtable}")
    for e in events:
        n, u, d = made[e]
        left_out = ", ".join(f"{v} ({k})" for v, k in reasons[e].most_common() if v != "used") if name != "modern" else ""
        body.append(r"\par\vspace{6mm}\noindent\begin{minipage}{\textwidth}\hypertarget{" + e + r"}{}{\bfseries " + tex(title(F.EVENTS[e])) + r"}\\ " + f"{n} processed, {u} good." + (tex(f" Not used: {left_out}.") if left_out else "")
                    + r"\\[1mm]\includegraphics[width=\textwidth,height=0.93\textheight,keepaspectratio]{" + str((WORK / name / f"{e}.png").resolve()) + r"}\end{minipage}")
    body.append(r"\end{document}")
    folder = HERE / "supplements"
    folder.mkdir(exist_ok=True)
    source = WORK / f"data_{name}.tex"
    source.write_text("\n".join(body))
    cache = HERE.parent / ".cache"
    subprocess.run([str(HERE.parent / "envs/tex/bin/tectonic"), "--outdir", str(folder), str(source)], check=True,
                   env=dict(os.environ, XDG_CACHE_HOME=str(cache), TECTONIC_CACHE_DIR=str(cache / "tectonic")), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pdf = folder / f"data_{name}.pdf"
    print(f"supplement ready: {pdf.name}, {len(events)} earthquakes, {total:,} good seismograms, {pdf.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
