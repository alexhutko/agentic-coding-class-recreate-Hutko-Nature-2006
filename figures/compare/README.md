# Figures of the original data set and of the test

All figures are 180 mm wide. The PDF files hold lines and letters as vectors. Written by `programs/figures_compare.py` and `programs/captions.py`.

![Earthquakes, stations and reflection points of the recovered data set.](map_original.png)

**Fig. 1 | Earthquakes, stations and reflection points of the recovered data set.** **a**, The 15 South American earthquakes (stars; 1991–2001, 218–610 km deep, M 5.7–7.3 in the catalog of the U.S. Geological Survey), the stations (black triangles) and the great-circle paths (gray) of the 263 usable seismograms. Dots: reflection points of ScS at the core–mantle boundary. **b**, The reflection points in detail, colored by the earthquake groups of Hutko et al. (2006), Supplementary Figure 2. Filled: the 228 seismograms used, with the number in each group; open: seismograms left out by the quality checks. Black lines: cross-sections A–A′ and B–B′ of that paper. Dashed box: its imaging grid. Reflection points were calculated in PREM. [Scalable copy (PDF)](map_original.pdf?raw=true)

![Published deconvolved SH seismograms, and the same records processed in two ways.](published_wiggles.png)

**Fig. 2 | Published deconvolved SH seismograms, and the same records processed in two ways.** Black: seismograms printed by Lay et al. (2004; stations PFO and BKS) and by Hutko et al. (2006) (MHC, PKD1 and ISA). **a**, The same records with the recipe of version 1 (orange). **b**, With the recipe of version 2 (blue). Above each row: station, epicentral distance, date and magnitude of the earthquake. In each panel: rms difference between the two lines, as a share of the S peak. S is at time zero with a peak of 1, after the mean level ahead of S was removed. The largest peak from 14 to 26 s is ScS; the peaks between S and ScS include the reflection from the top of D″. The published lines were traced for this comparison only and are not used as data. [Scalable copy (PDF)](published_wiggles.pdf?raw=true)

![Cross-sections through the images of the original data set.](images_original.png)

**Fig. 3 | Cross-sections through the images of the original data set.** SH seismograms were migrated in PREM with ScS as the reference phase, along A–A′ (left) and B–B′ (right; lines in Fig. 1). **a**, **b**, Version 1. **c**, **d**, Version 2. The published images are Figure 2a of Hutko et al. (2006). Color: sum of the deconvolved amplitudes (S peak = 1), weighted by the number of seismograms that contribute at the point relative to the largest number in the image, and scaled to the 270 seismograms of the paper. The color scale is that of the paper and is not linear: negative values are stretched about seven times. Scd and Sbc: the wave that dives below the top of D″ and the reflection from it; ScS: the reflection from the core. Dashed boxes: reflector heights given in the paper. The middle of the bright bands lies at 171 and 269 km in the published image and at 181 and 276 km in version 2. Horizontal and vertical scales are equal. [Scalable copy (PDF)](images_original.pdf?raw=true)

![The step in the reflector, its uncertainty, and other processing choices.](step_choices.png)

**Fig. 4 | The step in the reflector, its uncertainty, and other processing choices.** **a**, **b**, Mean amplitude of the migrated seismograms against height, with ScS (**a**) or S (**b**) as the reference phase. Each curve is an average over the part of A–A′ that its earthquakes cover best (South: 350–650 km; Central: 700–1,100 km); ScS was removed first. Shading: 95% range of 300 random resamplings of the seismograms. **c**, **d**, Height of the largest amplitude between 120 and 400 km when one choice is changed. Bars: 95% range. Numbers at the right: height below the Central minus height below the South earthquakes. Open symbols: amplitude not different from zero (95%), so there is no reflector and no step. Bands marked “paper”: heights given by Hutko et al. (2006) for ScS as reference. [Scalable copy (PDF)](step_choices.pdf?raw=true)

![Why the seismograms of version 1 were noisy, and why it missed the reflector.](why_noisy.png)

**Supplementary Fig. 1 | Why the seismograms of version 1 were noisy, and why it missed the reflector.** One processing choice was changed at a time, on the records of the 15 earthquakes. **a**, Noise: rms amplitude from 60 to 12 s ahead of S (median over stations, then over earthquakes). **b**, Mean rms difference from the five published seismograms of Fig. 2. **c**, Mean amplitude 261 km above the core below the Central earthquakes, where version 2 finds the northwest reflector (ScS as reference; bars: 95% range of 300 random resamplings). Filled circles: the complete recipes of version 1 (orange) and version 2 (blue). Open circles: the same recipe with the one change named at the left. The water level is a share of the largest power of the wavelet. [Scalable copy (PDF)](why_noisy.pdf?raw=true)

