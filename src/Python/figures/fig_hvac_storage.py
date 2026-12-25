#!/usr/bin/env python3
"""HVAC deep dive, thermal storage tank (L2-11 stratification, L3-5 library components), S230: tables, figures and the numbers the pages must contain.

Standard library only; src/Python/hvac/storage.py does the physics.  The omc results are read from data/hvac-storage-omc/ (written by
src/Modelica/hvac-experiments/storage/refresh_hvac_storage.py with omc 1.28.0-dev.beta.2 and Buildings 12.1.2).  This module never calls omc; it recomputes
the same cases in Python and writes comparison tables.  The tank (1 m3, 1.5 m), the flows and the temperatures are assumptions, not measurements.

    python3 src/Python/figures/fig_hvac_storage.py --values   # print every value that build() returns
"""
import csv
import math
import sys
from pathlib import Path
from statistics import NormalDist

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import storage as S  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'hvac-storage'
CHAPTERS = (
    'book/deep-dive/hvac/l2-11-stratified-storage.md',
    'book/deep-dive/hvac/l3-5-storage-components.md',
)
OMC = ROOT / 'data/hvac-storage-omc'
K = S.c2k
T_HOT, T_COLD, T_THR = K(60.0), K(20.0), K(50.0)
FRAC = (T_THR - T_COLD) / (T_HOT - T_COLD)
MDOT = 0.25
PISTON_J = S.RHO * S.CP * S.VOL * (T_HOT - T_THR)       # heat above the threshold of a piston flow, J
NS = (1, 2, 5, 10, 20, 40, 80, 160, 320, 1000)
RK4_NS = (1, 2, 5, 10, 20, 40)
THRESHOLDS = (25.0, 30.0, 35.0, 45.0, 50.0)
INV_MODELS = (
    ('conduction only', {'cond': 1.0}),
    ('Buildings tau 1 s', {'tau': 1.0}),
    ('Buildings tau 60 s', {'tau': 60.0}),
    ('Buildings tau 600 s', {'tau': 600.0}),
    ('AixLib lambda_eff', {'visk': True}),
    ('conductivity x1000', {'keff': 1000.0}),
    ('neighbour average', {'mix_average': True}),
)


