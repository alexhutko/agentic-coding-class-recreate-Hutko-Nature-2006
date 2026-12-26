# Why do the stacks differ from Avants et al. (2006)?

*Question of the investigator about the [nine bins beneath the central Pacific](../figures/expanded/central.png): make the figure again with only the data that [Avants et al. (2006)](https://doi.org/10.1029/2004JB003270) used, and show what is missing.*

**Short answer. With their data, the stacks here look like theirs. The difference comes from the data, not from the processing.** Their bins held 17 to 82 seismograms from 1990–2001. Each bin now has 332 to 1,427 newer ones. In the newer stacks most of the amplitude at 290 km follows S at a fixed delay, like a tail of S and unlike a reflection. The strong peak of bin G is not in the newer data.

![The nine bins with the same data, with newer data, and as published](../figures/expanded/avants.png)

*[Full caption](../figures/expanded/README.md)*

## Which data they used, and what is here

Their paper gives the number of seismograms (442) and earthquakes (37), but no list. The list was recovered from the reflection points in their Figure 2a and checked with the station map in their auxiliary Figure S1.

| | |
|---|---|
| Seismograms identified | 431 of 442, from 32 earthquakes (paper: 37) |
| Pass the checks here | 298, 277 of them in the nine bins |
| Record here, but fails the checks (noise, ringing, unclear ScS) | 121 |
| No record at the data centers, or not received | 12 |

**Missing at the data centers, by earthquake (bin in brackets):** 1991-04-18: CI.ISA (H); 1994-03-09: CI.RPV (E); 1994-03-31: CI.DGR (outside the bins); 1994-04-18: CI.SBC (G); 1995-09-14: CI.CALB (E), CI.OSI (E); 1996-07-20: CI.SOT (H), CI.PAS (H); 1999-04-13: CI.RUS (I), CI.SMS (I); 2000-12-18: CI.DEV (H); 2001-09-12: BK.BDM (D).

**Fail the checks:** noisy ahead of S (89), rings after ScS (12), fewer than three records of this earthquake (9), no positive S peak (6), no clear ScS (5). One line for every seismogram, with its reason: [data/traces_avants.csv](../data/traces_avants.csv).

Where many reflection points overlap in their figure, several seismograms can hide under one symbol. All that fit were taken, so a bin can hold more candidates here than the number printed in the paper (bin E).

## Bin by bin

Highest amplitude: its height above the core, between 120 and 350 km. The last amplitudes are at 290 km, as a share of ScS.

| Bin | Published number | Used here | Fail | No record | Highest amplitude, published | Highest amplitude, same data | Correlation with the published stack (60–400 km) | Published | Same data | Newer data | Newer seismograms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 17 | 9 | 3 | 0 | 165 km | 190 km | 0.68 | −0.17 | −0.04 | +0.15 | 388 |
| B | 46 | 15 | 11 | 0 | 260 km | 235 km | 0.63 | +0.17 | +0.18 | +0.31 | 562 |
| C | 48 | 41 | 7 | 0 | 170 km | 190 km | 0.36 | −0.06 | −0.03 | +0.20 | 417 |
| D | 48 | 37 | 5 | 1 | 275 km | 340 km | 0.77 | +0.38 | +0.29 | +0.18 | 574 |
| E | 82 | 62 | 58 | 3 | 250 km | 240 km | 0.70 | −0.04 | +0.09 | +0.16 | 766 |
| F | 47 | 31 | 11 | 0 | 145 km | 210 km | 0.57 | −0.18 | −0.02 | +0.07 | 858 |
| G | 31 | 18 | 2 | 1 | 300 km | 295 km | 0.69 | +0.63 | +0.86 | +0.11 | 757 |
| H | 41 | 34 | 1 | 4 | 275 km | 255 km | 0.72 | +0.09 | +0.21 | +0.40 | 1,427 |
| I | 36 | 30 | 5 | 2 | 270 km | 265 km | 0.86 | +0.03 | +0.28 | +0.15 | 332 |

## Reflection, or tail of S?

The [red band](1_red_band.md) showed that a long tail of S can look like a reflector. The delay of a reflection after S changes with distance; a tail has the same delay everywhere. So every seismogram was also read at the delays that belong to another seismogram of its bin (mixed times). A reflection is mostly lost then, a tail stays. Amplitudes at 290 km, as a share of ScS, with the 95% range of 100 mixed stacks:

| Bin | Newer data | Newer data, mixed times | A true reflection would leave | Same data | Same data, mixed times | A true reflection would leave |
|---|---|---|---|---|---|---|
| A | +0.15 | +0.18 (+0.12 to +0.24) | +0.02 | −0.04 | +0.05 (−0.20 to +0.28) | 0.00 |
| B | +0.31 | +0.22 (+0.16 to +0.26) | +0.04 | +0.18 | +0.19 (−0.03 to +0.35) | +0.03 |
| C | +0.20 | +0.13 (+0.07 to +0.19) | +0.02 | −0.03 | +0.04 (−0.05 to +0.15) | −0.01 |
| D | +0.18 | +0.21 (+0.15 to +0.26) | +0.03 | +0.29 | +0.25 (+0.13 to +0.37) | +0.06 |
| E | +0.16 | +0.13 (+0.08 to +0.17) | +0.02 | +0.09 | +0.09 (0.00 to +0.15) | +0.03 |
| F | +0.07 | +0.05 (+0.02 to +0.08) | +0.01 | −0.02 | +0.02 (−0.09 to +0.11) | 0.00 |
| G | +0.11 | +0.22 (+0.11 to +0.31) | +0.02 | +0.86 | +0.73 (+0.62 to +0.83) | +0.52 |
| H | +0.40 | +0.33 (+0.29 to +0.37) | +0.08 | +0.21 | +0.15 (−0.03 to +0.29) | +0.05 |
| I | +0.15 | +0.19 (+0.12 to +0.25) | +0.03 | +0.28 | +0.17 (+0.09 to +0.26) | +0.12 |

- **In the newer data most of this amplitude is the tail of S.** In 6 of the nine bins the stack with the right times is not higher than the mixed stacks. At most 0.09 of ScS (bin B) can be a reflection.
- **The strong peak of bin G is at least partly the tail of S too.** With mixed times 0.73 of its 0.86 is left, where a true reflection would leave 0.52. With 18 seismograms from nearly the same distance the test cannot say how much is reflected.

## What follows

- **The processing is not the cause.** In 8 of nine bins the stack from the same data correlates with the published one at 0.5 or better (bin C: 0.36). In 7 bins the highest amplitude lies within 30 km of the published height (exceptions: D and F).
- **One difference is systematic.** In 7 of the nine bins the published stack lies lower between 60 and 400 km, by 0.12 of ScS in the median and by 0.26 in bin I. The peaks agree, the level does not. The paper names the reason: its high-pass filter shifts the level. Here the source wavelet goes through the same filter as the records, which takes most of the shift away again. With an unfiltered wavelet the difference nearly disappears ([test](#the-level-of-the-stacks)).
- **Bin G rests on few seismograms.** Its peak is 0.63 of ScS in the paper and 0.86 here from 18 of the same seismograms. With 757 newer seismograms of 46 earthquakes it is 0.11 (95%: 0.02 to 0.19). The paper itself says that stacks of fewer than 15 seismograms can change with a single one, and that more than 30 are needed for a stable stack.
- **Bin D is weaker in the newer data.** 0.38 in the paper, 0.18 (95%: 0.13 to 0.24) in the newer data.
- **Part of the peaks is the end of the S pulse.** In bins B, D, G and H the readings above 205 to 340 km come less than 6 s after S (gray in the figure). A wavelet that is a little too short leaves energy there.

## The level of the stacks

Their seismograms were made again with other choices, and stacked in the nine bins. Level: published stack minus the stack made here, mean between 60 and 400 km, as a share of ScS. Both numbers are medians of the nine bins.

| Choice | Seismograms | Level | Correlation |
|---|---|---|---|
| Version 2: wavelet filtered like the records, corners 0.015–0.03 Hz | 298 | −0.12 | 0.69 |
| wavelet not filtered, corners 0.005–0.02 Hz (as printed in the paper) | 314 | −0.05 | 0.60 |
| wavelet filtered, corners 0.005–0.02 Hz | 290 | −0.12 | 0.71 |
| wavelet not filtered, corners 0.015–0.03 Hz | 313 | +0.04 | 0.60 |
| Version 2 with a water level of 0.0001 (printed for 38 of their events) | 276 | −0.07 | 0.71 |
| Version 2, noisy and ringing seismograms kept | 399 | −0.07 | 0.64 |

The level of the published stacks lies between those of the two unfiltered choices, so the filter explains it. The peaks depend little on these choices. The last line answers another question: the authors kept more seismograms than the checks here do. With 101 noisy or ringing ones added, the median correlation goes from 0.69 to 0.64, and the peak of bin G at 290 km stays at 0.86 of ScS. So the checks do not cause the differences. Version 2 keeps its recipe, because it comes closest to the published image of the Cocos region ([test of the choices](../figures/compare/README.md)).

## Differences that remain

- Their stacks use the slower model M1 ([Ritsema et al., 1997](https://doi.org/10.1029/97JB01507)) as reference, as do the "published" and "same data" curves here. In stacks with PREM, as in the [other figure](../figures/expanded/central.png), the same reflector appears lower.
- Their checks were made by eye. Here they are automatic, and they reject 121 seismograms that the paper kept. The table above shows what happens when the noisy ones stay in ([test](#the-level-of-the-stacks)).

[Landing page](../README.md) · [Results](../RESULTS.md) · [Open questions](../Open_questions.md) · [References](../REFERENCES.md)
