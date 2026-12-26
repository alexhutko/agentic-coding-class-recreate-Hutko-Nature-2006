"""Write the pages of the repository, with every number taken from the result files.

  python3 programs/pages.py

Makes README.md, RESULTS.md, METHODS.md, DATA.md, TIMELINE.md, REFERENCES.md, DIFFERENCES.md and the four pages in
differences/. To change a text, change it here and run the program again. The status block of README.md is left as it is:
scripts/status.py writes it. Working_Decisions.md, Open_questions.md and HANDOFF.md are written by hand.
"""
from collections import Counter
import csv
import json
import re

import numpy as np

import captions
import captions_region
import make_traces as MT
from style import HERE

READ = lambda name: json.loads((HERE / "data" / name).read_text())
TABLE = lambda name: list(csv.DictReader(open(HERE / "data" / name)))
END = "\n\n[Landing page](README.md) \u00b7 [Decisions](Working_Decisions.md) \u00b7 [Open questions](Open_questions.md) \u00b7 [References](REFERENCES.md)\n"
PAPER = "[Hutko et al. (2006)](https://doi.org/10.1038/nature04757)"
LAY, AVANTS, THOMAS = "[Lay et al. (2004)](https://doi.org/10.1029/2004GL020300)", "[Avants et al. (2006)](https://doi.org/10.1029/2004JB003270)", "[Thomas et al. (2004)](https://doi.org/10.1029/2004JB003013)"


def wall(seconds):
    return f"{seconds:.0f} s" if seconds < 90 else f"{seconds / 60:.0f} min" if seconds < 5400 else f"{seconds / 3600:.1f} h"


def runs():
    """The last complete run of every step: {label: (seconds, CPU-seconds, GB)}.

    Of a download the longest run counts: later ones only find that everything is on disk.
    """
    out = {}
    for r in csv.DictReader(open(HERE / "logs/runs.csv")):
        label, seconds = r["label"], float(r["wall_seconds"])
        if r["exit_code"] == "0" and not (label.startswith("download") and label in out and out[label][0] > seconds):
            out[label] = seconds, float(r["cpu_seconds"]), float(r["peak_memory_gb"])
    return out


def numbers():
    n = captions.numbers()
    rows, plan = TABLE("traces_expanded.csv"), TABLE("pairs_all.csv")
    events = {e["id"]: e for e in READ("events.json")}
    used = [r for r in rows if r["used"] == "1"]
    n["bigWanted"], n["bigReceived"], n["bigUsed"] = f"{len(rows):,}", f"{sum(r['reason'] != 'no record' for r in rows):,}", f"{len(used):,}"
    n["bigEvents"], n["bigWantedEvents"] = str(len({r["event"] for r in used})), str(len({r["event"] for r in rows}))
    n["reasons"] = Counter(r["reason"] for r in rows if r["used"] == "0")
    n["bigFirst"] = f"{sum(r['passes_first'] == '1' for r in rows):,}"             # seismograms that pass with the first wavelets alone
    n["usedFirst"] = sum(r["passes_first"] == "1" for r in TABLE("traces_original.csv"))
    n["reading"] = json.loads((HERE / "data/reading.json").read_text())
    n["readingRecords"], n["readingFirst"], n["readingChosen"] = (n["reading"][k] for k in ("records", "first", "chosen"))
    new = [r for r in used if not events[r["event"]]["original"]]
    n["newestYear"] = max(events[r["event"]]["time"][:4] for r in new)
    n["stationsBig"] = f"{len({r['station'] for r in used}):,}"
    size = READ("step_height.json")
    paper, newer = list(size["sets"])[0], list(size["sets"])[-1]
    for key, name in (("p", paper), ("q", newer)):
        d = size["sets"][name]
        for side in ("south", "north"):
            n[f"{key}_{side}_n"] = f"{d[side]['seismograms']:,}"
            for ref in ("S", "ScS"):
                n[f"{key}_{side}_{ref}"] = f"{d[side][ref]['height']:.0f}"
                if ref in d[side]["true"]:
                    q = d[side]["true"][ref]
                    n[f"{key}_{side}_{ref}_true"], n[f"{key}_{side}_{ref}_range"] = f"{q['height']}", f"{q['low']} to {q['high']}"
        for ref, v in d["step"].items():
            n[f"{key}_step_{ref}"] = f"{v:.0f}"
        span = lambda values: " to ".join(f"{v:.0f}" for v in sorted(values))                    # both reference phases, the smaller value first
        n[f"{key}_step_span"] = span(d["step"].values())
        for side in ("south", "north"):
            n[f"{key}_{side}_span"] = span(q["height"] for q in d[side]["true"].values())
        both = [abs(d[side]["true"]["S"]["height"] - d[side]["true"]["ScS"]["height"]) for side in ("south", "north") if len(d[side]["true"]) == 2]
        n[f"{key}_agree"] = f"{max(both):.0f}" if both else ""          # km: largest difference between the reference phases after the correction
    n["scsSouth"], n["scsNorth"] = (f"{abs(size['sets'][newer][s]['scs_minus_s']):.1f}" for s in ("south", "north"))
    places = TABLE("reflector_heights.csv")
    n["places"], n["foundScS"], n["foundS"] = len(places), sum(r["ScS_found"] == "True" for r in places), sum(r["S_found"] == "True" for r in places)
    for key, name in (("cocos", "Cocos\u2013Caribbean"), ("alaska", "North Pacific\u2013Alaska"), ("central", "Central Pacific"), ("japan", "Northern Japan")):
        here = [r for r in places if r["region"] == name]
        n[f"{key}_places"] = str(len(here))
        for ref in ("S", "ScS"):
            found = [float(r[f"{ref}_height"]) for r in here if r[f"{ref}_found"] == "True"]
            n[f"{key}_found_{ref}"] = str(len(found))
            n[f"{key}_height_{ref}"] = f"{np.median(found):.0f}" if len(found) >= 5 else "\u2013"
    n["tailChange"] = f"{max(abs(d['north'][ref]['height'] - d['south'][ref]['height'] - d['north']['clear_of_s'][ref] + d['south']['clear_of_s'][ref]) for d in size['sets'].values() for ref in ('S', 'ScS')):.0f}"
    # The paper: a step of 100 km needs 700 K if temperature alone causes it. The step grows in proportion to the temperature difference.
    steps = sorted(float(n[k]) for k in ("q_step_S", "q_step_ScS"))
    n["kelvinLow"], n["kelvinHigh"] = (str(int(50 * round(7 * s / 50))) for s in steps)
    slope = READ("slope_test.json")
    for kind in ("level", "tilted"):
        fits = {int(w): x["misfit"] for w, x in slope[kind]["models"].items()}
        low, high = slope[kind]["range_95_km"]
        n[f"{kind}Range"], n[f"{kind}Sharp"], n[f"{kind}Best"] = f"{low:.0f} to {high:.0f}", f"{fits[0]:.1f}", f"{min(fits.values()):.1f}"
    n["bestWidth"] = min(slope["tilted"]["models"], key=lambda w: slope["tilted"]["models"][w]["misfit"])
    for high, name in (("60", "Sixty"), ("80", "Eighty"), ("100", "Hundred")):
        n["within" + name] = f"{slope['abrupt']['models'][high]['misfit']:.1f}"          # misfit of a rise by at least this height (km) within 100 km
    n["slopeUsed"] = f"{slope['total']:,}"
    n["checkDifference"] = f"{abs(slope['check']['finite differences'] - slope['check']['sums']):.1f}"
    n["checkHeight"] = f"{slope['check']['largest difference in height (km)']:.0f}"
    if slope["tilted"]["range_95_km"][0] != 100 or slope["tilted"]["range_95_km"][1] < 300 or slope["level"]["range_95_km"][0] < 200:
        print("!! the test of slopes gives something else now: change its texts in pages.py, summary.tex, report.tex, Open_questions.md, Working_Decisions.md and HANDOFF.md")
    bins = READ("central_bins.json")
    signed = lambda x: f"{x:.2f}".replace("-", "\u2212").replace("\u22120.00", "0.00")
    for k, q in bins.items():
        n[f"bin{k}Published"], n[f"bin{k}Seen"], n[f"bin{k}Near"] = str(q["published_km"]), str(q["published_seen_in_prem_km"]), f"{q['peak_near_km'] or 0:.0f}"
        n[f"bin{k}Late"], n[f"bin{k}Clear"] = signed(q["expected_late"][0]), signed(q["expected_clear"][0])
    n["binNear"] = ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")[sum(q["peak_near_km"] is not None for q in bins.values())]
    n["binChance"] = f"{sum(q['chance_of_a_near_peak'] for q in bins.values()):.0f}"
    if any(bins[k]["expected_clear"][1] > 0 or bins[k]["peak_near_km"] for k in "DG") or not bins["H"]["peak_near_km"]:
        print("!! bins D, G or H give something else now: change the texts in pages.py, summary.tex, report.tex, Open_questions.md and Working_Decisions.md")
    n["area"] = READ("newer_area.json")
    n["both"] = READ("newer_section.json")
    n["modern"] = f"{captions_region.facts('modern')['n']}"
    n["modernEvents"] = str(captions_region.facts("modern")["earthquakes"])
    return n


