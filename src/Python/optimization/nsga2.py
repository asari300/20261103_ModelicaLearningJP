"""NSGA-II written from its parts, a hypervolume for two objectives, and the comparison with weighted sums and the epsilon constraint (S142), stdlib only.

L2-8.  The problem is the second case of L1-7 (cost in yen against the deviation sum in K h, both to be small) with two continuous variables:
the logarithm of the heating weight w of the one-step MPC for the day (08:00-18:00) and for the night, each in [-4, 0.7] (mpcday.py).  With the two
equal this is the family of L1-7 (R = 3 K/kW), which the tests check against horizon.run_gradient.
The parts: fast non-dominated sorting, crowding distance, binary tournament, simulated binary crossover, polynomial mutation, and the selection of
the best N of parents plus offspring.  The reference front is a grid; hypervolume is the area dominated by a point set up to a reference point.
Random numbers: random.Random(seed).random() only.
"""
import csv
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mpcday  # noqa: E402
import pareto  # noqa: E402
import search as sr  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
SEED = 142
REF = (1200.0, 250.0)                       # reference point of the hypervolume: (cost yen, deviation K h), beyond every sensible design
POP = 40
GENS = 29                                   # offspring generations: 40 x 30 = 1200 evaluations
REPS = 16
ETA_C, ETA_M, P_CROSS = 15.0, 20.0, 0.9     # distribution indices of SBX and of the mutation, crossover probability (a common setting, not tuned)
LAMBDAS = tuple(0.5 * (400.0 ** (k / 11.0)) for k in range(12))     # 12 weights, 0.5 to 200 yen / (K h)
LIMITS = tuple(15.0 + 215.0 * k / 11.0 for k in range(12))          # 12 limits of the deviation, 15 to 230 K h
PENALTY = 100.0                             # yen per (K h)^2 over the limit: large against the slope of the front (a few yen per K h)
NM_EVALS = 100                              # evaluations of one Nelder-Mead run: 12 runs = 1200 evaluations


def objective(u):
    """(cost yen, deviation K h) of a point of the unit square."""
    return mpcday.objectives(*mpcday.from_unit(u))


# --- the parts of NSGA-II ---------------------------------------------------------------------------------------

def dominates(a, b):
    """a dominates b (all objectives to be minimised): no worse everywhere, better somewhere.  The same rule as pareto.dominates, with early exits."""
    better = False
    for x, y in zip(a, b):
        if x > y:
            return False
        if x < y:
            better = True
    return better


def non_dominated_sort(objs):
    """Deb's fast non-dominated sort: fronts (lists of indices), the first one is the set nobody dominates.
    Points with equal objectives do not dominate each other and stay together."""
    n = len(objs)
    dominated_by_me = [[] for _ in range(n)]
    count = [0] * n
    for p in range(n):
        for q in range(p + 1, n):
            if dominates(objs[p], objs[q]):
                dominated_by_me[p].append(q)
                count[q] += 1
            elif dominates(objs[q], objs[p]):
                dominated_by_me[q].append(p)
                count[p] += 1
    first = [p for p in range(n) if count[p] == 0]
    fronts = [first]
    while fronts[-1]:
        nxt = []
        for p in fronts[-1]:
            for q in dominated_by_me[p]:
                count[q] -= 1
                if count[q] == 0:
                    nxt.append(q)
        fronts.append(nxt)
    return fronts[:-1]


def crowding_distance(objs, front):
    """Per index of the front: the sum over objectives of the normalised gap between the two neighbours; the ends get infinity."""
    dist = {i: 0.0 for i in front}
    for m in range(len(objs[0])):
        order = sorted(front, key=lambda i: objs[i][m])
        lo, hi = objs[order[0]][m], objs[order[-1]][m]
        dist[order[0]] = dist[order[-1]] = math.inf
        if hi == lo:
            continue
        for a, b, c in zip(order, order[1:], order[2:]):
            dist[b] += (objs[c][m] - objs[a][m]) / (hi - lo)
    return dist


def rank_and_crowding(objs):
    rank, crowd = [0] * len(objs), [0.0] * len(objs)
    for r, front in enumerate(non_dominated_sort(objs)):
        for i, d in crowding_distance(objs, front).items():
            rank[i], crowd[i] = r, d
    return rank, crowd


def tournament(rank, crowd, rng):
    """Binary tournament: the lower rank wins; at equal rank the larger crowding distance."""
    n = len(rank)
    a, b = int(rng.random() * n), int(rng.random() * n)
    if rank[a] != rank[b]:
        return a if rank[a] < rank[b] else b
    return a if crowd[a] >= crowd[b] else b


