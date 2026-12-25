#!/usr/bin/env python3
"""HVAC deep dive, ground heat exchanger, solar thermal collector, radiator, PV and battery (S237): L3-10 and L3-11.

Standard library only; no omc, no network.  What is computed here is used in two ways:
  * as an INDEPENDENT check of the library: the ground response with the infinite line source (exponential integral), the radiator with the closed-form
    solution of its differential equation;
  * as a REIMPLEMENTATION of what the Buildings 12.1.2 source says (the EN 12975 collector, the 5-element radiator chain, the PVSimple power, the
    Battery charge model), compared with the omc runs recorded in data/hvac-renewables-omc/.  Agreement there is an implementation check, not a validation.
All input numbers (soil, collector record, radiator, PV array, battery, loads) are assumptions or the values of records shipped with Buildings; nothing is a
measurement of a real machine.  Temperatures are K inside, deg C where a name says so.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heatpump as HP  # noqa: E402
import solar as SO  # noqa: E402

T0 = 273.15
CP_W = 4184.0                 # Buildings.Media.Water cp_const, J/(kg K)
EULER_GAMMA = 0.5772156649015329


def c2k(t):
    return t + T0


# --- exponential integral ---------------------------------------------------------------------------------------------------

def e1(x):
    """E1(x) = integral from x to infinity of exp(-u)/u du, x > 0 (series for x < 1, continued fraction otherwise)."""
    if x <= 0.0:
        raise ValueError('e1 needs x > 0')
    if x < 1.0:
        term, total = 1.0, 0.0
        for k in range(1, 60):
            term *= -x / k
            total -= term / k
        return -EULER_GAMMA - math.log(x) + total
    b = x + 1.0
    c, d = 1e300, 1.0 / b
    h = d
    for i in range(1, 200):
        a = -float(i * i)
        b += 2.0
        d = 1.0 / (a * d + b)
        c = b + a / c
        dl = c * d
        h *= dl
        if abs(dl - 1.0) < 1e-15:
            break
    return h * math.exp(-x)


# --- ground: infinite line source ---------------------------------------------------------------------------------------------

K_SOIL, RHO_C = 2.5, 1800.0 * 1200.0      # SandStone record of Buildings 12.1.2: kSoi, dSoi * cSoi
H_BOR, R_BOR = 100.0, 0.075
YEAR = 365.0 * 86400.0


def alpha(k=K_SOIL):
    return k / RHO_C


def ils_step(t, r, k=K_SOIL):
    """Temperature rise at the distance r of an infinite line source of 1 W/m switched on at t = 0, K: E1(r^2 / 4 a t) / (4 pi k)."""
    if t <= 0.0:
        return 0.0
    return e1(r * r / (4.0 * alpha(k) * t)) / (4.0 * math.pi * k)


def g_ils(t, r=R_BOR, k=K_SOIL):
    """Eskilson's g-function of the infinite line source: g = 2 pi k dT / q' = E1(r^2 / 4 a t) / 2."""
    return 0.5 * e1(r * r / (4.0 * alpha(k) * t))


def rise_constant(t, q_per_m, spacing=None, n_bor=1, k=K_SOIL):
    """Wall temperature rise of a borehole in a row of n_bor, each with q_per_m W/m for the time t: the borehole itself at the radius R_BOR and the
    other boreholes at the distances spacing, 2 spacing, ... (the average of the wall temperature over the boreholes is not needed for n_bor <= 2)."""
    total = ils_step(t, R_BOR, k)
    if n_bor == 2:
        total += ils_step(t, spacing, k)
    elif n_bor > 2:
        raise ValueError('only 1 or 2 boreholes')
    return q_per_m * total


def rise_series(t, q_of_time, step=86400.0, k=K_SOIL, spacing=None, n_bor=1):
    """Superposition of steps of q_of_time(t_j) (W/m, held for a step) of the line source: rise at time t (the load at the middle of the step)."""
    total, j = 0.0, 0
    while j * step < t:
        a, b = j * step, min((j + 1) * step, t)
        q = q_of_time(0.5 * (a + b))
        s = ils_step(t - a, R_BOR, k) - ils_step(t - b, R_BOR, k)
        if n_bor == 2:
            s += ils_step(t - a, spacing, k) - ils_step(t - b, spacing, k)
        total += q * s
        j += 1
    return total


def t_b(k=K_SOIL, h=H_BOR):
    """Eskilson's characteristic time H^2 / (9 a), s."""
    return h * h / (9.0 * alpha(k))


