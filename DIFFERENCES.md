# Version 1 and version 2: what changed, and why

[Hutko et al. (2006)](https://doi.org/10.1038/nature04757) found a step of 100 km in a reflector near the base of the mantle. **Version 1** (Codex, October 2026) tried to repeat this and did not find the step. **Version 2** (Claude, December 2026) started again from the paper and found it. Nothing of version 1 was taken over without a check. [Version 1 is kept, with its figures](version1/README.md).

![Version 1 above, version 2 below](figures/compare/images_original.png)

*The same two cross-sections in version 1 (upper row) and version 2 (lower row). Dashed boxes: the reflectors printed in the paper.*

| | The paper | Version 1 | Version 2 | Details |
|---|---|---|---|---|
| **Step in the reflector** | 100 km | not found | 90 km (S as reference), 80 km (ScS) | [Images](differences/4_images.md) |
| Original data set | 15 earthquakes, 270 seismograms | 9 earthquakes, 80 seismograms | 15 earthquakes, 266 recovered, 228 used | [Data sets](differences/1_data_sets.md) |
| Newer data | – | 36 earthquakes of South America, stations west of 105°W, 913 seismograms | 242 earthquakes around the Pacific, all of North America, 33,766 seismograms. With stations of [all continents](questions/3_globe.md): 44,087 seismograms of 339 earthquakes | [Data sets](differences/1_data_sets.md) |
| Source wavelet | average of 3–10 clear ScS arrivals | largest peak near the expected ScS, often the tail of S | as in the papers | [Processing](differences/2_processing.md) |
| Water level | not printed | 0.0001 of the peak power | 0.001, from the test against printed figures | [Processing](differences/2_processing.md) |
| Splitting correction | yes | no | yes | [Processing](differences/2_processing.md) |
| Misfit to five published seismograms (S peak = 1) | – | 0.32 | 0.11 | [Record sections](differences/3_record_sections.md) |
| Correlation with the published section A–A′ | – | −0.31 | 0.90 | [Images](differences/4_images.md) |
| Figures of the paper | – | tomography, synthetic seismograms and slab sections missing | all attempted | [Figure record](Figure_record.md) |

## Why version 1 failed

One setting at a time was changed, on the same records:

![One change at a time](figures/compare/why_noisy.png)

1. **The source wavelet was wrong.** Version 1 took the largest peak near the expected time of ScS, and that was often the tail of S. Dividing by such a wavelet makes the seismograms ring. Replacing only the wavelet lowers the misfit from 0.32 to 0.13 and brings the northwest reflector back.
2. **The water level was low, but this was not the main cause.** Raising only the water level, from 0.0001 to 0.001 or even 0.03, does not bring the reflector back.
3. **Too few seismograms.** Version 1 used 80 of 270, from 9 of 15 earthquakes.

[Landing page](README.md) · [Decisions](Working_Decisions.md) · [Open questions](Open_questions.md) · [References](REFERENCES.md)
