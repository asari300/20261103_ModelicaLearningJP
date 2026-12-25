#!/usr/bin/env python3
"""HVAC deep dive, pipe networks and valves (L2-4, L2-5, L3-3; S226): tables, figures and the numbers the pages must contain.

Standard library only; src/Python/hvac/network.py does the physics.  The omc results are read from data/hvac-network-omc/
(written by src/Modelica/hvac-experiments/network/refresh_hvac_network.py with omc 1.28.0-dev.beta.2, MSL 4.1.0).
This module never calls omc; it recomputes the same cases in Python and writes comparison tables.

    python3 src/Python/figures/fig_hvac_network.py --values   # print every value that build() returns
"""
import csv
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import network as nw  # noqa: E402
import pumpfan as pf  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'hvac-network'
CHAPTERS = (
    'book/deep-dive/hvac/l2-4-pipe-network.md',
    'book/deep-dive/hvac/l2-5-control-valve.md',
    'book/deep-dive/hvac/l3-3-network-pressure.md',
)
OMC = ROOT / 'data/hvac-network-omc'
OPENINGS = (1.0, 0.5, 0.25, 0.1)
DP_SET = 42400.0
SEEDS = range(1, 31)
RANGEABILITY = 50.0
XS = [0.05 * k for k in range(1, 21)]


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


def pct(x, n=1):
    return f'{x * 100:.{n}f}'


def eq(x):
    return nw.rc_equal(x, RANGEABILITY)


# ---- L2-4 ---------------------------------------------------------------------------------------------------------