def write(name, text):
    text = re.sub(r"\n{3,}", "\n\n", text.strip() + "\n")
    path = HERE / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(text)
    print("page ready:", name)


def readme(n, t):
    old = (HERE / "README.md").read_text() if (HERE / "README.md").is_file() else ""
    block = re.search(r"<!-- status start -->.*<!-- status end -->", old, re.S)
    block = block.group(0) if block else "<!-- status start -->\n<!-- status end -->"
    write("README.md", f"""# The step in the D\u2033 reflector beneath the Cocos plate, made again from public records

{block}

Limits for CPUs, memory, disk and AI cost: [USAGE_CAP.txt](USAGE_CAP.txt). The investigator can change them at any time.

## What this is

{PAPER} stacked 270 seismograms of South American earthquakes and found that a reflector near the base of the mantle steps by 100 km beneath the Cocos plate. A folded slab lying on the core would explain the step. This project makes the study again from public seismograms, figure by figure, with new Python programs. Then it repeats the study with {n['bigWantedEvents']} earthquakes since 1991 and all sites of USArray, in the same region and in new ones. The authors' programs and data files were not used.

## Result

**The step is confirmed, with the paper's earthquakes and with newer ones that the paper did not have.**

![Cross-sections through the new image of the paper's data set](figures/original/figure2.png)

*Images of the core\u2013mantle boundary region along lines A\u2013A\u2032 and B\u2013B\u2032 of the paper, from {n['used']} of its 270 seismograms. Red and yellow: positive reflections. Dashed boxes: reflector heights printed in the paper. [All figures of the paper, made again](figures/original/README.md)*

| Height of the reflector above the core | Southeast | Northwest | Step |
|---|---|---|---|
| Printed image (Figure 2a), middle of the bright bands | {n['bandPaperSoutheast']} km | {n['bandPaperNorthwest']} km | {n['bandStepPaper']} km |
| New image, same earthquakes, measured in the same way | {n['bandNewSoutheast']} km | {n['bandNewNorthwest']} km | **{n['bandStepNew']} km** |
| Newer earthquakes only ({n['q_south_n']} and {n['q_north_n']} seismograms), corrected for the velocity in D\u2033, S as reference | {n['q_south_S_true']} km | {n['q_north_S_true']} km | **{n['q_step_S']} km** |
| The same, ScS as reference | {n['q_south_ScS_true']} km | {n['q_north_ScS_true']} km | **{n['q_step_ScS']} km** |

- **The width of the step is open.** A rise over {n['tiltedRange']} km fits the newer records. The paper gave less than about 100 km. [Test](figures/expanded/slope.png)
- **New regions.** The reflector also shows from the Cocos plate to the Caribbean, from the North Pacific to Alaska, and beneath northern Japan. Beneath the central Pacific it is weak. [Map](figures/expanded/heights.png)

[More results](RESULTS.md) \u00b7 [What is uncertain](Open_questions.md)

## To do this \u2192 open this

| To do this | Open this |
|---|---|
| Read a short paper about the results | [summary/summary.pdf](summary/summary.pdf) |
| See every figure of the 2006 paper, made again | [Original data set](figures/original/README.md) \u00b7 [all records since 1991, same region](figures/modern/README.md) |
| See new regions of the core\u2013mantle boundary | [Expanded data set](figures/expanded/README.md) |
| Check, figure by figure, what agrees with the paper | [Figure-by-figure record](Figure_record.md) |
| Look at the seismograms of every earthquake | Data supplements: [original](supplements/data_original.pdf) \u00b7 [same region](supplements/data_modern.pdf) \u00b7 [expanded](supplements/data_expanded.pdf) |
| Learn how it works: equations, settings, assumptions, checks | [Methods](METHODS.md) |
| Find out which earthquakes and stations were used, and which are missing | [Data](DATA.md) |
| See what changed since the first attempt | [Version 1 and version 2](DIFFERENCES.md) |
| See the results of version 1 (Codex, October 2026), which did not confirm the step | [All its figures](version1/README.md) \u00b7 [its report](version1/report/report.pdf) |
| Run it | [Below](#run-it) |
| Know how long each step takes | [Timeline](TIMELINE.md) |
| Read everything in one document | [report/report.pdf](report/report.pdf) |
| Follow the decisions, or continue the work | [Decisions](Working_Decisions.md) \u00b7 [Open questions](Open_questions.md) \u00b7 [Handoff](HANDOFF.md) |
| See what the AI work cost, in dollars, tokens and power | [usage.pdf](usage.pdf) |
| Look up a reference | [References](REFERENCES.md) |

## Time

**One new earthquake takes about half an hour, most of it waiting for the waves.** ScS has been recorded everywhere about 25 minutes after the origin time. The download then takes {t['smallDownload']} for 20 stations and {t['bigDownload']} for 700. Processing takes {t['bigProcess']}, and a new image with its figures {t['image']}. Some stations send their records only hours or days later.

The whole project: {t['downloadAll']} to download, then {t['rest']} for everything else. [Timeline](TIMELINE.md)

## Run it

```
bash scripts/setup.sh      # once: Python packages and LaTeX, inside this folder's parent
bash rebuild.sh            # everything: records, seismograms, tests, figures, pages, PDF files
```

The download needs a free EarthScope account. **The user must add their own login**: a file `~/.earthscope_credentials` with the two lines `username=...` and `password=...`. NCEDC and SCEDC need no account. `bash rebuild.sh figures` starts at a later step, and records that are on disk are not asked for again.

## Who did what

Programs, figures and text of version 2: Claude Opus 5.6 (Anthropic), December 2026. Direction, decisions and review: Alexander R. Hutko, first author of the 2006 paper. Version 1 was made by Codex (OpenAI) in October 2026 and is kept in [version1](version1/README.md).

Records: EarthScope Data Services, the Northern California Earthquake Data Center and the Southern California Earthquake Data Center. Earthquakes: U.S. Geological Survey and the Global CMT project. [Networks and credits](DATA.md#credits)
""")


