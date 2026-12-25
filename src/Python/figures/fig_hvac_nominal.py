#!/usr/bin/env python3
"""HVAC deep dive, nominal values and the regularization of zero flow (L2-6, L2-7; S232): tables, figures and the numbers the pages must contain.

Standard library only; src/Python/hvac/nominal.py does the Python side.  The omc results are read from data/hvac-nominal-omc/
(written by src/Modelica/hvac-experiments/nominal/refresh_hvac_nominal.py with omc 1.28.0-dev.beta.2, MSL 4.1.0, Buildings 12.1.2).
This module never calls omc.

    python3 src/Python/figures/fig_hvac_nominal.py --values   # print every value that build() returns
"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nominal as nm  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'hvac-nominal'
CHAPTERS = (
    'book/deep-dive/hvac/l2-6-nominal-values.md',
    'book/deep-dive/hvac/l2-7-flow-regularization.md',
)
OMC = ROOT / 'data/hvac-nominal-omc'

DESCRIPTIONS = (   # (label, m_flow_nominal, dp_nominal, deltaM, sweep case): the same k = 0.01 (kg m)^(1/2) written three ways, and two other widths
    ('1 kg/s・10 kPa', 1.0, 1e4, 0.3, 'm1'),
    ('10 kg/s・1 MPa', 10.0, 1e6, 0.3, 'k_p6'),
    ('0.1 kg/s・100 Pa', 0.1, 100.0, 0.3, 'k_p2'),
    ('1 kg/s・10 kPa, deltaM 0.1', 1.0, 1e4, 0.1, 'd0.1'),
    ('1 kg/s・10 kPa, deltaM 0.01', 1.0, 1e4, 0.01, 'd0.01'),
)
NEWTON_P0 = (1000.0, 500.0, 50.0, 5.0)
NEWTON_WIDTHS = (1.0, 0.3, 0.1, 0.03, 0.01)
FN_NAMES = ('regRoot', 'regSquare', 'regRoot2Sym', 'regRoot2Asym', 'regSquare2Sym', 'regSquare2Asym', 'regRoot2Yd0', 'regStep', 'bldDp', 'bldM')
MIX_TIMES = (0.2, 0.4, 0.6, 0.76, 0.84, 0.92)


def read_csv(name):
    with (OMC / name).open(newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, columns, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def f(x, n=2):
    return f'{x:.{n}f}'


def g(x, n=3):
    return f'{x:.{n}g}'


def sci(x):
    """2 significant digits in scientific form, 'e-07' written as 'e-7'."""
    return f'{x:.1e}'.replace('e-0', 'e-').replace('e+0', 'e+')


def sweep_rows(case):
    return [r for r in read_csv('sweep.csv') if r['case'] == case]


def py_flow(row):
    return nm.flow_at(float(row['dp']), float(row['mNom']), float(row['dpNom']), float(row['deltaM']))


# ---- L2-6 -----------------------------------------------------------------------------------------------------------

def l2_6(out, v):
    v['k_value'] = g(nm.bld_k(1.0, 1e4), 2)
    v['dp_t_03'] = f(nm.bld_dp_turbulent(1.0, 1e4, 0.3), 0)
    v['m_t_03'] = f(nm.bld_m_turbulent(1.0, 0.3), 1)
    for m in (0.1, 1.0, 10.0):
        v[f'scale_{m:g}'] = g(nm.flow_at(5000.0, m, 1e4), 3)
    v['ratio_100'] = g(nm.flow_at(100.0, 1.0, 1e4) / nm.sqrt_law(100.0, 1.0, 1e4), 3)
    # the same resistor (k = 0.01) with three descriptions, and the effect of deltaM
    dps = (10.0, 100.0, 1000.0, 100000.0)
    rows = []
    for dp in dps:
        row = [f'{dp:g}', g(nm.sqrt_law(dp, 1.0, 1e4), 3)]
        for label, m, d, dm, _ in DESCRIPTIONS:
            row.append(g(nm.flow_at(dp, m, d, dm), 3))
        rows.append(row)
        v[f'true_{dp:g}'] = row[1]
        for i, (label, m, d, dm, _) in enumerate(DESCRIPTIONS):
            v[f'desc{i}_{dp:g}'] = row[2 + i]
    write_csv(out / 'scale_descriptions.csv', ['dp_pa', 'true_k_sqrt_dp', *[d[0] for d in DESCRIPTIONS]], rows)
    # the Python function against the omc sweeps
    worst = 0.0
    for label, m, d, dm, case in DESCRIPTIONS:
        for r in sweep_rows(case):
            worst = max(worst, abs(py_flow(r) - float(r['m_flow'])) / m)
    for case in ('m0.1', 'm10', 'fromdp', 'lin_m', 'lin_dp'):
        for r in sweep_rows(case):
            worst = max(worst, abs(py_flow(r) - float(r['m_flow'])) / float(r['mNom']))
    v['sweep_maxdiff'] = sci(worst)
    v['sweep_rows'] = str(sum(len(sweep_rows(c)) for c in ('m0.1', 'm1', 'm10', 'k_p6', 'k_p2', 'd0.1', 'd0.01', 'fromdp', 'lin_m', 'lin_dp')))
    # the size of the regularization
    gap_rows = []
    for dm in (0.3, 0.1, 0.01, 0.001):
        gap, at = nm.reg_gap_max(dm)
        gap_rows.append((f'{dm:g}', f(gap * 100, 3), f(at * 100, 4)))
        v[f'gap_{dm:g}'] = f(gap * 100, 2) if dm >= 0.01 else f(gap * 100, 3)
        v[f'gap_at_{dm:g}'] = f(at * 100, 2) if dm >= 0.1 else f(at * 100, 4)
    write_csv(out / 'regularization_gap.csv', ['deltaM', 'max_flow_gap_percent_of_m_nominal', 'at_dp_percent_of_dp_nominal'], gap_rows)
    for fr in (0.01, 0.03, 0.1, 0.2):
        v[f'excess_{fr:g}'] = g(nm.dp_excess_at_flow(fr), 3)
    # the MSL orifice: classic width 1 Pa against the Reynolds-number width
    orows = read_csv('orifice.csv')
    worst = 0.0
    for r in orows:
        py = nm.orifice_flow(float(r['dp']), float(r['mNom']), float(r['dpNom']), r['case'].startswith('eps'))
        worst = max(worst, abs(py - float(r['m_flow'])) / float(r['mNom']))
    v['orifice_maxdiff'] = sci(worst)
    v['dp_small_classic'] = f(nm.orifice_dp_small(1.0, 1e4, False), 0)
    v['dp_small_eps_large'] = f(nm.orifice_dp_small(1.0, 1e4, True), 0)
    v['dp_small_eps_small'] = f(nm.orifice_dp_small(0.5, 5.0, True), 2)
    for dp in (0.5, 1.0):
        r = nm.orifice_flow(dp, 0.5, 5.0, False) / (0.5 / math.sqrt(5.0) * math.sqrt(dp))
        v[f'orifice_small_classic_{dp:g}'] = g(r, 3)
    v['orifice_large_eps_100'] = g(nm.orifice_flow(100.0, 1.0, 1e4, True) / (1.0 / 100.0 * 10.0), 3)
    v['orifice_large_classic_100'] = g(nm.orifice_flow(100.0, 1.0, 1e4, False) / (1.0 / 100.0 * 10.0), 3)
    # the attribute nominal
    stats = {(r['nominal'], r['setting']): r for r in read_csv('nominal_stats.csv')}
    ser = read_csv('nominal_series.csv')
    exact = [nm.inertia_flow(float(r['time_s'])) for r in ser]
    final = nm.inertia_flow(60.0)
    v['na_final'] = g(final * 1000, 2)
    rows = []
    errs = {}
    for key in ser[0]:
        if key == 'time_s':
            continue
        nom, setting = key.split('|')
        err = max(abs(float(r[key]) - e) for r, e in zip(ser, exact))
        errs[(nom, setting)] = err
        tol = 1e-9 if '1e-9' in setting else 1e-6
        nomval = {'nominal=1': 1.0, 'nominal=1e-3': 1e-3, 'nominal=1e3': 1e3}[nom]
        rows.append((nom, setting, stats[(nom, setting)]['steps'], stats[(nom, setting)]['error_test_failures'], sci(err), f(err / (tol * nomval), 2)))
    write_csv(out / 'nominal_attr_errors.csv', ['nominal', 'setting', 'steps', 'error_test_failures', 'max_abs_error_kg_per_s', 'error_over_tolerance_times_nominal'], rows)
    tags = {'nominal=1': 'n1', 'nominal=1e-3': 'nr', 'nominal=1e3': 'nb'}
    stag = {'default': 'c', 'dassl': 'd', 'default_tol1e-9': 't'}
    ratios = []
    for (nom, setting), err in errs.items():
        tol = 1e-9 if '1e-9' in setting else 1e-6
        nomval = {'nominal=1': 1.0, 'nominal=1e-3': 1e-3, 'nominal=1e3': 1e3}[nom]
        ratios.append(err / (tol * nomval))
        v[f'na_err_{tags[nom]}_{stag[setting]}'] = sci(err)
        v[f'na_steps_{tags[nom]}_{stag[setting]}'] = stats[(nom, setting)]['steps']
        v[f'na_fail_{tags[nom]}_{stag[setting]}'] = stats[(nom, setting)]['error_test_failures']
    v['na_ratio_min'] = g(min(ratios), 1)
    v['na_ratio_max'] = f(max(ratios), 0)
    v['na_big_rel'] = f(errs[('nominal=1e3', 'default')] / final * 100, 0)
    # the HeaterCooler assertion and the allowFlowReversal tables are read from the records in the page text
    far = {r['m_flow']: r for r in read_csv('far_from_nominal.csv')}
    v['far_rc'] = far['0.001']['rc']
    v['far_T_001'] = f(float(far['0.01']['T_out']) - 273.15, 1)
    v['far_T_01'] = f(float(far['0.1']['T_out']) - 273.15, 1)
    # figures
    series = []
    for label, m, d, dm, case in DESCRIPTIONS:
        pts = [r for r in sweep_rows(case) if float(r['dp']) > 0]
        series.append({'name': label.replace('・', ' ').replace('kg/s', 'kg/s,').replace(' ,', ',').replace('1 MPa', '1 MPa'),
                       'x': [math.log10(float(r['dp'])) for r in pts],
                       'y': [float(r['m_flow']) / nm.sqrt_law(float(r['dp']), m, d) for r in pts]})
    for s in series:
        s['name'] = {'1 kg/s, 10 kPa': '(1 kg/s, 10 kPa)'}.get(s['name'], s['name'])
    names = ['m_nom 1 kg/s, dp_nom 10 kPa', 'm_nom 10 kg/s, dp_nom 1 MPa', 'm_nom 0.1 kg/s, dp_nom 100 Pa', 'deltaM 0.1', 'deltaM 0.01']
    for s, n_ in zip(series, names):
        s['name'] = n_
    svgplot.line_chart(out / 'scale_ratio.svg', series,
                       title='Flow of a PressureDrop against the square-root law (omc)',
                       desc='Mass flow rate of Buildings PressureDrop divided by k sqrt(dp), from omc, against log10 of the pressure difference in Pa. The same k = 0.01 is written with three nominal points; the ratio leaves 1 at a different pressure difference for each, and a smaller deltaM moves it to lower pressure differences.',
                       x_label='log10 of pressure difference (Pa)', y_label='flow / (k sqrt(dp))', y_min=0.0, y_max=1.1)
    ts = [float(r['time_s']) for r in ser]
    svgplot.line_chart(out / 'nominal_attr.svg',
                       [{'name': 'exact', 'x': ts, 'y': [e * 1000 for e in exact]},
                        {'name': 'nominal 1e-3', 'x': ts, 'y': [float(r['nominal=1e-3|default']) * 1000 for r in ser]},
                        {'name': 'nominal 1', 'x': ts, 'y': [float(r['nominal=1|default']) * 1000 for r in ser]},
                        {'name': 'nominal 1e3', 'x': ts, 'y': [float(r['nominal=1e3|default']) * 1000 for r in ser]}],
                       title='A flow with inertia and the attribute nominal (omc, tolerance 1e-6)',
                       desc='Mass flow rate in g/s of a flow with inertia that steps from 1 to 2 g/s at 30 s, against time, from the exact solution and from omc 1.28.0-dev with the attribute nominal of the state set to 1e-3, 1 and 1e3 kg/s. The nominal of 1e3 lets the solver accept errors as large as the flow itself.',
                       x_label='time (s)', y_label='mass flow rate (g/s)')


# ---- L2-7 -----------------------------------------------------------------------------------------------------------

def l2_7(out, v):
    # 1. Newton's method on a node between two resistances (identical, k = 0.01), a = b = 0
    raw = nm.raw_flow(0.01)
    path, ok = nm.newton_node(1000.0, 0.0, 0.0, raw, limit=8)
    v['cycle_p0'] = f(path[0], 0)
    v['cycle_p1'] = f(path[1], 0)
    rows = []
    for p0 in NEWTON_P0:
        row = [f'{p0:g}', nm.newton_iterations(p0, 0.0, 0.0, raw)]
        for dm in NEWTON_WIDTHS:
            row.append(nm.newton_iterations(p0, 0.0, 0.0, nm.bld_flow(1.0, 1e4, dm)))
        rows.append(row)
        for j, label in enumerate(('raw', *[f'{dm:g}' for dm in NEWTON_WIDTHS])):
            v[f'newton_{p0:g}_{label}'] = '-' if row[1 + j] is None else str(row[1 + j])
    write_csv(out / 'newton_iterations.csv', ['p0_pa', 'raw', *[f'deltaM_{dm:g}' for dm in NEWTON_WIDTHS]], [[('none' if c is None else c) for c in r] for r in rows])
    v['newton_limit'] = '60'
    path_raw, _ = nm.newton_node(1000.0, 0.0, 0.0, raw, limit=12)
    path_ok, ok_ok = nm.newton_node(500.0, 0.0, 0.0, nm.bld_flow(1.0, 1e4, 0.3), limit=12)
    path_cyc, _ = nm.newton_node(1000.0, 0.0, 0.0, nm.bld_flow(1.0, 1e4, 0.3), limit=12)
    v['newton_ok_first'] = f(path_ok[1], 1)
    v['newton_dp_t_03'] = f(nm.bld_dp_turbulent(1.0, 1e4, 0.3), 0)
    # a nonzero root: a = 1 Pa, b = 0
    v['newton_a1_raw_5'] = str(nm.newton_iterations(5.0, 1.0, 0.0, raw))
    # 2. the regularization: slope at zero, error of regRoot, the transcription check
    v['slope0'] = sci(nm.bld_slope_at_zero(1.0, 1e4, 0.3))
    k3, mt3 = nm.bld_k(1.0, 1e4), nm.bld_m_turbulent(1.0, 0.3)
    v['m_300'] = g(nm.bld_flow_dp(300.0, k3, mt3), 4)
    v['inv_back_300'] = f(nm.bld_dp_flow(nm.bld_flow_dp(300.0, k3, mt3), k3, mt3), 0)
    v['mform_100'] = g(nm.flow_from_m_form(100.0, 1.0, 1e4), 3)
    v['mform_100_ratio'] = f(nm.flow_from_m_form(100.0, 1.0, 1e4) / nm.flow_at(100.0, 1.0, 1e4), 2)
    v['slope_true_at_dp_t'] = sci(nm.bld_flow_slope(900.0 * 1.0000001, 0.01, 0.3))
    v['regroot_gap'] = f((1 - nm.reg_root(0.01, 0.01) / math.sqrt(0.01)) * 100, 1)
    fn = read_csv('functions.csv')
    ref = {
        'regRoot': lambda x: nm.reg_root(x, 0.01), 'regSquare': lambda x: nm.reg_square(x, 0.01),
        'regRoot2Sym': lambda x: nm.reg_root2(x, 0.01, 1, 1), 'regRoot2Asym': lambda x: nm.reg_root2(x, 0.01, 1, 3),
        'regSquare2Sym': lambda x: nm.reg_square2(x, 0.01, 1, 1), 'regSquare2Asym': lambda x: nm.reg_square2(x, 0.01, 1, 3),
        'regRoot2Yd0': lambda x: nm.reg_root2(x, 0.01, 1, 1, True, 5), 'regStep': lambda x: nm.reg_step(x, 1, 3, 0.005),
        'bldDp': lambda x: nm.bld_flow_dp(x, 1, 0.1), 'bldM': lambda x: nm.bld_dp_flow(x, 1, 0.1),
    }
    rows = []
    worst_all = 0.0
    for name in FN_NAMES:
        worst = max(abs(ref[name](float(r['x'])) - float(r[name])) for r in fn)
        worst_all = max(worst_all, worst)
        rows.append((name, sci(worst)))
    write_csv(out / 'functions_check.csv', ['function', 'max_abs_difference_python_vs_omc'], rows)
    v['fn_maxdiff'] = sci(worst_all)
    v['fn_points'] = str(len(fn))
    # MSL regRoot2 against the Buildings polynomial at the same width: value at x = 0.5 x_small
    # 3. mixing near zero flow
    mix = read_csv('mixing.csv')
    labels = ('default', 'th1e-7', 'th1e-3', 'th1e-10')
    tab = {lab: {float(r['time']): (float(r['m_hot']), float(r['T'])) for r in mix if r['label'] == lab} for lab in labels}
    rows = []
    for t in MIX_TIMES:
        t_key = min(tab['default'], key=lambda x: abs(x - t))
        m_hot = tab['default'][t_key][0]
        rows.append([g(m_hot, 2), *[f(tab[lab][t_key][1] - 273.15, 2) for lab in ('default', 'th1e-3', 'th1e-10')]])
        v[f'mix_m_{t:g}'] = g(m_hot, 2)
        for lab, tag in (('default', 'd'), ('th1e-3', 'a'), ('th1e-10', 'b')):
            v[f'mix_T_{t:g}_{tag}'] = f(tab[lab][t_key][1] - 273.15, 2)
    write_csv(out / 'mixing_bias.csv', ['m_hot_kg_s', 'T_default_C', 'T_flowThreshold_1e-3_C', 'T_flowThreshold_1e-10_C'], rows)
    same = max(abs(tab['default'][t][1] - tab['th1e-7'][t][1]) for t in tab['default'])
    v['mix_same_as_1e-7'] = sci(same) if same > 0 else '0'
    v['mix_floor'] = f(tab['default'][1.0][1] - 273.15, 2)
    v['mix_exact'] = f(333.15 - 273.15, 2)
    # 4. flow through zero in a chain with a volume
    zs = {r['label']: r for r in read_csv('zero_flow_stats.csv')}
    for lab, tag in (('bld_d0.3', 'b03'), ('bld_d0.1', 'b01'), ('bld_d0.03', 'b003'), ('bld_d0.01', 'b001'), ('bld_d0.001', 'b0001'), ('msl', 'msl'), ('bld_amp500', 'amp')):
        v[f'zf_steps_{tag}'] = zs[lab]['steps']
        v[f'zf_fail_{tag}'] = zs[lab]['error_test_failures']
        v[f'zf_jac_{tag}'] = zs[lab]['jacobian_evals']
        v[f'zf_Tend_{tag}'] = f(float(zs[lab]['T_end']) - 273.15, 2)
        v[f'zf_Tend3_{tag}'] = f(float(zs[lab]['T_end']) - 273.15, 3)
    v['zf_events'] = str(max(int(r['state_events']) + int(r['time_events']) for r in zs.values()))
    v['zf_mmax'] = f(float(zs['bld_d0.3']['m_max']), 3)
    narrow = [float(zs[lab]['T_end']) for lab in ('bld_d0.1', 'bld_d0.03', 'bld_d0.01', 'bld_d0.001')]
    v['zf_narrow_spread'] = f(max(narrow) - min(narrow), 3)
    v['zf_wide_diff'] = f(max(narrow) - float(zs['bld_d0.3']['T_end']), 3)
    # 5. allowFlowReversal = false
    rev = {r['label']: r for r in read_csv('reverse.csv')}
    v['rev_bare_T_rev'] = f(float(rev['bare_rev']['T_at_m_min']) - 273.15, 2)
    v['rev_bare_T_norev'] = f(float(rev['bare_norev']['T_at_m_min']) - 273.15, 2)
    v['rev_bare_m'] = f(float(rev['bare_norev']['m_min']), 3)
    v['rev_bare_time'] = f(float(rev['bare_norev']['first_message'].split(':')[0].replace('t=', '')), 2)
    v['rev_vol_time'] = f(float(rev['vol_bld_norev']['last_time']), 0)
    v['rev_msl_time'] = f(float(rev['vol_msl_norev']['last_time']), 0)
    v['rev_rc'] = rev['vol_bld_norev']['rc']
    # figures
    n_raw = list(range(len(path_raw)))
    svgplot.line_chart(out / 'newton_paths.svg',
                       [{'name': 'no regularization, p0 1000 Pa', 'x': n_raw, 'y': path_raw},
                        {'name': 'deltaM 0.3, p0 1000 Pa', 'x': list(range(len(path_cyc))), 'y': path_cyc},
                        {'name': 'deltaM 0.3, p0 500 Pa', 'x': list(range(len(path_ok))), 'y': path_ok}],
                       title='Newton iterates of the node pressure when the flow is zero',
                       desc='Node pressure in Pa at each Newton iteration for a node between two identical resistances with both boundary pressures equal. Without regularization the iterate flips between plus and minus 1000 Pa forever. With deltaM 0.3 the width is 900 Pa; started at 500 Pa the iteration reaches zero in five steps, started at 1000 Pa it still flips.',
                       x_label='iteration', y_label='node pressure (Pa)')
    lab_names = {'default': 'omc default flowThreshold', 'th1e-3': 'flowThreshold 1e-3', 'th1e-10': 'flowThreshold 1e-10'}
    series = []
    for lab in ('default', 'th1e-3', 'th1e-10'):
        pts = sorted(tab[lab].values(), key=lambda p: -p[0])
        series.append({'name': lab_names[lab], 'x': [math.log10(p[0]) for p in pts], 'y': [p[1] - 273.15 for p in pts]})
    svgplot.line_chart(out / 'mixing_floor.svg', series,
                       title='Mixed temperature as two inflows shrink to zero (omc)',
                       desc='Temperature read from inStream of a connection set that mixes 80 C and 20 C water in the ratio 2 to 1, against log10 of the hot flow in kg/s. The exact mixture is 60 C. With the default omc setting the reading starts to fall below 60 C near 1e-4 kg/s and ends at 35 C; a larger flowThreshold moves the fall to larger flows and a smaller one to smaller flows.',
                       x_label='log10 of hot flow (kg/s)', y_label='temperature (C)', y_min=30.0, y_max=62.0)


def build(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    values = {}
    l2_6(out, values)
    l2_7(out, values)
    return values


CLAIM_KEYS = (
    'dp_t_03', 'ratio_100', 'scale_0.1', 'scale_1', 'scale_10', 'desc0_100', 'desc1_100', 'desc0_10', 'desc1_10', 'desc1_1000',
    'gap_0.3', 'gap_at_0.3', 'gap_0.1', 'gap_0.01', 'gap_0.001', 'na_steps_n1_c', 'na_steps_nr_c', 'na_steps_nb_c', 'na_steps_nb_d',
    'na_steps_nb_t', 'na_fail_n1_c', 'na_fail_nr_c', 'na_err_n1_c', 'na_err_nr_c', 'na_err_nb_c', 'na_err_nb_d', 'na_big_rel',
    'na_ratio_min', 'na_ratio_max', 'far_T_001', 'far_T_01', 'dp_small_eps_large', 'orifice_large_eps_100', 'orifice_small_classic_0.5',
    'sweep_maxdiff', 'sweep_rows', 'orifice_maxdiff', 'fn_maxdiff', 'newton_ok_first', 'slope0', 'm_300', 'inv_back_300', 'mform_100', 'mform_100_ratio', 'slope_true_at_dp_t', 'excess_0.01',
    'excess_0.03', 'excess_0.1', 'excess_0.2', 'mix_T_0.2_a', 'mix_T_0.6_d', 'mix_T_0.76_d', 'mix_T_0.84_d', 'mix_T_0.84_b',
    'mix_T_0.92_b', 'zf_steps_b03', 'zf_steps_b01', 'zf_steps_b001', 'zf_steps_b0001', 'zf_steps_msl', 'zf_fail_b03', 'zf_fail_b01',
    'zf_fail_b001', 'zf_fail_b0001', 'zf_fail_msl', 'zf_Tend3_b03', 'zf_Tend3_b01', 'zf_Tend3_b001', 'zf_Tend3_msl', 'zf_wide_diff',
    'zf_narrow_spread', 'zf_mmax', 'rev_bare_T_rev', 'rev_bare_T_norev', 'rev_bare_time',
)
SIGNED_KEYS = ()


def CLAIMS(values):
    return [values[k] for k in CLAIM_KEYS] + ['+' + values[k] for k in SIGNED_KEYS]


if __name__ == '__main__':
    if '--values' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for key, val in build(tmp).items():
                print(key, val)
    else:
        svgplot.main(build, TOPIC)
