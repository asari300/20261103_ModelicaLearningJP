#!/usr/bin/env python3
"""Experiments of L3-10 (S156): fixed steps and a fixed amount of work per step (the shape of real-time and HIL solvers), standard library only.

Problem: the nonlinear heat chain of L2-5 (implicit.chain_f; n = 20, kappa = 50, c = 44.1, u(0) = 0, hot side 1) over [0, 1].
Methods with a fixed step dt: explicit Euler, RK4, and backward Euler whose Newton loop is cut after k iterations (k = 1: linearly implicit Euler,
the Jacobian at the start of the step; each iteration builds a fresh Jacobian, factors it and solves) and the same with the loop run to a residual 1e-12.
Cost is counted in the "ops" of L2-5: f = 3n, tridiagonal factorization 2(n-1), tridiagonal solve 3n-2 (Jacobian entries are not counted, for any method).
No wall time is measured.  Reference: RK4 with dt = 0.0005 (inside its stability limit, error far below the numbers reported).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import implicit as im  # noqa: E402

N, KAPPA, T_END = 20, 50.0, 1.0
C = im.coupling(N)
STEPS = (20, 40, 80, 160, 320)                       # dt = 0.05 ... 0.003125
METHODS = ('euler', 'rk4', 'be1', 'be2', 'be3', 'beN')
F_OPS, LU_OPS, SOLVE_OPS = 3 * N, im.tri_factor_ops(N), im.tri_solve_ops(N)
ITER_OPS = F_OPS + LU_OPS + SOLVE_OPS
BLOW = 1e6


def f(u):
    return im.chain_f(u, C, KAPPA)


def rk4_step(u, h):
    k1 = f(u)
    k2 = f([x + h / 2 * k for x, k in zip(u, k1)])
    k3 = f([x + h / 2 * k for x, k in zip(u, k2)])
    k4 = f([x + h * k for x, k in zip(u, k3)])
    return [x + h / 6 * (a + 2 * b + 2 * d + e) for x, a, b, d, e in zip(u, k1, k2, k3, k4)]


def newton_step(u, h, iterations, tol=1e-12, cap=30):
    """Backward Euler from u by Newton; iterations None runs to the residual `tol`.  Returns (new u, iterations used)."""
    y, used = list(u), 0
    limit = cap if iterations is None else iterations
    while used < limit:
        fy = f(y)
        g = [yi - ui - h * fi for yi, ui, fi in zip(y, u, fy)]
        if iterations is None and max(abs(v) for v in g) < tol:
            break
        lower, diag, upper = im.chain_jac_bands(y, C, KAPPA)
        m, d, _ = im.tri_factor([-h * x for x in lower], [1.0 - h * x for x in diag], [-h * x for x in upper])
        dy, _ = im.tri_solve(m, d, [-h * x for x in upper], g)
        y = [yi - di for yi, di in zip(y, dy)]
        used += 1
    return y, used


def reference():
    u = [0.0] * N
    for _ in range(round(T_END / 0.0005)):
        u = rk4_step(u, 0.0005)
    return u


def run(method, steps, ref):
    """Returns dict: stable, max_error (None if blown up), ops, ops_per_step (largest), iterations (largest per step, Newton methods)."""
    h, u, ops, worst, worst_it = T_END / steps, [0.0] * N, 0, 0, 0
    for _ in range(steps):
        try:
            u, cost, used = one_step(method, u, h)
        except OverflowError:                       # a float overflowed inside the step: the run has blown up
            return {'stable': False, 'max_error': None, 'ops': ops, 'worst_step_ops': worst, 'worst_iterations': worst_it}
        ops += cost
        worst, worst_it = max(worst, cost), max(worst_it, used)
        if max(abs(x) for x in u) > BLOW or any(x != x for x in u):
            return {'stable': False, 'max_error': None, 'ops': ops, 'worst_step_ops': worst, 'worst_iterations': worst_it}
    return {'stable': True, 'max_error': max(abs(a - b) for a, b in zip(u, ref)), 'ops': ops, 'worst_step_ops': worst, 'worst_iterations': worst_it}


def one_step(method, u, h):
    """Returns (new u, ops of the step, Newton iterations of the step)."""
    if method == 'euler':
        return [x + h * k for x, k in zip(u, f(u))], F_OPS, 0
    if method == 'rk4':
        return rk4_step(u, h), 4 * F_OPS, 0
    u, used = newton_step(u, h, {'be1': 1, 'be2': 2, 'be3': 3, 'beN': None}[method])
    return u, used * ITER_OPS + (F_OPS if method == 'beN' else 0), used       # beN also evaluates the residual that ends the loop


def table():
    ref = reference()
    return [(m, s, run(m, s, ref)) for m in METHODS for s in STEPS]
