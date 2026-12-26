# Status: remaking Hutko et al. (2006)

> [!NOTE]
> **Status** · 2026-12-26 12:50 UTC · 2026-12-26 04:50 PST
>
> | | |
> |---|---|
> | **Done** | **Version 2** (Claude, December 2026): the paper's data set recovered, all its figures made again, and the step confirmed with newer earthquakes and all of USArray. [Results](RESULTS.md). Stations of all continents show where else the reflector is found: [the whole globe](questions/3_globe.md). Two more questions are answered: [the red band](questions/1_red_band.md) and [the data of Avants et al.](questions/2_avants_2006.md). It replaces **version 1** (Codex, October 2026). [What changed](DIFFERENCES.md) · [Results of version 1](version1/README.md) |
> | **Running** | 2 other programs of this project |
> | **Next** | The approved work is finished. What could follow: a test of how wide the step is with records that cross it in other directions, and models made for Siberia. [Handoff](HANDOFF.md) |
> | **Time for a full run** | About 9 hours for the download of all records, then about 47 minutes for everything else. Synthetic seismograms, made once: 89 min. A new earthquake: about half an hour. [Timeline](TIMELINE.md) |
>
> | Used so far | Version 1 (Codex), fixed record | Version 2 (Claude), still counting | Limit |
> |---|---|---|---|
> | **AI cost** at published prices | $43.92 | $221.09 | $2,000 for Claude |
> | **AI tokens** | 27.6 million, of which 26.6 million read again from cache | 445.8 million, of which 433.1 million read again from cache | |
> | **AI working time** by reasoning level | medium (gpt-6-astra): 1.29 h<br>ultra (gpt-6-astra): 0.06 h<br>low (gpt-5.6-luna): 0.02 h | max (claude-opus-5-6): 9.22 h<br>xhigh (claude-opus-5-6): 0.42 h<br>medium (claude-haiku-5-5): 0.00 h | |
> | **AI account limits** used now | not recorded | 5-hour 72% · weekly 37% (whole account, read 2026-12-26 12:49 UTC) | |
> | **CPUs in use now** | | 0.0 by this project, 5.1 by all of the user's programs | 48 for all of the user's programs |
> | **CPU time** of finished runs | 2.0 CPU-hours | 102.8 CPU-hours | |
> | **Memory**, largest | 3.7 GB | 18.6 GB | 100 GB for all of the user's programs |
> | **Disk** | 11.2 GB | 9.8 GB | 60 GB |
>
> **Questions that need the investigator:** none

## Results of version 2

| Height of the reflector above the core | Southeast | Northwest | Step |
|---|---|---|---|
| [Published image (2006)](https://doi.org/10.1038/nature04757), measured in the same way as the next line | 171 km | 269 km | 98 km |
| Same earthquakes, new image | 181 km | 276 km | 95 km |
| Newer earthquakes, corrected for the velocity in D″, S as reference | 210 km | 292 km | 82 km |
| The same, ScS as reference | 222 km | 295 km | 73 km |

| Data set | Earthquakes | Seismograms used |
|---|---|---|
| Original, as in the paper | 15 | 228 (paper: 270) |
| All records since 1991, same region | 51 | 8,937 |
| Expanded: stations of North America | 249 | 34,621 |
| The whole globe: stations of all continents | 588 | 57,390 |

[Results with figures](RESULTS.md) · [Open questions](Open_questions.md) · [Decisions](Working_Decisions.md)

This page is written by [a small program](scripts/status.py), without AI.
