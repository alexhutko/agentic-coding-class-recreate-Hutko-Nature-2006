"""Figures of the original data set: the published paper, version 1 (Codex, October 2026) and version 2.

  python3 programs/figures_compare.py              all of them
  python3 programs/figures_compare.py wiggles      one of: map wiggles noise recipe sections images groups hits step data

Every figure is 180 mm wide, the width of a journal page. The captions are in captions.py.
"""
import csv
import json
import sys

import numpy as np
from PIL import Image

from style import CENTRAL, HERE, INK, NEW, NORTH, OLD, SOFT, SOUTH, STACK_COLORS, STACK_NORM, STACK_TICKS, WIDTH, ccrs, distance_scale, map_axes, panel, plt, save
import make_traces as MT
import migrate as M
import process as P
import responses
import travel_times as TT
from test_choices import GROUPS
from version1_recipe import old_wavelet

OLD_DATA = HERE / "version1/data"
EVENTS = P.load_events()
NUMBER = {e["original"]: e["id"] for e in EVENTS.values() if e["original"]}
GROUP = {n: g for g, numbers in GROUPS.items() for n in numbers}
GROUP_LOOK = {"South": (SOUTH, "o"), "Central": (CENTRAL, "s"), "North": (NORTH, "D")}
PUBLISHED = {"southeast": (300, 690, 160, 190), "northwest": (600, 1130, 250, 290)}    # km along A-A', km above the core
# Scale of the printed panels, from their tick marks: dots per km, the same both ways. The line "CMB" is
# 22.5 dots above the lower edge, because the imaging grid of the paper reaches 19 km below the core.
DOTS, CORE_LINE = 0.8175, 22.5
# The two panels cut from Figure 2a of the paper. Nature Publishing Group holds the copyright, so the panels
# and the figure that shows them stay on the project's computer and in a private review folder.
PANELS = HERE.parent / "references/published_panels"
PRIVATE = HERE.parent / "review"
ALONG = "Distance along the core\u2013mantle boundary (km)"
HEIGHT = "Height above the\ncore (km)"
FLAT = ccrs.PlateCarree()


def old_recipe(event, rows, table):
    """Seismograms made with every processing choice of version 1: {station: (time after S, trace)}, and the trace that divided them: (time, trace)."""
    good, _ = P.event_records(event, rows, table, 0.01, 4)
    for g in good:
        g["sh"] = P.sh(g, event)
    s, _ = P.align_on_s(good)
    w = old_wavelet(good)
    out = {}
    for g, a in zip(good, s):
        d = P.deconvolve(g["sh"], w, 1e-4, 0.3, 4)
        k = int(round(a / P.DT))
        k += -40 + int(np.argmax(d[k - 40:k + 41]))
        out[g["sta"]] = P.DT * (np.arange(len(d)) - k), d / d[k]
    return out, (P.DT * (np.arange(len(w)) - int(np.argmax(w))), w / w.max())


def level(t, y):
    """Trace with the mean level ahead of S taken off and S scaled to 1, as the published ones are drawn."""
    base = y[(t > -45) & (t < -6)].mean()
    return (y - base) / (np.interp(0, t, y) - base)


