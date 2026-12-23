"""Causes and scopes of open items of the solver deep dive, settled by recomputation (S194, round 2 of S178's open_causes_solvers.py), stdlib only.

Each study puts at least two explanations against each other and changes one thing between the runs that tell them apart.  No omc, no network.
"""
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rk  # noqa: E402

_T = rk.DOPRI5
_C, _A, _B, _BH = ([float(v) for v in _T.c], [[float(v) for v in r] for r in _T.a], [float(v) for v in _T.b], [float(v) for v in _T.b_hat])


def vec_step(f, t, y, h):
    """One Dormand-Prince step for a vector equation.  Returns (y5, y4)."""
    n = len(y)
    k = [f(t, y)]
    for i in range(1, 7):
        k.append(f(t + _C[i] * h, [y[m] + h * sum(_A[i][j] * k[j][m] for j in range(i)) for m in range(n)]))
    return ([y[m] + h * sum(_B[i] * k[i][m] for i in range(7)) for m in range(n)],
            [y[m] + h * sum(_BH[i] * k[i][m] for i in range(7)) for m in range(n)])


def vec_advance(f, t, y, h, parts=1):
    for i in range(parts):
        y, _ = vec_step(f, t + i * h / parts, y, h / parts)
    return y


def norm_inf(a, b):
    return max(abs(x - z) for x, z in zip(a, b))


# --- L2-2: is the estimate |y5 - y4| larger than the true error of y5 only for this one problem? ----------------------

def _decay(lam):
    return lambda t, y: [-lam * (y[0] - math.cos(t)) - math.sin(t)]


def _oscillator(t, y):
    return [y[1], -y[0]]


def _lotka(t, y):
    return [y[0] * (1.0 - y[1]), y[1] * (y[0] - 1.0)]


def _vdp(mu):
    return lambda t, y: [y[1], mu * (1.0 - y[0] ** 2) * y[1] - y[0]]


def _logistic(t, y):
    return [y[0] * (1.0 - y[0])]


ESTIMATOR_PROBLEMS = {
    'decay lam=5 (the page)': (_decay(5.0), [0.0], 5.0),
    'decay lam=50': (_decay(50.0), [0.0], 5.0),
    'oscillator': (_oscillator, [1.0, 0.0], 12.0),
    'Lotka-Volterra': (_lotka, [1.5, 1.0], 12.0),
    'van der Pol mu=1': (_vdp(1.0), [2.0, 0.0], 12.0),
    'van der Pol mu=5': (_vdp(5.0), [2.0, 0.0], 12.0),
    'logistic': (_logistic, [0.01], 12.0),
}
ESTIMATOR_HS = (0.03, 0.1, 0.3, 1.0)


def estimator_rows(points=60):
    """For each problem and step h, at `points` states along the true trajectory: the estimate |y5 - y4| (max norm), the true local error of y5 (reference: the same
    method with 32 steps of h/32) and of y4.  Rows: the fraction of states where the estimate is at least the true error of y5, and the median and minimum of estimate / true error of y5."""
    rows = []
    for name, (f, y0, t_end) in ESTIMATOR_PROBLEMS.items():
        states, t, y = [], 0.0, list(y0)
        dt = t_end / points
        for _ in range(points):
            states.append((t, list(y)))
            y = vec_advance(f, t, y, dt, 64)
            t += dt
        for h in ESTIMATOR_HS:
            ratios, ratios4 = [], []
            for t, y in states:
                y5, y4 = vec_step(f, t, y, h)
                ref = vec_advance(f, t, y, h, 32)
                e5, e4, est = norm_inf(y5, ref), norm_inf(y4, ref), norm_inf(y5, y4)
                if e5 > 1e-12 and e4 > 1e-12:     # below this the reference and the rounding of y are of the same size
                    ratios.append(est / e5)
                    ratios4.append(est / e4)
            if len(ratios) < 10:
                continue
            rows.append({'problem': name, 'h': h, 'n': len(ratios), 'frac_estimate_ge_true5': sum(r >= 1.0 for r in ratios) / len(ratios),
                         'median_ratio5': statistics.median(ratios), 'min_ratio5': min(ratios), 'frac_estimate_ge_true4': sum(r >= 1.0 for r in ratios4) / len(ratios4)})
    return rows


