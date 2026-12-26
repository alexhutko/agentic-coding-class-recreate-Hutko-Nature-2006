"""Captions of the figures made by figures_region.py and figures_expanded.py, and the figure-by-figure record.

  python3 programs/captions_region.py

Writes the pages figures/original/README.md, figures/modern/README.md, figures/expanded/README.md and figures/world/README.md
(every figure with its caption), Figure_record.md, and the same texts for the report: report/captions_region.tex and report/record.tex.
Every number comes from the result files. A caption is (short title, text); **a** is a panel letter in bold.
"""
from collections import Counter
import csv
import json

from captions import tex
import make_traces as MT
from style import HERE

PAPER = "Hutko et al. (2006)"
RECIPE = f"high-pass {', '.join(str(c) for c in MT.CORNERS[:-1])} or {MT.CORNERS[-1]} Hz (the lowest that passes the checks), low-pass {MT.P.LOWPASS} Hz, water level {MT.WATER} of the peak power"
EVENTS = {e["id"]: e for e in json.loads((HERE / "data/events.json").read_text())}


def facts(name):
    """Numbers of a data set: seismograms, earthquakes, groups, years."""
    path = HERE / f"data/traces_{'original' if name == 'original' else 'expanded'}.csv"
    if not path.is_file():
        return None
    from figures_region import GROUPS, earthquake_group, load
    if name == "original":
        rows = [r["event"] for r in csv.DictReader(open(path)) if r["used"] == "1"]
    else:
        rows = [r["event"] for r in load(name)["rows"]]
    n = Counter(earthquake_group(EVENTS[i]) for i in rows)
    years = sorted(int(EVENTS[i]["time"][:4]) for i in set(rows))
    return dict(n=f"{len(rows):,}", earthquakes=len(set(rows)), years=f"{years[0]}\u2013{years[-1]}", **{g: f"{n[g]:,}" for g in GROUPS},
                what="of the recovered data set of the paper" if name == "original" else "that reflect inside the imaging grid of the paper")


