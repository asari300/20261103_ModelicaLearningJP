"""Golden section search and Nelder-Mead written out, objective noise from a tolerance controlled solver (S127), stdlib only.

Objective functions are the sum of squares of the chapter 33 room (identify.sse_gc), the data are those of seed 33.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402
ident = idf.ident

PHI = (math.sqrt(5.0) - 1.0) / 2.0


class Counter:
    """Wraps an objective and counts the evaluations."""

    def __init__(self, f):
        self.f, self.n = f, 0

    def __call__(self, *x):
        self.n += 1
        return self.f(*x)


def golden_section(f, a, b, tol):
    """Minimum of a unimodal f on [a, b] until the bracket is shorter than tol.  Returns (x, f(x), evaluations)."""
    f = Counter(f)
    c, d = b - PHI * (b - a), a + PHI * (b - a)
    fc, fd = f(c), f(d)
    while b - a > tol:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - PHI * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + PHI * (b - a)
            fd = f(d)
    x, n = (a + b) / 2.0, f.n
    return x, f(x), n


def nelder_mead(f, x0, step, ftol=1e-12, xtol=1e-8, max_evals=2000):
    """Nelder-Mead simplex (reflection 1, expansion 2, contraction 1/2, shrink 1/2).  step: initial edge length per coordinate.
    Stops when the spread of the function values is below ftol and every vertex is within xtol (relative) of the best.
    Returns (x, f(x), evaluations, stopped_by)."""
    f = Counter(f)
    n = len(x0)
    pts = [list(x0)] + [[x0[j] + (step[j] if j == i else 0.0) for j in range(n)] for i in range(n)]
    vals = [f(*p) for p in pts]
    while f.n < max_evals:
        order = sorted(range(n + 1), key=lambda i: vals[i])
        pts, vals = [pts[i] for i in order], [vals[i] for i in order]
        small = all(abs(p[j] - pts[0][j]) <= xtol * (abs(pts[0][j]) + 1e-30) for p in pts[1:] for j in range(n))
        if abs(vals[-1] - vals[0]) <= ftol and small:
            return pts[0], vals[0], f.n, 'converged'
        centre = [sum(p[j] for p in pts[:-1]) / n for j in range(n)]
        refl = [centre[j] + (centre[j] - pts[-1][j]) for j in range(n)]
        fr = f(*refl)
        if fr < vals[0]:
            exp = [centre[j] + 2.0 * (centre[j] - pts[-1][j]) for j in range(n)]
            fe = f(*exp)
            pts[-1], vals[-1] = (exp, fe) if fe < fr else (refl, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = refl, fr
        else:
            if fr < vals[-1]:
                con = [centre[j] + 0.5 * (refl[j] - centre[j]) for j in range(n)]
            else:
                con = [centre[j] + 0.5 * (pts[-1][j] - centre[j]) for j in range(n)]
            fc = f(*con)
            if fc < min(fr, vals[-1]):
                pts[-1], vals[-1] = con, fc
            else:
                for i in range(1, n + 1):
                    pts[i] = [pts[0][j] + 0.5 * (pts[i][j] - pts[0][j]) for j in range(n)]
                    vals[i] = f(*pts[i])
    best = min(range(n + 1), key=lambda i: vals[i])
    return pts[best], vals[best], f.n, 'max_evals'


# --- the problems -----------------------------------------------------------------------------------------------

def data():
    ts = ident.sample_times()
    return ts, ident.measure(random.Random(ident.SEED))


def sse_of_c(ts, y, g=ident.G):
    """SSE as a function of C alone, G fixed at its true value (one variable)."""
    return lambda c: idf.sse_gc(ts, y, g, c)


def bimodal(x):
    """x^4 - 3x^2 + x: two local minima, near -1.30 and 1.13."""
    return x ** 4 - 3 * x * x + x


def rosenbrock(x, y):
    return (1 - x) ** 2 + 100 * (y - x * x) ** 2


# --- objective noise from a tolerance controlled solver ----------------------------------------------------------

def adaptive_response(ts, c, g, tol):
    """T(t) of C dT/dt = G (Tout - T) + Q at the sample times, by Heun's method with an Euler error estimate
    and a step size controller (step ratio 0.9*sqrt(tol/err), limited to 0.2 ... 5).  err is the largest |Heun - Euler|."""
    def f(temp):
        return (g * (ident.TOUT - temp) + ident.Q) / c
    out, t, temp, h = [], 0.0, ident.TOUT, 100.0
    for target in ts:
        while t < target - 1e-9:
            h = min(h, target - t)
            k1 = f(temp)
            k2 = f(temp + h * k1)
            err = abs(h * (k2 - k1) / 2.0)
            if err <= tol:
                temp += h * (k1 + k2) / 2.0
                t += h
            h *= min(5.0, max(0.2, 0.9 * math.sqrt(tol / max(err, 1e-300))))
        out.append(temp)
    return out


def noisy_objective(ts, y, tol, g=ident.G):
    """SSE of the data against the numerical response with tolerance tol, as a function of C."""
    def f(c):
        return sum((v - u) ** 2 for v, u in zip(y, adaptive_response(ts, c, g, tol)))
    return f


GRAD_TOLS = (1e-3, 1e-5, 1e-7, 1e-9)       # tolerance of the step size controller
GRAD_STEPS = (1e-4, 1e-6, 1e-8, 1e-10)     # relative step of the central difference
GRAD_C = 0.8e6


def gradient_errors(ts, y, tols=GRAD_TOLS, steps=GRAD_STEPS, c=GRAD_C):
    """Relative error of the central difference of d SSE / d ln C at C = c against the closed form objective
    (reference: the central difference of the closed form at h = 1e-5).  Returns ({tol or 'exact': [error per step]}, reference)."""
    exact = sse_of_c(ts, y)
    ref = (exact(c * (1 + 1e-5)) - exact(c * (1 - 1e-5))) / 2e-5
    out = {}
    for tol in ('exact',) + tuple(tols):
        f = exact if tol == 'exact' else noisy_objective(ts, y, tol)
        out[tol] = [abs((f(c * (1 + h)) - f(c * (1 - h))) / (2 * h) - ref) / abs(ref) for h in steps]
    return out, ref


def objective_noise(ts, y, tol, n=41, span=0.01, c0=986844.0):
    """Largest |SSE_numerical(C) - SSE_closed_form(C)| over n values of C within +-span of c0."""
    exact, num = sse_of_c(ts, y), noisy_objective(ts, y, tol)
    cs = [c0 * (1 + span * (2.0 * i / (n - 1) - 1.0)) for i in range(n)]
    return max(abs(num(c) - exact(c)) for c in cs)
