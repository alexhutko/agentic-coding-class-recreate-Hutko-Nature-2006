# Where on the globe are the data dense enough?

*Question of the investigator: which data outside the contiguous United States can image the top of D″? Is Alaska dense enough? Which earthquakes do European stations see?*

**Short answer. Alaska: yes, for Tonga–Fiji–Kermadec, Mariana–Izu–Bonin, Philippines–Celebes, South America. Europe: yes, for Japan–Kuril–Okhotsk, Mariana–Izu–Bonin, South America.** With stations of all continents, 44,087 good seismograms cover 1,106 places of the core–mantle boundary. A reflector is found at 494 of them with S as reference, and at 435 with ScS.

A place counts when at least 30 good seismograms from at least three earthquakes, with five or more each, reflect within 2.5° (150 km at the core). Places are 1.5° apart. The method and the checks are those of the [expanded data set](../METHODS.md).

![Earthquakes, stations and reflection points of the whole globe](../figures/world/map.png)

## Which stations see which earthquakes

![Good seismograms by part of the world and source region](../figures/world/coverage.png)

*Upper number: good seismograms. Lower number: places that this combination covers without any other data. [Full caption](../figures/world/README.md)*

### Alaska and northwestern Canada

| Earthquakes in | Good seismograms | Earthquakes | Places reached | Where the waves reflect (places) |
|---|---|---|---|---|
| Tonga–Fiji–Kermadec | 1,966 | 76 | 82 | Central Pacific (75); Western Pacific (7) |
| Mariana–Izu–Bonin | 432 | 13 | 42 | North Pacific–Alaska (42) |
| Philippines–Celebes | 421 | 9 | 26 | Northern Japan (25); Philippine Sea (1) |
| South America | 118 | 5 | 6 | Cocos–Caribbean (6) |
| New Guinea | 247 | 4 | 0 | none with enough data |
| Vanuatu–Solomon Islands | 189 | 4 | 0 | none with enough data |

Alaska became dense when USArray moved there (2014–2021). Its stations add the northern and western edges of the central Pacific region and the North Pacific.

### Europe

| Earthquakes in | Good seismograms | Earthquakes | Places reached | Where the waves reflect (places) |
|---|---|---|---|---|
| Japan–Kuril–Okhotsk | 4,371 | 28 | 203 | Siberia (138); Arctic Ocean (53); Central Asia (12) |
| Mariana–Izu–Bonin | 1,523 | 27 | 84 | Siberia (50); Central Asia (34) |
| South America | 261 | 19 | 19 | Central Atlantic (19) |
| Indonesia | 103 | 4 | 3 | South Asia (3) |
| Taiwan–Ryukyu | 254 | 2 | 0 | none with enough data |

European stations are the best addition outside America. Their distance from the Japan–Kuril–Okhotsk earthquakes is right for S and ScS, and the waves reflect beneath Siberia and the Arctic Ocean, where earlier studies found a reflector.

### Other continents

| Stations in | Earthquakes in | Good seismograms | Places reached | Where the waves reflect (places) |
|---|---|---|---|---|
| East Asia | Tonga–Fiji–Kermadec | 1,231 | 50 | New Guinea (25); Western Pacific (25) |
| Antarctica | Tonga–Fiji–Kermadec | 513 | 34 | South Pacific (24); Tasman Sea–New Zealand (10) |
| Australia | Mariana–Izu–Bonin | 230 | 19 | New Guinea (19) |
| West Asia | Indonesia | 233 | 10 | Southeast Asia (10) |
| Australia | Japan–Kuril–Okhotsk | 437 | 5 | Philippine Sea (4); New Guinea (1) |
| Antarctica | South America | 221 | 3 | Antarctica (3) |

## Height of the reflector

![Height of the reflector on the whole globe](../figures/world/heights.png)

