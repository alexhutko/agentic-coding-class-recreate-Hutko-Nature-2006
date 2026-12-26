"""Reflectors above the core for the whole globe: the stations of North America and of all other continents together.

  python3 programs/figures_world.py                 all of them
  python3 programs/figures_world.py map heights     one of: map coverage heights records speed stacks sections corrected

The method is that of figures_expanded.py: seismograms whose ScS reflection point lies within 2.5 degrees of a place are
stacked along the times of flat reflectors at all heights, with ScS and with S as reference. A place needs 30
seismograms from 3 earthquakes with at least 5 each, and a reflector must pass the same checks (see there).

Stacks and sections show the new regions only: connected groups of at least 15 covered places outside the three regions of
figures_expanded.py. The largest group has two crossing sections, every other group one. A section is the great circle
with the longest stretch over covered places, at most 2,400 km long.
"""
from collections import Counter, defaultdict
import csv
import json
import sys

import numpy as np

from style import HERE, INK, NEW, SOFT, STACK_COLORS, WIDTH, ccrs, cfeature, distance_scale, map_axes, panel, plt, save
import figures_compare as F
import figures_expanded as X
import figures_region as R
import migrate as M
from matplotlib.colors import LinearSegmentedColormap

# Blue: ScS early, fast. Red: ScS late, slow. The middle is gray, not white, so that it can be seen on a white map
SPEED = LinearSegmentedColormap.from_list("speed", ["#173f8a", "#5b93d6", "#c4c4c0", "#e2855f", "#9e1f14"])
SPEED_BINS = np.arange(-4.5, 5.6, 1.0)             # s: classes of the ScS-S time against PREM

FLAT = ccrs.PlateCarree()
GLOBE = ccrs.Robinson(central_longitude=-160)
AMERICA, OTHERS = "#7f8a94", NEW

# Parts of the core-mantle boundary outside the boxes of figures_expanded.py: a place takes the name of the nearest point
CENTERS = {
    "Siberia": [(65, 95), (58, 115), (57, 75), (68, 130)], "Arctic Ocean": [(80, 50), (85, -150), (78, 170), (84, 100)], "Central Asia": [(42, 70), (45, 88)],
    "South Asia": [(24, 80), (28, 95)], "East China": [(33, 112), (43, 122)], "Southeast Asia": [(12, 105), (0, 112)], "Philippine Sea": [(16, 130), (25, 138)],
    "New Guinea": [(-3, 143), (0, 153)], "Western Pacific": [(14, 156), (10, 172)], "Northwest Pacific": [(32, 168), (38, 160)], "Australia": [(-25, 133)],
    "Tasman Sea\u2013New Zealand": [(-42, 163), (-53, 174)], "Southwest Pacific": [(-15, 175), (-25, 175)], "South Pacific": [(-40, -150), (-20, -140), (-60, -150), (-54, -168)],
    "Southeast Pacific": [(-35, -100), (-15, -100)], "Eastern Pacific": [(5, -118), (18, -122)], "Northeast Pacific": [(30, -138)],
    "United States": [(40, -112), (40, -90), (42, -75)], "Canada": [(58, -105), (55, -75)], "Greenland\u2013Iceland": [(72, -40), (66, -15)],
    "North Atlantic": [(48, -35), (33, -50)], "Central Atlantic": [(12, -40), (22, -45)], "South Atlantic": [(-25, -15), (-45, -25)], "South America": [(-20, -58), (-5, -58)],
    "Europe": [(50, 12), (57, 35)], "Mediterranean\u2013North Africa": [(33, 15), (25, 0)], "Middle East": [(32, 48)], "Africa": [(5, 20), (-22, 25)],
    "Indian Ocean": [(-5, 75), (-30, 80), (-30, 100)], "Southern Ocean": [(-55, 60), (-60, 130), (-60, 0)], "Antarctica": [(-80, 0), (-78, 160), (-75, -90)],
}
SOURCES = {
    "South America": [(-20, -66), (-7, -74), (-28, -63), (5, -75)], "Central America\u2013Caribbean": [(15, -92), (13, -87), (18, -66)], "South Sandwich Islands": [(-57, -27)],
    "Tonga\u2013Fiji\u2013Kermadec": [(-20, -179), (-30, -179), (-15, -175), (-36, 179)], "Vanuatu\u2013Solomon Islands": [(-14, 167), (-20, 169), (-9, 160)],
    "New Guinea": [(-5, 151), (-5, 144), (-3, 138)], "Indonesia": [(-7, 125), (-7, 113), (-1, 100), (-7, 105)], "Philippines\u2013Celebes": [(5, 124), (0, 123), (13, 121)],
    "Taiwan\u2013Ryukyu": [(25, 123), (28, 128)], "Mariana\u2013Izu\u2013Bonin": [(18, 146), (28, 140), (13, 144)], "Japan\u2013Kuril\u2013Okhotsk": [(42, 133), (36, 137), (46, 148), (53, 153)],
    "Aleutians\u2013Alaska": [(53, -170), (60, -152)], "Myanmar\u2013Tibet": [(23, 94), (30, 95)], "Hindu Kush\u2013Pamir": [(36.5, 70.5)], "Mediterranean": [(37, 25), (39, 15), (38, 35)],
}
DASH = "\u2013"
STATIONS = ["Contiguous US and neighbors", "Alaska and northwestern Canada", "Europe", "East Asia", "West Asia", "Middle East", "Australia", "Africa", "Antarctica", "South America", "Arctic"]


