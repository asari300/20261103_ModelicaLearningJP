"""Bayesian estimation of the chapter 33 room (S142), stdlib only.

L2-5: the linear Gaussian posterior of the (ln G, ln C) fit of L1-3 (a Gaussian prior is the Tikhonov term of L2-1), a random walk
Metropolis sampler for the non-linear posterior, its diagnostics (acceptance, autocorrelation time, effective sample size, R-hat),
the ridge of the posterior for a short data window and the exactly flat direction of the (Q, G, C) fit, and the coverage of credible intervals.

The room, the synthetic measurement (uniform noise +-0.2 K) and the closed form response are those of fig_identification (through identify).
The noise is uniform, the likelihood below is Gaussian with the same standard deviation: a deliberate mismatch that the page says out loud.
Random numbers: random.Random(seed).random() only (Gaussian draws by Box-Muller from two such numbers).
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402
import lsq  # noqa: E402

ident = idf.ident
SEED = 142
SIGMA = idf.SIGMA                                    # standard deviation of the +-0.2 K uniform noise, 0.115 K
PRIOR_MEAN = (math.log(idf.START[0]), math.log(idf.START[1]))   # the L1-3 starting guess (60 W/K, 1.6e6 J/K), in logarithms
PRIOR_SD = 1.0                                       # a factor e on each parameter: vague
TRUTH = (math.log(ident.G), math.log(ident.C))
WINDOWS = (1800, 3600, 7200, 21600)
SHORT = 3600                                         # the window of the ridge: 7 points, L1-3 predicts sd(G) 38 %
Z90 = 1.6448536269514722                             # 95 % point of the standard normal


# --- small linear algebra --------------------------------------------------------------------------------------

def cholesky(a):
    """Lower triangle L with L L^T = a (a symmetric positive definite, small).  Raises ValueError when a pivot is not positive."""
    n = len(a)
    low = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = a[i][j] - math.sumprod(low[i][:j], low[j][:j])
            if i == j:
                if s <= 0.0:
                    raise ValueError('matrix is not positive definite')
                low[i][i] = math.sqrt(s)
            else:
                low[i][j] = s / low[j][j]
    return low


def forward(low, b):
    """Solve L x = b."""
    x = []
    for i, row in enumerate(low):
        x.append((b[i] - math.sumprod(row[:i], x)) / row[i])
    return x


def chol_solve(low, b):
    """Solve (L L^T) x = b."""
    y = forward(low, b)
    n = len(y)
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (y[i] - sum(low[k][i] * x[k] for k in range(i + 1, n))) / low[i][i]
    return x


def inverse(a):
    n = len(a)
    cols = [idf.solve(a, [1.0 if i == k else 0.0 for i in range(n)]) for k in range(n)]
    return [[cols[k][i] for k in range(n)] for i in range(n)]


# --- the model and the posterior -------------------------------------------------------------------------------

def residual_start(ts, y, g, c):
    return [v - ident.response(t, c, g) for t, v in zip(ts, y)]


def log_posterior(theta, ts, y, sigma=SIGMA, mean=PRIOR_MEAN, tau=PRIOR_SD):
    """ln of likelihood x prior up to a constant: -SSE / (2 sigma^2) - |theta - mean|^2 / (2 tau^2), theta = (ln G, ln C)."""
    try:
        g, c = math.exp(theta[0]), math.exp(theta[1])
        a, k = ident.Q / g, g / c
        sse = sum((v - (ident.TOUT + a * (1.0 - math.exp(-t * k)))) ** 2 for t, v in zip(ts, y))
    except OverflowError:
        return -math.inf
    return -sse / (2.0 * sigma ** 2) - sum((th - m) ** 2 for th, m in zip(theta, mean)) / (2.0 * tau ** 2)


def log_likelihood(theta, ts, y, sigma=SIGMA):
    return log_posterior(theta, ts, y, sigma, mean=theta, tau=1.0)


def linear_posterior(j, res, sigma=SIGMA, tau=PRIOR_SD):
    """Linear Gaussian model res = J d + noise, prior d ~ N(0, tau^2 I): posterior mean and covariance of d,
    mean = (J^T J + (sigma/tau)^2 I)^-1 J^T res, cov = sigma^2 (J^T J + (sigma/tau)^2 I)^-1.  tau = inf is the flat prior."""
    n = len(j[0])
    prior = 0.0 if math.isinf(tau) else 1.0 / tau ** 2
    a = [[sum(r[p] * r[q] for r in j) / sigma ** 2 + (prior if p == q else 0.0) for q in range(n)] for p in range(n)]
    cov = inverse(a)
    rhs = [sum(r[p] * e for r, e in zip(j, res)) / sigma ** 2 for p in range(n)]
    return [sum(cov[p][q] * rhs[q] for q in range(n)) for p in range(n)], cov


def map_estimate(ts, y, sigma=SIGMA, mean=PRIOR_MEAN, tau=PRIOR_SD, iterations=60):
    """Maximum a posteriori (ln G, ln C): Gauss-Newton on SSE/sigma^2 + |theta - mean|^2/tau^2 with step halving."""
    th = list(mean)
    lp = log_posterior(th, ts, y, sigma, mean, tau)
    for _ in range(iterations):
        g, c = math.exp(th[0]), math.exp(th[1])
        j = idf.jacobian(ts, g, c)
        res = residual_start(ts, y, g, c)
        a = [[sum(r[p] * r[q] for r in j) / sigma ** 2 + (1.0 / tau ** 2 if p == q else 0.0) for q in range(2)] for p in range(2)]
        b = [sum(r[p] * e for r, e in zip(j, res)) / sigma ** 2 - (th[p] - mean[p]) / tau ** 2 for p in range(2)]
        step = idf.solve(a, b)
        scale = 1.0
        while scale > 1e-9:
            cand = [th[p] + scale * step[p] for p in range(2)]
            lq = log_posterior(cand, ts, y, sigma, mean, tau)
            if lq > lp:
                break
            scale /= 2.0
        else:
            break
        move = max(abs(scale * s) for s in step)
        th, lp = cand, lq
        if move < 1e-11:
            break
    return th


def subset(window, seed=None):
    ts = ident.sample_times()
    y = ident.measure(random.Random(ident.SEED if seed is None else seed))
    n = len([t for t in ts if t <= window])
    return ts[:n], y[:n]


# --- the linear Gaussian study ---------------------------------------------------------------------------------

def linear_study(windows=WINDOWS, tau=PRIOR_SD):
    """Per window: sd of ln G and ln C with a flat prior (= L1-3's sigma^2 (J^T J)^-1) and with the Gaussian prior,
    the difference between the posterior mean of one Gauss-Newton step from the prior mean and L2-1's Tikhonov step with lambda = sigma^2 / tau^2,
    and the maximum likelihood and maximum a posteriori fits of the one data set (seed 33)."""
    rows = []
    for w in windows:
        ts, y = subset(w)
        j_true = idf.jacobian(ts, ident.G, ident.C)
        flat_cov = linear_posterior(j_true, [0.0] * len(ts), tau=math.inf)[1]
        cov = linear_posterior(j_true, [0.0] * len(ts), tau=tau)[1]
        g0, c0 = idf.START
        j0 = idf.jacobian(ts, g0, c0)
        res0 = residual_start(ts, y, g0, c0)
        mean = linear_posterior(j0, res0, tau=tau)[0]
        tik = lsq.tikhonov(j0, res0, SIGMA ** 2 / tau ** 2)
        mle = idf.gauss_newton(ts, y, damped=True)
        th = map_estimate(ts, y)
        rows.append({'window': w, 'points': len(ts), 'flat_sd_g': math.sqrt(flat_cov[0][0]), 'flat_sd_c': math.sqrt(flat_cov[1][1]),
                     'post_sd_g': math.sqrt(cov[0][0]), 'post_sd_c': math.sqrt(cov[1][1]),
                     'tikhonov_gap': max(abs(a - b) for a, b in zip(mean, tik)),
                     'mle_g': mle['g'], 'mle_c': mle['c'], 'map_g': math.exp(th[0]), 'map_c': math.exp(th[1])})
    return rows


# --- the sampler ------------------------------------------------------------------------------------------------

class Normals:
    """Standard normal numbers from random() by the Box-Muller method (two numbers per pair of uniforms)."""

    def __init__(self, rng):
        self.rng, self.spare = rng, None

    def __call__(self):
        if self.spare is not None:
            z, self.spare = self.spare, None
            return z
        r = math.sqrt(-2.0 * math.log(1.0 - self.rng.random()))
        a = 2.0 * math.pi * self.rng.random()
        self.spare = r * math.sin(a)
        return r * math.cos(a)


def metropolis(logp, start, low, steps, rng):
    """Random walk Metropolis: proposal x + L z with z standard normal, accept with probability min(1, p'/p).
    low is the Cholesky factor of the proposal covariance.  Returns (chain of tuples, acceptance rate)."""
    draw = Normals(rng)
    d = len(start)
    x = list(start)
    lp = logp(x)
    chain, accepted = [], 0
    for _ in range(steps):
        e = [draw() for _ in range(d)]
        prop = [x[i] + math.sumprod(low[i][:i + 1], e[:i + 1]) for i in range(d)]
        lq = logp(prop)
        if math.log(1.0 - rng.random()) < lq - lp:
            x, lp = prop, lq
            accepted += 1
        chain.append(tuple(x))
    return chain, accepted / steps


def iso(step, d=2):
    return [[step if i == j else 0.0 for j in range(d)] for i in range(d)]


def tuned(cov):
    """The proposal shaped like the posterior: scale 2.38 / sqrt(d) times the Cholesky factor of the linear posterior covariance
    (the choice that is optimal for a Gaussian target in the limit of many dimensions, Roberts, Gelman and Gilks 1997)."""
    d = len(cov)
    f = 2.38 / math.sqrt(d)
    return [[f * v for v in row] for row in cholesky(cov)]


def autocorrelation_time(x):
    """Integrated autocorrelation time, 1 + 2 sum rho_k, summed over pairs rho_2m + rho_2m+1 while the pair sum is positive
    (Geyer's initial positive sequence)."""
    n = len(x)
    m = sum(x) / n
    xc = [v - m for v in x]
    var = math.sumprod(xc, xc) / n
    if var == 0.0:
        return float(n)
    total, k = 0.0, 0
    while 2 * k + 1 < n // 3:
        pair = sum(math.sumprod(xc[:n - lag], xc[lag:]) / (n * var) for lag in (2 * k, 2 * k + 1))
        if pair <= 0.0:
            break
        total += pair
        k += 1
    return max(1.0, -1.0 + 2.0 * total)


def effective_size(x):
    return len(x) / autocorrelation_time(x)


def r_hat(chains):
    """Gelman-Rubin potential scale reduction factor of equally long chains of one quantity."""
    m, n = len(chains), len(chains[0])
    means = [sum(c) / n for c in chains]
    within = sum(sum((v - mu) ** 2 for v in c) / (n - 1) for c, mu in zip(chains, means)) / m
    grand = sum(means) / m
    between = n * sum((mu - grand) ** 2 for mu in means) / (m - 1)
    return math.sqrt(((n - 1) / n * within + between / n) / within)


def quantile(sorted_values, p):
    k = p * (len(sorted_values) - 1)
    lo = int(math.floor(k))
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (k - lo) * (sorted_values[hi] - sorted_values[lo])


def column(chain, i):
    return [s[i] for s in chain]


def moments(samples):
    """Mean, standard deviation of each column and the correlation of the first two (samples: list of tuples)."""
    n = len(samples)
    d = len(samples[0])
    mean = [sum(s[i] for s in samples) / n for i in range(d)]
    cov = [[sum((s[p] - mean[p]) * (s[q] - mean[q]) for s in samples) / (n - 1) for q in range(d)] for p in range(d)]
    return mean, cov


# --- experiments ------------------------------------------------------------------------------------------------

STEPS = 10000
BURN = 1000


def posterior_setup(window=SHORT, seed=None):
    ts, y = subset(window, seed)
    th = map_estimate(ts, y)
    g, c = math.exp(th[0]), math.exp(th[1])
    j = idf.jacobian(ts, g, c)
    cov = linear_posterior(j, [0.0] * len(ts))[1]
    return ts, y, th, cov


def proposal_study(window=SHORT, steps=STEPS, burn=BURN, isotropic=(0.02, 0.1, 0.4, 1.5)):
    """One chain of `steps` Metropolis steps per proposal, started at the MAP: isotropic Gaussian steps of several sizes, and the tuned one.
    Acceptance rate, effective sample sizes of ln G and ln C (after `burn`), and the mean of the chain's ln G."""
    ts, y, th, cov = posterior_setup(window)
    logp = lambda t: log_posterior(t, ts, y)
    rows = []
    for name, low in [(f'iso{s:g}', iso(s)) for s in isotropic] + [('tuned', tuned(cov))]:
        chain, acc = metropolis(logp, th, low, steps, random.Random(SEED))
        post = chain[burn:]
        rows.append({'proposal': name, 'acceptance': acc, 'ess_g': effective_size(column(post, 0)), 'ess_c': effective_size(column(post, 1)),
                     'tau_g': autocorrelation_time(column(post, 0))})
    return rows


def posterior_chains(window=SHORT, chains=4, steps=STEPS, burn=BURN, seed=SEED):
    """`chains` tuned chains from over-dispersed starts (the MAP plus 4 posterior sd along the weak and the strong axis, signs alternating).
    Returns dict with the chains after burn-in, acceptance rates, R-hat, effective sizes, the posterior summary and the MAP and linear sd."""
    ts, y, th, cov = posterior_setup(window)
    logp = lambda t: log_posterior(t, ts, y)
    low = tuned(cov)
    sd = [math.sqrt(cov[0][0]), math.sqrt(cov[1][1])]
    starts = [(th[0] + 4.0 * sd[0] * sa, th[1] + 4.0 * sd[1] * sb) for sa, sb in ((1, 1), (-1, -1), (1, -1), (-1, 1))][:chains]
    out, rates = [], []
    for k, s in enumerate(starts):
        chain, acc = metropolis(logp, s, low, steps, random.Random(seed + k))
        out.append(chain[burn:])
        rates.append(acc)
    return {'chains': out, 'acceptance': rates, 'map': th, 'cov': cov, 'ts': ts, 'y': y,
            'rhat_g': r_hat([column(c, 0) for c in out]), 'rhat_c': r_hat([column(c, 1) for c in out]),
            'ess_g': sum(effective_size(column(c, 0)) for c in out), 'ess_c': sum(effective_size(column(c, 1)) for c in out)}


def summarize(chains, linear_cov):
    """Posterior summary of pooled chains in the original units, against the linear Gaussian approximation."""
    pooled = [s for c in chains for s in c]
    mean, cov = moments(pooled)
    gs = sorted(math.exp(s[0]) for s in pooled)
    cs = sorted(math.exp(s[1]) for s in pooled)
    centred = [[s[i] - mean[i] for i in range(2)] for s in pooled[::10]]
    scale = 1.0 / math.sqrt(len(centred) - 1)
    sing = lsq.jacobi_svd([[scale * v for v in r] for r in centred])
    return {'mean': mean, 'sd': [math.sqrt(cov[0][0]), math.sqrt(cov[1][1])], 'corr': cov[0][1] / math.sqrt(cov[0][0] * cov[1][1]),
            'g_lo': quantile(gs, 0.05), 'g_med': quantile(gs, 0.5), 'g_hi': quantile(gs, 0.95),
            'c_lo': quantile(cs, 0.05), 'c_med': quantile(cs, 0.5), 'c_hi': quantile(cs, 0.95),
            'lin_sd': [math.sqrt(linear_cov[0][0]), math.sqrt(linear_cov[1][1])],
            'axis_sd': sing[0], 'axis_dir': sing[2][0], 'axis_ratio': sing[0][0] / sing[0][1],
            'g_hi_over_lo': quantile(gs, 0.95) / quantile(gs, 0.05)}


def room3_log_posterior(ts, y, sigma=SIGMA, tau=PRIOR_SD):
    """The (Q, G, C) fit: T depends only on Q/G and G/C, so the likelihood is flat along (1, 1, 1) in (ln Q, ln G, ln C)."""
    mean = (math.log(0.8 * ident.Q), PRIOR_MEAN[0], PRIOR_MEAN[1])

    def f(theta):
        try:
            q, g, c = (math.exp(v) for v in theta)
            sse = sum((v - (ident.TOUT + q / g * (1.0 - math.exp(-t * g / c)))) ** 2 for t, v in zip(ts, y))
        except OverflowError:
            return -math.inf
        return -sse / (2.0 * sigma ** 2) - sum((th - m) ** 2 for th, m in zip(theta, mean)) / (2.0 * tau ** 2)
    return f, mean


def null_study(steps=10000, burn=1000, chains=3):
    """Metropolis for the rank two (Q, G, C) fit on the full 37 points: the posterior along the null direction (1, 1, 1)/sqrt(3) is the prior."""
    ts = ident.sample_times()
    y = ident.measure(random.Random(ident.SEED))
    logp, mean = room3_log_posterior(ts, y)
    theta0 = (math.log(ident.Q), TRUTH[0], TRUTH[1])
    j = lsq.room3_jacobian(ts, ident.Q, ident.G, ident.C)
    cov = linear_posterior(j, [0.0] * len(ts))[1]
    low = tuned(cov)
    pooled = []
    rates = []
    for k in range(chains):
        s = tuple(theta0[i] + (k - 1) * 0.5 for i in range(3))
        chain, acc = metropolis(logp, s, low, steps, random.Random(SEED + 10 + k))
        pooled += chain[burn:]
        rates.append(acc)
    m, c = moments(pooled)
    centred = [[s[i] - m[i] for i in range(3)] for s in pooled[::10]]
    scale = 1.0 / math.sqrt(len(centred) - 1)
    sing, _, v = lsq.jacobi_svd([[scale * x for x in r] for r in centred])
    null = [1.0 / math.sqrt(3.0)] * 3
    along = [sum(s[i] * null[i] for i in range(3)) for s in pooled]
    mean_along = sum(along) / len(along)
    sd_along = math.sqrt(sum((a - mean_along) ** 2 for a in along) / (len(along) - 1))
    return {'axis_sd': sing, 'axis_null': [abs(x) for x in v[0]], 'sd_along_null': sd_along, 'prior_sd': PRIOR_SD,
            'acceptance': sum(rates) / len(rates), 'n': len(pooled)}


COVERAGE_RUNS = 60
COVERAGE_STEPS = 4000
COVERAGE_BURN = 500


def coverage_study(runs=COVERAGE_RUNS, window=SHORT, steps=COVERAGE_STEPS, burn=COVERAGE_BURN, seed=1000):
    """Each of `runs` noise realisations (seed + k): the maximum likelihood fit (L1-3), the MAP, the posterior mean and the 90 % central
    credible interval of G and C from a tuned chain; counts how often the true value is inside, and the errors of the point estimates."""
    hits_g = hits_c = hits_lin_g = hits_lin_c = 0
    err_mle, err_mean, widths_g = [], [], []
    err_mle_c, err_mean_c = [], []
    for k in range(runs):
        ts, y, th, cov = posterior_setup(window, seed + k)
        chain, _ = metropolis(lambda t: log_posterior(t, ts, y), th, tuned(cov), steps, random.Random(seed + k))
        post = chain[burn:]
        lg, lc = sorted(column(post, 0)), sorted(column(post, 1))
        lo_g, hi_g, lo_c, hi_c = quantile(lg, 0.05), quantile(lg, 0.95), quantile(lc, 0.05), quantile(lc, 0.95)
        hits_g += lo_g <= TRUTH[0] <= hi_g
        hits_c += lo_c <= TRUTH[1] <= hi_c
        sd = [math.sqrt(cov[0][0]), math.sqrt(cov[1][1])]
        hits_lin_g += abs(th[0] - TRUTH[0]) <= Z90 * sd[0]
        hits_lin_c += abs(th[1] - TRUTH[1]) <= Z90 * sd[1]
        mle = idf.gauss_newton(ts, y, damped=True)
        err_mle.append(abs(math.log(mle['g']) - TRUTH[0]))
        err_mle_c.append(abs(math.log(mle['c']) - TRUTH[1]))
        err_mean.append(abs(sum(column(post, 0)) / len(post) - TRUTH[0]))
        err_mean_c.append(abs(sum(column(post, 1)) / len(post) - TRUTH[1]))
        widths_g.append(math.exp(hi_g - lo_g))
    med = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else (sorted(v)[len(v) // 2 - 1] + sorted(v)[len(v) // 2]) / 2.0
    return {'runs': runs, 'hits_g': hits_g, 'hits_c': hits_c, 'hits_lin_g': hits_lin_g, 'hits_lin_c': hits_lin_c,
            'median_err_mle_g': med(err_mle), 'median_err_mean_g': med(err_mean), 'median_err_mle_c': med(err_mle_c),
            'median_err_mean_c': med(err_mean_c), 'median_width_g': med(widths_g), 'max_err_mle_g': max(err_mle), 'max_err_mean_g': max(err_mean)}


def reproducibility(window=SHORT, seeds=(SEED, SEED + 1, SEED + 2, SEED + 3), steps=STEPS, burn=BURN):
    """The posterior mean and sd of ln G from independent chains with different seeds (tuned proposal, same data)."""
    ts, y, th, cov = posterior_setup(window)
    low = tuned(cov)
    rows = []
    for s in seeds:
        chain, acc = metropolis(lambda t: log_posterior(t, ts, y), th, low, steps, random.Random(s))
        post = column(chain[burn:], 0)
        mean = sum(post) / len(post)
        rows.append({'seed': s, 'mean': mean, 'sd': math.sqrt(sum((v - mean) ** 2 for v in post) / (len(post) - 1)), 'acceptance': acc})
    return rows


if __name__ == '__main__':
    import time
    t = time.time()
    for r in linear_study():
        print(r)
    print('linear', time.time() - t)
    t = time.time()
    for r in proposal_study():
        print(r)
    print('proposals', time.time() - t)
    t = time.time()
    pc = posterior_chains()
    print(pc['acceptance'], pc['rhat_g'], pc['rhat_c'], pc['ess_g'], pc['ess_c'])
    s = summarize(pc['chains'], pc['cov'])
    print(s)
    print('chains', time.time() - t)
    t = time.time()
    print(null_study())
    print('null', time.time() - t)
    t = time.time()
    print(coverage_study())
    print('coverage', time.time() - t)
    print(reproducibility())
