#!/usr/bin/env python3
"""Experiments of L1-6 (S128, X07): fixed against adaptive steps, what the tolerance does and does not control.  Standard library only.

It reuses adaptive.py (the Dormand-Prince 5(4) of S125 with the step rule of SciPy's RK45) and rk.py (the same method with a fixed step).

C1  work for the same accuracy: the smallest number of fixed steps whose largest error is not above the error of the adaptive run, on the
    test problem y' = -lam (y - cos t) - sin t of L2-2 (lam = 5 and lam = 50).  Both sides are counted with the FSAL saving: 1 + 6 per step.
C2  global error: y' = y (a growing solution) with a relative tolerance only; the relative error at the end of runs of different length.
C3  the role of the absolute tolerance: y' = -y decays to 2e-9 at t = 20; the relative error at the end for several atol.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive as ad  # noqa: E402
import rk  # noqa: E402

STEP_LIST = tuple(sorted({round(10 * 1.25 ** k) for k in range(0, 45)}))     # numbers of fixed steps over 5 s tried in this order
FIXED_LAMBDAS = (5.0, 50.0)
RTOLS = (1e-3, 1e-6)
GROWTH_RUNS = ((1e-6, 5.0), (1e-6, 10.0), (1e-6, 20.0), (1e-6, 40.0), (1e-6, 80.0), (1e-3, 20.0), (1e-9, 20.0))     # (rtol, run length)
ATOLS = (1e-6, 1e-9, 1e-12, 1e-15)


def fixed_error(lam, n, stop=5.0):
    """Largest |error| at the grid points of the fixed-step Dormand-Prince 5(4) (nan-safe: None when it blows up)."""
    f, exact = ad.problem(lam)
    worst = 0.0
    for t, y in rk.integrate(rk.DOPRI5, f, 0.0, stop, stop / n):
        if not math.isfinite(y) or abs(y) > 1e6:
            return None
        worst = max(worst, abs(y - exact(t)))
    return worst


def cheapest_fixed(lam, target):
    """(steps, error, f evaluations 1 + 6 * steps) of the first number of fixed steps in STEP_LIST whose error is <= target."""
    for n in STEP_LIST:
        err = fixed_error(lam, n)
        if err is not None and err <= target:
            return n, err, 1 + 6 * n
    raise ValueError('target not reached')


def compare(lam, rtol):
    """The adaptive run with (rtol, 1e-3 * rtol) and the cheapest fixed-step run that is at least as accurate."""
    s = ad.summary(rtol, rtol * 1e-3, lam=lam)
    n, err, evals = cheapest_fixed(lam, s['max_error'])
    return {'accepted': s['accepted'], 'rejected': s['rejected'], 'evaluations': s['evaluations'], 'max_error': s['max_error'],
            'fixed_steps': n, 'fixed_error': err, 'fixed_evaluations': evals, 'ratio': evals / s['evaluations']}


def work_precision(lam=50.0):
    """[(f evaluations, largest error)] for fixed-step runs (n = 20 * 2^k) and for adaptive runs (rtol = 1e-3 ... 1e-9)."""
    fixed = []
    for k in range(0, 9):
        n = 20 * 2 ** k
        err = fixed_error(lam, n)
        if err is not None and err > 0:
            fixed.append((1 + 6 * n, err))
    adaptive = []
    for e in range(3, 10):
        s = ad.summary(10.0 ** -e, 10.0 ** -e * 1e-3, lam=lam)
        adaptive.append((s['evaluations'], s['max_error']))
    return fixed, adaptive


def growth(rtol, run):
    """y' = y, y(0) = 1, tolerance (rtol, 1e-3 rtol): (accepted steps, relative error at t = run, that error divided by rtol)."""
    attempts, _ = ad.integrate(lambda t, y: y, 1.0, run, rtol, rtol * 1e-3, 0.1)
    accepted = [a for a in attempts if a['accepted']]
    exact = math.exp(run)
    rel = abs(accepted[-1]['y5'] - exact) / exact
    return len(accepted), rel, rel / rtol


def decay(atol, rtol=1e-6, run=20.0):
    """y' = -y, y(0) = 1: (accepted steps, y at the end, exact value, relative error)."""
    attempts, _ = ad.integrate(lambda t, y: -y, 1.0, run, rtol, atol, 0.1)
    accepted = [a for a in attempts if a['accepted']]
    y, exact = accepted[-1]['y5'], math.exp(-run)
    return len(accepted), y, exact, abs(y - exact) / exact
