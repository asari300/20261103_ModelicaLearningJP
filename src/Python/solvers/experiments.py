#!/usr/bin/env python3
"""Experiments X01 and X04 of the solver deep dive (S123), standard library only.

X01  order of Euler, Heun and RK4 measured by halving the step on the RC step response of chapter 5.
X04  stability limit of explicit Euler on der(x) = -1000*x, a two-time-scale system with eigenvalues -1 and -1000,
     and the Newton iteration that implicit Euler needs on a nonlinear equation.
Page numbers come from fig_solvers.py, which writes these results to data/solvers/.  tests/test_solver_experiments.py checks them.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rk  # noqa: E402

STOP = 5.0                                    # RC run length [s], the same as chapter 5
RC = lambda t, v: 1.0 - v                     # der(v) = 1 - v, v(0) = 0 (R = C = V = 1)
RC_EXACT = lambda t: 1.0 - math.exp(-t)
HALVINGS = tuple(0.5 ** k for k in range(1, 12))      # 0.5, 0.25, ... 0.00048828125 s (5/dt is an integer for all)
METHODS = (rk.EULER, rk.HEUN, rk.RK4)
TARGET = 1e-3                                 # error level for the work comparison [V]
LAMBDA_FAST, LAMBDA_SLOW = 1000.0, 1.0        # [1/s]


def max_error(table, dt, stop=STOP):
    """Largest |numerical - exact| of the RC response on the time grid of the run."""
    return max(abs(y - RC_EXACT(t)) for t, y in rk.integrate(table, RC, 0.0, stop, dt))


def order_table(dts=HALVINGS):
    """[(dt, steps, {method: error}, {method: observed order or None})]; the order compares a row with the row above (dt twice as large)."""
    rows, previous = [], None
    for dt in dts:
        errors = {m.name: max_error(m, dt) for m in METHODS}
        orders = {name: (None if previous is None else math.log2(previous[name] / e)) for name, e in errors.items()}
        rows.append((dt, round(STOP / dt), errors, orders))
        previous = errors
    return rows


def evaluations_for(table, target=TARGET, dts=HALVINGS):
    """The largest step of the halving list with error <= target, and the right-hand-side evaluations of the whole run."""
    for dt in dts:
        if max_error(table, dt) <= target:
            return dt, round(STOP / dt) * table.stages
    raise ValueError('target is not reached by the halving list')


def amplification(z):
    """Factor per step of the test equation der(x) = lam*x with z = lam*dt: exact, explicit Euler, implicit Euler."""
    return math.exp(z), 1.0 + z, 1.0 / (1.0 - z)


def explicit_gain(lam, dt):
    return 1.0 - lam * dt


def implicit_gain(lam, dt):
    return 1.0 / (1.0 + lam * dt)


def stable_limit(lam):
    """Explicit Euler on der(x) = -lam*x (lam > 0) shrinks |x| only for 0 < dt < 2/lam."""
    return 2.0 / lam


def scan_limit(dts, lam=LAMBDA_FAST, steps=100):
    """[(dt, steps, |x| after that many steps)] of explicit Euler on der(x) = -lam*x, x(0) = 1: the step sizes around 2/lam."""
    rows = []
    for dt in dts:
        x = 1.0
        for _ in range(steps):
            x += dt * (-lam * x)
        rows.append((dt, steps, abs(x)))
    return rows


# two storages with strong exchange: A = [[-500.5, 499.5], [499.5, -500.5]] has eigenvalues -1 (x1 + x2) and -1000 (x1 - x2)
COUPLING, LOSS = 499.5, 1.0
DIAGONAL = COUPLING + LOSS                    # 500.5


def two_mode_exact(t):
    slow, fast = math.exp(-LOSS * t), math.exp(-(LOSS + 2.0 * COUPLING) * t)
    return (slow + fast) / 2.0, (slow - fast) / 2.0


def two_mode_run(dt, method, stop=STOP, late=0.1, cap=1e6):
    """x1(0) = 1, x2(0) = 0.  Returns (diverged_at_step or None, max error of x1 for t >= late).

    method 'explicit' or 'implicit' (Euler).  The run stops when |x1| exceeds cap.
    """
    n = round(stop / dt)
    x1, x2, worst = 1.0, 0.0, 0.0
    for i in range(1, n + 1):
        if method == 'explicit':
            x1, x2 = x1 + dt * (-DIAGONAL * x1 + COUPLING * x2), x2 + dt * (COUPLING * x1 - DIAGONAL * x2)
        else:
            m, off = 1.0 + dt * DIAGONAL, -dt * COUPLING     # (I - dt*A) x_next = x, solved by Cramer's rule
            det = m * m - off * off
            x1, x2 = (m * x1 - off * x2) / det, (-off * x1 + m * x2) / det
        if abs(x1) > cap:
            return i, None
        if i * dt >= late - 1e-12:
            worst = max(worst, abs(x1 - two_mode_exact(i * dt)[0]))
    return None, worst


def newton_implicit_euler(dt, steps, tol=1e-12):
    """Implicit Euler on der(x) = -x^3, x(0) = 1 (exact x = 1/sqrt(1 + 2t)).  Each step solves x_next + dt*x_next^3 = x by Newton.

    Returns [(t, x, Newton iterations)].
    """
    x, rows = 1.0, []
    for i in range(1, steps + 1):
        y, count = x, 0
        while True:
            g = y + dt * y ** 3 - x
            count += 1
            if abs(g) < tol:
                break
            y -= g / (1.0 + 3.0 * dt * y * y)
        x = y
        rows.append((i * dt, x, count))
    return rows


def explicit_euler_cubic(dt, steps):
    x = 1.0
    for _ in range(steps):
        x += dt * (-x ** 3)
    return x


def cubic_exact(t):
    return 1.0 / math.sqrt(1.0 + 2.0 * t)


def check_table(table):
    """X02: the exact checks of one Butcher table as a dict (fractions kept as strings)."""
    row_sums = rk.row_sum_errors(table)
    out = {
        'stages': table.stages,
        'row_sum_max': max(abs(r) for r in row_sums),
        'sum_b': sum(table.b),
        'order': rk.order_of(table),
        'order_conditions': sum(len(rk.trees(n)) for n in range(1, rk.order_of(table) + 1)),
        'fsal': table.a[-1] == table.b,
        'first_failing_order': None,
    }
    p = out['order']
    if p < 6 and any(rk.tree_residual(table, t) != 0 for t in rk.trees(p + 1)):
        out['first_failing_order'] = p + 1
    if table.b_hat is not None:
        out['sum_b_hat'] = sum(table.b_hat)
        out['order_b_hat'] = rk.order_of(table, table.b_hat)
    return out
