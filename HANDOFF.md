# Handoff

For the next session, human or AI: where things are, what runs by itself, and how to go on.

**State.** Version 2 is complete: the paper's data set, all its figures, all records since 1991 in the same region, the expanded data set from North America, stations of all other continents, and the data of Avants et al. (2006). [Results](RESULTS.md) · [Open questions](Open_questions.md) · [Decisions](Working_Decisions.md)

## Where things are on the project computer

Everything is in one folder, `~/DATA/Hutko_Nature_2006`.

| Folder | What it holds |
|---|---|
| `github_main` | what is published: branch `main` of this repository |
| `github_copy` | the working copy. All programs run here |
| `raw` | records, instrument responses, tomography models |
| `processed` | deconvolved seismograms, travel-time tables, synthetic seismograms. `rebuild.sh` makes them again |
| `references` | the paper, its supplement and other papers. Not published: copyright |
| `envs` | Python and LaTeX, made by `scripts/setup.sh` |

## How to change something

1. Change the program in `github_copy/programs`. Each one says at its top what it does and what it needs.
2. Run it from `github_copy` with `python3 programs/measure.py "what it is" ../envs/seismo/bin/python programs/NAME.py`. This keeps to the limits and records time and memory. Or run a whole step: `bash rebuild.sh figures`.
3. Look at the figures. Captions and numbers in all texts come from the result files, by `bash rebuild.sh pages`. Change `pages.py`, `question_pages.py`, `captions.py` or `captions_region.py`, not the pages that they write.
4. Write the decision and its test into [Working_Decisions.md](Working_Decisions.md).
5. Commit it in `github_copy`. Then `bash ~/DATA/Hutko_Nature_2006/upload_to_github.sh "what changed"` puts it online. This program looks for logins and copied figures first, and checks all pages online at the end.

These pages are written by hand: Working_Decisions.md, Open_questions.md, HANDOFF.md, summary/summary.tex, report/report.tex.

**Is a red band real?** `test_moveout.py` reads every seismogram at the delays that belong to another one of the same place. A reflection is lost by this, the tail of S stays. The program tests all places of the world map, all cross-sections (the strip on top of them) and both sides of the step. After a change of the seismograms run it before the sections are drawn; `rebuild.sh` does this.

## The data sets, and which list holds each

| Name in the programs | What | List of pairs |
|---|---|---|
| `original` | the seismograms of the 2006 paper | `data/pairs_original.csv` |
| `expanded` | stations of North America, earthquakes 218–610 km deep. `modern` is its part in the paper's region | `data/pairs_all.csv` |
| `world` | stations of all other continents, same earthquakes | `data/pairs_world.csv` |
| `middle` | all continents, earthquakes 100–218 km deep, only where they fill gaps | `data/pairs_middle.csv` |
| `avants` | the seismograms of Avants et al. (2006) | `data/pairs_avants.csv` |

For each list the steps are the same: `download.py`, `responses.py`, `splitting.py`, `make_traces.py`, the figures, `supplement.py`, `picture_pages.py`. `rebuild.sh` holds them in the right order.

## What runs by itself

The status at the top of the [landing page](README.md) and [STATUS.md](STATUS.md), every ten minutes, by a timer of the computer. `python3 scripts/status.py --start` in `github_main` starts it, `--stop` ends it. **After a restart of the computer it has to be started again.** It sends nothing when nothing else has changed for a day.

## Rules that are easy to miss

- **Limits count all programs of the user**, in every project: [USAGE_CAP.txt](USAGE_CAP.txt). Every job runs at the lowest priority. `measure.py` takes care of both.
- **At most four requests at a time per data center**, counted over all projects. Canada and AusPass allow only one. `download.py` never asks again for what is on disk, or for what a center said it does not have. When the web service of the Northern California center is closed, `ncedc_cloud.py` fetches the same records from the center's [public copy in the cloud](https://ncedc.org/db/cloud.html), half a second per station.
- **Panels copied from the paper are shown only in the private review repository.** The branch `version2` of the working copy holds two of them in its history, so it must never be sent to GitHub.
- Logins stay in `~/.earthscope_credentials`. They are never copied or printed.

## What could come next

1. **The width of the step.** The newer records allow 200 to 600 km ([test](figures/expanded/slope.png), `programs/test_slope.py`). The test is simple: a straight edge, no noise. Records that cross the transition in other directions, or synthetic seismograms in three dimensions, could narrow this. This is the main open question of the paper.
2. **The southeast reflector is fainter than in print.** Compare the South earthquakes one by one with other choices of the wavelet.
3. **The new regions.** Their heights are corrected with seven general layered models ([figure](figures/world/corrected.png)). Models for Siberia, with its own earthquakes and stations, would test this. Siberia comes first: it has the longest continuous reflector.
4. **The red band beneath the central Pacific.** Synthetic seismograms in three dimensions for a slow province with a tall margin ([question 1](questions/1_red_band.md)).
5. **Six hidden symbols** of the paper's Figure 1 still need a station name.
