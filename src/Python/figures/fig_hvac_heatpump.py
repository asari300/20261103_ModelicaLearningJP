#!/usr/bin/env python3
"""HVAC deep dive, heat pump performance (L2-9 outdoor temperature and part load, L2-10 seasonal performance and defrost), S225.

The computations are in src/Python/hvac/heatpump.py (standard library only; no property formula of the refrigerant: the R134a states are read from
data/hvac-refcycle-omc/, a local run of omc 1.28.0-dev.beta.2 with MSL 4.1.0).  This module writes data/hvac-heatpump/ (CSV and SVG) and says which numbers
the two pages must contain.  Nothing here calls omc, FMPy or the network.  The climate is synthetic (sine waves).

    python3 src/Python/figures/fig_hvac_heatpump.py --rows    # print the table rows that the pages contain verbatim
"""
import csv
import json
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import heatpump as H  # noqa: E402
import refcycle as R  # noqa: E402

TOPIC = 'hvac-heatpump'
PAGES = {'l2-9': 'book/deep-dive/hvac/l2-9-heat-pump-part-load.md', 'l2-10': 'book/deep-dive/hvac/l2-10-seasonal-performance.md'}
CHAPTERS = tuple(PAGES.values())
T0 = H.T0
c2k = H.c2k
OMC = ROOT / 'data' / 'hvac-refcycle-omc'


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def cells(row):
    return '| ' + ' | '.join(str(c) for c in row) + ' |'


def f0(v):
    return f'{v:.0f}'


def f1(v):
    return f'{v:.1f}'


def f2(v):
    return f'{v:.2f}'


def f3(v):
    return f'{v:.3f}'


def pct(v):
    return f'{v * 100:+.1f}'


def deg(T):
    return f'{round(T - T0, 1) + 0.0:.1f}'


# ---- L2-9 -----------------------------------------------------------------------------------------------------------------------

TOA_LIST = (-15.0, -10.0, -5.0, 0.0, 5.0, 7.0, 10.0, 15.0)
TW = c2k(35.0)