![Stations and earthquakes recovered by each version.](data_original.png)

**Supplementary Fig. 2 | Stations and earthquakes recovered by each version.** Open symbols: stations (triangles) and earthquakes (stars) read from Figure 1 of Hutko et al. (2006). **a**, Filled orange: the 80 seismograms used by version 1. **b**, Filled blue: the 263 usable seismograms of version 2, of which 228 pass the quality checks. [Scalable copy (PDF)](data_original.pdf?raw=true)

![Two newer earthquakes in both versions.](newer_sections.png)

**Supplementary Fig. 3 | Two newer earthquakes in both versions.** Deconvolved SH seismograms that pass the checks of each version, in order of epicentral distance; each row is one seismogram. Color: amplitude (S peak = 1 at time zero). Black lines: ScS expected in PREM. **a**, **b**, 2011-01-01 (M 7.0, 577 km deep, 26 km NNE of El Hoyo, Argentina): version 1 and version 2. **c**, **d**, 2007-07-21 (M 6.4, 290 km deep, 19 km WSW of La Quiaca, Argentina): version 1 and version 2. [Scalable copy (PDF)](newer_sections.pdf?raw=true)

![Record section of the earthquake of 2005-03-21 (M 6.9, 579 km deep, 67 km ENE of Joaquín V. González, Argentina).](newer_section.png)

**Supplementary Fig. 4 | Record section of the earthquake of 2005-03-21 (M 6.9, 579 km deep, 67 km ENE of Joaquín V. González, Argentina).** The 14 stations that both versions used. **a**, Deconvolved SH seismograms as stored by version 1. **b**, SH ground displacement in version 2. **c**, The same records after deconvolution by the average ScS wavelet of the earthquake (water level 0.001; high-pass corner 0.015 Hz, or up to 0.03 Hz for noisier records; low-pass 0.3 Hz). Every line is scaled to its S peak. At the left: station and epicentral distance. Black ticks: ScS expected in PREM. Version 1 used 19 seismograms of this earthquake, version 2 uses 189. [Scalable copy (PDF)](newer_section.pdf?raw=true)

