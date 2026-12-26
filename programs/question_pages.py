"""Three pages that answer questions of the investigator (December 2026), with every number from the result files.

  python3 programs/question_pages.py

  questions/1_red_band.md     Is the red band in section P2-P2' real?                    figures_edge.py
  questions/2_avants_2006.md  Why do the stacks differ from Avants et al. (2006)?        figures_avants.py
  questions/3_globe.md        Where on the globe are the data dense enough?              figures_world.py
"""
from collections import Counter
import csv
import json
from statistics import median

import numpy as np

from style import HERE

READ = lambda name: json.loads((HERE / "data" / name).read_text())
TABLE = lambda name: list(csv.DictReader(open(HERE / "data" / name)))
AVANTS = "[Avants et al. (2006)](https://doi.org/10.1029/2004JB003270)"
END = "\n\n[Landing page](../README.md) \u00b7 [Results](../RESULTS.md) \u00b7 [Open questions](../Open_questions.md) \u00b7 [References](../REFERENCES.md)\n"
WORLD = ("expanded", "world", "middle")
TONGA, DASH = "Tonga\u2013Fiji", "\u2013"
LABELS = {"expanded": "Stations of North America, earthquakes 218\u2013610 km deep", "world": "Stations of all other continents, earthquakes 218\u2013610 km deep", "middle": "Stations of all continents, earthquakes 100\u2013218 km deep"}


def km(value):
    return f"{value:.0f} km" if value is not None else "\u2013"


def signed(x, digits=0):
    text = f"{x:+.{digits}f}"
    return (text if text.strip("+-0.") else text[1:]).replace("-", "\u2212")              # a rounded zero gets no sign


COCOS = "Cocos\u2013Caribbean"


def kept(name):
    """Share (%) of the amplitude that an example stack of test_moveout.py keeps with mixed times: at the peak of a reflector, or 150-300 km above the core at the red band."""
    q, first = READ("test_moveout.json")["examples"][name], -200
    at = lambda km: (km - first) // 5                                       # the stacks start 200 km below the core, in steps of 5 km
    near = range(at(110), at(450))
    peak = max((k for k in near if q["right"][k] is not None), key=lambda k: q["right"][k])
    use = [peak] if name in ("Siberia", COCOS) else range(at(150), at(300) + 1)
    return f"{100 * sum(q['mixed'][k] for k in use) / sum(q['right'][k] for k in use):.0f}"


def crossing():
    """One line about the same place seen from another direction, when the earthquakes 100-218 km deep are there (figures_edge.py crossing)."""
    path = HERE / "data/edge_crossing.json"
    if not path.is_file():
        return "- All seismograms that reflect at the red band come from Tonga\u2013Fiji. Another direction would show whether the effect belongs to the place or to the path. Earthquakes 100 to 218 km deep in Vanuatu, recorded in California, cross the same place.\n"
    q = json.loads(path.read_text())
    there = lambda k: f"{100 * q[k]['median']:.0f}% (95%: {signed(100 * q[k]['low'])} to {signed(100 * q[k]['high'])}; {q[k]['seismograms']} seismograms of {q[k]['earthquakes']} earthquakes)"
    return f"- **The same place from another direction.** Vanuatu earthquakes recorded in {q['stations_in']} reflect within {q['within_degrees']:g}\u00b0 of the red band. Their level between S and ScS is {there('Vanuatu')}, against {there('Tonga')} for Tonga\u2013Fiji. {q['meaning']} No other paths in the worldwide data cross this place.\n"


def section_test():
    """Table of the mixed-times test for every section: median share of the strongest amplitude that stays."""
    lines = []
    for name, q in READ("moveout_sections.json").items():
        use = [k for k, (true, top) in enumerate(zip(q["reflection_would_keep"], q["strongest_percent_of_S"])) if true <= 0.6 and top >= 3]
        if not use:
            continue
        share, true, top = (median(q[key][k] for k in use) for key in ("share_kept", "reflection_would_keep", "strongest_percent_of_S"))
        verdict = "a reflection" if share < 0.35 else "a reflection on a tail of S" if share < 0.5 else "**mostly the tail of S**"
        prime = "" if name.startswith("W") else f"\u2013{name}\u2032"
        lines.append(f"| {name}{prime} | {q['region']} | {top:.0f}% of S | {100 * share:.0f}% | {100 * true:.0f}% | {verdict} |\n")
    return "".join(lines)


