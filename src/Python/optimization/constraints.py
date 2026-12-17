"""Constraints in practice (S157): active set, feasibility, units of a constraint, stdlib only.

Problem P of L2-2 (kkt.py) with more constraints: minimize f = (x - 2)^2 + 2 (y - 1)^2 over (x, y), constraints written g_i <= 0.
  circle  x^2 + y^2 - 1 <= 0         (the constraint of L2-2)
  xcap    x - cx <= 0                (an upper limit on x; cx = 0.7 makes it active together with the circle)
  ylow    -y <= 0                    (a lower limit that never matters)
  line    2 - x - y <= 0             (with the circle: no feasible point, the disc reaches x + y = sqrt 2 only)
guess_check_fix is the active set method in its plainest form: solve the equality problem for a guessed active set (one linear system per
Newton step of the KKT conditions), then add a violated constraint or drop one with a negative multiplier.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gradient as gr  # noqa: E402
import identify as idf  # noqa: E402
import kkt  # noqa: E402

CX = 0.7


def constraints(cx=CX):
    """name -> (g, grad g, Hess g) for the constraints g <= 0."""
    zero = [[0.0, 0.0], [0.0, 0.0]]
    return {
        'circle': (lambda x: x[0] ** 2 + x[1] ** 2 - 1.0, lambda x: [2.0 * x[0], 2.0 * x[1]], [[2.0, 0.0], [0.0, 2.0]]),
        'xcap': (lambda x: x[0] - cx, lambda x: [1.0, 0.0], zero),
        'ylow': (lambda x: -x[1], lambda x: [0.0, -1.0], zero),
        'line': (lambda x: 2.0 - x[0] - x[1], lambda x: [-1.0, -1.0], zero),
    }


def equality_solve(cons, active, x0, lam0=None, iterations=30, tol=1e-12):
    """Newton on the KKT conditions with g_i = 0 for the names in `active`.  Returns x, {name: multiplier}, residual, iterations."""
    x = list(x0)
    lam = {n: (lam0 or {}).get(n, 1.0) for n in active}
    m = len(active)
    res = math.inf
    for k in range(1, iterations + 1):
        gf = kkt.grad_f(x)
        w = [[kkt.HESS_F[i][j] + sum(lam[n] * cons[n][2][i][j] for n in active) for j in range(2)] for i in range(2)]
        rows = [w[i] + [cons[n][1](x)[i] for n in active] for i in range(2)]
        rows += [[cons[n][1](x)[j] for j in range(2)] + [0.0] * m for n in active]
        rhs = [-gf[i] for i in range(2)] + [-cons[n][0](x) for n in active]
        step = idf.solve(rows, rhs)
        x = [x[0] + step[0], x[1] + step[1]]
        lam = {n: step[2 + i] for i, n in enumerate(active)}
        stat = [kkt.grad_f(x)[i] + sum(lam[n] * cons[n][1](x)[i] for n in active) for i in range(2)]
        res = max([abs(v) for v in stat] + [abs(cons[n][0](x)) for n in active])
        if res < tol:
            return x, lam, res, k
    return x, lam, res, iterations


def guess_check_fix(cons, start=(1.0, 1.0), max_rounds=12, tol=1e-9):
    """Rounds of: solve with the guessed active set; if a constraint is violated by more than tol add the most violated one;
    else if a multiplier is below -tol drop the most negative one; else stop.  Returns the rounds (active set, x, multipliers, worst violation)."""
    active, x, lam, rounds = [], list(start), {}, []
    for _ in range(max_rounds):
        x, lam, _, _ = equality_solve(cons, active, x, lam)
        viol = {n: cons[n][0](x) for n in cons if n not in active}
        worst = max(viol, key=viol.get) if viol else None
        low = min(lam, key=lam.get) if lam else None
        rounds.append({'active': list(active), 'x': list(x), 'lam': dict(lam), 'violation': viol[worst] if worst else 0.0})
        if worst and viol[worst] > tol:
            active.append(worst)
        elif low and lam[low] < -tol:
            active.remove(low)
        else:
            return rounds, True
    return rounds, False


def classify(cons, x, lam, tol):
    """Which constraints a reader would call active when 'slack within tol' is the test, against the multiplier that says whether it matters."""
    return {n: (cons[n][0](x), lam.get(n, 0.0), cons[n][0](x) >= -tol) for n in cons}


# --- a penalty function in the units of the constraint ---------------------------------------------------------------

def penalty_solution(names, mu, scale=1.0, cons=None, start=(0.0, 0.0)):
    """Minimize f + mu/2 sum (max(0, scale g_i))^2 by BFGS.  Returns x, the violations max(0, g_i) in the original units and the evaluations."""
    cons = cons or constraints()

    def f(a, b):
        x = (a, b)
        return kkt.f(x) + 0.5 * mu * sum(max(0.0, scale * cons[n][0](x)) ** 2 for n in names)

    def grad(a, b):
        x = (a, b)
        gf = kkt.grad_f(x)
        out = list(gf)
        for n in names:
            v = max(0.0, scale * cons[n][0](x))
            if v > 0.0:
                d = cons[n][1](x)
                out = [out[i] + mu * v * scale * d[i] for i in range(2)]
        return out

    r = gr.minimize(f, grad, list(start), 'bfgs', max_iter=2000, gtol=1e-11)
    x = r['x']
    return x, {n: max(0.0, cons[n][0](x)) for n in names}, r['f_evals']


# --- the room of L3-4 with 0 <= q <= cap -----------------------------------------------------------------------------

def room_active_set(room, cap, max_rounds=30, tol=1e-9):
    """Guess, check and fix for the 192 bounds.  Each round solves one linear system (kkt.room_kkt).  Violated bounds are added, bounds with a
    negative multiplier are dropped (all at once).  Returns the rounds (upper count, lower count, worst violation, most negative multiplier,
    cost), the final q and whether it ended."""
    up, low, rounds = set(), set(), []
    for _ in range(max_rounds):
        q, nu_up, nu_low, cost = kkt.room_kkt(room, cap, sorted(up), sorted(low))
        add_up = {k for k, v in enumerate(q) if v > cap + tol and k not in up}
        add_low = {k for k, v in enumerate(q) if v < -tol and k not in low}
        drop_up = {k for k, v in nu_up.items() if v < -tol}
        drop_low = {k for k, v in nu_low.items() if v < -tol}
        viol = max([v - cap for v in q if v > cap] + [-v for v in q if v < 0.0] + [0.0])
        neg = min(list(nu_up.values()) + list(nu_low.values()) + [0.0])
        rounds.append({'upper': len(up), 'lower': len(low), 'violation': viol, 'min_multiplier': neg, 'cost': cost})
        if not (add_up or add_low or drop_up or drop_low):
            return rounds, q, True, up, low, nu_up
        up = (up | add_up) - drop_up
        low = (low | add_low) - drop_low
    return rounds, q, False, up, low, nu_up


def room_temperature(room, q):
    """Temperature after each interval for the heat q (the recurrence behind kkt.Room: T_k = a (T_{k-1} + dt/C (tout/R + 0.6)) + g q_k)."""
    p = kkt.ROOM
    t, out = room.t0, []
    for k in range(room.n):
        tout = 5.0 + 4.0 * math.sin(2.0 * math.pi * ((k + 1) * room.dt - 8.0) / 24.0)
        t = room.a * (t + room.dt / p['C'] * (tout / p['R'] + 0.6)) + room.g_gain * q[k]
        out.append(t)
    return out


def minimum_cap(room, t_min, hours=(8.0, 18.0)):
    """Smallest upper limit for which the temperature can stay at or above t_min in [hours]: T is increasing in every q_k, so the best case is q = cap
    all day.  Bisection on cap.  None when even 100 kW is not enough."""
    def best(cap):
        t = room_temperature(room, [cap] * room.n)
        return min(v for k, v in enumerate(t) if hours[0] <= (k + 1) * room.dt <= hours[1])
    if best(100.0) < t_min:
        return None
    lo, hi = 0.0, 100.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if best(mid) < t_min else (lo, mid)
    return hi