def borehole_resistance(t, q_per_m, tf, tw_rise):
    """Not a model: the effective borehole resistance (T_fluid_mean - T_wall) / q', m K/W."""
    return (tf - tw_rise) / q_per_m


# --- solar collector (EN 12975 of Buildings 12.1.2) ----------------------------------------------------------------------------

# FP_VerificationModel record
COL = {'A': 4.302, 'eta0': 0.720, 'iam_diff': 0.133, 'a1': 2.8312, 'a2': 0.00119, 'mperA': 0.0241,
       'ang': [0, 10, 20, 30, 40, 50, 60, 70, 80, 90], 'iam': [1.0, 0.9967, 0.9862, 0.9671, 0.9360, 0.8868, 0.8065, 0.6686, 0.4906, 0.0]}


def hermite(x, x1, x2, y1, y2, d1, d2):
    h = x2 - x1
    t = (x - x1) / h
    return (y1 * (2 * t ** 3 - 3 * t ** 2 + 1) + y2 * (-2 * t ** 3 + 3 * t ** 2) + h * (t ** 3 - 2 * t ** 2 + t) * d1 + h * (t ** 3 - t ** 2) * d2)


def iam_library(angle_deg, ang=None, mod=None):
    """Incidence angle modifier as Buildings.Fluid.SolarCollectors.BaseClasses.IAM computes it: cubic Hermite spline through the table, the tangent at an
    inner point is the mean of the two secant slopes (splineDerivatives without ensureMonotonicity), linear extrapolation, not below 0."""
    ang = ang or COL['ang']
    mod = mod or COL['iam']
    x = math.radians(angle_deg)
    xs = [math.radians(a) for a in ang]
    n = len(xs)
    delta = [(mod[j + 1] - mod[j]) / (xs[j + 1] - xs[j]) for j in range(n - 1)]
    d = [delta[0]] + [(delta[j - 1] + delta[j]) / 2.0 for j in range(1, n - 1)] + [delta[-1]]
    i = 0
    for j in range(n - 1):
        if x > xs[j]:
            i = j
    if xs[i] < x < xs[i + 1]:
        y = hermite(x, xs[i], xs[i + 1], mod[i], mod[i + 1], d[i], d[i + 1])
    elif x <= xs[i]:
        y = mod[i] + (x - xs[i]) * d[i]
    else:
        y = mod[i + 1] + (x - xs[i + 1]) * d[i + 1]
    return max(y, 0.0)


def col_absorbed(h_dir_til, h_sky_til, inc_deg):
    """Solar gain per m2 of the EN 12975 model: eta0 (IAM(inc) H_dir_tilted + IAM_diff H_sky_diffuse_tilted).  The model has no ground-reflected term."""
    return COL['eta0'] * (iam_library(inc_deg) * h_dir_til + COL['iam_diff'] * h_sky_til)


def col_loss(x):
    """Heat loss per m2 at the fluid minus ambient temperature x (K): x (a1 + a2 x)."""
    return x * (COL['a1'] + COL['a2'] * x)


def col_outlet(gain_per_m2, t_in, t_amb, m_flow, n_seg=3, area=None):
    """Steady-state outlet temperature (K) of n_seg well-mixed segments in series, each with its own loss from its own temperature."""
    area = area or COL['A']
    ua = area / n_seg
    x0 = t_in - t_amb
    for _ in range(n_seg):
        mc = m_flow * CP_W
        # ua a2 x^2 + (mc + ua a1) x - (mc x0 + ua gain) = 0
        qa, qb, qc = ua * COL['a2'], mc + ua * COL['a1'], -(mc * x0 + ua * gain_per_m2)
        x0 = (-qb + math.sqrt(qb * qb - 4.0 * qa * qc)) / (2.0 * qa)
    return t_amb + x0


