#!/usr/bin/env python3
"""Experiments of L2-5 (S128, X05): what an implicit step costs, standard library only.

The test problem is a chain of n nodes, the semi-discretised heat conduction of a wall (or one of the 1D heat-transfer examples of the book):

    u_i' = c (u_{i-1} - 2 u_i + u_{i+1}) - kappa u_i^3,    u_0 = 1 (hot side), u_{n+1} = 0,   c = alpha (n + 1)^2, alpha = 0.1.

With kappa = 0 the problem is linear and has an exact solution (sine modes), so the error of a run is measured.  With kappa > 0 the
Jacobian depends on u and one implicit step is a nonlinear equation; only the cost of solving it is measured (no accuracy claim).
The eigenvalues of the linear part are -4 c sin^2(k pi / (2 (n + 1))): the stiffness ratio is about (2 (n + 1) / pi)^2.

Cost is counted, not timed.  One "op" is a multiply-add or a division.  The vector updates of a step are not counted, for any method.
Dense LU without pivoting (the matrix I - gamma J of this problem is diagonally dominant) and the tridiagonal (Thomas) algorithm are
instrumented, so the counts are measured and the closed forms (n^3 - n)/3, n^2 and 2(n - 1), 3n - 2 are checked against them.
"""
import math

ALPHA = 0.1


def coupling(n):
    return ALPHA * (n + 1) ** 2


# --- instrumented linear algebra -------------------------------------------------------------------------------------

def dense_factor(a):
    """In-place LU without pivoting.  Returns (lu, ops)."""
    n, ops = len(a), 0
    lu = [row[:] for row in a]
    for k in range(n - 1):
        for i in range(k + 1, n):
            m = lu[i][k] / lu[k][k]
            ops += 1
            for j in range(k + 1, n):
                lu[i][j] -= m * lu[k][j]
                ops += 1
            lu[i][k] = m
    return lu, ops


def dense_solve(lu, b):
    """Returns (x, ops)."""
    n, ops, x = len(lu), 0, list(b)
    for i in range(n):
        for j in range(i):
            x[i] -= lu[i][j] * x[j]
            ops += 1
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n):
            x[i] -= lu[i][j] * x[j]
            ops += 1
        x[i] /= lu[i][i]
        ops += 1
    return x, ops


def tri_factor(lower, diag, upper):
    """Thomas algorithm, factor part: lower[i] multiplies u_{i-1} (lower[0] unused), upper[i] multiplies u_{i+1}.  Returns (mult, diag, ops)."""
    n, ops = len(diag), 0
    m, d = [0.0] * n, list(diag)
    for i in range(1, n):
        m[i] = lower[i] / d[i - 1]
        d[i] -= m[i] * upper[i - 1]
        ops += 2
    return m, d, ops


def tri_solve(m, d, upper, b):
    """Returns (x, ops)."""
    n, ops, x = len(d), 0, list(b)
    for i in range(1, n):
        x[i] -= m[i] * x[i - 1]
        ops += 1
    x[n - 1] /= d[n - 1]
    ops += 1
    for i in range(n - 2, -1, -1):
        x[i] = (x[i] - upper[i] * x[i + 1]) / d[i]
        ops += 2
    return x, ops


def dense_factor_ops(n):
    return (n ** 3 - n) // 3


def dense_solve_ops(n):
    return n * n


def tri_factor_ops(n):
    return 2 * (n - 1)


def tri_solve_ops(n):
    return 3 * n - 2


# --- the chain -------------------------------------------------------------------------------------------------------

def chain_f(u, c, kappa=0.0):
    n = len(u)
    return [c * ((1.0 if i == 0 else u[i - 1]) - 2 * u[i] + (u[i + 1] if i + 1 < n else 0.0)) - kappa * u[i] ** 3 for i in range(n)]


def chain_jac_bands(u, c, kappa=0.0):
    """Analytic Jacobian of chain_f as (lower, diag, upper)."""
    n = len(u)
    return [c] * n, [-2 * c - 3 * kappa * u[i] ** 2 for i in range(n)], [c] * n


def dense_from_bands(lower, diag, upper):
    n = len(diag)
    a = [[0.0] * n for _ in range(n)]
    for i in range(n):
        a[i][i] = diag[i]
        if i > 0:
            a[i][i - 1] = lower[i]
        if i + 1 < n:
            a[i][i + 1] = upper[i]
    return a


def chain_exact(n, t):
    """Exact solution of the linear chain (kappa = 0), u(0) = 0, by the sine modes."""
    c = coupling(n)
    steady = [1.0 - (i + 1) / (n + 1) for i in range(n)]
    out = steady[:]
    for k in range(1, n + 1):
        s = [math.sin(k * math.pi * (i + 1) / (n + 1)) for i in range(n)]
        a = (2.0 / (n + 1)) * sum(-steady[i] * s[i] for i in range(n))
        lam = -4 * c * math.sin(k * math.pi / (2 * (n + 1))) ** 2
        e = math.exp(lam * t)
        for i in range(n):
            out[i] += a * e * s[i]
    return out


