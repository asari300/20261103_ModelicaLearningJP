#!/usr/bin/env python3
"""HVAC deep dive, refrigeration cycle (L1-5, L2-8, L3-4), S221.

The computations are in src/Python/hvac/refcycle.py (standard library only; no property formula of the refrigerant).  This module writes data/hvac-refcycle/
(CSV and SVG) and says which numbers the three pages must contain.  The omc side is only READ: data/hvac-refcycle-omc/ is written by
src/Modelica/hvac-experiments/refcycle/refresh_hvac_refcycle.py (a local run of Modelica.Media.R134a.R134a_ph of MSL 4.1.0).  Nothing here calls omc,
FMPy or the network.

    python3 src/Python/figures/fig_hvac_refcycle.py --rows    # print the table rows that the pages contain verbatim
"""
import csv
import json
import math
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import refcycle as R  # noqa: E402

TOPIC = 'hvac-refcycle'
OMC = ROOT / 'data' / 'hvac-refcycle-omc'
PAGES = {'l1-5': 'book/deep-dive/hvac/l1-5-refrigeration-cycle.md', 'l2-8': 'book/deep-dive/hvac/l2-8-cycle-losses.md',
         'l3-4': 'book/deep-dive/hvac/l3-4-r134a-media.md'}
CHAPTERS = tuple(PAGES.values())
T0 = R.T0
TE, TC = 273.15, 313.15                      # the base case: evaporating 0 degC, condensing 40 degC


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def cells(row):
    return '| ' + ' | '.join(str(c) for c in row) + ' |'


def deg(T):
    return f'{round(T - T0, 1) + 0.0:.1f}'


def f1(v):
    return f'{v:.1f}'


def f2(v):
    return f'{v:.2f}'


def f3(v):
    return f'{v:.3f}'


def kj(v):
    return f'{v / 1000:.2f}'


def pct(v):
    return f'{v * 100:+.1f}'


# ---- L1-5 -----------------------------------------------------------------------------------------------------------------------

TE_LIST = (-30.0, -20.0, -10.0, 0.0, 10.0, 15.0)
TC_LIST = (30.0, 40.0, 50.0, 60.0, 70.0)
LADDER = ((0.0, 40.0), (-20.0, 40.0), (10.0, 40.0), (0.0, 70.0))


