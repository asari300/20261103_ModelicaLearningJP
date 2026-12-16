"""Monte Carlo propagation of input uncertainty (S129), stdlib only.

Example 1 of chapter 33 (the gain 1/(W s) from a 2 K rise in 2 s with 1 W) is drawn in the same order as fig_identification
(temperature difference first, then power), so seed 34 and 1000 runs give the numbers of the chapter.  The second example
is the 1R1C room of chapter 33: its temperature at t = tau when the loss conductance G is uncertain.
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402
from learning import estimate_gain  # noqa: E402  (src/Python/controls, put on sys.path by fig_identification)

ident = idf.ident
SEED = 129
CH33_SEED = ident.SEED + 1          # the seed of the 1000 runs of example 1 in chapter 33 (34)
P_REL = ident.GAIN_P_REL            # 2 % half width of the power


def percentile(sorted_values, p):
    return ident.percentile(sorted_values, p)


def gain_samples(n, rng, dist='uniform', p_rel=P_REL, half=ident.HALF):
    """n values of estimate_gain(20, 20 + dT, 2 s, P) with dT = 2 K + error and P = 1 W (1 + error), drawn dT first then P.
    dist 'uniform': errors uniform on +-half and +-p_rel.  'normal': normal errors with the same standard deviations.
    'normal2': normal errors whose standard deviations are half the half widths (so the half width is 2 sigma)."""
    sd = {'normal': 1.0 / math.sqrt(3.0), 'normal2': 0.5}.get(dist)
    out = []
    for _ in range(n):
        if sd is None:
            e1, e2 = 2.0 * rng.random() - 1.0, 2.0 * rng.random() - 1.0
            e1, e2 = e1 * half, e2 * p_rel
        else:
            e1, e2 = rng.gauss(0.0, sd * half), rng.gauss(0.0, sd * p_rel)
        out.append(estimate_gain(20.0, 22.0 + e1, 2.0, 1.0 + e2))
    return out


def exact_mean_gain(p_rel=P_REL):
    """E[g] = E[dT] / 2 s * E[1/P]: E[dT] = 2 K, E[1/P] = ln((1 + a) / (1 - a)) / (2 a) for P uniform on 1 +- a."""
    return math.log((1 + p_rel) / (1 - p_rel)) / (2 * p_rel)


def exact_std(p_rel=P_REL, half=ident.HALF):
    """Standard deviation of g = dT / (2 s P) for dT uniform on 2 +- half K and P uniform on 1 +- p_rel: E[g^2] = E[dT^2] E[1/P^2] / 4."""
    e_dt2 = 4.0 + half ** 2 / 3.0
    e_g2 = e_dt2 / (1.0 - p_rel ** 2) / 4.0
    return math.sqrt(e_g2 - exact_mean_gain(p_rel) ** 2)


def error_table(sizes=(10, 100, 1000, 10000), reps=200, seed=SEED):
    """For each sample size n: the root mean square error of the Monte Carlo mean against the exact mean (reps independent seeds),
    sigma / sqrt(n) with sigma the standard deviation of one draw, and the relative scatter of the estimated standard deviation."""
    exact = exact_mean_gain()
    sigma = exact_std()
    rows = []
    for n in sizes:
        means, sds = [], []
        for k in range(reps):
            s = gain_samples(n, random.Random(seed + k))
            means.append(statistics.fmean(s))
            sds.append(statistics.stdev(s))
        rmse = math.sqrt(sum((m - exact) ** 2 for m in means) / reps)
        rows.append({'n': n, 'rmse': rmse, 'theory': sigma / math.sqrt(n), 'sd_scatter': statistics.stdev(sds) / sigma})
    return rows, sigma


def distribution_table(n=10000, seed=SEED):
    """The same output for three assumptions of the input distribution: std, 2.5 %, 97.5 %, smallest and largest of n draws."""
    rows = []
    for dist in ('uniform', 'normal', 'normal2'):
        s = sorted(gain_samples(n, random.Random(seed), dist))
        rows.append({'dist': dist, 'std': statistics.stdev(s), 'lo': percentile(s, 0.025), 'hi': percentile(s, 0.975), 'min': s[0], 'max': s[-1]})
    return rows


def linearisation_table(p_rels=(0.02, 0.2, 0.5), n=100000, seed=SEED):
    """First order propagation (the quadrature of chapter 33: relative standard uncertainties of dT and P added in quadrature) against
    Monte Carlo (n draws) when the power uncertainty p_rel grows.  The shift is the mean of the draws minus the nominal gain 1."""
    rows = []
    for a in p_rels:
        s = gain_samples(n, random.Random(seed), p_rel=a)
        linear = math.hypot(ident.HALF / 2.0 / math.sqrt(3.0), a / math.sqrt(3.0))
        rows.append({'p_rel': a, 'linear': linear, 'mc': statistics.stdev(s), 'exact': exact_std(a), 'shift': statistics.fmean(s) - 1.0})
    return rows
