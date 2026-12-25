#!/usr/bin/env python3
"""HVAC deep dive, moist air (L1-1, L1-2, L2-1, L3-1), S216.

The computations are in src/Python/hvac/psychro.py (standard library only).  This module writes data/hvac-psychro/ (CSV and SVG) and says which
numbers the four pages must contain.  The omc side is only READ: data/hvac-psychro-omc/ is written by
src/Modelica/hvac-experiments/psychro/refresh_psychro_omc.py (a local run of Modelica.Media.Air.MoistAir of MSL 4.1.0); build() raises when the
committed omc CSVs disagree with Python beyond the tolerances stated below, and the one quantity that does differ (the enthalpy) is split into
its two causes.  Nothing here calls omc, FMPy or the network.

    python3 src/Python/figures/fig_hvac_psychro.py --rows    # print the table rows that the pages contain verbatim
"""
import csv
import json
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import psychro as P  # noqa: E402

TOPIC = 'hvac-psychro'
OMC = ROOT / 'data' / 'hvac-psychro-omc'
PAGES = {'l1-1': 'book/deep-dive/hvac/l1-1-psychrometrics.md', 'l1-2': 'book/deep-dive/hvac/l1-2-air-processes.md',
         'l2-1': 'book/deep-dive/hvac/l2-1-moist-air-formulas.md', 'l3-1': 'book/deep-dive/hvac/l3-1-moistair-media.md'}
CHAPTERS = tuple(PAGES.values())
T0 = P.T0
NAMES = list(P.APPROX)


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def cells(row):
    return '| ' + ' | '.join(str(c) for c in row) + ' |'


def CP_V_T(T):
    """c_pv (T - 273.15) in J/kg: the vapour term of the latent heat evaluated at T."""
    return P.CP_V * (T - T0)


def state(t_c, phi, p=P.P_ATM):
    T = t_c + T0
    x = P.x_from_phi(T, phi, p)
    return T, x


# ---- rows of the tables on the pages ---------------------------------------------------------------------------------------

STATES = ((10, .8), (20, .5), (26, .5), (26, 1.0), (32, .6), (35, .5))
DEW_SEQUENCE = (26.0, 22.0, 18.0, 15.0, 14.8, 14.0)
ADPS = (10, 14, 18, 22, 24)
MIX_OUT = (0, -10, -15, -20, -25)
ROOM_PHI = (0.3, 0.4, 0.5, 0.6, 0.8)
TABLE_T = (0, 10, 20, 30, 40, 60, 80, 100)
RANGES = ((0, 40), (0, 60), (60, 100), (0, 100))
ALTITUDES = (0, 500, 1000, 1500, 2000)
WB_TOLS = (1e-3, 1e-6, 1e-9)


def rows_l11():
    data, out = [], []
    for t, phi in STATES:
        T, x = state(t, phi)
        tw, _ = P.t_wet_bulb(T, x)
        r = (t, f'{phi * 100:.0f}', f'{P.p_ws(T):.0f}', f'{x * 1000:.2f}', f'{P.enthalpy(T, x) / 1000:.2f}', f'{P.t_dew(x) - T0:.2f}', f'{tw - T0:.2f}',
             f'{P.specific_volume(T, x):.4f}', f'{P.density_moist(T, x):.3f}')
        data.append(r)
        out.append(cells(r))
    T, x = state(26, .5)
    seq = []
    for t in DEW_SEQUENCE:
        seq.append((f'{t:g}', f'{x * 1000:.2f}', f'{P.phi_from_x(t + T0, x) * 100:.1f}'))
    return data, out, [cells(r) for r in seq], seq


