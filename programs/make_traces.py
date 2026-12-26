"""Process every earthquake of a data set and keep the seismograms that pass the quality checks.

  python3 programs/make_traces.py original data/pairs_original.csv
  python3 programs/make_traces.py expanded data/pairs_all.csv
  python3 programs/make_traces.py world data/pairs_world.csv
  python3 programs/make_traces.py middle data/pairs_middle.csv

Writes ../processed/NAME/EVENT.npz (displacement and deconvolved SH) and data/traces_NAME.csv (one
line per earthquake-station pair, with the quality numbers and the reason when it is left out).
In the lists "world" and "middle" an earthquake has one group of stations, one wavelet and one file for each part
of the world (EVENT__ARRAY.npz): S leaves towards Europe in another direction than towards Australia.

Avants et al. (2006) graded every deconvolved seismogram by eye: ScS had to be a clear spike, and
ringing led to rejection. The numbers below stand in for that eye. Their limits were set so that
about 80% of the seismograms used in the 2006 paper pass; most of the others are from four
earthquakes of magnitude 6.1 or less.

The source wavelet is chosen in the same way: of up to six wavelets per earthquake the one with which most
seismograms pass is kept (best_wavelet). The checks do not look at the time between S and ScS, so this
choice cannot favor a D'' reflection.

The same paper raised the corner of the high-pass from 0.005 to 0.01-0.02 Hz for poorer records. Here every seismogram is
made with each corner of CORNERS, and the lowest corner with which it passes the checks is kept. The
division by the high-passed wavelet moves the corner that remains to about 0.4 times these values. A
lower corner leaves a haze between the reflectors in the image, a higher one a negative band; these
values come closest to the published image (test_image.py).
"""
from concurrent.futures import ProcessPoolExecutor
import csv
import os
import sys

import numpy as np

import process as P
import responses
import splitting
from stations import HERE, RAW

WATER = 0.001            # water level: share of the largest power of the wavelet
CORNERS = (0.015, 0.02, 0.025, 0.03)   # Hz: high-pass corners, tried in this order for every seismogram
LIMITS = dict(noise=0.15, ringing=0.60, s_width=6.0, scs_height=0.10, scs_snr=2.0, drift=0.15, coda=0.20)
SETS = ((0, 10), (0, 5), (0, 3), (10, 20), (20, 30))     # sets of clear ScS arrivals tried for the wavelet; 0 is the clearest
WORKERS = min(24, int(os.environ.get("PROJECT_CPUS", 24)))
FIELDS = ("event station lat lon distance azimuth used reason noise ringing s_width scs_height scs_snr drift coda "
          "s_late scs_late scs_minus_s in_wavelet highpass_hz passes_first array").split()


def quality(d, s, scs, zero_level=True, until=85.0):
    """Numbers that describe one deconvolved seismogram, scaled to its S peak.

    The mean level from 60 to 12 s ahead of S is set to zero first (zero_level). The high-pass removes
    the true level of a record, so what is left of it is arbitrary, and it would be added to every
    point of the image.

    noise      rms from 60 to 12 s ahead of S
    ringing    largest swing from 30 to 5 s ahead of S
    s_width    width of S at half its height, s
    scs_height height of ScS; 0 when there is no peak within 3 s of the expected time
    drift      level from 8 s after ScS to 85 s after S, minus the level ahead of S (medians). No D''
               signal arrives there, so this check cannot favor or remove a reflector. For earthquakes less
               than 218 km deep the stretch ends 6 s ahead of sS (until, s after S).
    coda       rms in the same stretch: a trace that rings after ScS also rings before it
    """
    t = P.DT * np.arange(len(d))
    k = int(round(s / P.DT))
    a = k - 40 + int(np.argmax(d[k - 40:k + 41]))
    if zero_level:
        d = d - d[(t > t[a] - 60) & (t < t[a] - 12)].mean()
    peak = d[a]
    if peak <= 0:
        return None
    d = d / peak
    noise = np.std(d[(t > t[a] - 60) & (t < t[a] - 12)])
    ringing = np.abs(d[(t > t[a] - 30) & (t < t[a] - 5)]).max()
    left = right = a
    while left > 0 and d[left] > 0.5:
        left -= 1
    while right < len(d) - 1 and d[right] > 0.5:
        right += 1
    j = int(round(scs / P.DT))
    part = d[j - 30:j + 31]
    n = int(np.argmax(part))
    height = float(part[n]) if 0 < n < len(part) - 1 else 0.0
    late, early = (t > t[a] + 8 + scs - s) & (t < t[a] + until), (t > t[a] - 60) & (t < t[a] - 12)
    drift = abs(np.median(d[late]) - np.median(d[early])) if late.sum() > 50 else 0.0
    coda = np.std(d[late]) if late.sum() > 50 else 0.0
    return dict(noise=noise, ringing=ringing, drift=drift, coda=coda, s_width=(right - left) * P.DT, scs_height=height,
                scs_snr=height / max(noise, 1e-9), s=t[a], scs=t[j - 30 + n], trace=d)


