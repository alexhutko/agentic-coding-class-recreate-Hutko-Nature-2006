"""The sharp red patch of section P2-P2' in the central Pacific: a reflector, or something else?

  python3 programs/figures_edge.py              all tests, figures/expanded/edge.png and data/edge.json
  python3 programs/figures_edge.py crossing     the same place seen from Vanuatu, with the earthquakes 100-218 km deep:
                                                figures/expanded/edge_crossing.png and data/edge_crossing.json

Answer: the signal is real but it is not a reflector. S waves from Tonga-Fiji to the coast of British Columbia and southeast Alaska are
broadened: the seismogram stays high all the way from S to ScS. Zhao, Garnero, McNamara, Schmerr & Carlson (2015, Earth Planet. Sci. Lett.
426, 143-153, doi:10.1016/j.epsl.2015.06.012) measured the same broadening on the same paths and explain it with waves that travel both
inside and outside the edge of the large low-velocity province. The imaging draws this tail of S as if it were reflected.
"""
import json
import sys

import numpy as np

import figures_compare as F
import figures_expanded as X
import figures_region as R
import migrate as M
import process as P
import tomography
import travel_times as TT
from style import HERE, INK, SOFT, STACK_COLORS, STACK_NORM, WIDTH, ccrs, distance_scale, map_axes, plt

GAP = (9, 20)                    # s: seismograms with ScS this long after S are compared
COAST = (22, 34)                 # degrees: azimuths from Tonga-Fiji of the coast of British Columbia and southeast Alaska
DRAWS = 300
T = np.arange(-15, 30, 0.1)      # s after S
RED, BLUE = "#c22f1f", "#1f6fd0"
SOURCES = {"Tonga\u2013Fiji": (172, 190, -90, 0), "Solomon\u2013Vanuatu": (140, 172, -90, 0), "Mariana\u2013Philippines": (110, 150, 0, 25),
           "Japan\u2013Kuril": (125, 160, 25, 60), "South America": (270, 320, -60, 15)}         # longitudes and latitudes of the earthquakes


def scs_times(rows, random):
    """ScS-S minus PREM (s) of the Tonga-Fiji earthquakes against azimuth: medians and 95% ranges, in steps of 4 degrees."""
    west, east, south, north = SOURCES["Tonga\u2013Fiji"]
    rows = [r for r in rows if west <= r["elon"] % 360 < east and south <= r["elat"] < north]
    shells, late = {}, []
    for r in rows:
        z = round(r["depth"], 1)
        if z not in shells:
            grid, shell = np.arange(64, 86.1, 0.5), TT.Shells(*TT.read_model(), extra=[z])
            shells[z] = grid, TT.scs_time(shell, z, grid) - TT.s_time(shell, z, grid)
        late.append(r["scs"] - r["s"] - np.interp(r["distance"], *shells[z]))
    late, event = np.array(late), np.array([r["event"] for r in rows])
    azimuth = np.array([R.distance_azimuth(r["elat"], r["elon"], r["lat"], r["lon"])[1] for r in rows]) % 360
    out = []
    for a in np.arange(4, 60, 4):
        k = (azimuth >= a) & (azimuth < a + 4)
        if k.sum() >= 20:
            m, p, q = median_range(late[k], event[k], random)
            out.append(dict(azimuth=int(a) + 2, median=round(m, 2), low=round(p, 2), high=round(q, 2), seismograms=int(k.sum())))
    return out


def on_s_clock(r):
    """Seismogram with S at time zero."""
    return np.interp(T + r["s"], P.DT * np.arange(len(r["trace"])), r["trace"])


def median_range(values, events, random):
    """Median and its 95% range when the earthquakes are drawn again."""
    names = np.unique(events)
    parts = [values[events == n] for n in names]
    some = [np.median(np.concatenate([parts[k] for k in random.integers(0, len(names), len(names))])) for _ in range(DRAWS)]
    return float(np.median(values)), *(float(q) for q in np.percentile(some, [2.5, 97.5]))