def fig_wiggles():
    """Five published deconvolved seismograms against the same records processed in two ways."""
    goal = json.loads((HERE / "data/published_wiggles.json").read_text())["wiggles"]
    pairs, table = P.load_pairs("data/pairs_original.csv"), responses.by_channel()
    fig, grid = plt.subplots(5, 4, figsize=(WIDTH, 7.0), sharex="col", sharey=True, width_ratios=[0.45, 2, 0.45, 2])
    axes, narrow = grid[:, [1, 3]], grid[:, [0, 2]]
    old, old_source = {}, {}
    for row, (key, line) in enumerate(goal.items()):
        day, sta = key.split()
        event = next(e for e in EVENTS.values() if e["original"] and e["time"].startswith(day))
        if day not in old:
            old[day], old_source[day] = old_recipe(event, pairs[event["id"]], table)
        z = np.load(HERE.parent / f"processed/original/{event['id']}.npz")
        k = [str(x).split(".")[1] for x in z["station"]].index(sta)
        t = P.DT * np.arange(z["deconvolved"].shape[1]) - z["s"][k]
        g, y = np.array(line["time_after_S"]), np.array(line["amplitude"])
        for ax, (when, trace), color in zip(axes[row], (old[day][sta], (t, z["deconvolved"][k])), (OLD, NEW)):
            x = level(when, np.asarray(trace, float))
            ax.axhline(0, color="#cccccc", lw=0.5, zorder=0)
            ax.plot(g, y, color=INK, lw=1.5)
            ax.plot(when, x, color=color, lw=1.1)
            ax.text(0.985, 0.92, f"rms {np.std(np.interp(g, when, x) - y):.2f}", transform=ax.transAxes, ha="right", va="top", fontsize=7)
            ax.set_xlim(-52, 88)
            ax.set_ylim(-0.75, 1.15)
            ax.set_yticks([-0.5, 0, 0.5, 1])
        corner = float(z["highpass"][k])
        mine = MT.divisor(z["wavelets"][list(z["corners"]).index(corner)], corner)[0]
        for ax, (when, x), text in zip(narrow[row], (old_source[day], (P.DT * np.arange(len(mine)) - P.BEFORE, mine)), ("0.01 Hz\n0.0001", f"{corner:g} Hz\n{MT.WATER:g}")):
            ax.axhline(0, color="#cccccc", lw=0.5, zorder=0)
            ax.plot(when, x, color=PULSE, lw=1.1)
            ax.text(0.96, 0.05, text, transform=ax.transAxes, fontsize=5.5, ha="right", va="bottom", color=PULSE)
            ax.set_xlim(-14, 21)
            ax.set_xticks([0, 15])
        for ax, letter in zip(axes[row], "ab"):
            panel(ax, letter if row == 0 else "", f"{sta}, {z['distance'][k]:.1f}\u00b0, earthquake of {day}, M{event['mag']:.1f}", dx=0 if row == 0 else -11, dy=-2)
    lines = [axes[0, 0].plot([], [], color=c, lw=w)[0] for c, w in ((INK, 1.5), (OLD, 1.1), (NEW, 1.1))]
    fig.legend(lines, ["published", "recipe of version 1", "version 2"], loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0), handlelength=2)
    narrow[2, 0].set_ylabel("Amplitude (S peak = 1)")
    for ax in axes[-1]:
        ax.set_xlabel("Time after S (s)")
    for ax in narrow[-1]:
        ax.set_xlabel("Time (s)")
    for ax in narrow[0]:
        ax.set_title("Divided by", fontsize=6.5, color=PULSE, pad=12)
    fig.subplots_adjust(hspace=0.3, wspace=0.05, left=0.08, right=0.99, bottom=0.065, top=0.935)
    save(fig, "compare/published_wiggles")


def old_section(i):
    """What version 1 stored for one earthquake: [(distance, station, time after S, trace)], or none."""
    path = OLD_DATA / f"processed/{i}.npz"
    if not path.is_file():
        return []
    z = np.load(path, allow_pickle=True)
    rows = []
    for m, y in zip(json.loads(str(z["metadata"])), z["deconvolved"]):
        a = float(m["deconvolved_S"])
        rows.append((float(m["distance_deg"]), m["id"], z["t"] - a, y / np.interp(a, z["t"], y)))
    return rows


def headline(event):
    return f"{event['time'][:10]}, M{event['mag']:.1f}, {event['depth']:.0f} km deep, {event.get('place', '')}"


PULSE = "#0b6e4f"                 # color of the traces used for the deconvolution
OLD_BANDS = "high-pass 0.01 Hz, low-pass 0.3 Hz, water level 0.0001"
NEW_BANDS = f"high-pass {MT.CORNERS[0]:g}\u2013{MT.CORNERS[-1]:g} Hz (the lowest that passes), low-pass {P.LOWPASS:g} Hz, water level {MT.WATER:g}"
BANDS = f"Version 1: {OLD_BANDS}. Version 2: {NEW_BANDS}."


def old_pulse(i):
    """The trace that version 1 divided by: [(label, time, trace)]."""
    path = OLD_DATA / f"processed/{i}.npz"
    if not path.is_file():
        return []
    z = np.load(path, allow_pickle=True)
    return [("", z["source_time"] - z["source_time"][np.argmax(z["source"])], z["source"] / z["source"].max())]


def new_pulses(z, after=0):
    """The traces that version 2 divided by, one for each high-pass corner of the good seismograms: [(label, time, trace)]. after=1: divided by themselves."""
    t, out = P.DT * np.arange(int(P.LENGTH / P.DT)) - P.BEFORE, []
    for corner, pulse in zip(z["corners"], z["wavelets"]):
        if (z["highpass"][z["used"].astype(bool)] == corner).any():
            x = MT.divisor(pulse, corner)[after]
            out.append((f"{corner:g} Hz", t, x / x.max()))
    return out


def draw_pulses(ax, lines, right=83):
    """Traces used for the deconvolution, below each other, on the time axis of the seismograms."""
    for k, (label, t, x) in enumerate(lines):
        ax.plot(t, -k + 0.8 * x, color=PULSE, lw=0.9)
        ax.text(right, -k + 0.12, label, fontsize=5.5, ha="right", va="bottom", color=PULSE)
    ax.set_ylim(-max(len(lines), 1) + 0.45, 1.1)
    ax.set_yticks([])


def rows_of_axes(columns, below, above=0.62, left=0.08, right=0.99, head=0.56):
    """Figure with a low row of axes for the traces used for the deconvolution above a row for the seismograms. Heights in inches."""
    height = head + above + 0.32 + below + 0.42
    fig = plt.figure(figsize=(WIDTH, height))
    wide = (right - left - 0.02 * (columns - 1)) / columns
    top, low = [], []
    for c in range(columns):
        x = left + c * (wide + 0.02)
        top.append(fig.add_axes([x, 1 - (head + above) / height, wide, above / height]))
        low.append(fig.add_axes([x, 0.42 / height, wide, below / height], sharex=top[-1], sharey=low[0] if low else None))
        plt.setp(top[-1].get_xticklabels(), visible=False)
        if c:
            plt.setp(low[-1].get_yticklabels(), visible=False)
    return fig, top, low


