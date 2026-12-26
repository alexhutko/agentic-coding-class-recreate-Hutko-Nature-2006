# Why do the stacks differ from Avants et al. (2006)?

*Question of the investigator about the [nine bins beneath the central Pacific](../figures/expanded/central.png): make the figure again with only the data that [Avants et al. (2006)](https://doi.org/10.1029/2004JB003270) used, and show what is missing.*

**Short answer. With their data, the stacks here look like theirs. The difference comes from the data, not from the processing.** Their bins held 17 to 82 seismograms from 1990–2001. Each bin now has 332 to 1,428 newer ones. They support the weak reflectors of some bins, but not the strong one of bin G.

![The nine bins with the same data, with newer data, and as published](../figures/expanded/avants.png)

*[Full caption](../figures/expanded/README.md)*

## Which data they used, and what is here

Their paper gives the number of seismograms (442) and earthquakes (37), but no list. The list was recovered from the reflection points in their Figure 2a and checked with the station map in their auxiliary Figure S1.

| | |
|---|---|
| Seismograms identified | 431 of 442, from 32 earthquakes (paper: 37) |
| In the stacks here | 195 |
| Record here, but fails the checks (noise, ringing, unclear ScS) | 99 |
| No record at the data centers, or not received | 137 |

Where many reflection points overlap in their figure, several seismograms can hide under one symbol. All that fit were taken, so a bin can hold more candidates here than the number printed in the paper (bin E). **116 more wait at the Northern California center (NCEDC), which has not answered since 25 December 2026, 21:43 PST.** The download goes on by itself when it answers.

## Bin by bin

Amplitudes are at 290 km above the core, as a share of ScS.

| Bin | Published number | Used here | Fail | No record | Waiting | Correlation with the published stack (60–400 km) | Published | Same data | Newer data | Newer seismograms |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 17 | 5 | 2 | 0 | 5 | 0.78 | −0.17 | −0.16 | +0.18 | 389 |
| B | 46 | 7 | 0 | 0 | 19 | -0.10 | +0.17 | +0.34 | +0.33 | 561 |
| C | 48 | 15 | 5 | 0 | 28 | 0.85 | −0.06 | −0.08 | +0.19 | 419 |
| D | 48 | 21 | 1 | 1 | 20 | 0.92 | +0.38 | +0.38 | +0.20 | 578 |
| E | 82 | 29 | 53 | 3 | 38 | 0.53 | −0.04 | +0.07 | +0.16 | 770 |
| F | 47 | 27 | 12 | 0 | 3 | 0.68 | −0.18 | −0.02 | +0.07 | 862 |
| G | 31 | 15 | 2 | 1 | 3 | 0.66 | +0.63 | +0.79 | +0.12 | 757 |
| H | 41 | 33 | 2 | 4 | 0 | 0.74 | +0.09 | +0.28 | +0.40 | 1,428 |
| I | 36 | 28 | 7 | 2 | 0 | 0.53 | +0.03 | +0.06 | +0.17 | 332 |

## What follows

- **The processing is not the cause.** In 8 of nine bins the stack from the same data correlates with the published one at 0.5 or better; the exception is bin B, where only 7 of 46 seismograms are in the stack. In bins D and G the same peak appears at the same height.
- **Bin G rests on few seismograms.** Its peak is 0.63 of ScS in the paper and 0.79 here from 15 of the same seismograms. With 757 newer seismograms of 46 earthquakes it is 0.12 (95%: 0.04 to 0.21). The paper itself says that stacks of fewer than 15 seismograms can change with a single one, and that more than 30 are needed for a stable stack.
- **Bin D is weaker, not absent.** 0.38 in the paper, 0.20 (95%: 0.14 to 0.26) in the newer data.
- **Part of the peaks is the end of the S pulse.** In bins B, D, G and H the readings above 225 to 335 km come less than 6 s after S (gray in the figure). A wavelet that is a little too short leaves energy there.

## Differences that remain

- Their stacks use the slower model M1 ([Ritsema et al., 1997](https://doi.org/10.1029/97JB01507)) as reference, as do the "published" and "same data" curves here. In stacks with PREM, as in the [other figure](../figures/expanded/central.png), the same reflector appears lower.
- Their checks were made by eye. Here they are automatic, and they reject 99 seismograms that the paper kept.

[Landing page](../README.md) · [Results](../RESULTS.md) · [Open questions](../Open_questions.md) · [References](../REFERENCES.md)
