"""Synthetic SH seismograms for the models of Supplementary Figures 7, 8 and 9, by finite differences.

The paper used seismograms by M. Thorne from an axisymmetric finite-difference program, and reflectivity seismograms.
Neither is public, so both are calculated here with one program. The model is a slice through the mantle, turned
around the vertical axis through the source, which gives the right loss of amplitude with distance.

With u = displacement across the slice and w = (du/dt) / (r sin a), where r is the radius and a the angle from the
source, the equations of motion are
    rho r^4 dw/dt = dA/dr + r^2 / sin^3(a) dB/da,     dA/dt = mu r^4 dw/dr,     dB/dt = mu sin^3(a) dw/da.
They are solved on a staggered grid, fourth order in space and second order in time. A is zero at the surface and at
the core, which carry no shear stress. The source is a twist about the axis.

Choices: PREM without the crust (its slow layers would need a finer grid and only add echoes near the station), no
attenuation. Every seismogram is processed like the data: divided by the pulse of S, low-pass 0.3 Hz.

  python3 programs/wavefield.py            all models (about one minute each)
  python3 programs/wavefield.py bin1       one of them
  python3 programs/wavefield.py again      repeat only the processing of the stored seismograms
"""
from functools import lru_cache
import os
import sys
import time

import numba
import numpy as np

import process as P
import travel_times as TT
from stations import RAW, distance_azimuth

FOLDER = RAW.parent / "processed/synthetic"
DR = 2.0                                   # km between points along the radius
DA = np.radians(0.018)                     # angle between points: 2.0 km at the surface, 1.1 km at the core
DTIME = 0.07                               # s
FARTHEST = 97.0                            # degrees. What returns from this edge comes later than 160 s after S
DISTANCES = np.arange(62, 88.01, 0.1)      # degrees, of the stations
QUIET = 1e-12                              # see run()
WATER = 0.01                               # water level: higher than for the data, against ripples of the grid above 0.35 Hz
PULSE = 1.0                                # s, standard deviation of the Gaussian pulse (little is left above 0.4 Hz)
# Model of Lay et al. (2004) for their bin 1, and the same with a slow layer in the lowest 90 km. Velocities (km/s)
# below the discontinuity 264 km above the core, and in the slow layer, read from Supplementary Figure 7c.
ABOVE, BELOW, SLOW = 7.19, 7.375, dict(lvz1=7.19, lvz2=7.00, lvz3=6.81, lvz4=6.62)


# Layered models for the two sides of the step. The velocity jumps by 1.5% at the given height and then changes evenly
# down to the core, by as much as needed to make ScS-S as early as it is observed there: (group of earthquakes,
# distance (degrees), ScS-S minus PREM (s), heights (km)). The times are medians of the earthquakes after those of the
# paper (step_height.py prints them). "fast" models have a jump of 2.5% instead, to see how much the choice matters.
JUMP, FAST_JUMP = 1.015, 1.025
FAST = ("south210fast", "north310fast")
SIDES = dict(south=("step_South", 80.0, -1.4, (130, 170, 210, 250)), north=("step_Central", 77.0, -2.5, (230, 270, 310, 350)))
# Layered models for the rest of the globe (general_heights.py): height of the reflector (km), ScS-S minus PREM (s) at
# 77 degrees, and factor on the velocity just above the reflector, which fades out over 300 km without a jump. Jump at the
# reflector 1.5%, source 500 km deep. In the last model part of the time is gained above the reflector.
GENERAL = dict(general_early4=(270, -4.0, 1.0), general_early2=(270, -2.0, 1.0), general_even=(270, 0.0, 1.0), general_late2=(270, 2.0, 1.0),
               general_low=(200, -2.0, 1.0), general_high=(340, -2.0, 1.0), general_above=(270, -2.0, 1.01))
GENERAL_DEPTH, GENERAL_DISTANCE = 500.0, 77.0


def layered(top, base, jump=JUMP, above=1.0):
    """Factor on the velocity of PREM at a height above the core (km): 'base' at the core, 'jump' at the top of the layer.

    above: factor just above the layer. It fades to 1 over 300 km, because a jump there would be a second reflector.
    """
    return lambda height: np.where(height < top, base + (jump - base) * height / top, 1 + (above - 1) * np.clip((top + 300 - height) / 300, 0, 1))


