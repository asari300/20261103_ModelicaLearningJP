#!/usr/bin/env python3
"""Moist air: state quantities, air processes and saturation-pressure formulas (hvac deep dive L1-1, L1-2, L2-1, S216).

Standard library only, SI units (K, Pa, J/kg).  A state is (T, x): dry-bulb temperature in K and humidity ratio x in kg of water
per kg of DRY air.  Enthalpy is J per kg of dry air (not per kg of moist air).  Ideal-gas mixture of dry air and water vapour,
no enhancement factor.  The reference saturation pressure is the one that Modelica.Media.Air.MoistAir (MSL 4.1.0) uses:
saturationPressureLiquid (Saul and Wagner) above 273.16 K, sublimationPressureIce (Wagner et al.) below, blended by spliceFunction.
Nothing here calls omc, FMPy or the network.
"""
import math

P_ATM = 101325.0
M_W, M_A = 0.01801528, 0.0289651159          # kg/mol, the values of MSL's H2O and Air data records
K_MW = M_W / M_A                             # 0.621964713..., the "k_mair" of MoistAir
R_A, R_V = 8.314510 / M_A, 8.314510 / M_W    # J/(kg K), R_NASA_2002 / M
CP_A, CP_V, CP_W, H_FG0 = 1006.0, 1860.0, 4186.0, 2501.0e3   # J/(kg K), J/(kg K), J/(kg K), J/kg at 0 degC
T0 = 273.15

# ---- saturation pressure ------------------------------------------------------------------------------------------

_A = (-7.85951783, 1.84408259, -11.7866497, 22.6807411, -15.9618719, 1.80122502)
_N = (1.0, 1.5, 3.0, 3.5, 4.0, 7.5)


def p_liquid(T):
    """Saul and Wagner, eq. 2.1 (the saturationPressureLiquid of MoistAir), Pa."""
    tc, pc = 647.096, 22.064e6
    r = 1.0 - T / tc
    return math.exp(sum(a * r ** n for a, n in zip(_A, _N)) * tc / T) * pc


def p_ice(T):
    """Wagner, Saul and Pruss, eq. 3.5 (sublimationPressureIce), Pa."""
    r = T / 273.16
    a1, a2 = -13.9281690, 34.7078238
    return math.exp(a1 - a1 * r ** -1.5 + a2 - a2 * r ** -1.25) * 611.657


def _splice(pos, neg, x, dx=1.0):
    s = x / dx
    if s <= -0.9999999999:
        y = 0.0
    elif s >= 0.9999999999:
        y = 1.0
    else:
        y = 0.5 * math.tanh(math.tan(s * 0.5 * math.pi)) + 0.5
    return pos * y + (1.0 - y) * neg


def p_ws(T):
    """Reference saturation pressure of water, Pa: liquid above 273.16 K, ice below, blended over +-1 K as MoistAir does."""
    if T >= 274.16:
        return p_liquid(T)
    if T <= 272.16:
        return p_ice(T)
    return _splice(p_liquid(T), p_ice(T), T - 273.16)


# Approximations of p_ws.  Each takes T in K and returns Pa.  The constants are those on the pages named in book/references.md
# (Wikipedia "Arden Buck equation", "Dew point"; NIST Chemistry WebBook for Antoine); only the differences from p_ws are checked here.
def _magnus(a_hpa, b, c):
    return lambda T: 100.0 * a_hpa * math.exp(b * (T - T0) / (c + (T - T0)))


def _buck(T):
    t = T - T0
    return 100.0 * 6.1121 * math.exp((18.678 - t / 234.5) * (t / (257.14 + t)))


def _antoine(T):
    return 1.0e5 * 10.0 ** (4.6543 - 1435.264 / (T - 64.848))


APPROX = {
    'Tetens': _magnus(6.105, 17.27, 237.7),
    'Sonntag': _magnus(6.112, 17.62, 243.12),
    'Bolton': _magnus(6.112, 17.67, 243.5),
    'Buck': _buck,
    'Antoine': _antoine,
}
APPROX_RANGE_C = {'Tetens': (0.0, 60.0), 'Sonntag': (-45.0, 60.0), 'Bolton': (-30.0, 35.0), 'Buck': (0.0, 50.0), 'Antoine': (255.9 - T0, 373.0 - T0)}


def rel_error(f, t_c, ref=p_ws):
    """(f(T) - ref(T)) / ref(T) at t_c degC; ref is p_ws (liquid above 273.16 K, ice below) unless given."""
    T = t_c + T0
    return f(T) / ref(T) - 1.0


def max_rel_error(f, lo_c, hi_c, step=0.5, ref=p_ws):
    """Largest |relative error| of f against ref on lo_c..hi_c degC (grid step 0.5 K), and where it occurs."""
    n = int(round((hi_c - lo_c) / step))
    return max((abs(rel_error(f, lo_c + i * step, ref)), lo_c + i * step) for i in range(n + 1))


