#!/usr/bin/env python3
"""Heat pump performance for the HVAC deep dive (L2-9 outdoor temperature and part load, L2-10 seasonal performance and defrost), S225.

Standard library only.  There is NO property formula of the refrigerant in this file.  The refrigerant states come from data/hvac-refcycle-omc/
(Modelica.Media.R134a.R134a_ph of MSL 4.1.0, a local run of omc 1.28.0-dev.beta.2; 1.27.2 not run), read through refcycle.py:

  * the saturation table (61 rows, 2.5 K apart) is interpolated: ln p and ln rho linearly, h linearly (sat_interp_error() gives the size of the error);
  * the isentropic work of the compression from saturated vapour (5 x 5 grid of evaporating and condensing temperatures, group 4 of cases.csv) is
    interpolated with a degree-4 Lagrange polynomial in each direction, inside the grid only (ws_error() gives the size of the error).

What is computed here is the balance of the cycle, an assumed compressor (isentropic efficiency, clearance volume), assumed heat exchanger temperature
differences, assumed part-load behaviour and an assumed synthetic climate.  Nothing here is measured data of a real machine.  The climate is made of sine
waves (no random numbers, no third-party weather file).  Temperatures are K inside, the pages show degC.
"""
import bisect
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import psychro as P  # noqa: E402
import refcycle as R  # noqa: E402

T0 = 273.15
ETA = 0.7              # isentropic efficiency, electric side included (assumption)
DT_E = 5.0             # evaporator: refrigerant temperature below the outdoor air (assumption), K
DT_C = 5.0             # condenser: refrigerant temperature above the supply water (assumption), K
CLEARANCE = 0.05       # clearance volume / swept volume (assumption)
N_POLY = 1.1           # polytropic exponent of the re-expansion of the clearance gas (assumption)
TE_RANGE = (253.15, 283.15)      # the grid of group 4: -20 .. 10 degC
TC_RANGE = (308.15, 343.15)      # 35 .. 70 degC


def c2k(t):
    return t + T0


# ---- refrigerant states from the table ----------------------------------------------------------------------------------------

_SAT = []


def _sat_rows():
    if not _SAT:
        _SAT.extend(sorted(R.saturation(), key=lambda r: r['T']))
    return _SAT


def sat(T, rows=None):
    """Saturation state at T (K).  ln p and ln rho_v linear, h linear between the table rows (2.5 K apart).  No extrapolation."""
    rows = rows or _sat_rows()
    ts = [r['T'] for r in rows]
    if not ts[0] - 1e-9 <= T <= ts[-1] + 1e-9:
        raise ValueError(f'T = {T} K is outside the saturation table')
    i = min(max(bisect.bisect_right(ts, T) - 1, 0), len(rows) - 2)
    a, b = rows[i], rows[i + 1]
    f = (T - a['T']) / (b['T'] - a['T'])
    lin = lambda k: a[k] * (1 - f) + b[k] * f  # noqa: E731
    log = lambda k: math.exp(math.log(a[k]) * (1 - f) + math.log(b[k]) * f)  # noqa: E731
    return {'T': T, 'p': log('p_sat'), 'h_l': lin('h_l'), 'h_v': lin('h_v'), 'd_v': log('d_v')}


def sat_interp_error(lo=248.15, hi=345.15):
    """Error of sat() from leaving out every second row: the odd rows between lo and hi (K; the range the pages use, Te and Tc of the grid) are interpolated
    from the rows 5 K apart (about 4 times the error of the 2.5 K spacing).  Returns the largest relative error of p and rho_v, the largest error of h_l
    and h_v (J/kg) and the number of rows tested.  Near the critical point (above 360 K) the table is too coarse; the pages never go there."""
    rows = _sat_rows()
    coarse = rows[::2]
    worst = {'p': 0.0, 'd_v': 0.0, 'h_l': 0.0, 'h_v': 0.0, 'n': 0}
    for r in rows[1:-1:2]:
        if not lo <= r['T'] <= hi:
            continue
        s = sat(r['T'], coarse)
        worst['p'] = max(worst['p'], abs(s['p'] / r['p_sat'] - 1))
        worst['d_v'] = max(worst['d_v'], abs(s['d_v'] / r['d_v'] - 1))
        worst['h_l'] = max(worst['h_l'], abs(s['h_l'] - r['h_l']))
        worst['h_v'] = max(worst['h_v'], abs(s['h_v'] - r['h_v']))
        worst['n'] += 1
    return worst


