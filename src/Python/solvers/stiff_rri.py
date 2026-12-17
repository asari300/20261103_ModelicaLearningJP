#!/usr/bin/env python3
"""Experiments of L2-11 (S159): Radau IIA, Rosenbrock (ROS2) and IMEX Euler on stiff problems, standard library only.

All methods are written for an autonomous system y' = f(y) with the Jacobian J(y) as a dense list of rows.
- irk_step: any implicit Runge-Kutta table (c, A, b), stages solved by a simplified Newton iteration (J and the LU of I - h A (x) J at the start of the step,
  residual iterated until max|g| < 1e-12 or the update is below 1e-15 (1 + max|z|), the latter for the stiff linear stages where rounding keeps the residual above 1e-12).  Backward Euler is the 1-stage table, Radau IIA the 2- and 3-stage tables.
- ros2_step: ROS2 of Verwer et al. (gamma = 1 + 1/sqrt 2): (I - gamma h J) k1 = f(y), (I - gamma h J) k2 = f(y + h k1) - 2 k1, y + 3/2 h k1 + 1/2 h k2.
  One Jacobian, one LU, two solves, no iteration.
- imex_euler: y' = A y + g(y), A linear and stiff (tridiagonal here), g non-stiff: (I - h A) y_new = y + h g(y), the matrix is factored once.
Cost is counted, not timed: one op is a multiply-add or a division; dense LU (n^3 - n)/3 and solve n^2 as in implicit.py; one evaluation of f is 3n ops
(the convention of L2-5); Jacobian entries are not counted.  No wall time is measured.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import implicit as im  # noqa: E402

S6 = math.sqrt(6.0)
# Radau IIA tables (Hairer and Wanner, II.7; the 3-stage entries are the usual closed forms, checked below by the order conditions)
RADAU2 = ('Radau IIA 2', (1 / 3, 1.0), ((5 / 12, -1 / 12), (3 / 4, 1 / 4)), (3 / 4, 1 / 4))
RADAU3 = ('Radau IIA 3', ((4 - S6) / 10, (4 + S6) / 10, 1.0),
          (((88 - 7 * S6) / 360, (296 - 169 * S6) / 1800, (-2 + 3 * S6) / 225),
           ((296 + 169 * S6) / 1800, (88 + 7 * S6) / 360, (-2 - 3 * S6) / 225),
           ((16 - S6) / 36, (16 + S6) / 36, 1 / 9)), ((16 - S6) / 36, (16 + S6) / 36, 1 / 9))
BE1 = ('Backward Euler', (1.0,), ((1.0,),), (1.0,))
TRAPEZOID = ('Trapezoid', (0.0, 1.0), ((0.0, 0.0), (0.5, 0.5)), (0.5, 0.5))
GAMMA = 1 + 1 / math.sqrt(2)
NEWTON_TOL, UPDATE_TOL, NEWTON_CAP = 1e-12, 1e-15, 300


def order_conditions(table):
    """Residuals of B(p): sum b c^(q-1) = 1/q and C(q): sum_j a_ij c_j^(q-1) = c_i^q / q.  Returns (largest B residual up to 2s-1, largest C residual up to s)."""
    _, c, a, b = table
    s = len(c)
    rb = max(abs(sum(b[i] * c[i] ** (q - 1) for i in range(s)) - 1 / q) for q in range(1, 2 * s))
    rc = max(abs(sum(a[i][j] * c[j] ** (q - 1) for j in range(s)) - c[i] ** q / q) for i in range(s) for q in range(1, s + 1))
    return rb, rc


def orders(table, tol=1e-12):
    """(classical order from B(p) with p <= 2s - 1 only, stage order q: the largest q with C(q) true).  Order here means the quadrature order B(p);
    for Runge-Kutta tables of these families it is the order of the method."""
    _, c, a, b = table
    s = len(c)
    p = 0
    while p < 2 * s and abs(sum(b[i] * c[i] ** p for i in range(s)) - 1 / (p + 1)) < tol:
        p += 1
    q = 0
    while q < s + 2 and max(abs(sum(a[i][j] * c[j] ** q for j in range(s)) - c[i] ** (q + 1) / (q + 1)) for i in range(s)) < tol:
        q += 1
    return p, q


# --- counted dense linear algebra (partial pivoting) -------------------------------------------------------------------

class Cost:
    def __init__(self):
        self.f = self.jac = self.lu = self.solve = self.ops = 0

    def row(self):
        return {'f': self.f, 'jac': self.jac, 'lu': self.lu, 'solve': self.solve, 'ops': self.ops}


def lu_factor(a, cost):
    n = len(a)
    lu, piv = [row[:] for row in a], list(range(n))
    for k in range(n - 1):
        p = max(range(k, n), key=lambda i: abs(lu[i][k]))
        lu[k], lu[p], piv[k], piv[p] = lu[p], lu[k], piv[p], piv[k]
        for i in range(k + 1, n):
            m = lu[i][k] / lu[k][k]
            lu[i][k] = m
            for j in range(k + 1, n):
                lu[i][j] -= m * lu[k][j]
    cost.lu += 1
    cost.ops += im.dense_factor_ops(n)
    return lu, piv


def lu_solve(fac, b, cost):
    lu, piv = fac
    n = len(lu)
    x = [b[p] for p in piv]
    for i in range(n):
        for j in range(i):
            x[i] -= lu[i][j] * x[j]
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n):
            x[i] -= lu[i][j] * x[j]
        x[i] /= lu[i][i]
    cost.solve += 1
    cost.ops += im.dense_solve_ops(n)
    return x


def eval_f(f, y, cost):
    cost.f += 1
    cost.ops += 3 * len(y)
    return f(y)


# --- one step of each method -------------------------------------------------------------------------------------------

def irk_step(table, f, jac, y, h, cost):
    """Implicit RK step.  Returns (y_new, Newton iterations)."""
    _, _, a, b = table
    s, n = len(b), len(y)
    j0 = jac(y)
    cost.jac += 1
    m = [[(1.0 if r == q else 0.0) - h * a[r // n][q // n] * j0[r % n][q % n] for q in range(s * n)] for r in range(s * n)]
    fac = lu_factor(m, cost)
    z = [list(y) for _ in range(s)]
    its = 0
    for _ in range(NEWTON_CAP):
        fz = [eval_f(f, z[i], cost) for i in range(s)]
        g = [z[i][k] - y[k] - h * sum(a[i][j] * fz[j][k] for j in range(s)) for i in range(s) for k in range(n)]
        if max(abs(v) for v in g) < NEWTON_TOL:
            break
        dz = lu_solve(fac, g, cost)
        z = [[z[i][k] - dz[i * n + k] for k in range(n)] for i in range(s)]
        its += 1
        if max(abs(v) for v in dz) < UPDATE_TOL * (1 + max(abs(v) for row in z for v in row)):      # the update is at rounding level (stiff linear stages)
            fz = [eval_f(f, z[i], cost) for i in range(s)]
            break
    else:
        raise RuntimeError('simplified Newton did not converge')
    return [y[k] + h * sum(b[i] * fz[i][k] for i in range(s)) for k in range(n)], its


def ros2_step(f, jac, y, h, cost):
    n = len(y)
    j0 = jac(y)
    cost.jac += 1
    fac = lu_factor([[(1.0 if r == q else 0.0) - GAMMA * h * j0[r][q] for q in range(n)] for r in range(n)], cost)
    f0 = eval_f(f, y, cost)
    k1 = lu_solve(fac, f0, cost)
    f1 = eval_f(f, [y[i] + h * k1[i] for i in range(n)], cost)
    k2 = lu_solve(fac, [f1[i] - 2 * k1[i] for i in range(n)], cost)
    return [y[i] + 1.5 * h * k1[i] + 0.5 * h * k2[i] for i in range(n)], 0


def integrate(method, f, jac, y0, t_end, steps):
    """method: an IRK table or 'ros2'.  Returns (y at t_end or None if blown up, cost row, largest Newton iterations in a step)."""
    cost, y, h, worst = Cost(), list(y0), t_end / steps, 0
    for _ in range(steps):
        try:
            y, its = ros2_step(f, jac, y, h, cost) if method == 'ros2' else irk_step(method, f, jac, y, h, cost)
        except (OverflowError, ZeroDivisionError):
            return None, cost.row(), worst
        worst = max(worst, its)
        if max(abs(v) for v in y) > 1e6 or any(v != v for v in y):
            return None, cost.row(), worst
    return y, cost.row(), worst


# --- E1: order and order reduction on the Prothero-Robinson problem ------------------------------------------------------

def pr_problem(lam):
    """Prothero-Robinson: y' = lam (y - t^6) + 6 t^5, y(0) = 0, exact y = t^6 (no transient); written autonomously with the state (y, t), t' = 1.
    A polynomial forcing keeps the error of t itself at zero, so the error measured is the error of y."""
    f = lambda v: [lam * (v[0] - v[1] ** 6) + 6 * v[1] ** 5, 1.0]
    jac = lambda v: [[lam, -6 * lam * v[1] ** 5 + 30 * v[1] ** 4], [0.0, 0.0]]
    return f, jac, [0.0, 0.0]


METHODS = (BE1, 'ros2', RADAU2, RADAU3)
NAMES = {'Backward Euler': '後退 Euler', 'ros2': 'ROS2', 'Radau IIA 2': 'Radau IIA 2 段', 'Radau IIA 3': 'Radau IIA 3 段', 'Trapezoid': '台形則'}


def name(method):
    return NAMES['ros2' if method == 'ros2' else method[0]]


def pr_error(method, lam, steps):
    f, jac, y0 = pr_problem(lam)
    y, _, _ = integrate(method, f, jac, y0, 1.0, steps)
    return abs(y[0] - 1.0)


def order_table(lam, steps_list):
    """Rows (method, [errors per steps], slope between the last two)."""
    out = []
    for m in METHODS:
        e = [pr_error(m, lam, n) for n in steps_list]
        out.append((m, e, math.log2(e[-2] / e[-1])))
    return out


NONSTIFF = (-1.0, (8, 16, 32))
STIFF = (-1e6, (5, 10, 20, 40))


def stability_values():
    """|R(z)| of one step of y' = lam y from y = 1 at z = h lam = -1e6 (h = 1)."""
    rows = []
    for m in METHODS + (TRAPEZOID,):
        y, _, _ = integrate(m, lambda v: [-1e6 * v[0]], lambda v: [[-1e6]], [1.0], 1.0, 1)
        rows.append((m, y[0]))
    return rows


