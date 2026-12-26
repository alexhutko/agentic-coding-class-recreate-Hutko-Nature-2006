"""Image scatterers and reflectors above the core-mantle boundary, as in Hutko et al. (2006).

For every point of a grid in the lowermost mantle, every deconvolved seismogram is read at the time
at which a wave scattered at that point would arrive, and the readings are summed (a Kirchhoff, or
diffraction-stack, migration). The time is counted from an observed reference phase:

    reading time = observed S (or ScS) time + [source to point + point to station - S (or ScS)] in PREM

Both legs are at most 45 degrees long (see leg_table in travel_times.py).
S, sS and SS (and, when asked, ScS) are removed from each seismogram beforehand. A reading that falls
in a removed part adds nothing and is not counted.
"""
from concurrent.futures import ProcessPoolExecutor
import os

import numba
import numpy as np
from obspy.taup import TauPyModel

import process as P
import tomography
import travel_times as TT
from stations import RAW, distance_azimuth

DEPTHS = np.arange(2310, 2911, 10.0)          # km, as in the paper. The core starts at 2891 km:
DEPTHS = DEPTHS[DEPTHS <= 2890]               # rays are defined above it
# Removed parts, s: zero within 3 s of the phase, back to one at 4 s. The paper prints "symmetric 4 s tapers". Their
# shape follows from its hit counts, which fall with height where the readings meet the removed S: a reading within 3 to
# 3.5 s of S is not counted.
MUTE_FLAT, MUTE_RAMP = 3.0, 1.0
HIDDEN = ("sS", "SS")                         # removed besides S itself
REACH = np.arange(60, 92.01, 0.1)             # degrees: distances of the time tables
TIMES = RAW.parent / "processed/leg_times"    # one file per source depth, made when first needed


def load_traces(name, events, only=None, everything=False):
    """All used seismograms of a data set, with their reference times. everything: rejected ones too."""
    rows = []
    for path in sorted((RAW.parent / "processed" / name).glob("*.npz")):
        if only and P.event_of(path.stem) not in only:
            continue
        z = dict(np.load(path))                        # unpacked once; asking the file again for every row is slow
        e = events[P.event_of(path.stem)]
        for k in range(len(z["station"])):
            if z["used"][k] or everything:
                rows.append(dict(event=e["id"], group=path.stem, elat=e["lat"], elon=e["lon"], depth=e["depth"], station=str(z["station"][k]),
                                 lat=float(z["lat"][k]), lon=float(z["lon"][k]), distance=float(z["distance"][k]),
                                 s=float(z["s"][k]), scs=float(z["scs"][k]), trace=z["deconvolved"][k], highpass=float(z["highpass"][k])))
    return rows


def _table(depth):
    """PREM times for one source depth (km, to 0.1 km): legs to every depth of the grid, S, ScS, sS and SS. Kept on disk."""
    path = TIMES / f"{depth:.1f}km.npz"
    if not path.is_file():
        model = TT.Shells(*TT.read_model(), extra=[depth, *DEPTHS])
        taup, coarse = TauPyModel("prem"), np.arange(60, 92.1, 2.0)
        hidden = [np.interp(REACH, coarse, [min([a.time for a in taup.get_travel_times(depth, d, [name])], default=np.nan) for d in coarse]) for name in HIDDEN]
        TIMES.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(f".{os.getpid()}.npz")          # a complete file appears at once, also when two programs make it
        legs, upward = TT.leg_table(model, DEPTHS, depth)
        np.savez(part, legs=legs, upward=upward, s=TT.s_time(model, depth, REACH), scs=TT.scs_time(model, depth, REACH), hidden=hidden)
        part.rename(path)
    return dict(np.load(path))


def tables(depths, workers=16):
    """The tables of many source depths, the missing ones made at the same time."""
    depths = [round(float(d), 1) for d in depths]
    missing = sorted({d for d in depths if not (TIMES / f"{d:.1f}km.npz").is_file()})
    if len(missing) > 1:
        with ProcessPoolExecutor(min(workers, len(missing))) as pool:
            list(pool.map(_table, missing))
    return [_table(d) for d in depths]