def globe(fig, place, bottom=True):
    ax = fig.add_axes(place, projection=GLOBE)
    ax.set_global()
    ax.add_feature(cfeature.LAND.with_scale("110m"), facecolor="#ebebe8", edgecolor="#9b9b97", linewidth=0.35)
    lines = ax.gridlines(draw_labels=True, linewidth=0.35, color="#cfcfcf", xlocs=np.arange(-180, 181, 60), ylocs=np.arange(-60, 61, 30))
    lines.top_labels = lines.right_labels = False
    lines.bottom_labels = bottom
    lines.xlabel_style = lines.ylabel_style = {"size": 6, "color": "#333333"}
    ax.spines["geo"].set_linewidth(0.6)
    return ax


def fig_map():
    """Earthquakes, stations and reflection points of the whole globe, and the number of seismograms around each place."""
    rows = X.data()
    america = np.array([station_region(r) in STATIONS[:2] for r in rows])
    b = np.array([r["bounce"] for r in rows])
    fig = plt.figure(figsize=(WIDTH, 7.3))
    ax = globe(fig, [0.04, 0.55, 0.95, 0.42])
    for k, color in ((america, AMERICA), (~america, OTHERS)):
        ax.plot(b[k, 1], b[k, 0], ".", ms=0.9, mew=0, color=color, transform=FLAT, rasterized=True, zorder=2)
        places = np.array(sorted({(r["lon"], r["lat"]) for r, q in zip(rows, k) if q}))
        if len(places):
            ax.plot(places[:, 0], places[:, 1], "^", ms=1.3, mew=0, color=INK, transform=FLAT, rasterized=True, zorder=3)
    sources = np.array(sorted({(r["elon"], r["elat"]) for r in rows}))
    ax.plot(sources[:, 0], sources[:, 1], "*", ms=5, color="#c22f1f", mec="white", mew=0.25, transform=FLAT, zorder=4)
    marks = [ax.plot([], [], m, ms=s, color=c, mew=0)[0] for m, s, c in (("*", 6, "#c22f1f"), ("^", 3, INK), ("o", 3, AMERICA), ("o", 3, OTHERS))]
    ax.legend(marks, ["earthquake", "station", "ScS reflection, station in North America", "ScS reflection, station elsewhere"], loc="upper center", bbox_to_anchor=(0.5, -0.045), ncol=4,
              handletextpad=0.2, columnspacing=1.6)
    panel(ax, "a", f"{len(sources)} earthquakes, {len({(r['station']) for r in rows}):,} stations, {len(rows):,} good seismograms")
    ax = globe(fig, [0.04, 0.095, 0.95, 0.365])
    lat, lon, n = X.grid_counts(b)
    ok = n >= 3
    im = ax.scatter(lon[ok], lat[ok], c=n[ok], s=3.2, marker="s", lw=0, cmap=R.HITS, norm="log", vmin=3, vmax=max(1000, n.max()), transform=FLAT, rasterized=True, zorder=2)
    west, east, south, north = R.BOX
    ax.plot([west, east, east, west, west], [south, south, north, north, south], color=INK, lw=0.9, transform=FLAT, zorder=5)
    panel(ax, "b", f"Seismograms reflecting within {X.RADIUS}\u00b0 of each place")
    R.bars(fig, im, [0.32, 0.045, 0.4, 0.011], "Seismograms")
    save(fig, "world/map")


def station_region(row):
    if "__" in row["group"]:
        name = row["group"].split("__")[1].replace("-", " ")
        return name if name != "North America" else STATIONS[row["lat"] > 51 and row["lon"] < -115]
    return STATIONS[row["lat"] > 51 and row["lon"] < -115]


