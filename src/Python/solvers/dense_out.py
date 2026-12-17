#!/usr/bin/env python3
"""Experiments of L2-9 (S156): continuous extension (dense output) of Dormand-Prince 5(4), standard library only.

The interpolant is the 4th degree polynomial of SciPy's RK45 (scipy/integrate/_ivp/rk.py, main, read 2026-12-17: the matrix P,
"Corresponds to the optimum value of c_6" of Shampine 1986; the file was read, SciPy is not imported):

    y(t0 + x h) = y0 + h * sum_i k_i * (P[i][0] x + P[i][1] x^2 + P[i][2] x^3 + P[i][3] x^4),   x in [0, 1].

The matrix P is checked exactly (tests/test_solver_extra_a.py): at x = 1 the row sums are the 5th order weights b, and the derivative at
x = 1 picks the 7th stage (FSAL), so the polynomial joins the next step with a continuous slope.

E1  interpolation error between the nodes of fixed steps: linear, cubic Hermite (node values and slopes), and the quartic above.
E2  cost of N output points: stop at every point (the step is cut) against free steps with dense output.
E3  locating a level crossing inside a step: secant on the nodes against bisection on the polynomial (no extra evaluation of f).
Problem: y' = -lam (y - cos t) - sin t, exact y = cos t + (y0 - 1) exp(-lam t) (adaptive.problem, y0 = 0 unless said).
"""
import math
import sys
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive  # noqa: E402
import rk  # noqa: E402

P = ((F(1), F(-8048581381, 2820520608), F(8663915743, 2820520608), F(-12715105075, 11282082432)),
     (F(0), F(0), F(0), F(0)),
     (F(0), F(131558114200, 32700410799), F(-68118460800, 10900136933), F(87487479700, 32700410799)),
     (F(0), F(-1754552775, 470086768), F(14199869525, 1410260304), F(-10690763975, 1880347072)),
     (F(0), F(127303824393, 49829197408), F(-318862633887, 49829197408), F(701980252875, 199316789632)),
     (F(0), F(-282668133, 205662961), F(2019193451, 616988883), F(-1453857185, 822651844)),
     (F(0), F(40617522, 29380423), F(-110615467, 29380423), F(69997945, 29380423)))
_PF = [[float(v) for v in row] for row in P]
LAMBDA = 5.0
FIXED_STEPS = (0.2, 0.1, 0.05, 0.025)
FIXED_END = 2.0
INNER = 15                                         # interior points per step in E1
OUTPUT_COUNTS = (10, 100, 1000)
OUT_END, OUT_RTOL, OUT_ATOL, OUT_H0 = 20.0, 1e-6, 1e-9, 0.1
LEVEL, Y0_EVENT = 0.5, 2.0                         # E3: y crosses LEVEL near t = pi/3, coming down from y(0) = 2
EVENT_TOLS = ((1e-3, 1e-6), (1e-6, 1e-9), (1e-9, 1e-12))


def dense(t0, y0, h, k, t):
    """The quartic of one step: k are the 7 stages of adaptive.dopri_step."""
    x = (t - t0) / h
    return y0 + h * sum(k[i] * (_PF[i][0] * x + _PF[i][1] * x ** 2 + _PF[i][2] * x ** 3 + _PF[i][3] * x ** 4) for i in range(7))


def hermite(t0, y0, f0, t1, y1, f1, t):
    """Cubic Hermite from the two nodes' values and slopes."""
    h, x = t1 - t0, (t - t0) / (t1 - t0)
    return ((2 * x ** 3 - 3 * x ** 2 + 1) * y0 + (x ** 3 - 2 * x ** 2 + x) * h * f0 + (-2 * x ** 3 + 3 * x ** 2) * y1 + (x ** 3 - x ** 2) * h * f1)


def linear(t0, y0, t1, y1, t):
    return y0 + (y1 - y0) * (t - t0) / (t1 - t0)


def fixed_errors(h, lam=LAMBDA):
    """E1: largest error over the interior points of fixed steps h on [0, FIXED_END] for the three interpolants, and at the nodes."""
    f, exact = adaptive.problem(lam)
    n = round(FIXED_END / h)
    t, y, k1 = 0.0, 0.0, f(0.0, 0.0)
    worst = {'node': 0.0, 'linear': 0.0, 'hermite': 0.0, 'dense': 0.0}
    for _ in range(n):
        y5, _y4, k = adaptive.dopri_step(f, t, y, h, k1)
        t1 = t + h
        k7 = k[6]
        for j in range(1, INNER + 1):
            s = t + h * j / (INNER + 1)
            e = exact(s)
            worst['linear'] = max(worst['linear'], abs(linear(t, y, t1, y5, s) - e))
            worst['hermite'] = max(worst['hermite'], abs(hermite(t, y, k1, t1, y5, k7, s) - e))
            worst['dense'] = max(worst['dense'], abs(dense(t, y, h, k, s) - e))
        worst['node'] = max(worst['node'], abs(y5 - exact(t1)))
        t, y, k1 = t1, y5, k7
    return worst