def fig_sections(numbers=(8, 2, 12, 14)):
    """Record sections of one earthquake: stored by version 1, and version 2 before and after deconvolution."""
    for n in numbers:
        event = EVENTS[NUMBER[n]]
        z = np.load(HERE.parent / f"processed/original/{event['id']}.npz")
        t = P.DT * np.arange(z["deconvolved"].shape[1])
        first = old_section(event["id"])
        shown = [("Version 1, deconvolved", OLD, first)] if first else []        # version 1 used only 9 of the 15 earthquakes
        for title, name in (("Version 2, displacement", "displacement"), ("Version 2, deconvolved", "deconvolved")):
            rows = []
            for k in np.flatnonzero(z["used"]):
                x = z[name][k].astype(float)
                if name == "displacement":
                    x = x / np.interp(z["s"][k], t, x)
                rows.append((z["distance"][k], str(z["station"][k]), t - z["s"][k], x))
            shown.append((title, NEW, rows))
        new = shown[-1][2]
        order = sorted(new + [r for r in first if r[1].split(".")[1] not in {q[1].split(".")[1] for q in new}])
        place = {r[1].split(".")[1]: k for k, r in enumerate(order)}
        fig, top, axes = rows_of_axes(len(shown), min(7.4, 0.2 * len(order) + 0.2), left=0.11)
        strips = ([("Version 1, trace used for the deconvolution", old_pulse(event["id"]))] if first else []) + [
            ("Version 2, traces used for the deconvolution", new_pulses(z)), ("The same, deconvolved with themselves", new_pulses(z, 1))]
        for ax, (title, lines) in zip(top, strips):
            draw_pulses(ax, lines)
            ax.set_title(title, fontsize=6.5, loc="left", pad=3)
        for ax, letter, (title, color, rows) in zip(axes, "abc", shown):
            for d, name, when, x in rows:
                q = (when >= -60) & (when <= 85)
                ax.plot(when[q], place[name.split(".")[1]] + 0.8 * np.clip(x[q], -1.4, 1.4), color=color, lw=0.7)
            panel(ax, letter, f"{title} (n = {len(rows)})")
            ax.set_xlabel("Time after S (s)")
            ax.set_xlim(-60, 85)
            ax.set_xticks(range(-40, 81, 20))
            ax.set_ylim(-1.2, len(order) + 0.5)
            ax.grid(axis="x")
            ax.set_axisbelow(True)
        # PREM times of ScS after S at the distance of each line
        model = TT.Shells(*TT.read_model(), extra=[event["depth"]])
        d = np.array([r[0] for r in order])
        gap = TT.scs_time(model, event["depth"], d) - TT.s_time(model, event["depth"], d)
        for ax in axes:
            for k, g in enumerate(gap):
                ax.plot([g, g], [k - 0.25, k + 0.25], color=INK, lw=0.9)
        axes[0].set_yticks(range(len(order)), [f"{r[1].split('.')[1]}  {r[0]:.1f}\u00b0" for r in order], fontsize=6)
        fig.text(0.012, 1 - 0.07 / fig.get_figheight(), headline(event), fontsize=8, fontweight="bold", va="top")
        fig.text(0.012, 1 - 0.23 / fig.get_figheight(), BANDS if first else BANDS[BANDS.index("Version 2"):], fontsize=6, va="top")
        save(fig, f"compare/section_{event['time'][:10]}")


def profile(name, reference, hide, only=None):
    (a, b) = M.PROFILES[name]
    lat, lon, d = M.great_circle(*a, *b)
    everything = M.load_traces("original", EVENTS)
    rows = [r for r in everything if only is None or r["event"] in only]
    total, count = M.stack(M.prepare(rows, reference, hide), lat, lon)
    return d * M.KM_PER_DEGREE, TT.EARTH - TT.CORE - M.DEPTHS, M.weighted(total, count) * M.PAPER_SIZE / len(everything), count, len(rows)


AMPLITUDE = "Sum of amplitudes weighted by hit count\n(S peak = 1), for 270 seismograms"


def old_image(name, n):
    """A cross-section of version 1 (n seismograms), weighted and scaled like the new ones: (km, height, values)."""
    z = np.load(OLD_DATA / f"images/{name}.npz", allow_pickle=True)
    value = M.weighted(np.nan_to_num(z["mean"][0]) * z["hitcount"][0], z["hitcount"][0]) * M.PAPER_SIZE / n
    return z["distance_km"] * 1700 / z["distance_km"].max(), 2891 - z["depth"], value