def l2_4(out, v):
    # 1. split of a common pressure difference
    ideal = nw.ideal_split(nw.LENGTHS)
    flows, dp = nw.solve_source('pump', 1.0, None)
    real = [m / sum(flows) for m in flows]
    for i in range(3):
        v[f'split_ideal_{i + 1}'] = pct(ideal[i])
        v[f'split_real_{i + 1}'] = pct(real[i])
    v['pump_total_open'] = f(sum(flows), 2)
    v['pump_dp_open'] = f(dp / 1000, 1)
    # 2. throttling branch 1 with three kinds of source
    rows = []
    res = {}
    for name in ('pressure', 'pump', 'main'):
        for x in OPENINGS:
            if name == 'main':
                fl, dh = nw.main_pipe_source(x)
            else:
                fl, dh = nw.solve_source(name, x, nw.VALVE, DP_SET)
            res[(name, x)] = (fl, dh)
            rows.append((name, f(x, 2), f(fl[0], 4), f(fl[1], 4), f(fl[2], 4), f(sum(fl), 4), f(dh / 1000, 2)))
    write_csv(out / 'throttle.csv', ('source', 'valve_opening', 'm_flow_1', 'm_flow_2', 'm_flow_3', 'total', 'header_dp_kpa'), rows)
    for name in ('pressure', 'pump', 'main'):
        base = res[(name, 1.0)][0]
        for x in (0.5, 0.25, 0.1):
            fl = res[(name, x)][0]
            k = f'{name}_{int(round(x * 100))}'
            v[k + '_m1'] = f(fl[0], 2)
            v[k + '_gain2'] = f((fl[1] / base[1] - 1) * 100, 1)
            v[k + '_gain3'] = f((fl[2] / base[2] - 1) * 100, 1)
            v[k + '_total_change'] = f((sum(fl) / sum(base) - 1) * 100, 1)
        v[f'{name}_100_m1'] = f(base[0], 2)
        v[f'{name}_100_m2'] = f(base[1], 2)
        v[f'{name}_100_m3'] = f(base[2], 2)
    v['dp_set'] = f(DP_SET / 1000, 1)
    v['main_dp_open'] = f(res[('main', 1.0)][1] / 1000, 1)
    # hold the header pressure with the pump speed
    dp_open = res[('pump', 1.0)][1]
    for x in (0.5, 0.25, 0.1):
        v[f'hold_{int(round(x * 100))}'] = f(nw.speed_to_hold(dp_open, x), 3)
    # 3. constant R against the friction factor of the pipe (R fixed at the full-open point of the pump)
    r_const = nw.design_resistances('pump')
    rows = []
    for x in (1.0, 0.25):
        a = nw.solve_source('pump', x)[0]
        b = nw.solve_source('pump', x, r_const=r_const)[0]
        d = [(bb / aa - 1) * 100 for aa, bb in zip(a, b)]
        rows.append((f(x, 2), *[f(m, 4) for m in a], *[f(m, 4) for m in b], *[f(z, 3) for z in d]))
        if x == 0.25:
            for i in range(3):
                v[f'rconst_diff_{i + 1}'] = f(d[i], 1)
    write_csv(out / 'r_constant.csv', ('valve_opening', 'colebrook_1', 'colebrook_2', 'colebrook_3', 'r_const_1', 'r_const_2', 'r_const_3', 'diff_pct_1', 'diff_pct_2', 'diff_pct_3'), rows)
    v['r_const_1'] = f(r_const[0], 0)
    v['r_const_3'] = f(r_const[2], 0)
    # 4. omc against Python
    worst = {'BranchesPressure': 0.0, 'BranchesPump': 0.0}
    rows = []
    for r in read_csv('branches.csv'):
        x = float(r['x'])
        cls = r['model']
        src = 'pressure' if cls == 'BranchesPressure' else 'pump'
        py = nw.solve_source(src, x, nw.VALVE, DP_SET)[0]
        om = [float(r['m_flow_1']), float(r['m_flow_2']), float(r['m_flow_3'])]
        rel = max(abs(p / o - 1) for p, o in zip(py, om))
        worst[cls] = max(worst[cls], rel)
        rows.append((cls, f(x, 2), *[f(o, 4) for o in om], *[f(p, 4) for p in py], f'{rel:.2e}'))
        key = f'omc_{src}_{int(round(x * 100))}'
        v[key + '_1'] = f(om[0], 3)
        v[key + '_2'] = f(om[1], 3)
        v[key + '_3'] = f(om[2], 3)
        v[key + '_py_1'] = f(py[0], 3)
        v[key + '_py_2'] = f(py[1], 3)
    write_csv(out / 'branches_comparison.csv', ('model', 'valve_opening', 'omc_1', 'omc_2', 'omc_3', 'python_1', 'python_2', 'python_3', 'max_rel_diff'), rows)
    v['omc_worst_pressure'] = f'{worst["BranchesPressure"] * 100:.4f}'
    v['omc_worst_pump'] = f'{worst["BranchesPump"] * 100:.4f}'
    # figure: flows against opening
    xs = [0.1 + 0.05 * k for k in range(0, 19)]
    pump = [nw.solve_source('pump', x) for x in xs]
    press = [nw.solve_source('pressure', x, nw.VALVE, DP_SET) for x in xs]
    om = [r for r in read_csv('branches.csv') if r['model'] == 'BranchesPump']
    svgplot.line_chart(
        out / 'branch_flows.svg',
        [
            {'name': 'branch 1 (valve), pump', 'x': xs, 'y': [p[0][0] for p in pump]},
            {'name': 'branch 2, pump', 'x': xs, 'y': [p[0][1] for p in pump]},
            {'name': 'branch 2, constant pressure', 'x': xs, 'y': [p[0][1] for p in press]},
            {'name': 'omc branch 2, pump', 'x': [float(r['x']) for r in om], 'y': [float(r['m_flow_2']) for r in om], 'kind': 'scatter', 'color': '#2a9d8f'},
        ],
        title='Branch flows against the opening of the valve in branch 1',
        desc='Mass flow in kg/s against the opening of the valve in branch 1. Branch 1 falls from 6.3 to 1.1 kg/s. With the pump curve branch 2 rises from 6.5 to 8.5 kg/s; with a constant pressure source it stays at 6.5 kg/s. Points are omc.',
        x_label='valve opening (1)', y_label='mass flow (kg/s)')
    # 5. Hardy Cross
    ref = nw.reference_solution()
    for i, q in enumerate(ref):
        v[f'hc_q{i + 1}'] = f(q, 2)
    p = nw.pressure_from(ref)
    v['hc_p_c'] = f(-p['C'], 1)
    v['hc_p_f'] = f(-p['F'], 1)
    v['hc_p_d'] = f(-p['D'], 1)
    v['hc_p_e'] = f(-p['E'], 1)
    via = nw.PIPES[3][2] * ref[3] ** 2 + nw.PIPES[4][2] * ref[4] ** 2 + nw.PIPES[5][2] * ref[5] ** 2      # F by the other path A-D-E-F
    v['hc_p_f_other'] = f(via, 1)
    q0 = nw.initial_flows((0.0, 0.0))
    for i in range(len(q0)):
        v[f'hc_q0_{i + 1}'] = f(q0[i], 1)
    traces = {}
    for name, loops in nw.BASES.items():
        for mode in ('sequential', 'simultaneous'):
            rec = []
            _, n = nw.hardy_cross(q0, loops, mode, record=rec)
            traces[(name, mode)] = rec
            v[f'hc_{name[:3]}_{mode[:3]}_sweeps'] = str(n)
        rec = []
        _, n = nw.newton_loops(q0, loops, record=rec)
        traces[(name, 'newton')] = rec
        v[f'hc_{name[:3]}_newton_sweeps'] = str(n)
    rec = traces[('two small loops', 'sequential')]
    v['hc_first_dq'] = f(rec[0], 2)
    v['hc_ratio'] = f(rec[-1] / rec[-2], 3)
    nrec = traces[('two small loops', 'newton')]
    v['newton_err_2'] = f'{nrec[1]:.1e}'
    v['newton_err_3'] = f'{nrec[2]:.1e}'
    v['newton_err_4'] = f'{nrec[3]:.1e}'
    rows = []
    for name in nw.BASES:
        for method in ('sequential', 'simultaneous', 'newton'):
            counts = []
            for seed in SEEDS:
                q = nw.sample_initial(seed, 15.0)
                loops = nw.BASES[name]
                n = nw.newton_loops(q, loops)[1] if method == 'newton' else nw.hardy_cross(q, loops, method)[1]
                counts.append(n)
            rows.append((name, method, str(min(counts)), f(statistics.median(counts), 1), str(max(counts))))
            k = f'seeds_{name[:3]}_{method[:3]}'
            v[k + '_min'], v[k + '_max'] = str(min(counts)), str(max(counts))
    write_csv(out / 'hardy_cross_seeds.csv', ('loops', 'method', 'min', 'median', 'max'), rows)
    v['seeds_n'] = str(len(SEEDS))
    v['hc_order_a'] = str(nw.hardy_cross(q0, nw.BASES['small loop and outer loop'])[1])
    v['hc_order_b'] = str(nw.hardy_cross(q0, nw.BASES['small loop and outer loop'][::-1])[1])
    keys = sorted(traces)
    rows = [(str(k + 1), *[(f'{traces[key][k]:.3e}' if k < len(traces[key]) else '') for key in keys])
            for k in range(max(len(r) for r in traces.values()))]
    write_csv(out / 'hardy_cross_trace.csv', ('sweep', *[f'{a}|{b}' for a, b in keys]), rows)

    def logs(rec):
        return [math.log10(x) for x in rec]
    svgplot.line_chart(
        out / 'hardy_cross.svg',
        [
            {'name': 'Hardy Cross, two small loops', 'x': list(range(1, len(traces[('two small loops', 'sequential')]) + 1)), 'y': logs(traces[('two small loops', 'sequential')])},
            {'name': 'Hardy Cross, small and outer loop', 'x': list(range(1, len(traces[('small loop and outer loop', 'sequential')]) + 1)), 'y': logs(traces[('small loop and outer loop', 'sequential')])},
            {'name': 'Newton on both loops', 'x': list(range(1, len(traces[('two small loops', 'newton')]) + 1)), 'y': logs(traces[('two small loops', 'newton')])},
        ],
        title='Hardy Cross and Newton: size of the correction per sweep',
        desc='Common logarithm of the largest flow correction (L/s) against the sweep number. Newton on both loop equations falls from 7.7 to 8e-11 L/s in five sweeps. Hardy Cross with the two small loops needs 13 sweeps; with a small and the outer loop it needs 28.',
        x_label='sweep', y_label='log10 of the largest correction (L/s)')


