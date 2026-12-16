#!/usr/bin/env python3
"""Experiments of L1-7 (S128, X08): an algebraic loop inside the right-hand side, and events (discontinuities), standard library only.

E0  a semi-explicit DAE  x' = -x + z,  0 = z^3 + z - (1 - x):  every evaluation of the right-hand side solves the algebraic equation by Newton.
E1  a heater that switches off when y crosses 0.5:  y' = -y + u,  u = 1 until y = 0.5 (at t = ln 2), then 0.  Exact solution known.
    - fixed-step RK4 that does not know where the switch is (the right-hand side just jumps), against RK4 with the event located by bisection;
    - adaptive Dormand-Prince 5(4) (adaptive.py, SciPy-like step control) that ignores the jump, against one that stops at the event and restarts.
E2  a bouncing ball (y'' = -g, v+ = -e v-):  a step-end check against locating the impact by bisection.  RK4 is exact for the constant
    acceleration, so the whole difference is the event handling.
E3  two zero crossings inside one step are missed by a check of the sign at the step ends.
E4  the chapter 10 thermostat checked only at the end of each grid step (thermostat_switch_times): the delay of every switch adds up (S147, S151).
Page numbers come from fig_solvers.py, which writes these results to data/solvers/.  tests/test_solver_experiments.py checks them.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive as ad  # noqa: E402

T_SWITCH, T_END = math.log(2.0), 3.0               # the switch is at y = 0.5, i.e. at t = ln 2; run length [s]
SWITCH_STEPS = tuple(12 * 2 ** k for k in range(0, 9))      # 12 ... 3072 steps over 3 s: dt = 0.25 ... 0.00098 s
TOLERANCES = ((1e-3, 1e-6), (1e-6, 1e-9), (1e-9, 1e-12))   # (rtol, atol), the three of adaptive.TOLERANCES
G, RESTITUTION, BALL_T, BALL_Y0 = 9.81, 0.8, 3.5, 1.0
BALL_DTS = (0.1, 0.05, 0.025, 0.0125, 0.00625)


def heater_exact(t):
    return 1.0 - math.exp(-t) if t <= T_SWITCH else 0.5 * math.exp(-(t - T_SWITCH))


def rk4_step(f, t, y, h):
    k1 = f(t, y)
    k2 = f(t + h / 2, y + h / 2 * k1)
    k3 = f(t + h / 2, y + h / 2 * k2)
    k4 = f(t + h, y + h * k3)
    return y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def heater_jump(t, y):
    """The switch written as a jump of the right-hand side in time (the solver is not told where)."""
    return -y + (1.0 if t < T_SWITCH else 0.0)


def heater_fixed(steps, located):
    """Largest |error| at the grid points of fixed-step RK4 over T_END.  located=False: the jump is inside the step it falls in.
    located=True: the state event y = 0.5 is found by bisection on the step length (60 halvings), the step is cut there, u is set to 0."""
    h, y, t, u, worst = T_END / steps, 0.0, 0.0, 1.0, 0.0
    for i in range(steps):
        if not located:
            y = rk4_step(heater_jump, t, y, h)
        elif u == 1.0:
            on = lambda tt, yy: -yy + 1.0
            y_new = rk4_step(on, t, y, h)
            if y_new >= 0.5:
                lo, hi = 0.0, h
                for _ in range(60):
                    mid = (lo + hi) / 2
                    lo, hi = (lo, mid) if rk4_step(on, t, y, mid) >= 0.5 else (mid, hi)
                u = 0.0
                y_new = rk4_step(lambda tt, yy: -yy, t + hi, rk4_step(on, t, y, hi), h - hi)
            y = y_new
        else:
            y = rk4_step(lambda tt, yy: -yy, t, y, h)
        t = (i + 1) * h
        worst = max(worst, abs(y - heater_exact(t)))
    return worst


def heater_adaptive(rtol, atol, split):
    """Adaptive Dormand-Prince 5(4).  split=False: one run over the jump.  split=True: stop at the event time, restart after it.
    Returns (accepted, rejected, f evaluations, smallest step tried, largest |error| at the accepted points)."""
    if not split:
        attempts, evals = ad.integrate(heater_jump, 0.0, T_END, rtol, atol, 0.1)
        points = [(a['t'] + a['h'], a['y5']) for a in attempts if a['accepted']]
    else:
        first, e1 = ad.integrate(lambda t, y: 1.0 - y, 0.0, T_SWITCH, rtol, atol, 0.1)
        y_switch = [a for a in first if a['accepted']][-1]['y5']
        second, e2 = ad.integrate(lambda t, y: -y, y_switch, T_END - T_SWITCH, rtol, atol, 0.1)
        attempts, evals = first + second, e1 + e2
        points = [(a['t'] + a['h'], a['y5']) for a in first if a['accepted']] + \
                 [(T_SWITCH + a['t'] + a['h'], a['y5']) for a in second if a['accepted']]
    accepted = sum(1 for a in attempts if a['accepted'])
    return {'accepted': accepted, 'rejected': len(attempts) - accepted, 'evaluations': evals, 'h_min': min(a['h'] for a in attempts),
            'max_error': max(abs(y - heater_exact(t)) for t, y in points)}


def ball_exact(t_end=BALL_T, y0=BALL_Y0, e=RESTITUTION, g=G):
    """Height after t_end, flight by flight (closed form)."""
    t, y, v = 0.0, y0, 0.0
    while True:
        flight = (v + math.sqrt(v * v + 2 * g * y)) / g
        if t + flight >= t_end:
            s = t_end - t
            return y + v * s - g * s * s / 2
        v_hit = -(v - g * flight)
        t, y, v = t + flight, 0.0, e * v_hit


def ball_fixed(dt, located, t_end=BALL_T, y0=BALL_Y0, e=RESTITUTION, g=G):
    """Fixed-step RK4 of y'' = -g with the bounce handled by a check at the end of the step (located=False: y is set to 0 and v to -e v)
    or by bisection on the step length for the zero of y (located=True, several bounces in one step are handled).  Returns (|y - exact| at t_end, impacts)."""
    steps = round(t_end / dt)

    def step(y, v, h):
        k1y, k1v = v, -g
        k2y, k2v = v + h / 2 * k1v, -g
        k3y, k3v = v + h / 2 * k2v, -g
        k4y, k4v = v + h * k3v, -g
        return y + h / 6 * (k1y + 2 * k2y + 2 * k3y + k4y), v + h / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)

    y, v, impacts = y0, 0.0, 0
    for _ in range(steps):
        remaining = dt
        while remaining > 0:
            y_new, v_new = step(y, v, remaining)
            if y_new >= 0:
                y, v, remaining = y_new, v_new, 0.0
            elif not located:
                y, v, remaining, impacts = 0.0, -e * v_new, 0.0, impacts + 1
            else:
                lo, hi = 0.0, remaining
                for _ in range(60):
                    mid = (lo + hi) / 2
                    lo, hi = (lo, mid) if step(y, v, mid)[0] < 0 else (mid, hi)
                y_hit, v_hit = step(y, v, lo)
                y, v, remaining, impacts = 0.0, -e * v_hit, remaining - lo, impacts + 1
                if remaining < 1e-15:
                    remaining = 0.0
    return abs(y - ball_exact(t_end, y0, e, g)), impacts


def ball_impacts(t_end=BALL_T, y0=BALL_Y0, e=RESTITUTION, g=G):
    """(number of impacts up to t_end, the time at which the infinite sequence ends)."""
    t1 = math.sqrt(2 * y0 / g)
    return sum(1 for n in range(1, 200) if t1 * (1 + 2 * e * (1 - e ** (n - 1)) / (1 - e)) <= t_end), t1 * (1 + e) / (1 - e)


def crossings_seen(h, lo=0.75, hi=1.25, zeros=(1.03, 1.12)):
    """Sign changes of g(t) = (t - 1.03)(t - 1.12) found by comparing the signs at the grid points with step h (there are 2 zeros)."""
    g = lambda t: (t - zeros[0]) * (t - zeros[1])
    n = round((hi - lo) / h)
    return sum(1 for i in range(n) if g(lo + i * h) * g(lo + (i + 1) * h) < 0)


# E0: the algebraic loop inside the right-hand side
def algebraic_z(x, z0=0.0, tol=1e-13):
    """Solve z^3 + z = 1 - x by Newton from z0.  Returns (z, iterations)."""
    z, count = z0, 0
    while True:
        g = z ** 3 + z - (1.0 - x)
        count += 1
        if abs(g) < tol or count > 50:
            return z, count
        z -= g / (3 * z * z + 1.0)


def dae_run(steps, t_end=5.0):
    """x' = -x + z(x), x(0) = 0, fixed-step RK4; every evaluation solves the algebraic equation (warm-started from the previous z).
    Returns (f evaluations, Newton iterations in total, x at t_end)."""
    state = {'z': 0.0, 'iters': 0, 'evals': 0}

    def f(t, x):
        state['z'], n = algebraic_z(x, state['z'])
        state['iters'] += n
        state['evals'] += 1
        return -x + state['z']

    h, x = t_end / steps, 0.0
    for i in range(steps):
        x = rk4_step(f, i * h, x, h)
    return state['evals'], state['iters'], x


def thermostat_switch_times(h):
    """Switch times of the chapter 10 thermostat (RoomControl, 86400 s) found by checking the condition only at the end of each grid step of h s.
    Inside a step the room is solved exactly, so the whole error is the detection delay (it adds up over the switches).
    The same way an FMPy Euler grid and a fixed step RK4 find a switch (S147: 127 switches, 137.6 s at h = 1; 124 at h = 10)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'figures'))
    import fig_room_control as room
    temp, heater, found = room.T0, True, []
    for i in range(round(room.STOP / h)):
        tss = room.steady(room.QMAX if heater else 0.0)
        temp = tss + (temp - tss) * math.exp(-h / room.TAU)
        t = (i + 1) * h
        if heater and temp > room.SETPOINT + room.BAND:
            heater = False
            found.append(t)
        elif not heater and temp < room.SETPOINT - room.BAND:
            heater = True
            found.append(t)
    return found
