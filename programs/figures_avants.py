"""The central Pacific with only the data of Avants et al. (2006): which of their seismograms are here, and the stacks of their nine bins.

  python3 programs/figures_avants.py

Avants, Lay, Russell & Garnero (2006, J. Geophys. Res. 111, B05305, doi:10.1029/2004JB003270) stacked 442 seismograms of 37 earthquakes in
Tonga-Fiji, recorded in the western United States, in nine bins of ScS reflection points. Their list of earthquakes is not online any
more. avants_data.py explains how 32 earthquakes and their stations were found from the rings of their Figure 2a. This program stacks
the same seismograms in the same bins, in their way: traces scaled and aligned on ScS, times from their reference model M1 (Ritsema et al.,
1997), 95% range from random resampling (Revenaugh & Meyer, 1997). Their own stacks, read from their Figure 5 (data/avants_published.json),
are drawn for comparison only. Newer seismograms from the same earthquake region (2002 and later) are stacked in the same way.
Shaded heights are read less than 6 s after S, where the tail of S disturbs them.

Writes figures/expanded/avants.png and .pdf and data/avants_bins.json.
"""
from collections import Counter
import csv
from functools import lru_cache
import json

import numpy as np

import figures_compare as F
import figures_expanded as X
import figures_region as R
import migrate as M
import process as P
import tomography
import travel_times as TT
from style import HERE, INK, SOFT, WIDTH, plt

KM = np.arange(-150, 401, 5.0)                       # heights above the core, km
RESAMPLES = 500
BINS = {k: v[:4] for k, v in X.AVANTS.items()}       # west, east, south, north
# Number of traces in each bin of their Figure 5, at the height of ScS
PUBLISHED_COUNT = {"A": 17, "B": 46, "C": 48, "D": 48, "E": 82, "F": 47, "G": 31, "H": 41, "I": 36}
STATES = (("used", "in the stacks here", "#1f6fd0"), ("failed", "record here, fails the checks", "#b06a00"), ("missing", "no record at the data centers", "#c22f1f"),
          ("waiting", "at NCEDC, which did not answer", "#8e44ad"))


def published():
    return json.loads((HERE / "data/avants_published.json").read_text())


@lru_cache(maxsize=None)
def m1():
    """Reference model M1: PREM down to 2200 km, below that the values read from their Figure 1a."""
    z, v = TT.read_model()
    deep = np.array([q for q in published()["M1"] if q[1] > 7.0])
    keep = z < 2199
    return np.r_[z[keep], deep[:, 0], deep[-1, 0] + 400], np.r_[v[keep], deep[:, 1], deep[-1, 1]]


@lru_cache(maxsize=None)
def ahead_of_scs(depth):
    """Seconds by which a flat reflector at each height of KM arrives ahead of ScS in M1: (heights, distances of R.REFLECTION_GRID)."""
    z, v = m1()
    heights = [0.0, *KM]
    model = TT.Shells(z, v, extra=[depth, *(TT.EARTH - TT.CORE - h for h in heights)])
    p = np.linspace(330, 600, 5000)
    x, t = tomography._pieces(model, p, 0, TT.EARTH)
    x, t = (np.cumsum(q[:, ::-1], 1)[:, ::-1] for q in (x, t))
    top = int(np.argmin(np.abs(model.rb - (TT.EARTH - depth))))
    out = []
    for h in heights:
        k = int(np.argmin(np.abs(model.rb - TT.CORE - h)))
        ok = p < model.nb[k]
        out.append(np.interp(R.REFLECTION_GRID, 2 * x[ok, k] - x[ok, top], 2 * t[ok, k] - t[ok, top], right=np.nan))
    return out[0] - np.array(out[1:])


def readings(rows):
    """Amplitude of every seismogram (ScS = 1) at the time of a reflection from each height."""
    out = np.full((len(rows), len(KM)), np.nan)
    for i, r in enumerate(rows):
        t = P.DT * np.arange(len(r["trace"]))
        table = ahead_of_scs(round(r["depth"], 0))
        before = np.array([np.interp(r["distance"], R.REFLECTION_GRID, line) for line in table])
        scs = np.interp(np.arange(-1, 1.05, 0.1) + r["scs"], t, r["trace"]).max()
        x = np.interp(r["scs"] - before, t, r["trace"]) / scs
        out[i] = np.where(np.isfinite(before) & (r["scs"] - before > r["s"] + 2.0), x, np.nan)          # not closer than 2 s to the peak of S
    return out


