"""Two tests of the processing choices, on the records of the 15 original earthquakes.

  python3 programs/test_choices.py noise    why were the seismograms of version 1 noisy, and why did it miss the reflector?
  python3 programs/test_choices.py step     does the step in the reflector survive other choices?

One choice changes at a time. Results go to data/test_noise.json and data/test_step.json, and
figures_compare.py draws them.

noise: rms from 60 to 12 s ahead of S over the S peak (median over stations, then over earthquakes),
       and the rms difference from five published deconvolved seismograms (S peak = 1). Also the mean
       amplitude of the northwest reflector, at the height where version 2 finds it.
step:  height and mean amplitude of the reflector below the South and the Central earthquakes, each
       where it is best covered along A-A' (350-650 km and 700-1100 km), with 95% ranges from 300
       random resamplings of the seismograms. The curves of mean amplitude against height are kept too.
"""
from concurrent.futures import ProcessPoolExecutor
import json
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "10")        # several choices are tested at the same time

import numpy as np

import make_traces as MT
import migrate as M
import process as P
import responses
import splitting
import travel_times as TT
from stations import HERE
from version1_recipe import old_wavelet

GROUPS = {"South": (1, 5, 6, 7, 13), "Central": (2, 3, 8, 9, 11, 12, 14, 15), "North": (4, 10)}     # Supplementary Figure 2
WHERE = {"South": (350, 650), "Central": (700, 1100)}          # km along A-A'
PRINTED = (0.005, 0.01, 0.015, 0.02)                           # Hz: the range of corners in the papers
V2 = dict(splitting=True, wavelet="new", water=MT.WATER, corners=MT.CORNERS, filtered=True, high_poles=2, low_poles=2, level=True, check=True)
V1 = dict(splitting=False, wavelet="old", water=1e-4, corners=(0.01,), filtered=False, high_poles=4, low_poles=4, level=False, check=True)

NOISE = [("Version 1 recipe", V1), ("water level 0.001, not 0.0001", dict(V1, water=1e-3)), ("water level 0.01", dict(V1, water=1e-2)),
         ("water level 0.03", dict(V1, water=3e-2)), ("splitting correction added", dict(V1, splitting=True)),
         ("new source wavelet", dict(V1, wavelet="new")), ("wavelet high-passed too", dict(V1, filtered=True)),
         ("Version 2 recipe", V2), ("water level 0.0001, not 0.001", dict(V2, water=1e-4)), ("water level 0.01", dict(V2, water=1e-2)),
         ("no splitting correction", dict(V2, splitting=False)), ("wavelet of version 1", dict(V2, wavelet="old")),
         ("pulses cropped, then averaged", dict(V2, wavelet="each")), ("wavelet not high-passed", dict(V2, filtered=False, corners=PRINTED))]
STEP = [("Version 2 recipe", V2), ("every seismogram, unchecked", dict(V2, check=False)), ("water level 0.0001", dict(V2, water=1e-4)),
        ("water level 0.01", dict(V2, water=1e-2)), ("high-pass 0.005\u20130.02 Hz", dict(V2, corners=PRINTED)),
        ("high-pass 0.02 Hz for all", dict(V2, corners=(0.02,))), ("high-pass 0.03 Hz for all", dict(V2, corners=(0.03,))),
        ("level ahead of S kept", dict(V2, level=False)), ("pulses cropped, then averaged", dict(V2, wavelet="each")), ("wavelet not high-passed", dict(V2, filtered=False, corners=PRINTED)),
        ("no splitting correction", dict(V2, splitting=False)), ("wavelet of version 1", dict(V2, wavelet="old")), ("Version 1 recipe", V1)]


def make(job):
    """All deconvolved seismograms of one earthquake with one set of choices."""
    event, rows, c = job
    split = splitting.load() if c["splitting"] else None
    table, made = responses.by_channel(), {}
    for corner in c["corners"]:
        good, _ = P.event_records(event, rows, table, corner, c["high_poles"])
        if len(good) < 3:
            continue
        for g in good:
            g["sh"] = P.sh(g, event, split)
        recipe = {k: c[k] for k in ("water", "low_poles", "filtered", "level")}
        if c["wavelet"] == "old":
            all_q = MT.deconvolve_all(good, *P.align_on_s(good), old_wavelet(good), corner, **recipe)
        else:
            all_q = MT.best_wavelet(good, corner, crop_first=c["wavelet"] == "each", **recipe)["made"]
        for g, q in zip(good, all_q):
            if q:
                made.setdefault(g["name"], []).append((not MT.why_not(q), dict(
                    q, event=event["id"], number=event["original"], elat=event["lat"], elon=event["lon"], depth=event["depth"], station=g["name"],
                    lat=float(g["lat"]), lon=float(g["lon"]), distance=float(g["distance"]))))
    out = [dict(next((q for ok, q in v if ok), v[-1][1]), ok=any(ok for ok, _ in v)) for v in made.values()]
    return [q for q in out if q["ok"] or not c["check"]]


def run(events, pairs, choice, workers=15):
    with ProcessPoolExecutor(workers) as pool:
        return [r for part in pool.map(make, [(e, pairs[e["id"]], choice) for e in events]) for r in part]


