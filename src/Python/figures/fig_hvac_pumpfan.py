#!/usr/bin/env python3
"""HVAC deep dive, pumps and fans (L1-4, L2-3, L3-2; S218): tables, figures and the numbers the pages must contain.

Standard library only; src/Python/hvac/pumpfan.py does the physics.  The omc results are read from data/hvac-pumpfan-omc/
(written by src/Modelica/hvac-experiments/pumpfan/refresh_hvac_pumpfan.py with omc 1.28.0-dev.beta.2, MSL 4.1.0,
Buildings 12.1.2).  This module never calls omc; it recomputes the same cases in Python and writes comparison.csv.

    python3 src/Python/figures/fig_hvac_pumpfan.py --values   # print every value that build() returns
"""
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pumpfan as pf  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'hvac-pumpfan'
CHAPTERS = (
    'book/deep-dive/hvac/l1-4-pump-fan-curve.md',
    'book/deep-dive/hvac/l2-3-affinity-power.md',
    'book/deep-dive/hvac/l3-2-fluid-movers.md',
)
OMC = ROOT / 'data/hvac-pumpfan-omc'
N_NOM = 1200.0
V_DESIGN = 0.012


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


def head_m(dp):
    return dp / (pf.RHO * pf.G)


# ---- L1-4 ---------------------------------------------------------------------------------------------------------

def l1_4(out, v):
    pipe0, pipe5 = pf.sys_pipe(0.0), pf.sys_pipe(5.0)
    o0, o5 = pf.op_point(pipe0), pf.op_point(pipe5)
    v['op_v'] = f(o0['V'] * 1000, 2)
    v['op_m'] = f(o0['V'] * pf.RHO, 2)
    v['op_head'] = f(o0['head'], 2)
    v['op_dp'] = f(o0['dp'] / 1000, 1)
    v['op_power'] = f(o0['P'], 0)
    v['op5_v'] = f(o5['V'] * 1000, 2)
    v['op5_head'] = f(o5['head'], 2)
    v['rho_g'] = f(pf.RHO * pf.G, 0)
    v['air_rho_g'] = f(pf.RHO_AIR * pf.G, 2)
    rows = []
    for i in range(0, 45):
        vol = 0.0005 * i
        rows.append((f(vol * 1000, 1), f(pf.H0(vol), 3), f(head_m(pipe0(vol)), 3), f(head_m(pipe5(vol)), 3)))
    write_csv(out / 'operating_point.csv', ('flow_l_s', 'pump_head_m', 'system_head_m_hs0', 'system_head_m_hs5'), rows)
    xs = [r[0] for r in rows]
    svgplot.line_chart(
        out / 'operating_point.svg',
        [
            {'name': 'pump curve', 'x': [float(x) for x in xs], 'y': [float(r[1]) for r in rows]},
            {'name': 'pipe of chapter 09', 'x': [float(x) for x in xs], 'y': [float(r[2]) for r in rows]},
            {'name': 'pipe + 5 m static head', 'x': [float(x) for x in xs], 'y': [float(r[3]) for r in rows]},
            {'name': 'operating points', 'x': [o0['V'] * 1000, o5['V'] * 1000], 'y': [o0['head'], o5['head']], 'kind': 'scatter', 'color': '#2a9d8f'},
        ],
        title='Pump curve and system curves: head vs flow',
        desc='A pump curve falling from 20 m at zero flow to 0 m at 20 L/s, and two system curves; the points where they cross are the operating points, 14.01 L/s without and 11.96 L/s with a 5 m static head.',
        x_label='flow (L/s)', y_label='head (m)')
    # parallel and series
    rows = []
    cfg = (('single', 1, 1), ('2 parallel', 2, 1), ('2 series', 1, 2))
    for hs in (0.0, 5.0, 10.0):
        base = pf.op_point(pf.sys_pipe(hs))['V']
        for name, n_par, n_ser in cfg:
            o = pf.op_point(pf.sys_pipe(hs), 1.0, n_par, n_ser)
            rows.append((f(hs, 0), name, f(o['V'] * 1000, 2), f(o['head'], 2), f(o['V'] / base, 3)))
            v[f'ps_{int(hs)}_{n_par}{n_ser}_v'] = f(o['V'] * 1000, 2)
            v[f'ps_{int(hs)}_{n_par}{n_ser}_ratio'] = f(o['V'] / base, 2)
            v[f'ps_{int(hs)}_{n_par}{n_ser}_each'] = f(o['V'] / n_par * 1000, 2)
    write_csv(out / 'parallel_series.csv', ('static_head_m', 'configuration', 'flow_l_s', 'pump_head_m', 'flow_ratio_to_single'), rows)
    # fan
    k = 300.0 / (pf.RHO_AIR * 1.0)
    fan0 = pf.fan_op(k, 0.0, pf.RHO_AIR)
    fan1 = pf.fan_op(k, 0.0, 1.0)
    fan0f = pf.fan_op(k, 50.0, pf.RHO_AIR)
    fan1f = pf.fan_op(k, 50.0, 1.0)
    v['fan_v'] = f(fan0['V'], 3)
    v['fan_ps'] = f(fan0['dp'], 1)
    v['fan_dyn'] = f(pf.dynamic_pressure(fan0['V'], 0.2), 1)
    v['fan_pt'] = f(fan0['dp'] + pf.dynamic_pressure(fan0['V'], 0.2), 1)
    v['fan_ps_light'] = f(fan1['dp'], 1)
    v['fan_v_light'] = f(fan1['V'], 3)
    v['fan_ratio'] = f(fan1['dp'] / fan0['dp'], 3)
    v['fan_fixed_v'] = f(fan0f['V'], 3)
    v['fan_fixed_v_light'] = f(fan1f['V'], 3)
    v['fan_fixed_drop'] = f(abs(fan1f['V'] / fan0f['V'] - 1) * 100, 1)
    v['fan_head_air'] = f(fan0['dp'] / (pf.RHO_AIR * pf.G), 1)
    write_csv(out / 'fan_density.csv', ('density_kg_m3', 'fixed_pa', 'flow_m3_s', 'static_pressure_pa'),
              [('1.2', '0', f(fan0['V'], 4), f(fan0['dp'], 2)), ('1.0', '0', f(fan1['V'], 4), f(fan1['dp'], 2)),
               ('1.2', '50', f(fan0f['V'], 4), f(fan0f['dp'], 2)), ('1.0', '50', f(fan1f['V'], 4), f(fan1f['dp'], 2))])