# --- L1-4: measuring the order without an exact solution --------------------------------------------------------

def _logistic_exact(t, y0=0.1):
    return y0 * math.exp(t) / (1.0 - y0 + y0 * math.exp(t))


ORDER_HS = tuple(0.4 / 2 ** k for k in range(6))            # 0.4 ... 0.0125
ORDER_TABLES = {'Euler': rk.EULER, 'Heun': rk.HEUN, 'RK4': rk.RK4}


def reference_order_rows(stop=4.0, ref_divs=(2, 4, 16, 64)):
    """Observed order at the finest pair of steps (0.025, 0.0125) three ways: from the exact solution; against a reference run of the SAME method with the step h_min / ref_div
    (a fine step of the method itself); and against RK4 with the same fine step (a better method).  Also the three-grid self convergence that needs no reference."""
    f = lambda t, y: y * (1.0 - y)
    end = {}
    out = []
    for name, table in ORDER_TABLES.items():
        errs = {h: abs(rk.integrate(table, f, 0.1, stop, h)[-1][1] - _logistic_exact(stop)) for h in ORDER_HS}
        y = {h: rk.integrate(table, f, 0.1, stop, h)[-1][1] for h in ORDER_HS}
        h1, h2 = ORDER_HS[-2], ORDER_HS[-1]
        out.append({'method': name, 'reference': 'exact', 'ref_div': 0, 'order': math.log2(errs[h1] / errs[h2])})
        for div in ref_divs:
            hr = h2 / div
            for label, tb in (('same method', table), ('RK4', rk.RK4)):
                ref = rk.integrate(tb, f, 0.1, stop, hr)[-1][1]
                e1, e2 = abs(y[h1] - ref), abs(y[h2] - ref)
                out.append({'method': name, 'reference': label, 'ref_div': div, 'order': math.log2(e1 / e2) if e2 > 0 and e1 > 0 else float('nan')})
        h0 = ORDER_HS[-3]
        out.append({'method': name, 'reference': 'three grids', 'ref_div': 0, 'order': math.log2(abs(y[h0] - y[h1]) / abs(y[h1] - y[h2]))})
    return out


# --- L3-10: is a Newton loop cut after one iteration stable only on the page's chain? -------------------------------------

import implicit as im  # noqa: E402
import stiff_rri as sr  # noqa: E402


def _solve_dense(a, b):
    """Gaussian elimination with partial pivoting (the matrices here are at most 20 x 20)."""
    n = len(b)
    m = [list(r) + [v] for r, v in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, n):
            q = m[r][i] / m[i][i]
            for c in range(i, n + 1):
                m[r][c] -= q * m[i][c]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def be_step(f, jac, y, h, iterations, tol=1e-12, cap=40):
    """Backward Euler from y by Newton with a fresh Jacobian each iteration, cut after `iterations` (None: until the residual is below tol)."""
    n, z, used = len(y), list(y), 0
    limit = cap if iterations is None else iterations
    while used < limit:
        g = [zi - yi - h * fi for zi, yi, fi in zip(z, y, f(z))]
        if iterations is None and max(abs(v) for v in g) < tol:
            break
        j = jac(z)
        dz = _solve_dense([[(1.0 if r == c else 0.0) - h * j[r][c] for c in range(n)] for r in range(n)], g)
        z = [zi - di for zi, di in zip(z, dz)]
        used += 1
    return z


