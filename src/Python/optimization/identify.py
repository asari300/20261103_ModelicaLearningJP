"""Gauss-Newton fit of (G, C) of the chapter 33 room, identifiability and a train/validation split (S127), stdlib only.

The room, the synthetic measurement (seed 33) and the closed form sensitivities are those of fig_identification.
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe  # noqa: E402,F401  (puts src/Python/figures on sys.path)
import fig_identification as ident  # noqa: E402

SEED = 127
START = (60.0, 1.6e6)              # initial guess (G, C): 60 % and 160 % of the true values
FAR_START = (50.0, 2.0e6)          # farther away: plain Gauss-Newton diverges from here
SIGMA = ident.HALF / math.sqrt(3.0)   # standard deviation of the uniform noise [K]


def solve(a, b):
    """Gaussian elimination with partial pivoting for a small dense system."""
    n = len(b)
    m = [list(row) + [v] for row, v in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        if abs(m[p][i]) < 1e-300:
            raise ZeroDivisionError('singular matrix')
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            for c in range(i, n + 1):
                m[r][c] -= f * m[i][c]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][c] * x[c] for c in range(i + 1, n))) / m[i][i]
    return x


def sse_gc(ts, y, g, c):
    return sum((v - ident.response(t, c, g)) ** 2 for t, v in zip(ts, y))


def jacobian(ts, g, c):
    """Columns dT/d ln G and dT/d ln C (closed form S_G and S_C of chapter 33) at the sample times."""
    return [ident.sensitivities(t, c, g) for t in ts]


def normal_matrix(j):
    return [[sum(row[a] * row[b] for row in j) for b in range(2)] for a in range(2)]


def gauss_newton(ts, y, start=START, damped=False, tol=1e-10, max_iter=50):
    """Gauss-Newton in (ln G, ln C).  damped=True halves a step (up to 30 times) until the SSE falls.
    Returns the final (G, C), SSE, the iterations (k, G, C, SSE, largest |step| of the log parameters),
    and 'diverged' (the step overflowed or the SSE became non-finite)."""
    g, c = start
    trace = [(0, g, c, sse_gc(ts, y, g, c), None)]
    diverged = False
    for k in range(1, max_iter + 1):
        j = jacobian(ts, g, c)
        res = [v - ident.response(t, c, g) for t, v in zip(ts, y)]
        a = normal_matrix(j)
        b = [sum(row[i] * r for row, r in zip(j, res)) for i in range(2)]
        step = solve(a, b)
        scale = 1.0
        try:
            while True:
                g2, c2 = g * math.exp(scale * step[0]), c * math.exp(scale * step[1])
                s2 = sse_gc(ts, y, g2, c2)
                if not damped or s2 < trace[-1][3] or scale < 1e-9:
                    break
                scale /= 2.0
        except OverflowError:
            diverged = True
            break
        g, c = g2, c2
        size = scale * max(abs(s) for s in step)
        trace.append((k, g, c, s2, size))
        if size < tol:
            break
    return {'g': g, 'c': c, 'sse': trace[-1][3], 'iterations': len(trace) - 1, 'trace': trace, 'diverged': diverged}


def gauss_newton_3(ts, y, start=(15.0, -8.0, 5000.0), tol=1e-12, max_iter=50):
    """Gauss-Newton for the three parameter form of chapter 33, y = Tinf + B exp(-t/tau), in (Tinf, B, ln tau)."""
    tinf, b, tau = start
    for k in range(1, max_iter + 1):
        e = [math.exp(-t / tau) for t in ts]
        j = [(1.0, ei, b * ei * t / tau) for ei, t in zip(e, ts)]
        res = [v - tinf - b * ei for v, ei in zip(y, e)]
        a = [[sum(row[p] * row[q] for row in j) for q in range(3)] for p in range(3)]
        rhs = [sum(row[p] * r for row, r in zip(j, res)) for p in range(3)]
        step = solve(a, rhs)
        tinf, b, tau = tinf + step[0], b + step[1], tau * math.exp(step[2])
        if max(abs(step[0]) / abs(tinf), abs(step[1]) / abs(b), abs(step[2])) < tol:
            break
    g = ident.Q / (tinf - ident.TOUT)
    return {'tinf': tinf, 'b': b, 'tau': tau, 'g': g, 'c': tau * g, 'iterations': k}


def eig2(a):
    """Eigenvalues (largest, smallest) of a symmetric 2 x 2 matrix."""
    mean = (a[0][0] + a[1][1]) / 2.0
    rad = math.hypot((a[0][0] - a[1][1]) / 2.0, a[0][1])
    return mean + rad, mean - rad


def condition_number(j):
    big, small = eig2(normal_matrix(j))
    return math.sqrt(big / small)


def predicted_spread(j, sigma=SIGMA):
    """sqrt of the diagonal of sigma^2 (J^T J)^-1: relative standard deviations of G and C, and their correlation."""
    a = normal_matrix(j)
    det = a[0][0] * a[1][1] - a[0][1] ** 2
    inv = [[a[1][1] / det, -a[0][1] / det], [-a[0][1] / det, a[0][0] / det]]
    sg, sc = sigma * math.sqrt(inv[0][0]), sigma * math.sqrt(inv[1][1])
    return sg, sc, inv[0][1] / math.sqrt(inv[0][0] * inv[1][1])


def window_table(ts, windows):
    rows = []
    for w in windows:
        sub = [t for t in ts if t <= w]
        j = jacobian(sub, ident.G, ident.C)
        sg, sc, rho = predicted_spread(j)
        rows.append({'window': w, 'points': len(sub), 'cond': condition_number(j), 'sd_g': sg, 'sd_c': sc, 'rho': rho})
    return rows


def monte_carlo(ts, n=1000, seed=SEED):
    """Gauss-Newton fits of n noisy data sets (rng seed + k).  Relative standard deviations of G and C and the mean iterations."""
    gs, cs, its = [], [], []
    for k in range(n):
        y = ident.measure(random.Random(seed + k))
        r = gauss_newton(ts, y)
        gs.append(r['g'])
        cs.append(r['c'])
        its.append(r['iterations'])
    return {'sd_g': statistics.stdev(gs) / ident.G, 'sd_c': statistics.stdev(cs) / ident.C,
            'mean_g': statistics.fmean(gs), 'mean_c': statistics.fmean(cs), 'mean_iterations': statistics.fmean(its),
            'max_iterations': max(its)}


# --- train / validation split ----------------------------------------------------------------------------------

def chebyshev_fit(ts, y, degree, lo, hi):
    """Least squares polynomial of the given degree in the Chebyshev basis on [lo, hi]; returns a function of t."""
    def basis(t):
        s = 2.0 * (t - lo) / (hi - lo) - 1.0
        out = [1.0, s]
        for _ in range(2, degree + 1):
            out.append(2.0 * s * out[-1] - out[-2])
        return out[:degree + 1]
    rows = [basis(t) for t in ts]
    n = degree + 1
    a = [[sum(r[p] * r[q] for r in rows) for q in range(n)] for p in range(n)]
    b = [sum(r[p] * v for r, v in zip(rows, y)) for p in range(n)]
    coef = solve(a, b)
    return lambda t: sum(c * v for c, v in zip(coef, basis(t)))


def rms(pred, ts, y):
    return math.sqrt(sum((v - pred(t)) ** 2 for t, v in zip(ts, y)) / len(ts))


def split_experiment(split=10800.0, degrees=(1, 2, 3, 4, 6, 8)):
    ts = ident.sample_times()
    y = ident.measure(random.Random(ident.SEED))
    train = [(t, v) for t, v in zip(ts, y) if t <= split]
    valid = [(t, v) for t, v in zip(ts, y) if t > split]
    tt, ty = [t for t, _ in train], [v for _, v in train]
    vt, vy = [t for t, _ in valid], [v for _, v in valid]
    rows = []
    for d in degrees:
        f = chebyshev_fit(tt, ty, d, tt[0], tt[-1])
        rows.append({'model': f'poly{d}', 'params': d + 1, 'train': rms(f, tt, ty), 'valid': rms(f, vt, vy)})
    fit = gauss_newton(tt, ty)
    model = lambda t: ident.response(t, fit['c'], fit['g'])
    rows.append({'model': '1R1C', 'params': 2, 'train': rms(model, tt, ty), 'valid': rms(model, vt, vy)})
    return {'rows': rows, 'g': fit['g'], 'c': fit['c'], 'n_train': len(tt), 'n_valid': len(vt), 'iterations': fit['iterations']}


if __name__ == '__main__':
    ts = ident.sample_times()
    y = ident.measure(random.Random(ident.SEED))
    r = gauss_newton(ts, y)
    for row in r['trace']:
        print(row)
    print(r['g'], r['c'], r['iterations'])
    r3 = gauss_newton_3(ts, y)
    print(r3)
    print(ident.fit_1r1c(ts, y))
    for row in window_table(ts, (1800, 3600, 7200, 14400, 21600)):
        print(row)
    print(monte_carlo(ts, 1000))
    s = split_experiment()
    for row in s['rows']:
        print(row)
    print(s['g'], s['c'], s['n_train'], s['n_valid'])
