"""Multistart Nelder-Mead and differential evolution written out, tried on the Rastrigin function and on the chapter 33 sum of squares (S129), stdlib only.

Every trial takes its own random.Random(seed): the same seed gives the same trial, a different seed a different one.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402
import search as sr  # noqa: E402

ident = idf.ident
SEED = 129                          # session number; trial k uses SEED + k
LOW, HIGH = -5.12, 5.12             # box of the Rastrigin function
SUCCESS = 0.5                       # the smallest local minimum of the Rastrigin function is about 0.995, the global one is 0


def rastrigin(*x):
    """10 n + sum(x^2 - 10 cos(2 pi x)): global minimum 0 at the origin, a local minimum near every integer point."""
    return 10.0 * len(x) + sum(v * v - 10.0 * math.cos(2.0 * math.pi * v) for v in x)


def random_point(rng, n, low=LOW, high=HIGH):
    return [low + (high - low) * rng.random() for _ in range(n)]


def local_search(f, x0, rng=None, step=0.5, max_evals=2000):
    """One Nelder-Mead run from x0 (search.nelder_mead).  Returns (x, f(x), evaluations)."""
    x, fx, n, _ = sr.nelder_mead(f, x0, [step] * len(x0), max_evals=max_evals)
    return x, fx, n


def multistart(f, n, budget, rng, step=0.5, low=LOW, high=HIGH):
    """Nelder-Mead from random starts in the box until the budget of evaluations is used.  Returns best (x, f), evaluations, starts."""
    best, used, starts = None, 0, 0
    while used < budget:
        x, fx, ev = local_search(f, random_point(rng, n, low, high), step=step, max_evals=budget - used)
        used += ev
        starts += 1
        if best is None or fx < best[1]:
            best = (x, fx)
    return best, used, starts


def differential_evolution(f, n, pop, budget, rng, low=LOW, high=HIGH, F=0.5, CR=0.9, goal=1e-8):
    """DE/rand/1/bin (Storn and Price): for each member three others a, b, c give the mutant a + F (b - c); crossover with probability CR
    (one coordinate always taken from the mutant); the trial replaces the member when it is not worse.  Stops at the budget of
    evaluations or when the best value is below goal.  Returns best (x, f), evaluations, generations."""
    xs = [random_point(rng, n, low, high) for _ in range(pop)]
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
                trial.append(min(high, max(low, v)))
            ft = f(*trial)
            used += 1
            if ft <= fs[i]:
                xs[i], fs[i] = trial, ft
    k = min(range(pop), key=lambda i: fs[i])
    return (xs[k], fs[k]), used, gen


def trials(method, reps=200, seed=SEED):
    """method(rng) -> (best f, evaluations).  Success rate and the evaluations of every trial."""
    results = [method(random.Random(seed + k)) for k in range(reps)]
    ok = [e for fx, e in results if fx < SUCCESS]
    return {'success': len(ok) / reps, 'evals_all': [e for _, e in results], 'f': [fx for fx, _ in results], 'evals_ok': ok}


# --- the experiments of the page ----------------------------------------------------------------------------------

def _median(values):
    s = sorted(values)
    return s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2.0


def _one_start(n):
    def method(rng):
        x, fx, ev = local_search(rastrigin, random_point(rng, n))
        return fx, ev
    return method


def _multistart(n, budget):
    def method(rng):
        (_, fx), used, _ = multistart(rastrigin, n, budget, rng)
        return fx, used
    return method


def _de(n, pop, budget):
    def method(rng):
        (_, fx), used, _ = differential_evolution(rastrigin, n, pop, budget, rng)
        return fx, used
    return method


# (label, dimension, methods) of the study: one start, multistart and differential evolution at several budgets.
STUDY_2 = (('NM 1 start', 2, None, _one_start(2)),
           ('multistart', 2, 200, _multistart(2, 200)), ('multistart', 2, 1000, _multistart(2, 1000)), ('multistart', 2, 2000, _multistart(2, 2000)),
           ('DE pop 20', 2, 200, _de(2, 20, 200)), ('DE pop 20', 2, 500, _de(2, 20, 500)),
           ('DE pop 20', 2, 1000, _de(2, 20, 1000)), ('DE pop 20', 2, 2000, _de(2, 20, 2000)))
STUDY_5 = (('multistart', 5, 10000, _multistart(5, 10000)), ('DE pop 20', 5, 10000, _de(5, 20, 10000)), ('DE pop 50', 5, 10000, _de(5, 50, 10000)))


def study(reps_2=200, reps_5=40, seed=SEED):
    """Success rate (final value below SUCCESS) and median evaluations of every method, over reps independent seeds."""
    rows = []
    for plan, reps in ((STUDY_2, reps_2), (STUDY_5, reps_5)):
        for label, n, budget, method in plan:
            r = trials(method, reps, seed)
            rows.append({'method': label, 'dim': n, 'budget': budget, 'reps': reps, 'success': r['success'], 'median_evals': _median(r['evals_all'])})
    return rows


def failing_seed(n=2, pop=20, budget=1000, seed=SEED, reps=200):
    """The first seed of the study whose differential evolution run ends in a local minimum, run again with the same seed."""
    for k in range(reps):
        (x, fx), used, gen = differential_evolution(rastrigin, n, pop, budget, random.Random(seed + k))
        if fx >= SUCCESS:
            again = differential_evolution(rastrigin, n, pop, budget, random.Random(seed + k))[0][1]
            other = differential_evolution(rastrigin, n, pop, budget, random.Random(seed + k + 1))[0][1]
            return {'seed': seed + k, 'f': fx, 'evals': used, 'again': again, 'next_seed_f': other}
    return None


def room_multistart(starts=20, seed=SEED):
    """Nelder-Mead in (ln G, ln C) from log-uniform random starts (G 20...500, C 2e5...5e6) on the chapter 33 sum of squares (one valley)."""
    ts, y = sr.data()
    f = lambda a, b: idf.sse_gc(ts, y, math.exp(a), math.exp(b))
    rng = random.Random(seed)
    rows = []
    for _ in range(starts):
        x0 = [math.log(20.0) + rng.random() * math.log(25.0), math.log(2e5) + rng.random() * math.log(25.0)]
        x, fx, ev, _ = sr.nelder_mead(f, x0, [0.1, 0.1])
        rows.append({'g': math.exp(x[0]), 'c': math.exp(x[1]), 'sse': fx, 'evals': ev})
    return rows