def mixed_stacks(rows, random, draws=100):
    """Stacks in which every seismogram is read at the delays after S that belong to another seismogram of the same bin (see test_moveout.py).

    A reflection is lost in them. The tail of S stays, because it has the same delay after S in all seismograms. Readings within
    4 s of a seismogram's own ScS are left out.
    """
    t = P.DT * np.arange(len(rows[0]["trace"]))
    traces = np.array([r["trace"] / np.interp(np.arange(-1, 1.05, 0.1) + r["scs"], t, r["trace"]).max() for r in rows])
    s, scs = (np.array([r[k] for r in rows]) for k in ("s", "scs"))
    before = np.array([[np.interp(r["distance"], R.REFLECTION_GRID, line) for line in ahead_of_scs(round(r["depth"], 0))] for r in rows])
    delay = (scs - s)[:, None] - before
    out, row = [], np.arange(len(rows))[:, None]
    for _ in range(draws):
        when = s[:, None] + delay[random.permutation(len(rows))]
        ok = np.isfinite(when) & (when > s[:, None] + 2.0) & (np.abs(when - scs[:, None]) > 4.0) & (when < t[-1])
        out.append(stack(np.where(ok, traces[row, np.round(np.where(ok, when, 0) / P.DT).astype(int)], np.nan)))
    return np.array(out)


def reflection_keeps(rows, height=290):
    """Share of its amplitude that a true reflection from this height would keep with mixed times.

    Its pulse is taken to be like ScS. Seismogram i read at the delay of seismogram j misses the pulse by the difference of the two delays.
    Near 1: the stations of the bin have nearly the same distance, and the test cannot tell a reflection from the tail of S.
    """
    t, lag = P.DT * np.arange(len(rows[0]["trace"])), np.arange(-12, 12.05, 0.1)
    pulse = np.mean([np.interp(r["scs"] + lag, t, r["trace"]) for r in rows], 0)
    pulse /= pulse[np.abs(lag) < 1.5].max()
    delay = np.array([r["scs"] - r["s"] - np.interp(r["distance"], R.REFLECTION_GRID, ahead_of_scs(round(r["depth"], 0))[KM == height][0]) for r in rows])
    delay = delay[np.isfinite(delay)]
    miss = (delay[:, None] - delay[None, :])[~np.eye(len(delay), dtype=bool)]
    return float(np.mean(np.interp(miss, lag, pulse, 0, 0)))


def stack(v):
    n = np.isfinite(v).sum(0)
    return np.where(n >= 3, np.nansum(v, 0) / np.maximum(n, 1), np.nan)


def pairs():
    """Every seismogram of the list with its state and its reflection point."""
    lines = list(csv.DictReader(open(HERE / "data/traces_avants.csv")))
    ring = {(r["event"], f"{r['net']}.{r['sta']}"): int(r["ring"]) for r in csv.DictReader(open(HERE / "data/pairs_avants.csv"))}
    center = {(r["event"], f"{r['net']}.{r['sta']}"): r["center"] for r in csv.DictReader(open(HERE / "data/pairs_avants.csv"))}
    events = P.load_events()
    answered = {}
    out = []
    for r in lines:
        e, key = events[r["event"]], (r["event"], r["station"])
        if r["event"] not in answered:
            path = R.RAW.parent / "raw/waves" / r["event"] / "done.json"
            answered[r["event"]] = json.loads(path.read_text()) if path.is_file() else {}
        state = "used" if r["used"] == "1" else "missing" if r["reason"] == "no record" else "failed"
        if state == "missing" and center[key] == "NCEDC" and not any(k.startswith(r["station"]) for k in answered[r["event"]]):
            state = "waiting"
        lat, lon = F.bounce_points(e["lat"], e["lon"], e["depth"], np.array([float(r["lat"])]), np.array([float(r["lon"])]), np.array([float(r["distance"])]), R.share(e["depth"]))
        out.append(dict(event=r["event"], station=r["station"], state=state, reason=r["reason"], ring=ring.get(key, 0), lat=float(lat[0]), lon=float(lon[0]) % 360, depth=e["depth"], mag=e["mag"], time=e["time"]))
    return out


def in_bin(lat, lon, name):
    w, e, s, n = BINS[name]
    return (lon >= w) & (lon < e) & (lat >= s) & (lat < n)


def with_bounce(rows):
    for r in rows:
        a, b = F.bounce_points(r["elat"], r["elon"], r["depth"], np.array([r["lat"]]), np.array([r["lon"]]), np.array([r["distance"]]), R.share(r["depth"]))
        r["bounce"] = float(a[0]), float(b[0]) % 360
    return rows


