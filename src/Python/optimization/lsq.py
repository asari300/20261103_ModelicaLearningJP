"""Least squares by normal equations, Householder QR and a one-sided Jacobi SVD, with a 90 digit reference (S138), stdlib only.

L2-1 compares the three ways to solve min |A x - b| on the matrices of L1-10 (the polynomial response surface of the chapter 36 room) and L1-3
(the Jacobian of the 1R1C identification).  The normal equations use identify.solve, the elimination of L1-3 and L1-10, unchanged.
The reference solution is the normal equations solved in 90 significant decimal digits (decimal module): the doubles of A and b are
converted exactly, so the reference is the exact least squares solution of the stored numbers up to about 1e-70.
"""
import math
import sys
from decimal import Decimal, getcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402

DIGITS = 90


def normal_equations(a, b):
    """(A^T A) x = A^T b by the Gaussian elimination of identify.solve (what L1-3 and L1-10 do)."""
    n = len(a[0])
    return idf.solve([[sum(r[p] * r[q] for r in a) for q in range(n)] for p in range(n)],
                     [sum(r[p] * y for r, y in zip(a, b)) for p in range(n)])


def householder_qr(a, b):
    """Least squares by Householder reflections: apply n reflections to [A | b], then back-substitute R x = (Q^T b)[:n].
    Returns x and the diagonal of R."""
    m, n = len(a), len(a[0])
    r = [list(row) + [y] for row, y in zip(a, b)]
    for k in range(n):
        norm = math.sqrt(sum(r[i][k] ** 2 for i in range(k, m)))
        alpha = -math.copysign(norm, r[k][k])
        v = [r[i][k] for i in range(k, m)]
        v[0] -= alpha
        vv = sum(x * x for x in v)
        if vv == 0.0:
            continue
        for c in range(k, n + 1):
            s = 2.0 * sum(v[i - k] * r[i][c] for i in range(k, m)) / vv
            for i in range(k, m):
                r[i][c] -= s * v[i - k]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (r[i][n] - sum(r[i][c] * x[c] for c in range(i + 1, n))) / r[i][i]
    return x, [r[i][i] for i in range(n)]


def jacobi_svd(a, tol=1e-15, sweeps=60):
    """One-sided Jacobi (Hestenes): rotate pairs of columns of A until they are orthogonal.
    Returns (s, u, v) with s sorted downward, u[j] the left singular vector and v[j] the right singular vector of s[j]."""
    m, n = len(a), len(a[0])
    cols = [[a[i][j] for i in range(m)] for j in range(n)]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _ in range(sweeps):
        rotated = 0
        for p in range(n - 1):
            for q in range(p + 1, n):
                cp, cq = cols[p], cols[q]
                alpha, beta = sum(x * x for x in cp), sum(x * x for x in cq)
                gamma = sum(x * y for x, y in zip(cp, cq))
                if gamma == 0.0 or abs(gamma) <= tol * math.sqrt(alpha * beta):
                    continue
                rotated += 1
                zeta = (beta - alpha) / (2.0 * gamma)
                t = math.copysign(1.0, zeta) / (abs(zeta) + math.sqrt(1.0 + zeta * zeta))
                c = 1.0 / math.sqrt(1.0 + t * t)
                s = c * t
                cols[p] = [c * x - s * y for x, y in zip(cp, cq)]
                cols[q] = [s * x + c * y for x, y in zip(cp, cq)]
                vp, vq = v[p], v[q]
                v[p] = [c * x - s * y for x, y in zip(vp, vq)]
                v[q] = [s * x + c * y for x, y in zip(vp, vq)]
        if rotated == 0:
            break
    sig = [math.sqrt(sum(x * x for x in col)) for col in cols]
    order = sorted(range(n), key=lambda j: -sig[j])
    return ([sig[j] for j in order],
            [[x / sig[j] if sig[j] > 0.0 else 0.0 for x in cols[j]] for j in order],
            [v[j] for j in order])


def svd_solve(a, b, rcond=1e-15, svd=None):
    """x = V S^+ U^T b; singular values below rcond * s_max are treated as zero (minimum norm solution)."""
    s, u, v = svd or jacobi_svd(a)
    x = [0.0] * len(a[0])
    for sj, uj, vj in zip(s, u, v):
        if sj <= rcond * s[0]:
            continue
        c = sum(p * q for p, q in zip(uj, b)) / sj
        for i in range(len(x)):
            x[i] += c * vj[i]
    return x


def condition(a, svd=None):
    s = (svd or jacobi_svd(a))[0]
    return s[0] / s[-1]


