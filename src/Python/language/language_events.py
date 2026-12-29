#!/usr/bin/env python3
"""Writing discrete events (language L1-3 and L2-7, S260): the exact things that the omc models of src/Modelica/language-experiments/events/ are checked against.

Standard library only.  One room with a heater (C dT/dt = Q h + G (T_out - T), h = 1 when the heater is on, 0 when off) has a closed-form solution on every
stretch where h is constant: T moves along an exponential toward T_out + Q h / G with the time constant tau = C / G.  So, for a thermostat that switches
at known temperatures, everything is exact:

  * the switching times, the period, the duty (on-time / period) and the on-time accumulated by a given time
  * the temperature at any time (a piecewise exponential)
  * a heater-energy meter that is reset (reinit) when it reaches a limit
  * a proportional band instead of the on-off switch: three stretches (full power, the ramp, the steady state) that are also exponentials (L2-7)
"""
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / 'src/Modelica/language-experiments/events'

C, G, Q, T_OUT = 2e5, 50.0, 500.0, 0.0
TAU = C / G                       # 4000 s
T_ON = T_OUT + Q / G              # 10 degC: where the room goes with the heater on
T_OFF = T_OUT                     # 0 degC: where it goes with the heater off
TLOW, THIGH = 3.0, 6.0
STOP, INTERVAL, TOLERANCE = 20000.0, 100.0, 1e-10


def rise_time(a, b):
    """Time for the room to go from a to b (a < b < T_ON) with the heater on."""
    return TAU * math.log((T_ON - a) / (T_ON - b))


def fall_time(a, b):
    """Time for the room to go from a to b (b < a) with the heater off."""
    return TAU * math.log((a - T_OFF) / (b - T_OFF))


def segments(tlow=TLOW, thigh=THIGH, t_end=STOP, t0=0.0):
    """The stretches of the thermostat from T(0) = t0 with the heater on if t0 < tlow (else off): [(start, end, T at start, heater on)].  The last one ends at t_end."""
    out, t, temp, on = [], 0.0, t0, t0 < tlow
    while t < t_end:
        if on:
            dt = rise_time(temp, thigh) if temp < thigh else 0.0
            goal = thigh
        else:
            dt = fall_time(temp, tlow) if temp > tlow else 0.0
            goal = tlow
        end = min(t + dt, t_end)
        out.append((t, end, temp, on))
        temp, t, on = goal, t + dt, not on
    return out


def switch_times(tlow=TLOW, thigh=THIGH, t_end=STOP, t0=0.0):
    """[(time, 'off' or 'on')]: the times at which the heater switches (before t_end)."""
    segs = segments(tlow, thigh, t_end, t0)
    return [(s[0], 'on' if s[3] else 'off') for s in segs[1:]]


def temperature(t, tlow=TLOW, thigh=THIGH, t0=0.0):
    """The exact room temperature at time t."""
    if t <= 0.0:
        return t0
    for start, end, temp, on in segments(tlow, thigh, t, t0):
        if start <= t <= end:
            goal = T_ON if on else T_OFF
            return goal + (temp - goal) * math.exp(-(t - start) / TAU)
    raise ValueError(t)


def on_time(t, tlow=TLOW, thigh=THIGH, t0=0.0):
    """The time the heater has been on until t (the state `onTime` of the models)."""
    return sum(min(end, t) - start for start, end, _, on in segments(tlow, thigh, t, t0) if on and start < t)


def period(tlow=TLOW, thigh=THIGH):
    """One on stretch (tlow to thigh) and one off stretch (thigh to tlow)."""
    return rise_time(tlow, thigh) + fall_time(thigh, tlow)


def duty(tlow=TLOW, thigh=THIGH):
    return rise_time(tlow, thigh) / period(tlow, thigh)


def count_switches(tlow=TLOW, thigh=THIGH, t_end=STOP, t0=0.0):
    """(switchings, switch-ons) before t_end."""
    s = switch_times(tlow, thigh, t_end, t0)
    return len(s), sum(1 for _, k in s if k == 'on')


# --- heater-energy meter with reinit (ThermoReinit) -----------------------------------------------------------------------------------

