#!/usr/bin/env python3
"""Chiller, cooling tower, ice storage and a small chiller plant (hvac deep dive L3-9, L3-8, S238).

Standard library only, SI units unless a name ends in _c (degC).  Nothing here calls omc, FMPy or the network.

What is in here, and what it is for:
- eir_point, carnot_point: the performance curves of Buildings.Fluid.Chillers.ElectricEIR (McQuay WSC 471 kW record, Buildings 12.1.2) and the Carnot form of
  Buildings.Fluid.Chillers.Carnot_TEva, written in Python from the Modelica source.  Comparing them with the omc records is a check of the implementation (the
  same formulas read twice), not an independent check of the physics.
- york_app, york_design: the York correlation of Buildings.Fluid.HeatExchangers.CoolingTowers.YorkCalc (the 27 coefficients are copied from the source).
- merkel_number, merkel_two: Merkel's integral of the enthalpy difference, integrated numerically with the saturated-air enthalpy of psychro.py.  It does not use any
  line of the Buildings Merkel model, so comparing with TowerMerkel is an independent check (up to the assumptions both make: enthalpy of the entering air = saturation
  enthalpy at the wet bulb, Lewis factor 1, no loss of water).
- ice_q: the charging and discharging curves of Buildings.Fluid.Storage.Ice.Tank (implementation check against the omc record).
- day_profile, plant_day: the synthetic day of the plant, and a quasi-steady Python version of the omc Plant model (chiller + tower + two pumps).
- staging: one chiller or two chillers sharing a load (Python only, no omc).
"""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loads as LD        # noqa: E402
import psychro as P       # noqa: E402

T0 = 273.15
CP_W = 4184.0             # Buildings.Media.Water cp_const
RHO_W = 1000.0            # used only for the pump power; the omc run uses the constant 995.586 kg/m3 of Buildings.Media.Water (S242: this is the 0.4 % gap to the omc pump power)

# ---- chiller: the McQuay WSC 471 kW / 5.89 COP record (Buildings.Fluid.Chillers.Data.ElectricEIR) --------------------------------------------------------------
EIR = {
    'Q_nom': -471200.0, 'COP_nom': 5.89, 'PLR_min': 0.10, 'PLR_min_unl': 0.10, 'PLR_max': 1.15, 'm_eva_nom': 1000 * 0.01035, 'm_con_nom': 1000 * 0.01924,
    'TEvaLvg_nom_c': 8.89, 'TConEnt_nom_c': 26.67, 'TEvaLvg_min_c': 7.22, 'TEvaLvg_max_c': 12.78, 'TConEnt_min_c': 12.78, 'TConEnt_max_c': 26.67, 'eta_motor': 1.0,
    'capFunT': (2.521130e-01, 1.324053e-02, -8.637329e-03, 8.581056e-02, -4.261176e-03, 8.661899e-03),
    'EIRFunT': (4.475238e-01, -2.588210e-02, -1.459053e-03, 4.342595e-02, -1.000651e-03, 1.920106e-03),
    'EIRFunPLR': (2.778889e-01, 2.338363e-01, 4.883748e-01),
}
D_T_EVA = 10.89           # evaporator entering minus leaving temperature of the sweeps (K); with the nominal flow it is the nominal capacity at cp = 4184


def biquadratic(a, x1, x2):
    return a[0] + x1 * (a[1] + a[2] * x1) + x2 * (a[3] + a[4] * x2) + a[5] * x1 * x2