def draw_section(ax, x, h, total):
    im = ax.pcolormesh(x, h, total.T, cmap=STACK_COLORS, norm=STACK_NORM, shading="nearest", rasterized=True)
    ax.set_aspect("equal")
    ax.set_xlim(0, 1700)
    ax.set_ylim(0, 579)
    ax.set_yticks([0, 200, 400])
    return im


def published_box(ax, name):
    x1, x2, h1, h2 = PUBLISHED[name]
    ax.add_patch(plt.Rectangle((x1, h1), x2 - x1, h2 - h1, fill=False, ec=INK, lw=0.8, ls=(0, (4, 2))))


def color_bar(fig, im, box):
    bar = fig.colorbar(im, cax=fig.add_axes(box), ticks=STACK_TICKS)
    bar.set_label(AMPLITUDE, labelpad=6)
    bar.outline.set_linewidth(0.5)


def fig_images():
    """The two cross-sections of the paper's Figure 2a: version 1 and version 2. A private copy adds the published ones."""
    draw_images(False)
    if PANELS.is_dir():
        draw_images(True)


def draw_images(private):
    first = 1 if private else 0                 # row of version 1
    fig, axes = plt.subplots(first + 2, 2, figsize=(WIDTH, 4.2 if private else 2.95), sharex=True, sharey=True)
    for c, name in enumerate("AB"):
        if private:
            picture = np.array(Image.open(PANELS / f"figure2a_{name}.png").convert("RGB"))
            axes[0, c].imshow(picture, extent=(0, picture.shape[1] / DOTS, -CORE_LINE / DOTS, (picture.shape[0] - CORE_LINE) / DOTS), aspect="equal", interpolation="none")
        x, h, old = old_image(f"historical_profile{name}", 80)
        draw_section(axes[first, c], x, h, old.T)
        x, h, total, count, n = profile(name, "ScS", False)
        im = draw_section(axes[first + 1, c], x, h, total)
        for r, text in enumerate(["published, 270 seismograms"] * first + ["version 1, 80 seismograms", f"version 2, {n} seismograms"]):
            panel(axes[r, c], "abcdef"[2 * r + c], f"{name}\u2013{name}\u2032, {text}")
        axes[first + 1, c].set_xlabel(ALONG)
    for ax in axes[first:, 0]:
        published_box(ax, "southeast")
        published_box(ax, "northwest")
    for ax in axes[:, 0]:
        ax.set_ylabel(HEIGHT)
    for c, name, x, h in ((0, "Scd", 860, 326), (0, "Scd", 235, 176), (0, "ScS", 1000, 68), (1, "Scd", 860, 340), (1, "ScS", 215, 330)):
        axes[first + 1, c].text(x, h, name, fontsize=7, ha="center", va="center")
    axes[first + 1, 0].annotate("Sbc", (400, 66), (150, 100), fontsize=7, ha="center", va="center", arrowprops=dict(arrowstyle="-", lw=0.6, color=INK, shrinkA=1, shrinkB=1))
    fig.subplots_adjust(hspace=0.16, wspace=0.06, left=0.08, right=0.9, top=0.95 if private else 0.93, bottom=0.09 if private else 0.13)
    color_bar(fig, im, [0.915, 0.2, 0.014, 0.6])
    if private:
        save(fig, "images_with_published", PRIVATE)
    else:
        save(fig, "compare/images_original")


def fig_groups():
    """Profile A-A' for each group of earthquakes of Supplementary Figure 2, with both reference phases."""
    fig, axes = plt.subplots(4, 2, figsize=(WIDTH, 5.6), sharex=True, sharey=True)
    for r, name in enumerate(["South", "Central", "North", "All"]):
        only = [NUMBER[k] for k in (GROUPS[name] if name in GROUPS else sum(GROUPS.values(), ()))]
        for c, ref in enumerate(("ScS", "S")):
            x, h, total, count, n = profile("A", ref, False, only)
            im = draw_section(axes[r, c], x, h, total)
            panel(axes[r, c], "abcdefgh"[2 * r + c], f"{name} ({n} seismograms), {ref} as reference")
        axes[r, 0].set_ylabel(HEIGHT)
    published_box(axes[0, 0], "southeast")
    published_box(axes[1, 0], "northwest")
    for ax in axes[-1]:
        ax.set_xlabel(ALONG)
    fig.subplots_adjust(hspace=0.16, wspace=0.06, left=0.08, right=0.9, top=0.96, bottom=0.07)
    color_bar(fig, im, [0.915, 0.25, 0.014, 0.5])
    save(fig, "compare/groups_original")


def old_pairs(name):
    """Earthquake and station of the seismograms version 1 used in one of its data sets."""
    out = []
    for f in sorted((OLD_DATA / "processed").glob("*.npz")):
        e = json.loads(f.with_suffix("").with_suffix(".audit.json").read_text())["event"]
        if name == "original" and not e.get("historical"):
            continue
        z = np.load(f, allow_pickle=True)
        out += [(e, m) for m in json.loads(str(z["metadata"]))]
    return out


