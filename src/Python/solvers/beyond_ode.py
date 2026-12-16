#!/usr/bin/env python3
"""Experiments of L1-11 (S159): equations next to the ODE: the method of lines (PDE), Euler-Maruyama (SDE), delay equations (DDE).  Standard library only.

E1  heat equation u_t = u_xx on (0, 1), u(0) = u(1) = 0, u(x, 0) = sin(pi x), exact u = exp(-pi^2 t) sin(pi x).  The m interior points of a grid with dx = 1/(m + 1)
    turn it into m ODEs (the method of lines).  The stiffness grows like 1/dx^2: lambda_max = -(4/dx^2) sin^2(m pi / (2 (m + 1))).
E2  Euler-Maruyama for geometric Brownian motion dX = mu X dt + sigma X dW, X(0) = 1, on [0, 1].  The exact solution on the same Brownian path is
    exp((mu - sigma^2/2) T + sigma W_T), so the strong error E|X_T - X^h_T| is measured (M paths, one seeded generator, Box-Muller from random.random()).
    The mean of the numerical solution is (1 + mu h)^N exactly, so the weak error of the mean is computed without sampling.
E3  y'(t) = -a y(t - 1), y(t) = 1 for t <= 0, a = 2.  The method of steps gives the exact solution as polynomials (Fractions); Euler with h = 1/N, and the
    ODE y' = -a y that is left when the delay is ignored, are compared with it.
Cost is counted (steps, operations), never timed.
"""
import math
import random
import sys
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import implicit as im  # noqa: E402

# --- E1 -------------------------------------------------------------------------------------------------------------------
GRIDS = (10, 20, 40, 80)
T_HEAT = 0.1
BE_STEPS = 10


def heat_lambda_max(m):
    dx = 1.0 / (m + 1)
    return -(4 / dx ** 2) * math.sin(m * math.pi / (2 * (m + 1))) ** 2


def heat_rhs(u, dx):
    m = len(u)
    return [(( u[i - 1] if i else 0.0) - 2 * u[i] + (u[i + 1] if i + 1 < m else 0.0)) / dx ** 2 for i in range(m)]


def heat_exact(m, t):
    return [math.exp(-math.pi ** 2 * t) * math.sin(math.pi * (i + 1) / (m + 1)) for i in range(m)]


def explicit_euler_heat(m, h, t_end, rough=0.0):
    """Returns (max error at t_end or None if |u| exceeded 10, steps).  The step is the largest h' <= h that divides t_end evenly.
    rough > 0 adds rough * (-1)^i to the initial values (a grid-scale component, which a smooth start only has through rounding)."""
    dx = 1.0 / (m + 1)
    steps = math.ceil(t_end / h - 1e-12)
    hh = t_end / steps
    u = [math.sin(math.pi * (i + 1) * dx) + rough * (-1) ** i for i in range(m)]
    for _ in range(steps):
        u = [x + hh * k for x, k in zip(u, heat_rhs(u, dx))]
        if max(abs(v) for v in u) > 10:
            return None, steps
    return max(abs(a - b) for a, b in zip(u, heat_exact(m, t_end))), steps


def backward_euler_heat(m, steps, t_end):
    """Returns (max error, ops).  The matrix I - h A is tridiagonal and constant: one factorization, one solve per step."""
    dx = 1.0 / (m + 1)
    h = t_end / steps
    c = h / dx ** 2
    low, dia, upp = [-c] * m, [1 + 2 * c] * m, [-c] * m
    mult, d, ops = im.tri_factor(low, dia, upp)
    u = [math.sin(math.pi * (i + 1) * dx) for i in range(m)]
    for _ in range(steps):
        u, o = im.tri_solve(mult, d, upp, u)
        ops += o
    return max(abs(a - b) for a, b in zip(u, heat_exact(m, t_end))), ops


def heat_table():
    """Rows (m, lambda_max, explicit limit, steps explicit needs at 0.9 of the limit, explicit ops, blows up at 1.5 x limit (rough start)?, BE error, BE ops)."""
    rows = []
    for m in GRIDS:
        lam = heat_lambda_max(m)
        limit = 2 / abs(lam)
        e_ok, n_ok = explicit_euler_heat(m, 0.9 * limit, T_HEAT)
        e_bad, _ = explicit_euler_heat(m, 1.5 * limit, T_HEAT, rough=1e-3)
        be_err, be_ops = backward_euler_heat(m, BE_STEPS, T_HEAT)
        rows.append({'m': m, 'lam': lam, 'limit': limit, 'steps': n_ok, 'ops': n_ok * 3 * m, 'err_ok': e_ok, 'bad_blows_up': e_bad is None, 'be_err': be_err, 'be_ops': be_ops})
    return rows