def rows_l29():
    vsw = H.sized_vsw()
    ref = H.heating_point(c2k(7.0), TW)
    dref = H.duty(ref, vsw)
    toa_rows, toa_csv = [], []
    for toa in TOA_LIST:
        pt = H.heating_point(c2k(toa), TW)
        d = H.duty(pt, vsw)
        toa_rows.append((f0(toa), deg(pt['Te']), f2(pt['cop_h']), f2(pt['cop_c']), f3(pt['cop_h'] / pt['carnot_h']), f3(pt['lam']), f2(d['Q_h'] / 1000), f2(d['P'] / 1000)))
        toa_csv.append((toa, pt['Te'] - T0, pt['cop_h'], pt['cop_c'], pt['cop_h'] / pt['carnot_h'], pt['lam'], d['Q_h'] / 1000, d['P'] / 1000))
    cap_rows, cap_csv = [], []
    for toa in (-15.0, -5.0, 7.0, 15.0):
        pt = H.heating_point(c2k(toa), TW)
        d = H.duty(pt, vsw)
        no_lam = pt['d1'] * pt['q_c'] / (ref['d1'] * ref['q_c'])
        cap_rows.append((f0(toa), f2(pt['d1']), f3(pt['lam']), f1(pt['q_c'] / 1000), f3(d['Q_h'] / dref['Q_h']), f3(no_lam), f3(pt['cop_h'] / ref['cop_h'])))
        cap_csv.append((toa, pt['d1'], pt['lam'], pt['q_c'] / 1000, d['Q_h'] / dref['Q_h'], no_lam, pt['cop_h'] / ref['cop_h']))
    cool_rows, cool_csv = [], []
    ref_c = H.cooling_point(c2k(35.0))
    for toa in (25.0, 30.0, 35.0, 40.0):
        pt = H.cooling_point(c2k(toa))
        capr = pt['lam'] * pt['q_e'] / (ref_c['lam'] * ref_c['q_e'])
        cool_rows.append((f0(toa), f0(pt['Tc'] - T0), f2(pt['cop_c']), f3(pt['cop_c'] / pt['carnot_c']), f3(pt['lam']), f3(capr)))
        cool_csv.append((toa, pt['Tc'] - T0, pt['cop_c'], pt['cop_c'] / pt['carnot_c'], pt['lam'], capr))
    fixed_rows, fixed_csv = [], []
    temps = H.capstone_day()
    for eta in (0.7, 0.35):
        r = H.fixed_vs_variable(temps, 6.0, TW, 3.0, eta)
        e_rated = r['heat'] / r['rated_cop']
        fixed_rows.append((f2(eta), f2(r['rated_cop']), f2(r['fixed']), f2(e_rated), f2(r['variable']), pct(r['variable'] / e_rated - 1), f2(r['cop_min']), f2(r['cop_max'])))
        fixed_csv.append((eta, r['rated_cop'], r['fixed'], e_rated, r['variable'], r['variable'] / e_rated - 1, r['cop_min'], r['cop_max']))
    cold_rows, cold_csv = [], []
    rated = H.heating_point(c2k(7.0), TW, 0.35)['cop_h']
    for toa in (-15.0, -10.0, -5.0, 0.0, 7.0):
        pt = H.heating_point(c2k(toa), TW, 0.35)
        cold_rows.append((f0(toa), f2(pt['cop_h']), f2(6.0 / pt['cop_h']), f2(6.0 / rated), pct(rated / pt['cop_h'] - 1)))
        cold_csv.append((toa, pt['cop_h'], 6.0 / pt['cop_h'], 6.0 / rated, rated / pt['cop_h'] - 1))
    dte_rows, dte_csv = [], []
    for toa in (-10.0, 0.0, 5.0):
        a, b = H.heating_point(c2k(toa), TW, H.ETA, 5.0)['cop_h'], H.heating_point(c2k(toa), TW, H.ETA, 10.0)['cop_h']
        dte_rows.append((f0(toa), f2(a), f2(b), pct(b / a - 1)))
        dte_csv.append((toa, a, b, b / a - 1))
    # part load at 7 degC outdoor, 35 degC water
    part_rows, part_csv = [], []
    full = H.inverter(1.0, c2k(7.0), TW, vsw)
    for r in (0.8, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1):
        i0 = H.inverter(r, c2k(7.0), TW, vsw, aux=0.0)
        i5 = H.inverter(r, c2k(7.0), TW, vsw, aux=0.05)
        onoff = full['cop_full'] * H.plf_onoff(i0['plr'])
        part_rows.append((f1(r), f3(i0['plr']), f2(onoff), f2(i0['cop']), f2(i5['cop']), deg(i0['Te']), deg(i0['Tc'])))
        part_csv.append((r, i0['plr'], onoff, i0['cop'], i5['cop'], i0['Te'] - T0, i0['Tc'] - T0))
    return {'toa': toa_rows, 'cap': cap_rows, 'cool': cool_rows, 'fixed': fixed_rows, 'cold': cold_rows, 'dte': dte_rows, 'part': part_rows,
            'toa_csv': toa_csv, 'cap_csv': cap_csv, 'cool_csv': cool_csv, 'fixed_csv': fixed_csv, 'cold_csv': cold_csv, 'dte_csv': dte_csv, 'part_csv': part_csv,
            'ref': ref, 'dref': dref, 'full': full, 'vsw': vsw}


def extra_l29(l29):
    err, sat = H.ws_error(), H.sat_interp_error()
    plrs = (0.1, 0.3, 0.5, 0.7, 0.9)
    lo, hi, at_lo, at_hi = H.eta2_range()
    return {'err': err, 'sat': sat, 'cd': H.fit_cd(plrs), 'cd2': H.fit_cd(plrs, 20.0, 2.0), 'plf5': H.plf_onoff(0.5), 'plf1': H.plf_onoff(0.1),
            'lin5': H.plf_linear(0.5, 0.25), 'aux': [H.aux_breakeven(r) for r in (0.5, 0.3, 0.1)], 'eta2': (lo, hi, at_lo, at_hi),
            'loss5': H.startup_loss(10.0, 1.0)}


