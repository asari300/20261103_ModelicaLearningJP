#!/usr/bin/env python3
"""Optimization deep dive, missing topics A (S157): L2-9 constraints in practice, L1-12 stopping rules / units / starting points,
L1-13 validation of an identified model, L3-9 parallel evaluation, L2-10 optimal experiment design, L2-11 optimization under uncertainty.

The computations are in src/Python/optimization/{constraints,startstop,validate,parallel,oed,robust}.py (standard library only).  This module writes
data/optimization-extra-a/ (CSV and README) and says which numbers and table rows the six pages must contain.  Other data/ folders are read, never written.
Random numbers are random.Random(seed).random() only.  Wall clock times of the parallel page are NOT written (they depend on the machine);
`python3 src/Python/optimization/parallel.py` prints them.

    python3 src/Python/figures/fig_optimization_extra_a.py --rows      # print the table rows and numbers of the pages
"""
import csv
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
import constraints  # noqa: E402
import gpbo  # noqa: E402
import kkt  # noqa: E402
import oed  # noqa: E402
import parallel  # noqa: E402
import robust  # noqa: E402
import search  # noqa: E402
import startstop  # noqa: E402
import svgplot  # noqa: E402
import validate  # noqa: E402

TOPIC = 'optimization-extra-a'
OPT = 'book/deep-dive/optimization/'
CHAPTERS = tuple(OPT + n for n in ('l2-9-constraints.md', 'l1-12-stop-scale-start.md', 'l1-13-validate-fit.md', 'l3-9-parallel.md', 'l2-10-experiment-design.md', 'l2-11-uncertain-opt.md'))


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def sci(x, d=1):
    """1.4e-2 style without a leading zero in the exponent (the way the pages write it)."""
    m, e = f'{x:.{d}e}'.split('e')
    return f'{m}e{int(e)}'


def pct(x, d=2):
    return f'{100.0 * x:.{d}f}'


def table_rows(rows):
    return ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows]


# --- L2-9 ---------------------------------------------------------------------------------------------------------------

NAMES = {'circle': '円', 'xcap': 'x 上限', 'ylow': 'y 下限', 'line': '直線'}