_GRID = {}


def _grid():
    if not _GRID:
        rows = [r for r in R.cases() if r['g'] == 4 and r['eta'] == 1.0 and r['dTsh'] == 0.0 and r['dTsc'] == 0.0]
        _GRID['w'] = {(r['Te'], r['Tc']): r['h2s'] - r['h1'] for r in rows}
        _GRID['te'] = sorted({k[0] for k in _GRID['w']})
        _GRID['tc'] = sorted({k[1] for k in _GRID['w']})
    return _GRID


def _lagrange(xs, ys, x):
    total = 0.0
    for i, xi in enumerate(xs):
        p = ys[i]
        for j, xj in enumerate(xs):
            if j != i:
                p *= (x - xj) / (xi - xj)
        total += p
    return total


def _interp2(w, tes, tcs, Te, Tc):
    return _lagrange(tcs, [_lagrange(tes, [w[(e, c)] for e in tes], Te) for c in tcs], Tc)


def ws(Te, Tc):
    """Isentropic work (J/kg) of the compression from saturated vapour at Te to the saturation pressure at Tc, by interpolation of the 5 x 5 grid."""
    if not TE_RANGE[0] - 1e-9 <= Te <= TE_RANGE[1] + 1e-9 or not TC_RANGE[0] - 1e-9 <= Tc <= TC_RANGE[1] + 1e-9:
        raise ValueError(f'(Te, Tc) = ({Te - T0:.2f}, {Tc - T0:.2f}) degC is outside the grid {TE_RANGE[0] - T0:g}..{TE_RANGE[1] - T0:g} x {TC_RANGE[0] - T0:g}..{TC_RANGE[1] - T0:g}')
    g = _grid()
    return _interp2(g['w'], g['te'], g['tc'], Te, Tc)


def ws_error():
    """Error of ws().  (a) against the dense slice of group 1 (Tc = 40 degC, Te every 2.5 K) and of group 2 (Te = 0 degC, Tc every 5 K), which are not used for the
    interpolation; (b) leaving out one whole line of the grid (each of the 3 inner Te lines and 3 inner Tc lines) and predicting it from the other four."""
    rows = [r for r in R.cases() if r['eta'] == 1.0 and r['dTsh'] == 0.0 and r['dTsc'] == 0.0]
    g = _grid()
    d1 = max(abs(ws(r['Te'], r['Tc']) / (r['h2s'] - r['h1']) - 1) for r in rows if r['g'] == 1 and TE_RANGE[0] <= r['Te'] <= TE_RANGE[1])
    d2 = max(abs(ws(r['Te'], r['Tc']) / (r['h2s'] - r['h1']) - 1) for r in rows if r['g'] == 2 and TC_RANGE[0] <= r['Tc'] <= TC_RANGE[1])
    n1 = sum(1 for r in rows if r['g'] == 1 and TE_RANGE[0] <= r['Te'] <= TE_RANGE[1])
    n2 = sum(1 for r in rows if r['g'] == 2 and TC_RANGE[0] <= r['Tc'] <= TC_RANGE[1])
    lo = 0.0
    for k in (1, 2, 3):
        tes = [t for i, t in enumerate(g['te']) if i != k]
        tcs = [t for i, t in enumerate(g['tc']) if i != k]
        for c in g['tc']:
            lo = max(lo, abs(_interp2(g['w'], tes, g['tc'], g['te'][k], c) / g['w'][(g['te'][k], c)] - 1))
        for e in g['te']:
            lo = max(lo, abs(_interp2(g['w'], g['te'], tcs, e, g['tc'][k]) / g['w'][(e, g['tc'][k])] - 1))
    return {'te_slice': d1, 'tc_slice': d2, 'n_te': n1, 'n_tc': n2, 'leave_line_out': lo}


# ---- one cycle with an assumed compressor -------------------------------------------------------------------------------------

def lambda_v(pr, clearance=CLEARANCE, n=N_POLY):
    """Volumetric efficiency of a compressor with only a clearance volume: the gas left in the clearance re-expands polytropically from p_c to p_e, so
    lambda = 1 - C ((p_c/p_e)^(1/n) - 1).  No leakage, no heating of the suction gas, no pressure loss in the valves."""
    return 1.0 - clearance * (pr ** (1.0 / n) - 1.0)