def results(n, t):
    test = {r["name"]: r for r in READ("test_image.json")}
    write("RESULTS.md", f"""# Results

The method and its sources are described in [Methods](METHODS.md). "The paper" is {PAPER}. Heights are above the core\u2013mantle boundary.

## 1. The paper's data set gives the paper's image

The printed map has 272 station symbols for the paper's 270 seismograms. {n['pairs']} of them could be named, and {n['used']} seismograms pass the checks. Both reflectors appear in the printed places. The correlation with the printed cross-sections is {n['correlationTwoA']} (A\u2013A\u2032) and {n['correlationTwoB']} (B\u2013B\u2032).

![Version 1 and version 2](figures/compare/images_original.png)

*Upper row: version 1. Lower row: version 2. Compare with Figure 2a of the paper. [Full caption](figures/compare/README.md)*

Every figure of the paper: [Figure-by-figure record](Figure_record.md).

## 2. The step does not depend on the processing choices

| Reference phase | Below the South earthquakes | Below the Central earthquakes | Step (95% range) | Step for other choices |
|---|---|---|---|---|
| S | {n['heightSouthS']} km | {n['heightCentralS']} km | **{n['stepS']} km** ({n['stepRangeS']}) | {n['stepsS']} km |
| ScS | {n['heightSouthScS']} km | {n['heightCentralScS']} km | **{n['stepScS']} km** ({n['stepRangeScS']}) | {n['stepsScS']} km |

![The step for all choices](figures/compare/step_choices.png)

## 3. Newer earthquakes show the same step

Earthquakes that the paper did not use give {n['q_south_n']} seismograms south of 5\u00b0N and {n['q_north_n']} north of it, between 92\u00b0 and 88\u00b0W. Their stacks for flat reflectors have peaks at {n['q_south_S']} and {n['q_north_S']} km with S as reference, and at {n['q_south_ScS']} and {n['q_north_ScS']} km with ScS.

The two reference phases disagree because PREM is not the true velocity: ScS comes {n['scsSouth']} s (south) and {n['scsNorth']} s (north) earlier after S than in PREM. Synthetic seismograms for layered models with these times show how far each height is off. After this correction the reflector lies at {n['q_south_span']} km in the south and at {n['q_north_span']} km in the north. **The step is {n['q_step_span']} km.**

A weak band follows S by 3 to 5 s at all distances. It is the end of the source pulse. Without it, and with only the readings at least 6 s after S, the step changes by no more than {n['tailChange']} km.

![From apparent to true heights](figures/expanded/step_size.png)

*[Full caption](figures/expanded/README.md)*

## 4. The width of the step is still open

**The newer records allow a wide rise.** Reflections were calculated for boundaries that rise over different widths, at the real earthquakes and stations, and measured like the data. If the boundary is level on both sides, a rise over {n['levelRange']} km fits best (misfit {n['levelBest']}, for an abrupt step {n['levelSharp']}). If each side may also tilt, widths of {n['tiltedRange']} km fit (misfit {n['tiltedBest']} at best, for {n['bestWidth']} km). A rise within 100 km, the limit in the paper's supplement, then fits well only if it is lower than in the paper: the misfit is {n['withinSixty']} for a rise of 60 km, {n['withinEighty']} for 80 km and {n['withinHundred']} for 100 km. The rest of the difference in height would be a slope. The rise is in the same place as the step of the paper.

The measured height jumps within 1° of latitude in every case. The strong southern reflection hides the slope: the highest peak changes from one side to the other. The test is simple. It leaves out noise, bends of the edge and the wave that turns below the boundary, so it does not rule out the step of the paper.

![Heights and strengths against latitude, observed and calculated](figures/expanded/slope.png)

*[Full caption](figures/expanded/README.md)*

## 5. All records in the paper's region

{n['modern']} seismograms of {n['modernEvents']} earthquakes since 1991 reflect inside the paper's imaging grid. They spread over a much larger part of it than the paper's 270, so each point is imaged only from seismograms that can reflect near it.

![Images of the paper's region from all records](figures/modern/figure2_near.png)

*[All figures of the paper from this data set](figures/modern/README.md)*

## 6. New regions

{n['bigUsed']} seismograms from {n['bigEvents']} earthquakes pass the checks. They sample the core\u2013mantle boundary from Japan and the southwest Pacific to the Caribbean. The table counts places with at least 30 seismograms from at least three earthquakes that reflect within 2.5\u00b0. Heights are read with PREM and not corrected.

| Region | Places | With a reflector: S / ScS as reference | Median height: S / ScS |
|---|---|---|---|
| Cocos plate to the Caribbean | {n['cocos_places']} | {n['cocos_found_S']} / {n['cocos_found_ScS']} | {n['cocos_height_S']} / {n['cocos_height_ScS']} km |
| North Pacific to Alaska | {n['alaska_places']} | {n['alaska_found_S']} / {n['alaska_found_ScS']} | {n['alaska_height_S']} / {n['alaska_height_ScS']} km |
| Northern Japan | {n['japan_places']} | {n['japan_found_S']} / {n['japan_found_ScS']} | {n['japan_height_S']} / {n['japan_height_ScS']} km |
| Central Pacific | {n['central_places']} | {n['central_found_S']} / {n['central_found_ScS']} | {n['central_height_S']} / {n['central_height_ScS']} km |

**Comparison with earlier studies.** Beneath Alaska, [Young & Lay (1990)](https://doi.org/10.1029/JB095iB11p17385) placed the reflector 243 km above the core, close to the heights found here. Beneath the central Pacific, {AVANTS} found a strong reflector in the southwest of their region, {n['binDPublished']} and {n['binGPublished']} km above the core in their bins D and G. The new records do not confirm it. In stacks with PREM their models should appear at {n['binDSeen']} and {n['binGSeen']} km. The readings there that come at least 6 s after S average {n['binDLate']} and {n['binGLate']} of ScS, and nothing is left when the end of the S pulse is taken off ({n['binDClear']} and {n['binGClear']}, both within their errors of zero). The weak reflector of bin H does appear, at {n['binHNear']} km (expected: {n['binHSeen']} km). In all, {n['binNear']} of the nine bins have a peak within 30 km of the expected height; chance alone would give about {n['binChance']}.

![The nine bins of Avants et al. (2006) with the new records](figures/expanded/central.png)


![Height of the reflector](figures/expanded/heights.png)

*[All figures of the expanded data set](figures/expanded/README.md)*

## What needs care

[Open questions](Open_questions.md) lists what is uncertain. The main points: the heights depend on the velocity in D\u2033, the width of the step is not known, and automatic checks replace the authors' judgment by eye.
""" + END)