# --- E2: cost on the nonlinear stiff chain -------------------------------------------------------------------------------

N_CHAIN, C_CHAIN, KAPPA, T_CHAIN = 10, 200.0, 50.0, 0.5
CHAIN_STEPS = (5, 10, 20, 40)
TARGETS = (1e-4, 1e-6, 1e-8, 1e-10)
# S164: 7 % ずつ増やした整数の候補（3 から 3000）。倍々の候補（DOUBLING_STEPS）だと、最安の方法が候補の粗さで入れ替わった（1e-8 で Radau IIA 3 段に見えた）
SEARCH_STEPS = tuple(sorted({n for n in (round(3 * 1.07 ** k) for k in range(120)) if n <= 3000}))
DOUBLING_STEPS = (3, 5, 10, 20, 40, 80, 160, 320, 640, 1280, 2560)


def chain_problem(n=N_CHAIN, c=C_CHAIN, kappa=KAPPA):
    f = lambda u: im.chain_f(u, c, kappa)
    jac = lambda u: im.dense_from_bands(*im.chain_jac_bands(u, c, kappa))
    return f, jac


def rk4_reference(n=N_CHAIN, c=C_CHAIN, kappa=KAPPA, t_end=T_CHAIN, h=1e-4):
    f = lambda u: im.chain_f(u, c, kappa)
    u = [0.0] * n
    for _ in range(round(t_end / h)):
        k1 = f(u)
        k2 = f([x + h / 2 * k for x, k in zip(u, k1)])
        k3 = f([x + h / 2 * k for x, k in zip(u, k2)])
        k4 = f([x + h * k for x, k in zip(u, k3)])
        u = [x + h / 6 * (a + 2 * b + 2 * d + e) for x, a, b, d, e in zip(u, k1, k2, k3, k4)]
    return u