def constraints_part(out):
    cons = constraints.constraints()
    # 1. infeasible against feasible: mu * violation
    mus = (10.0, 100.0, 1e3, 1e4, 1e5)
    feas, infe = [], []
    for mu in mus:
        _, v1, _ = constraints.penalty_solution(['circle'], mu)
        _, v2, _ = constraints.penalty_solution(['circle', 'line'], mu)
        feas.append((mu, v1['circle']))
        infe.append((mu, max(v2.values())))
    write_csv(out / 'cons_infeasible.csv', ('mu', 'feasible_violation', 'feasible_mu_times_violation', 'infeasible_max_violation', 'infeasible_mu_times_violation'),
              [(f'{a:g}', f'{b:.3e}', f'{a * b:.4f}', f'{d:.4f}', f'{c * d:.1f}') for (a, b), (c, d) in zip(feas, infe)])
    inf_rows = table_rows([(f'{a:g}', sci(b), f'{a * b:.3f}', f'{d:.3f}', f'{c * d:.0f}') for (a, b), (c, d) in zip(feas, infe)])
    # 2. smallest heater limit for a temperature requirement
    room = kkt.Room()
    caps_needed = [(t, constraints.minimum_cap(room, t)) for t in (19.0, 20.0, 20.5, 21.0)]
    write_csv(out / 'cons_min_cap.csv', ('t_min', 'min_cap_kw'), [(f'{t:g}', f'{c:.3f}') for t, c in caps_needed])
    cap_rows = table_rows([(f'{t:g}', f'{c:.2f}') for t, c in caps_needed])
    # 3. guess, check, fix on P with three constraints
    sub = {n: cons[n] for n in ('circle', 'xcap', 'ylow')}
    rounds, ok = constraints.guess_check_fix(sub)
    write_csv(out / 'cons_rounds_p.csv', ('round', 'active', 'x', 'y', 'multipliers', 'worst_violation'),
              [(i, '+'.join(r['active']), f"{r['x'][0]:.4f}", f"{r['x'][1]:.4f}", ' '.join(f"{n}={v:.4f}" for n, v in r['lam'].items()), f"{r['violation']:.4f}") for i, r in enumerate(rounds)])
    p_rows = table_rows([(i, ' + '.join(NAMES[n] for n in r['active']) or '（なし）', f"{r['x'][0]:.4f}", f"{r['x'][1]:.4f}",
                          ', '.join(f"{NAMES[n]} {v:.4f}" for n, v in r['lam'].items()) or '-', f"{r['violation']:.4f}") for i, r in enumerate(rounds)])
    # 4. the room with 192 bounds
    rrounds, _, rok, up, low, nu = constraints.room_active_set(room, 6.0)
    write_csv(out / 'cons_rounds_room.csv', ('round', 'upper', 'lower', 'worst_violation', 'most_negative_multiplier', 'cost'),
              [(i, r['upper'], r['lower'], f"{r['violation']:.3f}", f"{r['min_multiplier']:.4f}", f"{r['cost']:.4f}") for i, r in enumerate(rrounds)])
    room_rows = table_rows([(i, r['upper'], f"{r['violation']:.2f}", f"{r['min_multiplier']:.4f}", f"{r['cost']:.4f}") for i, r in enumerate(rrounds)])
    cap_study = []
    for cap in (4.0, 5.0, 6.0, 7.0, 8.0, 10.0):
        rr, q, okc, u, l, n = constraints.room_active_set(room, cap)
        cap_study.append((cap, len(rr), len(u), len(l), rr[-1]['cost'], sum(n.values())))
    write_csv(out / 'cons_caps.csv', ('cap_kw', 'rounds', 'upper_active', 'lower_active', 'cost', 'multiplier_sum'),
              [(f'{c:g}', r, u, l, f'{j:.4f}', f'{s:.3f}') for c, r, u, l, j, s in cap_study])
    caps_rows = table_rows([(f'{c:g}', r, u, f'{j:.4f}', f'{s:.3f}') for c, r, u, l, j, s in cap_study])
    # 5. a weakly active constraint: read by the slack, read by the multiplier
    weak = []
    for cx in (0.80, 0.8152, 0.8153, 0.8162, 0.83):
        c2 = constraints.constraints(cx)
        s2 = {n: c2[n] for n in ('circle', 'xcap', 'ylow')}
        rr, _ = constraints.guess_check_fix(s2)
        last = rr[-1]
        slack = cx - last['x'][0]
        lam = last['lam'].get('xcap', 0.0)
        weak.append((cx, last['x'][0], slack, lam))
    write_csv(out / 'cons_weak.csv', ('cx', 'x', 'slack', 'multiplier', 'active_by_slack_1e-3', 'active_by_multiplier_1e-6'),
              [(f'{cx:g}', f'{x:.5f}', f'{s:.5f}', f'{lam:.6f}', int(s <= 1e-3), int(lam > 1e-6)) for cx, x, s, lam in weak])
    weak_rows = table_rows([(f'{cx:g}', f'{x:.5f}', sci(s, 1) if s > 1e-12 else '0', f'{lam:.6f}', '有効' if s <= 1e-3 else '無効', '有効' if lam > 1e-6 else '無効') for cx, x, s, lam in weak])
    # 6. the unit of a constraint
    scales = (0.1, 1.0, 10.0, 1000.0)
    unit = []
    for s in scales:
        _, v, _ = constraints.penalty_solution(['circle'], 100.0, scale=s)
        unit.append((s, v['circle']))
    write_csv(out / 'cons_scale.csv', ('scale', 'violation_original_units'), [(f'{s:g}', f'{v:.4e}') for s, v in unit])
    unit_rows = table_rows([(f'{s:g}', sci(v, 2)) for s, v in unit])
    return {'cons_inf_rows': inf_rows, 'cons_cap_rows': cap_rows, 'cons_p_rows': p_rows, 'cons_room_rows': room_rows, 'cons_caps_rows': caps_rows, 'cons_weak_rows': weak_rows,
            'cons_unit_rows': unit_rows, 'cons_room_rounds': str(len(rrounds)), 'cons_room_upper': str(len(up)), 'cons_room_cost': f'{rrounds[-1]["cost"]:.4f}',
            'cons_room_nu': f'{sum(nu.values()):.3f}'}


