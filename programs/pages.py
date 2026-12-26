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
import question_pages
from style import HERE

READ = lambda name: json.loads((HERE / "data" / name).read_text())
TABLE = lambda name: list(csv.DictReader(open(HERE / "data" / name)))
END = "\n\n[Landing page](README.md) \u00b7 [Decisions](Working_Decisions.md) \u00b7 [Open questions](Open_questions.md) \u00b7 [References](REFERENCES.md)\n"
PAPER = "[Hutko et al. (2006)](https://doi.org/10.1038/nature04757)"
LAY, AVANTS, THOMAS = "[Lay et al. (2004)](https://doi.org/10.1029/2004GL020300)", "[Avants et al. (2006)](https://doi.org/10.1029/2004JB003270)", "[Thomas et al. (2004)](https://doi.org/10.1029/2004JB003013)"


def wall(seconds):
    return f"{seconds:.0f} s" if seconds < 90 else f"{seconds / 60:.0f} min" if seconds < 5400 else f"{seconds / 3600:.1f} h"


def tails_of_sections():
    """Sections in which the strongest amplitude stays with mixed times (test_moveout.py), by region, and the range of the others."""
    kept = {}
    for q in READ("moveout_sections.json").values():
        use = [s for s, true, top in zip(q["share_kept"], q["reflection_would_keep"], q["strongest_percent_of_S"]) if true <= 0.6 and top >= 3]
        if use:
            kept.setdefault(q["region"], []).append(100 * float(np.median(use)))
    name = lambda r: "the " + r[0].lower() + r[1:] if r.endswith("Pacific") else r
    tail = [f"{name(r)} ({' and '.join(f'{x:.0f}%' for x in v)} stays)" for r, v in kept.items() if min(v) >= 50]
    rest = [x for v in kept.values() if min(v) < 50 for x in v]
    return dict(tailRegions=", ".join(tail[:-1]) + " and " + tail[-1] if len(tail) > 1 else "".join(tail), reflectorShares=f"{min(rest):.0f} to {max(rest):.0f}")


def runs():
    """The last complete run of every step: {label: (seconds, CPU-seconds, GB)}.

    Of a download the longest run counts, also when it was interrupted: later ones only fetch what is left.
    """
    out = {}
    for r in csv.DictReader(open(HERE / "logs/runs.csv")):
        label, seconds = r["label"], float(r["wall_seconds"])
        if (r["exit_code"] == "0" or label.startswith("download")) and not (label.startswith("download") and label in out and out[label][0] > seconds):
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
    if slope["tilted"]["range_95_km"][0] < 100 or slope["tilted"]["range_95_km"][1] < 300 or slope["level"]["range_95_km"][0] < 200:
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
    n |= globe_numbers()
    n["area"] = READ("newer_area.json")
    n["both"] = READ("newer_section.json")
    n["modern"] = f"{captions_region.facts('modern')['n']}"
    n["modernEvents"] = str(captions_region.facts("modern")["earthquakes"])
    return n


def globe_numbers():
    """Numbers of the worldwide data set (all seismograms together) and of the data of Avants et al. (2006)."""
    sets = [name for name in question_pages.WORLD if (HERE / f"data/traces_{name}.csv").is_file()]
    used = [r for name in sets for r in TABLE(f"traces_{name}.csv") if r["used"] == "1"]
    regions = READ("world_regions.json")
    n = dict(globeUsed=f"{len(used):,}", globeEvents=str(len({r["event"] for r in used})), globeStations=f"{len({r['station'] for r in used}):,}", globeCenters=str(sum(q["received"] > 0 for q in READ("deliveries.json").values())),
             globePlaces=f"{sum(q['places'] for q in regions.values()):,}", globeDepth="100" if "middle" in sets else "218", globeWanted=f"{sum(sum(1 for _ in TABLE(f'traces_{name}.csv')) for name in sets):,}")
    for ref in ("S", "ScS"):
        n[f"globe{ref}"] = f"{sum(q[ref]['found'] for q in regions.values()):,}"
    for key, name in (("siberia", "Siberia"), ("arctic", "Arctic Ocean"), ("inner", "Central Asia"), ("canada", "Canada")):
        q = regions.get(name, dict(places=0, S=dict(found=0, median_height=None), ScS=dict(found=0, median_height=None)))
        n[f"{key}_places"] = str(q["places"])
        for ref in ("S", "ScS"):
            n[f"{key}_found_{ref}"], n[f"{key}_height_{ref}"] = str(q[ref]["found"]), f"{q[ref]['median_height']}" if q[ref]["found"] >= 5 else "\u2013"
    right = READ("world_corrected.json")
    for key, label in (("New", "other earthquakes"), ("Paper", "paper's 15 earthquakes")):          # the step, corrected with the general models: a check
        sides = READ("step_height.json")["sets"][label]
        for ref in ("S", "ScS"):
            south, north = (sides[side][ref]["height"] - right["rule"][ref]["at_zero_km"] - right["rule"][ref]["km_per_s"] * sides[side]["scs_minus_s"] for side in ("south", "north"))
            n[f"generalStep{key}{ref}"] = f"{north - south:.0f}"
    n |= dict(correctedBoth=f"{right['both']:,}", correctedBefore=str(right["before_km"]), correctedAfter=str(right["after_km"]), correctedSlope=f"{right['slope_km_per_s']:.0f}",
              correctedFewer=str(right["gained_above"]["fewer"]), correctedFit=question_pages.signed(right["correlation"], 2), correctedRule=f"{right['expected_slope_km_per_s']:.0f}", correctedWrong=" to ".join(str(q) for q in sorted(set(right["error_if_gained_above_km"].values()))))
    for key, name in (("siberia", "Siberia"), ("arctic", "Arctic Ocean"), ("alaska", "North Pacific\u2013Alaska"), ("inner", "Central Asia"), ("japan", "Northern Japan")):
        n[f"{key}True"] = " to ".join(str(h) for h in sorted({right["regions"][name][ref] for ref in ("S", "ScS")})) if name in right["regions"] else "\u2013"
    mixed, speed = READ("test_moveout.json")["all"], READ("world_speed.json")
    for key in ("early", "late"):
        n |= {f"{key}{ref}": str(speed[key][ref]) for ref in ("S", "ScS")} | {f"{key}Places": str(speed[key]["places"])}
    for ref in ("S", "ScS"):
        n[f"mixed{ref}"], n[f"confirmed{ref}"] = f"{mixed[ref]['false_alarms']:.0f}", str(mixed[ref]["confirmed"])
    for key, name in (("keptBand", "Red band, central Pacific"), ("keptCocos", "Cocos\u2013Caribbean"), ("keptSiberia", "Siberia")):
        n[key] = question_pages.kept(name)
    edge, bins, theirs = READ("edge.json"), READ("avants_bins.json"), TABLE("traces_avants.csv")
    n["coastLevel"], n["interiorLevel"] = (f"{100 * edge['parts_level'][k]['median']:.0f}" for k in ("coast", "interior"))
    n["avantsFound"], n["avantsUsed"], n["avantsWaiting"] = str(len(theirs)), str(sum(r["used"] == "1" for r in theirs)), str(sum(q["waiting"] for q in bins.values()))
    n["avantsAgree"] = ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")[sum(q["correlation_60_400_km"] >= 0.5 for q in bins.values())]
    model = READ("province.json")
    n["provinceLow"], n["provinceTall"] = f"{100 * model['top300_slow3.0_edge50']['level']:.0f}", f"{100 * model['top600_slow3.0_edge42']['level']:.0f} to {100 * model['top600_slow3.0_edge50']['level']:.0f}"
    words = ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "all")
    n |= tails_of_sections()
    both = READ("moveout_step.json")
    for label, side in ((a, b) for a in ("paper", "newer", "calculated") for b in ("south", "north")):
        for ref in ("S", "ScS"):
            n[f"step_{label}_{side}_{ref}"] = f"{100 * both[f'{label} {side} {ref}']['share_kept']:.0f}"
    for side in ("south", "north"):                       # part that follows S: what stays beyond the share of a calculated reflection, to the next 10%
        seen, true = (both[f"{a} {side} S"]["share_kept"] for a in ("newer", "calculated"))
        n[f"stepTail_{side}"] = f"{10 * round(10 * max(seen - true, 0) / (1 - true)):.0f}"
    n["stepLeast"] = f"{100 * min(both[f'{a} {b} {c}']['higher_than_mixed'] for a in ('paper', 'newer') for b in ('south', 'north') for c in ('S', 'ScS')):.0f}"
    n["avantsTail"] = words[sum(q["newer_at_290_km"] <= q["newer_mixed_at_290_km"][2] for q in bins.values())]
    n["avantsLeft"] = f"{max(q['newer_at_290_km'] - q['newer_mixed_at_290_km'][0] for q in bins.values()):.2f}"
    for k in "DGH":
        n[f"avants{k}Published"], n[f"avants{k}Same"], n[f"avants{k}Newer"] = (f"{bins[k][w]:.2f}" for w in ("published_at_290_km", "same_data_at_290_km", "newer_at_290_km"))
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