def chain_table():
    f, jac = chain_problem()
    ref = rk4_reference()
    out = []
    for m in METHODS[:1] + METHODS[1:]:
        for steps in CHAIN_STEPS:
            y, cost, worst = integrate(m, f, jac, [0.0] * N_CHAIN, T_CHAIN, steps)
            out.append((m, steps, None if y is None else max(abs(a - b) for a, b in zip(y, ref)), cost, worst))
    return out


def cheapest(search=None):
    """For each target error and method: (steps, ops) of the first step count in `search` (default SEARCH_STEPS) that reaches the target, or None."""
    f, jac = chain_problem()
    ref = rk4_reference()
    out = {}
    for m in METHODS:
        runs = []
        for steps in (SEARCH_STEPS if search is None else search):
            y, cost, _ = integrate(m, f, jac, [0.0] * N_CHAIN, T_CHAIN, steps)
            err = max(abs(a - b) for a, b in zip(y, ref))
            runs.append((steps, err, cost['ops']))
            if err <= TARGETS[-1]:
                break
        for tg in TARGETS:
            hit = [(s, o) for s, e, o in runs if e <= tg]
            out[(m[0] if m != 'ros2' else m, tg)] = hit[0] if hit else None
    return out


# --- E3: IMEX Euler on the stiff-diffusion plus cubic-reaction chain ------------------------------------------------------

