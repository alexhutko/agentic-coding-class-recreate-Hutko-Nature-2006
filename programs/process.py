"""From raw records to deconvolved SH seismograms, following the papers.

The order of the steps is that of Lay, Garnero & Russell (2004), Avants et al. (2006) and
Hutko et al. (2006):

  1. remove the instrument response: ground displacement, two-pass Butterworth high-pass
  2. undo the published shear-wave splitting below the station (fast direction, delay time)
  3. rotate to SH (transverse), positive S
  4. align the clearest 3-10 ScS arrivals of the earthquake, average them, and crop the average to
     its simple positive pulse: this is the source wavelet
  5. divide each spectrum by the wavelet's spectrum, with a water level. The wavelet gets the same
     high-pass as the records first, so that the division takes the filter out again as far as the
     water level allows. What is left is a high-pass with its corner at about 0.4 times the corner of
     the records: 0.006 to 0.012 Hz, as in the papers (0.005 and 0.01 Hz in Lay et al., 2004). Without
     this step, the seismograms sag below zero around strong pulses, and so does the image. The paper's
     image does not (test_image.py)
  6. two-pass Butterworth low-pass at 0.3 Hz, scale to the peak of S or ScS

Every seismogram starts at the predicted PREM S time minus 100 s and has 10 samples per second.
"""
from collections import defaultdict
import csv
import json

import numpy as np
from obspy import read
from scipy.signal import butter, sosfiltfilt

import responses
from stations import HERE, RAW

DT = 0.1                 # s
BEFORE = 100.0           # s before the predicted S time in the saved seismograms
LENGTH = 260.0           # s saved: to 160 s after S, which is inside every downloaded record
HIGHPASS = 0.005         # Hz, two-pass, 2 poles; make_traces.py raises it for noisy records
LOWPASS = 0.3            # Hz, two-pass, 2 poles, after the deconvolution


def two_pass(x, corner, kind, poles=2, dt=DT):
    return sosfiltfilt(butter(poles, corner, kind, fs=1 / dt, output="sos"), x)


def highpass_gain(f, corner=HIGHPASS, poles=2):
    """Gain of a two-pass Butterworth high-pass (no phase shift) at frequencies f (Hz)."""
    return np.where(f > 0, 1 / (1 + (corner / np.maximum(f, 1e-9)) ** (2 * poles)), 0)


def displacement(trace, response, highpass=HIGHPASS, poles=2):
    """Ground displacement in meters. The high-pass keeps the division stable at long periods."""
    x = np.asarray(trace.data, float)
    n, dt = len(x), trace.stats.delta
    k = np.arange(n) * dt
    x = x - np.polyval(np.polyfit(k, x, 1), k)
    edge = int(20 / dt)
    window = np.ones(n)
    window[:edge] = 0.5 - 0.5 * np.cos(np.pi * np.arange(edge) / edge)
    window[-edge:] = window[:edge][::-1]
    size = 2 ** int(np.ceil(np.log2(2 * n)))
    f = np.fft.rfftfreq(size, dt)
    h = responses.displacement_response(response, np.maximum(f, 1e-6))
    # The high-pass, and a low-pass far above the band used, both without phase shift
    keep = highpass_gain(f, highpass, poles) / (1 + (f / 2.0) ** 8)
    return np.fft.irfft(np.fft.rfft(x * window, size) * keep / h, size)[:n]


def shift(x, seconds, dt=DT):
    """Delay a series (positive seconds move it later)."""
    size = 2 * len(x)
    f = np.fft.rfftfreq(size, dt)
    return np.fft.irfft(np.fft.rfft(x, size) * np.exp(-2j * np.pi * f * seconds), size)[:len(x)]


def undo_splitting(north, east, fast, delay):
    """Rotate to the fast and slow directions, take out the delay, and rotate back."""
    a = np.radians(fast)
    f, s = north * np.cos(a) + east * np.sin(a), -north * np.sin(a) + east * np.cos(a)
    f, s = shift(f, delay / 2), shift(s, -delay / 2)
    return f * np.cos(a) - s * np.sin(a), f * np.sin(a) + s * np.cos(a)


def back_azimuth(slat, slon, elat, elon):
    from stations import distance_azimuth
    return float(distance_azimuth(slat, slon, elat, elon)[1])


def longest_run(flags):
    edges = np.flatnonzero(np.diff(np.concatenate(([0], flags.astype(int), [0]))))
    return int((edges[1::2] - edges[::2]).max()) if len(edges) else 0


