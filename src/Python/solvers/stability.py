#!/usr/bin/env python3
"""Stability functions of Runge-Kutta methods (S125, X03), standard library only.

For the test equation y' = lambda*y and z = lambda*h, one step multiplies y by R(z) = 1 + z * b^T (I - z*A)^(-1) * e  (e = all ones).
- explicit table (A strictly lower triangular): R is a polynomial, R(z) = sum_k z^k * b^T A^(k-1) e; the coefficients are exact fractions.
- implicit table: R is a rational function; it is evaluated by solving the s x s linear system (I - z*A) k = e for a complex z.
The helpers measure where |R| <= 1: the interval on the negative real axis, the interval on the imaginary axis, and the boundary curve
along rays from the origin (first exit).  Nothing here proves a theorem; the page says which statements are checks on a grid.
"""
import cmath
import math
from fractions import Fraction as F


def polynomial(table):
    """Exact coefficients [c0, c1, ..., cs] of R for an explicit table (A strictly lower triangular)."""
    s = table.stages
    if any(table.a[i][j] != 0 for i in range(s) for j in range(i, s)):
        raise ValueError(f'{table.name}: not explicit')
    coeffs, v = [F(1)], [F(1)] * s            # v = A^(k-1) e
    for _ in range(s):
        coeffs.append(sum(b * x for b, x in zip(table.b, v)))
        v = [sum(table.a[i][j] * v[j] for j in range(s)) for i in range(s)]
    while len(coeffs) > 1 and coeffs[-1] == 0:
        coeffs.pop()
    return coeffs


def horner(coeffs, z):
    out = 0j
    for c in reversed(coeffs):
        out = out * z + float(c)
    return out


def rational(table, z):
    """R(z) for any table by solving (I - z*A) k = e with Gaussian elimination (complex, partial pivoting)."""
    s = table.stages
    m = [[(1.0 if i == j else 0.0) - z * float(table.a[i][j]) for j in range(s)] + [1.0] for i in range(s)]
    for col in range(s):
        piv = max(range(col, s), key=lambda r: abs(m[r][col]))
        m[col], m[piv] = m[piv], m[col]
        for r in range(s):
            if r != col:
                f = m[r][col] / m[col][col]
                m[r] = [x - f * y for x, y in zip(m[r], m[col])]
    k = [m[i][s] / m[i][i] for i in range(s)]
    return 1.0 + z * sum(float(b) * ki for b, ki in zip(table.b, k))


_CACHE = {}


def amplification(table, z):
    """|R(z)| through the polynomial (exact coefficients, cached) when the table is explicit, otherwise through the linear solve."""
    if table.name not in _CACHE:
        try:
            _CACHE[table.name] = polynomial(table)
        except ValueError:
            _CACHE[table.name] = None
    coeffs = _CACHE[table.name]
    return abs(horner(coeffs, z)) if coeffs is not None else abs(rational(table, z))


def _first_crossing(magnitude, direction, hi, step=1e-3):
    """Smallest s in (0, hi] with |R(direction*s)| > 1, refined by bisection; None when |R| <= 1 on the whole scan."""
    s, previous = step, 0.0
    while s <= hi + 1e-12:
        if magnitude(direction * s) > 1.0 + 1e-12:
            lo, up = previous, s
            for _ in range(60):
                mid = (lo + up) / 2
                lo, up = (mid, up) if magnitude(direction * mid) <= 1.0 + 1e-12 else (lo, mid)
            return (lo + up) / 2
        previous, s = s, s + step
    return None


def real_limit(table, hi=50.0):
    """Largest L with |R(-x)| <= 1 for 0 <= x <= L (None: no limit up to hi)."""
    return _first_crossing(lambda z: amplification(table, z), -1.0 + 0j, hi)


def _imaginary_polynomial(coeffs):
    """Exact coefficients {k: p_k} of |R(i*y)|^2 - 1 = sum p_k u^k with u = y^2, from the coefficients of a polynomial R."""
    re, im, out = {}, {}, {}
    for k, ck in enumerate(coeffs):
        (re if k % 2 == 0 else im)[k // 2] = ck * (-1) ** (k // 2)
    for i, a in re.items():
        for j, b in re.items():
            out[i + j] = out.get(i + j, 0) + a * b
    for i, a in im.items():
        for j, b in im.items():
            out[i + j + 1] = out.get(i + j + 1, 0) + a * b
    out[0] = out.get(0, 0) - 1
    return {k: v for k, v in out.items() if v != 0}


def imaginary_limit(table, hi=50.0):
    """Largest Y with |R(i*y)| <= 1 for 0 <= y <= Y: 0 when |R| > 1 for every small y > 0, None when there is no limit up to hi.

    Explicit tables use the exact polynomial |R(iy)|^2 - 1 in u = y^2 (its lowest term decides the sign near 0); implicit tables are scanned.
    """
    try:
        poly = _imaginary_polynomial(polynomial(table))
    except ValueError:
        found = _first_crossing(lambda z: amplification(table, z), 1j, hi, step=1e-3)
        return found
    if poly[min(poly)] > 0:
        return 0.0
    p = lambda u: sum(float(c) * u ** k for k, c in poly.items())
    u, step = 1e-4, 1e-4
    while math.sqrt(u) <= hi:
        if p(u) > 0:
            lo, up = u - step, u
            for _ in range(60):
                mid = (lo + up) / 2
                lo, up = (mid, up) if p(mid) <= 0 else (lo, mid)
            return math.sqrt((lo + up) / 2)
        u += step
    return None


def boundary(table, degrees=range(0, 361, 2), hi=12.0):
    """[(Re z, Im z)] where the ray from the origin at that angle first leaves |R| <= 1 (None entries are dropped).

    shortcut: only the part of the region reached along rays from the origin is drawn; lobes that do not touch it are missed.
    """
    pts = []
    for deg in degrees:
        direction = cmath.exp(1j * math.radians(deg))
        # small z with |R| <= 1 means the ray starts inside; skip angles where it does not
        if amplification(table, direction * 1e-3) > 1.0 + 1e-12:
            continue
        found = _first_crossing(lambda z: amplification(table, z), direction, hi, step=2e-3)
        if found is not None:
            pts.append((found * direction.real, found * direction.imag))
    return pts


def left_half_plane_maximum(table, extent=40.0, n=161):
    """Largest |R(z)| over an n x n grid with -extent <= Re z <= 0, -extent <= Im z <= extent (a check on a grid, not a proof)."""
    worst = 0.0
    for i in range(n):
        for j in range(n):
            z = complex(-extent * i / (n - 1), -extent + 2 * extent * j / (n - 1))
            worst = max(worst, amplification(table, z))
    return worst


def fixed_step_growth(table, lam, dt, steps, f=None):
    """|y| after `steps` steps of the stepper on y' = lam*y, y(0) = 1 (explicit tables only; uses rk.step)."""
    import rk
    y = 1.0
    for i in range(steps):
        y = rk.step(table, f or (lambda t, v: lam * v), i * dt, y, dt)
    return abs(y)