def s_to_reading(rows):
    """Median time from S to the reading at each height (s)."""
    out = []
    for r in rows:
        table = ahead_of_scs(round(r["depth"], 0))
        out.append(r["scs"] - r["s"] - np.array([np.interp(r["distance"], R.REFLECTION_GRID, line) for line in table]))
    return np.nanmedian(np.array(out), 0)


def main():
    known, random = published(), np.random.default_rng(1)
    events = P.load_events()
    rows = with_bounce(M.load_traces("avants", events))
    newer = [r for r in X.data() if r["elat"] < 0 and 172 < r["elon"] % 360 < 190 and events[r["event"]]["time"] > "2002"]
    b, c = (np.array([(r["bounce"][0], r["bounce"][1] % 360) for r in q]) for q in (rows, newer))
    listed = pairs()
    states = Counter(q["state"] for q in listed)
    print(states)
    bin_of = lambda q: next((name for name in BINS if in_bin(q["lat"], q["lon"], name)), "")
    lost = [dict(date=q["time"][:10], station=q["station"], bin=bin_of(q), reason=q["reason"]) for q in sorted(listed, key=lambda q: q["time"]) if q["state"] != "used"]
    (HERE / "data/avants_missing.json").write_text(json.dumps(lost, indent=1))
    fig = plt.figure(figsize=(WIDTH, 8.9))
    # a: reflection points of the list, by state
    ax = fig.add_axes([0.075, 0.63, 0.41, 0.335])
    for state, label, color in STATES:
        k = [q for q in listed if q["state"] == state]
        look = dict(marker="X", ms=5.5, mew=0.5, mfc=color, mec="white", zorder=5) if state == "missing" else dict(marker="o", ms=2.8, mew=0.7, mfc=color if state == "used" else "none", mec=color)
        ax.plot([q["lon"] - 360 for q in k], [q["lat"] for q in k], ls="", **look)
    for name, (w, e, s, n) in BINS.items():
        ax.plot(np.array([w, e, e, w, w]) - 360, [s, s, n, n, s], color=INK, lw=0.7)
        ax.text(w - 360 + 0.08, n - 0.12, name, fontsize=8, fontweight="bold", va="top")
    ax.set_xlim(-157, -146.2)
    ax.set_ylim(5.2, 15)
    ax.set_aspect(1 / np.cos(np.radians(9.5)))
    ax.set_xticks(range(-156, -146, 2), [f"{-x}\u00b0W" for x in range(-156, -146, 2)])
    ax.set_yticks(range(6, 15, 2), [f"{x}\u00b0N" for x in range(6, 15, 2)])
    half = np.degrees(250 / 2 / TT.CORE) / np.cos(np.radians(14.2))
    ax.plot([-148.6 - half, -148.6 + half], [14.2, 14.2], color=INK, lw=1.6)
    ax.text(-148.6, 14.3, "250 km at the core", fontsize=6.5, ha="center", va="bottom")
    X.panel(ax, "a", f"ScS reflection points of {len(listed)} of their 442 seismograms")
    # b: what is here and what is missing, bin by bin
    ax = fig.add_axes([0.56, 0.63, 0.43, 0.335])
    where = np.array([(q["lat"], q["lon"]) for q in listed])
    out = {}
    for k, name in enumerate("ABCDEFGHI"):
        inside, x = in_bin(where[:, 0], where[:, 1], name), 0
        out[name] = dict(published=PUBLISHED_COUNT[name])
        for state, label, color in STATES:
            n = sum(q["state"] == state for q, i in zip(listed, inside) if i)
            out[name][state] = n
            if n:
                ax.barh(k, n, left=x, color=color, height=0.62, lw=0)
                ax.text(x + n / 2, k, str(n) if n >= 3 else "", fontsize=6, ha="center", va="center", color="white")
            x += n
        ax.plot([PUBLISHED_COUNT[name]] * 2, [k - 0.42, k + 0.42], color=INK, lw=1.8)
    ax.set_yticks(range(9), list("ABCDEFGHI"), fontweight="bold")
    ax.set_ylim(8.6, -0.6)
    ax.set_xlim(0, 130)
    ax.set_xlabel("Seismograms in the bin")
    marks = [ax.plot([], [], "s", ms=5, mew=0, color=color, label=f"{label} ({states[state]})")[0] for state, label, color in STATES if states[state]]
    marks.append(ax.plot([], [], "|", ms=8, mew=1.8, color=INK, label="number in their stack")[0])
    ax.legend(handles=marks, loc="lower right", fontsize=6.3, handletextpad=0.2, borderaxespad=0.2, labelspacing=0.35)
    X.panel(ax, "b", "What is here, and what is missing")
    # c-k: the nine stacks
    grid = fig.add_gridspec(3, 3, left=0.075, right=0.99, top=0.535, bottom=0.05, hspace=0.27, wspace=0.07)
    first = None
    for k, name in enumerate("ABCDEFGHI"):
        ax = fig.add_subplot(grid[k // 3, k % 3], sharex=first, sharey=first)
        first = first or ax
        mine, others = np.flatnonzero(in_bin(b[:, 0], b[:, 1], name)), np.flatnonzero(in_bin(c[:, 0], c[:, 1], name))
        theirs = np.array([np.nan if q is None else q for q in known[name]])
        v = readings([rows[i] for i in mine])
        early = s_to_reading([rows[i] for i in mine])
        close = KM[np.isfinite(early) & (early < X.CLEAR)]
        if len(close):
            ax.axvspan(close.min(), 400, color="#eeeeea", lw=0, zorder=0)
        some = np.array([stack(v[random.integers(0, len(v), len(v))]) for _ in range(RESAMPLES)])
        here = stack(v)
        ax.fill_between(KM, *np.nanpercentile(some, [2.5, 97.5], 0), color="#c9d9ee", lw=0, alpha=0.8)
        lines = [ax.plot(known["height_km"], theirs, color="#222222", lw=1.3, ls=(0, (4, 1.5)))[0], ax.plot(KM, here, color="#1f6fd0", lw=1.4)[0]]
        w = readings([newer[i] for i in others])
        again = np.array([stack(w[random.integers(0, len(w), len(w))]) for _ in range(100)])
        now = stack(w)
        ax.fill_between(KM, *np.nanpercentile(again, [2.5, 97.5], 0), color="#eab3aa", lw=0, alpha=0.7)
        lines.append(ax.plot(KM, now, color="#c22f1f", lw=1.0)[0])
        ok = np.isfinite(theirs) & np.isfinite(here) & (KM >= 60)
        top = lambda c: float(KM[np.nanargmax(np.where((KM >= 120) & (KM <= 350), c, np.nan))])          # height of the highest amplitude
        low, high = np.nanpercentile(some, [2.5, 97.5], 0)
        out[name].update(published_peak_km=top(theirs), same_data_peak_km=top(here), published_minus_same_60_400_km=round(float((theirs - here)[ok].mean()), 2), earthquakes=len({rows[i]["event"] for i in mine}), correlation_60_400_km=round(float(np.corrcoef(theirs[ok], here[ok])[0, 1]), 2),
                         published_inside_range=round(float(((theirs >= low) & (theirs <= high))[ok].mean()), 2), newer=len(others), newer_earthquakes=len({newer[i]["event"] for i in others}),
                         less_than_6_s_after_S_above_km=float(close.min()) if len(close) else None,
                         published_at_290_km=round(float(theirs[KM == 290][0]), 2), same_data_at_290_km=round(float(here[KM == 290][0]), 2), newer_at_290_km=round(float(now[KM == 290][0]), 2),
                         newer_range_at_290_km=[round(float(q), 2) for q in np.nanpercentile(again[:, KM == 290], [2.5, 97.5])])
        for key, part in (("same_data", [rows[i] for i in mine]), ("newer", [newer[i] for i in others])):
            at = mixed_stacks(part, random)[:, KM == 290]
            out[name][f"{key}_reflection_would_keep"] = round(reflection_keeps(part), 2)
            out[name][f"{key}_mixed_at_290_km"] = [round(float(q), 2) for q in (np.nanmean(at), *np.nanpercentile(at, [2.5, 97.5]))]
        ax.axhline(0, color=INK, lw=0.5)
        ax.set_xlim(-150, 400)
        ax.set_ylim(-0.5, 1.05)
        ax.grid(axis="y")
        ax.set_axisbelow(True)
        X.panel(ax, "cdefghijk"[k], f"Bin {name}: {len(mine)} of {PUBLISHED_COUNT[name]}; newer {len(others):,}")
        if k % 3:
            ax.tick_params(labelleft=False)
        else:
            ax.set_ylabel("Amplitude (ScS = 1)")
        if k < 6:
            ax.tick_params(labelbottom=False)
        else:
            ax.set_xlabel("Height above the core (km)")
    fig.legend(lines, ["published, 1990\u20132001", "the same data processed here, with 95% range", "newer earthquakes, 2002\u20132026, with 95% range"], loc="upper center",
               bbox_to_anchor=(0.53, 0.583), ncol=3, fontsize=6.8, handlelength=2.2)
    (HERE / "data/avants_bins.json").write_text(json.dumps(out, indent=1))
    for name, r in out.items():
        print("  ", name, r)
    X.save(fig, "expanded/avants")


if __name__ == "__main__":
    main()