def main():
    rows, random = X.data(), np.random.default_rng(1)
    times = scs_times(rows, random)
    gap = np.array([r["scs"] - r["s"] for r in rows])
    rows = [r for r, g in zip(rows, gap) if GAP[0] <= g < GAP[1]]
    gap = np.array([r["scs"] - r["s"] for r in rows])
    trace = np.array([on_s_clock(r) for r in rows])
    level = np.array([x[(T > 3) & (T < g - 3)].mean() for x, g in zip(trace, gap)])        # mean amplitude between S and ScS, S = 1
    event, b = np.array([r["event"] for r in rows]), np.array([r["bounce"] for r in rows])
    la, lo = np.array([r["lat"] for r in rows]), np.array([r["lon"] % 360 for r in rows])
    ela, elo = np.array([r["elat"] for r in rows]), np.array([r["elon"] % 360 for r in rows])
    azimuth = np.array([R.distance_azimuth(r["elat"], r["elon"], r["lat"], r["lon"])[1] for r in rows]) % 360
    source = {n: (elo >= w) & (elo < e) & (ela >= s) & (ela < u) for n, (w, e, s, u) in SOURCES.items()}
    tonga = source["Tonga\u2013Fiji"]
    coast = np.isin([r["station"] for r in rows], sorted({r["station"] for r, k in zip(rows, tonga & (azimuth >= COAST[0]) & (azimuth < COAST[1])) if k}))
    ends = X.REGIONS["Central Pacific"][1]["P2"]
    lat, lon, d = M.great_circle(*ends[0], *ends[1])
    km = d * M.KM_PER_DEGREE
    out = dict(gap_s=GAP, coast_azimuth=COAST, times=times)
    # For province.py: the level at the coast and in the interior of Alaska, and their mean seismograms with ScS 13-17 s after S
    out["parts_level"], out["mean_trace"] = {}, dict(t=[round(float(x), 1) for x in T])
    for name, k in (("coast", tonga & (azimuth >= 24) & (azimuth < 32)), ("interior", tonga & (azimuth >= 4) & (azimuth < 16))):
        m, p, q = median_range(level[k], event[k], random)
        out["parts_level"][name] = dict(median=round(m, 3), low=round(p, 3), high=round(q, 3), seismograms=int(k.sum()))
        out["mean_trace"][name] = [round(float(x), 3) for x in trace[k & (gap >= 13) & (gap < 17)].mean(0)]

    fig = plt.figure(figsize=(WIDTH, 7.6))
    # a: map of the level, averaged in cells of one degree
    ax = fig.add_axes([0.065, 0.655, 0.44, 0.315])
    y, x = np.meshgrid(np.arange(-8, 38.1, 1.0), np.arange(180, 236.1, 1.0), indexing="ij")
    v = np.array([100 * tomography._value(tomography.load("UT"), p, q, 2850.0) for p, q in zip(y.ravel(), x.ravel())]).reshape(y.shape)
    ax.contourf(x - 360, y, v, levels=[-9, -0.5], colors=["#efe6d8"], zorder=0)
    ax.contour(x - 360, y, v, levels=[-0.5], colors=["#8a6d3b"], linewidths=0.9, linestyles="-", zorder=1)
    ax.text(-161.6, 3.0, "low-velocity province\n(slower than \u22120.5%)", color="#6b5227", fontsize=6.5, ha="center", va="center")
    cells = {}
    for k in np.flatnonzero(tonga):
        cells.setdefault((int(np.floor(b[k, 0])), int(np.floor(b[k, 1] % 360))), []).append(level[k])
    spot = np.array([(q[1] + 0.5 - 360, q[0] + 0.5, np.median(v)) for q, v in cells.items() if len(v) >= 5])
    im = ax.scatter(spot[:, 0], spot[:, 1], c=100 * spot[:, 2], s=17, marker="s", cmap="RdBu_r", vmin=-25, vmax=25, lw=0, zorder=2)
    line = np.degrees(np.unwrap(np.radians(lon)))
    line = np.where(line > 0, line - 360, line)
    ax.plot(line, lat, color=INK, lw=1.0, zorder=3)
    for mark in (0, 500, 1000, 1500, 2000):
        j = int(np.argmin(np.abs(km - mark)))
        ax.plot(line[j], lat[j], "o", ms=3, color=INK, zorder=4)
        ax.text(line[j] + 0.9, lat[j] + 0.8, f"{mark:,} km" if mark else "P2", fontsize=6.5, fontweight="normal" if mark else "bold",
                bbox=dict(boxstyle="square,pad=0.12", fc="white", ec="none", alpha=0.75), zorder=5)
    ax.set_xlim(-176, -130)
    ax.set_ylim(-3, 30)
    ax.set_aspect(1 / np.cos(np.radians(13)))
    ax.set_xticks([-170, -160, -150, -140], ["170\u00b0W", "160\u00b0W", "150\u00b0W", "140\u00b0W"])
    ax.set_yticks([0, 10, 20, 30], ["0\u00b0", "10\u00b0N", "20\u00b0N", "30\u00b0N"])
    ax.plot([-174.5, -174.5 + 1000 / (M.KM_PER_DEGREE)], [-1.2, -1.2], color=INK, lw=1.6)
    ax.text(-174.5 + 500 / M.KM_PER_DEGREE, -0.7, "1,000 km", fontsize=6.5, ha="center", va="bottom")
    X.panel(ax, "a", "Level between S and ScS, at the reflection points")
    bar = fig.colorbar(im, cax=fig.add_axes([0.515, 0.70, 0.011, 0.21]), extend="both")
    bar.set_label("Median level (% of S)", fontsize=6.5)
    bar.ax.tick_params(labelsize=6.5)
    # b: level against azimuth
    ax = fig.add_axes([0.655, 0.70, 0.335, 0.27])
    ax.axvspan(*COAST, color="#f6e3df", lw=0)
    out["azimuth"] = []
    for a in np.arange(4, 60, 4):
        k = tonga & (azimuth >= a) & (azimuth < a + 4)
        if k.sum() >= 20:
            m, p, q = median_range(level[k], event[k], random)
            out["azimuth"].append(dict(azimuth=int(a) + 2, median=round(m, 3), low=round(p, 3), high=round(q, 3), seismograms=int(k.sum()), earthquakes=len(set(event[k]))))
            ax.plot([a + 2] * 2, [100 * p, 100 * q], color=BLUE, lw=1.4)
            ax.plot(a + 2, 100 * m, "o", color=BLUE, ms=3.6)
    ax.axhline(0, color=INK, lw=0.5)
    ax.text(np.mean(COAST), 35.3, "coast of British\nColumbia and\nSE Alaska", fontsize=6.5, ha="center", va="top", color="#8c2f22")
    ax.set_xlim(2, 60)
    ax.set_ylim(-4, 36.5)
    ax.set_xlabel("Azimuth from the earthquake (degrees)")
    ax.set_ylabel("Level (% of S)")
    X.panel(ax, "b", "Tonga\u2013Fiji earthquakes")
    # c: the same coastal stations, earthquakes elsewhere
    ax = fig.add_axes([0.655, 0.475, 0.335, 0.125])
    out["coast"] = {}
    shown = {name: k & coast for name, k in source.items() if (k & coast).sum() >= 15}
    for n, (name, k) in enumerate(shown.items()):
        m, p, q = median_range(level[k], event[k], random)
        out["coast"][name] = dict(median=round(m, 3), low=round(p, 3), high=round(q, 3), seismograms=int(k.sum()), earthquakes=len(set(event[k])))
        ax.plot([100 * p, 100 * q], [n, n], color=BLUE if n == 0 else SOFT, lw=1.4)
        ax.plot(100 * m, n, "o", color=BLUE if n == 0 else SOFT, ms=3.6)
        ax.text(29, n, f"{k.sum()}", fontsize=6.5, ha="right", va="center")
    ax.set_yticks(range(len(shown)), list(shown), fontsize=6.5)
    ax.set_ylim(len(shown) - 0.4, -0.6)
    ax.axvline(0, color=INK, lw=0.5)
    ax.set_xlim(-10, 30)
    ax.set_xlabel("Level at the coastal stations (% of S)")
    X.panel(ax, "c", "Coastal stations, other earthquakes")
    # d: mean seismograms of three parts of the section
    ax = fig.add_axes([0.065, 0.365, 0.44, 0.235])
    far = np.array([R.distance_azimuth(p, q, b[:, 0], b[:, 1])[0] for p, q in zip(lat[::4], lon[::4])])
    along, off = km[::4][far.argmin(0)], far.min(0)
    parts = (("0\u2013380 km: interior of Alaska", 0, 380), ("400\u2013800 km: mostly the coast", 400, 800), ("1,000\u20131,500 km: contiguous U.S.", 1000, 1500))
    out["parts"] = {}
    for n, (name, p, q) in enumerate(parts):
        k = tonga & (off < 2.5) & (along >= p) & (along < q) & (gap >= 13) & (gap < 17)
        m = trace[k].mean(0)
        base = -1.15 * n
        ax.plot(T, base + m, color=INK, lw=0.9)
        ax.fill_between(T, base, base + np.where((T > 2.2) & (T < 12.5), np.maximum(m, 0), 0), color=RED, lw=0, alpha=0.75)
        ax.plot([-9, 25], [base, base], color=SOFT, lw=0.4)
        ax.text(24.6, base + 0.72, f"{name}, {k.sum()} seismograms", fontsize=6.5, ha="right", va="center")
        out["parts"][name] = dict(seismograms=int(k.sum()), earthquakes=len(set(event[k])), level=round(float(np.median(level[k])), 3))
    ax.text(0, 1.06, "S", ha="center", va="bottom", fontsize=7)
    ax.text(15, 0.22, "ScS", ha="center", va="bottom", fontsize=7)
    ax.set_xlim(-9, 25)
    ax.set_ylim(-2.75, 1.62)
    ax.set_yticks([])
    ax.set_xlabel("Time after S (s)")
    X.panel(ax, "d", "Mean seismograms, ScS 13\u201317 s after S")
    # e: the section; f: its mean amplitude with the range; g: number of seismograms and velocity
    norm = X.section_norm()
    total, count = M.stack(X.ready(), lat, lon)
    mean = 100 * M.mean_amplitude(total, count, X.LEAST)
    ax = fig.add_axes([0.065, 0.205, 0.44, 0.10])
    im = ax.pcolormesh(km, R.HEIGHTS, mean.T, cmap=STACK_COLORS, norm=norm, shading="nearest", rasterized=True)
    ax.set_facecolor("#e4e4e1")
    X.strip(ax, "P2", lat, lon, km[-1])                    # purple: this part follows S at a fixed delay (test_moveout.py)
    ax.set_ylim(0, 579)
    ax.set_yticks([0, 200, 400])
    ax.set_xlim(0, 2450)
    ax.set_xticklabels([])
    ax.set_ylabel("Height (km)")
    X.panel(ax, "e", "Section P2\u2013P2\u2032")
    tr = [r for r, k in zip(X.data(), [172 <= q["elon"] % 360 < 190 and q["elat"] < 0 for q in X.data()]) if k]
    mid, low, high, number = along_line(tr, lat[::4], lon[::4])
    ax = fig.add_axes([0.065, 0.05, 0.44, 0.115])
    ok = number >= X.LEAST
    ax.fill_between(km[::4], np.where(ok, 100 * low, np.nan), np.where(ok, 100 * high, np.nan), color="#c9d9ee", lw=0)
    ax.plot(km[::4], np.where(ok, 100 * mid, np.nan), color=BLUE, lw=1.3)
    ax.axhline(0, color=INK, lw=0.5)
    ax.set_xlim(0, 2450)
    ax.set_ylim(-16, 29)
    ax.set_xlabel("Distance along the section (km)")
    ax.set_ylabel("% of S")
    X.panel(ax, "f", "Mean at 200\u2013350 km height, 95% range")
    ax = fig.add_axes([0.655, 0.245, 0.335, 0.145])
    ax.semilogy(km[::4], np.maximum(number, 0.5), color=INK, lw=1.2)
    ax.axhline(X.LEAST, color=RED, lw=0.7, ls=(0, (3, 2)))
    ax.text(30, X.LEAST * 1.1, "least number drawn", fontsize=6.5, color=RED, ha="left", va="bottom")
    ax.set_xlim(0, 2450)
    ax.set_ylim(5, 9000)
    ax.set_xticklabels([])
    ax.set_ylabel("Number")
    X.panel(ax, "g", "Seismograms at 250 km height")
    ax = fig.add_axes([0.655, 0.05, 0.335, 0.145])
    for (code, name), color in zip((("UT", "Grand"), ("UCB", "M\u00e9gnin & Romanowicz"), ("CIT", "Ritsema et al.")), (INK, "#2a7f62", "#b0762b")):
        dv = np.array([100 * tomography._value(tomography.load(code), p, q % 360, 2850.0) for p, q in zip(lat, lon)])
        ax.plot(km, dv, color=color, lw=1.1, label=name)
        out[f"velocity_{code}"] = {str(m): round(float(np.interp(m, km, dv)), 2) for m in (0, 200, 400, 600, 800)}
    ax.axhline(0, color=INK, lw=0.5)
    ax.legend(frameon=False, fontsize=6.2, loc="lower left", handlelength=1.4, borderaxespad=0.1)
    ax.set_xlim(0, 2450)
    ax.set_xlabel("Distance along the section (km)")
    ax.set_ylabel("Shear velocity (%)")
    X.panel(ax, "h", "Velocity models, 40 km above the core")
    # Which seismograms reflect near each part of the line: their number, their distances, and the size of ScS
    out["sampling"], b = [], np.array([r["bounce"] for r in tr])
    for x in np.arange(0, 2401, 150):
        j = int(np.argmin(np.abs(km - x)))
        part = [tr[i] for i in np.flatnonzero(R.distance_azimuth(lat[j], lon[j], b[:, 0], b[:, 1])[0] <= X.RADIUS)]
        if part:
            far = np.percentile([r["distance"] for r in part], [10, 90])
            size = np.median([np.interp(r["scs"], P.DT * np.arange(len(r["trace"])), r["trace"]) for r in part])
            out["sampling"].append(dict(km=int(x), seismograms=len(part), earthquakes=len({r["event"] for r in part}), distance=[round(float(v), 1) for v in far], scs=round(float(size), 2)))
    out["line"] = [dict(km=round(float(k)), percent=round(100 * float(m), 1), low=round(100 * float(p), 1), high=round(100 * float(q), 1), seismograms=int(n))
                   for k, m, p, q, n in zip(km[::4][::5], mid[::5], low[::5], high[::5], number[::5])]
    (HERE / "data/edge.json").write_text(json.dumps(out, indent=1))
    X.save(fig, "expanded/edge")


