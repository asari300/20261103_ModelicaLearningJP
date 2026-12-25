#!/usr/bin/env python3
"""HVAC deep dive, comfort (S231): L2-18 thermal comfort (mean radiant temperature, operative temperature, heating by air or by surfaces).

Standard library only; no random numbers; no omc, no network.  SI units inside (K, W, m); the pages show degC.  The surface temperatures, h_r and the
wall and glass layers are READ from envelope.py (L1-6, L2-13) and the heat capacity of the ventilation air from vent.py (L2-15); nothing in them is changed.

What is NOT here, on purpose: the PMV and PPD indices.  ISO 7730 and ASHRAE 55 are paid standards that this repository has not read, so no formula of
theirs is written down or implemented (the Buildings model Buildings.Utilities.Comfort.Fanger is only read for its inputs and outputs, not run and not copied).
The room, the person and every temperature below are an assumption of the page or a synthetic case, not a measurement and not a value of a standard.

The room is a box 8 x 5 x 3 m (floor 40 m2, the room of L1-6 and L2-15).  Its window wall is y = 0 and carries one window; every other surface is held at the air
temperature (they border other rooms).  A person is a small sphere (centre 1.1 m above the floor): for a small sphere the view factor of a surface is the
solid angle that the surface subtends divided by 4 pi (own derivation, checked here by a numerical integral and by the sum of the six walls, which must be 1).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import envelope as ev  # noqa: E402
import vent as V  # noqa: E402

T0 = 273.15
LX, LY, LZ = 8.0, 5.0, 3.0
SILL, HEAD = 0.8, 2.8               # window from 0.8 to 2.8 m above the floor
PERSON_Z = 1.1
EPS_BODY = 0.9                      # emissivity of clothing and skin used for h_r (L2-13 uses 0.9 for room surfaces too): an assumption
A_BOX = 2.0 * (LX * LY + LX * LZ + LY * LZ)          # 158 m2 of surfaces around the air
A_ENV, G_ENV = 138.0, None          # envelope of L1-6 (90 m2 wall, 40 m2 roof, 8 m2 glass) and its G: set below
VOLUME = LX * LY * LZ
HC_SURFACE = 3.0                    # W/(m2 K), air to room surfaces (the fixed value of L2-13)
U_ASSUMED_WINDOW = 2.0              # W/(m2 K): the "assumed window" of L2-14 (U 2.0), not a product
T_PERSON_HC = 3.0                   # W/(m2 K), convective coefficient of the body in still air: assumption (L2-13 uses 3 for a room surface)


def envelope_g():
    return V.envelope_g()


G_ENV = envelope_g()


# ---- view factors of a small sphere -----------------------------------------------------------------------------------

def _g(u, w, d):
    return math.atan(u * w / (d * math.sqrt(u * u + w * w + d * d)))


def solid_angle(d, u1, u2, w1, w2):
    """Solid angle (sr) of the rectangle [u1,u2] x [w1,w2] in a plane at distance d from the point; u, w measured from the foot of the perpendicular.
    Closed form: the corner term atan(u w / (d sqrt(u^2 + w^2 + d^2))) with inclusion-exclusion over the four corners."""
    return _g(u2, w2, d) - _g(u1, w2, d) - _g(u2, w1, d) + _g(u1, w1, d)


def solid_angle_numeric(d, u1, u2, w1, w2, n=400):
    """Midpoint rule of the integral of d / r^3 dA over the rectangle (independent of the closed form)."""
    du, dw = (u2 - u1) / n, (w2 - w1) / n
    total = 0.0
    for i in range(n):
        u = u1 + (i + 0.5) * du
        for j in range(n):
            w = w1 + (j + 0.5) * dw
            total += d / (u * u + w * w + d * d) ** 1.5
    return total * du * dw


def window_rect(width):
    """x-range of a window of the given width centred on the 8 m wall."""
    return (LX - width) / 2.0, (LX + width) / 2.0


def view_factors(px, py, width=4.0, pz=PERSON_Z, numeric=False):
    """View factors of a small sphere at (px, py, pz) to the seven surfaces of the room (window, rest of the window wall, far wall, two side walls, floor, ceiling)."""
    sa = solid_angle_numeric if numeric else solid_angle
    xa, xb = window_rect(width)
    wall = sa(py, -px, LX - px, -pz, LZ - pz)
    win = sa(py, xa - px, xb - px, SILL - pz, HEAD - pz)
    omega = {'window': win, 'wall_rest': wall - win,
             'wall_far': sa(LY - py, -px, LX - px, -pz, LZ - pz),
             'wall_left': sa(px, -py, LY - py, -pz, LZ - pz), 'wall_right': sa(LX - px, -py, LY - py, -pz, LZ - pz),
             'floor': sa(pz, -px, LX - px, -py, LY - py), 'ceiling': sa(LZ - pz, -px, LX - px, -py, LY - py)}
    return {k: v / (4.0 * math.pi) for k, v in omega.items()}


def areas(width=4.0):
    win = width * (HEAD - SILL)
    return {'window': win, 'wall_rest': LX * LZ - win, 'wall_far': LX * LZ, 'wall_left': LY * LZ, 'wall_right': LY * LZ, 'floor': LX * LY, 'ceiling': LX * LY}


def surface_temps(t_air_k, t_out_k, window='single', width=4.0):
    """Inner surface temperatures (K): window (single 6 mm glass or the assumed U = 2.0 window) and the rest of the window wall (the insulated wall of L1-6),
    with the natural convection and exact radiation of L2-13 against room surroundings at the air temperature.  Every other surface is at the air temperature."""
    r_wall = ev.r_total(ev.wall('inside')) - ev.RSI
    r_glass = ev.r_total([ev.layer('glass', 0.006)]) - ev.RSI
    r_win = r_glass if window == 'single' else 1.0 / U_ASSUMED_WINDOW - ev.RSI
    t_win = ev.inner_surface(r_win, t_air_k, t_out_k, 0.9, 'natural')[0]
    t_wall = ev.inner_surface(r_wall, t_air_k, t_out_k, 0.9, 'natural')[0]
    return {'window': t_win, 'wall_rest': t_wall, 'wall_far': t_air_k, 'wall_left': t_air_k, 'wall_right': t_air_k, 'floor': t_air_k, 'ceiling': t_air_k}


def mrt_weighted(weights, temps):
    """Linear weighted mean (the weights are normalised here)."""
    s = sum(weights.values())
    return sum(weights[k] * temps[k] for k in weights) / s


def mrt_fourth_power(weights, temps):
    """Mean radiant temperature from the fourth powers (exact for black surfaces); the linear form differs from it by the amount the page quotes."""
    s = sum(weights.values())
    return (sum(weights[k] * temps[k] ** 4 for k in weights) / s) ** 0.25


def h_r(t_mean_k=T0 + 20.0, eps=EPS_BODY):
    return ev.h_rad_lin(eps, t_mean_k)


def operative(t_air_k, t_mr_k, hc=T_PERSON_HC, hr=None):
    return ev.operative_temperature(t_air_k, t_mr_k, hc, h_r() if hr is None else hr)


def air_weight(hc, hr=None):
    """Weight of the air temperature in the operative temperature, hc / (hc + hr)."""
    hr = h_r() if hr is None else hr
    return hc / (hc + hr)


def air_weight_velocity(v):
    """Weight of the air temperature of the air-speed form quoted by the secondary source [Wikipedia, operative temperature]: sqrt(10 v) / (1 + sqrt(10 v)).
    Where that form comes from is not read (the article cites a handbook); it is used here only to compare with hc / (hc + hr)."""
    s = math.sqrt(10.0 * v)
    return s / (1.0 + s)


def person_case(distance, window='single', width=4.0, t_air_c=22.0, t_out_c=0.0, px=LX / 2.0):
    """Mean radiant and operative temperature (degC) of a person at `distance` m from the window wall, by view factors and by area weights."""
    ta, to = t_air_c + T0, t_out_c + T0
    temps = surface_temps(ta, to, window, width)
    f = view_factors(px, distance, width)
    mrt_f = mrt_weighted(f, temps)
    mrt_a = mrt_weighted(areas(width), temps)
    return {'f_window': f['window'], 'a_window': areas(width)['window'] / A_BOX, 't_window': temps['window'] - T0, 'mrt_view': mrt_f - T0, 'mrt_area': mrt_a - T0,
            'top_view': operative(ta, mrt_f) - T0, 'top_area': operative(ta, mrt_a) - T0, 'mrt_view4': mrt_fourth_power(f, temps) - T0}


# ---- heating by air or by surfaces ---------------------------------------------------------------------------------------

def g_so():
    """Conductance (W/K) from the lumped inner surface to outdoor air: the G of L1-6 without the inner film (R_si = 0.13 over 138 m2)."""
    return 1.0 / (1.0 / G_ENV - ev.RSI / A_ENV)


def g_vent(n_ach):
    return V.vol_heat_capacity(T0 + 20.0) * V.flow_from_ach(n_ach, VOLUME)


def two_node(t_op_c, t_out_c, f_rad, n_ach, hc_body=T_PERSON_HC):
    """Steady heating of the box by a heater of power Q that puts a share f_rad into the (lumped) inner surface and the rest into the air, so that the operative
    temperature of a person is t_op_c.  Air node: ventilation g_v and exchange g_cs = HC_SURFACE * 158 m2 with the surfaces; surface node: g_so to outdoors.
    The person feels (hc T_air + hr T_surface) / (hc + hr).  Returns dict (degC and W)."""
    gv, gcs, gso = g_vent(n_ach), HC_SURFACE * A_BOX, g_so()
    w = air_weight(hc_body)
    to = t_out_c + 0.0
    a = [[gv + gcs, -gcs, -(1.0 - f_rad)], [-gcs, gso + gcs, -f_rad], [w, 1.0 - w, 0.0]]
    b = [gv * to, gso * to, t_op_c]
    ta, ts, q = V.solve_linear(a, b)
    return {'t_air': ta, 't_surface': ts, 'q': q, 'q_vent': gv * (ta - to), 'q_env': gso * (ts - to), 'residual_air': gv * (ta - to) + gcs * (ta - ts) - (1.0 - f_rad) * q,
            'residual_surface': gso * (ts - to) + gcs * (ts - ta) - f_rad * q}


def air_temperature_for(t_mr_c, t_op_c, hc=T_PERSON_HC):
    """Air temperature (degC) that gives the operative temperature t_op_c when the mean radiant temperature is t_mr_c."""
    w = air_weight(hc)
    return (t_op_c - (1.0 - w) * t_mr_c) / w


def breakeven_ach(f_rad=1.0, t_op_c=20.0, t_out_c=0.0, hc_body=T_PERSON_HC, lo=0.05, hi=10.0):
    """Air change rate (1/h) at which heating by surfaces (share f_rad) needs the same total power as heating the air, for the same operative temperature.
    Below it the surface heating needs more power in this model, above it less.  Bisection on Q(f_rad) - Q(0)."""
    def diff(n):
        return two_node(t_op_c, t_out_c, f_rad, n, hc_body)['q'] - two_node(t_op_c, t_out_c, 0.0, n, hc_body)['q']
    a, b = lo, hi
    if diff(a) * diff(b) > 0:
        return None
    for _ in range(80):
        m = 0.5 * (a + b)
        if diff(a) * diff(m) <= 0:
            b = m
        else:
            a = m
    return 0.5 * (a + b)


def air_for_operative(distance, t_op_c=20.0, window='single', width=4.0, t_out_c=0.0, px=LX / 2.0):
    """Air temperature (degC) at which the operative temperature of the person at `distance` from the window wall is t_op_c (the window surface follows the air
    temperature).  Bisection; the person case uses view factors."""
    lo, hi = t_op_c, t_op_c + 15.0
    for _ in range(80):
        m = 0.5 * (lo + hi)
        if person_case(distance, window, width, m, t_out_c, px)['top_view'] < t_op_c:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def crossing_distance(width=4.0, px=LX / 2.0):
    """Distance (m) from the window wall at which the view factor of the window equals its share of the room's surface area (view factor larger nearer, smaller farther)."""
    share = areas(width)['window'] / A_BOX
    lo, hi = 0.3, LY - 0.3
    for _ in range(80):
        m = 0.5 * (lo + hi)
        if view_factors(px, m, width)['window'] > share:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def h_c_from_velocity(v):
    """Convective coefficient implied by the air-speed form of the secondary source: hr * sqrt(10 v) (from w = hc / (hc + hr) = sqrt(10 v) / (1 + sqrt(10 v)))."""
    return h_r() * math.sqrt(10.0 * v)