# ---- L2-10 ----------------------------------------------------------------------------------------------------------------------

CLIMATE_LABEL = {'cold-dry': '寒く乾いた', 'mild-humid': '温和で湿った'}
FROST_TOA = (-10.0, -5.0, 0.0, 5.0, 10.0)
FROST_RH = (0.40, 0.60, 0.80, 0.95)
DEFROST_D = (0.0, 0.05, 0.10, 0.15)


def rows_l210():
    clims = {n: H.climate(n) for n in H.CLIMATES}
    stats_rows, stats_csv, three_rows, three_csv, fall_rows, fall_csv, sens_rows, sens_csv = [], [], [], [], [], [], [], []
    raw = {}
    for n, cl in clims.items():
        ideal = H.season(cl, q_cap_design=100.0)
        cap = H.season(cl)
        plf = H.season(cl, cd=0.25)
        dc = H.season(cl, cd=0.25, defrost='const', d_const=0.1)
        ep = H.season(cl, cd=0.25, defrost='ep')
        raw[n] = {'ideal': ideal, 'cap': cap, 'plf': plf, 'dc': dc, 'ep': ep, 'bal': H.balance_point()}
        ts = [t - T0 for t, _ in cl]
        stats_rows.append((CLIMATE_LABEL[n], f1(sum(ts) / len(ts)), f1(min(ts)), f1(ideal['mean_toa'] - T0), f0(ideal['hours']), f0(ideal['q']), f0(dc['frost_hours']), f0(ep['frost_hours'])))
        stats_csv.append((n, sum(ts) / len(ts), min(ts), ideal['mean_toa'] - T0, ideal['hours'], ideal['q'], dc['frost_hours'], ep['frost_hours']))
        three_rows.append((CLIMATE_LABEL[n], f2(ideal['scop']), f2(ideal['cop_at_mean']), f2(ideal['q_weighted_cop']), f2(ideal['mean_cop'])))
        three_csv.append((n, ideal['scop'], ideal['cop_at_mean'], ideal['q_weighted_cop'], ideal['mean_cop']))
        fall_rows.append((CLIMATE_LABEL[n], f2(ideal['scop']), f2(cap['scop']), f1(cap['q_bk'] / cap['q'] * 100), f2(plf['scop']), f2(dc['scop']), f2(ep['scop'])))
        fall_csv.append((n, ideal['scop'], cap['scop'], cap['q_bk'] / cap['q'], plf['scop'], dc['scop'], ep['scop']))
        for d in DEFROST_D:
            s = H.season(cl, cd=0.25, defrost='const', d_const=d) if d > 0 else plf
            sens_rows.append((CLIMATE_LABEL[n], f0(d * 100), f2(s['scop']), pct(s['scop'] / plf['scop'] - 1), f0(s['frost_hours'])))
            sens_csv.append((n, d, s['scop'], s['scop'] / plf['scop'] - 1, s['frost_hours']))
        sens_rows.append((CLIMATE_LABEL[n], 'EnergyPlus の式', f2(ep['scop']), pct(ep['scop'] / plf['scop'] - 1), f0(ep['frost_hours'])))
        sens_csv.append((n, 'ep', ep['scop'], ep['scop'] / plf['scop'] - 1, ep['frost_hours']))
    frost_rows, frost_csv = [], []
    for rh in FROST_RH:
        own = [H.frost(c2k(t), rh) for t in FROST_TOA]
        ep = [H.defrost_ep(c2k(t), rh)[0] > 0.0 for t in FROST_TOA]
        frost_rows.append((f0(rh * 100), *[('有' if a else '無') + '／' + ('有' if b else '無') for a, b in zip(own, ep)]))
        frost_csv.append((rh, *[('yes' if a else 'no') + '/' + ('yes' if b else 'no') for a, b in zip(own, ep)]))
    return {'stats': stats_rows, 'three': three_rows, 'fall': fall_rows, 'sens': sens_rows, 'frost': frost_rows,
            'stats_csv': stats_csv, 'three_csv': three_csv, 'fall_csv': fall_csv, 'sens_csv': sens_csv, 'frost_csv': frost_csv, 'raw': raw}


