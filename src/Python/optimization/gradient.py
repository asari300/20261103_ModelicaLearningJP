"""Steepest descent, Newton and BFGS written out on the chapter 33 sum of squares, finite difference gradients (S129), stdlib only.

The objective is identify.sse_gc of the seed 33 data in the variables u = ln G, v = ln C (L1-4: scaling first).
Every method counts the evaluations of the objective (calls of f) and of the gradient (calls of grad).
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402
import search as sr  # noqa: E402

ident = idf.ident
GTOL = 1e-6                       # stop when the largest |gradient component| [K^2] is below this


def data():
    return sr.data()


def sse_log(ts, y):
    """f(u, v) = SSE(exp u, exp v)."""
    return lambda u, v: idf.sse_gc(ts, y, math.exp(u), math.exp(v))


def grad_exact(ts, y):
    """Closed form gradient in (ln G, ln C): -2 J^T r with the chapter 33 sensitivities."""
    def grad(u, v):
        g, c = math.exp(u), math.exp(v)
        j = idf.jacobian(ts, g, c)
        res = [yy - ident.response(t, c, g) for t, yy in zip(ts, y)]
        return [-2.0 * sum(row[i] * r for row, r in zip(j, res)) for i in range(2)]
    return grad


def grad_fd(f, h, central=True):
    """Finite difference gradient of f(u, v) with the absolute step h in the log variables (2 or 4 evaluations)."""
    def grad(u, v):
        x = [u, v]
        out = []
        for i in range(2):
            def at(d):
                z = list(x)
                z[i] += d
                return f(*z)
            out.append((at(h) - at(-h)) / (2 * h) if central else (at(h) - f(*x)) / h)
        return out
    return grad


class Count:
    def __init__(self, fn):
        self.fn, self.n = fn, 0

    def __call__(self, *a):
        self.n += 1
        return self.fn(*a)


def backtrack(f, x, fx, g, d, step=1.0, c1=1e-4, shrink=0.5, limit=60):
    """Armijo backtracking: the largest step * shrink**k with f(x + s d) <= fx + c1 s g.d.  None when limit is reached."""
    slope = sum(gi * di for gi, di in zip(g, d))
    if slope >= 0:
        return None
    s = step
    for _ in range(limit):
        xn = [xi + s * di for xi, di in zip(x, d)]
        try:
            fn = f(*xn)
        except OverflowError:
            fn = math.inf
        if fn <= fx + c1 * s * slope:
            return s, xn, fn
        s *= shrink
    return None


def fd_hessian(grad, x, h=1e-5):
    """Central difference of the gradient: 4 gradient evaluations for 2 variables."""
    cols = []
    for i in range(2):
        a, b = list(x), list(x)
        a[i] += h
        b[i] -= h
        cols.append([(p - q) / (2 * h) for p, q in zip(grad(*a), grad(*b))])
    return [[cols[j][i] for j in range(2)] for i in range(2)]


def minimize(f, grad, x0, method, max_iter=1000, gtol=GTOL):
    """method: 'steepest', 'newton' (Hessian by finite differences of the gradient) or 'bfgs'.  Returns x, f(x), iterations, evaluations of f and grad, stopped_by."""
    f, grad = Count(f), Count(grad)
    x = list(x0)
    fx, g = f(*x), grad(*x)
    hinv = [[1.0, 0.0], [0.0, 1.0]]
    stopped = 'max_iter'
    it, last = 0, None
    trace = [max(abs(v) for v in g)]
    for it in range(1, max_iter + 1):
        if max(abs(v) for v in g) < gtol:
            stopped, it = 'converged', it - 1
            break
        if method == 'steepest':
            d = [-v for v in g]
            step = 1.0 / max(1.0, max(abs(v) for v in g)) if last is None else min(1.0, 2.0 * last)   # start from twice the last step
        elif method == 'newton':
            h = fd_hessian(grad, x)
            det = h[0][0] * h[1][1] - h[0][1] ** 2
            d = [-(h[1][1] * g[0] - h[0][1] * g[1]) / det, -(-h[0][1] * g[0] + h[0][0] * g[1]) / det]
            step = 1.0
            if sum(a * b for a, b in zip(d, g)) >= 0:
                d = [-v for v in g]            # not a descent direction: fall back to the gradient
        else:
            d = [-(hinv[0][0] * g[0] + hinv[0][1] * g[1]), -(hinv[1][0] * g[0] + hinv[1][1] * g[1])]
            step = 1.0 / max(1.0, max(abs(v) for v in g)) if it == 1 else 1.0
        found = backtrack(f, x, fx, g, d, step=step)
        if found is None:
            stopped = 'line search failed'
            it -= 1
            break
        s, xn, fn = found
        last = s
        gn = grad(*xn)
        if method == 'bfgs':
            sv = [a - b for a, b in zip(xn, x)]
            yv = [a - b for a, b in zip(gn, g)]
            sy = sum(a * b for a, b in zip(sv, yv))
            if sy > 1e-12:
                if it == 1:                       # scale the first matrix to the observed curvature
                    k = sy / sum(a * a for a in yv)
                    hinv = [[k, 0.0], [0.0, k]]
                rho = 1.0 / sy
                a = [[(1.0 if i == j else 0.0) - rho * sv[i] * yv[j] for j in range(2)] for i in range(2)]
                hy = [[sum(a[i][k] * hinv[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
                hinv = [[sum(hy[i][k] * a[j][k] for k in range(2)) + rho * sv[i] * sv[j] for j in range(2)] for i in range(2)]
        x, fx, g = xn, fn, gn
        trace.append(max(abs(v) for v in g))
    return {'x': x, 'f': fx, 'trace': trace, 'iterations': it, 'f_evals': f.n, 'g_evals': grad.n, 'stopped': stopped}


# --- the experiments of the page ----------------------------------------------------------------------------------

START_LOG = (math.log(60.0), math.log(1.6e6))        # L1-3 start (G, C) = (60, 1.6e6)
FAR_LOG = (math.log(50.0), math.log(2.0e6))          # the far start of L1-3, where plain Gauss-Newton diverges
FD_STEPS = (1e-4, 1e-6, 1e-8, 1e-10)                 # absolute step in the log variables (= relative step of the parameter)
FD_TOLS = (None, 1e-3, 1e-5)                         # None: closed form response; else the tolerance of the step size controller


def noisy_sse_log(ts, y, tol):
    """f(u, v) with the response from the tolerance controlled solver of L1-4 (adaptive_response)."""
    return lambda u, v: sum((yy - a) ** 2 for yy, a in zip(y, sr.adaptive_response(ts, math.exp(v), math.exp(u), tol)))


def compare_methods(ts, y):
    """Steepest descent, Newton and BFGS with the closed form gradient from the near and the far start; raw variables for contrast."""
    f, grad = sse_log(ts, y), grad_exact(ts, y)
    rows = []
    for name in ('steepest', 'newton', 'bfgs'):
        for start_name, x0 in (('near', START_LOG), ('far', FAR_LOG)):
            r = minimize(f, grad, x0, name)
            rows.append({'method': name, 'start': start_name, 'variables': 'log', **r})
    fr = lambda g, c: idf.sse_gc(ts, y, g, c)
    gr_raw = lambda g, c: [a / g for a in [grad(math.log(g), math.log(c))[0]]] + [grad(math.log(g), math.log(c))[1] / c]
    for name in ('steepest', 'bfgs'):
        r = minimize(fr, gr_raw, (60.0, 1.6e6), name, max_iter=300)
        rows.append({'method': name, 'start': 'near', 'variables': 'raw', **r})
    return rows


def fd_bfgs(ts, y, tol, h, max_iter=60):
    """BFGS with a central difference gradient of step h.  Evaluations of the objective are counted in total (line search + gradient)."""
    base = Count(sse_log(ts, y) if tol is None else noisy_sse_log(ts, y, tol))
    r = minimize(base, grad_fd(base, h), START_LOG, 'bfgs', max_iter=max_iter)
    r['evals'] = base.n
    return r


def levenberg_marquardt(ts, y, start=START_LOG, lam=1e-3, max_iter=200, gtol=GTOL):
    """Levenberg-Marquardt in (ln G, ln C): (J^T J + lam diag(J^T J)) step = J^T r; lam /= 3 after a step that lowers the SSE, lam *= 3 otherwise.
    Counts the accepted steps (iterations), the evaluations of the sum of squares and of the Jacobian."""
    f = Count(sse_log(ts, y))
    x = list(start)
    fx = f(*x)
    out = {'iterations': 0, 'g_evals': 0, 'stopped': 'max_iter'}
    for _ in range(max_iter):
        g, c = math.exp(x[0]), math.exp(x[1])
        j = idf.jacobian(ts, g, c)
        out['g_evals'] += 1
        res = [yy - ident.response(t, c, g) for t, yy in zip(ts, y)]
        a = idf.normal_matrix(j)
        b = [sum(row[i] * r for row, r in zip(j, res)) for i in range(2)]
        if max(abs(2.0 * v) for v in b) < gtol:
            out['stopped'] = 'converged'
            break
        while True:
            m = [[a[0][0] * (1 + lam), a[0][1]], [a[1][0], a[1][1] * (1 + lam)]]
            step = idf.solve(m, b)
            xn = [x[0] + step[0], x[1] + step[1]]
            try:
                fn = f(*xn)
            except OverflowError:
                fn = math.inf
            if fn < fx:
                x, fx, lam = xn, fn, lam / 3.0
                out['iterations'] += 1
                break
            lam *= 3.0
            if lam > 1e12:
                out['stopped'] = 'lambda too large'
                break
        if out['stopped'] != 'max_iter':
            break
    return {'x': x, 'f': fx, 'f_evals': f.n, **out}