def rows_l12():
    T1, x1 = state(32, .6)
    coil, coil_rows = [], []
    for adp in ADPS:
        r = P.cool_dehumidify(T1, x1, adp + T0, 0.9)
        row = (adp, f"{r['T2'] - T0:.2f}", f"{r['x2'] * 1000:.2f}", f"{r['phi2'] * 100:.1f}", f"{r['q_s'] / 1000:.2f}", f"{r['q_l'] / 1000:.2f}", f"{r['shr']:.3f}")
        coil.append(row)
        coil_rows.append(cells(row))
    r10 = P.cool_dehumidify(T1, x1, 10 + T0, 0.9)
    Th, xh = state(22, .2)
    Ta, xa = P.humidify_adiabatic(Th, xh, 0.8)
    Ts, xs = P.humidify_steam(Th, xh, xa - xh)
    hum = [('adiabatic', f'{Ta - T0:.2f}', f'{xa * 1000:.2f}', f'{P.phi_from_x(Ta, xa) * 100:.1f}'),
           ('steam', f'{Ts - T0:.2f}', f'{xs * 1000:.2f}', f'{P.phi_from_x(Ts, xs) * 100:.1f}')]
    xr = P.x_from_phi(22 + T0, .5)
    mix, mix_rows = [], []
    for t in MIX_OUT:
        xo = P.x_from_phi(t + T0, .9)
        Tm, xm, fog = P.mix(0.5, t + T0, xo, 0.5, 22 + T0, xr)
        wavg = 0.5 * (t + T0) + 0.5 * (22 + T0)
        row = (t, f'{Tm - T0:.2f}', f'{(Tm - wavg):.2f}', f'{xm * 1000:.2f}', f'{P.x_sat(Tm) * 1000:.2f}', f'{fog * 1000:.2f}')
        mix.append(row)
        mix_rows.append(cells(row))
    room, room_rows = [], []
    for phi in ROOM_PHI:
        r = P.room_loads(phi_out=phi)
        row = (f'{phi * 100:.0f}', f"{r['x_out'] * 1000:.2f}", f"{r['sensible']:.0f}", f"{r['latent']:.0f}", f"{r['total']:.0f}", f"{r['shr']:.3f}",
               f"{r['phi_unremoved'] * 100:.0f}")
        room.append(row)
        room_rows.append(cells(row))
    xh_heat = P.x_from_phi(5 + T0, .6)
    heat = {'x': f'{xh_heat * 1000:.2f}', 'phi22': f'{P.phi_from_x(22 + T0, xh_heat) * 100:.1f}', 'q': f'{P.sensible_heat(5 + T0, xh_heat, 22 + T0) / 1000:.2f}'}
    inlet = {'x': f'{x1 * 1000:.2f}', 'h': f'{P.enthalpy(T1, x1) / 1000:.2f}', 'dew': f'{P.t_dew(x1) - T0:.2f}',
             'cond': f"{r10['q_cond'] / 1000:.2f}", 'cond_share': f"{r10['q_cond'] / (r10['q_s'] + r10['q_l']) * 100:.1f}", 'w': f"{r10['w'] * 1000:.2f}",
             'tot': f"{(r10['q_s'] + r10['q_l'] - r10['q_cond']) / 1000:.2f}",
             'path': f"{((x1 - r10['x2']) * (P.H_FG0 + CP_V_T(T1)) - r10['q_l']) / 1000:.2f}",
             'over': f"{P.cool_dehumidify(*state(32, .8), 10 + T0, 0.9)['phi2'] * 100:.1f}", 'air': f"{(r10['q_s'] + r10['q_l']) / 1000:.2f}"}
    return {'coil': coil, 'coil_rows': coil_rows, 'hum': hum, 'hum_rows': [cells(r) for r in hum], 'mix': mix, 'mix_rows': mix_rows, 'room': room,
            'room_rows': room_rows, 'heat': heat, 'inlet': inlet, 'r10': r10, 'wet_in': f'{P.t_wet_bulb(Th, xh)[0] - T0:.2f}', 'xh': f'{xh * 1000:.2f}',
            'room_all': P.room_loads(), 'dx': f'{(xa - xh) * 1000:.2f}'}


