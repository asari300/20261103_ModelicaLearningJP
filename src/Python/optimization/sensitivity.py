"""Local and global sensitivity on the chapter 33 and 36 models (S127), stdlib only.

Finite differences reuse fig_identification (closed form S_G and S_C, fd_scaled).  The Morris screening
runs the chapter 36 room through doe.run_room.
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe  # noqa: E402  (also puts src/Python/figures on sys.path)
import fig_identification as ident  # noqa: E402

SEED = 127


# --- 1. finite difference step ---------------------------------------------------------------------------------

def fd_errors(exponents=None):
    """Relative error of the forward and central difference of S_G at t = tau, for h = 10 ** -e."""
    t = ident.C / ident.G
    exact = ident.sensitivities(t)[0]
    exponents = exponents or [k / 2 for k in range(2, 29)]       # 1 ... 14 in half decades
    rows = []
    for e in exponents:
        h = 10.0 ** -e
        fwd = abs(ident.fd_scaled(t, 'g', h, central=False) - exact) / abs(exact)
        cen = abs(ident.fd_scaled(t, 'g', h) - exact) / abs(exact)
        rows.append((e, h, fwd, cen))
    return rows


def best_step(rows, column):
    """(h, error) of the smallest error; column 2 = forward, 3 = central."""
    row = min(rows, key=lambda r: r[column])
    return row[1], row[column]


def jacobian_gap(window=ident.STOP, h=1e-5):
    """Largest |central difference - closed form| of the 2-column sensitivity matrix over the sample times [K]."""
    worst = 0.0
    for t in [t for t in ident.sample_times() if t <= window]:
        sg, sc = ident.sensitivities(t)
        worst = max(worst, abs(ident.fd_scaled(t, 'g', h) - sg), abs(ident.fd_scaled(t, 'c', h) - sc))
    return worst


# --- 2. Morris elementary effects ------------------------------------------------------------------------------

LEVELS = 4                         # p
DELTA = LEVELS / (2.0 * (LEVELS - 1))          # 2/3
PARAMS = (('R', 'K/kW', (2.0, 5.0)), ('cap', 'kW', (4.0, 8.0)), ('setpoint', 'degC', (19.0, 23.0)),
          ('cop', '-', (2.0, 4.0)), ('capacity', 'kWh/K', (2.0, 4.0)))


def morris(f, k, r, rng):
    """r trajectories on a p-level grid of [0, 1]^k.  Returns per factor (mu*, sigma) per output and the run count.

    f(x) returns a tuple of outputs.  EE_i = (f(x') - f(x)) / (x'_i - x_i); mu* = mean |EE|, sigma = std of EE.
    Each trajectory moves the factors one at a time, in random order, up by DELTA from a lower level and down otherwise.
    """
    grid = [i / (LEVELS - 1) for i in range(LEVELS)]
    effects = None
    runs = 0
    for _ in range(r):
        x = [rng.choice(grid) for _ in range(k)]
        y = f(x)
        runs += 1
        if effects is None:
            effects = [[[] for _ in y] for _ in range(k)]
        order = list(range(k))
        rng.shuffle(order)
        for i in order:
            step = DELTA if x[i] + DELTA <= 1.0 + 1e-12 else -DELTA
            x[i] += step
            y2 = f(x)
            runs += 1
            for o in range(len(y)):
                effects[i][o].append((y2[o] - y[o]) / step)
            y = y2
    summary = [[(statistics.fmean(abs(e) for e in col), statistics.stdev(col)) for col in factor] for factor in effects]
    return summary, runs


def room_outputs(x):
    """(energy kWh, deviation K h) of the chapter 36 MPC room for a point of the unit hypercube."""
    values = {name: lo + xi * (hi - lo) for xi, (name, _, (lo, hi)) in zip(x, PARAMS)}
    res = doe.run_room(values['R'], cap=values['cap'], setpoint=values['setpoint'], cop=values['cop'], capacity=values['capacity'])
    return res['energy'], res['dev']


def room_morris(r=12, seed=SEED):
    return morris(room_outputs, len(PARAMS), r, random.Random(seed))


if __name__ == '__main__':
    for row in fd_errors():
        print(row)
    summary, runs = room_morris()
    print(runs)
    for (name, unit, rng), s in zip(PARAMS, summary):
        print(name, [(round(a, 2), round(b, 2)) for a, b in s])
