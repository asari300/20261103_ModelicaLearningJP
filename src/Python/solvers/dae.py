#!/usr/bin/env python3
"""Experiments of L2-6 and L2-7 (S132, X09 and X11): index reduction by structure, drift of the constraint, an index-3 system integrated as it is.
Standard library only.

E1  Structural analysis in the style of Pantelides' algorithm, as this textbook implements it (not a reproduction of the 1988 paper, which was not read):
    equations are lists of the variables they contain, a derivative is a variable of its own, (name, k) = k-th time derivative.  Only the highest
    derivative of each name that occurs in the system can be matched to an equation (the lower ones are known from integration).  Each equation is
    matched to one such variable by augmenting paths (bipartite matching).  If no augmenting path exists for an equation k, every equation and variable
    visited on the way is marked; every marked equation is differentiated, every variable of a marked equation gets its derivative, the matching of a
    marked variable v moves to v', and the search restarts from the differentiated k.
E2  The Cartesian pendulum  x' = vx, y' = vy, vx' = -lam x, vy' = -lam y - g, 0 = x^2 + y^2 - L^2  (index 3), reduced to index 1 by differentiating
    the constraint twice and integrating the four-state ODE with fixed-step RK4.  The constraint residual is measured, without and with Baumgarte
    stabilization  g'' + 2 a g' + b^2 g = 0  in place of  g'' = 0.
E3  The same pendulum, index 3 as it stands, with backward Euler and Newton on the five unknowns (x, y, vx, vy, lam):  the condition number of the Newton
    matrix against the step size, the error of x and lam against a reference, and the first-step multiplier for an inconsistent start.
Page numbers come from fig_solvers.py, which writes these results to data/solvers/.  tests/test_solver_experiments.py checks them.
"""
import math

G, L = 9.81, 1.0                                   # gravity [m/s^2], pendulum length [m]; unit mass
ANGLE0 = math.radians(30.0)                        # released at rest 30 degrees from the downward vertical
START = (L * math.sin(ANGLE0), -L * math.cos(ANGLE0), 0.0, 0.0)
ALPHA = BETA = 5.0                                 # Baumgarte parameters [1/s]: the residual obeys g'' + 2 a g' + b^2 g = 0 (critically damped, e^(-5 t))
DRIFT_STEPS, DRIFT_T_END = (0.1, 0.05, 0.025, 0.0125), 40.0
DRIFT_WINDOWS = ((0.0, 10.0), (10.0, 20.0), (20.0, 40.0))     # the largest |g| is taken in each window (t_lo, t_hi]
TRACE_STEP = 0.05                                                # the figure uses this step; the trace is sampled every 0.2 s
IDX3_T_END = 1.0
IDX3_STEPS = (0.02, 0.01, 0.005, 0.0025, 0.00125)
REFERENCE_STEP = 1e-4


# --- E1: structure -------------------------------------------------------------------------------------------------

EXAMPLES = {
    # 05 chapter: der(x) = -x + z; 0 = x + z - 1
    'chapter05': [('der(x) = -x + z', [('x', 1), ('z', 0), ('x', 0)]), ('0 = x + z - 1', [('z', 0), ('x', 0)])],
    # L1-2: two capacitors in parallel, driven by a current source i(t) (a given function of time, so it is not a variable)
    'capacitors': [('C1 der(v1) = i1', [('v1', 1), ('i1', 0)]), ('C2 der(v2) = i2', [('v2', 1), ('i2', 0)]),
                   ('0 = v1 - v2', [('v1', 0), ('v2', 0)]), ('0 = i1 + i2 - i', [('i1', 0), ('i2', 0)])],
    # Cartesian pendulum (m = 1): x' = vx, y' = vy, vx' = -lam x, vy' = -lam y - g, 0 = x^2 + y^2 - L^2
    'pendulum': [('der(x) = vx', [('x', 1), ('vx', 0)]), ('der(y) = vy', [('y', 1), ('vy', 0)]),
                 ('der(vx) = -lam x', [('vx', 1), ('lam', 0), ('x', 0)]), ('der(vy) = -lam y - g', [('vy', 1), ('lam', 0), ('y', 0)]),
                 ('0 = x^2 + y^2 - L^2', [('x', 0), ('y', 0)])],
}


