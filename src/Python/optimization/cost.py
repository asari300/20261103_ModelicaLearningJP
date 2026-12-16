"""Cost of a study and reproducibility of its results (S129), stdlib only.

wall_time is the estimate N_runs x t_run of chapter 16 divided over workers.  run_records evaluates a Latin hypercube of the
chapter 36 room and writes one row per run (inputs, seed, status, outputs); results_hash is the SHA-256 of that text.
sum_by_workers shows that splitting a sum over workers changes the last digits.  `python3 cost.py --time` measures the wall clock
of the serial and the parallel run on this machine (not written to data/: it changes from run to run).
"""
import hashlib
import math
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe  # noqa: E402

SEED = 129
HEADER = 'run,seed,u_resistance,u_heater_limit,resistance_k_per_kw,heater_limit_kw,status,energy_kwh,deviation_kh,error'


def wall_time(n_runs, t_run, workers=1, overhead=0.0):
    """Seconds: the longest worker does ceil(n / workers) runs.  Ideal division: no memory limit, no shared resource."""
    return overhead + math.ceil(n_runs / workers) * t_run


def cpu_time(n_runs, t_run):
    """Parallel work does not shrink the CPU time (the sum over all workers)."""
    return n_runs * t_run


def mark(u):
    return f'{u:.6f}'


def run_one(point):
    """One row of the record for a point u in the unit square; a failed run is a row with status error, not an exception."""
    r = doe.R_RANGE[0] + point[0] * (doe.R_RANGE[1] - doe.R_RANGE[0])
    q = doe.CAP_RANGE[0] + point[1] * (doe.CAP_RANGE[1] - doe.CAP_RANGE[0])
    try:
        res = doe.run_room(r, cap=q)
        return 'ok', f"{res['energy']:.6f}", f"{res['dev']:.6f}", ''
    except ValueError as exc:
        return 'error', '', '', str(exc)


def run_records(n=16, seed=SEED, bad=None):
    """CSV text of n runs of a Latin hypercube with the given seed.  bad: optional index whose resistance is replaced by 0 (a failed run)."""
    pts = doe.latin_hypercube(n, 2, random.Random(seed))
    lines = [HEADER]
    for i, p in enumerate(pts):
        r = doe.R_RANGE[0] + p[0] * (doe.R_RANGE[1] - doe.R_RANGE[0])
        q = doe.CAP_RANGE[0] + p[1] * (doe.CAP_RANGE[1] - doe.CAP_RANGE[0])
        if i == bad:
            r = 0.0
            status, energy, dev, err = 'error', '', '', 'resistance must be finite and positive'
        else:
            status, energy, dev, err = run_one(p)
        lines.append(f'{i},{seed},{mark(p[0])},{mark(p[1])},{r:.6f},{q:.6f},{status},{energy},{dev},{err}')
    return '\n'.join(lines) + '\n'


def results_hash(text):
    """First 12 hex digits of the SHA-256 of the record text."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]


def sum_by_workers(workers=(1, 2, 4, 8, 16), n=100000, seed=SEED):
    """Sum of n signed numbers of very different sizes (+-1 ... 1e8) cut into equal chunks, one partial sum per worker, partial sums added in order.  Returns
    (workers, sum repr, difference from the 1 worker sum) and the exactly rounded sum (math.fsum)."""
    rng = random.Random(seed)
    xs = [(rng.random() - 0.5) * 10.0 ** rng.randint(0, 8) for _ in range(n)]
    out = []
    base = None
    for w in workers:
        size = n // w
        total = 0.0
        for k in range(w):
            total += sum(xs[k * size:(k + 1) * size])
        base = total if base is None else base
        out.append((w, total, total - base))
    return out, math.fsum(xs)


# --- wall clock of the serial and the parallel run (not written to data/) -----------------------------------------

def _one(args):
    r, q = args
    return doe.run_room(r, cap=q)['energy']


def timing(tasks=None, workers=4):
    """Seconds of the serial run and of a multiprocessing pool, and the start-up of the pool alone."""
    import multiprocessing
    tasks = tasks or [(r, q) for r in doe.GRID_R[1:] for q in doe.GRID_CAP] * 20
    t = time.perf_counter()
    serial = [_one(a) for a in tasks]
    t_serial = time.perf_counter() - t
    t = time.perf_counter()
    with multiprocessing.Pool(workers) as pool:
        t_start = time.perf_counter() - t
        parallel = pool.map(_one, tasks)
    t_pool = time.perf_counter() - t
    assert serial == parallel
    return len(tasks), t_serial, t_pool, t_start


def slow_task(n):
    """A task of about a second-scale cost for the timing of a pool (pure arithmetic)."""
    s = 0.0
    for i in range(1, n):
        s += 1.0 / (i * i)
    return s


if __name__ == '__main__':
    if '--time' in sys.argv:
        n, ts, tp, t0 = timing()
        print(f'{n} runs: serial {ts * 1000:.1f} ms, pool of 4 {tp * 1000:.1f} ms (pool start {t0 * 1000:.1f} ms)')
        import multiprocessing
        big = [2_000_000] * 16
        t = time.perf_counter()
        a = [slow_task(x) for x in big]
        t1 = time.perf_counter() - t
        for w in (2, 4, 8):
            t = time.perf_counter()
            with multiprocessing.Pool(w) as pool:
                b = pool.map(slow_task, big)
            print(f'16 tasks of {t1 / 16 * 1000:.0f} ms: serial {t1:.2f} s, {w} workers {time.perf_counter() - t:.2f} s')
    else:
        text = run_records()
        print(results_hash(text))
