"""Weighted sums and the Pareto front of the chapter 36 room, constraints by penalty, failed runs in an objective (S133), stdlib only.

Designs are the three controllers of chapter 36 at R = 3 K/kW (fig_capstone_sweep.run) and the one-step MPC of horizon.py with
the weight w on the squared heat as the design variable (w = 0.002 is chapter 36's MPC, left out of the grid).
A point is (cost [yen] = price * energy, penalty), where penalty is S2 (squared deviation, K^2 h, the J of chapter 36) or the
deviation sum |e| dt (K h, the other column of chapter 36).  Both are to be made small.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import horizon as hz  # noqa: E402
import search as sr  # noqa: E402

cap = hz.cap
R_ROOM = 3.0                                       # K/kW: the capacity is not the limit here (chapter 36, example 4)
WEIGHTS = (1e-4, 2e-4, 5e-4, 1e-3, 5e-3, 1e-2, 2e-2, 5e-2, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0)
LIMIT = 95.0                                       # K h: the deviation the constraint example allows
TOY = (('A', 1.0, 9.0), ('B', 5.0, 6.0), ('C', 9.0, 1.0))      # made up for the page: B lies above the line A-C


def designs(resistance=R_ROOM, weights=WEIGHTS):
    """List of {'name', 'cost', 'sq', 'dev', 'energy'} for the controllers of chapter 36 and the weight family."""
    out = []
    for name in ('pid', 'hysteresis', 'mpc'):
        r = cap.run(name, resistance)
        out.append({'name': name, 'cost': cap.PRICE * r['energy'], 'sq': r['sq'], 'dev': r['dev'], 'energy': r['energy']})
    for w in weights:
        r = hz.run_gradient(1, resistance, w)
        out.append({'name': f'w={w:g}', 'cost': cap.PRICE * r['energy'], 'sq': r['sq'], 'dev': r['dev'], 'energy': r['energy']})
    return out


def dominates(a, b):
    """a dominates b: a is no worse in every coordinate and better in at least one (all coordinates are to be small)."""
    return all(x <= y for x, y in zip(a, b)) and any(x < y for x, y in zip(a, b))


def pareto_front(points):
    """Indices of the points that no other point dominates (O(n^2), by definition)."""
    return [i for i, p in enumerate(points) if not any(dominates(q, p) for j, q in enumerate(points) if j != i)]


def supported(points):
    """Indices of the front points that some weight lambda > 0 selects as the minimum of x + lambda y (two coordinates):
    the vertices of the lower convex hull of the front, ordered by x.  Collinear points in between are dropped."""
    order = sorted(pareto_front(points), key=lambda i: (points[i][0], points[i][1]))
    hull = []
    for i in order:
        while len(hull) >= 2:
            (x1, y1), (x2, y2), (x3, y3) = points[hull[-2]], points[hull[-1]], points[i]
            if (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1) <= 0:     # hull[-1] is on or above the chord: not a minimiser
                hull.pop()
            else:
                break
        hull.append(i)
    return hull


def breakpoints(points, hull):
    """lambda at which the minimiser changes from hull[i] to hull[i + 1]: dx / (-dy)."""
    return [(points[b][0] - points[a][0]) / (points[a][1] - points[b][1]) for a, b in zip(hull, hull[1:])]


def weighted_choice(points, lam):
    return min(range(len(points)), key=lambda i: points[i][0] + lam * points[i][1])


def epsilon_choice(points, limit):
    """Least x among the points with y <= limit (the epsilon constraint form); None when no point is feasible."""
    feasible = [i for i, p in enumerate(points) if p[1] <= limit]
    return min(feasible, key=lambda i: points[i][0]) if feasible else None


def penalty_choice(points, limit, mu):
    """Least x + mu * max(0, y - limit)^2: the constraint y <= limit as a quadratic penalty."""
    return min(range(len(points)), key=lambda i: points[i][0] + mu * max(0.0, points[i][1] - limit) ** 2)


# --- failed runs inside a search -------------------------------------------------------------------------------

LAMBDA = 3.0                                        # yen / (K^2 h): chapter 36's example weight


def objective_of_weight(w, resistance=R_ROOM, lam=LAMBDA):
    """J(w) = price * E + lambda * S2 of a closed-loop day; ValueError for w < 0 (horizon.run_gradient refuses it)."""
    return cap.objective(hz.run_gradient(1, resistance, w), lam)


STRATEGIES = ('exception', 'nan', 'zero', 'large')


def search_with_failures(strategy, start=0.01, step=0.05):
    """Nelder-Mead on J(w) from a start whose first edge leaves the valid region.  strategy says what a failed run returns:
    'exception' (nothing: the ValueError stops the search), 'nan', 'zero' or 'large' (1e9).
    Returns {'status', 'w', 'j', 'evals', 'failed'}."""
    failed = []

    def f(w):
        try:
            return objective_of_weight(w)
        except ValueError:
            failed.append(w)
            if strategy == 'exception':
                raise
            return {'nan': math.nan, 'zero': 0.0, 'large': 1e9}[strategy]

    try:
        x, fx, evals, _ = sr.nelder_mead(f, [start], [step])
    except ValueError:
        return {'status': 'stopped', 'w': failed[0], 'j': None, 'evals': len(failed) + 1, 'failed': len(failed)}
    return {'status': 'finished', 'w': x[0], 'j': fx, 'evals': evals, 'failed': len(failed)}


def min_with_nan(values):
    """What Python's min does when the first value is nan (the failed R = 0 row of the L1-1 table comes first)."""
    return min(values)


if __name__ == '__main__':
    pts = [(d['cost'], d['sq']) for d in designs()]
    print(len(pts), len(pareto_front(pts)), len(supported(pts)))
    pts = [(d['cost'], d['dev']) for d in designs()]
    print(len(pts), len(pareto_front(pts)), len(supported(pts)))