N_IMEX, C_IMEX, T_IMEX = 40, 400.0, 0.2
IMEX_STEPS = (20, 40, 80, 160, 320)


def imex_parts(n=N_IMEX, c=C_IMEX, kappa=KAPPA):
    """A u + b with the hot boundary 1 in b (stiff, linear), and the cubic reaction g(u) = -kappa u^3 (explicit)."""
    lower, diag, upper = [c] * n, [-2 * c] * n, [c] * n
    boundary = [c] + [0.0] * (n - 1)
    g = lambda u: [-kappa * v ** 3 for v in u]
    return (lower, diag, upper), boundary, g


def imex_full_f(n=N_IMEX, c=C_IMEX, kappa=KAPPA):
    return lambda u: im.chain_f(u, c, kappa)


def imex_run(method, steps, ref):
    """method: 'explicit', 'imex' or 'be'.  Returns dict stable, max_error, ops."""
    n, h = N_IMEX, T_IMEX / steps
    (lower, diag, upper), boundary, g = imex_parts()
    f = imex_full_f()
    u, ops = [0.0] * n, 0
    if method == 'imex':                              # the matrix I - h A is the same for every step: factor once
        m, d, o = im.tri_factor([-h * x for x in lower], [1.0 - h * x for x in diag], [-h * x for x in upper])
        ops += o
    for _ in range(steps):
        if method == 'explicit':
            u = [x + h * k for x, k in zip(u, f(u))]
            ops += 3 * n
        elif method == 'imex':
            rhs = [x + h * (gk + bk) for x, gk, bk in zip(u, g(u), boundary)]
            u, o = im.tri_solve(m, d, [-h * x for x in upper], rhs)
            ops += 3 * n + o                          # g is charged like a whole f (a deliberate overcount for IMEX)
        else:                                         # backward Euler, Newton to 1e-12 with a fresh tridiagonal Jacobian each iteration
            y = list(u)
            for _it in range(NEWTON_CAP):
                fy = f(y)
                ops += 3 * n
                res = [yi - ui - h * fi for yi, ui, fi in zip(y, u, fy)]
                if max(abs(v) for v in res) < NEWTON_TOL:
                    break
                lo, di, up = im.chain_jac_bands(y, C_IMEX, KAPPA)
                mm, dd, o1 = im.tri_factor([-h * x for x in lo], [1.0 - h * x for x in di], [-h * x for x in up])
                dy, o2 = im.tri_solve(mm, dd, [-h * x for x in up], res)
                ops += o1 + o2
                y = [yi - di_ for yi, di_ in zip(y, dy)]
            u = y
        if max(abs(v) for v in u) > 1e6 or any(v != v for v in u):
            return {'stable': False, 'max_error': None, 'ops': ops}
    return {'stable': True, 'max_error': max(abs(a - b) for a, b in zip(u, ref)), 'ops': ops}


def imex_reference():
    f, h, u = imex_full_f(), 1e-4, [0.0] * N_IMEX
    for _ in range(round(T_IMEX / h)):
        k1 = f(u)
        k2 = f([x + h / 2 * k for x, k in zip(u, k1)])
        k3 = f([x + h / 2 * k for x, k in zip(u, k2)])
        k4 = f([x + h * k for x, k in zip(u, k3)])
        u = [x + h / 6 * (a + 2 * b + 2 * d + e) for x, a, b, d, e in zip(u, k1, k2, k3, k4)]
    return u


def imex_table():
    ref = imex_reference()
    return [(m, s, imex_run(m, s, ref)) for m in ('explicit', 'imex', 'be') for s in IMEX_STEPS]


def imex_limit():
    """Linear stability limit of explicit Euler on the stiff part: 2 / |lambda_max| (the cubic term is small beside it)."""
    return 2 / (4 * C_IMEX * math.sin(N_IMEX * math.pi / (2 * (N_IMEX + 1))) ** 2)
