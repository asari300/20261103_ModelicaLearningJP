#!/usr/bin/env python3
"""Optimization deep dive, missing topics B (S160): L2-12 mixed integer, L2-13 state estimation, L1-14 multi-fidelity and reinforcement learning,
L1-15 event noise and sensitivities through hierarchy and events, L3-10 more commercial tools, L3-11 automatic differentiation and FMI 3.0.

The computations are in src/Python/optimization/{mixedint,estimate,multifid,eventnoise,autodiff}.py (standard library only).  This module writes data/optimization-extra-b/
(CSV and README) and says which numbers and table rows the six pages must contain.  The omc_*.csv files and provenance.json are written by
src/Modelica/optimization-experiments/refresh_optimization_extra_b.py (omc 1.27.2, run on the local machine); this module copies them and never calls omc.
Random numbers are random.Random(seed).random() only.  Wall clock times are never written (the costs are counted in time steps and evaluations).

    python3 src/Python/figures/fig_optimization_extra_b.py --rows      # print the table rows and numbers of the pages
"""
import csv
import json
import math
import shutil
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
import adjoint  # noqa: E402
import autodiff  # noqa: E402
import constraints  # noqa: E402
import estimate  # noqa: E402
import eventnoise  # noqa: E402
import kkt  # noqa: E402
import mixedint  # noqa: E402
import mpcday  # noqa: E402
import multifid  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'optimization-extra-b'
SOURCE = ROOT / 'data' / TOPIC
OPT = 'book/deep-dive/optimization/'
CHAPTERS = tuple(OPT + n for n in ('l2-12-mixed-integer.md', 'l2-13-state-estimation.md', 'l1-14-multifidelity-rl.md', 'l1-15-noise-events.md', 'l3-10-commercial-more.md', 'l3-11-ad-fmi3.md'))
SEED0 = 160000


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def sci(x, d=1):
    m, e = f'{x:.{d}e}'.split('e')
    return f'{m}e{int(e)}'


def table_rows(rows):
    return ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows]


def med_range(values, d=3):
    m, lo, hi = estimate.spread(values)
    return f'{m:.{d}f}（{lo:.{d}f}〜{hi:.{d}f}）'


# --- L2-12 mixed integer ------------------------------------------------------------------------------------------------

def mixed_part(out):
    room = kkt.Room()
    continuous = constraints.room_active_set(room, mixedint.CAP)[0][-1]['cost']
    scale_csv, scale_rows = [], []
    for nb in (6, 8, 12, 16, 24):
        d = mixedint.Design(nb)
        r = mixedint.branch_and_bound(d)
        brute = mixedint.brute_force(d)[0] if nb <= 16 else None
        agree = '一致' if brute is not None and abs(brute - r['cost']) < 1e-9 else ('全探索せず' if brute is None else '不一致')
        gap = 100.0 * (r['cost'] - r['root_bound']) / r['cost']
        scale_csv.append((nb, 2 ** nb, r['nodes'], f"{r['root_bound']:.4f}", f"{r['cost']:.4f}", f"{r['heuristic_cost']:.4f}", f"{r['rounded_cost']:.2f}", f'{gap:.1f}', agree))
        scale_rows.append((nb, f'{2 ** nb:,}', r['nodes'], f"{r['root_bound']:.2f}", f"{r['cost']:.2f}", f'{gap:.0f}', agree))
    write_csv(out / 'mi_scale.csv', ('blocks', 'leaves', 'nodes', 'relaxation_bound', 'optimum', 'best_threshold_rounding', 'round_at_half', 'gap_percent', 'brute_force'), scale_csv)
    d12 = mixedint.Design(12)
    z0, root = mixedint.relax(d12, {})
    best = mixedint.branch_and_bound(d12)
    pattern_rows = [(f'{2 * b}〜{2 * b + 2}', f'{z0[b]:.2f}', int(best['z'][b])) for b in range(12)]
    write_csv(out / 'mi_pattern.csv', ('hours', 'relaxed_z', 'integer_z'), [(h, z, i) for h, z, i in pattern_rows])
    rule_rows, rule_csv = [], []
    for rule, order, label in (('first', 'depth', '番号の若い変数・深さ優先'), ('most-fractional', 'depth', '0.5 に近い変数・深さ優先'), ('first', 'best', '番号の若い変数・下限の小さい順'),
                               ('most-fractional', 'best', '0.5 に近い変数・下限の小さい順')):
        r = mixedint.branch_and_bound(d12, rule, order)
        rule_csv.append((rule, order, r['nodes'], f"{r['cost']:.4f}"))
        rule_rows.append((label, r['nodes'], f"{r['cost']:.2f}"))
    write_csv(out / 'mi_rules.csv', ('branch_rule', 'order', 'nodes', 'optimum'), rule_csv)
    res_csv, res_rows = [], []
    for res in (2.0, 2.5, 3.0, 3.5, 4.0):
        d = mixedint.Design(12, resistance=res)
        r = mixedint.branch_and_bound(d)
        off = sum(1 for v in r['z'] if v < 0.5)
        res_csv.append((f'{res:g}', r['nodes'], f"{r['root_bound']:.4f}", f"{r['cost']:.4f}", off))
        res_rows.append((f'{res:g}', r['nodes'], f"{r['root_bound']:.1f}", f"{r['cost']:.1f}", off))
    write_csv(out / 'mi_resistance.csv', ('R', 'nodes', 'relaxation_bound', 'optimum', 'blocks_off'), res_csv)
    off12 = sum(1 for v in best['z'] if v < 0.5)
    return {'mi_scale_rows': table_rows(scale_rows), 'mi_rule_rows': table_rows(rule_rows), 'mi_res_rows': table_rows(res_rows),
            'mi_continuous': f'{continuous:.2f}', 'mi_rounded': f"{best['rounded_cost']:.1f}", 'mi_heuristic': f"{best['heuristic_cost']:.1f}", 'mi_off': str(off12),
            'mi_pattern': ''.join(str(int(v)) for v in best['z'])}