def fig_data():
    """How much of the paper's Figure 1 each version recovered."""
    fig = plt.figure(figsize=(WIDTH, 4.5))
    new = [r for r in csv.DictReader(open(HERE / "data/traces_original.csv")) if r["noise"]]
    old = old_pairs("original")
    paper = list(csv.DictReader(open(HERE / "data/pairs_original.csv")))
    views = (("Version 1", OLD, {(round(e["latitude"], 2), round(e["longitude"], 2)) for e, _ in old},
              {(m["station_latitude"], m["station_longitude"]) for _, m in old}, len(old), len({e["id"] for e, _ in old})),
             ("Version 2", NEW, {(EVENTS[r["event"]]["lat"], EVENTS[r["event"]]["lon"]) for r in new},
              {(float(r["lat"]), float(r["lon"])) for r in new}, len(new), len({r["event"] for r in new})))
    for k, (title, color, quakes, stations, n, m) in enumerate(views):
        ax = map_axes(fig, 121 + k, ccrs.Mercator(central_longitude=-95), (-128, -56, -33, 48), left=k == 0)
        ax.plot([float(r["lon"]) for r in paper], [float(r["lat"]) for r in paper], "^", ms=5, mfc="none", mec=INK, mew=0.5, transform=FLAT)
        ax.plot([EVENTS[i]["lon"] for i in NUMBER.values()], [EVENTS[i]["lat"] for i in NUMBER.values()], "*", ms=9, mfc="none", mec=INK, mew=0.5, transform=FLAT)
        ax.plot([p[1] for p in stations], [p[0] for p in stations], "^", ms=3, mew=0, color=color, transform=FLAT)
        ax.plot([p[1] for p in quakes], [p[0] for p in quakes], "*", ms=5.5, mew=0, color=color, transform=FLAT)
        panel(ax, "ab"[k], f"{title}: {n} seismograms, {m} earthquakes")
        distance_scale(ax, -112, -28, 1000)
    first = fig.axes[0]
    first.plot([], [], "^", ms=5, mfc="none", mec=INK, mew=0.5, label="station of the paper")
    first.plot([], [], "*", ms=9, mfc="none", mec=INK, mew=0.5, label="earthquake of the paper")
    first.plot([], [], "s", ms=4, color=OLD, label="used by version 1")
    first.plot([], [], "s", ms=4, color=NEW, label="usable in version 2")
    fig.legend(*first.get_legend_handles_labels(), loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.0))
    fig.subplots_adjust(wspace=0.04, bottom=0.1)
    save(fig, "compare/data_original")


def bounce_points(elat, elon, depth, slat, slon, distance, fraction):
    """Place where ScS touches the core, for one earthquake and many stations."""
    grid, share = fraction
    f = np.interp(distance, grid, share)
    a = np.array([np.cos(np.radians(elat)) * np.cos(np.radians(elon)), np.cos(np.radians(elat)) * np.sin(np.radians(elon)), np.sin(np.radians(elat))])[None]
    la, lo = np.radians(slat), np.radians(slon)
    b = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]
    w = np.arccos(np.clip((a * b).sum(1), -1, 1))[:, None]
    p = (np.sin((1 - f[:, None]) * w) * a + np.sin(f[:, None] * w) * b) / np.sin(w)
    return np.degrees(np.arcsin(np.clip(p[:, 2], -1, 1))), np.degrees(np.arctan2(p[:, 1], p[:, 0]))


def scs_share(depth):
    """Share of the distance covered on the way down to the core, against total distance."""
    model = TT.Shells(*TT.read_model(), extra=[depth])
    p = model.nb[0] * np.sin(np.linspace(0.01, np.pi / 2, 1500))
    down, up = model.up(p, TT.CORE, TT.EARTH - depth)[0], model.up(p, TT.CORE, TT.EARTH)[0]
    return np.degrees(down + up), down / (down + up)


