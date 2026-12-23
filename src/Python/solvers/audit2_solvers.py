"""Audit of S194's solver experiments (S195), stdlib only.  Each study re-asks a question S194's experiment did not separate, coded a different way where possible.

python3 src/Python/solvers/audit2_solvers.py [accepted bdf newton parallel ...]  writes data/open-causes-2026-12b-audit/*.csv
No omc, no network.  The wall times of `parallel` are a record of one machine and no test compares them with a constant.
"""
import csv
import math
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import open_causes2_solvers as oc  # noqa: E402

OUT = HERE.parents[2] / 'data/open-causes-2026-12b-audit'


# --- L2-2: is |y5 - y4| below the true local error of y5 for steps an error controller ACCEPTS? ------------------------------------------

def accepted_steps(f, y0, t_end, rtol, atol=None):
    """DOPRI5 with the page's controller (SciPy RK45 constants).  On each accepted step: est = |y5 - y4| (max norm) against the true local error of y5
    (reference: the same method with 32 steps of h/32).  Returns (accepted, rejected, ratios est / error, largest accepted h)."""
    atol = rtol * 1e-3 if atol is None else atol
    t, y, h = 0.0, list(y0), 1e-3 * t_end
    acc = rej = 0
    ratios, hmax = [], 0.0
    while t < t_end - 1e-12:
        h = min(h, t_end - t)
        y5, y4 = oc.vec_step(f, t, y, h)
        sc = [atol + rtol * max(abs(a), abs(b)) for a, b in zip(y, y5)]
        err = math.sqrt(sum(((a - b) / s) ** 2 for a, b, s in zip(y5, y4, sc)) / len(y))
        if err <= 1.0:
            e5 = oc.norm_inf(y5, oc.vec_advance(f, t, y, h, 32))
            if e5 > 1e-13:
                ratios.append(oc.norm_inf(y5, y4) / e5)
            t, y, acc, hmax = t + h, y5, acc + 1, max(hmax, h)
        else:
            rej += 1
        h *= 10.0 if err == 0 else min(10.0, max(0.2, 0.9 * err ** (-0.2)))
    return acc, rej, ratios, hmax


def accepted_rows(rtols=(1e-3, 1e-6, 1e-9)):
    rows = []
    for name, (f, y0, t_end) in oc.ESTIMATOR_PROBLEMS.items():
        for rtol in rtols:
            acc, rej, ratios, hmax = accepted_steps(f, y0, t_end, rtol)
            rows.append({'problem': name, 'rtol': rtol, 'accepted': acc, 'rejected': rej, 'compared': len(ratios), 'below_true_error': sum(r < 1.0 for r in ratios),
                         'min_ratio': min(ratios), 'largest_accepted_h': hmax})
    return rows


# --- L2-8: is the order of y3 of BDF2 on the index 3 DAE lost to the index, or to the start-up? --------------------------------------------

def bdf_operator_errors(index, k, n, t_end=1.0, skip=0):
    """The same linear DAEs as open_causes2_solvers.bdf_dae_errors, coded another way: the constraint fixes y1 = g, so y2 and y3 are explicit BDF difference operators of it
    (no linear solve).  The first k values are exact.  Returns the largest error of y2 and y3 (None for index 2) over the steps m >= max(k, skip)."""
    h = t_end / n
    al = oc.BDF[k]
    g = lambda t: math.sin(t) + 2.0
    y1 = [g(j * h) for j in range(n + 1)]
    exact2 = [math.cos(j * h) + (g(j * h) if index == 2 else 0.0) for j in range(n + 1)]
    exact3 = [-math.sin(j * h) for j in range(n + 1)]
    y2, y3 = exact2[:k] + [0.0] * (n + 1 - k), exact3[:k] + [0.0] * (n + 1 - k)
    for m in range(k, n + 1):
        y2[m] = sum(al[j] * y1[m - j] for j in range(k + 1)) / h + (y1[m] if index == 2 else 0.0)
        if index == 3:
            y3[m] = sum(al[j] * y2[m - j] for j in range(k + 1)) / h
    lo = max(k, skip)
    e2 = max(abs(y2[m] - exact2[m]) for m in range(lo, n + 1))
    e3 = max(abs(y3[m] - exact3[m]) for m in range(lo, n + 1)) if index == 3 else None
    return e2, e3


BDF_STEPS = (40, 80, 160, 320)


def bdf_startup_rows():
    """Orders of y3 (index 3) and y2 (index 2) from the largest error over all steps (S194's measure) and over the steps after the start-up (m >= 3k + 1), for the pairs 40 -> 80 -> 160 -> 320."""
    rows = []
    for index in (2, 3):
        for k in (1, 2, 3, 4):
            for subset in ('all steps', 'after start-up'):
                errs = [bdf_operator_errors(index, k, n, skip=0 if subset == 'all steps' else 3 * k + 1) for n in BDF_STEPS]
                var = 'y3' if index == 3 else 'y2'
                pick = [e[1] if index == 3 else e[0] for e in errs]
                for a, b in zip(range(len(BDF_STEPS) - 1), range(1, len(BDF_STEPS))):
                    rows.append({'index': index, 'k': k, 'variable': var, 'subset': subset, 'n_from': BDF_STEPS[a], 'n_to': BDF_STEPS[b], 'error_to': pick[b], 'order': math.log2(pick[a] / pick[b])})
    return rows