# ---- L2-3 ---------------------------------------------------------------------------------------------------------

def l2_3(out, v):
    rows = []
    for s in (0.0, 0.3, 0.6):
        system, hs = pf.design_system(s, V_DESIGN)
        base = pf.op_point(system, 1.0)
        v[f'cut_{int(s * 10)}'] = f(pf.cutoff_speed(system), 3)
        for r in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5):
            o = pf.op_point(system, r)
            rows.append((f(s, 1), f(r, 1), f(o['V'] / base['V'], 4), f(o['P'] / base['P'], 4), f(r ** 3, 4)))
            v[f'aff_{int(s * 10)}_{int(r * 10)}_v'] = f(o['V'] / base['V'], 3)
            v[f'aff_{int(s * 10)}_{int(r * 10)}_p'] = f(o['P'] / base['P'], 3)
    pipe = pf.sys_pipe(0.0)
    base = pf.op_point(pipe)
    for r in (0.8, 0.5):
        o = pf.op_point(pipe, r)
        v[f'aff_pipe_{int(r * 10)}_v'] = f(o['V'] / base['V'], 3)
        v[f'aff_pipe_{int(r * 10)}_p'] = f(o['P'] / base['P'], 4)
        rows.append(('pipe', f(r, 1), f(o['V'] / base['V'], 4), f(o['P'] / base['P'], 4), f(r ** 3, 4)))
    write_csv(out / 'affinity.csv', ('static_fraction', 'speed_ratio', 'flow_ratio', 'power_ratio', 'speed_ratio_cubed'), rows)
    # part load: speed control vs throttling at the same flow
    rows, curves = [], {}
    worst = (0.0, 0.0, 0.0)
    for kind in ('const', 'curve'):
        for s in (0.0, 0.3, 0.6, 0.9):
            for ff in (0.9, 0.8, 0.6, 0.5, 0.3):
                pl = pf.part_load(s, V_DESIGN, ff, kind)
                full = pl['full']['P']
                rows.append((kind, f(s, 1), f(ff, 1), f(pl['r'], 3), f(pl['speed']['P'] / full, 4), f(pl['throttle']['P'] / full, 4), f(ff ** 3, 4)))
                key = f'pl_{kind}_{int(s * 10)}_{int(ff * 10)}'
                v[key + '_r'] = f(pl['r'], 3)
                v[key + '_speed'] = f(pl['speed']['P'] / full, 3)
                v[key + '_throttle'] = f(pl['throttle']['P'] / full, 3)
    write_csv(out / 'part_load.csv', ('efficiency', 'static_fraction', 'flow_fraction', 'speed_ratio', 'speed_control_power_ratio', 'throttle_power_ratio', 'flow_fraction_cubed'), rows)
    v['full_power'] = f(pf.part_load(0.0, V_DESIGN, 0.6)['full']['P'], 0)
    # scan for a case where speed control needs more power than throttling (efficiency curve)
    scan = []
    for si in range(0, 20):
        s = si * 0.05
        for fi in range(2, 20):
            ff = fi * 0.05
            pl = pf.part_load(s, V_DESIGN, ff, 'curve')
            scan.append((pl['speed']['P'] / pl['throttle']['P'], s, ff))
    worst = max(scan)
    v['scan_max_ratio'] = f(worst[0], 3)
    v['scan_n'] = str(len(scan))
    v['scan_at_s'] = f(worst[1], 2)
    v['scan_at_ff'] = f(worst[2], 2)
    const = [pf.part_load(si * 0.05, V_DESIGN, fi * 0.05) for si in range(0, 20) for fi in range(2, 20)]
    v['scan_max_ratio_const'] = f(max(pl['speed']['P'] / pl['throttle']['P'] for pl in const), 3)
    # figure: power vs flow fraction
    ffs = [0.1 * i for i in range(2, 11)]
    series = [{'name': 'flow^3', 'x': ffs, 'y': [x ** 3 for x in ffs], 'dash': '2 3'}]
    for s in (0.3, 0.6):
        ys = []
        for ff in ffs:
            pl = pf.part_load(s, V_DESIGN, ff)
            ys.append(pl['speed']['P'] / pl['full']['P'])
        series.append({'name': f'speed control, static {int(s * 100)} pct', 'x': ffs, 'y': ys})
    ys = []
    for ff in ffs:
        pl = pf.part_load(0.0, V_DESIGN, ff)
        ys.append(pl['throttle']['P'] / pl['full']['P'])
    series.append({'name': 'throttling', 'x': ffs, 'y': ys})
    svgplot.line_chart(out / 'power_vs_flow.svg', series,
                       title='Shaft power vs flow: speed control and throttling',
                       desc='Shaft power relative to the design point against flow relative to the design flow. The cube of the flow is the lowest curve; speed control with 30 and 60 percent static head lies above it, and throttling lies far above.',
                       x_label='flow / design flow', y_label='power / design power')
    # staging: one pump vs two pumps for half of the full two-pump flow
    rows = []
    for s in (0.0, 0.5):
        vd2 = 2 * V_DESIGN
        hd = pf.H0(vd2 / 2)
        system = pf.sys_quad(s * hd, (1 - s) * hd / vd2 ** 2)
        full = pf.op_point(system, 1.0, 2, 1, 'curve')
        vt = 0.5 * full['V']
        ra = pf.bisect(lambda r: pf.op_point(system, r, 1, 1, 'curve')['V'] - vt, 1e-3, 1.0)
        rb = pf.bisect(lambda r: pf.op_point(system, r, 2, 1, 'curve')['V'] - vt, 1e-3, 1.0)
        a = pf.op_point(system, ra, 1, 1, 'curve')
        b = pf.op_point(system, rb, 2, 1, 'curve')
        rows.append((f(s, 1), f(full['P'], 1), f(ra, 3), f(a['P'], 1), f(rb, 3), f(b['P'], 1), f(b['P'] / a['P'], 3)))
        k = int(s * 10)
        v[f'stg_{k}_full'] = f(full['P'], 0)
        v[f'stg_{k}_ra'] = f(ra, 3)
        v[f'stg_{k}_pa'] = f(a['P'], 0)
        v[f'stg_{k}_rb'] = f(rb, 3)
        v[f'stg_{k}_pb'] = f(b['P'], 0)
        v[f'stg_{k}_ratio'] = f(b['P'] / a['P'], 3)
        # the same system and the same flow give the same dp, so the power ratio is the inverse ratio of the efficiencies at the equivalent flows
        v[f'stg_{k}_eta_a'] = f(pf.eta_at(vt / ra, 'curve'), 3)
        v[f'stg_{k}_eta_b'] = f(pf.eta_at(vt / (2 * rb), 'curve'), 3)
        v[f'stg_{k}_dp'] = f(a['dp'] / 1000, 1)
        assert abs(a['dp'] - b['dp']) < 1e-6 * a['dp']
    write_csv(out / 'staging.csv', ('static_fraction', 'full_power_w', 'one_pump_speed', 'one_pump_power_w', 'two_pumps_speed', 'two_pumps_power_w', 'two_over_one'), rows)
    # V0 * H0(V0) = c0 V + c1 V^2 + c2 V^3 has its maximum where c0 + 2 c1 V + 3 c2 V^2 = 0 (the root inside the pump's range)
    c0, c1, c2 = pf.H0.coefficients
    disc = (2 * c1) ** 2 - 4 * 3 * c2 * c0
    v['vh_peak'] = f(max(r for r in ((-2 * c1 + s * math.sqrt(disc)) / (6 * c2) for s in (1, -1)) if 0 < r < 0.02) * 1000, 1)
    # fan power and density
    v['fan_power_ratio'] = f(1.0 / pf.RHO_AIR, 3)