def region(name, f):
    """Captions of one data set in the paper's region: {file: (what it remakes, title, text)}."""
    stack = json.loads((HERE / f"data/double_array_{name}.json").read_text())
    peak = lambda k: f"{stack[k]['height_km']:.0f} km"
    color = (f"Color: sum of the deconvolved amplitudes (S peak = 1) of the {f['n']} seismograms, weighted by the number of seismograms that contribute at the point relative to the largest number in the image, "
             "and scaled to the 270 seismograms of the paper. Weights and color scale are those of the paper; the scale is not linear.")
    out = {
        "figure1": ("Figure 1", "Earthquakes, stations, paths and reflection points.",
            f"**a**, {f['earthquakes']} earthquakes (stars; {f['years']}), stations (triangles) and great-circle paths (gray) of the {f['n']} SH seismograms {f['what']}; dots: reflection points of ScS at the core\u2013mantle boundary. "
            "**b**, The reflection points in detail, colored by earthquake group, with the number of seismograms. Lines: cross-sections A\u2013A\u2032 and B\u2013B\u2032; dashed box: imaging grid, both from the paper. "
            "**c**, Paths in PREM of S, ScS and Scd, the wave that turns just below the top of D\u2033 (dashed, 270 km above the core). **d**, Synthetic seismogram for a velocity jump of 2.6% at 264 km above the core "
            "(model of Lay et al., 2004, for its bin 1), calculated with finite differences and processed like the data. Sbc: reflection from the jump."),
        "figure2": ("Figure 2", "Cross-sections through the migrated image, with ScS as the reference phase.",
            f"**a**, **b**, A\u2013A\u2032 and B\u2013B\u2032. **c**, **d**, The same after ScS was removed from the seismograms with a taper of 4 s. {color} Travel times: PREM. Dashed boxes: heights of the two reflectors given in the paper. "
            "Black marks: where the sections cross. Horizontal and vertical scales are equal."
            + ("" if name == "original" else f" An image of this kind adds up seismograms, so the side with more of them and with the stronger reflection stands out. The paper had 54 seismograms from the South and 180 from the Central earthquakes; "
               f"here they are {f['South']} and {f['Central']}. That is why the northwest reflector is faint here. The stacks for flat reflectors (Supplementary Figure 11) show it.")),
        "figure2_near": ("not in the paper", "The two cross-sections, from seismograms that can reflect near each point.",
            "Mean amplitude (S peak = 100%) at each point of the seismograms whose scattered wave would arrive there at most 3 s after a mirror reflection from the same depth. This keeps seismograms that reflect far beside a section out of it. The weight of a seismogram fades to zero over the last 1.5 s of this limit, and over the last 3\u00b0 before the turning point of its rays. "
            "**a**, **b**, ScS as the reference phase. **c**, **d**, S as the reference phase. Gray: the weights add up to fewer than ten seismograms."),
        "figure3": ("Figure 3", "Effect of three-dimensional velocity models on the image.",
            f"Cross-section A\u2013A\u2032 with ScS as the reference phase. Travel times from PREM (**a**), and from PREM corrected with the tomography models UT (**b**; Grand, 2002), UCB (**c**; M\u00e9gnin & Romanowicz, 2000) and CIT (**d**; Ritsema & van Heijst, 2000). {color}"),
        "figure4": ("Figure 4", "The interpretation of the paper above the image that it explains.",
            f"**a**, Drawing, not data: a cold slab folds at the base of the mantle. Inside the slab, the phase boundary from perovskite to post-perovskite (dashed) lies about 100 km higher. S*1 and S*2: places where the paper suggests slow material. **b**, Image along A\u2013A\u2032 with ScS as the reference phase. {color}"),
        "supplementary1": ("Supplementary Figure 1", "Cross-sections, earthquakes and reflection points.",
            "Stars: earthquakes, colored by group" + (", with focal mechanisms (Global CMT project) and dates" if name == "original" else "") + "; red triangles: stations; blue dots: reflection points of ScS; green lines: the twelve cross-sections A\u2013F and U\u2013Z of the paper's supplement "
            "(D\u2013D\u2032 is A\u2013A\u2032 and Z\u2013Z\u2032 is B\u2013B\u2032 of the main figures); dashed box: imaging grid. Ellipses: Fresnel zones of a mirror reflection at 2,650 km depth for the mean path, inside which a scattered wave is late by less than half a period, for periods of 6 s and 3 s."),
        "supplementary2": ("Supplementary Figure 2", "Each group of earthquakes images its own part of the reflector.",
            f"Cross-section D\u2013D\u2032 from the South, Central and North earthquakes and from all of them, with ScS (left) or S (right) as the reference phase. S was removed with a taper of 4 s. {color} **i**, **j**, Number of seismograms that contribute to each point."),
        "supplementary3a": ("Supplementary Figure 3a", "Six parallel cross-sections along the paths.",
            f"Rows: sections A\u2013A\u2032 to F\u2013F\u2032 (map: Supplementary Figure 1). Columns: ScS as the reference phase, with ScS kept (**a**) and removed (**b**); S as the reference phase, with ScS kept (**c**) and removed (**d**). Travel times: PREM. {color}"),
        "supplementary3b": ("Supplementary Figure 3b", "Six parallel cross-sections across the paths.",
            f"As the figure before, for sections U\u2013U\u2032 to Z\u2013Z\u2032. The arcs are the smearing of the reflections across the paths. {color}"),
    }
    for letter, ref, hide in (("a", "ScS", "kept"), ("b", "ScS", "removed"), ("c", "S", "kept"), ("d", "S", "removed")):
        out[f"supplementary4{letter}"] = (f"Supplementary Figure 4{letter}", f"The parallel cross-sections in four velocity models: {ref} as the reference phase, ScS {hide}.",
            f"Rows: sections A\u2013A\u2032 to F\u2013F\u2032. Columns: travel times from PREM (**a**) and from PREM corrected with the tomography models UT (**b**), UCB (**c**) and CIT (**d**). {color}")
    out |= {
        "supplementary5": ("Supplementary Figure 5", "Slices at seven heights above the core.",
            f"**a**, **b**, Image with ScS as the reference phase, with ScS removed and kept. **c**, **d**, Number of seismograms that contribute. Lines: A\u2013A\u2032 and B\u2013B\u2032. All maps have the same scale. {color}"),
        "supplementary6": ("Supplementary Figure 6", "What the image makes of two point scatterers.",
            f"Synthetic seismograms, not data: pulses 1 s wide for S (amplitude 1), ScS (0.3) and the waves from two point scatterers (0.15; circles), 490 and 900 km along D\u2013D\u2032 and 240 and 340 km above the core, at the real earthquakes and stations. Left: image with ScS as the reference phase along D\u2013D\u2032 (**a**\u2013**d**) and "
            "U\u2013U\u2032 (**e**\u2013**h**) for each group of earthquakes. Right: number of seismograms. The points are smeared along the paths. The paper does not print the pulse, the amplitudes and the places of its scatterers; the values here were chosen to give an image like the printed one."),
        "supplementary7": ("Supplementary Figure 7", "A negative arrival ahead of ScS, and synthetics for a slow layer above the core.",
            f"**a**, SH seismograms of the earthquake of 24 May 1993 after deconvolution by the average ScS wavelet of the earthquake ({RECIPE}), aligned on ScS; blue ticks: S; red line: the negative arrival that the paper calls S*2. Green: the traces that divided them, on the same time scale. **b**, Synthetic seismograms at 80\u00b0 (finite differences, processed like the data) for the velocity models in **c**: "
            "a jump of 2.6% at 264 km above the core (bin 1), and the same with a slow layer in the lowest 90 km (LVZ 1\u20134). Scd: wave that turns below the jump; Sbc: reflection from the jump; SdS: reflection from the top of the slow layer. The velocities were read from the paper's figure. The paper does not print the distance; at 80\u00b0 the times agree with its figure."),
        "supplementary8": ("Supplementary Figure 8", "Synthetic seismograms for a step in the reflector.",
            "**a**, Model: PREM with a velocity 1.5% higher below a reflector that rises from 170 to 270 km above the core. Lines: paths of two mirror reflections in PREM. **b**, Synthetic seismograms at 78\u00b0 (finite differences, processed like the data) from sources 580 km deep whose waves reflect from the low side (1) and the high side (2), and from a source 245 km deep in a layered model with a jump of 2% at 270 km. Names as in Supplementary Figure 7."),
        "supplementary9": ("Supplementary Figure 9", "The migration applied to synthetic seismograms of a step.",
            "**a**, Model (Supplementary Figure 8). **b**\u2013**i**, Images along D\u2013D\u2032 of synthetic seismograms from one mean earthquake per group at the real stations, with ScS (left) or S (right) as the reference phase. Dashed: true height of the reflector. "
            "The step is found, but the heights are shifted, because the travel times are those of PREM. Colors saturate at 10, not at 17 as in the images of the data."),
        "supplementary10": ("Supplementary Figure 10", "Effect of wrong earthquake locations.",
            f"Cross-section D\u2013D\u2032 with ScS (left) or S (right) as the reference phase, when the South earthquakes are moved by 40 km up, down, toward the stations or away from them. {color}"),
        "supplementary11": ("Supplementary Figure 11", "Stacks for flat reflectors on the two sides of the step.",
            f"**a**, Reflection points of ScS in the two boxes. **b**\u2013**e**, Mean amplitude of the seismograms at the time of a reflection from a flat reflector at each height (ScS = 1; gray: 95% range of 300 random resamplings), with S or ScS as the reference phase. Dashed: share of the seismograms that count at this height; the others are removed there because S arrives. Triangles: highest point between 110 and 420 km: "
            f"{peak('North S')} and {peak('North ScS')} in the north, {peak('South S')} and {peak('South ScS')} in the south."),
        "supplementary12": ("Supplementary Figure 12", "Sections through the mantle in tomography model UT.",
            "S velocity of model TX2000 (Grand, 2002) as difference from the mean of each depth, along the three lines on the globe. Thin lines: 670 km depth and 300 km above the core. Green: part of each section inside the imaging grid. The paper outlines possible folds of the slab by eye; no outline is drawn here."),
    }
    if name == "modern":                     # synthetics and tomography do not depend on the data set
        for k in ("figure4", "supplementary7", "supplementary8", "supplementary12"):
            out.pop(k)
    return out


