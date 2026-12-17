#!/usr/bin/env python3
"""Experiments of L1-10 (S156): a sampled-data controller and what the clock does to the solver, standard library only.

Plant: x1' = x2, x2' = -x2 + u  (a lag and an integrator, e.g. a position or a level driven through a first-order actuator).
Controller: u = Kp (r - x1) with r = 1, either continuous, or computed from x1 at the clock ticks (period Ts) and held constant between them.

E1  the exactly discretized loop (zero-order hold, the plant integrated exactly between ticks): spectral radius, overshoot, and the largest Ts
    for which the loop is stable.
E2  a fixed-step RK4 simulation whose controller updates at the first step boundary at or after each tick.  If the step divides Ts the ticks are
    hit exactly; if not, the update is late by up to one step.  Error against a fine reference that hits every tick.
E3  adaptive Dormand-Prince 5(4) with the ticks as stops: how many steps the clock forces, against the continuous controller.
"""
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive  # noqa: E402
import rk  # noqa: E402

KP, R = 4.0, 1.0
T_END = 30.0
TICKS_E1 = (0.05, 0.25, 0.5, 1.0, 1.5)
ALIGN_TS = 0.25
ALIGN_STEPS = (0.05, 0.025, 0.07, 0.11)           # the first two divide Ts, the last two do not
REF_STEP = 0.001
E3_END, E3_RTOL, E3_ATOL, E3_H0 = 20.0, 1e-6, 1e-9, 0.1
E3_TICKS = (1.0, 0.1, 0.01)

_C, _A, _B, _BH = ([float(v) for v in rk.DOPRI5.c], [[float(v) for v in r] for r in rk.DOPRI5.a], [float(v) for v in rk.DOPRI5.b],
                   [float(v) for v in rk.DOPRI5.b_hat])


def loop_matrix(ts, kp=KP):
    """x_{k+1} = M x_k + g r for the exactly discretized loop (u = kp (r - x1) held for Ts)."""
    a = math.exp(-ts)
    b1, b2 = ts - (1.0 - a), 1.0 - a
    return [[1.0 - kp * b1, b2], [-kp * b2, a]], [kp * b1, kp * b2]


def radius(ts, kp=KP):
    m, _ = loop_matrix(ts, kp)
    tr, det = m[0][0] + m[1][1], m[0][0] * m[1][1] - m[0][1] * m[1][0]
    disc = cmath.sqrt(tr * tr - 4 * det)
    return max(abs((tr + disc) / 2), abs((tr - disc) / 2))


def critical_ts(kp=KP):
    """Smallest Ts above 0.05 where the spectral radius reaches 1 (scan, then bisection)."""
    lo, step = 0.05, 0.01
    while radius(lo + step, kp) < 1.0:
        lo += step
    hi = lo + step
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if radius(mid, kp) < 1.0 else (lo, mid)
    return 0.5 * (lo + hi)


def sampled_response(ts, t_end=T_END, kp=KP):
    """Positions at the ticks of the exact discretization; returns (overshoot in percent of r, radius)."""
    m, g = loop_matrix(ts, kp)
    x, peak = [0.0, 0.0], 0.0
    for _ in range(round(t_end / ts)):
        x = [m[0][0] * x[0] + m[0][1] * x[1] + g[0] * R, m[1][0] * x[0] + m[1][1] * x[1] + g[1] * R]
        peak = max(peak, x[0])
        if abs(x[0]) > 1e6:
            break
    return 100.0 * (peak - R) / R, radius(ts, kp)


def continuous_overshoot(kp=KP):
    zeta = 0.5 / math.sqrt(kp)
    return 100.0 * math.exp(-math.pi * zeta / math.sqrt(1.0 - zeta * zeta))


