# Version 1 (Codex, October 2026)

> [!NOTE]
> **Kept for comparison. Version 1 did not confirm the step.** [Version 2](../README.md) replaced it in December 2026: [what changed, and why](../DIFFERENCES.md).

## Results of version 1

Full report: [page by page](report/report_pages/README.md), or as a [PDF](report/report.pdf?raw=true). Pages 8 and 9 showed figures copied from the paper; the public copy has a note there instead.

| | The paper's earthquakes: 80 seismograms, 9 earthquakes | Same region: 531 seismograms, 34 earthquakes | Wider region: 913 seismograms, 36 earthquakes |
|---|---|---|---|
| Figure 1: map, rays | [picture](figures/historical/figure1.png) ([PDF](figures/historical/figure1.pdf?raw=true)) | [picture](figures/modern_same/figure1.png) ([PDF](figures/modern_same/figure1.pdf?raw=true)) | [picture](figures/expanded/figure1.png) ([PDF](figures/expanded/figure1.pdf?raw=true)) |
| Figure 2: cross-sections | [picture](figures/historical/figure2.png) ([PDF](figures/historical/figure2.pdf?raw=true)) | [picture](figures/modern_same/figure2.png) ([PDF](figures/modern_same/figure2.pdf?raw=true)) | [picture](figures/expanded/figure2.png) ([PDF](figures/expanded/figure2.pdf?raw=true)) |
| Figure 3: cross-section in PREM (the three tomography models were not calculated) | [picture](figures/historical/figure3.png) ([PDF](figures/historical/figure3.pdf?raw=true)) | [picture](figures/modern_same/figure3.png) ([PDF](figures/modern_same/figure3.pdf?raw=true)) | [picture](figures/expanded/figure3.png) ([PDF](figures/expanded/figure3.pdf?raw=true)) |
| Figure 4: drawing of the folded slab | [picture](figures/historical/figure4.png) ([PDF](figures/historical/figure4.pdf?raw=true)) | [picture](figures/modern_same/figure4.png) ([PDF](figures/modern_same/figure4.pdf?raw=true)) | [picture](figures/expanded/figure4.png) ([PDF](figures/expanded/figure4.pdf?raw=true)) |
| Supplementary Figure 2: groups of earthquakes | [picture](figures/historical/supplement2.png) ([PDF](figures/historical/supplement2.pdf?raw=true)) | [picture](figures/modern_same/supplement2.png) ([PDF](figures/modern_same/supplement2.pdf?raw=true)) | [picture](figures/expanded/supplement2.png) ([PDF](figures/expanded/supplement2.pdf?raw=true)) |
| Supplementary Figure 3: parallel cross-sections | [picture a](figures/historical/supplement3a.png) ([PDF](figures/historical/supplement3a.pdf?raw=true)) · [picture b](figures/historical/supplement3b.png) ([PDF](figures/historical/supplement3b.pdf?raw=true)) | [picture a](figures/modern_same/supplement3a.png) ([PDF](figures/modern_same/supplement3a.pdf?raw=true)) · [picture b](figures/modern_same/supplement3b.png) ([PDF](figures/modern_same/supplement3b.pdf?raw=true)) | [picture a](figures/expanded/supplement3a.png) ([PDF](figures/expanded/supplement3a.pdf?raw=true)) · [picture b](figures/expanded/supplement3b.png) ([PDF](figures/expanded/supplement3b.pdf?raw=true)) |
| Supplementary Figure 5: horizontal slices | [picture](figures/historical/supplement5.png) ([PDF](figures/historical/supplement5.pdf?raw=true)) | [picture](figures/modern_same/supplement5.png) ([PDF](figures/modern_same/supplement5.pdf?raw=true)) | [picture](figures/expanded/supplement5.png) ([PDF](figures/expanded/supplement5.pdf?raw=true)) |
| Supplementary Figure 6: test with point scatterers | [picture](figures/historical/supplement6.png) ([PDF](figures/historical/supplement6.pdf?raw=true)) | [picture](figures/modern_same/supplement6.png) ([PDF](figures/modern_same/supplement6.pdf?raw=true)) | [picture](figures/expanded/supplement6.png) ([PDF](figures/expanded/supplement6.pdf?raw=true)) |
| Supplementary Figure 10: moved earthquakes | [picture](figures/historical/supplement10.png) ([PDF](figures/historical/supplement10.pdf?raw=true)) | [picture](figures/modern_same/supplement10.png) ([PDF](figures/modern_same/supplement10.pdf?raw=true)) | [picture](figures/expanded/supplement10.png) ([PDF](figures/expanded/supplement10.pdf?raw=true)) |
| Supplementary Figure 11: stacks | [picture](figures/historical/supplement11.png) ([PDF](figures/historical/supplement11.pdf?raw=true)) | [picture](figures/modern_same/supplement11.png) ([PDF](figures/modern_same/supplement11.pdf?raw=true)) | [picture](figures/expanded/supplement11.png) ([PDF](figures/expanded/supplement11.pdf?raw=true)) |
| Seismograms of every earthquake | [pictures](report/supplement-historical_pages/README.md) ([PDF](report/supplement-historical.pdf?raw=true)) | [pictures](report/supplement-modern_same_pages/README.md) ([PDF](report/supplement-modern_same.pdf?raw=true)) | [pictures](report/supplement-expanded_pages/README.md) ([PDF](report/supplement-expanded.pdf?raw=true)) |