def read_file(path):
    """Traces of a miniSEED file, and the names of the channels that cannot be decoded (damaged records). Normally the file is read at
    once; only when that fails it is read channel by channel."""
    try:
        return list(read(str(path))), set()
    except Exception:
        traces, damaged = [], set()
    for name in sorted({tr.id for tr in read(str(path), headonly=True)}):
        try:
            traces += read(str(path), sourcename=name.replace(".", "_"))
        except Exception:
            net, sta, loc, cha = name.split(".")
            damaged.add((net, sta, loc or "--", cha))
    return traces, damaged


def event_records(event, rows, table, highpass=HIGHPASS, poles=2):
    """North and east displacement of each pair, or the reason why it is not used."""
    folder = RAW / "waves" / event["id"]
    parts, damaged = defaultdict(list), set()
    for path in sorted(folder.glob("*.mseed")):
        traces, broken = read_file(path)
        damaged |= broken
        for tr in traces:
            s = tr.stats
            parts[s.network, s.station, s.location.strip() or "--", s.channel].append(tr)
    origin = np.datetime64(event["time"]).astype("datetime64[ms]").astype(float) / 1000
    good, bad = [], {}
    for r in rows:
        name = f"{r['net']}.{r['sta']}"
        start = origin + float(r["t_S"]) - BEFORE
        grid = start + DT * np.arange(int(LENGTH / DT))
        both = []
        for c in r["cha"][2:]:
            code = r["cha"][:2] + c
            traces = [t for t in parts.get((r["net"], r["sta"], r["loc"], code), [])
                      if t.stats.starttime.timestamp <= grid[0] and t.stats.endtime.timestamp >= grid[-1]]
            epochs = [q for q in table.get(".".join((r["net"], r["sta"], r["loc"], code)), []) if q["start"] <= event["time"][:19] <= q["end"]]
            if not traces:
                key = r["net"], r["sta"], r["loc"], code
                bad[name] = "a gap in the record" if key in parts else "damaged record" if key in damaged else "no record"
                break
            if not epochs or not np.isfinite(epochs[-1]["sensitivity"]) or epochs[-1]["sensitivity"] == 0:
                bad[name] = "no instrument response"
                break
            tr = max(traces, key=lambda t: t.stats.npts)
            x = np.asarray(tr.data, float)
            peak = np.abs(x).max()
            if peak == 0 or np.std(x) == 0:
                bad[name] = "dead channel"
                break
            if peak > 1e4 and longest_run(np.abs(x) == peak) >= 5:      # flat top: the recorder's limit
                bad[name] = "clipped"
                break
            u = displacement(tr, epochs[-1], highpass, poles)
            t = tr.stats.starttime.timestamp + tr.stats.delta * np.arange(tr.stats.npts)
            azimuth = epochs[-1]["azimuth"]
            if not np.isfinite(azimuth):
                azimuth = {"N": 0.0, "E": 90.0, "1": 0.0, "2": 90.0}[c]
            both.append((np.interp(grid, t, u), np.radians(azimuth)))
        if len(both) < 2:
            continue
        (a, za), (b, zb) = both
        det = np.cos(za) * np.sin(zb) - np.sin(za) * np.cos(zb)
        if abs(det) < 0.5:
            bad[name] = "wrong sensor directions in the station file"
            continue
        north = (a * np.sin(zb) - b * np.sin(za)) / det
        east = (b * np.cos(za) - a * np.cos(zb)) / det
        good.append(dict(r, name=name, north=north, east=east))
    return good, bad


def sh(record, event, splitting=None):
    """Transverse displacement with S positive. splitting: {name: (fast, delay)}."""
    n, e = record["north"], record["east"]
    if splitting and record["name"] in splitting:
        n, e = undo_splitting(n, e, *splitting[record["name"]])
    # The transverse direction at the station points clockwise around the source.
    ba = np.radians(back_azimuth(float(record["lat"]), float(record["lon"]), event["lat"], event["lon"]))
    t = n * np.sin(ba) - e * np.cos(ba)
    sign = np.sign(float(record["rad_S"]))
    return t * (sign if np.isfinite(sign) and sign != 0 else 1)


def window(x, center, before, after, taper=0.0):
    """Cut center-before to center+after (s from the start of the seismogram)."""
    t = DT * np.arange(int(round((before + after) / DT)) + 1) + center - before
    y = np.interp(t, DT * np.arange(len(x)), x, 0, 0)
    if taper:
        n = int(taper / DT)
        w = 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / n)
        y[:n] *= w
        y[-n:] *= w[::-1]
    return y


def best_lag(a, b, limit):
    """Seconds by which b must be moved later to match a, and the correlation there."""
    n = len(a)
    c = np.fft.irfft(np.fft.rfft(a, 2 * n) * np.conj(np.fft.rfft(b, 2 * n)), 2 * n)
    c = np.concatenate((c[-n:], c[:n])) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-30)
    lag = np.arange(-n, n) * DT
    ok = np.abs(lag) <= limit
    k = np.argmax(np.where(ok, c, -9))
    return lag[k], c[k]


