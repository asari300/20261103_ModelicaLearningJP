#!/usr/bin/env python3
"""HVAC deep dive, heat exchanger (S217): L1-3 design equations and L2-2 epsilon-NTU with part load.

The computations are in src/Python/hvac/hx.py (standard library only).  The omc results of Buildings.Fluid.HeatExchangers.DryCoilEffectivenessNTU
are the CSV in data/hvac-hx-omc/ written by src/Modelica/hvac-experiments/hx/refresh_hvac_hx.py; this module never calls omc, it reads them
and compares them with the Python values.  build() writes data/hvac-hx/ (CSV, SVG, README.md) and returns the table rows that the pages
contain verbatim.

    python3 src/Python/figures/fig_hvac_hx.py --rows      # print the table rows of the pages
"""
import csv
import json
import math
import shutil
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import hx  # noqa: E402

TOPIC = 'hvac-hx'
OMC = ROOT / 'data/hvac-hx-omc'
CHAPTERS = ('book/deep-dive/hvac/l1-3-heat-exchanger.md', 'book/deep-dive/hvac/l2-2-effectiveness-ntu.md')

# L1-3 main case: hot water 80 C and cold water 20 C, 0.50 and 0.40 kg/s (cp = 4180 J/(kg K)), UA = 2500 W/K
CP = 4180.0
C_H, C_C, UA, T_HI, T_CI = 0.50 * CP, 0.40 * CP, 2500.0, 353.15, 293.15
UA_SWEEP = (250.0, 500.0, 1000.0, 2500.0, 5000.0, 10000.0, 40000.0)
CELLS = (1, 2, 4, 8, 16, 32, 64, 128, 256)
FRACTIONS = (1.0, 0.75, 0.5, 0.25, 0.1)
# L2-2 coil: water 353.15 K, air 283.15 K, nominal water 0.25 kg/s, nominal effectiveness 0.6; air 0.8 and 1.2 kg/s
T_W, T_A, M_W, EPS_NOM = 353.15, 283.15, 0.25, 0.6
AIR = {'a': 0.8, 'b': 1.2}
R_SCAN = (0.1, hx.R_NOMINAL, 3.0)


def c(t):
    return t - 273.15


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def g(x, digits=4):
    return f'{x:.{digits}g}'


# --- L1-3 -----------------------------------------------------------------------------------------------------

def main_case():
    out = {}
    for flow in ('counter', 'parallel'):
        r = hx.exchanger(flow, UA, C_H, C_C, T_HI, T_CI)
        d1, d2 = hx.end_differences(flow, T_HI, T_CI, r['t_hot_out'], r['t_cold_out'])
        r.update(d1=d1, d2=d2, lmtd=hx.lmtd(d1, d2), amtd=hx.amtd(d1, d2))
        out[flow] = r
    return out


def lmtd_solve_rows():
    rows = []
    for ua in (500.0, 1000.0, 2500.0, 5000.0, 10000.0):
        for flow in ('counter', 'parallel'):
            qb, steps = hx.q_from_lmtd(flow, ua, C_H, C_C, T_HI, T_CI)
            qe = hx.exchanger(flow, ua, C_H, C_C, T_HI, T_CI)['q']
            qf, fsteps, why = hx.q_fixed_point(flow, ua, C_H, C_C, T_HI, T_CI)
            slope = fixed_point_slope(flow, ua, qb)
            rows.append({'ua': ua, 'flow': flow, 'q_bisect': qb, 'steps': steps, 'q_eps_ntu': qe, 'rel_diff': qb / qe - 1.0, 'fp_q': qf, 'fp_steps': fsteps,
                         'fp_why': why, 'slope': slope})
    return rows


def fixed_point_slope(flow, ua, q, h=1e-3):
    """|d(UA*LMTD(Q))/dQ| at the solution, central difference."""
    def gmap(x):
        t_hot_out = T_HI - x / C_H
        d1, d2 = hx.end_differences(flow, T_HI, T_CI, t_hot_out, T_CI + x / C_C)
        return ua * hx.lmtd(d1, d2)
    return abs((gmap(q + h) - gmap(q - h)) / (2 * h))