def sbx(p1, p2, rng, eta=ETA_C):
    """Simulated binary crossover: per variable (probability 1/2) the two children lie on both sides of the parents' mean,
    close to the parents for a large eta."""
    c1, c2 = list(p1), list(p2)
    for i in range(len(p1)):
        if rng.random() < 0.5:
            u = rng.random()
            beta = (2.0 * u) ** (1.0 / (eta + 1.0)) if u <= 0.5 else (1.0 / (2.0 * (1.0 - u))) ** (1.0 / (eta + 1.0))
            c1[i] = min(1.0, max(0.0, 0.5 * ((1.0 + beta) * p1[i] + (1.0 - beta) * p2[i])))
            c2[i] = min(1.0, max(0.0, 0.5 * ((1.0 - beta) * p1[i] + (1.0 + beta) * p2[i])))
    return c1, c2


def mutate(x, rng, eta=ETA_M):
    """Polynomial mutation: each variable with probability 1/n moves by a small amount with a heavy tail."""
    out = list(x)
    for i in range(len(x)):
        if rng.random() < 1.0 / len(x):
            u = rng.random()
            delta = (2.0 * u) ** (1.0 / (eta + 1.0)) - 1.0 if u < 0.5 else 1.0 - (2.0 * (1.0 - u)) ** (1.0 / (eta + 1.0))
            out[i] = min(1.0, max(0.0, x[i] + delta))
    return out


def select(objs, size):
    """Indices of the best `size` of the combined population: whole fronts in order, the last one by crowding distance."""
    chosen = []
    for front in non_dominated_sort(objs):
        if len(chosen) + len(front) <= size:
            chosen += front
        else:
            d = crowding_distance(objs, front)
            chosen += sorted(front, key=lambda i: -d[i])[:size - len(chosen)]
            break
    return chosen


def hypervolume(points, ref=REF):
    """Area of the set of points dominated by at least one of the points and dominating `ref` (two objectives, to be minimised)."""
    pts = sorted(set(p for p in points if p[0] < ref[0] and p[1] < ref[1]))
    area, best_y = 0.0, ref[1]
    for x, y in pts:
        if y < best_y:
            area += (ref[0] - x) * (best_y - y)
            best_y = y
    return area


def first_front(points):
    return [points[i] for i in pareto.pareto_front(points)]


def nsga2(f, dim, pop, gens, rng):
    """NSGA-II.  Returns the final population (points of the unit cube), their objectives, per generation (0 = the random start)
    the hypervolume of the non-dominated members, the evaluation count, and the objectives of every design evaluated (the archive)."""
    xs = [[rng.random() for _ in range(dim)] for _ in range(pop)]
    objs = [f(x) for x in xs]
    evals = pop
    archive = list(objs)
    history = [hypervolume(first_front(objs))]
    for _ in range(gens):
        rank, crowd = rank_and_crowding(objs)
        kids = []
        while len(kids) < pop:
            p1, p2 = xs[tournament(rank, crowd, rng)], xs[tournament(rank, crowd, rng)]
            c1, c2 = sbx(p1, p2, rng) if rng.random() < P_CROSS else (list(p1), list(p2))
            kids += [mutate(c1, rng), mutate(c2, rng)]
        kids = kids[:pop]
        kid_objs = [f(x) for x in kids]
        evals += pop
        archive += kid_objs
        both, both_objs = xs + kids, objs + kid_objs
        keep = select(both_objs, pop)
        xs, objs = [both[i] for i in keep], [both_objs[i] for i in keep]
        history.append(hypervolume(first_front(objs)))
    return xs, objs, history, evals, archive


# --- the reference and the other methods -------------------------------------------------------------------------

def front_2d(points):
    """Non-dominated points of a large set (sort by the first objective, keep the strictly falling second one): O(n log n)."""
    out, best = [], math.inf
    for p in sorted(points):
        if p[1] < best:
            out.append(p)
            best = p[1]
    return out


def lower_hull(front):
    """Vertices of the lower convex hull of a 2D front sorted by x: the only points that a weighted sum x + lambda y can select."""
    hull = []
    for p in front:
        while len(hull) >= 2:
            (x1, y1), (x2, y2) = hull[-2], hull[-1]
            if (x2 - x1) * (p[1] - y1) - (y2 - y1) * (p[0] - x1) <= 0:
                hull.pop()
            else:
                break
        hull.append(p)
    return hull


def above_hull(p, hull):
    """True when the point lies strictly above the polyline of the hull (no weight lambda selects it)."""
    for (x1, y1), (x2, y2) in zip(hull, hull[1:]):
        if x1 <= p[0] <= x2:
            line = y1 + (y2 - y1) * (p[0] - x1) / (x2 - x1) if x2 > x1 else y1
            return p[1] > line + 1e-9
    return False