def read_omc(tag):
    with (OMC / f'{tag}.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    n = len([k for k in rows[0] if k.startswith('T')])
    return [float(r['time_s']) for r in rows], [[float(r[f'T{i + 1}_K']) for i in range(n)] for r in rows], [float(r['Ql_flow_W']) for r in rows]


def write_csv(path, columns, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def f(x, n=2):
    return f'{x:.{n}f}'


def sci(x):
    return f'{x:.2e}'.replace('e-0', 'e-').replace('e+0', 'e+')


def sci1(x):
    return f'{x:.1e}'.replace('e-0', 'e-').replace('e+0', 'e+')


def discharge(n, hot=None, mdot=MDOT, t_end=6000.0, **opt):
    """Discharge of the 1 m3 tank at mdot (cold water enters at the bottom).  Returns the times, the outlet (top layer) temperatures and all layers."""
    start = hot or [T_HOT] * n
    times, rows = S.simulate(n, start, -mdot, T_COLD, t_end, out_dt=10.0, **opt)
    return times, [r[0] for r in rows], rows


def usable(times, tops, thr=T_THR, mdot=MDOT):
    return S.usable_from_run(times, tops, -mdot, thr)


# ---- L2-11 --------------------------------------------------------------------------------------------------------------------------------------------

def l2_11(out, v):
    v['tank_turnover'] = f(S.RHO * S.VOL / MDOT, 0)
    v['piston_mj'] = f(PISTON_J / 1e6, 1)
    v['whole_mj'] = f(S.RHO * S.CP * S.VOL * (T_HOT - T_COLD) / 1e6, 1)
    # 1. the number of layers (upwind chain, no conduction, no loss)
    rows, prev = [], None
    for n in NS:
        th = S.usable_theta(n, FRAC)
        hr = S.usable_heat_ratio(n, FRAC, steps=2000)
        err = 1.0 - th
        order = math.log2(prev[1] / err) if prev and n == 2 * prev[0] else None
        prev = (n, err)
        rk_th = rk_hr = diff = None
        if n in RK4_NS:
            times, tops, _ = discharge(n, loss=False, cond=0.0)
            vol, q = usable(times, tops)
            rk_th, rk_hr = vol, q / PISTON_J
            diff = abs(vol - th)
        rows.append((n, f(th, 4), f(err, 4), f(order, 3) if order else '', f(hr, 4), f(rk_th, 4) if rk_th else '', f(rk_hr, 4) if rk_hr else '', sci1(diff) if diff is not None else ''))
        v[f'th_{n}'] = f(th, 4)
        v[f'th_{n}_pct'] = f(th * 100, 1)
        v[f'hr_{n}'] = f(hr, 4)
        v[f'hr_{n}_pct'] = f(hr * 100, 1)
        if order:
            v[f'order_{n}'] = f(order, 2)
        if diff is not None:
            v[f'rk_diff_{n}'] = sci1(diff)
    write_csv(out / 'chain_convergence.csv', ('N', 'usable_volume', 'shortfall', 'order', 'heat_ratio', 'rk4_volume', 'rk4_heat_ratio', 'rk4_difference'), rows)
    v['frac_thr'] = f(FRAC, 2)
    # the same with conduction, loss and buoyancy (real physics of the model)
    for n in (10, 40):
        times, tops, _ = discharge(n, tau=1.0)
        vol, q = usable(times, tops)
        v[f'real_{n}'] = f(vol, 4)
        v[f'real_{n}_diff'] = sci1(abs(vol - S.usable_theta(n, FRAC)))
        v[f'real_{n}_hr'] = f(q / PISTON_J, 4)
    # a small flow: conduction and loss have more time
    for m in (0.025,):
        times, tops, _ = discharge(10, mdot=m, t_end=60000.0, tau=1.0)
        vol, q = usable(times, tops, mdot=m)
        v['slow_10'] = f(vol, 4)
        v['slow_10_diff'] = f(vol - S.usable_theta(10, FRAC), 4)
        v['slow_10_hr'] = f(q / PISTON_J, 4)
        v['slow_turnover_h'] = f(S.RHO * S.VOL / m / 3600.0, 1)
    v['z75'] = f(NormalDist().inv_cdf(0.75), 4)
    for n in (10, 320):
        v[f'sq_{n}'] = f((1.0 - S.usable_theta(n, FRAC)) * math.sqrt(n), 3)
    # 2. numerical against physical diffusion
    rows = []
    for n in (10, 40, 100, 1000):
        d = S.numerical_diffusivity(MDOT, n)
        rows.append((n, f(S.HEIGHT / n * 100, 2), sci(d), f(d / S.ALPHA_W, 1)))
        v[f'dnum_{n}'] = sci(d)
        v[f'dnum_ratio_{n}'] = f(d / S.ALPHA_W, 1)
        v[f'dx_{n}'] = f(S.HEIGHT / n * 100, 2)
    write_csv(out / 'diffusion.csv', ('N', 'dx_cm', 'D_num_m2_s', 'D_num_over_alpha'), rows)
    v['alpha_w'] = sci(S.ALPHA_W)
    v['u_flow'] = sci(MDOT / (S.RHO * S.AREA))
    # 3. stratified against mixed tanks of the same heat content
    half = [T_HOT] * 25 + [T_COLD] * 25
    tanks = {'stratified (50 layers)': (50, half), 'uniform 40 C (50 layers)': (50, [K(40.0)] * 50), 'fully mixed (1 layer)': (1, [K(40.0)])}
    series = {}
    for name, (n, start) in tanks.items():
        times, rows_ = S.simulate(n, start, -MDOT, T_COLD, 6000.0, out_dt=10.0, tau=1.0)
        series[name] = (times, [r[0] for r in rows_])
    thr_rows = []
    for thr in THRESHOLDS:
        row = [f(thr, 0)]
        for name in tanks:
            vol, q = S.usable_from_run(*series[name], -MDOT, K(thr))
            row += [f(vol, 3) if vol else '-', f(q / 1e6, 1) if q else '-']
            key = {'stratified (50 layers)': 's', 'uniform 40 C (50 layers)': 'u', 'fully mixed (1 layer)': 'm'}[name]
            if vol:
                v[f'sm_{key}_{int(thr)}_v'] = f(vol, 3)
                v[f'sm_{key}_{int(thr)}_q'] = f(q / 1e6, 1)
        thr_rows.append(row)
    write_csv(out / 'strat_vs_mixed.csv', ('threshold_C', 'strat_volume', 'strat_MJ', 'uniform_volume', 'uniform_MJ', 'mixed_volume', 'mixed_MJ'), thr_rows)
    v['strat_top_1000'] = f(series['stratified (50 layers)'][1][100] - S.T0, 2)
    v['mixed_top_1000'] = f(series['fully mixed (1 layer)'][1][100] - S.T0, 2)
    v['uniform_top_3000'] = f(series['uniform 40 C (50 layers)'][1][300] - S.T0, 2)
    v['strat_piston_ratio'] = f(S.usable_from_run(*series['stratified (50 layers)'], -MDOT, T_THR)[1] / (S.RHO * S.CP * S.VOL * 0.5 * 10.0), 3)
    v['strat_half_mj'] = f(S.RHO * S.CP * S.VOL * 0.5 * 10.0 / 1e6, 1)
    v['strat_total_mj'] = f(S.RHO * S.CP * S.VOL * 20.0 / 1e6, 1)
    # 4. temperature inversions
    n = 20
    inv = [K(20.0)] * 10 + [K(60.0)] * 10
    rows, curves = [], {}
    for name, kw in INV_MODELS:
        times, rr = S.simulate(n, inv, 0.0, T_COLD, 7200.0, out_dt=10.0, **kw)
        mi = [S.max_inversion(r) for r in rr]
        curves[name] = (times, mi)
        t1 = next((t for t, m in zip(times, mi) if m < 1.0), None)
        t01 = next((t for t, m in zip(times, mi) if m < 0.1), None)
        last = rr[-1]
        up = sum(1 for x in last if x > T_THR)
        rows.append((name, f(t1, 0) if t1 is not None else '-', f(t01, 0) if t01 is not None else '-', f(mi[-1], 3), f(last[0] - S.T0, 2), f(last[-1] - S.T0, 2), up))
        key = name.split()[0].lower() + ('_' + name.split()[-1].replace(' ', '') if 'Buildings' in name else '')
        key = {'conduction only': 'cond', 'Buildings tau 1 s': 'b1', 'Buildings tau 60 s': 'b60', 'Buildings tau 600 s': 'b600', 'AixLib lambda_eff': 'aix', 'conductivity x1000': 'keff', 'neighbour average': 'avg'}[name]
        v[f'inv_{key}_t1'] = f(t1, 0) if t1 is not None else '-'
        v[f'inv_{key}_t01'] = f(t01, 0) if t01 is not None else '-'
        v[f'inv_{key}_end'] = f(mi[-1], 3)
        v[f'inv_{key}_end2'] = f(mi[-1], 2)
        v[f'inv_{key}_top'] = f(last[0] - S.T0, 2)
        v[f'inv_{key}_bot'] = f(last[-1] - S.T0, 2)
        v[f'inv_{key}_up'] = str(up)
    write_csv(out / 'inversion_models.csv', ('model', 'seconds_below_1K', 'seconds_below_0.1K', 'inversion_after_7200s_K', 'top_C', 'bottom_C', 'layers_above_50C'), rows)
    v['sort_up'] = '10'
    rows = []
    for d in (0.1, 1.0, 10.0, 40.0):
        g = [S.equivalent_conductance(20, d, m) for m in ('buildings', 'aixlib', 'keff')]
        rows.append((f(d, 1), f(g[0], 0), f(g[1], 0), f(g[2], 0)))
        for tag, x in zip(('b', 'a', 'k'), g):
            v[f'geq_{tag}_{int(d * 10)}'] = f(x, 0)
    write_csv(out / 'inversion_conductance.csv', ('dT_K', 'Buildings_tau1_W_K', 'AixLib_W_K', 'keff1000_W_K'), rows)
    v['gf_20'] = f(S.conductances(20)['gf'], 2)
    v['seg_c_20'] = f(S.conductances(20)['C'] / 1e3, 0)
    v['lam_eff_40'] = f(S.lam_eff_viskanta(40.0, S.HEIGHT / 20), 0)
    v['lam_eff_01'] = f(S.lam_eff_viskanta(0.1, S.HEIGHT / 20), 0)
    # 5. the time step of the explicit Euler method
    rows = []
    for n in (10, 100):
        for fac in (0.5, 1.0, 1.1, 1.5):
            lo, hi = S.euler_overshoot(n, MDOT, fac)
            rows.append((n, f(fac, 1), f(S.advection_limit(n, MDOT) * fac, 1), sci1(lo) if lo else '0', sci1(hi) if hi else '0'))
            v[f'eu_{n}_{int(fac * 10)}'] = sci1(lo) if lo else '0'
    lo10, _ = S.euler_overshoot(10, MDOT, 1.1)
    lo100, _ = S.euler_overshoot(100, MDOT, 1.1)
    v['eu_10_11_k'] = f(abs(lo10), 0)
    v['eu_100_11_k'] = f'{abs(lo100):.1e}'.replace('e+0', 'e').replace('e+', 'e')
    write_csv(out / 'euler_courant.csv', ('N', 'courant', 'dt_s', 'lowest_minus_inlet_K', 'highest_minus_start_K'), rows)
    rows = []
    for n in (10, 50, 100):
        lim = S.euler_limit(n, 0.0, cond=1.0)
        form = S.conduction_limit(n)
        rows.append((n, f(S.advection_limit(n, MDOT), 1), f(form, 0), f(lim, 0), f(lim / form, 3)))
        v[f'cl_adv_{n}'] = f(S.advection_limit(n, MDOT), 1)
        v[f'cl_form_{n}'] = f(form, 0)
        v[f'cl_meas_{n}'] = f(lim, 0)
        v[f'cl_ratio_{n}'] = f(lim / form, 3)
    write_csv(out / 'euler_conduction.csv', ('N', 'courant_limit_s', 'Fo_half_limit_s', 'measured_limit_s', 'measured_over_formula'), rows)
    v['crossover'] = f(S.crossover_n(MDOT), 0)
    # 6. standby loss
    g = S.total_loss_conductance(10)
    c_tank = S.RHO * S.CP * S.VOL
    v['g_total'] = f(g, 2)
    v['tau_loss_d'] = f(c_tank / g / 86400.0, 1)
    v['loss_w_1'] = f((T_HOT - K(20.0)) * g, 1)
    v['loss_k_day'] = f((T_HOT - K(20.0)) * g / c_tank * 86400.0, 2)
    times, rr = S.simulate(10, [T_HOT] * 10, 0.0, T_COLD, 86400.0, out_dt=600.0, tau=1.0)
    _, rr0 = S.simulate(10, [T_HOT] * 10, 0.0, T_COLD, 86400.0, out_dt=600.0)
    last, last0 = rr[-1], rr0[-1]
    v['sb_mean'] = f(sum(last) / 10 - S.T0, 2)
    v['sb_drop'] = f(60.0 - (sum(last) / 10 - S.T0), 2)
    v['sb_lumped'] = f(S.standby_lumped(T_HOT, 86400.0) - S.T0, 2)
    v['sb_lumped_drop'] = f(60.0 - (S.standby_lumped(T_HOT, 86400.0) - S.T0), 2)
    v['sb_top'], v['sb_bot'] = f(last[0] - S.T0, 2), f(last[-1] - S.T0, 2)
    v['sb_top0'], v['sb_bot0'] = f(last0[0] - S.T0, 2), f(last0[-1] - S.T0, 2)
    v['sb_mid'] = f(last[4] - S.T0, 2)
    v['sb_mid0'] = f(last0[4] - S.T0, 2)
    write_csv(out / 'standby.csv', ('layer_from_top', 'with_buoyancy_C', 'without_buoyancy_C'), [(i + 1, f(a - S.T0, 3), f(b - S.T0, 3)) for i, (a, b) in enumerate(zip(last, last0))])
    # figures
    th = [0.01 * k for k in range(0, 121)]
    piston = [60.0 if x < 1.0 else 20.0 for x in th]
    lines = [{'name': f'{n} layers', 'x': th, 'y': [20.0 + 40.0 * S.chain_outlet(n, x) for x in th]} for n in (1, 5, 20)]
    lines.append({'name': 'piston flow (infinite layers)', 'x': th, 'y': piston, 'dash': '7 4'})
    svgplot.line_chart(out / 'l211_outlet.svg', lines, title='Outlet temperature of a tank of n layers', desc='Outlet temperature of a hot tank flushed with cold water, against the drawn volume as a fraction of the tank volume, for 1, 5 and 20 fully mixed layers in series and for piston flow. More layers keep the outlet hot for longer and make the drop steeper.',
                       x_label='drawn volume / tank volume', y_label='outlet temperature (C)')
    names = ('Buildings tau 1 s', 'Buildings tau 60 s', 'AixLib lambda_eff', 'conductivity x1000')
    ts = list(range(0, 3601, 60))
    svgplot.line_chart(out / 'l211_inversion.svg', [{'name': nm, 'x': ts, 'y': [curves[nm][1][int(t / 10)] for t in ts]} for nm in names],
                       title='Largest inversion between neighbouring layers', desc='Largest temperature difference with the lower layer warmer, between neighbouring layers of a 20 layer tank that starts with 60 C below 20 C, for four ways of modelling buoyancy, over one hour.',
                       x_label='time (s)', y_label='largest inversion (K)')


# ---- L3-5 ---------------------------------------------------------------------------------------------------------------------------------------------

CASES = (
    ('discharge_10', 10, -MDOT, 5400.0, {'tau': 1.0}, [T_HOT] * 10),
    ('discharge_20', 20, -MDOT, 5400.0, {'tau': 1.0}, [T_HOT] * 20),
    ('discharge_40', 40, -MDOT, 5400.0, {'tau': 1.0}, [T_HOT] * 40),
    ('enhanced_10', 10, -MDOT, 5400.0, {'tau': 1.0, 'enhanced': True}, [T_HOT] * 10),
    ('enhanced_20', 20, -MDOT, 5400.0, {'tau': 1.0, 'enhanced': True}, [T_HOT] * 20),
    ('standby_10', 10, 0.0, 86400.0, {'tau': 1.0}, [T_HOT] * 10),
    ('inversion_tau1', 20, 0.0, 7200.0, {'tau': 1.0}, [T_COLD] * 10 + [T_HOT] * 10),
    ('inversion_tau60', 20, 0.0, 7200.0, {'tau': 60.0}, [T_COLD] * 10 + [T_HOT] * 10),
)


def compare(tag, n, mdot, t_end, opt, start):
    """Largest difference (K) between the recorded omc layer temperatures and the Python run on the same grid; its time and layer."""
    times, omc, _ = read_omc(tag)
    step = times[1] - times[0]
    pt, pr = S.simulate(n, start, mdot, T_COLD, t_end, out_dt=step, **opt)
    worst = (0.0, 0.0, 0)
    for k, row in enumerate(omc):
        for i in range(n):
            d = abs(row[i] - pr[k][i])
            if d > worst[0]:
                worst = (d, times[k], i + 1)
    return worst, (times, omc, pt, pr)


def l3_5(out, v):
    rows = []
    for tag, n, mdot, t_end, opt, start in CASES:
        worst, _ = compare(tag, n, mdot, t_end, opt, start)
        rows.append((tag, n, sci1(worst[0]), f(worst[1], 0), worst[2]))
        v[f'cmp_{tag}'] = sci1(worst[0])
    v['cmp_max'] = sci1(max(float(r[2]) for r in rows))
    write_csv(out / 'omc_vs_python.csv', ('case', 'layers', 'largest_difference_K', 'at_time_s', 'at_layer'), rows)
    # which part of the model matters (discharge_10)
    rows = []
    steps = (('advection only', {'loss': False, 'cond': 0.0}), ('+ conduction between layers', {'loss': False}), ('+ loss through the insulation', {}), ('+ buoyancy (tau 1 s)', {'tau': 1.0}))
    for name, opt in steps:
        worst, _ = compare('discharge_10', 10, -MDOT, 5400.0, opt, [T_HOT] * 10)
        rows.append((name, sci1(worst[0])))
        v['abl_' + str(len(rows))] = sci1(worst[0]) if worst[0] < 1e-3 else f(worst[0], 4)
    write_csv(out / 'omc_ablation.csv', ('python model', 'largest_difference_K'), rows)
    # the standby loss of omc
    _, _, ql = read_omc('standby_10')
    v['ql_0'] = f(ql[0], 2)
    v['ql_24h'] = f(ql[-1], 2)
    v['ql_expect'] = f((T_HOT - K(20.0)) * S.total_loss_conductance(10), 2)
    # usable volume of the recorded runs
    rows = []
    for tag in ('discharge_10', 'enhanced_10', 'discharge_20', 'enhanced_20', 'discharge_40'):
        times, omc, ql = read_omc(tag)
        vol, q = S.usable_from_run(times, [r[0] for r in omc], -MDOT, T_THR)
        lo = min(min(r) for r in omc) - T_COLD
        hi = max(max(r) for r in omc) - T_HOT
        rows.append((tag, f(vol, 4), f(q / PISTON_J, 4), f(lo, 4), f(hi, 4)))
        v[f'omc_vol_{tag}'] = f(vol, 3)
        v[f'omc_hr_{tag}'] = f(q / PISTON_J, 3)
        v[f'omc_lo_{tag}'] = f(lo, 3)
        v[f'omc_hi_{tag}'] = f(hi, 3)
    write_csv(out / 'omc_usable.csv', ('case', 'usable_volume', 'heat_above_threshold_ratio', 'lowest_minus_20C_K', 'highest_minus_60C_K'), rows)
    ref_t, ref_tops, _ = discharge(200, tau=1.0)
    rv, rq = usable(ref_t, ref_tops)
    v['ref200_vol'] = f(rv, 3)
    v['ref200_hr'] = f(rq / PISTON_J, 3)
    # enhanced in Python at 10 layers
    et, eT, _ = discharge(10, tau=1.0, enhanced=True)
    ev, eq = usable(et, eT)
    v['py_enh10_vol'] = f(ev, 3)
    # chain of the same number of layers, ideal
    for n in (10, 20, 40):
        v[f'chain_{n}'] = f(S.usable_theta(n, FRAC), 3)
    # enhanced with a larger flow: does the third-order correction ever stay inside [20, 60]?  one more Python case, 40 layers
    et4, eT4, rr4 = discharge(40, tau=1.0, enhanced=True)
    ev4, _ = usable(et4, eT4)
    v['py_enh40_vol'] = f(ev4, 3)
    v['py_enh40_lo'] = f(min(min(r) for r in rr4) - T_COLD, 3)
    v['py_enh40_hi'] = f(max(max(r) for r in rr4) - T_HOT, 3)
    # outlet curves
    tm, om10, _ = read_omc('discharge_10')
    _, en10, _ = read_omc('enhanced_10')
    th = [MDOT * t / (S.RHO * S.VOL) for t in tm]
    pist = [(60.0 if x < 1.0 else 20.0) for x in th]
    ref = [ref_tops[int(t / 10)] - S.T0 for t in tm]
    svgplot.line_chart(out / 'l35_outlet.svg', [
        {'name': 'omc Stratified, 10 segments', 'x': th, 'y': [r[0] - S.T0 for r in om10]},
        {'name': 'omc StratifiedEnhanced, 10 segments', 'x': th, 'y': [r[0] - S.T0 for r in en10]},
        {'name': 'Python 200 layers', 'x': th, 'y': ref},
        {'name': 'piston flow', 'x': th, 'y': pist, 'dash': '7 4'}],
        title='Outlet temperature of Buildings storage tanks', desc='Outlet temperature of a 1 cubic metre tank flushed with 20 C water, from omc runs of Buildings Stratified and StratifiedEnhanced with 10 segments, a Python run with 200 layers, and piston flow, against the drawn volume. The enhanced model is closer to the 200 layer curve.',
        x_label='drawn volume / tank volume', y_label='outlet temperature (C)')


def build(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    values = {}
    l2_11(out, values)
    l3_5(out, values)
    return values


# value keys that the pages quote; build_figures.py --check finds every one of them in CHAPTERS as a whole word
CLAIM_KEYS = (
    'tank_turnover', 'th_1', 'th_1_pct', 'hr_1', 'th_2', 'hr_2', 'order_2', 'th_5', 'hr_5', 'th_10', 'hr_10', 'order_10', 'th_20', 'hr_20', 'order_20',
    'th_40', 'hr_40', 'order_40', 'th_80', 'hr_80', 'order_80', 'th_160', 'hr_160', 'order_160', 'th_320', 'hr_320', 'order_320', 'th_1000', 'hr_1000',
    'rk_diff_40', 'real_10', 'real_10_diff', 'real_40', 'real_40_diff', 'slow_10', 'slow_turnover_h', 'z75', 'sq_10', 'sq_320',
    'dnum_10', 'dnum_ratio_10', 'dx_10', 'dnum_40', 'dnum_ratio_40', 'dx_40', 'dnum_100', 'dnum_ratio_100', 'dx_100', 'dnum_1000', 'dnum_ratio_1000', 'dx_1000',
    'alpha_w', 'sm_s_25_v', 'sm_s_25_q', 'sm_u_25_v', 'sm_u_25_q', 'sm_m_25_v', 'sm_m_25_q', 'sm_s_30_v', 'sm_s_30_q', 'sm_u_30_v', 'sm_u_30_q',
    'sm_m_30_v', 'sm_m_30_q', 'sm_s_35_v', 'sm_s_35_q', 'sm_u_35_v', 'sm_u_35_q', 'sm_m_35_v', 'sm_m_35_q', 'sm_s_45_v', 'sm_s_45_q', 'sm_s_50_v', 'sm_s_50_q',
    'strat_piston_ratio', 'strat_half_mj', 'strat_total_mj',
    'inv_cond_end', 'inv_cond_top', 'inv_cond_bot', 'inv_cond_up', 'inv_b1_t1', 'inv_b1_t01', 'inv_b1_end', 'inv_b1_top', 'inv_b1_bot',
    'inv_b60_t1', 'inv_b60_end', 'inv_b60_top', 'inv_b60_bot', 'inv_b600_end', 'inv_b600_top', 'inv_b600_bot', 'inv_b600_up',
    'inv_aix_t1', 'inv_aix_t01', 'inv_aix_end', 'inv_aix_top', 'inv_aix_bot', 'inv_keff_t1', 'inv_keff_t01', 'inv_keff_end', 'inv_keff_end2', 'inv_keff_top', 'inv_keff_bot',
    'inv_avg_t1', 'inv_avg_t01', 'inv_avg_end', 'inv_avg_top', 'inv_avg_bot',
    'geq_b_10', 'geq_a_10', 'geq_k_10', 'geq_b_400', 'geq_a_400', 'geq_k_400', 'eu_10_11_k', 'eu_100_11_k',
    'cl_form_10', 'cl_meas_10', 'cl_ratio_10', 'cl_adv_100', 'cl_form_100', 'cl_meas_100', 'cl_ratio_100', 'crossover',
    'g_total', 'tau_loss_d', 'loss_w_1', 'loss_k_day', 'sb_mean', 'sb_lumped', 'sb_top', 'sb_bot', 'sb_top0', 'sb_bot0', 'sb_mid', 'sb_mid0',
    'cmp_discharge_10', 'cmp_discharge_20', 'cmp_discharge_40', 'cmp_enhanced_10', 'cmp_enhanced_20', 'cmp_standby_10', 'cmp_inversion_tau1',
    'cmp_inversion_tau60', 'cmp_max', 'abl_1', 'abl_2', 'abl_3', 'abl_4', 'ql_0', 'ql_expect',
    'omc_vol_discharge_10', 'omc_vol_enhanced_10', 'omc_vol_discharge_20', 'omc_vol_enhanced_20', 'omc_vol_discharge_40', 'omc_hi_enhanced_10',
    'ref200_vol', 'py_enh10_vol', 'chain_10', 'chain_20', 'chain_40', 'py_enh40_vol',
)
# quoted as a magnitude of a negative number
ABS_KEYS = ('slow_10_diff', 'omc_lo_enhanced_10')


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