def coverage():
    """Good seismograms by part of the world of the stations and source region: {(stations, sources): numbers}, also as data/world_coverage.csv.

    "places": where this combination alone gives at least 30 seismograms from three earthquakes with five each.
    """
    rows, parts, source = X.data(), defaultdict(list), {}
    for k, r in enumerate(rows):
        if r["event"] not in source:
            source[r["event"]] = X.nearest_name(SOURCES, r["elat"], r["elon"])
        parts[station_region(r), source[r["event"]]].append(k)
    out = {}
    for key, k in parts.items():
        b, events = np.array([rows[i]["bounce"] for i in k]), np.array([rows[i]["event"] for i in k])
        lat, lon, n = X.grid_counts(b)
        reached = []
        for q in np.flatnonzero(n >= X.LEAST):
            near = R.distance_azimuth(lat[q], lon[q], b[:, 0], b[:, 1])[0] <= X.RADIUS
            if sum(c >= 5 for c in Counter(events[near]).values()) >= X.LEAST_EVENTS:
                reached.append(X.region_of(lat[q], (lon[q] + 180) % 360 - 180))
        out[key] = dict(seismograms=len(k), earthquakes=len(set(events)), stations=len({rows[i]["station"] for i in k}), places=len(reached),
                        regions="; ".join(f"{name} ({c})" for name, c in Counter(reached).most_common(4)))
    with open(HERE / "data/world_coverage.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stations_in", "earthquakes_in", "seismograms", "earthquakes", "stations", "places", "regions_reached"])
        for (a, b), v in sorted(out.items(), key=lambda v: -v[1]["seismograms"]):
            w.writerow([a, b, *v.values()])
    return out


def fig_coverage():
    """Which stations see which earthquakes well: good seismograms, and places of the core-mantle boundary that they cover."""
    table = coverage()
    down = [s for s in STATIONS if any(a == s for a, _ in table)]
    across = sorted({b for _, b in table}, key=lambda b: -sum(v["seismograms"] for (_, q), v in table.items() if q == b))
    number = np.array([[table.get((a, b), {}).get("seismograms", 0) for b in across] for a in down], float)
    fig = plt.figure(figsize=(WIDTH, 0.29 * len(down) + 1.75))
    top = 1.15 / (0.29 * len(down) + 1.75)
    ax = fig.add_axes([0.205, 0.13, 0.785, 1 - 0.13 - top])
    im = ax.pcolormesh(np.where(number > 0, number, np.nan), cmap=R.HITS, norm="log", vmin=3, vmax=10000, edgecolor="white", lw=1.2)
    for i, a in enumerate(down):
        for j, b in enumerate(across):
            v = table.get((a, b))
            if v:
                dark = v["seismograms"] > 140
                ax.text(j + 0.5, i + 0.3, f"{v['seismograms']:,}", ha="center", va="center", fontsize=6.3, color="white" if dark else INK)
                ax.text(j + 0.5, i + 0.72, f"{v['places']} pl." if v["places"] else "\u2013", ha="center", va="center", fontsize=5.6, color="white" if dark else "#333333")
    ax.set_xticks(np.arange(len(across)) + 0.5, across, rotation=38, ha="left", fontsize=6.5)
    ax.set_yticks(np.arange(len(down)) + 0.5, down, fontsize=6.8)
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    ax.invert_yaxis()
    ax.set_facecolor("#f3f3f1")
    for side in ax.spines.values():
        side.set_visible(False)
    fig.text(0.198, 1 - top + 0.012, "Stations in \u2193   Earthquakes in \u2192", fontsize=6.8, fontweight="bold", ha="right", va="bottom")
    R.bars(fig, im, [0.42, 0.075, 0.35, 0.018], "Good seismograms (upper number); pl.: places covered")
    save(fig, "world/coverage")


def scs_against_prem():
    """Observed ScS-S time minus that of PREM (s) for every seismogram. Negative: ScS comes early, so PREM is too slow above the core."""
    rows, by = X.data(), {}
    for k, r in enumerate(rows):
        by.setdefault(r["depth"], []).append(k)
    late, names = np.empty(len(rows)), list(by)
    for depth, table in zip(names, M.tables(names)):
        distance = np.array([rows[k]["distance"] for k in by[depth]])
        late[by[depth]] = np.array([rows[k]["scs"] - rows[k]["s"] for k in by[depth]]) - np.interp(distance, M.REACH, table["scs"] - table["s"])
    return late