def crossing():
    """Caption of the red band seen from another direction, when the seismograms of the shallower earthquakes are there."""
    path = HERE / "data/edge_crossing.json"
    if not path.is_file():
        return {}
    q = json.loads(path.read_text())
    return {"edge_crossing": ("not in the paper", "The place of the red band, crossed in two directions.",
                              f"**a**, Great circles of the seismograms whose ScS reflects within {q['within_degrees']:g}\u00b0 of the red band (circle), from Tonga\u2013Fiji (red, {q['Tonga']['earthquakes']} earthquakes) and Vanuatu (blue, {q['Vanuatu']['earthquakes']} earthquakes). "
                              f"**b**, Mean deconvolved seismograms with ScS 12 to 18 s after S ({RECIPE}). " + "Filled: amplitude between S and ScS. The level is the median over all seismograms in which ScS comes 9 to 20 s after S (S peak = 100%), with the 95% range when the earthquakes are drawn again.")}


def edge_limits():
    """Caption of the figure with hard and soft limits, when it is there."""
    path = HERE / "data/edge_limits.json"
    if not path.is_file():
        return {}
    d = json.loads(path.read_text())
    q, now = d["Arctic hard"], d["Arctic soft"]
    return {"edge_limits": ("not in the paper", "Hard limits in the imaging program make sharp edges.",
                            "Sections from the same seismograms. **a**, **c**, Hard limits, as in the first version of these images: a seismogram counts fully where the scattered wave arrives up to 3 s after a mirror reflection and where its rays exist, and stops there at once. "
                            "**b**, **d**, Soft limits, used now: its weight fades to zero over the last 1.5 s and over the last 3\u00b0 before the turning point of its rays. "
                            f"**a**, **b**, Section P2\u2013P2\u2032 through the red band. **c**, **d**, Along the Arctic coast, from 69\u00b0N, 172\u00b0W to 66\u00b0N, 120\u00b0W. The sharpest vertical edge in **c**, at {q['km']} km, lies where a group of seismograms stops together ({q['before']} on one side, {q['after']} on the other, 260 km above the core). There the amplitude jumps by {q['jump']}% of S on average between two points {q['spacing_km']} km apart; in **d** the largest jump is {now['jump']}%. "
                            "Mean amplitude, S peak = 100%; ScS is the reference phase. Gray: the weights add up to fewer than 30 seismograms. Horizontal and vertical scales are equal.")}


def step_moveout():
    """Caption of the figure that shows the reflection moving with ScS on both sides of the step."""
    path = HERE / "data/moveout_step.json"
    if not path.is_file():
        return {}
    d = json.loads(path.read_text())
    n = lambda side: f"{d[f'newer {side} S']['seismograms']:,}"
    return {"step_moveout": ("not in the paper", "The reflection moves with ScS on both sides of the step.",
                             f"**a**, **b**, Mean deconvolved seismograms of the newer earthquakes that reflect south (1.5\u20135\u00b0N, {n('south')} seismograms) and north (5\u201314\u00b0N, {n('north')}) of the step, between 92\u00b0 and 88\u00b0W, in steps of 2 s of the time between S and ScS. This time is the vertical axis. "
                             "Black: data, with their number and 95% range (gray). Green: mean of the traces that divided them (band: 10% to 90%). " + f"Processing: {RECIPE}. " + "Dashed: arrival of a reflection from the height found in **e** and **f**. Dotted: ScS. Purple: calculated seismograms (not data) for layered models with a reflector 210 km (**a**) and 310 km (**b**) above the core. "
                             "**c**\u2013**f**, Stacks for flat reflectors with S as the reference phase, for the paper's earthquakes and the newer ones, with the number of seismograms. Black: right reading times. Red: mixed times, mean and 95% range of 100 stacks in which every seismogram is read at the delays of another one. This destroys most of a reflection, but keeps the tail of S.")}


def control(sections):
    """Caption of the control images, when they are there."""
    if not (HERE / "data/control_sections.npz").is_file():
        return {}
    return {"control": ("not in the paper", "Control images: the same sections with mixed times.",
                        f"The sections of {sections}, 90 to 580 km above the core, as stacks for flat reflectors with S as the reference phase (seismograms that reflect within 2.5\u00b0 of each point; mean amplitude, S peak = 100%). Right times: every seismogram is read at the delays after S that belong to its own distance. "
                        "Mixed times: at those of another seismogram of the same point, drawn at random (mean of 30 drawings). A reflection disappears in the mixed image, because its delay changes with distance. What stays follows S at a fixed delay: the tail of S. ScS is muted. Gray: too few seismograms.")}


