# Differences 2: algorithm, assumptions and settings

[Back to the overview](../DIFFERENCES.md) · The method is that of [Hutko et al. (2006)](https://doi.org/10.1038/nature04757), [Lay et al. (2004)](https://doi.org/10.1029/2004GL020300) and [Avants et al. (2006)](https://doi.org/10.1029/2004JB003270). [Methods of version 2](../METHODS.md)

## Algorithm

| Step | Version 1 | Version 2 |
|---|---|---|
| Finding ScS | largest peak within 15 s of the expected time, 6 s or more after S | aligned over all stations of the earthquake; ScS is searched within 3 s of the PREM time plus one delay for the whole earthquake |
| Source wavelet | average of the ten records with the best signal-to-noise ratio, 8 s before to 14 s after the peak, cut at the zero crossings | 3 to 10 records where ScS stands clear of S, averaged, then cropped to one pulse above the line that joins its two low points. Of up to six such wavelets, the one with which most seismograms pass |
| Filter of the wavelet | none | the high-pass of the records |
| Level ahead of S | kept | set to zero |
| Splitting below the station | program written, but no values: never applied | published value of each station |
| Selection | signal-to-noise ratio of S and ScS at least 3, ScS correlates with the wavelet (0.65) | noise, ringing, width of S, height of ScS, level and ringing after ScS. None of them looks between S and ScS |
| Image value | sum divided by the largest count | sum weighted by the count, as the paper says: each sum is multiplied by the number of seismograms at the point, relative to the largest number in the image |
| Legs of scattered paths | up to 55°, upward rays only | at most 45° at all heights, which gives the [printed number of seismograms](../figures/compare/hit_counts.png) at every point |
| Removed parts | zero within 2 s of S, sS and SS | zero within 3 s, full again at 4 s, from the same test |
| Newer data | every seismogram at every point | only near its reflection point (3 s) |

## Settings

| Setting | The papers | Version 1 | Version 2 |
|---|---|---|---|
| Water level (share of the peak power) | 0.0001 to 0.01 | 0.0001 | 0.001 |
| High-pass | 0.005 to 0.02 Hz | 0.01 Hz, eight poles in all | 0.015, 0.02, 0.025, 0.03 Hz, four poles in all |
| Low-pass | 0.3 Hz | 0.3 Hz, eight poles in all | 0.3 Hz, four poles in all |
| Samples per second | not printed | 5 | 10 |
| SH radiation, smallest | 0.6 | 0.6 | 0.45, because the paper's own pairs reach 0.46 with today's moment tensors |
| Distance | 65–85° | 65–85°, on a sphere | 65–85°, with the flattening of the Earth, which gives the printed distances |

## How the settings of version 2 were chosen

![Test of the recipes](../figures/compare/recipe.png)

*Every row is one recipe. a, misfit to five published seismograms. b, misfit to the published cross-sections. c, seismograms that pass the checks. Printed figures were used for this comparison only.*

The water level alone was not the problem: with the recipe of version 1, values from 0.0001 to 0.03 all miss the reflector. [One change at a time](../figures/compare/why_noisy.png)

## Assumptions

| Assumption | Version 1 | Version 2 |
|---|---|---|
| Velocity model | PREM; no test with other models | PREM; tested with three tomography models, and heights corrected with synthetic seismograms |
| Delay of ScS | none beyond the search window | one per earthquake, up to 9 s (6 s for Tonga) |
| Meaning of "weighted by hitcount" | divided by the largest count | as printed: the sum times the count. The divisor is the largest count of each image, because stripes of the North earthquakes are about five times weaker in the paper's image of all earthquakes than in their own |
| Uncertainty | earthquakes resampled | seismograms resampled, 300 times |

[Landing page](../README.md) · [Decisions](../Working_Decisions.md) · [Open questions](../Open_questions.md) · [References](../REFERENCES.md)