# --- L2-13 state estimation ---------------------------------------------------------------------------------------------

def estimate_part(out):
    seeds = [estimate.SEED0 + k for k in range(30)]
    data = [estimate.truth(s) for s in seeds]
    raw = [estimate.rms([y - t for y, t in zip(ys, temps)]) for ys, temps, _ in data]
    open_loop = [estimate.rms([a - t for a, t in zip(estimate.open_loop(ys), temps)]) for ys, temps, _ in data]
    kf_rows, kf_csv = [], []
    for sd in (0.001, 3.0, 15.0, 75.0, 300.0):
        rt, rd = [], []
        for ys, temps, ds in data:
            f, _ = estimate.kalman(ys, sd)
            rt.append(estimate.rms([f[j][0][0] - temps[j] for j in range(estimate.N_SAMPLES)]))
            rd.append(estimate.rms([f[j][0][1] - ds[j] for j in range(estimate.N_SAMPLES)]))
        kf_csv.append((sd, *estimate.spread(rt), *estimate.spread(rd)))
        kf_rows.append((f'{sd:g}', med_range(rt), med_range(rd, 0)))
    write_csv(out / 'est_kf.csv', ('sd_d_w_per_sample', 'rms_t_median', 'rms_t_min', 'rms_t_max', 'rms_d_median', 'rms_d_min', 'rms_d_max'),
              [(f'{a:g}', *[f'{v:.4f}' for v in r]) for a, *r in kf_csv])
    base_rows = [('測定そのもの', med_range(raw), '（推定しない）'), ('モデルだけ（フィードバックなし）', med_range(open_loop), '（推定しない）')]
    # moving horizon estimation: equal to the filter with the arrival cost, and without it
    ks = (24, 36)
    eq_max = 0.0
    err = {}
    for n in (3, 6, 12, 36):
        for arrival in (True, False):
            vals = []
            for ys, temps, ds in data:
                kf = estimate.kalman(ys)
                for k in ks:
                    t_hat, d_hat = estimate.mhe(ys, k, n, kf, arrival)
                    vals.append(abs(d_hat - ds[k]))
                    if arrival:
                        eq_max = max(eq_max, abs(t_hat - kf[0][k][0][0]), abs(d_hat - kf[0][k][0][1]))
            err[(n, arrival)] = statistics.median(vals), max(vals)
    write_csv(out / 'est_mhe.csv', ('window_samples', 'arrival_cost', 'median_abs_error_d_w', 'max_abs_error_d_w'),
              [(n, int(a), f'{v[0]:.2f}', f'{v[1]:.2f}') for (n, a), v in err.items()])
    kf_med = statistics.median(abs(estimate.kalman(ys)[0][k][0][1] - ds[k]) for ys, _, ds in data for k in ks)
    mhe_rows = [(n, f'{err[(n, True)][0]:.0f}', f'{err[(n, False)][0]:.0f}', f'{err[(n, False)][1]:.0f}') for n in (3, 6, 12, 36)]
    # EKF with an unknown conductance G (C known), against the batch Gauss-Newton fit of G alone
    ekf_csv, ekf_rows = [], []
    sets = []
    for s in seeds:
        rng = estimate.random.Random(s)
        sets.append([estimate.ident.response(t) + estimate.ident.noise(rng) for t in estimate.ident.sample_times()])
    sd_filter = None
    for g0 in (25.0, 60.0, 150.0):
        ge, gb, sds = [], [], []
        for ys in sets:
            g, sdg, _ = estimate.ekf_g(ys, g0)
            ge.append(g)
            gb.append(estimate.batch_g(ys, g0))
            sds.append(sdg)
        worst = max(abs(a - b) for a, b in zip(ge, gb))
        ekf_csv.append((g0, statistics.median(ge), statistics.median(gb), worst, statistics.median(sds), statistics.stdev(math.log(v) for v in ge)))
        ekf_rows.append((f'{g0:g}', f'{statistics.median(ge):.2f}', f'{statistics.median(gb):.2f}', f'{worst:.2f}'))
        if g0 == 60.0:
            sd_filter = (statistics.median(sds), statistics.stdev(math.log(v) for v in ge), statistics.stdev(math.log(v) for v in gb))
    write_csv(out / 'est_ekf.csv', ('start_G', 'ekf_median_G', 'batch_median_G', 'max_abs_diff_G', 'ekf_reported_sd_lnG', 'ekf_actual_sd_lnG'),
              [(f'{a:g}', f'{b:.3f}', f'{c:.3f}', f'{dd:.3f}', f'{e:.5f}', f'{f:.5f}') for a, b, c, dd, e, f in ekf_csv])
    return {'est_base_rows': table_rows(base_rows), 'est_kf_rows': table_rows(kf_rows), 'est_mhe_rows': table_rows(mhe_rows), 'est_ekf_rows': table_rows(ekf_rows),
            'est_eq': sci(max(eq_max, 1e-16), 0), 'est_kf_med': f'{kf_med:.0f}', 'est_sd_rep': f'{sd_filter[0]:.4f}', 'est_sd_act': f'{sd_filter[1]:.4f}', 'est_sd_batch': f'{sd_filter[2]:.4f}'}


