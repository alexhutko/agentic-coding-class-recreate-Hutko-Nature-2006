# Methods

**Sources.** The method is that of [Hutko et al. (2006)](https://doi.org/10.1038/nature04757): Kirchhoff migration of deconvolved SH seismograms. The seismograms are prepared as in [Lay et al. (2004)](https://doi.org/10.1029/2004GL020300) and [Avants et al. (2006)](https://doi.org/10.1029/2004JB003270), on which that paper builds. All programs were written anew in Python from the printed descriptions, with [ObsPy](https://doi.org/10.1088/1749-4699/8/1/014003) (Krischer et al., 2015) for reading records. Settings that no paper prints were inferred by comparison with printed figures. Those figures were used for the comparison only, never as data.

## 1. From a record to a deconvolved seismogram

| Step | What is done | Program |
|---|---|---|
| 1 | Remove the instrument response: ground displacement. High-pass (two-pass Butterworth, two poles) | [process.py](programs/process.py) |
| 2 | Undo shear-wave splitting below the station, with published fast directions and delay times ([IRIS DMC, 2012](https://doi.org/10.17611/DP/SWS.1)) | [splitting.py](programs/splitting.py) |
| 3 | Rotate to SH, with S positive | process.py |
| 4 | Make the source wavelet: align the clearest ScS arrivals of the earthquake (ten at most), average them, crop the average to one positive pulse | process.py |
| 5 | Divide the spectrum by that of the wavelet, with a water level; low-pass | process.py |
| 6 | Set the level ahead of S to zero, scale to the S peak | [make_traces.py](programs/make_traces.py) |
| 7 | Check the seismogram: noise and ringing ahead of S, width of S, height of ScS, level and ringing after ScS | make_traces.py |
| 8 | Read the ScS times again, now from the deconvolved seismograms, and repeat steps 4 to 7 with five sets of clear arrivals: the ten, five and three clearest, the next ten, and the ten after these. Keep the wavelet with which most seismograms pass the checks | make_traces.py |

$$D(f)=\frac{U(f)\,W^*(f)}{\max\left(|W(f)|^2,\;c\,|W|^2_{\max}\right)}\;\frac{1}{1+(f/f_c)^4}$$

$U$: spectrum of the SH displacement. $W$: spectrum of the wavelet, with the same high-pass. $c$: water level. $f_c$: corner of the low-pass. No check looks at the time between S and ScS, where a D″ reflection would arrive.

**Why ScS is read twice.** In the records ScS is a broad pulse near the end of S, and in some earthquakes its first time is 3 to 4 s wrong. After the first deconvolution it is a spike. In the example below 365 of 508 seismograms pass instead of 167. In the whole expanded data set 34,621 pass instead of 30,488. In the paper's own data set it makes almost no difference (228 instead of 227).

![One earthquake with its first and its chosen wavelet](figures/expanded/reading.png)

*The Fiji region earthquake of 2022-11-12 (M7.0), one line per seismogram. Dots: ScS times read from the records (a) and from the deconvolved seismograms (b).*

## 2. From seismograms to an image

Every point $x$ of a grid above the core is treated as a scatterer. Each seismogram $d_k$ is read at the time at which a wave scattered at $x$ would arrive, and the readings are added:

$$A(x)=\frac{N(x)}{N_{\max}}\sum_k d_k\left(t_k+T_{source\to x}+T_{x\to station}-T_k\right)$$

$N$ is the number of seismograms that contribute at the point, and $N_{\max}$ the largest number in the image: the paper weights its sums "according to the hitcount". $t_k$ is the observed time of the reference phase (S or ScS), and $T_k$ its time in PREM ([Dziewonski & Anderson, 1981](https://doi.org/10.1016/0031-9201\(81\)90046-7)). S, sS and SS, and for some images ScS, are removed first with a taper of 4 s. A reading in a removed part is not counted. Program: [migrate.py](programs/migrate.py).

For the newer and wider data sets, a seismogram counts only at points where the scattered wave arrives at most 3 s after a mirror reflection from the same depth. Otherwise, seismograms that reflect far away would blur the image. The weight of a seismogram fades out over the last 1.5 s of this limit, and over the last 3° before the turning point of its rays. With hard limits all seismograms of an earthquake would stop at the same line, which looks like a sharp vertical edge.

**Stacks for flat reflectors.** Seismograms with nearby reflection points are read at the time of a mirror reflection from each height and averaged, as in the double-array stacks of the paper. On the map of heights, a place needs 30 seismograms from at least three earthquakes. A reflector counts there only when 95% of the resamplings give the same height within 30 km, when the stack falls below 70% of its peak on both sides, and when the readings at least 6 s after S, with the end of the S pulse taken off, give the same height and at least half of the strength. How often the tail of S or noise passes these rules is tested with mixed reading times ([test_moveout.py](programs/test_moveout.py), [figure](figures/world/moveout.png)): every seismogram is read at the delays that belong to another station of the same place. A reflection is lost, anything with a fixed delay stays. Then 20 (S as reference) and 76 (ScS) of 1,658 places pass, instead of 754 and 667. The same test along every cross-section gives the strip on top of it, and [control images](figures/expanded/control.png) of all sections. Uncertainties are 95% ranges of random resamplings of the seismograms.

## 3. Settings

| Setting | Value | From |
|---|---|---|
| Earthquakes | M 6.0–7.2, depth 218–610 km, distance 65–85° | printed in the paper |
| Low-pass | 0.3 Hz | printed |
| High-pass | lowest of 0.015, 0.02, 0.025, 0.03 Hz that passes the checks | papers: 0.005–0.02 Hz. Chosen with the [test of the recipes](figures/compare/recipe.png) |
| Water level $c$ | 0.001 of the peak power | papers: 0.0001–0.01. Chosen with the same test |
| Wavelet | 3–10 ScS arrivals, averaged, then cropped; the set with which most seismograms pass | printed in Lay et al. (2004) and Avants et al. (2006) |
| Grid | 0.2° by 0.2° by 10 km, 6°S–20°N, 103–77°W, depth 2,310–2,910 km | printed |
| Legs of a scattered path | at most 45°, the same for all heights | printed; how it is measured was inferred from the printed [counts of seismograms](figures/compare/hit_counts.png) |
| Parts removed around S, sS, SS (and ScS) | zero within 3 s, full again at 4 s | printed: "symmetric 4 s tapers"; the shape was inferred from the same counts |
| SH radiation of S and ScS | at least 0.45 of the largest | printed: 0.6. With Global CMT tensors the paper's own pairs reach down to 0.46 |
| Checks | noise ahead of S below 0.15 (rms), ringing below 0.6, S narrower than 6.0 s, ScS above 0.1 and 2.0 times the noise, drift below 0.15, ringing after ScS below 0.2 (S peak = 1) | replaces the authors' judgment by eye |

## 4. More data: the whole globe

The steps above are the same for all data sets. What is different for the newer ones:

| Question | Rule | Why |
|---|---|---|
| Which stations? | North America: permanent stations and USArray. Other continents: all open broadband stations, permanent ones first. One station in every 0.3° | Close neighbors see the same place |
| Which pairs are requested? | Outside North America only those that reflect within 2.5° of a place that can reach 30 seismograms of three earthquakes | Single records cannot make a stack |
| Which wavelet? | Each continent gets its own for each earthquake | S leaves the earthquake in another direction towards Europe than towards Australia, and its pulse differs |
| Which earthquakes? | The limits of the paper (M 6.0–7.2, 218–610 km deep). Where these leave gaps, also 100–218 km deep | See below |

**Earthquakes 100 to 218 km deep.** The surface reflection sS follows S, and for a shallow earthquake it arrives between S and ScS or soon after ScS, where it can be taken for a D″ reflection or spoil the wavelet. Such a pair is used only when sS comes at least 20 s after ScS. The checks of the seismogram then end 6 s before sS. Program: [middle_events.py](programs/middle_events.py).

**Data of Avants et al. (2006).** Their list was recovered from the symbols of their figures by [avants_data.py](programs/avants_data.py), then processed like everything else. The result and what is missing: [question 2](questions/2_avants_2006.md).

## 5. Other calculations

- **Travel times** ([travel_times.py](programs/travel_times.py)): the mantle is cut into 5 km shells with exact formulas for time and distance in each.
- **Tomography** ([tomography.py](programs/tomography.py)): times along PREM rays are corrected with the models UT ([Grand, 2002](https://doi.org/10.1098/rsta.2002.1077)), CIT ([Ritsema & van Heijst, 2000](https://pubmed.ncbi.nlm.nih.gov/11077479/)) and UCB ([Mégnin & Romanowicz, 2000](https://doi.org/10.1046/j.1365-246X.2000.00298.x)), as in the paper.
- **Synthetic seismograms** ([wavefield.py](programs/wavefield.py)): SH waves in a slice through the mantle that is turned around the axis through the source, by finite differences. The paper used programs that are not public.
- **Corrected heights** ([general_heights.py](programs/general_heights.py), [figures_world.py](programs/figures_world.py)): seven layered models with a reflector at a known height bring ScS 4 s early to 2 s late. Their synthetic seismograms (source 500 km deep, stations at 70 to 80°) are stacked and read like the data. The error of the height is a straight line against the ScS–S time, one for S and one for ScS. [Models and errors](questions/3_globe.md#height-of-the-reflector)
- **Slow province** ([province.py](programs/province.py)): the same finite differences for PREM with a slow block above the core, to test [the red band](questions/1_red_band.md) beneath the central Pacific.
- **True heights** ([step_height.py](programs/step_height.py)): synthetic seismograms for layered models are stacked like the data. The models have the observed ScS–S times.

## 6. Checks

| Check | Result |
|---|---|
| Sums over a boundary (test of slopes) against finite differences, for the same step | the peak changes sides within 1.5° of distance; heights within 10 km |
| Travel times against the TauP program ([Crotwell et al., 1999](https://doi.org/10.1785/gssrl.70.2.154)) | agree within 0.002 s |
| Count of seismograms at each image point against the printed count | rms difference 8 of 270 |
| Five published seismograms | rms difference 0.11 of the S peak (version 1: 0.32) |
| Published cross-sections | correlation 0.90 and 0.91 (version 1: −0.31 and 0.43) |
| Two point scatterers | found at the right place, smeared along the paths, [as in the paper](figures/original/supplementary6.png) |
| Synthetic ScS–S times against PREM | agree within 0.25 s from 62° to 88° |
| Only readings at least 6 s after S, with the end of the S pulse taken off | the step changes by no more than 20 km |
| Stacks from the data of Avants et al. (2006) alone against their nine published stacks | correlation 0.5 or higher in eight of nine ([figure](figures/expanded/avants.png)) |
| Height beneath Siberia against published ones (about 290 km: [Weber & Davis, 1990](https://doi.org/10.1111/j.1365-246X.1990.tb00544.x); [Gaherty & Lay, 1992](https://doi.org/10.1029/91JB02347)) | 315 km (S) and 260 km (ScS) with PREM; [corrected](figures/world/corrected.png): 305 to 307 km |
| Synthetic seismograms of a 100 km step | the step is found, but [underestimated](figures/original/supplementary9.png), as in the paper |

## 7. Assumptions

- Velocities depend on depth only (PREM), except in the tomography test. Heights shift when the true velocity differs, so section 3 of [Results](RESULTS.md) corrects them.
- The scattered wave has the same shape as ScS, and all scatterers radiate equally in all directions.
- One splitting value per station holds for all directions.
- Reflections come from below the surface point halfway between earthquake and station, to within the Fresnel zone of several hundred kilometers.

[Landing page](README.md) · [Decisions](Working_Decisions.md) · [Open questions](Open_questions.md) · [References](REFERENCES.md)