def fig_map():
    """The paper's Figure 1 made again: earthquakes, stations, paths, ScS reflection points and profiles."""
    rows = [r for r in csv.DictReader(open(HERE / "data/traces_original.csv")) if r["noise"]]
    fig = plt.figure(figsize=(WIDTH, 4.0))
    ax = map_axes(fig, [0.055, 0.08, 0.387, 0.86], ccrs.Mercator(central_longitude=-95), (-128, -56, -33, 48))
    near = map_axes(fig, [0.515, 0.08, 0.475, 0.86], ccrs.Mercator(central_longitude=-90), (-105, -75, -8, 22), 5, detail="50m")
    counts = {}
    for i in dict.fromkeys(r["event"] for r in rows):
        e, part = EVENTS[i], [r for r in rows if r["event"] == i]
        g = GROUP[e["original"]]
        color, mark = GROUP_LOOK[g]
        la, lo = (np.array([float(r[k]) for r in part]) for k in ("lat", "lon"))
        for a, b in zip(la, lo):
            ax.plot([e["lon"], b], [e["lat"], a], color="#b9b9b5", lw=0.25, transform=ccrs.Geodetic(), zorder=1)
        y, x = bounce_points(e["lat"], e["lon"], e["depth"], la, lo, np.array([float(r["distance"]) for r in part]), scs_share(e["depth"]))
        ok = np.array([r["used"] == "1" for r in part])
        near.plot(x[~ok], y[~ok], mark, ms=3, mfc="none", mec=color, mew=0.5, transform=FLAT, zorder=3)
        near.plot(x[ok], y[ok], mark, ms=3.2, color=color, mec="white", mew=0.25, transform=FLAT, zorder=4)
        ax.plot(x[ok], y[ok], ".", ms=1.6, color=color, transform=FLAT, zorder=3)
        ax.plot(lo, la, "^", ms=3, color=INK, mew=0, transform=FLAT, zorder=4)
        ax.plot(e["lon"], e["lat"], "*", ms=7, color=color, mec=INK, mew=0.35, transform=FLAT, zorder=5)
        counts[g] = counts.get(g, 0) + int(ok.sum())
    for name, (a, b) in M.PROFILES.items():
        lat, lon, _ = M.great_circle(*a, *b)
        for where in (ax, near):
            where.plot(lon, lat, color=INK, lw=0.9, transform=FLAT, zorder=2)
        for (y, x), text, side in ((a, name, -1), (b, name + "\u2032", 1)):
            near.text(x + 0.7, y + 0.1 * side, text, ha="left", va="center", fontsize=8, fontweight="bold", transform=FLAT)
    box = np.array([(-103, -6), (-77, -6), (-77, 20), (-103, 20), (-103, -6)])
    for where in (ax, near):
        where.plot(box[:, 0], box[:, 1], color=INK, lw=0.6, ls=(0, (4, 2)), transform=FLAT, zorder=2)
    for g in ("South", "Central", "North"):
        near.plot([], [], GROUP_LOOK[g][1], ms=3.6, color=GROUP_LOOK[g][0], label=f"{g} ({counts[g]})")
    near.plot([], [], "o", ms=3.2, mfc="none", mec=SOFT, mew=0.5, label="left out")
    near.legend(loc="center left", bbox_to_anchor=(0.075, 0.53), handletextpad=0.2, borderpad=0.4, title="Earthquake group", title_fontsize=7, alignment="left")
    distance_scale(ax, -112, -28, 1000)
    distance_scale(near, -95.5, -5.0, 500, "core")
    panel(ax, "a", "Earthquakes, stations and paths")
    panel(near, "b", "Reflection points of ScS at the core")
    save(fig, "compare/map_original")


def fig_noise():
    """One change at a time: noise ahead of S, difference from the five published seismograms, northwest reflector."""
    rows = json.loads((HERE / "data/test_noise.json").read_text())
    start = next(k for k, r in enumerate(rows) if r["name"].startswith("Version 2"))
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 3.3), sharey=True)
    y = [-(k + (k >= start) * 0.8) for k in range(len(rows))]
    looks = (("noise", "Noise ahead of S", 3, "rms (S peak = 1)", (0, 0.05, 0.1)), ("difference", "Misfit to published", 2, "rms (S peak = 1)", (0, 0.2, 0.4)),
             ("reflector", "Northwest reflector", 2, "mean amplitude (S peak = 1)", (0, 0.1, 0.2)))
    for ax, letter, (key, title, digits, label, ticks) in zip(axes, "abc", looks):
        ends = [r["reflector_95"][1] if key == "reflector" else r[key] for r in rows]
        for k, r in enumerate(rows):
            whole, color = r["name"].startswith("Version"), OLD if k < start else NEW
            ax.plot(r["reflector_95"] if key == "reflector" else [0, r[key]], [y[k]] * 2, color=color, lw=1.6 if key == "reflector" else 0.8, alpha=0.45, solid_capstyle="round")
            ax.plot(r[key], y[k], "o", ms=5.5 if whole else 4.5, mfc=color if whole else "white", mec=color, mew=1.1)
            ax.text(ends[k] + 0.05 * max(ends), y[k], f"{r[key]:.{digits}f}".replace("-", "\u2212"), va="center", fontsize=7)
        panel(ax, letter, title)
        ax.set_xlabel(label)
        ax.set_xticks(ticks)
        ax.set_xlim(min(0, min(r["reflector_95"][0] for r in rows) - 0.01) if key == "reflector" else 0, max(ends) * (1.55 if key == "reflector" else 1.32))
        ax.set_ylim(y[-1] - 0.7, 0.7)
        ax.grid(axis="x")
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
    axes[2].axvline(0, color="#999999", lw=0.7)
    names = [r["name"] if r["name"].startswith("Version") else ("only: " if k < start else "but: ") + r["name"] for k, r in enumerate(rows)]
    axes[0].set_yticks(y, names)
    for label, r in zip(axes[0].get_yticklabels(), rows):
        label.set_fontweight("bold" if r["name"].startswith("Version") else "normal")
    fig.subplots_adjust(wspace=0.07, left=0.31)
    save(fig, "compare/why_noisy")