# --- L1-14 multi-fidelity and reinforcement learning --------------------------------------------------------------------

def multifid_part(out):
    fine_steps, n_cand = multifid.steps(multifid.FINE), 200
    screen_rows, screen_csv = [], []
    old = multifid.COARSE
    try:
        for dt in (1.0, 0.5):
            multifid.COARSE = dt
            runs = [multifid.screening(n_cand, SEED0 + k) for k in range(30)]
            rho = [r['rho'] for r in runs]
            for k in (1, 5, 10):
                reg = [r['regret'][k] for r in runs]
                hit = sum(r['hit'][k] for r in runs)
                steps_used = n_cand * multifid.steps(dt) + k * fine_steps
                screen_csv.append((dt, k, f'{statistics.median(rho):.3f}', f'{min(rho):.3f}', f'{statistics.median(reg):.2f}', f'{max(reg):.2f}', hit, steps_used, n_cand * fine_steps))
                screen_rows.append((f'{dt:g}', f'{statistics.median(rho):.2f}（最小 {min(rho):.2f}）', k, f'{statistics.median(reg):.1f}', f'{max(reg):.1f}', f'{hit}/30', f'{steps_used:,}'))
    finally:
        multifid.COARSE = old
    write_csv(out / 'mf_screen.csv', ('coarse_dt_h', 'top_k', 'spearman_median', 'spearman_min', 'regret_median', 'regret_max', 'best_in_top_k_of_30', 'steps_used', 'steps_all_fine'), screen_csv)
    fine_best = statistics.median(min(multifid.cost(a, b, multifid.FINE) for a, b in multifid.designs(n_cand, SEED0 + k)) for k in range(30))
    # two level Nelder-Mead from 10 random starts, with the coarse model of 0.5 h
    multifid.COARSE = 0.5
    try:
        rng = estimate.random.Random(SEED0)
        lo, hi = mpcday.LOG_W
        starts = [(lo + (hi - lo) * rng.random(), lo + (hi - lo) * rng.random()) for _ in range(10)]
        tl = [multifid.two_level_search(s) for s in starts]
    finally:
        multifid.COARSE = old
    nc, nf2, nf = (statistics.median(r[k] for r in tl) for k in ('coarse_evals', 'fine_after_coarse', 'fine_only'))
    ratio = nc / (nf - nf2)
    gap = max(abs(r['j_two_level'] - r['j_fine_only']) for r in tl)
    write_csv(out / 'mf_twolevel.csv', ('start', 'coarse_evals', 'fine_after_coarse', 'fine_only', 'j_two_level', 'j_fine_only', 'j_coarse_optimum_on_fine'),
              [(i, r['coarse_evals'], r['fine_after_coarse'], r['fine_only'], f"{r['j_two_level']:.2f}", f"{r['j_fine_only']:.2f}", f"{r['j_coarse_optimum_on_fine']:.1f}") for i, r in enumerate(tl)])
    two_rows = [('0.5 h のモデルで探す', f'{nc:g}', f'{nc * multifid.steps(0.5):,.0f}'), ('その解から 0.25 h のモデルで探す', f'{nf2:g}', f'{nf2 * fine_steps:,.0f}'),
                ('0.25 h のモデルだけで探す', f'{nf:g}', f'{nf * fine_steps:,.0f}')]
    # tabular reinforcement learning on the 1 h room
    p = multifid.table(3.0)
    dp = multifid.run_policy(multifid.dynamic_programming(p), 3.0)
    mpc = multifid.run_mpc(3.0)
    wrong = {r: multifid.run_policy(multifid.dynamic_programming(multifid.table(r)), 3.0) for r in (1.5, 2.0, 4.0)}
    cps = (100, 1000, 10000, 100000)
    seeds = [SEED0 + k for k in range(10)]
    runs = {c: [] for c in cps}
    for s in seeds:
        snaps = multifid.q_learning(p, cps[-1], s, set(cps))
        for c in cps:
            runs[c].append(multifid.run_policy(snaps[c], 3.0))
    write_csv(out / 'rl_curve.csv', ('episodes', 'j_median', 'j_min', 'j_max', 'seeds'), [(c, *[f'{v:.1f}' for v in estimate.spread(runs[c])], len(seeds)) for c in cps])
    write_csv(out / 'rl_reference.csv', ('policy', 'j'), [('dynamic programming (model known)', f'{dp:.1f}'), ('one-step MPC of chapter 36 (w = 0.002)', f'{mpc:.1f}')] + [(f'dynamic programming with R = {r:g} in the model', f'{v:.1f}') for r, v in wrong.items()])
    rl_rows = [(f'Q 学習 {c:,} 日', f'{estimate.spread(runs[c])[0]:.0f}', f'{estimate.spread(runs[c])[1]:.0f}〜{estimate.spread(runs[c])[2]:.0f}') for c in cps]
    rl_rows += [('動的計画法（モデルが分かっている）', f'{dp:.0f}', '-'), ('1 ステップ MPC（36 章の w = 0.002）', f'{mpc:.0f}', '-')]
    rl_rows += [(f'動的計画法（モデルの R が {r:g}、実際は 3）', f'{v:.0f}', '-') for r, v in wrong.items()]
    return {'mf_screen_rows': table_rows(screen_rows), 'mf_two_rows': table_rows(two_rows), 'mf_rl_rows': table_rows(rl_rows),
            'mf_fine_best': f'{fine_best:.0f}', 'mf_ratio': f'{ratio:.1f}', 'mf_two_gap': f'{gap:.1e}'.replace('e-0', 'e-'),
            'mf_x_coarse': f'{statistics.median(r["x_coarse"][0] for r in tl):.2f}', 'mf_x_fine': f'{statistics.median(r["x_fine"][0] for r in tl):.2f}',
            'mf_j_coarse_on_fine': f'{statistics.median(r["j_coarse_optimum_on_fine"] for r in tl):.0f}', 'mf_j_fine': f'{statistics.median(r["j_fine_only"] for r in tl):.0f}'}


