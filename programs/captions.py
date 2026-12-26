"""Captions of all figures, with every number taken from the result files.

  python3 programs/captions.py       writes figures/compare/README.md (all figures with captions),
                                     summary/numbers.tex and summary/captions.tex (for the summary)

A caption is (short title, text). **x** is a panel letter in bold; [[name]] stands for another figure.
"""
import csv
import json
import re

import numpy as np

import make_traces as MT
import migrate as M
import process as P
from stations import HERE
from test_choices import GROUPS

READ = lambda name: json.loads((HERE / "data" / name).read_text())
TABLE = lambda name: list(csv.DictReader(open(HERE / "data" / name)))
PAPER = "Hutko et al. (2006)"
HOURS_PER_PAIR = 1054 / 1020 / 3600            # measured: 1,020 seismograms from EarthScope in 1,054 s


def numbers():
    """Every number that captions and texts use, as {name: text}."""
    events = {e["id"]: e for e in READ("events.json")}
    first = [e for e in events.values() if e["original"]]
    group = {i: g for g, k in GROUPS.items() for i in k}
    rows, plan = TABLE("traces_original.csv"), TABLE("pairs_all.csv")
    used, got = [r for r in rows if r["used"] == "1"], [r for r in rows if r["noise"]]
    step = {(r["name"], r["reference"]): r for r in READ("test_step.json")}
    noise = {}
    for r in READ("test_noise.json"):          # names repeat below the two recipes: "v1 ..." and "v2 ..."
        part = "v2" if r["name"] == "Version 2 recipe" or "v2 recipe" in noise else "v1"
        noise[f"{part} {'recipe' if 'recipe' in r['name'] else r['name']}"] = r
    bands, hits = READ("test_bands.json"), READ("test_counts.json")
    zone = READ("fresnel_original.json")       # period (s): km along and across the path
    span = lambda v, form="{:.0f}": f"{form.format(min(v))}\u2013{form.format(max(v))}"
    pair = lambda v, form="{:.0f}": f"{form.format(v[0])} to {form.format(v[1])}".replace("-", "\u2212")
    n = dict(
        muteFlat=f"{M.MUTE_FLAT:g}", muteEnd=f"{M.MUTE_FLAT + M.MUTE_RAMP:g}", earthquakes=len(first), pairs=len(rows), received=sum(r["reason"] != "no record" for r in rows), usable=len(got), used=len(used),
        usedEarthquakes=len({r["event"] for r in used}), stationsUsed=len({r["station"] for r in used}),
        magnitudes=span([e["mag"] for e in first], "{:.1f}"), depths=span([e["depth"] for e in first]), years=span([int(e["time"][:4]) for e in first]),
        distances=span([float(r["distance"]) for r in used]), water=MT.WATER, lowpass=P.LOWPASS,
        corners=", ".join(f"{c:g}" for c in MT.CORNERS), lowCorner=sum(float(r["highpass_hz"]) == MT.CORNERS[0] for r in used),
        hitsOff=f"{hits['rms']:.0f}", hitsUpward=f"{max(hits['rms_upward_rays_only'].values()):.0f}",
        planPairs=f"{len(plan):,}", planEarthquakes=len({r["event"] for r in plan}),
        planYears=span([int(events[i]["time"][:4]) for i in {r["event"] for r in plan}]),
        planHours=f"{sum(r['center'] == 'EarthScope' for r in plan) * HOURS_PER_PAIR:.0f}" if "center" in plan[0] else "13")
    for key, k in (("Long", 0), ("Wide", 1)):
        n[f"zone{key}"] = " to ".join(f"{round(zone[period][k], -1):,}" for period in ("3", "6"))
    for g in GROUPS:
        n[g.lower()] = sum(group[events[r["event"]]["original"]] == g for r in used)
    for ref in ("ScS", "S"):
        q = step["Version 2 recipe", ref]
        for g in ("South", "Central"):
            n[f"height{g}{ref}"] = f"{q[g]['height']:.0f}"
            n[f"range{g}{ref}"] = pair(q[g]["height_95"])
            n[f"amplitude{g}{ref}"] = f"{q[g]['amplitude']:.2f}"
            n[f"amplitudeRange{g}{ref}"] = pair(q[g]["amplitude_95"], "{:.2f}")
        n[f"step{ref}"], n[f"stepRange{ref}"] = f"{q['step']:.0f}", pair(q["step_95"])
        others = [r["step"] for (name, k), r in step.items() if k == ref and name != "Version 1 recipe"]
        n[f"steps{ref}"] = span(others)
    for key, name in (("One", "v1 recipe"), ("Two", "v2 recipe"), ("OneWater", "v1 water level 0.001, not 0.0001"), ("OneWaterHigh", "v1 water level 0.03"),
                      ("OneWavelet", "v1 new source wavelet"), ("TwoOldWavelet", "v2 wavelet of version 1"), ("TwoWater", "v2 water level 0.0001, not 0.001")):
        n[f"noise{key}"], n[f"misfit{key}"] = f"{noise[name]['noise']:.3f}", f"{noise[name]['difference']:.2f}"
        n[f"reflector{key}"], n[f"reflectorRange{key}"] = f"{noise[name]['reflector']:.2f}".replace("-", "\u2212"), pair(noise[name]["reflector_95"], "{:.2f}")
    n["reflectorKm"] = f"{noise['v2 recipe']['reflector_km']:.0f}"
    for who, word in (("published", "Paper"), ("version 2", "New")):
        for side in ("southeast", "northwest"):
            n[f"band{word}{side.title()}"], n[f"width{word}{side.title()}"] = f"{bands[who][side]['middle']:.0f}", f"{bands[who][side]['width']:.0f}"
        n[f"bandStep{word}"] = f"{bands[who]['step']:.0f}"
    test = {r["name"]: r for r in READ("test_image.json")}
    for key, name in (("One", "Version 1 recipe"), ("Two", "Version 2 recipe"), ("NotFiltered", "wavelet not high-passed"), ("Water", "water level 0.01"), ("LowWater", "water level 0.0001"), ("LowCorner", "high-pass 0.005\u20130.02 Hz")):
        n[f"image{key}"] = f"{test[name]['image']:.2f}"
    for key, name in (("One", "Version 1 recipe"), ("Two", "Version 2 recipe")):
        for s in "AB":
            n[f"correlation{key}{s}"] = f"{test[name][s]['correlation']:.2f}".replace("-", "\u2212")
    n["recipes"] = len(test)
    n["bandDifference"] = f"{max(abs(bands['published'][s]['middle'] - bands['version 2'][s]['middle']) for s in ('southeast', 'northwest')):.0f}"
    return {k: str(v) for k, v in n.items()}