def newton_cut_problems():
    """name -> (f, jac, y0, t_end, reference function or None, step counts).  Reference: the exact solution, or Radau IIA 3 stages with 3000 steps."""
    out = {}
    for kappa in (50.0, 5e3, 5e5):
        c = im.coupling(20)
        f = lambda u, k=kappa: im.chain_f(u, c, k)
        jac = lambda u, k=kappa: im.dense_from_bands(*im.chain_jac_bands(u, c, k))
        out[f'chain n=20 kappa={kappa:g}'] = (f, jac, [0.0] * 20, 1.0, None, (1, 2, 4, 10, 40))
    out['cubic y\'=-y^3, y0=10'] = (lambda y: [-y[0] ** 3], lambda y: [[-3 * y[0] ** 2]], [10.0], 1.0, lambda t: [1.0 / math.sqrt(1.0 / 100.0 + 2 * t)], (1, 2, 4, 10, 40))
    out['Robertson'] = (lambda y: [-0.04 * y[0] + 1e4 * y[1] * y[2], 0.04 * y[0] - 1e4 * y[1] * y[2] - 3e7 * y[1] ** 2, 3e7 * y[1] ** 2],
                        lambda y: [[-0.04, 1e4 * y[2], 1e4 * y[1]], [0.04, -1e4 * y[2] - 6e7 * y[1], -1e4 * y[1]], [0.0, 6e7 * y[1], 0.0]],
                        [1.0, 0.0, 0.0], 40.0, None, (4, 10, 40, 160))
    return out


def newton_cut_rows():
    rows = []
    for name, (f, jac, y0, t_end, exact, steps_list) in newton_cut_problems().items():
        if exact is not None:
            ref = exact(t_end)
        else:
            try:
                ref, _, _ = sr.integrate(sr.RADAU3, f, jac, y0, t_end, 3000)
            except RuntimeError:
                ref = None
            if ref is None:                         # Radau with the simplified Newton loop fails on Robertson: backward Euler, Richardson extrapolation of 4000 and 8000 steps
                ys = []
                for n in (4000, 8000):
                    y = list(y0)
                    for _ in range(n):
                        y = be_step(f, jac, y, t_end / n, None)
                    ys.append(y)
                ref = [2 * b - a for a, b in zip(*ys)]
        for steps in steps_list:
            h = t_end / steps
            for label, k in (('1 iteration', 1), ('2 iterations', 2), ('to residual 1e-12', None)):
                y, stable = list(y0), True
                try:
                    for _ in range(steps):
                        y = be_step(f, jac, y, h, k)
                        if max(abs(v) for v in y) > 1e6 or any(v != v for v in y):
                            stable = False
                            break
                except (OverflowError, ZeroDivisionError):
                    stable = False
                rows.append({'problem': name, 'steps': steps, 'h': h, 'method': label, 'stable': stable,
                             'max_error': max(abs(a - b) for a, b in zip(y, ref)) if stable else None})
    return rows


# --- L1-11 / L3-11: why 4 and 8 processes do not give 4 and 8 times -------------------------------------------------------------

import multiprocessing  # noqa: E402
import os  # noqa: E402
import time  # noqa: E402
import fixed_rt as frt  # noqa: E402


def work(steps):
    """One task: RK4 on the 20 node heat chain of L3-10 for `steps` steps of 1e-3 (pure Python).  Returns the wall time spent inside the task."""
    t0 = time.perf_counter()
    u = [0.0] * frt.N
    for _ in range(steps):
        u = frt.rk4_step(u, 1e-3)
    return time.perf_counter() - t0


def _noop(_):
    return 0


