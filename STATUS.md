# Status: remaking Hutko et al. (2006)

> [!NOTE]
> **Status** · 2026-12-26 02:50 UTC · 2026-12-25 18:50 PST
>
> | | |
> |---|---|
> | **Done** | **Version 1** (Codex, October 2026) is finished but not good enough. **Version 2** (Claude, December 2026) was made new from the start and is finished on the project's computer. It is not on these pages yet: the paper's data set recovered from its Figure 1 (266 of 270 seismograms named, 264 downloaded), every figure made again, and 33,766 seismograms of 242 earthquakes since 1991, recorded in all of North America, imaged in the same way. |
> | **Running** | Nothing |
> | **Next** | The investigator's review of version 2. After that it replaces version 1 on these pages. |
> | **Time for a full run** | Version 1: about 5 minutes for 58 earthquakes with the records on disk, about 20 minutes the first time. Version 2: about 4 hours for the download of all records, then 24 minutes for everything else. |
>
> | Used so far | Version 1 (Codex), fixed record | Version 2 (Claude), still counting | Limit |
> |---|---|---|---|
> | **AI cost** at published prices | $43.92 | $123.59 | $200 for Claude |
> | **AI tokens** | 27.6 million, of which 26.6 million read again from cache | 238.4 million, of which 231.2 million read again from cache | |
> | **AI working time** by reasoning level | medium (gpt-6-astra): 1.29 h<br>ultra (gpt-6-astra): 0.06 h<br>low (gpt-5.6-luna): 0.02 h | max (claude-opus-5-6): 5.21 h<br>xhigh (claude-opus-5-6): 0.42 h<br>medium (claude-haiku-5-5): 0.00 h | |
> | **AI account limits** used now | not recorded | 5-hour 39% · weekly 20% (whole account, read 2026-12-26 02:50 UTC) | |
> | **CPUs in use now** | | 0.0 by this project, 0.0 by all of the user's programs | 48 for all of the user's programs |
> | **CPU time** of finished runs | 2.0 CPU-hours | 67.5 CPU-hours | |
> | **Memory**, largest | 3.7 GB | 18.6 GB | 100 GB for all of the user's programs |
> | **Disk** | 11.2 GB | 3.6 GB | 60 GB |
>
> **Questions that need the investigator**
>
> 1. May version 2 replace version 1 on these public pages? The review pages are private.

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