| Region | Places | Most seismograms / earthquakes at one place | With a reflector: S / ScS as reference | Median height: S / ScS | ScS–S time against PREM (median) |
|---|---|---|---|---|---|
| Cocos–Caribbean | 230 | 2,141 / 40 | 141 / 158 | 230 km / 200 km | −1.7 s |
| North Pacific–Alaska | 192 | 550 / 18 | 128 / 82 | 260 km / 280 km | +0.2 s |
| Central Pacific | 184 | 4,753 / 90 | 9 / 5 | 295 km / 220 km | +3.6 s |
| Siberia | 167 | 543 / 26 | 109 / 85 | 315 km / 260 km | −2.0 s |
| Arctic Ocean | 56 | 573 / 13 | 39 / 44 | 285 km / 215 km | −2.5 s |
| New Guinea | 55 | 159 / 39 | 2 / 3 | – / – | +4.0 s |
| Central Asia | 46 | 369 / 24 | 33 / 32 | 285 km / 285 km | −0.7 s |
| Western Pacific | 36 | 98 / 42 | 0 / 0 | – / – | +3.4 s |
| South Pacific | 25 | 87 / 36 | 5 / 2 | 305 km / – | −0.5 s |
| Northern Japan | 25 | 193 / 9 | 13 / 15 | 240 km / 205 km | −2.2 s |
| Central Atlantic | 20 | 188 / 18 | 3 / 0 | – / – | −0.3 s |
| Northwest Pacific | 19 | 197 / 4 | 0 / 2 | – / – | +0.7 s |
| Tasman Sea–New Zealand | 10 | 81 / 19 | 8 / 0 | 305 km / – | −2.9 s |
| Southeast Asia | 10 | 80 / 9 | 0 / 0 | – / – | +0.1 s |
| Philippine Sea | 9 | 47 / 8 | 0 / 1 | – / – | −2.1 s |
| South Asia | 7 | 77 / 7 | 0 / 0 | – / – | +0.3 s |
| Australia | 6 | 65 / 27 | 0 / 0 | – / – | +2.0 s |
| South America | 6 | 137 / 24 | 3 / 6 | – / 188 km | −3.3 s |

**Why S and ScS give different heights.** Heights are read with PREM and not corrected. Where ScS comes earlier after S than in PREM, the height with ScS as reference is too low, or the height with S is too high, by about 20 km for each second. Which of the two is wrong depends on where the wave gains the time. Beneath the Cocos plate it is gained below the reflector, and synthetic seismograms showed that the height with S is nearly right there (8 to 20 km too high).

Regions with fewer than five places are left out. All places: [data/reflector_heights_world.csv](../data/reflector_heights_world.csv), one line per place with both heights, their 95% ranges and the numbers of seismograms and earthquakes.

**The reflector is found where the lowermost mantle is fast.** Where ScS comes at least 1 s early, a reflector is found at 62% of 414 places with S as reference and at 57% with ScS. Where ScS comes at least 1 s late, it is 16% and 12% of 344 places. This is what a phase change does that sits higher in cold (fast) mantle and lies close to the core, or is missing, in hot (slow) mantle. Two cautions: in slow regions S has a longer tail, which can hide a weak reflection, and neighboring places share many seismograms.

![ScS–S times against PREM, and the share of places with a reflector](../figures/world/speed.png)

**How often would noise or the tail of S pass for a reflector?** The delay of a reflection after S changes with distance, because it is a nearly fixed share of the time between S and ScS. Echoes and the tail of S have a fixed delay. So every seismogram was read at the delays that belong to another station of the same place. With these mixed times 12 places pass the rules with S as reference and 56 with ScS. With the right times it is 494 and 435, and at 494 and 428 of these the peak is higher than in 95% of the mixed stacks. [Figure](../figures/world/moveout.png)

**Compared with earlier work.** Beneath northern Siberia, [Weber & Davis (1990)](https://doi.org/10.1111/j.1365-246X.1990.tb00544.x) placed the reflector about 290 km above the core, from Kuril earthquakes at the Gräfenberg array in Germany. [Gaherty & Lay (1992)](https://doi.org/10.1029/91JB02347) found the same height from SH waves between the Arctic Ocean near Novaya Zemlya and northern India, with places where the reflection is missing. Here the median beneath Siberia is 315 km with S as reference and 260 km with ScS, from 109 and 85 of 167 places.

## Data sets

| | Earthquakes | Seismograms wanted | Received | Pass the checks | Stations |
|---|---|---|---|---|---|
| Stations of North America, earthquakes 218–610 km deep | 293 | 66,700 | 51,130 | 33,766 | 3,815 |
| Stations of all other continents, earthquakes 218–610 km deep | 348 | 30,474 | 19,054 | 10,321 | 3,263 |
| **All** | 339 with good seismograms | 97,174 | 70,184 | **44,087** | 7,078 |

Records of the other continents come from 15 public data centers. [Centers, networks and credits](../DATA.md)

## What is missing

- **Japan's F-net and Taiwan's network.** F-net is public but needs its own account, which the user would have to add. The Taiwanese center could not be reached.
- **Only pairs that can help were requested.** A pair was left out when its reflection point lies where even all listed stations together cannot reach 30 seismograms from three earthquakes.
- **Africa, South America and the oceans** have too few long-running stations at the right distances from deep earthquakes.

[Landing page](../README.md) · [Results](../RESULTS.md) · [Open questions](../Open_questions.md) · [References](../REFERENCES.md)