def deconvolve(x, wavelet, water, lowpass=LOWPASS, poles=2, power=True, highpass=None):
    """Water-level division. water is a fraction of the largest power (or amplitude) of the wavelet.

    Bins of the wavelet spectrum below the water level are lifted to it with their phase kept.
    The wavelet's peak is put at time zero, so arrivals keep their peak times.
    highpass: the corner (Hz) of the high-pass the records went through, applied to the wavelet too.
    """
    size = 2 ** int(np.ceil(np.log2(2 * len(x) + 2 * len(wavelet))))
    f = np.fft.rfftfreq(size, DT)
    w = np.fft.rfft(np.roll(np.pad(wavelet, (0, size - len(wavelet))), -int(np.argmax(wavelet))))
    if highpass:
        w = w * highpass_gain(f, highpass)
    p = np.abs(w) ** 2
    floor = (water if power else water ** 2) * p.max()
    d = np.fft.rfft(x, size) * np.conj(w) / np.maximum(p, floor)
    low = 1 / (1 + (f / lowpass) ** (2 * poles))        # amplitude of a two-pass Butterworth
    return np.fft.irfft(d * low, size)[:len(x)]


def load_pairs(name):
    """Pairs of a list in groups that share a source wavelet: all stations of an earthquake, or, when the list has a column "array",
    all its stations in one part of the world. The group is then called EVENT__ARRAY (see event_of)."""
    out = defaultdict(list)
    for r in csv.DictReader(open(HERE / name)):
        out[r["event"] + ("__" + r["array"].replace(" ", "-") if r.get("array") else "")].append(r)
    return out


def event_of(group):
    """The earthquake of a group."""
    return group.split("__")[0]


def load_events():
    """All earthquakes by name, with those that only Avants et al. (2006) used (avants_data.py) and those 100-218 km deep (middle_events.py)."""
    out = {}
    for name in ("events_middle", "events_avants", "events"):
        path = HERE / f"data/{name}.json"
        if path.is_file():
            out |= {e["id"]: e for e in json.loads(path.read_text())}
    return out


def align_on_s(records):
    """Seconds from the start of each seismogram to its S and ScS peaks.

    S is found by correlation with the average of all stations. ScS is then looked for within 3 s
    of S plus the PREM ScS-S time plus a delay shared by the whole earthquake, so that neither the
    much larger S nor a reflection from the top of D'' is taken for ScS. The shared delay may be
    5 s early to 9 s late: ScS from Tonga to the United States is about 6 s late.
    """
    x = np.array([r["sh"] for r in records])
    gap = np.array([float(r["t_ScS"]) - float(r["t_S"]) for r in records])
    cuts = np.array([window(v, BEFORE, 25, 40, 5) for v in x])
    cuts /= np.abs(cuts).max(1)[:, None] + 1e-30
    lag = np.zeros(len(x))
    ref = np.median(cuts, 0)
    for _ in range(5):
        moved = []
        for k, c in enumerate(cuts):
            lag[k] = best_lag(ref, c, 12)[0]
            moved.append(shift(c, lag[k]))
        ref = np.mean(moved, 0)
    peak = int(np.argmax(ref)) * DT - 25 + BEFORE
    s = peak - lag
    # Delay of ScS after S shared by the earthquake: the peak of the stack along the PREM ScS time.
    # Only stations where ScS is well clear of S are used, when there are at least three.
    clear = gap > np.partition(gap, -min(3, len(gap)))[-min(3, len(gap))] - 1e-6 if (gap > 22).sum() < 3 else gap > 22
    stack = np.mean([window(v, a + g, 10, 10) / np.abs(v).max() for v, a, g, q in zip(x, s, gap, clear) if q], 0)
    common = np.argmax(stack[50:191]) * DT - 5
    scs = s + gap + common
    return s, np.array([peak_near(v, c) for v, c in zip(x, scs)])


def peak_near(x, time, limit=3.0):
    """Time of the largest value within `limit` seconds of `time`, or `time` when that value is at the edge (the flank of S)."""
    w = window(x, time, limit, limit)
    n = int(np.argmax(w))
    return time + n * DT - limit if 0 < n < len(w) - 1 else time


def lone_pulse(x, c, half=25.0):
    """The ScS pulse of one seismogram, cropped (see crop)."""
    return crop(window(x, c, half, half))


