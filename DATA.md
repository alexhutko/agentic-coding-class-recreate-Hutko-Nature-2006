# Data

All records are public. They come from [EarthScope](https://www.earthscope.org), the [Northern California Earthquake Data Center](https://doi.org/10.7932/NCEDC) and the [Southern California Earthquake Data Center](https://doi.org/10.7909/C3WD3xH1). Earthquakes: [U.S. Geological Survey catalog](https://earthquake.usgs.gov/earthquakes/search/). Moment tensors: Global CMT project ([Dziewonski et al., 1981](https://doi.org/10.1029/JB086iB04p02825); [Ekström et al., 2012](https://doi.org/10.1016/j.pepi.2012.04.002)). A free EarthScope account is needed for the download; the user must add their own login.

## The three data sets

| | Earthquakes | Seismograms wanted | Received | Pass the checks | Seismograms of each earthquake |
|---|---|---|---|---|---|
| **Original**: the paper's own | 15 | 266 (paper: 270) | 264 | 228 | [PDF](supplements/data_original.pdf) |
| **Same region**: all records since 1991 that reflect inside the paper's imaging grid | 51 | part of the next line | | 8,898 | [PDF](supplements/data_modern.pdf) |
| **Expanded**: all of North America, earthquakes worldwide | 293 | 66,700 | 51,130 | 33,766 | [PDF](supplements/data_expanded.pdf) |

All three use the ranges printed in the paper: M 6.0–7.2, depth 218–610 km, distance 65–85°. (The catalog of today gives some of the paper's own earthquakes magnitudes from 5.7 to 7.3.)

## How the paper's data set was recovered

The paper does not list its seismograms. They were recovered from its Figure 1:

1. The symbols of the figure are drawn one earthquake at a time: first the stations, then the star. The order gives the stations of each earthquake. There are 272 symbols, two more than the 270 seismograms counted in the paper's supplement.
2. The places of the stars were matched with the earthquake catalog, and those of the triangles with the station lists of the data centers. A station must have been running on that day. 266 symbols got a name; six are hidden under others.
3. Two checks: all 15 earthquakes are in Table 2 of [Thomas et al. (2004)](https://doi.org/10.1029/2004JB003013), where the year of one (30 August 1999) is a misprint for 1998. And the [number of seismograms at each image point](figures/compare/hit_counts.png) agrees with the printed one within 8 of 270.

![Stations and earthquakes recovered by each version](figures/compare/data_original.png)

| Date | Time (UTC) | Latitude | Longitude | Depth (km) | M | Group | Recovered | Used |
|---|---|---|---|---|---|---|---|---|
| 1991-06-23 | 21:22:28 | -26.80 | -63.35 | 558 | 7.3 | South | 4 | 3 |
| 1993-05-24 | 23:51:28 | -22.67 | -66.54 | 221 | 7.0 | Central | 19 | 18 |
| 1993-10-19 | 04:02:21 | -22.38 | -65.97 | 272 | 6.0 | Central | 18 | 12 |
| 1994-01-10 | 15:53:50 | -13.34 | -69.45 | 596 | 6.9 | North | 21 | 18 |
| 1994-04-29 | 07:11:29 | -28.30 | -63.25 | 562 | 6.9 | South | 7 | 7 |
| 1994-05-10 | 06:36:28 | -28.50 | -63.10 | 600 | 6.9 | South | 10 | 8 |
| 1994-08-19 | 10:02:51 | -26.64 | -63.42 | 564 | 6.5 | South | 9 | 8 |
| 1997-01-23 | 02:15:22 | -22.00 | -65.72 | 276 | 7.1 | Central | 25 | 24 |
| 1997-07-20 | 10:14:22 | -22.98 | -66.30 | 256 | 6.1 | Central | 7 | 5 |
| 1997-11-28 | 22:53:41 | -13.74 | -68.79 | 586 | 6.7 | North | 15 | 14 |
| 1998-08-30 | 07:52:25 | -23.93 | -66.91 | 220 | 5.7 | Central | 6 | 1 |
| 1999-09-15 | 03:01:24 | -20.93 | -67.28 | 218 | 6.4 | Central | 17 | 17 |
| 2000-04-23 | 17:01:17 | -28.38 | -62.94 | 610 | 6.1 | South | 23 | 17 |
| 2000-05-12 | 18:43:18 | -23.55 | -66.45 | 225 | 7.2 | Central | 41 | 41 |
| 2001-06-29 | 18:35:51 | -19.52 | -66.25 | 274 | 6.1 | Central | 44 | 35 |

Groups are those of the paper's Supplementary Figure 2. It has 54, 180 and 36 seismograms for South, Central and North; 43, 153 and 32 are used here.

## Expanded data set: why seismograms are missing

| Reason | Seismograms |
|---|---|
| no record | 15,570 |
| noisy ahead of S | 12,368 |
| no clear ScS | 1,518 |
| rings after ScS | 1,261 |
| no positive S peak | 600 |
| a gap in the record | 580 |
| rings ahead of S | 261 |
| level drifts after ScS | 210 |
| dead channel | 195 |
| S is not a spike | 182 |
| wrong sensor directions in the station file | 79 |
| no instrument response | 56 |
| fewer than three records of this earthquake | 37 |
| clipped | 17 |

"No record": the data centers answered without this record. Stations closer together than 0.3° are represented by one of them.

## Tables

- [data/events.json](data/events.json): earthquakes with place, time, depth, magnitude and moment tensor.
- [data/pairs_original.csv](data/pairs_original.csv), [data/pairs_all.csv](data/pairs_all.csv): earthquake–station pairs with distance, azimuth, PREM times and SH radiation.
- [data/traces_original.csv](data/traces_original.csv), [data/traces_expanded.csv](data/traces_expanded.csv): one line per pair with the quality numbers, and the reason when a seismogram is left out.
- [data/reflector_heights.csv](data/reflector_heights.csv): height of the reflector at every place of the expanded data set, with its range.

## Credits

Networks with the most seismograms used: CI (7,966), TA (6,116), BK (3,253), UW (1,716), CN (1,536), US (1,526), AK (1,421), N4 (1,019), UU (992), NN (836), UO (759), AV (613). Their references are in [References](REFERENCES.md#networks). Coastlines: Natural Earth.

[Landing page](README.md) · [Decisions](Working_Decisions.md) · [Open questions](Open_questions.md) · [References](REFERENCES.md)
