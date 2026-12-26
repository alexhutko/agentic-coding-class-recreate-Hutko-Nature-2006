# Data

All records are public. They come from [EarthScope](https://www.earthscope.org), the [Northern California Earthquake Data Center](https://doi.org/10.7932/NCEDC), the [Southern California Earthquake Data Center](https://doi.org/10.7909/C3WD3xH1) and the [data centers of other continents](#data-centers). Earthquakes: [U.S. Geological Survey catalog](https://earthquake.usgs.gov/earthquakes/search/). Moment tensors: Global CMT project ([Dziewonski et al., 1981](https://doi.org/10.1029/JB086iB04p02825); [Ekström et al., 2012](https://doi.org/10.1016/j.pepi.2012.04.002)). A free EarthScope account is needed for the download; the user must add their own login.

## The data sets

| | Earthquakes | Seismograms wanted | Received | Pass the checks | Seismograms of each earthquake |
|---|---|---|---|---|---|
| **Original**: the paper's own | 15 | 266 (paper: 270) | 264 | 228 | [Pictures](supplements/original/README.md) · [PDF](supplements/data_original.pdf?raw=true) |
| **Same region**: all records since 1991 that reflect inside the paper's imaging grid | 51 | part of the next line | | 8,937 | [Pictures](supplements/modern/README.md) · [PDF](supplements/data_modern.pdf?raw=true) |
| **Expanded**: all of North America, earthquakes worldwide | 293 | 66,700 | 52,671 | 34,621 | [Pictures](supplements/expanded/README.md) · [PDF](supplements/data_expanded.pdf?raw=true) |
| **Avants et al. (2006)**: Tonga–Fiji to the western United States, 1990–2001 | 32 | 431 (paper: 442) | 419 | 298 | [Pictures](supplements/avants/README.md) · [PDF](supplements/data_avants.pdf?raw=true) |
| **Other continents**: stations outside North America | 348 | 30,622 | 20,606 | 11,371 | [Pictures](supplements/world/README.md) · [PDF](supplements/data_world.pdf?raw=true) |
| **Shallower earthquakes**: depth 100–218 km, all continents, only where the other sets leave gaps | 342 | 32,652 | 23,791 | 11,398 | [Pictures](supplements/middle/README.md) · [PDF](supplements/data_middle.pdf?raw=true) |

All use magnitudes 6.0–7.2 and distances of 65–85°, as printed in the paper. The depths are 218–610 km, as in the paper, except where the table says so. (The catalog of today gives some of the paper's own earthquakes magnitudes from 5.7 to 7.3.)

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
| no record | 14,029 |
| noisy ahead of S | 12,918 |
| no clear ScS | 1,551 |
| rings after ScS | 1,281 |
| no positive S peak | 635 |
| a gap in the record | 617 |
| rings ahead of S | 260 |
| level drifts after ScS | 221 |
| dead channel | 195 |
| S is not a spike | 188 |
| wrong sensor directions in the station file | 79 |
| no instrument response | 56 |
| fewer than three records of this earthquake | 32 |
| clipped | 17 |

"No record": the data centers answered without this record. Stations closer together than 0.3° are represented by one of them.

## Data centers

Each pair was asked at the first center that lists the station. When that center had no record, one other center was asked. For Canada this is the home center of the network, which holds records that EarthScope lacks. The British and the Catalan center are asked first for their own stations, because EarthScope lists these too, but holds only part of the records. The web service of the Northern California center did not answer from 25 December 2026 on; its last records came from its [public copy in the cloud](https://ncedc.org/db/cloud.html), which holds the same samples ([program](programs/ncedc_cloud.py)).

| Data center | Country | Pairs asked first here | Records received | Good seismograms |
|---|---|---:|---:|---:|
| [EarthScope Data Services](https://www.earthscope.org) | United States | 84,440 | 57,343 | 34,613 |
| [Southern California Earthquake Data Center](https://scedc.caltech.edu) | United States | 13,906 | 12,092 | 7,798 |
| [Northern California Earthquake Data Center](https://ncedc.org) | United States | 7,883 | 7,134 | 4,128 |
| [GEOFON, GFZ Potsdam](https://geofon.gfz.de) | Germany | 3,030 | 3,286 | 1,657 |
| [Natural Resources Canada](https://earthquakescanada.nrcan.gc.ca) | Canada | 0 | 2,148 | 1,134 |
| [EPOS-France seismological data center (Résif)](https://seismology.epos-france.fr) | France | 2,286 | 1,981 | 1,192 |
| [Istituto Nazionale di Geofisica e Vulcanologia](https://webservices.ingv.it) | Italy | 2,547 | 1,902 | 964 |
| [Kandilli Observatory, Istanbul](https://eida.koeri.boun.edu.tr) | Turkey | 2,647 | 1,785 | 972 |
| [ORFEUS Data Center, KNMI](https://www.orfeus-eu.org) | Netherlands | 2,888 | 1,655 | 773 |
| [Federal Institute for Geosciences and Natural Resources](https://eida.bgr.de) | Germany | 1,511 | 1,213 | 705 |
| [National Institute for Earth Physics](https://eida-sc3.infp.ro) | Romania | 2,008 | 1,009 | 453 |
| [GeoNet](https://www.geonet.org.nz) | New Zealand | 969 | 961 | 296 |
| [Instituto Geográfico Nacional](https://www.ign.es) | Spain | 1,018 | 943 | 436 |
| [University of Bergen and NORSAR](https://eida.geo.uib.no) | Norway | 946 | 769 | 556 |
| [British Geological Survey](https://eida.bgs.ac.uk) | United Kingdom | 864 | 730 | 405 |
| [AusPass, Australian National University](https://auspass.edu.au) | Australia | 804 | 727 | 302 |
| [Swiss Seismological Service, ETH Zurich](https://eida.ethz.ch) | Switzerland | 707 | 721 | 510 |
| [National Observatory of Athens](https://eida.gein.noa.gr) | Greece | 681 | 509 | 273 |
| [Ludwig Maximilian University, Munich](https://erde.geophysik.uni-muenchen.de) | Germany | 525 | 497 | 278 |
| [Institut Cartogràfic i Geològic de Catalunya](https://www.icgc.cat) | Spain | 314 | 258 | 124 |

Not used: F-net (Japan), which needs an account of its own that the user would have to add, and the center in Taiwan, which could not be reached.

## Tables

- [data/events.json](data/events.json): earthquakes with place, time, depth, magnitude and moment tensor.
- [data/pairs_original.csv](data/pairs_original.csv), [data/pairs_all.csv](data/pairs_all.csv): earthquake–station pairs with distance, azimuth, PREM times and SH radiation.
- [data/traces_original.csv](data/traces_original.csv), [data/traces_expanded.csv](data/traces_expanded.csv): one line per pair with the quality numbers, and the reason when a seismogram is left out.
- [data/reflector_heights.csv](data/reflector_heights.csv), [data/reflector_heights_world.csv](data/reflector_heights_world.csv): height of the reflector at every place, with its range, for the expanded data set and for the whole globe.
- [data/reflector_heights_corrected.csv](data/reflector_heights_corrected.csv): the heights of the whole globe, corrected for the velocity in D″, with the ScS–S time that the correction uses.
- [data/world_coverage.csv](data/world_coverage.csv): good seismograms and places reached, for stations in each part of the world and earthquakes in each source region.

## Credits

Networks with the most seismograms used: CI (8,121), TA (7,458), BK (3,486), CN (2,731), AK (2,251), US (1,856), UW (1,837), N4 (1,524), IU (1,113), KO (1,053), UU (1,016), NN (853). Their references are in [References](REFERENCES.md#networks). Coastlines: Natural Earth.

[Landing page](README.md) · [Decisions](Working_Decisions.md) · [Open questions](Open_questions.md) · [References](REFERENCES.md)
