"""Single shooting, multiple shooting and direct collocation of one linear-quadratic optimal control problem (S140), stdlib only.

The problem is the room of L3-4 in the implicit Euler discretization of kkt.Room (96 intervals of 0.25 h, the heat q_k acts at the right end):
    T_k = a T_{k-1} + e_k + g q_k,   J = dt sum_k (T_k - sp)^2 + w q_k^2,   0 <= q_k <= 6.
The active set of L2-2 (q_k = 6 in the first 32 intervals; read from data/optimization-l2) is fixed as equalities, so each method is an
equality constrained quadratic program and one Newton step (one linear solve of the KKT system) is exact.  The three methods differ in the
unknowns and the constraints:
  single shooting     unknowns q (free ones), the states are eliminated:               no constraints, dense Hessian
  multiple shooting   unknowns q and the start states x_j of 8 segments, continuity:   7 equalities, block Hessian
  direct collocation  unknowns q and every state T_k, one equality per interval:        96 equalities, diagonal Hessian
Radau IIA with one stage is the implicit Euler step, the discretization of omc's optimizerNP = 1 (L3-4), so the solutions can be compared.

Every state is written as an affine function of the unknowns (a row: dict unknown -> coefficient, plus a constant); the Hessian, the
gradient and the Jacobian are assembled from these rows, and the KKT system is solved by a sparse elimination that counts its multiply-adds.
"""
import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kkt  # noqa: E402
import lsq  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
CAP = 6.0
SEGMENTS = 8


# --- sparse elimination with a count of multiply-adds ------------------------------------------------------------------

def sparse_solve(entries, rhs, n, threshold=0.1):
    """Solve M x = rhs, M given as {(i, j): value}.  Gaussian elimination with Markowitz pivot choice (fewest fill-ins among the entries that
    are at least `threshold` times the largest of their row).  Returns x and the number of multiply-adds."""
    rows = [dict() for _ in range(n)]
    cols = [set() for _ in range(n)]
    for (i, j), v in entries.items():
        if v != 0.0:
            rows[i][j] = v
            cols[j].add(i)
    b = list(rhs)
    done_rows, order, flops = set(), [], 0
    for _ in range(n):
        best = None
        for i in range(n):
            if i in done_rows or not rows[i]:
                continue
            big = max(abs(v) for v in rows[i].values())
            for j, v in rows[i].items():
                if abs(v) >= threshold * big:
                    cost = (len(rows[i]) - 1) * (len(cols[j]) - 1)
                    if best is None or cost < best[0]:
                        best = (cost, i, j)
        if best is None:
            raise ZeroDivisionError('singular matrix')
        _, p, c = best
        order.append((p, c))
        done_rows.add(p)
        prow = rows[p]
        for r in [r for r in cols[c] if r != p and r not in done_rows]:
            f = rows[r][c] / prow[c]
            for j, v in prow.items():
                new = rows[r].get(j, 0.0) - f * v
                flops += 1
                if j not in rows[r]:
                    cols[j].add(r)
                rows[r][j] = new
            del rows[r][c]
            cols[c].discard(r)
            b[r] -= f * b[p]
        for j in prow:
            cols[j].discard(p)
    x = [0.0] * n
    for p, c in reversed(order):
        x[c] = (b[p] - sum(v * x[j] for j, v in rows[p].items() if j != c)) / rows[p][c]
        flops += len(rows[p])
    return x, flops


# --- the problem as affine rows ----------------------------------------------------------------------------------------

