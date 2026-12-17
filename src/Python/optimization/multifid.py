"""Multi-fidelity use of two room models, and a tabular reinforcement learning example next to MPC (S160), stdlib only.

Fidelity here is the time step of the closed loop day of chapter 36's room (controller and plant use the same step): dt = 0.25 h (96 steps, the
chapter's model and mpcday.day) is the fine model; dt = 1 h (24 steps) is the coarse model.  The cost of an evaluation is counted in time steps,
not seconds (a coarse day is 24 steps, a fine day 96 steps), so that the numbers do not depend on the machine.
The design is (log10 w_day, log10 w_night) of the one-step MPC (L1-7, L2-8) and the objective is J = 30 E + 3 S2 (mpcday.scalar_cost).
Random numbers: random.Random(seed).random() only.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mpcday  # noqa: E402
import search  # noqa: E402

hv = mpcday.hv
FINE, COARSE = 0.25, 1.0


def steps(dt):
    return int(round(24.0 / dt))


def day(w_day, w_night, dt, resistance=3.0):
    """(energy kWh, deviation K h, squared deviation K^2 h) of the closed loop day with the step dt; dt = 0.25 equals mpcday.day."""
    t = 19.0
    energy = dev = sq = 0.0
    gain = dt / hv.CAPACITY
    for n in range(steps(dt)):
        time = n * dt
        outdoor = 5 + 4 * math.sin(2 * math.pi * (time - 8) / 24)
        internal = 0.3 + (0.7 if 8 <= time < 18 else 0.0)
        loss = (outdoor - t) / resistance
        free = t + dt * (loss + internal) / hv.CAPACITY
        w = w_day if 8 <= time < 18 else w_night
        heat = max(0.0, min(hv.MAX_HEAT, gain * (hv.SETPOINT - free) / (gain * gain + w)))
        e = hv.SETPOINT - t
        dev += abs(e) * dt
        sq += e * e * dt
        t += dt * (loss + internal + heat) / hv.CAPACITY
        energy += heat * dt / hv.COP
    return energy, dev, sq


def cost(a, b, dt):
    """J = 30 E + 3 S2 for log10 w of the day (a) and of the night (b)."""
    e, _, sq = day(10.0 ** a, 10.0 ** b, dt)
    return mpcday.PRICE * e + mpcday.LAMBDA * sq


def designs(n, seed):
    rng = random.Random(seed)
    lo, hi = mpcday.LOG_W
    return [(lo + (hi - lo) * rng.random(), lo + (hi - lo) * rng.random()) for _ in range(n)]


def ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    r = [0] * len(values)
    for k, i in enumerate(order):
        r[i] = k
    return r


def spearman(x, y):
    a, b = ranks(x), ranks(y)
    n = len(x)
    ma = mb = (n - 1) / 2.0
    num = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    return num / math.sqrt(sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b))


def screening(n=200, seed=0, keep=(1, 3, 5, 10)):
    """One candidate set of n designs: Spearman rank correlation of coarse and fine J, and for each k the fine J of the best of the coarse top k
    minus the best fine J of all n (the regret).  Cost in time steps: all fine = n * 96; screening = n * 24 + k * 96."""
    pts = designs(n, seed)
    coarse = [cost(a, b, COARSE) for a, b in pts]
    fine = [cost(a, b, FINE) for a, b in pts]
    order = sorted(range(n), key=lambda i: coarse[i])
    best = min(fine)
    out = {'rho': spearman(coarse, fine), 'best': best, 'regret': {}, 'hit': {}}
    for k in keep:
        top = order[:k]
        out['regret'][k] = min(fine[i] for i in top) - best
        out['hit'][k] = fine.index(best) in top
    return out


def nm(f, start, step=(0.5, 0.5)):
    """search.nelder_mead on f(a, b); returns (x, f(x), evaluations)."""
    x, fx, n, _ = search.nelder_mead(f, list(start), list(step), ftol=1e-9, xtol=1e-6, max_evals=400)
    return x, fx, n


def two_level_search(start):
    """Nelder-Mead on the coarse model, then Nelder-Mead on the fine model from the coarse optimum, against Nelder-Mead on the fine model alone.
    Returns the evaluations (coarse, fine) of the two-level run and the fine-only run, and the fine J reached by each."""
    xc, jc, nc = nm(lambda a, b: cost(a, b, COARSE), start)
    xf2, jf2, nf2 = nm(lambda a, b: cost(a, b, FINE), xc)
    xf, jf, nf = nm(lambda a, b: cost(a, b, FINE), start)
    return {'coarse_evals': nc, 'fine_after_coarse': nf2, 'fine_only': nf, 'j_two_level': jf2, 'j_fine_only': jf,
            'j_coarse_optimum_on_fine': cost(xc[0], xc[1], FINE), 'x_coarse': xc, 'x_two_level': xf2, 'x_fine': xf}


# --- tabular reinforcement learning on the coarse (1 h) room ------------------------------------------------------------

BIN, T_LO, N_BINS = 0.25, 15.0, 41           # temperature bins 15.00 ... 25.00 degC
ACTIONS = (0.0, 2.0, 4.0, 6.0)               # kW
HOURS = 24


def bin_of(t):
    return min(N_BINS - 1, max(0, int(round((t - T_LO) / BIN))))


def temp_of(b):
    return T_LO + BIN * b


def step_model(hour, t, q, resistance):
    """(next temperature, cost of the hour) for the heat q during hour `hour` (the coarse model: dt = 1 h)."""
    outdoor = 5 + 4 * math.sin(2 * math.pi * (hour - 8) / 24)
    internal = 0.3 + (0.7 if 8 <= hour < 18 else 0.0)
    nxt = t + ((outdoor - t) / resistance + internal + q) / hv.CAPACITY
    return nxt, mpcday.PRICE * q / hv.COP + mpcday.LAMBDA * (hv.SETPOINT - t) ** 2


def table(resistance):
    """Transition table P[hour][bin][action] = (next bin, cost): the model that dynamic programming uses and that Q-learning never sees."""
    out = []
    for h in range(HOURS):
        rows = []
        for b in range(N_BINS):
            row = []
            for q in ACTIONS:
                nxt, c = step_model(h, temp_of(b), q, resistance)
                row.append((bin_of(nxt), c))
            rows.append(row)
        out.append(rows)
    return out


def dynamic_programming(p):
    """Backward induction on the table: Q[hour][bin][action] (cost to go, minimal)."""
    value = [0.0] * N_BINS
    q = [None] * HOURS
    for h in reversed(range(HOURS)):
        q[h] = [[c + value[nb] for nb, c in row] for row in p[h]]
        value = [min(r) for r in q[h]]
    return q


def q_learning(p, episodes, seed, checkpoints, alpha=0.3, epsilon=0.1):
    """Tabular Q-learning (cost version) on the table p, without using p as a model: each episode is one day from a random start temperature in 16 .. 24 degC,
    epsilon greedy.  Returns {episodes: copy of Q} at the checkpoints."""
    rng = random.Random(seed)
    q = [[[0.0] * len(ACTIONS) for _ in range(N_BINS)] for _ in range(HOURS)]
    snaps = {}
    for ep in range(1, episodes + 1):
        b = bin_of(16.0 + 8.0 * rng.random())
        for h in range(HOURS):
            qh = q[h][b]
            if rng.random() < epsilon:
                a = int(rng.random() * len(ACTIONS))
            else:
                a = min(range(len(ACTIONS)), key=lambda i: qh[i])
            nb, c = p[h][b][a]
            target = c + (min(q[h + 1][nb]) if h + 1 < HOURS else 0.0)
            qh[a] += alpha * (target - qh[a])
            b = nb
        if ep in checkpoints:
            snaps[ep] = [[row[:] for row in qh] for qh in q]
    return snaps


def run_policy(q, resistance, start=19.0):
    """Greedy policy of a table on the continuous coarse plant; returns J = 30 E + 3 S2 of the day."""
    t, total = start, 0.0
    for h in range(HOURS):
        row = q[h][bin_of(t)]
        a = min(range(len(ACTIONS)), key=lambda i: row[i])
        t, c = step_model(h, t, ACTIONS[a], resistance)
        total += c
    return total


def run_mpc(resistance, weight=0.002, start=19.0):
    """The chapter's one-step MPC (closed form) on the same coarse plant, heat in 0 .. 6 kW (continuous), J of the day."""
    t, total = start, 0.0
    gain = 1.0 / hv.CAPACITY
    for h in range(HOURS):
        outdoor = 5 + 4 * math.sin(2 * math.pi * (h - 8) / 24)
        internal = 0.3 + (0.7 if 8 <= h < 18 else 0.0)
        free = t + ((outdoor - t) / resistance + internal) / hv.CAPACITY
        q = max(0.0, min(hv.MAX_HEAT, gain * (hv.SETPOINT - free) / (gain * gain + weight)))
        t, c = step_model(h, t, q, resistance)
        total += c
    return total