def col_use(gain_per_m2, t_in, t_amb, m_flow, n_seg=3, area=None):
    area = area or COL['A']
    return m_flow * CP_W * (col_outlet(gain_per_m2, t_in, t_amb, m_flow, n_seg, area) - t_in)


def col_stagnation(gain_per_m2, t_amb):
    """Fluid temperature (K) at which the loss equals the gain (no flow, steady state)."""
    qa, qb = COL['a2'], COL['a1']
    x = (-qb + math.sqrt(qb * qb + 4.0 * qa * gain_per_m2)) / (2.0 * qa)
    return t_amb + x


def col_zero_efficiency_dt(g_total):
    """Fluid minus ambient temperature (K) at which a collector with the beam at normal incidence and total irradiation g_total has zero efficiency:
    x (a1 + a2 x) = eta0 g_total."""
    qa, qb = COL['a2'], COL['a1']
    return (-qb + math.sqrt(qb * qb + 4.0 * qa * COL['eta0'] * g_total)) / (2.0 * qa)


# --- radiator (RadiatorEN442_2 of Buildings 12.1.2) -----------------------------------------------------------------------------

def rad_chain(t_in, m_flow, ua_ele, n=1.24, n_ele=5, t_air=293.15):
    """Outlet temperature (K) and heat (W) of n_ele well-mixed elements in series: the element i keeps m cp (T_{i-1} - T_i) = UA_ele (T_i - T_air)^n
    (convective and radiative parts have the same exponent and the same temperature, so they add up; the regularisation of the power near 0 is ignored)."""
    t_prev = t_in
    for _ in range(n_ele):
        lo, hi = t_air, t_prev
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            f = m_flow * CP_W * (t_prev - mid) - ua_ele * (mid - t_air) ** n
            lo, hi = (mid, hi) if f > 0.0 else (lo, mid)
        t_prev = 0.5 * (lo + hi)
    return t_prev, m_flow * CP_W * (t_in - t_prev)


def rad_ua_ele(q0=1000.0, ta=348.15, tb=338.15, n=1.24, n_ele=5, t_air=293.15):
    """UA of one element that gives q0 at ta/tb/t_air with the nominal flow q0 / (cp (ta - tb))."""
    m = q0 / (CP_W * (ta - tb))
    lo, hi = 1e-3, 100.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        tout, _q = rad_chain(ta, m, mid, n, n_ele, t_air)
        lo, hi = (mid, hi) if tout > tb else (lo, mid)
    return 0.5 * (lo + hi)


def rad_continuous(t_in, m_flow, ua_total, n=1.24, t_air=293.15):
    """Closed form of the limit of infinitely many elements: m cp dT/dx = -UA' (T - T_air)^n gives (T_out - T_air)^(1-n) = (T_in - T_air)^(1-n) +
    (n - 1) UA / (m cp).  Returns (T_out, Q)."""
    x_out = ((t_in - t_air) ** (1.0 - n) + (n - 1.0) * ua_total / (m_flow * CP_W)) ** (1.0 / (1.0 - n))
    return t_air + x_out, m_flow * CP_W * (t_in - t_air - x_out)


def rad_lmtd_law(t_in, t_out, q0=1000.0, ta=348.15, tb=338.15, n=1.24, t_air=293.15):
    """The usual form of the characteristic equation: Q = Q0 (dT_lm / dT_lm0)^n with the log-mean temperature difference of the water to the air."""
    def lm(a, b):
        da, db = a - t_air, b - t_air
        return da if abs(da - db) < 1e-9 else (da - db) / math.log(da / db)
    return q0 * (lm(t_in, t_out) / lm(ta, tb)) ** n


