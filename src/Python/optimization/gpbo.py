"""Gaussian process regression and Bayesian optimization, with the methods of L1-4 and L1-6 as the comparison (S142), stdlib only.

L2-6.  The kernel is the squared exponential exp(-|x - x'|^2 / (2 l^2)) on the unit cube with unit signal variance; y is standardised with the
mean and standard deviation of the first design and kept fixed.  The posterior is computed twice: `posterior` is the textbook form
(Cholesky of K + noise I, then forward and back substitution), `GP` updates the Cholesky factor row by row for a fixed set of candidate
points, so one more observation costs O(n M) for M candidates instead of O(M n^2).  The tests compare the two.
The decomposition of L2-1 (lsq.jacobi_svd) gives the condition number of K.  Bayesian optimization chooses its points from the candidates only
(a 20 x 20 midpoint grid for two variables, random points for more); the other methods search the continuous cube.
Random numbers: random.Random(seed).random() only, except differential_evolution of L1-6, which also uses sample and randrange.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bayes  # noqa: E402
import globalopt as go  # noqa: E402
import lsq  # noqa: E402
import mpcday  # noqa: E402
import search as sr  # noqa: E402

SEED = 142
NOISE = 1e-6                                    # nugget: the simulator is deterministic, this keeps the Cholesky factor stable
KAPPA = 2.0                                     # width of the confidence bound
ELLS = (0.05, 0.1, 0.2, 0.4, 0.8)               # length scales tried (unit cube)
BUDGET = 36
CHECKPOINTS = (9, 16, 25, 36)
REPS = 16


def kernel(x, y, ell):
    return math.exp(-math.dist(x, y) ** 2 / (2.0 * ell * ell))


# --- batch posterior (the formulas of the page) --------------------------------------------------------------------

def posterior(xs, ys, queries, ell, noise=NOISE):
    """Posterior mean and variance at the queries: mean = k*^T (K + noise I)^-1 y, var = k(x*, x*) - k*^T (K + noise I)^-1 k*.
    Also returns the log marginal likelihood -y^T (K + noise I)^-1 y / 2 - sum ln L_ii - n ln(2 pi) / 2."""
    n = len(xs)
    k = [[kernel(a, b, ell) + (noise if i == j else 0.0) for j, b in enumerate(xs)] for i, a in enumerate(xs)]
    low = bayes.cholesky(k)
    alpha = bayes.chol_solve(low, ys)
    means, variances = [], []
    for q in queries:
        ks = [kernel(q, x, ell) for x in xs]
        v = bayes.forward(low, ks)
        means.append(math.sumprod(ks, alpha))
        variances.append(max(0.0, 1.0 - math.sumprod(v, v)))
    log_ml = -0.5 * math.sumprod(ys, alpha) - sum(math.log(low[i][i]) for i in range(n)) - 0.5 * n * math.log(2.0 * math.pi)
    return means, variances, log_ml


def kernel_condition(xs, ell, noise=NOISE):
    """Condition number of K + noise I by the Jacobi SVD of L2-1."""
    k = [[kernel(a, b, ell) + (noise if i == j else 0.0) for j, b in enumerate(xs)] for i, a in enumerate(xs)]
    return lsq.condition(k)


def qr_alpha(xs, ys, ell, noise=NOISE):
    """alpha = (K + noise I)^-1 y by the Householder QR of L2-1 (to compare with the Cholesky solution)."""
    k = [[kernel(a, b, ell) + (noise if i == j else 0.0) for j, b in enumerate(xs)] for i, a in enumerate(xs)]
    return lsq.householder_qr(k, ys)[0]


# --- incremental posterior on a fixed candidate set -----------------------------------------------------------------

class GP:
    """Posterior at M fixed candidate points, updated when one of the candidates is observed.  vs[c] holds L^-1 k(X, c) (one entry per
    observation), z = L^-1 y, so mean(c) = vs[c] . z and var(c) = 1 - |vs[c]|^2."""

    def __init__(self, cands, ell, noise=NOISE):
        self.cands, self.ell, self.noise = cands, ell, noise
        self.vs = [[] for _ in cands]
        self.sq = [0.0] * len(cands)
        self.z = []
        self.log_det = 0.0                      # sum ln L_ii

    def add(self, index, y):
        l = list(self.vs[index])
        dd = 1.0 + self.noise - math.sumprod(l, l)
        d = math.sqrt(max(dd, 1e-12))
        self.z.append((y - math.sumprod(l, self.z)) / d)
        self.log_det += math.log(d)
        xi, ell2 = self.cands[index], 2.0 * self.ell * self.ell
        for c, x in enumerate(self.cands):
            v = (math.exp(-math.dist(xi, x) ** 2 / ell2) - math.sumprod(l, self.vs[c])) / d
            self.vs[c].append(v)
            self.sq[c] += v * v

    def mean(self, c):
        return math.sumprod(self.vs[c], self.z)

    def var(self, c):
        return max(0.0, 1.0 - self.sq[c])

    def log_marginal(self):
        return -0.5 * math.sumprod(self.z, self.z) - self.log_det - 0.5 * len(self.z) * math.log(2.0 * math.pi)


def normal_cdf(u):
    return 0.5 * (1.0 + math.erf(u / math.sqrt(2.0)))


def expected_improvement(mu, sd, best):
    """E[max(best - Y, 0)] for Y ~ N(mu, sd^2) (minimisation)."""
    if sd < 1e-9:
        return max(best - mu, 0.0)
    u = (best - mu) / sd
    return (best - mu) * normal_cdf(u) + sd * math.exp(-0.5 * u * u) / math.sqrt(2.0 * math.pi)


# --- the searches ----------------------------------------------------------------------------------------------------

def grid_candidates(dim, m=20):
    if dim != 2:
        raise ValueError('grid candidates for two variables only')
    return [((i + 0.5) / m, (j + 0.5) / m) for i in range(m) for j in range(m)]


def random_candidates(dim, count, rng):
    return [tuple(rng.random() for _ in range(dim)) for _ in range(count)]


def running_best(values):
    out, best = [], math.inf
    for v in values:
        best = min(best, v)
        out.append(best)
    return out


def bayes_opt(f, dim, budget, rng, cands, ells=(0.2,), acquisition='ei', n_init=None, kappa=KAPPA):
    """Bayesian optimization on the candidates.  f takes a point of the unit cube.  The first design is n_init (default dim + 3) random
    candidates; then each step observes the candidate with the largest expected improvement ('ei') or the smallest mean - kappa sd ('ucb').
    With several length scales one GP per scale is kept and the one with the largest log marginal likelihood decides each step.
    Returns the observed values in the order of evaluation, the indices, and the length scale used at the last step."""
    n_init = dim + 3 if n_init is None else n_init
    chosen = []
    while len(chosen) < n_init:
        k = int(rng.random() * len(cands))
        if k not in chosen:
            chosen.append(k)
    raw = [f(cands[k]) for k in chosen]
    mean0 = sum(raw) / len(raw)
    sd0 = math.sqrt(sum((v - mean0) ** 2 for v in raw) / (len(raw) - 1)) or 1.0
    std = [(v - mean0) / sd0 for v in raw]
    gps = [GP(cands, e) for e in ells]
    for g in gps:
        for k, v in zip(chosen, std):
            g.add(k, v)
    while len(raw) < budget:
        g = max(gps, key=lambda gp: gp.log_marginal())
        best = min(std)
        taken = set(chosen)
        pick, pick_score = None, -math.inf
        for c in range(len(cands)):
            if c in taken:
                continue
            mu, sd = g.mean(c), math.sqrt(g.var(c))
            score = expected_improvement(mu, sd, best) if acquisition == 'ei' else -(mu - kappa * sd)
            if score > pick_score:
                pick, pick_score = c, score
        y = f(cands[pick])
        chosen.append(pick)
        raw.append(y)
        std.append((y - mean0) / sd0)
        for gp in gps:
            gp.add(pick, std[-1])
    return raw, chosen, max(gps, key=lambda gp: gp.log_marginal()).ell


def clip(x):
    return [min(1.0, max(0.0, v)) for v in x]


def random_search(f, dim, budget, rng):
    return [f(tuple(rng.random() for _ in range(dim))) for _ in range(budget)]


def midpoint_grid(side, dim=2):
    pts = [(i + 0.5) / side for i in range(side)]
    out = [()]
    for _ in range(dim):
        out = [p + (v,) for p in out for v in pts]
    return out


def nelder_mead(f, dim, budget, rng):
    """Nelder-Mead (L1-4) from a random start with an edge of 0.25, at most `budget` evaluations (it may use a few more in a shrink;
    the history is cut at the budget).  Points leaving the cube are evaluated at the clipped point."""
    values = []

    def g(*x):
        v = f(tuple(clip(x)))
        values.append(v)
        return v
    sr.nelder_mead(g, [rng.random() for _ in range(dim)], [0.25] * dim, ftol=0.0, xtol=0.0, max_evals=budget)
    return values[:budget]


def differential_evolution(f, dim, budget, rng, pop=9):
    """DE/rand/1/bin of L1-6 in the unit cube with 9 members (budget 36 is the first 9 and 3 generations of 9)."""
    values = []

    def g(*x):
        v = f(tuple(x))
        values.append(v)
        return v
    go.differential_evolution(g, dim, pop, budget, rng, low=0.0, high=1.0, goal=-math.inf)
    return values[:budget]


# --- the problems ---------------------------------------------------------------------------------------------------

def rastrigin_unit(u):
    return go.rastrigin(*(-5.12 + 10.24 * v for v in u))


def room_unit(u):
    """J = 30 E + 3 S2 of the chapter 36 room with the MPC weights of the day and of the night (log10 w in [-4, 0.7]) as the two variables."""
    return mpcday.scalar_cost(*mpcday.from_unit(u))


def room_slice_unit(u):
    """The same with one weight for the whole day (the family of L1-7): one variable."""
    a = mpcday.from_unit(u)[0]
    return mpcday.scalar_cost(a, a)


def room_minimum():
    """The least J of the room problem: a 41 x 41 midpoint grid, then Nelder-Mead from the best grid point."""
    pts = midpoint_grid(41)
    best = min(pts, key=room_unit)
    x, fx, _, _ = sr.nelder_mead(lambda a, b: room_unit(tuple(clip((a, b)))), list(best), [0.02, 0.02], ftol=1e-12, xtol=1e-9, max_evals=400)
    return fx, tuple(clip(x))


PROBLEMS = {
    'room': {'dim': 2, 'f': room_unit, 'name': 'room (w day, w night)', 'cands': 'grid'},
    'rastrigin': {'dim': 2, 'f': rastrigin_unit, 'name': 'Rastrigin 2', 'cands': 'random'},
}


def median(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def spread(values, checkpoints, floor=0.0):
    """Per checkpoint: median, min and max over the runs of the best value so far, minus `floor`."""
    out = []
    for c in checkpoints:
        col = [h[c - 1] - floor for h in values]
        out.append((median(col), min(col), max(col)))
    return out


def grid_values(problem_key, sides=(3, 4, 5, 6)):
    f = PROBLEMS[problem_key]['f']
    return [min(f(p) for p in midpoint_grid(s)) for s in sides]


# --- the studies of the page ------------------------------------------------------------------------------------------

ROOM_METHODS = ('random', 'nelder-mead', 'de', 'ei', 'ucb', 'ei-ml')
RASTRIGIN_METHODS = ('random', 'nelder-mead', 'de', 'ei', 'ei-small')
ELL_SMALL = 0.05
DIM_LIST = (2, 4, 8)


def rosenbrock_unit(u):
    """Rosenbrock's function in d variables on [-2, 2]^d (the minimum 0 at (1, ..., 1), which is u = 3/4 in every coordinate)."""
    x = [-2.0 + 4.0 * v for v in u]
    return sum(100.0 * (x[i + 1] - x[i] ** 2) ** 2 + (1.0 - x[i]) ** 2 for i in range(len(x) - 1))