def tikhonov(a, b, lam):
    """min |A x - b|^2 + lam |x|^2 by Householder QR of the stacked matrix [A; sqrt(lam) I] (never forms A^T A)."""
    n = len(a[0])
    root = math.sqrt(lam)
    stacked = [list(r) for r in a] + [[root if i == j else 0.0 for j in range(n)] for i in range(n)]
    return householder_qr(stacked, list(b) + [0.0] * n)[0]


def reference(a, b):
    """The normal equations in 90 decimal digits.  Returns Decimal coefficients."""
    getcontext().prec = DIGITS
    am = [[Decimal(x) for x in row] for row in a]
    bm = [Decimal(y) for y in b]
    n = len(am[0])
    zero = Decimal(0)
    m = [[sum((r[p] * r[q] for r in am), zero) for q in range(n)] + [sum((r[p] * y for r, y in zip(am, bm)), zero)] for p in range(n)]
    for i in range(n):
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            for c in range(i, n + 1):
                m[r][c] -= f * m[i][c]
    x = [zero] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum((m[i][c] * x[c] for c in range(i + 1, n)), zero)) / m[i][i]
    return x


def relative_error(x, exact):
    """|x - exact| / |exact| (2-norm) for a float vector against a Decimal reference; inf for a non-finite x."""
    if any(not math.isfinite(v) for v in x):
        return math.inf
    num = sum((Decimal(v) - e) ** 2 for v, e in zip(x, exact))
    den = sum(e ** 2 for e in exact)
    return float((num / den).sqrt())


def solve_all(a, b):
    """Normal equations, QR and SVD solutions; a method that fails (singular matrix) gives None."""
    out = {}
    for name, fn in (('normal', normal_equations), ('qr', lambda p, q: householder_qr(p, q)[0]), ('svd', svd_solve)):
        try:
            out[name] = fn(a, b)
        except (ZeroDivisionError, OverflowError):
            out[name] = None
    return out


# --- the three experiments of L2-1 -------------------------------------------------------------------------------

import random  # noqa: E402

import doe  # noqa: E402
import surrogate as sg  # noqa: E402

ident = idf.ident
DEGREES_LHS = (1, 2, 3, 4)
DEGREES_GRID = (1, 2, 3, 4, 5, 6, 7, 8, 9)
GRID_SIDE = 10
WINDOWS = (1800, 3600, 7200, 14400, 21600)
RIDGE_LAMBDAS = (0.0, 1e-8, 1e-6, 1e-4, 1e-3, 1e-2, 1e-1, 1.0)
STEP_LAMBDAS = (1e-8, 1e-4, 1e-2, 1.0)
BIG = 1e10                          # a coefficient above this is garbage for these data (the true ones are below 1e3)


def polynomial_study():
    """Per design and degree: condition number of A (Jacobi SVD), and the relative error of the three solutions against the 90 digit reference.
    designs: the 16 Latin hypercube points of L1-10 (degrees 1-4) and a 10 x 10 midpoint grid of the same room function (degrees 1-9)."""
    pts, ys = sg.samples()
    grid = doe.midpoint_grid(GRID_SIDE)
    gys = [doe.energy_at(u) for u in grid]
    rows = []
    for design, p, y, degrees in (('lhs16', pts, ys, DEGREES_LHS), ('grid100', grid, gys, DEGREES_GRID)):
        for d in degrees:
            a = [sg.row(u, d) for u in p]
            svd = jacobi_svd(a)
            ref = reference(a, y)
            sol = solve_all(a, y)
            rows.append({'design': design, 'degree': d, 'coefficients': len(a[0]), 'cond': svd[0][0] / svd[0][-1],
                         **{k: relative_error(v, ref) if v is not None else math.inf for k, v in sol.items()}})
    return rows


def window_study(windows=WINDOWS):
    """The Jacobian of L1-3 (columns S_G and S_C of chapter 33 at the true values) for the data windows: singular values, the weak direction
    (right singular vector of the smaller one, components in ln G and ln C) and the distance between the normal equation step and the QR step."""
    ts = ident.sample_times()
    y = ident.measure(random.Random(ident.SEED))
    res = [v - ident.response(t) for t, v in zip(ts, y)]
    rows = []
    for w in windows:
        n = len([t for t in ts if t <= w])
        j = idf.jacobian(ts[:n], ident.G, ident.C)
        s, _, v = jacobi_svd(j)
        weak = v[1] if abs(v[1][0]) >= abs(v[1][1]) or v[1][0] > 0 else v[1]
        flip = -1.0 if weak[0] < 0 else 1.0
        xn, xq = normal_equations(j, res[:n]), householder_qr(j, res[:n])[0]
        rows.append({'window': w, 'points': n, 's1': s[0], 's2': s[1], 'cond': s[0] / s[1], 'weak_g': flip * weak[0], 'weak_c': flip * weak[1],
                     'normal_vs_qr': max(abs(a - b) for a, b in zip(xn, xq)) / max(abs(b) for b in xq)})
    return rows


