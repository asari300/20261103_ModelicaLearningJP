#!/usr/bin/env python3
"""Explicit Runge-Kutta tables (exact fractions), a fixed-step stepper, and an order-condition checker (S123, X01 and X02).

Standard library only.  The tables are written as fractions so that the checks are exact:

- Euler, Heun (explicit trapezoid) and the classical RK4: the textbook tables.
- Dormand-Prince 5(4): c, a and b from the table on the Wikipedia page "Dormand-Prince method" (checked 2026-12-16),
  b_hat (the 4th order weights) from the same table.  S119 compared every fraction with SciPy's scipy/integrate/_ivp/rk.py
  (class RK45: C, A, B, E with E = b_hat - b) and they agree.  The original paper (Dormand and Prince, J. Comput. Appl. Math. 6, 1980)
  was not compared.  SciPy itself is not imported.

order_of() checks the order conditions for every rooted tree (Butcher's theory): the condition for a tree t is
sum_i b_i * Phi_i(t) == 1/gamma(t), where Phi_i(leaf) = 1, Phi_i([t1..tm]) = prod_j sum_k a_ik Phi_k(tj), and
gamma([t1..tm]) = (1 + sum |tj|) * prod gamma(tj).  There are 1, 1, 2, 4, 9 trees of order 1..5.
"""
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations_with_replacement


class Table:
    def __init__(self, name, c, a, b, b_hat=None):
        self.name, self.c, self.a, self.b, self.b_hat = name, tuple(c), tuple(tuple(r) for r in a), tuple(b), (tuple(b_hat) if b_hat else None)
        self.stages = len(self.c)
        if not (len(self.a) == len(self.b) == self.stages) or any(len(r) != self.stages for r in self.a):
            raise ValueError(f'{name}: inconsistent table shape')


def _lower(rows, n):
    """Rows of a strictly lower triangular matrix given without the trailing zeros."""
    return [list(r) + [F(0)] * (n - len(r)) for r in rows]


EULER = Table('Euler', [F(0)], [[F(0)]], [F(1)])
HEUN = Table('Heun', [F(0), F(1)], _lower([[], [F(1)]], 2), [F(1, 2), F(1, 2)])
RK4 = Table('RK4', [F(0), F(1, 2), F(1, 2), F(1)],
            _lower([[], [F(1, 2)], [F(0), F(1, 2)], [F(0), F(0), F(1)]], 4), [F(1, 6), F(1, 3), F(1, 3), F(1, 6)])
_DP_A = [[],
         [F(1, 5)],
         [F(3, 40), F(9, 40)],
         [F(44, 45), F(-56, 15), F(32, 9)],
         [F(19372, 6561), F(-25360, 2187), F(64448, 6561), F(-212, 729)],
         [F(9017, 3168), F(-355, 33), F(46732, 5247), F(49, 176), F(-5103, 18656)],
         [F(35, 384), F(0), F(500, 1113), F(125, 192), F(-2187, 6784), F(11, 84)]]
DOPRI5 = Table('Dormand-Prince 5(4)', [F(0), F(1, 5), F(3, 10), F(4, 5), F(8, 9), F(1), F(1)], _lower(_DP_A, 7),
               [F(35, 384), F(0), F(500, 1113), F(125, 192), F(-2187, 6784), F(11, 84), F(0)],
               [F(5179, 57600), F(0), F(7571, 16695), F(393, 640), F(-92097, 339200), F(187, 2100), F(1, 40)])
TABLES = (EULER, HEUN, RK4, DOPRI5)