def parallel_rows(steps=600, tasks=16, workers=(1, 2, 4), methods=('fork', 'forkserver', 'spawn'), repeats=5):
    """Wall-time record on this machine (not a result; nothing compares the numbers with a constant).  For each worker count and start method: the time with the pool created
    inside the timing (cold), with the pool warmed up by one trivial map (warm), the mean time of a task inside a worker, and the pool start cost (cold - warm).
    Median of `repeats`.  workers = 1 is the serial loop."""
    rows = []
    for method in methods:
        ctx = multiprocessing.get_context(method)
        for p in workers:
            cold, warm, inner = [], [], []
            for _ in range(repeats):
                if p == 1:
                    t0 = time.perf_counter()
                    times = [work(steps) for _ in range(tasks)]
                    cold.append(time.perf_counter() - t0)
                    warm.append(cold[-1])
                    inner.append(statistics.fmean(times))
                    continue
                t0 = time.perf_counter()
                with ctx.Pool(p) as pool:
                    pool.map(_noop, range(p))
                    t1 = time.perf_counter()
                    times = pool.map(work, [steps] * tasks, chunksize=1)
                    t2 = time.perf_counter()
                cold.append(t2 - t0)
                warm.append(t2 - t1)
                inner.append(statistics.fmean(times))
            rows.append({'start_method': method, 'workers': p, 'tasks': tasks, 'cold_s': statistics.median(cold), 'warm_s': statistics.median(warm),
                         'task_inside_s': statistics.median(inner), 'cpu_count': os.cpu_count()})
    return rows


def _pin(cpus):
    """Pool initializer: worker number k (1, 2, ...) goes to CPU cpus[(k - 1) % len(cpus)] for its whole life."""
    k = multiprocessing.current_process()._identity[0] - 1
    os.sched_setaffinity(0, {cpus[k % len(cpus)]})


def pinned_rows(steps=9000, tasks=16, repeats=3, layouts=None):
    """4 workers (fork), each pinned to one CPU for its whole life: 'one thread per core' (CPUs 8, 10, 12, 14: four cores) and 'two threads per core' (CPUs 8, 9, 10, 11: two cores, siblings
    8-9 and 10-11 by /sys/devices/system/cpu/cpu*/topology/thread_siblings_list).  The task inside time is compared with the serial one.  Same wall-time-record caveat as parallel_rows."""
    layouts = layouts or {'one thread per core (CPUs 8,10,12,14)': (8, 10, 12, 14), 'two threads per core (CPUs 8,9,10,11)': (8, 9, 10, 11)}
    ctx = multiprocessing.get_context('fork')
    rows = []
    for name, cpus in layouts.items():
        warm, inner = [], []
        for _ in range(repeats):
            with ctx.Pool(len(cpus), initializer=_pin, initargs=(cpus,)) as pool:
                pool.map(_noop, range(len(cpus)))
                t1 = time.perf_counter()
                times = pool.map(work, [steps] * tasks, chunksize=1)
                warm.append(time.perf_counter() - t1)
            inner.append(statistics.fmean(times))
        rows.append({'layout': name, 'workers': len(cpus), 'warm_s': statistics.median(warm), 'task_inside_s': statistics.median(inner)})
    return rows


def cpu_speed_rows(steps=9000, repeats=3):
    """One task alone on each CPU of the machine (the process pins itself): is some CPU slower than the others?  Returns rows (cpu, median task time)."""
    allowed = sorted(os.sched_getaffinity(0))
    rows = []
    try:
        for cpu in allowed:
            os.sched_setaffinity(0, {cpu})
            rows.append({'cpu': cpu, 'task_s': statistics.median(work(steps) for _ in range(repeats))})
    finally:
        os.sched_setaffinity(0, set(allowed))
    return rows


# --- L2-8: does BDF keep its order on DAEs of index 2 and 3? -------------------------------------------------------------------

BDF = {1: (1.0, -1.0), 2: (1.5, -2.0, 0.5), 3: (11 / 6, -3.0, 1.5, -1 / 3), 4: (25 / 12, -4.0, 3.0, -4 / 3, 0.25), 5: (137 / 60, -5.0, 5.0, -10 / 3, 1.25, -0.2)}