def equal_rows():
    rows = []
    for delta in (1e-2, 1e-6, 1e-10, 1e-13, 1e-15, 0.0):
        d1, d2 = 10.0, 10.0 * (1.0 + delta)
        ref = hx.lmtd_reference(d1, d2)
        try:
            naive = hx.lmtd_naive(d1, d2)
            err = abs(naive / ref - 1.0)
        except ZeroDivisionError:
            naive, err = None, None
        rows.append({'delta': delta, 'ref': ref, 'naive': naive, 'naive_err': err, 'stable_err': abs(hx.lmtd(d1, d2) / ref - 1.0)})
    return rows


def amtd_rows():
    return [{'ratio': r, 'amtd_over_lmtd': hx.amtd(r, 1.0) / hx.lmtd(r, 1.0) - 1.0} for r in (1.1, 1.5, 2.0, 5.0, 10.0)]


def sweep_rows():
    rows = []
    for ua in UA_SWEEP:
        qc = hx.exchanger('counter', ua, C_H, C_C, T_HI, T_CI)['q']
        qp = hx.exchanger('parallel', ua, C_H, C_C, T_HI, T_CI)['q']
        q0c = hx.exchanger('counter', ua, math.inf, C_C, T_HI, T_CI)['q']
        q0p = hx.exchanger('parallel', ua, math.inf, C_C, T_HI, T_CI)['q']
        rows.append({'ua': ua, 'counter': qc, 'parallel': qp, 'ratio': qc / qp, 'cr0_counter': q0c, 'cr0_parallel': q0p})
    return rows


# --- L2-2 -----------------------------------------------------------------------------------------------------

def eps_rows():
    rows = []
    for ntu in (0.5, 1.0, 2.0, 5.0, 10.0):
        row = {'ntu': ntu}
        for cr in (0.0, 0.5, 0.8, 1.0):
            row[f'counter_{cr}'] = hx.eps_counter(ntu, cr)
            row[f'parallel_{cr}'] = hx.eps_parallel(ntu, cr)
        rows.append(row)
    return rows


def cr_one_rows():
    rows = []
    for cr in (0.9, 0.99, 1.0 - 1e-6, 1.0 - 1e-12, 1.0 - 1e-15):
        rows.append({'cr': cr, 'stable': hx.eps_counter(1.5, cr), 'naive': hx.eps_counter_naive(1.5, cr), 'limit': 1.5 / 2.5})
    return rows


def cell_rows():
    ref = {f: hx.exchanger(f, UA, C_H, C_C, T_HI, T_CI)['q'] for f in ('counter', 'parallel')}
    rows = []
    prev = {}
    for n in CELLS:
        row = {'n': n}
        for flow in ('counter', 'parallel'):
            q = hx.discretized_q(flow, n, UA, C_H, C_C, T_HI, T_CI)
            err = (q - ref[flow]) / ref[flow]
            row[flow] = q
            row[f'{flow}_err'] = err
            row[f'{flow}_order'] = math.log2(prev[flow] / abs(err)) if flow in prev else None
            prev[flow] = abs(err)
        rows.append(row)
    return rows


def cr_cells_rows():
    """Order of the N-cell error for other capacity ratios, N = 32 -> 64 -> 128 (counter flow)."""
    rows = []
    for label, ch, cc in (('Cr = 0.8', C_H, C_C), ('Cr = 1', C_C, C_C), ('Cr = 0 (hot side fixed)', math.inf, C_C), ('Cr = 0.5', 3344.0, C_C)):
        exact = hx.exchanger('counter', UA, ch, cc, T_HI, T_CI)['q']
        errs = []
        for n in (32, 64, 128):
            q = hx.discretized_q('counter', n, UA, ch, cc, T_HI, T_CI)
            errs.append(abs(q - exact) / exact)
        rows.append({'label': label, 'err32': errs[0], 'order_32_64': math.log2(errs[0] / errs[1]), 'order_64_128': math.log2(errs[1] / errs[2])})
    return rows


