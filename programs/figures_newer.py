"""Version 1 next to version 2 for the newer earthquakes: seismograms, cross-sections and imaged area.

  python3 programs/figures_newer.py [sections] [section] [images] [area]

Needs the finished expanded data set (make_traces.py expanded). Version 1 is read from version1/data.
"""
import json
import sys

import numpy as np

from style import HERE, INK, NEW, OLD, WIDTH, cfeature, ccrs, distance_scale, map_axes, panel, plt, save
import figures_compare as F
import figures_region as R
import migrate as M
import process as P
import travel_times as TT

BOTH = ("usp000hsdc", "usp000fgt2")      # 1 January 2011, M7.0, and 21 July 2007, M6.4: a very noisy and a good earthquake of version 1
STATIONS = "usp000djqf"                  # 21 March 2005, M6.9: the same stations in both versions
FLAT = ccrs.PlateCarree()


def new_section(i, kind="deconvolved"):
    """Good seismograms of version 2: [(distance, station, time after S, trace)], S peak = 1."""
    z = np.load(HERE.parent / f"processed/expanded/{i}.npz")
    t, rows = P.DT * np.arange(z["deconvolved"].shape[1]), []
    for k in np.flatnonzero(z["used"]):
        x = z[kind][k].astype(float)
        rows.append((float(z["distance"][k]), str(z["station"][k]), t - z["s"][k], x / np.interp(z["s"][k], t, x)))
    return sorted(rows, key=lambda r: r[0])


def late(event, distances):
    """ScS minus S in PREM (s)."""
    model = TT.Shells(*TT.read_model(), extra=[event["depth"]])
    return TT.scs_time(model, event["depth"], distances) - TT.s_time(model, event["depth"], distances)


def fig_sections():
    """All good seismograms of two earthquakes, as rows of color, in both versions."""
    fig, grid = plt.subplots(2 * len(BOTH), 2, figsize=(WIDTH, 7.6), height_ratios=[0.5, 2.6] * len(BOTH), sharex=True)
    axes, top = grid[1::2], grid[::2]
    when = np.arange(-60, 85.01, P.DT)
    for row, i in enumerate(BOTH):
        event = F.EVENTS[i]
        new = np.load(HERE.parent / f"processed/expanded/{i}.npz")
        for ax, title, pulses, letter in zip(top[row], ("version 1", "version 2"), (F.old_pulse(i), F.new_pulses(new)), ("ac"[row], "bd"[row])):
            F.draw_pulses(ax, pulses)
            panel(ax, letter, f"{event['time'][:10]}, M{event['mag']:.1f}, {title}: divided by")
        for ax, title, lines, letter in ((axes[row, 0], "version 1", sorted(F.old_section(i), key=lambda r: r[0]), "ac"[row]), (axes[row, 1], "version 2", new_section(i), "bd"[row])):
            values = np.array([np.interp(when, t, x) for _, _, t, x in lines])
            im = ax.pcolormesh(when, np.arange(len(lines)), values, cmap="RdBu_r", vmin=-0.6, vmax=0.6, shading="nearest", rasterized=True)
            d = np.array([r[0] for r in lines])
            if len(d) < 20:                                    # few rows: one tick each
                for k, g in enumerate(late(event, d)):
                    ax.plot([g, g], [k - 0.5, k + 0.5], color=INK, lw=1.1)
                ax.set_yticks(range(len(d)), [f"{v:.1f}\u00b0" for v in d])
            else:
                ax.plot(late(event, d), np.arange(len(d)), color=INK, lw=0.9, ls=(0, (5, 3)))
                marks = [(np.searchsorted(d, v), v) for v in range(66, 86, 2) if d[0] <= v <= d[-1]]
                ax.set_yticks([m for m, _ in marks], [f"{v}\u00b0" for _, v in marks])
            ax.set_title(f"{len(lines)} good seismograms", fontsize=6.5, loc="left", pad=3)
            ax.set_xlim(when[0], when[-1])
            if row:
                ax.set_xlabel("Time after S (s)")
        axes[row, 0].set_ylabel("Seismograms in order of distance")
    fig.text(0.012, 0.992, F.BANDS, fontsize=6, va="top")
    fig.subplots_adjust(left=0.08, right=0.9, top=0.945, bottom=0.055, hspace=0.24, wspace=0.14)
    bar = fig.colorbar(im, cax=fig.add_axes([0.915, 0.3, 0.014, 0.4]), extend="both")
    bar.set_label("Amplitude (S peak = 1)")
    bar.outline.set_linewidth(0.5)
    save(fig, "compare/newer_sections")