def fig_heights():
    """Height of the reflector above the core for the whole globe, with both reference phases."""
    table = X.heights_table("reflector_heights_world")
    late = scs_against_prem()
    for t in table:                                # one more column: the ScS-S time of the same seismograms
        t["scs_minus_s_against_prem"] = round(float(np.median(late[X.nearby(t["lat"], t["lon"])])), 2)
    with open(HERE / "data/reflector_heights_world.csv", "w", newline="") as f:
        w = csv.DictWriter(f, table[0].keys())
        w.writeheader()
        w.writerows(table)
    fig = plt.figure(figsize=(WIDTH, 7.3))
    for k, ref in enumerate(("ScS", "S")):
        ax = globe(fig, [0.04, (0.56, 0.095)[k], 0.95, 0.41], bool(k))
        good = [t for t in table if t[f"{ref}_found"] is True]
        rest = [t for t in table if t[f"{ref}_found"] is not True]
        ax.scatter([t["lon"] for t in rest], [t["lat"] for t in rest], s=2.2, marker="s", color="#b4b4b0", lw=0, transform=FLAT, zorder=2)
        im = ax.scatter([t["lon"] for t in good], [t["lat"] for t in good], c=[t[f"{ref}_height"] for t in good], s=6, marker="s", lw=0, cmap=X.HEIGHT_COLORS, vmin=120, vmax=400, transform=FLAT, zorder=3)
        panel(ax, "ab"[k], f"{ref} as reference: a reflector at {len(good):,} of {len(table):,} places")
    R.bars(fig, im, [0.3, 0.045, 0.4, 0.011], "Height of the reflector above the core (km)", extend="max")
    save(fig, "world/heights")
    regions = {}
    for t in table:
        regions.setdefault(t["region"], []).append(t)
    out = {}
    for name, part in sorted(regions.items(), key=lambda v: -len(v[1])):
        near = np.unique(np.concatenate([X.nearby(t["lat"], t["lon"]) for t in part]))
        line = dict(places=len(part), most_seismograms=max(t["seismograms"] for t in part), most_earthquakes=max(t["earthquakes"] for t in part), scs_minus_s_against_prem=round(float(np.median(late[near])), 1))
        for ref in ("ScS", "S"):
            h = [t[f"{ref}_height"] for t in part if t[f"{ref}_found"] is True]
            line[ref] = dict(found=len(h), median_height=round(float(np.median(h))) if h else None)
        out[name] = line
        print(f"  {name:28s}", line)
    (HERE / "data/world_regions.json").write_text(json.dumps(out, indent=1))


def fig_speed():
    """ScS-S time against PREM at every place, and how often a reflector is found where ScS is early or late."""
    table = list(csv.DictReader(open(HERE / "data/reflector_heights_world.csv")))
    late = np.array([float(t["scs_minus_s_against_prem"]) for t in table])
    fig = plt.figure(figsize=(WIDTH, 2.75))
    ax = globe(fig, [0.03, 0.18, 0.58, 0.78])
    im = ax.scatter([float(t["lon"]) for t in table], [float(t["lat"]) for t in table], c=late, s=4.5, marker="s", lw=0, cmap=SPEED, vmin=-5, vmax=5, transform=FLAT, zorder=3)
    panel(ax, "a", f"ScS\u2013S time against PREM at {len(table):,} places")
    R.bars(fig, im, [0.17, 0.088, 0.3, 0.025], "Observed minus PREM (s)", extend="both")
    ax = fig.add_axes([0.7, 0.2, 0.29, 0.7])
    middle, out = (SPEED_BINS[:-1] + SPEED_BINS[1:]) / 2, []
    for low, high in zip(SPEED_BINS[:-1], SPEED_BINS[1:]):
        part = [t for t, x in zip(table, late) if low <= x < high]
        out.append(dict(low=float(low), high=float(high), places=len(part), **{ref: sum(t[f"{ref}_found"] == "True" for t in part) for ref in ("S", "ScS")}))
    use = [k for k, q in enumerate(out) if q["places"] >= 10]
    for ref, color, mark in (("S", NEW, "o"), ("ScS", "#c22f1f", "s")):
        ax.plot(middle[use], [100 * out[k][ref] / out[k]["places"] for k in use], "-", marker=mark, ms=4, color=color, lw=1.2, label=f"{ref} as reference")
    for k in use:
        ax.text(middle[k], 101, out[k]["places"], ha="center", va="bottom", fontsize=6.2, color=INK)
    ax.set_ylim(0, 100)
    ax.set_xlim(middle[use[0]] - 0.7, middle[use[-1]] + 0.7)
    ax.axvline(0, color=SOFT, lw=0.5)
    ax.set_xlabel("ScS\u2013S time minus PREM (s)")
    ax.set_ylabel("Places with a reflector (%)")
    ax.legend(loc="upper right")
    panel(ax, "b", "Fast and slow places", dy=9)
    save(fig, "world/speed")
    share = lambda k: {ref: round(100 * sum(t[f"{ref}_found"] == "True" for t, x in zip(table, k) if x) / max(sum(k), 1)) for ref in ("S", "ScS")} | {"places": int(sum(k))}
    out = dict(classes=out, early=share(late <= -1), between=share((late > -1) & (late < 1)), late=share(late >= 1))
    print("  ", {k: v for k, v in out.items() if k != "classes"})
    (HERE / "data/world_speed.json").write_text(json.dumps(out, indent=1))


