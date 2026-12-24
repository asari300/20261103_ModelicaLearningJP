#!/usr/bin/env python3
"""Experiments of L3-7 (S139): the master algorithm of a co-simulation, standard library only.

The system is the one of chapter 25: a room (C1) and a wall mass (C2) joined by a conductance G,

    C1 dT1/dt = G (T2 - T1),    C2 dT2/dt = G (T1 - T2),

with the exact solution  d = T1 - T2 = d0 exp(-lam t),  lam = G (1/C1 + 1/C2),  and C1 T1 + C2 T2 constant.
It is cut into two "subsystems", each with one state and one input (the other temperature).  A subsystem integrates
exactly over one communication step for an input that is held or linear in time (so the only error is the coupling),
or takes one explicit Euler step (the part has its own solver).  This is this module's own Python, not an FMU:
no FMU, preCICE, FMPy or OMSimulator runs here.

E1  explicit coupling, error against the communication step H: Jacobi and Gauss-Seidel, input held (order 0) or extrapolated/interpolated linearly.
E2  stability: the largest lam*H for which the explicit coupling does not blow up, from the spectral radius of the one-step map.
E3  implicit coupling (iterate each step from a saved state until the end-of-step inputs stop changing): error and number of iterations.
E4  an algebraic loop (chapter 25): plain fixed point, constant relaxation and an Aitken-style relaxation, iterations to 1e-9.
E5  a variable communication step by step doubling (a saved state, one step of H against two of H/2), against fixed steps at the same cost.
Page numbers come from fig_solver_cosim.py, which writes these results to data/solver-cosim/.  tests/test_solver_cosim.py checks them.
"""
import functools
import math

C1, C2, G = 1.0e6, 4.0e6, 100.0        # J/K, J/K, W/K: the values of chapter 25 (tests/test_solver_cosim.py compares them with fig_cosim_step.py)
T1_0, T2_0 = 17.0, 5.0                  # degC
T_END = 16000.0                         # s, two time constants of the coupling
SCHEMES = ('jacobi-hold', 'gs-hold', 'jacobi-linear', 'gs-linear')
H_LIST = (4000.0, 2000.0, 1000.0, 500.0, 250.0)
RATIOS = (1.0, 4.0, 16.0, 100.0)        # C2 / C1 of the stability scan
H_CAP = 20.0                            # lam*H up to which a scheme is scanned; above it exp(-a) is below the 1e-9 margin of the stability test


def lam(c1=C1, c2=C2):
    return G * (1.0 / c1 + 1.0 / c2)


def exact(t, c1=C1, c2=C2):
    mean = (c1 * T1_0 + c2 * T2_0) / (c1 + c2)
    d = (T1_0 - T2_0) * math.exp(-lam(c1, c2) * t)
    return mean + c2 / (c1 + c2) * d, mean - c1 / (c1 + c2) * d


def advance(t_self, c, u0, u1, h):
    """Exact solution of c dT/dt = G (u(t) - T) over h, with u linear from u0 to u1 (u0 == u1 is a held input)."""
    tau, s = c / G, (u1 - u0) / h
    return u0 + s * h - s * tau + (t_self - u0 + s * tau) * math.exp(-h / tau)


def euler(t_self, c, u, h):
    return t_self + h * G / c * (u - t_self)


def explicit_step(scheme, state, h, c1=C1, c2=C2, first=False):
    """state = (T1, T2, T1 one step earlier, T2 one step earlier); return the state after one communication step."""
    a, b, pa, pb = state
    ea, eb = (b, a) if first else (2 * b - pb, 2 * a - pa)       # linear extrapolation of the inputs from the last two points
    if scheme == 'jacobi-hold':
        na, nb = advance(a, c1, b, b, h), advance(b, c2, a, a, h)
    elif scheme == 'gs-hold':                                      # A first on the old T2, B on the new T1 held
        na = advance(a, c1, b, b, h)
        nb = advance(b, c2, na, na, h)
    elif scheme == 'jacobi-linear':
        na, nb = advance(a, c1, b, ea, h), advance(b, c2, a, eb, h)
    elif scheme == 'gs-linear':                                    # A on the extrapolated T2, B on T1 interpolated between a and na
        na = advance(a, c1, b, ea, h)
        nb = advance(b, c2, a, na, h)
    elif scheme == 'jacobi-euler':                                 # each part takes one Euler step on the held input
        na, nb = euler(a, c1, b, h), euler(b, c2, a, h)
    elif scheme == 'gs-euler':
        na = euler(a, c1, b, h)
        nb = euler(b, c2, na, h)
    else:
        raise ValueError(scheme)
    return na, nb, a, b