def methods(n, t):
    write("METHODS.md", f"""# Methods

**Sources.** The method is that of {PAPER}: Kirchhoff migration of deconvolved SH seismograms. The seismograms are prepared as in {LAY} and {AVANTS}, on which that paper builds. All programs were written anew in Python from the printed descriptions, with [ObsPy](https://doi.org/10.1088/1749-4699/8/1/014003) (Krischer et al., 2015) for reading records. Settings that no paper prints were inferred by comparison with printed figures. Those figures were used for the comparison only, never as data.

## 1. From a record to a deconvolved seismogram

| Step | What is done | Program |
|---|---|---|
| 1 | Remove the instrument response: ground displacement. High-pass (two-pass Butterworth, two poles) | [process.py](programs/process.py) |
| 2 | Undo shear-wave splitting below the station, with published fast directions and delay times ([IRIS DMC, 2012](https://doi.org/10.17611/DP/SWS.1)) | [splitting.py](programs/splitting.py) |
| 3 | Rotate to SH, with S positive | process.py |
| 4 | Make the source wavelet: align the clearest ScS arrivals of the earthquake (ten at most), average them, crop the average to one positive pulse | process.py |
| 5 | Divide the spectrum by that of the wavelet, with a water level; low-pass | process.py |
| 6 | Set the level ahead of S to zero, scale to the S peak | [make_traces.py](programs/make_traces.py) |
| 7 | Check the seismogram: noise and ringing ahead of S, width of S, height of ScS, level and ringing after ScS | make_traces.py |
| 8 | Read the ScS times again, now from the deconvolved seismograms, and repeat steps 4 to 7 with five sets of clear arrivals: the ten, five and three clearest, the next ten, and the ten after these. Keep the wavelet with which most seismograms pass the checks | make_traces.py |

$$D(f)=\\frac{{U(f)\\,W^*(f)}}{{\\max\\left(|W(f)|^2,\\;c\\,|W|^2_{{\\max}}\\right)}}\\;\\frac{{1}}{{1+(f/f_c)^4}}$$

$U$: spectrum of the SH displacement. $W$: spectrum of the wavelet, with the same high-pass. $c$: water level. $f_c$: corner of the low-pass. No check looks at the time between S and ScS, where a D\u2033 reflection would arrive.

**Why ScS is read twice.** In the records ScS is a broad pulse near the end of S, and in some earthquakes its first time is 3 to 4 s wrong. After the first deconvolution it is a spike. In the example below {n['readingChosen']} of {n['readingRecords']} seismograms pass instead of {n['readingFirst']}. In the whole expanded data set {n['bigUsed']} pass instead of {n['bigFirst']}. In the paper's own data set it makes almost no difference ({n['used']} instead of {n['usedFirst']}).

![One earthquake with its first and its chosen wavelet](figures/expanded/reading.png)

*The {n['reading']['place']} earthquake of {n['reading']['date']} (M{n['reading']['magnitude']:.1f}), one line per seismogram. Dots: ScS times read from the records (a) and from the deconvolved seismograms (b).*

## 2. From seismograms to an image

Every point $x$ of a grid above the core is treated as a scatterer. Each seismogram $d_k$ is read at the time at which a wave scattered at $x$ would arrive, and the readings are added:

$$A(x)=\\frac{{N(x)}}{{N_{{\\max}}}}\\sum_k d_k\\left(t_k+T_{{source\\to x}}+T_{{x\\to station}}-T_k\\right)$$

$N$ is the number of seismograms that contribute at the point, and $N_{{\\max}}$ the largest number in the image: the paper weights its sums "according to the hitcount". $t_k$ is the observed time of the reference phase (S or ScS), and $T_k$ its time in PREM ([Dziewonski & Anderson, 1981](https://doi.org/10.1016/0031-9201\\(81\\)90046-7)). S, sS and SS, and for some images ScS, are removed first with a taper of 4 s. A reading in a removed part is not counted. Program: [migrate.py](programs/migrate.py).

For the newer and wider data sets, a seismogram counts only at points where the scattered wave arrives at most 3 s after a mirror reflection from the same depth. Otherwise, seismograms that reflect far away would blur the image.

**Stacks for flat reflectors.** Seismograms with nearby reflection points are read at the time of a mirror reflection from each height and averaged, as in the double-array stacks of the paper. On the map of heights, a place needs 30 seismograms from at least three earthquakes. A reflector counts there only when 95% of the resamplings give the same height within 30 km, when the stack falls below 70% of its peak on both sides, and when the readings at least 6 s after S, with the end of the S pulse taken off, give the same height and at least half of the strength. Uncertainties are 95% ranges of random resamplings of the seismograms.

## 3. Settings

| Setting | Value | From |
|---|---|---|
| Earthquakes | M 6.0\u20137.2, depth 218\u2013610 km, distance 65\u201385\u00b0 | printed in the paper |
| Low-pass | {n['lowpass']} Hz | printed |
| High-pass | lowest of {n['corners']} Hz that passes the checks | papers: 0.005\u20130.02 Hz. Chosen with the [test of the recipes](figures/compare/recipe.png) |
| Water level $c$ | {n['water']} of the peak power | papers: 0.0001\u20130.01. Chosen with the same test |
| Wavelet | 3\u201310 ScS arrivals, averaged, then cropped; the set with which most seismograms pass | printed in Lay et al. (2004) and Avants et al. (2006) |
| Grid | 0.2\u00b0 by 0.2\u00b0 by 10 km, 6\u00b0S\u201320\u00b0N, 103\u201377\u00b0W, depth 2,310\u20132,910 km | printed |
| Legs of a scattered path | at most 45\u00b0, the same for all heights | printed; how it is measured was inferred from the printed [counts of seismograms](figures/compare/hit_counts.png) |
| Parts removed around S, sS, SS (and ScS) | zero within {n['muteFlat']} s, full again at {n['muteEnd']} s | printed: "symmetric 4 s tapers"; the shape was inferred from the same counts |
| SH radiation of S and ScS | at least 0.45 of the largest | printed: 0.6. With Global CMT tensors the paper's own pairs reach down to 0.46 |
| Checks | noise ahead of S below {MT.LIMITS['noise']} (rms), ringing below {MT.LIMITS['ringing']}, S narrower than {MT.LIMITS['s_width']} s, ScS above {MT.LIMITS['scs_height']} and {MT.LIMITS['scs_snr']} times the noise, drift below {MT.LIMITS['drift']}, ringing after ScS below {MT.LIMITS['coda']} (S peak = 1) | replaces the authors' judgment by eye |

## 4. Other calculations

- **Travel times** ([travel_times.py](programs/travel_times.py)): the mantle is cut into 5 km shells with exact formulas for time and distance in each.
- **Tomography** ([tomography.py](programs/tomography.py)): times along PREM rays are corrected with the models UT ([Grand, 2002](https://doi.org/10.1098/rsta.2002.1077)), CIT ([Ritsema & van Heijst, 2000](https://pubmed.ncbi.nlm.nih.gov/11077479/)) and UCB ([M\u00e9gnin & Romanowicz, 2000](https://doi.org/10.1046/j.1365-246X.2000.00298.x)), as in the paper.
- **Synthetic seismograms** ([wavefield.py](programs/wavefield.py)): SH waves in a slice through the mantle that is turned around the axis through the source, by finite differences. The paper used programs that are not public.
- **True heights** ([step_height.py](programs/step_height.py)): synthetic seismograms for layered models are stacked like the data. The models have the observed ScS\u2013S times.

## 5. Checks

| Check | Result |
|---|---|
| Sums over a boundary (test of slopes) against finite differences, for the same step | the peak changes sides within {n['checkDifference']}\u00b0 of distance; heights within {n['checkHeight']} km |
| Travel times against the TauP program ([Crotwell et al., 1999](https://doi.org/10.1785/gssrl.70.2.154)) | agree within 0.002 s |
| Count of seismograms at each image point against the printed count | rms difference {n['hitsOff']} of 270 |
| Five published seismograms | rms difference {n['misfitTwo']} of the S peak (version 1: {n['misfitOne']}) |
| Published cross-sections | correlation {n['correlationTwoA']} and {n['correlationTwoB']} (version 1: {n['correlationOneA']} and {n['correlationOneB']}) |
| Two point scatterers | found at the right place, smeared along the paths, [as in the paper](figures/original/supplementary6.png) |
| Synthetic ScS\u2013S times against PREM | agree within 0.25 s from 62\u00b0 to 88\u00b0 |
| Only readings at least 6 s after S, with the end of the S pulse taken off | the step changes by no more than {n['tailChange']} km |
| Synthetic seismograms of a 100 km step | the step is found, but [underestimated](figures/original/supplementary9.png), as in the paper |

## 6. Assumptions

- Velocities depend on depth only (PREM), except in the tomography test. Heights shift when the true velocity differs, so section 3 of [Results](RESULTS.md) corrects them.
- The scattered wave has the same shape as ScS, and all scatterers radiate equally in all directions.
- One splitting value per station holds for all directions.
- Reflections come from below the surface point halfway between earthquake and station, to within the Fresnel zone of several hundred kilometers.
""" + END)