# --- E2 -------------------------------------------------------------------------------------------------------------------
MU, SIGMA, X_END = 0.5, 0.5, 1.0
LEVELS = (4, 8, 16, 32, 64, 128, 256)
PATHS, SEED = 2000, 20261217


def normals(rng, k):
    out = []
    while len(out) < k:
        u1, u2 = 1.0 - rng.random(), rng.random()
        r = math.sqrt(-2 * math.log(u1))
        out += [r * math.cos(2 * math.pi * u2), r * math.sin(2 * math.pi * u2)]
    return out[:k]


def strong_errors(paths=PATHS, seed=SEED):
    """Returns {N: mean |X_T - X^h_T|} for N in LEVELS, all levels on the same paths (increments of the finest level are summed)."""
    rng = random.Random(seed)
    fine = LEVELS[-1]
    dt = X_END / fine
    err = {n: 0.0 for n in LEVELS}
    for _ in range(paths):
        dw = [math.sqrt(dt) * z for z in normals(rng, fine)]
        exact = math.exp((MU - SIGMA ** 2 / 2) * X_END + SIGMA * sum(dw))
        for n in LEVELS:
            k = fine // n
            h = X_END / n
            x = 1.0
            for i in range(n):
                x += MU * x * h + SIGMA * x * sum(dw[i * k:(i + 1) * k])
            err[n] += abs(exact - x)
    return {n: e / paths for n, e in err.items()}


def weak_errors():
    """Exact |E X^h_T - E X_T| = |(1 + mu h)^N - exp(mu T)| (the noise term has mean zero)."""
    return {n: abs((1 + MU * X_END / n) ** n - math.exp(MU * X_END)) for n in LEVELS}


def slope(a, b):
    return math.log2(a / b)


# --- E3 -------------------------------------------------------------------------------------------------------------------
A_DELAY, T_DDE = 2, 6
DDE_STEPS = (10, 20, 40, 80, 160)


def dde_pieces(a=A_DELAY, last=T_DDE):
    """Exact solution of y' = -a y(t - 1), y = 1 for t <= 0: piece k (k = 1..last) is a polynomial in tau = t - (k - 1) in [0, 1].
    y_k(tau) = y_{k-1}(1) - a * integral_0^tau y_{k-1}(s) ds, y_0 = 1.  Returns a list of coefficient lists (Fractions, lowest degree first)."""
    prev = [F(1)]
    pieces = []
    for _ in range(last):
        end = sum(prev)
        cur = [end] + [-a * c / (i + 1) for i, c in enumerate(prev)]
        pieces.append(cur)
        prev = cur
    return pieces


def poly(c, x):
    return float(sum(ci * F(x) ** i for i, ci in enumerate(c)))


def dde_exact(t, pieces):
    k = min(int(math.floor(t)) + 1, len(pieces)) if t > 0 else 1
    return poly(pieces[k - 1], F(t) - (k - 1))


def dde_jumps(pieces):
    """Second derivative of y just before and just after t = 1 (the first jump of y'' ), and y' just before and after t = 0."""
    d1 = lambda c, x: float(sum(i * ci * F(x) ** (i - 1) for i, ci in enumerate(c) if i >= 1))
    d2 = lambda c, x: float(sum(i * (i - 1) * ci * F(x) ** (i - 2) for i, ci in enumerate(c) if i >= 2))
    return {'dy0': (0.0, d1(pieces[0], 0)), 'dy1': (d1(pieces[0], 1), d1(pieces[1], 0)), 'ddy1': (d2(pieces[0], 1), d2(pieces[1], 0))}


def dde_euler(n, a=A_DELAY, t_end=T_DDE):
    """Euler with h = 1/n: y_{j+1} = y_j - h a y_{j-n}, y_j = 1 for j <= 0.  Returns (error at t_end, max error over the grid)."""
    pieces = dde_pieces(a, t_end)
    h = 1.0 / n
    y = [1.0] * (n + 1)                              # indices -n..0 shifted by n
    for j in range(t_end * n):
        y.append(y[n + j] - h * a * y[j])
    errs = [abs(y[n + j] - dde_exact(F(j, n), pieces)) for j in range(t_end * n + 1)]
    return errs[-1], max(errs)


def dde_ignored(a=A_DELAY, t_end=T_DDE):
    """The delay dropped (y' = -a y(t)): the exact solution exp(-a t) against the delayed exact solution at t_end."""
    return math.exp(-a * t_end), dde_exact(F(t_end), dde_pieces(a, t_end))