CROSS = 18.0, -160.5, 5.0        # latitude and longitude of the middle of the red band, and the radius around it (degrees)
ENOUGH = 20, 3                   # seismograms and earthquakes that the other direction needs before the test counts
VANUATU = 160, 172, -25, -8      # longitudes and latitudes


def crossing():
    """Does the effect belong to the place or to the path? Seismograms from Tonga-Fiji and from Vanuatu that reflect at the same place."""
    X.SETS[:] = ["expanded", "middle"]
    rows, random = X.data(), np.random.default_rng(1)
    gap = np.array([r["scs"] - r["s"] for r in rows])
    b = np.array([r["bounce"] for r in rows])
    near = R.distance_azimuth(CROSS[0], CROSS[1], b[:, 0], b[:, 1])[0] < CROSS[2]
    rows = [r for r, k in zip(rows, near & (gap >= GAP[0]) & (gap < GAP[1])) if k]
    gap = np.array([r["scs"] - r["s"] for r in rows])
    trace = np.array([on_s_clock(r) for r in rows])
    level = np.array([x[(T > 3) & (T < g - 3)].mean() for x, g in zip(trace, gap)])
    event = np.array([r["event"] for r in rows])
    elo, ela = np.array([r["elon"] % 360 for r in rows]), np.array([r["elat"] for r in rows])
    west, east, south, north = SOURCES["Tonga\u2013Fiji"]
    parts = {"Tonga": (elo >= west) & (elo < east) & (ela >= south) & (ela < north),
             "Vanuatu": (elo >= VANUATU[0]) & (elo < VANUATU[1]) & (ela >= VANUATU[2]) & (ela < VANUATU[3])}
    out = dict(within_degrees=CROSS[2], stations_in="the western United States")
    fig = plt.figure(figsize=(WIDTH, 3.0))
    flat = ccrs.PlateCarree()
    ax = map_axes(fig, [0.05, 0.1, 0.4, 0.8], ccrs.LambertAzimuthalEqualArea(-152, 18), (-197, -118, -25, 60), 20)
    for (name, k), color in zip(parts.items(), (RED, BLUE)):
        m, p, q = median_range(level[k], event[k], random)
        azimuth = np.array([R.distance_azimuth(r["elat"], r["elon"], r["lat"], r["lon"])[1] for r, use in zip(rows, k) if use]) % 360
        out[name] = dict(median=round(m, 3), low=round(p, 3), high=round(q, 3), seismograms=int(k.sum()), earthquakes=len(set(event[k])),
                         azimuth=[round(float(a)) for a in np.percentile(azimuth, [10, 90])], stations=len({r["station"] for r, use in zip(rows, k) if use}))
        for r, use in zip(rows, k):
            if use:
                a = np.array([M.great_circle(r["elat"], r["elon"], r["lat"], r["lon"])[j] for j in (0, 1)])
                ax.plot(a[1], a[0], color=color, lw=0.25, alpha=0.35, zorder=3, transform=ccrs.Geodetic())
    turn = np.radians(np.arange(0, 361, 5))
    ax.plot(CROSS[1] + CROSS[2] * np.sin(turn) / np.cos(np.radians(CROSS[0])), CROSS[0] + CROSS[2] * np.cos(turn), color=INK, lw=1.1, zorder=5, transform=flat)
    distance_scale(ax, -140, -18, 2000)
    X.panel(ax, "a", "Paths that reflect at the red band")
    ax = fig.add_axes([0.52, 0.15, 0.47, 0.73])
    for n, ((name, k), color) in enumerate(zip(parts.items(), (RED, BLUE))):
        use = k & (gap >= 12) & (gap < 18)
        if not use.any():
            continue
        m = trace[use].mean(0)
        ax.fill_between(T, -1.3 * n, -1.3 * n + np.where((T > 2.2) & (T < 11), np.maximum(m, 0), 0), color=color, lw=0, alpha=0.45)
        ax.plot(T, -1.3 * n + m, color=INK, lw=1.0)
        ax.plot([-9, 25], [-1.3 * n] * 2, color=SOFT, lw=0.4)
        q, label = out[name], "Tonga\u2013Fiji" if n == 0 else name
        ax.text(24.6, -1.3 * n + 0.98, f"{label}, {use.sum()} seismograms\nlevel {round(100 * q['median'])}% (95%: {round(100 * q['low'])} to {round(100 * q['high'])})".replace("-", "\u2212"),
                fontsize=6.8, ha="right", va="top", color=color)
    ax.text(0, 1.05, "S", ha="center", va="bottom", fontsize=7)
    ax.set_xlim(-9, 25)
    ax.set_ylim(-1.75, 1.3)
    ax.set_yticks([])
    ax.set_xlabel("Time after S (s)")
    X.panel(ax, "b", "Mean seismograms, ScS 12\u201318 s after S")
    v, o = out["Vanuatu"], out["Tonga"]
    few = v["seismograms"] < ENOUGH[0] or v["earthquakes"] < ENOUGH[1]
    out["meaning"] = ("These are too few to decide." if few else "The effect belongs to the path along the margin of the province, not to the place. This also rules out a reflector." if v["high"] < o["low"]
                      else "Both directions show it, so it belongs to the place." if v["low"] > 0.5 * o["median"] else "The ranges overlap, so this test does not decide.")
    (HERE / "data/edge_crossing.json").write_text(json.dumps(out, indent=1))
    print({k: v for k, v in out.items()})
    X.save(fig, "expanded/edge_crossing")