def run_method(method, f, dim, budget, seed, ell=0.2, kind='grid'):
    """The running best of one run (the same seed gives the same first design to the Bayesian variants)."""
    rng = random.Random(seed)
    if method == 'random':
        h = random_search(f, dim, budget, rng)
    elif method == 'nelder-mead':
        h = nelder_mead(f, dim, budget, rng)
    elif method == 'de':
        h = differential_evolution(f, dim, budget, rng)
    else:
        cands = (grid_candidates(2) if kind == 'grid' else random_candidates(2, 900, rng)) if dim == 2 else random_candidates(dim, 600, rng)
        scale = math.sqrt(dim / 2.0)
        if method in ('ei', 'ucb'):
            h = bayes_opt(f, dim, budget, rng, cands, ells=(ell * scale,), acquisition=method)[0]
        elif method == 'ei-small':
            h = bayes_opt(f, dim, budget, rng, cands, ells=(ELL_SMALL * scale,), acquisition='ei')[0]
        elif method == 'ei-ml':
            h = bayes_opt(f, dim, budget, rng, cands, ells=tuple(e * scale for e in ELLS), acquisition='ei')[0]
        else:
            raise ValueError(method)
    return running_best(h)


def convergence(problem, methods, floor, reps=REPS, budget=BUDGET):
    """Per method: (median, min, max) over the seeds of the best value minus `floor` at each checkpoint; and the runs themselves."""
    f, kind = PROBLEMS[problem]['f'], PROBLEMS[problem]['cands']
    out, all_runs = {}, {}
    for m in methods:
        runs = [run_method(m, f, 2, budget, SEED + k, kind=kind) for k in range(reps)]
        out[m], all_runs[m] = spread(runs, CHECKPOINTS, floor), runs
    return out, all_runs


