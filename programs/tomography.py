"""Travel-time corrections for the three tomography models of the paper (Figure 3, Supplementary Figure 4).

  UT    Grand (2002), file TX2000 of the Earth Model Collaboration at EarthScope (doi 10.17611/DP/9991714)
  UCB   Megnin & Romanowicz (2000), file SAW24B16, same place (doi 10.17611/DP/9991689)
  CIT   Ritsema & van Heijst (2000), S20RTS, coefficients as distributed with the public program ASPECT

As in the paper, the rays stay those of PREM. The time along a ray changes by -(dv/v) x (time spent there),
added up over the shells of the mantle. UCB and CIT give dv/v relative to PREM, and UT relative to the mean of each
layer of its own reference model, so the absolute heights in the UT image depend on that mean.

  python3 programs/tomography.py      downloads the files (2 MB) and compares the models near the core
"""
from functools import lru_cache

import numba
import numpy as np
import requests
from scipy.interpolate import CubicSpline
from scipy.special import lpmv, gammaln

import travel_times as TT
from stations import RAW, distance_azimuth

FOLDER = RAW / "models"
EMC = "https://data.earthscope.org/archive/seismology/products/emc/netcdf/"
ASPECT = "https://raw.githubusercontent.com/geodynamics/aspect/main/data/initial-temperature/S40RTS/"
FILES = {"UT": (EMC, "TX2000_percent.r0.0-n4c.nc"), "UCB": (EMC, "SAW24B16_percent.r0.0-n4c.nc"),
         "CIT": (ASPECT, "S20RTS.sph"), "CIT knots": (ASPECT, "Spline_knots.txt")}
LATS, LONS = np.arange(-90, 90.1, 2.0), np.arange(0, 360.1, 2.0)      # common grid of all models, degrees
DEPTHS = np.arange(25, 2891, 50.0)                                    # km


def download():
    FOLDER.mkdir(parents=True, exist_ok=True)
    for address, name in FILES.values():
        if not (FOLDER / name).is_file():
            r = requests.get(address + name, timeout=60)
            r.raise_for_status()
            (FOLDER / name).write_bytes(r.content)


def from_grid(name, variable):
    """dv/v of a file with latitude, longitude and depth, moved to the common grid."""
    import netCDF4
    with netCDF4.Dataset(FOLDER / name) as f:
        lat, lon, z = (np.array(f[k][:], float) for k in ("latitude", "longitude", "depth"))
        v = np.array(f[variable][:], float) / 100
    lon, k = np.unique(lon % 360, return_index=True)
    v = v[:, :, k]
    lon, v = np.r_[lon[-1] - 360, lon, lon[0] + 360], np.concatenate((v[:, :, -1:], v, v[:, :, :1]), 2)
    v = np.array([[np.interp(LONS, lon, row) for row in layer] for layer in v])                  # east-west
    v = np.array([[np.interp(LATS, lat, layer[:, j]) for j in range(len(LONS))] for layer in v]).transpose(0, 2, 1)
    return np.apply_along_axis(lambda c: np.interp(DEPTHS, z, c), 0, v)


def from_harmonics():
    """dv/v of S20RTS: spherical harmonics to degree 20 at 21 depths, joined by cubic splines.

    The file does not state its sign convention. The one used here gives correlations of 0.8 or more with UT and UCB
    near the core and of 0.7 or more near the surface; every other one gives less than 0.6 and 0.3.
    """
    words = (FOLDER / "S20RTS.sph").read_text().split("\n", 1)[1].split()
    c = np.array(words, float).reshape(21, 21 * 21)                    # from the Moho down to the core
    knots = [float(x) for x in (FOLDER / "Spline_knots.txt").read_text().splitlines() if x.strip()[:1] in "-01" and x.strip()]
    radius = TT.CORE + (6346 - TT.CORE) * 0.5 * (np.array(knots) + 1)  # from the core up
    x, phi = np.sin(np.radians(LATS)), np.radians(LONS)
    values, k = np.zeros((21, len(LATS), len(LONS))), 0
    for l in range(21):
        for m in range(l + 1):
            size = np.exp(0.5 * (np.log((2 * l + 1) / 4 / np.pi) + gammaln(l - m + 1) - gammaln(l + m + 1)))
            p = size * lpmv(m, l, x)        # lpmv includes the sign (-1)^m. With it, the model agrees with UT and UCB
            values += c[:, k, None, None] * (p[:, None] * np.cos(m * phi))[None]
            k += 1
            if m:
                values += c[:, k, None, None] * (p[:, None] * np.sin(m * phi))[None]
                k += 1
    return CubicSpline(radius, values[::-1], bc_type="natural")(np.clip(TT.EARTH - DEPTHS, TT.CORE, 6346))


