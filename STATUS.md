# Status: remaking Hutko et al. (2006)

> [!NOTE]
> **Status** · 2026-12-26 10:20 UTC · 2026-12-26 02:20 PST
>
> | | |
> |---|---|
> | **Done** | **Version 2** (Claude, December 2026): the paper's data set recovered, all its figures made again, and the step confirmed with newer earthquakes and all of USArray. [Results](RESULTS.md). It replaces **version 1** (Codex, October 2026). [What changed](DIFFERENCES.md) · [Results of version 1](version1/README.md) |
> | **Running** | Large download: 66,700 of 66,700 earthquake-station pairs asked for, 52,658 received, about 0 h left; 25 other programs of this project |
> | **Next** | All steps again with the complete records: worldwide map, the red band seen from Vanuatu, supplements. Then the closing check of every page. |
> | **Time for a full run** | About 7 hours for the download of all records, then about 24 minutes for everything else. A new earthquake: about half an hour. [Timeline](TIMELINE.md) |
>
> | Used so far | Version 1 (Codex), fixed record | Version 2 (Claude), still counting | Limit |
> |---|---|---|---|
> | **AI cost** at published prices | $43.92 | $188.83 | $2,000 for Claude |
> | **AI tokens** | 27.6 million, of which 26.6 million read again from cache | 365.4 million, of which 354.3 million read again from cache | |
> | **AI working time** by reasoning level | medium (gpt-6-astra): 1.29 h<br>ultra (gpt-6-astra): 0.06 h<br>low (gpt-5.6-luna): 0.02 h | max (claude-opus-5-6): 7.86 h<br>xhigh (claude-opus-5-6): 0.42 h<br>medium (claude-haiku-5-5): 0.00 h | |
> | **AI account limits** used now | not recorded | 5-hour 31% · weekly 32% (whole account, read 2026-12-26 10:19 UTC) | |
> | **CPUs in use now** | | 24.0 by this project, 24.3 by all of the user's programs | 48 for all of the user's programs |
> | **CPU time** of finished runs | 2.0 CPU-hours | 81.8 CPU-hours | |
> | **Memory**, largest | 3.7 GB | 18.6 GB | 100 GB for all of the user's programs |
> | **Disk** | 11.2 GB | 9.6 GB | 60 GB |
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
| All records since 1991, same region | 51 | 8,898 |
| Expanded: stations of North America | 242 | 33,766 |
| The whole globe: stations of all continents | 339 | 44,087 |

[Results with figures](RESULTS.md) · [Open questions](Open_questions.md) · [Decisions](Working_Decisions.md)

This page is written by [a small program](scripts/status.py), without AI.