# --- L1-15 events and noise ---------------------------------------------------------------------------------------------

def event_part(out):
    starts = [19.5 + 0.1 * i for i in range(11)]
    cases = ((0.25, 'step end', 'ステップの終わりで判定（0.25 h）'), (0.05, 'step end', 'ステップの終わりで判定（0.05 h）'), (0.25, 'located', '切り替えの時刻を求める（0.25 h）'))
    ref_ps, ref_j = eventnoise.sweep(dt=0.05, detect='located')
    stats_csv, stats_rows = [], []
    for dt, detect, label in cases:
        ps, js = eventnoise.sweep(dt=dt, detect=detect)
        big = sum(abs(b - a) > 1.0 for a, b in zip(js, js[1:]))
        f = lambda p, dt=dt, detect=detect: eventnoise.day(p, dt, detect)[0]
        zero = [abs(eventnoise.central_difference(f, p, 1e-3)) < 1e-9 for p in ps[::10]]
        res = [eventnoise.gradient_descent(f, s) for s in starts]
        stop = sum(k <= 2 for _, k, _ in res)
        diff = statistics.median(abs(a - b) for a, b in zip(js, ref_j))
        stats_csv.append((dt, detect, big, f'{sum(zero) / len(zero):.3f}', stop, f'{diff:.1f}', f'{min(js):.2f}'))
        stats_rows.append((label, big, f'{100.0 * sum(zero) / len(zero):.0f}', f'{stop}/{len(starts)}'))
    write_csv(out / 'ev_staircase.csv', ('dt_h', 'detect', 'jumps_over_1_yen_of_400', 'zero_gradient_share', 'descents_stopped_in_2_iterations', 'median_diff_to_dt_0.05_located', 'min_j'), stats_csv)
    fd_rows, fd_csv = [], []
    for p in (19.6, 20.0, 20.3):
        for dt, detect, label in cases:
            f = lambda q, dt=dt, detect=detect: eventnoise.day(q, dt, detect)[0]
            vals = [eventnoise.central_difference(f, p, h) for h in (1e-1, 1e-2, 1e-3, 1e-4)]
            fd_csv.append((p, dt, detect, *[f'{v:.2f}' for v in vals]))
            if p == 19.6:
                fd_rows.append((label, *[f'{v:.1f}' for v in vals]))
    write_csv(out / 'ev_fd.csv', ('p', 'dt_h', 'detect', 'h_0.1', 'h_0.01', 'h_0.001', 'h_0.0001'), fd_csv)
    ad_rows, ad_csv = [], []
    f = lambda q: eventnoise.day(q, 0.25, 'located')[0]
    for p in (19.6, 20.0, 20.3):
        ad = autodiff.thermostat_gradient(p, 0.25, 'located')
        fd = eventnoise.central_difference(f, p, 1e-4)
        stepend = autodiff.thermostat_gradient(p, 0.25, 'step end')
        ad_csv.append((p, f'{ad:.4f}', f'{fd:.4f}', f'{stepend:.1f}'))
        ad_rows.append((f'{p:g}', f'{ad:.2f}', f'{fd:.2f}', f'{stepend:.0f}'))
    write_csv(out / 'ev_ad.csv', ('p', 'ad_located', 'central_difference_h1e-4', 'ad_step_end'), ad_csv)
    # omc rows (read from the CSVs the refresh script wrote)
    with (SOURCE / 'omc_hier.csv').open(newline='', encoding='utf-8') as fh:
        hier = list(csv.DictReader(fh))
    hier_rows = [('最上位の G', 'あり（`$Sensitivities.G.T`）', hier[0]['ida_G_dT_dG_k'], hier[0]['rel_error']),
                 ('部品へ渡した G（`wall(G = G)`）', 'あり（`$Sensitivities.G.wall.T`）', hier[1]['ida_G_dT_dG_k'], hier[1]['rel_error']),
                 ('部品の中だけの `wall.G`', 'なし', '-', '-')]
    with (SOURCE / 'omc_event_sens.csv').open(newline='', encoding='utf-8') as fh:
        ev = list(csv.DictReader(fh))
    ev_rows = []
    for r in ev:
        if r['parameter'] in ('G', 'Tlow') and r['time_s'] in ('172.8', '3024', '21600'):
            ev_rows.append((f"`{r['parameter']}`", r['time_s'], r['ida'], r['fd_h1e-3'], r['fd_h1e-4']))
    ev_rows = [tuple(c if c != '0' else '0' for c in row) for row in ev_rows]
    return {'ev_stats_rows': table_rows(stats_rows), 'ev_fd_rows': table_rows(fd_rows), 'ev_ad_rows': table_rows(ad_rows), 'ev_hier_rows': table_rows(hier_rows),
            'ev_event_rows': table_rows(ev_rows)}