def fig_corrected():
    """Corrected heights, and the difference between the heights with S and with ScS against the ScS-S time.

    A height read with PREM is off by an amount that follows the ScS-S time. The rule comes from seven layered models
    (general_heights.py). Both phases look at the same arrival, but count its time from different waves, so the two
    heights must differ by the difference of the two rules. When they do, both have read the same arrival. This does not
    tell where the wave gains its time: the rule assumes that it does so below the reflector.
    """
    table = list(csv.DictReader(open(HERE / "data/reflector_heights_world.csv")))
    general = json.loads((HERE / "data/general_heights.json").read_text())
    error = lambda ref, t: general["rule"][ref]["at_zero_km"] + general["rule"][ref]["km_per_s"] * t
    late = np.array([float(t["scs_minus_s_against_prem"]) for t in table])
    seen = {ref: np.array([float(t[f"{ref}_height"]) if t[f"{ref}_found"] == "True" else np.nan for t in table]) for ref in ("S", "ScS")}
    true = {ref: seen[ref] - error(ref, late) for ref in seen}
    height = np.nanmean([true["S"], true["ScS"]], 0)
    both, good = np.isfinite(seen["S"] + seen["ScS"]), np.isfinite(height)
    region = np.array([t["region"] for t in table])
    lon, lat = (np.array([float(t[k]) for t in table]) for k in ("lon", "lat"))
    fig = plt.figure(figsize=(WIDTH, 2.75))
    ax = globe(fig, [0.03, 0.18, 0.58, 0.78])
    ax.scatter(lon[~good], lat[~good], s=1.8, marker="s", color="#b4b4b0", lw=0, transform=FLAT, zorder=2)
    im = ax.scatter(lon[good], lat[good], c=height[good], s=4.5, marker="s", lw=0, cmap=X.HEIGHT_COLORS, vmin=120, vmax=400, transform=FLAT, zorder=3)
    panel(ax, "a", f"Corrected heights at {good.sum():,} places")
    R.bars(fig, im, [0.17, 0.088, 0.3, 0.025], "Height above the core (km)", extend="max")
    ax = fig.add_axes([0.71, 0.2, 0.28, 0.7])
    gap, cocos = seen["S"] - seen["ScS"], region == "Cocos\u2013Caribbean"
    for k, color, label in ((both & ~cocos, NEW, "other regions"), (both & cocos, "#c22f1f", "Cocos\u2013Caribbean")):
        ax.plot(late[k], gap[k], "o", ms=2.6, color=color, mew=0, alpha=0.5, label=label)
    made = [(m["middle"]["scs_minus_s"], m["middle"]["S"] - m["middle"]["ScS"], m["factor_above"]) for m in general["models"].values() if None not in (m["middle"]["S"], m["middle"]["ScS"])]
    ends = min(m[0] for m in made), max(m[0] for m in made)
    for a, b, style in ((-6, ends[0], (0, (4, 2))), (*ends, "-"), (ends[1], 6, (0, (4, 2)))):
        ax.plot([a, b], [error("S", t) - error("ScS", t) for t in (a, b)], color=INK, lw=1.2, ls=style, zorder=4)
    for above in (False, True):
        part = np.array([m[:2] for m in made if (m[2] != 1) == above])
        ax.plot(*part.T, "D", ms=4.5, color=INK, mfc="white" if above else INK, mew=1, zorder=5, label="models" if not above else None)
    ax.axhline(0, color=SOFT, lw=0.5)
    ax.axvline(0, color=SOFT, lw=0.5)
    ax.set_xlim(-5.2, 3.7)
    ax.set_ylim(-110, 170)
    ax.set_xlabel("ScS\u2013S time minus PREM (s)")
    ax.set_ylabel("Height with S minus ScS (km)")
    ax.legend(loc="upper right", handletextpad=0.3, borderaxespad=0.3, frameon=True, framealpha=0.95, edgecolor="none", facecolor="white")
    panel(ax, "b", f"Both find it: {both.sum():,} places")
    save(fig, "world/corrected")
    slope = np.polyfit(late[both], gap[both], 1)
    after = (true["S"] - true["ScS"])[both]
    other = general["models"]["general_above"]                    # part of the time gained above the reflector: how wrong is the rule then?
    wrong = {ref: round(other["middle"][ref] - error(ref, other["middle"]["scs_minus_s"])) for ref in seen}
    here = both & (np.abs(late - other["middle"]["scs_minus_s"]) < 0.3)            # places with the ScS-S time of that model
    above = dict(time_s=other["middle"]["scs_minus_s"], model_km=other["middle"]["S"] - other["middle"]["ScS"], places=int(here.sum()), data_km=round(float(np.median(gap[here]))),
                 fewer=round(100 * float(np.mean(gap[here] < other["middle"]["S"] - other["middle"]["ScS"]))))
    out = dict(rule=general["rule"], gained_above=above, models_from_s=ends[0], models_to_s=ends[1], places=int(good.sum()), both=int(both.sum()), slope_km_per_s=round(float(-slope[0]), 1), at_zero_km=round(float(slope[1])),
               expected_slope_km_per_s=round(general["rule"]["ScS"]["km_per_s"] - general["rule"]["S"]["km_per_s"], 1), correlation=round(float(np.corrcoef(late[both], gap[both])[0, 1]), 2),
               before_km=round(float(np.median(np.abs(gap[both])))), after_km=round(float(np.median(np.abs(after)))), error_if_gained_above_km=wrong, regions={})
    for name in sorted(set(region[both]), key=lambda q: -(both & (region == q)).sum()):
        k = both & (region == name)
        out["regions"][name] = dict(places=int(k.sum()), **{ref: round(float(np.median(true[ref][k]))) for ref in true})
    print("  ", {k: v for k, v in out.items() if k != "regions"})
    for name, q in out["regions"].items():
        print(f"  {name:28s}", q)
    (HERE / "data/world_corrected.json").write_text(json.dumps(out, indent=1))
    with open(HERE / "data/reflector_heights_corrected.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["region", "lat", "lon", "height_km", "height_from_S_km", "height_from_ScS_km", "scs_minus_s_against_prem_s"])
        text = lambda x: f"{x:.0f}" if np.isfinite(x) else ""
        w.writerows([region[k], lat[k], lon[k], text(height[k]), text(true["S"][k]), text(true["ScS"][k]), late[k]] for k in np.flatnonzero(good))


def covered():
    """The covered places of the last table of heights, and the number of their connected group."""
    table = list(csv.DictReader(open(HERE / "data/reflector_heights_world.csv")))
    lat, lon = (np.array([float(t[k]) for t in table]) for k in ("lat", "lon"))
    group, g = -np.ones(len(table), int), 0
    for k in range(len(table)):
        if group[k] < 0:
            todo, group[k] = [k], g
            while todo:
                i = todo.pop()
                near = np.flatnonzero((R.distance_azimuth(lat[i], lon[i], lat, lon)[0] < 2.6) & (group < 0))
                group[near] = g
                todo += list(near)
            g += 1
    return table, lat, lon, group


def unit(lat, lon):
    lat, lon = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)