def expanded():
    """Captions of the expanded data set, or none before it is processed."""
    slope = json.loads((HERE / "data/slope_test.json").read_text())
    reading = json.loads((HERE / "data/reading.json").read_text())
    path = HERE / "data/traces_expanded.csv"
    if not path.is_file():
        return {}
    rows = list(csv.DictReader(open(path)))
    used = [r for r in rows if r["used"] == "1"]
    n, k = f"{len(used):,}", len({r["event"] for r in used})
    places = list(csv.DictReader(open(HERE / "data/reflector_heights.csv")))
    size = json.loads((HERE / "data/step_height.json").read_text())
    main_set = list(size["sets"])[-1]
    south, north = (size["sets"][main_set][s] for s in ("south", "north"))
    found = {ref: sum(r[f"{ref}_found"] == "True" for r in places) for ref in ("ScS", "S")}
    edge = json.loads((HERE / "data/edge.json").read_text())
    bins = json.loads((HERE / "data/avants_bins.json").read_text())
    identified = sum(1 for _ in csv.DictReader(open(HERE / "data/traces_avants.csv")))
    waiting = sum(q["waiting"] for q in bins.values())
    return {
        "map": ("not in the paper", "Expanded data set.", f"**a**, Earthquakes (stars) and stations (triangles) of the {n} seismograms that pass the checks, from {k} earthquakes since 1991 with the distances (65\u201385\u00b0), magnitudes (6.0\u20137.2) and depths (218\u2013610 km) of the paper. "
                "**b**, Number of seismograms whose ScS reflects within 2.5\u00b0 (150 km at the core) of each place. Box: imaging grid of the paper."),
        "records": ("not in the paper", "Averaged seismograms of the expanded data set.", f"Top row: the traces that divided the records (mean ScS wavelets after the high-pass; band: 10% to 90% of all). Filters and water level: {RECIPE}. Below: deconvolved SH seismograms averaged in bins 1 s wide of the time between S and ScS, which shrinks with distance. S is at time zero. The panels are three regions of the ScS reflection points, with the number of seismograms in brackets. Dashed: time of ScS. Arrivals that draw away from S as ScS does are reflections from D\u2033. The band that stays 3 to 5 s behind S is the end of the source pulse; a weaker one follows ScS."),
        "reading": ("not in the paper", "ScS is read twice.", f"The {reading['records']} SH seismograms of the {reading['place']} earthquake of {reading['date']} (M{reading['magnitude']:.1f}), one line each, deconvolved with the first wavelet (**a**) and with the wavelet of the second pass (**b**); high-pass {reading['corner_hz']} Hz, low-pass {MT.P.LOWPASS} Hz, water level {MT.WATER} of the peak power. The green trace on top of each panel is the trace that divided the records. "
                    "Dots: ScS time used for the wavelet and for the check of ScS. In **a** it was read from the records, where ScS is a broad pulse near the end of S. In **b** it was read from the spikes in **a**."),
        "heights": ("not in the paper", "Height of the D\u2033 reflector.", f"**a**, **b**, Height of the largest reflection between 110 and 450 km above the core in stacks for flat reflectors, from all seismograms that reflect within 2.5\u00b0 of each place, with ScS (**a**) or S (**b**) as the reference phase and PREM travel times. "
                f"Small gray squares: no reflector found. A reflector counts when 95% of 200 random resamplings give the same height within 30 km, when the stack falls below 70% of its peak on both sides, and when the readings at least 6 s after S, with the end of the S pulse taken off, give the same height and at least half of the strength. A reflector is found at {found['ScS']} (ScS) and {found['S']} (S) of {len(places)} places with at least 30 seismograms from at least three earthquakes. **c**, Amplitude of the reflection (ScS = 1). "
                "**d**, The two heights of every place where both were found; dashed: equal heights."),
        "stacks": ("not in the paper", "Examples of stacks for flat reflectors.", "Mean amplitude of the seismograms that reflect within 2.5\u00b0 of a place, at the time of a reflection from each height (ScS = 1; gray: 95% range of random resamplings), with S and ScS as reference phase. Red, dashed: only readings at least 6 s after S, with the end of the S pulse taken off. Triangles: reflector."),
        "sections": ("not in the paper", "Cross-sections through the expanded image.", "**a**, Places of the six sections; dots: reflection points of ScS. **b**\u2013**g**, Mean amplitude at each point (S peak = 100%) of the seismograms whose scattered wave would arrive at most 3 s after a mirror reflection from the same depth; ScS is the reference phase, travel times are those of PREM. The weight of a seismogram fades to zero over the last 1.5 s of this limit, and over the last 3\u00b0 before the turning point of its rays. "
                "Gray: the weights add up to fewer than 30 seismograms. Crosses: the 95% range is wider than 5% of S to both sides (one tenth of the earthquakes left out at a time). Strip on top: how much of the strongest amplitude 110 to 450 km above the core stays when every seismogram is read at the delays that belong to another one (mixed times). White: little, as for a reflection. Purple: most, as for the tail of S, which must not be read as a reflector. Gray: too few seismograms, or distances too similar to tell. White lines: 20, 30, 40, \u2026 % of S. The red band in P2\u2013P2\u2032 is such a tail (see [the tests](../../questions/1_red_band.md)). Horizontal and vertical scales are equal. Strengths vary with distance as well as with the reflector. The yellow haze above the reflectors is mostly the end of the S pulse."),
        **control("the figure before"),
        "edge": ("not in the paper", "The red band in section P2\u2013P2\u2032 is not a reflector.",
                 f"Tests with the seismograms of Tonga\u2013Fiji earthquakes in which ScS comes {edge['gap_s'][0]} to {edge['gap_s'][1]} s after S. The level is the mean amplitude from 3 s after S to 3 s before ScS (S peak = 100%). "
                 "**a**, Median level in cells of 1\u00b0 at the ScS reflection points, on the low-velocity province of model UT (Grand, 2002; shear velocity 40 km above the core more than 0.5% below the mean). Line: section P2\u2013P2\u2032. "
                 "**b**, Level against the azimuth at the earthquake, with the 95% range when the earthquakes are drawn again. Red area: stations on the coast of British Columbia and southeast Alaska. "
                 "**c**, Level at these coastal stations for earthquakes of other regions, with the number of seismograms. **d**, Mean seismograms with ScS 13 to 17 s after S for three parts of the line; red: amplitude between S and ScS. "
                 f"Processing: {RECIPE}. "
                 "**e**, The section, as in the figure of the cross-sections, with the same strip on top. **f**, Mean of the section between 200 and 350 km height, with its 95% range. **g**, Number of seismograms at 250 km height. "
                 "**h**, Shear velocity along the line in three tomography models (UT, Grand, 2002; UCB, M\u00e9gnin & Romanowicz, 2000; CIT, Ritsema & van Heijst, 2000)."),
        **crossing(),
        **edge_limits(),
        "province": ("not in the paper", "Can the edge of a slow province broaden S?",
                     "**a**, Model: PREM with a slow province above the core on the side of the earthquake, with a flat top and a sharp edge; paths of S and ScS in PREM. **b**, Observed ScS\u2013S times of Tonga\u2013Fiji earthquakes minus PREM against azimuth, with 95% ranges. Red area: coastal stations. "
                     f"**c**, Black: observed mean seismograms with ScS 13 to 17 s after S ({RECIPE}). " + "Blue: calculated seismograms (not data) at 78 to 80\u00b0 for PREM and five models, by finite differences, processed like the data. Red: amplitude from 2 to 12.5 s after S. "
                     "**d**, Level between S and ScS (mean from 3 s after S to 3 s before ScS, distances 76 to 84\u00b0) against the height of the top of the province. Bands: observed values with their 95% ranges."),
        "avants": ("not in the paper", "The nine bins of Avants et al. (2006) with their own data.",
                   f"**a**, ScS reflection points of the {identified} seismograms (of 442) that could be identified from Figure 2a of Avants et al. (2006), in their bins A\u2013I. "
                   "Colors as in **b**; red crosses: no record at the data centers. **b**, Seismograms in each bin: in the stacks here, record here but rejected by the checks, no record at the data centers"
                   + (", or still to come from the Northern California center (NCEDC)" if waiting else "") + ". Black bars: number in the published stack. Where symbols overlap in their figure all candidates were taken, so a bin can hold more than the published number. "
                   "**c**\u2013**k**, Stacks for flat reflectors with ScS as the reference phase and with their reference model M1 (Ritsema et al., 1997); ScS = 1. Dashed: published stack, read from their Figure 5 for this comparison only. Blue: the same seismograms, processed here, with the 95% range of random resamplings. "
                   "Red: earthquakes of 2002\u20132026, with the same range. Gray: most readings come less than 6 s after S, in its tail."),
        "slope": ("not in the paper", "A step or a slope?",
                  f"Reflections were calculated for boundaries that rise over different widths, at the real earthquakes and stations (sums over the boundary, Kirchhoff integral), and measured like the data. **a**, Height of the highest peak in strips of latitude 1.5\u00b0 wide, between 92\u00b0 and 88\u00b0W, with S as the reference phase. "
                  f"Dots: data, {slope['total']:,} seismograms of earthquakes that the paper did not use; gray: 95% range of 200 random resamplings. Lines: calculated for the three boundaries named below the figure. **b**, Strength of the peak (S peak = 1). "
                  "**c**, Misfit of the best boundary of every width: mean square difference from the heights and strengths, in units of their errors. Level sides: the boundary is level on both sides of the rise, and its strength changes over the same width as its height. Tilted sides: each side may tilt by its own amount, and the strength may change over another width. "
                  "**d**, Misfit of the best boundary that rises by at least a given height within 100 km, with tilted sides."),
        "central": ("not in the paper", "The reflector beneath the central Pacific, compared with an earlier study.",
                    "Stacks for flat reflectors in the nine bins of Avants et al. (2006), from Tonga\u2013Fiji earthquakes recorded in North America, with ScS as the reference phase as in that paper. Blue: mean amplitude (ScS = 1; the ScS peak at zero is cut off), with its 95% range (gray). "
                    "Red, dashed: only readings at least 6 s after S, with the end of the S pulse taken off. Shaded: heights at which most readings come less than 6 s after S. Vertical lines: reflector in the published model of each bin, labeled with its height and velocity jump; thicker lines mark larger jumps. "
                    "Triangles: where this model would appear in a stack with PREM as the reference model (that study used a slower one). The places of the bins were read from their Figure 2a, the models are in their Table 1: "
                    "**A**, 12\u201314\u00b0N; **B**, **C**, 10\u201312\u00b0N; **D**\u2013**F**, 8\u201310\u00b0N; **G**\u2013**I**, 6\u20138\u00b0N, each from west to east between 156\u00b0 and 147\u00b0W."),
        "step": ("not in the paper", "The step against latitude.", "Height of the reflector between 92\u00b0 and 88\u00b0W in strips of latitude, with ScS (**a**) or S (**b**) as the reference phase and PREM travel times. Squares: the paper's 15 earthquakes; circles: only earthquakes that the paper did not use. Bars: 95% range of random resamplings; "
                "open symbols: no steady reflector (rules as for the map of heights)."),
        **step_moveout(),
        "step_size": ("not in the paper", "From apparent to true heights of the reflector.", f"**a**, **b**, South and north side of the step. Lines: height read from stacks of synthetic seismograms with PREM travel times, against the true height in the model, with S (blue) and ScS (red) as the reference phase. The models have a velocity jump of 1.5% (filled) or 2.5% (open) at the reflector and "
                f"give the observed ScS\u2013S times. Bands: heights read from the data ({main_set}, 95% ranges); stars and dashed lines: the true heights that explain them. Gray line: no correction. **c**, Corrected heights with 95% ranges; filled: new earthquakes; open: the paper's. "
                f"South: {south['true']['S']['height']} km (S) and {south['true']['ScS']['height']} km (ScS); north: {north['true']['S']['height']} km and {north['true']['ScS']['height']} km."),
    }