def run_explicit(scheme, n, t_end=T_END):
    """Max error over the communication points of n equal steps."""
    h = t_end / n
    state, worst = (T1_0, T2_0, T1_0, T2_0), 0.0
    for k in range(1, n + 1):
        state = explicit_step(scheme, state, h, first=(k == 1))
        e1, e2 = exact(k * h)
        worst = max(worst, abs(state[0] - e1), abs(state[1] - e2))
    return worst


def explicit_table():
    """[(H, steps, {scheme: max error})] and the order of each scheme from the last two (H = 500 and 250)."""
    rows = []
    for h in H_LIST:
        n = round(T_END / h)
        rows.append((h, n, {s: run_explicit(s, n) for s in SCHEMES}))
    order = {s: math.log2(rows[-2][2][s] / rows[-1][2][s]) for s in SCHEMES}
    return rows, order


def run_implicit(mode, h, tol=1e-9, t_end=T_END, cap=2000):
    """Each step is repeated from the saved state; the end-of-step inputs are updated from the last pass.
    Returns (max error over the communication points, mean passes per step, max passes).  Input of each part: linear from the start value to the end guess."""
    n = round(t_end / h)
    a, b = T1_0, T2_0
    worst, total, longest = 0.0, 0, 0
    for k in range(1, n + 1):
        guess_a, guess_b = b, a                                    # end values of T2 seen by A and of T1 seen by B: start by holding
        for passes in range(1, cap + 1):
            na = advance(a, C1, b, guess_a, h)
            nb = advance(b, C2, a, na if mode == 'gs' else guess_b, h)
            change = max(abs(nb - guess_a), abs(na - guess_b))
            guess_a, guess_b = nb, na
            if change < tol:
                break
        else:
            raise AssertionError('no convergence')
        total, longest = total + passes, max(longest, passes)
        a, b = na, nb
        e1, e2 = exact(k * h)
        worst = max(worst, abs(a - e1), abs(b - e2))
    return worst, total / n, longest


def spectral_radius(matrix, squarings=30):
    """rho = lim ||M^k||^(1/k) by repeated squaring (the matrix is rescaled each time, the scale is kept in a logarithm)."""
    m = [row[:] for row in matrix]
    log_scale, power = 0.0, 1
    for _ in range(squarings):
        m = [[sum(m[i][k] * m[k][j] for k in range(len(m))) for j in range(len(m))] for i in range(len(m))]
        top = max(abs(x) for row in m for x in row)
        if top == 0.0:
            return 0.0
        m = [[x / top for x in row] for row in m]
        log_scale = 2 * log_scale + math.log(top)
        power *= 2
    return math.exp(log_scale / power)


def step_matrix(scheme, h, c1, c2):
    """The one-step map on the temperature differences y = (T1 - T2, T1' - T2, T2' - T2) (primes: one step earlier).
    Every scheme is unchanged by adding a constant to all temperatures, so the eigenvalue 1 of the constant mode drops out."""
    cols = []
    for i in range(3):
        y = [0.0] * 3
        y[i] = 1.0
        na, nb, a, b = explicit_step(scheme, (y[0], 0.0, y[1], y[2]), h, c1, c2)
        cols.append((na - nb, a - nb, b - nb))
    return [[cols[j][i] for j in range(3)] for i in range(3)]


