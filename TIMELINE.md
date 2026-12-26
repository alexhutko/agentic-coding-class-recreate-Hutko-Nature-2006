# Timeline

## One new earthquake

| Step | Time |
|---|---|
| The waves travel: S and ScS arrive 18 to 22 minutes after the origin time, and the record runs 160 s longer | 25 min |
| The records reach the data centers | minutes for most stations, hours or days for some |
| Download, 20 stations (as in 1993) | less than a minute |
| Download, 700 stations (as in 2011) | about 3 min |
| Processing of 700 stations | about 53 s on one CPU |
| New image of the region and its figures | about 5 min |

The magnitude does not matter for the time. The number of stations does.

## The whole project

Measured on a shared computer with 96 CPUs, of which this project uses at most 48. Every step runs at the lowest priority.

**Last run of the whole procedure** (`bash rebuild.sh`, from the step “expanded” on): 2026-12-26 12:36 UTC, 47 min, all steps finished.

| Step | Time | CPU time | Memory, largest |
|---|---|---|---|
| Earthquake list and station pairs | 4 min | 3 min | 0.5 GB |
| Download of all records | 4.3 h | 3 min | 0.3 GB |
| Seismograms of the original data set | 4 s | 0 min | 2.0 GB |
| Tests of the processing choices | 70 s | 26 min | 10.2 GB |
| Synthetic seismograms, 20 models | 66 min | 1311 min | 0.5 GB |
| Seismograms of the expanded data set | 4 min | 84 min | 13.7 GB |
| Step heights | 2 min | 2 min | 0.9 GB |
| Figures of the original data set | 2 min | 7 min | 3.2 GB |
| Figures of the same region, all records | 10 min | 106 min | 7.6 GB |
| Figures of the expanded data set | 5 min | 7 min | 2.1 GB |
| Stations of other continents: download | 2.4 h | 2 min | 0.4 GB |
| Shallower earthquakes: download | 2.0 h | 2 min | 0.5 GB |
| Last records of Northern California, from the cloud copy | 7 min | 1 min | 0.2 GB |
| Seismograms of the other continents and of the shallower earthquakes | 11 min | 128 min | 12.3 GB |
| Worldwide figures and their test | 14 min | 41 min | 7.8 GB |
| Test of the red band and data of Avants et al. (2006) | 18 min | 449 min | 3.7 GB |
| Data supplements | 6 min | 55 min | 4.7 GB |
| PDF files as pictures | 11 s | 2 min | 0.3 GB |

Steps in one line partly run at the same time, so their times do not add up. The download is the slow step: EarthScope sends about 257 seismograms per minute. Everything after it takes about 47 minutes, when the synthetic seismograms are there already. Every run is in [logs/runs.csv](logs/runs.csv): start, seconds, CPU-seconds, memory and exit code.

[Landing page](README.md) · [Decisions](Working_Decisions.md) · [Open questions](Open_questions.md) · [References](REFERENCES.md)
