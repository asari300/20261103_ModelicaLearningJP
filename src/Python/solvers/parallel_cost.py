#!/usr/bin/env python3
"""Experiments of L3-11 (S159): how much of one integrator step can run in parallel, by counting work and span.  Standard library only.

Model (stated, not measured): a step is a list of parts; each part has a work W (operations, as in L2-5) and a span S (the longest chain of operations that must
run one after another, with unlimited workers).  Evaluating f of the chain: n entries, 3 operations each, independent: W = 3n, S = 3.  The Thomas algorithm for a
tridiagonal system (factor 2(n-1), solve 3n-2) is a chain of dependent operations: S = W.  The time on P workers is bounded by T_P = S + (W - S) / P (greedy schedule,
no communication cost, no memory limit), so the speedup is W / T_P.  W of the tridiagonal parts is checked against the instrumented counts of implicit.py.
Ensembles (independent runs, such as a parameter sweep) are the other extreme: M runs on P workers take ceil(M / P) rounds.
No wall time is measured here; refresh_solver_extra_b.py makes one recorded measurement of an ensemble.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import implicit as im  # noqa: E402

N_CHAIN = 1000
WORKERS = (1, 2, 4, 8, 64)
ENSEMBLE = (10, 16)


def parts(n):
    """Work and span of the parts of one step of each method (n unknowns)."""
    f = (3 * n, 3)
    fac = (im.tri_factor_ops(n), im.tri_factor_ops(n))
    sol = (im.tri_solve_ops(n), im.tri_solve_ops(n))
    return {'explicit': [f], 'implicit': [f, fac, sol]}


def total(ps):
    return sum(w for w, _ in ps), sum(s for _, s in ps)


def speedup(w, s, p):
    return w / (s + (w - s) / p)


def table(n=N_CHAIN):
    rows = []
    for name, ps in parts(n).items():
        w, s = total(ps)
        serial_fraction = s / w
        rows.append({'method': name, 'work': w, 'span': s, 'serial_fraction': serial_fraction, 'limit': w / s,
                     'speedups': [speedup(w, s, p) for p in WORKERS]})
    return rows


def checks(n=50):
    """The counted work of the tridiagonal parts against the instrumented algorithm (n = 50): returns (counted factor ops, counted solve ops)."""
    lower, diag, upper = [-1.0] * n, [4.0] * n, [-1.0] * n
    m, d, o1 = im.tri_factor(lower, diag, upper)
    _, o2 = im.tri_solve(m, d, upper, [1.0] * n)
    return o1, o2


def ensemble_table():
    """Rows (M runs, [speedup of the rounds for each P])."""
    return [(m, [m / math.ceil(m / p) for p in WORKERS]) for m in ENSEMBLE]