def analyse(equations):
    """Returns dict: equations [(label E1.. with a prime per differentiation, differentiations, incidence, matched variable or None)], variables, max_diff, index, dof, unmatched."""
    eqs = [{'name': n, 'inc': list(inc), 'diff': 0, 'label': f'E{i + 1}'} for i, (n, inc) in enumerate(equations)]
    variables = {v for e in eqs for v in e['inc']}
    match = {}                                                       # variable -> equation index

    def candidates(i):
        return [v for v in eqs[i]['inc'] if (v[0], v[1] + 1) not in variables]

    def assign(k, seen_e, seen_v):
        seen_e.add(k)
        for v in candidates(k):
            if v in seen_v:
                continue
            seen_v.add(v)
            if v not in match or (match[v] not in seen_e and assign(match[v], seen_e, seen_v)):
                match[v] = k
                return True
        return False

    for start in range(len(equations)):
        k = start
        while not assign(k, seen_e := set(), seen_v := set()):
            marked_e, marked_v = sorted(seen_e), sorted(seen_v)
            new_of = {}
            for e in marked_e:                                       # d/dt of an equation contains the derivative of every variable, and the variable itself
                inc = [(n, o + 1) for n, o in eqs[e]['inc']] + [v for v in eqs[e]['inc']]
                eqs.append({'name': f"d/dt[{eqs[e]['name']}]", 'inc': list(dict.fromkeys(inc)), 'diff': eqs[e]['diff'] + 1, 'label': eqs[e]['label'] + "'"})
                variables.update(eqs[-1]['inc'])
                new_of[e] = len(eqs) - 1
            for v in marked_v:                                       # the matching of v moves to v'; the old equation stays as a constraint
                match[(v[0], v[1] + 1)] = new_of[match.pop(v)]
            # shortcut: a variable outside the marked set that lost its candidacy would need a re-search; not needed by the examples, so fail loudly
            assert all(v[1] == max(o for n, o in variables if n == v[0]) for v in match), 'a matched variable lost its candidacy'
            k = new_of[k]
    by_eq = {i: v for v, i in match.items()}
    rows = [(e['label'], e['diff'], list(e['inc']), by_eq.get(i)) for i, e in enumerate(eqs)]
    max_diff = max(e['diff'] for e in eqs)
    return {'equations': rows, 'variables': sorted(variables), 'max_diff': max_diff, 'index': max_diff + 1,
            'dof': len(variables) - len(eqs), 'unmatched': sum(1 for r in rows if r[3] is None)}


def var_text(v):
    return v[0] + "'" * v[1]


# --- E2: the index-1 form, drift and Baumgarte --------------------------------------------------------------------------

def rhs(state, a=0.0, b=0.0):
    """x' = vx, y' = vy, vx' = -lam x, vy' = -lam y - g.  lam comes from g'' + 2 a g' + b^2 g = 0 with g = x^2 + y^2 - L^2
    (a = b = 0 is the plain index-1 form: the constraint differentiated twice)."""
    x, y, vx, vy = state
    s = x * x + y * y
    lam = (2 * (vx * vx + vy * vy) - 2 * G * y + 4 * a * (x * vx + y * vy) + b * b * (s - L * L)) / (2 * s)
    return [vx, vy, -lam * x, -lam * y - G]


def rk4(f, y, h):
    k1 = f(y)
    k2 = f([a + h / 2 * k for a, k in zip(y, k1)])
    k3 = f([a + h / 2 * k for a, k in zip(y, k2)])
    k4 = f([a + h * k for a, k in zip(y, k3)])
    return [a + h / 6 * (p + 2 * q + 2 * r + s) for a, p, q, r, s in zip(y, k1, k2, k3, k4)]


def residual(state):
    return state[0] ** 2 + state[1] ** 2 - L * L