def limits():
    """Table row and figure about the hard limits of the first images, when the figure is there."""
    if not (HERE / "data/edge_limits.json").is_file():
        return ""
    d = READ("edge_limits.json")
    a, b = d["Arctic hard"], d["Arctic soft"]
    return f"""| Limits of the image | In the first version, a seismogram stopped adding all at once where its scattered wave came too late or its ray ended. Beneath the Arctic coast this alone made a vertical edge: a jump of {a['jump']}% of S between two points {a['spacing_km']} km apart. With soft limits the largest jump there is {b['jump']}%. The red band is there in both versions | figure below |

![Hard and soft limits](../figures/expanded/edge_limits.png)

*Left: hard limits, as in the figure of the question. Right: soft limits, used now. [Full caption](../figures/expanded/README.md)*
"""


def red_band():
    d = READ("edge.json")
    level = {q["azimuth"]: q for q in d["azimuth"]}
    coast = d["coast"]
    line = d["line"]
    near = lambda x: min(line, key=lambda q: abs(q["km"] - x))
    before, peak, middle = near(243), max((q for q in line if q["km"] < 1000), key=lambda q: q["percent"]), near(1215)
    model, times = READ("province.json"), {q["azimuth"]: q for q in d["times"]}
    share = lambda name: f"{100 * model[name]['level']:.0f}%"
    percent = lambda q: f"{signed(q['percent'])}% (95%: {signed(q['low'])} to {signed(q['high'])})"
    others = ", ".join(f"{name} {signed(100 * q['median'])}% ({q['seismograms']} seismograms of {q['earthquakes']} earthquakes)" for name, q in coast.items() if name != TONGA)
    parts = {name: [q for q in d["sampling"] if a <= q["km"] <= b] for name, a, b in (("blue", 0, 300), ("red", 450, 750), ("middle", 1050, 1500), ("end", 1800, 2400))}
    reach = lambda name: f"{min(q['distance'][0] for q in parts[name]):.0f}\u2013{max(q['distance'][1] for q in parts[name]):.0f}\u00b0"
    end = parts["end"]
    return f"""# Is the red band in section P2\u2013P2\u2032 real?

*Question of the investigator about panel e of the [cross-sections through the expanded image](../figures/expanded/sections.png): is it the large low-velocity province, or an artifact of the sampling?*

**Short answer. It is not a reflector. It is the sharp-looking trace of something real: the Pacific low-velocity province.** S waves to the coast of British Columbia graze the province and arrive with a long, slow end. The image takes that end for energy scattered from D\u2033 and paints it red at all heights. Neighboring paths to the interior of Alaska pass outside. The straight, sharp sides came from three things: the sampling, the color scale, and hard limits in the imaging program. These limits are soft now.

![The sections with right and with mixed reading times](../figures/expanded/control.png)

*The direct test. Left: the sections, made from stacks for flat reflectors. Right: the same seismograms, but each one read at the delays that belong to another one of the same place. A reflection is destroyed by this. What stays follows S at a fixed delay. The reflectors beneath the Cocos plate and the North Pacific (a\u2013d, i\u2013l) disappear on the right. The red band and the right end of P2\u2013P2\u2032 (g, h) do not. [Full caption](../figures/expanded/README.md)*

![Tests of the red band](../figures/expanded/edge.png)

*[Full caption](../figures/expanded/README.md)*

## What the tests show

| Test | Result | Panel |
|---|---|---|
| Which stations make each part? | One source region, Tonga\u2013Fiji, for the whole line. Left end (blue): interior of Alaska. Red band: a thin chain of stations on the coast of British Columbia and southeast Alaska. Middle: contiguous United States | a |
| Level between S and ScS against azimuth | {100 * level[14]['median']:.0f}% of S at 14\u00b0, {100 * level[22]['median']:.0f}% at 22\u00b0, **{100 * level[26]['median']:.0f}% at 26\u00b0 and {100 * level[30]['median']:.0f}% at 30\u00b0**, {100 * level[38]['median']:.0f}% at 38\u00b0. The change takes 4 to 8 degrees of azimuth: fast, but not a jump | b |
| The same coastal stations, other earthquakes | Tonga\u2013Fiji {signed(100 * coast[TONGA]['median'])}% ({coast[TONGA]['seismograms']} seismograms). Others: {others}. So the stations are not the main cause, although the other groups are small | c |
| Shape of the seismograms | On the coast the level stays high all the way from S to ScS. A reflector would give a pulse that moves with distance | d |
| Real change along the line, 200\u2013350 km above the core | {percent(before)} at {before['km']} km, {percent(peak)} at {peak['km']} km, {percent(middle)} at {middle['km']:,} km. The color scale is full red at +9% and full blue at \u22121.2%, so a smooth change of a few percent looks like a wall | e, f |
| Number of seismograms | It drops to {min(q['seismograms'] for q in line if 300 < q['km'] < 800):,} at the edge between the Alaskan and the coastal stations | g |
| The stack with mixed times | Every seismogram is read at the delays that belong to another station's distance. The red band loses nothing: its amplitude is {kept('Red band, central Pacific')}% of that with the right times. Where there is a reflector, {kept(COCOS)}% are left (Cocos plate) and {kept('Siberia')}% (Siberia). So the red energy follows S at a fixed delay. A reflection does not | [figure above](../figures/expanded/control.png) |
| Distances of the stations | {reach('blue')} in the blue part at the left end and {reach('red')} in the red band. So the sharp boundary between them does not come from a change of distance. In the middle of the line it is {reach('middle')} | |
| The right end, beyond {end[0]['km']:,} km | A sampling artifact. Only {end[0]['seismograms']} seismograms reflect near {end[0]['km']:,} km, and {end[-1]['seismograms']} near {end[-1]['km']:,} km. All come from Tonga\u2013Fiji to west Texas and Mexico, at nearly one distance ({reach('end')}), and ScS is unusually large there ({100 * end[0]['scs']:.0f}% of S near {end[0]['km']:,} km). From one distance the image cannot tell heights apart: ScS and its sidelobes are smeared along slanted lines | e, g |
| Tomography | All three models enter the low-velocity province within the first few hundred kilometers of the line | h |
{limits()}
![The test with mixed times](../figures/world/moveout.png)

*Panel c is the red band: with mixed times (red line) nothing changes. In panels a and b the reflector is lost. [Full caption](../figures/world/README.md)*

## The same test for all sections

| Section | Region | Strongest amplitude, 110\u2013450 km above the core | Stays with mixed times | A true reflection would keep | So the image shows |
|---|---|---|---|---|---|
{section_test()}
Medians along each line. The result is now drawn as a strip on top of every [section of the expanded data set](../figures/expanded/sections.png) and of the [whole globe](../figures/world/sections.png): white for a reflection, purple for the tail of S. [Control images of the other continents](../figures/world/control.png)

## Can a slow province do this? A calculated test

![Calculated seismograms for a slow province](../figures/expanded/province.png)

*Calculated seismograms (blue) are not data. [Full caption](../figures/expanded/README.md)*

Seismograms were calculated with finite differences for PREM with a slow province above the core, and processed like the data.

- **A tall province gives the same long tail of S.** With a top 600 km above the core, where S to 80\u00b0 turns, and 3% lower velocity, the level between S and ScS is {share('top600_slow3.0_edge42')} to {share('top600_slow3.0_edge50')} of S. Without a province it is {share('PREM')}, and with one only 300 km high about {share('top300_slow3.0_edge50')}. Whether the far edge is sharp or spread over 10\u00b0 makes no difference.
- **The observed level is higher**, {100 * d['parts_level']['coast']['median']:.0f}% (95%: {100 * d['parts_level']['coast']['low']:.0f} to {100 * d['parts_level']['coast']['high']:.0f}). The calculation is a slice along the path. It leaves out waves that go around the province sideways, and in the tomography models the middle of the paths to the coast lies on the northern margin of the province.
- **ScS is late at the same azimuths.** ScS comes {times[26]['median']:.1f} s later after S than in PREM at 26\u00b0, against {times[14]['median']:.1f} s at 14\u00b0 and {times[46]['median']:.1f} s at 46\u00b0. This is a second sign of slow material, independent of the shape of S.

## Why this fits what is known

- Three tomography models put the northern edge of the province where the red band starts.
- [Zhao et al. (2015)](https://doi.org/10.1016/j.epsl.2015.06.012) saw the same effect with deep Fiji\u2013Tonga earthquakes recorded in North America: S waves that pass the edges and the top of the province are broadened, because they travel along several paths at once. They place its top about 600 km above the core.
- [He & Wen (2012)](https://doi.org/10.1029/2012JB009436) mapped the northern edge of this province near 20\u00b0N, 170\u00b0W, with a sharp change of velocity over a short distance.
- **The height and the velocity agree with earlier work.** Along a great arc from eastern Eurasia to southern South America, [He & Wen (2009)](https://doi.org/10.1029/2008JB005814) found the western part of the province at least 740 km high and 3.0 to 3.5% slow (5% in the lowest 100 km), and the eastern part, beneath the middle of the Pacific, at least 340 km high and 3% slow. The calculation above needs a top at about 600 km and 3%.
- **Such provinces do have sharp sides.** On the eastern side of the African one the change is less than 50 km wide ([Ni et al., 2002](https://doi.org/10.1126/science.1070698)). Beneath the southern Pacific the waveforms change within less than 300 km ([Ford et al., 2006](https://doi.org/10.1029/2004JB003574)). Here the level changes over 4 to 8\u00b0 of azimuth, which is about 160 to 320 km at the reflection points of ScS. So a fast change is real, but the image drew it sharper than the data can show.

## What is not settled

- Nothing should be read from the colors of the right end of the line. It is now marked with crosses.
- **The height of the province comes from the shape of S alone.** The test shows that a tall province is needed, and that it explains about half of the effect. The tomography models show slow material here only in the lowest 200 to 300 km. They are smooth, so a tall and narrow margin could be hidden in them. Three-dimensional synthetics would be the next step.
{crossing()}
**Changed in the figures of the sections:** seismograms now fade out at the limits of the image instead of stopping at once. The strip on top shows the result of the test with mixed times. Crosses mark every place where the 95% range is wider than 5% of S to both sides. White lines show the amplitude where the color scale ends. [Cross-sections](../figures/expanded/sections.png)
"""


