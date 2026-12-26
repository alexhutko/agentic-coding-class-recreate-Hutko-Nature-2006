"""Three pages that answer questions of the investigator (December 2026), with every number from the result files.

  python3 programs/question_pages.py

  questions/1_red_band.md     Is the red band in section P2-P2' real?                    figures_edge.py
  questions/2_avants_2006.md  Why do the stacks differ from Avants et al. (2006)?        figures_avants.py
  questions/3_globe.md        Where on the globe are the data dense enough?              figures_world.py
"""
from collections import Counter
import csv
import json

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
    return f"{x:+.{digits}f}".replace("-", "\u2212")


def crossing():
    """One line about the same place seen from another direction, when the earthquakes 100-218 km deep are there (figures_edge.py crossing)."""
    path = HERE / "data/edge_crossing.json"
    if not path.is_file():
        return "- All seismograms that reflect at the red band come from Tonga\u2013Fiji. Another direction would show whether the effect belongs to the place or to the path. Earthquakes 100 to 218 km deep in Vanuatu, recorded in California, cross the same place.\n"
    q = json.loads(path.read_text())
    there = lambda k: f"{100 * q[k]['median']:.0f}% (95%: {signed(100 * q[k]['low'])} to {signed(100 * q[k]['high'])}; {q[k]['seismograms']} seismograms of {q[k]['earthquakes']} earthquakes)"
    return f"- **The same place from another direction.** Vanuatu earthquakes recorded in {q['stations_in']} reflect within {q['within_degrees']:g}\u00b0 of the red band. Their level between S and ScS is {there('Vanuatu')}, against {there('Tonga')} for Tonga\u2013Fiji. {q['meaning']}\n"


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
    return f"""# Is the red band in section P2\u2013P2\u2032 real?

*Question of the investigator about panel e of the [cross-sections through the expanded image](../figures/expanded/sections.png): is it the large low-velocity province, or an artifact of the sampling?*

**Short answer. It is not a reflector. It is the sharp-looking trace of something real: the Pacific low-velocity province.** S waves to the coast of British Columbia graze the province and arrive with a long, slow end. The image takes that end for energy scattered from D\u2033 and paints it red at all heights. Neighboring paths to the interior of Alaska pass outside. The vertical, knife-sharp sides come from the sampling and from the color scale.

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
| Tomography | All three models enter the low-velocity province within the first few hundred kilometers of the line | h |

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

## What is not settled

- The right end of the line, beyond about 1,800 km, rests on few seismograms ({min(q['seismograms'] for q in line if q['km'] > 1800)} to {max(q['seismograms'] for q in line if q['km'] > 1800)}). Its 95% range is wide, and nothing should be read from its colors. It is now marked with crosses.
- **The height of the province comes from the shape of S alone.** The test shows that a tall province is needed, and that it explains about half of the effect. The tomography models show slow material here only in the lowest 200 to 300 km. They are smooth, so a tall and narrow margin could be hidden in them. Three-dimensional synthetics would be the next step.
{crossing()}
**Changed in the figure:** a purple bar marks the band, and crosses mark every place where the 95% range is wider than 5% of S to both sides. [Cross-sections](../figures/expanded/sections.png)
"""