def integrate_outputs(outputs, mode, rtol=OUT_RTOL, atol=OUT_ATOL, h0=OUT_H0, t_end=OUT_END, lam=LAMBDA):
    """E2.  mode 'stop': every step is cut at the next output point (the step it would have taken is remembered); mode 'dense': free steps,
    the outputs come from the quartic.  Returns dict: attempts, evaluations, max_error (over the outputs), steps (accepted t, h)."""
    f, exact = adaptive.problem(lam)
    count = [0]

    def counted(tt, yy):
        count[0] += 1
        return f(tt, yy)

    t, y, h, k1, rejected = 0.0, 0.0, h0, counted(0.0, 0.0), False
    pending, got, attempts = list(outputs), [], 0
    while t < t_end - 1e-12:
        want = min(h, t_end - t)
        cut = mode == 'stop' and pending and pending[0] < t + want - 1e-12
        use = (pending[0] - t) if cut else want
        y5, y4, k = adaptive.dopri_step(counted, t, y, use, k1)
        attempts += 1
        norm = abs(y5 - y4) / (atol + max(abs(y), abs(y5)) * rtol)
        if norm < 1.0:
            while pending and pending[0] <= t + use + 1e-12:
                tp = pending.pop(0)
                got.append((tp, y5 if abs(tp - (t + use)) < 1e-12 else dense(t, y, use, k, tp)))
            factor = adaptive.MAX_FACTOR if norm == 0.0 else min(adaptive.MAX_FACTOR, adaptive.SAFETY * norm ** adaptive.EXPONENT)
            if rejected:
                factor = min(1.0, factor)
            t, y, k1, rejected = t + use, y5, k[6], False
            h = max(use * factor, want) if cut else use * factor
        else:
            h = use * max(adaptive.MIN_FACTOR, adaptive.SAFETY * norm ** adaptive.EXPONENT)
            rejected = True
    return {'attempts': attempts, 'evaluations': count[0], 'max_error': max(abs(v - exact(tp)) for tp, v in got), 'outputs': len(got)}


def output_table():
    rows = []
    for n in OUTPUT_COUNTS:
        outs = [OUT_END * (i + 1) / n for i in range(n)]
        rows.append((n, integrate_outputs(outs, 'stop'), integrate_outputs(outs, 'dense')))
    return rows


def level_event(rtol, atol, kind, lam=LAMBDA):
    """E3: the step that brackets y = LEVEL (y(0) = Y0_EVENT, going down), located by 'secant' on the nodes or 'dense' bisection.
    Returns (error of the time against the exact crossing, evaluations of f up to the end of the bracketing step)."""
    f = lambda t, y: -lam * (y - math.cos(t)) - math.sin(t)
    exact = lambda t: math.cos(t) + (Y0_EVENT - 1.0) * math.exp(-lam * t)
    lo, hi = 1.0, 1.2                                              # the exact crossing lies in here (checked below)
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if exact(mid) > LEVEL else (lo, mid)
    root = 0.5 * (lo + hi)
    count = [0]

    def counted(tt, yy):
        count[0] += 1
        return f(tt, yy)

    t, y, h, k1, rejected = 0.0, Y0_EVENT, 0.1, counted(0.0, Y0_EVENT), False
    while True:
        y5, y4, k = adaptive.dopri_step(counted, t, y, h, k1)
        norm = abs(y5 - y4) / (atol + max(abs(y), abs(y5)) * rtol)
        if norm < 1.0:
            if y > LEVEL >= y5:
                if kind == 'secant':
                    found = t + h * (y - LEVEL) / (y - y5)
                else:
                    a, b = t, t + h
                    for _ in range(80):
                        m = 0.5 * (a + b)
                        a, b = (m, b) if dense(t, y, h, k, m) > LEVEL else (a, m)
                    found = 0.5 * (a + b)
                return abs(found - root), count[0], h
            factor = adaptive.MAX_FACTOR if norm == 0.0 else min(adaptive.MAX_FACTOR, adaptive.SAFETY * norm ** adaptive.EXPONENT)
            if rejected:
                factor = min(1.0, factor)
            t, y, k1, rejected = t + h, y5, k[6], False
            h *= factor
        else:
            h *= max(adaptive.MIN_FACTOR, adaptive.SAFETY * norm ** adaptive.EXPONENT)
            rejected = True


def slope(a, b):
    return math.log2(a / b)


def exact_checks():
    """P against the Butcher weights, exactly: returns (row sums equal b, derivative at x = 1 selects stage 7)."""
    sums = tuple(sum(row) for row in P)
    d1 = tuple(row[0] + 2 * row[1] + 3 * row[2] + 4 * row[3] for row in P)
    return sums == tuple(rk.DOPRI5.b), d1 == (0, 0, 0, 0, 0, 0, 1)