FADE_LATE = 0.5                     # the last half of the aperture (s) in which the weight goes to zero
FADE_TURNING = 3.0                  # degrees before the turning point of a ray in which the weight goes to zero


def rays(table, aperture):
    """The leg times of one source depth: all legs, or for an aperture only those that leave the point upward."""
    return np.where(TT.GRID <= table["upward"][:, None], table["legs"], np.nan) if aperture else table["legs"]


@numba.njit(parallel=True, cache=True)
def _least(legs, up, event, distance, step):
    """Shortest time from source to station by way of each depth: the time of a mirror reflection there."""
    out = np.full((len(event), legs.shape[1]), 1e9)
    columns = up.shape[1]
    for k in numba.prange(len(event)):
        for z in range(legs.shape[1]):
            for i in range(columns):
                b = distance[k] / step - i
                j = int(b)
                if b < 0 or j >= columns - 1:
                    continue
                f = b - j
                t = legs[event[k], z, i] + up[z, j] * (1 - f) + up[z, j + 1] * f
                if 0 < t < out[k, z]:
                    out[k, z] = t
    return out


def prepare(rows, reference="S", hide_scs=False, workers=16, model=None, aperture=None):
    """Mute the seismograms and collect the travel times needed for the stack.

    model: None for PREM, or "UT", "UCB", "CIT" to correct the times along the PREM rays (see tomography.py).
    aperture: None as in the paper, where a seismogram adds to every point its rays can reach. Or a number of
    seconds: then it adds only where the wave arrives less than that after a mirror reflection from the same depth,
    and only by rays that leave the point upward. That keeps seismograms that reflect far away out of the image.
    The paper's stations stood close together and did not need it. The weight fades out before both limits (FADE_LATE,
    FADE_TURNING). With hard limits all seismograms of an earthquake stop at the same line, which looks like an edge in the Earth.
    """
    distances = np.array([r["distance"] for r in rows])
    groups = {}
    for k, r in enumerate(rows):
        groups.setdefault(r["event"], []).append(k)
    names = list(groups)
    times = []
    for n, a in zip(names, tables([rows[groups[n][0]]["depth"] for n in names], workers)):
        s, scs, *hidden = (np.interp(distances[groups[n]], REACH, x) for x in (a["s"], a["scs"], *a["hidden"]))
        times.append((rays(a, aperture), s, scs, dict(zip(HIDDEN, hidden))))
    t = P.DT * np.arange(len(rows[0]["trace"]))
    traces, zero = np.empty((len(rows), len(t)), np.float32), np.empty(len(rows))
    live = np.empty((len(rows), len(t)), np.uint8)
    event = np.empty(len(rows), int)
    for i, (n, (_, s, scs, hidden)) in enumerate(zip(names, times)):
        for j, k in enumerate(groups[n]):
            r = rows[k]
            event[k] = i
            # Predicted times are moved so that the reference phase falls on its observed time.
            zero[k] = r["s"] - s[j] if reference == "S" else r["scs"] - scs[j]
            gone = [r["s"]] + [r["s"] + hidden[h][j] - s[j] for h in HIDDEN] + ([r["scs"]] if hide_scs else [])
            gain = np.ones(len(t))
            for x in gone:
                away = np.abs(t - x) - MUTE_FLAT
                gain *= np.where(away <= 0, 0, np.where(away < MUTE_RAMP, 0.5 - 0.5 * np.cos(np.pi * away / MUTE_RAMP), 1))
            traces[k], live[k] = r["trace"] * gain, gain > 0
        if model:                                      # the reference phase is late or early in the model too
            first = rows[groups[n][0]]
            zero[groups[n]] -= tomography.phase_delays(model, first["depth"], (first["elat"], first["elon"]),
                                                       [(rows[k]["lat"], rows[k]["lon"]) for k in groups[n]], reference)
    legs = np.array([x[0] for x in times])
    up = rays(_table(0.0), aperture)
    least = _least(np.nan_to_num(legs, nan=-1e9), np.nan_to_num(up, nan=-1e9), event, distances, TT.GRID[1]) if aperture else np.empty((0, 0))
    # Last column of the travel-time tables with a ray, for each earthquake and depth, and for the legs to the stations.
    last = [(np.isfinite(x) * np.arange(x.shape[-1])).max(-1).astype(float) for x in (legs, up)] if aperture else [np.empty((0, 0)), np.empty(0)]
    station, number = np.unique([[r["lat"], r["lon"]] for r in rows], axis=0, return_inverse=True)
    return dict(traces=traces, live=live, zero=zero, event=event, legs=legs, up=up, model=model, latest=least + (aperture or 0), last=last, late=FADE_LATE * (aperture or 0),
                source=np.array([[rows[groups[n][0]]["elat"], rows[groups[n][0]]["elon"], rows[groups[n][0]]["depth"]] for n in names]),
                station=station, number=number.ravel())