_loaded = {}


def load(name):
    if name not in _loaded:
        _loaded[name] = from_harmonics() if name == "CIT" else from_grid(FILES[name][1], "dvs" if name == "UT" else "dvsh")
    return _loaded[name]


@numba.njit(fastmath=True, cache=True)
def _value(v, lat, lon, depth):
    """dv/v at one place, linear between the points of the common grid."""
    a, b, c = (lat + 90) / 2.0, (lon % 360.0) / 2.0, (depth - 25.0) / 50.0
    c = min(max(c, 0.0), v.shape[0] - 1.001)
    i, j, k = min(int(a), v.shape[1] - 2), min(int(b), v.shape[2] - 2), int(c)
    a, b, c = a - i, b - j, c - k
    low = (v[k, i, j] * (1 - a) + v[k, i + 1, j] * a) * (1 - b) + (v[k, i, j + 1] * (1 - a) + v[k, i + 1, j + 1] * a) * b
    high = (v[k + 1, i, j] * (1 - a) + v[k + 1, i + 1, j] * a) * (1 - b) + (v[k + 1, i, j + 1] * (1 - a) + v[k + 1, i + 1, j + 1] * a) * b
    return low * (1 - c) + high * c


@numba.njit(parallel=True, fastmath=True, cache=True)
def _along(v, start, end, ray, angle, time, depth):
    """Delay (s) of each ray. start, end: unit vectors (rays, 3). ray: which row of angle and time it follows.
    angle: degrees from the start in the middle of each shell; time: seconds spent in the shell; depth: km."""
    out = np.zeros(len(start))
    for n in numba.prange(len(start)):
        a, b = start[n], end[n]
        cosine = a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
        sine = np.sqrt(max(1 - cosine * cosine, 1e-12))
        total = 0.0
        for k in range(len(depth)):
            t = time[ray[n], k]
            if t <= 0:
                continue
            w = np.radians(angle[ray[n], k])
            f, g = np.cos(w) - np.sin(w) * cosine / sine, np.sin(w) / sine
            x, y, z = f * a[0] + g * b[0], f * a[1] + g * b[1], f * a[2] + g * b[2]
            total -= t * _value(v, np.degrees(np.arcsin(min(max(z, -1.0), 1.0))), np.degrees(np.arctan2(y, x)), depth[k])
        out[n] = total
    return out


def unit(lat, lon):
    lat, lon = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return np.stack((np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat) * np.ones_like(lon)), -1)


def _pieces(model, p, r1, r2):
    """Angle (degrees) and time (s) in every shell between two radii, for rays p going up. Rows: rays."""
    use = (model.rb >= r1 - 1e-6) & (model.rt <= r2 + 1e-6)
    n1, n2, c = model.nb, model.nt, 1 / (1 - model.b)
    p = np.atleast_1d(p)[:, None]
    low, high = np.minimum(1, p / np.maximum(n1, 1e-9)), np.minimum(1, p / n2)
    x = np.where(use, c * (np.arccos(high) - np.arccos(low)), 0)
    t = np.where(use, c * (np.sqrt(np.maximum(n2 ** 2 - p ** 2, 0)) - np.sqrt(np.maximum(n1 ** 2 - p ** 2, 0))), 0)
    return np.degrees(x), t


@lru_cache(maxsize=64)
def _leg_tables(h, depths):
    """For the rays from each depth to depth h: total angle, angle in the middle of each shell, time in it.

    First the rays that leave the point upward, then those that dip first (see leg_table in travel_times.py). The dip
    covers a few degrees only, so its time is placed below its turning point.
    """
    model = TT.Shells(*TT.read_model(), extra=[h, *depths])
    tables = []
    for z in depths:
        r = TT.EARTH - z
        p = model.nb[np.argmin(np.abs(model.rb - r))] * np.sin(np.linspace(0, np.pi / 2, 300))
        x, t = _pieces(model, p, r, TT.EARTH - h)
        q = np.linspace(p[-1] * (1 - 1e-6), model.nb[0] * (1 + 1e-6), 200)
        (xd, td), (xu, tu) = _pieces(model, q, TT.CORE, r), _pieces(model, q, r, TT.EARTH - h)
        above = model.nt > q[:, None]                                  # shells that the dipping ray reaches
        xd, td = np.where(above, xd, 0), np.where(above, td, 0)
        dip = xd.sum(1)[:, None]
        angle = np.r_[np.cumsum(x, 1) - x / 2, np.where(xu > 0, 2 * dip + np.cumsum(xu, 1) - xu / 2, dip)]
        total = np.r_[x.sum(1), 2 * dip[:, 0] + xu.sum(1)]
        tables.append((np.maximum.accumulate(total), angle.astype(np.float32), np.r_[t, 2 * td + tu].astype(np.float32)))
    return TT.EARTH - (model.rb + model.rt) / 2, tables