# --- L1-12 --------------------------------------------------------------------------------------------------------------

def startstop_part(out):
    ts, y = search.data()
    hist = startstop.descent_history(ts, y)
    stop_rows, stop_csv = [], []
    for tol in (1e-2, 1e-4, 1e-6):
        table = {r['rule']: r for r in startstop.stop_table(hist, tol)}
        stop_csv.append((f'{tol:g}', *[x for rule in ('gradient', 'step', 'f change') for x in (table[rule]['iteration'], f"{table[rule]['error']:.2e}")]))
        stop_rows.append((sci(tol, 0), *[x for rule in ('gradient', 'step', 'f change') for x in (table[rule]['iteration'], sci(table[rule]['error']))]))
    write_csv(out / 'stop_rules.csv', ('tolerance', 'gradient_iter', 'gradient_error', 'step_iter', 'step_error', 'fchange_iter', 'fchange_error'), stop_csv)
    units = startstop.unit_study(ts, y)
    write_csv(out / 'stop_units.csv', ('scale', 'abs_iter', 'abs_error', 'rel_iter', 'rel_error'), [(f"{r['scale']:g}", r['abs_iter'], f"{r['abs_err']:.2e}", r['rel_iter'], f"{r['rel_err']:.2e}") for r in units])
    unit_rows = table_rows([(f"{r['scale']:g}", r['abs_iter'] if r['abs_iter'] < 1000 else '1000（上限）', sci(r['abs_err']) if r['abs_err'] else '0', r['rel_iter'], sci(r['rel_err'])) for r in units])
    st = startstop.start_study(ts, y)
    names = {'gn': 'ガウス・ニュートン法（素）', 'gn-damped': 'ガウス・ニュートン法（半減）', 'bfgs': 'BFGS（対数の変数）', 'nelder-mead': 'Nelder–Mead 法（対数の変数）'}
    write_csv(out / 'start_grid.csv', ('method', 'succeeded', 'failed', 'median_iterations_of_successes', 'max_iterations_of_successes'),
              [(m, 49 - len(v['fail']), len(v['fail']), f"{statistics.median(v['iters']):g}", max(v['iters'])) for m, v in st.items()])
    start_rows = table_rows([(names[m], 49 - len(v['fail']), len(v['fail']), f"{statistics.median(v['iters']):g}", max(v['iters'])) for m, v in st.items()])
    fails = set(st['gn']['fail'])
    map_rows = []
    for g0 in startstop.G_STARTS:
        map_rows.append((f'{g0:g}', *['×' if (g0, c0) in fails else '○' for c0 in startstop.C_STARTS]))
    write_csv(out / 'start_map_gn.csv', ('G0',) + tuple(f'C0={c:g}' for c in startstop.C_STARTS), map_rows)
    map_rows = table_rows(map_rows)
    bfgs_fail = ', '.join(f'({g:g}, {c:g})' for g, c in st['bfgs']['fail'])
    return {'stop_rows': table_rows(stop_rows), 'unit_rows': unit_rows, 'start_rows': start_rows, 'map_rows': map_rows, 'bfgs_fail': bfgs_fail,
            'descent_iters': str(len(hist) - 1)}


# --- L1-13 --------------------------------------------------------------------------------------------------------------