@numba.njit(fastmath=True, cache=True)
def fade(x):
    """Weight near a limit: 1 for x of 1 and more, 0 at the limit (x = 0), a cosine between them."""
    return 1.0 if x >= 1 else 0.0 if x <= 0 else 0.5 - 0.5 * np.cos(np.pi * x)


@numba.njit(parallel=True, fastmath=True, cache=True)
def _stack(d_source, d_station, event, station, legs, up, late_source, late_station, latest, last_leg, last_up, late, traces, live, zero, weight, dt, step):
    """Sum and count at every point (first index) and depth (second index).

    late_source, late_station: extra time (s) of the two legs in a tomography model, or empty arrays for PREM.
    latest, last_leg, last_up: the limits of the image with an aperture, or empty arrays. late: seconds before the first limit in which the weight fades out.
    """
    turning = FADE_TURNING / step
    corrected = late_source.size > 0
    n_points, n_depths = d_source.shape[1], legs.shape[1]
    total, count = np.zeros((n_points, n_depths)), np.zeros((n_points, n_depths))
    length, columns = traces.shape[1], up.shape[1]
    for i in numba.prange(n_points):
        for k in range(traces.shape[0]):
            if weight[k] == 0:
                continue
            a, b = d_source[event[k], i] / step, d_station[station[k], i] / step
            ia, ib = int(a), int(b)
            if ia >= columns - 1 or ib >= columns - 1:
                continue
            fa, fb = a - ia, b - ib
            for z in range(n_depths):
                leg = legs[event[k], z, ia] * (1 - fa) + legs[event[k], z, ia + 1] * fa
                arrive = leg + up[z, ib] * (1 - fb) + up[z, ib + 1] * fb
                if not arrive > 0:                       # beyond the horizontal ray
                    continue
                w = weight[k]
                if latest.size:                          # less weight far from the place of a mirror reflection, and near the turning point of a ray
                    w *= fade((latest[k, z] - arrive) / late) * fade((last_leg[event[k], z] - a) / turning) * fade((last_up[z] - b) / turning)
                    if w <= 0:
                        continue
                if corrected:
                    arrive += late_source[event[k], i, z] + late_station[station[k], i, z]
                x = (zero[k] + arrive) / dt
                j = int(x)
                if x < 0 or j >= length - 1 or not live[k, j]:    # outside the seismogram, or removed
                    continue
                total[i, z] += w * (traces[k, j] * (1 - x + j) + traces[k, j + 1] * (x - j))
                count[i, z] += w
    return total, count


def delays(ready, lat, lon):
    """Extra time (s) of the legs to every point in a tomography model. Stations in one half-degree cell share a leg."""
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    source = [tomography.leg_delays(ready["model"], h, (a, b), lat, lon, DEPTHS) for a, b, h in ready["source"]]
    cells, cell = np.unique(np.round(ready["station"] * 2) / 2, axis=0, return_inverse=True)
    station = np.array([tomography.leg_delays(ready["model"], 0.0, (a, b), lat, lon, DEPTHS) for a, b in cells])
    return np.array(source), station[cell.ravel()]


