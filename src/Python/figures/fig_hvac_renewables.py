#!/usr/bin/env python3
"""HVAC deep dive, ground heat and solar thermal (L3-10) and radiator, PV, battery (L3-11), S237: tables, figures and the numbers the pages must contain.

Standard library only; src/Python/hvac/renewables.py does the physics.  The omc results are read from data/hvac-renewables-omc/ (written by
src/Modelica/hvac-experiments/renewables/refresh_hvac_renewables.py with omc 1.28.0-dev.beta.2, Buildings 12.1.2, Modelica 4.1.0; 1.27.2 not run).  This module
never calls omc.  Soil, collector record, radiator, PV array, battery and loads are assumptions or shipped records, not measurements of a real machine.

    python3 src/Python/figures/fig_hvac_renewables.py --values   # print every value that build() returns
"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import renewables as RN  # noqa: E402
import solar as SO  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'hvac-renewables'
CHAPTERS = (
    'book/deep-dive/hvac/l3-10-ground-solar-thermal.md',
    'book/deep-dive/hvac/l3-11-terminals-pv-battery.md',
)
OMC = ROOT / 'data/hvac-renewables-omc'
DAY = 86400.0
Q_PER_M = 30.0              # W/m, 3000 W in a 100 m borehole


def read_rows(name):
    with (OMC / name).open(newline='') as f:
        return list(csv.DictReader(f))


def series(name, col):
    return [(float(r['time_s']), float(r[col])) for r in read_rows(name)]


def write_csv(path, columns, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def f(x, n=2):
    return f'{x:.{n}f}'


def pct(x, n=1):
    return f'{100.0 * x:.{n}f}'


def at(rows, t):
    for tt, y in rows:
        if abs(tt - t) < 1e-6:
            return y
    raise KeyError(t)


# --- L3-10: ground ---------------------------------------------------------------------------------------------------

def ground(out, v):
    short, long_ = series('g1_short.csv', 'dT_wall_K'), series('g1_k25.csv', 'dT_wall_K')
    v['alpha_e6'] = f(RN.alpha() * 1e6, 3)
    v['tb_years'] = f(RN.t_b() / RN.YEAR, 1)
    v['ils_valid_s'] = f(5.0 * RN.R_BOR ** 2 / RN.alpha() / 3600.0, 1)         # 5 rb^2 / a in hours
    labels = (('5min', 300.0, short), ('1h', 3600.0, short), ('6h', 21600.0, short), ('1d', 86400.0, short), ('2d', 172800.0, short), ('5d', 432000.0, short),
              ('30d', 2592000.0, short), ('1y', 360 * DAY, long_), ('3y', 1080 * DAY, long_), ('10y', 3600 * DAY, long_))
    rows = []
    for tag, t, tab in labels:
        omc = at(tab, t)
        ils = RN.rise_constant(t, Q_PER_M)
        rel = (omc - ils) / ils
        rows.append((tag, f(t / DAY, 4), f(omc, 3), f(ils, 3), f(100.0 * rel, 2)))
        v[f'gr_{tag}_omc'], v[f'gr_{tag}_ils'], v[f'gr_{tag}_rel'] = f(omc, 2), f(ils, 2), f(100.0 * abs(rel), 1)
    write_csv(out / 'ground_vs_ils.csv', ('time', 'days', 'omc_K', 'ils_K', 'omc_minus_ils_percent'), rows)
    # where is the line source within 1 % of the library
    first_ok = next(t for t, d in short if abs(d - RN.rise_constant(t, Q_PER_M)) <= 0.01 * RN.rise_constant(t, Q_PER_M))
    v['ils_ok_from_d'] = f(first_ok / DAY, 1)
    last_ok = max(t for t, d in long_ if t > 0 and abs(d - RN.rise_constant(t, Q_PER_M)) <= 0.01 * RN.rise_constant(t, Q_PER_M))
    v['ils_ok_to_d'] = f(last_ok / DAY, 0)
    v['ils_30d_rel'] = f(100.0 * (at(short, 2592000.0) - RN.rise_constant(2592000.0, Q_PER_M)) / RN.rise_constant(2592000.0, Q_PER_M), 2).lstrip('-')
    # conductivity x 2 (the volumetric heat capacity unchanged, so the diffusivity doubles too)
    k5 = series('g1_k50.csv', 'dT_wall_K')
    t10 = 3600 * DAY
    v['k25_10y'], v['k50_10y'] = f(at(long_, t10), 2), f(at(k5, t10), 2)
    v['k_ratio_omc'] = f(at(k5, t10) / at(long_, t10), 3)
    v['k_ratio_ils'] = f(RN.rise_constant(t10, Q_PER_M, k=5.0) / RN.rise_constant(t10, Q_PER_M), 3)
    v['k50_10y_ils_rel'] = f(100.0 * (at(k5, t10) - RN.rise_constant(t10, Q_PER_M, k=5.0)) / RN.rise_constant(t10, Q_PER_M, k=5.0), 1).lstrip('-')
    v['ils_10y_rel'] = f(100.0 * (at(long_, t10) - RN.rise_constant(t10, Q_PER_M)) / RN.rise_constant(t10, Q_PER_M), 1).lstrip('-')
    v['override_same'] = 'identical' if series('g1_override.csv', 'dT_wall_K') == long_ else 'different'
    # two boreholes
    for tag, sp in (('b6', 6.0), ('b3', 3.0)):
        two = series(f'g2_{tag}.csv', 'dT_wall_K')
        om, il = at(two, t10), RN.rise_constant(t10, Q_PER_M, spacing=sp, n_bor=2)
        v[f'two_{tag}_10y'] = f(om, 2)
        v[f'two_{tag}_extra'] = f(om - at(long_, t10), 2)
        v[f'two_{tag}_extra_pct'] = f(100.0 * (om - at(long_, t10)) / at(long_, t10), 0)
        v[f'two_{tag}_ils_extra'] = f(il - RN.rise_constant(t10, Q_PER_M), 2)
        v[f'two_{tag}_ils_total'] = f(il, 2)
        v[f'two_{tag}_ils_rel'] = f(100.0 * (om - il) / il, 1).lstrip('-')
    # yearly imbalance (500 W mean injection per borehole, 3000 W sine)
    yr = series('g1_year.csv', 'dT_wall_K')
    for k in (1, 5, 10):
        vals = [d for t, d in yr if (k - 1) * 365 * DAY < t <= k * 365 * DAY]
        v[f'year_mean_{k}'] = f(sum(vals) / len(vals), 2)
        v[f'year_pp_{k}'] = f(max(vals) - min(vals), 2)
    const500 = at(long_, t10) * 500.0 / 3000.0
    v['year_const_10y'] = f(const500, 2)
    worst = 0.0
    for t, d in yr:
        if t > 0:
            ils = RN.rise_series(t, lambda tau: (500.0 + 3000.0 * math.sin(2 * math.pi * tau / RN.YEAR)) / 100.0, step=5 * DAY)
            worst = max(worst, abs(d - ils))
    v['year_ils_maxdiff'] = f(worst, 2)
    # g-function tables against the infinite line source
    g25 = [(float(r['time_s']), float(r['g'])) for r in read_rows('gfun_g1_k25.csv')]
    v['gfun_rows'] = str(len(g25))
    v['gfun_t_last_y'] = f(g25[-1][0] / RN.YEAR, 0)
    for lab, t in (('1h', 3600.0), ('1d', DAY)):
        lo = max(p for p in g25 if p[0] <= t)
        hi = min(p for p in g25 if p[0] >= t)
        gv = lo[1] if lo[0] == hi[0] else lo[1] + (hi[1] - lo[1]) * (t - lo[0]) / (hi[0] - lo[0])
        v[f'gfun_{lab}'] = f(gv, 3)
        v[f'gils_{lab}'] = f(RN.g_ils(t), 3)
    # full borehole
    bh = read_rows('borehole.csv')
    byt = {float(r['time_s']): r for r in bh}
    for lab, t in (('1h', 3600.0), ('20h', 72000.0), ('5d', 120 * 3600.0), ('30d', 720 * 3600.0)):
        r = byt[t]
        v[f'bh_q_{lab}'] = f(-float(r['QWall_W']), 0)
        v[f'bh_qpct_{lab}'] = f(100.0 * -float(r['QWall_W']) / 3000.0, 1)
        tf = 0.5 * (float(r['TIn_C']) + float(r['TOut_C']))
        v[f'bh_rb_{lab}'] = f((tf - float(r['TWall_C'])) / 30.0, 3)
    v['bh_dt_fluid'] = f(3000.0 / (0.3 * RN.CP_W), 2)
    v['bh_wall_30d'] = f(float(byt[720 * 3600.0]['TWall_C']) - 10.0, 2)
    v['bh_wall_5d'] = f(float(byt[120 * 3600.0]['TWall_C']) - 10.0, 2)
    v['gr_wall_30d'] = f(at(short, 2592000.0), 2)
    v['gr_wall_5d'] = f(at(short, 432000.0), 2)
    v['bh_tin_30d'] = f(float(byt[720 * 3600.0]['TIn_C']), 1)
    v['bh_tout_30d'] = f(float(byt[720 * 3600.0]['TOut_C']), 1)
    # figure: rise against time
    ts = [10 ** (-2.5 + 6.1 * i / 70.0) for i in range(71)]
    svgplot.line_chart(out / 'l310_rise.svg', [
        {'name': 'omc, 30 days (aggregation 300 s)', 'x': [math.log10(t / DAY) for t, _ in short], 'y': [d for _, d in short]},
        {'name': 'omc, 10 years (aggregation 3600 s)', 'x': [math.log10(t / DAY) for t, _ in long_[1:]], 'y': [d for _, d in long_[1:]]},
        {'name': 'infinite line source', 'x': [math.log10(t) for t in ts], 'y': [RN.rise_constant(t * DAY, Q_PER_M) for t in ts], 'dash': '7 4'}],
        title='Borehole wall temperature rise at 30 W/m', desc='Wall temperature rise of one 100 m borehole at a constant 30 W per metre against the logarithm of the time in days: the omc run of the library ground response and the infinite line source. The line source is lower in the first day and higher after about a year.',
        x_label='log10(time in days)', y_label='wall temperature rise (K)')


# --- L3-10: solar collector ----------------------------------------------------------------------------------------------

def collector(out, v):
    rows = read_rows('collector.csv')
    area = RN.COL['A']
    worst_gain = worst_out = worst_use = 0.0
    table = []
    by = {}
    for r in rows:
        inc, hd, hdif = float(r['inc_deg']), float(r['HDirTil_W_m2']), float(r['HDifTil_W_m2'])
        gain = RN.col_absorbed(hd, hdif, inc)
        tin, m, ns = float(r['TIn_K']), float(r['m_flow_kg_s']), int(r['nSeg'])
        tout = RN.col_outlet(gain, tin, 293.15, m, ns) - T0K
        use = RN.col_use(gain, tin, 293.15, m, ns)
        g_tot = hd + hdif
        eta_omc = float(r['QUse_W']) / (area * g_tot)
        eta_py = use / (area * g_tot)
        worst_gain = max(worst_gain, abs(gain * area - float(r['QGain_W'])) / float(r['QGain_W']))
        worst_out = max(worst_out, abs(tout - float(r['TOut_C'])))
        worst_use = max(worst_use, abs(use - float(r['QUse_W'])))
        by[r['case']] = (r, eta_omc, eta_py, tout, g_tot, gain)
        table.append((r['case'], r['nSeg'], f(inc, 2), f(g_tot, 1), f(tin - T0K, 1), r['m_flow_kg_s'], f(float(r['QGain_W']), 1), f(float(r['QLoss_W']), 1),
                      f(float(r['QUse_W']), 1), f(float(r['TOut_C']), 3), f(tout, 3), f(eta_omc, 4), f(eta_py, 4)))
    write_csv(out / 'collector_check.csv', ('case', 'nSeg', 'inc_deg', 'G_plane_W_m2', 'TIn_C', 'm_flow_kg_s', 'QGain_W', 'QLoss_W', 'QUse_W', 'TOut_omc_C', 'TOut_python_C', 'eta_omc',
                                           'eta_python'), table)
    v['col_gain_maxrel'] = f'{worst_gain:.1e}'.replace('e-0', 'e-')
    v['col_tout_maxdiff'] = f'{worst_out:.1e}'.replace('e-0', 'e-')
    v['col_use_maxdiff'] = f(worst_use, 4)
    v['col_cases'] = str(len(rows))
    # the surprise: the diffuse input of the gain model
    r0 = by['tin_313'][0]
    v['hsky'], v['hdif_til'] = f(float(r0['HSkyDifTil_W_m2']), 1), f(float(r0['HDifTil_W_m2']), 1)
    v['hdir_til'], v['inc_noon'] = f(float(r0['HDirTil_W_m2']), 1), f(float(r0['inc_deg']), 1)
    v['g_plane'] = f(by['tin_313'][4], 1)
    v['gain_noon'] = f(float(r0['QGain_W']), 0)
    v['gain_eta'] = f(float(r0['QGain_W']) / (area * by['tin_313'][4]), 3)
    # efficiency against the inlet temperature
    for c, lab in (('tin_293', '20'), ('tin_313', '40'), ('tin_333', '60'), ('tin_353', '80'), ('tin_363', '90')):
        v[f'eta_{lab}'] = f(by[c][1], 3)
        v[f'eta_{lab}_py'] = f(by[c][2], 3)
        v[f'tout_{lab}'] = f(float(by[c][0]['TOut_C']), 1)
    v['loss_90'] = f(-float(by['tin_363'][0]['QLoss_W']), 0)
    # the flow rate
    for c, lab in (('flow_100', '100'), ('flow_050', '50'), ('flow_020', '20'), ('flow_010', '10')):
        v[f'flow_{lab}_tout'] = f(float(by[c][0]['TOut_C']), 1)
        v[f'flow_{lab}_eta'] = f(by[c][1], 3)
    # the incidence angle
    iam_rows = []
    for c in ('hsol_12', 'hsol_10', 'hsol_08', 'hsol_07'):
        r = by[c][0]
        inc = float(r['inc_deg'])
        iam_rows.append((c, f(inc, 1), f(RN.iam_library(inc), 3)))
        lab = c[-2:]
        v[f'inc_{lab}'] = f(inc, 1)
        v[f'iam_{lab}'] = f(RN.iam_library(inc), 3)
        v[f'quse_{lab}'] = f(float(r['QUse_W']), 0)
    # segments
    s3, s10 = by['seg3_tin_353_f010'][0], by['seg10_tin_353'][0]
    v['seg3_tout'], v['seg10_tout'] = f(float(s3['TOut_C']), 1), f(float(s10['TOut_C']), 1)
    v['seg3_quse'], v['seg10_quse'] = f(float(s3['QUse_W']), 0), f(float(s10['QUse_W']), 0)
    v['seg_quse_pct'] = f(100.0 * (float(s10['QUse_W']) / float(s3['QUse_W']) - 1.0), 1)
    # stagnation
    stag = {}
    for r in read_rows('stagnation.csv'):
        stag.setdefault(r['case'], []).append(r)
    for tag in ('stag_300', 'stag_900'):
        last = stag[tag][-1]
        gain_m2 = float(last['QGain_W']) / area
        v[f'{tag}_omc'] = f(float(last['TLastVolume_C']), 1)
        v[f'{tag}_sensor'] = f(float(last['TOutSensor_C']), 1)
        v[f'{tag}_gain'] = f(float(last['QGain_W']), 0)
    gain300 = float(stag['stag_300'][0]['QGain_W']) / area
    gain900 = float(stag['stag_900'][0]['QGain_W']) / area
    v['stag_300_py'] = f(RN.col_stagnation(gain300, 293.15) - T0K, 1)
    v['stag_900_py'] = f(RN.col_stagnation(gain900, 293.15) - T0K, 1)
    v['stag_900_gain0'] = f(gain900 * area, 0)
    v['stag_900_gain_end'] = f(float(stag['stag_900'][-1]['QGain_W']), 0)
    v['stag_zero_eta_dt'] = f(RN.col_stagnation(by['tin_313'][5], 293.15) - 293.15, 0)
    # the IAM of the record against the window pane of L2-14
    pane_rows = []
    for th in (0, 30, 50, 60, 70, 80):
        rec = RN.iam_library(th) if th in RN.COL['ang'] else RN.iam_library(th)
        tau0 = SO.pane(0.0)[0]
        ratio = SO.pane(float(th))[0] / tau0
        pane_rows.append((th, f(rec, 4), f(ratio, 4), f(SO.iam_ashrae(float(th)), 4)))
        v[f'iam_rec_{th}'] = f(rec, 3)
        v[f'iam_pane_{th}'] = f(ratio, 3)
    write_csv(out / 'iam_compare.csv', ('incidence_deg', 'record_iam', 'single_pane_tau_over_tau0', 'ashrae_b005'), pane_rows)
    # figure: efficiency against the inlet temperature
    tins = [293.15 + 2.0 * i for i in range(0, 50)]
    py = [RN.col_use(by['tin_313'][5], t, 293.15, 0.1) / (area * by['tin_313'][4]) for t in tins]
    om = [(float(by[c][0]['TIn_K']) - T0K, by[c][1]) for c in ('tin_293', 'tin_313', 'tin_333', 'tin_353', 'tin_363')]
    svgplot.line_chart(out / 'l310_eff.svg', [
        {'name': 'Python, same equations', 'x': [t - T0K for t in tins], 'y': py},
        {'name': 'omc (5 runs)', 'x': [p[0] for p in om], 'y': [p[1] for p in om], 'kind': 'scatter'}],
        title='Collector efficiency against inlet temperature', desc='Efficiency of the EN 12975 collector record FP_VerificationModel at 0.1 kg/s, 20 C ambient and 789 W per square metre on the plane, against the inlet temperature: five omc runs of the Buildings model and the same equations in Python. The points lie on the line.',
        x_label='inlet temperature (C)', y_label='useful heat / irradiation on the plane', y_min=0.0, y_max=0.7)


T0K = 273.15


# --- L3-11: radiator -----------------------------------------------------------------------------------------------------

def radiator(out, v):
    rows = read_rows('radiator.csv')
    m0 = 1000.0 / (RN.CP_W * 10.0)
    ua5, ua20 = RN.rad_ua_ele(n_ele=5), RN.rad_ua_ele(n_ele=20)
    worst = 0.0
    table = []
    q = {}
    for r in rows:
        n = int(r['nEle'])
        to, qq = RN.rad_chain(float(r['TIn_K']), float(r['flow_over_nominal']) * m0, ua5 if n == 5 else ua20, n_ele=n)
        worst = max(worst, abs(qq - float(r['QRoom_W'])))
        q[r['case']] = float(r['QRoom_W'])
        table.append((r['case'], n, f(float(r['TIn_K']) - T0K, 0), r['flow_over_nominal'], f(float(r['QRoom_W']), 2), f(qq, 2), f(float(r['TOut_C']), 2), f(to - T0K, 2),
                      f(100.0 * float(r['QCon_W']) / float(r['QRoom_W']), 1)))
    write_csv(out / 'radiator_check.csv', ('case', 'nEle', 'TIn_C', 'flow_over_nominal', 'Q_omc_W', 'Q_python_W', 'TOut_omc_C', 'TOut_python_C', 'convective_share_percent'), table)
    v['rad_maxdiff'] = f'{worst:.0e}'.replace('e-0', 'e-')
    v['rad_cases'] = str(len(rows))
    v['rad_ua5'], v['rad_ua20'] = f(ua5, 4), f(ua20, 4)
    for lab, c in (('50', 'r5_75_050'), ('25', 'r5_75_025'), ('10', 'r5_75_010')):
        v[f'rad5_q_{lab}'] = f(q[c], 1)
        v[f'rad5_p_{lab}'] = f(q[c] / 10.0, 1)
    v['rad5_tout_50'] = f(float(next(r for r in rows if r['case'] == 'r5_75_050')['TOut_C']), 1)
    v['rad5_tout_10'] = f(float(next(r for r in rows if r['case'] == 'r5_75_010')['TOut_C']), 1)
    v['rad20_q_50'], v['rad20_q_10'] = f(q['r20_75_050'], 1), f(q['r20_75_010'], 1)
    v['rad20_p_50'], v['rad20_p_10'] = f(q['r20_75_050'] / 10.0, 1), f(q['r20_75_010'] / 10.0, 1)
    # the closed form of the limit of many elements
    xin, xout = 348.15 - 293.15, 338.15 - 293.15
    n = 1.24
    ua_c = m0 * RN.CP_W * (xout ** (1 - n) - xin ** (1 - n)) / (n - 1.0)
    cont = {}
    for fl in (1.0, 0.5, 0.25, 0.1):
        cont[fl] = RN.rad_continuous(348.15, fl * m0, ua_c)[1]
    v['rad_c_q_50'], v['rad_c_q_10'] = f(cont[0.5], 1), f(cont[0.1], 1)
    v['rad_c_p_50'], v['rad_c_p_10'] = f(cont[0.5] / 10.0, 1), f(cont[0.1] / 10.0, 1)
    v['rad5_c_diff_50'] = f(q['r5_75_050'] - cont[0.5], 1)
    v['rad20_c_diff_50'] = f(q['r20_75_050'] - cont[0.5], 1)
    v['rad5_c_diff_10'] = f(q['r5_75_010'] - cont[0.1], 1)
    v['rad20_c_diff_10'] = f(q['r20_75_010'] - cont[0.1], 1)
    # the usual characteristic equation with the log-mean difference of the model's own outlet
    to50 = float(next(r for r in rows if r['case'] == 'r20_75_050')['TOut_C']) + T0K
    v['rad_lmtd_50'] = f(RN.rad_lmtd_law(348.15, to50), 1)
    v['rad_lmtd_50_diff'] = f(RN.rad_lmtd_law(348.15, to50) - q['r20_75_050'], 1)
    # supply temperature at the nominal flow rate
    for lab, c in (('55', 'r5_55_100'), ('45', 'r5_45_100'), ('35', 'r5_35_100')):
        v[f'rad_q_{lab}'] = f(q[c], 0)
        v[f'rad_p_{lab}'] = f(q[c] / 10.0, 0)
        v[f'rad_size_{lab}'] = f(RN.rad_size_for(1000.0, float(next(r for r in rows if r['case'] == c)['TIn_K']), m0, ua5), 2)
    v['rad_q_35_x3'] = f(q['r5_35_300'], 0)
    v['rad_q_35_x3_pct'] = f(100.0 * (q['r5_35_300'] / q['r5_35_100'] - 1.0), 1)
    v['rad_con_share'] = f(100.0 * float(next(r for r in rows if r['case'] == 'r5_35_100')['QCon_W']) / q['r5_35_100'], 1)
    v['rad_cop_35'] = f(__import__('heatpump').heating_point(RN.c2k(5.0), RN.c2k(35.0))['cop_h'], 2)
    v['rad_cop_55'] = f(__import__('heatpump').heating_point(RN.c2k(5.0), RN.c2k(55.0))['cop_h'], 2)
    # figure
    fl = [0.05 + 0.0475 * i for i in range(0, 21)]
    svgplot.line_chart(out / 'l311_rad.svg', [
        {'name': 'proportional to flow', 'x': [0.0, 1.0], 'y': [0.0, 100.0], 'dash': '3 3'},
        {'name': 'many elements (closed form)', 'x': fl, 'y': [RN.rad_continuous(348.15, x * m0, ua_c)[1] / 10.0 for x in fl]},
        {'name': 'omc, 5 elements', 'x': [1.0, 0.5, 0.25, 0.1], 'y': [q['r5_75_100'] / 10.0, q['r5_75_050'] / 10.0, q['r5_75_025'] / 10.0, q['r5_75_010'] / 10.0], 'kind': 'scatter'},
        {'name': 'omc, 20 elements', 'x': [1.0, 0.5, 0.1], 'y': [q['r20_75_100'] / 10.0, q['r20_75_050'] / 10.0, q['r20_75_010'] / 10.0], 'kind': 'scatter'}],
        title='Radiator heat output against water flow rate', desc='Heat output of the Buildings radiator in percent of 1000 W against the water flow rate over the nominal flow rate at 75 C supply and 20 C room: omc runs with 5 and 20 elements, the closed form for many elements and the straight line of proportionality. Halving the flow gives 88 percent.',
        x_label='flow rate / nominal', y_label='heat output (% of nominal)', x_min=0.0, x_max=1.05, y_min=0.0, y_max=105.0)


# --- L3-11: PV and battery ------------------------------------------------------------------------------------------------

def pv(out, v):
    g_list, load, pvp = RN.day_profile()
    pb, socs = RN.control(pvp, load)
    pb0, _ = RN.control(pvp, load, use_battery=False)
    bal, bal0 = RN.energy_balance(g_list, load, pvp, pb), RN.energy_balance(g_list, load, pvp, pb0)
    day = read_rows('pv_day.csv')
    omc_pv = [float(r['PPv_W']) for r in day]
    v['pv_cases'] = str(len(day))
    v['pv_maxdiff'] = f(max(abs(a - b) for a, b in zip(omc_pv, pvp)), 4)
    v['pv_power_k'] = f(RN.PV['A'] * RN.PV['fAct'] * RN.PV['eta'], 3)
    v['pv_peak'] = f(max(pvp), 0)
    v['g_peak'] = f(max(g_list), 0)
    v['pv_kwh'], v['load_kwh'] = f(bal['pv'], 2), f(bal['load'], 2)
    ts = [float(r['time_s']) for r in day]

    def trap(vals):
        return sum(0.5 * (vals[k] + vals[k + 1]) * (ts[k + 1] - ts[k]) for k in range(len(ts) - 1)) / 3.6e6
    pvk = trap(omc_pv)
    v['pv_kwh_omc'] = f(pvk, 2)
    sen = [float(r['PSen_W']) for r in day]
    imp = trap([max(0.0, -x) for x in sen])
    exp = trap([max(0.0, x) for x in sen])
    v['imp_omc'], v['exp_omc'] = f(imp, 2), f(exp, 2)
    v['imp_py'], v['exp_py'] = f(bal['import'], 2), f(bal['export'], 2)
    v['imp_nb'], v['exp_nb'] = f(bal0['import'], 2), f(bal0['export'], 2)
    v['imp_samp'], v['exp_samp'] = (f(x, 2) for x in RN.energy_sampled(load, pvp, pb))
    v['use_nb'], v['use_b'] = pct(bal0['self_use_share'], 0), pct(bal['self_use_share'], 0)
    v['suf_nb'], v['suf_b'] = pct(bal0['self_sufficiency'], 0), pct(bal['self_sufficiency'], 0)
    v['bat_charge'], v['bat_discharge'] = f(bal['charge'], 2), f(bal['discharge'], 2)
    v['soc_end'] = f(socs[-1], 2)
    soc_omc = [float(r['SOC']) for r in day]
    v['soc_maxdiff'] = f'{max(abs(a - b) for a, b in zip(soc_omc, socs)):.1e}'.replace('e-0', 'e-')
    v['soc_min_omc'] = f'{min(soc_omc):.1e}'.replace('e-', 'e-').replace('e-0', 'e-')
    v['cop_noon'] = f(__import__('heatpump').heating_point(__import__('heatpump').capstone_day()[56], RN.c2k(35.0))['cop_h'], 2)
    v['load_min'], v['load_max'] = f(min(load), 0), f(max(load), 0)
    # tilt and azimuth
    rows = []
    cases = (('horizontal', 0.0, 0.0), ('30 deg south', 30.0, 0.0), ('60 deg south', 60.0, 0.0), ('90 deg south (wall)', 90.0, 0.0), ('30 deg east', 30.0, -90.0),
             ('30 deg west', 30.0, 90.0), ('30 deg north', 30.0, 180.0))
    area_f = RN.PV['A'] * RN.PV['fAct'] * RN.PV['eta']
    for name, tilt, az in cases:
        w, s = SO.ordinal_day(12, 21), SO.ordinal_day(6, 21)
        ew, es = RN.day_energy(12, 21, tilt, az), RN.day_energy(6, 21, tilt, az)
        rows.append((name, f(ew, 2), f(es, 2), f(ew * area_f, 1), f(es * area_f, 1)))
        key = {'horizontal': 'h', '30 deg south': 's30', '60 deg south': 's60', '90 deg south (wall)': 's90', '30 deg east': 'e30', '30 deg west': 'w30', '30 deg north': 'n30'}[name]
        v[f'tilt_{key}_w'], v[f'tilt_{key}_s'] = f(ew, 2), f(es, 2)
        v[f'tilt_{key}_wk'], v[f'tilt_{key}_sk'] = f(ew * area_f, 1), f(es * area_f, 1)
    write_csv(out / 'pv_tilt.csv', ('plane', 'winter_kWh_m2', 'summer_kWh_m2', 'winter_array_kWh', 'summer_array_kWh'), rows)
    best = {}
    for lab, (mo, dy) in (('w', (12, 21)), ('s', (6, 21))):
        scan = [(RN.day_energy(mo, dy, t, 0.0), t) for t in range(0, 91, 5)]
        e, t = max(scan)
        best[lab] = (t, e)
        v[f'best_tilt_{lab}'] = str(t)
        v[f'best_e_{lab}'] = f(e, 2)
    # battery cycles
    rt = RN.round_trip(2000.0, 10800.0)
    bi = series('bat_in.csv', 'SOC')
    pen = series('bat_in.csv', 'PSen_W')
    # time at which the SOC is back at 0.1 after the discharge: linear between the 300 s points
    tstar = None
    for (t0, s0), (t1, s1) in zip(bi, bi[1:]):
        if t0 >= 14400.0 and s0 > 0.1 >= s1:
            tstar = t0 + (s0 - 0.1) / (s0 - s1) * (t1 - t0)
            break
    v['rt_in_kwh'] = f(rt[0] / 3.6e6, 2)
    v['rt_out_py'] = f(rt[1] / 3.6e6, 3)
    v['rt_ratio_py'] = f(rt[1] / rt[0], 3)
    v['rt_soc_turn'] = f(rt[3], 3)
    v['rt_tdis_py'] = f(rt[2], 0)
    e_in = 2000.0 * 10800.0
    e_out = 2000.0 * (tstar - 14400.0)
    v['rt_tstar_omc'] = f(tstar - 14400.0, 0)
    v['rt_ratio_omc'] = f(e_out / e_in, 3)
    v['rt_soc_turn_omc'] = f(at(bi, 10800.0), 3)
    over = series('bat_over.csv', 'SOC')
    v['over_soc_max'] = f(max(s for _, s in over), 2)
    v['over_t1'] = f(next(t for t, s in over if s >= 1.0), 0)
    v['over_psen_at_max'] = f(at(series('bat_over.csv', 'PSen_W'), 28800.0), 0)
    under = series('bat_under.csv', 'SOC')
    v['under_soc_min'] = f(min(s for _, s in under), 2).lstrip('-')
    v['under_psen_end'] = f(at(series('bat_under.csv', 'PSen_W'), 43200.0), 0)
    v['full_soc0'] = f(series('bat_full_start.csv', 'SOC')[0][1], 1)
    # figure: the day
    hrs = [t / 3600.0 for t in ts]
    svgplot.line_chart(out / 'l311_day.svg', [
        {'name': 'PV power', 'x': hrs, 'y': omc_pv},
        {'name': 'load', 'x': hrs, 'y': [float(r['PLoad_W']) for r in day]},
        {'name': 'battery (+ charging)', 'x': hrs, 'y': [float(r['PBat_W']) for r in day]},
        {'name': 'grid (+ export)', 'x': hrs, 'y': sen}],
        title='A winter day: PV, load, battery and grid', desc='Powers of one synthetic winter day from the omc run of PVSimple, a load, a battery that follows a self-consumption rule and the grid source: the PV power peaks at about 2.3 kilowatts at noon, the battery charges before noon and covers the evening.',
        x_label='time of day (h)', y_label='power (W)')


def build(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    values = {}
    ground(out, values)
    collector(out, values)
    radiator(out, values)
    pv(out, values)
    return values


# value keys that the pages quote; build_figures.py --check finds every one of them in CHAPTERS as a whole word
CLAIM_KEYS = (
    'tb_years', 'gr_5min_omc', 'gr_1h_omc', 'gr_1h_ils', 'gr_1h_rel', 'gr_6h_omc', 'gr_6h_ils', 'gr_6h_rel', 'gr_1d_omc', 'gr_1d_ils', 'gr_2d_omc',
    'gr_2d_ils', 'gr_5d_omc', 'gr_5d_ils', 'gr_30d_omc', 'gr_30d_ils', 'gr_1y_omc', 'gr_1y_ils', 'gr_3y_omc', 'gr_3y_ils', 'gr_10y_omc', 'gr_10y_ils',
    'k25_10y', 'k50_10y', 'k_ratio_omc', 'k_ratio_ils', 'two_b6_10y', 'two_b6_ils_total', 'two_b3_10y', 'two_b3_ils_total',
    'year_mean_1', 'year_mean_5', 'year_mean_10', 'year_const_10y', 'year_ils_maxdiff', 'bh_q_1h', 'bh_qpct_1h', 'bh_rb_1h',
    'bh_q_20h', 'bh_q_5d', 'bh_rb_5d', 'bh_rb_30d', 'bh_wall_30d', 'gr_wall_30d', 'gr_wall_5d', 'bh_tin_30d', 'bh_tout_30d', 'col_gain_maxrel',
    'col_tout_maxdiff', 'hsky', 'hdif_til', 'hdir_til', 'inc_noon', 'g_plane', 'gain_noon', 'gain_eta', 'eta_20', 'eta_20_py', 'tout_20', 'eta_40',
    'eta_40_py', 'tout_40', 'eta_60', 'eta_60_py', 'tout_60', 'eta_80', 'eta_80_py', 'tout_80', 'eta_90', 'eta_90_py', 'tout_90', 'flow_100_tout',
    'flow_100_eta', 'flow_50_tout', 'flow_50_eta', 'flow_20_tout', 'flow_20_eta', 'flow_10_tout', 'flow_10_eta', 'inc_12', 'iam_12', 'quse_12',
    'inc_10', 'iam_10', 'quse_10', 'inc_08', 'iam_08', 'inc_07', 'iam_07', 'seg3_tout', 'seg10_tout', 'seg3_quse', 'seg10_quse', 'stag_300_omc',
    'stag_300_sensor', 'stag_900_omc', 'stag_900_gain', 'stag_300_py', 'stag_900_py', 'stag_900_gain0', 'stag_900_gain_end', 'iam_rec_50',
    'iam_pane_50', 'iam_rec_80', 'iam_pane_80', 'rad_maxdiff', 'rad_ua5', 'rad_ua20', 'rad5_q_50', 'rad5_p_50', 'rad5_q_10', 'rad5_p_10',
    'rad5_tout_50', 'rad20_q_50', 'rad20_q_10', 'rad_c_q_50', 'rad_c_q_10', 'rad_lmtd_50', 'rad_size_55', 'rad_size_45', 'rad_size_35', 'rad_cop_35',
    'rad_cop_55', 'pv_power_k', 'pv_peak', 'pv_kwh', 'load_kwh', 'pv_kwh_omc', 'imp_omc', 'exp_omc', 'imp_py', 'exp_py', 'imp_nb', 'exp_nb',
    'imp_samp', 'exp_samp', 'bat_charge', 'soc_end', 'soc_maxdiff', 'tilt_h_w', 'tilt_h_s', 'tilt_h_sk', 'tilt_s30_w', 'tilt_s30_s', 'tilt_s30_wk',
    'tilt_s30_sk', 'tilt_s60_w', 'tilt_s60_s', 'tilt_s60_wk', 'tilt_s60_sk', 'tilt_s90_w', 'tilt_s90_s', 'tilt_s90_wk', 'tilt_e30_w', 'tilt_e30_s',
    'tilt_e30_sk', 'tilt_w30_w', 'tilt_w30_s', 'tilt_w30_sk', 'tilt_n30_w', 'tilt_n30_s', 'tilt_n30_sk', 'best_e_w', 'best_e_s', 'rt_in_kwh',
    'rt_ratio_py', 'rt_tdis_py', 'rt_tstar_omc', 'rt_ratio_omc', 'over_soc_max', 'over_t1', 'under_soc_min', 'under_psen_end',
)
ABS_KEYS = (
    'rad5_c_diff_50', 'rad5_c_diff_10', 'over_psen_at_max',
)


def CLAIMS(values):
    return [values[k] for k in CLAIM_KEYS] + [values[k].lstrip('-') for k in ABS_KEYS]


if __name__ == '__main__':
    if '--values' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for key, val in build(tmp).items():
                print(key, val)
    else:
        svgplot.main(build, TOPIC)