def candidate_floor(problem, floor, reps=REPS):
    """The best value among the candidates (the least that Bayesian optimization can reach), minus `floor`: the 20 x 20 grid for the room,
    the median over the seeds of the best of 900 random points for Rastrigin."""
    f = PROBLEMS[problem]['f']
    if PROBLEMS[problem]['cands'] == 'grid':
        return min(f(c) for c in grid_candidates(2)) - floor
    return median([min(f(c) for c in random_candidates(2, 900, random.Random(SEED + k))) for k in range(reps)]) - floor


def ell_study(floor, reps=REPS, budget=BUDGET):
    """The room problem with expected improvement and each fixed length scale, and with the one chosen by the marginal likelihood."""
    f = PROBLEMS['room']['f']
    rows = []
    for ell in ELLS:
        runs = [run_method('ei', f, 2, budget, SEED + k, ell=ell) for k in range(reps)]
        rows.append((ell, spread(runs, (budget,), floor)[0]))
    runs = [run_method('ei-ml', f, 2, budget, SEED + k) for k in range(reps)]
    rows.append(('ml', spread(runs, (budget,), floor)[0]))
    return rows


def dimension_study(reps=REPS, budget=BUDGET, dims=DIM_LIST, methods=('random', 'de', 'ei')):
    """Rosenbrock in d variables: the median of the best value at the budget for random search, differential evolution and expected improvement."""
    out = {}
    for d in dims:
        for m in methods:
            runs = [run_method(m, rosenbrock_unit, d, budget, SEED + k, ell=0.3) for k in range(reps)]
            out[(d, m)] = spread(runs, (budget,))[0]
    return out