# ---- L2-5 ---------------------------------------------------------------------------------------------------------

def series_python(length, x):
    """Mass flow (kg/s) through the equal-percentage valve (R = 50) and the pipe of `length` m at 100 kPa."""
    def gap(m):
        return nw.valve_dp(m, x, 6.0, 20000.0, eq) + nw.pipe_dp(m, length) - 100000.0
    return nw.bisect(gap, 1e-6, 100.0, 60)


def l2_5(out, v):
    v['cv_per_kv'] = f(nw.kv_to_cv_ratio(), 3)
    av = nw.av_from_kv()
    v['av_kv'] = f(av * 1e6, 2)
    v['av_kv_msl_diff'] = f((27.7e-6 / av - 1) * 100, 2)
    v['av_cv'] = f(nw.av_from_cv() * 1e6, 2)
    v['av_cv_msl_diff'] = f((24.0e-6 / nw.av_from_cv() - 1) * 100, 2)
    rows = []
    for beta in (1.0, 0.5, 0.3, 0.1):
        for x in (0.1, 0.2, 0.5, 0.8, 1.0):
            lin = nw.installed_fraction(nw.rc_linear(x), beta)
            eqp = nw.installed_fraction(eq(x), beta)
            rows.append((f(beta, 1), f(x, 1), f(lin, 4), f(eqp, 4)))
            if x in (0.2, 0.5, 0.8):
                v[f'inst_lin_{int(beta * 10)}_{int(x * 10)}'] = f(lin, 2)
                v[f'inst_eq_{int(beta * 10)}_{int(x * 10)}'] = f(eqp, 2)
    write_csv(out / 'installed.csv', ('authority', 'opening', 'linear_valve_flow_fraction', 'equal_percentage_flow_fraction'), rows)
    for beta in (1.0, 0.5, 0.3, 0.1):
        v[f'rng_{int(beta * 10)}'] = f(nw.installed_rangeability(RANGEABILITY, beta), 1)
    v['eq_min'] = f(eq(0.1), 4)
    rows = []
    gaps = {}
    for z in (0.2, 0.5, 0.8):
        for beta in (1.0, 0.5, 0.3, 0.1, 0.05):
            ge = nw.linearity_gap(beta, eq, z)
            gl = nw.linearity_gap(beta, nw.rc_linear, z)
            gaps[(z, beta)] = (ge, gl)
            rows.append((f(z, 1), f(beta, 2), f(ge[0], 3), f(ge[1], 2), f(gl[0], 3), f(gl[1], 2)))
            v[f'gap_eq_{int(z * 10)}_{int(round(beta * 100))}'] = f(ge[0], 2)
            v[f'gap_lin_{int(z * 10)}_{int(round(beta * 100))}'] = f(gl[0], 2)
    write_csv(out / 'coil_linearity.csv', ('capacity_ratio_z', 'authority', 'equal_pct_max_gap', 'at_opening', 'linear_max_gap', 'at_opening_linear'), rows)
    for z in (0.2, 0.5, 0.8):
        best = min((nw.linearity_gap(0.05 * k, eq, z)[0], 0.05 * k) for k in range(1, 21))
        v[f'best_beta_{int(z * 10)}'] = f(best[1], 2)
        v[f'best_gap_{int(z * 10)}'] = f(best[0], 2)
    wins = [(z, b) for (z, b), (ge, gl) in gaps.items() if gl[0] < ge[0]]
    v['linear_wins'] = ', '.join(f'z={z}, authority={b}' for z, b in sorted(wins))
    v['gap_const_ua'] = f(nw.linearity_gap(0.3, eq, 0.5, flow_dependent=False)[0], 2)
    v['gap_var_ua'] = f(nw.linearity_gap(0.3, eq, 0.5)[0], 2)
    for z in (0.2, 0.8):
        nom = nw.hx.coil_nominal(0.6, 353.15, 283.15, 0.25, z * 0.25 * nw.hx.CP_WATER / nw.hx.CP_AIR)
        q1 = nw.hx.coil_duty(nom, 1.0, 353.15, 283.15)[0]
        v[f'duty_at_half_flow_{int(z * 10)}'] = f(nw.hx.coil_duty(nom, 0.5, 353.15, 283.15)[0] / q1, 2)
    series = [
        {'name': 'linear, authority 1', 'x': XS, 'y': [nw.installed_fraction(nw.rc_linear(x), 1.0) for x in XS]},
        {'name': 'equal percentage, authority 1', 'x': XS, 'y': [nw.installed_fraction(eq(x), 1.0) for x in XS]},
        {'name': 'linear, authority 0.3', 'x': XS, 'y': [nw.installed_fraction(nw.rc_linear(x), 0.3) for x in XS]},
        {'name': 'equal percentage, authority 0.3', 'x': XS, 'y': [nw.installed_fraction(eq(x), 0.3) for x in XS]},
    ]
    svgplot.line_chart(out / 'installed.svg', series,
                       title='Installed flow against opening for authority 1 and 0.3',
                       desc='Flow divided by the full-open flow against opening, for a linear valve and an equal percentage valve with rangeability 50, at valve authority 1 and 0.3. At authority 0.3 the linear valve rises quickly and reaches 0.73 at half opening; the equal percentage valve is close to a straight line only in the middle.',
                       x_label='valve opening (1)', y_label='flow / full-open flow (1)')
    series = [{'name': 'straight line', 'x': XS, 'y': XS}]
    for name, rc, beta in (('equal percentage, authority 1', eq, 1.0), ('equal percentage, authority 0.3', eq, 0.3), ('linear, authority 1', nw.rc_linear, 1.0)):
        series.append({'name': name, 'x': XS, 'y': [nw.coil_curve(x, beta, rc, 0.5)[0] for x in XS]})
    svgplot.line_chart(out / 'coil_duty.svg', series,
                       title='Coil duty against valve opening (capacity ratio 0.5)',
                       desc='Heat duty divided by the full-open duty against valve opening for the coil of L2-2 with air capacity rate half of the water capacity rate. The equal percentage valve at authority 0.3 stays closest to the straight line; the linear valve at authority 1 is concave.',
                       x_label='valve opening (1)', y_label='duty / full-open duty (1)')
    rows = []
    worst = worst_ideal = 0.0
    for ln in (10, 40):
        pts = [r for r in read_csv('valve_series.csv') if int(r['len']) == ln]
        full = next(r for r in pts if abs(float(r['x']) - 1.0) < 1e-9)
        om1, beta = float(full['m_flow']), float(full['valve_dp']) / 100000.0
        v[f'vs_{ln}_beta'] = f(beta, 2)
        v[f'vs_{ln}_full'] = f(om1, 2)
        for r in pts:
            x, om = float(r['x']), float(r['m_flow'])
            py = series_python(ln, x)
            rel = abs(py / om - 1)
            worst = max(worst, rel)
            ideal = nw.installed_fraction(eq(x), beta)
            worst_ideal = max(worst_ideal, abs(ideal - om / om1))
            rows.append((str(ln), f(x, 2), f(om, 4), f(py, 4), f'{rel:.2e}', f(om / om1, 4), f(ideal, 4)))
            if x in (0.1, 0.5):
                v[f'vs_{ln}_{int(x * 10)}_omc'] = f(om, 3)
                v[f'vs_{ln}_{int(x * 10)}_q'] = f(om / om1, 3)
                v[f'vs_{ln}_{int(x * 10)}_ideal'] = f(ideal, 3)
    write_csv(out / 'valve_series_comparison.csv', ('pipe_length_m', 'opening', 'omc_kg_s', 'python_kg_s', 'rel_diff', 'omc_fraction', 'formula_fraction'), rows)
    v['vs_worst'] = f'{worst * 100:.4f}'
    v['vs_worst_ideal'] = f(worst_ideal, 3)