def rows_l21():
    err = []
    for t in TABLE_T:
        err.append((t, f'{P.p_ws(t + T0):.1f}', *[f'{P.rel_error(P.APPROX[n], t) * 100:.2f}' for n in NAMES]))
    rng = []
    for lo, hi in RANGES:
        rng.append((f'{lo} 〜 {hi}', *[f'{P.max_rel_error(P.APPROX[n], lo, hi)[0] * 100:.2f}' for n in NAMES]))
    ice = []
    for t in (-20, -10, -5):
        T = t + T0
        sg = P.APPROX['Sonntag']
        ice.append((t, f'{P.p_ice(T):.1f}', f'{P.p_liquid(T):.1f}', f'{(P.p_liquid(T) / P.p_ice(T) - 1) * 100:.1f}', f'{(sg(T) / P.p_ice(T) - 1) * 100:.1f}',
                    f'{(sg(T) / P.p_liquid(T) - 1) * 100:.2f}'))
    T, x_ref = state(26, .5)
    eff = [('reference', f'{x_ref * 1000:.2f}', f'{P.t_dew(x_ref) - T0:.2f}', f'{P.t_wet_bulb(T, x_ref)[0] - T0:.2f}')]
    for n in NAMES:
        f = P.APPROX[n]
        x = P.x_from_phi(T, .5, f=f)
        eff.append((n, f'{x * 1000:.2f}', f'{P.t_dew(x, f=f) - T0:.2f}', f'{P.t_wet_bulb(T, x, f=f)[0] - T0:.2f}'))
    wb = []
    for tol in WB_TOLS:
        wb.append((f'{tol:.0e}', P.t_wet_bulb(T, x_ref, tol=tol, method='bisection')[1], P.t_wet_bulb(T, x_ref, tol=tol, method='secant')[1]))
    alt = []
    x0 = x_ref
    for z in ALTITUDES:
        p = P.pressure_at_altitude(z)
        x = P.x_from_phi(T, .5, p)
        alt.append((z, f'{p / 1000:.2f}', f'{x * 1000:.2f}', f'{(x / x0 - 1) * 100:.1f}', f'{P.enthalpy(T, x) / 1000:.2f}', f'{P.phi_from_x(T, x0, p) * 100:.1f}'))
    ranks = {}
    for lo, hi in ((0, 40), (0, 60)):
        ranks[(lo, hi)] = sorted(NAMES, key=lambda n: P.max_rel_error(P.APPROX[n], lo, hi)[0])
    return {'err': err, 'err_rows': [cells(r) for r in err], 'rng': rng, 'rng_rows': [cells(r) for r in rng], 'ice': ice, 'ice_rows': [cells(r) for r in ice],
            'eff': eff, 'eff_rows': [cells(r) for r in eff], 'wb': wb, 'wb_rows': [cells(r) for r in wb], 'alt': alt, 'alt_rows': [cells(r) for r in alt], 'ranks': ranks,
            'xref': f'{x_ref * 1000:.2f}'}


# ---- the omc side (read only) ---------------------------------------------------------------------------------------------------

