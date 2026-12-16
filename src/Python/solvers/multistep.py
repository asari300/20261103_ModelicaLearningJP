#!/usr/bin/env python3
"""Linear multistep methods (S128, L2-4), standard library only.

BDF.  The k-step backward differentiation formula is  sum_{j=1..k} (1/j) * nabla^j y_{n+1} = h f_{n+1}, nabla y_{n+1} = y_{n+1} - y_n.
Expanding the backward differences gives  sum_i alpha_i y_{n+1-i} = beta h f_{n+1}  with alpha_0 = 1; the coefficients are exact fractions.
The checks are made by computation: the formula is exact for every polynomial of degree <= k (order k), the roots of the characteristic
polynomial rho(zeta) = sum_i alpha_i zeta^(k-i) give zero stability, and the boundary locus z(theta) = sum_j (1/j) (1 - e^(-i theta))^j
bounds the region of absolute stability.  Nothing here proves a theorem; the page says which statements are computations on a grid.

Adams.  Adams-Bashforth (explicit) and Adams-Moulton (implicit) integrate the interpolation polynomial of f over [t_n, t_{n+1}];
the weights are exact integrals of Lagrange polynomials.  y_{n+1} = y_n + h * sum_j b_j f_{n+1-j}.

Roots of polynomials come from the Durand-Kerner iteration (no numpy).
"""
import cmath
import math
from fractions import Fraction as F
from math import comb


# --- coefficients --------------------------------------------------------------------------------------------------

def bdf(k):
    """(alphas [alpha_0 .. alpha_k] with alpha_0 = 1, beta) of BDF-k:  sum_i alpha_i y_{n+1-i} = beta * h * f_{n+1}."""
    a = [F(0)] * (k + 1)
    for j in range(1, k + 1):
        for i in range(j + 1):
            a[i] += F((-1) ** i * comb(j, i), j)
    return [x / a[0] for x in a], 1 / a[0]


def order_residuals(alphas, beta, upto):
    """For y = t^m with the nodes t_{n+1-i} = -i (h = 1, t_{n+1} = 0): sum_i alpha_i (-i)^m - beta * m * 0^(m-1).  Zero for m <= order."""
    out = []
    for m in range(upto + 1):
        s = sum(a * F(-i) ** m for i, a in enumerate(alphas))
        out.append(s - (beta if m == 1 else 0))
    return out


def order_of(alphas, beta, max_order=8):
    """Largest p with a zero residual for all m = 0..p."""
    res = order_residuals(alphas, beta, max_order)
    p = 0
    while p + 1 < len(res) and res[p + 1] == 0 and res[0] == 0:
        p += 1
    return p


def adams(kind, p):
    """Weights b_j of y_{n+1} = y_n + h * sum_j b_j f_{n+1-j}, as {j: b_j}.  'AB' of order p uses j = 1..p, 'AM' of order p uses j = 0..p-1.
    The weights are the exact integrals over [0, 1] (in units of h, t_n = 0) of the Lagrange polynomials through the nodes s = 1 - j."""
    js = list(range(1, p + 1)) if kind == 'AB' else list(range(0, p))
    nodes = {j: F(1 - j) for j in js}
    weights = {}
    for j in js:
        poly = [F(1)]                                  # coefficients, lowest degree first
        for m in js:
            if m != j:
                den = nodes[j] - nodes[m]
                poly = _mul(poly, [-nodes[m] / den, 1 / den])
        weights[j] = sum(c / (d + 1) for d, c in enumerate(poly))
    return weights


def _mul(p, q):
    out = [F(0)] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            out[i + j] += a * b
    return out


def adams_real_limit(kind, p):
    """The point where the boundary locus crosses the negative real axis, z = rho(-1) / sigma(-1)  (None when sigma(-1) = 0 or the point is not negative)."""
    w = adams(kind, p)
    s = max(w)                                        # number of steps in rho(zeta) = zeta^s - zeta^(s-1)
    rho = F(-1) ** s - F(-1) ** (s - 1)
    sigma = sum(b * F(-1) ** (s - j) for j, b in w.items())
    if sigma == 0:
        return None
    z = rho / sigma
    return z if z < 0 else None


# --- roots and stability -------------------------------------------------------------------------------------------

def roots(coeffs, iterations=500):
    """Roots of c0 x^n + c1 x^(n-1) + ... + cn (floats or fractions) by Durand-Kerner."""
    c = [complex(x) for x in coeffs]
    c = [x / c[0] for x in c]
    n = len(c) - 1
    if n == 0:
        return []
    z = [(0.4 + 0.9j) ** k for k in range(n)]
    for _ in range(iterations):
        moved = 0.0
        for i in range(n):
            p = 0j
            for a in c:
                p = p * z[i] + a
            q = 1 + 0j
            for j in range(n):
                if j != i:
                    q *= z[i] - z[j]
            d = p / q
            z[i] -= d
            moved = max(moved, abs(d))
        if moved < 1e-15:
            break
    return z


def zero_stability(k):
    """Largest modulus among the roots of rho(zeta) = sum_i alpha_i zeta^(k-i) other than the root zeta = 1."""
    alphas, _ = bdf(k)
    rs = roots(alphas)
    others = sorted(rs, key=lambda r: abs(r - 1))[1:]
    return max(abs(r) for r in others) if others else 0.0


def locus_point(k, theta):
    """z(theta) = sum_{j=1..k} (1/j) (1 - e^(-i theta))^j: the boundary of the region of absolute stability of BDF-k."""
    w = 1 - cmath.exp(-1j * theta)
    return sum(w ** j / j for j in range(1, k + 1))


def locus(k, n=720):
    return [locus_point(k, 2 * math.pi * i / n) for i in range(n + 1)]


def max_root_modulus(k, z):
    """Largest |zeta| of the stability polynomial of BDF-k at z:  sum_i alpha_i zeta^(k-i) - z * beta * zeta^k = 0."""
    alphas, beta = bdf(k)
    coeffs = [float(a) for a in alphas]
    coeffs[0] -= z * float(beta)
    return max(abs(r) for r in roots(coeffs))


def wedge_angle(k, n=36000):
    """The A(alpha) angle in degrees: the smallest angle between the negative real axis and a point of the locus with Re z < 0.
    (The wedge |arg(-z)| < alpha is inside the region when the locus does not enter it.)  None when the locus has no point with Re z < 0."""
    best = None
    for z in locus(k, n):
        if z.real < -1e-12:
            ang = math.degrees(math.atan2(abs(z.imag), -z.real))
            best = ang if best is None else min(best, ang)
    return best


def rc_exact(t):
    return 1.0 - math.exp(-t)


def bdf_run(k, dt, stop=5.0, ramp=False):
    """Largest |error| at the grid points of fixed-step BDF-k on y' = 1 - y (an implicit step is a linear equation: solved exactly).
    ramp=False: the k - 1 starting values come from the exact solution.  ramp=True: only y(0) is known; step n uses BDF of order min(n, k)."""
    steps = round(stop / dt)
    ys = [0.0] + ([rc_exact(i * dt) for i in range(1, k)] if not ramp else [])
    worst = 0.0
    for n in range(len(ys) - 1, steps):
        order = min(n + 1, k) if ramp else k
        a, b = bdf(order)
        a, b = [float(x) for x in a], float(b)
        rest = sum(a[i] * ys[n + 1 - i] for i in range(1, order + 1))
        ys.append((b * dt - rest) / (a[0] + b * dt))
    for i, y in enumerate(ys):
        worst = max(worst, abs(y - rc_exact(i * dt)))
    return worst