def noisy():
    """One sentence on the seismograms that the checks reject, from the last line of the test (test_avants_level.py)."""
    table = READ("avants_level.json")
    first, last = table[0], table[-1]
    if "noisy" not in last["choice"]:
        return ""
    g = lambda q: f"{q['bins']['G']['at_290_km']:.2f}"
    return f"The last line answers another question: the authors kept more seismograms than the checks here do. With {last['used'] - first['used']} noisy or ringing ones added, the median correlation goes from {first['median_correlation']:.2f} to {last['median_correlation']:.2f}, and the peak of bin G at 290 km {'stays at ' + g(last) if g(first) == g(last) else 'goes from ' + g(first) + ' to ' + g(last)} of ScS." + (" So the checks do not cause the differences." if last['median_correlation'] <= first['median_correlation'] else "")


def lost_records():
    """The records of Avants et al. (2006) that no data center has, by name, and the reasons why others fail the checks."""
    path = HERE / "data/avants_missing.json"
    if not path.is_file():
        return ""
    lost, days = json.loads(path.read_text()), {}
    for q in lost:
        if q["reason"] == "no record":
            days.setdefault(q["date"], []).append(q["station"] + (f" ({q['bin']})" if q["bin"] else " (outside the bins)"))
    why = Counter(q["reason"] for q in lost if q["reason"] != "no record")
    return ("\n**Missing at the data centers, by earthquake (bin in brackets):** " + "; ".join(f"{day}: {', '.join(v)}" for day, v in days.items()) + ".\n\n"
            "**Fail the checks:** " + ", ".join(f"{reason} ({count})" for reason, count in why.most_common()) + ". One line for every seismogram, with its reason: [data/traces_avants.csv](../data/traces_avants.csv).\n")