def kernel_study(n=20, ells=(0.05, 0.2, 0.8, 2.0), seed=SEED):
    """n random points in the unit square, the room's J as the data: condition number of K + 1e-6 I (Jacobi SVD of L2-1), whether the Cholesky
    factor exists without the nugget, and the difference between the solution by Cholesky and by Householder QR (L2-1)."""
    rng = random.Random(seed)
    xs = [tuple(rng.random() for _ in range(2)) for _ in range(n)]
    raw = [room_unit(x) for x in xs]
    m = sum(raw) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in raw) / (n - 1))
    ys = [(v - m) / sd for v in raw]
    rows = []
    for ell in ells:
        k = [[kernel(a, b, ell) + (NOISE if i == j else 0.0) for j, b in enumerate(xs)] for i, a in enumerate(xs)]
        alpha_c = bayes.chol_solve(bayes.cholesky(k), ys)
        alpha_q = qr_alpha(xs, ys, ell)
        diff = math.sqrt(sum((a - b) ** 2 for a, b in zip(alpha_c, alpha_q)) / sum(b * b for b in alpha_q))
        try:
            bayes.cholesky([[kernel(a, b, ell) for b in xs] for a in xs])
            plain = True
        except ValueError:
            plain = False
        rows.append({'ell': ell, 'cond': kernel_condition(xs, ell), 'plain_cholesky': plain, 'chol_vs_qr': diff})
    return rows