def dew_error_k(f, t_c):
    """Dew-point error in K if the formula f replaces p_ws in 'find T where p_ws(T) = p_v' at p_v = p_ws(t_c)."""
    pv = p_ws(t_c + T0)
    return invert(f, pv, t_c + T0) - (t_c + T0)


def invert(f, p, guess):
    """T with f(T) = p by bisection around guess (f is increasing)."""
    lo, hi = max(150.0, guess - 60.0), guess + 60.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if f(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ---- state quantities -----------------------------------------------------------------------------------------------

def pressure_at_altitude(z):
    """ISA troposphere: p0 (1 - L z / T0)^(g M / (R L)), Pa, z in m (valid to 11 km)."""
    return P_ATM * (1.0 - 0.0065 * z / 288.15) ** (9.80665 * 0.0289644 / (8.31446 * 0.0065))


def x_from_pv(pv, p=P_ATM):
    return K_MW * pv / (p - pv)


def pv_from_x(x, p=P_ATM):
    return p * x / (K_MW + x)


def x_sat(T, p=P_ATM, f=p_ws):
    return x_from_pv(min(f(T), 0.999 * p), p)


def x_from_phi(T, phi, p=P_ATM, f=p_ws):
    return x_from_pv(phi * f(T), p)


def phi_from_x(T, x, p=P_ATM, f=p_ws):
    return pv_from_x(x, p) / f(T)


def X_from_x(x):
    """Mass fraction of water per kg of MOIST air (the X of Modelica.Media) from the humidity ratio x per kg of dry air."""
    return x / (1.0 + x)


def x_from_X(X):
    return X / (1.0 - X)


def t_dew(x, p=P_ATM, f=p_ws):
    """Dew-point temperature, K: T with f(T) = p_v(x)."""
    return invert(f, pv_from_x(x, p), 288.0)


def enthalpy(T, x):
    """J per kg of dry air, zero for dry air at 0 degC and liquid water at 0 degC."""
    t = T - T0
    return CP_A * t + x * (H_FG0 + CP_V * t)


def temperature_from_h(h, x):
    return T0 + (h - x * H_FG0) / (CP_A + x * CP_V)


def specific_volume(T, x, p=P_ATM):
    """m3 per kg of dry air: R_a T (1 + x / k) / p, with x / k = 1.6078 x."""
    return R_A * T * (1.0 + x / K_MW) / p


def density_moist(T, x, p=P_ATM):
    """kg of moist air per m3."""
    return (1.0 + x) / specific_volume(T, x, p)


def t_wet_bulb(T, x, p=P_ATM, f=p_ws, method='bisection', tol=1e-9):
    """Thermodynamic wet-bulb (adiabatic saturation) temperature, K, and the number of function evaluations.

    cp_a t_w + x_s(t_w) (h_fg0 + cp_v t_w) - (x_s(t_w) - x) cp_w t_w = h(T, x).  method: bisection, secant."""
    h = enthalpy(T, x)

    def g(Tw):
        t = Tw - T0
        xs = x_sat(Tw, p, f)
        return CP_A * t + xs * (H_FG0 + CP_V * t) - (xs - x) * CP_W * t - h

    count = [0]

    def ev(Tw):
        count[0] += 1
        return g(Tw)

    if method == 'bisection':
        lo, hi = t_dew(x, p, f) - 1e-6, T + 1e-6
        a, b = ev(lo), ev(hi)
        if a * b > 0:
            return T, count[0]
        while hi - lo > tol:
            mid = 0.5 * (lo + hi)
            c = ev(mid)
            if a * c <= 0:
                hi = mid
            else:
                lo, a = mid, c
        return 0.5 * (lo + hi), count[0]
    if method == 'secant':
        t0, t1 = T, T - 3.0
        f0, f1 = ev(t0), ev(t1)
        for _ in range(60):
            if f1 == f0:
                break
            t2 = t1 - f1 * (t1 - t0) / (f1 - f0)
            t0, f0, t1 = t1, f1, t2
            f1 = ev(t1)
            if abs(t1 - t0) < tol:
                break
        return t1, count[0]
    raise ValueError(method)


# ---- air processes (per kg of dry air) -------------------------------------------------------------------------------

def sensible_heat(T1, x1, T2):
    """J per kg of dry air to change T at constant x (x1): (cp_a + x cp_v) dT."""
    return (CP_A + x1 * CP_V) * (T2 - T1)


def cool_dehumidify(T1, x1, t_adp, beta, p=P_ATM):
    """Coil with apparatus dew point t_adp (K, saturated) and contact factor beta (0..1): the outlet lies on the straight line from the
    inlet to the ADP in the (T, x) plane.  Returns a dict of the outlet state and the per-kg-of-dry-air heats in J.
    q_s: cooling at constant x1; q_l: removing (x1 - x2) of vapour at T2; their sum is the enthalpy drop of the air;
    q_cond: the enthalpy that the condensate carries away (liquid at T2), so the coil load is q_s + q_l - q_cond."""
    x_adp = x_sat(t_adp, p)
    if x1 <= x_adp:
        T2, x2 = T1 + beta * (t_adp - T1), x1
    else:
        T2, x2 = T1 + beta * (t_adp - T1), x1 + beta * (x_adp - x1)
    q_s = (CP_A + x1 * CP_V) * (T1 - T2)
    q_l = (x1 - x2) * (H_FG0 + CP_V * (T2 - T0))
    q_cond = (x1 - x2) * CP_W * (T2 - T0)
    return {'T2': T2, 'x2': x2, 'phi2': phi_from_x(T2, x2, p), 'q_s': q_s, 'q_l': q_l, 'q_cond': q_cond,
            'shr': q_s / (q_s + q_l) if q_s + q_l else 1.0, 'w': x1 - x2}


def humidify_adiabatic(T1, x1, eff, p=P_ATM):
    """Water spray at the wet-bulb temperature, saturation efficiency eff: x2 = x1 + eff (x_s(T_wb) - x1) and the enthalpy balance
    h2 = h1 + (x2 - x1) cp_w (T_wb - 273.15).  Returns (T2, x2)."""
    tw, _ = t_wet_bulb(T1, x1, p)
    x2 = x1 + eff * (x_sat(tw, p) - x1)
    h2 = enthalpy(T1, x1) + (x2 - x1) * CP_W * (tw - T0)
    return temperature_from_h(h2, x2), x2


def humidify_steam(T1, x1, dx):
    """Dry saturated steam at 100 degC (h = h_fg0 + cp_v 100): h2 = h1 + dx (h_fg0 + cp_v 100).  Returns (T2, x2)."""
    x2 = x1 + dx
    h2 = enthalpy(T1, x1) + dx * (H_FG0 + CP_V * 100.0)
    return temperature_from_h(h2, x2), x2


def mix(m1, T1, x1, m2, T2, x2, p=P_ATM):
    """Adiabatic mixing of two streams of dry-air flows m1 and m2.  Returns (T, x, fog) where fog = x - x_sat(T) if positive else 0
    (the mixed state is supersaturated: the ideal-gas model then says it holds liquid water, which the (T, x) formulas do not handle)."""
    x = (m1 * x1 + m2 * x2) / (m1 + m2)
    h = (m1 * enthalpy(T1, x1) + m2 * enthalpy(T2, x2)) / (m1 + m2)
    T = temperature_from_h(h, x)
    return T, x, max(0.0, x - x_sat(T, p))


# ---- the room of chapter 36 with a latent load ---------------------------------------------------------------------------

def room_loads(t_out_c=32.0, phi_out=0.60, t_room_c=26.0, phi_room=0.50, r_k_per_kw=2.0, q_int_kw=1.0, m_vent=0.05, people=2,
               latent_per_person_w=50.0, p=P_ATM):
    """Cooling load of the room of chapter 36 (R = 2 K/kW, daytime internal gain 1.0 kW) in a summer hour, in W.

    The outdoor condition, the ventilation flow (kg/s of dry air), the number of people and the latent gain per person are assumptions
    of this page, not values from chapter 36 or a standard.  Returns the sensible load, the latent load, the room humidity if the
    plant removed only sensible heat, and the humidity ratios."""
    x_out = x_from_phi(t_out_c + T0, phi_out, p)
    x_room = x_from_phi(t_room_c + T0, phi_room, p)
    q_env = (t_out_c - t_room_c) / r_k_per_kw * 1000.0
    q_int = q_int_kw * 1000.0
    q_vent_s = m_vent * (CP_A + x_out * CP_V) * (t_out_c - t_room_c)
    q_vent_l = m_vent * (x_out - x_room) * (H_FG0 + CP_V * t_room_c)
    q_people_l = people * latent_per_person_w
    w_people = q_people_l / (H_FG0 + CP_V * t_room_c)          # kg/s of vapour
    sensible = q_env + q_int + q_vent_s
    latent = q_vent_l + q_people_l
    x_dry = x_out + w_people / m_vent                           # steady x if nothing removes moisture except the ventilation flow
    return {'x_out': x_out, 'x_room': x_room, 'q_env': q_env, 'q_int': q_int, 'q_vent_s': q_vent_s, 'q_vent_l': q_vent_l, 'q_people_l': q_people_l,
            'sensible': sensible, 'latent': latent, 'total': sensible + latent, 'x_unremoved': x_dry,
            'phi_unremoved': phi_from_x(t_room_c + T0, x_dry, p), 'shr': sensible / (sensible + latent)}


if __name__ == '__main__':
    for t, phi in ((26.0, 0.5), (32.0, 0.6), (0.0, 1.0)):
        x = x_from_phi(t + T0, phi)
        print(f'{t} degC {phi:.0%}: x={x * 1000:.3f} g/kg h={enthalpy(t + T0, x) / 1000:.2f} kJ/kg dew={t_dew(x) - T0:.2f} wb={t_wet_bulb(t + T0, x)[0] - T0:.2f}')