# (figure of the paper, file, how far it is reproduced, what agrees and what differs)
RECORD = [
    ("Figure 1", "figure1", "independently reproduced", "266 of the 272 station symbols on the printed map could be named (the paper counts 270 seismograms); 264 have records and {n} pass the checks. The synthetic seismogram is new (finite differences instead of reflectivity)."),
    ("Figure 2", "figure2", "independently reproduced", "Both reflectors lie in the printed places, and the bright bands are {bandStepNew} km apart (printed: {bandStepPaper} km). The negative band Sbc below the southeast reflector and the negative streak beyond 1,130 km are there too. Correlation with the printed sections: {rA} (A\u2013A\u2032) and {rB} (B\u2013B\u2032). The southeast reflector is fainter than in print, and a faint haze remains above both reflectors."),
    ("Figure 3", "figure3", "partially reproduced", "The step is present with all four models: {mPREM} km with PREM, {mUT} km with UT, {mUCB} km with UCB and {mCIT} km with CIT. The paper reports about 10 km more for UT and UCB, and about 50 km less for CIT. The UCB image agrees with the printed one. The new UT image lifts the reflectors by 20 to 30 km, the printed one by 80 to 100 km: the public file of UT holds only deviations from the mean velocity of each layer, and these means are not public. PREM took their place."),
    ("Figure 4", "figure4", "drawing remade", "The drawing carries no data. The image below it is that of Figure 2a."),
    ("Supplementary Figure 1", "supplementary1", "independently reproduced", "Same earthquakes, mechanisms, stations, reflection points and sections. The Fresnel zones differ: the printed ellipses are about 630 by 180 km and 210 by 60 km (from optics, and reduced for waves of finite frequency; no period is given). Here they are where the scattered wave comes less than half a period after the mirror reflection: {zone6} km for a period of 6 s and {zone3} km for 3 s."),
    ("Supplementary Figure 2", "supplementary2", "independently reproduced", "{South}, {Central} and {North} seismograms instead of 54, 180 and 36. The images of the three groups agree, also the stripes of the North earthquakes. The number of seismograms at each point agrees within {hitsOff} of 270 (rms), at all heights."),
    ("Supplementary Figure 3", "supplementary3a", "independently reproduced", "The step is present in all six parallel sections, with both reference phases, ScS kept or removed."),
    ("Supplementary Figure 4", "supplementary4a", "partially reproduced", "Six parallel sections, four models, both reference phases, ScS kept or removed. The step is there in all models, but the models move the reflectors by other amounts than in print, for the reason given for Figure 3."),
    ("Supplementary Figure 5", "supplementary5", "independently reproduced", "Shape, place and edges of the bright areas agree at all seven depths."),
    ("Supplementary Figure 6", "supplementary6", "independently reproduced", "Same test, same smearing and same number of seismograms at each point. The pulse, the amplitudes and the places of the scatterers are not printed; they were chosen to look like the printed figure."),
    ("Supplementary Figure 7", "supplementary7", "independently reproduced", "The three seismograms agree with the printed ones (rms {wiggles} of the S peak), but S*2 is weaker at MHC (0.44 of S, printed 0.64). The synthetics agree in all arrival times (within 0.3 s), but their Scd (0.26 of S, printed 0.32) and ScS (0.23, printed 0.37) are weaker. The model velocities were read from the figure."),
    ("Supplementary Figure 8", "supplementary8", "independently reproduced", "A new finite-difference program replaces the seismograms of M. Thorne, which are not public. In the two step seismograms ScS follows S by {S8} s (read from the printed figure: 16.7 and 16.5 s) and Scd by {S8d} s (printed: 10.2 and 8.3 s). The source depth is not printed; 580 km gives the printed time of ScS."),
    ("Supplementary Figure 9", "supplementary9", "independently reproduced", "The step is found but underestimated, as in the paper. Reflector heights in the images: {S9} (read from the printed figure: about 130 and 190 km with ScS, 250 and 265 km with S)."),
    ("Supplementary Figure 10", "supplementary10", "independently reproduced", "The step remains for all four shifts of 40 km."),
    ("Supplementary Figure 11", "supplementary11", "independently reproduced", "With ScS as reference, the reflector lies at {northScS} km in the north and {southScS} km in the south (read from the printed figure: 260 and 165 km). With S, it lies {northAbove} and {southAbove} km above the ScS peak (printed: 275 and 200 km). In the new stacks with S, ScS itself lies at {northAt} and {southAt} km, in the paper at 0 km; why is not known."),
    ("Supplementary Figure 12", "supplementary12", "partially reproduced", "Same model family and lines (read from the globe). The outlines of slab folds, drawn by eye in the paper, were left out."),
]


