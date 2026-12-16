"""Parameter sweep and design of experiments on the chapter 36 room (S127), stdlib only.

The room, the MPC and the objective are not rewritten: hvac_capstone.simulate and
fig_capstone_sweep.run are called.  Parameters that simulate() does not take as arguments
(heater limit, set point, COP, capacity) are module constants of hvac_capstone;
patched() changes them for one call and puts them back.
"""
import hashlib
import math
import random
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for sub in ('src/Python/examples', 'src/Python/figures'):
    sys.path.insert(0, str(ROOT / sub))
import fig_capstone_sweep as cap  # noqa: E402
import hvac_capstone as hv  # noqa: E402

SEED = 127                         # session number
CONSTANTS = {'cap': 'MAX_HEAT', 'setpoint': 'SETPOINT', 'cop': 'COP', 'capacity': 'CAPACITY'}


@contextmanager
def patched(**values):
    """Set hvac_capstone constants (cap, setpoint, cop, capacity) for the block, then restore them."""
    old = {name: getattr(hv, name) for name in CONSTANTS.values()}
    try:
        for key, value in values.items():
            setattr(hv, CONSTANTS[key], value)
        yield
    finally:
        for name, value in old.items():
            setattr(hv, name, value)


def run_room(resistance, controller='mpc', **constants):
    """chapter 36 run (energy, deviation, squared deviation) for one parameter set; ValueError when the model refuses."""
    with patched(**constants):
        return cap.run(controller, resistance)


# --- 1. grid sweep with failed runs kept as rows ---------------------------------------------------------------

GRID_R = (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0)      # K/kW; 0.0 is invalid on purpose
GRID_CAP = (2.0, 3.0, 4.0, 5.0, 6.0, 8.0)          # kW


def grid_sweep(rs=GRID_R, caps=GRID_CAP):
    rows = []
    for r in rs:
        for q in caps:
            try:
                res = run_room(r, cap=q)
                rows.append({'r': r, 'cap': q, 'status': 'ok', 'energy': res['energy'], 'dev': res['dev'], 'error': ''})
            except ValueError as exc:
                rows.append({'r': r, 'cap': q, 'status': 'error', 'energy': None, 'dev': None, 'error': str(exc)})
    return rows


def run_count_table(levels=10, t_run=12.0, max_vars=6):
    """N = levels ** k and the total time N * t_run [s] (t_run = 12 s is the SimpleHouse record of chapter 16)."""
    return [(k, levels ** k, levels ** k * t_run) for k in range(1, max_vars + 1)]


def timing(rs=GRID_R[1:], caps=GRID_CAP):
    """Wall-clock seconds of the 36 valid grid runs and the mean per run (changes from run to run)."""
    start = time.perf_counter()
    runs = 0
    for r in rs:
        for q in caps:
            run_room(r, cap=q)
            runs += 1
    total = time.perf_counter() - start
    return runs, total, total / runs


# --- 2. space filling designs ----------------------------------------------------------------------------------

def random_design(n, k, rng):
    return [[rng.random() for _ in range(k)] for _ in range(n)]


def latin_hypercube(n, k, rng):
    """Each axis is cut into n strata; every stratum gets exactly one point, in a random order (McKay et al. 1979)."""
    columns = []
    for _ in range(k):
        order = list(range(n))
        rng.shuffle(order)
        columns.append([(order[i] + rng.random()) / n for i in range(n)])
    return [[columns[j][i] for j in range(k)] for i in range(n)]


def midpoint_grid(m, k=2):
    pts = [(i + 0.5) / m for i in range(m)]
    out = [[]]
    for _ in range(k):
        out = [p + [v] for p in out for v in pts]
    return out


def strata_hit(points, axis, n):
    """How many of the n equal strata of one axis contain at least one point."""
    return len({min(int(p[axis] * n), n - 1) for p in points})


def design_hash(points):
    """12 hex digits of the SHA-256 of the points written with 6 decimals."""
    text = '\n'.join(','.join(f'{v:.6f}' for v in p) for p in points)
    return hashlib.sha256(text.encode('ascii')).hexdigest()[:12]


R_RANGE, CAP_RANGE = (2.0, 6.0), (3.0, 8.0)


def energy_at(u):
    """24-hour test function: energy of the MPC run for a point u in the unit square."""
    r = R_RANGE[0] + u[0] * (R_RANGE[1] - R_RANGE[0])
    q = CAP_RANGE[0] + u[1] * (CAP_RANGE[1] - CAP_RANGE[0])
    return run_room(r, cap=q)['energy']


def mean_estimates(n=16, reps=200, reference_m=30, seed=SEED):
    """Reference mean of energy over the rectangle (m x m midpoint grid), then the error of an n-point mean
    for a midpoint grid (one design), random designs and Latin hypercubes (reps seeds each): rmse and mean strata hit."""
    ref = sum(energy_at(u) for u in midpoint_grid(reference_m)) / reference_m ** 2
    side = int(math.isqrt(n))
    grid_err = sum(energy_at(u) for u in midpoint_grid(side)) / side ** 2 - ref
    out = {'reference': ref, 'grid_err': grid_err, 'grid_n': side * side}
    for name, maker in (('random', random_design), ('lhs', latin_hypercube)):
        errs, hits = [], []
        for k in range(reps):
            rng = random.Random(seed + k)
            pts = maker(n, 2, rng)
            errs.append(sum(energy_at(u) for u in pts) / n - ref)
            hits.append((strata_hit(pts, 0, n) + strata_hit(pts, 1, n)) / 2)
        out[name] = {'rmse': math.sqrt(sum(e * e for e in errs) / reps), 'hit': sum(hits) / reps}
    return out


if __name__ == '__main__':
    if '--time' in sys.argv:
        runs, total, each = timing()
        print(f'{runs} runs, {total:.4f} s in total, {each * 1000:.3f} ms per run')
    else:
        print(mean_estimates())
