<!-- status start -->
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
>
> [Full status, with the results so far](STATUS.md) · [Limits](USAGE_CAP.txt)
<!-- status end -->

# The step in the D″ reflector beneath the Cocos plate, made again from public records



Limits for CPUs, memory, disk and AI cost: [USAGE_CAP.txt](USAGE_CAP.txt). The investigator can change them at any time.

## What this is

[Hutko et al. (2006)](https://doi.org/10.1038/nature04757) stacked 270 seismograms of South American earthquakes and found that a reflector near the base of the mantle steps by 100 km beneath the Cocos plate. A folded slab lying on the core would explain the step. This project makes the study again from public seismograms, figure by figure, with new Python programs. Then it repeats the study with 293 earthquakes since 1991 and all sites of USArray, in the same region and in new ones. The authors' programs and data files were not used.

## Result

**The step is confirmed, with the paper's earthquakes and with newer ones that the paper did not have.**

![Cross-sections through the new image of the paper's data set](figures/original/figure2.png)

*Images of the core–mantle boundary region along lines A–A′ and B–B′ of the paper, from 228 of its 270 seismograms. Red and yellow: positive reflections. Dashed boxes: reflector heights printed in the paper. [All figures of the paper, made again](figures/original/README.md)*

| Height of the reflector above the core | Southeast | Northwest | Step |
|---|---|---|---|
| Printed image (Figure 2a), middle of the bright bands | 171 km | 269 km | 98 km |
| New image, same earthquakes, measured in the same way | 181 km | 276 km | **95 km** |
| Newer earthquakes only (1,035 and 1,840 seismograms), corrected for the velocity in D″, S as reference | 210 km | 292 km | **82 km** |
| The same, ScS as reference | 222 km | 295 km | **73 km** |

- **The width of the step is open.** A rise over 100 to 600 km fits the newer records. The paper gave less than about 100 km. [Test](figures/expanded/slope.png)
- **New regions.** The reflector also shows from the Cocos plate to the Caribbean, from the North Pacific to Alaska, and beneath northern Japan. Beneath the central Pacific it is weak. [Map](figures/expanded/heights.png)

[More results](RESULTS.md) · [What is uncertain](Open_questions.md)

## To do this → open this

| To do this | Open this |
|---|---|
| Read a short paper about the results | [summary/summary.pdf](summary/summary.pdf) |
| See every figure of the 2006 paper, made again | [Original data set](figures/original/README.md) · [all records since 1991, same region](figures/modern/README.md) |
| See new regions of the core–mantle boundary | [Expanded data set](figures/expanded/README.md) |
| Check, figure by figure, what agrees with the paper | [Figure-by-figure record](Figure_record.md) |
| Look at the seismograms of every earthquake | Data supplements: [original](supplements/data_original.pdf) · [same region](supplements/data_modern.pdf) · [expanded](supplements/data_expanded.pdf) |
| Learn how it works: equations, settings, assumptions, checks | [Methods](METHODS.md) |
| Find out which earthquakes and stations were used, and which are missing | [Data](DATA.md) |
| See what changed since the first attempt | [Version 1 and version 2](DIFFERENCES.md) |
| See the results of version 1 (Codex, October 2026), which did not confirm the step | [All its figures](version1/README.md) · [its report](version1/report/report.pdf) |
| Run it | [Below](#run-it) |
| Know how long each step takes | [Timeline](TIMELINE.md) |
| Read everything in one document | [report/report.pdf](report/report.pdf) |
| Follow the decisions, or continue the work | [Decisions](Working_Decisions.md) · [Open questions](Open_questions.md) · [Handoff](HANDOFF.md) |
| See what the AI work cost, in dollars, tokens and power | [usage.pdf](usage.pdf) |
| Look up a reference | [References](REFERENCES.md) |

## Time

**One new earthquake takes about half an hour, most of it waiting for the waves.** ScS has been recorded everywhere about 25 minutes after the origin time. The download then takes less than a minute for 20 stations and about 3 min for 700. Processing takes about 51 s on one CPU, and a new image with its figures about 4 min. Some stations send their records only hours or days later.

The whole project: about 4 hours to download, then about 24 minutes for everything else. [Timeline](TIMELINE.md)

## Run it

```
bash scripts/setup.sh      # once: Python packages and LaTeX, inside this folder's parent
bash rebuild.sh            # everything: records, seismograms, tests, figures, pages, PDF files
```

The download needs a free EarthScope account. **The user must add their own login**: a file `~/.earthscope_credentials` with the two lines `username=...` and `password=...`. NCEDC and SCEDC need no account. `bash rebuild.sh figures` starts at a later step, and records that are on disk are not asked for again.

## Who did what

Programs, figures and text of version 2: Claude Opus 5.6 (Anthropic), December 2026. Direction, decisions and review: Alexander R. Hutko, first author of the 2006 paper. Version 1 was made by Codex (OpenAI) in October 2026 and is kept in [version1](version1/README.md).

Records: EarthScope Data Services, the Northern California Earthquake Data Center and the Southern California Earthquake Data Center. Earthquakes: U.S. Geological Survey and the Global CMT project. [Networks and credits](DATA.md#credits)