def cycle(Te, Tc, eta=ETA, clearance=CLEARANCE, n=N_POLY):
    """Per kg of refrigerant: cooling effect q_e, work w (isentropic work / eta), heat given off q_c = q_e + w, both COPs, the suction density, lambda_v."""
    e, c = sat(Te), sat(Tc)
    q_e = e['h_v'] - c['h_l']
    w = ws(Te, Tc) / eta
    pr = c['p'] / e['p']
    return {'Te': Te, 'Tc': Tc, 'pe': e['p'], 'pc': c['p'], 'pr': pr, 'd1': e['d_v'], 'q_e': q_e, 'w': w, 'q_c': q_e + w,
            'cop_c': q_e / w, 'cop_h': (q_e + w) / w, 'lam': lambda_v(pr, clearance, n), 'carnot_h': R.carnot_heat(Te, Tc), 'carnot_c': R.carnot_cool(Te, Tc)}


def heating_point(Toa, Tw, eta=ETA, dte=DT_E, dtc=DT_C):
    """Heating: evaporating at Toa - dte, condensing at the supply water temperature Tw + dtc (all K)."""
    return cycle(Toa - dte, Tw + dtc, eta)


def cooling_point(Toa, Te=c2k(5.0), dtc=10.0, eta=ETA):
    """Cooling (room air conditioner or chiller): evaporating at the fixed Te, condensing at Toa + dtc (K)."""
    return cycle(Te, Toa + dtc, eta)


def duty(pt, vsw, r=1.0):
    """Heat flows (W) of a compressor of swept volume flow vsw (m3/s) at the speed ratio r: mass flow = r lambda_v rho_1 vsw."""
    m = r * pt['lam'] * pt['d1'] * vsw
    return {'m': m, 'Q_h': m * pt['q_c'], 'Q_e': m * pt['q_e'], 'P': m * pt['w']}


def vsw_for(Q_h, pt):
    """Swept volume flow (m3/s) that gives the heating capacity Q_h (W) at the point pt."""
    return Q_h / (pt['lam'] * pt['d1'] * pt['q_c'])


def sized_vsw(eta=ETA, q_kw=6.0):
    """The compressor of the pages: q_kw of heating at the rating point of the pages, outdoor 7 degC and supply water 35 degC (evaporating 2 degC, condensing 40 degC)."""
    return vsw_for(q_kw * 1000.0, heating_point(c2k(7.0), c2k(35.0), eta))


# ---- part load ----------------------------------------------------------------------------------------------------------------

def startup_loss(t_on, tau):
    """Share of the heat of one on-period (length t_on) that is missing when the output rises as 1 - exp(-t/tau) after the start while the compressor takes
    its full power from the start.  The same unit for t_on and tau."""
    return tau / t_on * (1.0 - math.exp(-t_on / tau))


def plf_onoff(plr, t_cyc=20.0, tau=1.0):
    """Part-load factor (COP at the duty cycle plr over COP at continuous operation) of on/off control: the on-time is plr * t_cyc (minutes)."""
    return 1.0 - startup_loss(plr * t_cyc, tau)


def plf_linear(plr, cd):
    """The linear form 1 - Cd (1 - PLR) (the form of the part-load fraction in the EnergyPlus heating coil model, Cd = 0.25 by default)."""
    return 1.0 - cd * (1.0 - plr)


def fit_cd(plrs, t_cyc=20.0, tau=1.0):
    """Cd of the linear form that fits plf_onoff at the given PLRs best in the least-squares sense (through the point (1, 1))."""
    num = sum((1 - plr) * (1 - plf_onoff(plr, t_cyc, tau)) for plr in plrs)
    den = sum((1 - plr) ** 2 for plr in plrs)
    return num / den


