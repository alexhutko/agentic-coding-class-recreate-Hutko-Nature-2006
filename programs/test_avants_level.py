"""Why do the published stacks of Avants et al. (2006) lie lower than those made here from the same seismograms?

  python3 programs/test_avants_level.py       writes data/avants_level.json (about a minute)

Their paper says that the high-pass filter shifts the level of the stacks towards negative amplitudes. Such a shift
appears when the records are filtered, but the source wavelet that divides them is not. Here the wavelet goes through
the same filter, which takes most of the shift away again (process.py, deconvolve). This program makes the seismograms
of their list with other choices, stacks them in the nine bins, and compares each stack with the published one:

  level        mean of the published stack minus the stack made here, 60 to 400 km above the core (ScS = 1)
  correlation  of the two stacks over the same heights; it does not depend on the level

The last line of the table keeps the noisy and ringing seismograms, which the authors may have kept by eye and the checks reject.
"""
from collections import defaultdict
import csv
import json

import numpy as np

import figures_avants as A
import migrate as M
import process as P
import test_choices as C
from stations import HERE

CHOICES = [("Version 2: wavelet filtered like the records, corners 0.015\u20130.03 Hz", C.V2),
           ("wavelet not filtered, corners 0.005\u20130.02 Hz (as printed in the paper)", dict(C.V2, filtered=False, corners=C.PRINTED)),
           ("wavelet filtered, corners 0.005\u20130.02 Hz", dict(C.V2, corners=C.PRINTED)),
           ("wavelet not filtered, corners 0.015\u20130.03 Hz", dict(C.V2, filtered=False)),
           ("Version 2 with a water level of 0.0001 (printed for 38 of their events)", dict(C.V2, water=1e-4))]


KEPT_BY_EYE = ("", "noisy ahead of S", "rings ahead of S", "rings after ScS", "level drifts after ScS", "S is not a spike")


def with_noisy_ones(events):
    """The seismograms of version 2 together with those that fail only a check of noise or ringing. Without a clear S or ScS a seismogram cannot be read."""
    reason = {(r["event"], r["station"]): r["reason"] for r in csv.DictReader(open(HERE / "data/traces_avants.csv"))}
    rows = M.load_traces("avants", events, everything=True)
    return [r for r in rows if reason.get((r["event"], r["station"])) in KEPT_BY_EYE and np.isfinite(r["trace"]).all() and np.isfinite(r["scs"] + r["s"])]


def main():
    events, pairs, known = P.load_events(), defaultdict(list), A.published()
    for r in csv.DictReader(open(HERE / "data/pairs_avants.csv")):
        pairs[r["event"]].append(r)
    out = []
    for name, choice in CHOICES + [("Version 2, noisy and ringing seismograms kept", None)]:
        rows = A.with_bounce(C.run([dict(events[e], original=events[e].get("original")) for e in pairs], pairs, choice) if choice else with_noisy_ones(events))
        b, bins = np.array([(r["bounce"][0], r["bounce"][1]) for r in rows]), {}
        for q in "ABCDEFGHI":
            part = [rows[i] for i in np.flatnonzero(A.in_bin(b[:, 0], b[:, 1], q))]
            here, theirs = A.stack(A.readings(part)), np.array([np.nan if v is None else v for v in known[q]])
            ok = np.isfinite(theirs) & np.isfinite(here) & (A.KM >= 60)
            bins[q] = dict(used=len(part), at_290_km=round(float(np.interp(290, A.KM, here)), 2), level=round(float((theirs - here)[ok].mean()), 3), correlation=round(float(np.corrcoef(theirs[ok], here[ok])[0, 1]), 2))
        level, fit = (np.array([v[key] for v in bins.values()]) for key in ("level", "correlation"))
        out.append(dict(choice=name, used=len(rows), median_level=round(float(np.median(level)), 3), median_correlation=round(float(np.median(fit)), 2), bins=bins))
        print(f"{len(rows)} seismograms, published minus here {np.median(level):+.3f} of ScS, correlation {np.median(fit):.2f} (medians of nine bins): {name}", flush=True)
        print("     ", " ".join(f"{q} {v['level']:+.2f}/{v['correlation']:.2f}" for q, v in bins.items()), flush=True)
    (HERE / "data/avants_level.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