def validate_part(out):
    rows_csv, rows_md = [], []
    studies = {}
    for lag in validate.LAGS:
        s = validate.study(lag)
        studies[lag] = s
        rows_csv.append((f'{lag:g}', f"{s['median_rms']:.4f}", f"{s['median_r1']:.3f}", f"{s['median_dw']:.3f}", f"{s['flag_r1']:.3f}", f"{s['flag_dw']:.3f}",
                         f"{s['median_g']:.2f}", f"{s['median_c']:.0f}", f"{s['cover_g']:.3f}", f"{s['cover_c']:.3f}", f"{s['mean_kurt']:.3f}"))
        rows_md.append((f'{lag:g}', f"{s['median_rms']:.3f}", f"{s['median_r1']:.2f}", f"{s['median_dw']:.2f}", pct(s['flag_r1'], 0), pct(s['flag_dw'], 0),
                        f"{s['median_g']:.1f}", f"{s['median_c'] / 1e6:.3f}", pct(s['cover_g'], 0), pct(s['cover_c'], 0)))
    write_csv(out / 'valid_residuals.csv', ('lag_s', 'median_rms_k', 'median_lag1_autocorr', 'median_durbin_watson', 'share_flagged_by_r1', 'share_flagged_by_dw',
                                            'median_G', 'median_C', 'coverage_G', 'coverage_C', 'mean_excess_kurtosis'), rows_csv)
    cv = validate.cv_table()
    write_csv(out / 'valid_cv.csv', ('model', 'blocked_rms_k', 'interleaved_rms_k'), [(r['model'], f"{r['blocked']:.4f}", f"{r['interleaved']:.4f}") for r in cv])
    label = {'poly1': '多項式 1 次', 'poly2': '多項式 2 次', 'poly3': '多項式 3 次', 'poly4': '多項式 4 次', 'poly6': '多項式 6 次', '1R1C': '1R1C'}
    cv_rows = table_rows([(label[r['model']], f"{r['blocked']:.3f}", f"{r['interleaved']:.3f}") for r in cv])
    ex = studies[0.0]
    return {'valid_rows': table_rows(rows_md), 'cv_rows': cv_rows, 'valid_band': f"{ex['band']:.2f}", 'valid_sd_g': pct(ex['median_sd_g']), 'valid_sd_c': pct(ex['median_sd_c']),
            'valid_exact_cover_g': pct(ex['cover_g'], 0), 'valid_exact_cover_c': pct(ex['cover_c'], 0), 'valid_kurt': f"{ex['mean_kurt']:.1f}", 'valid_seeds': str(validate.N_SEEDS)}


# --- L3-9 ---------------------------------------------------------------------------------------------------------------

