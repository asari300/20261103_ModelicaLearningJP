"""Multi-step MPC on the chapter 36 room: single shooting with a projected gradient method, receding horizon (S133), stdlib only.

The room is not rewritten.  hvac_capstone.simulate builds its PID inside the call (hv.PID); policy() puts a planner in that
place for one call and restores it, so the plant, the electricity and the deviations are the ones of chapter 36
(fig_capstone_sweep.run).  The planner knows the weather and the internal gains for the next N steps (a perfect forecast)
and repeats them with a period of 24 h beyond the end of the day.

Cost of one solve:   J(q) = sum_{k<N} (T_{k+1} - set)^2 + w q_k^2,   0 <= q_k <= MAX_HEAT,
T_{k+1} = a T_k + d_k + g q_k   (a = 1 - dt/(R C), g = dt/C: the forward Euler step of chapter 36).
N = 1 and w = 0.002 is the one-step MPC of chapter 36.
"""
import itertools
import math
import sys
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe  # noqa: E402  (also puts src/Python/figures on sys.path)

cap, hv = doe.cap, doe.hv
W = cap.MPC_WEIGHT                  # 0.002, the penalty inside hvac_capstone.simulate
TOL = 1e-5                          # stop when the projected gradient step moves no coordinate by more than TOL / L [kW]
MAX_ITER = 5000


def forcing(n, steps, resistance):
    """d_k [K] of the step from time (n + k) dt: the part of the temperature change that does not depend on T or q."""
    out = []
    for k in range(steps):
        t = ((n + k) * hv.DT) % 24.0
        out.append(hv.DT * (cap.outdoor(t) / resistance + cap.internal(t)) / hv.CAPACITY)
    return out


def shoot(temperature, d, q, resistance):
    """Single shooting: the temperatures T_1 ... T_N that the heat sequence q produces from T_0 (forward simulation)."""
    a = 1.0 - hv.DT / (resistance * hv.CAPACITY)
    g = hv.DT / hv.CAPACITY
    x = []
    t = temperature
    for dk, qk in zip(d, q):
        t = a * t + dk + g * qk
        x.append(t)
    return x


def cost(temperature, d, q, resistance, weight):
    return sum((t - hv.SETPOINT) ** 2 + weight * qk ** 2 for t, qk in zip(shoot(temperature, d, q, resistance), q))


def gradient(temperature, d, q, resistance, weight):
    """dJ/dq_k = 2 w q_k + g sum_{m >= k} a^(m-k) 2 (T_{m+1} - set): one forward and one backward pass."""
    a = 1.0 - hv.DT / (resistance * hv.CAPACITY)
    g = hv.DT / hv.CAPACITY
    x = shoot(temperature, d, q, resistance)
    s = 0.0
    out = [0.0] * len(q)
    for k in reversed(range(len(q))):
        s = 2.0 * (x[k] - hv.SETPOINT) + a * s
        out[k] = 2.0 * weight * q[k] + g * s
    return out


def solve(temperature, n, steps, resistance, weight=W, start=None, tol=TOL, max_iter=MAX_ITER):
    """Accelerated projected gradient method for the box constrained quadratic of one solve.

    Step 1/L with L = 2 (w + g^2 (sum a^j)^2), an upper bound of the largest curvature; clip to [0, MAX_HEAT];
    Nesterov momentum (the FISTA form, Beck and Teboulle 2009).  Returns (q, gradient evaluations)."""
    a = 1.0 - hv.DT / (resistance * hv.CAPACITY)
    g = hv.DT / hv.CAPACITY
    lipschitz = 2.0 * (weight + (g * sum(a ** j for j in range(steps))) ** 2)
    d = forcing(n, steps, resistance)
    q = list(start) if start else [0.0] * steps
    y, t_k, evals = list(q), 1.0, 0
    for _ in range(max_iter):
        gr = gradient(temperature, d, y, resistance, weight)
        evals += 1
        q_new = [min(hv.MAX_HEAT, max(0.0, yi - gi / lipschitz)) for yi, gi in zip(y, gr)]
        move = max(abs(a_ - b_) for a_, b_ in zip(q_new, y)) * lipschitz
        t_new = (1.0 + math.sqrt(1.0 + 4.0 * t_k * t_k)) / 2.0
        y = [qn + (t_k - 1.0) / t_new * (qn - qo) for qn, qo in zip(q_new, q)]
        q, t_k = q_new, t_new
        if move < tol:
            break
    return q, evals


@contextmanager
def policy(decide):
    """Replace the PID of hvac_capstone.simulate by decide(n, temperature) -> heat [kW] for one call, then restore it."""
    state = {'n': 0}

    class Planner:
        def __init__(self, *args, **kwargs):
            pass

        def step(self, setpoint, temperature, dt):
            n = state['n']
            state['n'] += 1
            return decide(n, temperature)

    old = hv.PID
    hv.PID = Planner
    try:
        yield
    finally:
        hv.PID = old


def run_gradient(steps, resistance, weight=W, tol=TOL):
    """Closed loop of 24 h with an N-step gradient MPC (warm start: the last plan shifted by one step).
    Returns the chapter 36 result dict plus 'solves', 'evals' (gradient evaluations in total) and 'per_solve'."""
    if not math.isfinite(weight) or weight < 0:         # a refusal of the same kind as hvac_capstone's R <= 0
        raise ValueError('weight must be finite and non-negative')
    memo = {'plan': None, 'evals': 0, 'solves': 0}

    def decide(n, temperature):
        plan = memo['plan']
        start = plan[1:] + plan[-1:] if plan and steps > 1 else None
        q, evals = solve(temperature, n, steps, resistance, weight, start, tol)
        memo.update(plan=q, evals=memo['evals'] + evals, solves=memo['solves'] + 1)
        return q[0]

    with policy(decide):
        res = cap.run('pid', resistance)
    res.update(solves=memo['solves'], evals=memo['evals'], per_solve=memo['evals'] / memo['solves'])
    return res


def run_binary(steps, resistance, levels=(0.0, None), weight=W):
    """Closed loop of 24 h where each solve tries all len(levels) ** N on/off sequences (levels: 0 and MAX_HEAT)."""
    levels = tuple(hv.MAX_HEAT if v is None else v for v in levels)
    memo = {'evals': 0, 'solves': 0}

    def decide(n, temperature):
        d = forcing(n, steps, resistance)
        best = None
        for seq in itertools.product(levels, repeat=steps):
            j = cost(temperature, d, seq, resistance, weight)
            memo['evals'] += 1
            if best is None or j < best[0]:
                best = (j, seq[0])
        memo['solves'] += 1
        return best[1]

    with policy(decide):
        res = cap.run('pid', resistance)
    res.update(solves=memo['solves'], evals=memo['evals'], per_solve=memo['evals'] / memo['solves'])
    return res


def one_step_closed_form(temperature, n, resistance, weight=W):
    """The N = 1 minimum in closed form (chapter 36): clip(g (set - free) / (g^2 + w))."""
    g = hv.DT / hv.CAPACITY
    free = shoot(temperature, forcing(n, 1, resistance), [0.0], resistance)[0]
    return max(0.0, min(hv.MAX_HEAT, g * (hv.SETPOINT - free) / (g * g + weight)))


if __name__ == '__main__':
    for n_steps in (1, 2, 4, 8, 16):
        r = run_gradient(n_steps, 3.0)
        print(n_steps, f"{r['energy']:.3f} {r['dev']:.2f} {r['sq']:.2f}", r['evals'], f"{r['per_solve']:.1f}")