def eir_point(t_con_c, t_set_c, m_eva, d_t=D_T_EVA, rec=EIR):
    """Steady state of ElectricEIR with `on` = true.  Returns the dict of the quantities the omc record has.  The smoothing functions (smoothMax, smoothMin) of the
    Modelica source are replaced by max and min, so near a kink (PLR1 = PLRMax, PLR2 = PLRMinUnl, CR = 1, capacity limit) the two differ by the smoothing width."""
    q_set = -m_eva * CP_W * d_t                       # cooling needed to reach the set point (negative)
    t_in_c = t_set_c + d_t
    t_lvg = t_set_c
    q_ava = rec['Q_nom'] * biquadratic(rec['capFunT'], t_lvg, t_con_c)
    if q_set < q_ava:                                 # the capacity is short: the leaving water is warmer than the set point, and the curves see that temperature
        lo, hi = t_set_c, min(t_in_c, rec['TEvaLvg_max_c'])   # g(t) = t_in - |q_ava(t)| / (m cp) - t is positive at the set point; look for its zero inside the record's range
        if t_in_c - (-rec['Q_nom'] * biquadratic(rec['capFunT'], hi, t_con_c)) / (m_eva * CP_W) - hi > 0:
            nan = float('nan')                        # no leaving temperature inside the range: the chiller cannot carry this flow
            return {'cap': nan, 'eirt': nan, 'eirp': nan, 'plr1': nan, 'plr2': nan, 'cr': nan, 'P': nan, 'Q_eva': nan, 'COP': nan}
        for _ in range(60):
            t_lvg = 0.5 * (lo + hi)
            q_ava = rec['Q_nom'] * biquadratic(rec['capFunT'], t_lvg, t_con_c)
            if t_in_c - (-q_ava) / (m_eva * CP_W) - t_lvg > 0:
                lo = t_lvg
            else:
                hi = t_lvg
        t_lvg = 0.5 * (lo + hi)
        q_ava = rec['Q_nom'] * biquadratic(rec['capFunT'], t_lvg, t_con_c)
    cap = q_ava / rec['Q_nom']
    eirt = biquadratic(rec['EIRFunT'], t_lvg, t_con_c)
    plr1 = min(q_set / q_ava, rec['PLR_max'])
    plr2 = max(rec['PLR_min_unl'], plr1)
    cr = min(plr1 / rec['PLR_min'], 1.0)
    eirp = rec['EIRFunPLR'][0] + rec['EIRFunPLR'][1] * plr2 + rec['EIRFunPLR'][2] * plr2 ** 2
    p = -q_ava / rec['COP_nom'] * eirt * eirp * cr
    q_eva = max(q_set, q_ava)                         # both negative: the smaller magnitude
    cop = -q_eva / p if p > 0 else 0.0
    return {'cap': cap, 'eirt': eirt, 'eirp': eirp, 'plr1': plr1, 'plr2': plr2, 'cr': cr, 'P': p, 'Q_eva': q_eva, 'COP': cop}


def eir_nominal_cop(rec=EIR):
    """COP of the model at the nominal condition (the curves are not exactly 1 there): it is not the record's COP_nominal."""
    return eir_point(rec['TConEnt_nom_c'], rec['TEvaLvg_nom_c'], rec['m_eva_nom'])['COP']


# ---- Carnot_TEva (Buildings 12.1.2): same sources, COP_nominal 5.89 at 8.89 degC leaving the evaporator and 33.52 degC leaving the condenser -------------------------
T_APP = 2.0               # TAppCon_nominal = TAppEva_nominal for water (cp > 1500 J/(kg K))
CARNOT = {'Q_eva_nom': -471200.0, 'COP_nom': 5.89, 'TEva_nom_c': 8.89, 'TCon_nom_c': 33.52, 'm_con': 19.24}


def carnot_eta(c=CARNOT):
    q_con_nom = -c['Q_eva_nom'] * (1 + 1 / c['COP_nom'])
    t_use = c['TEva_nom_c'] + T0 - T_APP
    return c['COP_nom'] / (t_use / (c['TCon_nom_c'] + T0 + T_APP - t_use)), q_con_nom


def carnot_point(t_con_c, t_set_c, m_eva, d_t=D_T_EVA, c=CARNOT, a=(1.0,)):
    """Steady state of Carnot_TEva (etaPL from the polynomial a of the load fraction; a = {1} means none).  The condenser leaving temperature depends on P, so the
    algebraic loop is solved by fixed-point iteration."""
    eta, q_con_nom = carnot_eta(c)
    q_eva = -m_eva * CP_W * d_t
    y_pl = q_eva / c['Q_eva_nom']
    t_eva_act = t_set_c + T0 - y_pl * T_APP
    eta_pl = sum(a[i] * y_pl ** i for i in range(len(a)))
    p = -q_eva / 5.0
    for _ in range(200):
        q_con = -q_eva + p
        t_con_act = t_con_c + T0 + q_con / (c['m_con'] * CP_W) + q_con / q_con_nom * T_APP
        cop = eta * t_eva_act / max(t_con_act - t_eva_act, 1.0) * eta_pl   # smoothMax(1, dT, 0.25) is dT here
        p_new = -q_eva / cop
        if abs(p_new - p) < 1e-9:
            break
        p = p_new
    return {'P': p, 'Q_eva': q_eva, 'COP': -q_eva / p, 'yPL': y_pl, 'TConAct': t_con_act, 'TEvaAct': t_eva_act}