def bdf_dae_errors(index, k, steps, t_end=1.0):
    """Constant step BDF-k on a linear DAE whose exact solution is known, started from exact values.  index 1: y1' = -y1 + y2, 0 = y2 - g.  index 2: y1' = -y1 + y2, 0 = y1 - g.
    index 3: y1' = y2, y2' = y3, 0 = y1 - g.  g(t) = sin(t) + 2 (exact y1 = g; y2 = g' + g (index 2), g' (index 3); y3 = g'').  Returns the largest error over the steps after the start of each variable."""
    g = lambda t: math.sin(t) + 2.0
    g1 = lambda t: math.cos(t)
    g2 = lambda t: -math.sin(t)
    if index == 1:      # y1' = -y1 + g has the particular solution (sin t - cos t) / 2 + 2 (y1' = (cos t + sin t) / 2 = -y1 + g)
        exact = lambda t: [(math.sin(t) - math.cos(t)) / 2.0 + 2.0, g(t)]
    elif index == 2:
        exact = lambda t: [g(t), g1(t) + g(t)]
    else:
        exact = lambda t: [g(t), g1(t), g2(t)]
    h = t_end / steps
    al = BDF[k]
    n = len(exact(0.0))
    hist = [exact(j * h) for j in range(k)]               # the k starting values are exact
    errs = [0.0] * n
    for step in range(k, steps + 1):
        t = step * h
        # unknown y = y_n; the derivative is (al[0] y_n + sum_j al[j] y_(n-j)) / h
        past = [sum(al[j] * hist[-j][i] for j in range(1, k + 1)) for i in range(n)]
        if index == 1:
            rows = [([al[0] / h + 1.0, -1.0], -past[0] / h), ([0.0, 1.0], g(t))]
        elif index == 2:
            rows = [([al[0] / h + 1.0, -1.0], -past[0] / h), ([1.0, 0.0], g(t))]
        else:
            rows = [([al[0] / h, -1.0, 0.0], -past[0] / h), ([0.0, al[0] / h, -1.0], -past[1] / h), ([1.0, 0.0, 0.0], g(t))]
        y = _solve_dense([r[0] for r in rows], [r[1] for r in rows])
        hist.append(y)
        hist = hist[-k:]
        ex = exact(t)
        errs = [max(e, abs(a - b)) for e, a, b in zip(errs, y, ex)]
    return errs


def bdf_order_rows(ks=(1, 2, 3, 4), steps=(40, 80, 160, 320)):
    """Observed order of each variable from the last two step counts, for the index 1, 2 and 3 problems."""
    rows = []
    for index in (1, 2, 3):
        for k in ks:
            e = [bdf_dae_errors(index, k, s) for s in steps]
            orders = [math.log2(e[-2][i] / e[-1][i]) if e[-1][i] > 1e-13 else float('nan') for i in range(len(e[0]))]
            rows.append({'index': index, 'k': k, 'order_y1': orders[0], 'order_y2': orders[1], 'order_y3': orders[2] if len(orders) > 2 else None,
                         'error_y1': e[-1][0], 'error_y2': e[-1][1], 'error_y3': e[-1][2] if len(e[-1]) > 2 else None})
    return rows


# --- L2-10: direct (banded Cholesky) against conjugate gradients on the d-dimensional Poisson matrix ----------------------------------