def parallel_part(out):
    de = {}
    for prob in ('rastrigin', 'room'):
        de[prob] = parallel.synchronous_study(prob)
    write_csv(out / 'par_de.csv', ('problem', 'variant', 'evaluations', 'median', 'worst', 'best'),
              [(p, v, r['evals'], f"{r['median']:.4f}", f"{r['worst']:.4f}", f"{r['best']:.4f}") for p, d in de.items() for v, r in d.items()])
    de_rows = table_rows([(p_name, v_name, d[v]['evals'], f"{d[v]['median']:.2f}", f"{d[v]['worst']:.2f}")
                          for p, p_name in (('rastrigin', 'Rastrigin（2 変数）'), ('room', '部屋（2 つの重み）')) for d in [de[p]] for v, v_name in (('immediate', '即時に置き換える'), ('deferred', '世代ごとに置き換える'))])
    bo = {}
    for prob in ('rastrigin', 'room'):
        bo[prob] = parallel.batch_study(prob)
    write_csv(out / 'par_bo.csv', ('problem', 'batch', 'believer', 'rounds', 'median', 'worst', 'best'),
              [(p, r['batch'], int(r['believer']), r['rounds'], f"{r['median']:.4f}", f"{r['worst']:.4f}", f"{r['best']:.4f}") for p, rs in bo.items() for r in rs])
    bo_rows = table_rows([(p_name, '1' if r['batch'] == 1 else '4（信じる値で埋める）' if r['believer'] else '4（上位 4 点）', r['rounds'], f"{r['median']:.2f}", f"{r['worst']:.2f}")
                          for p, p_name in (('rastrigin', 'Rastrigin（2 変数）'), ('room', '部屋（2 つの重み）')) for r in bo[p]])
    # deterministic part of the pool run: the same result and the number of evaluations (the times are not written)
    import multiprocessing
    serial = parallel.de(parallel.saa_cost, parallel.BOUNDS, 12, 4, 157, mapper=map)
    with multiprocessing.Pool(2) as pool:
        pooled = parallel.de(parallel.saa_cost, parallel.BOUNDS, 12, 4, 157, mapper=pool.map)
    write_csv(out / 'par_equal.csv', ('quantity', 'value'), [('evaluations', serial[2]), ('best_cost', f'{serial[1]:.6f}'), ('best_cap_kw', f'{serial[0][0]:.4f}'),
                                                             ('best_log10_w', f'{serial[0][1]:.4f}'), ('pool_result_identical', int(serial == pooled))])
    rounds_rows = table_rows([(w, math.ceil(12 / w), f'{11 * math.ceil(12 / w)}', f'{12 * 11}') for w in (1, 2, 4, 12)])
    return {'par_de_rows': de_rows, 'par_bo_rows': bo_rows, 'par_rounds_rows': rounds_rows, 'par_equal': str(int(serial == pooled)), 'par_evals': str(serial[2]),
            'par_equal_cap': f'{serial[0][0]:.2f}', 'par_best_cost': f'{serial[1]:.1f}'}


# --- L2-10 --------------------------------------------------------------------------------------------------------------

def oed_part(out):
    table = oed.design_table()
    write_csv(out / 'oed_designs.csv', ('design', 'mean_power_w', 'det_F', 'sd_G_pct', 'sd_C_pct', 'cond_J', 'corr'),
              [(r['design'], f"{r['mean_w']:.0f}", f"{r['det_f']:.3e}", pct(r['sd_g'], 3), pct(r['sd_c'], 3), f"{r['cond']:.3f}", f"{r['corr']:.3f}") for r in table])
    label = {'constant 1500 W (L1-3)': '一定 1500 W（基準）', 'constant 3000 W': '一定 3000 W', 'one pulse, first 3 h at 3000 W': '最初の 3 時間だけ 3000 W',
             'square wave, period 3 h': '矩形波（周期 3 h、0 / 3000 W）', 'square wave, period 6 h': '矩形波（周期 6 h、0 / 3000 W）', 'random 0 / 3000 W (seed 157)': '乱数の 0 / 3000 W（種 157）'}
    design_rows = table_rows([(label[r['design']], f"{r['mean_w']:.0f}", pct(r['sd_g']), pct(r['sd_c']), f"{r['cond']:.2f}", f"{r['corr']:.2f}") for r in table])
    scan, best = oed.period_scan()
    write_csv(out / 'oed_periods.csv', ('period_s', 'det_F', 'sd_G_pct', 'sd_C_pct'), [(r['period'], f"{r['det_f']:.3e}", pct(r['sd_g'], 3), pct(r['sd_c'], 3)) for r in scan])
    period_rows = table_rows([(r['period'], pct(r['sd_g']), pct(r['sd_c'])) for r in scan if r['period'] in (1200, 2400, 4800, 7200, 10800, 14400, 21600)])
    energy = oed.energy_table()
    write_csv(out / 'oed_energy.csv', ('power_w', 'hours', 'allowed', 'sd_G_pct', 'sd_C_pct', 'cond_J'),
              [(f"{r['power_w']:.0f}", f"{r['hours']:g}", int(r['allowed']), pct(r['sd_g'], 3), pct(r['sd_c'], 3), f"{r['cond']:.3f}") for r in energy])
    energy_rows = table_rows([(f"{r['power_w']:.0f}", f"{r['hours']:g}", '○' if r['allowed'] else '上限超え', pct(r['sd_g']), pct(r['sd_c']), f"{r['cond']:.2f}") for r in energy])
    length = oed.length_table()
    write_csv(out / 'oed_length.csv', ('hours', 'energy_kwh', 'sd_G_pct', 'sd_C_pct'), [(r['hours'], f"{r['energy_kwh']:g}", pct(r['sd_g'], 3), pct(r['sd_c'], 3)) for r in length])
    length_rows = table_rows([(r['hours'], f"{r['energy_kwh']:g}", pct(r['sd_g']), pct(r['sd_c'])) for r in length])
    mc_const, mc_pulse = oed.monte_carlo(oed.constant(1500.0)), oed.monte_carlo(oed.pulse(3000.0, 3.0))
    write_csv(out / 'oed_montecarlo.csv', ('design', 'predicted_sd_G_pct', 'predicted_sd_C_pct', 'mc_sd_G_pct', 'mc_sd_C_pct'),
              [('constant 1500 W', pct(table[0]['sd_g'], 3), pct(table[0]['sd_c'], 3), pct(mc_const['sd_g'], 3), pct(mc_const['sd_c'], 3)),
               ('3 h at 3000 W', pct(table[2]['sd_g'], 3), pct(table[2]['sd_c'], 3), pct(mc_pulse['sd_g'], 3), pct(mc_pulse['sd_c'], 3))])
    mc_rows = table_rows([('一定 1500 W', pct(table[0]['sd_g']), pct(table[0]['sd_c']), pct(mc_const['sd_g']), pct(mc_const['sd_c'])),
                          ('3 時間だけ 3000 W', pct(table[2]['sd_g']), pct(table[2]['sd_c']), pct(mc_pulse['sd_g']), pct(mc_pulse['sd_c']))])
    return {'oed_design_rows': design_rows, 'oed_period_rows': period_rows, 'oed_energy_rows': energy_rows, 'oed_length_rows': length_rows, 'oed_mc_rows': mc_rows,
            'oed_best_period': str(best), 'oed_tau': f'{ident_tau():.0f}'}


