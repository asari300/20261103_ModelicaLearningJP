"""Parallel evaluation of an optimizer: generation-parallel differential evolution and batch Bayesian optimization (S157), stdlib only.

Differential evolution here uses random.Random(seed).random() only (the DE of L1-6 uses sample and randrange, whose sequences may change with the
Python version).  `deferred=True` builds every trial of a generation from the population of the start of the generation, so the evaluations of one
generation are independent and can go to a pool; `deferred=False` replaces a member at once and the next trial sees it (the DE of L1-6): a chain
of dependent evaluations.  The result of a deferred run does not depend on how the evaluations are mapped (map or multiprocessing.Pool.map): the
random numbers are drawn in the parent and the objective is deterministic.
saa_cost is the heavy objective of the timing (the mean cost of one design over SAMPLES uncertain insulation values, 300 days of the room).
"""
import functools
import math
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpbo  # noqa: E402
import mpcday  # noqa: E402
import robust  # noqa: E402

SAMPLES = 300


def _pick(rng, pop, skip):
    """Three distinct member indices different from `skip` (random() only)."""
    out = []
    while len(out) < 3:
        k = int(rng.random() * pop)
        if k != skip and k not in out:
            out.append(k)
    return out


def de(f, bounds, pop, generations, seed, mapper=map, deferred=True, F=0.5, CR=0.9):
    """DE/rand/1/bin.  Returns best x, best f, evaluations, the best value after each generation (index 0 = the first population)."""
    rng = random.Random(seed)
    n = len(bounds)
    xs = [[lo + (hi - lo) * rng.random() for lo, hi in bounds] for _ in range(pop)]
    fs = list(mapper(f, xs))
    used, history = pop, [min(fs)]

    def trial_for(i, base):
        a, b, c = _pick(rng, pop, i)
        forced = int(rng.random() * n)
        t = []
        for j, (lo, hi) in enumerate(bounds):
            v = base[a][j] + F * (base[b][j] - base[c][j]) if (rng.random() < CR or j == forced) else base[i][j]
            t.append(min(hi, max(lo, v)))
        return t

    for _ in range(generations):
        if deferred:
            trials = [trial_for(i, xs) for i in range(pop)]
            ft = list(mapper(f, trials))
            used += pop
            for i in range(pop):
                if ft[i] <= fs[i]:
                    xs[i], fs[i] = trials[i], ft[i]
        else:
            for i in range(pop):
                t = trial_for(i, xs)
                v = f(t)
                used += 1
                if v <= fs[i]:
                    xs[i], fs[i] = t, v
        history.append(min(fs))
    k = min(range(pop), key=lambda i: fs[i])
    return xs[k], fs[k], used, history


# --- the cheap comparison and the heavy objective ---------------------------------------------------------------------

PROBLEMS = {'room': gpbo.room_unit, 'rastrigin': gpbo.rastrigin_unit}


def synchronous_study(problem, pop=12, generations=20, seeds=50, seed0=157000):
    """Median and worst best value after pop * (generations + 1) evaluations, deferred against immediate replacement, over `seeds` runs."""
    out = {}
    for name, deferred in (('deferred', True), ('immediate', False)):
        best = [de(PROBLEMS[problem], [(0.0, 1.0)] * 2, pop, generations, seed0 + k, deferred=deferred)[1] for k in range(seeds)]
        out[name] = {'median': statistics.median(best), 'worst': max(best), 'best': min(best), 'evals': pop * (generations + 1)}
    return out


_R = robust.scenarios(SAMPLES, robust.SEED + 7)


def saa_cost_n(n, x):
    """Mean cost of the design x = (cap kW, log10 of the MPC weight) over the first n insulation values (n = 300 takes about 20 ms)."""
    cap, a = x
    w = 10.0 ** a
    total = 0.0
    with robust.doe.patched(cap=cap):
        for r in _R[:n]:
            e, _, sq = mpcday.day(w, w, r)
            total += robust.KAPPA * cap + mpcday.PRICE * e + mpcday.LAMBDA * sq
    return total / n


def saa_cost(x):
    return saa_cost_n(SAMPLES, x)