def data_page(n, t):
    events = {e["id"]: e for e in READ("events.json")}
    rows = TABLE("traces_original.csv")
    lines = []
    for e in sorted((e for e in events.values() if e["original"]), key=lambda e: e["time"]):
        part = [r for r in rows if r["event"] == e["id"]]
        group = next(g for g, k in captions.GROUPS.items() if e["original"] in k)
        lines.append(f"| {e['time'][:10]} | {e['time'][11:19]} | {e['lat']:.2f} | {e['lon']:.2f} | {e['depth']:.0f} | {e['mag']:.1f} | {group} | {len(part)} | {sum(r['used'] == '1' for r in part)} |")
    lost = "\n".join(f"| {k} | {v:,} |" for k, v in n["reasons"].most_common())
    nets = Counter(r["station"].split(".")[0] for r in TABLE("traces_expanded.csv") if r["used"] == "1")
    write("DATA.md", f"""# Data

All records are public. They come from [EarthScope](https://www.earthscope.org), the [Northern California Earthquake Data Center](https://doi.org/10.7932/NCEDC) and the [Southern California Earthquake Data Center](https://doi.org/10.7909/C3WD3xH1). Earthquakes: [U.S. Geological Survey catalog](https://earthquake.usgs.gov/earthquakes/search/). Moment tensors: Global CMT project ([Dziewonski et al., 1981](https://doi.org/10.1029/JB086iB04p02825); [Ekstr\u00f6m et al., 2012](https://doi.org/10.1016/j.pepi.2012.04.002)). A free EarthScope account is needed for the download; the user must add their own login.

## The three data sets

| | Earthquakes | Seismograms wanted | Received | Pass the checks | Seismograms of each earthquake |
|---|---|---|---|---|---|
| **Original**: the paper's own | {n['earthquakes']} | {n['pairs']} (paper: 270) | {n['received']} | {n['used']} | [PDF](supplements/data_original.pdf) |
| **Same region**: all records since 1991 that reflect inside the paper's imaging grid | {n['modernEvents']} | part of the next line | | {n['modern']} | [PDF](supplements/data_modern.pdf) |
| **Expanded**: all of North America, earthquakes worldwide | {n['bigWantedEvents']} | {n['bigWanted']} | {n['bigReceived']} | {n['bigUsed']} | [PDF](supplements/data_expanded.pdf) |

All three use the ranges printed in the paper: M 6.0\u20137.2, depth 218\u2013610 km, distance 65\u201385\u00b0. (The catalog of today gives some of the paper's own earthquakes magnitudes from 5.7 to 7.3.)

## How the paper's data set was recovered

The paper does not list its seismograms. They were recovered from its Figure 1:

1. The symbols of the figure are drawn one earthquake at a time: first the stations, then the star. The order gives the stations of each earthquake. There are 272 symbols, two more than the 270 seismograms counted in the paper's supplement.
2. The places of the stars were matched with the earthquake catalog, and those of the triangles with the station lists of the data centers. A station must have been running on that day. 266 symbols got a name; six are hidden under others.
3. Two checks: all 15 earthquakes are in Table 2 of {THOMAS}, where the year of one (30 August 1999) is a misprint for 1998. And the [number of seismograms at each image point](figures/compare/hit_counts.png) agrees with the printed one within {n['hitsOff']} of 270.

![Stations and earthquakes recovered by each version](figures/compare/data_original.png)

| Date | Time (UTC) | Latitude | Longitude | Depth (km) | M | Group | Recovered | Used |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(lines)}

Groups are those of the paper's Supplementary Figure 2. It has 54, 180 and 36 seismograms for South, Central and North; {n['south']}, {n['central']} and {n['north']} are used here.

## Expanded data set: why seismograms are missing

| Reason | Seismograms |
|---|---|
{lost}

"No record": the data centers answered without this record. Stations closer together than 0.3\u00b0 are represented by one of them.

## Tables

- [data/events.json](data/events.json): earthquakes with place, time, depth, magnitude and moment tensor.
- [data/pairs_original.csv](data/pairs_original.csv), [data/pairs_all.csv](data/pairs_all.csv): earthquake\u2013station pairs with distance, azimuth, PREM times and SH radiation.
- [data/traces_original.csv](data/traces_original.csv), [data/traces_expanded.csv](data/traces_expanded.csv): one line per pair with the quality numbers, and the reason when a seismogram is left out.
- [data/reflector_heights.csv](data/reflector_heights.csv): height of the reflector at every place of the expanded data set, with its range.

## Credits

Networks with the most seismograms used: {', '.join(f"{k} ({v:,})" for k, v in nets.most_common(12))}. Their references are in [References](REFERENCES.md#networks). Coastlines: Natural Earth.
""" + END)


def last_rebuild():
    """One sentence on the last run of rebuild.sh, or nothing."""
    path = HERE / "logs/rebuilds.csv"
    if not path.is_file():
        return ""
    r = list(csv.DictReader(open(path)))[-1]
    first = "all steps, with every record already on disk" if r["first_step"] == "records" else f"from the step \u201c{r['first_step']}\u201d on"
    return f"**Last run of the whole procedure** (`bash rebuild.sh`, {first}): {r['end_utc'].replace('T', ' ')} UTC, {wall(float(r['seconds']))}, {r['outcome']}."


def timeline(n, t):
    use = runs()
    steps = (("Earthquake list and station pairs", ("earthquake list", "station pairs")), ("Download of all records", ("download, all",)), ("Seismograms of the original data set", ("seismograms, original",)),
             ("Tests of the processing choices", ("test of choices, step", "test of choices, noise")), ("Synthetic seismograms, 20 models", tuple(k for k in use if k.startswith("synthetic seismograms ") or k.startswith("layered model"))),
             ("Seismograms of the expanded data set", ("seismograms, expanded",)), ("Step heights", ("step heights",)),
             ("Figures of the original data set", ("figures, original", "figures, comparison")), ("Figures of the same region, all records", ("figures, modern", "figures, modern, four models")), ("Figures of the expanded data set", ("figures, expanded", "figures, newer earthquakes")),
             ("Data supplements", ("supplement, original", "supplement, modern", "supplement, expanded")))
    lines = []
    for title, labels in steps:
        got = [use[k] for k in labels if k in use]
        if got:
            lines.append(f"| {title} | {wall(sum(g[0] for g in got))} | {sum(g[1] for g in got) / 60:.0f} min | {max(g[2] for g in got):.1f} GB |")
    write("TIMELINE.md", f"""# Timeline

## One new earthquake

| Step | Time |
|---|---|
| The waves travel: S and ScS arrive 18 to 22 minutes after the origin time, and the record runs 160 s longer | 25 min |
| The records reach the data centers | minutes for most stations, hours or days for some |
| Download, 20 stations (as in 1993) | {t['smallDownload']} |
| Download, 700 stations (as in 2011) | {t['bigDownload']} |
| Processing of 700 stations | {t['bigProcess']} |
| New image of the region and its figures | {t['image']} |

The magnitude does not matter for the time. The number of stations does.

## The whole project

Measured on a shared computer with 96 CPUs, of which this project uses at most 48. Every step runs at the lowest priority.

{last_rebuild()}

| Step | Time | CPU time | Memory, largest |
|---|---|---|---|
{chr(10).join(lines)}

Steps in one line partly run at the same time, so their times do not add up. The download is the slow step: EarthScope sends about {t['rate']} seismograms per minute. Everything after it takes {t['rest']}. Every run is in [logs/runs.csv](logs/runs.csv): start, seconds, CPU-seconds, memory and exit code.
""" + END)


