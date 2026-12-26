"""The source wavelet of version 1 (Codex, October 2026), kept so that both recipes can be run on the
same records. Nothing here is used to make the results of version 2."""
import numpy as np
from scipy.signal.windows import tukey

import process as P


def old_wavelet(records):
    """Average of up to 10 records with the best signal-to-noise ratio, aligned on the largest peak
    near the expected ScS time, cut at the zero crossings and tapered by 25%.

    Its weak point: the largest peak within 15 s of ScS is often the tail of S, or a D'' reflection,
    and the average then has the wrong width and side lobes. Dividing by it makes the traces ring.
    """
    made = []
    for g in records:
        x = P.two_pass(g["sh"], 0.3, "lowpass", 4)
        t = P.DT * np.arange(len(x))
        near = np.flatnonzero(np.abs(t - P.BEFORE) <= 15)
        i = near[np.argmax(np.abs(x[near]))]
        gap = float(g["t_ScS"]) - float(g["t_S"])
        later = np.flatnonzero((np.abs(t - t[i] - gap) <= 15) & (t >= t[i] + 6))
        j = later[np.argmax(x[later] * np.sign(x[i]))]
        noise = np.sqrt(np.mean(x[(t >= t[i] - 90) & (t <= t[i] - 30)] ** 2))
        made.append((min(abs(x[i]), abs(x[j])) / noise, t[j], x[j], g["sh"]))
    made.sort(key=lambda m: -m[0])
    st = np.arange(-8, 14.01, P.DT)
    w = np.mean([np.interp(st + m[1], P.DT * np.arange(len(m[3])), m[3]) / m[2] for m in made[:10]], 0)
    middle = int(np.argmin(np.abs(st)))
    zero = np.flatnonzero(w[:-1] * w[1:] <= 0)
    a = max([0] + [v + 1 for v in zero if v < middle])
    b = min([len(st) - 1] + [v for v in zero if v >= middle])
    out = np.zeros_like(w)
    out[a:b + 1] = w[a:b + 1] * tukey(b - a + 1, 0.25)
    return out