def rows_l15(rows):
    ref = R.one(rows, 0)
    b = R.balance(ref)
    states = [
        (1, '蒸発器の出口（飽和蒸気）', f1(ref['pe'] / 1000), deg(ref['T1']), kj(ref['h1']), '乾き度 1'),
        (2, '圧縮機の出口（過熱蒸気）', f1(ref['pc'] / 1000), deg(ref['T2']), kj(b['h2']), '過熱蒸気'),
        (3, '凝縮器の出口（飽和液）', f1(ref['pc'] / 1000), deg(ref['T3']), kj(ref['h3']), '乾き度 0'),
        (4, '膨張弁の出口（二相）', f1(ref['pe'] / 1000), deg(ref['T1']), kj(ref['h4']), f"乾き度 {ref['x4']:.3f}")]
    heats = {'q_e': kj(b['q_e']), 'w': kj(b['w']), 'q_c': kj(b['q_c']), 'cop_c': f3(b['cop_c']), 'cop_h': f3(b['cop_h']),
             'carnot_c': f3(R.carnot_cool(TE, TC)), 'carnot_h': f3(R.carnot_heat(TE, TC)),
             'ratio_c': f3(b['cop_c'] / R.carnot_cool(TE, TC)), 'ratio_h': f3(b['cop_h'] / R.carnot_heat(TE, TC))}
    te_rows, te_csv = [], []
    for te in TE_LIST:
        c = R.one(rows, 1, Te=te + T0)
        bb = R.balance(c)
        cc, ch = R.carnot_cool(c['Te'], c['Tc']), R.carnot_heat(c['Te'], c['Tc'])
        te_rows.append((f'{te:.0f}', f1(c['pe'] / 1000), f2(bb['cop_c']), f2(cc), f3(bb['cop_c'] / cc), f2(bb['cop_h']), f2(ch)))
        te_csv.append((f'{te:.1f}', c['pe'] / 1000, bb['cop_c'], cc, bb['cop_c'] / cc, bb['cop_h'], ch))
    tc_rows, tc_csv = [], []
    for tc in TC_LIST:
        c = R.one(rows, 2, Tc=tc + T0)
        bb = R.balance(c)
        cc, ch = R.carnot_cool(c['Te'], c['Tc']), R.carnot_heat(c['Te'], c['Tc'])
        tc_rows.append((f'{tc:.0f}', f1(c['pc'] / 1000), f2(bb['cop_c']), f2(cc), f3(bb['cop_c'] / cc), f2(bb['cop_h']), f2(ch)))
        tc_csv.append((f'{tc:.1f}', c['pc'] / 1000, bb['cop_c'], cc, bb['cop_c'] / cc, bb['cop_h'], ch))
    ladder_rows, ladder_csv = [], []
    for te, tc in LADDER:
        c = next(r for r in rows if r['g'] in (0, 1, 2) and abs(r['Te'] - (te + T0)) < 1e-6 and abs(r['Tc'] - (tc + T0)) < 1e-6)
        bb = R.balance(c)
        cx, xq, _ = R.expander_cop(c, c['Te'], c['Tc'])
        cc = R.carnot_cool(c['Te'], c['Tc'])
        ladder_rows.append((f'{te:.0f}', f'{tc:.0f}', f3(bb['cop_c']), f3(cx), f3(cc), f1((cx - bb['cop_c']) / (cc - bb['cop_c']) * 100)))
        ladder_csv.append((f'{te:.1f}', f'{tc:.1f}', bb['cop_c'], cx, cc, (cx - bb['cop_c']) / (cc - bb['cop_c'])))
    return {'states': states, 'heats': heats, 'te': te_rows, 'tc': tc_rows, 'ladder': ladder_rows, 'te_csv': te_csv, 'tc_csv': tc_csv, 'ladder_csv': ladder_csv, 'ref': ref, 'b': b}


# ---- L2-8 -----------------------------------------------------------------------------------------------------------------------

ETAS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
DTS = (0.0, 5.0, 10.0, 20.0)