# ---- cooling tower -------------------------------------------------------------------------------------------------------------------------------------------------
YORK_C = (-0.359741205, -0.055053608, 0.0023850432, 0.173926877, -0.0248473764, 0.00048430224, -0.005589849456, 0.0005770079712, -0.00001342427256,
          2.84765801111111, -0.121765149, 0.0014599242, 1.680428651, -0.0166920786, -0.0007190532, -0.025485194448, 0.0000487491696, 0.00002719234152,
          -0.0653766255555556, -0.002278167, 0.0002500254, -0.0910565458, 0.00318176316, 0.000038621772, -0.0034285382352, 0.00000856589904, -0.000001516821552)
YORK_BOUNDS = {'wb_c': (-34.4 + 0.0, 26.7), 'range': (1.1, 22.2), 'app': (1.1, 40.0), 'fr_wat': (0.75, 1.25), 'liq_gas_max': 8.0}


def york_app(t_range, wb_c, fr_wat, fr_air):
    """Approach (K) of the York correlation (Correlations.yorkCalc, 27 coefficients).  The smoothMax(1e-4, ., 1e-5) of the ratio is a max here."""
    c = YORK_C
    lg = max(fr_wat, 1e-4) / max(fr_air, 1e-4)
    t, r = wb_c, t_range
    return (c[0] + c[1] * t + c[2] * t * t + c[3] * r + c[4] * t * r + c[5] * t * t * r + c[6] * r * r + c[7] * t * r * r + c[8] * t * t * r * r
            + lg * (c[9] + c[10] * t + c[11] * t * t + c[12] * r + c[13] * t * r + c[14] * t * t * r + c[15] * r * r + c[16] * t * r * r + c[17] * t * t * r * r)
            + lg * lg * (c[18] + c[19] * t + c[20] * t * t + c[21] * r + c[22] * t * r + c[23] * t * t * r + c[24] * r * r + c[25] * t * r * r + c[26] * t * t * r * r))


@functools.lru_cache(maxsize=None)
def york_design(app_nom=4.67, range_nom=6.85, wb_nom_c=22.0):
    """FRWat0 of YorkCalc: the water-to-design flow ratio with which the correlation gives the design approach at the design range and FRAir = 1 (bisection)."""
    lo, hi = 0.05, 3.0
    f = lambda x: york_app(range_nom, wb_nom_c, x, 1.0) - app_nom
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def fan_rel_power(y, xs=(0.0, 0.1, 0.3, 0.6, 1.0)):
    """Relative fan power of CoolingTowerVariableSpeed: the support points (y, y^3) joined by a monotone cubic Hermite spline (splineDerivatives with the monotonicity
    correction), linear beyond the ends.  At y = 0.5 it is 0.118, not 0.125 = y^3."""
    ys = [x ** 3 for x in xs]
    n = len(xs)
    delta = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    d = [delta[0]] + [(delta[i - 1] + delta[i]) / 2.0 for i in range(1, n - 1)] + [delta[-1]]
    for i in range(n - 1):
        if abs(delta[i]) < 1e-60:
            d[i] = d[i + 1] = 0.0
        else:
            a, b = d[i] / delta[i], d[i + 1] / delta[i]
            if a * a + b * b > 9.0:
                tau = 3.0 / math.sqrt(a * a + b * b)
                d[i], d[i + 1] = delta[i] * a * tau, delta[i] * b * tau
    if y <= xs[0]:
        return ys[0] + d[0] * (y - xs[0])
    if y >= xs[-1]:
        return ys[-1] + d[-1] * (y - xs[-1])
    i = max(k for k in range(n - 1) if xs[k] <= y)
    h = xs[i + 1] - xs[i]
    s = (y - xs[i]) / h
    h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
    return h00 * ys[i] + h10 * h * d[i] + h01 * ys[i + 1] + h11 * h * d[i + 1]