# --- L3-10: the 'stable after 1 Newton iteration' result used a fresh Jacobian at every step --------------------------------------------

import implicit as im  # noqa: E402


def newton_stale_run(kappa, steps, iterations, refresh, t_end=1.0, n=20):
    """Backward Euler on S194's chain with the Newton loop cut after `iterations`, the Jacobian taken from the start of the step (refresh = 1: S194's setting), or kept for
    `refresh` steps (0: from y0 for ever).  Returns (stable, peak |u|); stable = the run never exceeds 1e6 or becomes NaN."""
    c = im.coupling(n)
    f = lambda u: im.chain_f(u, c, kappa)
    h, y, frozen, peak = t_end / steps, [0.0] * n, None, 0.0
    for s in range(steps):
        if frozen is None or (refresh and s % refresh == 0):
            frozen = im.dense_from_bands(*im.chain_jac_bands(y, c, kappa))
        y = oc.be_step(f, lambda z, jj=frozen: jj, y, h, iterations)
        peak = max(peak, max(abs(v) for v in y))
        if peak > 1e6 or any(v != v for v in y):
            return False, peak
    return True, peak


def newton_stale_rows():
    rows = []
    for kappa in (50.0, 5e3, 5e5):
        for steps in (4, 10, 40):
            for iterations in (1, 2):
                for refresh, label in ((1, 'every step'), (5, 'every 5 steps'), (0, 'never (from y0)')):
                    ok, peak = newton_stale_run(kappa, steps, iterations, refresh)
                    rows.append({'kappa': kappa, 'steps': steps, 'iterations': iterations, 'jacobian': label, 'stable': str(ok), 'peak': peak})
    return rows


# --- L3-11 / optimization L1-11: the 1.36x slowdown of one task on 4 workers, with the load of the machine recorded -------------------------

def parallel_load_rows(busy=8):
    """Task time inside a worker on 1 and on 4 workers (fork, 16 tasks), median of 3, with the one-minute load average before and after, as found and with `busy` busy-loop
    processes started and stopped here.  A record of one machine, not a result."""
    busy_script = HERE / 'audit2_busy.py'
    rows = []

    def measure(label):
        la0 = os.getloadavg()[0]
        r = oc.parallel_rows(steps=9000, tasks=16, workers=(1, 4), methods=('fork',), repeats=3)
        one, four = [x for x in r if x['workers'] == 1][0], [x for x in r if x['workers'] == 4][0]
        rows.append({'condition': label, 'loadavg_before': la0, 'loadavg_after': os.getloadavg()[0], 'task_inside_1_s': one['task_inside_s'], 'task_inside_4_s': four['task_inside_s'],
                     'slowdown': four['task_inside_s'] / one['task_inside_s'], 'wall_serial_s': one['warm_s'], 'wall_4_s': four['warm_s'], 'cpu_count': os.cpu_count()})

    measure('as found 1')
    measure('as found 2')
    procs = [subprocess.Popen([sys.executable, str(busy_script)]) for _ in range(busy)]
    try:
        time.sleep(2)
        measure(f'with {busy} busy processes')
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            p.wait()
    measure('after stopping them')
    return rows


# --- CSV writers --------------------------------------------------------------------------------------------------------------------

def _write(name, columns, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        for r in rows:
            w.writerow(['' if r.get(c) is None else (r[c] if isinstance(r[c], (str, int)) else f'{r[c]:.6g}') for c in columns])


def write_accepted():
    _write('estimator_accepted.csv', ('problem', 'rtol', 'accepted', 'rejected', 'compared', 'below_true_error', 'min_ratio', 'largest_accepted_h'), accepted_rows())


def write_bdf():
    _write('bdf_startup.csv', ('index', 'k', 'variable', 'subset', 'n_from', 'n_to', 'error_to', 'order'), bdf_startup_rows())


def write_newton():
    _write('newton_stale.csv', ('kappa', 'steps', 'iterations', 'jacobian', 'stable', 'peak'), newton_stale_rows())


def write_parallel():
    _write('parallel_load.csv', ('condition', 'loadavg_before', 'loadavg_after', 'task_inside_1_s', 'task_inside_4_s', 'slowdown', 'wall_serial_s', 'wall_4_s', 'cpu_count'), parallel_load_rows())


WRITERS = {'accepted': write_accepted, 'bdf': write_bdf, 'newton': write_newton, 'parallel': write_parallel}

if __name__ == '__main__':
    for name in sys.argv[1:] or WRITERS:
        WRITERS[name]()
        print('wrote', name, flush=True)