def read_omc(name):
    with (OMC / f'{name}.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    seen, out = set(), []
    for r in rows:
        if r['time'] not in seen:                 # omc repeats the last time once
            seen.add(r['time'])
            out.append({k: float(v) for k, v in r.items()})
    return out


def omc_comparison():
    """Differences between Python and the committed omc CSVs.  Returns (rows for omc_vs_python.csv, h attribution rows, dict of numbers)."""
    sweep = read_omc('SweepT')
    worst = {}

    def note(key, a, b, T):
        d = abs(a - b)
        rel = d / abs(b) if b else d
        if key not in worst or d > worst[key][0]:
            worst[key] = (d, rel, T - T0)

    attrib = []
    for r in sweep:
        T = r['T']
        x = P.x_from_phi(T, 0.5)
        note('psat', r['psat'], P.p_ws(T), T)
        note('X_w', r['X_w'], P.X_from_x(x), T)
        note('x_dry', r['x_dry'], x, T)
        note('phi_back', r['phi_back'], 0.5, T)
        note('rho', r['rho'], P.density_moist(T, x), T)
        note('x_sat', r['x_sat'], P.x_sat(T), T)
        note('T_dew', r['T_dew'], P.t_dew(x), T)
        note('h_dry', r['h_dry'], P.enthalpy(T, x), T)
        t = T - T0
        d_air = r['h_air'] - P.CP_A * t
        d_steam = r['h_steam'] - (P.H_FG0 + P.CP_V * t)
        dh = r['h_dry'] - P.enthalpy(T, x)
        if abs(dh - (d_air + x * d_steam)) > 1e-3:
            raise AssertionError(f'h difference is not the sum of the dry-air and steam parts at {t} degC')
        attrib.append((f'{t:.0f}', r['h_dry'], P.enthalpy(T, x), dh, d_air, x * d_steam))
    for r in read_omc('SweepPhi'):
        T, phi = 299.15, r['phi_set']
        x = P.x_from_phi(T, phi)
        note('phi_sweep_x_dry', r['x_dry'], x, T)
        note('phi_sweep_T_dew', r['T_dew'], P.t_dew(x), T)
        note('phi_sweep_phi_back', r['phi_back'], phi, T)
    for r in read_omc('SweepP'):
        p = r['st.p']
        note('p_sweep_x_dry', r['x_dry'], P.x_from_phi(299.15, .5, p), 299.15)
    b = read_omc('BasePoint')[0]
    x = P.x_from_phi(299.15, .5)
    note('base_x_water', b['m.x_water'], x, 299.15)
    note('base_phi', b['m.phi'], .5, 299.15)
    note('base_d', b['m.d'], P.density_moist(299.15, x), 299.15)
    w = read_omc('WrongX')[0]
    tol = {'psat': 1e-9, 'X_w': 1e-9, 'x_dry': 1e-9, 'phi_back': 1e-9, 'rho': 1e-9, 'x_sat': 1e-9, 'T_dew': 1e-6, 'phi_sweep_x_dry': 1e-9, 'phi_sweep_T_dew': 1e-6,
           'phi_sweep_phi_back': 1e-9, 'p_sweep_x_dry': 1e-9, 'base_x_water': 1e-9, 'base_phi': 1e-9, 'base_d': 1e-9}
    bad = [k for k, lim in tol.items() if worst[k][1] > lim and worst[k][0] > lim]
    if bad:
        raise AssertionError('omc and Python disagree beyond the tolerances: ' + ', '.join(f'{k} {worst[k]}' for k in bad))
    rows = [(k, f'{v[0]:.3g}', f'{v[1]:.3g}', f'{v[2]:.0f}') for k, v in worst.items()]
    return rows, attrib, {'worst': worst, 'wrong': w, 'base': b, 'n_sweep': len(sweep)}


def rows_l31():
    comp, attrib, extra = omc_comparison()
    worst = extra['worst']
    shown = ('psat', 'X_w', 'x_dry', 'phi_back', 'rho', 'x_sat', 'T_dew', 'h_dry')
    unit = {'psat': 'Pa', 'X_w': 'kg/kg', 'x_dry': 'kg/kg(DA)', 'phi_back': '-', 'rho': 'kg/m3', 'x_sat': 'kg/kg(DA)', 'T_dew': 'K', 'h_dry': 'J/kg(DA)'}
    cmp_rows = [cells((k, unit[k], f'{worst[k][0]:.2e}' if k != 'h_dry' else f'{worst[k][0]:.1f}', f'{worst[k][1]:.1e}' if k != 'h_dry' else f'{worst[k][1] * 100:.3f} %',
                       f'{worst[k][2]:.0f}')) for k in shown]
    h_rows = []
    for a in attrib:
        if a[0] in ('-10', '0', '10', '20', '30', '40', '50'):
            h_rows.append(cells((a[0], f'{a[1]:.1f}', f'{a[2]:.1f}', f'{a[3]:.1f}', f'{a[4]:.1f}', f'{a[5]:.1f}')))
    x_rows, xs = [], []
    for t, phi in ((26, .5), (35, .5), (40, .8)):
        T, x = state(t, phi)
        X = P.X_from_x(x)
        xs.append((t, phi, x, X))
        x_rows.append(cells((t, f'{phi * 100:.0f}', f'{x * 1000:.2f}', f'{X * 1000:.2f}', f'{(X / x - 1) * 100:.1f}')))
    w = extra['wrong']
    wrong = {'wrong': f"{w['phi_wrong'] * 100:.2f}", 'right': f"{w['phi_right'] * 100:.2f}"}
    b = extra['base']
    base = {'X': f"{b['m.Xi[1]']:.5f}", 'x_water': f"{b['m.x_water']:.5f}", 'd': f"{b['m.d']:.4f}", 'h': f"{b['m.h'] / 1000:.2f}", 'phi': f"{b['m.phi']:.2f}",
            'R_s': f"{b['m.R_s']:.2f}", 'MM': f"{b['m.MM'] * 1000:.2f}"}
    return {'cmp_rows': cmp_rows, 'h_rows': h_rows, 'x_rows': x_rows, 'wrong': wrong, 'base': base, 'comp': comp, 'attrib': attrib, 'extra': extra,
            'n_sweep': extra['n_sweep'], 'worst': worst}


def all_rows():
    l11 = rows_l11()
    l12 = rows_l12()
    l21 = rows_l21()
    l31 = rows_l31()
    return {'l1-1 states': l11[1], 'l1-1 dew': l11[2], 'l1-2 coil': l12['coil_rows'], 'l1-2 humidify': l12['hum_rows'], 'l1-2 mix': l12['mix_rows'],
            'l1-2 room': l12['room_rows'], 'l2-1 error': l21['err_rows'], 'l2-1 range': l21['rng_rows'], 'l2-1 ice': l21['ice_rows'], 'l2-1 effect': l21['eff_rows'],
            'l2-1 wetbulb': l21['wb_rows'], 'l2-1 altitude': l21['alt_rows'], 'l3-1 compare': l31['cmp_rows'], 'l3-1 h': l31['h_rows'], 'l3-1 X': l31['x_rows']}


# ---- figures ------------------------------------------------------------------------------------------------------------------------

def sat_curve(lo=0.0, hi=40.0, step=1.0, phi=1.0):
    n = int(round((hi - lo) / step))
    ts = [lo + i * step for i in range(n + 1)]
    return ts, [P.x_from_phi(t + T0, phi) * 1000 for t in ts]


def figure_chart(out):
    series = []
    for phi, color, dash in ((1.0, '#1f6fb2', ''), (0.8, '#8a5a44', '7 4'), (0.6, '#2a9d8f', '2 3'), (0.4, '#8a5a44', '9 3 2 3'), (0.2, '#2a9d8f', '7 4')):
        ts, xs = sat_curve(phi=phi)
        series.append({'name': f'phi {phi * 100:.0f} %', 'x': ts, 'y': xs, 'color': color, 'dash': dash})
    T, x = state(26, .5)
    td = P.t_dew(x) - T0
    series.append({'name': 'cooling at constant x', 'x': [26.0, td], 'y': [x * 1000, x * 1000], 'color': '#c1121f', 'dash': ''})
    series.append({'name': 'state and dew point', 'x': [26.0, td], 'y': [x * 1000, x * 1000], 'color': '#c1121f', 'kind': 'scatter'})
    svgplot.line_chart(out / 'chart.svg', series, title='Humidity ratio against dry-bulb temperature at 101325 Pa',
                       desc=f'Lines of constant relative humidity 100, 80, 60, 40 and 20 percent, from 0 to 40 degC. The state 26 degC and 50 percent has a humidity ratio of {x * 1000:.2f} g/kg; cooling it at constant humidity ratio reaches the 100 percent line at {td:.2f} degC, the dew point.',
                       x_label='dry-bulb temperature (degC)', y_label='humidity ratio x (g per kg of dry air)', x_min=0, x_max=40, y_min=0, y_max=30)


def figure_process(out, l12):
    T1, x1 = state(32, .6)
    adp = 10.0
    xa = P.x_sat(adp + T0) * 1000
    r = l12['r10']
    Th, xh = state(22, .2)
    Ta, xa2 = P.humidify_adiabatic(Th, xh, .8)
    Ts, xs = P.humidify_steam(Th, xh, xa2 - xh)
    xheat = P.x_from_phi(5 + T0, .6) * 1000
    ts, sat = sat_curve()
    series = [{'name': 'saturation', 'x': ts, 'y': sat, 'color': '#1f6fb2'},
              {'name': 'cooling coil to ADP', 'x': [32.0, adp], 'y': [x1 * 1000, xa], 'color': '#c1121f', 'dash': '7 4'},
              {'name': 'adiabatic humidifier', 'x': [22.0, Ta - T0], 'y': [xh * 1000, xa2 * 1000], 'color': '#2a9d8f', 'dash': '2 3'},
              {'name': 'steam humidifier', 'x': [22.0, Ts - T0], 'y': [xh * 1000, xs * 1000], 'color': '#8a5a44', 'dash': '9 3 2 3'},
              {'name': 'heating', 'x': [5.0, 22.0], 'y': [xheat, xheat], 'color': '#8a5a44'},
              {'name': 'coil outlet (contact 0.9)', 'x': [r['T2'] - T0], 'y': [r['x2'] * 1000], 'color': '#c1121f', 'kind': 'scatter'}]
    svgplot.line_chart(out / 'process.svg', series, title='Air processes on the humidity ratio chart',
                       desc=f'Coil line from 32 degC and 60 percent to the apparatus dew point 10 degC (outlet at contact factor 0.9: {r["T2"] - T0:.2f} degC, {r["x2"] * 1000:.2f} g/kg); adiabatic humidifier from 22 degC and 20 percent drops the temperature to {Ta - T0:.2f} degC; steam humidifier of the same added water keeps it near {Ts - T0:.2f} degC; heating from 5 degC at constant humidity ratio.',
                       x_label='dry-bulb temperature (degC)', y_label='humidity ratio x (g per kg of dry air)', x_min=0, x_max=40, y_min=0, y_max=30)


def figure_errors(out):
    ts = [float(t) for t in range(0, 101, 2)]
    colors = {'Tetens': '#1f6fb2', 'Sonntag': '#c1121f', 'Bolton': '#2a9d8f', 'Buck': '#8a5a44', 'Antoine': '#6b7785'}
    dashes = {'Tetens': '', 'Sonntag': '7 4', 'Bolton': '2 3', 'Buck': '', 'Antoine': '9 3 2 3'}
    series = [{'name': n, 'x': ts, 'y': [P.rel_error(P.APPROX[n], t) * 100 for t in ts], 'color': colors[n], 'dash': dashes[n]} for n in NAMES]
    svgplot.line_chart(out / 'errors.svg', series, title='Relative error of saturation pressure formulas against the reference',
                       desc='Relative error in percent of five approximations (Tetens, Sonntag, Bolton, Buck, Antoine) against the saturation pressure of Modelica.Media.Air.MoistAir, from 0 to 100 degC. Buck stays within 0.11 percent; Antoine is 5 percent low at 0 degC; Sonntag and Bolton rise to 2.4 and 3.3 percent at 100 degC.',
                       x_label='temperature (degC)', y_label='relative error (%)', x_min=0, x_max=100, y_min=-6, y_max=4)


def figure_omc(out, l31):
    attrib = l31['attrib']
    ts = [float(a[0]) for a in attrib]
    series = [{'name': 'total (omc - Python)', 'x': ts, 'y': [a[3] for a in attrib], 'color': '#c1121f'},
              {'name': 'dry air part', 'x': ts, 'y': [a[4] for a in attrib], 'color': '#1f6fb2', 'dash': '7 4'},
              {'name': 'steam part', 'x': ts, 'y': [a[5] for a in attrib], 'color': '#2a9d8f', 'dash': '2 3'}]
    svgplot.line_chart(out / 'omc_enthalpy.svg', series, title='Enthalpy difference between omc and Python at 50 percent humidity',
                       desc='Difference in J per kg of dry air between the specific enthalpy of Modelica.Media.Air.MoistAir (omc 1.28.0-dev.beta.2 on the local machine) and the Python formula with constant specific heats, from -10 to 50 degC. The total is the sum of a dry air part (specific heat 1006 against the MSL polynomial) and a steam part.',
                       x_label='temperature (degC)', y_label='difference (J per kg of dry air)', x_min=-10, x_max=50)


# ---- build ----------------------------------------------------------------------------------------------------------------------------

def build(out):
    out = Path(out)
    l11 = rows_l11()
    l12 = rows_l12()
    l21 = rows_l21()
    l31 = rows_l31()
    prov = json.loads((OMC / 'provenance.json').read_text(encoding='utf-8'))
    write_csv(out / 'states.csv', ('t_degc', 'phi_pct', 'p_ws_pa', 'x_g_per_kg', 'h_kj_per_kg_da', 'dew_degc', 'wetbulb_degc', 'v_m3_per_kg_da', 'rho_kg_per_m3'), l11[0])
    write_csv(out / 'dew_sequence.csv', ('t_degc', 'x_g_per_kg', 'phi_pct'), l11[3])
    write_csv(out / 'coil.csv', ('adp_degc', 'outlet_t_degc', 'outlet_x_g_per_kg', 'outlet_phi_pct', 'q_sensible_kj_per_kg_da', 'q_latent_kj_per_kg_da', 'shr'), l12['coil'])
    write_csv(out / 'humidify.csv', ('method', 'outlet_t_degc', 'outlet_x_g_per_kg', 'outlet_phi_pct'), l12['hum'])
    write_csv(out / 'mix.csv', ('outdoor_t_degc', 'mixed_t_degc', 'mixed_minus_weighted_t_k', 'mixed_x_g_per_kg', 'x_sat_g_per_kg', 'fog_g_per_kg'), l12['mix'])
    write_csv(out / 'room_latent.csv', ('outdoor_phi_pct', 'outdoor_x_g_per_kg', 'sensible_w', 'latent_w', 'total_w', 'shr', 'room_phi_if_no_removal_pct'), l12['room'])
    write_csv(out / 'approx_errors.csv', ('t_degc', 'p_ws_pa') + tuple(f'{n}_pct' for n in NAMES), l21['err'])
    write_csv(out / 'approx_range.csv', ('range_degc',) + tuple(f'{n}_max_pct' for n in NAMES), l21['rng'])
    write_csv(out / 'ice_liquid.csv', ('t_degc', 'p_ice_pa', 'p_liquid_pa', 'liquid_over_ice_pct', 'sonntag_vs_ice_pct', 'sonntag_vs_liquid_pct'), l21['ice'])
    write_csv(out / 'formula_effect.csv', ('formula', 'x_g_per_kg', 'dew_degc', 'wetbulb_degc'), l21['eff'])
    write_csv(out / 'wetbulb_iterations.csv', ('tolerance_k', 'bisection_evaluations', 'secant_evaluations'), l21['wb'])
    write_csv(out / 'altitude.csv', ('altitude_m', 'p_kpa', 'x_g_per_kg_at_50pct', 'x_change_pct', 'h_kj_per_kg_da', 'phi_pct_if_x_unchanged'), l21['alt'])
    write_csv(out / 'omc_vs_python.csv', ('quantity', 'max_abs_difference', 'max_rel_difference', 'at_t_degc'), l31['comp'])
    write_csv(out / 'h_attribution.csv', ('t_degc', 'h_omc_j_per_kg_da', 'h_python_j_per_kg_da', 'difference', 'dry_air_part', 'steam_part'), l31['attrib'])
    figure_chart(out)
    figure_process(out, l12)
    figure_errors(out)
    figure_omc(out, l31)
    (out / 'README.md').write_text('\n'.join([
        '# data/hvac-psychro', '',
        'Moist-air states, air processes, saturation-pressure formulas and the comparison with Modelica.Media.Air.MoistAir, for the HVAC deep dive (L1-1, L1-2, L2-1, L3-1).', '',
        '- Python (standard library only): src/Python/hvac/psychro.py, written by src/Python/figures/fig_hvac_psychro.py.',
        f'- omc side: data/hvac-psychro-omc/ ({prov["omc"]}, MSL {prov["msl"]}, run on {prov["date"]}, local, not CI), read only here; build() raises when it disagrees with Python beyond the tolerances in fig_hvac_psychro.py.', ''
    ]), encoding='utf-8')
    return {'rows': all_rows(), 'l12': l12, 'l21': l21, 'l31': l31, 'omc': prov['omc'], 'msl': prov['msl'], 'date': prov['date']}


def effect_spread():
    """The sentences of L2-1 about the effect of the formulas: largest x difference (percent), largest wet-bulb difference and the dew-point difference of Antoine (K)."""
    T, xr = state(26, .5)
    dx = max(abs(P.x_from_phi(T, .5, f=P.APPROX[n]) / xr - 1) for n in NAMES)
    dw = max(abs(P.t_wet_bulb(T, P.x_from_phi(T, .5, f=P.APPROX[n]), f=P.APPROX[n])[0] - P.t_wet_bulb(T, xr)[0]) for n in NAMES)
    dd = P.t_dew(P.x_from_phi(T, .5, f=P.APPROX["Antoine"]), f=P.APPROX["Antoine"]) - P.t_dew(xr)
    return [f"{dx * 100:.1f}", f"{dw:.2f}", f"{dd:.2f}"]


# numbers written in the sentences of each page (the table rows are claimed as they are)
def inline(values):
    l12, l21, l31 = values['l12'], values['l21'], values['l31']
    t, x = state(26, .5)
    room = l12['room_all']
    return {
        'l1-1': [f'{x * 1000:.2f}', f'{P.t_dew(x) - T0:.2f}', f'{P.t_wet_bulb(t, x)[0] - T0:.2f}', f'{P.enthalpy(t, x) / 1000:.2f}', f'{P.K_MW:.5f}',
                 f'{P.p_ws(t):.0f}', f'{P.t_wet_bulb(t, x)[1]}', f'{P.X_from_x(x) * 1000:.2f}', f"{l31['worst']['h_dry'][1] * 100:.3f}"],
        'l1-2': [l12['inlet']['x'], l12['inlet']['h'], l12['inlet']['dew'], l12['inlet']['cond'], l12['inlet']['cond_share'], l12['inlet']['w'], l12['inlet']['tot'], l12['inlet']['path'], l12['inlet']['over'], l12['inlet']['air'], l12['dx'],
                 l12['heat']['x'], l12['heat']['phi22'], l12['heat']['q'], f"{room['sensible']:.0f}", f"{room['latent']:.0f}", f"{room['total']:.0f}", f"{room['shr']:.3f}",
                 f"{room['phi_unremoved'] * 100:.0f}", l12['wet_in'], l12['xh']],
        'l2-1': [l21['xref']] + effect_spread(),
        'l3-1': [l31['base']['x_water'], l31['base']['X'], l31['base']['d'], l31['base']['h'], l31['base']['MM'], l31['wrong']['wrong'], l31['wrong']['right'],
                 f"{l31['worst']['h_dry'][0]:.1f}", str(l31['n_sweep']), f"{P.CP_A + next(a[4] for a in l31['attrib'] if a[0] == '30') / 30:.1f}"],
    }


def CLAIMS(values):
    claims = [line for lines in values['rows'].values() for line in lines]
    for page_claims in inline(values).values():
        claims.extend(page_claims)
    return claims


def page_claims(values):
    """{page key: [claims]} for the test: the table rows each page holds and its own inline numbers."""
    rows = values['rows']
    by_page = {'l1-1': ['l1-1 states', 'l1-1 dew'], 'l1-2': ['l1-2 coil', 'l1-2 humidify', 'l1-2 mix', 'l1-2 room'],
               'l2-1': ['l2-1 error', 'l2-1 range', 'l2-1 ice', 'l2-1 effect', 'l2-1 wetbulb', 'l2-1 altitude'], 'l3-1': ['l3-1 compare', 'l3-1 h', 'l3-1 X']}
    nums = inline(values)
    return {k: [line for name in names for line in rows[name]] + nums[k] for k, names in by_page.items()}


if __name__ == '__main__':
    if '--rows' in sys.argv:
        for name, lines in all_rows().items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
    else:
        target = ROOT / 'data' / TOPIC
        target.mkdir(parents=True, exist_ok=True)
        build(target)