def part_load_rows():
    rows = []
    for key, m_a in AIR.items():
        nom = hx.coil_nominal(EPS_NOM, T_W, T_A, M_W, m_a)
        q1 = hx.coil_duty(nom, 1.0, T_W, T_A, True)[0]
        for f in FRACTIONS:
            qv, ev, uav, _ = hx.coil_duty(nom, f, T_W, T_A, True)
            qc, ec, uac, _ = hx.coil_duty(nom, f, T_W, T_A, False)
            rows.append({'air': key, 'f': f, 'q_var': qv, 'q_const': qc, 'frac_var': qv / q1, 'frac_const': qc / q1, 'eps_var': ev, 'eps_const': ec, 'ua_var': uav})
    return rows


def share_rows():
    """Water-side share of the nominal resistance and the duty fraction at f = 0.5 (air 0.8 kg/s, UA following the flow)."""
    rows = []
    for r in R_SCAN:
        nom = hx.coil_nominal(EPS_NOM, T_W, T_A, M_W, AIR['a'], r=r)
        q1 = hx.coil_duty(nom, 1.0, T_W, T_A, True)[0]
        # coil_ua uses nom['ha_w'], nom['ha_a'] built with this r
        q_half = hx.coil_duty(nom, 0.5, T_W, T_A, True)[0]
        q_half_const = hx.coil_duty(nom, 0.5, T_W, T_A, False)[0]
        rows.append({'r': r, 'water_share': r / (r + 1.0), 'frac_var': q_half / q1, 'frac_const': q_half_const / q1})
    return rows


def read_omc():
    path = OMC / 'part_load.csv'
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def omc_compare():
    """Python against omc, for every omc row: (case, t, f, q_py, q_omc, rel_q, eps diff, ua rel diff)."""
    rows = []
    noms = {k: hx.coil_nominal(EPS_NOM, T_W, T_A, M_W, m) for k, m in AIR.items()}
    for r in read_omc():
        case = r['case']
        key, mode = case.split('_')
        f = float(r['m_w_kg_per_s']) / M_W
        q, e, ua, _ = hx.coil_duty(noms[key], f, T_W, T_A, mode == 'dep')
        qo, eo, uo = float(r['q_w']), float(r['eps']), float(r['ua_w_per_k'])
        rows.append({'case': case, 't': float(r['t_s']), 'f': f, 'q_py': q, 'q_omc': qo, 'rel_q': qo / q - 1.0, 'eps_py': e, 'eps_omc': eo,
                     'eps_diff': eo - e, 'ua_py': ua, 'ua_omc': uo, 'rel_ua': uo / ua - 1.0, 'z': min(noms[key]['c_w'] * f, noms[key]['c_a']) / max(noms[key]['c_w'] * f, noms[key]['c_a'])})
    return rows


# --- table rows of the pages ----------------------------------------------------------------------------------

def rows_l13(d):
    main, rows = d['main'], {}
    rows['main'] = []
    for flow, ja in (('counter', '向流'), ('parallel', '並流')):
        r = main[flow]
        rows['main'].append(f"| {ja} | {g(r['eps'])} | {g(r['q'] / 1000)} | {g(c(r['t_hot_out']), 4)} | {g(c(r['t_cold_out']), 4)} | {g(r['d1'], 4)} | {g(r['d2'], 4)} | {g(r['lmtd'], 4)} |")
    rows['sweep'] = [f"| {int(r['ua'])} | {g(r['counter'] / 1000, 4)} | {g(r['parallel'] / 1000, 4)} | {g(r['ratio'], 4)} | {g(r['cr0_counter'] / 1000, 4)} | {g(r['cr0_parallel'] / 1000, 4)} |"
                     for r in d['sweep']]
    rows['solve'] = []
    for r in d['solve']:
        if r['flow'] != 'counter':
            continue
        fp = f"{g(r['fp_q'] / 1000, 4)} kW（{r['fp_steps']} 回）" if r['fp_q'] is not None else f"失敗（{r['fp_steps']} 回目に温度差が 0 以下）"
        rows['solve'].append(f"| {int(r['ua'])} | {r['steps']} | {g(r['q_bisect'] / 1000, 5)} | {fp} | {g(r['slope'], 3)} |")
    rows['equal'] = []
    for r in d['equal']:
        naive = '0 で割る（ZeroDivisionError）' if r['naive'] is None else f"{g(r['naive_err'], 2)}"
        rows['equal'].append(f"| {'0' if r['delta'] == 0 else format(r['delta'], '.0e').replace('e-0', 'e-')} | {naive} | {g(r['stable_err'], 2)} |")
    rows['amtd'] = [f"| {g(r['ratio'], 3)} | {g(100 * r['amtd_over_lmtd'], 3)} |" for r in d['amtd']]
    return rows