def room3_jacobian(ts, q, g, c):
    """Columns q dT/dq, g dT/dg, c dT/dc of T = Tout + q/g (1 - exp(-t g/c)) at the sample times (all three scaled, in K)."""
    out = []
    for t in ts:
        x = t * g / c
        e = math.exp(-x)
        temp = q / g * (1.0 - e)
        out.append([temp, -temp + q / g * x * e, -q / g * x * e])
    return out


def rank_study(start_scale=0.8, start=(60.0, 1.6e6), lambdas=STEP_LAMBDAS):
    """(Q, G, C) fitted together: T depends only on Q/G and G/C, so the Jacobian has rank 2 and the null direction is the common scaling.
    One Gauss-Newton step from (start_scale Q, G0, C0) with the singular Jacobian: SVD (minimum norm), normal equations, QR and Tikhonov."""
    ts = ident.sample_times()
    y = ident.measure(random.Random(ident.SEED))
    theta = (start_scale * ident.Q, start[0], start[1])
    j = room3_jacobian(ts, *theta)
    res = [v - (ident.TOUT + theta[0] / theta[1] * (1.0 - math.exp(-t * theta[1] / theta[2]))) for t, v in zip(ts, y)]
    svd = jacobi_svd(j)
    null = svd[2][2]
    if null[0] < 0:
        null = [-x for x in null]

    def along(x):
        return sum(a * b for a, b in zip(x, null))

    def lin_res(x):
        return math.sqrt(sum((r - sum(a * b for a, b in zip(row, x))) ** 2 for row, r in zip(j, res)))

    minnorm = svd_solve(j, res, rcond=1e-12, svd=svd)
    rows = [{'method': 'svd_truncated', 'lam': 0.0, 'x': minnorm, 'null': along(minnorm), 'linres': lin_res(minnorm), 'ok': True}]
    for name, fn in (('normal', normal_equations), ('qr', lambda p, q: householder_qr(p, q)[0])):
        try:
            x = fn(j, res)
            rows.append({'method': name, 'lam': 0.0, 'x': x, 'null': along(x), 'linres': lin_res(x), 'ok': max(abs(v) for v in x) < BIG})
        except ZeroDivisionError:
            rows.append({'method': name, 'lam': 0.0, 'x': None, 'null': math.nan, 'linres': math.nan, 'ok': False})
    for lam in lambdas:
        x = tikhonov(j, res, lam)
        rows.append({'method': 'tikhonov', 'lam': lam, 'x': x, 'null': along(x), 'linres': lin_res(x), 'ok': True})
    return {'s': svd[0], 'null': null, 'rows': rows}


def ridge_study(degrees=(3, 4), lambdas=RIDGE_LAMBDAS):
    """Tikhonov on the response surface of L1-10 (16 points, raw monomials in the unit square): training and validation RMS (the 30 x 30 grid)."""
    pts, ys = sg.samples()
    vpts, vys = sg.validation()
    rows = []
    for d in degrees:
        a = [sg.row(u, d) for u in pts]
        for lam in lambdas:
            x = tikhonov(a, ys, lam) if lam > 0.0 else householder_qr(a, ys)[0]
            train = sg.rms([sum(c * v for c, v in zip(x, sg.row(u, d))) - y for u, y in zip(pts, ys)])
            valid = sg.rms([sum(c * v for c, v in zip(x, sg.row(u, d))) - y for u, y in zip(vpts, vys)])
            rows.append({'degree': d, 'lam': lam, 'train': train, 'valid': valid, 'norm': math.sqrt(sum(c * c for c in x))})
    return rows


if __name__ == '__main__':
    import surrogate as sg
    pts, ys = sg.samples()
    for d in (1, 2, 3, 4):
        a = [sg.row(u, d) for u in pts]
        ref = reference(a, ys)
        sol = solve_all(a, ys)
        print(d, len(a[0]), f'{condition(a):.2e}', {k: relative_error(v, ref) if v else None for k, v in sol.items()})