# S125 (L2-1, L2-3): the other 2-stage 2nd-order explicit methods, and three implicit tables (A is not strictly lower triangular).
# Kept out of TABLES, whose four members the S123 checks and CSV rows are about.  step() and integrate() are for explicit tables only.
MIDPOINT = Table('Midpoint', [F(0), F(1, 2)], _lower([[], [F(1, 2)]], 2), [F(0), F(1)])
RALSTON = Table('Ralston', [F(0), F(2, 3)], _lower([[], [F(2, 3)]], 2), [F(1, 4), F(3, 4)])
FAMILY2 = (MIDPOINT, HEUN, RALSTON)
BACKWARD_EULER = Table('Backward Euler', [F(1)], [[F(1)]], [F(1)])
TRAPEZOID = Table('Trapezoid', [F(0), F(1)], [[F(0), F(0)], [F(1, 2), F(1, 2)]], [F(1, 2), F(1, 2)])
IMPLICIT_MIDPOINT = Table('Implicit midpoint', [F(1, 2)], [[F(1, 2)]], [F(1)])
IMPLICIT = (BACKWARD_EULER, TRAPEZOID, IMPLICIT_MIDPOINT)


def step(table, f, t, y, h):
    """One explicit RK step for a scalar y' = f(t, y), in floating point."""
    c, a, b = [float(v) for v in table.c], [[float(v) for v in r] for r in table.a], [float(v) for v in table.b]
    k = []
    for i in range(table.stages):
        k.append(f(t + c[i] * h, y + h * sum(a[i][j] * k[j] for j in range(i))))
    return y + h * sum(b[i] * k[i] for i in range(table.stages))


def integrate(table, f, y0, stop, h):
    """Fixed-step run from t = 0 to stop; returns [(t, y)] with t = n*h."""
    n = round(stop / h)
    if abs(n * h - stop) > 1e-9 * stop:
        raise ValueError('stop must be a multiple of h')
    rows, y = [(0.0, y0)], y0
    for i in range(n):
        y = step(table, f, i * h, y, h)
        rows.append(((i + 1) * h, y))
    return rows


# --- exact checks (X02) -------------------------------------------------------------------------------------------

def row_sum_errors(table):
    """sum_j a_ij - c_i for every stage; all zero when the table obeys the row-sum condition."""
    return [sum(table.a[i]) - table.c[i] for i in range(table.stages)]


@lru_cache(maxsize=None)
def trees(n):
    """All rooted trees of order n as sorted tuples of child trees; () is the single node."""
    if n == 1:
        return ((),)
    pool = [t for m in range(1, n) for t in trees(m)]
    found = set()
    for k in range(1, n):
        for combo in combinations_with_replacement(range(len(pool)), k):
            if sum(tree_order(pool[i]) for i in combo) == n - 1:
                found.add(tuple(sorted((pool[i] for i in combo), key=repr)))
    return tuple(sorted(found, key=repr))


def tree_order(t):
    return 1 + sum(tree_order(c) for c in t)


def gamma(t):
    g = tree_order(t)
    for c in t:
        g *= gamma(c)
    return g


def phi(table, t):
    """Elementary weights Phi_i(t) for every stage i."""
    out = [F(1)] * table.stages
    for child in t:
        inner = phi(table, child)
        out = [out[i] * sum(table.a[i][k] * inner[k] for k in range(table.stages)) for i in range(table.stages)]
    return out


def tree_residual(table, t, weights=None):
    """sum_i b_i Phi_i(t) - 1/gamma(t); zero when the condition of the tree holds."""
    b = table.b if weights is None else weights
    return sum(bi * p for bi, p in zip(b, phi(table, t))) - F(1, gamma(t))


def order_of(table, weights=None, max_order=5):
    """Largest p <= max_order for which every tree of order <= p satisfies its condition (0 if even the leaf fails)."""
    p = 0
    for n in range(1, max_order + 1):
        if all(tree_residual(table, t, weights) == 0 for t in trees(n)):
            p = n
        else:
            break
    return p


def quadrature_residuals(table, weights=None, upto=4):
    """sum_i b_i c_i^k - 1/(k+1) for k = 0..upto (the conditions of the trees that are stars)."""
    b = table.b if weights is None else weights
    return [sum(bi * ci ** k for bi, ci in zip(b, table.c)) - F(1, k + 1) for k in range(upto + 1)]