def fig_recipe():
    """How close every choice comes to the five published seismograms and to the two published cross-sections."""
    rows = json.loads((HERE / "data/test_image.json").read_text())
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 3.4), sharey=True)
    y = [-(k + (r["name"].startswith("Version 1")) * 0.6) for k, r in enumerate(rows)]
    for k, r in enumerate(rows):
        whole = r["name"].startswith("Version")
        color = OLD if "ersion 1" in r["name"] else NEW
        look = dict(ms=5.5 if whole else 4.5, mec=color, mew=1.1, mfc=color if whole else "white")
        axes[0].plot([0, r["seismograms"]], [y[k]] * 2, color=color, lw=0.8, alpha=0.45)
        axes[0].plot(r["seismograms"], y[k], "o", **look)
        axes[0].text(r["seismograms"] + 0.017, y[k], f"{r['seismograms']:.2f}", va="center", fontsize=7)
        axes[1].plot([0, r["image"]], [y[k]] * 2, color=color, lw=0.8, alpha=0.45)
        axes[1].plot(r["image"], y[k], "o", **look)
        axes[1].text(r["image"] + 0.034, y[k], f"{r['image']:.2f}", va="center", fontsize=7)
        n = r["passed"]["All"]
        axes[2].plot([0, n], [y[k]] * 2, color=color, lw=0.8, alpha=0.45)
        axes[2].plot(n, y[k], "o", **look)
        axes[2].text(280, y[k], str(n), va="center", fontsize=7)
    panel(axes[0], "a", "Misfit to seismograms")
    axes[0].set_xlabel("rms (S peak = 1)")
    axes[0].set_xlim(0, 0.42)
    panel(axes[1], "b", "Misfit to image")
    axes[1].set_xlabel("rms (length of color scale = 1)")
    axes[1].set_xlim(0, 1.3 * max(r["image"] for r in rows))
    panel(axes[2], "c", "Seismograms that pass")
    axes[2].set_xlabel("number")
    axes[2].set_xlim(0, 330)
    axes[2].axvline(270, color=INK, lw=0.7, ls=(0, (4, 2)))
    axes[2].text(264, y[-1] + 0.95, "270 in the paper", fontsize=7, va="center", ha="right")
    axes[2].set_xticks([0, 100, 200])
    axes[1].set_xticks([0, 0.2, 0.4])
    for ax in axes:
        ax.set_ylim(y[-1] - 0.7, 0.95)
        ax.grid(axis="x")
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(y, [r["name"] if r["name"].startswith("Version") else "but: " + r["name"] for r in rows])
    for label, r in zip(axes[0].get_yticklabels(), rows):
        label.set_fontweight("bold" if r["name"].startswith("Version") else "normal")
    fig.subplots_adjust(wspace=0.07, left=0.31)
    save(fig, "compare/recipe")


def fig_step():
    """Amplitude against height below the South and the Central earthquakes, and the peaks for other choices."""
    rows = json.loads((HERE / "data/test_step.json").read_text())
    names = list(dict.fromkeys(r["name"] for r in rows))
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 4.9), sharex=True, sharey="row", height_ratios=(1, 1.15))
    for c, ref in enumerate(("ScS", "S")):
        top, low = axes[:, c]
        best = next(q for q in rows if q["name"] == "Version 2 recipe" and q["reference"] == ref)
        h = np.array(best["heights"])
        for group in ("South", "Central"):
            color, mark = GROUP_LOOK[group]
            r = best[group]
            top.fill_between(h, *r["curve_95"], color=color, alpha=0.18, lw=0)
            top.plot(h, r["curve"], color=color, lw=1.3, label=f"{group} earthquakes ({r['seismograms']} seismograms)")
            top.plot(r["height"], r["amplitude"], mark, ms=4.5, color=color)
            low_label = group == "Central" and ref == "ScS"
            top.annotate(f"{r['height']:.0f} km", (r["height"], r["amplitude"]), (0, -6 if low_label else 6), textcoords="offset points", ha="center", va="top" if low_label else "bottom",
                         fontsize=7, bbox=dict(fc="white", ec="none", alpha=0.75, pad=0.6))
            for k, name in enumerate(names):
                q = next(q for q in rows if q["name"] == name and q["reference"] == ref)[group]
                low.plot(q["height_95"], [-k] * 2, color=color, lw=1.6, alpha=0.45, solid_capstyle="round")
                low.plot(q["height"], -k, mark, ms=4.5, mec=color, mfc=color if q["amplitude_95"][0] > 0 else "white")
        for k, name in enumerate(names):
            q = next(q for q in rows if q["name"] == name and q["reference"] == ref)
            seen = min(q[g]["amplitude_95"][0] for g in ("South", "Central")) > 0       # a step needs two reflectors
            low.text(452, -k, f"{q['step']:+.0f}" if seen else "none", va="center", ha="right", fontsize=7)
        low.text(452, 0.8, "step (km)", ha="right", va="center", fontsize=7, color=SOFT)
        top.axhline(0, color="#999999", lw=0.5)
        if ref == "ScS":
            for name, group in (("southeast", "South"), ("northwest", "Central")):
                for ax in (top, low):
                    ax.axvspan(*PUBLISHED[name][2:], color=GROUP_LOOK[group][0], alpha=0.10, lw=0)
                top.text(np.mean(PUBLISHED[name][2:]), -0.105, "paper", ha="center", va="bottom", fontsize=6.5, color=SOFT)
        panel(top, "ab"[c], f"{ref} as reference")
        panel(low, "cd"[c], "Peak height for other choices")
        low.set_xlabel("Height above the core (km)")
        low.set_xlim(100, 460)
        low.grid(axis="x")
        low.set_axisbelow(True)
        low.tick_params(axis="y", length=0)
    axes[0, 0].set_ylabel("Mean amplitude (S peak = 1)")
    axes[0, 0].set_ylim(-0.12, 0.52)
    axes[0, 0].legend(loc="upper right")
    axes[1, 0].set_yticks([-k for k in range(len(names))], names)
    axes[1, 0].set_ylim(-len(names) + 0.4, 1.4)
    fig.subplots_adjust(wspace=0.05, hspace=0.17, left=0.24)
    save(fig, "compare/step_choices")


