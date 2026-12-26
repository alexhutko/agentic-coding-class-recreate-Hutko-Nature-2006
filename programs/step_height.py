"""How high is the reflector on each side of the step? Heights read with PREM, corrected with synthetic seismograms.

  python3 programs/step_height.py expanded        (or: original)

Heights read from stacks depend on the reference phase, because PREM is not the true velocity: above the core the
ScS wave arrives 1 to 2 s earlier than in PREM. The paper notes differences of up to 70 km. Here the difference is
used. For each side of the step, layered models were made with a reflector at four heights and a velocity below it
that gives the observed ScS-S time (wavefield.py: 1.5% jump). Their synthetic seismograms are stacked exactly like the
data, at the same stations. This gives the apparent height for every true height, with S and with ScS as reference,
and the observed apparent heights are turned into true heights.

South side: 1.5-5 N, mostly South earthquakes. North side: 5-14 N, mostly Central earthquakes. Both 92-88 W.
Writes data/step_height.json and figures/expanded/step_size.
"""
import json
import sys

import numpy as np

import figures_compare as F
import figures_expanded as X
import figures_region as R
import migrate as M
import process as P
import travel_times as TT
import wavefield as W
from style import HERE, INK, NEW, SOFT, WIDTH, panel, plt, save

BOXES = {"south": (1.5, 5.0), "north": (5.0, 14.0)}               # latitude; both from 92 to 88 W
LOOK = {"S": ("#1f6fd0", "o"), "ScS": ("#d0472f", "s")}


def in_box(rows, side):
    a, b = BOXES[side]
    return [r for r in rows if a <= r["bounce"][0] < b and -92 <= r["bounce"][1] <= -88]


def early(rows):
    """Observed ScS-S time minus that of PREM (s)."""
    grid, out = np.arange(60, 90.01, 0.1), []
    for h in {r["depth"] for r in rows}:
        model = TT.Shells(*TT.read_model(), extra=[h])
        table = TT.scs_time(model, h, grid) - TT.s_time(model, h, grid)
        out += [r["scs"] - r["s"] - np.interp(r["distance"], grid, table) for r in rows if r["depth"] == h]
    return np.array(out)


def synthetic_rows(name, side, rows):
    """The seismograms of one side, replaced by synthetics from the mean source of its main group of earthquakes."""
    lat, lon, depth = R.step_events()[W.SIDES[side][0].split("_")[1]]
    places = np.array([(r["lat"], r["lon"]) for r in rows])
    x = R.distance_azimuth(lat, lon, places[:, 0], places[:, 1])[0]
    b = F.bounce_points(lat, lon, depth, places[:, 0], places[:, 1], x, R.share(depth))
    model = TT.Shells(*TT.read_model(), extra=[depth])
    gap, out = TT.scs_time(model, depth, x) - TT.s_time(model, depth, x), []
    for k in np.flatnonzero((x > 63) & (x < 87)):
        t, y = R.synthetic(name, float(x[k]))
        near, late = np.abs(t) < 4, np.abs(t - gap[k]) < 4
        out.append(dict(event=name, elat=lat, elon=lon, depth=depth, station=rows[k]["station"], lat=places[k, 0], lon=places[k, 1], distance=float(x[k]), trace=y[0],
                        bounce=(float(b[0][k]), float(b[1][k])), s=P.BEFORE + t[near][np.argmax(y[0][near])], scs=P.BEFORE + t[late][np.argmax(y[0][late])]))
    return in_box(out, side)