def ident_tau():
    return oed.ident.C / oed.ident.G


# --- L2-11 --------------------------------------------------------------------------------------------------------------

def robust_part(out):
    rows, perfect = robust.compare()
    write_csv(out / 'rob_rules.csv', ('rule', 'cap_kw', 'mean_cost', 'p95_cost', 'worst_cost', 'share_within_limit'),
              [(r['rule'], f"{r['cap']:g}", f"{r['mean']:.1f}", f"{r['p95']:.1f}", f"{r['worst']:.1f}", f"{r['within']:.4f}") for r in rows])
    label = {'nominal': '公称の R = 3 だけ', 'mean': '標本平均（SAA）', 'worst': '最悪の場合', 'chance': '確率制約（90 %）'}
    rule_rows = table_rows([(label[r['rule']], f"{r['cap']:g}", f"{r['mean']:.0f}", f"{r['p95']:.0f}", f"{r['worst']:.0f}", pct(r['within'], 0)) for r in rows])
    study = robust.sample_size_study()
    write_csv(out / 'rob_sample_size.csv', ('n', 'median_cap_kw', 'min_cap_kw', 'max_cap_kw', 'median_out_of_sample_mean_cost'),
              [(r['n'], f"{r['median_cap']:g}", f"{r['min_cap']:g}", f"{r['max_cap']:g}", f"{r['median_loss']:.1f}") for r in study])
    size_rows = table_rows([(r['n'], f"{r['median_cap']:g}", f"{r['min_cap']:g}〜{r['max_cap']:g}", f"{r['median_loss']:.0f}") for r in study])
    best_by_r = [(r, min(robust.CAPS, key=lambda c: robust.day(c, r)[0])) for r in (2.0, 3.0, 4.0)]
    write_csv(out / 'rob_by_r.csv', ('R', 'best_cap_kw'), [(f'{r:g}', f'{c:g}') for r, c in best_by_r])
    by_r_rows = table_rows([(f'{r:g}', f'{c:g}', f'{robust.day(c, r)[0]:.0f}') for r, c in best_by_r])
    return {'rob_rule_rows': rule_rows, 'rob_size_rows': size_rows, 'rob_by_r_rows': by_r_rows, 'rob_perfect': f'{perfect:.0f}', 'rob_test': '2000', 'rob_limit': f'{robust.LIMIT:g}',
            'rob_kappa': f'{robust.KAPPA:g}'}