def drift_run(h, a=0.0, b=0.0, t_end=DRIFT_T_END):
    """RK4 over t_end.  Returns (largest |g| in each window of DRIFT_WINDOWS, trace [(t, g)] every 0.2 s)."""
    steps = round(t_end / h)
    state, worst, trace = list(START), [0.0] * len(DRIFT_WINDOWS), []
    every = max(1, round(0.2 / h))
    for i in range(1, steps + 1):
        state = rk4(lambda s: rhs(s, a, b), state, h)
        g, t = residual(state), i * h
        for w, (lo, hi) in enumerate(DRIFT_WINDOWS):
            if lo < t <= hi + 1e-9:
                worst[w] = max(worst[w], abs(g))
        if i % every == 0:
            trace.append((t, g))
    return worst, trace


# --- E3: index 3 as it stands (backward Euler) --------------------------------------------------------------------------

def solve(a, b):
    """Gaussian elimination with partial pivoting (small dense systems).  Returns x."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(m[i][k]))
        m[k], m[p] = m[p], m[k]
        for i in range(k + 1, n):
            f = m[i][k] / m[k][k]
            for j in range(k, n + 1):
                m[i][j] -= f * m[k][j]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def condition_1(a):
    """1-norm condition number ||A||_1 ||A^-1||_1 (the inverse is built column by column)."""
    n = len(a)
    inverse = [solve(a, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)]       # columns of A^-1
    norm = lambda cols: max(sum(abs(v) for v in col) for col in cols)
    return norm(list(zip(*a))) * norm(inverse)


def be_matrix(u, h):
    x, y, vx, vy, lam = u
    return [[1, 0, -h, 0, 0], [0, 1, 0, -h, 0], [h * lam, 0, 1, 0, h * x], [0, h * lam, 0, 1, h * y], [2 * x, 2 * y, 0, 0, 0]]


def be_step(prev, h, guess):
    """One backward Euler step of the index-3 system as it stands (x, y, vx, vy, lam).  Returns (u, Newton iterations)."""
    x0, y0, vx0, vy0 = prev
    u = list(guess)
    for it in range(1, 41):
        x, y, vx, vy, lam = u
        f = [x - x0 - h * vx, y - y0 - h * vy, vx - vx0 + h * lam * x, vy - vy0 + h * (lam * y + G), x * x + y * y - L * L]
        if max(abs(v) for v in f) < 1e-12:
            return u, it - 1
        d = solve(be_matrix(u, h), [-v for v in f])
        u = [a + b for a, b in zip(u, d)]
    raise RuntimeError('Newton did not converge')


def lam_consistent(state):
    x, y, vx, vy = state
    return (vx * vx + vy * vy - G * y) / (x * x + y * y)


def reference(t_end=IDX3_T_END):
    """State and multiplier at t_end from the index-1 form with RK4 at REFERENCE_STEP (the drift at that step is far below the errors measured)."""
    state = list(START)
    for _ in range(round(t_end / REFERENCE_STEP)):
        state = rk4(rhs, state, REFERENCE_STEP)
    return state, lam_consistent(state)


def be_run(h, ref, t_end=IDX3_T_END):
    """Index-3 backward Euler from the consistent start.  Returns {x error, vx error, lam error, condition number of the first Newton matrix, Newton iterations}."""
    state, lam = list(START), lam_consistent(START)
    iters = 0
    cond = condition_1(be_matrix((*START, lam), h))
    for _ in range(round(t_end / h)):
        u, n = be_step(state, h, (*state, lam))
        state, lam, iters = u[:4], u[4], iters + n
    return {'x': abs(state[0] - ref[0][0]), 'vx': abs(state[2] - ref[0][2]), 'lam': abs(lam - ref[1]), 'cond': cond, 'iters': iters}


def first_step(h, start):
    """The first backward Euler step from `start` (x, y, vx, vy): returns the multiplier lam found (a consistent start gives a value near lam_consistent)."""
    u, _ = be_step(start, h, (*start, lam_consistent(START)))
    return u[4]


def inconsistent_starts():
    """A start whose velocity breaks the differentiated constraint x vx + y vy = 0, and one whose position breaks x^2 + y^2 = L^2."""
    return {'consistent': START,
            'velocity': (START[0], START[1], 0.5, 0.0),
            'position': (START[0], START[1] * 0.99, 0.0, 0.0)}