def fig_hits():
    """Seismograms that contribute along A-A': read off the paper's figure, and from the recovered set."""
    r = json.loads((HERE / "data/test_counts.json").read_text())
    number = lambda v: np.array([np.nan if q is None else q for q in v], float)
    x, h = np.array(r["km"], float), np.array(r["height"], float)
    old = np.load(OLD_DATA / "images/historical_profileA.npz", allow_pickle=True)
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 4.3))
    dash = (0, (4, 2))
    for ax, z, letter in ((axes[0, 0], 100, "a"), (axes[0, 1], 500, "b")):
        ax.plot(x, number(r["published"][f"ScS {z} km"]), color=INK, lw=1.8)
        ax.plot(x, number(r["upward"][f"ScS {z} km"]), color=NEW, lw=0.9, ls=(0, (1.5, 1.5)))
        ax.plot(x, number(r["new"][f"ScS {z} km"]), color=NEW, lw=1.3)
        ax.plot(old["distance_km"] * 1700 / old["distance_km"].max(), old["hitcount"][0][np.argmin(np.abs(2891 - old["depth"] - z))], color=OLD, lw=1.3)
        panel(ax, letter, f"{z} km above the core, ScS as reference")
        ax.set_xlabel("Distance along A\u2013A\u2032 (km)")
        ax.set_xlim(0, 1700)
        ax.set_ylim(0, 270)
        ax.set_ylabel("Contributing seismograms")
    ax = axes[1, 0]
    for ref, line in (("ScS", "-"), ("S", dash)):
        ax.plot(h, number(r["column_900km"]["published"][ref]), color=INK, lw=1.8, ls=line)
        ax.plot(h, number(r["column_900km"]["new"][ref]), color=NEW, lw=1.3, ls=line)
    ax.text(388, 60, "ScS as\nreference", fontsize=7, ha="right", color=INK)
    ax.text(572, 202, "S as reference\n(dashed)", fontsize=7, color=INK, ha="right")
    ax.plot([395, 440], [80, 128], color=INK, lw=0.5)
    panel(ax, "c", "900 km along A\u2013A\u2032")
    ax.set_xlabel("Height above the core (km)")
    ax.set_ylabel("Contributing seismograms")
    ax.set_xlim(0, 580)
    ax.set_ylim(0, 270)
    ax = axes[1, 1]
    w = [q["seconds"] for q in r["rms_by_width"]]
    for ref, line in (("ScS", "-"), ("S", dash)):
        ax.plot(w, [q[ref] for q in r["rms_by_width"]], "o", ls=line, color=NEW, lw=1.1, ms=3.5, label=f"{ref} as reference")
    ax.legend(loc="upper center", handlelength=2.6)
    panel(ax, "d", "Width of the part removed around S")
    ax.set_xlabel("Removed within (s)")
    ax.set_ylabel("rms difference (seismograms)")
    ax.set_xlim(0.5, 6.5)
    ax.set_ylim(0, 30)
    for ax in axes.flat:
        ax.grid(axis="y")
        ax.set_axisbelow(True)
    lines = [plt.Line2D([], [], color=c, lw=l, ls=s) for c, l, s in ((INK, 1.8, "-"), (NEW, 1.3, "-"), (NEW, 0.9, (0, (1.5, 1.5))), (OLD, 1.3, "-"))]
    fig.legend(lines, ["published", "version 2", "version 2, upward rays only", "version 1"], loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.0), handlelength=2)
    fig.subplots_adjust(left=0.075, right=0.985, top=0.885, bottom=0.105, wspace=0.2, hspace=0.52)
    save(fig, "compare/hit_counts")


ALL = dict(map=fig_map, wiggles=fig_wiggles, noise=fig_noise, recipe=fig_recipe, sections=fig_sections, images=fig_images, groups=fig_groups, hits=fig_hits,
           step=fig_step, data=fig_data)

if __name__ == "__main__":
    for name in sys.argv[1:] or ALL:
        ALL[name]()