class Problem:
    """x_k = alpha x_{k-1} + drive_k + beta u_k, k = 1..n, x_0 given;  J = h sum (x_k - target)^2 + weight u_k^2;  u_k fixed to fixed[k] for the keys of `fixed`."""

    def __init__(self, n, alpha, beta, drive, x0, target, weight, h, fixed=None):
        self.n, self.alpha, self.beta, self.drive, self.x0 = n, alpha, beta, drive, x0
        self.target, self.weight, self.h, self.fixed = target, weight, h, dict(fixed or {})
        self.free = [k for k in range(n) if k not in self.fixed]

    def value(self, k):
        return self.fixed[k]

    def solve(self, method, segments=SEGMENTS):
        """Returns u (all n), the cost, and a dict of sizes and counts."""
        n = self.n
        names = [('u', k) for k in self.free]
        rows, cons = {}, []                         # rows[k] = (dict, constant) for x_k ; cons = list of (dict, rhs) meaning dict . z = rhs
        if method == 'single':
            coef, const = {}, self.x0
            for k in range(1, n + 1):
                coef = {v: self.alpha * c for v, c in coef.items()}
                const = self.alpha * const + self.drive[k - 1]
                if (k - 1) in self.fixed:
                    const += self.beta * self.fixed[k - 1]
                else:
                    coef[('u', k - 1)] = self.beta
                rows[k] = (coef, const)
        elif method == 'multiple':
            size = n // segments
            starts = {0: ({}, self.x0)}
            for j in range(1, segments):
                names.append(('x', j))
                starts[j] = ({('x', j): 1.0}, 0.0)
            for j in range(segments):
                coef, const = dict(starts[j][0]), starts[j][1]
                for k in range(j * size + 1, (j + 1) * size + 1):
                    coef = {v: self.alpha * c for v, c in coef.items()}
                    const = self.alpha * const + self.drive[k - 1]
                    if (k - 1) in self.fixed:
                        const += self.beta * self.fixed[k - 1]
                    else:
                        coef[('u', k - 1)] = self.beta
                    rows[k] = (coef, const)
                if j + 1 < segments:                # continuity: end of segment j = start of segment j + 1
                    cons.append(({**coef, ('x', j + 1): -1.0}, -const))
        elif method == 'collocation':
            for k in range(1, n + 1):
                names.append(('x', k))
                rows[k] = ({('x', k): 1.0}, 0.0)
                coef = {('x', k): 1.0}
                rhs = self.drive[k - 1]
                if k > 1:
                    coef[('x', k - 1)] = -self.alpha
                else:
                    rhs += self.alpha * self.x0
                if (k - 1) in self.fixed:
                    rhs += self.beta * self.fixed[k - 1]
                else:
                    coef[('u', k - 1)] = -self.beta
                cons.append((coef, rhs))
        else:
            raise ValueError(method)
        index = {v: i for i, v in enumerate(names)}
        nv, mc = len(names), len(cons)
        # J = h sum (row . z + const - target)^2 + h weight sum_free u^2 + constant;  H = 2 h sum m m^T + 2 h weight I_u,  c = 2 h sum (const - target) m
        h_mat, grad = {}, [0.0] * nv
        for coef, const in rows.values():
            items = [(index[v], c) for v, c in coef.items()]
            for i, ci in items:
                grad[i] += 2.0 * self.h * (const - self.target) * ci
                for j, cj in items:
                    h_mat[(i, j)] = h_mat.get((i, j), 0.0) + 2.0 * self.h * ci * cj
        for v, i in index.items():
            if v[0] == 'u':
                h_mat[(i, i)] = h_mat.get((i, i), 0.0) + 2.0 * self.h * self.weight
        entries = dict(h_mat)
        jac_nnz = 0
        for r, (coef, rhs) in enumerate(cons):
            for v, c in coef.items():
                entries[(nv + r, index[v])] = c
                entries[(index[v], nv + r)] = c
                jac_nnz += 1
        z, flops = sparse_solve(entries, [-g for g in grad] + [rhs for _, rhs in cons], nv + mc)
        u = [self.fixed[k] if k in self.fixed else z[index[('u', k)]] for k in range(n)]
        sizes = {'variables': nv, 'constraints': mc, 'kkt_size': nv + mc, 'hessian_nnz': sum(1 for v in h_mat.values() if v != 0.0),
                 'jacobian_nnz': jac_nnz, 'kkt_nnz': sum(1 for v in entries.values() if v != 0.0), 'flops': flops}
        sizes['hessian_fraction'] = sizes['hessian_nnz'] / nv ** 2
        sizes['jacobian_fraction'] = jac_nnz / (mc * nv) if mc else None
        sizes['kkt_fraction'] = sizes['kkt_nnz'] / (nv + mc) ** 2
        return u, sizes


# --- the room of L3-4 ---------------------------------------------------------------------------------------------------