def crop(w):
    """The pulse in the middle of w above the straight line that joins the low points before and after it.

    Returns the pulse (peak 1), its height and its lopsidedness: the difference of the two low
    points over the height.
    """
    mid = len(w) // 2
    a = mid - 130 + int(np.argmin(w[mid - 130:mid - 15]))       # lowest point 1.5-13 s before
    b = mid + 15 + int(np.argmin(w[mid + 15:mid + 151]))        # and 1.5-15 s after
    y = np.zeros_like(w)
    y[a:b + 1] = np.maximum(w[a:b + 1] - np.interp(np.arange(a, b + 1), [a, b], [w[a], w[b]]), 0)
    height = y[mid - 20:mid + 21].max()
    return y / max(height, 1e-30), height, abs(w[b] - w[a]) / max(height, 1e-30)


def scs_again(records, made, s, near=15):
    """ScS times read a second time, from the deconvolved seismograms.

    In the records ScS is a broad pulse near the end of S, and its first time can be several seconds off.
    After a first deconvolution S and ScS are spikes. For every station the deconvolved seismograms of
    the nearest stations are stacked along the PREM ScS time. The peak of the stack, 5 s early to 9 s
    late, is the delay of ScS there. The delay may change from Alaska to Mexico, so one delay for the
    whole earthquake is not enough. Stations with ScS less than 12 s after S are left out of the
    stacks when there are at least three others.

    made: one dictionary of make_traces.quality for every record, or None
    """
    gap = np.array([float(r["t_ScS"]) - float(r["t_S"]) for r in records])
    spike = np.array([a if q is None else q["s"] for q, a in zip(made, s)])
    fair = np.array([q is not None and q["noise"] < 0.3 for q in made])
    use = np.flatnonzero(fair & (gap > 12))
    if len(use) < 3:
        use = np.flatnonzero(fair)
    if len(use) < 3:
        return None
    cut = np.array([window(made[k]["trace"], spike[k] + gap[k], 5, 9) for k in use])
    lat, lon = (np.radians([float(r[c]) for r in records]) for c in ("lat", "lon"))
    scs = spike + gap
    for k, r in enumerate(records):
        closeness = np.sin(lat[k]) * np.sin(lat[use]) + np.cos(lat[k]) * np.cos(lat[use]) * np.cos(lon[k] - lon[use])
        scs[k] += np.argmax(cut[np.argsort(-closeness)[:near]].mean(0)) * DT - 5
        scs[k] = peak_near(r["sh"], scs[k])
    return scs


def clear_arrivals(records, s, scs):
    """Numbers of the records with clear, simple ScS arrivals that look alike, the clearest first.

    The papers picked such arrivals by eye. Here a record can be used when ScS comes at least 20 s
    after S (or, failing that, is among the latest third), the low points on its two sides are alike,
    and the noise ahead of S is small. Records unlike the average are left out.
    """
    made = [lone_pulse(r["sh"], c) for r, c in zip(records, scs)]
    pulses = np.array([m[0] for m in made])
    height, tilt = np.maximum([m[1] for m in made], 1e-12), np.array([m[2] for m in made])
    noise = np.array([np.std(window(r["sh"], a - 45, 40, 25)) for r, a in zip(records, s)]) / height
    gap = scs - s
    late = gap >= min(20.0, np.sort(gap)[-max(3, len(gap) // 3)] if len(gap) >= 3 else 0)
    pool = np.flatnonzero(late & (tilt < 0.5) & (noise < 0.3))
    if len(pool) < 3:
        pool = np.argsort(noise + tilt + 0.05 * np.maximum(20 - gap, 0))[:3]
    front = pool
    for _ in range(3):
        ref = np.median(pulses[front], 0)
        cc = np.array([np.corrcoef(ref, pulses[k])[0, 1] for k in pool])
        alike = pool[cc > 0.9] if (cc > 0.9).sum() >= 3 else pool[np.argsort(-cc)[:3]]
        use = alike[np.argsort(noise[alike])]
        front = use[:10]
    return [k for k in use if made[k][1] > 0]           # a record without a positive pulse at ScS adds nothing


def source_wavelet(records, s, scs, use, half=25.0, crop_first=False):
    """Average ScS arrival of the records `use`, cropped to a simple positive pulse (Avants et al., 2006).

    crop_first: only for tests: crop every record and average then.
    """
    if not len(use):
        return np.zeros(len(window(records[0]["sh"], scs[0], half, half)))
    if crop_first:
        return np.mean([lone_pulse(records[k]["sh"], scs[k], half)[0] for k in use], 0)
    # Level from 60 to 12 s ahead of S taken off, scaled to the height of ScS, then averaged
    arrivals = [(window(records[k]["sh"], scs[k], half, half) - window(records[k]["sh"], s[k] - 36, 24, 24).mean())
                / lone_pulse(records[k]["sh"], scs[k], half)[1] for k in use]
    return crop(np.mean(arrivals, 0))[0]
