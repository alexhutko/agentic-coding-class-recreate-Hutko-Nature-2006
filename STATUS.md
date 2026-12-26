# Status: remaking Hutko et al. (2006)

> [!NOTE]
> **Status** · 2026-12-26 08:00 UTC · 2026-12-26 00:00 PST
>
> | | |
> |---|---|
> | **Done** | **Version 2** (Claude, December 2026): the paper's data set recovered, all its figures made again, and the step confirmed with newer earthquakes and all of USArray. [Results](RESULTS.md). It replaces **version 1** (Codex, October 2026). [What changed](DIFFERENCES.md) · [Results of version 1](version1/README.md) |
> | **Running** | Large download: 66,700 of 66,700 earthquake-station pairs asked for, 51,281 received, about 3 h left; 1 other program of this project |
> | **Next** | Publish the answers to three questions: the red band beneath the central Pacific, the comparison with Avants et al. (2006), and the map of the whole globe. After that the same with the shallower earthquakes |
> | **Time for a full run** | About 4 hours for the download of all records, then about 24 minutes for everything else. A new earthquake: about half an hour. [Timeline](TIMELINE.md) |
>
> | Used so far | Version 1 (Codex), fixed record | Version 2 (Claude), still counting | Limit |
> |---|---|---|---|
> | **AI cost** at published prices | $43.92 | $164.98 | $2,000 for Claude |
> | **AI tokens** | 27.6 million, of which 26.6 million read again from cache | 312.2 million, of which 302.4 million read again from cache | |
> | **AI working time** by reasoning level | medium (gpt-6-astra): 1.29 h<br>ultra (gpt-6-astra): 0.06 h<br>low (gpt-5.6-luna): 0.02 h | max (claude-opus-5-6): 6.76 h<br>xhigh (claude-opus-5-6): 0.42 h<br>medium (claude-haiku-5-5): 0.00 h | |
> | **AI account limits** used now | not recorded | 5-hour 57% · weekly 27% (whole account, read 2026-12-26 07:59 UTC) | |
> | **CPUs in use now** | | 1.0 by this project, 1.0 by all of the user's programs | 48 for all of the user's programs |
> | **CPU time** of finished runs | 2.0 CPU-hours | 76.5 CPU-hours | |
> | **Memory**, largest | 3.7 GB | 18.6 GB | 100 GB for all of the user's programs |
> | **Disk** | 11.2 GB | 7.2 GB | 60 GB |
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
| Expanded: new regions | 242 | 33,766 |

[Results with figures](RESULTS.md) · [Open questions](Open_questions.md) · [Decisions](Working_Decisions.md)

This page is written by [a small program](scripts/status.py), without AI.