def inverter(r, Toa, Tw, vsw, eta=ETA, aux=0.0, dte=DT_E, dtc=DT_C):
    """Inverter (continuous capacity control) at the speed ratio r, outdoor temperature Toa and supply water temperature Tw (K).  The heat exchangers keep
    the conductances UA that give dte and dtc at full speed, so at part load the temperature differences shrink with the heat flow and the evaporating
    temperature rises, the condensing temperature falls.  aux is a constant electric power (fans, controls) as a share of the compressor power at full speed.
    Returns PLR (heat over the heat at full speed, same Toa and Tw), the COP including aux, the COP of the compressor alone, Te and Tc."""
    pt0 = heating_point(Toa, Tw, eta, dte, dtc)
    d0 = duty(pt0, vsw)
    ua_e, ua_c = d0['Q_e'] / dte, d0['Q_h'] / dtc
    Te, Tc = Toa - dte, Tw + dtc
    for _ in range(200):
        pt = cycle(Te, Tc, eta)
        d = duty(pt, vsw, r)
        Te_new, Tc_new = Toa - d['Q_e'] / ua_e, Tw + d['Q_h'] / ua_c
        if abs(Te_new - Te) < 1e-10 and abs(Tc_new - Tc) < 1e-10:
            break
        Te, Tc = Te_new, Tc_new
    else:
        raise RuntimeError('inverter: the iteration did not converge')
    pt = cycle(Te, Tc, eta)
    d = duty(pt, vsw, r)
    return {'plr': d['Q_h'] / d0['Q_h'], 'cop': d['Q_h'] / (d['P'] + aux * d0['P']), 'cop_comp': d['Q_h'] / d['P'], 'Te': Te, 'Tc': Tc, 'cop_full': d0['Q_h'] / d0['P']}


# ---- fixed COP and COP that depends on the temperature (the day of chapter 36) ----------------------------------------------------

def capstone_day():
    """The outdoor temperature of chapter 36 at the 96 steps of 15 minutes of one day: 5 + 4 sin(2 pi (t - 8)/24) degC."""
    return [c2k(5.0 + 4.0 * math.sin(2 * math.pi * (n * 0.25 - 8.0) / 24.0)) for n in range(96)]


def fixed_vs_variable(temps, q_kw, tw, cop_fixed, eta=ETA, rated_toa=c2k(7.0)):
    """Electric energy (kWh) of a day when the same heat q_kw is made at every step of 0.25 h, with (a) the fixed cop_fixed, (b) the COP of the cycle at each
    step's outdoor temperature and supply water temperature tw, (c) the fixed COP of the cycle at the rated outdoor temperature rated_toa."""
    cops = [heating_point(t, tw, eta)['cop_h'] for t in temps]
    heat = q_kw * 0.25 * len(temps)
    return {'heat': heat, 'fixed': heat / cop_fixed, 'variable': sum(q_kw * 0.25 / c for c in cops),
            'rated_cop': heating_point(rated_toa, tw, eta)['cop_h'], 'cop_min': min(cops), 'cop_max': max(cops)}


# ---- synthetic climate --------------------------------------------------------------------------------------------------------

CLIMATES = {
    # name: (mean degC, yearly amplitude, daily amplitude, synoptic amplitude, mean RH, daily RH amplitude)
    'cold-dry': (3.0, 9.0, 3.0, 2.5, 0.55, 0.12),
    'mild-humid': (10.0, 8.0, 2.5, 2.0, 0.78, 0.10),
}


def climate(name):
    """8760 hourly (T in K, relative humidity 0..1) of a synthetic year: yearly and daily sine waves and two slow 'weather' sine waves (periods 5.3 and 2.9
    days).  The coldest day is day 20.  Humidity is highest at 4 o'clock and when it is cold.  Made up for this page: no weather file, no random numbers."""
    tm, ay, ad, asyn, rh0, rhd = CLIMATES[name]
    out = []
    for d in range(365):
        for h in range(24):
            t = d + h / 24.0
            syn = 0.7 * math.sin(2 * math.pi * t / 5.3) + 0.3 * math.sin(2 * math.pi * t / 2.9 + 1.0)
            T = tm - ay * math.cos(2 * math.pi * (t - 20.0) / 365.0) - ad * math.cos(2 * math.pi * (h - 15.0) / 24.0) + asyn * syn
            rh = rh0 + rhd * math.cos(2 * math.pi * (h - 4.0) / 24.0) - 0.08 * syn + 0.15 * (math.cos(2 * math.pi * (t - 20.0) / 365.0))
            out.append((c2k(T), min(0.99, max(0.30, rh))))
    return out