def differences(n, t):
    write("DIFFERENCES.md", f"""# Version 1 and version 2: what changed, and why

{PAPER} found a step of 100 km in a reflector near the base of the mantle. **Version 1** (Codex, October 2026) tried to repeat this and did not find the step. **Version 2** (Claude, December 2026) started again from the paper and found it. Nothing of version 1 was taken over without a check. [Version 1 is kept, with its figures](version1/README.md).

![Version 1 above, version 2 below](figures/compare/images_original.png)

*The same two cross-sections in version 1 (upper row) and version 2 (lower row). Dashed boxes: the reflectors printed in the paper.*

| | The paper | Version 1 | Version 2 | Details |
|---|---|---|---|---|
| **Step in the reflector** | 100 km | not found | {n['stepS']} km (S as reference), {n['stepScS']} km (ScS) | [Images](differences/4_images.md) |
| Original data set | 15 earthquakes, 270 seismograms | 9 earthquakes, 80 seismograms | 15 earthquakes, {n['pairs']} recovered, {n['used']} used | [Data sets](differences/1_data_sets.md) |
| Newer data | \u2013 | {n['area']['Version 1']['earthquakes']} earthquakes of South America, stations west of 105\u00b0W, {n['area']['Version 1']['seismograms']} seismograms | {n['area']['Version 2']['earthquakes']} earthquakes around the Pacific, all of North America, {n['area']['Version 2']['seismograms']:,} seismograms | [Data sets](differences/1_data_sets.md) |
| Source wavelet | average of 3\u201310 clear ScS arrivals | largest peak near the expected ScS, often the tail of S | as in the papers | [Processing](differences/2_processing.md) |
| Water level | not printed | 0.0001 of the peak power | {n['water']}, from the test against printed figures | [Processing](differences/2_processing.md) |
| Splitting correction | yes | no | yes | [Processing](differences/2_processing.md) |
| Misfit to five published seismograms (S peak = 1) | \u2013 | {n['misfitOne']} | {n['misfitTwo']} | [Record sections](differences/3_record_sections.md) |
| Correlation with the published section A\u2013A\u2032 | \u2013 | {n['correlationOneA']} | {n['correlationTwoA']} | [Images](differences/4_images.md) |
| Figures of the paper | \u2013 | tomography, synthetic seismograms and slab sections missing | all attempted | [Figure record](Figure_record.md) |

## Why version 1 failed

One setting at a time was changed, on the same records:

![One change at a time](figures/compare/why_noisy.png)

1. **The source wavelet was wrong.** Version 1 took the largest peak near the expected time of ScS, and that was often the tail of S. Dividing by such a wavelet makes the seismograms ring. Replacing only the wavelet lowers the misfit from {n['misfitOne']} to {n['misfitOneWavelet']} and brings the northwest reflector back.
2. **The water level was low, but this was not the main cause.** Raising only the water level, from 0.0001 to 0.001 or even 0.03, does not bring the reflector back.
3. **Too few seismograms.** Version 1 used 80 of 270, from 9 of 15 earthquakes.
""" + END)

    old, new = n["area"]["Version 1"], n["area"]["Version 2"]
    back = END.replace("](", "](../")
    write("differences/1_data_sets.md", f"""# Differences 1: data sets

[Back to the overview](../DIFFERENCES.md)

## The paper's data set

![Stations and earthquakes of both versions](../figures/compare/data_original.png)

*Open symbols: stations and earthquakes read from the paper's Figure 1. Filled: what each version used.*

| | Version 1 | Version 2 |
|---|---|---|
| How the pairs were found | list of station names, guessed; every station of the list for every earthquake | read from the paper's Figure 1, where symbols are drawn earthquake by earthquake |
| Earthquakes with usable seismograms | 9 | {n['usedEarthquakes']} |
| Seismograms | 80 | {n['pairs']} recovered, {n['received']} received, {n['used']} used |
| Check | none | printed count of seismograms at each image point: rms difference {n['hitsOff']} of 270 |

![Count of seismograms along A\u2013A\u2032](../figures/compare/hit_counts.png)

*Black: printed in the paper. Blue: version 2. Orange: version 1.*

## Newer earthquakes

![Imaged area of both versions](../figures/compare/newer_area.png)

*Reflection points of ScS at the core\u2013mantle boundary. Box: imaging grid of the paper.*

| | Version 1 | Version 2 |
|---|---|---|
| Earthquakes | South America only: {old['earthquakes']} used | around the Pacific: {new['earthquakes']} used |
| Stations | 30\u201349\u00b0N, 105\u2013126\u00b0W, six networks. This leaves out most of USArray's path across the country | all permanent broadband stations of North America, with all of USArray's Transportable Array |
| Neighboring stations | at most one new station per network in each cell of 1\u00b0 | one per 0.3\u00b0 |
| Seismograms used | {old['seismograms']:,} | {new['seismograms']:,} |
| Cells of 2\u00b0 with a reflection point | {old['cells']} | {new['cells']} |
""" + back)

    write("differences/2_processing.md", f"""# Differences 2: algorithm, assumptions and settings

[Back to the overview](../DIFFERENCES.md) \u00b7 The method is that of {PAPER}, {LAY} and {AVANTS}. [Methods of version 2](../METHODS.md)

## Algorithm

| Step | Version 1 | Version 2 |
|---|---|---|
| Finding ScS | largest peak within 15 s of the expected time, 6 s or more after S | aligned over all stations of the earthquake; ScS is searched within 3 s of the PREM time plus one delay for the whole earthquake |
| Source wavelet | average of the ten records with the best signal-to-noise ratio, 8 s before to 14 s after the peak, cut at the zero crossings | 3 to 10 records where ScS stands clear of S, averaged, then cropped to one pulse above the line that joins its two low points. Of up to six such wavelets, the one with which most seismograms pass |
| Filter of the wavelet | none | the high-pass of the records |
| Level ahead of S | kept | set to zero |
| Splitting below the station | program written, but no values: never applied | published value of each station |
| Selection | signal-to-noise ratio of S and ScS at least 3, ScS correlates with the wavelet (0.65) | noise, ringing, width of S, height of ScS, level and ringing after ScS. None of them looks between S and ScS |
| Image value | sum divided by the largest count | sum weighted by the count, as the paper says: each sum is multiplied by the number of seismograms at the point, relative to the largest number in the image |
| Legs of scattered paths | up to 55\u00b0, upward rays only | at most 45\u00b0 at all heights, which gives the [printed number of seismograms](../figures/compare/hit_counts.png) at every point |
| Removed parts | zero within 2 s of S, sS and SS | zero within 3 s, full again at 4 s, from the same test |
| Newer data | every seismogram at every point | only near its reflection point (3 s) |

## Settings

| Setting | The papers | Version 1 | Version 2 |
|---|---|---|---|
| Water level (share of the peak power) | 0.0001 to 0.01 | 0.0001 | {n['water']} |
| High-pass | 0.005 to 0.02 Hz | 0.01 Hz, eight poles in all | {n['corners']} Hz, four poles in all |
| Low-pass | 0.3 Hz | 0.3 Hz, eight poles in all | 0.3 Hz, four poles in all |
| Samples per second | not printed | 5 | 10 |
| SH radiation, smallest | 0.6 | 0.6 | 0.45, because the paper's own pairs reach 0.46 with today's moment tensors |
| Distance | 65\u201385\u00b0 | 65\u201385\u00b0, on a sphere | 65\u201385\u00b0, with the flattening of the Earth, which gives the printed distances |

## How the settings of version 2 were chosen

![Test of the recipes](../figures/compare/recipe.png)

*Every row is one recipe. a, misfit to five published seismograms. b, misfit to the published cross-sections. c, seismograms that pass the checks. Printed figures were used for this comparison only.*

The water level alone was not the problem: with the recipe of version 1, values from 0.0001 to 0.03 all miss the reflector. [One change at a time](../figures/compare/why_noisy.png)

## Assumptions

| Assumption | Version 1 | Version 2 |
|---|---|---|
| Velocity model | PREM; no test with other models | PREM; tested with three tomography models, and heights corrected with synthetic seismograms |
| Delay of ScS | none beyond the search window | one per earthquake, up to 9 s (6 s for Tonga) |
| Meaning of "weighted by hitcount" | divided by the largest count | as printed: the sum times the count. The divisor is the largest count of each image, because stripes of the North earthquakes are about five times weaker in the paper's image of all earthquakes than in their own |
| Uncertainty | earthquakes resampled | seismograms resampled, 300 times |
""" + back)

    pick = ["section_1993-05-24", "section_1997-01-23", "section_1999-09-15"]
    made = captions.captions(n)
    show = "\n".join(f"### {made[k][0].removeprefix('Record section of the earthquake of ').rstrip('.')}\n\n![Record section](../figures/compare/{k}.png)\n" for k in pick)
    write("differences/3_record_sections.md", f"""# Differences 3: the same earthquakes, processed by both versions

[Back to the overview](../DIFFERENCES.md) \u00b7 The way the seismograms are prepared follows {LAY} and {AVANTS}. Every line is scaled to its S peak, and S is at time zero. Black ticks or dashed lines: ScS expected in PREM.

## Against the published seismograms

![Published seismograms and both versions](../figures/compare/published_wiggles.png)

*Black: printed in the papers. Orange: recipe of version 1. Blue: version 2.*

## Newer earthquakes

![Two newer earthquakes in both versions](../figures/compare/newer_sections.png)

*Every row is one seismogram. For the M7.0 earthquake of 1 January 2011, version 1 kept 7 seismograms, and they ring from one end to the other. Version 2 has hundreds, quiet ahead of S.*

### 2005-03-21, M6.9, Argentina: the {n['both']['both']} stations that both versions used

![Record section](../figures/compare/newer_section.png)

*Version 1 used {n['both']['old']} seismograms of this earthquake, version 2 uses {n['both']['new']}.*

## Earthquakes of the paper

{show}
Empty rows: stations used by one version only. [Full captions](../figures/compare/README.md) \u00b7 [All seismograms of version 2](../supplements/data_original.pdf)
""" + back)

    write("differences/4_images.md", f"""# Differences 4: final figures

[Back to the overview](../DIFFERENCES.md) \u00b7 The images are made as in {PAPER}. Its color scale is used in both versions.

## The paper's data set

![Images of both versions](../figures/compare/images_original.png)

| | The paper | Version 1 | Version 2 |
|---|---|---|---|
| Correlation with the printed A\u2013A\u2032 and B\u2013B\u2032 | \u2013 | {n['correlationOneA']}, {n['correlationOneB']} (its recipe, on the recovered data set) | {n['correlationTwoA']}, {n['correlationTwoB']} |
| Southeast reflector | {n['bandPaperSoutheast']} km | none | {n['bandNewSoutheast']} km |
| Northwest reflector | {n['bandPaperNorthwest']} km | none | {n['bandNewNorthwest']} km |

## All records in the same region

![Images from all records, both versions](../figures/compare/newer_images.png)

*Made as in the paper, and scaled to its 270 seismograms. The newer seismograms reflect all over the region, so the sum of version 2 is blurred.*

![The same, near points only](../figures/modern/figure2_near.png)

*Version 2 with only those seismograms at each point that can reflect near it. Version 1 has no such image.*

## New regions

Version 1 widened the imaging grid by 4\u00b0 to 7\u00b0 on each side, but had no new earthquakes or stations for it. Version 2 maps the reflector at {n['foundScS']} places from the southwest Pacific to the Caribbean.

![Height of the reflector](../figures/expanded/heights.png)

## Figure by figure

Version 1 rated every panel that it made as "partially reproduced" and left out the others.

| Figure of the paper | Version 1 | Version 2 |
|---|---|---|
| Figures 1 and 2 | made, but without the reflectors | [made](../figures/original/README.md), reflectors in the printed places |
| Figure 3 and Supplementary Figure 4 (tomography models) | only PREM; the three models are missing | made for all four models |
| Supplementary Figures 1, 2, 3, 5, 6, 10, 11 | made, with 80 seismograms | made, with {n['used']} |
| Supplementary Figure 7 (slow layer above the core) | models only, no synthetic seismograms | seismograms, models and synthetics |
| Supplementary Figures 8 and 9 (synthetics of a step) | model only | model, synthetics and their images |
| Supplementary Figure 12 (slab in tomography) | missing | made |

[What agrees and what differs, figure by figure](../Figure_record.md)
""" + back)