def york_leaving(t_in_c, wb_c, y, fw=1.0, app_nom=4.67, range_nom=6.85, wb_nom_c=22.0, m_nom=19.24, fan_nom=8000.0, y_min=0.3, fra_free=0.125):
    """Leaving water temperature (degC), range and fan power (W) of YorkCalc at the fan signal y >= y_min (forced convection only; the splice to free convection for
    y between 0.9 y_min and y_min is not reproduced).  Solved for T_out = wb + approach(range) by bisection."""
    fr0 = york_design(app_nom, range_nom, wb_nom_c)
    fr_wat = fw * fr0
    fr_air = max(fr_wat / YORK_BOUNDS['liq_gas_max'], y)
    lo, hi = wb_c, t_in_c                               # g(T_out) = wb + approach(T_in - T_out) - T_out is positive at the wet bulb and negative at T_in
    for _ in range(45):
        mid = 0.5 * (lo + hi)
        if wb_c + york_app(t_in_c - mid, wb_c, fr_wat, fr_air) - mid > 0:
            lo = mid
        else:
            hi = mid
    t_out = 0.5 * (lo + hi)
    return {'T_out': t_out, 'range': t_in_c - t_out, 'app': t_out - wb_c, 'P_fan': fan_nom * fan_rel_power(y), 'fr_wat': fr_wat}


# Merkel's integral (counterflow, Lewis factor 1, no loss of water in the balance), independent of the Buildings model
def h_sat(t_c):
    """Saturated-air enthalpy (J per kg dry air) at t_c."""
    return P.enthalpy(t_c + T0, P.x_sat(t_c + T0))


def merkel_number(t_in_c, t_out_c, wb_c, lg, n=400):
    """Me = integral of cp_w dT / (h_s(T) - h_a(T)) from the water outlet to the water inlet (Simpson), with h_a(T) = h_s(wb) + lg cp_w (T - T_out) and lg the
    water-to-dry-air mass flow ratio."""
    hai = h_sat(wb_c)
    h = (t_in_c - t_out_c) / n
    f = lambda t: CP_W / (h_sat(t) - (hai + lg * CP_W * (t - t_out_c)))
    s = f(t_out_c) + f(t_in_c)
    for i in range(1, n):
        s += (4 if i % 2 else 2) * f(t_out_c + i * h)
    return s * h / 3.0


def merkel_two(t_in_c, wb_c, me, lg):
    """Water outlet temperature (degC) that gives the Merkel number `me` (bisection between the wet bulb and the inlet temperature)."""
    lo, hi = wb_c + 1e-6, t_in_c - 1e-6
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        # a lower outlet temperature needs a larger Merkel number
        if merkel_number(t_in_c, mid, wb_c, lg) > me:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def merkel_evaporation_bound(q_w, t_c=30.0):
    """Upper bound of the evaporated water (kg/s): the whole heat leaves as latent heat at h_fg(t_c)."""
    return q_w / (P.H_FG0 + (P.CP_V - P.CP_W) * t_c)


# ---- ice tank (Buildings.Fluid.Storage.Ice.Tank, EnergyPlus record) ----------------------------------------------------------------------------------------------------
ICE = {'coe': (0.0, 0.09, -0.15, 0.612, -0.324, -0.216), 'dt': 3600.0, 'Hf': 333550.0, 'TFre_c': 0.0, 'dT_nom': 10.0}


def lmtd_star(t_in_c, t_out_c, ice=ICE):
    """Normalised LMTD of calculateLMTDStar (the smoothMax regularisations are replaced by max)."""
    d_io = abs(t_in_c - t_out_c)
    d_if = max(abs(t_in_c - ice['TFre_c']), 0.02)
    d_of = max(abs(t_out_c - ice['TFre_c']), 0.01)
    return d_io / max(1e-9, math.log(d_if / d_of)) / ice['dT_nom']