def rows_l22(d):
    rows = {}
    rows['eps'] = []
    for r in d['eps']:
        rows['eps'].append(f"| {g(r['ntu'], 3)} | {g(r['counter_0.0'], 4)} | {g(r['counter_0.5'], 4)} | {g(r['counter_0.8'], 4)} | {g(r['counter_1.0'], 4)} | {g(r['parallel_0.5'], 4)} | {g(r['parallel_0.8'], 4)} | {g(r['parallel_1.0'], 4)} |")
    rows['cr1'] = [f"| {format(1.0 - r['cr'], '.0e').replace('e-0', 'e-')} | {g(r['stable'], 6)} | {g(r['naive'], 6)} |" for r in d['cr1']]
    rows['cells'] = []
    for r in d['cells']:
        oc = '（基準なし）' if r['counter_order'] is None else g(r['counter_order'], 3)
        op = '（基準なし）' if r['parallel_order'] is None else g(r['parallel_order'], 3)
        rows['cells'].append(f"| {r['n']} | {g(100 * r['counter_err'], 3)} | {oc} | {g(100 * r['parallel_err'], 3)} | {op} |")
    rows['crcells'] = [f"| {r['label']} | {g(100 * r['err32'], 3)} | {g(r['order_32_64'], 3)} | {g(r['order_64_128'], 3)} |" for r in d['crcells']]
    rows['part'] = []
    omc = {(r['case'], round(r['f'], 6)): r for r in d['omc']}
    for r in d['part']:
        if r['air'] != 'a':
            continue
        o = omc[('a_dep', round(r['f'], 6))]
        rows['part'].append(f"| {g(100 * r['f'], 3)} | {g(100 * r['frac_const'], 3)} | {g(100 * r['frac_var'], 3)} | {g(r['eps_var'], 3)} | {g(o['q_omc'] / 1000, 5)} | {g(r['q_var'] / 1000, 5)} |")
    rows['part_b'] = []
    for r in d['part']:
        if r['air'] != 'b':
            continue
        rows['part_b'].append(f"| {g(100 * r['f'], 3)} | {g(100 * r['frac_const'], 3)} | {g(100 * r['frac_var'], 3)} | {g(r['eps_var'], 3)} |")
    rows['share'] = [f"| {g(r['r'], 3)} | {g(100 * r['water_share'], 3)} | {g(100 * r['frac_const'], 3)} | {g(100 * r['frac_var'], 3)} |" for r in d['share']]
    rows['omc'] = []
    for case in ('a_dep', 'a_const', 'b_dep', 'b_const'):
        sel = [r for r in d['omc'] if r['case'] == case]
        worst = max(sel, key=lambda r: abs(r['rel_q']))
        rows['omc'].append(f"| {case} | {g(100 * max(abs(r['rel_q']) for r in sel), 3)} | {g(worst['f'], 3)} | {g(worst['z'], 3)} | {g(max(abs(r['rel_ua']) for r in sel), 2)} |")
    return rows


def data():
    return {'main': main_case(), 'sweep': sweep_rows(), 'solve': lmtd_solve_rows(), 'equal': equal_rows(), 'amtd': amtd_rows(), 'eps': eps_rows(), 'cr1': cr_one_rows(),
            'cells': cell_rows(), 'crcells': cr_cells_rows(), 'part': part_load_rows(), 'share': share_rows(), 'omc': omc_compare()}


# --- figures --------------------------------------------------------------------------------------------------

