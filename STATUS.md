# Status: remaking Hutko et al. (2006)

> [!NOTE]
> **Status** · 2026-12-25 08:25 UTC · 2026-12-25 00:25 PST
>
> | | |
> |---|---|
> | **Done** | **Version 1** (Codex, October 2026) is finished but not good enough, and is being redone from the start. **Version 2** (Claude, since December 24, 2026): the data set of the 2006 paper was recovered from its Figure 1 (266 of 270 seismograms named, 264 downloaded), the processing was matched to five published seismograms, and the original earthquakes were imaged again. |
> | **Running** | Nothing. A sample of old and new figures and a written summary are with the investigator for review |
> | **Next** | After the review, the large download: about 66,700 earthquake-station pairs from 293 earthquakes around the Pacific, recorded by all of USArray (about 13 hours). Then the images of the same region and of the new ones. |
> | **Time for a full run** | Version 1: about 5 minutes for 58 earthquakes with the records on disk, about 20 minutes the first time. Version 2: not measured yet. |
>
> | Used so far | Version 1 (Codex), fixed record | Version 2 (Claude), still counting | Limit |
> |---|---|---|---|
> | **AI cost** at published prices | $43.92 | $34.81 | none set for each AI |
> | **AI tokens** | 27.6 million, of which 26.6 million read again from cache | 61.3 million, of which 59.2 million read again from cache | |
> | **AI working time** by reasoning level | medium (gpt-6-astra): 1.29 h<br>ultra (gpt-6-astra): 0.06 h<br>low (gpt-5.6-luna): 0.02 h | max (claude-opus-5-6): 1.15 h<br>xhigh (claude-opus-5-6): 0.42 h<br>medium (claude-haiku-5-5): 0.00 h | |
> | **AI account limits** used now | not recorded | 5-hour 15% · weekly 2% (whole account, read 2026-12-25 08:25 UTC) | |
> | **CPU** | 2.0 CPU-hours | 1.9 CPU-hours | none set |
> | **Memory**, largest | 3.7 GB | 18.6 GB | none set |
> | **Disk** | 11.2 GB | 0.2 GB | none set |
>
> **Questions that need the investigator**
>
> 1. **Start the large download with the processing shown in the review sample?** Recommended: yes.
> 2. **Which limits should [USAGE_CAP.txt](USAGE_CAP.txt) hold?** They are blank. Suggested for version 2: 48 CPUs, 100 GB memory, 60 GB disk, $200 for Claude.
> 3. **May two panels of Figure 2a of the 2006 paper be shown on these pages, next to the new ones?** Nature Publishing Group holds the copyright. Without permission, only the new images will be shown.

## Version 1: does it show the published 100 km step?

**Not confirmed.** These are the results of October 2026, which version 2 will replace. The paper reports that the reflector above the core-mantle boundary is about 100 km higher in the northwest than in the southeast. The table gives that height difference in this reconstruction, from the strongest peak in each of the two areas.

| Records | Earthquakes | Seismograms | Step, S as reference | Step, ScS as reference |
|---|---:|---:|---:|---:|
| [Published (2006)](https://doi.org/10.1038/nature04757) | 15 | 270 | about 100 km | about 100 km |
| Original earthquakes (as far as known) | 9 | 80 | 90 km | 0 km |
| More earthquakes, same region | 34 | 531 | 80 km | 210 km |
| More earthquakes, wider region | 36 | 913 | 180 km | 210 km |

**0 of the 12 peaks behind these numbers stand out from zero at 95% confidence**, so a value near 100 km is not a confirmation. Several peaks sit at the top of the searched height range.

The 270 seismograms of the paper are the sum of 54, 180 and 36 in the caption of its Supplementary Figure 2.

The [usage report](usage.pdf) of version 1 gives 0.69 million tokens. That is too low: it leaves out the text that Codex read again from its cache. The table above counts it.

## Version 1: figure panels

| Result | Panels |
|---|---:|
| Partially reproduced | 156 |
| Not reproduced | 90 |
| Schematic redrawn | 2 |
| Independently reproduced | 0 |

Each dataset counts its own copy of a panel. [The list of panels](report/panels.csv) gives the reason for each one.

## Version 1: where the time went

| Step | First time | Again, records on disk |
|---|---:|---:|
| Download the records of 58 earthquakes | 6 min | 0 |
| Prepare the seismograms (16 CPUs) | 5.5 min | 0.4 min |
| Image, tests and comparison | 5.0 min | 2.3 min |
| Figures and report | 2.6 min | 2.6 min |

Measured on October 13, 2026, on a computer with 96 CPUs. The first column is put together from separate
runs: the first download, the first preparation, the longest imaging run (3 minutes) and the last full run.
Installing Python is not included.

This page is written by [a small program](scripts/status.py), without AI.
