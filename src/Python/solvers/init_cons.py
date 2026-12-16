#!/usr/bin/env python3
"""Experiments of L1-9 (S156): initialization, standard library only.

E1  counting: the unknowns of the initialization problem are the states, their derivatives and the algebraic variables
    (Modelica 3.6, 8.6.1: 2n + m for an ODE with n states and m outputs), the dynamic equations are n + m, so n initial equations are needed.
E2  a steady-state initialization that plain Newton cannot solve: a room with a saturating heater,
        0 = -K (T - T_env) + Q tanh(G (T_set - T)),   one unknown T, a unique root because the right side falls with T.
    Plain Newton from the start value, Newton with backtracking on |f|, and a homotopy that raises the gain G in `steps` steps of equal ratio
    from G0 to G (each step starts from the previous solution, the last step is the real problem).
E3  an index-1 DAE  x' = -x + z, 0 = x + z - 1  (the DAE of chapter 5): the first step from a z0 that does not satisfy the algebraic equation.
    Explicit Euler uses z0, backward Euler solves the algebraic equation again.  consistent(): z from x0, then x' (IDA's IDA_YA_YDP_INIT, by hand).
"""
import math

K, TENV, Q, G, TSET = 1.0, 0.0, 10.0, 50.0, 5.0
G0 = 0.1
START_VALUES = tuple(range(-30, 31, 5))
MAX_ITER, TOL = 60, 1e-10


def f(t, g=G):
    return -K * (t - TENV) + Q * math.tanh(g * (TSET - t))


def df(t, g=G):
    return -K - Q * g * (1.0 - math.tanh(g * (TSET - t)) ** 2)


def root(g=G):
    lo, hi = TENV - 1.0, TSET + 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid, g) > 0 else (lo, mid)
    return 0.5 * (lo + hi)


def newton(t, g=G, damped=False):
    """Returns (converged, iterations, t).  damped: halve the step until |f| does not grow (at most 30 halvings)."""
    for it in range(MAX_ITER):
        r = f(t, g)
        if abs(r) < TOL:
            return True, it, t
        step = -r / df(t, g)
        if damped:
            lam = 1.0
            while abs(f(t + lam * step, g)) >= abs(r) and lam > 2.0 ** -30:
                lam *= 0.5
            step *= lam
        t += step
        if abs(t) > 1e9:
            return False, it, t
    return False, MAX_ITER, t


def homotopy(t, steps):
    """Solve at the gain G0 first, then raise the gain to G in `steps` steps of equal ratio (the last one is the real problem), plain Newton in
    each from the previous solution.  Returns (converged, iterations, t)."""
    ok, total, t = newton(t, G0)
    if not ok:
        return False, total, t
    for i in range(1, steps + 1):
        g = G0 * (G / G0) ** (i / steps)
        ok, it, t = newton(t, g)
        total += it
        if not ok:
            return False, total, t
    return True, total, t


def basin():
    """For every start value: plain Newton, damped Newton, homotopy with 3 and 10 steps (converged, iterations)."""
    return [(s, newton(float(s)), newton(float(s), damped=True), homotopy(float(s), 10), homotopy(float(s), 30)) for s in START_VALUES]


def counts(n_states, n_outputs):
    """(unknowns, dynamic equations, initial equations needed) of an ODE-like model with n states and m outputs."""
    return 2 * n_states + n_outputs, n_states + n_outputs, n_states


EXAMPLES = (('定常状態の制御器（仕様 8.6 の例）', 1, 0), ('2 状態と 1 出力（仕様 8.6.1 の例）', 2, 1), ('3 状態と 2 出力', 3, 2))


def consistent(x0):
    """x0 is given; z solves 0 = x + z - 1 (one Newton step on a linear equation), then x' = -x + z."""
    z = 0.0
    z -= (x0 + z - 1.0) / 1.0
    return z, -x0 + z


def first_step(h, z0, x0=1.0):
    """x after one step: explicit Euler with the given z0, backward Euler (z from the algebraic equation of the new point)."""
    explicit = x0 + h * (-x0 + z0)
    implicit = (x0 + h * 1.0) / (1.0 + 2.0 * h)             # x1 = x0 + h(-x1 + z1), z1 = 1 - x1
    return explicit, implicit


def exact_x(t, x0=1.0):
    """x' = -2x + 1 after eliminating z: x = 0.5 + (x0 - 0.5) exp(-2t)."""
    return 0.5 + (x0 - 0.5) * math.exp(-2.0 * t)