@lru_cache(maxsize=None)
def base_factor(side, top, jump=JUMP):
    """Factor at the core that gives the observed ScS-S time for a layer of this thickness."""
    group, distance, late, _ = SIDES[side]
    return base_for(clusters()[group][0], distance, late, top, jump)


@lru_cache(maxsize=None)
def base_for(depth, distance, late, top, jump=JUMP, above=1.0):
    """The same for any source depth (km), distance (degrees) and ScS-S time minus PREM (s)."""
    z, vs = TT.read_model()
    fine = np.r_[z[z < 2400], np.arange(2400, 2891.01, 1.0)]
    v = np.interp(fine, z, vs)
    height = fine[-1] - fine
    time = lambda v: float(TT.scs_time(TT.Shells(fine, v, extra=[depth]), depth, np.array([distance]))[0])
    bases = np.arange(0.90, 1.0701, 0.005)
    early = np.array([time(v * layered(top, b, jump, above)(height)) for b in bases]) - time(v)
    some = np.isfinite(early)                               # one value can be missing where a ray just grazes a shell
    return float(np.interp(-late, -early[some], bases[some]))


def profile(name):
    """S velocity (km/s) and density (g/cm3) at every radius of the grid, for the parts before and behind the step."""
    radius = TT.CORE + DR * (np.arange(int(round((TT.EARTH - TT.CORE) / DR))) + 0.5)
    depth = TT.EARTH - radius
    z, vs = TT.read_model()
    v = np.interp(depth, z, vs)
    v = np.where(depth < 24.4, np.interp(24.5, z, vs), v)
    rho = np.interp(depth, [0, 220, 400, 401, 670, 671, 2891], [3.38, 3.36, 3.54, 3.72, 3.99, 4.38, 5.57])   # PREM, rounded
    height = TT.EARTH - TT.CORE - depth
    both = np.array([v, v])
    if name == "bin1" or name in SLOW:
        both[:] = np.where(height < 264, BELOW, np.minimum(v, ABOVE))
        if name in SLOW:
            both[:, height < 90] = SLOW[name]
    elif name == "jump2":                                   # 2% jump 270 km above the core (Supplementary Figure 8)
        both[:] = np.where(height < 270, 1.02 * v, v)
    elif name.startswith("step"):                           # 1.5% jump, at 170 km before the step and at 270 km behind it
        both[0] = np.where(height < 170, 1.015 * v, v)
        both[1] = np.where(height < 270, 1.015 * v, v)
    elif name.startswith(("south", "north")):               # layered model, for example south170
        top, jump = int(name[5:8]), FAST_JUMP if name.endswith("fast") else JUMP
        both[:] = v * layered(top, base_factor(name[:5], top, jump), jump)(height)
    elif name in GENERAL:
        top, late, above = GENERAL[name]
        jump = above * JUMP
        both[:] = v * layered(top, base_for(GENERAL_DEPTH, GENERAL_DISTANCE, late, top, jump, above), jump, above)(height)
    return radius, both, rho