def record(f):
    """Fill the numbers into RECORD."""
    bands, stack = json.loads((HERE / "data/test_bands.json").read_text()), json.loads((HERE / "data/double_array_original.json").read_text())
    image = next(r for r in json.loads((HERE / "data/test_image.json").read_text()) if r["name"] == "Version 2 recipe")
    model = json.loads((HERE / "data/test_models.json").read_text())
    s9 = json.loads((HERE / "data/synthetic_step_original.json").read_text())
    three = [image["by_seismogram"][k] for k in image["by_seismogram"] if k.split()[1] in ("MHC", "PKD1", "ISA")]
    late = json.loads((HERE / "data/synthetic_times.json").read_text())
    zone = json.loads((HERE / "data/fresnel_original.json").read_text())
    numbers = dict(f, **{f"zone{k}": f"{round(a, -1)} by {round(b, -1)}" for k, (a, b) in zone.items()}, S8=f"{late['step_South']['ScS']} and {late['step_second']['ScS']}", S8d=f"{late['step_South']['Scd']} and {late['step_second']['Scd']}", **{f"m{k}": f"{model[k + ' ScS']['step']:.0f}" for k in ("PREM", "UT", "UCB", "CIT")}, hitsOff=f"{json.loads((HERE / 'data/test_counts.json').read_text())['rms']:.0f}", wiggles=f"{min(three):.2f} to {max(three):.2f}", S9=f"{s9['South ScS']:.0f} and {s9['Central ScS']:.0f} km with ScS, {s9['South S']:.0f} and {s9['Central S']:.0f} km with S",
                   **{f"{side.lower()}Above": f"{stack[side + ' S']['height_km'] - stack[side + ' S']['scs_km']:.0f}" for side in ("North", "South")}, **{f"{side.lower()}At": f"{stack[side + ' S']['scs_km']:.0f}" for side in ("North", "South")},
                   bandStepNew=f"{bands['version 2']['step']:.0f}", bandStepPaper=f"{bands['published']['step']:.0f}", rA=f"{image['A']['correlation']:.2f}", rB=f"{image['B']['correlation']:.2f}",
                   northS=f"{stack['North S']['height_km']:.0f}", southS=f"{stack['South S']['height_km']:.0f}", northScS=f"{stack['North ScS']['height_km']:.0f}", southScS=f"{stack['South ScS']['height_km']:.0f}")
    return [(a, b, c, d.format(**numbers)) for a, b, c, d in RECORD]


