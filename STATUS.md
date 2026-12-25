# Status: remaking Hutko et al. (2006)

> [!NOTE]
> **Status** · 2026-12-25 06:38 UTC · 2026-12-24 22:38 PST
>
> | | |
> |---|---|
> | **Done** | **Version 1** (Codex, October 2026) is finished but not good enough, and is being redone from the start. **Version 2** (Claude, since December 24, 2026): the earthquakes and stations of the 2006 paper were read from its Figure 1, 262 of the 266 seismograms that could be named were downloaded, and the processing was adjusted until it matched five published wiggles. |
> | **Running** | Version 2: imaging the original data set again |
> | **Next** | A review of old and new record sections by the investigator, before the large download: earthquakes worldwide, and all of USArray's path across the United States. |
> | **Time for a full run** | Version 1: about 5 minutes for 58 earthquakes with the records on disk, about 20 minutes the first time. Version 2: not measured yet. |
>
> | Used so far | Version 1 (Codex), fixed record | Version 2 (Claude), still counting | Limit |
> |---|---|---|---|
> | **AI cost** at published prices | $43.92 | $12.08 | none set for each AI |
> | **AI tokens** | 27.6 million, of which 26.6 million read again from cache | 22.5 million, of which 21.8 million read again from cache | |
> | **AI working time** by reasoning level | medium (gpt-6-astra): 1.29 h<br>ultra (gpt-6-astra): 0.06 h<br>low (gpt-5.6-luna): 0.02 h | xhigh (claude-opus-5-6): 0.42 h<br>max (claude-opus-5-6): 0.07 h<br>medium (claude-haiku-5-5): 0.00 h | |
> | **AI account limits** used now | not recorded | 5-hour 29% · weekly 2% (whole account, read 2026-12-25 06:37 UTC) | |
> | **CPU** | 2.0 CPU-hours | 0.7 CPU-hours | none set |
> | **Memory**, largest | 3.7 GB | 0.0 GB | none set |
> | **Disk** | 11.2 GB | 0.1 GB | none set |
>
> **Questions that need the investigator**
>
> 1. **Which limits should [USAGE_CAP.txt](USAGE_CAP.txt) hold?** They are blank. Suggested for version 2: 48 CPUs, 100 GB memory, 60 GB disk, $200 for Claude.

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