def old_stations(event):
    """Stations of the seismograms that version 1 used for one earthquake."""
    path = HERE / f"version1/data/processed/{event}.npz"
    return {m["id"].split(".")[1] for m in json.loads(str(np.load(path, allow_pickle=True)["metadata"]))} if path.is_file() else set()


def captions(n):
    events, rows = {e["id"]: e for e in READ("events.json")}, TABLE("traces_original.csv")
    band = f"high-pass corner {MT.CORNERS[0]} Hz, or up to {MT.CORNERS[-1]} Hz for noisier records; low-pass {P.LOWPASS} Hz"
    first = "high-pass 0.01 Hz, low-pass 0.3 Hz, water level 0.0001"          # recipe of version 1
    best = "At the right the traces of version 2 deconvolved with themselves: the sharpest pulse this recipe can give. "
    green = f"Green, at the top: the trace that version 1 divided by ({first}), and those of version 2, one for each high-pass corner. " + best
    out = {
        "map_original": (
            "Earthquakes, stations and reflection points of the recovered data set.",
            f"**a**, The {n['earthquakes']} South American earthquakes (stars; {n['years']}, {n['depths']} km deep, M {n['magnitudes']} in the catalog of the U.S. Geological Survey), the stations (black triangles) and the great-circle paths (gray) of the "
            f"{n['usable']} usable seismograms. Dots: reflection points of ScS at the core\u2013mantle boundary. **b**, The reflection points in detail, colored by the earthquake groups of {PAPER}, Supplementary Figure 2. "
            f"Filled: the {n['used']} seismograms used, with the number in each group; open: seismograms left out by the quality checks. Black lines: cross-sections A\u2013A\u2032 and B\u2013B\u2032 of that paper. "
            "Dashed box: its imaging grid. Reflection points were calculated in PREM."),
        "published_wiggles": (
            "Published deconvolved SH seismograms, and the same records processed in two ways.",
            f"Black: seismograms printed by Lay et al. (2004; stations PFO and BKS) and by {PAPER} (MHC, PKD1 and ISA). **a**, The same records with the recipe of version 1 (orange). **b**, With the recipe of version 2 (blue). "
            "Above each row: station, epicentral distance, date and magnitude of the earthquake. Green, at the left of each panel: the trace used for the deconvolution, with the high-pass corner and the water level below it (low-pass 0.3 Hz in all). In each panel: rms difference between the two lines, as a share of the S peak. S is at time zero with a peak of 1, after the mean level "
            "ahead of S was removed. The largest peak from 14 to 26 s is ScS; the peaks between S and ScS include the reflection from the top of D\u2033. The published lines were traced for this comparison only and are not used as data."),
        "recipe": (
            "Choice of the processing recipe.",
            f"Every row is one recipe for the records of the {n['earthquakes']} earthquakes. **a**, Mean rms difference from the five published seismograms of [[published_wiggles]] (S peak = 1). **b**, Difference from the published cross-sections (Figure 2a of {PAPER}), "
            "from 45 to 560 km above the core: rms, as a share of the length of the printed color scale. **c**, Number of seismograms that pass the quality checks; dashed: number in the paper. Filled circles: the complete recipes of version 2 (blue) and version 1 (orange). "
            "Open circles: version 2 with the one change named at the left. The published panels were used only to choose the recipe and are not used as data."),
        "why_noisy": (
            "Why the seismograms of version 1 were noisy, and why it missed the reflector.",
            f"One processing choice was changed at a time, on the records of the {n['earthquakes']} earthquakes. **a**, Noise: rms amplitude from 60 to 12 s ahead of S (median over stations, then over earthquakes). "
            f"**b**, Mean rms difference from the five published seismograms of [[published_wiggles]]. **c**, Mean amplitude {n['reflectorKm']} km above the core below the Central earthquakes, where version 2 finds the northwest reflector "
            "(ScS as reference; bars: 95% range of 300 random resamplings). Filled circles: the complete recipes of version 1 (orange) and version 2 (blue). Open circles: the same recipe with the one change named at the left. "
            "The water level is a share of the largest power of the wavelet."),
        "images_original": (
            "Cross-sections through the images of the original data set.",
            f"SH seismograms were migrated in PREM with ScS as the reference phase, along A\u2013A\u2032 (left) and B\u2013B\u2032 (right; lines in [[map_original]]). **a**, **b**, Version 1. **c**, **d**, Version 2. "
            f"The published images are Figure 2a of {PAPER}. Color: sum of the deconvolved amplitudes (S peak = 1), weighted by the number of seismograms that contribute at the point relative to the largest number in the image, and scaled to the 270 seismograms of the paper. The color scale is that of the paper and is not linear: negative values are stretched about seven times. "
            "Scd and Sbc: the wave that dives below the top of D\u2033 and the reflection from it; ScS: the reflection from the core. Dashed boxes: reflector heights given in the paper. "
            f"The middle of the bright bands lies at {n['bandPaperSoutheast']} and {n['bandPaperNorthwest']} km in the published image and at {n['bandNewSoutheast']} and {n['bandNewNorthwest']} km in version 2. Horizontal and vertical scales are equal."),
        "groups_original": (
            "The South and the Central earthquakes each image one flat reflector.",
            "Cross-section A\u2013A\u2032 from the South, Central and North earthquakes ([[map_original]]) and from all of them, with ScS (left) or S (right) as the reference phase. Model and color scale as in [[images_original]]. "
            "The North earthquakes show no clear reflector. Dashed boxes: heights given in the paper for ScS as reference. The step lies between parts of the boundary that different groups illuminate, as in Supplementary Figure 2 of the paper."),
        "step_choices": (
            "The step in the reflector, its uncertainty, and other processing choices.",
            "**a**, **b**, Mean amplitude of the migrated seismograms against height, with ScS (**a**) or S (**b**) as the reference phase. Each curve is an average over the part of A\u2013A\u2032 that its earthquakes cover best "
            "(South: 350\u2013650 km; Central: 700\u20131,100 km); ScS was removed first. Shading: 95% range of 300 random resamplings of the seismograms. **c**, **d**, Height of the largest amplitude between 120 and 400 km when one choice is changed. "
            f"Bars: 95% range. Numbers at the right: height below the Central minus height below the South earthquakes. Open symbols: amplitude not different from zero (95%), so there is no reflector and no step. Bands marked \u201cpaper\u201d: heights given by {PAPER} for ScS as reference."),
        "hit_counts": (
            "The recovered data set reaches the image points as often as the published one.",
            f"Number of seismograms that contribute to the image. Black: read from the colors of Supplementary Figure 2 of {PAPER}. Blue: the {n['usable']} recovered seismograms, scaled to 270. Orange: the 80 seismograms of version 1. "
            f"**a**, **b**, 100 and 500 km above the core along A\u2013A\u2032, with ScS as the reference phase. Dotted blue: only rays that leave the image point upward. Solid blue: one longest leg for all heights, as chosen. "
            f"**c**, At 900 km along A\u2013A\u2032, against height, for both reference phases. The number falls with height, because more and more readings meet the part that is removed around S. "
            f"**d**, Difference from the printed numbers against the width of that part. Over all heights and both reference phases, the rms difference is {n['hitsOff']} of 270 seismograms."),
        "data_original": (
            "Stations and earthquakes recovered by each version.",
            f"Open symbols: stations (triangles) and earthquakes (stars) read from Figure 1 of {PAPER}. **a**, Filled orange: the 80 seismograms used by version 1. **b**, Filled blue: the {n['usable']} usable seismograms of version 2, "
            f"of which {n['used']} pass the quality checks."),
    }
    # The private copy of this figure has the published panels above the others.
    title, text = out["images_original"]
    out["images_with_published"] = title, text.replace("**a**, **b**, Version 1. **c**, **d**, Version 2. ", "**a**, **b**, Published images. **c**, **d**, Version 1. **e**, **f**, Version 2. ").replace(
        f"The published images are Figure 2a of {PAPER}.", f"The published images are Figure 2a of {PAPER}; copyright Nature Publishing Group, shown here for private review only.")
    if (HERE / "data/newer_area.json").is_file():          # figures_newer.py has run
        area, both = READ("newer_area.json"), READ("newer_section.json")
        e = [events[i] for i in ("usp000hsdc", "usp000fgt2", "usp000djqf")]
        name = lambda q: f"{q['time'][:10]} (M {q['mag']:.1f}, {q['depth']:.0f} km deep, {q['place']})"
        out["newer_sections"] = (
            "Two newer earthquakes in both versions.",
            f"Deconvolved SH seismograms that pass the checks of each version, in order of epicentral distance; each row is one seismogram. Color: amplitude (S peak = 1 at time zero). Black lines: ScS expected in PREM. "
            f"Green, above each panel: the traces used for the deconvolution (version 1: {first}; version 2: {band}, water level {MT.WATER}, one trace for each high-pass corner). "
            f"**a**, **b**, {name(e[0])}: version 1 and version 2. **c**, **d**, {name(e[1])}: version 1 and version 2.")
        out["newer_section"] = (
            f"Record section of the earthquake of {name(e[2])}.",
            f"The {both['both']} stations that both versions used. **a**, Deconvolved SH seismograms as stored by version 1. **b**, SH ground displacement in version 2. **c**, The same records after deconvolution by the average ScS wavelet of the earthquake "
            f"(water level {MT.WATER}; {band}). Every line is scaled to its S peak. At the left: station and epicentral distance. Black ticks: ScS expected in PREM. {green}Version 1 used {both['old']} seismograms of this earthquake, version 2 uses {both['new']}.")
        out["newer_images"] = (
            "The paper's region from all records since 1991, in both versions.",
            f"Cross-sections A\u2013A\u2032 (left) and B\u2013B\u2032 (right) with ScS as the reference phase, made as in the paper: every seismogram counts at every point. **a**, **b**, Version 1. **c**, **d**, Version 2. "
            "Color scale and dashed boxes as in [[images_original]]. The reflection points of version 2 spread over the whole region, which blurs its reflectors in this kind of image.")
        out["newer_area"] = (
            "Part of the core\u2013mantle boundary reached by both versions.",
            f"Reflection points of ScS at the core\u2013mantle boundary for the seismograms that pass the checks. **a**, Version 1: {area['Version 1']['seismograms']:,} seismograms of {area['Version 1']['earthquakes']} earthquakes. "
            f"**b**, Version 2: {area['Version 2']['seismograms']:,} seismograms of {area['Version 2']['earthquakes']} earthquakes. Box: imaging grid of the paper.")
    for day in ("1997-01-23", "1993-05-24", "1999-09-15", "2000-05-12"):
        e = next(e for e in events.values() if e["original"] and e["time"].startswith(day))
        # rows without a line of version 2: stations that version 1 took but the paper's Figure 1 does not show for this earthquake, or records that fail the checks
        mine = {r["station"].split(".")[1]: r["used"] == "1" for r in rows if r["event"] == e["id"]}
        before = old_stations(e["id"])
        extra, failed = len(before - set(mine)), sum(not mine[s] for s in before & set(mine))
        empty = [f"{extra} {'station' if extra == 1 else 'stations'} used by version 1 but not recovered from the paper for this earthquake"] if extra else []
        empty += [f"{failed} {'record that fails' if failed == 1 else 'records that fail'} the quality checks"] if failed else []
        letters = "bc" if before else "ab"
        out[f"section_{day}"] = (
            f"Record section of the earthquake of {day} (M {e['mag']:.1f}, {e['depth']:.0f} km deep, {e['place']}).",
            ("**a**, Deconvolved SH seismograms as stored by version 1. " if before else "Version 1 did not use this earthquake. ")
            + f"**{letters[0]}**, SH ground displacement in version 2. **{letters[1]}**, The same records after deconvolution by the average ScS wavelet of the earthquake "
            f"(water level {MT.WATER}; {band}). Every line is scaled to its S peak. At the left: station and epicentral distance. Black ticks: ScS expected in PREM. "
            + (green if before else f"Green, at the top: the traces used for the deconvolution, one for each high-pass corner. {best}")
            + f"Version 2: the {sum(mine.values())} of {len(mine)} recovered seismograms that pass the quality checks."
            + (f" Empty rows in **{letters[0]}** and **{letters[1]}**: {' and '.join(empty)}." if empty else ""))
    return out


