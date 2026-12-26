# Differences 1: data sets

[Back to the overview](../DIFFERENCES.md)

## The paper's data set

![Stations and earthquakes of both versions](../figures/compare/data_original.png)

*Open symbols: stations and earthquakes read from the paper's Figure 1. Filled: what each version used.*

| | Version 1 | Version 2 |
|---|---|---|
| How the pairs were found | list of station names, guessed; every station of the list for every earthquake | read from the paper's Figure 1, where symbols are drawn earthquake by earthquake |
| Earthquakes with usable seismograms | 9 | 15 |
| Seismograms | 80 | 266 recovered, 264 received, 228 used |
| Check | none | printed count of seismograms at each image point: rms difference 8 of 270 |

![Count of seismograms along A–A′](../figures/compare/hit_counts.png)

*Black: printed in the paper. Blue: version 2. Orange: version 1.*

## Newer earthquakes

![Imaged area of both versions](../figures/compare/newer_area.png)

*Reflection points of ScS at the core–mantle boundary. Box: imaging grid of the paper.*

| | Version 1 | Version 2 |
|---|---|---|
| Earthquakes | South America only: 36 used | around the Pacific: 242 used |
| Stations | 30–49°N, 105–126°W, six networks. This leaves out most of USArray's path across the country | all permanent broadband stations of North America, with all of USArray's Transportable Array |
| Neighboring stations | at most one new station per network in each cell of 1° | one per 0.3° |
| Seismograms used | 913 | 33,766 |
| Cells of 2° with a reflection point | 55 | 1095 |

[Landing page](../README.md) · [Decisions](../Working_Decisions.md) · [Open questions](../Open_questions.md) · [References](../REFERENCES.md)