def rad_size_for(q_target, t_in, m_flow, ua_ele, n=1.24, n_ele=5, t_air=293.15):
    """Factor on UA (the size of the radiator at a fixed water flow rate m_flow) that gives q_target at the supply temperature t_in (bisection)."""
    lo, hi = 0.01, 1000.0
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        _t, q = rad_chain(t_in, m_flow, ua_ele * mid, n, n_ele, t_air)
        lo, hi = (mid, hi) if q < q_target else (lo, mid)
    return math.sqrt(lo * hi)


# --- PV ------------------------------------------------------------------------------------------------------------------

LAT, LON, TZ, YEAR_NO = 35.68, 139.77, 9.0, 2026       # Tokyo, the latitude of the other synthetic pages
PV = {'A': 20.0, 'fAct': 0.9, 'eta': 0.18}             # assumed array


def pv_power(g):
    """PVSimple: P = A fAct eta G, no temperature term, no inverter."""
    return PV['A'] * PV['fAct'] * PV['eta'] * g


def plane_irradiance(month, day, hours, tilt, azimuth, lat=LAT, albedo=0.2):
    """Clear-sky (the synthetic model of solar.py) irradiance on a plane (W/m2, beam + isotropic sky + ground reflection) at the clock time hours."""
    s = SO.sun_at(lat, LON, TZ, YEAR_NO, month, day, hours)
    if s['alt'] <= 0.0:
        return 0.0
    dni, dhi = SO.sky(s['alt'], 1.0)
    cos_t = SO.cos_incidence(SO.sun_vector(lat, s['dec'], s['omega']), tilt, azimuth)
    return sum(SO.plane_components(dni, dhi, s['alt'], cos_t, tilt, albedo))


def day_energy(month, day, tilt, azimuth, lat=LAT, step_h=0.25):
    """Irradiation of the plane over the day, kWh/m2."""
    return sum(plane_irradiance(month, day, (k + 0.5) * step_h, tilt, azimuth, lat) * step_h for k in range(int(24 / step_h))) / 1000.0


DAY = (12, 21)          # the winter day of the PV, battery and heat pump balance
BASE_LOAD = 300.0       # W, other uses (assumption)
HEAT_KW = 3.0           # heating, kW (assumption), supply water 35 degC
STEP = 900.0
BAT = {'etaCha': 0.9, 'etaDis': 0.9, 'EMax': 36e6, 'SOC0': 0.5, 'Pmax': 3000.0}


def day_profile(tilt=30.0, azimuth=0.0):
    """The 97 points (every 15 min from 0 to 24 h) of the day: irradiance on the plane G (W/m2), the load (W: heat pump for 3 kW of heat at the outdoor
    temperature of chapter 36, supply water 35 degC, COP of L2-9 plus a base load), and the PV power."""
    toa = HP.capstone_day()
    g_list, load, pv = [], [], []
    for k in range(97):
        h = k * STEP / 3600.0
        g = plane_irradiance(DAY[0], DAY[1], h, tilt, azimuth)
        t_out = toa[min(k, 95)]
        cop = HP.heating_point(t_out, c2k(35.0))['cop_h']
        g_list.append(g)
        load.append(HEAT_KW * 1000.0 / cop + BASE_LOAD)
        pv.append(pv_power(g))
    return g_list, load, pv


def battery_soc_step(soc, p, dt, bat=BAT):
    """Charge model of Buildings.Electrical.DC.Storage.BaseClasses.Charge for a power p held for dt (positive: charging): the stored energy changes by
    etaCha p dt when charging and by p dt / etaDis when discharging.  No limit on the state of charge."""
    de = bat['etaCha'] * p if p > 0.0 else p / bat['etaDis']
    return soc + de * dt / bat['EMax']