def speed():
    """Caption of the ScS-S times against PREM, or none before the figure is made."""
    path = HERE / "data/world_speed.json"
    if not path.is_file():
        return {}
    d = json.loads(path.read_text())
    return {"speed": ("not in the paper", "The reflector is found where ScS is early.",
                      "**a**, Observed time between S and ScS minus that of PREM, median of the seismograms that reflect within 2.5\u00b0 of each place. Blue: ScS comes early, so shear waves are faster than in PREM near the core. Red: late, slower. "
                      f"**b**, Share of places with a reflector, in classes of 1 s, with S or ScS as the reference phase. Numbers: places in each class (classes with fewer than ten are left out). Where ScS is early by 1 s or more, a reflector is found at {d['early']['S']}% (S) and {d['early']['ScS']}% (ScS) of {d['early']['places']} places; "
                      f"where it is late by 1 s or more, at {d['late']['S']}% and {d['late']['ScS']}% of {d['late']['places']}.")}


def corrected():
    """Caption of the corrected heights, or none before they are made."""
    path = HERE / "data/world_corrected.json"
    if not path.is_file():
        return {}
    d = json.loads(path.read_text())
    return {"corrected": ("not in the paper", "Corrected heights, and why S and ScS give different ones.",
                          "**a**, Height of the reflector, corrected for the error of PREM travel times with seven layered models. Where both phases give a height, their mean is shown. The correction assumes that the wave gains its time below the reflector. Small gray squares: no reflector found. "
                          f"**b**, Height with S minus height with ScS, before the correction, against the time between S and ScS minus that of PREM, at the {d['both']} places where both find a reflector. Diamonds: the same difference read from synthetic seismograms of the models "
                          "(open: a model that gains part of the time above the reflector). Line: the rule from the models, dashed where it is extrapolated. "
                          f"The two heights differ by {d['before_km']} km before and by {d['after_km']} km after the correction (medians).")}


def moveout():
    """Caption of the test with mixed reading times, or none before it is made."""
    path = HERE / "data/test_moveout.json"
    if not path.is_file():
        return {}
    d = json.loads(path.read_text())
    q = d["all"]
    return {"moveout": ("not in the paper", "Reflector, or something that follows S at a fixed delay?",
                        f"Every seismogram is also read at the delays that belong to the distance of another seismogram of the same place (mixed times). This destroys a reflection, but keeps the tail of S, echoes beneath the station and noise. "
                        f"**a**\u2013**c**, Stacks with S as the reference phase at the best covered places beneath the Cocos plate and Siberia, and at the red band of section P2\u2013P2\u2032 (18\u00b0N, 160.5\u00b0W). Black: right times. Red: mean and 95% range of {d['mixed_stacks']} stacks with mixed times. In brackets: seismograms. "
                        "**d**, Amplitude of the highest peak with mixed times as a share of that with the right times, for every place, against the spread of the times between S and ScS. "
                        f"**e**, Number of places that pass the rules of the map of heights. With the right times, the peak is higher than in 95% of the mixed stacks at {q['S']['confirmed']} of {q['S']['found']} places (S) and {q['ScS']['confirmed']} of {q['ScS']['found']} (ScS).")}


