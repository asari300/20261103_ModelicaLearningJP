"""Optimization under an uncertain parameter: the heater size of the chapter 36 room with an uncertain insulation R (S157), stdlib only.

The decision is the heater limit `cap` (kW).  The room is mpcday.day (the one-step MPC with the weight 0.002 for the whole day, as in chapter 36); the heat
resistance R of the envelope is uncertain, uniform on [2, 4] K/kW (3 K/kW is the nominal value of chapter 36).  The cost of one day is
J(cap, R) = KAPPA * cap + 30 E + 3 S2 [yen], with KAPPA yen per kW of heater and day standing for the capital cost.
Four ways to choose cap are compared: the nominal R, the sample average (SAA: minimise the mean over N sampled R), the worst case over the same sample,
and the chance constraint 'S2 <= LIMIT with probability 0.9' on the sample.  Random numbers: random.Random(seed).random() only.
"""
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe  # noqa: E402
import mpcday  # noqa: E402

KAPPA = 100.0                       # yen / (kW day)
W = 0.002                           # the MPC weight of chapter 36's controller
R_RANGE = (2.0, 4.0)
R_NOMINAL = 3.0
CAPS = tuple(1.0 + 0.25 * i for i in range(37))     # 1 .. 10 kW
LIMIT = 80.0                        # K^2 h, the squared deviation that the owner accepts
SEED = 157
_CACHE = {}


def day(cap, r):
    """(cost J, S2) of one day; cached because the same (cap, R) is asked many times."""
    key = (cap, r)
    if key not in _CACHE:
        with doe.patched(cap=cap):
            e, _, sq = mpcday.day(W, W, r)
        _CACHE[key] = (KAPPA * cap + mpcday.PRICE * e + mpcday.LAMBDA * sq, sq)
    return _CACHE[key]


def scenarios(n, seed):
    rng = random.Random(seed)
    return [R_RANGE[0] + (R_RANGE[1] - R_RANGE[0]) * rng.random() for _ in range(n)]


def choose(sample, rule):
    """The cap (from CAPS) chosen by rule 'nominal', 'mean', 'worst' or 'chance' on the sampled R."""
    if rule == 'nominal':
        return min(CAPS, key=lambda c: day(c, R_NOMINAL)[0])
    if rule == 'mean':
        return min(CAPS, key=lambda c: statistics.fmean(day(c, r)[0] for r in sample))
    if rule == 'worst':
        return min(CAPS, key=lambda c: max(day(c, r)[0] for r in sample))
    ok = [c for c in CAPS if sum(day(c, r)[1] <= LIMIT for r in sample) >= 0.9 * len(sample)]
    return min(ok, key=lambda c: statistics.fmean(day(c, r)[0] for r in sample)) if ok else None


def percentile(values, p):
    v = sorted(values)
    return v[min(len(v) - 1, int(p * len(v)))]


def evaluate(cap, test):
    """Out of sample performance of a cap on the R values `test`."""
    j = [day(cap, r)[0] for r in test]
    return {'cap': cap, 'mean': statistics.fmean(j), 'p95': percentile(j, 0.95), 'worst': max(j),
            'within': sum(day(cap, r)[1] <= LIMIT for r in test) / len(test)}


def compare(n=20, n_test=2000):
    sample, test = scenarios(n, SEED), scenarios(n_test, SEED + 1)
    rows = []
    for rule in ('nominal', 'mean', 'worst', 'chance'):
        cap = choose(sample, rule)
        rows.append({'rule': rule, **evaluate(cap, test)})
    perfect = statistics.fmean(min(day(c, r)[0] for c in CAPS) for r in test)    # knowing R before choosing the cap
    return rows, perfect


def sample_size_study(sizes=(5, 10, 20, 40, 100), reps=30, n_test=2000):
    """Cap chosen by the sample average for `reps` independent samples of each size: its median and range, and the optimism (in sample minus out of sample mean)."""
    test = scenarios(n_test, SEED + 1)
    rows = []
    for n in sizes:
        caps, gaps, losses = [], [], []
        for k in range(reps):
            sample = scenarios(n, SEED + 100 * n + k + 10)
            cap = choose(sample, 'mean')
            caps.append(cap)
            gaps.append(statistics.fmean(day(cap, r)[0] for r in test) - statistics.fmean(day(cap, r)[0] for r in sample))
            losses.append(evaluate(cap, test)['mean'])
        rows.append({'n': n, 'median_cap': statistics.median(caps), 'min_cap': min(caps), 'max_cap': max(caps),
                     'optimism': statistics.median(gaps), 'median_loss': statistics.median(losses)})
    return rows