def frost_delta_x(Toa, rh, coil=None, dte=DT_E):
    """Humidity ratio of the outdoor air minus the saturated humidity ratio at the surface temperature of the outdoor coil (kg/kg dry air).  coil is the
    surface temperature in K; by default the evaporating temperature Toa - DT_E.  The saturation over ice below 0 degC is that of psychro.p_ws.  >0 means frost
    if the surface is below 0 degC."""
    ts = Toa - dte if coil is None else coil
    return P.x_from_phi(Toa, rh) - P.x_sat(ts)


def frost(Toa, rh, coil=None, dte=DT_E):
    """True if the surface is below 0 degC and below the dew (frost) point of the air."""
    ts = Toa - dte if coil is None else coil
    return ts < T0 and frost_delta_x(Toa, rh, coil, dte) > 0.0


def coil_temp_energyplus(Toa):
    """The linear relation of the EnergyPlus heating coil model for the surface temperature of the outdoor coil (degC): 0.82 T - 8.589.  Returns K."""
    return c2k(0.82 * (Toa - T0) - 8.589)


def defrost_share_energyplus(dx):
    """Fraction of the run time in defrost of the on-demand defrost model of EnergyPlus: 1 / (1 + 0.01446 / dx)."""
    return 1.0 / (1.0 + 0.01446 / max(1e-6, dx))


def defrost_ep(Toa, rh, t_max=c2k(5.0)):
    """(share of the run time in defrost, humidity ratio difference) of the on-demand model of EnergyPlus: only below t_max (the maximum outdoor temperature for
    defrost operation, an input of that model; 5 degC is assumed here) and when its linear coil temperature is below 0 degC; (0, 0) otherwise."""
    tc = coil_temp_energyplus(Toa)
    if Toa >= t_max or tc >= T0:
        return 0.0, 0.0
    dx = P.x_from_phi(Toa, rh) - P.x_sat(tc)
    return (defrost_share_energyplus(dx), dx) if dx > 0.0 else (0.0, dx)


# ---- one heating season -------------------------------------------------------------------------------------------------------

def season(clim, g_kw_per_k=0.3, tb=c2k(15.0), q_cap_design=None, eta=ETA, cd=0.0, defrost='none', d_const=0.1, backup_cop=1.0, dte=DT_E):
    """Heat and electric energy over the 8760 hours of a climate.  Load (kW) = g (tb - Toa) when positive (hours with no load are left out).  Supply water
    temperature (degC) = 45 - Toa(degC), limited to 30..60.  The compressor is sized (sized_vsw) so that the capacity at 7 degC outdoor and 35 degC water is q_cap_design kW (default 6 kW).
    Capacity beyond the load: the electric power is divided by the part-load factor 1 - cd (1 - PLR).  Below the balance point the heat pump runs at its full capacity and a
    backup heater (COP backup_cop) supplies the rest.  defrost = 'none', 'const' (the share d_const of the heat in the hours with frost is lost: the COP is
    multiplied by 1 - d and the capacity too) or 'ep' (the share of the on-demand defrost of EnergyPlus from the humidity ratio difference, with its linear
    coil temperature)."""
    vsw = sized_vsw(eta, 6.0 if q_cap_design is None else q_cap_design)
    tot = {'hours': 0, 'q': 0.0, 'e_hp': 0.0, 'e_bk': 0.0, 'q_bk': 0.0, 'frost_hours': 0, 'q_frost': 0.0, 'sum_cop': 0.0, 'sum_toa': 0.0, 'sum_qcop': 0.0, 'bal_hours': 0, 'plr_sum': 0.0, 'plr_n': 0}
    for Toa, rh in clim:
        load = g_kw_per_k * (tb - Toa)
        if load <= 0:
            continue
        tw = c2k(min(60.0, max(30.0, 45.0 - (Toa - T0))))
        pt = heating_point(Toa, tw, eta, dte)
        d = duty(pt, vsw)
        cap, power, cop = d['Q_h'] / 1000.0, d['P'] / 1000.0, pt['cop_h']
        loss = 0.0
        if defrost == 'const' and frost(Toa, rh, None, dte):
            loss = d_const
        elif defrost == 'ep':
            loss = defrost_ep(Toa, rh)[0]
        is_frost = loss > 0.0
        cap *= 1.0 - loss
        if load >= cap:
            q_hp, e_hp, q_bk = cap, power, load - cap
            tot['bal_hours'] += 1
        else:
            plr = load / cap
            tot['plr_sum'] += plr
            tot['plr_n'] += 1
            q_hp = load
            e_hp = (load / (cop * (1.0 - loss))) / plf_linear(plr, cd)
            q_bk = 0.0
        tot['hours'] += 1
        tot['q'] += load
        tot['e_hp'] += e_hp
        tot['e_bk'] += q_bk / backup_cop
        tot['q_bk'] += q_bk
        tot['sum_cop'] += cop
        tot['sum_qcop'] += load * cop
        tot['sum_toa'] += Toa
        if is_frost:
            tot['frost_hours'] += 1
            tot['q_frost'] += load
    tot['scop'] = tot['q'] / (tot['e_hp'] + tot['e_bk'])
    tot['scop_hp'] = (tot['q'] - tot['q_bk']) / tot['e_hp']
    tot['mean_cop'] = tot['sum_cop'] / tot['hours']
    tot['q_weighted_cop'] = tot['sum_qcop'] / tot['q']
    mean_toa = tot['sum_toa'] / tot['hours']
    tot['mean_toa'] = mean_toa
    tot['cop_at_mean'] = heating_point(mean_toa, c2k(min(60.0, max(30.0, 45.0 - (mean_toa - T0)))), eta, dte)['cop_h']
    tot['vsw'] = vsw
    return tot