def longest_line(x, across=None):
    """Two places (numbers) whose great circle has the longest stretch over covered places x (unit vectors), at most 2,400 km apart.

    A step of one degree that is not over a covered place counts minus two. across: pole of a line that must be crossed at 50 degrees or more.
    """
    i, j = np.triu_indices(len(x), 1)
    angle = np.degrees(np.arccos(np.clip((x[i] * x[j]).sum(1), -1, 1)))
    keep = (angle > 6) & (angle < 2400 / M.KM_PER_DEGREE)
    if across is not None:
        pole = np.cross(x[i], x[j])
        pole /= np.linalg.norm(pole, axis=1)[:, None]
        keep &= np.abs(pole @ across) < np.cos(np.radians(50))
    best = (-1e9, None)
    for a, b, w in zip(i[keep], j[keep], angle[keep]):
        s = np.radians(np.arange(0, w + 0.5, 1.0))
        line = (np.sin(np.radians(w) - s)[:, None] * x[a] + np.sin(s)[:, None] * x[b]) / np.sin(np.radians(w))
        over = (line @ x.T).max(1) > np.cos(np.radians(1.3))
        score = over.sum() - 2 * (~over).sum()
        if score > best[0]:
            best = score, (a, b)
    return best[1]


def new_groups(least=15):
    """[(name, places)] of the connected groups with enough places outside the regions of figures_expanded.py, largest first."""
    table, lat, lon, group = covered()
    out = []
    for g in range(group.max() + 1):
        k = np.array([i for i in np.flatnonzero(group == g) if table[i]["region"] not in X.REGIONS])
        if len(k) >= least:
            names = [name for name, c in Counter(table[i]["region"] for i in k).most_common(2) if c >= 0.25 * len(k)]
            out.append((" and ".join(names), k))
    return sorted(out, key=lambda q: -len(q[1])), table, lat, lon