def ice_q(soc, t_in_c, t_out_c, m_flow, m_ice_max, ice=ICE, cp=3900.0):
    """Heat flow (W, positive when charging) of the tank at SOC and the two temperatures: curve q* times the storage capacity, limited by m_flow cp (T_fre - T_in).
    cp is the glycol-water specific heat at 0 degC, used only for the limit (the limit is not reached in the runs of the page)."""
    c = ice['coe']
    e_nom = ice['Hf'] * m_ice_max
    lm = lmtd_star(t_in_c, t_out_c, ice)
    if t_in_c < ice['TFre_c'] - 0.01:                  # canFreeze
        x = soc
        q = max(0.0, c[0] + c[1] * x + c[2] * x * x + (c[3] + c[4] * x + c[5] * x * x) * lm) / ice['dt'] * e_nom
        return min(q, m_flow * cp * (ice['TFre_c'] - t_in_c))
    if t_in_c > ice['TFre_c'] + 0.01:                  # canMelt
        x = 1.0 - soc
        q = -max(0.0, c[0] + c[1] * x + c[2] * x * x + (c[3] + c[4] * x + c[5] * x * x) * lm) / ice['dt'] * e_nom
        return max(q, m_flow * cp * (ice['TFre_c'] - t_in_c))
    return 0.0


def storage_per_kg(dt_k, hf=ICE['Hf']):
    """(sensible J/kg of water over dt_k, latent J/kg of ice, ratio latent/sensible)."""
    s = CP_W * dt_k
    return s, hf, hf / s


# ---- the synthetic day of the plant ---------------------------------------------------------------------------------------------------------------------------------
Q_PEAK = 377000.0         # load at shape = 1 (W): 0.8 of the nominal capacity
X_OUT = 0.009             # humidity ratio of the outdoor air of the wet-bulb series (kg/kg dry air)


def day_profile():
    """(shape[24], wet bulb [24] degC): the L1-9 summer design day, room cooling load normalised to its peak, and the wet bulb of its outdoor temperature at X_OUT."""
    d = LD.room_day(LD.summer_outdoor(), 26.0)['load']
    pk = max(d)
    t_out = LD.summer_outdoor()
    wb = [P.t_wet_bulb(t + T0, X_OUT)[0] - T0 for t in t_out]
    return [round(v / pk, 4) for v in d], [round(v, 2) for v in wb]


def profile_at(t_s, shape, wb):
    """Linear interpolation in time between the hourly values (the value at t = 3600 h is the hour-h value), periodic over 24 h, as the CombiTimeTable of the model does."""
    k = (t_s / 3600.0) % 24.0
    i = int(k)
    f = k - i
    j = (i + 1) % 24
    return shape[i] * (1 - f) + shape[j] * f, wb[i] * (1 - f) + wb[j] * f


PUMP_ETA = 0.49           # the default efficiency of Buildings.Fluid.Movers.FlowControlled_m_flow without a record: hydraulic 0.7 x motor 0.7 in FlowMachineInterface.mo (S242; checked against the omc pump power)
DP_CHW = 6000.0 + 30000.0 + 20000.0     # chiller + resistance + load at nominal flow (Pa)
DP_CW = 6000.0 + 30000.0 + 30000.0      # chiller + tower + resistance


def pump_power(m, m_nom, dp_nom):
    """Hydraulic power over the efficiency, dp proportional to m squared (all resistances are quadratic and there is no static head)."""
    return m / RHO_W * dp_nom * (m / m_nom) ** 2 / PUMP_ETA


