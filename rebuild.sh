#!/bin/bash
# Make everything again: records, seismograms, tests, figures, supplements, pages and PDF files.
#
#   bash rebuild.sh              all steps. What is already downloaded is not asked for again
#   bash rebuild.sh figures      only from one step on: records original synthetics expanded figures pages
#
# Needs a free EarthScope account for the download: put username=... and password=... on two lines of
# ~/.earthscope_credentials. The Python packages are in requirements.txt (bash scripts/setup.sh installs them).
# Every step goes through programs/measure.py, which keeps to the limits of USAGE_CAP.txt, runs at the
# lowest priority and writes time and memory to logs/runs.csv. Each step has its own log in ../logs.
set -u
cd "$(dirname "$0")"
PY=${PYTHON:-../envs/seismo/bin/python}
TEX=${TECTONIC:-../envs/tex/bin/tectonic}
LOGS=../logs/rebuild; mkdir -p $LOGS
STEPS="records original synthetics expanded figures pages"
FROM=${1:-records}
case " $STEPS " in *" $FROM "*) ;; *) echo "unknown step: $FROM (steps: $STEPS)"; exit 1;; esac

run() {        # run LABEL program options: one job, with its own log
    local log="$LOGS/$(echo "$1" | tr ' ,' '__').log"
    if $PY programs/measure.py "$1" $PY -u "programs/$2" "${@:3}" > "$log" 2>&1; then echo "$(date +%T)  done: $1"
    else echo "$(date +%T)  FAILED: $1 (see $log)"; touch $LOGS/failed; fi
}
from() { [[ " ${STEPS#*$FROM} " == *" $1 "* || $FROM == "$1" ]]; }
rm -f $LOGS/failed
START=$SECONDS

if from records; then              # earthquakes, stations, records: hours the first time, a minute when all is on disk
    run "earthquake list" catalog.py
    run "station pairs" stations.py
    run "download, original" download.py data/pairs_original.csv
    run "download, all" download.py data/pairs_all.csv
    # data/pairs_avants.csv was read once from Figure 2a of Avants et al. (2006) (avants_data.py), which is not in the repository.
    run "download, Avants" download.py data/pairs_avants.csv
    run "station pairs, world" world_stations.py
    run "download, world" download.py data/pairs_world.csv
    run "station pairs, 100-218 km" middle_events.py
    run "download, 100-218 km" download.py data/pairs_middle.csv
    # What the web service of the Northern California center could not deliver comes from its public copy in the cloud.
    run "download, NCEDC cloud copy" ncedc_cloud.py data/pairs_original.csv data/pairs_all.csv data/pairs_avants.csv data/pairs_world.csv data/pairs_middle.csv
    run "instrument responses" responses.py
    run "splitting values" splitting.py
fi
if from original; then             # the paper's own data set and the tests of the processing
    run "travel times against TauP" travel_times.py
    run "seismograms, original" make_traces.py original data/pairs_original.csv
    run "test of choices, step" test_choices.py step &
    run "test of choices, noise" test_choices.py noise &
    # These three need pictures of the printed Figure 2a and Supplementary Figure 2, which are not in the
    # repository (copyright). Without them the stored results are used: data/test_image.json, data/test_bands.json,
    # data/test_models.json and data/test_counts.json.
    if [ -d ../references/published_panels ]; then
        run "test, published image" test_image.py &
        run "bright bands" compare_bands.py &
        run "test, numbers of seismograms" test_counts.py &
    fi
    wait
fi
if from synthetics; then           # finite-difference seismograms: four at a time
    for m in prem bin1 lvz1 lvz2 lvz3 lvz4 jump2 step_South step_Central step_North step_second south170 south210 south250 south210fast north230 north270 north310 north350 north310fast \
             general_early4 general_early2 general_even general_late2 general_low general_high general_above; do
        while [ "$(jobs -rp | wc -l)" -ge 4 ]; do sleep 1; done
        [ -f ../processed/synthetic/$m.npz ] || run "synthetic seismograms $m" wavefield.py $m &
    done
    wait
    run "errors of the heights, general models" general_heights.py
fi
if from expanded; then
    run "seismograms, expanded" make_traces.py expanded data/pairs_all.csv
    run "seismograms, Avants" make_traces.py avants data/pairs_avants.csv
    run "seismograms, world" make_traces.py world data/pairs_world.csv
    run "seismograms, 100-218 km" make_traces.py middle data/pairs_middle.csv
    run "names of the networks" check_references.py networks
fi
if from figures; then              # figures and data supplements, several at a time
    run "test of slopes" test_slope.py &
    run "step heights" step_height.py expanded &
    run "supplement, original" supplement.py original &
    run "figures, comparison" figures_compare.py &
    wait
    run "figures, original" figures_region.py original &
    run "figures, expanded" figures_expanded.py &
    run "figures, newer earthquakes" figures_newer.py &
    wait
    { run "figures, edge" figures_edge.py; run "figures, edge from Vanuatu" figures_edge.py crossing; } &
    { run "test of the level, Avants" test_avants_level.py; run "figures, Avants" figures_avants.py; } &
    run "figures, world" figures_world.py &
    wait
    run "test of the moveout" test_moveout.py          # needs the table of heights and the lines of the sections of the step before
    run "cross-sections with their strips" figures_expanded.py sections &      # once more: the strips show the result of the test
    run "cross-sections with their strips, world" figures_world.py sections &
    run "corrected heights, world" figures_world.py corrected &               # needs the table of heights
    { run "red band with its strip" figures_edge.py; run "figures, hard and soft limits" figures_edge.py limits; } &
    wait
    if [ -f ../processed/synthetic_province/PREM.npz ]; then run "figures, slow province" province.py figure
    else run "synthetic seismograms, slow province" province.py; fi
    run "figures, modern" figures_region.py modern 1 2 2near 3 4 S1 S2 S3 S5 S6 S7 S8 S9 S10 S11 S12 &
    run "figures, modern, four models" figures_region.py modern S4 &               # half of the work by itself
    run "supplement, modern" supplement.py modern &
    run "supplement, avants" supplement.py avants &
    wait
    run "supplement, expanded" supplement.py expanded &
    run "supplement, world" supplement.py world &
    run "supplement, middle" supplement.py middle &
    wait
fi
if from pages; then                # captions, pages and PDF files, with every number from the result files
    run "captions" captions.py
    run "captions of all sets" captions_region.py
    run "which center delivered each record" deliveries.py
    run "pages" pages.py
    run "usage" usage.py
    for t in usage summary/summary report/report; do
        XDG_CACHE_HOME=$PWD/../.cache $TEX --keep-logs $t.tex > $LOGS/$(basename $t).log 2>&1 && echo "$(date +%T)  done: $t.pdf" || { echo "$(date +%T)  FAILED: $t.pdf"; touch $LOGS/failed; }
        rm -f $t.log $t.aux $t.out $t.blg $t.bbl
    done
    run "pictures of PDF files" picture_pages.py            # for browsers and networks that do not show a PDF on GitHub
fi
OUTCOME="all steps finished"; [ -f $LOGS/failed ] && OUTCOME="finished with failures"
[ -f logs/rebuilds.csv ] || echo "end_utc,first_step,seconds,outcome" > logs/rebuilds.csv
echo "$(date -u +%Y-%m-%dT%H:%M),$FROM,$((SECONDS - START)),$OUTCOME" >> logs/rebuilds.csv
$PY programs/pages.py > $LOGS/pages.log 2>&1            # once more, with the outcome of this run on the timeline page
echo "$OUTCOME, $((SECONDS - START)) s"
[ ! -f $LOGS/failed ]
