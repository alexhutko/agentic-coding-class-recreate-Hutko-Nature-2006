# Status: remaking Hutko et al. (2006)

> [!NOTE]
> **Status** · 2026-12-25 05:33 UTC · 2026-12-24 21:33 PST
>
> | | |
> |---|---|
> | **Done** | Program, 53-page report and three event supplements finished and published in October 2026. The last full run passed all 11 steps. |
> | **Running** | Nothing |
> | **Next** | No work is scheduled. The largest known gap is the correction for shear-wave splitting under each station: no table of values was found, so it is not applied. |
> | **Time for a full run** | About 5 minutes for all 58 earthquakes with the records on disk. About 20 minutes the first time, with 6 minutes of downloading. |
> | **CPU** | 2.0 CPU-hours used in all. Limit: none set |
> | **Memory** | 3.7 GB at most. Limit: none set |
> | **Disk** | 11.2 GB. Limit: none set |
> | **Codex** | **$43.92** at published prices, for 27.6 million tokens (26.6 million read again from cache). Limit: none set.<br>AI working time by reasoning level: medium (gpt-6-astra) 1.29 h · ultra (gpt-6-astra) 0.06 h · low (gpt-5.6-luna) 0.02 h.<br>Account limits used now: not recorded |
> | **Claude** | **$1.85** at published prices, for 1.7 million tokens (1.6 million read again from cache). Limit: none set.<br>AI working time by reasoning level: xhigh (claude-opus-5-6) 0.06 h.<br>Account limits used now: 5-hour 14% · weekly 0% (whole account, read 2026-12-25 05:32 UTC) |
>
> **Questions that need the investigator**
>
> 1. **Which limits should [USAGE_CAP.txt](USAGE_CAP.txt) hold?** They are blank. Suggested: 16 CPUs, 20 GB memory, 20 GB disk, $100 per AI.
> 2. **Correct the [usage report](usage.pdf)?** It gives 0.69 million tokens and $0.8 to $12. It leaves out text that Codex read again from its cache. The Codex records give the numbers on this page. Suggested: yes.
> 3. **Did the 2006 paper use 270 seismograms?** The project report says so, but the source was not found in the text of the paper or its supplement.

## Does it show the published 100 km step?

**Not confirmed.** The paper reports that the reflector above the core-mantle boundary is about 100 km higher in the northwest than in the southeast. The table gives that height difference in this reconstruction, from the strongest peak in each of the two areas.

| Records | Earthquakes | Seismograms | Step, S as reference | Step, ScS as reference |
|---|---:|---:|---:|---:|
| [Published (2006)](https://doi.org/10.1038/nature04757) | 15 | see note | about 100 km | about 100 km |
| Original earthquakes (as far as known) | 9 | 80 | 90 km | 0 km |
| More earthquakes, same region | 34 | 531 | 80 km | 210 km |
| More earthquakes, wider region | 36 | 913 | 180 km | 210 km |

**0 of the 12 peaks behind these numbers stand out from zero at 95% confidence**, so a value near 100 km is not a confirmation. Several peaks sit at the top of the searched height range.

Note: the project report gives 270 seismograms for the paper. The source of this number was not found in the text of the paper or its supplement, so it is left out here.

## Figure panels

| Result | Panels |
|---|---:|
| Partially reproduced | 156 |
| Not reproduced | 90 |
| Schematic redrawn | 2 |
| Independently reproduced | 0 |

Each dataset counts its own copy of a panel. [The list of panels](report/panels.csv) gives the reason for each one.

## Where the time goes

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