def eigenvalue_range(n):
    c = coupling(n)
    return -4 * c * math.sin(math.pi / (2 * (n + 1))) ** 2, -4 * c * math.sin(n * math.pi / (2 * (n + 1))) ** 2


# --- explicit and implicit runs on the linear chain ------------------------------------------------------------------

def rk4_run(n, steps, t_end):
    """Fixed-step RK4.  Returns (max error at t_end or None if it blew up, f evaluations)."""
    c, h = coupling(n), t_end / steps
    u = [0.0] * n
    evals = 0
    for _ in range(steps):
        k1 = chain_f(u, c)
        k2 = chain_f([x + h / 2 * k for x, k in zip(u, k1)], c)
        k3 = chain_f([x + h / 2 * k for x, k in zip(u, k2)], c)
        k4 = chain_f([x + h * k for x, k in zip(u, k3)], c)
        evals += 4
        u = [x + h / 6 * (a + 2 * b + 2 * d + e) for x, a, b, d, e in zip(u, k1, k2, k3, k4)]
        if max(abs(x) for x in u) > 1e6:
            return None, evals
    ref = chain_exact(n, t_end)
    return max(abs(a - b) for a, b in zip(u, ref)), evals


def implicit_run(n, steps, t_end, method, sparse):
    """Fixed-step backward Euler ('be') or BDF2 ('bdf2', the first step is a backward Euler step) on the linear chain.
    Each step solves G(y) = y - rhs - gamma f(y) = 0 by Newton with the Jacobian of the first step kept (exact here: the problem is linear),
    so a step costs 2 evaluations of f (the residual before and after the update) and one solve.
    Returns dict: error, f evaluations, factorizations, solves, ops of the linear algebra."""
    c, h = coupling(n), t_end / steps
    u_prev, u = None, [0.0] * n
    factors, ops, evals, solves = {}, 0, 0, 0
    for step in range(steps):
        order2 = method == 'bdf2' and step > 0
        gamma = 2.0 * h / 3.0 if order2 else h
        rhs = [(4.0 * a - b) / 3.0 for a, b in zip(u, u_prev)] if order2 else list(u)
        if gamma not in factors:
            lower, diag, upper = chain_jac_bands([0.0] * n, c)
            lower, diag, upper = [-gamma * x for x in lower], [1.0 - gamma * x for x in diag], [-gamma * x for x in upper]
            if sparse:
                m, d, o = tri_factor(lower, diag, upper)
                factors[gamma] = (m, d, upper)
            else:
                lu, o = dense_factor(dense_from_bands(lower, diag, upper))
                factors[gamma] = lu
            ops += o
        y = list(u)
        for _ in range(5):
            f = chain_f(y, c)
            evals += 1
            g = [yi - ri - gamma * fi for yi, ri, fi in zip(y, rhs, f)]
            if max(abs(x) for x in g) < 1e-13:
                break
            if sparse:
                dy, o = tri_solve(*factors[gamma][:2], factors[gamma][2], g)
            else:
                dy, o = dense_solve(factors[gamma], g)
            ops += o
            solves += 1
            y = [yi - di for yi, di in zip(y, dy)]
        u_prev, u = u, y
    ref = chain_exact(n, t_end)
    return {'error': max(abs(a - b) for a, b in zip(u, ref)), 'f_evals': evals, 'factorizations': len(factors), 'solves': solves, 'ops': ops}


STEP_LIST = tuple(sorted({round(10 * 1.25 ** k) for k in range(0, 45)}))


def cheapest_explicit(n, t_end, target):
    for steps in STEP_LIST:
        err, evals = rk4_run(n, steps, t_end)
        if err is not None and err <= target:
            return steps, err, evals
    raise ValueError('target not reached')


def cheapest_implicit(n, t_end, target, method, sparse):
    for steps in STEP_LIST:
        r = implicit_run(n, steps, t_end, method, sparse)
        if r['error'] <= target:
            return steps, r
    raise ValueError('target not reached')


# --- one implicit step of the nonlinear chain: Newton, simplified Newton, finite-difference Jacobians ----------------

def fd_jacobian_dense(f, y, eps_rel=math.sqrt(2.220446049250313e-16)):
    """Forward difference, one column per evaluation of f: returns (matrix as rows, evaluations)."""
    n, base, cols = len(y), f(y), []
    for j in range(n):
        d = eps_rel * max(1.0, abs(y[j]))
        yp = list(y)
        yp[j] += d
        fp = f(yp)
        cols.append([(a - b) / d for a, b in zip(fp, base)])
    return [[cols[j][i] for j in range(n)] for i in range(n)], n