def extra_l210(l210):
    tested, ordered, skipped = H.ordering_scan()
    raw = l210['raw']
    vals = []
    for k in range(-6, 7):
        toa = 2.5 * k
        tw = min(60.0, max(30.0, 45.0 - toa))
        vals.append(H.heating_point(c2k(toa), c2k(tw))['cop_h'])
    second = [vals[i - 1] - 2 * vals[i] + vals[i + 1] for i in range(1, len(vals) - 1)]
    return {'scan': (tested, ordered, skipped), 'bal': raw['cold-dry']['bal'], 'min_second': min(second), 'vsw': H.sized_vsw(),
            'plr': {n: r['plf']['plr_sum'] / r['plf']['plr_n'] for n, r in raw.items()},
            'frost_heat': {n: r['dc']['q_frost'] / r['dc']['q'] for n, r in raw.items()},
            'rh_heat': {n: sum(r for t, r in H.climate(n) if t < H.c2k(15.0)) / sum(1 for t, r in H.climate(n) if t < H.c2k(15.0)) for n in H.CLIMATES},
            'coil_ep0': H.coil_temp_energyplus(T0) - T0, 'coil_own0': T0 - H.DT_E - T0}


# ---- figures --------------------------------------------------------------------------------------------------------------------

def figure_toa(out, l29):
    toa = [r[0] for r in l29['toa_csv']]
    ref_cop, ref_q = l29['ref']['cop_h'], l29['dref']['Q_h'] / 1000
    xs = [-15.0 + 1.5 * k for k in range(21)]
    cop, cap = [], []
    for t in xs:
        pt = H.heating_point(c2k(t), TW)
        cop.append(pt['cop_h'] / ref_cop)
        cap.append(H.duty(pt, l29['vsw'])['Q_h'] / 1000 / ref_q)
    series = [{'name': 'COP (heating)', 'x': xs, 'y': cop, 'color': '#c1121f'}, {'name': 'capacity', 'x': xs, 'y': cap, 'color': '#1f6fb2', 'dash': '7 4'}]
    svgplot.line_chart(out / 'toa.svg', series, title='Heating COP and capacity against the outdoor temperature (supply water 35 degC), relative to 7 degC',
                       desc=f'Heating COP and heating capacity of the R134a cycle with an assumed compressor (isentropic efficiency 0.7, clearance 5 percent), a fixed supply water temperature of 35 degC and evaporating 5 K below the outdoor air, as ratios to the values at 7 degC outdoor. At -15 degC the COP is {cop[0]:.2f} and the capacity {cap[0]:.2f} of the value at 7 degC.',
                       x_label='outdoor temperature (degC)', y_label='ratio to 7 degC', x_min=-15, x_max=15, y_min=0)