{PAPER} stacked 270 seismograms of South American earthquakes and found that a reflector near the base of the mantle steps by 100 km beneath the Cocos plate. A folded slab lying on the core would explain the step. This project makes the study again from public seismograms, figure by figure, with new Python programs. Then it repeats the study with all suitable earthquakes since 1991, first with all sites of USArray and then with stations of all continents, in the same region and around the globe. The authors' programs and data files were not used.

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
- **The whole globe.** {n['globeUsed']} seismograms of {n['globeEvents']} earthquakes cover {n['globePlaces']} places. The reflector also shows from the Cocos plate to the Caribbean, from the North Pacific to Alaska and northwestern Canada, beneath northern Japan, and beneath Siberia and the Arctic Ocean. It is found at {n['earlyS']}% of the places where ScS comes early, that is, where the lowermost mantle is fast, and at {n['lateS']}% where it is slow. Beneath the slow central Pacific it is hardly ever found. [Map](figures/world/heights.png) \u00b7 [fast and slow places](figures/world/speed.png)

![Height of the reflector on the whole globe](figures/world/heights.png)

*Height of the reflector above the core, with ScS (a) or S (b) as the reference phase. Gray: enough data, but no reflector found. [All worldwide figures](figures/world/README.md)*

[More results](RESULTS.md) \u00b7 [What is uncertain](Open_questions.md)

## To do this \u2192 open this