def plant_hour(shape_v, wb_c, t_con_set_c=22.0, t_set_c=8.89, var_chw=False, min_chw=0.3, d_t=D_T_EVA, rec=EIR):
    """Quasi-steady plant at one instant: the fan signal is found (bisection) so that the tower leaving temperature is the set point, or is 1 if it cannot be reached and
    0.3 (the lower end of the forced convection) if the set point is above what the tower gives at y = 0.3.  Returns the powers in W.  The free-convection
    regime (y < 0.3) is not reproduced, so a set point above the reach of y = 0.3 gives y = 0.3 and an upper bound of the fan power."""
    q_load = shape_v * Q_PEAK
    m_chw = max(min_chw * rec['m_eva_nom'], q_load / CP_W / d_t) if var_chw else rec['m_eva_nom']
    m_cw = rec['m_con_nom']
    # the chilled-water temperature difference at this flow: the chiller sees q_load as heat to remove at m_chw (pump heat and loop storage are left out)
    d_t_load = q_load / (m_chw * CP_W)

    def chiller(t_con_c):
        return eir_point(t_con_c, t_set_c, m_chw, d_t=d_t_load, rec=rec)

    def tower(y):
        # the tower sees the chiller condenser heat; iterate on the water inlet temperature
        t_in = t_con_set_c + 6.85
        for _ in range(15):
            tw = york_leaving(t_in, wb_c, y)
            ch = chiller(tw['T_out'])
            q_con = -ch['Q_eva'] + ch['P'] * rec['eta_motor']
            new = tw['T_out'] + q_con / (m_cw * CP_W)
            if abs(new - t_in) < 1e-6:
                break
            t_in = new
        return tw['T_out'], ch, tw

    t_hi, ch_hi, tw_hi = tower(1.0)
    t_lo, ch_lo, tw_lo = tower(0.3)
    if t_con_set_c <= t_hi:
        y, (t_out, ch, tw) = 1.0, (t_hi, ch_hi, tw_hi)
    elif t_con_set_c >= t_lo:
        y, (t_out, ch, tw) = 0.3, (t_lo, ch_lo, tw_lo)
    else:
        lo, hi = 0.3, 1.0
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if tower(mid)[0] > t_con_set_c:
                lo = mid
            else:
                hi = mid
        y = 0.5 * (lo + hi)
        t_out, ch, tw = tower(y)
    return {'y': y, 'T_con': t_out, 'P_chi': ch['P'], 'Q_eva': -ch['Q_eva'], 'COP': ch['COP'], 'PLR': ch['plr1'], 'P_fan': tw['P_fan'],
            'P_chw': pump_power(m_chw, rec['m_eva_nom'], DP_CHW), 'P_cw': pump_power(m_cw, rec['m_con_nom'], DP_CW), 'Q_load': q_load}


def plant_day(t_con_set_c=22.0, t_set_c=8.89, var_chw=False, steps_per_hour=4):
    """Daily energies (kWh) of the quasi-steady Python plant over the synthetic day (profile linear in time as in the model)."""
    shape, wb = day_profile()
    n = 24 * steps_per_hour
    dt = 3600.0 / steps_per_hour
    acc = {'P_chi': 0.0, 'Q_eva': 0.0, 'P_fan': 0.0, 'P_chw': 0.0, 'P_cw': 0.0, 'Q_load': 0.0}
    for i in range(n):
        s, w = profile_at((i + 0.5) * dt, shape, wb)
        h = plant_hour(s, w, t_con_set_c, t_set_c, var_chw)
        for k in acc:
            acc[k] += h[k] * dt / 3.6e6
    return acc


# ---- chiller staging (Python only) -------------------------------------------------------------------------------------------------------------------------------------
P_PUMP_PER_CHILLER = DP_CHW * EIR['m_eva_nom'] / RHO_W / PUMP_ETA + DP_CW * EIR['m_con_nom'] / RHO_W / PUMP_ETA   # W, constant-flow pumps of one running chiller


def staging(load_w, t_con_c=24.0, t_set_c=8.89, pumps=True):
    """Power (W) of one chiller carrying `load_w`, of two identical chillers sharing it equally, and which is lower.  A chiller carries its load by the evaporator flow
    that gives the nominal temperature difference (the sweeps' convention), so the load fraction of one chiller is load / (m_eva_nom cp dT); the cap PLR_max applies.
    pumps: add the constant pump power of every running chiller."""
    out = {}
    for n in (1, 2):
        q = load_w / n
        m = q / CP_W / D_T_EVA
        pt = eir_point(t_con_c, t_set_c, m)
        if pt['Q_eva'] != pt['Q_eva'] or -pt['Q_eva'] + 1.0 < q:      # no solution in the record's range, or the capacity does not cover its share
            out[n] = None
            continue
        out[n] = n * pt['P'] + (n * P_PUMP_PER_CHILLER if pumps else 0.0)
    return out


def staging_crossover(t_con_c=24.0, pumps=True, lo=20e3, hi=900e3):
    """Smallest load (W) from which two chillers use less power than one (None if never in [lo, hi])."""
    prev = None
    for k in range(int(lo // 1000), int(hi // 1000) + 1):
        o = staging(k * 1000.0, t_con_c, pumps=pumps)
        if o[1] is None or o[2] is None:
            continue
        two_better = o[2] < o[1]
        if prev is not None and two_better and not prev:
            return k * 1000.0
        prev = two_better
    return None


if __name__ == '__main__':
    print('EIR nominal COP', round(eir_nominal_cop(), 4), 'York FRWat0', round(york_design(), 4))
    print(plant_day())
