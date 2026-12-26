"""Shear-wave travel times in PREM: S, ScS, and the two legs of a scattered wave.

The mantle is cut into 5 km shells. In each shell the velocity follows v = a r**b, for which time
and distance along a ray have exact formulas.
PREM (Dziewonski & Anderson, 1981) is read from the file that comes with ObsPy.

    python3 programs/travel_times.py      compares the times with ObsPy's TauP
"""
from pathlib import Path

import numpy as np
import obspy.taup

EARTH, CORE = 6371.0, 3480.0            # km
SHELL = 5.0                             # km


def read_model(name="prem"):
    """Depth (km) and S velocity (km/s) of the mantle and crust."""
    text = (Path(obspy.taup.__file__).parent / f"data/{name}.nd").read_text()
    rows = []
    for line in text.splitlines():
        w = line.split()
        if w and w[0].startswith("outer"):
            break
        if len(w) >= 3 and w[0][0].isdigit():
            rows.append((float(w[0]), float(w[2])))
    return np.array(rows).T


class Shells:
    """Radii (km) and velocities (km/s) of the shell boundaries, from the core upward."""

    def __init__(self, depth, vs, extra=()):
        depth, vs = np.asarray(depth, float), np.asarray(vs, float)
        bottom, top, vb, vt = [], [], [], []
        special = sorted(set(extra))
        for d1, d2, v1, v2 in zip(depth[:-1], depth[1:], vs[:-1], vs[1:]):
            if d2 - d1 < 1e-6:
                continue
            cuts = np.linspace(d1, d2, max(2, int(np.ceil((d2 - d1) / SHELL)) + 1))
            cuts = np.unique(np.concatenate((cuts, [e for e in special if d1 < e < d2])))
            v = np.interp(cuts, [d1, d2], [v1, v2])
            top += list(EARTH - cuts[:-1])
            bottom += list(EARTH - cuts[1:])
            vt += list(v[:-1])
            vb += list(v[1:])
        order = np.argsort(bottom)
        self.rb, self.rt = np.array(bottom)[order], np.array(top)[order]
        vb, vt = np.array(vb)[order], np.array(vt)[order]
        self.b = np.log(vt / vb) / np.log(self.rt / self.rb)
        self.nb, self.nt = self.rb / vb, self.rt / vt        # radius over velocity, s

    def up(self, p, r1, r2):
        """Distance (radians) and time (s) of a ray with parameter p (s/radian) going up from r1 to r2."""
        use = (self.rb >= r1 - 1e-6) & (self.rt <= r2 + 1e-6)
        n1, n2, c = self.nb[use], self.nt[use], 1 / (1 - self.b[use])
        p = np.atleast_1d(p)[:, None]
        low, high = np.minimum(1, p / n1), np.minimum(1, p / n2)
        x = c * (np.arccos(high) - np.arccos(low))
        t = c * (np.sqrt(np.maximum(n2 ** 2 - p ** 2, 0)) - np.sqrt(np.maximum(n1 ** 2 - p ** 2, 0)))
        return x.sum(1), t.sum(1)

    def turning(self, p, r2):
        """The same from the turning point of the ray up to r2. p must turn above the core."""
        p = np.atleast_1d(p)[:, None]
        use = self.rt <= r2 + 1e-6
        n1, n2, c = np.maximum(self.nb[use], 0), self.nt[use], 1 / (1 - self.b[use])
        above = n2 > p
        low, high = np.minimum(1, p / n1), np.minimum(1, p / n2)
        x = np.where(above, c * (np.arccos(high) - np.arccos(low)), 0)
        t = np.where(above, c * (np.sqrt(np.maximum(n2 ** 2 - p ** 2, 0)) - np.sqrt(np.maximum(n1 ** 2 - p ** 2, 0))), 0)
        return x.sum(1), t.sum(1)


GRID = np.arange(0, 60.01, 0.1)              # degrees, of the leg tables
LONGEST_LEG = 45.0                           # degrees, of a leg continued to the surface (see leg_table)