def world():
    """Captions of the worldwide figures, or none before they are made."""
    path = HERE / "data/world_regions.json"
    if not path.is_file():
        return {}
    sets = [n for n in ("expanded", "world", "middle") if (HERE / f"data/traces_{n}.csv").is_file()]
    used = [r for n in sets for r in csv.DictReader(open(HERE / f"data/traces_{n}.csv")) if r["used"] == "1"]
    n, k, depth = f"{len(used):,}", len({r["event"] for r in used}), "100" if "middle" in sets else "218"
    regions = json.loads(path.read_text())
    places, found = sum(q["places"] for q in regions.values()), {ref: sum(q[ref]["found"] for q in regions.values()) for ref in ("ScS", "S")}
    rules = "A place needs at least 30 good seismograms from at least three earthquakes, with five or more each, that reflect within 2.5\u00b0."
    return {
        "map": ("not in the paper", "Earthquakes, stations and reflection points of the whole globe.",
                f"**a**, The {n} seismograms that pass the checks, from {k} earthquakes since 1991 (stars; magnitude 6.0\u20137.2, depth {depth}\u2013610 km) at distances of 65 to 85\u00b0. Triangles: stations. Dots: reflection points of ScS, gray for stations in North America, blue for stations elsewhere. "
                "**b**, Number of seismograms whose ScS reflects within 2.5\u00b0 (150 km at the core) of each place, where at least three do. Box: imaging grid of the 2006 paper. Robinson projection; distances are not true to scale."),
        "coverage": ("not in the paper", "Which stations see which earthquakes.",
                     f"Good seismograms (upper number, color) for stations in each part of the world (rows) and earthquakes in each source region (columns). Lower number: places of the core\u2013mantle boundary that this combination covers by itself. {rules} Dash: none. Empty: no good seismogram."),
        "heights": ("not in the paper", "Height of the D\u2033 reflector on the whole globe.",
                    f"Height of the largest reflection between 110 and 450 km above the core in stacks for flat reflectors, with ScS (**a**) or S (**b**) as the reference phase and PREM travel times, at {places:,} places. {rules} Small gray squares: no reflector found. "
                    f"The checks are those of the [expanded data set](../expanded/README.md). A reflector is found at {found['ScS']} (ScS) and {found['S']} (S) places."),
        "records": ("not in the paper", "The reflection in averaged seismograms of new regions.",
                    "Deconvolved SH seismograms averaged in bins 1 s wide of the time between S and ScS, which shrinks with distance. S is at time zero; dashed: time of ScS. Each panel is one region of the ScS reflection points, with the number of seismograms in brackets. White: fewer than ten in a bin. "
                    "**a**\u2013**d**, Regions with a reflector: an arrival between S and ScS draws away from S as ScS does. **e**, **f**, Regions where ScS is late: only the tail of S, at a fixed delay. "
                    f"Above each panel: the traces that divided the records (mean ScS wavelets after the high-pass; band: 10% to 90% of all). Filters and water level: {RECIPE}."),
        **corrected(),
        **speed(),
        **moveout(),
        "stacks": ("not in the paper", "Stacks for flat reflectors in new regions.",
                   "Mean amplitude of the seismograms that reflect within 2.5\u00b0 of the best covered place of each region, at the time of a reflection from each height (ScS = 1; gray: 95% range of random resamplings), with S and ScS as reference phase. "
                   "Red, dashed: only readings at least 6 s after S, with the end of the S pulse taken off. Triangles: reflector."),
        "sections": ("not in the paper", "Cross-sections in new regions.",
                     "**a**, Places of the sections; dots: reflection points of ScS. The other panels: mean amplitude at each point (S peak = 100%) of the seismograms whose scattered wave would arrive at most 3 s after a mirror reflection from the same depth; ScS is the reference phase, travel times are those of PREM. The weight of a seismogram fades to zero over the last 1.5 s of this limit, and over the last 3\u00b0 before the turning point of its rays. "
                     "Gray: the weights add up to fewer than 30 seismograms. Crosses: the 95% range is wider than 5% of S to both sides. Horizontal and vertical scales are equal. Colors, white lines and the strip on top as in the sections of the [expanded data set](../expanded/README.md): white strip, a reflection; purple strip, the tail of S."),
        **control("the figure before"),
    }


def main():
    titles = {"original": "Figures of the paper, made from the recovered original data set", "modern": "Figures of the paper, made from all records since 1991 that sample the same region", "expanded": "Expanded data set: new regions of the core\u2013mantle boundary, from stations of North America",
              "world": "The whole globe: stations of all continents"}
    all_captions = {}
    for name, heading in titles.items():
        f = facts(name) if name in ("original", "modern") else None
        made = expanded() if name == "expanded" else world() if name == "world" else region(name, f) if f else {}
        if not made:
            print(f"no {name} data yet")
            continue
        all_captions[name] = made
        page = [f"# {heading}\n", f"\"The paper\" is {PAPER}, [doi:10.1038/nature04757](https://doi.org/10.1038/nature04757). Each figure is also there as a scalable PDF with the same name.\n"]
        for file, (remakes, title, text) in made.items():
            if not (HERE / f"figures/{name}/{file}.png").is_file():
                print(f"  missing: figures/{name}/{file}.png")
                continue
            page += [f"## {title}\n", (f"*Remake of {remakes} of the paper.*\n" if not remakes.startswith("not") else "*Not a figure of the paper.*\n"), f"![{title}]({file}.png)\n", f"**{title}** {text}\n"]
        (HERE / f"figures/{name}/README.md").write_text("\n".join(page))
    f = facts("original")
    table = record(f)
    page = ["# Figure-by-figure record\n", f"How far each figure of [{PAPER}](https://doi.org/10.1038/nature04757) and its supplement is reproduced from public records with new programs. "
            "\"Independently reproduced\": made from raw records or new calculations, and the features that the paper names are there. \"Partially reproduced\": something had to be assumed, or part of the figure differs.\n",
            "| Figure of the paper | Original data set | Modern data, same region | Record | What agrees and what differs |", "|---|---|---|---|---|"]
    for figure, file, state, text in table:
        modern = f"[figure](figures/modern/{file}.png)" if (HERE / f"figures/modern/{file}.png").is_file() else "same for all data sets" if file in ("figure4", "supplementary7", "supplementary8", "supplementary12") else "not yet"
        page.append(f"| {figure} | [figure](figures/original/{file}.png) | {modern} | {state} | {text} |")
    page.append("\nThe expanded data set has no counterpart in the paper: [figures of the new regions](figures/expanded/README.md).\n")
    (HERE / "Figure_record.md").write_text("\n".join(page))
    folder = HERE / "report"
    folder.mkdir(exist_ok=True)
    head = "% Written by programs/captions_region.py. Do not edit.\n"
    lines = [f"\\expandafter\\def\\csname {part} {name} {file}\\endcsname{{{tex(value)}}}\n" for name, made in all_captions.items() for file, (remakes, title, text) in made.items()
             for part, value in (("title", title), ("text", text), ("remakes", "" if remakes.startswith("not") else f"Remake of {remakes} of the paper."))]
    (folder / "captions_region.tex").write_text(head + "".join(lines))
    for name, made in all_captions.items():                # lists of figures for report.tex, in the order of the paper
        shown = [k for k in made if (HERE / f"figures/{name}/{k}.pdf").is_file()]
        (folder / f"figures_{name}.tex").write_text(head + "".join(f"\\rfig{{{name}}}{{{k}}}{{{'0.86' if name == 'world' and k == 'map' else ''}\\textwidth}}\n" for k in shown))
    (folder / "record.tex").write_text(head + "".join(f"{tex(a)} & {tex(c)} & {tex(d)}\\\\\n" for a, _, c, d in table) + "\\bottomrule\n")
    print("captions ready:", {k: len(v) for k, v in all_captions.items()}, "and the record of", len(table), "figures")


if __name__ == "__main__":
    main()
