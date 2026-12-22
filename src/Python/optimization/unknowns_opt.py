"""Small stdlib-only checks that settle open items of the optimization deep dive (S172), without changing the earlier functions.

- differential_evolution_resample: globalopt.differential_evolution with one change, a component outside the box is drawn again uniformly
  over the whole box (what SciPy's _ensure_constraint does) instead of being cut at the edge.  Everything else, including the order in
  which random numbers are drawn, is the same.
- de_trials: success of every trial of the two variants on the 2-variable Rastrigin function with the seeds 129 + k of L1-6.
- lhs_study: root mean square error of Monte Carlo estimates (mean, standard deviation, quantiles) of the chapter 33 gain with plain random
  numbers and with a Latin hypercube of the same size; the quantile reference comes from the exact distribution function (L1-8).
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe  # noqa: E402
import globalopt as go  # noqa: E402
import montecarlo as mc  # noqa: E402


def differential_evolution_resample(f, n, pop, budget, rng, low=go.LOW, high=go.HIGH, F=0.5, CR=0.9, goal=1e-8):
    """DE/rand/1/bin as globalopt.differential_evolution, but a mutant component outside [low, high] is replaced by a uniform draw on [low, high]."""
    xs = [go.random_point(rng, n, low, high) for _ in range(pop)]
    fs = [f(*x) for x in xs]
    used, gen = pop, 0
    while used + pop <= budget and min(fs) > goal:
        gen += 1
        for i in range(pop):
            a, b, c = rng.sample([k for k in range(pop) if k != i], 3)
            forced = rng.randrange(n)
            trial = []
            for j in range(n):
                v = xs[a][j] + F * (xs[b][j] - xs[c][j]) if (rng.random() < CR or j == forced) else xs[i][j]
                if v < low or v > high:
                    v = low + (high - low) * rng.random()
                trial.append(v)
            ft = f(*trial)
            used += 1
            if ft <= fs[i]:
                xs[i], fs[i] = trial, ft
    k = min(range(pop), key=lambda i: fs[i])
    return (xs[k], fs[k]), used, gen


DE_BUDGETS = (200, 500, 1000)
VARIANTS = (('clip', go.differential_evolution), ('resample', differential_evolution_resample))


def de_trials(reps, budgets=DE_BUDGETS, seed=go.SEED, pop=20):
    """{(variant, budget): [success of trial k for k < reps]} on Rastrigin with 2 variables, trial k with random.Random(seed + k), success below go.SUCCESS."""
    return {(name, budget): [fn(go.rastrigin, 2, pop, budget, random.Random(seed + k))[0][1] < go.SUCCESS for k in range(reps)]
            for name, fn in VARIANTS for budget in budgets}


# --- Latin hypercube against plain random numbers for the quantiles of the chapter 33 gain --------------------------------

HALF, P_REL = mc.ident.HALF, mc.P_REL
LEVELS = (0.05, 0.5, 0.95)


def gain(u1, u2):
    """The gain of mc.gain_samples for uniform numbers u1 (temperature difference) and u2 (power) in [0, 1)."""
    return mc.estimate_gain(20.0, 22.0 + (2.0 * u1 - 1.0) * HALF, 2.0, 1.0 + (2.0 * u2 - 1.0) * P_REL)


def exact_quantile(p, m=20000):
    """Quantile of g = (2 + e1) / (2 P) from its distribution function: F(x) is the mean over P of the share of the temperature
    difference below 2 x P (Simpson's rule in P, bisection in x)."""
    def cdf(x):
        def share(pw):
            return min(1.0, max(0.0, (2.0 * x * pw - (2.0 - HALF)) / (2.0 * HALF)))
        h = 2.0 * P_REL / m
        s = share(1.0 - P_REL) + share(1.0 + P_REL)
        s += sum((4.0 if i % 2 else 2.0) * share(1.0 - P_REL + i * h) for i in range(1, m))
        return s * h / 3.0 / (2.0 * P_REL)
    lo, hi = 0.0, 5.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        lo, hi = (mid, hi) if cdf(mid) < p else (lo, mid)
    return (lo + hi) / 2.0


def _estimates(values):
    s = sorted(values)
    return [statistics.fmean(s), statistics.stdev(s)] + [mc.percentile(s, p) for p in LEVELS]


def lhs_study(sizes=(30, 100, 1000), reps=1000, seed=mc.SEED):
    """Rows (n, quantity, rmse_random, rmse_lhs, ratio): the quantities are mean, standard deviation and the quantiles in LEVELS."""
    ref = [mc.exact_mean_gain(), mc.exact_std()] + [exact_quantile(p) for p in LEVELS]
    names = ['mean', 'sd'] + [f'q{int(100 * p):02d}' for p in LEVELS]
    rows = []
    for n in sizes:
        sq = {'random': [0.0] * 5, 'lhs': [0.0] * 5}
        for k in range(reps):
            rng = random.Random(seed + k)
            plain = [gain(rng.random(), rng.random()) for _ in range(n)]
            pts = doe.latin_hypercube(n, 2, random.Random(seed + k))
            lhs = [gain(a, b) for a, b in pts]
            for kind, vals in (('random', plain), ('lhs', lhs)):
                for i, e in enumerate(_estimates(vals)):
                    sq[kind][i] += (e - ref[i]) ** 2
        for i, name in enumerate(names):
            r, l = math.sqrt(sq['random'][i] / reps), math.sqrt(sq['lhs'][i] / reps)
            rows.append((n, name, r, l, r / l))
    return rows, dict(zip(names, ref))