def leg_table(model, depths, h):
    """Times (s) from points at the given depths to depth h, on GRID, or nan; and where the upward rays end (degrees).

    The longest leg is the same for all depths: the distance to depth h of the ray that starts at the core and would
    reach the surface at 45 degrees. The legend of Supplementary Figure 2 gives "less than the ray turning point at
    about 45 degrees". How this is meant was found from the hit counts printed in that figure: their edges lie at 700,
    1,130 and 1,290 km at all heights above the core (data/test_counts.json).
    High above the core, a ray that leaves the point horizontally comes down before 45 degrees. The rest of the
    distance is covered by rays that first dip, turn below the point and come up again.
    """
    core = model.nb[0]
    p = core * np.sin(np.linspace(0, np.pi / 2, 400))
    longest = np.interp(LONGEST_LEG, np.degrees(model.up(p, CORE, EARTH)[0]), np.degrees(model.up(p, CORE, EARTH - h)[0]))
    out, upward = np.full((len(depths), len(GRID)), np.nan), np.empty(len(depths))
    for k, z in enumerate(depths):
        r = EARTH - z
        edge = model.nb[np.argmin(np.abs(model.rb - r))]
        x, t = model.up(edge * np.sin(np.linspace(0, np.pi / 2, 400)), r, EARTH - h)
        q = np.linspace(edge * (1 - 1e-6), core * (1 + 1e-6), 1500)          # rays that turn between the point and the core
        (xa, ta), (xb, tb) = model.turning(q, r), model.turning(q, EARTH - h)
        upward[k] = np.degrees(x[-1])
        x, t = np.degrees(np.r_[x, xa + xb]), np.r_[t, ta + tb]
        farther = x >= np.maximum.accumulate(x)
        ok = GRID <= min(longest, x[farther][-1])
        out[k, ok] = np.interp(GRID[ok], x[farther], t[farther])
    return out, upward


def s_time(model, h, distance):
    """Direct S from a source at depth h (km) to the surface, first arrival, at distances in degrees."""
    r = EARTH - h
    lowest, here = model.nb[0], model.nb[np.argmin(np.abs(model.rb - r))]
    p = np.linspace(lowest * 1.00001, here * 0.9, 6000)
    xa, ta = model.turning(p, r)
    xb, tb = model.turning(p, EARTH)
    x, t = np.degrees(xa + xb), ta + tb
    # Of several branches at one distance take the earliest.
    out = np.full(len(distance), np.inf)
    for a, b, u, v in zip(x[:-1], x[1:], t[:-1], t[1:]):
        lo, hi = (a, b) if a < b else (b, a)
        k = np.flatnonzero((distance >= lo) & (distance <= hi))
        if len(k):
            w = (distance[k] - a) / (b - a) if b != a else 0
            out[k] = np.minimum(out[k], u + w * (v - u))
    return out


def scs_time(model, h, distance):
    """ScS at distances in degrees."""
    p = model.nb[0] * np.sin(np.linspace(0, np.pi / 2, 3000))
    xa, ta = model.up(p, CORE, EARTH - h)
    xb, tb = model.up(p, CORE, EARTH)
    return np.interp(distance, np.degrees(xa + xb), ta + tb, right=np.nan)


if __name__ == "__main__":
    taup = obspy.taup.TauPyModel("prem")
    worst = 0
    for h in (220.0, 410.0, 600.0):
        model = Shells(*read_model(), extra=[h])
        d = np.arange(65, 86, 5.0)
        here = np.array([s_time(model, h, d), scs_time(model, h, d)])
        there = np.array([[min(a.time for a in taup.get_travel_times(h, x, [name])) for x in d] for name in ("S", "ScS")])
        worst = max(worst, np.abs(here - there).max())
        print("source at", h, "km: S and ScS minus TauP (s):", np.round(here - there, 3).tolist())
    print(f"largest difference {worst:.3f} s")
