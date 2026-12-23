"""Calculations that settle open items of the optimization deep dive (S178), stdlib only, no omc.

horizon_rows (L1-9): why the closed-loop deviation of the N-step MPC goes back up at N = 16.  The planner repeats the forecast with a
period of 24 h beyond the end of the day (horizon.py), so near midnight it pre-heats for the next morning, and the energy is spent
inside the 24 h that are measured while the benefit falls outside.  The check: the same runs with the horizon cut at the end of the
day, and the cost of the first 72 steps (18 h) and the last 24 steps (6 h) apart.
stall_study (L1-12): why BFGS with an absolute gradient tolerance of 1e-6 does not stop when the objective is multiplied by 10000.
nm_clip_rows (L2-6): why two of 16 Nelder-Mead runs stay far above the least J.
phase_rows (L2-10): which part of a heating pulse informs ln G and which ln C, and why a pulse longer than 4 h is worse.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import horizon as hz  # noqa: E402
import gradient as gr  # noqa: E402
import gpbo  # noqa: E402
import oed  # noqa: E402
import search as sr  # noqa: E402
import startstop as ss  # noqa: E402

hv = hz.hv
STEPS = 96                         # 24 h of 0.25 h
SPLIT = 72                         # the first 18 h: no horizon up to N = 24 reaches the end of the day before step 72
HORIZONS = (1, 2, 4, 8, 16, 24)


# --- L1-9: the horizon past midnight ------------------------------------------------------------------------------------

def run_truncated(steps, resistance, weight=hz.W, tol=hz.TOL):
    """Closed loop like horizon.run_gradient, but the horizon at step n is min(steps, STEPS - n): the forecast is not repeated past midnight."""
    memo = {'plan': None}

    def decide(n, temperature):
        m = min(steps, STEPS - n)
        plan = memo['plan']
        start = (plan[1:] + plan[-1:])[:m] if plan and m > 1 else None
        q, _ = hz.solve(temperature, n, m, resistance, weight, start, tol)
        memo['plan'] = q
        return q[0]

    with hz.policy(decide):
        return hz.cap.run('pid', resistance)


def stage_cost(rows, a, b, weight=hz.W):
    """sum (T - set)^2 + w q^2 over the rows a..b-1 (the planner's own J, per step)."""
    return sum((x['temperature_c'] - hv.SETPOINT) ** 2 + weight * x['heat_kw'] ** 2 for x in rows[a:b])


def horizon_rows(resistance=3.0, horizons=HORIZONS):
    out = []
    for end, runner in (('repeat', lambda n: hz.run_gradient(n, resistance)), ('cut', lambda n: run_truncated(n, resistance))):
        for n in horizons:
            r = runner(n)
            out.append({'horizon_end': end, 'n': n, 'deviation_kh': r['dev'], 'sq_deviation_k2h': r['sq'], 'energy_kwh': r['energy'],
                        'j_first_72': stage_cost(r['rows'], 0, SPLIT), 'j_last_24': stage_cost(r['rows'], SPLIT, STEPS)})
    return out


def tolerance_rows(resistance=3.0, n=16, tols=(1e-5, 1e-9)):
    """The stopping rule of the inner solve is not the cause: 16 steps with a much tighter tolerance."""
    out = []
    for tol in tols:
        r = hz.run_gradient(n, resistance, tol=tol)
        out.append({'tol': tol, 'n': n, 'deviation_kh': r['dev'], 'evals_per_solve': r['per_solve']})
    return out


# --- L1-12: the stall of BFGS at the rounding noise of f ---------------------------------------------------------------

def stall_study(scales=(1.0, 100.0, 1e4)):
    """BFGS on s * SSE (the seed 33 data, (ln G, ln C)) with the absolute gradient tolerance 1e-6, as startstop.unit_study.  Returns per scale the iterations and
    the last gradient, and the facts at the stall point: the gradient in the unscaled unit, the Newton step, the change of f that this step produces in floating
    point against the change it should produce, and whether the Armijo line search accepts a step that does not move x."""
    ts, y = sr.data()
    f0, grad0 = gr.sse_log(ts, y), gr.grad_exact(ts, y)
    runs = []
    for s in scales:
        r = gr.minimize(lambda u, v, s=s: s * f0(u, v), lambda u, v, s=s: [s * a for a in grad0(u, v)], gr.START_LOG, 'bfgs', gtol=1e-6)
        runs.append({'scale': s, 'iterations': r['iterations'], 'stopped': r['stopped'], 'last_gradient': r['trace'][-1], 'x': r['x']})
    x = runs[-1]['x']                                    # the stall point of the largest scale
    g = grad0(*x)
    h = [[(grad0(x[0] + (1e-5 if j == 0 else 0.0), x[1] + (1e-5 if j == 1 else 0.0))[i] - grad0(x[0] - (1e-5 if j == 0 else 0.0), x[1] - (1e-5 if j == 1 else 0.0))[i]) / 2e-5
          for j in range(2)] for i in range(2)]
    det = h[0][0] * h[1][1] - h[0][1] * h[1][0]
    d = [-(h[1][1] * g[0] - h[0][1] * g[1]) / det, -(-h[1][0] * g[0] + h[0][0] * g[1]) / det]
    x2 = [a + b for a, b in zip(x, d)]
    fx, f2 = f0(*x), f0(*x2)
    scaled = lambda u, v: runs[-1]['scale'] * f0(u, v)  # noqa: E731
    gs = [runs[-1]['scale'] * a for a in g]
    found = gr.backtrack(scaled, x, scaled(*x), gs, d, step=1.0)
    ref, _ = ss.reference(ts, y)
    return {'runs': runs, 'raw_gradient': max(abs(v) for v in g), 'newton_step': max(abs(v) for v in d), 'gradient_after_newton': max(abs(v) for v in grad0(*x2)),
            'f': fx, 'f_change_float': f2 - fx, 'f_change_predicted': 0.5 * abs(g[0] * d[0] + g[1] * d[1]), 'ulp_f': math.ulp(fx),
            'armijo_step': None if found is None else found[0], 'armijo_x_unchanged': found is not None and found[1] == x,
            'same_as_reference': x == ref, 'cutoff_scale': 1e-6 / max(abs(v) for v in g)}


# --- L2-6: Nelder-Mead and the clip at the edge of the unit square -----------------------------------------------------

def nm_clip_rows(budget=36, reps=16):
    """Nelder-Mead on the room problem of L2-6 (as gpbo.nelder_mead: random start, points outside the unit square evaluated at the clipped point), with the
    first edge of the simplex pointing out (+0.25, the page) and in (-0.25).  Per run, over the first `budget` evaluations: the best J minus the least J,
    the evaluations outside the square, and the evaluations that repeat an earlier (clipped) point."""
    floor = gpbo.room_minimum()[0]
    rows = []
    for k in range(reps):
        seed = gpbo.SEED + k
        rng = random.Random(seed)
        start = [rng.random() for _ in range(2)]
        for label, edge in (('out', 0.25), ('in', -0.25)):
            pts = []

            def g(*x, pts=pts):
                pts.append(tuple(x))
                return gpbo.room_unit(tuple(gpbo.clip(x)))
            sr.nelder_mead(g, start, [edge, edge], ftol=0.0, xtol=0.0, max_evals=budget)
            cut, seen, repeats, best = pts[:budget], set(), 0, math.inf
            for x in cut:
                p = tuple(gpbo.clip(x))
                repeats += p in seen
                seen.add(p)
                best = min(best, gpbo.room_unit(p))
            rows.append({'seed': seed, 'edge': label, 'best_minus_floor': best - floor, 'outside': sum(tuple(x) != tuple(gpbo.clip(x)) for x in cut), 'repeats': repeats,
                         'evaluations': len(cut)})
    return rows


# --- L2-10: which phase of a pulse informs which parameter -------------------------------------------------------------

def _information(rows):
    return [[sum(r[0] * r[0] for r in rows), sum(r[0] * r[1] for r in rows)], [sum(r[0] * r[1] for r in rows), sum(r[1] * r[1] for r in rows)]]


def phase_rows(hours=(1, 2, 3, 4, 5, 6), power=oed.QMAX):
    """For the pulse of L2-10 (`power` W for `h` hours, then zero): the information F_GG and F_CC of ln G and ln C (the J^T J of the sensitivities), the share of
    each that comes from the samples in the cool down, the correlation of the two estimates (the sign of the 'corr' column of the page) and the predicted standard
    deviation of G in percent."""
    out = []
    for h in hours:
        q = oed.pulse(power, h)
        j = oed.jacobian(q, oed.ident.G, oed.ident.C)
        n = int(round(h * 3600.0 / oed.DT))               # samples 1..n are taken while heating, n + 1..36 in the cool down
        full, cool = _information(j), _information(j[n + 1:]) if n < oed.STEPS else [[0.0, 0.0], [0.0, 0.0]]
        rho = full[0][1] / math.sqrt(full[0][0] * full[1][1])
        out.append({'hours': h, 'f_gg': full[0][0], 'f_cc': full[1][1], 'cool_share_gg': cool[0][0] / full[0][0], 'cool_share_cc': cool[1][1] / full[1][1],
                    'corr': -rho, 'sd_g_percent': 100.0 * oed.SIGMA / math.sqrt(full[0][0] * (1.0 - rho * rho))})
    return out