def figures(out, d):
    prof = {f: hx.profile(f, UA, C_H, C_C, T_HI, T_CI, 41) for f in ('counter', 'parallel')}
    series = [
        {'name': 'counter: hot', 'x': [p[0] for p in prof['counter']], 'y': [c(p[1]) for p in prof['counter']], 'color': '#c1121f', 'dash': ''},
        {'name': 'counter: cold', 'x': [p[0] for p in prof['counter']], 'y': [c(p[2]) for p in prof['counter']], 'color': '#1f6fb2', 'dash': ''},
        {'name': 'parallel: hot', 'x': [p[0] for p in prof['parallel']], 'y': [c(p[1]) for p in prof['parallel']], 'color': '#c1121f', 'dash': '7 4'},
        {'name': 'parallel: cold', 'x': [p[0] for p in prof['parallel']], 'y': [c(p[2]) for p in prof['parallel']], 'color': '#1f6fb2', 'dash': '7 4'}]
    svgplot.line_chart(out / 'l13_profile.svg', series, title='Temperature along the exchanger, counter and parallel flow',
                       desc='Hot and cold water temperature against the position along the heat transfer area for counter flow (solid) and parallel flow (dashed), same UA and inlets.',
                       x_label='position along the area (0 = hot inlet)', y_label='temperature (C)')
    uas = [250.0 * k for k in range(1, 41)]
    qc = [hx.exchanger('counter', u, C_H, C_C, T_HI, T_CI)['q'] / 1000 for u in uas]
    qp = [hx.exchanger('parallel', u, C_H, C_C, T_HI, T_CI)['q'] / 1000 for u in uas]
    qmax = min(C_H, C_C) * (T_HI - T_CI) / 1000
    svgplot.line_chart(out / 'l13_q_ua.svg', [{'name': 'counter', 'x': uas, 'y': qc}, {'name': 'parallel', 'x': uas, 'y': qp, 'color': '#c1121f', 'dash': '7 4'}],
                       title='Heat duty against UA, counter and parallel flow', desc='Heat duty in kW against UA in W/K for counter and parallel flow, Cr = 0.8; the horizontal line is Qmax.',
                       x_label='UA (W/K)', y_label='heat duty (kW)', hlines=[(qmax, 'Qmax', '2 3')], y_min=0.0, y_max=110.0)
    fs = [0.05 * k for k in range(2, 21)]
    nom = hx.coil_nominal(EPS_NOM, T_W, T_A, M_W, AIR['a'])
    q1 = hx.coil_duty(nom, 1.0, T_W, T_A, True)[0]
    q1c = hx.coil_duty(nom, 1.0, T_W, T_A, False)[0]
    svgplot.line_chart(out / 'l22_part_load.svg', [
        {'name': 'proportional to flow', 'x': fs, 'y': [100 * f for f in fs], 'color': '#8a5a44', 'dash': '2 3'},
        {'name': 'UA constant', 'x': fs, 'y': [100 * hx.coil_duty(nom, f, T_W, T_A, False)[0] / q1c for f in fs], 'color': '#1f6fb2', 'dash': ''},
        {'name': 'UA follows flow', 'x': fs, 'y': [100 * hx.coil_duty(nom, f, T_W, T_A, True)[0] / q1 for f in fs], 'color': '#c1121f', 'dash': '7 4'}],
        title='Heat duty of a coil against the water flow', desc='Heat duty as a percentage of the design value against the water flow fraction, for UA constant and UA following the flow (Buildings 12.1.2 exponents); air 0.8 kg/s.',
        x_label='water flow / design flow', y_label='heat duty / design duty (%)', y_min=0.0, y_max=105.0)
    svgplot.line_chart(out / 'l22_cells.svg', [
        {'name': 'counter', 'x': [math.log2(r['n']) for r in d['cells']], 'y': [math.log10(abs(r['counter_err'])) for r in d['cells']]},
        {'name': 'parallel', 'x': [math.log2(r['n']) for r in d['cells']], 'y': [math.log10(abs(r['parallel_err'])) for r in d['cells']], 'color': '#c1121f', 'dash': '7 4'}],
        title='Error of the N-cell model against N', desc='log10 of the relative error of the heat duty of the N-cell model against log2 of N, counter and parallel flow, UA = 2500 W/K.',
        x_label='log2 of the number of cells N', y_label='log10 of relative error')