BOUNDS = [(1.0, 10.0), (-4.0, 0.7)]


def wall_times(workers=4, pop=12, generations=10, n=SAMPLES):
    """Wall clock seconds of the same deferred DE with map and with a Pool of `workers`; also the results (they must be equal).  Machine dependent."""
    import multiprocessing
    f = functools.partial(saa_cost_n, n)
    t = time.perf_counter()
    serial = de(f, BOUNDS, pop, generations, 157, mapper=map)
    t_serial = time.perf_counter() - t
    t = time.perf_counter()
    with multiprocessing.Pool(workers) as pool:
        t_start = time.perf_counter() - t
        pooled = de(f, BOUNDS, pop, generations, 157, mapper=pool.map)
    t_pool = time.perf_counter() - t
    return serial, pooled, t_serial, t_pool, t_start


# --- batch Bayesian optimization -------------------------------------------------------------------------------------

def bayes_opt_batch(f, budget, rng, cands, batch, ell=0.2, believer=True, n_init=5):
    """Bayesian optimization (expected improvement, L2-6) that evaluates `batch` points per round.  The batch is picked one point at a time; with
    believer=True each picked point is entered into the GP at its own posterior mean (the 'kriging believer' of Ginsbourger et al.), so the next
    point is pushed away from it; with believer=False the `batch` points of the largest expected improvement are taken at once.
    Returns the values in the order of evaluation and the number of rounds (the initial design counts as one)."""
    chosen = []
    while len(chosen) < n_init:
        k = int(rng.random() * len(cands))
        if k not in chosen:
            chosen.append(k)
    raw = [f(cands[k]) for k in chosen]
    mean0 = sum(raw) / len(raw)
    sd0 = math.sqrt(sum((v - mean0) ** 2 for v in raw) / (len(raw) - 1)) or 1.0
    std = [(v - mean0) / sd0 for v in raw]
    rounds = 1
    while len(raw) < budget:
        gp = gpbo.GP(cands, ell)
        for k, v in zip(chosen, std):
            gp.add(k, v)
        best, taken, picks = min(std), set(chosen), []
        for _ in range(min(batch, budget - len(raw))):
            scores = [(gpbo.expected_improvement(gp.mean(c), math.sqrt(gp.var(c)), best), c) for c in range(len(cands)) if c not in taken]
            pick = max(scores)[1]
            picks.append(pick)
            taken.add(pick)
            if believer:
                gp.add(pick, gp.mean(pick))
        for p in picks:                        # the picks of one round are evaluated together (independent)
            y = f(cands[p])
            chosen.append(p)
            raw.append(y)
            std.append((y - mean0) / sd0)
        rounds += 1
    return raw, rounds


def batch_study(problem, budget=36, seeds=16, seed0=157000):
    """Median best value of the problem after `budget` evaluations for batch 1, batch 4 with the believer and batch 4 by the top 4 (L2-6's candidates)."""
    rows = []
    for batch, believer in ((1, True), (4, True), (4, False)):
        best, rounds = [], 0
        for k in range(seeds):
            rng = random.Random(seed0 + k)
            cands = gpbo.grid_candidates(2) if problem == 'room' else gpbo.random_candidates(2, 900, rng)
            raw, rounds = bayes_opt_batch(PROBLEMS[problem], budget, rng, cands, batch, believer=believer)
            best.append(min(raw))
        rows.append({'batch': batch, 'believer': believer, 'rounds': rounds, 'median': statistics.median(best), 'worst': max(best), 'best': min(best)})
    return rows


if __name__ == '__main__':
    print('samples  ms/eval  workers  serial s  pool s  pool start ms  speedup  same result  evaluations')
    for n in (5, 30, 300):
        for w in (2, 4):
            serial, pooled, ts, tp, t0 = wall_times(w, n=n)
            print(f'{n:7d} {ts / serial[2] * 1000:8.2f} {w:8d} {ts:9.2f} {tp:7.2f} {t0 * 1000:14.0f} {ts / tp:8.2f}  {serial == pooled}  {serial[2]}')
