"""Optimal experiment design for the 1R1C room: which heater input makes G and C best determined (S157), stdlib only.

Plant and noise are those of L1-3.  The input is piecewise constant over the 36 sampling intervals of 600 s (power in [0, QMAX]); the room starts at the
outside temperature and is sampled at 37 points (the same sampling as L1-3).  The Fisher information of (ln G, ln C) is J^T J / sigma^2, J the sensitivities
of the 37 temperatures to the two log parameters at the nominal values (a central difference of the simulation, relative step 1e-6).
Designs with the same mean power are compared by det F (D-optimal), the predicted standard deviations and the condition number of J.
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402

ident = idf.ident
STEPS, DT = 36, ident.SAMPLE
QMAX = 3000.0                       # W, the upper limit of the input
MEAN = 1500.0                       # W, the mean power of every design (the step of L1-3 is 1500 W all the time)
SIGMA = idf.SIGMA
H = 1e-6


def simulate(q, g, c):
    """Temperatures at the 37 sample times for the piecewise constant input q (exact step per interval)."""
    decay = math.exp(-g * DT / c)
    t, out = ident.TOUT, [ident.TOUT]
    for p in q:
        tinf = ident.TOUT + p / g
        t = tinf + (t - tinf) * decay
        out.append(t)
    return out


def jacobian(q, g, c):
    """Rows (dT/d ln G, dT/d ln C) at the 37 samples."""
    up_g, dn_g = simulate(q, g * math.exp(H), c), simulate(q, g * math.exp(-H), c)
    up_c, dn_c = simulate(q, g, c * math.exp(H)), simulate(q, g, c * math.exp(-H))
    return [((a - b) / (2 * H), (cc - d) / (2 * H)) for a, b, cc, d in zip(up_g, dn_g, up_c, dn_c)]


def criteria(q, g=ident.G, c=ident.C):
    """det F, predicted relative standard deviations of G and C, condition number of J (sample 0 is the known initial state and has a zero row)."""
    j = jacobian(q, g, c)
    a = idf.normal_matrix(j)
    det = a[0][0] * a[1][1] - a[0][1] ** 2
    sd_g, sd_c = SIGMA * math.sqrt(a[1][1] / det), SIGMA * math.sqrt(a[0][0] / det)
    return {'det_f': det / SIGMA ** 4, 'sd_g': sd_g, 'sd_c': sd_c, 'cond': idf.condition_number(j),
            'corr': -a[0][1] / math.sqrt(a[0][0] * a[1][1])}


def constant(level):
    return [level] * STEPS


def square(period, high=QMAX, duty=0.5):
    """high power for `duty` of each period, zero for the rest, starting with the high part; mean power duty * high."""
    return [high if (k * DT) % period < duty * period else 0.0 for k in range(STEPS)]


def prbs(seed, high=QMAX):
    """Random 0 / high at every interval with equal probability (random.Random(seed).random())."""
    rng = random.Random(seed)
    return [high if rng.random() < 0.5 else 0.0 for _ in range(STEPS)]


def design_table():
    designs = [('constant 1500 W (L1-3)', constant(MEAN)), ('constant 3000 W', constant(QMAX)), ('one pulse, first 3 h at 3000 W', [QMAX] * 18 + [0.0] * 18),
               ('square wave, period 3 h', square(10800.0)), ('square wave, period 6 h', square(21600.0)), ('random 0 / 3000 W (seed 157)', prbs(157))]
    rows = []
    for name, q in designs:
        rows.append({'design': name, 'mean_w': sum(q) / len(q), **criteria(q)})
    return rows


PERIODS = tuple(range(1200, 21601, 1200))


def period_scan(g=ident.G, c=ident.C):
    """det F of the square wave (duty 1/2, mean 1500 W) for each period; returns the rows and the best period."""
    rows = [{'period': p, **criteria(square(float(p)), g, c)} for p in PERIODS]
    best = max(rows, key=lambda r: r['det_f'])
    return rows, best['period']


def wrong_nominal(scales=(0.5, 1.0, 2.0)):
    """The best period when the nominal C is wrong by these factors (G at its true value): the design depends on what you assume, and the loss at the true plant."""
    out = []
    true_rows, _ = period_scan()
    true_det = {r['period']: r['det_f'] for r in true_rows}
    for s in scales:
        _, best = period_scan(c=ident.C * s)
        out.append({'scale_c': s, 'best_period': best, 'det_at_true': true_det[best], 'det_best_true': max(true_det.values())})
    return out


# --- fits with an arbitrary input -------------------------------------------------------------------------------------

def fit(q, y, start=(60.0, 1.6e6), tol=1e-9, max_iter=60):
    """Damped Gauss-Newton in (ln G, ln C) with the finite difference Jacobian; returns G, C, iterations."""
    g, c = start
    sse = lambda g_, c_: sum((v - w) ** 2 for v, w in zip(y, simulate(q, g_, c_)))
    cur = sse(g, c)
    for k in range(1, max_iter + 1):
        j = jacobian(q, g, c)
        res = [v - w for v, w in zip(y, simulate(q, g, c))]
        a = idf.normal_matrix(j)
        b = [sum(row[i] * r for row, r in zip(j, res)) for i in range(2)]
        step = idf.solve(a, b)
        scale = 1.0
        while True:
            g2, c2 = g * math.exp(scale * step[0]), c * math.exp(scale * step[1])
            new = sse(g2, c2)
            if new < cur or scale < 1e-9:
                break
            scale /= 2.0
        g, c, cur = g2, c2, new
        if scale * max(abs(s) for s in step) < tol:
            break
    return g, c, k


def monte_carlo(q, n=200, seed=157000):
    gs, cs = [], []
    for k in range(n):
        rng = random.Random(seed + k)
        y = [v + ident.noise(rng) for v in simulate(q, ident.G, ident.C)]
        g, c, _ = fit(q, y)
        gs.append(g)
        cs.append(c)
    return {'sd_g': statistics.stdev(gs) / ident.G, 'sd_c': statistics.stdev(cs) / ident.C}


# --- the same energy at different power, and the length of one pulse ----------------------------------------------------

def pulse(power, hours):
    """`power` W for the first `hours` hours, then zero (36 intervals of 600 s)."""
    n = int(round(hours * 3600.0 / DT))
    return [power] * n + [0.0] * (STEPS - n)


def energy_table(energy_kwh=9.0, powers=(1500.0, 3000.0, 4500.0, 9000.0, 18000.0)):
    """The same heat `energy_kwh` delivered as a pulse of each power; the upper limit QMAX (3000 W) is marked."""
    rows = []
    for p in powers:
        hours = energy_kwh * 1000.0 / p
        rows.append({'power_w': p, 'hours': hours, 'allowed': p <= QMAX, **criteria(pulse(p, hours))})
    return rows


def length_table(power=QMAX, hours=(1, 2, 3, 4, 5, 6)):
    """One pulse of fixed power and growing length (the rest of the 6 h is the cool down)."""
    return [{'hours': h, 'energy_kwh': power * h / 1000.0, **criteria(pulse(power, h))} for h in hours]