# --- L3-11 automatic differentiation and FMI 3.0 ------------------------------------------------------------------------

def ad_part(out):
    n = 8
    p = adjoint.test_point(n)
    ref = adjoint.Room(96, n).gradient_adjoint(p)
    scale = max(abs(v) for v in ref)
    g_ad = autodiff.room_gradient(p)
    gap_ad = max(abs(a - b) for a, b in zip(g_ad, ref)) / scale
    rows, csv_rows = [], []
    for h in (1e-1, 1e-3, 1e-5, 1e-7, 1e-9, 1e-11, 1e-13):
        g_fd = adjoint.Room(96, n).gradient_fd(p, central=True, step=h)
        gap = max(abs(a - b) for a, b in zip(g_fd, ref)) / scale
        csv_rows.append((h, f'{gap:.3e}'))
        rows.append((sci(h, 0), sci(gap, 1)))
    write_csv(out / 'ad_fd_error.csv', ('h', 'max_relative_gap_to_adjoint'), csv_rows)
    n96 = adjoint.test_point(96)
    ref96 = adjoint.Room(96, 96).gradient_adjoint(n96)
    gap96 = max(abs(a - b) for a, b in zip(autodiff.room_gradient(n96), ref96)) / max(abs(v) for v in ref96)
    write_csv(out / 'ad_summary.csv', ('quantity', 'value'), [('ad_gap_n8', f'{gap_ad:.3e}'), ('ad_gap_n96', f'{gap96:.3e}'), ('ad_runs_n8', n), ('ad_runs_n96', 96)])
    # omc rows
    with (SOURCE / 'omc_tunable_probe.csv').open(newline='', encoding='utf-8') as fh:
        probe = list(csv.DictReader(fh))
    probe_rows = [(r['written as'].replace('|', '/'), r['causality'], r['variability']) for r in probe]
    with (SOURCE / 'omc_fmi3_export.csv').open(newline='', encoding='utf-8') as fh:
        fmi3 = list(csv.DictReader(fh))[0]['result']
    return {'ad_fd_rows': table_rows(rows), 'ad_probe_rows': table_rows(probe_rows), 'ad_gap_n8': sci(gap_ad, 0), 'ad_gap_n96': sci(gap96, 0), 'ad_fmi3_message': fmi3}


