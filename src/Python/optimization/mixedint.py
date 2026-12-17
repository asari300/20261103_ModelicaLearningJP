"""Mixed integer optimization: on / off heating of the room of L3-4 by branch and bound (S160), stdlib only.

The room is kkt.Room (96 intervals of 15 min, q in kW, J(q) = 1/2 q^T H q + c^T q + const).  A binary design: the heater is either off or at `cap` kW, and one
decision z_b in {0, 1} covers a block of 96 / nb intervals (nb = 12 blocks of 2 h in the page).  Then J(z) is a convex quadratic in z, and dropping z in {0, 1} for
0 <= z <= 1 (the relaxation) is a box constrained QP, solved here by coordinate descent (exact 1-D minimum, clipped).  The relaxation is a lower bound.
Branch and bound: solve the relaxation, fix one fractional z_b to 0 and to 1, prune a node whose bound is not below the best integer solution found.
The number of nodes is the number of relaxations solved (the leaves of full enumeration would be 2^nb).
"""
import heapq
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kkt  # noqa: E402

CAP = 6.0           # kW, the heater limit of chapter 36
TOL = 1e-9


class Design:
    """J(z) = 1/2 z^T A z + b^T z + const for q_k = cap * z_(block of k)."""

    def __init__(self, nb=12, cap=CAP, resistance=3.0):
        room = kkt.Room({'R': resistance})
        n = room.n
        if n % nb:
            raise ValueError('nb must divide 96')
        size = n // nb
        self.nb, self.cap, self.const = nb, cap, room.const
        self.room = room
        self.a = [[cap * cap * sum(room.h[i][j] for i in range(a * size, (a + 1) * size) for j in range(b * size, (b + 1) * size)) for b in range(nb)] for a in range(nb)]
        self.b = [cap * sum(room.c[i] for i in range(a * size, (a + 1) * size)) for a in range(nb)]

    def cost(self, z):
        return 0.5 * sum(z[i] * sum(self.a[i][j] * z[j] for j in range(self.nb)) for i in range(self.nb)) + sum(x * y for x, y in zip(self.b, z)) + self.const

    def q(self, z):
        size = self.room.n // self.nb
        return [self.cap * z[k // size] for k in range(self.room.n)]


def relax(d, fixed, start=None, tol=1e-12, max_sweeps=200000):
    """min J over 0 <= z <= 1 with z_i = fixed[i] for i in fixed (a dict).  Coordinate descent.  Returns (z, J)."""
    z = list(start) if start else [0.5] * d.nb
    for i, v in fixed.items():
        z[i] = float(v)
    free = [i for i in range(d.nb) if i not in fixed]
    for _ in range(max_sweeps):
        move = 0.0
        for i in free:
            s = d.b[i] + sum(d.a[i][j] * z[j] for j in range(d.nb) if j != i)
            new = min(1.0, max(0.0, -s / d.a[i][i]))
            move = max(move, abs(new - z[i]))
            z[i] = new
        if move < tol:
            break
    return z, d.cost(z)


def fractional(z, tol=1e-7):
    return [i for i, v in enumerate(z) if tol < v < 1.0 - tol]


def threshold_rounding(d, z):
    """The best of the roundings z_i >= t -> 1 for t = 0.05, 0.10, ..., 0.95 (a cheap heuristic that gives a feasible integer point).  Returns (z, J, t)."""
    best = None
    for k in range(1, 20):
        t = 0.05 * k
        r = [1.0 if v >= t else 0.0 for v in z]
        j = d.cost(r)
        if best is None or j < best[1]:
            best = (r, j, t)
    return best


def branch_and_bound(d, rule='most-fractional', order='depth', incumbent=True):
    """Exact minimum over z in {0, 1}^nb.  rule: which fractional variable to branch on ('most-fractional' or 'first');
    order: 'depth' (last in first out) or 'best' (smallest bound first).  incumbent=True starts from the best threshold rounding of the relaxation.
    Returns {'z', 'cost', 'nodes', 'root_bound', 'rounded_cost', 'pruned'}."""
    z0, root = relax(d, {})
    rounded = [1.0 if v >= 0.5 else 0.0 for v in z0]
    rounded_cost = d.cost(rounded)
    heur_z, heur_cost, _ = threshold_rounding(d, z0)
    best_z, best = (heur_z, heur_cost) if incumbent else (None, float('inf'))
    nodes, pruned, tie = 0, 0, itertools.count()
    stack = [(root, next(tie), {}, z0)]
    nodes = 1                                        # the root relaxation is solved above
    while stack:
        if order == 'best':
            bound, _, fixed, z = heapq.heappop(stack)
        else:
            bound, _, fixed, z = stack.pop()
        if bound >= best - TOL:
            pruned += 1
            continue
        frac = fractional(z)
        if not frac:
            best_z, best = [round(v) for v in z], bound
            continue
        i = frac[0] if rule == 'first' else min(frac, key=lambda k: abs(z[k] - 0.5))
        children = []
        for v in (1.0, 0.0) if z[i] >= 0.5 else (0.0, 1.0):
            child = {**fixed, i: v}
            zc, jc = relax(d, child, start=z)
            nodes += 1
            children.append((jc, next(tie), child, zc))
        for item in (children if order == 'best' else sorted(children, key=lambda t: -t[0])):
            if order == 'best':
                heapq.heappush(stack, item)
            else:
                stack.append(item)
    return {'z': best_z, 'cost': best, 'nodes': nodes, 'root_bound': root, 'rounded_cost': rounded_cost, 'heuristic_cost': heur_cost, 'pruned': pruned}


def brute_force(d):
    """All 2^nb on / off patterns (the check of branch_and_bound; nb <= 16)."""
    best = (float('inf'), None)
    for pattern in itertools.product((0.0, 1.0), repeat=d.nb):
        j = d.cost(pattern)
        if j < best[0]:
            best = (j, pattern)
    return best