def fd_jacobian_tridiagonal(f, y, eps_rel=math.sqrt(2.220446049250313e-16)):
    """Columns j, j+3, j+6, ... do not share a row of a tridiagonal matrix, so they are perturbed together: 3 evaluations of f for any n
    (the idea of the grouping of Curtis, Powell and Reid for sparse Jacobians).  Returns (lower, diag, upper, evaluations)."""
    n, base = len(y), f(y)
    lower, diag, upper = [0.0] * n, [0.0] * n, [0.0] * n
    for color in range(3):
        d = [eps_rel * max(1.0, abs(y[j])) if j % 3 == color else 0.0 for j in range(n)]
        fp = f([a + b for a, b in zip(y, d)])
        for j in range(color, n, 3):
            for i in (j - 1, j, j + 1):
                if 0 <= i < n:
                    val = (fp[i] - base[i]) / d[j]
                    if i == j:
                        diag[i] = val
                    elif i == j - 1:
                        upper[i] = val
                    else:
                        lower[i] = val
    return lower, diag, upper, 3


def newton_step_histories(n=20, h=0.05, kappa=50.0, tol=1e-12, max_iter=60):
    """One backward Euler step of the nonlinear chain from the straight-line profile.
    Returns {name: {'residuals': [...], 'iterations': k, 'f_evals': ..., 'jacobian_builds': ..., 'factorizations': ...}} for
    'newton' (analytic Jacobian every iteration), 'simplified' (analytic Jacobian of the starting point only) and
    'newton_fd' (tridiagonal finite-difference Jacobian every iteration), plus the converged solution under 'solution'."""
    c = coupling(n)
    u0 = [1.0 - (i + 1) / (n + 1) for i in range(n)]
    f = lambda y: chain_f(y, c, kappa)

    def residual(y):
        return [yi - ui - h * fi for yi, ui, fi in zip(y, u0, f(y))]

    def band(lower, diag, upper):
        return [-h * x for x in lower], [1.0 - h * x for x in diag], [-h * x for x in upper]

    out = {}
    for name in ('newton', 'simplified', 'newton_fd'):
        y, res, f_evals, builds, facs = list(u0), [], 0, 0, 0
        frozen = None
        for _ in range(max_iter):
            g = residual(y)
            f_evals += 1
            res.append(max(abs(x) for x in g))
            if res[-1] < tol:
                break
            if name == 'simplified' and frozen is not None:
                m, d, upper = frozen
            else:
                if name == 'newton_fd':
                    lower, diag, upper, extra = fd_jacobian_tridiagonal(f, y)
                    f_evals += extra + 1
                else:
                    lower, diag, upper = chain_jac_bands(y, c, kappa)
                builds += 1
                lower, diag, upper = band(lower, diag, upper)
                m, d, _ = tri_factor(lower, diag, upper)
                facs += 1
                frozen = (m, d, upper)
            dy, _ = tri_solve(m, d, upper, g)
            y = [yi - di for yi, di in zip(y, dy)]
        out[name] = {'residuals': res, 'iterations': len(res) - 1, 'f_evals': f_evals, 'jacobian_builds': builds, 'factorizations': facs}
        out.setdefault('solution', y)
    return out


def jacobian_difference(n=20, kappa=50.0):
    """Largest entry difference between the finite-difference Jacobians and the analytic one, relative to the largest entry, at the
    straight-line profile; and the evaluations of f the finite-difference versions need."""
    c = coupling(n)
    y = [1.0 - (i + 1) / (n + 1) for i in range(n)]
    f = lambda v: chain_f(v, c, kappa)
    lower, diag, upper = chain_jac_bands(y, c, kappa)
    exact = dense_from_bands(lower, diag, upper)
    dense, evals_dense = fd_jacobian_dense(f, y)
    fl, fd_, fu, evals_color = fd_jacobian_tridiagonal(f, y)
    colored = dense_from_bands(fl, fd_, fu)
    scale = max(abs(x) for row in exact for x in row)
    return {'dense_error': max(abs(dense[i][j] - exact[i][j]) for i in range(n) for j in range(n)) / scale,
            'colored_error': max(abs(colored[i][j] - exact[i][j]) for i in range(n) for j in range(n)) / scale,
            'dense_evals': evals_dense, 'colored_evals': evals_color}


def matrix_free_product(n=20, kappa=50.0):
    """Relative difference between J v computed by (f(y + eps v) - f(y)) / eps and by the analytic tridiagonal J (no matrix is formed)."""
    c = coupling(n)
    y = [1.0 - (i + 1) / (n + 1) for i in range(n)]
    v = [math.sin(3.0 * (i + 1)) for i in range(n)]
    f = lambda w: chain_f(w, c, kappa)
    eps = math.sqrt(2.220446049250313e-16) / max(math.sqrt(sum(x * x for x in v)), 1e-300)
    fp, f0 = f([a + eps * b for a, b in zip(y, v)]), f(y)
    approx = [(a - b) / eps for a, b in zip(fp, f0)]
    lower, diag, upper = chain_jac_bands(y, c, kappa)
    exact = [diag[i] * v[i] + (lower[i] * v[i - 1] if i > 0 else 0.0) + (upper[i] * v[i + 1] if i + 1 < n else 0.0) for i in range(n)]
    return max(abs(a - b) for a, b in zip(approx, exact)) / max(abs(x) for x in exact)