def rows_l28(rows):
    base = R.one(rows, 0)
    bb = R.balance(base)
    eta_rows, eta_csv = [], []
    for eta in ETAS:
        c = R.one(rows, 3, eta=eta)
        b = R.balance(c)
        eta_rows.append((f'{eta:.1f}', f2(b['cop_c']), f2(b['cop_h']), deg(c['T2']), kj(b['w'])))
        eta_csv.append((eta, b['cop_c'], b['cop_h'], c['T2'] - T0, b['w'] / 1000, b['cop_c'] / eta))
    sh_rows, sh_csv = [], []
    sh0 = R.one(rows, 4, Te=TE, Tc=TC, dTsh=0.0, eta=1.0)
    b0 = R.balance(sh0)
    for d in DTS:
        c = R.one(rows, 4, Te=TE, Tc=TC, dTsh=d, eta=1.0)
        b = R.balance(c)
        useless = R.useless_superheat_cop(sh0, c)
        sh_rows.append((f'{d:.0f}', kj(b['q_e']), f2(b['cop_c']), pct(b['cop_c'] / b0['cop_c'] - 1), f1(b['vol'] / 1000), pct(b['vol'] / b0['vol'] - 1), deg(c['T2']),
                        f2(useless), pct(useless / b0['cop_c'] - 1)))
        sh_csv.append((d, b['q_e'] / 1000, b['cop_c'], b['cop_c'] / b0['cop_c'] - 1, b['vol'] / 1000, b['vol'] / b0['vol'] - 1, c['T2'] - T0, useless, useless / b0['cop_c'] - 1))
    sc_rows, sc_csv = [], []
    sc0 = R.one(rows, 5, Te=TE, Tc=TC, dTsc=0.0, eta=1.0)
    s0 = R.balance(sc0)
    for d in DTS:
        c = R.one(rows, 5, Te=TE, Tc=TC, dTsc=d, eta=1.0)
        b = R.balance(c)
        sc_rows.append((f'{d:.0f}', f3(c['x4']), kj(b['q_e']), f2(b['cop_c']), pct(b['cop_c'] / s0['cop_c'] - 1), f2(b['cop_h']), pct(b['cop_h'] / s0['cop_h'] - 1)))
        sc_csv.append((d, c['x4'], b['q_e'] / 1000, b['cop_c'], b['cop_c'] / s0['cop_c'] - 1, b['cop_h'], b['cop_h'] / s0['cop_h'] - 1))
    # the search: every row with a superheat or subcooling against the row of the same Te, Tc, eta without it
    search = []
    for label, g, key, extra in (('蒸発器の中の過熱（5 × 5 の格子、η = 1.0 と 0.7）', 4, 'dTsh', {}),
                                 ('蒸発器の中の過熱（広い範囲、η = 1.0）', 6, 'dTsh', {}), ('吸込配管で受けた過熱（格子と広い範囲）', None, 'dTsh', {}),
                                 ('過冷却（5 × 5 の格子、η = 1.0 と 0.7）', 5, 'dTsc', {})):
        dc, dh, dv, n = [], [], [], 0
        pool = [r for r in rows if (r['g'] in (4, 6) if g is None else r['g'] == g) and all(abs(r[k] - v) < 1e-9 for k, v in extra.items())]
        for r in pool:
            if r[key] == 0.0:
                continue
            ref = next(x for x in pool if x['g'] == r['g'] and x['Te'] == r['Te'] and x['Tc'] == r['Tc'] and x['eta'] == r['eta'] and x[key] == 0.0
                       and x['dTsh' if key == 'dTsc' else 'dTsc'] == r['dTsh' if key == 'dTsc' else 'dTsc'])
            b, b_ref = R.balance(r), R.balance(ref)
            cop = R.useless_superheat_cop(ref, r) if g is None else b['cop_c']
            dc.append(cop / b_ref['cop_c'] - 1)
            dv.append((b['vol'] / b_ref['vol'] - 1) if g is not None else (b_ref['q_e'] * r['d1'] / (b_ref['q_e'] * ref['d1']) - 1))
            n += 1
        search.append((label, n, pct(min(dc)), pct(max(dc)), pct(min(dv)), pct(max(dv))))
    sh5, sh20 = R.one(rows, 4, Te=TE, Tc=TC, dTsh=5.0, eta=1.0), R.one(rows, 4, Te=TE, Tc=TC, dTsh=20.0, eta=1.0)
    b5 = R.balance(sh5)
    dq, dw = (b5['q_e'] - b0['q_e']) / 1000, (b5['w'] - b0['w']) / 1000
    extra = [f2(dq), f2(dw), f2(dq / dw), f1(sh20['T2'] - sh0['T2']), f3(eta_csv[0][5]), f2(sh0['d1']), f2(sh5['d1'])]
    return {'eta': eta_rows, 'sh': sh_rows, 'sc': sc_rows, 'search': search, 'eta_csv': eta_csv, 'sh_csv': sh_csv, 'sc_csv': sc_csv, 'base': bb, 'extra': extra}


# ---- L3-4 -----------------------------------------------------------------------------------------------------------------------

EDGE_ROWS = (1, 2, 4, 6, 7, 9, 13, 14, 17, 16, 20, 23)
EDGE_LABEL = {1: 'saturationPressure(T)', 2: 'saturationPressure(T)', 4: 'saturationPressure(T)', 6: 'saturationPressure(T)', 7: 'saturationPressure(T)',
              9: 'saturationTemperature(p)', 13: 'saturationTemperature(p)', 14: 'saturationTemperature(p)', 17: 'temperature(setState_phX(p, h))',
              16: 'temperature(setState_phX(p, h))', 20: 'temperature(setState_phX(p, h))', 23: 'specificEnthalpy(setState_pTX(p, T))'}