def poisson_apply(n_side, d, x):
    """y = A x for the (2d+1)-point Laplacian with Dirichlet edges, grid n_side**d, natural ordering."""
    n = len(x)
    y = [2.0 * d * v for v in x]
    stride = 1
    for _ in range(d):
        for i in range(n):
            pos = (i // stride) % n_side
            if pos > 0:
                y[i] -= x[i - stride]
            if pos < n_side - 1:
                y[i] -= x[i + stride]
        stride *= n_side
    return y


def cg_iterations(n_side, d, tol=1e-8):
    n = n_side ** d
    b = [1.0] * n
    x = [0.0] * n
    r = b[:]
    p = r[:]
    rs = sum(v * v for v in r)
    rs0 = rs
    for it in range(1, 20 * n_side * n_side + 1):
        ap = poisson_apply(n_side, d, p)
        alpha = rs / sum(a * c for a, c in zip(p, ap))
        x = [xi + alpha * pi for xi, pi in zip(x, p)]
        r = [ri - alpha * ai for ri, ai in zip(r, ap)]
        rs_new = sum(v * v for v in r)
        if rs_new <= tol * tol * rs0:
            return it
        p = [ri + (rs_new / rs) * pi for ri, pi in zip(r, p)]
        rs = rs_new
    return None


def banded_cholesky_flops(n_side, d):
    """Multiply-adds of a banded Cholesky (half bandwidth w = n_side**(d-1)) in natural ordering: sum over columns of (the entries below the diagonal in the band)^2 / 2 + ..."""
    n, w = n_side ** d, n_side ** (d - 1)
    flops = 0
    for j in range(n):
        m = min(w, n - 1 - j)
        flops += m * (m + 1) // 2 + m
    return flops


def direct_vs_cg_rows(sizes=((1, (50, 200, 800)), (2, (8, 16, 32, 64)), (3, (4, 6, 8, 10, 14)))):
    rows = []
    for d, sides in sizes:
        for ns in sides:
            n = ns ** d
            nnz = (2 * d + 1) * n
            it = cg_iterations(ns, d)
            cg = it * (nnz + 5 * n) if it else None       # S195: one multiply-add per nonzero of the product and per entry of 5 vector operations (2 dots, 3 axpys)
            rows.append({'d': d, 'n_side': ns, 'n': n, 'direct_madds': banded_cholesky_flops(ns, d), 'cg_iterations': it, 'cg_madds': cg,
                         'direct_storage': n * (ns ** (d - 1) + 1), 'cg_storage': 4 * n})
    return rows


# --- CSV writers (python3 src/Python/solvers/open_causes2_solvers.py [name ...]) ----------------------------------------------------

import csv  # noqa: E402

OUT = HERE.parents[2] / 'data/open-causes-2026-12b'


def _write(name, columns, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        for r in rows:
            w.writerow(['' if r.get(c) is None else (r[c] if isinstance(r[c], (str, int)) else f'{r[c]:.6g}') for c in columns])


def write_estimator():
    _write('estimator_ratio.csv', ('problem', 'h', 'n', 'frac_estimate_ge_true5', 'median_ratio5', 'min_ratio5', 'frac_estimate_ge_true4'), estimator_rows())


def write_order():
    _write('reference_order.csv', ('method', 'reference', 'ref_div', 'order'), reference_order_rows())


def write_newton():
    _write('newton_cut.csv', ('problem', 'steps', 'h', 'method', 'stable', 'max_error'), [{**r, 'stable': str(r['stable'])} for r in newton_cut_rows()])


def write_parallel():
    _write('parallel_record.csv', ('start_method', 'workers', 'tasks', 'cold_s', 'warm_s', 'task_inside_s', 'cpu_count'), parallel_rows(steps=9000, repeats=5))
    _write('parallel_pinned.csv', ('layout', 'workers', 'warm_s', 'task_inside_s'), pinned_rows(repeats=5))
    _write('cpu_speed.csv', ('cpu', 'task_s'), cpu_speed_rows())


def write_direct():
    _write('direct_vs_cg.csv', ('d', 'n_side', 'n', 'direct_madds', 'cg_iterations', 'cg_madds', 'direct_storage', 'cg_storage'), direct_vs_cg_rows())


def write_bdf():
    _write('bdf_index.csv', ('index', 'k', 'order_y1', 'order_y2', 'order_y3', 'error_y1', 'error_y2', 'error_y3'), bdf_order_rows())


WRITERS = {'estimator': write_estimator, 'order': write_order, 'newton': write_newton, 'parallel': write_parallel, 'bdf': write_bdf, 'direct': write_direct}

if __name__ == '__main__':
    for name in sys.argv[1:] or WRITERS:
        WRITERS[name]()
        print('wrote', name, flush=True)