# ---- L3-2: omc against Python ---------------------------------------------------------------------------------------

def l3_2(out, v):
    rows = []
    worst_v = worst_h = worst_w = 0.0
    pp = read_csv('pump_pipe.csv')
    for r in pp:
        n_par, n, h = int(r['nPar']), float(r['N_rpm']), float(r['height_m'])
        o = pf.op_point(pf.sys_pipe(h), n / N_NOM, n_par)
        ov, oh, ow = float(r['V_flow']), float(r['head']), float(r['W_total'])
        dv = (o['V'] - ov)
        rel = abs(dv) / ov if ov > 1e-4 else float('nan')
        relh = abs(o['head'] - oh) / oh
        relw = abs(o['P'] - ow) / ow if ow > 1.0 else float('nan')
        if ov > 1e-4:
            worst_v, worst_h, worst_w = max(worst_v, rel), max(worst_h, relh), max(worst_w, relw)
        rows.append((r['model'], f(n, 0), f(h, 0), f(ov * 1000, 4), f(o['V'] * 1000, 4), f'{rel:.2e}', f(oh, 4), f(o['head'], 4), f(ow, 2), f(o['P'], 2)))
        key = f'pp_{n_par}_{int(n)}_{int(h)}'
        v[key + '_omc'] = f(ov * 1000, 4)
        v[key + '_py'] = f(o['V'] * 1000, 4)
        v[key + '_head_omc'] = f(oh, 4)
        v[key + '_head_py'] = f(o['head'], 4)
        v[key + '_w_omc'] = f(ow, 2)
        v[key + '_w_py'] = f(o['P'], 2)
    v['pp_worst_v'] = f'{worst_v * 100:.3f}'
    v['pp_worst_head'] = f'{worst_h * 100:.3f}'
    v['pp_worst_w'] = f'{worst_w * 100:.3f}'
    # Buildings PumpsParallel
    pr = read_csv('pumps_parallel.csv')
    for r, on in zip(pr, (True, False)):
        rho = float(r['m_flow_1']) / float(r['V_flow_1'])
        m1, m2, tot = pf.buildings_parallel(rho, on)
        tag = 'on' if on else 'off'
        rows.append(('PumpsParallel ' + tag, '', '', f(float(r['m_flow_total']), 5), f(tot, 5), f'{abs(tot - float(r["m_flow_total"])) / float(r["m_flow_total"]):.2e}', f(float(r['m_flow_1']), 5), f(m1, 5), f(float(r['m_flow_2']), 5), f(m2, 5)))
        v[f'bp_{tag}_rho'] = f(rho, 3)
        v[f'bp_{tag}_total_omc'] = f(float(r['m_flow_total']), 4)
        v[f'bp_{tag}_total_py'] = f(tot, 4)
        v[f'bp_{tag}_m1_omc'] = f(float(r['m_flow_1']), 4)
        v[f'bp_{tag}_m1_py'] = f(m1, 4)
        v[f'bp_{tag}_m2_omc'] = f(float(r['m_flow_2']), 4)
        v[f'bp_{tag}_m2_py'] = f(m2, 4)
        v[f'bp_{tag}_rel'] = f'{abs(tot - float(r["m_flow_total"])) / float(r["m_flow_total"]) * 100:.2f}'
        v[f'bp_{tag}_dp2'] = f(float(r['dp_2']), 0)
    v['bp_off_dp1'] = f(float(pr[1]['dp_1']), 2)
    # MSL PumpingSystem: head against the similarity law applied to the curve of the example
    curve = pf.head_curve(((0.0, 100.0), (0.25, 60.0), (0.5, 0.0)))
    ps = read_csv('pumping_system.csv')
    worst = 0.0
    wmax = 0.0
    for r in ps:
        vol, n, h = float(r['V_flow']), float(r['N_rpm']), float(r['head_m'])
        hp = (n / N_NOM) ** 2 * curve(vol * N_NOM / n)
        worst = max(worst, abs(hp - h))
        rho = float(r['rho'])
        wp = rho * pf.G * h * vol / pf.ETA_CONST
        wmax = max(wmax, abs(wp - float(r['W_total'])) / float(r['W_total']))
    full = [r for r in ps if abs(float(r['N_rpm']) - N_NOM) < 0.01]
    r0 = full[0]
    v['ps_rows'] = str(len(ps))
    v['ps_worst_head'] = f'{worst:.1e}'.replace('e-0', 'e-')
    v['ps_worst_w'] = f'{wmax:.1e}'.replace('e-0', 'e-')
    v['ps_v'] = f(float(r0['V_flow']), 4)
    v['ps_head'] = f(float(r0['head_m']), 2)
    v['ps_head_curve'] = f(curve(float(r0['V_flow'])), 2)
    write_csv(out / 'comparison.csv', ('case', 'N_rpm', 'static_m', 'omc_flow', 'python_flow', 'rel_diff', 'omc_head', 'python_head', 'omc_w', 'python_w'), rows)
    # figure: flow against speed, omc points and Python lines
    series = []
    for h in (0, 5):
        ns = [500 + 10 * i for i in range(0, 71)]
        series.append({'name': f'Python, static {h} m', 'x': ns, 'y': [pf.op_point(pf.sys_pipe(float(h)), n / N_NOM)['V'] * 1000 for n in ns]})
        pts = [r for r in pp if int(r['nPar']) == 1 and int(r['height_m']) == h]
        series.append({'name': f'omc, static {h} m', 'x': [float(r['N_rpm']) for r in pts], 'y': [float(r['V_flow']) * 1000 for r in pts], 'kind': 'scatter'})
    svgplot.line_chart(out / 'omc_vs_python.svg', series,
                       title='Flow against pump speed: omc and Python',
                       desc='Flow in L/s against pump speed in rpm for the pump of the page on the chapter 09 pipe, without and with a 5 m static head. Lines are Python; points are omc 1.28.0-dev.beta.2 with MSL 4.1.0. The static-head curve reaches zero flow at 600 rpm.',
                       x_label='pump speed (rpm)', y_label='flow (L/s)')