![The paper's region from all records since 1991, in both versions.](newer_images.png)

**Supplementary Fig. 5 | The paper's region from all records since 1991, in both versions.** Cross-sections A–A′ (left) and B–B′ (right) with ScS as the reference phase, made as in the paper: every seismogram counts at every point. **a**, **b**, Version 1. **c**, **d**, Version 2. Color scale and dashed boxes as in Fig. 3. The reflection points of version 2 spread over the whole region, which blurs its reflectors in this kind of image. [Scalable copy (PDF)](newer_images.pdf?raw=true)

![Part of the core–mantle boundary reached by both versions.](newer_area.png)

**Supplementary Fig. 6 | Part of the core–mantle boundary reached by both versions.** Reflection points of ScS at the core–mantle boundary for the seismograms that pass the checks. **a**, Version 1: 913 seismograms of 36 earthquakes. **b**, Version 2: 33,766 seismograms of 242 earthquakes. Box: imaging grid of the paper. [Scalable copy (PDF)](newer_area.pdf?raw=true)

![Record section of the earthquake of 1997-01-23 (M 7.1, 276 km deep, 16 km NW of Villazón, Bolivia).](section_1997-01-23.png)

**Supplementary Fig. 7 | Record section of the earthquake of 1997-01-23 (M 7.1, 276 km deep, 16 km NW of Villazón, Bolivia).** **a**, Deconvolved SH seismograms as stored by version 1. **b**, SH ground displacement in version 2. **c**, The same records after deconvolution by the average ScS wavelet of the earthquake (water level 0.001; high-pass corner 0.015 Hz, or up to 0.03 Hz for noisier records; low-pass 0.3 Hz). Every line is scaled to its S peak. At the left: station and epicentral distance. Black ticks: ScS expected in PREM. Version 2: the 24 of 25 recovered seismograms that pass the quality checks. [Scalable copy (PDF)](section_1997-01-23.pdf?raw=true)

![Record section of the earthquake of 1993-05-24 (M 7.0, 221 km deep, 87 km W of Abra Pampa, Argentina).](section_1993-05-24.png)

**Supplementary Fig. 8 | Record section of the earthquake of 1993-05-24 (M 7.0, 221 km deep, 87 km W of Abra Pampa, Argentina).** **a**, Deconvolved SH seismograms as stored by version 1. **b**, SH ground displacement in version 2. **c**, The same records after deconvolution by the average ScS wavelet of the earthquake (water level 0.001; high-pass corner 0.015 Hz, or up to 0.03 Hz for noisier records; low-pass 0.3 Hz). Every line is scaled to its S peak. At the left: station and epicentral distance. Black ticks: ScS expected in PREM. Version 2: the 18 of 19 recovered seismograms that pass the quality checks. [Scalable copy (PDF)](section_1993-05-24.pdf?raw=true)

![Record section of the earthquake of 1999-09-15 (M 6.4, 218 km deep, 70 km SW of Uyuni, Bolivia).](section_1999-09-15.png)

**Supplementary Fig. 9 | Record section of the earthquake of 1999-09-15 (M 6.4, 218 km deep, 70 km SW of Uyuni, Bolivia).** **a**, Deconvolved SH seismograms as stored by version 1. **b**, SH ground displacement in version 2. **c**, The same records after deconvolution by the average ScS wavelet of the earthquake (water level 0.001; high-pass corner 0.015 Hz, or up to 0.03 Hz for noisier records; low-pass 0.3 Hz). Every line is scaled to its S peak. At the left: station and epicentral distance. Black ticks: ScS expected in PREM. Version 2: the 17 of 17 recovered seismograms that pass the quality checks. Empty rows in **b** and **c**: 13 stations used by version 1 but not recovered from the paper for this earthquake. [Scalable copy (PDF)](section_1999-09-15.pdf?raw=true)

![Record section of the earthquake of 2000-05-12 (M 7.2, 225 km deep, 75 km N of San Antonio de los Cobres, Argentina).](section_2000-05-12.png)

**Supplementary Fig. 10 | Record section of the earthquake of 2000-05-12 (M 7.2, 225 km deep, 75 km N of San Antonio de los Cobres, Argentina).** Version 1 did not use this earthquake. **a**, SH ground displacement in version 2. **b**, The same records after deconvolution by the average ScS wavelet of the earthquake (water level 0.001; high-pass corner 0.015 Hz, or up to 0.03 Hz for noisier records; low-pass 0.3 Hz). Every line is scaled to its S peak. At the left: station and epicentral distance. Black ticks: ScS expected in PREM. Version 2: the 41 of 41 recovered seismograms that pass the quality checks. [Scalable copy (PDF)](section_2000-05-12.pdf?raw=true)

![The recovered data set reaches the image points as often as the published one.](hit_counts.png)

**Supplementary Fig. 11 | The recovered data set reaches the image points as often as the published one.** Number of seismograms that contribute to the image. Black: read from the colors of Supplementary Figure 2 of Hutko et al. (2006). Blue: the 263 recovered seismograms, scaled to 270. Orange: the 80 seismograms of version 1. **a**, **b**, 100 and 500 km above the core along A–A′, with ScS as the reference phase. Dotted blue: only rays that leave the image point upward. Solid blue: one longest leg for all heights, as chosen. **c**, At 900 km along A–A′, against height, for both reference phases. The number falls with height, because more and more readings meet the part that is removed around S. **d**, Difference from the printed numbers against the width of that part. Over all heights and both reference phases, the rms difference is 8 of 270 seismograms. [Scalable copy (PDF)](hit_counts.pdf?raw=true)

![Choice of the processing recipe.](recipe.png)

**Supplementary Fig. 13 | Choice of the processing recipe.** Every row is one recipe for the records of the 15 earthquakes. **a**, Mean rms difference from the five published seismograms of Fig. 2 (S peak = 1). **b**, Difference from the published cross-sections (Figure 2a of Hutko et al. (2006)), from 45 to 560 km above the core: rms, as a share of the length of the printed color scale. **c**, Number of seismograms that pass the quality checks; dashed: number in the paper. Filled circles: the complete recipes of version 2 (blue) and version 1 (orange). Open circles: version 2 with the one change named at the left. The published panels were used only to choose the recipe and are not used as data. [Scalable copy (PDF)](recipe.pdf?raw=true)

![The South and the Central earthquakes each image one flat reflector.](groups_original.png)

**Supplementary Fig. 14 | The South and the Central earthquakes each image one flat reflector.** Cross-section A–A′ from the South, Central and North earthquakes (Fig. 1) and from all of them, with ScS (left) or S (right) as the reference phase. Model and color scale as in Fig. 3. The North earthquakes show no clear reflector. Dashed boxes: heights given in the paper for ScS as reference. The step lies between parts of the boundary that different groups illuminate, as in Supplementary Figure 2 of the paper. [Scalable copy (PDF)](groups_original.pdf?raw=true)
