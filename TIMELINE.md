# Timeline

## One new earthquake

| Step | Time |
|---|---|
| The waves travel: S and ScS arrive 18 to 22 minutes after the origin time, and the record runs 160 s longer | 25 min |
| The records reach the data centers | minutes for most stations, hours or days for some |
| Download, 20 stations (as in 1993) | less than a minute |
| Download, 700 stations (as in 2011) | about 3 min |
| Processing of 700 stations | about 51 s on one CPU |
| New image of the region and its figures | about 4 min |

The magnitude does not matter for the time. The number of stations does.

## The whole project

Measured on a shared computer with 96 CPUs, of which this project uses at most 48. Every step runs at the lowest priority.

**Last run of the whole procedure** (`bash rebuild.sh`, all steps, with every record already on disk): 2026-12-26 01:16 UTC, 24 min, all steps finished.

| Step | Time | CPU time | Memory, largest |
|---|---|---|---|
| Earthquake list and station pairs | 4 min | 3 min | 0.5 GB |
| Download of all records | 4.3 h | 3 min | 0.3 GB |
| Seismograms of the original data set | 4 s | 0 min | 2.0 GB |
| Tests of the processing choices | 70 s | 26 min | 10.2 GB |
| Synthetic seismograms, 20 models | 49 min | 980 min | 0.5 GB |
| Seismograms of the expanded data set | 4 min | 81 min | 11.0 GB |
| Step heights | 78 s | 1 min | 1.5 GB |
| Figures of the original data set | 2 min | 7 min | 3.0 GB |
| Figures of the same region, all records | 9 min | 108 min | 7.0 GB |
| Figures of the expanded data set | 5 min | 5 min | 1.9 GB |
| Stations of other continents: download | 2.4 h | 2 min | 0.4 GB |
| Seismograms of the other continents and of the shallower earthquakes | 2 min | 36 min | 11.5 GB |
| Worldwide figures and their test | 6 min | 23 min | 5.0 GB |
| Test of the red band and data of Avants et al. (2006) | 14 min | 440 min | 1.7 GB |
| Data supplements | 3 min | 22 min | 4.5 GB |

Steps in one line partly run at the same time, so their times do not add up. The download is the slow step: EarthScope sends about 257 seismograms per minute. Everything after it takes about 24 minutes. Every run is in [logs/runs.csv](logs/runs.csv): start, seconds, CPU-seconds, memory and exit code.

[Landing page](README.md) · [Decisions](Working_Decisions.md) · [Open questions](Open_questions.md) · [References](REFERENCES.md)