def rk4(f, x, h):
    k1 = f(x)
    k2 = f([a + h / 2 * b for a, b in zip(x, k1)])
    k3 = f([a + h / 2 * b for a, b in zip(x, k2)])
    k4 = f([a + h * b for a, b in zip(x, k3)])
    return [a + h / 6 * (p + 2 * q + 2 * r + s) for a, p, q, r, s in zip(x, k1, k2, k3, k4)]


def hybrid_run(h, ts, t_end=T_END):
    """Fixed-step RK4 with the controller held between updates; the update happens at the first step boundary t_j >= tick.  Returns {step index: x1}."""
    n = int(t_end / h + 1e-9)
    x, u, next_tick, out = [0.0, 0.0], 0.0, 0, {0: 0.0}
    for j in range(n):
        t = j * h
        if next_tick * ts <= t + 1e-9:
            u = KP * (R - x[0])
            next_tick += 1
        x = rk4(lambda s, u=u: [s[1], -s[1] + u], x, h)
        out[j + 1] = x[0]
    return out


def alignment_errors(t_end=10.0):
    """E2: max |x1 - reference| over the step grid, for each step size; the reference is hybrid_run(REF_STEP) (it hits every tick)."""
    ref = hybrid_run(REF_STEP, ALIGN_TS, t_end)
    out = []
    for h in ALIGN_STEPS:
        run = hybrid_run(h, ALIGN_TS, t_end)
        scale = round(h / REF_STEP)
        out.append((h, abs(ALIGN_TS / h - round(ALIGN_TS / h)) < 1e-9, max(abs(v - ref[j * scale]) for j, v in run.items())))
    return out


def dopri(f, t, x, h, k1):
    k = [k1]
    for i in range(1, 7):
        k.append(f(t + _C[i] * h, [x[c] + h * sum(_A[i][j] * k[j][c] for j in range(i)) for c in range(2)]))
    new = [x[c] + h * sum(_B[i] * k[i][c] for i in range(7)) for c in range(2)]
    low = [x[c] + h * sum(_BH[i] * k[i][c] for i in range(7)) for c in range(2)]
    return new, low, k


def adaptive_run(ts, rtol=E3_RTOL, atol=E3_ATOL, h0=E3_H0, t_end=E3_END, kp=KP):
    """E3: ts None is the continuous controller; otherwise the controller is held between ticks and the steps stop at every tick.
    Returns dict: steps (accepted + rejected), evaluations, ticks."""
    count = [0]
    state = {'u': kp * R}

    def f(t, x):
        count[0] += 1
        u = kp * (R - x[0]) if ts is None else state['u']
        return [x[1], -x[1] + u]

    t, x, h, tick = 0.0, [0.0, 0.0], h0, 0
    state['u'] = kp * (R - x[0])
    k1, attempts, rejected = f(t, x), 0, False
    while t < t_end - 1e-12:
        stop = t_end if ts is None else min(t_end, (tick + 1) * ts)
        use = min(h, stop - t)
        new, low, k = dopri(f, t, x, use, k1)
        attempts += 1
        norm = max(abs(a - b) / (atol + max(abs(p), abs(a)) * rtol) for a, b, p in zip(new, low, x))
        if norm < 1.0:
            factor = adaptive.MAX_FACTOR if norm == 0.0 else min(adaptive.MAX_FACTOR, adaptive.SAFETY * norm ** adaptive.EXPONENT)
            if rejected:
                factor = min(1.0, factor)
            t, x, rejected = t + use, new, False
            h = max(use * factor, h) if use < h else use * factor
            if ts is not None and abs(t - (tick + 1) * ts) < 1e-12:
                tick += 1
                state['u'] = kp * (R - x[0])
                k1 = f(t, x)                       # the input changed at the tick: the last stage of the step is no longer the next first stage
            else:
                k1 = k[6]
        else:
            h = use * max(adaptive.MIN_FACTOR, adaptive.SAFETY * norm ** adaptive.EXPONENT)
            rejected = True
    return {'steps': attempts, 'evaluations': count[0], 'ticks': tick}