def balance_point(g_kw_per_k=0.3, tb=c2k(15.0), eta=ETA, q_cap_design=6.0, lo=c2k(-14.0), hi=c2k(14.0)):
    """Outdoor temperature (K) at which the capacity of the heat pump (supply water 45 - Toa degC) equals the load g (tb - Toa), by bisection."""
    vsw = sized_vsw(eta, q_cap_design)

    def margin(T):
        tw = c2k(min(60.0, max(30.0, 45.0 - (T - T0))))
        return duty(heating_point(T, tw, eta), vsw)['Q_h'] / 1000.0 - g_kw_per_k * (tb - T)
    a, b = lo, hi
    if margin(a) * margin(b) > 0:
        raise ValueError('no balance point between lo and hi')
    for _ in range(80):
        m = 0.5 * (a + b)
        if margin(a) * margin(m) <= 0:
            b = m
        else:
            a = m
    return 0.5 * (a + b)


# ---- scans that look for the other side of a statement ---------------------------------------------------------------------------

def aux_breakeven(r, Toa=c2k(7.0), Tw=c2k(35.0), eta=ETA):
    """Constant electric power (share of the full-speed compressor power) at which the inverter at speed ratio r has the same COP as at full speed."""
    vsw = sized_vsw(eta)
    lo, hi = 0.0, 1.0
    f = lambda a: inverter(r, Toa, Tw, vsw, eta, a)['cop'] - inverter(1.0, Toa, Tw, vsw, eta, a)['cop']  # noqa: E731
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if f(m) > 0:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def eta2_range(eta=ETA):
    """Smallest and largest ratio COP_h / Carnot COP_h of the cycle over the 5 x 5 grid of the table (Te -20..10 degC, Tc 35..70 degC), as (min, max, at_min, at_max)."""
    g = _grid()
    vals = []
    for te in g['te']:
        for tc in g['tc']:
            c = cycle(te, tc, eta)
            vals.append((c['cop_h'] / c['carnot_h'], te, tc))
    lo, hi = min(vals), max(vals)
    return lo[0], hi[0], (lo[1], lo[2]), (hi[1], hi[2])


def ordering_scan(tms=(0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0), yearly=(5.0, 9.0, 13.0), g_kw_per_k=0.3):
    """Climates (mean temperature x yearly amplitude, all synthetic) for which the three numbers are SCOP of the ideal case < COP at the mean temperature < mean COP.
    Climates whose temperature leaves the table are skipped.  Returns (n_tested, n_ordered, n_skipped)."""
    tested = ordered = skipped = 0
    for tm in tms:
        for ay in yearly:
            CLIMATES['_scan'] = (tm, ay, 3.0, 2.5, 0.7, 0.1)
            try:
                s = season(climate('_scan'), g_kw_per_k=g_kw_per_k, q_cap_design=100.0)
            except ValueError:
                skipped += 1
                continue
            tested += 1
            ordered += s['scop'] < s['cop_at_mean'] < s['mean_cop']
    CLIMATES.pop('_scan', None)
    return tested, ordered, skipped