# ---- L3-3 ---------------------------------------------------------------------------------------------------------

def loop_python():
    """Operating point of the pump curve (1200 rpm) and the 10 m pipe in a closed loop: V (m3/s) and dp (Pa)."""
    vv = nw.bisect(lambda x: pf.pump_dp(x) - nw.pipe_dp(pf.RHO * x, 10.0), 1e-6, 0.05, 60)
    return vv, pf.pump_dp(vv)


def l3_3(out, v):
    vv, dp = loop_python()
    v['loop_py_v'] = f(vv * 1000, 3)
    v['loop_py_dp'] = f(dp / 1000, 2)
    loops = read_csv('loops.csv')
    write_csv(out / 'loops.csv', ('model', 'override', 'V_flow_l_s', 'dp_pump_pa', 'p_pump_in_pa', 'p_pump_out_pa', 'm_flow_ref1', 'm_flow_ref2'),
              [(r['model'], r['override'], f(float(r['V_flow']) * 1000, 4), f(float(r['dp_pump']), 1), f(float(r['p_pump_in']), 0), f(float(r['p_pump_out']), 0),
                r['m_flow_ref1'], r['m_flow_ref2']) for r in loops])
    a, b, c, d, e = loops
    v['loop_omc_v'] = f(float(a['V_flow']) * 1000, 3)
    v['loop_omc_dp'] = f(float(a['dp_pump']) / 1000, 2)
    v['loop_rel'] = f(abs(vv / float(a['V_flow']) - 1) * 100, 4)
    v['loop_in_1'] = f(float(a['p_pump_in']) / 1000, 1)
    v['loop_out_1'] = f(float(a['p_pump_out']) / 1000, 1)
    v['loop_in_3'] = f(float(b['p_pump_in']) / 1000, 1)
    v['loop_out_3'] = f(float(b['p_pump_out']) / 1000, 1)
    v['loop_in_outlet'] = f(float(c['p_pump_in']) / 1000, 1)
    v['loop_out_outlet'] = f(float(c['p_pump_out']) / 1000, 1)
    v['loop_v_3'] = f(float(b['V_flow']) * 1000, 3)
    v['loop_v_outlet'] = f(float(c['V_flow']) * 1000, 3)
    for tag, row in (('same', d), ('near', e)):
        v[f'two_{tag}_v'] = f(float(row['V_flow']) * 1000, 3)
        v[f'two_{tag}_ref1'] = f(abs(float(row['m_flow_ref1'])), 3)
        v[f'two_{tag}_ref2'] = f(abs(float(row['m_flow_ref2'])), 3)
        v[f'two_{tag}_dp'] = f(float(row['dp_pump']) / 1000, 1)
    # Python: the pump's flow and the pipe's flow at the pressure difference the two boundaries impose
    v_pump0 = 0.02       # H0(0.02) = 0: the curve reaches zero head at 20 L/s
    v['two_same_py_pump'] = f(v_pump0 * pf.RHO, 3)
    dpn = 91300.0
    v_pump = nw.bisect(lambda x: pf.pump_dp(x) - dpn, 0.0, 0.05, 60)
    m_pipe = nw.bisect(lambda m: nw.pipe_dp(m, 10.0) - dpn, 0.0, 100.0, 60)
    v['two_near_py_pump'] = f(v_pump * pf.RHO, 3)
    v['two_near_py_pipe'] = f(m_pipe, 3)
    v['two_near_py_leak'] = f(v_pump * pf.RHO - m_pipe, 3)
    water = {int(r['T_C']): (float(r['density']), float(r['p_sat'])) for r in read_csv('water.csv')}
    write_csv(out / 'water_expansion.csv', ('T_C', 'density_kg_m3', 'volume_vs_20C_pct', 'p_sat_kpa'),
              [(str(tc), f(water[tc][0], 3), f((water[20][0] / water[tc][0] - 1) * 100, 3), f(water[tc][1] / 1000, 3)) for tc in sorted(water)])
    for tc in (5, 20, 60, 80, 95):
        v[f'rho_{tc}'] = f(water[tc][0], 1)
    v['expand_20_80'] = f(nw.expansion_percent(water[20][0], water[80][0]), 2)
    v['expand_20_60'] = f(nw.expansion_percent(water[20][0], water[60][0]), 2)
    v['expand_litres'] = f(nw.expansion_percent(water[20][0], water[80][0]) * 10.0, 0)
    drive = nw.natural_drive(water[60][0], water[80][0], 5.0)
    v['natural_pa'] = f(drive, 0)
    v['natural_head_cm'] = f(drive / (pf.RHO * pf.G) * 100, 1)
    v['natural_vs_pump_pct'] = f(drive / dp * 100, 1)
    v['psat_80'] = f(water[80][1] / 1000, 1)
    v['psat_20'] = f(water[20][1] / 1000, 2)
    v['npsh_80'] = f(nw.npsh_available(100000.0, water[80][1], water[80][0]), 1)
    v['npsh_20'] = f(nw.npsh_available(100000.0, water[20][1], water[20][0]), 1)
    v['npsh_80_low'] = f(nw.npsh_available(float(c['p_pump_in']), water[80][1], water[80][0]), 1)
    hs = read_csv('heating_system.csv')
    v['hs_level_0'] = f(float(hs[0]['level_m']), 4)
    v['hs_level_end'] = f(float(hs[-1]['level_m']), 4)
    v['hs_t0'] = f(float(hs[0]['tank_T_K']) - 273.15, 1)
    v['hs_t_end'] = f(float(hs[-1]['tank_T_K']) - 273.15, 1)
    v['hs_rise_pct'] = f((float(hs[-1]['level_m']) / float(hs[0]['level_m']) - 1) * 100, 2)
    v['hs_p_tank'] = f(float(hs[-1]['tank_p']) / 1000, 3)
    v['hs_p_port'] = f(float(hs[-1]['port_p']) / 1000, 2)
    v['hs_d_change'] = f((float(hs[0]['tank_density']) / float(hs[-1]['tank_density']) - 1) * 100, 2)
    write_csv(out / 'heating_system.csv', ('time_s', 'tank_level_m', 'tank_T_C', 'tank_density', 'tank_p_pa', 'port_p_pa'),
              [(f(float(r['time_s']), 0), f(float(r['level_m']), 5), f(float(r['tank_T_K']) - 273.15, 2), f(float(r['tank_density']), 2),
                f(float(r['tank_p']), 0), f(float(r['port_p']), 0)) for r in hs])
    fn = read_csv('fluid_network.csv')
    for r in fn:
        t = int(float(r['time_s']) + 0.5)
        v[f'fn_{t}_pipe1'] = f(float(r['pipe1']), 2)
        v[f'fn_{t}_pipe8'] = f(float(r['pipe8']), 2)
    v['fn_balance'] = f(max(abs(float(r['pipe1']) - float(r['valve3'])) for r in fn), 4)
    ts = sorted(water)
    svgplot.line_chart(out / 'expansion.svg',
                       [{'name': 'IF97 water at 300 kPa', 'x': ts, 'y': [(water[20][0] / water[t][0] - 1) * 100 for t in ts]},
                        {'name': 'constant density water', 'x': ts, 'y': [0.0 for _ in ts], 'dash': '7 4'}],
                       title='Volume of a fixed mass of water against temperature',
                       desc='Volume of a fixed mass of water relative to its volume at 20 C, in percent, from IF97 water at 300 kPa computed in omc. It reaches 2.7 percent at 80 C. The constant density water of chapter 09 stays at zero.',
                       x_label='temperature (C)', y_label='volume change from 20 C (percent)')


def build(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    values = {}
    l2_4(out, values)
    l2_5(out, values)
    l3_3(out, values)
    return values


# value keys that the pages quote; build_figures.py --check finds every one of them in CHAPTERS as a whole word
CLAIM_KEYS = ()


def CLAIMS(values):
    return [values[k] for k in CLAIM_KEYS]


if __name__ == '__main__':
    if '--values' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for key, val in build(tmp).items():
                print(key, val)
    else:
        svgplot.main(build, TOPIC)