def rows_l34(rows):
    edges = R.read('edges.csv')
    edge_rows = []
    for k in EDGE_ROWS:
        e = edges[k]
        assert int(e['time']) == k
        kind = int(e['kind'])
        if kind == 1:
            inp, val = f"T = {e['a']:g} K", f"{e['value']:.4g} Pa"
        elif kind == 2:
            inp, val = f"p = {e['a']:g} Pa", f"{e['value']:.6g} K"
        elif kind == 3:
            inp, val = f"p = {e['a']:g} Pa, h = {e['b']:g} J/kg", f"{e['value']:.2f} K"
        else:
            inp, val = f"p = {e['a']:g} Pa, T = {e['b']:g} K", f"{e['value'] / 1000:.1f} kJ/kg"
        edge_rows.append((EDGE_LABEL[k], inp, val))
    nist_rows = [(f'{t:.2f}', f'{dT:+.4f}', f'{dhl:+.4f}', f'{dhv:+.4f}') for t, dT, dhl, dhv, dsl, dsv in R.nist_comparison()]
    nist = R.nist_comparison()
    isen = []
    for te in (-20.0, -12.5, -10.0, 0.0, 5.0, 7.5, 10.0):
        c = R.one(rows, 1, Te=te + T0)
        good, bad = R.balance(c), R.balance(c, 'h2s_msl')
        isen.append((f'{te:g}', f2(c['ds_msl']), f2((c['h2s_msl'] - c['h2s']) / 1000), f3(bad['cop_c']), f3(good['cop_c']), pct(bad['cop_c'] / good['cop_c'] - 1)))
    stats = R.isentropic_stats(rows)
    sat = R.saturation()
    spline = {'dh_l': max(abs(r['h_l'] - r['h_l_eos']) for r in sat), 'dh_v': max(abs(r['h_v'] - r['h_v_eos']) for r in sat),
              'ds_l': max(abs(r['s_l'] - r['s_l_eos']) for r in sat), 'ds_v': max(abs(r['s_v'] - r['s_v_eos']) for r in sat),
              'dT': max(abs(r['T_back'] - r['T']) for r in sat), 'n': len(sat)}
    return {'edges': edge_rows, 'nist': nist_rows, 'nist_raw': nist, 'isen': isen, 'stats': stats, 'spline': spline, 'ref': R.reference_state()}


# ---- figures --------------------------------------------------------------------------------------------------------------------

def figure_ph(out, rows):
    sat = [r for r in R.saturation() if r['T'] <= 100 + T0 + 1e-6]
    ref = R.one(rows, 0)
    b = R.balance(ref)
    lg = lambda p: math.log10(p / 1000)  # noqa: E731
    dome_x = [r['h_l'] / 1000 for r in sat] + [r['h_v'] / 1000 for r in reversed(sat)]
    dome_y = [lg(r['p_sat']) for r in sat] + [lg(r['p_sat']) for r in reversed(sat)]
    cyc_x = [ref['h1'] / 1000, b['h2'] / 1000, ref['h3'] / 1000, ref['h4'] / 1000, ref['h1'] / 1000]
    cyc_y = [lg(ref['pe']), lg(ref['pc']), lg(ref['pc']), lg(ref['pe']), lg(ref['pe'])]
    series = [{'name': 'saturation lines', 'x': dome_x, 'y': dome_y, 'color': '#1f6fb2'},
              {'name': 'ideal cycle 0 / 40 degC', 'x': cyc_x, 'y': cyc_y, 'color': '#c1121f', 'dash': '7 4'},
              {'name': 'points 1 to 4', 'x': cyc_x[:4], 'y': cyc_y[:4], 'color': '#c1121f', 'kind': 'scatter'}]
    svgplot.line_chart(out / 'ph.svg', series, title='p-h diagram of R134a with the ideal cycle between 0 and 40 degC',
                       desc=f'Saturation lines of R134a from -50 to 100 degC from the omc run of Modelica.Media.R134a, and the ideal cycle: evaporation at 0 degC ({ref["pe"] / 1000:.1f} kPa), isentropic compression to {ref["pc"] / 1000:.1f} kPa, condensation at 40 degC, expansion at constant enthalpy. Enthalpies h1 {ref["h1"] / 1000:.2f}, h2 {b["h2"] / 1000:.2f}, h3 {ref["h3"] / 1000:.2f} kJ per kg.',
                       x_label='specific enthalpy h (kJ/kg)', y_label='log10 of pressure (p in kPa)', x_min=100, x_max=450)