@numba.njit(parallel=True, fastmath=True, cache=True)
def _steps(w, A, B, part, cA, cB, cw, cs, sine_half, sine_node, first, n, pulse, source, edge, record, columns):
    """n time steps. Index 1 is the angle, index 2 the radius. A[j, i] sits half a step above w[j, i], B half a step farther."""
    c1, c2 = np.float32(9 / 8), np.float32(-1 / 24)
    nj, ni = w.shape
    for step in range(first, first + n):
        last = min(nj - 2, int(edge * step) + 40)           # nothing has arrived beyond this column yet
        for j in numba.prange(2, last):
            a, k = A[j], part[j]
            for i in range(1, ni - 2):
                a[i] += cA[k, i] * (c1 * (w[j, i + 1] - w[j, i]) + c2 * (w[j, i + 2] - w[j, i - 1]))
            a[0] += cA[k, 0] * (w[j, 1] - w[j, 0])
            a[ni - 2] += cA[k, ni - 2] * (w[j, ni - 1] - w[j, ni - 2])
            b, s = B[j], sine_half[j]
            for i in range(ni):
                b[i] += cB[k, i] * s * (c1 * (w[j + 1, i] - w[j, i]) + c2 * (w[j + 2, i] - w[j - 1, i]))
        for j in numba.prange(2, last):
            q = sine_node[j]
            for i in range(2, ni - 2):
                w[j, i] += cw[i] * (c1 * (A[j, i] - A[j, i - 1]) + c2 * (A[j, i + 1] - A[j, i - 2])) \
                    + cs[i] * q * (c1 * (B[j, i] - B[j - 1, i]) + c2 * (B[j + 1, i] - B[j - 2, i]))
            for i in (0, 1, ni - 2, ni - 1):                # A is zero at the core and at the surface
                below = A[j, i - 1] if i > 0 else np.float32(0)
                above = A[j, i] if i < ni - 1 else np.float32(0)
                w[j, i] += cw[i] * (above - below) + cs[i] * q * (c1 * (B[j, i] - B[j - 1, i]) + c2 * (B[j + 1, i] - B[j - 2, i]))
        for m in range(len(source)):
            w[2 + m, source[m]] += pulse[step]
        for i in range(ni):                                 # mirror images across the axis
            w[1, i], w[0, i] = w[2, i], w[3, i]
            B[1, i], B[0, i] = -0 * B[2, i], -B[2, i]
        for m in range(len(columns)):
            record[m, step] = w[columns[m], ni - 1]


def run(name, depth, step_at=180.0, model=None):
    """Ground velocity at DISTANCES for a source at the given depth (km). step_at: angle of the step (degrees).

    model: (radius, velocities of all parts, density) instead of a name; step_at then lists where one part gives way to the next.
    """
    radius, both, rho = model or profile(name)
    ni, nj = len(radius), int(np.radians(FARTHEST) / DA) + 4
    node = (np.arange(nj) - 2 + 0.5) * DA                   # w sits half a step from the axis, so B falls on the axis
    half = node + DA / 2
    mu = rho * both ** 2
    middle = np.zeros_like(mu)
    middle[:, :-1] = 2 / (1 / mu[:, :-1] + 1 / mu[:, 1:])
    # Units: w is scaled by the mean radius so that all coefficients are near one.
    x, xh = radius / 5000, (radius + DR / 2) / 5000
    f = np.float32
    cA, cB = f(DTIME / DR * middle * xh ** 4), f(DTIME / DA / 5000 * mu)
    cw, cs = f(DTIME / DR / (rho * x ** 4)), f(DTIME / DA / 5000 / (rho * x ** 2))
    sine_half, sine_node = f(np.sin(half) ** 3), f(1 / np.sin(np.abs(node)) ** 3)
    part = np.searchsorted(np.atleast_1d(step_at), np.degrees(node))
    steps = int((1560.0 if depth < 700 else 1500.0) / DTIME)
    t = np.arange(steps) * DTIME
    # A twist that grows like the integral of a Gaussian radiates a Gaussian pulse of displacement.
    s = (t - 5 * PULSE) / PULSE
    pulse = f(-s * np.exp(-s ** 2 / 2))
    source = np.array([int(np.argmin(np.abs(TT.EARTH - depth - radius)))] * 2)
    columns = 2 + np.round(np.radians(DISTANCES) / DA - 0.5).astype(int)
    # A tiny constant rotation of the whole mantle changes nothing, but keeps the computer from working with
    # numbers near 1e-40 ahead of the waves, which it handles a hundred times more slowly.
    w, A, B = np.full((nj, ni), QUIET, np.float32), np.zeros((nj, ni), np.float32), np.zeros((nj, ni), np.float32)
    record = np.zeros((len(columns), steps), np.float32)
    fastest = (both / radius).max() * DTIME / DA            # columns per step
    for first in range(0, steps, 500):
        _steps(w, A, B, part, cA, cB, cw, cs, sine_half, sine_node, first, min(500, steps - first), pulse, source, fastest, record, columns)
    return t, (record - np.float32(QUIET)) * np.sin(np.radians(DISTANCES))[:, None]