def regions_of(lat, lon):
    """Name of the region of every reflection point: the box that holds it, or else the nearest of the points of CENTERS."""
    west = np.where(lon > 0, lon - 360, lon)
    centers = [(name, *point) for name, points in CENTERS.items() for point in points]
    far = np.array([R.distance_azimuth(p, q, lat, lon)[0] for _, p, q in centers])
    out = np.array([name for name, _, _ in centers], object)[far.argmin(0)]
    for name, box in ({name: box for name, (box, _) in X.REGIONS.items()} | X.MORE_REGIONS).items():
        out[(west > box[0]) & (west < box[1]) & (lat > box[2]) & (lat < box[3])] = name
    return out


def fig_records(names=("Siberia", "Arctic Ocean", "Central Asia", "Northern Japan", "New Guinea", "Western Pacific")):
    """Averaged seismograms of six new regions, sorted by the time between S and ScS, like expanded/records: four with a reflector, two without."""
    b = np.array([r["bounce"] for r in X.data()])
    where = regions_of(b[:, 0], b[:, 1])
    print("  good seismograms:", ", ".join(f"{name} {count:,}" for name, count in Counter(where).most_common()))
    fig = plt.figure(figsize=(WIDTH, 8.3))
    high = fig.get_figheight()
    halves = fig.add_gridspec(2, 1, left=0.07, right=0.91, top=1 - 0.41 / high, bottom=0.45 / high, hspace=0.17)
    for k, name in enumerate(names):
        if k % 3 == 0:
            grid = halves[k // 3].subgridspec(2, 3, height_ratios=[0.5, 3.0], wspace=0.07, hspace=0.07).subplots(sharex=True)
        top, ax = grid[0, k % 3], grid[1, k % 3]
        im = X.averaged_records(top, ax, "abcdef"[k], name, where == name)
        if k % 3:
            ax.set_yticklabels([])
        else:
            top.set_ylabel("Divided\nby", fontsize=6.5)
            ax.set_ylabel("Time between S and ScS (s)")
        if k > 2:
            ax.set_xlabel("Time after S (s)")
    fig.text(0.012, 1 - 0.04 / high, f"Filters: {F.NEW_BANDS}.", fontsize=6.5, va="top")
    R.bars(fig, im, [0.925, 0.35, 0.013, 0.3], "Mean amplitude (S peak = 1)")
    save(fig, "world/records")


def fig_stacks(most=6):
    """Stacks at the best covered place of every new region."""
    groups, table, lat, lon = new_groups()
    groups, random = groups[:most], np.random.default_rng(1)
    fig, axes = plt.subplots(len(groups), 2, figsize=(WIDTH, 1.42 * len(groups) + 0.5), sharex=True, sharey=True, squeeze=False)
    for r, (name, k) in enumerate(groups):
        k = max(k, key=lambda i: (int(table[i]["seismograms"]), i))
        part = X.nearby(lat[k], lon[k])
        for c, ref in enumerate(("S", "ScS")):
            v, ax = X.flat(ref)[part], axes[r, c]
            low, high = np.nanpercentile([X.curve(v[random.integers(0, len(v), len(v))]) for _ in range(X.RESAMPLES)], [2.5, 97.5], 0)
            ax.fill_between(X.KM, low, high, color="#c9c9c5", lw=0)
            ax.plot(X.KM, X.curve(v), color=NEW, lw=1.3)
            ax.plot(X.KM, X.curve(X.flat(ref, clear=True)[part]), color="#c22f1f", lw=0.9, ls=(0, (3, 2)))
            ax.axhline(0, color=INK, lw=0.5)
            q = X.reflector(v, random, X.flat(ref, clear=True)[part])
            if q and q["found"]:
                high = q["amplitude"] > 1.2                            # then the label stands beside the curve, inside the frame
                ax.plot(q["height"], min(q["amplitude"] + 0.03, 1.62), "v", ms=5, color=INK, mew=0)
                ax.text(q["height"] + 45 * high, 1.5 if high else q["amplitude"] + 0.1, f"{q['height']:.0f} km", ha="left" if high else "center", va="center" if high else "bottom",
                        fontsize=7, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.8))
            ax.set_xlim(-200, 600)
            ax.set_xticks(range(-100, 501, 100))
            ax.set_ylim(-0.6, 1.7)
            ax.grid(axis="y")
            ax.set_axisbelow(True)
            panel(ax, "abcdefghijkl"[2 * r + c], f"{name}, {ref} as reference")
            if c == 0:
                ax.set_ylabel("Amplitude\n(ScS = 1)")
                ax.text(-190, 1.36, f"{len(part):,} seismograms\n{abs(lat[k]):.0f}\u00b0{'N' if lat[k] >= 0 else 'S'}, {abs(lon[k]):.0f}\u00b0{'E' if lon[k] >= 0 else 'W'}", fontsize=6.3, va="center", bbox=dict(fc="white", ec="none", pad=0.8))
    for ax in axes[-1]:
        ax.set_xlabel("Height of the reflector above the core (km)")
    fig.subplots_adjust(hspace=0.27, wspace=0.05, left=0.09, right=0.99, top=1 - 0.2 / fig.get_figheight(), bottom=0.42 / fig.get_figheight())
    save(fig, "world/stacks")


