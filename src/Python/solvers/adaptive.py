#!/usr/bin/env python3
"""Adaptive Dormand-Prince 5(4) for one scalar equation (S125, X08), standard library only.

The step-size rule has the constants and the shape of SciPy's RK45 (scipy/integrate/_ivp/rk.py and common.py, main, read 2026-12-16):
error norm = |y5 - y4| / (atol + max(|y|, |y_new|) * rtol); the step is accepted when the norm is below 1; the next step is
h * min(10, 0.9 * norm^(-1/5)), and after a rejection h * max(0.2, 0.9 * norm^(-1/5)); a step that follows a rejection never grows.
SciPy is not imported.  The first step h0 is given by the caller (SciPy picks it with a heuristic that is not reproduced here).
The test problem y' = -lam*(y - cos t) - sin t has the exact solution y = cos t + (y0 - 1) exp(-lam t), and the exact
solution through any point (t, y) is cos(t + h) + (y - cos t) exp(-lam h), so the true local error of a step can be measured.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rk  # noqa: E402

SAFETY, MIN_FACTOR, MAX_FACTOR = 0.9, 0.2, 10.0
EXPONENT = -1.0 / 5.0                         # -1 / (order of the error estimator + 1) with the 4th order estimator
LAMBDA, T_END, H0 = 5.0, 5.0, 0.5
TOLERANCES = ((1e-3, 1e-6), (1e-6, 1e-9), (1e-9, 1e-12))      # (rtol, atol)
_T = rk.DOPRI5
_C, _A, _B, _BH = ([float(v) for v in _T.c], [[float(v) for v in r] for r in _T.a], [float(v) for v in _T.b], [float(v) for v in _T.b_hat])


def problem(lam=LAMBDA):
    return (lambda t, y: -lam * (y - math.cos(t)) - math.sin(t)), (lambda t: math.cos(t) - math.exp(-lam * t))


def local_exact(lam, t, y, h):
    """Exact value at t + h of the solution that passes through (t, y)."""
    return math.cos(t + h) + (y - math.cos(t)) * math.exp(-lam * h)


def dopri_step(f, t, y, h, k1):
    """One step from (t, y) with the known first stage k1.  Returns (y5, y4, stages); stage 7 is f(t + h, y5) (FSAL)."""
    k = [k1]
    for i in range(1, 7):
        k.append(f(t + _C[i] * h, y + h * sum(_A[i][j] * k[j] for j in range(i))))
    return y + h * sum(_B[i] * k[i] for i in range(7)), y + h * sum(_BH[i] * k[i] for i in range(7)), k


def integrate(f, y0, t_end, rtol, atol, h0):
    """Returns (attempts, evaluations).  Each attempt is a dict: t, h, y (at the start), y5, y4, norm, accepted."""
    t, y, h = 0.0, y0, h0
    count = [0]

    def counted(tt, yy):
        count[0] += 1
        return f(tt, yy)

    k1, attempts, rejected_before = counted(t, y), [], False
    while t < t_end - 1e-14:
        h = min(h, t_end - t)
        y5, y4, k = dopri_step(counted, t, y, h, k1)
        norm = abs(y5 - y4) / (atol + max(abs(y), abs(y5)) * rtol)
        attempts.append({'t': t, 'h': h, 'y': y, 'y5': y5, 'y4': y4, 'norm': norm, 'accepted': norm < 1.0})
        if norm < 1.0:
            factor = MAX_FACTOR if norm == 0.0 else min(MAX_FACTOR, SAFETY * norm ** EXPONENT)
            if rejected_before:
                factor = min(1.0, factor)
            t, y, k1, rejected_before = t + h, y5, k[6], False
        else:
            factor = max(MIN_FACTOR, SAFETY * norm ** EXPONENT)
            rejected_before = True
        h *= factor
    return attempts, count[0]


def summary(rtol, atol, lam=LAMBDA, t_end=T_END, h0=H0):
    """Counts and the largest error at the accepted points for one tolerance."""
    f, exact = problem(lam)
    attempts, evaluations = integrate(f, 0.0, t_end, rtol, atol, h0)
    accepted = [a for a in attempts if a['accepted']]
    return {'accepted': len(accepted), 'rejected': len(attempts) - len(accepted), 'evaluations': evaluations,
            'max_error': max(abs(a['y5'] - exact(a['t'] + a['h'])) for a in accepted), 'attempts': attempts}


def local_errors(lam=LAMBDA, rtol=1e-3, atol=1e-6):
    """[(attempt, |y5 - y4|, true local error of y4, true local error of y5)] for the first run of the table."""
    f, _ = problem(lam)
    attempts, _ = integrate(f, 0.0, T_END, rtol, atol, H0)
    out = []
    for a in attempts:
        ref = local_exact(lam, a['t'], a['y'], a['h'])
        out.append((a, abs(a['y5'] - a['y4']), abs(a['y4'] - ref), abs(a['y5'] - ref)))
    return out


def late_step(lam, rtol=1e-3, atol=1e-6, after=1.0):
    """Median accepted step after t = `after` for the stiffness probe: lam * h shows how close the run is to the stability limit."""
    f, _ = problem(lam)
    attempts, _ = integrate(f, 0.0, T_END, rtol, atol, H0)
    hs = sorted(a['h'] for a in attempts if a['accepted'] and a['t'] > after)
    n = len(hs)
    return hs[n // 2] if n % 2 else (hs[n // 2 - 1] + hs[n // 2]) / 2.0, n
