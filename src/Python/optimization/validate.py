"""Validation of an identified model: residual diagnostics, blocked cross validation, confidence intervals (S157), stdlib only.

Plant and noise are those of L1-3 (chapter 33: C = 1e6 J/K, G = 100 W/K, 1500 W step, uniform noise +-0.2 K, 37 samples of 600 s).
Data with a lag differ in one thing the fitted 1R1C model does not have: the heater power reaches the room through a first-order lag
(time constant lag seconds), so the model is wrong in structure while the noise is the same.  Random numbers: random.Random(seed).random() only.
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402

ident = idf.ident
LAGS = (0.0, 300.0, 600.0)        # s, time constant of the heater lag of the plant (0 = the exact 1R1C)
N_SEEDS = 300
SEED0 = 157000


def response(t, lag):
    """Noise free temperature at time t [K]: lag 0 is the 1R1C of chapter 33, otherwise a first-order lag (time constant lag) in front of the heater."""
    if lag == 0.0:
        return ident.response(t)
    a, b = ident.G / ident.C, 1.0 / lag                 # the two poles; heater state h with dh/dt = (Q - h)/lag
    # T' = -a (T - Tout) + h/C and h' = b (Q - h); step in Q: T - Tout = Q/G (1 - (b e^{-a t} - a e^{-b t}) / (b - a))
    return ident.TOUT + ident.Q / ident.G * (1.0 - (b * math.exp(-a * t) - a * math.exp(-b * t)) / (b - a))


def measure(lag, seed):
    rng = random.Random(seed)
    ts = ident.sample_times()
    return ts, [response(t, lag) + ident.noise(rng) for t in ts]


def fit(ts, y):
    r = idf.gauss_newton(ts, y)
    return r['g'], r['c'], r['sse']


def residuals(ts, y, g, c):
    return [v - ident.response(t, c, g) for t, v in zip(ts, y)]


def diagnostics(e):
    """RMS, lag-1 autocorrelation, Durbin-Watson, sign changes, skewness and excess kurtosis of a residual series."""
    n = len(e)
    m = statistics.fmean(e)
    d = [v - m for v in e]
    s2 = sum(v * v for v in d)
    r1 = sum(a * b for a, b in zip(d[1:], d[:-1])) / s2
    dw = sum((a - b) ** 2 for a, b in zip(e[1:], e[:-1])) / sum(v * v for v in e)
    changes = sum(1 for a, b in zip(e[1:], e[:-1]) if a * b < 0)
    sd = math.sqrt(s2 / n)
    return {'rms': math.sqrt(sum(v * v for v in e) / n), 'r1': r1, 'dw': dw, 'changes': changes,
            'skew': sum(v ** 3 for v in d) / n / sd ** 3, 'kurt': sum(v ** 4 for v in d) / n / sd ** 4 - 3.0}


def intervals(ts, g, c, sse):
    """Approximate 95 % intervals of G and C from s^2 (J^T J)^-1 with s^2 = SSE / (n - 2); the factor is the normal 1.96 (a t table would give 2.03)."""
    s = math.sqrt(sse / (len(ts) - 2))
    j = idf.jacobian(ts, g, c)
    a = idf.normal_matrix(j)
    det = a[0][0] * a[1][1] - a[0][1] ** 2
    sd_lng, sd_lnc = s * math.sqrt(a[1][1] / det), s * math.sqrt(a[0][0] / det)
    return sd_lng, sd_lnc


def study(lag, n=N_SEEDS, seed0=SEED0):
    """n noise realisations (seeds seed0 .. seed0 + n - 1; the default is the page's): fit, residual diagnostics, interval coverage of the plant's G and C, and the flag of the usual checks."""
    rows = []
    for k in range(n):
        ts, y = measure(lag, seed0 + k)
        g, c, sse = fit(ts, y)
        diag = diagnostics(residuals(ts, y, g, c))
        sg, sc = intervals(ts, g, c, sse)
        rows.append({'g': g, 'c': c, 'sd_g': sg, 'sd_c': sc, **diag,
                     'cover_g': abs(math.log(ident.G / g)) <= 1.96 * sg, 'cover_c': abs(math.log(ident.C / c)) <= 1.96 * sc})
    band = 2.0 / math.sqrt(len(ts))
    return {'rows': rows, 'band': band,
            'median_r1': statistics.median(r['r1'] for r in rows), 'median_dw': statistics.median(r['dw'] for r in rows),
            'median_rms': statistics.median(r['rms'] for r in rows),
            'flag_r1': sum(abs(r['r1']) > band for r in rows) / n, 'flag_dw': sum(r['dw'] < 1.5 for r in rows) / n,
            'cover_g': sum(r['cover_g'] for r in rows) / n, 'cover_c': sum(r['cover_c'] for r in rows) / n,
            'median_g': statistics.median(r['g'] for r in rows), 'median_c': statistics.median(r['c'] for r in rows),
            'median_sd_g': statistics.median(r['sd_g'] for r in rows), 'median_sd_c': statistics.median(r['sd_c'] for r in rows),
            'mean_kurt': statistics.fmean(r['kurt'] for r in rows)}


# --- cross validation ---------------------------------------------------------------------------------------------

def folds(n, k, blocked):
    """k folds of the sample indices: consecutive blocks, or every k-th sample."""
    if blocked:
        size = math.ceil(n / k)
        return [list(range(i, min(i + size, n))) for i in range(0, n, size)]
    return [list(range(i, n, k)) for i in range(k)]


def cv_error(ts, y, model, k=4, blocked=True):
    """Root mean square prediction error over the held out folds.  model: 'poly<d>' or '1R1C'."""
    sq, count = 0.0, 0
    for fold in folds(len(ts), k, blocked):
        keep = [i for i in range(len(ts)) if i not in fold]
        tt, ty = [ts[i] for i in keep], [y[i] for i in keep]
        if model == '1R1C':
            g, c, _ = fit(tt, ty)
            pred = lambda t: ident.response(t, c, g)
        else:
            pred = idf.chebyshev_fit(tt, ty, int(model[4:]), tt[0], tt[-1])
        for i in fold:
            sq += (y[i] - pred(ts[i])) ** 2
            count += 1
    return math.sqrt(sq / count)


def cv_table(models=('poly1', 'poly2', 'poly3', 'poly4', 'poly6', '1R1C'), seeds=20):
    """Median over `seeds` noise realisations of the blocked and the interleaved 4-fold errors."""
    rows = []
    for m in models:
        blk, itl = [], []
        for k in range(seeds):
            ts, y = measure(0.0, SEED0 + 5000 + k)
            blk.append(cv_error(ts, y, m, blocked=True))
            itl.append(cv_error(ts, y, m, blocked=False))
        rows.append({'model': m, 'blocked': statistics.median(blk), 'interleaved': statistics.median(itl)})
    return rows