def avants():
    d, rows = READ("avants_bins.json"), TABLE("traces_avants.csv")
    bins = "".join(f"| {k} | {q['published']} | {q['used']} | {q['failed']} | {q['missing']} | {q['waiting']} | {q['correlation_60_400_km']:.2f} | {signed(q['published_at_290_km'], 2)} | {signed(q['same_data_at_290_km'], 2)} | {signed(q['newer_at_290_km'], 2)} | {q['newer']:,} |\n".replace("+-", "-") for k, q in d.items())
    used, waiting = sum(r["used"] == "1" for r in rows), sum(q["waiting"] for q in d.values())
    lost = Counter(r["reason"] for r in rows if r["used"] != "1")
    agree = sorted((q["correlation_60_400_km"], k) for k, q in d.items())
    good, bad = [k for c, k in agree if c >= 0.5], [k for c, k in agree if c < 0.5]
    text = "" if not waiting else f" **{waiting} more wait at the Northern California center (NCEDC), which has not answered since 25 December 2026, 21:43 PST.** The download goes on by itself when it answers."
    G, D = d["G"], d["D"]
    return f"""# Why do the stacks differ from Avants et al. (2006)?

*Question of the investigator about the [nine bins beneath the central Pacific](../figures/expanded/central.png): make the figure again with only the data that {AVANTS} used, and show what is missing.*

**Short answer. With their data, the stacks here look like theirs. The difference comes from the data, not from the processing.** Their bins held 17 to 82 seismograms from 1990\u20132001. Each bin now has {min(q['newer'] for q in d.values()):,} to {max(q['newer'] for q in d.values()):,} newer ones. They support the weak reflectors of some bins, but not the strong one of bin G.

![The nine bins with the same data, with newer data, and as published](../figures/expanded/avants.png)

*[Full caption](../figures/expanded/README.md)*

## Which data they used, and what is here

Their paper gives the number of seismograms (442) and earthquakes (37), but no list. The list was recovered from the reflection points in their Figure 2a and checked with the station map in their auxiliary Figure S1.

| | |
|---|---|
| Seismograms identified | {len(rows)} of 442, from {len({r['event'] for r in rows})} earthquakes (paper: 37) |
| In the stacks here | {used} |
| Record here, but fails the checks (noise, ringing, unclear ScS) | {sum(v for k, v in lost.items() if k != 'no record')} |
| No record at the data centers, or not received | {lost['no record']} |

Where many reflection points overlap in their figure, several seismograms can hide under one symbol. All that fit were taken, so a bin can hold more candidates here than the number printed in the paper (bin E).{text}

## Bin by bin

Amplitudes are at 290 km above the core, as a share of ScS.

| Bin | Published number | Used here | Fail | No record | Waiting | Correlation with the published stack (60\u2013400 km) | Published | Same data | Newer data | Newer seismograms |
|---|---|---|---|---|---|---|---|---|---|---|
{bins}
## What follows

- **The processing is not the cause.** In {len(good)} of nine bins the stack from the same data correlates with the published one at 0.5 or better{f"; the exception is bin {', '.join(bad)}, where only {', '.join(str(d[k]['used']) for k in bad)} of {', '.join(str(d[k]['published']) for k in bad)} seismograms are in the stack" if bad else ""}. In bins D and G the same peak appears at the same height.
- **Bin G rests on few seismograms.** Its peak is {G['published_at_290_km']:.2f} of ScS in the paper and {G['same_data_at_290_km']:.2f} here from {G['used']} of the same seismograms. With {G['newer']:,} newer seismograms of {G['newer_earthquakes']} earthquakes it is {G['newer_at_290_km']:.2f} (95%: {G['newer_range_at_290_km'][0]:.2f} to {G['newer_range_at_290_km'][1]:.2f}). The paper itself says that stacks of fewer than 15 seismograms can change with a single one, and that more than 30 are needed for a stable stack.
- **Bin D is weaker, not absent.** {D['published_at_290_km']:.2f} in the paper, {D['newer_at_290_km']:.2f} (95%: {D['newer_range_at_290_km'][0]:.2f} to {D['newer_range_at_290_km'][1]:.2f}) in the newer data.
- **Part of the peaks is the end of the S pulse.** In bins B, D, G and H the readings above {min(q['less_than_6_s_after_S_above_km'] for k, q in d.items() if k in 'BG'):.0f} to {d['H']['less_than_6_s_after_S_above_km']:.0f} km come less than 6 s after S (gray in the figure). A wavelet that is a little too short leaves energy there.

## Differences that remain

- Their stacks use the slower model M1 ([Ritsema et al., 1997](https://doi.org/10.1029/97JB01507)) as reference, as do the "published" and "same data" curves here. In stacks with PREM, as in the [other figure](../figures/expanded/central.png), the same reflector appears lower.
- Their checks were made by eye. Here they are automatic, and they reject {sum(v for k, v in lost.items() if k != 'no record')} seismograms that the paper kept.
"""