ARCTIC = (69.0, -172.0), (66.0, -120.0)     # ends of a line along the Arctic coast of Alaska and Canada


def limits():
    """The same seismograms with hard limits of the image, as in the first version of the sections, and with the soft ones of migrate.py."""
    lines = (("P2", "P2\u2013P2\u2032", ["expanded"], X.REGIONS["Central Pacific"][1]["P2"]), ("Arctic", "Arctic coast", ["expanded", "world", "middle"], ARCTIC))
    fig, norm, out = plt.figure(figsize=(WIDTH, 2.5)), X.section_norm(), {}
    letter, inch = iter("abcd"), 2.95 / 2450
    for row, (name, title, sets, ends) in enumerate(lines):
        X.SETS[:] = sets
        X.data.cache_clear(), X.ready.cache_clear()
        soft = X.ready()
        hard = dict(soft, late=1e-9, last=[x + 1e9 for x in soft["last"]])          # every seismogram counts fully up to the limit, and stops there
        lat, lon, d = M.great_circle(*ends[0], *ends[1])
        km, level = d * M.KM_PER_DEGREE, np.argmin(np.abs(R.HEIGHTS - 260))
        for column, (kind, ready) in enumerate((("hard limits", hard), ("soft limits", soft))):
            total, count = M.stack(ready, lat, lon)
            mean = 100 * M.mean_amplitude(total, count, X.LEAST)
            ax = fig.add_axes([(0.5 + 3.13 * column) / WIDTH, (1.52 - 1.13 * row) / 2.5, km[-1] * inch / WIDTH, 579 * inch / 2.5])
            im = ax.pcolormesh(km, R.HEIGHTS, mean.T, cmap=STACK_COLORS, norm=norm, shading="nearest", rasterized=True)
            ax.set_facecolor("#e4e4e1")
            ax.set_xlim(0, km[-1])
            ax.set_ylim(0, 579)
            ax.set_yticks([0, 200, 400])
            ax.set_xticks(np.arange(0, km[-1], 400))
            ax.tick_params(labelleft=column == 0)
            if column == 0:
                ax.set_ylabel("Height (km)")
            if row == 1:
                ax.set_xlabel("Distance (km)")
            X.panel(ax, next(letter), f"{title}, {kind}")
            # The sharpest vertical edge: the largest change between two neighboring points, averaged 110 to 450 km above the core, and the seismograms on both sides
            band = mean[:, (R.HEIGHTS >= 110) & (R.HEIGHTS <= 450)]
            full = np.isfinite(band).all(1)
            jump = np.where(full[1:] & full[:-1], np.abs(np.diff(band, axis=0)).mean(1), 0)
            k = int(np.argmax(jump))
            out[f"{name} {kind.split()[0]}"] = dict(km=round(float(km[k])), before=round(float(count[k, level])), after=round(float(count[k + 1, level])), jump=round(float(jump[k]), 1), spacing_km=round(float(np.diff(km).mean())))
    R.bars(fig, im, [0.945, 0.17, 0.012, 0.72], "Mean amplitude (% of S)", X.MEAN_TICKS)
    (HERE / "data/edge_limits.json").write_text(json.dumps(out, indent=1))
    print(out)
    X.save(fig, "expanded/edge_limits")


def along_line(rows, lat, lon, heights=(200, 350)):
    """Mean amplitude (S = 1) between two heights along a line, its 95% range when the earthquakes are drawn again, and the number of seismograms."""
    names, group = np.unique([r["event"] for r in rows], return_inverse=True)
    ready, random = M.prepare(rows, "ScS", aperture=X.APERTURE), np.random.default_rng(1)
    inside = (R.HEIGHTS >= heights[0]) & (R.HEIGHTS <= heights[1])
    total, count = [], []
    for n in range(len(names)):
        a, c = M.stack(ready, lat, lon, (group == n).astype(float))
        total.append(a[:, inside].sum(1)), count.append(c[:, inside].sum(1))
    total, count = np.array(total), np.array(count)
    draw = np.array([np.bincount(random.integers(0, len(names), len(names)), minlength=len(names)) for _ in range(DRAWS)], float)
    some = draw @ total / np.maximum(draw @ count, 1)
    return total.sum(0) / np.maximum(count.sum(0), 1), *np.percentile(some, [2.5, 97.5], 0), count.sum(0) / inside.sum()


if __name__ == "__main__":
    crossing() if sys.argv[1:] == ["crossing"] else limits() if sys.argv[1:] == ["limits"] else main()
