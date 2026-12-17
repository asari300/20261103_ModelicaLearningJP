"""Objective noise from events: a thermostat room with a switching threshold as the design variable (S160), stdlib only.

The room is chapter 36's (C = 3 kWh/K, R = 3 K/kW, outside and internal gain as in hvac_capstone.simulate, 0.25 h forward Euler).  The heater is an on / off
thermostat: on (6 kW) below the threshold p, off above p + BAND.  The design variable is p; J(p) = 30 E + 3 S2 of the 24 h day (E electric kWh, S2 squared deviation
from 21 degC in K^2 h).  Two ways to find the switching:
  'step end': the thermostat looks at the temperature at the start of each step (the chapter's hysteresis controller): the switching time is a multiple of dt.
  'located': when the step would cross a threshold, the step is split at the crossing (linear interpolation of the Euler step) and the rest of the step runs in the
            new mode: the switching time moves continuously with p.
Random numbers: none (the starts of the searches are on a fixed grid).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mpcday  # noqa: E402

hv = mpcday.hv
BAND = 1.0
RESISTANCE = 3.0


def day(p, dt=0.25, detect='step end'):
    """(J, number of switchings) of the day for the lower threshold p (on below p, off above p + BAND), starting at 19 degC with the heater on."""
    t, on = 19.0, True
    energy = sq = 0.0
    switches = 0
    for n in range(int(round(24.0 / dt))):
        time = n * dt
        outdoor = 5 + 4 * math.sin(2 * math.pi * (time - 8) / 24)
        internal = 0.3 + (0.7 if 8 <= time < 18 else 0.0)
        if detect == 'step end':
            if on and t > p + BAND:
                on, switches = False, switches + 1
            elif not on and t < p:
                on, switches = True, switches + 1
        sq += (hv.SETPOINT - t) ** 2 * dt
        rest = dt                                       # time left in this step
        for attempt in range(2):                        # at most one located crossing per step
            q = hv.MAX_HEAT if on else 0.0
            rate = ((outdoor - t) / RESISTANCE + internal + q) / hv.CAPACITY
            nxt = t + rest * rate
            if detect == 'located' and attempt == 0:
                limit = p + BAND if on else p
                crossed = (on and nxt > limit) or ((not on) and nxt < limit)
                if crossed and rate != 0.0:
                    part = (limit - t) / rate if (limit - t) * rate > 0 else 0.0
                    part = min(rest, max(0.0, part))
                    energy += q * part / hv.COP
                    t += part * rate
                    rest -= part
                    on, switches = (not on), switches + 1
                    continue
            energy += q * rest / hv.COP
            t = nxt
            break
    return mpcday.PRICE * energy + mpcday.LAMBDA * sq, switches


def sweep(lo=19.5, hi=20.5, n=401, dt=0.25, detect='step end'):
    ps = [lo + (hi - lo) * i / (n - 1) for i in range(n)]
    return ps, [day(p, dt, detect)[0] for p in ps]


def jump_stats(values, tol=1e-9):
    """Distinct values, number of changes between neighbours, the largest change, the range max - min."""
    jumps = [abs(b - a) for a, b in zip(values, values[1:])]
    return {'distinct': len({round(v, 9) for v in values}), 'changes': sum(j > tol for j in jumps), 'largest_change': max(jumps), 'range': max(values) - min(values)}


def central_difference(f, p, h):
    return (f(p + h) - f(p - h)) / (2 * h)


def gradient_descent(f, start, h=1e-3, step=0.002, max_iter=300, gtol=1e-6):
    """Plain gradient descent with a central difference and a fixed step (the slope is of the order of 100 yen / K here, hence the small step); stops when |g| < gtol.
    Returns (p, iterations, last gradient)."""
    p = start
    for k in range(1, max_iter + 1):
        g = central_difference(f, p, h)
        if abs(g) < gtol:
            return p, k, g
        p = min(21.0, max(19.0, p - step * g))
    return p, max_iter, g


def golden(f, lo, hi, tol=1e-3):
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    c, d = hi - phi * (hi - lo), lo + phi * (hi - lo)
    fc, fd = f(c), f(d)
    n = 2
    while hi - lo > tol:
        if fc < fd:
            hi, d, fd = d, c, fc
            c = hi - phi * (hi - lo)
            fc = f(c)
        else:
            lo, c, fc = c, d, fd
            d = lo + phi * (hi - lo)
            fd = f(d)
        n += 1
    return 0.5 * (lo + hi), n