def avants():
    d, rows = READ("avants_bins.json"), TABLE("traces_avants.csv")
    late = any(q["waiting"] for q in d.values())                   # records that have not arrived yet
    bins = "".join(f"| {k} | {q['published']} | {q['used']} | {q['failed']} | {q['missing']} | {str(q['waiting']) + ' | ' if late else ''}{q['published_peak_km']:.0f} km | {q['same_data_peak_km']:.0f} km | {signed(q['correlation_60_400_km'], 2).replace('+', '')} | {signed(q['published_at_290_km'], 2)} | {signed(q['same_data_at_290_km'], 2)} | {signed(q['newer_at_290_km'], 2)} | {q['newer']:,} |\n".replace("+-", "-") for k, q in d.items())
    used, waiting = sum(r["used"] == "1" for r in rows), sum(q["waiting"] for q in d.values())
    lost = Counter(r["reason"] for r in rows if r["used"] != "1")
    agree = sorted((q["correlation_60_400_km"], k) for k, q in d.items())
    good, bad = [k for c, k in agree if c >= 0.5], [k for c, k in agree if c < 0.5]
    text = "" if not waiting else f" **{waiting} more wait at the Northern California center (NCEDC), whose web service has not answered since 25 December 2026, 21:43 PST.** The download goes on by itself when it answers."
    G, D = d["G"], d["D"]
    level = "".join(f"| {q['choice']} | {q['used']} | {signed(q['median_level'], 2)} | {q['median_correlation']:.2f} |\n" for q in READ("avants_level.json"))
    lower = {k: -q["published_minus_same_60_400_km"] for k, q in d.items() if q["published_minus_same_60_400_km"] < -0.03}
    same_height = [k for k, q in d.items() if abs(q["published_peak_km"] - q["same_data_peak_km"]) <= 30]
    three = lambda q: f"{signed(q[0], 2)} ({signed(q[1], 2)} to {signed(q[2], 2)})"
    tail = "".join(f"| {k} | {signed(q['newer_at_290_km'], 2)} | {three(q['newer_mixed_at_290_km'])} | {signed(q['newer_at_290_km'] * q['newer_reflection_would_keep'], 2)} | {signed(q['same_data_at_290_km'], 2)} | {three(q['same_data_mixed_at_290_km'])} | {signed(q['same_data_at_290_km'] * q['same_data_reflection_would_keep'], 2)} |\n" for k, q in d.items())
    above = [k for k, q in d.items() if q["newer_at_290_km"] > q["newer_mixed_at_290_km"][2]]
    left = max(d, key=lambda k: d[k]["newer_at_290_km"] - d[k]["newer_mixed_at_290_km"][0])
    most = d[left]["newer_at_290_km"] - d[left]["newer_mixed_at_290_km"][0]
    return f"""# Why do the stacks differ from Avants et al. (2006)?

*Question of the investigator about the [nine bins beneath the central Pacific](../figures/expanded/central.png): make the figure again with only the data that {AVANTS} used, and show what is missing.*

**Short answer. With their data, the stacks here look like theirs. The difference comes from the data, not from the processing.** Their bins held 17 to 82 seismograms from 1990\u20132001. Each bin now has {min(q['newer'] for q in d.values()):,} to {max(q['newer'] for q in d.values()):,} newer ones. In the newer stacks most of the amplitude at 290 km follows S at a fixed delay, like a tail of S and unlike a reflection. The strong peak of bin G is not in the newer data.

![The nine bins with the same data, with newer data, and as published](../figures/expanded/avants.png)

*[Full caption](../figures/expanded/README.md)*

## Which data they used, and what is here

Their paper gives the number of seismograms (442) and earthquakes (37), but no list. The list was recovered from the reflection points in their Figure 2a and checked with the station map in their auxiliary Figure S1.

| | |
|---|---|
| Seismograms identified | {len(rows)} of 442, from {len({r['event'] for r in rows})} earthquakes (paper: 37) |
| Pass the checks here | {used}, {sum(q['used'] for q in d.values())} of them in the nine bins |
| Record here, but fails the checks (noise, ringing, unclear ScS) | {sum(v for k, v in lost.items() if k != 'no record')} |
| No record at the data centers, or not received | {lost['no record']} |
{lost_records()}
Where many reflection points overlap in their figure, several seismograms can hide under one symbol. All that fit were taken, so a bin can hold more candidates here than the number printed in the paper (bin E).{text}

## Bin by bin

Highest amplitude: its height above the core, between 120 and 350 km. The last amplitudes are at 290 km, as a share of ScS.

| Bin | Published number | Used here | Fail | No record | {'Waiting | ' if late else ''}Highest amplitude, published | Highest amplitude, same data | Correlation with the published stack (60\u2013400 km) | Published | Same data | Newer data | Newer seismograms |
|---|---|---|---|---|---|---|---|---|---|---|---|{'---|' if late else ''}
{bins}
## Reflection, or tail of S?

The [red band](1_red_band.md) showed that a long tail of S can look like a reflector. The delay of a reflection after S changes with distance; a tail has the same delay everywhere. So every seismogram was also read at the delays that belong to another seismogram of its bin (mixed times). A reflection is mostly lost then, a tail stays. Amplitudes at 290 km, as a share of ScS, with the 95% range of 100 mixed stacks:

| Bin | Newer data | Newer data, mixed times | A true reflection would leave | Same data | Same data, mixed times | A true reflection would leave |
|---|---|---|---|---|---|---|
{tail}
- **In the newer data most of this amplitude is the tail of S.** In {9 - len(above)} of the nine bins the stack with the right times is not higher than the mixed stacks. At most {most:.2f} of ScS (bin {left}) can be a reflection.
- **The strong peak of bin G is at least partly the tail of S too.** With mixed times {G['same_data_mixed_at_290_km'][0]:.2f} of its {G['same_data_at_290_km']:.2f} is left, where a true reflection would leave {G['same_data_at_290_km'] * G['same_data_reflection_would_keep']:.2f}. With {G['used']} seismograms from nearly the same distance the test cannot say how much is reflected.

## What follows

- **The processing is not the cause.** In {len(good)} of nine bins the stack from the same data correlates with the published one at 0.5 or better{f" (bin {', '.join(bad)}: {', '.join(format(d[k]['correlation_60_400_km'], '.2f') for k in bad)})" if bad else ""}. In {len(same_height)} bins the highest amplitude lies within 30 km of the published height{f" (exceptions: {' and '.join(k for k in d if k not in same_height)})" if len(same_height) < 9 else ""}.
- **One difference is systematic.** In {len(lower)} of the nine bins the published stack lies lower between 60 and 400 km, by {median(lower.values()):.2f} of ScS in the median and by {max(lower.values()):.2f} in bin {max(lower, key=lower.get)}. The peaks agree, the level does not. The paper names the reason: its high-pass filter shifts the level. Here the source wavelet goes through the same filter as the records, which takes most of the shift away again. With an unfiltered wavelet the difference nearly disappears ([test](#the-level-of-the-stacks)).
- **Bin G rests on few seismograms.** Its peak is {G['published_at_290_km']:.2f} of ScS in the paper and {G['same_data_at_290_km']:.2f} here from {G['used']} of the same seismograms. With {G['newer']:,} newer seismograms of {G['newer_earthquakes']} earthquakes it is {G['newer_at_290_km']:.2f} (95%: {G['newer_range_at_290_km'][0]:.2f} to {G['newer_range_at_290_km'][1]:.2f}). The paper itself says that stacks of fewer than 15 seismograms can change with a single one, and that more than 30 are needed for a stable stack.
- **Bin D is weaker in the newer data.** {D['published_at_290_km']:.2f} in the paper, {D['newer_at_290_km']:.2f} (95%: {D['newer_range_at_290_km'][0]:.2f} to {D['newer_range_at_290_km'][1]:.2f}) in the newer data.
- **Part of the peaks is the end of the S pulse.** In bins B, D, G and H the readings above {min(q['less_than_6_s_after_S_above_km'] for k, q in d.items() if k in 'BG'):.0f} to {d['H']['less_than_6_s_after_S_above_km']:.0f} km come less than 6 s after S (gray in the figure). A wavelet that is a little too short leaves energy there.

## The level of the stacks

Their seismograms were made again with other choices, and stacked in the nine bins. Level: published stack minus the stack made here, mean between 60 and 400 km, as a share of ScS. Both numbers are medians of the nine bins.

| Choice | Seismograms | Level | Correlation |
|---|---|---|---|
{level}
The level of the published stacks lies between those of the two unfiltered choices, so the filter explains it. The peaks depend little on these choices. {noisy()} Version 2 keeps its recipe, because it comes closest to the published image of the Cocos region ([test of the choices](../figures/compare/README.md)).

## Differences that remain

- Their stacks use the slower model M1 ([Ritsema et al., 1997](https://doi.org/10.1029/97JB01507)) as reference, as do the "published" and "same data" curves here. In stacks with PREM, as in the [other figure](../figures/expanded/central.png), the same reflector appears lower.
- Their checks were made by eye. Here they are automatic, and they reject {sum(v for k, v in lost.items() if k != 'no record')} seismograms that the paper kept. The table above shows what happens when the noisy ones stay in ([test](#the-level-of-the-stacks)).
"""