def figure_part(out, l29):
    rs = [0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    vsw = l29['vsw']
    full = l29['full']['cop_full']
    inv0, inv5 = [], []
    plr = []
    for r in rs:
        a = H.inverter(r, c2k(7.0), TW, vsw, aux=0.0)
        b = H.inverter(r, c2k(7.0), TW, vsw, aux=0.05)
        plr.append(a['plr'])
        inv0.append(a['cop'] / full)
        inv5.append(b['cop'] / full)
    xs = [0.1 + 0.05 * k for k in range(19)]
    onoff = [H.plf_onoff(x) for x in xs]
    series = [{'name': 'inverter, compressor only', 'x': plr, 'y': inv0, 'color': '#1f6fb2'},
              {'name': 'inverter, 5 percent constant power', 'x': plr, 'y': inv5, 'color': '#2a9d8f', 'dash': '2 3'},
              {'name': 'on/off with start-up loss', 'x': xs, 'y': onoff, 'color': '#c1121f', 'dash': '7 4'}]
    svgplot.line_chart(out / 'part.svg', series, title='COP at part load relative to the COP at full load (outdoor 7 degC, water 35 degC)',
                       desc=f'Heating COP divided by the full-load COP {full:.2f} against the load ratio: an inverter whose heat exchangers keep their conductance (COP up to {inv0[0]:.2f} times at a load ratio of {plr[0]:.2f}), the same with a constant electric power of 5 percent of the compressor power at full speed (down to {inv5[0]:.2f} times at {plr[0]:.2f}), and on/off control with a start-up loss (cycle 20 min, time constant 1 min; {onoff[4]:.2f} times at 0.5).',
                       x_label='load ratio (heat / heat at full speed)', y_label='COP / COP at full load', x_min=0, x_max=1, y_min=0)


def figure_season(out, l210):
    ideal = l210['raw']['cold-dry']['ideal']
    xs = [-12.0 + 1.5 * k for k in range(19)]
    cop = [H.heating_point(c2k(t), c2k(min(60.0, max(30.0, 45.0 - t))))['cop_h'] for t in xs]
    flat = lambda v: [v] * len(xs)  # noqa: E731
    series = [{'name': 'COP of the cycle', 'x': xs, 'y': cop, 'color': '#1f6fb2'},
              {'name': 'mean of the COP over the hours', 'x': xs, 'y': flat(ideal['mean_cop']), 'color': '#c1121f', 'dash': '7 4'},
              {'name': 'COP at the mean outdoor temperature', 'x': xs, 'y': flat(ideal['cop_at_mean']), 'color': '#8a5a44', 'dash': '9 3 2 3'},
              {'name': 'seasonal COP (heat / electricity)', 'x': xs, 'y': flat(ideal['scop']), 'color': '#2a9d8f', 'dash': '2 3'}]
    svgplot.line_chart(out / 'season.svg', series, title='COP against the outdoor temperature and three numbers of the cold dry synthetic climate',
                       desc=f'Heating COP of the cycle along a heating curve (supply water 45 degC minus the outdoor temperature in degC, 30 to 60 degC) against the outdoor temperature, and three single numbers for the synthetic cold dry climate with enough capacity: the mean of the COP over the {ideal["hours"]} heating hours {ideal["mean_cop"]:.2f}, the COP at the mean outdoor temperature {ideal["cop_at_mean"]:.2f} and the seasonal COP {ideal["scop"]:.2f}.',
                       x_label='outdoor temperature (degC)', y_label='COP (heating)', x_min=-12, x_max=15, y_min=2)


def figure_defrost(out):
    ds = [0.02 * k for k in range(11)]
    series = []
    for (n, color, dash) in (('cold-dry', '#1f6fb2', ''), ('mild-humid', '#c1121f', '7 4')):
        cl = H.climate(n)
        ys = [H.season(cl, cd=0.25, defrost='const', d_const=d)['scop'] if d > 0 else H.season(cl, cd=0.25)['scop'] for d in ds]
        s = {'name': n, 'x': [d * 100 for d in ds], 'y': ys, 'color': color}
        if dash:
            s['dash'] = dash
        series.append(s)
    svgplot.line_chart(out / 'defrost.svg', series, title='Seasonal COP against the assumed defrost loss in the hours with frost',
                       desc=f'Seasonal COP of the two synthetic climates (capacity 6 kW at 7 degC, backup heater, on/off part-load factor with Cd 0.25) when a share d of the heat is lost in every hour with frost, for d from 0 to 20 percent. The cold dry climate goes from {series[0]["y"][0]:.2f} to {series[0]["y"][-1]:.2f}, the mild humid one from {series[1]["y"][0]:.2f} to {series[1]["y"][-1]:.2f}.',
                       x_label='defrost loss d in the hours with frost (percent)', y_label='seasonal COP', x_min=0, x_max=20)


# ---- build ----------------------------------------------------------------------------------------------------------------------

def build(out):
    out = Path(out)
    l29, l210 = rows_l29(), rows_l210()
    e29, e210 = extra_l29(l29), extra_l210(l210)
    prov = json.loads((OMC / 'provenance.json').read_text(encoding='utf-8'))
    write_csv(out / 'toa.csv', ('toa_degc', 'te_degc', 'cop_heat', 'cop_cool', 'ratio_carnot', 'lambda_v', 'q_heat_kw', 'p_kw'), l29['toa_csv'])
    write_csv(out / 'cap.csv', ('toa_degc', 'rho_kg_m3', 'lambda_v', 'q_c_kj_per_kg', 'capacity_ratio', 'capacity_ratio_lambda_1', 'cop_ratio'), l29['cap_csv'])
    write_csv(out / 'cool.csv', ('toa_degc', 'tc_degc', 'cop_cool', 'ratio_carnot', 'lambda_v', 'capacity_ratio'), l29['cool_csv'])
    write_csv(out / 'fixed.csv', ('eta', 'cop_rated', 'kwh_fixed_3', 'kwh_fixed_rated', 'kwh_variable', 'variable_vs_rated', 'cop_min', 'cop_max'), l29['fixed_csv'])
    write_csv(out / 'cold.csv', ('toa_degc', 'cop_heat', 'kw_variable', 'kw_fixed_rated', 'extra'), l29['cold_csv'])
    write_csv(out / 'dte.csv', ('toa_degc', 'cop_dte5', 'cop_dte10', 'change'), l29['dte_csv'])
    write_csv(out / 'part.csv', ('speed', 'plr', 'cop_onoff', 'cop_inverter', 'cop_inverter_aux5', 'te_degc', 'tc_degc'), l29['part_csv'])
    write_csv(out / 'climate.csv', ('climate', 'mean_degc', 'min_degc', 'mean_heating_hours_degc', 'heating_hours', 'heat_kwh', 'frost_hours_const', 'frost_hours_ep'), l210['stats_csv'])
    write_csv(out / 'three.csv', ('climate', 'scop_ideal', 'cop_at_mean_toa', 'q_weighted_mean_cop', 'mean_cop'), l210['three_csv'])
    write_csv(out / 'fall.csv', ('climate', 'scop_ideal', 'scop_capacity_limit', 'backup_share', 'scop_onoff', 'scop_defrost_10', 'scop_defrost_ep'), l210['fall_csv'])
    write_csv(out / 'defrost.csv', ('climate', 'd', 'scop', 'change', 'frost_hours'), l210['sens_csv'])
    write_csv(out / 'frost.csv', ('rh', *[f'toa_{t:g}_own_ep' for t in FROST_TOA]), l210['frost_csv'])
    figure_toa(out, l29)
    figure_part(out, l29)
    figure_season(out, l210)
    figure_defrost(out)
    (out / 'README.md').write_text('\n'.join([
        '# data/hvac-heatpump', '',
        'Heat pump performance for the HVAC deep dive (L2-9 outdoor temperature and part load, L2-10 seasonal performance and defrost).', '',
        '- Python (standard library only): src/Python/hvac/heatpump.py, written by src/Python/figures/fig_hvac_heatpump.py.  No property formula of the refrigerant.',
        f'- Refrigerant states: data/hvac-refcycle-omc/ (Modelica.Media.R134a.R134a_ph of MSL {prov["msl"]}, omc {prov["omc"]}, run on {prov["date"]}, local, not CI), read only here.',
        '- The climates are SYNTHETIC (sine waves, no random numbers, no weather file).  The compressor, the heat exchanger temperature differences, the part-load behaviour and the defrost losses are assumptions, not data of a real machine.', ''
    ]), encoding='utf-8')
    return {'l29': l29, 'l210': l210, 'e29': e29, 'e210': e210, 'omc': prov['omc'], 'msl': prov['msl']}


# ---- what the pages contain ------------------------------------------------------------------------------------------------------

def all_rows(values=None):
    l29, l210 = (values['l29'], values['l210']) if values else (rows_l29(), rows_l210())
    return {'l2-9 toa': [cells(r) for r in l29['toa']], 'l2-9 cap': [cells(r) for r in l29['cap']], 'l2-9 cool': [cells(r) for r in l29['cool']],
            'l2-9 fixed': [cells(r) for r in l29['fixed']], 'l2-9 cold': [cells(r) for r in l29['cold']], 'l2-9 dte': [cells(r) for r in l29['dte']],
            'l2-9 part': [cells(r) for r in l29['part']],
            'l2-10 stats': [cells(r) for r in l210['stats']], 'l2-10 three': [cells(r) for r in l210['three']], 'l2-10 fall': [cells(r) for r in l210['fall']],
            'l2-10 sens': [cells(r) for r in l210['sens']], 'l2-10 frost': [cells(r) for r in l210['frost']]}


def inline_values(l29, l210, e29, e210):
    err, sat = e29['err'], e29['sat']
    eta_lo, eta_hi, at_lo, at_hi = e29['eta2']
    raw = l210['raw']
    cd, wm = raw['cold-dry'], raw['mild-humid']
    return {
        'l2-9': [f'{err["te_slice"]:.1e}', f'{err["tc_slice"]:.1e}', f'{err["leave_line_out"]:.1e}', f'{sat["d_v"] * 100:.2f}', f'{sat["p"] * 100:.2f}', f'{sat["h_v"] / 1000:.3f}',
                 f2(eta_lo), f2(eta_hi), f2(e29['cd']), f2(e29['cd2']), f2(e29['plf5']), f2(e29['plf1']), f3(e29['lin5']), f2(e29['loss5']),
                 f0(e29['aux'][0] * 100), f1(e29['aux'][1] * 100), f1(e29['aux'][2] * 100), f2(l29['ref']['cop_h']), f2(l29['dref']['Q_h'] / 1000), f2(l29['full']['cop_full'])],
        'l2-10': [f1(e210['bal'] - T0), f0(e210['scan'][0]), f0(e210['scan'][1]), f3(e210['min_second']), f1(cd['cap']['q_bk'] / cd['cap']['q'] * 100), f0(cd['ideal']['q']), f2(e210['plr']['mild-humid']), f2(e210['plr']['cold-dry']),
                  f2(e210['rh_heat']['cold-dry']), f2(e210['rh_heat']['mild-humid']), f0(e210['frost_heat']['cold-dry'] * 100), f0(e210['frost_heat']['mild-humid'] * 100), f1(e210['coil_ep0']), f1(e210['coil_own0']),
                  f0(cd['cap']['bal_hours']), f0(wm['cap']['bal_hours']), f2(cd['cap']['scop_hp']), f2(wm['cap']['scop_hp'])]}


def inline(values):
    return inline_values(values['l29'], values['l210'], values['e29'], values['e210'])


def CLAIMS(values):
    claims = [line for lines in all_rows(values).values() for line in lines]
    for page_claims in inline(values).values():
        claims.extend(page_claims)
    return claims


def page_claims(values):
    rows = all_rows(values)
    by_page = {'l2-9': ['l2-9 toa', 'l2-9 cap', 'l2-9 cool', 'l2-9 fixed', 'l2-9 cold', 'l2-9 dte', 'l2-9 part'],
               'l2-10': ['l2-10 stats', 'l2-10 three', 'l2-10 fall', 'l2-10 sens', 'l2-10 frost']}
    nums = inline(values)
    return {k: [line for name in names for line in rows[name]] + nums[k] for k, names in by_page.items()}


if __name__ == '__main__':
    if '--rows' in sys.argv:
        l29, l210 = rows_l29(), rows_l210()
        v = {'l29': l29, 'l210': l210, 'e29': extra_l29(l29), 'e210': extra_l210(l210)}
        for name, lines in all_rows(v).items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
        import pprint
        pprint.pprint(inline(v))
        pprint.pprint({'e29': v['e29'], 'e210': v['e210']})
        for n, r in l210['raw'].items():
            print(n, {k: (round(x['scop'], 3), round(x['scop_hp'], 3), x['bal_hours'], x['frost_hours']) for k, x in r.items() if k != 'bal'}, round(r['bal'] - T0, 2))
    else:
        target = ROOT / 'data' / TOPIC
        target.mkdir(parents=True, exist_ok=True)
        build(target)