@functools.lru_cache(maxsize=None)
def stability_limit(scheme, ratio):
    """Smallest lam*H at which the spectral radius reaches 1 (None when it is still below 1 up to H_CAP).
    The scan also finds a narrow unstable window that closes again (Gauss-Seidel with Euler parts, ratio 5.9: 3.66 to 4.41, stable again up to 8.07)."""
    c1, c2 = C1, ratio * C1
    unit = lam(c1, c2)
    return _limit(lambda x: spectral_radius(step_matrix(scheme, x / unit, c1, c2)) < 1.0 - 1e-9)


SCAN_GROWTH = 1.03       # shortcut: an unstable window narrower than about 3 % of its position is missed; make it smaller when a limit looks too large
SCAN_START = 0.05        # below this lam*H every scheme here is stable (checked at 1e-3 only): the limits found are 2 and more


def _limit(stable):
    lo, hi = 1e-3, 1e-3
    if stable(hi):
        hi = SCAN_START
    while stable(hi):
        if hi >= H_CAP:
            return None
        lo, hi = hi, min(hi * SCAN_GROWTH, H_CAP)
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if stable(mid) else (lo, mid)
    return lo


def analytic_limit(scheme, ratio):
    """lam*H at which the factor of d reaches magnitude 1, for parts that take an Euler step (None: no finite limit found by a scan to H_CAP)."""
    r = ratio
    factor = {'jacobi-euler': lambda x: 1.0 - x, 'gs-euler': lambda x: (1.0 - x * r / (1 + r)) * (1.0 - x / (1 + r))}[scheme]   # a1 = x r/(1+r), a2 = x/(1+r)
    x, step = 1e-4, 1e-4
    while abs(factor(x)) < 1.0:
        x += step
        if x > H_CAP:
            return None
    return x


def run_loop(g_rs, method, omega=0.25, tol=1e-9, cap=60):
    """Chapter 25's algebraic loop q = G (T1 - Ts), Ts = T2 + Rs q, iterated from q = 0.  Returns the number of passes to a relative error
    below tol, or None when it does not get there within cap passes."""
    rs = g_rs / G
    q_true = G * (T1_0 - T2_0) / (1.0 + g_rs)
    q, w, previous = 0.0, omega, None
    for k in range(cap):
        if abs(q - q_true) <= tol * abs(q_true):
            return k
        r = G * (T1_0 - (T2_0 + rs * q)) - q                       # residual H(q) - q of the fixed point
        if method == 'plain':
            q += r
        elif method == 'relaxed':
            q += omega * r
        elif method == 'aitken':
            if previous is not None:
                w = -w * previous / (r - previous)                  # secant update of the relaxation factor
            q += w * r
            previous = r
        else:
            raise ValueError(method)
    return None


def variable_step(tol, h0=250.0, t_end=T_END):
    """Gauss-Seidel, input held, step doubling: save the state, take one step of H, restore, take two of H/2, compare."""
    t, a, b, h = 0.0, T1_0, T2_0, h0
    accepted = rejected = 0
    worst, biggest = 0.0, 0.0
    while t < t_end - 1e-9:
        h = min(h, t_end - t)
        one = explicit_step('gs-hold', (a, b, a, b), h)[:2]
        half = explicit_step('gs-hold', (a, b, a, b), h / 2)
        two = explicit_step('gs-hold', half, h / 2)[:2]
        err = max(abs(one[0] - two[0]), abs(one[1] - two[1]))
        if err <= tol:
            a, b = two
            t += h
            accepted += 1
            biggest = max(biggest, h)
            e1, e2 = exact(t)
            worst = max(worst, abs(a - e1), abs(b - e2))
        else:
            rejected += 1
        h *= min(5.0, max(0.2, 0.9 * math.sqrt(tol / max(err, 1e-300))))     # local error of the half steps is O(H^2) for an order-1 scheme
    evaluations = 3 * (accepted + rejected)                        # one pass = one step of H and two of H/2
    return accepted, rejected, evaluations, worst, biggest