def globe():
    regions, cover, mixed = READ("world_regions.json"), TABLE("world_coverage.csv"), READ("test_moveout.json")["all"]
    speed, right = READ("world_speed.json"), READ("world_corrected.json")
    general = READ("general_heights.json")["models"]
    read = lambda m, ref: f"{m['true'] + m['middle'][ref]:.0f} km ({m['true'] + m['near'][ref]:.0f} to {m['true'] + m['far'][ref]:.0f})"
    models = "\n".join(f"| {m['true']} km{', faster above it too' * (m['factor_above'] != 1)} | {signed(m['middle']['scs_minus_s'], 1)} s | {read(m, 'S')} | {read(m, 'ScS')} |"
                       for m in sorted(general.values(), key=lambda m: (m["factor_above"], abs(m["true"] - 270), m["middle"]["scs_minus_s"])))
    wrong = " to ".join(str(q) for q in sorted(set(right["error_if_gained_above_km"].values())))
    fixed = lambda name: "\u2013" if right["regions"].get(name, {"places": 0})["places"] < 5 else f"{right['regions'][name]['S']} km / {right['regions'][name]['ScS']} km"
    sets = [name for name in WORLD if (HERE / f"data/traces_{name}.csv").is_file()]
    lines = []
    total = Counter()
    for name in sets:
        rows = TABLE(f"traces_{name}.csv")
        good = [r for r in rows if r["used"] == "1"]
        got = sum(r["reason"] != "no record" for r in rows)
        total += Counter(wanted=len(rows), received=got, used=len(good))
        lines.append(f"| {LABELS[name]} | {len({r['event'] for r in rows})} | {len(rows):,} | {got:,} | {len(good):,} | {len({r['station'] for r in good}):,} |\n")
    every = [r for name in sets for r in TABLE(f"traces_{name}.csv") if r["used"] == "1"]
    lines.append(f"| **All** | {len({r['event'] for r in every})} with good seismograms | {total['wanted']:,} | {total['received']:,} | **{len(every):,}** | {len({r['station'] for r in every}):,} |\n")
    show = "".join(f"| {name} | {q['places']} | {q['most_seismograms']:,} / {q['most_earthquakes']} | {q['S']['found']} / {q['ScS']['found']} | {km(q['S']['median_height']) if q['S']['found'] >= 5 else DASH} / {km(q['ScS']['median_height']) if q['ScS']['found'] >= 5 else DASH} | {signed(q['scs_minus_s_against_prem'], 1)} s | {fixed(name)} |\n" for name, q in regions.items() if q["places"] >= 5)
    pick = lambda where: sorted((r for r in cover if r["stations_in"] == where), key=lambda r: (-int(r["places"]), -int(r["seismograms"])))
    row = lambda r: f"| {r['earthquakes_in']} | {int(r['seismograms']):,} | {r['earthquakes']} | {r['places']} | {r['regions_reached'] or 'none with enough data'} |\n"
    table = lambda where, least: "| Earthquakes in | Good seismograms | Earthquakes | Places reached | Where the waves reflect (places) |\n|---|---|---|---|---|\n" + "".join(row(r) for r in pick(where) if int(r["places"]) >= least)
    places = lambda where: sum(int(r["places"]) for r in pick(where))
    alaska, europe = pick("Alaska and northwestern Canada"), pick("Europe")
    names = lambda part: ", ".join(r["earthquakes_in"] for r in part if int(r["places"]) >= 5)
    number = sum(q["places"] for q in regions.values())
    found = {ref: sum(q[ref]["found"] for q in regions.values()) for ref in ("S", "ScS")}
    small = [r for r in cover if r["stations_in"] not in ("Contiguous US and neighbors", "Alaska and northwestern Canada", "Europe") and int(r["places"]) >= 1]
    small.sort(key=lambda r: -int(r["places"]))
    return f"""# Where on the globe are the data dense enough?

*Question of the investigator: which data outside the contiguous United States can image the top of D\u2033? Is Alaska dense enough? Which earthquakes do European stations see?*

**Short answer. Alaska: yes, for {names(alaska)}. Europe: yes, for {names(europe)}.** With stations of all continents, {len(every):,} good seismograms cover {number:,} places of the core\u2013mantle boundary. A reflector is found at {found['S']:,} of them with S as reference, and at {found['ScS']:,} with ScS.

A place counts when at least 30 good seismograms from at least three earthquakes, with five or more each, reflect within 2.5\u00b0 (150 km at the core). Places are 1.5\u00b0 apart. The method and the checks are those of the [expanded data set](../METHODS.md).

![Earthquakes, stations and reflection points of the whole globe](../figures/world/map.png)

## Which stations see which earthquakes

![Good seismograms by part of the world and source region](../figures/world/coverage.png)

*Upper number: good seismograms. Lower number: places that this combination covers without any other data. [Full caption](../figures/world/README.md)*

### Alaska and northwestern Canada

{table('Alaska and northwestern Canada', 5)}
Alaska became dense when USArray moved there (2014\u20132021). Its stations add the northern and western edges of the central Pacific region and the North Pacific.

### Europe

{table('Europe', 5)}
European stations are the best addition outside America. Their distance from the Japan\u2013Kuril\u2013Okhotsk earthquakes is right for S and ScS, and the waves reflect beneath Siberia and the Arctic Ocean, where earlier studies found a reflector.

### Other continents

| Stations in | Earthquakes in | Good seismograms | Places reached | Where the waves reflect (places) |
|---|---|---|---|---|
{''.join(f"| {r['stations_in']} | {r['earthquakes_in']} | {int(r['seismograms']):,} | {r['places']} | {r['regions_reached']} |{chr(10)}" for r in small[:12])}
## The reflection in the seismograms

![Averaged seismograms of six new regions](../figures/world/records.png)

*Averaged seismograms, in order of the time between S and ScS. Beneath Siberia, the Arctic Ocean, Central Asia and northern Japan (a\u2013d) an arrival between S and ScS draws away from S as ScS does: the reflection from D\u2033. Beneath New Guinea and the western Pacific (e, f), where ScS is late, only the tail of S is seen. [Full caption](../figures/world/README.md)*

## Height of the reflector

![Height of the reflector on the whole globe](../figures/world/heights.png)

| Region | Places | Most seismograms / earthquakes at one place | With a reflector: S / ScS as reference | Median height: S / ScS | ScS\u2013S time against PREM (median) | Corrected height: S / ScS |
|---|---|---|---|---|---|---|
{show}
**Why S and ScS give different heights.** Both look at the same arrival, but count its time from different waves. Where ScS comes early, the height with ScS is lower. At the {right['both']} places where both find a reflector, the difference follows the ScS\u2013S time: {right['slope_km_per_s']:.0f} km for each second, correlation {signed(right['correlation'], 2)}. Layered models predict {right['expected_slope_km_per_s']:.0f} km per second.

![Corrected heights, and the difference between the two heights](../figures/world/corrected.png)

**The corrected heights (last column).** Seven layered models show how far a height read with PREM is off ([program](../programs/general_heights.py)). Each has a reflector at a known height, with a velocity jump of 1.5%, and a velocity below it that brings ScS early or late. Their synthetic seismograms were read like the data, at distances of 70 to 80\u00b0 (in brackets: 65 to 75\u00b0, and 75 to 85\u00b0):

| Reflector in the model | ScS\u2013S time against PREM | Height read with S | Height read with ScS |
|---|---|---|---|
{models}

A straight line through the errors of the first four models is the correction; the other three test it. With it the two heights agree within {right['after_km']} km (median; {right['before_km']} km before). So both phases read the same arrival.

**The main assumption is that the wave gains its time below the reflector.** In the last model the mantle just above the reflector is 1% fast as well (fading out over 300 km). There the corrected heights come out {wrong} km too high. But the heights with S and ScS would then differ by {right['gained_above']['model_km']:.0f} km. At the {right['gained_above']['places']} places with the same ScS\u2013S time the difference is {right['gained_above']['data_km']} km (median), and it is smaller than in this model at {right['gained_above']['fewer']}% of them. This speaks for a gain mostly below the reflector. The last column takes only places where both find a reflector.

Regions with fewer than five places are left out. All places: [data/reflector_heights_world.csv](../data/reflector_heights_world.csv), one line per place with both heights, their 95% ranges and the numbers of seismograms and earthquakes. The corrected heights: [data/reflector_heights_corrected.csv](../data/reflector_heights_corrected.csv), with the ScS\u2013S time that the correction uses.

**The reflector is found where the lowermost mantle is fast.** Where ScS comes at least 1 s early, a reflector is found at {speed['early']['S']}% of {speed['early']['places']} places with S as reference and at {speed['early']['ScS']}% with ScS. Where ScS comes at least 1 s late, it is {speed['late']['S']}% and {speed['late']['ScS']}% of {speed['late']['places']} places. This is what a phase change does that sits higher in cold (fast) mantle and lies close to the core, or is missing, in hot (slow) mantle. Two cautions: in slow regions S has a longer tail, which can hide a weak reflection, and neighboring places share many seismograms.

![ScS\u2013S times against PREM, and the share of places with a reflector](../figures/world/speed.png)

**How often would noise or the tail of S pass for a reflector?** The delay of a reflection after S changes with distance, because it is a nearly fixed share of the time between S and ScS. Echoes and the tail of S have a fixed delay. So every seismogram was read at the delays that belong to another station of the same place. With these mixed times {mixed['S']['false_alarms']:.0f} places pass the rules with S as reference and {mixed['ScS']['false_alarms']:.0f} with ScS. With the right times it is {mixed['S']['found']} and {mixed['ScS']['found']}, and at {mixed['S']['confirmed']} and {mixed['ScS']['confirmed']} of these the peak is higher than in 95% of the mixed stacks. [Figure](../figures/world/moveout.png)

**Compared with earlier work.** Beneath northern Siberia, [Weber & Davis (1990)](https://doi.org/10.1111/j.1365-246X.1990.tb00544.x) placed the reflector about 290 km above the core, from Kuril earthquakes at the Gr\u00e4fenberg array in Germany. [Gaherty & Lay (1992)](https://doi.org/10.1029/91JB02347) found the same height from SH waves between the Arctic Ocean near Novaya Zemlya and northern India, with places where the reflection is missing. Here the median beneath Siberia is {km(regions['Siberia']['S']['median_height'])} with S as reference and {km(regions['Siberia']['ScS']['median_height'])} with ScS, from {regions['Siberia']['S']['found']} and {regions['Siberia']['ScS']['found']} of {regions['Siberia']['places']} places. Corrected, it is {fixed('Siberia').replace(' / ', ' (S) and ')} (ScS). Beneath Alaska, [Young & Lay (1990)](https://doi.org/10.1029/JB095iB11p17385) placed the reflector 243 km above the core. Here the corrected medians from the North Pacific to Alaska are {fixed('North Pacific–Alaska').replace(' / ', ' (S) and ')} (ScS).

## Data sets

| | Earthquakes | Seismograms wanted | Received | Pass the checks | Stations |
|---|---|---|---|---|---|
{''.join(lines)}
The records come from {sum(q['received'] > 0 for q in READ('deliveries.json').values())} public data centers. [Centers, networks and credits](../DATA.md)

## What is missing

- **Japan's F-net and Taiwan's network.** F-net is public but needs its own account, which the user would have to add. The Taiwanese center could not be reached.
- **Only pairs that can help were requested.** A pair was left out when its reflection point lies where even all listed stations together cannot reach 30 seismograms from three earthquakes.
- **Africa, South America and the oceans** have too few long-running stations at the right distances from deep earthquakes.
"""


def main():
    folder = HERE / "questions"
    folder.mkdir(exist_ok=True)
    pages = {"1_red_band.md": (red_band, "edge.json"), "2_avants_2006.md": (avants, "avants_bins.json"), "3_globe.md": (globe, "world_regions.json")}
    for name, (page, needs) in pages.items():
        if (HERE / "data" / needs).is_file():
            (folder / name).write_text(page().strip() + END)
            print("page ready: questions/" + name)


if __name__ == "__main__":
    main()