def build(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    values = {}
    l1_4(out, values)
    l2_3(out, values)
    l3_2(out, values)
    return values


# value keys that the pages quote; build_figures.py --check finds every one of them in CHAPTERS as a whole word
CLAIM_KEYS = (
    # L1-4
    'op_v', 'op_m', 'op_head', 'op_dp', 'op_power', 'op5_v', 'op5_head', 'rho_g', 'air_rho_g', 'fan_head_air',
    'ps_0_11_v', 'ps_0_21_v', 'ps_0_21_ratio', 'ps_0_21_each', 'ps_0_12_v', 'ps_0_12_ratio',
    'ps_5_11_v', 'ps_5_21_v', 'ps_5_21_ratio', 'ps_5_12_v', 'ps_5_12_ratio',
    'ps_10_11_v', 'ps_10_21_v', 'ps_10_21_ratio', 'ps_10_12_v', 'ps_10_12_ratio',
    'fan_v', 'fan_ps', 'fan_dyn', 'fan_pt', 'fan_ps_light', 'fan_ratio', 'fan_fixed_v', 'fan_fixed_v_light', 'fan_fixed_drop',
    # L2-3
    'aff_0_8_v', 'aff_0_8_p', 'aff_0_7_v', 'aff_0_7_p', 'aff_0_6_v', 'aff_0_6_p',
    'aff_3_8_v', 'aff_3_8_p', 'aff_3_7_v', 'aff_3_7_p', 'aff_3_6_v', 'aff_3_6_p',
    'aff_6_8_v', 'aff_6_8_p', 'aff_6_7_v', 'aff_6_7_p', 'aff_6_6_v', 'aff_6_6_p', 'cut_6',
    'aff_pipe_5_v', 'aff_pipe_5_p', 'vh_peak',
    'pl_const_0_6_r', 'pl_const_0_6_speed', 'pl_const_3_6_r', 'pl_const_3_6_speed', 'pl_const_6_6_r', 'pl_const_6_6_speed',
    'pl_const_9_6_r', 'pl_const_9_6_speed', 'pl_const_0_6_throttle', 'pl_const_0_8_throttle', 'pl_const_0_9_throttle',
    'pl_curve_0_6_throttle', 'pl_const_6_5_r', 'pl_const_6_5_speed', 'pl_const_0_9_speed', 'pl_const_9_9_speed',
    'scan_max_ratio', 'scan_max_ratio_const', 'scan_n',
    'stg_0_full', 'stg_0_ra', 'stg_0_pa', 'stg_0_rb', 'stg_0_pb', 'stg_0_ratio',
    'stg_5_ra', 'stg_5_pa', 'stg_5_rb', 'stg_5_pb', 'stg_5_ratio', 'fan_power_ratio',
    'stg_0_eta_a', 'stg_0_eta_b', 'stg_5_eta_a', 'stg_5_eta_b', 'stg_0_dp', 'stg_5_dp',
    # L3-2
    'pp_1_1200_0_omc', 'pp_1_1200_0_py', 'pp_1_960_0_omc', 'pp_1_960_0_py', 'pp_1_720_0_omc', 'pp_1_720_0_py',
    'pp_1_600_0_omc', 'pp_1_600_0_py', 'pp_1_1200_5_omc', 'pp_1_1200_5_py', 'pp_1_960_5_omc', 'pp_1_960_5_py',
    'pp_1_720_5_omc', 'pp_1_720_5_py', 'pp_1_1200_0_head_omc', 'pp_1_1200_0_head_py', 'pp_1_1200_0_w_omc', 'pp_1_1200_0_w_py',
    'pp_worst_v', 'pp_worst_head', 'pp_worst_w', 'bp_on_rho', 'bp_on_total_omc', 'bp_on_m1_omc',
    'bp_off_total_omc', 'bp_off_total_py', 'bp_off_m2_omc', 'bp_off_dp1', 'bp_off_dp2',
    'ps_worst_head', 'ps_worst_w', 'ps_v', 'ps_head', 'ps_rows',
)
# these are quoted with a sign or as a magnitude of a negative number
CLAIM_EXTRA = ('-0.1995', '-0.1996')


def CLAIMS(values):
    return [values[k] for k in CLAIM_KEYS] + list(CLAIM_EXTRA)


if __name__ == '__main__':
    if '--values' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for key, val in build(tmp).items():
                print(key, val)
    else:
        svgplot.main(build, TOPIC)