def check(d):
    """Things the pages say; build() raises when one is false."""
    errors = []
    m = d['main']
    for flow in ('counter', 'parallel'):
        r = m[flow]
        if abs(r['q'] - hx.exchanger(flow, UA, C_H, C_C, T_HI, T_CI)['q']) > 0 or abs(UA * r['lmtd'] / r['q'] - 1.0) > 1e-12:
            errors.append(f'{flow}: UA*LMTD differs from the epsilon-NTU duty')
        if abs(r['q'] - C_H * (T_HI - r['t_hot_out'])) > 1e-6 or abs(r['q'] - C_C * (r['t_cold_out'] - T_CI)) > 1e-6:
            errors.append(f'{flow}: energy balance')
    if not m['counter']['t_cold_out'] > m['counter']['t_hot_out']:
        errors.append('counter flow outlets should cross')
    if not m['parallel']['t_cold_out'] < m['parallel']['t_hot_out']:
        errors.append('parallel flow outlets should not cross')
    for r in d['solve']:
        if abs(r['rel_diff']) > 1e-11:
            errors.append(f"bisection on LMTD differs from epsilon-NTU at UA={r['ua']} {r['flow']}: {r['rel_diff']}")
    for r in d['sweep']:
        if r['cr0_counter'] != r['cr0_parallel']:
            errors.append('Cr = 0: counter and parallel must agree')
    n1 = d['cells'][0]
    if abs(n1['counter'] - n1['parallel']) > 1e-6:
        errors.append('one cell: counter and parallel must give the same duty')
    for r in d['cells'][4:]:
        for flow in ('counter', 'parallel'):
            if not 0.9 < r[f'{flow}_order'] < 1.1:
                errors.append(f"N-cell order {flow} N={r['n']}: {r[f'{flow}_order']}")
    return errors