# --- L3-10 commercial tools (public documents only, nothing executed) ---------------------------------------------------

COMMERCIAL = (
    # tool, what the public document says, source number, read level
    ('Amesim', '製品ページは、性能の最適化と設計空間の探索を機能に挙げる。算法の名前はない', 832, '本文'),
    ('Amesim', '設計探索の紹介（2016 年）は、実験計画、NLPQL か遺伝的アルゴリズムによる最適化、Monte Carlo によるロバスト性の評価を挙げる', 833, '本文'),
    ('MapleSim', '解析と最適化の紹介は、Maple の数学の道具で、同調質量ダンパの最適な値を求める', 834, '本文'),
    ('MapleSim', 'モデルの当てはめの例は、測定値から Maple の最適化の道具で最良のパラメータを求める', 835, '本文'),
    ('Maple', 'Optimization パッケージは線形・二次・非線形の計画と最小二乗を解く。`LPSolve` は整数計画を受け付け、`NLPSolve` は限られた場合に大域探索を持つ', 836, '本文'),
    ('Dymola', '最新版のページは、較正・掃引・Monte Carlo・最適化の設定の保存と、最適化の画面の改良を挙げる。標準の版で最適化できるパラメータは 3 つまで、それ以上は Optimization の option が要る', 837, '本文'),
    ('Dymola', '2026x の記述は、ODE の随伴微分を解析的に作り `fmi3GetAdjointDerivative` を効率よくすると書く', 837, '本文'),
    ('Dymola', 'DLR の Optimization ライブラリ（開発元の SCIL のページ）は、連続と離散のパラメータ、複数の運転点、最適制御、並列の評価を挙げる。販売元は LTX と Dassault Systemes', 838, '本文'),
)


