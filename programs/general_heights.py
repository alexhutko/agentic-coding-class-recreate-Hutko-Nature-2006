"""How far is a height read with PREM from the true height, anywhere on the globe? Seven general models.

  python3 programs/general_heights.py            (needs the "general" models of wavefield.py)

step_height.py corrects the heights on the two sides of the step with models made for these two places. For the rest of
the globe, seven general models are used: a source 500 km deep, stations from 65 to 85 degrees, a reflector with a
velocity jump of 1.5%, and a velocity below it that brings ScS early or late by a given time (GENERAL in wavefield.py).
Their synthetic seismograms are stacked and read exactly like the data, for near, middle and far stations.

The error of a height with ScS grows with the ScS-S time. A straight line through the four models with a reflector
270 km high, read at 70 to 80 degrees, gives the rule for S and for ScS. The other three models test it: two with
another height, and one in which the wave gains part of its time above the reflector. Nearer and farther stations show
how much the error depends on the distance: most where ScS is late, because no single height fits all distances there.

Writes data/general_heights.json. figures_world.py uses the rule for the map of corrected heights.
"""
import json

import numpy as np

import figures_expanded as X
import figures_region as R
import process as P
import travel_times as TT
import wavefield as W
from step_height import early
from style import HERE

RANGES = {"near": (65, 75), "middle": (70, 80), "far": (75, 85)}                          # degrees; the rule uses the middle one
LINE = ("general_early4", "general_early2", "general_even", "general_late2")              # models that make the rule


def seismograms(name, a, b, every=0.2):
    """Synthetic seismograms from a to b degrees, as the programs for the data expect them. The stations stand on the equator."""
    depth, x = W.GENERAL_DEPTH, np.arange(a, b + 0.01, every)
    model = TT.Shells(*TT.read_model(), extra=[depth])
    gap = TT.scs_time(model, depth, x) - TT.s_time(model, depth, x)
    t, y = R.synthetic(name, x)
    out = []
    for q, late, trace in zip(x, gap, y):
        near, around = np.abs(t) < 4, np.abs(t - late) < 5
        out.append(dict(event=name, elat=0.0, elon=0.0, depth=depth, station=f"{q:.1f}", lat=0.0, lon=float(q), distance=float(q), trace=trace, bounce=(0.0, float(q) / 2),
                        s=P.BEFORE + t[near][np.argmax(trace[near])], scs=P.BEFORE + t[around][np.argmax(trace[around])]))
    return out


def main():
    random, models = np.random.default_rng(1), {}
    for name, (top, late, above) in W.GENERAL.items():
        models[name] = dict(true=top, wanted_s=late, factor_above=above)
        for part, (a, b) in RANGES.items():
            rows = seismograms(name, a, b)
            q = {ref: X.reflector(R.reflection_amplitudes(rows, ref, X.KM), random) for ref in ("S", "ScS")}
            models[name][part] = dict(scs_minus_s=round(float(np.median(early(rows))), 2), **{ref: q[ref]["height"] - top if q[ref] else None for ref in q})
        print(f"  {name:15s} true height {top} km; error of the height with S / ScS (km) and ScS-S minus PREM (s):",
              {part: (models[name][part]["S"], models[name][part]["ScS"], models[name][part]["scs_minus_s"]) for part in RANGES})
    rule = {}
    late = np.array([models[n]["middle"]["scs_minus_s"] for n in LINE])
    for ref in ("S", "ScS"):
        off = np.array([models[n]["middle"][ref] for n in LINE], float)
        ok = np.isfinite(off)
        slope, at_zero = np.polyfit(late[ok], off[ok], 1)
        rule[ref] = dict(at_zero_km=round(float(at_zero), 1), km_per_s=round(float(slope), 1), misfit_km=round(float(np.abs(off - at_zero - slope * late)[ok].max())))
    print("  rule: error of the height = at zero + slope x (ScS-S minus PREM):", rule)
    (HERE / "data/general_heights.json").write_text(json.dumps(dict(rule=rule, models=models), indent=1))


if __name__ == "__main__":
    main()