# The order of the figures in summary.tex. "reading" is a figure of the expanded data set: it is here only for the count.
ORDER = ("map_original published_wiggles images_original step_choices why_noisy data_original newer_sections newer_section newer_images newer_area "
         "section_1997-01-23 section_1993-05-24 section_1999-09-15 section_2000-05-12 hit_counts reading recipe groups_original").split()
IN_TEXT = 4                      # the first four are figures of the summary, the others its supplementary figures


def label(name):
    k = ORDER.index(name)
    return f"Fig. {k + 1}" if k < IN_TEXT else f"Supplementary Fig. {k + 1 - IN_TEXT}"


def tex(text):
    text = re.sub(r"\[\[(.+?)\]\]", lambda m: label(m.group(1)).replace(" ", "~"), text)
    text = re.sub(r"(?<!\[)\[([^\]\[]+)\]\([^)]+\)", r"\1", text)                   # links of the web pages
    text = text.replace("&", r"\&").replace("%", r"\%").replace("#", r"\#")
    return re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", text)


def word(name):
    """A TeX name may hold letters only."""
    return "".join(c if c.isalpha() else "abcdefghij"[int(c)] if c.isdigit() else "" for c in name)


def main():
    n = numbers()
    made = captions(n)
    page = ["# Figures of the original data set and of the test\n", "All figures are 180 mm wide. The PDF files hold lines and letters as vectors. Written by `programs/figures_compare.py` and `programs/captions.py`.\n"]
    for name in (k for k in ORDER if k in made):
        title, text = made[name]
        text = re.sub(r"\[\[(.+?)\]\]", lambda m: label(m.group(1)), text)
        page.append(f"![{title}]({name}.png)\n\n**{label(name)} | {title}** {text} [Scalable copy (PDF)]({name}.pdf)\n")
    (HERE / "figures/compare/README.md").write_text("\n".join(page))
    folder = HERE / "summary"
    folder.mkdir(exist_ok=True)
    head = "% Written by programs/captions.py from the result files. Do not edit by hand.\n"
    (folder / "numbers.tex").write_text(head + "".join(f"\\newcommand{{\\n{word(k)}}}{{{tex(v)}}}\n" for k, v in n.items()))
    (folder / "captions.tex").write_text(head + "".join(f"\\newcommand{{\\figtitle{word(k)}}}{{{tex(t)}}}\n\\newcommand{{\\figtext{word(k)}}}{{{tex(c)}}}\n" for k, (t, c) in made.items()))
    print(len(made), "captions and", len(n), "numbers written")
    return n


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False))