def stack(ready, lat, lon, weight=None, late=None):
    """Sum and hit count at points (lat, lon) and all DEPTHS.

    weight: how often each trace is used. late: result of delays(), if it is known already.
    """
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    d_source = np.array([distance_azimuth(a, b, lat, lon)[0] for a, b, _ in ready["source"]])
    d_station = np.array([distance_azimuth(a, b, lat, lon)[0] for a, b in ready["station"]])
    w = np.ones(len(ready["zero"])) if weight is None else np.asarray(weight, float)
    # nan marks distances beyond the horizontal ray. numba's fast math may drop nan, so use a large negative.
    legs, up = np.nan_to_num(ready["legs"], nan=-1e9), np.nan_to_num(ready["up"], nan=-1e9)
    late_source, late_station = (late or delays(ready, lat, lon)) if ready["model"] else (np.empty((0, 0, 0)),) * 2
    return _stack(d_source, d_station, ready["event"], ready["number"], legs, up, late_source, late_station, ready["latest"], *ready["last"], ready["late"], ready["traces"], ready["live"], ready["zero"], w, P.DT, TT.GRID[1])


PAPER_SIZE = 270                    # seismograms in the paper: images are scaled to this number, so that colors compare


def weighted(total, count):
    """Image value of the paper: 'the sum of seismogram amplitudes ... weighted according to the hitcount'.

    The sum at each point is multiplied by its number of seismograms, divided by the largest number in the same image.
    The paper does not print the divisor, but its Supplementary Figure 2 shows it. Beyond 1,300 km along A-A' only the
    northern earthquakes contribute, so a plain sum would be the same in their image and in that of all earthquakes.
    In print it is about five times weaker in the image of all.
    """
    return total * count / max(float(np.max(count)), 1.0)


def mean_amplitude(total, count, least=1):
    """Average reading, as a share of the S peak; nan where fewer than 'least' seismograms contribute."""
    return np.where(count >= least, total / np.maximum(count, 1), np.nan)


def great_circle(lat1, lon1, lat2, lon2, step=0.2):
    """Points every step degrees along a great circle, and their distance (degrees) from the first."""
    a, b = [np.array([np.cos(np.radians(x)) * np.cos(np.radians(y)), np.cos(np.radians(x)) * np.sin(np.radians(y)), np.sin(np.radians(x))])
            for x, y in ((lat1, lon1), (lat2, lon2))]
    full = np.arccos(np.clip(a @ b, -1, 1))
    f = np.arange(0, np.degrees(full) + 1e-9, step)
    w = np.radians(f)[:, None]
    p = (np.sin(full - w) * a + np.sin(w) * b) / np.sin(full)
    return np.degrees(np.arcsin(p[:, 2])), np.degrees(np.arctan2(p[:, 1], p[:, 0])), f


# Ends of the profiles, measured on Figure 1 of the paper (about 0.1 degree): A and B are the starts.
PROFILES = {"A": ((-3.44, 277.06 - 360), (18.36, 259.24 - 360)), "B": ((-1.99, 258.12 - 360), (15.50, 280.32 - 360))}
# The twelve profiles of Supplementary Figure 1. D-D' is A-A' above and Z-Z' is B-B'. The others are parallel to them,
# at the even spacing measured on that figure.
SUPPLEMENT = {name: ((-3.44 + 0.622 * k, 277.06 + 0.772 * k - 360), (18.36 + 0.654 * k, 259.24 + 0.750 * k - 360)) for k, name in enumerate("ABCDEF", -3)}
SUPPLEMENT |= {name: ((-1.99 + 0.770 * k, 258.12 - 0.632 * k - 360), (15.50 + 0.776 * k, 280.32 - 0.588 * k - 360)) for k, name in enumerate("UVWXYZ", -5)}
KM_PER_DEGREE = np.pi / 180 * TT.CORE          # along the core-mantle boundary