E_LIMIT = 2e6                      # J: the meter is reset to 0 when it reaches this


def energy_meter(t_end=STOP, tlow=TLOW, thigh=THIGH):
    """(resets, energy at t_end): the meter integrates the heater power and is reset when it reaches E_LIMIT.  Q x on-time is the total heat; each reset removes E_LIMIT."""
    total = Q * on_time(t_end, tlow, thigh)
    n = int(total // E_LIMIT)
    return n, total - n * E_LIMIT


# --- L2-7: the same room with the on-off switch replaced ------------------------------------------------------------------------------

TS, W = 4.0, 0.5                   # set point and half width of the band (RampIf and the other Ramp models)
T1, H = 6000.0, 100.0              # switch-off time and half width of the transition (StepTime models)
STOP_RAMP, STOP_STEP = 20000.0, 12000.0


def ramp_equilibrium(ts=TS, w=W):
    """Where the room settles when the power falls linearly from Q at ts - w to 0 at ts + w: Q (ts + w - T) / (2 w) + G (T_out - T) = 0."""
    k = Q / (2 * w)
    return (k * (ts + w) + G * T_OUT) / (G + k)


def ramp_exact(t, ts=TS, w=W):
    """RampIf, RampMinMax, RampNoEvent: full power until the room reaches ts - w (an exponential toward T_ON), then an exponential toward the equilibrium of the band."""
    a = ts - w
    t_a = rise_time(0.0, a)
    if t <= t_a:
        return T_ON * (1.0 - math.exp(-t / TAU))
    eq = ramp_equilibrium(ts, w)
    tau2 = C / (G + Q / (2 * w))
    return eq + (a - eq) * math.exp(-(t - t_a) / tau2)


def smoothstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


def smoothstep_equilibrium(ts=TS, w=W):
    """RampSmoothStep: the room settles where Q (1 - smoothstep(x)) = G (T - T_out), x = (T - (ts - w)) / (2 w).  The left side falls and the right side rises, so bisection finds the one root."""
    lo, hi = ts - w, ts + w
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if Q * (1.0 - smoothstep((mid - (ts - w)) / (2 * w))) > G * (mid - T_OUT):
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def step_time_exact(t, t1=T1):
    """StepTimeIf, StepTimeNoEvent: full power until t1, then off."""
    if t <= t1:
        return T_ON * (1.0 - math.exp(-t / TAU))
    return T_ON * (1.0 - math.exp(-t1 / TAU)) * math.exp(-(t - t1) / TAU)


def smooth_time_exact(t, t1=T1, h=H):
    """StepTimeSmooth: the power is Q (1 - 3 x^2 + 2 x^3), x = (time - (t1 - h)) / (2 h) on the transition, Q before it and 0 after it.
    On the transition, T' = -T / tau + (Q / C) p(u) with u = time - (t1 - h) and p a cubic; the integral of a polynomial times an exponential is
    exp(v / tau) tau (p - tau p' + tau^2 p'' - tau^3 p''') in closed form."""
    a = t1 - h
    ta = step_time_exact(min(t, a))
    if t <= a:
        return ta
    d = 2 * h

    def p(u):
        return 1.0 - 3.0 * (u / d) ** 2 + 2.0 * (u / d) ** 3

    def anti(u):
        x = u / d
        d1, d2, d3 = (-6 * x + 6 * x * x) / d, (-6 + 12 * x) / d ** 2, 12 / d ** 3
        return math.exp(u / TAU) * TAU * (p(u) - TAU * d1 + TAU ** 2 * d2 - TAU ** 3 * d3)

    def inside(u):
        return ta * math.exp(-u / TAU) + (Q / C) * math.exp(-u / TAU) * (anti(u) - anti(0.0))

    if t <= a + d:
        return inside(t - a)
    return inside(d) * math.exp(-(t - a - d) / TAU)


def smoothstep_reference(t, ts=TS, w=W, dt=0.5):
    """RampSmoothStep has no closed form (the power depends on T through a cubic), so the reference is RK4 with a fixed step (dt = 0.5 s; halving it changes T by less than 1e-12)."""
    def f(temp):
        x = (temp - (ts - w)) / (2 * w)
        return (Q * (1.0 - smoothstep(x)) + G * (T_OUT - temp)) / C

    temp, now = 0.0, 0.0
    while now < t - 1e-12:
        h = min(dt, t - now)
        k1 = f(temp)
        k2 = f(temp + 0.5 * h * k1)
        k3 = f(temp + 0.5 * h * k2)
        k4 = f(temp + h * k3)
        temp += h / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
        now += h
    return temp


# --- statistics that omc prints with -lv=LOG_STATS -----------------------------------------------------------------------------------------

def parse_stats(text):
    """{'state_events', 'time_events', 'steps', 'calls', 'error_test_failures'} read from the messages of a simulate with -lv=LOG_STATS; None for a number that is not printed.
    The wording is that of 1.28.0-dev.beta.2 ('15 state events', '661 steps taken'); another version may print it differently, and then the values are None."""
    def find(pattern):
        m = re.search(pattern, text)
        return int(m.group(1)) if m else None
    return {'state_events': find(r'(\d+) state events'), 'time_events': find(r'(\d+) time events'), 'steps': find(r'(\d+) steps taken'),
            'calls': find(r'(\d+) calls of functionODE'), 'error_test_failures': find(r'(\d+) error test failures')}


def smoothstep_series(times, ts=TS, w=W, dt=0.5):
    """smoothstep_reference at every time of a sorted list (one pass of RK4; a time that is not a multiple of dt gets a shorter last step)."""
    out, temp, now = [], 0.0, 0.0
    for t in times:
        if t > now:
            temp = smoothstep_reference_from(temp, now, t, ts, w, dt)
            now = t
        out.append(temp)
    return out


def smoothstep_reference_from(temp, now, t, ts=TS, w=W, dt=0.5):
    def f(x_temp):
        x = (x_temp - (ts - w)) / (2 * w)
        return (Q * (1.0 - smoothstep(x)) + G * (T_OUT - x_temp)) / C

    while now < t - 1e-12:
        h = min(dt, t - now)
        k1 = f(temp)
        k2 = f(temp + 0.5 * h * k1)
        k3 = f(temp + 0.5 * h * k2)
        k4 = f(temp + h * k3)
        temp += h / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
        now += h
    return temp


# --- L3-1: the same thermostat, but the switch is decided on a clock (SmSpec, the state machine of chapter 17) -------------------------------

def clocked_segments(dt, tlow=TLOW, thigh=THIGH, t_end=STOP, t0=0.0):
    """Like `segments`, but the heater switches at the first clock tick (a multiple of dt) at or after the room reaches the limit, not at the crossing itself.
    The room keeps moving toward the old goal until that tick, so the next crossing comes later than in the continuous thermostat, and the delay adds up from one stretch to the next."""
    out, t, temp, on = [], 0.0, t0, t0 < tlow
    while t < t_end:
        goal_t = T_ON if on else T_OFF
        if on:
            cross = t + (rise_time(temp, thigh) if temp < thigh else 0.0)
        else:
            cross = t + (fall_time(temp, tlow) if temp > tlow else 0.0)
        switch = math.ceil(cross / dt - 1e-12) * dt
        end = min(switch, t_end)
        out.append((t, end, temp, on))
        temp, t, on = goal_t + (temp - goal_t) * math.exp(-(end - t) / TAU), end, not on
    return out


def clocked_switch_times(dt, tlow=TLOW, thigh=THIGH, t_end=STOP, t0=0.0):
    segs = clocked_segments(dt, tlow, thigh, t_end, t0)
    return [(s[0], 'on' if s[3] else 'off') for s in segs[1:]]


def clocked_temperature(t, dt, tlow=TLOW, thigh=THIGH, t0=0.0):
    for start, end, temp, on in clocked_segments(dt, tlow, thigh, max(t, 1e-9), t0):
        if start <= t <= end:
            goal = T_ON if on else T_OFF
            return goal + (temp - goal) * math.exp(-(t - start) / TAU)
    raise ValueError(t)


def clocked_on_time(t, dt, tlow=TLOW, thigh=THIGH, t0=0.0):
    return sum(min(end, t) - start for start, end, _, on in clocked_segments(dt, tlow, thigh, t, t0) if on and start < t)