def figure_cop(out, l15):
    te = [float(r[0]) for r in l15['te_csv']]
    series = [{'name': 'Carnot cooling', 'x': te, 'y': [r[3] for r in l15['te_csv']], 'color': '#1f6fb2', 'dash': '7 4'},
              {'name': 'ideal cycle cooling', 'x': te, 'y': [r[2] for r in l15['te_csv']], 'color': '#1f6fb2'},
              {'name': 'Carnot heating', 'x': te, 'y': [r[6] for r in l15['te_csv']], 'color': '#c1121f', 'dash': '7 4'},
              {'name': 'ideal cycle heating', 'x': te, 'y': [r[5] for r in l15['te_csv']], 'color': '#c1121f'}]
    svgplot.line_chart(out / 'cop_te.svg', series, title='COP of the ideal R134a cycle and of the Carnot cycle against the evaporating temperature',
                       desc=f'Cooling and heating COP of the ideal cycle (isentropic compression, saturated vapour and liquid, isenthalpic expansion) with condensation at 40 degC, and of a Carnot cycle between the same two temperatures, for evaporating temperatures from -30 to 15 degC. The cooling COP of the ideal cycle is {l15["te_csv"][0][4]:.2f} of the Carnot value at -30 degC and {l15["te_csv"][-1][4]:.2f} at 15 degC.',
                       x_label='evaporating temperature (degC)', y_label='COP', x_min=-30, x_max=15, y_min=0)


def figure_losses(out, rows):
    sh0 = R.one(rows, 4, Te=TE, Tc=TC, dTsh=0.0, eta=1.0)
    sc0 = R.one(rows, 5, Te=TE, Tc=TC, dTsc=0.0, eta=1.0)
    b0, s0 = R.balance(sh0), R.balance(sc0)
    ds = [0.0, 5.0, 10.0, 20.0]
    cs, cu, cc = [], [], []
    for d in ds:
        c = R.one(rows, 4, Te=TE, Tc=TC, dTsh=d, eta=1.0)
        cs.append((R.balance(c)['cop_c'] / b0['cop_c'] - 1) * 100)
        cu.append((R.useless_superheat_cop(sh0, c) / b0['cop_c'] - 1) * 100)
        cc.append((R.balance(R.one(rows, 5, Te=TE, Tc=TC, dTsc=d, eta=1.0))['cop_c'] / s0['cop_c'] - 1) * 100)
    series = [{'name': 'subcooling', 'x': ds, 'y': cc, 'color': '#2a9d8f'},
              {'name': 'superheat inside the evaporator', 'x': ds, 'y': cs, 'color': '#1f6fb2', 'dash': '7 4'},
              {'name': 'superheat picked up in the suction line', 'x': ds, 'y': cu, 'color': '#c1121f', 'dash': '2 3'}]
    svgplot.line_chart(out / 'losses.svg', series, title='Change of the cooling COP with superheat and subcooling (evaporating 0 degC, condensing 40 degC)',
                       desc=f'Change in percent of the cooling COP of the R134a cycle at 0 and 40 degC with an isentropic efficiency of 1, for 0 to 20 K of subcooling (up {cc[-1]:.1f} percent at 20 K), of superheat inside the evaporator (up {cs[-1]:.1f} percent at 20 K), and of superheat picked up in the suction line and not counted as cooling (down {-cu[-1]:.1f} percent at 20 K).',
                       x_label='superheat or subcooling (K)', y_label='change of cooling COP (%)', x_min=0, x_max=20)