def why_not(q):
    if q is None:
        return "no positive S peak"
    if q["noise"] > LIMITS["noise"]:
        return "noisy ahead of S"
    if q["ringing"] > LIMITS["ringing"]:
        return "rings ahead of S"
    if q["s_width"] > LIMITS["s_width"]:
        return "S is not a spike"
    if q["scs_height"] < LIMITS["scs_height"] or q["scs_snr"] < LIMITS["scs_snr"]:
        return "no clear ScS"
    if q["drift"] > LIMITS["drift"]:
        return "level drifts after ScS"
    if q["coda"] > LIMITS["coda"]:
        return "rings after ScS"
    return ""


def deconvolve_all(records, s, scs, pulse, corner, water=WATER, low_poles=2, filtered=True, level=True):
    """Quality numbers (with the deconvolved seismogram) of every record of an earthquake for one source wavelet."""
    if pulse.max() <= 0:                # no positive pulse in the average ScS: there is nothing to divide by
        return [None] * len(records)
    until = [min(85.0, float(r["t_sS"]) - float(r["t_S"]) - 6) if r.get("t_sS") else 85.0 for r in records]
    return [quality(P.deconvolve(r["sh"], pulse, water, P.LOWPASS, low_poles, highpass=corner if filtered else None), a, b, level, u)
            for r, a, b, u in zip(records, s, scs, until)]


def best_wavelet(records, corner, crop_first=False, **recipe):
    """The source wavelet with which most seismograms of an earthquake pass the checks.

    The first wavelet is the average of the ten clearest ScS arrivals. With it ScS becomes a spike, and
    its times are read again. Then the wavelet is made again from five sets of clear arrivals (SETS).
    The first wavelet stays when no other one lets more seismograms pass. The authors chose the
    arrivals by eye.
    """
    s, scs = P.align_on_s(records)
    use = P.clear_arrivals(records, s, scs)[:10]
    pulse = P.source_wavelet(records, s, scs, use, crop_first=crop_first)
    best = dict(pulse=pulse, use=use, made=deconvolve_all(records, s, scs, pulse, corner, **recipe))
    best["first"] = [not why_not(q) for q in best["made"]]          # which seismograms pass with the first wavelet
    again = P.scs_again(records, best["made"], s)
    if again is None:
        return best
    clear = P.clear_arrivals(records, s, again)
    for first, last in SETS:
        use = clear[first:last]
        if len(use) < 3:
            continue
        pulse = P.source_wavelet(records, s, again, use, crop_first=crop_first)
        other = dict(pulse=pulse, use=use, made=deconvolve_all(records, s, again, pulse, corner, **recipe))
        if passed(other["made"]) > passed(best["made"]):
            best = dict(other, first=best["first"])
    return best


def divisor(pulse, corner):
    """For figures: the trace that divides the records (the average ScS pulse after the high-pass), with its peak at BEFORE on the time
    axis of the saved seismograms, and the same trace divided by itself with the same water level and filters."""
    x = np.zeros(int(P.LENGTH / P.DT))
    a = int(round(P.BEFORE / P.DT)) - int(np.argmax(pulse))
    x[a:a + len(pulse)] = pulse
    size = 2 * len(x)
    x = np.fft.irfft(np.fft.rfft(x, size) * P.highpass_gain(np.fft.rfftfreq(size, P.DT), corner), size)[:len(x)]
    return x / x.max(), P.deconvolve(x, pulse, WATER, P.LOWPASS, 2, highpass=corner)


def passed(made):
    return sum(not why_not(q) for q in made)