def commercial_part(out):
    write_csv(out / 'commercial_b.csv', ('tool', 'public_document_says', 'source', 'read_level'), [(t, s, n, lvl) for t, s, n, lvl in COMMERCIAL])
    rows = [(t, s, f'[{n}]（{lvl}）') for t, s, n, lvl in COMMERCIAL]
    return {'com_rows': table_rows(rows)}


def build(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if SOURCE.resolve() != out.resolve():
        for path in sorted(SOURCE.glob('omc_*.csv')) + [SOURCE / 'provenance.json']:
            shutil.copyfile(path, out / path.name)
    values = {}
    for part in (mixed_part, estimate_part, multifid_part, event_part, ad_part, commercial_part):
        values.update(part(out))
    prov = json.loads((SOURCE / 'provenance.json').read_text(encoding='utf-8'))
    (out / 'claims.json').write_text(json.dumps(CLAIMS(values), ensure_ascii=False, indent=0) + '\n', encoding='utf-8')
    (out / 'README.md').write_text(README.replace('OMC', prov['omc']).replace('DATE', prov['date']), encoding='utf-8')
    return values


README = '\n'.join([
    '# data/optimization-extra-b', '',
    'Results of six pages of the optimization deep dive written to fill gaps found by the S149 audit (L2-12 mixed integer optimization, L2-13 state estimation, L1-14 multi-fidelity models and reinforcement learning, L1-15 noise from events and sensitivities through hierarchy and events, L3-10 more commercial tools, L3-11 automatic differentiation and FMI 3.0), standard library Python only except for the omc files.', '',
    '- How: `python3 src/Python/figures/fig_optimization_extra_b.py` (about 2 minutes). Code: src/Python/optimization/mixedint.py, estimate.py, multifid.py, eventnoise.py, autodiff.py.',
    '- omc_*.csv and provenance.json: written by `python3 src/Modelica/optimization-experiments/refresh_optimization_extra_b.py` (OMC, run on DATE, local, not CI). The figure module copies them and never calls omc. They hold the sensitivities of OpenModelica through a component hierarchy and through events, the variability that omc exports, and the answer of omc to an FMI 3.0 export. No FMU was executed.',
    '- Random numbers: `random.Random(seed).random()` only (seeds 160000 and up). The Q-learning, the Kalman filter data and the candidate sets use 10 or 30 seeds and the tables give the median and the range. The values were produced with Python 3.14.7; the CSV files keep 2 to 5 digits.',
    '- No wall clock times: the costs of the multi-fidelity page are counted in time steps and evaluations, the branch and bound in relaxations solved.',
    '- mi_*.csv: the on / off heater of the room of L3-4 (blocks of the day, 0 or 6 kW). est_*.csv: the 1R1C room of L1-3 with an unmeasured heat gain. mf_*.csv and rl_*.csv: the room of chapter 36 at two time steps, and a table of Q-learning on the 1 h room. ev_*.csv: a thermostat room. ad_*.csv: dual numbers on the room of L2-3. commercial_b.csv: what public documents say (nothing executed).',
    '- claims.json: the strings that the six pages must contain (CLAIMS of this module); tests/test_optimization_extra_b.py reads it, build_figures.py --check keeps it equal to a fresh build.', ''])


def CLAIMS(values):
    claims = []
    for key, value in values.items():
        if key.endswith('_rows'):
            claims += value
    seen = []
    for c in claims:
        if c not in seen:
            seen.append(c)
    return seen + [values[k] for k in SCALAR_KEYS]


SCALAR_KEYS = ('mi_continuous', 'mi_rounded', 'mi_heuristic', 'mi_off', 'mi_pattern', 'est_eq', 'est_kf_med', 'est_sd_rep', 'est_sd_act', 'est_sd_batch',
               'mf_fine_best', 'mf_ratio', 'mf_x_coarse', 'mf_x_fine', 'mf_j_coarse_on_fine', 'mf_j_fine', 'ad_gap_n8', 'ad_gap_n96')


if __name__ == '__main__':
    if '--rows' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for name, value in build(Path(tmp)).items():
                print(f'## {name}')
                print('\n'.join(value) if isinstance(value, list) else value)
    else:
        svgplot.main(build, TOPIC)