def leg_delays(name, h, end, lat, lon, depths):
    """Delays (points, depths) of the legs from each point to one place at depth h. end = (lat, lon).

    Calculated at every fifth depth (50 km) and joined by straight lines, because the models are smooth.
    """
    every, depths = np.asarray(depths, float), np.unique(np.r_[depths[::5], depths[-1]])
    v, out = load(name), np.zeros((len(lat), len(depths)))
    distance = distance_azimuth(end[0], end[1], lat, lon)[0]
    a, b = unit(lat, lon), np.repeat(unit(*end)[None], len(lat), 0)
    middle, tables = _leg_tables(float(h), tuple(float(z) for z in depths))
    for k, (total, angle, time) in enumerate(tables):
        ray = np.clip(np.searchsorted(total, distance), 0, len(total) - 1)
        out[:, k] = _along(v, a, b, ray, angle, time, middle)
    k = np.clip(np.searchsorted(depths, every, "right") - 1, 0, len(depths) - 2)
    f = (every - depths[k]) / (depths[k + 1] - depths[k])
    return out[:, k] * (1 - f) + out[:, k + 1] * f


def phase_delays(name, h, source, stations, phase):
    """Delays of S or ScS from one source (lat, lon) at depth h to stations (lat, lon)."""
    v = load(name)
    model = TT.Shells(*TT.read_model(), extra=[h])       # fine enough: a delay changes slowly along the ray
    middle = TT.EARTH - (model.rb + model.rt) / 2
    lat, lon = np.asarray(stations, float).T
    distance = distance_azimuth(source[0], source[1], lat, lon)[0]
    here = model.nb[np.argmin(np.abs(model.rb - (TT.EARTH - h)))]
    p = np.linspace(model.nb[0] * 1.00001, here * 0.9, 3000) if phase == "S" else model.nb[0] * np.sin(np.linspace(0, np.pi / 2, 3000))
    parts = []
    for top in (TT.EARTH - h, TT.EARTH):
        x, t = _pieces(model, p, TT.CORE, top)
        if phase == "S":                                    # only shells above the turning point
            above = model.nt > p[:, None]
            x, t = np.where(above, x, 0), np.where(above, t, 0)
        parts.append((x, t))
    total = parts[0][0].sum(1) + parts[1][0].sum(1)
    ray = np.array([np.argmin(np.abs(total - d)) for d in distance])
    a, b = np.repeat(unit(*source)[None], len(lat), 0), unit(lat, lon)
    # Downward from the source: shells are met from the top. Upward from the turning point to the station.
    down = parts[0][0].sum(1)[:, None] - (np.cumsum(parts[0][0], 1) - parts[0][0] / 2)
    up = parts[0][0].sum(1)[:, None] + np.cumsum(parts[1][0], 1) - parts[1][0] / 2
    return _along(v, a, b, ray, down.astype(np.float32), parts[0][1].astype(np.float32), middle) \
        + _along(v, a, b, ray, up.astype(np.float32), parts[1][1].astype(np.float32), middle)


if __name__ == "__main__":
    download()
    w = np.cos(np.radians(LATS))[:, None] * np.ones(len(LONS))
    for z in (125, 1475, 2775):
        k = int(np.argmin(np.abs(DEPTHS - z)))
        layer = {n: load(n)[k] for n in ("UT", "UCB", "CIT")}
        def same(a, b):
            a, b = a - np.average(a, weights=w), b - np.average(b, weights=w)
            return np.average(a * b, weights=w) / np.sqrt(np.average(a * a, weights=w) * np.average(b * b, weights=w))
        print(f"{DEPTHS[k]:.0f} km: rms " + ", ".join(f"{n} {100 * np.sqrt(np.average(x ** 2, weights=w)):.2f}%" for n, x in layer.items()),
              "| correlation UCB-UT %.2f, UCB-CIT %.2f, UT-CIT %.2f" % (same(layer["UCB"], layer["UT"]), same(layer["UCB"], layer["CIT"]), same(layer["UT"], layer["CIT"])))
    k = int(np.argmin(np.abs(DEPTHS - 2775)))
    for n in ("UT", "UCB", "CIT"):
        print(n, "dv/v at 2775 km (%): " + ", ".join(f"{place} {100 * _value(load(n), a, b, 2775.0):+.1f}" for place, a, b in
              (("Cocos plate south (1N 88W)", 1, 272), ("Cocos plate north (10N 92W)", 10, 268), ("southern Africa (15S 20E)", -15, 20), ("central Pacific (15S 170W)", -15, 190))))