## Text of October 2026

This is an independent Python reanalysis of Hutko et al. (2006),
[Nature 441, 333–336](https://doi.org/10.1038/nature04757), including later USGS
events through 2026-10-01. **It is a partial scientific reconstruction, not a
confirmed reproduction of the reported 100 km step.** Read
[the report, page by page](report/report_pages/README.md) ([PDF](report/report.pdf?raw=true)), [LaTeX source](report/report.tex), and
[panel ledger](report/panels.csv) before interpreting an image.

Four comparison sets are present: clearly marked published reference panels,
independently processed historical records, the expanded event population in
the same imaging region, and an expanded domain with illumination masks.
The three independent datasets have separate event-table/waveform supplements:

* [Historical](report/supplement-historical_pages/README.md) ([PDF](report/supplement-historical.pdf?raw=true))
* [Expanded data, original region](report/supplement-modern_same_pages/README.md) ([PDF](report/supplement-modern_same.pdf?raw=true))
* [Expanded data and region](report/supplement-expanded_pages/README.md) ([PDF](report/supplement-expanded.pdf?raw=true))

The [usage report](usage_pages/README.md) ([PDF](usage.pdf?raw=true)) distinguishes measured local computing from
unobserved remote inference usage and explicitly assumed dollar/power scenarios.

<br>Model: gpt-6-astra
<br>Reasoning effort: medium
<br>Reasoning time: 1.3 hours
<br>Run time today: ~5 minutes
<br>Run time in 2005 on a Sun Sparc 5: ~overnight.
<br>Prompt is at bottom.

## Rebuild

Run all commands from this directory. Python, package caches, temporary files,
Matplotlib configuration, optional GitHub configuration, and local Git metadata
stay **inside this project**, without reassigning `HOME`.

```bash
bash scripts/bootstrap.sh
bash rebuild.sh --online       # download permitted archives, compute, plot, compile
# With the downloaded raw cache present:
bash rebuild.sh                # repeat computations and compile without acquisition
```

The bootstrap uses a small project-local Miniconda installation, a Python 3.11
environment, and pinned Python dependencies. It deliberately disables installer
registration in `~/.conda`. System TeX Live/pdflatex is used. The code was run on
Linux; all paths are relative to the project. Six download threads and up to
16 preprocessing processes are the defaults; migration uses three event workers
per independently processed dataset (up to nine workers); `bash rebuild.sh --workers 4`
reduces CPU use. No GPU is needed. NumPy/BLAS threading is fixed to one thread
per process. `logs/latest-run.json` and `logs/run-*.json` contain actual timings,
CPU seconds, sampled process-tree memory, and exit status.

To rebuild all numerical products from raw files, remove only the generated
`data/processed`, `data/images`, and `data/validation` directories and
`data/rays-*.npz` and `.cache/migration`, then run `bash rebuild.sh`. Keep `data/raw` and `data/catalog`.
The default preprocess cache also checks the processing code, configuration,
and receiver-correction file hashes. Migration checkpoints each event, keyed by input and implementation hashes, so
interrupted runs can resume. Successful downloads are immutable caches.
To retry a failed request, remove its adjacent `*.failed.json` file and rerun
acquisition. Raw MiniSEED is retained locally and deliberately excluded from Git;
the repository includes retrieval manifests, StationXML, processed numerical
traces, and generated data. From a Git checkout, use `--online` first.

Individual commands, in dependency order:

```bash
source scripts/env.sh
python scripts/acquire.py
python scripts/process.py --workers 16
python scripts/validate.py
python scripts/migrate.py
python scripts/experiments.py
python scripts/sensitivity.py historical modern_same expanded
python scripts/validate.py --points
python scripts/compare.py
python scripts/panels.py
python scripts/plot.py
python scripts/report.py
bash scripts/compile.sh
python scripts/usage.py
```

## What is implemented

Archive response removal to displacement; metadata-based sensor orientation;
optional receiver splitting correction; SH rotation; fixed filtering and SNR
screening; USGS moment-tensor radiation screening; ScS event source stacking;
water-level deconvolution; S normalization; symmetric phase mutes; independent
spherical upgoing-ray quadrature; S/ScS-reference three-dimensional Kirchhoff
migration; hitcount weighting; wider-region illumination masks; event bootstrap
double-array stacks; source-location perturbations; and synthetic operator checks.

No authors' code, processed waveform collection, simulation outputs, plotting
scripts, or separate figure assets are used. No published plot is digitized.
The article PDF is downloaded for reading and explicitly labelled reference
comparisons only. It is not a computational input. Numerical panels in `figures/`
are generated by `scripts/plot.py` from saved NPZ/JSON arrays. Conceptual slab
diagrams are labelled schematics. Natural Earth coastlines are context only.

## Scientific limitations

The complete numerical receiver splitting corrections were not recovered; the
correction file is empty and **no observed trace has this correction applied**.
The operator itself is implemented and tested. Current USGS tensors, catalog
magnitude revisions, automatic phase picks, and approximate historical station
membership produce a different accepted trace set. One printed event year is
inferred to be a typo: the 1999-08-30 entry matches the 1998-08-30 USGS event's
coordinates and depth. The ledger and supplements retain this assumption and
all processing failures.

The full-wave Scd triplication/reflectivity and 2.5-D finite-difference solver
are not implemented. Their supplementary panels are partial or unreproduced;
kinematic examples are not substituted for full-wave results. UT/UCB/CIT numerical
tomography coefficients are absent from the permitted written specifications.
Only the perturbation operator is implemented; those model panels and UT2
cross-sections are not reproduced. Nothing in the reconstruction proves a
folded slab or a 700 K temperature contrast.

## Saved data

* `data/catalog`: USGS queries/details and station query; `events.json` is the
  canonical event table (coordinates/depths always from USGS).
* `data/raw/EVENT`: requested station lists, MiniSEED, StationXML, retrieval
  manifests and failures. Only permitted waveform/metadata providers are used.
* `data/processed/EVENT.npz`: time in seconds from USGS origin, S-normalized
  processed/deconvolved traces, ScS source wavelet and its relative time, trace
  metadata, event record, and processing fingerprint. The adjacent audit JSON
  lists rejected records. No numerical trace is clipped.
* `data/images/DATASET.npz`: latitude/longitude/depth axes; mean and weighted
  amplitudes; valid trace and event counts. Order is
  `(variant, depth, latitude, longitude)` with variants stored in the file.
  No stack is a recovered absolute velocity perturbation.
* Profile NPZ files: CMB-scale distance, amplitudes and per-event sums.
  Double-array files include event-bootstrap intervals and event counts.
* `data/validation`: saved independent tests and explicitly simplified synthetics.
* `data/comparison.json`: numerical comparison to written published scales.
* `report/panels.csv`: a separate record for every identified panel and subpanel,
  including commands, assumptions, and unsuccessful attempts.

## GitHub publication

`bash scripts/publish.sh` creates a new public repository in the authenticated
account and pushes this project. It uses project-local Git metadata to coexist
with the workspace's protected `.git` directory. GitHub CLI authentication must
be available at `$PWD/.config/gh` or via an existing environment credential.
Authorized SSH access can push, but GitHub's API still requires authentication
to create a new repository. No credentials are committed.

The required research guidance is archived in `references/AGENTS.md` and
`references/academic-style.md`; these were the only files read from that GitHub
repository. See `references/README.md` for the scientific specification sources.

## Executed outcome

The documented `bash rebuild.sh` completed all 11 stages with exit status zero
on 13 October 2026 (the final log is dated 14 October in UTC). The final run
used 315.4 seconds of summed stage wall time, 733.2 CPU-seconds, and a
maximum sampled process-tree RSS of 3.109 GB. This run reused downloaded
waveforms and preprocessing/migration caches; it is not a fresh-install timing.
The full execution record is `logs/run-20261014T001400.json`.

The historical, same-region expanded, and wider expanded datasets contain
80 traces / 9 events, 531 traces / 34 events, and 913 traces / 36 events.
Both expanded datasets retain all historical traces. Resolution and source-location
sensitivity tests are repeated for every dataset geometry. The final report has
53 pages; `logs/deliverable-checks.json` records numerical/PDF checks.
Every generated numerical panel remains a partial scientific reproduction; the
implementation does not establish the published discontinuity step.

The repository is now on GitHub.
`python scripts/package.py`
creates `deliverables.zip` with code, generated data, figures, and reports;
raw MiniSEED and environment/cache directories are excluded as above.

## ChatGPT prompt

Model: gpt-6-astra
<br>Reasoning effort: medium
<br>Reasoning time: 1.3 hours
<br>Run time: 5 minutes
<br>
The goal of this project is to independently recreate the results of Hutko et al., "Seismic detection of folded, subducted lithosphere at the core–mantle boundary": https://www.nature.com/articles/nature04757
Implement the complete described preprocessing and algorithm in Python with a focus on readability for an audience of seismologists and practical computational efficiency, i.e. only on things that add significant (more than 10s of seconds) wall clock time, ObsPy may be used, gmt may be used for figures with a map, then generate the manuscript figures from numerical results produced by your implementation. Use the published paper, its supplementary materials, and other written descriptions of the model as scientific specifications. Do not consult or use the authors' original codebase, simulation outputs, plotting scripts, source data, or figure files. Do not digitize published plots to create input data. You may inspect published figures only to assess how well your independently generated results agree with them.  You may read the figures to infer which stations and earthquakes were used.  All waveform and station metadata should be downloaded from Earthscope, NCEDC or SCEDC.  Download event data from the USGS.
Document the equations, parameter values, initial and boundary conditions, numerical methods, and any assumptions required where the written description is incomplete. Implement the model, verify it against appropriate limiting cases or consistency checks, and record the commands needed to build and run it.
Attempt every figure and panel in the main manuscript, then the supplementary figures where the documentation permits. Generate each numerical panel from saved output of your model using plotting scripts you write. Treat conceptual diagrams separately: redraw them if useful, but label them as schematics and do not count them as reproduced model results. Never substitute a copied manuscript figure for a generated result.
Create a figure-by-figure record stating, for each panel, the scientific quantity shown, the documentation and parameters used, the command that generates its data, the command that creates its plot, and whether it is independently reproduced, partially reproduced, or not reproduced. Compare your results with the publication using numerical measures where possible, including relevant scales, timing, and spatial patterns. Explain discrepancies and failed attempts plainly. Only call a panel "reproduced" if its plotted data came from your implementation.
The final deliverable is a compiled PDF report and its LaTeX source. Include your generated figures, the figure-by-figure record, a brief account of the implementation and validation, and a candid assessment of what could and could not be reproduced. If you show an image from the paper for comparison, label it clearly as a published reference and keep it visually distinct from your generated figure.
<br>
Provide a clean, documented procedure that rebuilds the model, regenerates the data and figures, and compiles the report. Run that procedure and report its outcome. Upload the code, configuration, plotting scripts, generated data, LaTeX source, and compiled PDF to a new GitHub repository in the account currently logged in; you are authorized to use the workspace's available SSH credentials for this purpose. Follow the AGENTS.md instructions at https://github.com/bradlipovsky/vdv-damage/blob/main/AGENTS.md and the academic style guide at https://github.com/bradlipovsky/vdv-damage/blob/main/brad-lipovsky-academic-style-guide.md. These two guidance files are permitted; they are not permission to use any original model code or outputs.
In your final response, link to the repository and PDF, identify which panels were generated independently, and list every panel that remains partial or unreproduced.
For this project don't save anything to the home directory. Keep all the project files in ~/DATA/Hutko_Nature_2006.
<br>
Finally, repeat the analysis with an updated data set that includes more modern data as well as the original data.  Revisit the same imaging region.  So this series of figures should include 4 sets: the original from publication, your reproduced with the original data set (as best you can deduce what it would be) and the modern expanded data set same imaging region, expanded data set to expanded regions where coverage is good.  For the expanded data set, keep the parameters the same: source-receiver distance range, source characteristics (magnitude range, depth range).  Create a supplement for each dataset where a table lists the events and one plot per event is generated that shows the processed and processed+source deconvolved traces used.  Make sure enough of the seismogram is present to be able to eyeball a SNR.  There can be a break between the S and ScS in order to preserve space while maintaing detail.
<br>
You may use these papers for guidance on processing, data selection, algorithm:
https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2005GL024989 A new probe of ULVZ S-wave velocity structure: Array stacking of ScS waveforms. Megan Avants, Thorne Lay, Edward J. Garnero
https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2004JB003270 Shear velocity variation within the D″ region beneath the central Pacific. Megan Avants, Thorne Lay, Sara A. Russell, Edward J. Garnero
<br>
Also dump out a document named usage.pdf where estimates of token usage are detailed, as well as rough estimates for cost in dollars, power usage in watts, GB of memory, number of CPU and/or GPU hours of your work.  Then estimate or document the actual usage on the local machine that the executable code will get run on.
<br>
Try to use miniconda or miniforge to keep things lightweight vs full anaconda, if possible.