def demo_1d(ell=0.15, steps=3, m=201):
    """One variable (the L1-7 family: one weight for the whole day).  Four first observations, then `steps` expected improvement picks.
    Returns the grid, the true J, and for the start and the end the posterior mean and standard deviation (in J units), and the picks."""
    grid = [i / (m - 1) for i in range(m)]
    truth = [room_slice_unit((x,)) for x in grid]
    xs = [grid[round(v * (m - 1))] for v in (0.05, 0.35, 0.65, 0.95)]
    raw = [room_slice_unit((x,)) for x in xs]
    mean0 = sum(raw) / len(raw)
    sd0 = math.sqrt(sum((v - mean0) ** 2 for v in raw) / (len(raw) - 1))
    queries = [(x,) for x in grid]
    bands, picks = [], []
    for step in range(steps + 1):
        std = [(v - mean0) / sd0 for v in raw]
        mu, var, _ = posterior([(x,) for x in xs], std, queries, ell)
        bands.append(([mean0 + sd0 * a for a in mu], [sd0 * math.sqrt(v) for v in var]))
        if step == steps:
            break
        best = min(std)
        score = [expected_improvement(a, math.sqrt(v), best) if x not in xs else -1.0 for a, v, x in zip(mu, var, grid)]
        k = max(range(m), key=lambda i: score[i])
        picks.append({'x': grid[k], 'mean': mean0 + sd0 * mu[k], 'sd': sd0 * math.sqrt(var[k]), 'ei': score[k] * sd0, 'j': truth[k]})
        xs.append(grid[k])
        raw.append(truth[k])
    return {'grid': grid, 'truth': truth, 'start': bands[0], 'end': bands[-1], 'picks': picks, 'initial': xs[:4], 'minimum_x': grid[min(range(m), key=lambda i: truth[i])]}


if __name__ == '__main__':
    import time
    t = time.time()
    fmin, xmin = room_minimum()
    print('room min', fmin, xmin)
    for key, methods, floor in (('room', ROOM_METHODS, fmin), ('rastrigin', RASTRIGIN_METHODS, 0.0)):
        res = convergence(key, methods, floor)[0]
        for m, r in res.items():
            print(key, m, [tuple(round(x, 2) for x in s) for s in r])
        print(key, 'floor', candidate_floor(key, floor), 'grid', [round(v - floor, 2) for v in grid_values(key)], time.time() - t)
    for r in ell_study(fmin):
        print('ell', r)
    print(time.time() - t)
    for k, v in dimension_study().items():
        print(k, tuple(round(x, 3) for x in v))
    print(time.time() - t)
    for r in kernel_study():
        print(r)
    d = demo_1d()
    print(d['initial'], d['minimum_x'], d['picks'])
    print(time.time() - t)