def figure_isentropic(out, rows):
    g1 = R.group(rows, 1)
    te = [r['Te'] - T0 for r in g1]
    series = [{'name': 'MSL isentropicEnthalpy minus bisection', 'x': te, 'y': [(r['h2s_msl'] - r['h2s']) / 1000 for r in g1], 'color': '#c1121f'},
              {'name': 'tight dtofpsOnePhase minus bisection', 'x': te, 'y': [(r['h2s_tight'] - r['h2s']) / 1000 for r in g1], 'color': '#1f6fb2', 'dash': '7 4'}]
    svgplot.line_chart(out / 'isentropic.svg', series, title='Isentropic enthalpy at 1.02 MPa: MSL function against two other ways',
                       desc=f'Difference in kJ per kg between the isentropic enthalpy after compression to the 40 degC saturation pressure from saturated vapour, from isentropicEnthalpy of Modelica.Media.R134a (omc 1.28.0-dev.beta.2) and from a bisection on specificEntropy, for evaporating temperatures from -30 to 15 degC. The MSL function is up to {max(abs(r["h2s_msl"] - r["h2s"]) for r in g1) / 1000:.2f} kJ per kg low in a band of evaporating temperatures and exact elsewhere; the same iteration with a tight tolerance has no difference.',
                       x_label='evaporating temperature (degC)', y_label='difference of h2s (kJ/kg)', x_min=-30, x_max=15)


# ---- build ----------------------------------------------------------------------------------------------------------------------

def build(out):
    out = Path(out)
    rows = R.cases()
    l15, l28, l34 = rows_l15(rows), rows_l28(rows), rows_l34(rows)
    prov = json.loads((OMC / 'provenance.json').read_text(encoding='utf-8'))
    write_csv(out / 'cop_te.csv', ('te_degc', 'pe_kpa', 'cop_cool', 'carnot_cool', 'ratio', 'cop_heat', 'carnot_heat'), l15['te_csv'])
    write_csv(out / 'cop_tc.csv', ('tc_degc', 'pc_kpa', 'cop_cool', 'carnot_cool', 'ratio', 'cop_heat', 'carnot_heat'), l15['tc_csv'])
    write_csv(out / 'expander.csv', ('te_degc', 'tc_degc', 'cop_cool_ideal', 'cop_cool_with_expander', 'cop_cool_carnot', 'gap_closed'), l15['ladder_csv'])
    write_csv(out / 'eta.csv', ('eta', 'cop_cool', 'cop_heat', 't2_degc', 'work_kj_per_kg', 'cop_cool_over_eta'), l28['eta_csv'])
    write_csv(out / 'superheat.csv', ('superheat_k', 'q_evap_kj_per_kg', 'cop_cool', 'cop_change', 'vol_capacity_kj_per_m3', 'vol_change', 't2_degc', 'cop_cool_suction_line', 'suction_line_change'), l28['sh_csv'])
    write_csv(out / 'subcool.csv', ('subcooling_k', 'quality_after_valve', 'q_evap_kj_per_kg', 'cop_cool', 'cop_cool_change', 'cop_heat', 'cop_heat_change'), l28['sc_csv'])
    write_csv(out / 'search.csv', ('group', 'n', 'cop_change_min', 'cop_change_max', 'vol_change_min', 'vol_change_max'), l28['search'])
    write_csv(out / 'nist_vs_msl.csv', ('t_nist_k', 'dT_k', 'dh_l_kj_per_kg', 'dh_v_kj_per_kg', 'ds_l_kj_per_kgk', 'ds_v_kj_per_kgk'), [tuple(r) for r in l34['nist_raw']])
    write_csv(out / 'isentropic.csv', ('te_degc', 'ds_msl_j_per_kgk', 'h2s_error_kj_per_kg', 'cop_msl', 'cop_bisection', 'cop_error'), l34['isen'])
    figure_ph(out, rows)
    figure_cop(out, l15)
    figure_losses(out, rows)
    figure_isentropic(out, rows)
    (out / 'README.md').write_text('\n'.join([
        '# data/hvac-refcycle', '',
        'Ideal and non-ideal R134a refrigeration cycles for the HVAC deep dive (L1-5, L2-8, L3-4).', '',
        '- Python (standard library only): src/Python/hvac/refcycle.py, written by src/Python/figures/fig_hvac_refcycle.py.  No property formula of the refrigerant.',
        f'- Properties: data/hvac-refcycle-omc/ (Modelica.Media.R134a.R134a_ph of MSL {prov["msl"]}, omc {prov["omc"]}, run on {prov["date"]}, local, not CI), read only here.', ''
    ]), encoding='utf-8')
    return {'l15': l15, 'l28': l28, 'l34': l34, 'omc': prov['omc'], 'msl': prov['msl'], 'date': prov['date']}