def fig_sections(most=8):
    """Cross-sections through the new regions, along the longest lines over covered places."""
    groups, table, lat, lon = new_groups()
    lines = []
    for g, (name, k) in enumerate(groups):
        if len(lines) >= most:
            break
        x = unit(lat[k], lon[k])
        a, b = longest_line(x)
        lines.append((name, k[a], k[b]))
        if g == 0:
            pole = np.cross(x[a], x[b])
            two = longest_line(x, pole / np.linalg.norm(pole))
            if two:
                lines.append((name, k[two[0]], k[two[1]]))
    lines = [(name, *((a, b) if (lon[a] + 200) % 360 < (lon[b] + 200) % 360 else (b, a))) for name, a, b in lines]          # west to east on the map
    # Every section has the same scale. They fill rows from left to right; a short one still needs room for its title.
    inch_per_km, room, slots, used = 1 / 833, 6.1, [], [0.0]
    for name, a, z in lines:
        km = R.distance_azimuth(lat[a], lon[a], lat[z], lon[z])[0] * M.KM_PER_DEGREE
        wide = max(km * inch_per_km, 1.33)
        row = next((n for n, x in enumerate(used) if x + wide <= room), None)
        if row is None:
            row = len(used)
            used.append(0.0)
        slots.append((row, used[row], km))
        used[row] += wide + 0.2
    down = len(used)
    fig = plt.figure(figsize=(WIDTH, 3.6 + 1.12 * down))
    high = fig.get_figheight()
    ax = globe(fig, [0.05, 1 - 3.0 / high, 0.92, 2.75 / high])
    b = np.array([r["bounce"] for r in X.data()])
    ax.plot(b[:, 1], b[:, 0], ".", ms=0.6, mew=0, color="#9db9dc", transform=FLAT, rasterized=True, zorder=2)
    norm, stored = X.section_norm(), []
    for n, (name, a, z) in enumerate(lines):
        la, lo, d = M.great_circle(lat[a], lon[a], lat[z], lon[z])
        ax.plot(lo, la, color="#c22f1f", lw=1.5, transform=ccrs.Geodetic(), zorder=4)
        ax.text(lo[0], la[0] + 3.5, f"W{n + 1}", fontsize=6.5, fontweight="bold", ha="center", va="center", transform=FLAT, zorder=5,
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.7))
        row, left, km = slots[n]
        q = fig.add_axes([0.075 + left / WIDTH, (0.5 + 1.12 * (down - 1 - row)) / high, km * inch_per_km / WIDTH, 579 * inch_per_km / high])
        im = X.one_section(q, la, lo, d, norm, km, name=f"W{n + 1}")
        room_for = max(km * inch_per_km, 1.33) / 0.052 - 5.5            # letters that fit above the panel after its number
        title = next((t for t in (name, name.split(" and ")[0], name.split(DASH)[0]) if len(t) <= room_for), "")
        panel(q, "bcdefghi"[n], f"W{n + 1}{', ' * bool(title)}{title}")
        if left == 0:
            q.set_ylabel("Height above\nthe core (km)")
        else:
            q.set_yticklabels([])
        if row == down - 1 and left == 0:
            q.set_xlabel("Distance (km)")
        stored.append(dict(name=f"W{n + 1}", region=name, start=[lat[a], lon[a]], end=[lat[z], lon[z]], length_km=round(float(d[-1] * M.KM_PER_DEGREE))))
    panel(ax, "a", "Places of the sections")
    R.bars(fig, im, [0.94, 0.5 / high, 0.012, (1.12 * down - 0.42) / high], "Mean amplitude (% of S)", X.MEAN_TICKS)
    X.strip_key(fig, [0.74, 0.22 / high, 0.16, 0.08 / high])
    save(fig, "world/sections")
    (HERE / "data/world_sections.json").write_text(json.dumps(stored, indent=1))


def main():
    X.SETS[:] = ["expanded", "world"] + ["middle"] * (HERE / "data/traces_middle.csv").is_file()
    X.LATITUDES[:] = [-85.5, 85.5]
    X.CENTERS.update(CENTERS)
    figures = {"map": fig_map, "coverage": fig_coverage, "heights": fig_heights, "records": fig_records, "speed": fig_speed, "stacks": fig_stacks, "sections": fig_sections, "corrected": fig_corrected}
    for name in sys.argv[1:] or [n for n in figures if n != "corrected"]:            # the corrected heights need general_heights.py first
        figures[name]()


if __name__ == "__main__":
    main()