def build(out):
    out = Path(out)
    d = data()
    errors = check(d)
    if errors:
        raise AssertionError('; '.join(errors))
    prov = json.loads((OMC / 'provenance.json').read_text(encoding='utf-8'))
    figures(out, d)
    m = d['main']
    write_csv(out / 'l13_main.csv', ('flow', 'eps', 'q_w', 't_hot_out_k', 't_cold_out_k', 'd1_k', 'd2_k', 'lmtd_k', 'amtd_k'),
              [(f, repr(r['eps']), repr(r['q']), repr(r['t_hot_out']), repr(r['t_cold_out']), repr(r['d1']), repr(r['d2']), repr(r['lmtd']), repr(r['amtd'])) for f, r in m.items()])
    write_csv(out / 'l13_ua_sweep.csv', ('ua_w_per_k', 'q_counter_w', 'q_parallel_w', 'ratio', 'q_cr0_counter_w', 'q_cr0_parallel_w'),
              [(r['ua'], repr(r['counter']), repr(r['parallel']), repr(r['ratio']), repr(r['cr0_counter']), repr(r['cr0_parallel'])) for r in d['sweep']])
    write_csv(out / 'l13_lmtd_solve.csv', ('ua_w_per_k', 'flow', 'bisection_steps', 'q_bisection_w', 'q_eps_ntu_w', 'rel_diff', 'fixed_point_q_w', 'fixed_point_steps', 'fixed_point_result', 'fixed_point_slope'),
              [(r['ua'], r['flow'], r['steps'], repr(r['q_bisect']), repr(r['q_eps_ntu']), repr(r['rel_diff']), '' if r['fp_q'] is None else repr(r['fp_q']), r['fp_steps'], r['fp_why'], repr(r['slope'])) for r in d['solve']])
    write_csv(out / 'l13_equal_limit.csv', ('delta', 'reference', 'naive', 'naive_rel_err', 'log1p_rel_err'),
              [(repr(r['delta']), repr(r['ref']), '' if r['naive'] is None else repr(r['naive']), '' if r['naive_err'] is None else repr(r['naive_err']), repr(r['stable_err'])) for r in d['equal']])
    write_csv(out / 'l13_amtd.csv', ('end_difference_ratio', 'amtd_over_lmtd_minus_1'), [(r['ratio'], repr(r['amtd_over_lmtd'])) for r in d['amtd']])
    write_csv(out / 'l22_eps_ntu.csv', ('ntu', 'counter_cr0', 'counter_cr0.5', 'counter_cr0.8', 'counter_cr1', 'parallel_cr0.5', 'parallel_cr0.8', 'parallel_cr1'),
              [(r['ntu'], *[repr(r[k]) for k in ('counter_0.0', 'counter_0.5', 'counter_0.8', 'counter_1.0', 'parallel_0.5', 'parallel_0.8', 'parallel_1.0')]) for r in d['eps']])
    write_csv(out / 'l22_cr1.csv', ('cr', 'eps_stable', 'eps_textbook', 'limit_ntu_over_1_plus_ntu'), [(repr(r['cr']), repr(r['stable']), repr(r['naive']), repr(r['limit'])) for r in d['cr1']])
    write_csv(out / 'l22_cells.csv', ('n_cells', 'q_counter_w', 'err_counter', 'order_counter', 'q_parallel_w', 'err_parallel', 'order_parallel'),
              [(r['n'], repr(r['counter']), repr(r['counter_err']), '' if r['counter_order'] is None else repr(r['counter_order']), repr(r['parallel']), repr(r['parallel_err']),
                '' if r['parallel_order'] is None else repr(r['parallel_order'])) for r in d['cells']])
    write_csv(out / 'l22_cells_cr.csv', ('case', 'err_n32', 'order_32_64', 'order_64_128'), [(r['label'], repr(r['err32']), repr(r['order_32_64']), repr(r['order_64_128'])) for r in d['crcells']])
    write_csv(out / 'l22_part_load.csv', ('air', 'water_flow_fraction', 'q_ua_const_w', 'q_ua_follows_w', 'fraction_const', 'fraction_follows', 'eps_const', 'eps_follows', 'ua_follows_w_per_k'),
              [(r['air'], r['f'], repr(r['q_const']), repr(r['q_var']), repr(r['frac_const']), repr(r['frac_var']), repr(r['eps_const']), repr(r['eps_var']), repr(r['ua_var'])) for r in d['part']])
    write_csv(out / 'l22_water_share.csv', ('r_nominal', 'water_side_resistance_share', 'fraction_const_at_half', 'fraction_follows_at_half'),
              [(repr(r['r']), repr(r['water_share']), repr(r['frac_const']), repr(r['frac_var'])) for r in d['share']])
    write_csv(out / 'l22_omc_vs_python.csv', ('case', 't_s', 'water_flow_fraction', 'z', 'q_python_w', 'q_omc_w', 'rel_q', 'eps_python', 'eps_omc', 'ua_python', 'ua_omc', 'rel_ua'),
              [(r['case'], r['t'], repr(r['f']), repr(r['z']), repr(r['q_py']), repr(r['q_omc']), repr(r['rel_q']), repr(r['eps_py']), repr(r['eps_omc']), repr(r['ua_py']), repr(r['ua_omc']), repr(r['rel_ua'])) for r in d['omc']])
    (out / 'README.md').write_text('\n'.join([
        '# data/hvac-hx', '',
        'Heat exchanger experiments of the hvac deep dive (L1-3 and L2-2), standard library only (src/Python/hvac/hx.py), written by src/Python/figures/fig_hvac_hx.py.', '',
        f'- omc results (data/hvac-hx-omc/): omc {prov["omc"]}, Buildings {prov["buildings"]}, Modelica {prov["modelica"]}, run on {prov["date"]} (local, not CI; not run in omc 1.27.2).',
        '- This module never calls omc; l22_omc_vs_python.csv compares the committed omc CSV with the Python values.',
        '- build() stops when the epsilon-NTU duty differs from UA*LMTD, the energy balance fails, Cr = 0 counter and parallel differ, or the N-cell order leaves 0.9-1.1.', ''
    ]), encoding='utf-8')
    return {'rows': {**rows_l13(d), **rows_l22(d)}, 'data': d, 'omc_version': prov['omc'], 'buildings': prov['buildings']}


def CLAIMS(values):
    return [line for lines in values['rows'].values() for line in lines]


if __name__ == '__main__':
    if '--rows' in sys.argv:
        d = data()
        for name, lines in {**rows_l13(d), **rows_l22(d)}.items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
    else:
        (ROOT / 'data' / TOPIC).mkdir(parents=True, exist_ok=True)
        build(ROOT / 'data' / TOPIC)