# ---- what the pages contain ------------------------------------------------------------------------------------------------------

def all_rows(values=None):
    rows = R.cases()
    l15, l28, l34 = rows_l15(rows), rows_l28(rows), rows_l34(rows)
    return {'l1-5 states': [cells(r) for r in l15['states']], 'l1-5 te': [cells(r) for r in l15['te']], 'l1-5 tc': [cells(r) for r in l15['tc']],
            'l1-5 ladder': [cells(r) for r in l15['ladder']],
            'l2-8 eta': [cells(r) for r in l28['eta']], 'l2-8 sh': [cells(r) for r in l28['sh']], 'l2-8 sc': [cells(r) for r in l28['sc']], 'l2-8 search': [cells(r) for r in l28['search']],
            'l3-4 edges': [cells(r) for r in l34['edges']], 'l3-4 nist': [cells(r) for r in l34['nist']], 'l3-4 isen': [cells(r) for r in l34['isen']]}


def inline(values):
    l15, l28, l34 = values['l15'], values['l28'], values['l34']
    h, st, sp, ref = l15['heats'], l34['stats'], l34['spline'], l34['ref']
    ref_c = l15['ref']
    return {
        'l1-5': [h['q_e'], h['w'], h['q_c'], h['cop_c'], h['cop_h'], h['carnot_c'], h['carnot_h'], h['ratio_c'], h['ratio_h'],
                 f1(ref_c['pe'] / 1000), f1(ref_c['pc'] / 1000), deg(ref_c['T2'])],
        'l2-8': [f2(l28['base']['cop_c'])] + l28['extra'],
        'l3-4': [str(st['n']), str(st['n_bad']), f2(st['max_ds_msl']), f2(st['max_dh'] / 1000), pct(st['max_cop_over']).lstrip('+'),
                 f'{ref["h_l_0"] / 1000:.2f}', f'{ref["s_l_0"]:.1f}', f'{ref["h_l_m40"] / 1000:.2f}', f'{ref["s_l_m40"]:.1f}',
                 f'{sp["dh_l"]:.2f}', f'{sp["dh_v"]:.2f}', str(sp['n']), f'{sp["dT"]:.1e}',
                 f'{max(abs(r[1]) for r in l34["nist_raw"]):.4f}', f'{max(max(abs(r[2]), abs(r[3])) for r in l34["nist_raw"]):.4f}',
                 f'{max(max(abs(r[4]), abs(r[5])) for r in l34["nist_raw"]):.1e}']}


def CLAIMS(values):
    claims = [line for lines in all_rows(values).values() for line in lines]
    for page_claims in inline(values).values():
        claims.extend(page_claims)
    return claims


def page_claims(values):
    rows = all_rows(values)
    by_page = {'l1-5': ['l1-5 states', 'l1-5 te', 'l1-5 tc', 'l1-5 ladder'], 'l2-8': ['l2-8 eta', 'l2-8 sh', 'l2-8 sc', 'l2-8 search'], 'l3-4': ['l3-4 edges', 'l3-4 nist', 'l3-4 isen']}
    nums = inline(values)
    return {k: [line for name in names for line in rows[name]] + nums[k] for k, names in by_page.items()}


if __name__ == '__main__':
    if '--rows' in sys.argv:
        for name, lines in all_rows().items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
        import pprint
        v = {'l15': rows_l15(R.cases()), 'l28': rows_l28(R.cases()), 'l34': rows_l34(R.cases())}
        pprint.pprint(inline(v))
    else:
        target = ROOT / 'data' / TOPIC
        target.mkdir(parents=True, exist_ok=True)
        build(target)