def difference(row, goal):
    """rms difference from a published seismogram, S peak = 1, mean level ahead of S taken off both."""
    t = P.DT * np.arange(len(row["trace"])) - row["s"]
    x = row["trace"] - row["trace"][(t > -45) & (t < -6)].mean()
    g, y = np.array(goal["time_after_S"]), np.array(goal["amplitude"])
    return float(np.std(np.interp(g, t, x / np.interp(0, t, x)) - y))


def reflector(rows, group, ref, times=300):
    """Mean amplitude against height below one group of earthquakes, with 95% ranges from random resamplings."""
    (a, b) = M.PROFILES["A"]
    lat, lon, d = M.great_circle(*a, *b)
    x, h = d * M.KM_PER_DEGREE, TT.EARTH - TT.CORE - M.DEPTHS
    z = np.flatnonzero((h >= 120) & (h <= 400))
    k = np.flatnonzero((x > WHERE[group][0]) & (x < WHERE[group][1]))[::4]
    part = [r for r in rows if r["number"] in GROUPS[group]]
    ready, rng = M.prepare(part, ref, True), np.random.default_rng(2006)

    def curve(weight):
        total, count = M.stack(ready, lat[k], lon[k], weight)
        return total.sum(0) / np.maximum(count.sum(0), 1)
    best = curve(None)
    j = z[np.argmax(best[z])]
    some = np.array([curve(np.bincount(rng.integers(0, len(part), len(part)), minlength=len(part))) for _ in range(times)])
    draws = h[z][np.argmax(some[:, z], 1)]                       # height of the largest amplitude in each resampling
    line = dict(seismograms=len(part), height=float(h[j]), amplitude=round(float(best[j]), 4),
                amplitude_95=[round(float(v), 4) for v in np.percentile(some[:, j], (2.5, 97.5))],
                height_95=[float(v) for v in np.percentile(draws, (2.5, 97.5))],
                curve=[round(float(v), 4) for v in best],
                curve_95=[[round(float(v), 4) for v in q] for q in np.percentile(some, (2.5, 97.5), axis=0)])
    return line, draws, [float(v) for v in h]


def one_noise(job):
    """Noise, difference from the published seismograms and northwest reflector for one set of choices."""
    name, choice, events, pairs = job
    goal = json.loads((HERE / "data/published_wiggles.json").read_text())["wiggles"]
    day = {e["id"]: e["time"][:10] for e in events}
    rows = run(events, pairs, dict(choice, check=False))
    noise = [np.median([r["noise"] for r in rows if r["event"] == e["id"]]) for e in events]
    off = {k: difference(r, goal[k]) for r in rows for k in [f"{day[r['event']]} {r['station'].split('.')[1]}"] if k in goal}
    line, _, h = reflector([r for r in rows if r["ok"]], "Central", "ScS")
    return dict(name=name, noise=round(float(np.median(noise)), 4), noise_by_earthquake=[round(float(n), 4) for n in noise],
                difference=round(float(np.mean(list(off.values()))), 4), by_seismogram={k: round(v, 4) for k, v in off.items()},
                passed=sum(r["ok"] for r in rows), made=len(rows)), line, h


def test_noise(events, pairs):
    with ProcessPoolExecutor(6) as pool:
        made = list(pool.map(one_noise, [(name, choice, events, pairs) for name, choice in NOISE]))
    at = next(line["height"] for r, line, _ in made if r["name"] == "Version 2 recipe")
    for r, line, h in made:
        j = h.index(at)
        r.update(reflector_km=at, reflector=line["curve"][j], reflector_95=[q[j] for q in line["curve_95"]])
        print(f"{r['name']:38s} noise {r['noise']:.3f}  difference {r['difference']:.3f}  pass {r['passed']}/{r['made']}  "
              f"northwest reflector at {at:.0f} km {r['reflector']:+.3f} {r['reflector_95']}", flush=True)
    (HERE / "data/test_noise.json").write_text(json.dumps([r for r, _, _ in made], indent=1))


def one_step(job):
    """Heights, amplitudes and curves for one set of choices, with both reference phases."""
    name, choice, events, pairs = job
    rows, out, text = run(events, pairs, choice), [], []
    for ref in ("ScS", "S"):
        line, draws = dict(name=name, reference=ref), {}
        for group in WHERE:
            line[group], draws[group], line["heights"] = reflector(rows, group, ref)
        step = draws["Central"] - draws["South"]
        line.update(step=line["Central"]["height"] - line["South"]["height"], step_95=[float(v) for v in np.percentile(step, (2.5, 97.5))],
                    share_positive=float(np.mean(step > 0)))
        out.append(line)
        text.append(f"{name:30s} {ref:3s} South {line['South']['height']:.0f} km {line['South']['amplitude']:+.3f}  Central {line['Central']['height']:.0f} km "
                    f"{line['Central']['amplitude']:+.3f} {line['Central']['amplitude_95']}  step {line['step']:+.0f} km {line['step_95']}")
    return out, text


def test_step(events, pairs):
    out = []
    with ProcessPoolExecutor(6) as pool:
        for lines, text in pool.map(one_step, [(name, choice, events, pairs) for name, choice in STEP]):
            out += lines
            print("\n".join(text), flush=True)
    (HERE / "data/test_step.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    EVENTS = sorted((e for e in P.load_events().values() if e["original"]), key=lambda e: e["original"])
    PAIRS = P.load_pairs("data/pairs_original.csv")
    for test in sys.argv[1:] or ("noise", "step"):
        {"noise": test_noise, "step": test_step}[test](EVENTS, PAIRS)