REFERENCES = """# References

Every reference is cited on at least one page. Links were opened and checked in December 2026.

## The study and its method

- Avants, M., Lay, T., Russell, S. A. & Garnero, E. J. (2006). Shear velocity variation within the D\u2033 region beneath the central Pacific. *J. Geophys. Res.* 111, B05305. [doi:10.1029/2004JB003270](https://doi.org/10.1029/2004JB003270). *Processing of the seismograms.*
- Young, C. J. & Lay, T. (1990). Multiple phase analysis of the shear velocity structure in the D\u2033 region beneath Alaska. *J. Geophys. Res.* 95, 17385\u201317402. [doi:10.1029/JB095iB11p17385](https://doi.org/10.1029/JB095iB11p17385). *Height of the reflector beneath Alaska, for comparison.*
- Crotwell, H. P., Owens, T. J. & Ritsema, J. (1999). The TauP Toolkit: flexible seismic travel-time and ray-path utilities. *Seismol. Res. Lett.* 70, 154\u2013160. [doi:10.1785/gssrl.70.2.154](https://doi.org/10.1785/gssrl.70.2.154). *Check of the travel times.*
- Dziewonski, A. M. & Anderson, D. L. (1981). Preliminary reference Earth model. *Phys. Earth Planet. Inter.* 25, 297\u2013356. [doi:10.1016/0031-9201(81)90046-7](https://doi.org/10.1016/0031-9201\\(81\\)90046-7). *Velocity model.*
- Dziewonski, A. M., Chou, T.-A. & Woodhouse, J. H. (1981). Determination of earthquake source parameters from waveform data for studies of global and regional seismicity. *J. Geophys. Res.* 86, 2825\u20132852. [doi:10.1029/JB086iB04p02825](https://doi.org/10.1029/JB086iB04p02825). *Moment tensors.*
- Ekstr\u00f6m, G., Nettles, M. & Dziewo\u0144ski, A. M. (2012). The global CMT project 2004\u20132010: centroid-moment tensors for 13,017 earthquakes. *Phys. Earth Planet. Inter.* 200\u2013201, 1\u20139. [doi:10.1016/j.pepi.2012.04.002](https://doi.org/10.1016/j.pepi.2012.04.002). *Moment tensors.*
- Hutko, A. R., Lay, T., Garnero, E. J. & Revenaugh, J. (2006). Seismic detection of folded, subducted lithosphere at the core\u2013mantle boundary. *Nature* 441, 333\u2013336. [doi:10.1038/nature04757](https://doi.org/10.1038/nature04757). *The study that is made again here.*
- Incorporated Research Institutions for Seismology (IRIS DMC, 2012). Data Services Products: SWS-DBs, shear-wave splitting databases. [doi:10.17611/DP/SWS.1](https://doi.org/10.17611/DP/SWS.1). *Splitting values.*
- Krischer, L. et al. (2015). ObsPy: a bridge for seismology into the scientific Python ecosystem. *Comput. Sci. Discov.* 8, 014003. [doi:10.1088/1749-4699/8/1/014003](https://doi.org/10.1088/1749-4699/8/1/014003). *Reading of records.*
- Lay, T., Garnero, E. J. & Russell, S. A. (2004). Lateral variation of the D\u2033 discontinuity beneath the Cocos Plate. *Geophys. Res. Lett.* 31, L15612. [doi:10.1029/2004GL020300](https://doi.org/10.1029/2004GL020300). *Processing of the seismograms, model "bin 1".*
- Thomas, C., Garnero, E. J. & Lay, T. (2004). High-resolution imaging of lowermost mantle structure under the Cocos plate. *J. Geophys. Res.* 109, B08307. [doi:10.1029/2004JB003013](https://doi.org/10.1029/2004JB003013). *List of earthquakes.*

## Tomography models

- Grand, S. P. (2002). Mantle shear-wave tomography and the fate of subducted slabs. *Phil. Trans. R. Soc. Lond. A* 360, 2475\u20132491. [doi:10.1098/rsta.2002.1077](https://doi.org/10.1098/rsta.2002.1077). *Model UT; [file](https://doi.org/10.17611/DP/9991714).*
- M\u00e9gnin, C. & Romanowicz, B. (2000). The three-dimensional shear velocity structure of the mantle from the inversion of body, surface and higher-mode waveforms. *Geophys. J. Int.* 143, 709\u2013728. [doi:10.1046/j.1365-246X.2000.00298.x](https://doi.org/10.1046/j.1365-246X.2000.00298.x). *Model UCB; [file](https://doi.org/10.17611/DP/9991689).*
- Ritsema, J. & van Heijst, H. J. (2000). Seismic imaging of structural heterogeneity in Earth's mantle: evidence for large-scale mantle flow. *Sci. Prog.* 83, 243\u2013259. [PubMed 11077479](https://pubmed.ncbi.nlm.nih.gov/11077479/) (no DOI). *Model CIT (S20RTS).*

## Networks

"""