def room_problem():
    room = kkt.Room()
    p = kkt.ROOM
    n, dt = room.n, room.dt
    tout = [5.0 + 4.0 * math.sin(2.0 * math.pi * ((k + 1) * dt - 8.0) / 24.0) for k in range(n)]
    drive = [room.g_gain * (tout[k] / p['R'] + 0.6) for k in range(n)]
    active = active_set()
    return room, Problem(n, room.a, room.g_gain, drive, p['T0'], p['sp'], p['w'], dt, {k: CAP for k in active})


def active_set():
    """The intervals where L2-2 found the upper bound active (multiplier above 0)."""
    with (ROOT / 'data/optimization-l2/kkt_room_multipliers.csv').open(newline='', encoding='utf-8') as fh:
        return [int(r['k']) - 1 for r in csv.DictReader(fh) if float(r['nu_upper']) > 0.0]


def room_study():
    room, prob = room_problem()
    rows, sols = [], {}
    with (ROOT / 'data/optimization-om/opt_room_q.csv').open(newline='', encoding='utf-8') as fh:
        omc = [float(r['q_omc_np1']) for r in csv.DictReader(fh)]
    with (ROOT / 'data/optimization-om/opt_reference.csv').open(newline='', encoding='utf-8') as fh:
        ref = {r['item']: float(r['value']) for r in csv.DictReader(fh)}
    for method in ('single', 'multiple', 'collocation'):
        q, sizes = prob.solve(method)
        sols[method] = q
        grad = room.gradient(q)
        nu = [-grad[k] for k in prob.fixed]
        sizes.update(method=method, cost=room.cost(q), max_dq_omc=max(abs(a - b) for a, b in zip(q, omc)),
                     max_free_gradient=max(abs(grad[k]) for k in prob.free), min_multiplier=min(nu),
                     free_inside=all(0.0 < q[k] < CAP for k in prob.free))
        rows.append(sizes)
    base = sols['single']
    for r in rows:
        r['max_dq_single'] = max(abs(a - b) for a, b in zip(sols[r['method']], base))
    return rows, {'omc_cost': ref['room J of the omc q (np=1), re-evaluated'], 'optimum': ref['room J optimum (implicit Euler, 96 intervals)'],
                  'active': len(prob.fixed), 'free': len(prob.free)}


# --- an unstable scalar system ------------------------------------------------------------------------------------------

def unstable_problem(steps, lam=1.0, h=0.5, weight=1e-3):
    """x' = lam x + u with u constant on the intervals (exact discretization), x(0) = 1, J = h sum x_k^2 + weight u_k^2 (regulate to 0)."""
    alpha = math.exp(lam * h)
    beta = (alpha - 1.0) / lam
    return Problem(steps, alpha, beta, [0.0] * steps, 1.0, 0.0, weight, h)


def unstable_study(step_counts=(10, 20, 40, 80), lam=1.0, h=0.5):
    rows = []
    for n in step_counts:
        prob = unstable_problem(n, lam, h)
        sols = {m: prob.solve(m)[0] for m in ('single', 'multiple', 'collocation')}
        ref = sols['collocation']
        scale = max(abs(v) for v in ref)
        rel = lambda u: max(abs(a - b) for a, b in zip(u, ref)) / scale
        coef = prob.beta * prob.alpha ** (n - 1)                # d x_n / d u_1 along the single shooting rows
        hess = ss_hessian(prob)
        rows.append({'steps': n, 'lam_t': lam * n * h, 'sens': coef, 'exp_lam_t': math.exp(lam * n * h), 'cond': lsq.condition(hess),
                     'err_single': rel(sols['single']), 'err_multiple': rel(sols['multiple']),
                     'seg_sens': prob.beta * prob.alpha ** (n // SEGMENTS - 1)})
    return rows


def ss_hessian(prob):
    """Dense Hessian of the single shooting problem: 2 h (L^T L + weight I), L[k][j] = beta alpha^(k-j) for j <= k."""
    n = prob.n
    return [[2.0 * prob.h * (sum(prob.beta ** 2 * prob.alpha ** (k - i) * prob.alpha ** (k - j) for k in range(max(i, j), n)) + (prob.weight if i == j else 0.0))
             for j in range(n)] for i in range(n)]


if __name__ == '__main__':
    import time
    t = time.perf_counter()
    rows, info = room_study()
    for r in rows:
        print(r)
    print(info, time.perf_counter() - t)
    t = time.perf_counter()
    for r in unstable_study():
        print(r)
    print(time.perf_counter() - t)
