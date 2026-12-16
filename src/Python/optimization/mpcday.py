"""The 24-hour closed loop of the chapter 36 room with the one-step MPC, the heating weight w given for the day and the night (S142), stdlib only.

hvac_capstone.simulate has the one-step MPC with the weight 0.002 inside; horizon.run_gradient(1, R, w) changes the weight and solves the step
by an iteration.  The one-step minimum is in closed form, clip(g (set - free) / (g^2 + w)) (horizon.one_step_closed_form), so a day costs
about 100 microseconds here.  With w_day = w_night the result equals horizon.run_gradient (the tests check it to 1e-6 relative).
'Day' is 08:00 to 18:00, the hours of the internal gain of chapter 36.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe  # noqa: E402

cap, hv = doe.cap, doe.hv
PRICE = cap.PRICE                       # 30 yen / kWh
LAMBDA = 3.0                            # yen / (K^2 h): the weight of chapter 36's example and of L1-7's failure search
LOG_W = (-4.0, 0.7)                     # range of log10 w: 1e-4 to 5, the range of the L1-7 designs
R_ROOM = 3.0

_GAIN = hv.DT / hv.CAPACITY
_STEPS = [(n * hv.DT, 5 + 4 * math.sin(2 * math.pi * (n * hv.DT - 8) / 24), 0.3 + (0.7 if 8 <= n * hv.DT < 18 else 0.0)) for n in range(96)]


def day(w_day, w_night, resistance=R_ROOM):
    """Returns (energy kWh, deviation K h, squared deviation K^2 h) of one closed loop day starting at 19 degC."""
    t = 19.0
    energy = dev = sq = 0.0
    dt, cap_, set_, max_heat, cop = hv.DT, hv.CAPACITY, hv.SETPOINT, hv.MAX_HEAT, hv.COP  # locals: this loop runs 1e5 times per figure build
    g2 = _GAIN * _GAIN
    for time, outdoor, internal in _STEPS:
        loss = (outdoor - t) / resistance
        free = t + dt * (loss + internal) / cap_
        w = w_day if 8 <= time < 18 else w_night
        heat = max(0.0, min(max_heat, _GAIN * (set_ - free) / (g2 + w)))
        e = set_ - t
        dev += abs(e) * dt
        sq += e * e * dt
        t += dt * (loss + internal + heat) / cap_
        energy += heat * dt / cop
    return energy, dev, sq


def objectives(a, b):
    """(cost yen, deviation K h) for log10 w of the day and of the night: the two objectives of L1-7's second case."""
    energy, dev, _ = day(10.0 ** a, 10.0 ** b)
    return PRICE * energy, dev


def scalar_cost(a, b, lam=LAMBDA):
    """J = price * E + lambda * S2 of L1-7's weighted sum."""
    energy, _, sq = day(10.0 ** a, 10.0 ** b)
    return PRICE * energy + lam * sq


def from_unit(u):
    lo, hi = LOG_W
    return tuple(lo + (hi - lo) * v for v in u)