def references(n, t):
    write("REFERENCES.md", REFERENCES + networks() + END)


def networks():
    """Networks with 20 or more seismograms used, with their references from the FDSN list (data/networks.json)."""
    path = HERE / "data/networks.json"
    if not path.is_file():
        return "*(list of networks not made yet)*\n"
    nets = Counter(r["station"].split(".")[0] for r in TABLE("traces_expanded.csv") if r["used"] == "1")
    known = json.loads(path.read_text())
    lines = [f"- **{k}**: {known[k]['name']}. " + (f"[doi:{known[k]['doi']}](https://doi.org/{known[k]['doi']})" if known[k].get("doi") else "No DOI.") + f" {v:,} seismograms." for k, v in nets.most_common() if v >= 20 and k in known]
    small = ", ".join(k for k, v in nets.most_common() if v < 20)
    return "\n".join(lines) + (f"\n- Fewer than 20 seismograms each: {small}.\n" if small else "\n")


def times(n):
    """Measured times, as words."""
    use = runs()
    zero = (0.0, 0.0, 0.0)
    wanted = int(n["bigWanted"].replace(",", ""))
    down = max((v[0] for k, v in use.items() if k == "download, all"), default=0.0)
    path = HERE.parent / "raw/waves/progress.json"
    down = json.loads(path.read_text()).get("total_seconds", down) if path.is_file() else down
    rate = 60 * wanted / down if down else 250.0
    process = use.get("seismograms, expanded", zero)
    path = HERE / "logs/rebuilds.csv"                      # the last complete run of rebuild.sh with all records on disk
    whole = [float(r["seconds"]) for r in csv.DictReader(open(path)) if r["first_step"] == "records" and r["outcome"] == "all steps finished"] if path.is_file() else []
    return dict(smallDownload="less than a minute", bigDownload=f"about {max(1, round(700 / rate))} min", bigProcess=f"about {max(1, round(700 * process[1] / wanted))} s on one CPU" if process[1] else "seconds",
                image=f"about {max(1, round(use.get('figures, modern', zero)[0] / 60))} min", downloadAll=f"about {down / 3600:.0f} hours" if down else "hours", rest=f"about {round(whole[-1] / 60)} minutes" if whole else "less than an hour", rate=f"{rate:.0f}")


def macros(n, t):
    """The same numbers for the two LaTeX documents: q_south_S becomes \\nqsouthS."""
    lines = [f"\\newcommand{{\\m{captions.word(k)}}}{{{captions.tex(str(v))}}}\n" for k, v in (n | {f"time_{k}": v for k, v in t.items()}).items() if isinstance(v, (str, int))]
    for i in (1, 2):
        lines += [f"\\newcommand{{\\marea{'xab'[i]}{k}}}{{{v:,}}}\n" for k, v in n["area"][f"Version {i}"].items()]
    (HERE / "report").mkdir(exist_ok=True)
    (HERE / "report/numbers_all.tex").write_text("% Written by programs/pages.py from the result files. Do not edit.\n" + "".join(lines))


def status_results(n, t):
    """Main results for the status page. The first line is the time of a full run."""
    write("data/status_results.txt", f"""{t['downloadAll'].capitalize()} for the download of all records, then {t['rest']} for everything else. A new earthquake: about half an hour. [Timeline](TIMELINE.md)

## Results of version 2

| Height of the reflector above the core | Southeast | Northwest | Step |
|---|---|---|---|
| [Published image (2006)](https://doi.org/10.1038/nature04757), measured in the same way as the next line | {n['bandPaperSoutheast']} km | {n['bandPaperNorthwest']} km | {n['bandStepPaper']} km |
| Same earthquakes, new image | {n['bandNewSoutheast']} km | {n['bandNewNorthwest']} km | {n['bandStepNew']} km |
| Newer earthquakes, corrected for the velocity in D\u2033, S as reference | {n['q_south_S_true']} km | {n['q_north_S_true']} km | {n['q_step_S']} km |
| The same, ScS as reference | {n['q_south_ScS_true']} km | {n['q_north_ScS_true']} km | {n['q_step_ScS']} km |

| Data set | Earthquakes | Seismograms used |
|---|---|---|
| Original, as in the paper | {n['usedEarthquakes']} | {n['used']} (paper: 270) |
| All records since 1991, same region | {n['modernEvents']} | {n['modern']} |
| Expanded: new regions | {n['bigEvents']} | {n['bigUsed']} |

[Results with figures](RESULTS.md) \u00b7 [Open questions](Open_questions.md) \u00b7 [Decisions](Working_Decisions.md)
""")


def check_links():
    """Print every link on a page that leads to a file or folder that does not exist."""
    broken = []
    for page in sorted([*HERE.glob("*.md"), *HERE.glob("differences/*.md"), *HERE.glob("figures/*/*.md"), *HERE.glob("supplements/*.md")]):
        for target in re.findall(r"\]\(([^)#\s]+)[^)]*\)", page.read_text()):
            if not target.startswith(("http", "mailto:")) and not (page.parent / target).exists():
                broken.append(f"{page.relative_to(HERE)} -> {target}")
    print("links between pages: all lead somewhere" if not broken else "!! links that lead nowhere:\n  " + "\n  ".join(broken))


def main():
    n = numbers()
    t = times(n)
    macros(n, t)
    for page in (readme, results, methods, data_page, timeline, differences, references, status_results):
        page(n, t)
    check_links()


if __name__ == "__main__":
    main()