| To do this | Open this |
|---|---|
| Read a short paper about the results | [Page by page](summary/summary_pages/README.md) \u00b7 [PDF](summary/summary.pdf) |
| See every figure of the 2006 paper, made again | [Original data set](figures/original/README.md) \u00b7 [all records since 1991, same region](figures/modern/README.md) |
| See new regions of the core\u2013mantle boundary | [The whole globe](figures/world/README.md) \u00b7 [stations of North America](figures/expanded/README.md) |
| Find out where on the globe the data are dense enough, for example in Alaska and Europe | [Coverage](questions/3_globe.md) |
| Read why a red band in one section is not a reflector | [The red band in section P2\u2013P2\u2032](questions/1_red_band.md) |
| Read why the central Pacific differs from Avants et al. (2006), and which of their data are missing | [The nine bins](questions/2_avants_2006.md) |
| Check, figure by figure, what agrees with the paper | [Figure-by-figure record](Figure_record.md) |
| Look at the seismograms of every earthquake, with the trace that divided them, the filters and the water level | [Data supplements](supplements/README.md) |
| Learn how it works: equations, settings, assumptions, checks | [Methods](METHODS.md) |
| Find out which earthquakes and stations were used, and which are missing | [Data](DATA.md) |
| See what changed since the first attempt | [Version 1 and version 2](DIFFERENCES.md) |
| See the results of version 1 (Codex, October 2026), which did not confirm the step | [All its figures](version1/README.md) \u00b7 [its report, page by page](version1/report/report_pages/README.md) |
| Run it | [Below](#run-it) |
| Know how long each step takes | [Timeline](TIMELINE.md) |
| Read everything in one document | [Page by page](report/report_pages/README.md) \u00b7 [PDF](report/report.pdf) |
| Follow the decisions, or continue the work | [Decisions](Working_Decisions.md) \u00b7 [Open questions](Open_questions.md) \u00b7 [Handoff](HANDOFF.md) |
| See what the AI work cost, in dollars, tokens and power | [Picture](usage.png) \u00b7 [PDF](usage.pdf) |
| Look up a reference | [References](REFERENCES.md) |

## Time

**One new earthquake takes about half an hour, most of it waiting for the waves.** ScS has been recorded everywhere about 25 minutes after the origin time. The download then takes {t['smallDownload']} for 20 stations and {t['bigDownload']} for 700. Processing takes {t['bigProcess']}, and a new image with its figures {t['image']}. Some stations send their records only hours or days later.

The whole project: {t['downloadAll']} to download, then {t['rest']} for everything else. The synthetic seismograms are made once, in another {t['synthetics']}. [Timeline](TIMELINE.md)

## Run it

```
bash scripts/setup.sh      # once: Python packages and LaTeX, inside this folder's parent
bash rebuild.sh            # everything: records, seismograms, tests, figures, pages, PDF files
```

The download needs a free EarthScope account. **The user must add their own login**: a file `~/.earthscope_credentials` with the two lines `username=...` and `password=...`. The other data centers need no account. `bash rebuild.sh figures` starts at a later step, and records that are on disk are not asked for again.

## Who did what

Programs, figures and text of version 2: Claude Opus 5.6 (Anthropic), December 2026. Direction, decisions and review: Alexander R. Hutko, first author of the 2006 paper. Version 1 was made by Codex (OpenAI) in October 2026 and is kept in [version1](version1/README.md).

Records: EarthScope Data Services, the Northern and Southern California Earthquake Data Centers, and the data centers of Canada, Europe, Australia and New Zealand listed under [Data](DATA.md). Earthquakes: U.S. Geological Survey and the Global CMT project. [Networks and credits](DATA.md#credits)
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

The two reference phases disagree because PREM is not the true velocity: ScS comes {n['scsSouth']} s (south) and {n['scsNorth']} s (north) earlier after S than in PREM. Synthetic seismograms for layered models with these times show how far each height is off. After this correction the reflector lies at {n['q_south_span']} km in the south and at {n['q_north_span']} km in the north. **The step is {n['q_step_span']} km.** The general models that correct the heights of the whole globe (section 7) give a step of {n['generalStepNewS']} km (S) and {n['generalStepNewScS']} km (ScS) for the same data, and {n['generalStepPaperS']} and {n['generalStepPaperScS']} km for the paper's own earthquakes.

A weak band follows S by 3 to 5 s at all distances. It is the end of the source pulse. Without it, and with only the readings at least 6 s after S, the step changes by no more than {n['tailChange']} km.

**On both sides the band is a reflection, not the tail of S.** It moves away from S as ScS does (figure). With mixed reading times, which keep the tail of S but not a reflection, its peak falls to {n['step_newer_south_S']}% in the south and {n['step_newer_north_S']}% in the north, with S as reference. It is higher than in at least {n['stepLeast']}% of the mixed stacks, also in the paper's own data. In calculated seismograms without a tail {n['step_calculated_south_S']}% and {n['step_calculated_north_S']}% stay. So about {n['stepTail_south']}% of the southern and {n['stepTail_north']}% of the northern amplitude does follow S. That makes the southern reflector look too strong, but hardly moves it (see the readings at least 6 s after S). One more caution: with ScS as reference, the phase of the paper's images, {n['step_paper_south_ScS']}% (paper's data) and {n['step_newer_south_ScS']}% (newer data) of the southern peak stay, and {n['step_calculated_south_ScS']}% in calculated seismograms. The stations of the south lie at nearly one distance. The ScS image alone would not prove the southern reflector. The seismograms do.

![The reflection moves with ScS on both sides of the step](figures/expanded/step_moveout.png)

*[Full caption](figures/expanded/README.md)*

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

## 6. New regions seen from North America

{n['bigUsed']} seismograms from {n['bigEvents']} earthquakes pass the checks. They sample the core\u2013mantle boundary from Japan and the southwest Pacific to the Caribbean. The table counts places with at least 30 seismograms from at least three earthquakes that reflect within 2.5\u00b0. Heights are read with PREM; section 7 gives corrected ones.

| Region | Places | With a reflector: S / ScS as reference | Median height: S / ScS |
|---|---|---|---|
| Cocos plate to the Caribbean | {n['cocos_places']} | {n['cocos_found_S']} / {n['cocos_found_ScS']} | {n['cocos_height_S']} / {n['cocos_height_ScS']} km |
| North Pacific to Alaska | {n['alaska_places']} | {n['alaska_found_S']} / {n['alaska_found_ScS']} | {n['alaska_height_S']} / {n['alaska_height_ScS']} km |
| Northern Japan | {n['japan_places']} | {n['japan_found_S']} / {n['japan_found_ScS']} | {n['japan_height_S']} / {n['japan_height_ScS']} km |
| Central Pacific | {n['central_places']} | {n['central_found_S']} / {n['central_found_ScS']} | {n['central_height_S']} / {n['central_height_ScS']} km |

**Comparison with earlier studies.** Beneath Alaska, [Young & Lay (1990)](https://doi.org/10.1029/JB095iB11p17385) placed the reflector 243 km above the core, close to the heights found here. Beneath the central Pacific, {AVANTS} found a strong reflector in the southwest of their region, {n['binDPublished']} and {n['binGPublished']} km above the core in their bins D and G. The new records do not confirm it. In stacks with PREM their models should appear at {n['binDSeen']} and {n['binGSeen']} km. The readings there that come at least 6 s after S average {n['binDLate']} and {n['binGLate']} of ScS, and nothing is left when the end of the S pulse is taken off ({n['binDClear']} and {n['binGClear']}, both within their errors of zero). The weak reflector of bin H does appear, at {n['binHNear']} km (expected: {n['binHSeen']} km). In all, {n['binNear']} of the nine bins have a peak within 30 km of the expected height; chance alone would give about {n['binChance']}.

**Their own data give their result.** {n['avantsFound']} of their 442 seismograms could be identified. Processed here, they correlate with the published stacks at 0.5 or better in {n['avantsAgree']} of the nine bins. In bin G the peak at 290 km is {n['avantsGPublished']} of ScS in print, {n['avantsGSame']} with the same data, and {n['avantsGNewer']} with the newer earthquakes. So the difference comes from the small number of seismograms before 2002, not from the processing. In the newer data most of this amplitude is the tail of S: in {n['avantsTail']} of the nine bins it stays when the reading times are mixed between seismograms, which destroys a reflection. [Figure, tests and list of missing data](questions/2_avants_2006.md)

**The red band beneath the central Pacific is not a reflector.** In section P2\u2013P2\u2032 the image is red at all heights near 500 km. There S is broadened: between S and ScS the seismograms stay at {n['coastLevel']}% of S, against {n['interiorLevel']}% at neighboring paths. Those waves graze the edge of the Pacific low-velocity province. With reading times mixed between seismograms the band stays, and reflectors elsewhere disappear. The same test for all sections: most of the image is the tail of S beneath {n['tailRegions']}. [Tests](questions/1_red_band.md)

![The nine bins of Avants et al. (2006) with the new records](figures/expanded/central.png)


![Height of the reflector](figures/expanded/heights.png)

*[All figures of the expanded data set](figures/expanded/README.md)*

## 7. The whole globe

With stations of all continents and earthquakes {n['globeDepth']} to 610 km deep there are {n['globeUsed']} good seismograms of {n['globeEvents']} earthquakes at {n['globeStations']} stations. {n['globePlaces']} places have at least 30 seismograms from three earthquakes. A reflector is found at {n['globeS']} (S as reference) and {n['globeScS']} (ScS) of them.

**European stations are the best addition.** They record the deep earthquakes between Japan and the Sea of Okhotsk at the right distance, and the waves reflect beneath Siberia and the Arctic Ocean. The median height beneath Siberia is {n['siberia_height_S']} km (S) and {n['siberia_height_ScS']} km (ScS), at {n['siberia_found_S']} and {n['siberia_found_ScS']} of {n['siberia_places']} places. Earlier studies found about 290 km there ([Weber & Davis, 1990](https://doi.org/10.1111/j.1365-246X.1990.tb00544.x); [Gaherty & Lay, 1992](https://doi.org/10.1029/91JB02347)).

**Earthquakes 100 to 218 km deep add northwestern Canada.** Their waves from the Kuril Islands and Kamchatka to the central and eastern United States reflect there. The median height is {n['canada_height_S']} km (S) and {n['canada_height_ScS']} km (ScS), at {n['canada_found_S']} and {n['canada_found_ScS']} of {n['canada_places']} places.

![Averaged seismograms of six new regions](figures/world/records.png)

*The reflection can be seen directly in averaged seismograms: beneath Siberia, the Arctic Ocean, Central Asia and northern Japan (a\u2013d) it draws away from S as ScS does. Beneath New Guinea and the western Pacific (e, f) there is only the tail of S. [Full caption](figures/world/README.md)*

![Height of the reflector on the whole globe](figures/world/heights.png)

**Corrected heights.** With PREM travel times S and ScS give different heights. At the {n['correctedBoth']} places where both find a reflector the difference follows the ScS\u2013S time: {n['correctedSlope']} km for each second, correlation {n['correctedFit']}. Synthetic seismograms of layered models predict {n['correctedRule']} km. So both phases read the same arrival. With a correction from these models the two heights agree within {n['correctedAfter']} km (median; {n['correctedBefore']} km before). The reflector then lies {n['siberiaTrue']} km above the core beneath Siberia, {n['arcticTrue']} km beneath the Arctic Ocean, and {n['alaskaTrue']} km from the North Pacific to Alaska. The correction assumes that the wave gains its time below the reflector, and the difference between the two heights supports this. [All regions, and the models](questions/3_globe.md#height-of-the-reflector)

![Corrected heights, and the difference between the two heights](figures/world/corrected.png)

**The reflector is found where the lowermost mantle is fast.** Where ScS comes at least 1 s earlier after S than in PREM, {n['earlyS']}% of the places have a reflector (S as reference). Where it comes at least 1 s late, it is {n['lateS']}%. A phase change that rises in cold mantle would do this. [Figure](figures/world/speed.png)

**Few false alarms.** With wrong reading times, which destroy a reflection but keep the tail of S and the noise, only {n['mixedS']} (S) and {n['mixedScS']} (ScS) places pass the same rules. [Test](figures/world/moveout.png)

*[Which stations see which earthquakes](questions/3_globe.md) \u00b7 [All worldwide figures](figures/world/README.md)*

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

For the newer and wider data sets, a seismogram counts only at points where the scattered wave arrives at most 3 s after a mirror reflection from the same depth. Otherwise, seismograms that reflect far away would blur the image. The weight of a seismogram fades out over the last 1.5 s of this limit, and over the last 3\u00b0 before the turning point of its rays. With hard limits all seismograms of an earthquake would stop at the same line, which looks like a sharp vertical edge.

**Stacks for flat reflectors.** Seismograms with nearby reflection points are read at the time of a mirror reflection from each height and averaged, as in the double-array stacks of the paper. On the map of heights, a place needs 30 seismograms from at least three earthquakes. A reflector counts there only when 95% of the resamplings give the same height within 30 km, when the stack falls below 70% of its peak on both sides, and when the readings at least 6 s after S, with the end of the S pulse taken off, give the same height and at least half of the strength. How often the tail of S or noise passes these rules is tested with mixed reading times ([test_moveout.py](programs/test_moveout.py), [figure](figures/world/moveout.png)): every seismogram is read at the delays that belong to another station of the same place. A reflection is lost, anything with a fixed delay stays. Then {n['mixedS']} (S as reference) and {n['mixedScS']} (ScS) of {n['globePlaces']} places pass, instead of {n['globeS']} and {n['globeScS']}. The same test along every cross-section gives the strip on top of it, and [control images](figures/expanded/control.png) of all sections. Uncertainties are 95% ranges of random resamplings of the seismograms.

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

## 4. More data: the whole globe

The steps above are the same for all data sets. What is different for the newer ones:

| Question | Rule | Why |
|---|---|---|
| Which stations? | North America: permanent stations and USArray. Other continents: all open broadband stations, permanent ones first. One station in every 0.3\u00b0 | Close neighbors see the same place |
| Which pairs are requested? | Outside North America only those that reflect within 2.5\u00b0 of a place that can reach 30 seismograms of three earthquakes | Single records cannot make a stack |
| Which wavelet? | Each continent gets its own for each earthquake | S leaves the earthquake in another direction towards Europe than towards Australia, and its pulse differs |
| Which earthquakes? | The limits of the paper (M 6.0\u20137.2, 218\u2013610 km deep). Where these leave gaps, also 100\u2013218 km deep | See below |

**Earthquakes 100 to 218 km deep.** The surface reflection sS follows S, and for a shallow earthquake it arrives between S and ScS or soon after ScS, where it can be taken for a D\u2033 reflection or spoil the wavelet. Such a pair is used only when sS comes at least 20 s after ScS. The checks of the seismogram then end 6 s before sS. Program: [middle_events.py](programs/middle_events.py).

**Data of Avants et al. (2006).** Their list was recovered from the symbols of their figures by [avants_data.py](programs/avants_data.py), then processed like everything else. The result and what is missing: [question 2](questions/2_avants_2006.md).

## 5. Other calculations

- **Travel times** ([travel_times.py](programs/travel_times.py)): the mantle is cut into 5 km shells with exact formulas for time and distance in each.
- **Tomography** ([tomography.py](programs/tomography.py)): times along PREM rays are corrected with the models UT ([Grand, 2002](https://doi.org/10.1098/rsta.2002.1077)), CIT ([Ritsema & van Heijst, 2000](https://pubmed.ncbi.nlm.nih.gov/11077479/)) and UCB ([M\u00e9gnin & Romanowicz, 2000](https://doi.org/10.1046/j.1365-246X.2000.00298.x)), as in the paper.
- **Synthetic seismograms** ([wavefield.py](programs/wavefield.py)): SH waves in a slice through the mantle that is turned around the axis through the source, by finite differences. The paper used programs that are not public.
- **Corrected heights** ([general_heights.py](programs/general_heights.py), [figures_world.py](programs/figures_world.py)): seven layered models with a reflector at a known height bring ScS 4 s early to 2 s late. Their synthetic seismograms (source 500 km deep, stations at 70 to 80\u00b0) are stacked and read like the data. The error of the height is a straight line against the ScS\u2013S time, one for S and one for ScS. [Models and errors](questions/3_globe.md#height-of-the-reflector)
- **Slow province** ([province.py](programs/province.py)): the same finite differences for PREM with a slow block above the core, to test [the red band](questions/1_red_band.md) beneath the central Pacific.
- **True heights** ([step_height.py](programs/step_height.py)): synthetic seismograms for layered models are stacked like the data. The models have the observed ScS\u2013S times.

## 6. Checks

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
| Stacks from the data of Avants et al. (2006) alone against their nine published stacks | correlation 0.5 or higher in {n['avantsAgree']} of nine ([figure](figures/expanded/avants.png)) |
| Height beneath Siberia against published ones (about 290 km: [Weber & Davis, 1990](https://doi.org/10.1111/j.1365-246X.1990.tb00544.x); [Gaherty & Lay, 1992](https://doi.org/10.1029/91JB02347)) | {n['siberia_height_S']} km (S) and {n['siberia_height_ScS']} km (ScS) with PREM; [corrected](figures/world/corrected.png): {n['siberiaTrue']} km |
| Synthetic seismograms of a 100 km step | the step is found, but [underestimated](figures/original/supplementary9.png), as in the paper |

## 7. Assumptions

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
    nets = Counter(r["station"].split(".")[0] for name in question_pages.WORLD if (HERE / f"data/traces_{name}.csv").is_file() for r in TABLE(f"traces_{name}.csv") if r["used"] == "1")
    write("DATA.md", f"""# Data

All records are public. They come from [EarthScope](https://www.earthscope.org), the [Northern California Earthquake Data Center](https://doi.org/10.7932/NCEDC), the [Southern California Earthquake Data Center](https://doi.org/10.7909/C3WD3xH1) and the [data centers of other continents](#data-centers). Earthquakes: [U.S. Geological Survey catalog](https://earthquake.usgs.gov/earthquakes/search/). Moment tensors: Global CMT project ([Dziewonski et al., 1981](https://doi.org/10.1029/JB086iB04p02825); [Ekstr\u00f6m et al., 2012](https://doi.org/10.1016/j.pepi.2012.04.002)). A free EarthScope account is needed for the download; the user must add their own login.

## The data sets

| | Earthquakes | Seismograms wanted | Received | Pass the checks | Seismograms of each earthquake |
|---|---|---|---|---|---|
| **Original**: the paper's own | {n['earthquakes']} | {n['pairs']} (paper: 270) | {n['received']} | {n['used']} | [Pictures](supplements/original/README.md) \u00b7 [PDF](supplements/data_original.pdf) |
| **Same region**: all records since 1991 that reflect inside the paper's imaging grid | {n['modernEvents']} | part of the next line | | {n['modern']} | [Pictures](supplements/modern/README.md) \u00b7 [PDF](supplements/data_modern.pdf) |
| **Expanded**: all of North America, earthquakes worldwide | {n['bigWantedEvents']} | {n['bigWanted']} | {n['bigReceived']} | {n['bigUsed']} | [Pictures](supplements/expanded/README.md) \u00b7 [PDF](supplements/data_expanded.pdf) |
{more_sets(n)}
All use magnitudes 6.0\u20137.2 and distances of 65\u201385\u00b0, as printed in the paper. The depths are 218\u2013610 km, as in the paper, except where the table says so. (The catalog of today gives some of the paper's own earthquakes magnitudes from 5.7 to 7.3.)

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

## Data centers

{centers()}
## Tables

- [data/events.json](data/events.json): earthquakes with place, time, depth, magnitude and moment tensor.
- [data/pairs_original.csv](data/pairs_original.csv), [data/pairs_all.csv](data/pairs_all.csv): earthquake\u2013station pairs with distance, azimuth, PREM times and SH radiation.
- [data/traces_original.csv](data/traces_original.csv), [data/traces_expanded.csv](data/traces_expanded.csv): one line per pair with the quality numbers, and the reason when a seismogram is left out.
- [data/reflector_heights.csv](data/reflector_heights.csv), [data/reflector_heights_world.csv](data/reflector_heights_world.csv): height of the reflector at every place, with its range, for the expanded data set and for the whole globe.
- [data/reflector_heights_corrected.csv](data/reflector_heights_corrected.csv): the heights of the whole globe, corrected for the velocity in D\u2033, with the ScS\u2013S time that the correction uses.
- [data/world_coverage.csv](data/world_coverage.csv): good seismograms and places reached, for stations in each part of the world and earthquakes in each source region.

## Credits

Networks with the most seismograms used: {', '.join(f"{k} ({v:,})" for k, v in nets.most_common(12))}. Their references are in [References](REFERENCES.md#networks). Coastlines: Natural Earth.
""" + END)


def more_sets(n):
    """Lines of the table of data sets for the data of Avants et al. (2006) and for the other continents."""
    out = []
    for name, title in (("avants", "**Avants et al. (2006)**: Tonga\u2013Fiji to the western United States, 1990\u20132001"), ("world", "**Other continents**: stations outside North America"), ("middle", "**Shallower earthquakes**: depth 100\u2013218 km, all continents, only where the other sets leave gaps")):
        if (HERE / f"data/traces_{name}.csv").is_file():
            rows = TABLE(f"traces_{name}.csv")
            out.append(f"| {title} | {len({r['event'] for r in rows})} | {len(rows):,}{' (paper: 442)' if name == 'avants' else ''} | {sum(r['reason'] != 'no record' for r in rows):,} | {sum(r['used'] == '1' for r in rows):,} | [Pictures](supplements/{name}/README.md) \u00b7 [PDF](supplements/data_{name}.pdf) |")
    return "\n".join(out) + "\n"


CENTERS = {"EarthScope": ("EarthScope Data Services", "United States", "https://www.earthscope.org"), "NCEDC": ("Northern California Earthquake Data Center", "United States", "https://ncedc.org"),
           "SCEDC": ("Southern California Earthquake Data Center", "United States", "https://scedc.caltech.edu"), "GEOFON": ("GEOFON, GFZ Potsdam", "Germany", "https://geofon.gfz.de"),
           "NRCan": ("Natural Resources Canada", "Canada", "https://earthquakescanada.nrcan.gc.ca"),
           "EPOS-France": ("EPOS-France seismological data center (R\u00e9sif)", "France", "https://seismology.epos-france.fr"), "ORFEUS": ("ORFEUS Data Center, KNMI", "Netherlands", "https://www.orfeus-eu.org"),
           "INGV": ("Istituto Nazionale di Geofisica e Vulcanologia", "Italy", "https://webservices.ingv.it"), "ETH": ("Swiss Seismological Service, ETH Zurich", "Switzerland", "https://eida.ethz.ch"),
           "BGR": ("Federal Institute for Geosciences and Natural Resources", "Germany", "https://eida.bgr.de"), "LMU": ("Ludwig Maximilian University, Munich", "Germany", "https://erde.geophysik.uni-muenchen.de"),
           "NOA": ("National Observatory of Athens", "Greece", "https://eida.gein.noa.gr"), "NIEP": ("National Institute for Earth Physics", "Romania", "https://eida-sc3.infp.ro"),
           "KOERI": ("Kandilli Observatory, Istanbul", "Turkey", "https://eida.koeri.boun.edu.tr"), "IGN": ("Instituto Geogr\u00e1fico Nacional", "Spain", "https://www.ign.es"),
           "Bergen": ("University of Bergen and NORSAR", "Norway", "https://eida.geo.uib.no"),
           "BGS": ("British Geological Survey", "United Kingdom", "https://eida.bgs.ac.uk"), "ICGC": ("Institut Cartogr\u00e0fic i Geol\u00f2gic de Catalunya", "Spain", "https://www.icgc.cat"), "AusPass": ("AusPass, Australian National University", "Australia", "https://auspass.edu.au"),
           "GeoNet": ("GeoNet", "New Zealand", "https://www.geonet.org.nz")}


def centers():
    """Table of the data centers: who was asked first, who delivered, and how many of these records are used."""
    lines = [f"| [{CENTERS[c][0]}]({CENTERS[c][2]}) | {CENTERS[c][1]} | {q['first']:,} | {q['received']:,} | {q['good']:,} |" for c, q in READ("deliveries.json").items()]
    return ("Each pair was asked at the first center that lists the station. When that center had no record, one other center was asked. For Canada this is the home center of the network, "
            "which holds records that EarthScope lacks. The British and the Catalan center are asked first for their own stations, because EarthScope lists these too, but holds only part of the records. The web service of the Northern California center did not answer from 25 December 2026 on; its last records came from its "
            "[public copy in the cloud](https://ncedc.org/db/cloud.html), which holds the same samples ([program](programs/ncedc_cloud.py)).\n\n| Data center | Country | Pairs asked first here | Records received | Good seismograms |\n|---|---|---:|---:|---:|\n"
            + "\n".join(lines) + "\n\nNot used: F-net (Japan), which needs an account of its own that the user would have to add, and the center in Taiwan, which could not be reached.\n")


def supplements_page(n, t):
    """List of the data supplements, and how to read one of their pages."""
    lines = []
    for name, title in (("original", "The paper's earthquakes, 1991\u20132000"), ("avants", "The earthquakes of Avants et al. (2006), 1990\u20132001"), ("modern", "All records since 1991 that reflect in the paper's region"), ("expanded", "Stations of North America, all earthquakes"),
                        ("world", "Stations of the other continents"), ("middle", "Earthquakes 100 to 218 km deep, all continents")):
        folder = HERE / "supplements" / name
        if folder.is_dir():
            pages, size = len(list(folder.glob("*.png"))), (HERE / f"supplements/data_{name}.pdf").stat().st_size / 1e6
            lines.append(f"| {title} | {pages} | [Pictures]({name}/README.md) | [PDF](data_{name}.pdf) ({size:.0f} MB) |")
    write("supplements/README.md", f"""# Data supplements: the seismograms of every earthquake

One page for each earthquake (and, for stations outside North America, for each part of the world). Every page has the same parts, from top to bottom:

1. The earthquake, the number of good seismograms, and the reasons why others were left out.
2. **The trace that divided the records**: the mean ScS wavelet of the earthquake after each high-pass that was used, and the same trace divided by itself, which shows the sharpest pulse that the deconvolution can give.
3. **The filters and the water level** of this page.
4. Left: SH displacement after the high-pass. Right: the same seismograms after the deconvolution. Each line is scaled to its S peak. The number at the right is the high-pass corner of the seismogram in Hz. An asterisk marks stations whose ScS went into the wavelet.

| Data set | Pages | As pictures | As one file |
|---|---|---|---|
{chr(10).join(lines)}

The pictures show in every browser. A PDF link hands over the file itself, to be opened on the reader's computer: GitHub's own PDF viewer uses another web address, which some networks and browser extensions block. How the seismograms are made: [Methods](../METHODS.md). Which records are missing, and why: [Data](../DATA.md).
""" + END.replace("](", "](../"))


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
             ("Stations of other continents: download", ("download, world",)), ("Shallower earthquakes: download", ("download, 100-218 km",)), ("Last records of Northern California, from the cloud copy", ("download, NCEDC cloud copy",)),
             ("Seismograms of the other continents and of the shallower earthquakes", ("seismograms, world", "seismograms, 100-218 km")), ("Worldwide figures and their test", ("figures, world", "test of the moveout", "cross-sections with their strips", "cross-sections with their strips, world")),
             ("Test of the red band and data of Avants et al. (2006)", ("figures, edge", "figures, edge from Vanuatu", "red band with its strip", "figures, hard and soft limits", "test of the level, Avants", "figures, Avants", "synthetic seismograms, slow province")),
             ("Data supplements", ("supplement, original", "supplement, avants", "supplement, modern", "supplement, expanded", "supplement, world", "supplement, middle")), ("PDF files as pictures", ("pictures of PDF files",)))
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

Steps in one line partly run at the same time, so their times do not add up. The download is the slow step: EarthScope sends about {t['rate']} seismograms per minute. Everything after it takes {t['rest']}, when the synthetic seismograms are there already. Every run is in [logs/runs.csv](logs/runs.csv): start, seconds, CPU-seconds, memory and exit code.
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
| Newer data | \u2013 | {n['area']['Version 1']['earthquakes']} earthquakes of South America, stations west of 105\u00b0W, {n['area']['Version 1']['seismograms']} seismograms | {n['area']['Version 2']['earthquakes']} earthquakes around the Pacific, all of North America, {n['area']['Version 2']['seismograms']:,} seismograms. With stations of [all continents](questions/3_globe.md): {n['globeUsed']} seismograms of {n['globeEvents']} earthquakes | [Data sets](differences/1_data_sets.md) |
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
Empty rows: stations used by one version only. [Full captions](../figures/compare/README.md) \u00b7 [All seismograms of version 2](../supplements/original/README.md)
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

## Earlier studies of the new regions

- Ford, S. R., Garnero, E. J. & McNamara, A. K. (2006). A strong lateral shear velocity gradient and anisotropy heterogeneity in the lowermost mantle beneath the southern Pacific. *J. Geophys. Res.* 111. [doi:10.1029/2004JB003574](https://doi.org/10.1029/2004JB003574). *Width of the southern margin of the Pacific province, for comparison.*
- Gaherty, J. B. & Lay, T. (1992). Investigation of laterally heterogeneous shear velocity structure in D\u2033 beneath Eurasia. *J. Geophys. Res.* 97, 417\u2013435. [doi:10.1029/91JB02347](https://doi.org/10.1029/91JB02347). *Height of the reflector beneath Eurasia, for comparison.*
- He, Y. & Wen, L. (2009). Structural features and shear-velocity structure of the "Pacific Anomaly". *J. Geophys. Res.* 114. [doi:10.1029/2008JB005814](https://doi.org/10.1029/2008JB005814). *Height and velocity of the Pacific province, for comparison.*
- He, Y. & Wen, L. (2012). Geographic boundary of the "Pacific Anomaly" and its geometry and transitional structure in the north. *J. Geophys. Res.* 117. [doi:10.1029/2012JB009436](https://doi.org/10.1029/2012JB009436). *Northern edge of the Pacific low-velocity province.*
- Ni, S., Tan, E., Gurnis, M. & Helmberger, D. (2002). Sharp sides to the African superplume. *Science* 296, 1850\u20131852. [doi:10.1126/science.1070698](https://doi.org/10.1126/science.1070698). *Width of the side of the African province, for comparison.*
- Ritsema, J., Garnero, E. & Lay, T. (1997). A strongly negative shear velocity gradient and lateral variability in the lowermost mantle beneath the Pacific. *J. Geophys. Res.* 102, 20395\u201320411. [doi:10.1029/97JB01507](https://doi.org/10.1029/97JB01507). *Model M1, the reference model of Avants et al. (2006).*
- Weber, M. & Davis, J. P. (1990). Evidence of a laterally variable lower mantle structure from *P*- and *S*-waves. *Geophys. J. Int.* 102, 231\u2013255. [doi:10.1111/j.1365-246X.1990.tb00544.x](https://doi.org/10.1111/j.1365-246X.1990.tb00544.x). *Height of the reflector beneath northern Siberia, for comparison.*
- Zhao, C., Garnero, E. J., McNamara, A. K., Schmerr, N. & Carlson, R. W. (2015). Seismic evidence for a chemically distinct thermochemical reservoir in Earth's deep mantle beneath Hawaii. *Earth Planet. Sci. Lett.* 426, 143\u2013153. [doi:10.1016/j.epsl.2015.06.012](https://doi.org/10.1016/j.epsl.2015.06.012). *Broadened S waves at the edges of the Pacific low-velocity province.*

## Tomography models

- Grand, S. P. (2002). Mantle shear-wave tomography and the fate of subducted slabs. *Phil. Trans. R. Soc. Lond. A* 360, 2475\u20132491. [doi:10.1098/rsta.2002.1077](https://doi.org/10.1098/rsta.2002.1077). *Model UT; [file](https://doi.org/10.17611/DP/9991714).*
- M\u00e9gnin, C. & Romanowicz, B. (2000). The three-dimensional shear velocity structure of the mantle from the inversion of body, surface and higher-mode waveforms. *Geophys. J. Int.* 143, 709\u2013728. [doi:10.1046/j.1365-246X.2000.00298.x](https://doi.org/10.1046/j.1365-246X.2000.00298.x). *Model UCB; [file](https://doi.org/10.17611/DP/9991689).*
- Ritsema, J. & van Heijst, H. J. (2000). Seismic imaging of structural heterogeneity in Earth's mantle: evidence for large-scale mantle flow. *Sci. Prog.* 83, 243\u2013259. [PubMed 11077479](https://pubmed.ncbi.nlm.nih.gov/11077479/) (no DOI). *Model CIT (S20RTS).*

## Networks

"""


def references(n, t):
    write("REFERENCES.md", REFERENCES + networks() + END)


def networks():
    """Networks of all good seismograms, with their references from the FDSN list (data/networks.json)."""
    path = HERE / "data/networks.json"
    if not path.is_file():
        return "*(list of networks not made yet)*\n"
    lines = []
    for q in json.loads(path.read_text()):
        temporary = q["code"][0].isdigit() or q["code"][0] in "XYZ"
        years = f" ({q['start']}\u2013{q['end'] or 'now'})" if temporary and q["start"] else ""
        lines.append(f"- **{q['code']}**{years}: {q['name'] or 'not in the FDSN list'}. " + (f"[doi:{q['doi']}](https://doi.org/{q['doi']}). " if q["doi"] else "No DOI. ") + f"{q['seismograms']:,} seismograms.")
    return "\n".join(lines) + "\n"


def times(n):
    """Measured times, as words."""
    use = runs()
    zero = (0.0, 0.0, 0.0)
    wanted = int(n["bigWanted"].replace(",", ""))
    down = max((v[0] for k, v in use.items() if k == "download, all"), default=0.0)
    path = HERE.parent / "raw/waves/progress.json"
    down = json.loads(path.read_text()).get("total_seconds", down) if path.is_file() else down
    rate = 60 * wanted / down if down else 250.0
    more = sum(use.get(k, zero)[0] for k in ("download, world", "download, 100-218 km"))      # the other continents and the shallower earthquakes
    process = use.get("seismograms, expanded", zero)
    path = HERE / "logs/rebuilds.csv"                      # the last complete run of rebuild.sh with all records on disk
    whole = [float(r["seconds"]) for r in csv.DictReader(open(path)) if r["first_step"] in ("records", "expanded") and r["outcome"] == "all steps finished"] if path.is_file() else []
    made_once = wall(sum(v[0] for k, v in use.items() if k.startswith(("synthetic seismograms", "layered model"))))
    return dict(synthetics=made_once, smallDownload="less than a minute", bigDownload=f"about {max(1, round(700 / rate))} min", bigProcess=f"about {max(1, round(700 * process[1] / wanted))} s on one CPU" if process[1] else "seconds",
                image=f"about {max(1, round(use.get('figures, modern', zero)[0] / 60))} min", downloadAll=f"about {(down + more) / 3600:.0f} hours" if down else "hours", rest=f"about {round(whole[-1] / 60)} minutes" if whole else "less than an hour", rate=f"{rate:.0f}")


def macros(n, t):
    """The same numbers for the two LaTeX documents: q_south_S becomes \\nqsouthS."""
    lines = [f"\\newcommand{{\\m{captions.word(k)}}}{{{captions.tex(str(v))}}}\n" for k, v in (n | {f"time_{k}": v for k, v in t.items()}).items() if isinstance(v, (str, int))]
    for i in (1, 2):
        lines += [f"\\newcommand{{\\marea{'xab'[i]}{k}}}{{{v:,}}}\n" for k, v in n["area"][f"Version {i}"].items()]
    (HERE / "report").mkdir(exist_ok=True)
    (HERE / "report/numbers_all.tex").write_text("% Written by programs/pages.py from the result files. Do not edit.\n" + "".join(lines))


def status_results(n, t):
    """Main results for the status page. The first line is the time of a full run."""
    write("data/status_results.txt", f"""{t['downloadAll'].capitalize()} for the download of all records, then {t['rest']} for everything else. Synthetic seismograms, made once: {t['synthetics']}. A new earthquake: about half an hour. [Timeline](TIMELINE.md)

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
| Expanded: stations of North America | {n['bigEvents']} | {n['bigUsed']} |
| The whole globe: stations of all continents | {n['globeEvents']} | {n['globeUsed']} |

[Results with figures](RESULTS.md) \u00b7 [Open questions](Open_questions.md) \u00b7 [Decisions](Working_Decisions.md)
""")


def direct_pdfs():
    """GitHub shows a PDF file in a viewer of another web address, which some networks and browsers block. With ?raw=true the link hands over the file itself."""
    for page in [p for p in HERE.rglob("*.md") if ".git" not in p.parts]:
        old = page.read_text()
        new = re.sub(r"\]\((?!http)([^)\s?]+\.pdf)\)", r"](\1?raw=true)", old)
        if new != old:
            page.write_text(new)


def check_links():
    """Print every link on a page that leads to a file or folder that does not exist."""
    broken = []
    for page in sorted([*HERE.glob("*.md"), *HERE.glob("differences/*.md"), *HERE.glob("questions/*.md"), *HERE.glob("figures/*/*.md"), *HERE.glob("supplements/**/*.md"), HERE / "version1/README.md", *HERE.rglob("*_pages/*.md")]):
        for target in re.findall(r"\]\(([^)#\s]+)[^)]*\)", page.read_text()):
            if not target.startswith(("http", "mailto:")) and not (page.parent / target.split("?")[0]).exists():
                broken.append(f"{page.relative_to(HERE)} -> {target}")
    print("links between pages: all lead somewhere" if not broken else "!! links that lead nowhere:\n  " + "\n  ".join(broken))


def main():
    n = numbers()
    t = times(n)
    macros(n, t)
    question_pages.main()
    for page in (readme, results, methods, data_page, timeline, differences, references, supplements_page, status_results):
        page(n, t)
    direct_pdfs()
    check_links()


if __name__ == "__main__":
    main()