def reference_grid(side=121):
    """All side x side grid points in the unit square: objectives, the front, and its hull."""
    pts = [objective(((i + 0.5) / side, (j + 0.5) / side)) for i in range(side) for j in range(side)]
    front = front_2d(pts)
    return pts, front, lower_hull(front)


def clipped(f, x):
    return f(tuple(min(1.0, max(0.0, v)) for v in x))


def nm_points(scalar, rng):
    """One Nelder-Mead run of L1-4 from a random start for a scalar objective of the unit square; returns the objective pairs of all its
    evaluations (every point it computed is a design that was simulated)."""
    seen = []

    def g(a, b):
        p = objective(tuple(min(1.0, max(0.0, v)) for v in (a, b)))
        seen.append(p)
        return scalar(p)
    sr.nelder_mead(g, [rng.random(), rng.random()], [0.25, 0.25], ftol=0.0, xtol=0.0, max_evals=NM_EVALS)
    return seen, min(seen, key=scalar)


def scalarised(kind, rng):
    """12 Nelder-Mead runs, one per weight (kind 'ws': cost + lambda dev) or per limit (kind 'eps': cost + penalty max(0, dev - limit)^2).
    Returns every design simulated (the archive) and the best design of each run (what one would report)."""
    archive, picks = [], []
    for k in range(12):
        if kind == 'ws':
            lam = LAMBDAS[k]
            seen, best = nm_points(lambda p: p[0] + lam * p[1], rng)
        else:
            limit = LIMITS[k]
            seen, best = nm_points(lambda p: p[0] + PENALTY * max(0.0, p[1] - limit) ** 2, rng)
        archive += seen
        picks.append(best)
    return archive, picks


def l17_designs():
    """The 17 designs of L1-7 (cost, deviation) from data/optimization/pareto_designs.csv: PID, hysteresis, the one-step MPC and 14 weights."""
    with (ROOT / 'data/optimization/pareto_designs.csv').open(newline='', encoding='utf-8') as fh:
        rows = list(csv.DictReader(fh))
    return [(float(r['cost_yen']), float(r['deviation_kh'])) for r in rows], [r['design'] for r in rows]


def l17_unselected():
    """The designs of L1-7 that are non-dominated for (cost, deviation) and that no weight lambda selects (the 11 of its second case)."""
    with (ROOT / 'data/optimization/pareto_designs.csv').open(newline='', encoding='utf-8') as fh:
        rows = list(csv.DictReader(fh))
    return [(float(r['cost_yen']), float(r['deviation_kh'])) for r in rows if r['front_dev'] == '1' and r['weighted_dev'] == '0']


def median(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


GEN_MARKS = (0, 2, 5, 10, 20, 29)


def study(reps=REPS):
    """Everything of the page in one dict.  Hypervolumes are shares of the reference front's (the 121 x 121 grid), which a continuous
    search can exceed a little."""
    pts, front, hull = reference_grid(121)
    ref_hv = hypervolume(front)
    designs, names = l17_designs()
    l17_front = first_front(designs)
    unselected = l17_unselected()
    out = {'grid': {'points': len(pts), 'front': len(front), 'hull': len(hull), 'hv': ref_hv, 'hull_share': hypervolume(hull) / ref_hv,
                    'front_above': sum(above_hull(p, hull) for p in front) / len(front), 'points_list': front, 'hull_list': hull},
           'l17': {'designs': len(designs), 'front': len(l17_front), 'share': hypervolume(l17_front) / ref_hv, 'list': designs}}
    runs = []
    for k in range(reps):
        xs, objs, hist, evals, archive = nsga2(objective, 2, POP, GENS, random.Random(SEED + k))
        fr = first_front(objs)
        runs.append({'final': hypervolume(fr) / ref_hv, 'archive': hypervolume(archive) / ref_hv, 'front': len(fr),
                     'above': sum(above_hull(p, hull) for p in fr) / len(fr), 'history': [h / ref_hv for h in hist],
                     'dominated_l17': sum(any(dominates(q, d) for q in fr) for d in designs), 'dominated_unselected': sum(any(dominates(q, d) for q in fr) for d in unselected), 'evals': evals, 'front_list': sorted(fr)})
    out['nsga'] = runs
    for kind in ('ws', 'eps'):
        rows = []
        for k in range(reps):
            archive, picks = scalarised(kind, random.Random(SEED + k))
            rows.append({'archive': hypervolume(archive) / ref_hv, 'final': hypervolume(picks) / ref_hv,
                         'distinct': len({(round(p[0]), round(p[1])) for p in picks}), 'picks': picks,
                         'above': sum(above_hull(p, hull) for p in first_front(picks)) / len(first_front(picks)), 'evals': 12 * NM_EVALS})
        out[kind] = rows
    return out