def control(pv, load, bat=BAT, use_battery=True):
    """Self-consumption rule in Python (the library has no controller): charge with the surplus, discharge to cover the deficit, power limit Pmax, state
    of charge kept in [0, 1] by this rule.  Returns the battery power (W, + charging) at the 96 intervals and the SOC at the 97 points."""
    soc, socs, pb = bat['SOC0'], [bat['SOC0']], []
    for k in range(96):
        p = 0.0
        if use_battery:
            net = 0.5 * (pv[k] + pv[k + 1]) - 0.5 * (load[k] + load[k + 1])
            p = max(-bat['Pmax'], min(bat['Pmax'], net))
            # keep within [0, 1]: the energy that fits
            if p > 0.0:
                p = min(p, (1.0 - soc) * bat['EMax'] / (bat['etaCha'] * STEP))
            else:
                p = max(p, -soc * bat['EMax'] * bat['etaDis'] / STEP)
        soc = battery_soc_step(soc, p, STEP, bat)
        pb.append(p)
        socs.append(soc)
    return pb, socs


def pv_table_text():
    """The table file read by RenewablesExperiments.PvBattery: time, G, load, battery power at 97 points.  The battery power of an interval is applied at
    its start and the next point (a linear interpolation between points, as the model's table does), so the table is made for a piecewise-linear command."""
    g_list, load, pv = day_profile()
    pb, _ = control(pv, load)
    pb_pts = pb + [pb[-1]]
    lines = ['#1', 'double tab1(97,4)']
    for k in range(97):
        lines.append(f'{k * STEP:.1f} {g_list[k]:.6f} {load[k]:.6f} {pb_pts[k]:.6f}')
    return '\n'.join(lines) + '\n'


def energy_balance(g_list, load, pv, pb):
    """Daily numbers (kWh) with trapezoid sums of the 15-minute points: PV, load, battery charge/discharge power at the terminals, grid import and export."""
    dt = STEP / 3600.0 / 1000.0

    def mid(x):
        return [0.5 * (x[k] + x[k + 1]) for k in range(96)]
    pvm, lm = mid(pv), mid(load)
    imp = sum(max(0.0, lm[k] + pb[k] - pvm[k]) for k in range(96)) * dt
    exp = sum(max(0.0, pvm[k] - lm[k] - pb[k]) for k in range(96)) * dt
    pv_kwh, load_kwh = sum(pvm) * dt, sum(lm) * dt
    self_use = pv_kwh - exp
    return {'pv': pv_kwh, 'load': load_kwh, 'import': imp, 'export': exp, 'self_use_share': self_use / pv_kwh, 'self_sufficiency': 1.0 - imp / load_kwh,
            'charge': sum(max(0.0, p) for p in pb) * STEP / 3.6e6, 'discharge': -sum(min(0.0, p) for p in pb) * STEP / 3.6e6}


def energy_sampled(load, pv, pb):
    """Grid import and export (kWh) counted the way the omc record is: at each of the 97 sample times the load and PV are read there, the battery power is the value
    from before the step at that time (the first row of a time), the net power is rectified, and the 15-minute samples are summed with the trapezoid rule."""
    net = [load[k] + (pb[k - 1] if k > 0 else pb[0]) - pv[k] for k in range(len(load))]
    imp = sum(0.5 * (max(0.0, net[k]) + max(0.0, net[k + 1])) for k in range(len(net) - 1)) * STEP / 3.6e6
    exp = sum(0.5 * (max(0.0, -net[k]) + max(0.0, -net[k + 1])) for k in range(len(net) - 1)) * STEP / 3.6e6
    return imp, exp


def round_trip(p_cha, t_cha, soc0=0.1, bat=BAT):
    """Charge p_cha for t_cha, then discharge at p_cha until the SOC is back at soc0: returns (energy in, energy out, time to discharge, SOC at the turn)."""
    soc = battery_soc_step(soc0, p_cha, t_cha, bat)
    e_in = p_cha * t_cha
    t_dis = (soc - soc0) * bat['EMax'] * bat['etaDis'] / p_cha
    return e_in, p_cha * t_dis, t_dis, soc


if __name__ == '__main__':
    print('E1(1) =', e1(1.0), '(known 0.2193839343955203)')
    print('t_b =', t_b() / YEAR, 'years')
    print('rad UA ele =', rad_ua_ele())