def fig_section():
    """One newer earthquake at the stations that both versions used."""
    event, old = F.EVENTS[STATIONS], F.old_section(STATIONS)
    code = lambda r: r[1].split(".")[1]
    new = {kind: {code(r): r for r in new_section(STATIONS, kind)} for kind in ("displacement", "deconvolved")}
    everything = len(new["deconvolved"])
    both = sorted([r for r in old if code(r) in new["deconvolved"]], key=lambda r: r[0])
    fig, top, axes = F.rows_of_axes(3, 0.2 * len(both) + 0.2, left=0.11)
    z = np.load(HERE.parent / f"processed/expanded/{STATIONS}.npz")
    for ax, title, lines in zip(top, ("Version 1, trace used for the deconvolution", "Version 2, traces used for the deconvolution", "The same, deconvolved with themselves"),
                                (F.old_pulse(STATIONS), F.new_pulses(z), F.new_pulses(z, 1))):
        F.draw_pulses(ax, lines)
        ax.set_title(title, fontsize=6.5, loc="left", pad=3)
    for ax, letter, title, color, lines in ((axes[0], "a", "Version 1, deconvolved", OLD, both), (axes[1], "b", "Version 2, displacement", NEW, [new["displacement"][code(r)] for r in both]),
                                            (axes[2], "c", "Version 2, deconvolved", NEW, [new["deconvolved"][code(r)] for r in both])):
        for k, (_, _, t, x) in enumerate(lines):
            q = (t >= -60) & (t <= 85)
            ax.plot(t[q], k + 0.8 * np.clip(x[q], -1.4, 1.4), color=color, lw=0.7)
        for k, g in enumerate(late(event, np.array([r[0] for r in both]))):
            ax.plot([g, g], [k - 0.25, k + 0.25], color=INK, lw=0.9)
        panel(ax, letter, title)
        ax.set_xlabel("Time after S (s)")
        ax.set_xlim(-60, 85)
        ax.set_xticks(range(-40, 81, 20))
        ax.set_ylim(-1.2, len(both) + 0.5)
        ax.grid(axis="x")
        ax.set_axisbelow(True)
    axes[0].set_yticks(range(len(both)), [f"{code(r)}  {r[0]:.1f}\u00b0" for r in both], fontsize=6)
    fig.text(0.012, 1 - 0.07 / fig.get_figheight(), F.headline(event), fontsize=8, fontweight="bold", va="top")
    fig.text(0.012, 1 - 0.23 / fig.get_figheight(), F.BANDS, fontsize=6, va="top")
    save(fig, "compare/newer_section")
    (HERE / "data/newer_section.json").write_text(json.dumps(dict(old=len(old), new=everything, both=len(both))))


def fig_images():
    """A-A' and B-B' from all earthquakes since 1991, in both versions, scaled to the same number of seismograms."""
    d = R.load("modern")
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 2.95), sharex=True, sharey=True)
    for c, (name, line) in enumerate((("A", "D"), ("B", "Z"))):
        n = int(np.load(F.OLD_DATA / "images/modern_same.npz", allow_pickle=True)["n_traces"])
        x, h, old = F.old_image(f"modern_same_profile{name}", n)
        F.draw_section(axes[0, c], x, h, old.T)
        x, total, count = R.images(d, line)[0]
        im = F.draw_section(axes[1, c], x, R.HEIGHTS, total)
        for r, text in enumerate((f"version 1, {n:,} seismograms", f"version 2, {len(d['rows']):,} seismograms")):
            panel(axes[r, c], "abcd"[2 * r + c], f"{name}\u2013{name}\u2032, {text}")
        axes[1, c].set_xlabel(F.ALONG)
    for ax in axes[:, 0]:
        F.published_box(ax, "southeast")
        F.published_box(ax, "northwest")
        ax.set_ylabel(F.HEIGHT)
    fig.subplots_adjust(hspace=0.16, wspace=0.06, left=0.08, right=0.9, top=0.93, bottom=0.13)
    F.color_bar(fig, im, [0.915, 0.2, 0.014, 0.6])
    save(fig, "compare/newer_images")


def fig_area():
    """Reflection points of ScS of the good seismograms of the expanded data set, in both versions."""
    old = json.loads((F.OLD_DATA / "images/expanded.traces.json").read_text())
    rows = M.load_traces("expanded", F.EVENTS)
    for r in rows:
        R.inside(r)
    sets = (("Version 1", [(m["bounce_latitude"], m["bounce_longitude"]) for m in old], OLD, len({m["event_id"] for m in old})), ("Version 2", [r["bounce"] for r in rows], NEW, len({r["event"] for r in rows})))
    fig = plt.figure(figsize=(WIDTH, 2.75))
    counts = {}
    for k, (title, points, color, events) in enumerate(sets):
        ax = map_axes(fig, [0.06 + 0.48 * k, 0.08, 0.45, 0.84], ccrs.Mercator(central_longitude=-125), (-200, -48, -25, 62), 20, left=k == 0)
        y, x = np.array(points).T
        ax.plot(x, y, ".", ms=0.8, color=color, transform=FLAT, rasterized=True, zorder=3)
        west, east, south, north = R.BOX
        ax.plot([west, east, east, west, west], [south, south, north, north, south], color=INK, lw=0.8, transform=FLAT, zorder=4)
        distance_scale(ax, -165, -17, 2000, "core")
        panel(ax, "ab"[k], f"{title}: {len(points):,} seismograms, {events} earthquakes")
        counts[title] = dict(seismograms=len(points), earthquakes=events, cells=len({(int(a // 2), int(b // 2)) for a, b in points}))
    save(fig, "compare/newer_area")
    (HERE / "data/newer_area.json").write_text(json.dumps(counts, indent=1))
    print(counts)


ALL = dict(sections=fig_sections, section=fig_section, images=fig_images, area=fig_area)

if __name__ == "__main__":
    for name in sys.argv[1:] or ALL:
        ALL[name]()