def main():
    name = sys.argv[1]
    paper, random = set(F.NUMBER.values()), np.random.default_rng(1)
    old = [r for r in M.load_traces("original", F.EVENTS) if R.inside(r)]
    sets = {"paper's 15 earthquakes": old}
    if name != "original":
        X.SETS[:] = [name]
        X.data.cache_clear()
        sets["other earthquakes"] = [r for r in X.data() if r["event"] not in paper]
    main_set = list(sets)[-1]
    out = {"sets": {}, "models": {}}
    for label, rows in sets.items():
        for side in BOXES:
            part = in_box(rows, side)
            late = early(part)
            q = {ref: X.reflector(R.reflection_amplitudes(part, ref, X.KM), random) for ref in LOOK}
            clear = {ref: X.reflector(X.clear_of_s(part, ref), random)["height"] for ref in LOOK}      # the same from readings that S cannot disturb
            print("   clear of S:", {ref: f"{h:.0f} km" for ref, h in clear.items()})
            out["sets"].setdefault(label, {})[side] = dict(seismograms=len(part), scs_minus_s=round(float(np.median(late)), 2), clear_of_s=clear, **q)
            print(f"{label:24s}{side:6s} {len(part):5d} seismograms, ScS-S {np.median(late):+.2f} s from PREM, height with S {q['S']['height']:.0f} ({q['S']['low']:.0f}-{q['S']['high']:.0f}), with ScS {q['ScS']['height']:.0f} ({q['ScS']['low']:.0f}-{q['ScS']['high']:.0f})")
    for side, (_, _, _, tops) in W.SIDES.items():
        rows = in_box(sets[main_set], side)
        # In the thinnest layer the reflection merges with ScS, and the stack shows no separate peak: left out
        names = [f"{side}{top}" for top in tops if top > 140] + [n for n in W.FAST if n.startswith(side)]
        table = []
        for model in names:
            made = synthetic_rows(model, side, rows)
            q = {ref: X.reflector(R.reflection_amplitudes(made, ref, X.KM), random)["height"] for ref in LOOK}
            table.append(dict(model=model, true=int(model[5:8]), jump_percent=2.5 if model in W.FAST else 1.5, scs_minus_s=round(float(np.median(early(made))), 2), **q))
            print(f"  model {model}: {len(made)} synthetics, ScS-S {table[-1]['scs_minus_s']:+.2f} s, apparent height with S {q['S']:.0f}, with ScS {q['ScS']:.0f}")
        out["models"][side] = table
    # From apparent to true heights. With S as reference for both sets: the correction hardly depends on the ScS-S time.
    # With ScS only for the set whose ScS-S time the models have.
    for label, sides in out["sets"].items():
        for side, d in sides.items():
            plain = [m for m in out["models"][side] if m["jump_percent"] == 1.5]
            d["true"] = {}
            for ref in LOOK if label == main_set else ("S",):
                late = np.mean([m[ref] - m["true"] for m in plain])            # the same within 10 km for all heights
                d["true"][ref] = dict(height=round(d[ref]["height"] - late), low=round(d[ref]["low"] - late), high=round(d[ref]["high"] - late), correction=round(-late))
        out["sets"][label]["step"] = {ref: sides["north"]["true"][ref]["height"] - sides["south"]["true"][ref]["height"] for ref in sides["south"]["true"]}
        print(label, "true heights:", {s: sides[s]["true"] for s in BOXES}, "step:", out["sets"][label]["step"])
    (HERE / "data/step_height.json").write_text(json.dumps(out, indent=1))
    draw(out, main_set)


def draw(out, main_set):
    """Apparent against true height on both sides, and the corrected heights of both sets of earthquakes."""
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 2.75), gridspec_kw=dict(width_ratios=[1, 1, 1.05]))
    for ax, side, letter in zip(axes, BOXES, "ab"):
        d = out["sets"][main_set][side]
        for ref, (color, mark) in LOOK.items():
            for jump, face in ((1.5, color), (2.5, "white")):
                part = sorted((m["true"], m[ref]) for m in out["models"][side] if m["jump_percent"] == jump)
                ax.plot(*np.array(part).T, "-" if jump == 1.5 else "", marker=mark, ms=4.5, color=color, mfc=face, mec=color, mew=1, lw=1)
            q = d["true"][ref]
            ax.axhspan(d[ref]["low"], d[ref]["high"], color=color, alpha=0.18, lw=0)
            ax.plot([q["height"]] * 2, [90, d[ref]["height"]], color=color, lw=0.8, ls=(0, (3, 2)))
            ax.plot(q["height"], d[ref]["height"], "*", ms=9, color=color, mec=INK, mew=0.5, zorder=5)
        ax.plot([90, 400], [90, 400], color=SOFT, lw=0.6)
        ax.set_xlim(150, 375)
        ax.set_ylim(130, 375)
        ax.set_aspect("equal")
        ax.set_xticks([200, 300])
        ax.set_yticks([150, 200, 250, 300, 350])
        ax.set_xlabel("True height in the model (km)")
        panel(ax, letter, f"{side.title()}, {d['seismograms']:,} seismograms")
    axes[0].set_ylabel("Height read from the stack (km)")
    axes[1].set_yticklabels([])
    ax = axes[2]
    for k, (label, ref) in enumerate([(s, r) for s in out["sets"] for r in out["sets"][s]["step"]]):
        color, mark = LOOK[ref]
        for x, side in enumerate(BOXES):
            q = out["sets"][label][side]["true"][ref]
            at = x + 0.11 * (k - 1)
            ax.plot([at, at], [q["low"], q["high"]], color=color, lw=1.4)
            ax.plot(at, q["height"], mark, ms=5, color=color, mfc=color if label == main_set else "white", mec=color, mew=1)
            ax.text(at + 0.05 * (1 if k == 2 else -1), q["height"], f"{q['height']:.0f}", fontsize=6.5, ha="left" if k == 2 else "right", va="center") if k != 1 else None
        ax.plot([], [], mark, ms=5, color=color, mfc=color if label == main_set else "white", mec=color, mew=1, label=f"{'new' if label == main_set else 'paper'}, {ref}")
    ax.set_xlim(-0.45, 1.45)
    ax.set_ylim(130, 375)
    ax.set_xticks([0, 1], ["South", "North"])
    ax.set_ylabel("True height (km)")
    ax.grid(axis="y")
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", handletextpad=0.2, title="Earthquakes, reference", title_fontsize=6.5, alignment="left")
    panel(ax, "c", "Corrected heights")
    fig.subplots_adjust(left=0.075, right=0.99, top=0.9, bottom=0.15, wspace=0.16)
    p = axes[2].get_position()                                # room for its axis label
    axes[2].set_position([p.x0 + 0.045, p.y0, p.width - 0.045, p.height])
    save(fig, "expanded/step_size")


if __name__ == "__main__":
    main()