def globe():
    regions, cover = READ("world_regions.json"), TABLE("world_coverage.csv")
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
    show = "".join(f"| {name} | {q['places']} | {q['most_seismograms']:,} / {q['most_earthquakes']} | {q['S']['found']} / {q['ScS']['found']} | {km(q['S']['median_height']) if q['S']['found'] >= 5 else DASH} / {km(q['ScS']['median_height']) if q['ScS']['found'] >= 5 else DASH} |\n" for name, q in regions.items() if q["places"] >= 5)
    pick = lambda where: sorted((r for r in cover if r["stations_in"] == where), key=lambda r: (-int(r["places"]), -int(r["seismograms"])))
    row = lambda r: f"| {r['earthquakes_in']} | {int(r['seismograms']):,} | {r['earthquakes']} | {r['places']} | {r['regions_reached'] or 'none with enough data'} |\n"
    table = lambda where, most: "| Earthquakes in | Good seismograms | Earthquakes | Places reached | Where the waves reflect (places) |\n|---|---|---|---|---|\n" + "".join(row(r) for r in pick(where)[:most])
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

{table('Alaska and northwestern Canada', 6)}
Alaska became dense when USArray moved there (2014\u20132021). Its stations add the northern and western edges of the central Pacific region and the North Pacific.

### Europe

{table('Europe', 5)}
European stations are the best addition outside America. Their distance from the Japan\u2013Kuril\u2013Okhotsk earthquakes is right for S and ScS, and the waves reflect beneath Siberia and the Arctic Ocean, where earlier studies found a reflector.

### Other continents

| Stations in | Earthquakes in | Good seismograms | Places reached | Where the waves reflect (places) |
|---|---|---|---|---|
{''.join(f"| {r['stations_in']} | {r['earthquakes_in']} | {int(r['seismograms']):,} | {r['places']} | {r['regions_reached']} |{chr(10)}" for r in small[:12])}
## Height of the reflector

![Height of the reflector on the whole globe](../figures/world/heights.png)

| Region | Places | Most seismograms / earthquakes at one place | With a reflector: S / ScS as reference | Median height: S / ScS |
|---|---|---|---|---|
{show}
Heights are read with PREM and not corrected. Regions with fewer than five places are left out. All places: [data/reflector_heights_world.csv](../data/reflector_heights_world.csv), one line per place with both heights, their 95% ranges and the numbers of seismograms and earthquakes.

**Compared with earlier work.** Beneath northern Siberia, [Weber & Davis (1990)](https://doi.org/10.1111/j.1365-246X.1990.tb00544.x) placed the reflector about 290 km above the core, from Kuril earthquakes at the Gr\u00e4fenberg array in Germany. [Gaherty & Lay (1992)](https://doi.org/10.1029/91JB02347) found the same height from SH waves between the Arctic Ocean near Novaya Zemlya and northern India, with places where the reflection is missing. Here the median beneath Siberia is {km(regions['Siberia']['S']['median_height'])} with S as reference and {km(regions['Siberia']['ScS']['median_height'])} with ScS, from {regions['Siberia']['S']['found']} and {regions['Siberia']['ScS']['found']} of {regions['Siberia']['places']} places.

## Data sets

| | Earthquakes | Seismograms wanted | Received | Pass the checks | Stations |
|---|---|---|---|---|---|
{''.join(lines)}
Records of the other continents come from {len({r['center'] for name in sets if name != 'expanded' for r in TABLE(f'pairs_{name}.csv')})} public data centers. [Centers, networks and credits](../DATA.md)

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