def aligned(t, velocity, depth):
    """Displacement from 100 s before to 160 s after the peak of S, like the data.

    Without the crust and with the delay of the source pulse, S lies a few seconds from its time in PREM.
    """
    model = TT.Shells(*TT.read_model(), extra=[depth])
    s = TT.s_time(model, depth, DISTANCES)
    displacement = np.cumsum(velocity, 1) * DTIME
    grid = P.DT * np.arange(int(P.LENGTH / P.DT)) - P.BEFORE
    around = np.arange(-12, 12.01, P.DT)
    out = []
    for s0, x in zip(s, displacement):
        peak = s0 + around[np.argmax(np.interp(around + s0, t, x))]
        out.append(np.interp(grid + peak, t, x))
    return np.array(out)


def like_data(raw, water=WATER):
    """Deconvolved seismograms like those of the data, S peak 1 at time zero.

    The twist of the source grows like the derivative of a Gaussian, so S is the second derivative of a Gaussian.
    Two integrations over time turn it into the Gaussian itself, a simple bump with all long periods. Then every
    seismogram is divided by the pulse of S at 66 degrees, where ScS and SS are far away.
    """
    grid = P.DT * np.arange(raw.shape[1]) - P.BEFORE
    out = np.cumsum(np.cumsum(raw.astype(float), 1), 1) * P.DT ** 2
    near = np.abs(grid) < 6
    for k, x in enumerate(out):                              # S to time zero, positive
        a = int(np.argmax(np.abs(x) * near))
        out[k] = np.sign(x[a]) * np.interp(grid + grid[a], grid, x)
    around = np.abs(grid) < 14
    wavelet = (out[int(np.argmin(np.abs(DISTANCES - 66)))] * (0.5 + 0.5 * np.cos(np.pi * grid / 14)))[around]
    made = np.array([P.deconvolve(x, wavelet, water) for x in out])
    return made / made[:, np.abs(grid) < 2].max(1)[:, None]


def clusters():
    """Mean source of the South, Central and North earthquakes, and its distance (degrees) from the step on A-A'."""
    from test_choices import GROUPS
    import migrate as M
    events = {e["original"]: e for e in P.load_events().values() if e["original"]}
    lat, lon, d = M.great_circle(*M.PROFILES["A"][0], *M.PROFILES["A"][1])
    k = int(np.argmin(np.abs(d * M.KM_PER_DEGREE - 690)))    # the step lies at 690 km along A-A' in the paper
    out = {}
    for group, numbers in GROUPS.items():
        e = [events[n] for n in numbers]
        a, b, h = (float(np.mean([x[q] for x in e])) for q in ("lat", "lon", "depth"))
        out[f"step_{group}"] = (h, float(distance_azimuth(a, b, lat[k], lon[k])[0]))
    return out


def main():
    where = clusters()
    # Source depth (km) and position of the step (degrees). Single models: the mean depth of the Central earthquakes.
    middle = where["step_Central"][0]
    jobs = {n: (middle, 180.0) for n in ("prem", "bin1", *SLOW, "jump2")} | where
    # Supplementary Figure 8: in print, ScS follows S equally late before and behind the step, so both sources are equally deep.
    jobs["step_second"] = (where["step_South"][0], where["step_Central"][1])
    jobs |= {f"{side}{top}": (where[group][0], 180.0) for side, (group, _, _, tops) in SIDES.items() for top in tops}
    jobs |= {name: jobs[name[:8]] for name in FAST} | {name: (GENERAL_DEPTH, 180.0) for name in GENERAL}
    numba.set_num_threads(min(numba.config.NUMBA_NUM_THREADS, int(os.environ.get("PROJECT_CPUS", 24)), 40))
    FOLDER.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:] == ["again"]:                            # only the processing, from the stored displacement
        for path in sorted(FOLDER.glob("*.npz")):
            z = dict(np.load(path))
            np.savez_compressed(path, **(z | dict(deconvolved=np.float32(like_data(z["displacement"])))))
        return print("processed again:", ", ".join(q.stem for q in sorted(FOLDER.glob("*.npz"))))
    for name in sys.argv[1:] or jobs:
        depth, step_at = jobs[name]
        start = time.time()
        t, velocity = run(name, depth, step_at)
        raw = aligned(t, velocity, depth)
        np.savez_compressed(FOLDER / f"{name}.npz", distance=DISTANCES, displacement=np.float32(raw / np.abs(raw).max()),
                            deconvolved=np.float32(like_data(raw)), depth=depth, step_at=step_at)
        print(f"synthetics ready: {name}, source {depth:.0f} km deep, {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