def build(out):
    out = Path(out)
    values = {}
    for part in (constraints_part, startstop_part, validate_part, parallel_part, oed_part, robust_part):
        values.update(part(out))
    (out / 'claims.json').write_text(json.dumps(CLAIMS(values), ensure_ascii=False, indent=0) + '\n', encoding='utf-8')
    (out / 'README.md').write_text(README, encoding='utf-8')
    return values


README = '\n'.join([
    '# data/optimization-extra-a', '',
    'Results of six pages of the optimization deep dive written to fill gaps found by the S149 audit (L2-9 constraints in practice, L1-12 stopping rules, units and starting points, L1-13 validation of an identified model, L3-9 parallel evaluation, L2-10 optimal experiment design, L2-11 optimization under uncertainty), standard library Python only.', '',
    '- How: `python3 src/Python/figures/fig_optimization_extra_a.py` (about 2 minutes). Code: src/Python/optimization/constraints.py, startstop.py, validate.py, parallel.py, oed.py, robust.py.',
    '- Random numbers: `random.Random(seed).random()` only (seeds 157 and up, 33 for the L1-3 data); the differential evolution and the batch Bayesian optimization of parallel.py draw integers from random() so that they do not depend on the Python version. The values were produced with Python 3.14.7. The batch Bayesian optimization and the Metropolis-free parts also depend on exp, log, erf and sqrt of the platform to the last bit; a different libm can in principle flip one choice. The CSV files keep 2 to 4 digits.',
    '- Wall clock times of the parallel page are not here (they depend on the machine, the load and the process start method). `python3 src/Python/optimization/parallel.py` prints a table; par_equal.csv keeps what does not depend on the machine: the same result with a pool as with map, and the number of evaluations.',
    '- cons_*.csv: problem P of L2-2 with more constraints, the 96 interval room of L3-4 with 0 <= q <= cap. start_*.csv, stop_*.csv: the sum of squares of the chapter 33 room (seed 33 data). valid_*.csv: noise realisations 157000 and up. oed_*.csv: the 1R1C room with a piecewise constant heater input. rob_*.csv: the heater limit of the chapter 36 room with an uncertain insulation R in [2, 4] K/kW. par_*.csv: differential evolution and Bayesian optimization on the rooms of L2-6.',
    '- claims.json: the strings that the six pages must contain (CLAIMS of this module); tests/test_optimization_extra_a.py reads it, build_figures.py --check keeps it equal to a fresh build.', ''])


def CLAIMS(values):
    claims = []
    for key, value in values.items():
        if key.endswith('_rows'):
            claims += value
    seen = []
    for c in claims:
        if c not in seen:
            seen.append(c)
    return seen + SCALARS(values)


def SCALARS(values):
    """Numbers that the prose quotes (the tables are covered by the rows).  Filled in with the pages."""
    return [values[k] for k in SCALAR_KEYS]


SCALAR_KEYS = ('cons_room_cost', 'cons_room_nu', 'valid_band', 'valid_sd_g', 'valid_sd_c', 'valid_exact_cover_g', 'valid_exact_cover_c', 'valid_kurt', 'valid_seeds',
               'par_equal_cap', 'par_best_cost', 'par_evals', 'oed_tau', 'oed_best_period', 'rob_perfect', 'rob_test', 'rob_limit', 'rob_kappa')


if __name__ == '__main__':
    if '--rows' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for name, value in build(Path(tmp)).items():
                print(f'## {name}')
                print('\n'.join(value) if isinstance(value, list) else value)
    else:
        svgplot.main(build, TOPIC)
