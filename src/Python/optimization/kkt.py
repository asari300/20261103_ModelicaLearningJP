"""KKT conditions, penalty, augmented Lagrangian, SQP and a log barrier on a 2 variable problem and on the room of L3-4 (S138), stdlib only.

Problem P (L2-2):  minimize f(x, y) = (x - 2)^2 + 2 (y - 1)^2  subject to  g(x, y) = x^2 + y^2 - 1 <= 0.
The unconstrained minimum (2, 1) is outside the unit disc, so the constraint is active at the solution.  With L = f + lam g,
stationarity gives x = 2/(1 + lam), y = 2/(2 + lam), and g = 0 leaves one equation in lam (solved by bisection in reference()).

Room problem (L3-4's RoomOCP in the same implicit Euler discretization as refresh_optimization_om.py: 96 intervals of 0.25 h, the heat q of
the interval is applied at its right end): minimize J(q) = dt sum_k (T_k - 21)^2 + 0.002 q_k^2 with 0 <= q_k <= cap.  J is a quadratic form
J = 1/2 q^T H q + c^T q + const, so the Newton step of the barrier method and the equality constrained QP of the SQP step are linear solves
(identify.solve, the elimination of L1-3).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402

solve = idf.solve


# --- problem P --------------------------------------------------------------------------------------------------------

def f(x):
    return (x[0] - 2.0) ** 2 + 2.0 * (x[1] - 1.0) ** 2


def grad_f(x):
    return [2.0 * (x[0] - 2.0), 4.0 * (x[1] - 1.0)]


HESS_F = [[2.0, 0.0], [0.0, 4.0]]


def g(x):
    return x[0] ** 2 + x[1] ** 2 - 1.0


def grad_g(x):
    return [2.0 * x[0], 2.0 * x[1]]


HESS_G = [[2.0, 0.0], [0.0, 2.0]]


def point(lam):
    return [2.0 / (1.0 + lam), 2.0 / (2.0 + lam)]


def reference(radius_sq=1.0):
    """Solution of the problem with g <= radius_sq - 1 (the constraint relaxed by eps = radius_sq - 1): x, lam, f.  Bisection on g(point(lam))."""
    lo, hi = 0.0, 100.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if g(point(mid)) - (radius_sq - 1.0) > 0.0:
            lo = mid
        else:
            hi = mid
    lam = 0.5 * (lo + hi)
    x = point(lam)
    return x, lam, f(x)


def sensitivity(eps=1e-4):
    """Central difference of the optimal value f*(eps) of the problem with g <= eps; it should equal -lam."""
    return (reference(1.0 + eps)[2] - reference(1.0 - eps)[2]) / (2.0 * eps)


def kkt_residual(x, lam):
    """Largest absolute value among stationarity (two components) and the active constraint g = 0."""
    gf, gg = grad_f(x), grad_g(x)
    return max(abs(gf[0] + lam * gg[0]), abs(gf[1] + lam * gg[1]), abs(g(x)))


def eig2(a):
    return idf.eig2(a)


def newton(grad, hess, x, accept, merit, tol=1e-14, max_iter=100):
    """Damped Newton for an unconstrained smooth merit function; accept(x) keeps the iterate in its domain.  Returns x and the step count."""
    for k in range(max_iter):
        gr = grad(x)
        step = solve(hess(x), [-v for v in gr])
        slope = sum(a * b for a, b in zip(gr, step))
        if -slope < tol:                       # the Newton decrement is the predicted decrease of the merit function
            return x, k
        t, m0 = 1.0, merit(x)
        while True:
            y = [a + t * b for a, b in zip(x, step)]
            if accept(y) and merit(y) <= m0 + 1e-4 * t * slope:
                break
            t *= 0.5
            if t < 1e-14:
                return x, k
        x = y
    return x, max_iter


def penalty_path(mus, start=(0.0, 0.0)):
    """Quadratic penalty f + mu/2 max(0, g)^2, warm started from the previous mu.  Per mu: x, violation g, f, multiplier estimate mu g,
    condition number of the Hessian of the penalty function at x, Newton steps."""
    x = list(start)
    rows = []
    for mu in mus:
        merit = lambda p: f(p) + 0.5 * mu * max(0.0, g(p)) ** 2

        def grad(p):
            gp, gg, gf = max(0.0, g(p)), grad_g(p), grad_f(p)
            return [gf[i] + mu * gp * gg[i] for i in range(2)]

        def hess(p):
            gp, gg = g(p), grad_g(p)
            return [[HESS_F[i][j] + (mu * (gp * HESS_G[i][j] + gg[i] * gg[j]) if gp > 0.0 else 0.0) for j in range(2)] for i in range(2)]

        x, steps = newton(grad, hess, x, lambda p: True, merit)
        big, small = eig2(hess(x))
        rows.append({'mu': mu, 'x': list(x), 'violation': g(x), 'f': f(x), 'lam_est': mu * max(0.0, g(x)), 'cond': big / small, 'steps': steps})
    return rows


def augmented_lagrangian(mu=10.0, iterations=8, start=(0.0, 0.0)):
    """Method of multipliers: minimize f + (max(0, lam + mu g)^2 - lam^2)/(2 mu) in x, then lam <- max(0, lam + mu g).  Rows per outer iteration."""
    x, lam, rows = list(start), 0.0, []
    for k in range(1, iterations + 1):
        merit = lambda p: f(p) + (max(0.0, lam + mu * g(p)) ** 2 - lam ** 2) / (2.0 * mu)

        def grad(p):
            m = max(0.0, lam + mu * g(p))
            gf, gg = grad_f(p), grad_g(p)
            return [gf[i] + m * gg[i] for i in range(2)]

        def hess(p):
            gp, gg = g(p), grad_g(p)
            m = lam + mu * gp
            return [[HESS_F[i][j] + (m * HESS_G[i][j] + mu * gg[i] * gg[j] if m > 0.0 else 0.0) for j in range(2)] for i in range(2)]

        x, steps = newton(grad, hess, x, lambda p: True, merit)
        lam = max(0.0, lam + mu * g(x))
        rows.append({'k': k, 'x': list(x), 'violation': g(x), 'lam': lam, 'steps': steps})
    return rows


def sqp(start=(1.0, 1.0), lam0=1.0, iterations=7):
    """Newton's method on the KKT system for the active constraint g = 0, written as the equality constrained QP solved at each step:
    minimize 1/2 d^T W d + grad f^T d  subject to  g + grad g^T d = 0,  with W = Hess f + lam Hess g.  Rows: x, lam, KKT residual."""
    x, lam, rows = list(start), lam0, []
    rows.append({'k': 0, 'x': list(x), 'lam': lam, 'kkt': kkt_residual(x, lam)})
    for k in range(1, iterations + 1):
        w = [[HESS_F[i][j] + lam * HESS_G[i][j] for j in range(2)] for i in range(2)]
        a, gf = grad_g(x), grad_f(x)
        kkt = [[w[0][0], w[0][1], a[0]], [w[1][0], w[1][1], a[1]], [a[0], a[1], 0.0]]
        sol = solve(kkt, [-gf[0], -gf[1], -g(x)])      # [W A^T; A 0][d; lam+] = [-grad f; -g], the sign convention L = f + lam g
        x = [x[0] + sol[0], x[1] + sol[1]]
        lam = sol[2]
        rows.append({'k': k, 'x': list(x), 'lam': lam, 'kkt': kkt_residual(x, lam)})
    return rows


def barrier_path(mus, start=(0.0, 0.0)):
    """Log barrier f - mu log(-g), warm started.  Per mu: x, g, f, f - f*, the multiplier estimate mu/(-g), Newton steps."""
    x = list(start)
    rows = []
    ref_x, ref_lam, ref_f = reference()
    for mu in mus:
        merit = lambda p: f(p) - mu * math.log(-g(p))

        def grad(p):
            s = mu / (-g(p))
            gf, gg = grad_f(p), grad_g(p)
            return [gf[i] + s * gg[i] for i in range(2)]

        def hess(p):
            s, gg = mu / (-g(p)), grad_g(p)
            return [[HESS_F[i][j] + s * HESS_G[i][j] + mu / g(p) ** 2 * gg[i] * gg[j] for j in range(2)] for i in range(2)]

        x, steps = newton(grad, hess, x, lambda p: g(p) < 0.0, merit)
        rows.append({'mu': mu, 'x': list(x), 'g': g(x), 'f': f(x), 'gap': f(x) - ref_f, 'lam_est': mu / (-g(x)), 'steps': steps})
    return rows


# --- the room of L3-4 --------------------------------------------------------------------------------------------------

ROOM = {'R': 3.0, 'C': 3.0, 'w': 0.002, 'sp': 21.0, 'T0': 19.0, 'n': 96, 'hours': 24.0}


class Room:
    """J(q) = 1/2 q^T H q + c^T q + const for the implicit Euler room of L3-4 (q_k at the right end of interval k)."""

    def __init__(self, params=None):
        p = dict(ROOM, **(params or {}))
        self.n, self.dt = p['n'], p['hours'] / p['n']
        a = 1.0 / (1.0 + self.dt / (p['R'] * p['C']))
        self.a, self.g_gain = a, a * self.dt / p['C']
        self.w, self.sp, self.t0 = p['w'], p['sp'], p['T0']
        tout = [5.0 + 4.0 * math.sin(2.0 * math.pi * ((k + 1) * self.dt - 8.0) / 24.0) for k in range(self.n)]
        t, free = self.t0, []
        for k in range(self.n):                      # temperature with q = 0
            t = a * (t + self.dt / p['C'] * (tout[k] / p['R'] + 0.6))
            free.append(t)
        n, gg = self.n, self.g_gain
        # (L^T L)_{ij} = g^2 a^{|i-j|} (1 - a^{2 (n - max)}) / (1 - a^2) for L_{kj} = g a^{k-j}, j <= k
        ltl = [[gg * gg * a ** abs(i - j) * (1.0 - a ** (2 * (n - max(i, j)))) / (1.0 - a * a) for j in range(n)] for i in range(n)]
        self.h = [[2.0 * self.dt * (ltl[i][j] + (self.w if i == j else 0.0)) for j in range(n)] for i in range(n)]
        rhs = [free[k] - self.sp for k in range(n)]   # L^T (free - sp)
        self.c = [2.0 * self.dt * sum(gg * a ** (k - j) * rhs[k] for k in range(j, n)) for j in range(n)]
        self.const = self.dt * sum(v * v for v in rhs)

    def cost(self, q):
        hq = [sum(h * x for h, x in zip(row, q)) for row in self.h]
        return 0.5 * sum(x * y for x, y in zip(q, hq)) + sum(c * x for c, x in zip(self.c, q)) + self.const

    def gradient(self, q):
        return [sum(h * x for h, x in zip(row, q)) + c for row, c in zip(self.h, self.c)]


def room_barrier(room, cap, mus, start=None):
    """Log barrier method for 0 <= q <= cap: f - mu sum (log q + log(cap - q)), Newton with a step that stays inside, warm started along mu.
    Rows per mu: Newton steps, cost, smallest distance to a bound, the largest multiplier estimate mu/(cap - q)."""
    n = room.n
    q = list(start) if start else [0.5 * cap] * n
    rows, total = [], 0
    for mu in mus:
        steps = 0
        for _ in range(60):
            gr = room.gradient(q)
            gb = [gr[i] - mu / q[i] + mu / (cap - q[i]) for i in range(n)]
            hb = [[room.h[i][j] + (mu * (1.0 / q[i] ** 2 + 1.0 / (cap - q[i]) ** 2) if i == j else 0.0) for j in range(n)] for i in range(n)]
            d = solve(hb, [-v for v in gb])
            dec = -sum(a * b for a, b in zip(gb, d))
            if dec < 1e-3 * mu:                    # centered well enough for this mu; go on to the next
                break
            t = 1.0
            for i in range(n):
                if d[i] < 0.0:
                    t = min(t, -0.99 * q[i] / d[i])
                elif d[i] > 0.0:
                    t = min(t, 0.99 * (cap - q[i]) / d[i])
            q = [a + t * b for a, b in zip(q, d)]
            steps += 1
        total += steps
        rows.append({'mu': mu, 'steps': steps, 'cost': room.cost(q), 'dist': min(min(v, cap - v) for v in q),
                     'lam_max': max(mu / (cap - v) for v in q)})
    return q, rows, total


def room_kkt(room, cap, active_upper, active_lower=()):
    """One equality constrained QP: q_k = cap on the upper set, q_k = 0 on the lower set, free elsewhere.  One linear solve (the SQP step of a QP).
    Returns q, the multipliers (nu_upper >= 0 for q <= cap, nu_lower >= 0 for q >= 0) as dicts, and the cost."""
    n = room.n
    fixed = {k: cap for k in active_upper}
    fixed.update({k: 0.0 for k in active_lower})
    free = [k for k in range(n) if k not in fixed]
    q = [fixed.get(k, 0.0) for k in range(n)]
    rhs = [-(room.c[i] + sum(room.h[i][j] * q[j] for j in fixed)) for i in free]
    x = solve([[room.h[i][j] for j in free] for i in free], rhs)
    for k, v in zip(free, x):
        q[k] = v
    gr = room.gradient(q)
    nu_up = {k: -gr[k] for k in active_upper}          # stationarity: grad_k + nu_up_k - nu_low_k = 0
    nu_low = {k: gr[k] for k in active_lower}
    return q, nu_up, nu_low, room.cost(q)


if __name__ == '__main__':
    x, lam, fv = reference()
    print(x, lam, fv, sensitivity())
    for r in penalty_path((1, 10, 100, 1000, 10000)):
        print(r)
    for r in augmented_lagrangian():
        print(r)
    for r in sqp():
        print(r)
    for r in barrier_path((1, 0.1, 0.01, 1e-3, 1e-4, 1e-5, 1e-6)):
        print(r)