def try_corner(event, rows, table, split, corner):
    """The whole chain for one earthquake with one high-pass corner."""
    good, bad = P.event_records(event, rows, table, corner)
    if len(good) < 3:
        return dict(bad=bad, made={}, corner=corner)
    for g in good:
        g["sh"] = P.sh(g, event, split)
    best = best_wavelet(good, corner)
    makers = [good[k]["name"] for k in best["use"]]
    nothing = best["pulse"].max() <= 0
    made = {g["name"]: dict(record=g, q=q, reason="no ScS pulse for the source wavelet" if nothing else why_not(q), corner=corner,
                            in_wavelet=int(g["name"] in makers), first=first) for g, q, first in zip(good, best["made"], best["first"])}
    return dict(bad=bad, made=made, corner=corner, pulse=best["pulse"], makers=makers)


def one_event(job):
    group, event, rows, name, split = job
    table = responses.by_channel() if one_event.table is None else one_event.table
    one_event.table = table
    tries = [try_corner(event, rows, table, split, c) for c in CORNERS]
    lines, keep = [], []
    for r in rows:
        station = f"{r['net']}.{r['sta']}"
        x = dict(event=event["id"], station=station, lat=r["lat"], lon=r["lon"], distance=r["distance"], azimuth=r["azimuth"], used=0, array=r.get("array", "North America"))
        lines.append(x)
        made = [t["made"][station] for t in tries if station in t["made"]]
        if not made:
            x["reason"] = tries[0]["bad"].get(station) or "fewer than three records of this earthquake"
            continue
        # The lowest corner that passes; when none does, the highest one, with its reason.
        m = next((v for v in made if not v["reason"]), made[-1])
        q = m["q"]
        x.update(reason=m["reason"], used=int(not m["reason"]), in_wavelet=m["in_wavelet"], highpass_hz=m["corner"],
                 passes_first=int(any(v["first"] for v in made)))
        if q is None:
            continue
        gap = float(r["t_ScS"]) - float(r["t_S"])
        x.update({k: round(float(q[k]), 3) for k in ("noise", "ringing", "s_width", "scs_height", "scs_snr", "drift", "coda")})
        x.update(s_late=round(q["s"] - P.BEFORE, 1), scs_late=round(q["scs"] - P.BEFORE - gap, 1), scs_minus_s=round(q["scs"] - q["s"], 1))
        keep.append((r, station, m))
    if keep:
        folder = RAW.parent / "processed" / name
        folder.mkdir(parents=True, exist_ok=True)
        full = [t for t in tries if t["made"]]
        np.savez_compressed(
            folder / f"{group}.npz", station=[s for _, s, _ in keep], used=[int(not m["reason"]) for _, _, m in keep],
            **{k: [float(r[k]) for r, _, _ in keep] for k in ("lat", "lon", "distance", "azimuth")},
            s=[m["q"]["s"] for _, _, m in keep], scs=[m["q"]["scs"] for _, _, m in keep], highpass=[m["corner"] for _, _, m in keep],
            corners=[t["corner"] for t in full], wavelets=[t["pulse"] for t in full], wavelet_stations=full[0]["makers"],
            displacement=np.array([m["record"]["sh"] for _, _, m in keep], np.float32),
            deconvolved=np.array([m["q"]["trace"] for _, _, m in keep], np.float32))
    return lines


one_event.table = None


def main():
    name, pairs = sys.argv[1], P.load_pairs(sys.argv[2])
    events, split = P.load_events(), splitting.load()
    jobs = [(g, events[P.event_of(g)], rows, name, split) for g, rows in pairs.items()]
    for old in (RAW.parent / "processed" / name).glob("*.npz"):       # results of an earlier list of earthquakes
        if old.stem not in pairs:
            old.unlink()
    with ProcessPoolExecutor(WORKERS) as pool:
        lines = [x for part in pool.map(one_event, jobs) for x in part]
    with open(HERE / f"data/traces_{name}.csv", "w", newline="") as f:
        out = csv.DictWriter(f, FIELDS)
        out.writeheader()
        out.writerows(lines)
    reasons = {}
    for x in lines:
        reasons[x["reason"] or "used"] = reasons.get(x["reason"] or "used", 0) + 1
    print("pass with the first wavelets alone:", sum(x.get("passes_first", 0) for x in lines))
    print(name, len(lines), "pairs:", ", ".join(f"{n} {k}" for k, n in sorted(reasons.items(), key=lambda v: -v[1])))


if __name__ == "__main__":
    main()
