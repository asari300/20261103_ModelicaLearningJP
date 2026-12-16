#!/usr/bin/env python3
"""Optimization deep dive, level 2, third set (S142): L2-5 Bayesian estimation, L2-6 Gaussian processes and Bayesian optimization, L2-8 NSGA-II.

The computations are in src/Python/optimization/bayes.py, gpbo.py, nsga2.py and mpcday.py (standard library only).  This module writes
data/optimization-l2c/ (CSV and SVG; a folder of its own because build_figures.py --check treats extra files in a module's folder as stale)
and says which numbers the three pages must contain.  data/optimization/ and data/optimization-om/ are read, never written.  It takes about
25 seconds.  The random numbers are random.Random(seed).random() only, except differential_evolution of L1-6 (sample and randrange), whose
sequence can change with the Python version.

    python3 src/Python/figures/fig_optimization_l2c.py --rows      # print the table rows of the pages
"""
import csv
import json
import math
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
import bayes  # noqa: E402
import gpbo  # noqa: E402
import nsga2  # noqa: E402

TOPIC = 'optimization-l2c'
CHAPTERS = ('book/deep-dive/optimization/l2-5-bayes.md', 'book/deep-dive/optimization/l2-6-gp-bo.md', 'book/deep-dive/optimization/l2-8-nsga2.md')
METHOD_LABELS = {'random': '乱択', 'nelder-mead': 'Nelder–Mead 法', 'de': '差分進化', 'ei': 'ベイズ最適化（EI、ℓ = 0.2）',
                 'ucb': 'ベイズ最適化（信頼上限）', 'ei-ml': 'ベイズ最適化（EI、ℓ を尤度で選ぶ）', 'ei-small': 'ベイズ最適化（EI、ℓ = 0.05）'}


def sci(x, digits=1):
    return f'{x:.{digits}e}'


def below(x, bound):
    """'< bound' for a value that is rounding noise; refuses a value that is not below the bound."""
    if not x < bound:
        raise AssertionError(f'{x:g} is not below {bound:g}')
    return f'< {bound:.0e}'


def mag(x):
    """The power of ten just above x ('< 1e-14'), for a value decided by rounding (its digits would change with the platform)."""
    return f'< 1e{math.ceil(math.log10(max(x, 1e-300))):+03d}'


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def triple(t, digits=1):
    """'median（min〜max）' of a (median, min, max) tuple."""
    return f'{t[0]:.{digits}f}（{t[1]:.{digits}f}〜{t[2]:.{digits}f}）'


def spread_int(values):
    """'median（min〜max）' of small whole numbers."""
    return f'{nsga2.median(values):g}（{min(values):g}〜{max(values):g}）'


def pct(x, digits=1):
    return f'{100.0 * x:.{digits}f}'


def triple_pct(values, digits=1):
    return f'{pct(nsga2.median(values), digits)}（{pct(min(values), digits)}〜{pct(max(values), digits)}）'


# --- L2-5 ---------------------------------------------------------------------------------------------------------------

def bayes_part(out):
    lin = bayes.linear_study()
    write_csv(out / 'bayes_linear.csv', ('window_s', 'points', 'sd_G_flat_pct', 'sd_C_flat_pct', 'sd_G_prior_pct', 'sd_C_prior_pct', 'tikhonov_gap', 'mle_G', 'mle_C', 'map_G', 'map_C'),
              [(r['window'], r['points'], f"{100 * r['flat_sd_g']:.2f}", f"{100 * r['flat_sd_c']:.2f}", f"{100 * r['post_sd_g']:.2f}", f"{100 * r['post_sd_c']:.2f}",
                below(r['tikhonov_gap'], 1e-9), f"{r['mle_g']:.2f}", f"{r['mle_c']:.0f}", f"{r['map_g']:.2f}", f"{r['map_c']:.0f}") for r in lin])
    lin_rows = [f"| {r['window']} | {r['points']} | {100 * r['flat_sd_g']:.2f} | {100 * r['post_sd_g']:.2f} | {100 * r['flat_sd_c']:.2f} | {100 * r['post_sd_c']:.2f} |" for r in lin]
    fit_rows = [f"| {r['window']} | {r['mle_g']:.2f} | {r['mle_c']:.0f} | {r['map_g']:.2f} | {r['map_c']:.0f} |" for r in lin]
    prop = bayes.proposal_study()
    write_csv(out / 'bayes_proposals.csv', ('proposal', 'acceptance', 'ess_lnG', 'ess_lnC', 'autocorr_time_lnG'),
              [(r['proposal'], f"{r['acceptance']:.4f}", f"{r['ess_g']:.1f}", f"{r['ess_c']:.1f}", f"{r['tau_g']:.1f}") for r in prop])
    names = {'iso0.02': '等方、刻み 0.02', 'iso0.1': '等方、刻み 0.1', 'iso0.4': '等方、刻み 0.4', 'iso1.5': '等方、刻み 1.5', 'tuned': '線形近似の共分散の形'}
    prop_rows = [f"| {names[r['proposal']]} | {100 * r['acceptance']:.1f} | {r['ess_g']:.0f} | {r['ess_c']:.0f} | {r['tau_g']:.0f} |" for r in prop]
    pc = bayes.posterior_chains()
    sm = bayes.summarize(pc['chains'], pc['cov'])
    th, cov = pc['map'], pc['cov']
    lin_sd = [math.sqrt(cov[0][0]), math.sqrt(cov[1][1])]
    lin_corr = cov[0][1] / (lin_sd[0] * lin_sd[1])
    z = bayes.Z90
    g_lin = (math.exp(th[0] - z * lin_sd[0]), math.exp(th[0] + z * lin_sd[0]))
    c_lin = (math.exp(th[1] - z * lin_sd[1]), math.exp(th[1] + z * lin_sd[1]))
    write_csv(out / 'bayes_posterior.csv', ('quantity', 'samples', 'linear'),
              [('sd_lnG', f"{sm['sd'][0]:.3f}", f'{lin_sd[0]:.3f}'), ('sd_lnC', f"{sm['sd'][1]:.4f}", f'{lin_sd[1]:.4f}'), ('corr', f"{sm['corr']:.2f}", f'{lin_corr:.2f}'),
               ('G_05', f"{sm['g_lo']:.1f}", f'{g_lin[0]:.1f}'), ('G_50', f"{sm['g_med']:.1f}", ''), ('G_95', f"{sm['g_hi']:.1f}", f'{g_lin[1]:.1f}'),
               ('C_05', f"{sm['c_lo']:.0f}", f'{c_lin[0]:.0f}'), ('C_95', f"{sm['c_hi']:.0f}", f'{c_lin[1]:.0f}'),
               ('axis_sd_long', f"{sm['axis_sd'][0]:.3f}", ''), ('axis_sd_short', f"{sm['axis_sd'][1]:.4f}", ''), ('rhat_lnG', f"{pc['rhat_g']:.3f}", ''),
               ('rhat_lnC', f"{pc['rhat_c']:.3f}", ''), ('ess_lnG', f"{pc['ess_g']:.0f}", ''), ('ess_lnC', f"{pc['ess_c']:.0f}", '')])
    post_rows = [f"| ln G の標準偏差 | {sm['sd'][0]:.2f} | {lin_sd[0]:.2f} |", f"| ln C の標準偏差 | {sm['sd'][1]:.3f} | {lin_sd[1]:.3f} |",
                 f"| ln G と ln C の相関 | {sm['corr']:.2f} | {lin_corr:.2f} |",
                 f"| G の 90 % 区間 W/K | {sm['g_lo']:.1f}〜{sm['g_hi']:.1f} | {g_lin[0]:.1f}〜{g_lin[1]:.1f} |",
                 f"| C の 90 % 区間 J/K | {sm['c_lo']:.0f}〜{sm['c_hi']:.0f} | {c_lin[0]:.0f}〜{c_lin[1]:.0f} |"]
    pooled = [s for c in pc['chains'] for s in c][::60]
    svgplot.scatter_chart(
        out / 'bayes_samples.svg',
        [{'name': 'posterior samples', 'x': [s[0] for s in pooled], 'y': [s[1] for s in pooled], 'color': '#9db4cf'},
         {'name': 'true value', 'x': [bayes.TRUTH[0]], 'y': [bayes.TRUTH[1]], 'color': '#c1121f'},
         {'name': 'MAP', 'x': [th[0]], 'y': [th[1]], 'color': '#1f6fb2'}],
        title='Posterior samples of ln G and ln C from the first 3600 s of the chapter 33 data',
        desc='Samples of a random walk Metropolis chain for the 1R1C room fitted to the first 7 points (3600 s). ln C is narrow (about 0.05) while ln G spreads over more than a factor of 7 and the cloud leans to the long side, a ridge; the true value and the maximum a posteriori point are marked.',
        x_label='ln G (G in W/K)', y_label='ln C (C in J/K)')
    seeds = bayes.reproducibility()
    write_csv(out / 'bayes_seeds.csv', ('seed', 'mean_lnG', 'sd_lnG', 'acceptance'), [(r['seed'], f"{r['mean']:.3f}", f"{r['sd']:.3f}", f"{r['acceptance']:.3f}") for r in seeds])
    seed_rows = [f"| {r['seed']} | {r['mean']:.2f} | {r['sd']:.2f} | {100 * r['acceptance']:.1f} |" for r in seeds]
    nul = bayes.null_study()
    write_csv(out / 'bayes_null.csv', ('quantity', 'value'), [('axis_sd_1', f"{nul['axis_sd'][0]:.3f}"), ('axis_sd_2', f"{nul['axis_sd'][1]:.4f}"), ('axis_sd_3', f"{nul['axis_sd'][2]:.4f}"),
                                                              ('sd_along_null', f"{nul['sd_along_null']:.3f}"), ('prior_sd', f"{nul['prior_sd']:.1f}"), ('axis1_direction', ' '.join(f'{v:.2f}' for v in nul['axis_null'])),
                                                              ('acceptance', f"{nul['acceptance']:.3f}"), ('samples', nul['n'])])
    null_rows = [f"| 1（ほぼ (1, 1, 1) の向き） | {nul['axis_sd'][0]:.3f} |", f"| 2 | {nul['axis_sd'][1]:.4f} |", f"| 3 | {nul['axis_sd'][2]:.4f} |"]
    cov_ = bayes.coverage_study()
    write_csv(out / 'bayes_coverage.csv', ('quantity', 'value'), [(k, f'{v:.4f}' if isinstance(v, float) else v) for k, v in cov_.items()])
    cov_rows = [f"| 90 % 区間に真値が入った回数（G） | {cov_['hits_g']} / {cov_['runs']} | {cov_['hits_lin_g']} / {cov_['runs']} |",
                f"| 90 % 区間に真値が入った回数（C） | {cov_['hits_c']} / {cov_['runs']} | {cov_['hits_lin_c']} / {cov_['runs']} |"]
    err_rows = [f"| ln G の誤差の中央値 | {cov_['median_err_mle_g']:.2f} | {cov_['median_err_mean_g']:.2f} |", f"| ln G の誤差の最大 | {cov_['max_err_mle_g']:.2f} | {cov_['max_err_mean_g']:.2f} |",
                f"| ln C の誤差の中央値 | {cov_['median_err_mle_c']:.3f} | {cov_['median_err_mean_c']:.3f} |"]
    return {'bayes_lin_rows': lin_rows, 'bayes_fit_rows': fit_rows, 'bayes_prop_rows': prop_rows, 'bayes_post_rows': post_rows, 'bayes_seed_rows': seed_rows,
            'bayes_null_rows': null_rows, 'bayes_cov_rows': cov_rows, 'bayes_err_rows': err_rows,
            'bayes_axis_ratio': f"{sm['axis_ratio']:.0f}", 'bayes_g_ratio': f"{sm['g_hi_over_lo']:.1f}", 'bayes_rhat': f"{pc['rhat_g']:.3f}・{pc['rhat_c']:.3f}",
            'bayes_ess': f"{pc['ess_g']:.0f}・{pc['ess_c']:.0f}", 'bayes_accept': f"{100 * sum(pc['acceptance']) / len(pc['acceptance']):.1f}",
            'bayes_null_sd': f"{nul['sd_along_null']:.2f}", 'bayes_null_n': str(nul['n']), 'bayes_cov_width': f"{cov_['median_width_g']:.1f}",
            'bayes_steps': str(bayes.STEPS), 'bayes_burn': str(bayes.BURN), 'bayes_sigma': f'{bayes.SIGMA:.3f}', 'bayes_runs': str(cov_['runs'])}


# --- L2-6 ---------------------------------------------------------------------------------------------------------------

def gp_part(out):
    fmin, _ = gpbo.room_minimum()
    demo = gpbo.demo_1d()
    lo_y, hi_y = 1100.0, 2400.0
    clamp = lambda v: min(hi_y, max(lo_y, v))
    grid = [round(-4.0 + 4.7 * x, 4) for x in demo['grid']]
    write_csv(out / 'gp_demo.csv', ('log10_w', 'J_true', 'mean_start', 'sd_start', 'mean_end', 'sd_end'),
              [(g, f'{t:.1f}', f'{a:.1f}', f'{b:.1f}', f'{c:.1f}', f'{d:.1f}') for g, t, a, b, c, d in
               zip(grid, demo['truth'], demo['start'][0], demo['start'][1], demo['end'][0], demo['end'][1])])
    pick_rows = []
    for k, p in enumerate(demo['picks'], 1):
        pick_rows.append(f"| {k} | {-4.0 + 4.7 * p['x']:.2f} | {p['mean']:.0f} | {p['sd']:.0f} | {p['ei']:.0f} | {p['j']:.0f} |")
    write_csv(out / 'gp_demo_picks.csv', ('step', 'log10_w', 'posterior_mean', 'posterior_sd', 'expected_improvement', 'J'),
              [(k, f"{-4.0 + 4.7 * p['x']:.3f}", f"{p['mean']:.1f}", f"{p['sd']:.1f}", f"{p['ei']:.1f}", f"{p['j']:.1f}") for k, p in enumerate(demo['picks'], 1)])
    obs_x = [-4.0 + 4.7 * x for x in demo['initial']]
    obs_y = [gpbo.room_slice_unit((x,)) for x in demo['initial']]
    svgplot.line_chart(
        out / 'gp_demo.svg',
        [{'name': 'true J', 'x': grid, 'y': [clamp(v) for v in demo['truth']], 'color': '#162236'},
         {'name': 'posterior mean (4 points)', 'x': grid, 'y': [clamp(v) for v in demo['start'][0]], 'color': '#1f6fb2', 'dash': '7 4'},
         {'name': 'mean + 2 sd', 'x': grid, 'y': [clamp(a + 2 * b) for a, b in zip(*demo['start'])], 'color': '#8fb4d9', 'dash': '2 3'},
         {'name': 'mean - 2 sd', 'x': grid, 'y': [clamp(a - 2 * b) for a, b in zip(*demo['start'])], 'color': '#8fb4d9', 'dash': '2 3'},
         {'name': 'first 4 runs', 'x': obs_x, 'y': obs_y, 'kind': 'scatter', 'color': '#c1121f'}],
        title='Gaussian process posterior for J as a function of log10 w after 4 runs',
        desc='The cost J of the chapter 36 room with one heating weight w for the whole day, against log10 w, and the posterior mean and plus or minus 2 standard deviations of a Gaussian process fitted to 4 runs (length scale 0.15 of the unit interval). The band is wide away from the runs and narrow at them. Values are clipped to 1100 to 2400.',
        x_label='log10 w', y_label='J (yen)', x_min=-4.0, x_max=0.7, y_min=lo_y, y_max=hi_y)
    room, room_runs = gpbo.convergence('room', gpbo.ROOM_METHODS, fmin)
    room_floor = gpbo.candidate_floor('room', fmin)
    grid_best = [v - fmin for v in gpbo.grid_values('room')]
    ras, _ = gpbo.convergence('rastrigin', gpbo.RASTRIGIN_METHODS, 0.0)
    ras_floor = gpbo.candidate_floor('rastrigin', 0.0)
    ras_grid = gpbo.grid_values('rastrigin')
    write_csv(out / 'bo_room.csv', ('method', 'evals', 'median', 'min', 'max'),
              [(m, c, f'{s[0]:.2f}', f'{s[1]:.2f}', f'{s[2]:.2f}') for m, v in room.items() for c, s in zip(gpbo.CHECKPOINTS, v)] +
              [('grid', c, f'{v:.2f}', '', '') for c, v in zip(gpbo.CHECKPOINTS, grid_best)] + [('candidate_floor', '', f'{room_floor:.2f}', '', '')])
    write_csv(out / 'bo_rastrigin.csv', ('method', 'evals', 'median', 'min', 'max'),
              [(m, c, f'{s[0]:.2f}', f'{s[1]:.2f}', f'{s[2]:.2f}') for m, v in ras.items() for c, s in zip(gpbo.CHECKPOINTS, v)] +
              [('grid', c, f'{v:.2f}', '', '') for c, v in zip(gpbo.CHECKPOINTS, ras_grid)] + [('candidate_floor', '', f'{ras_floor:.2f}', '', '')])
    room_rows = [f"| {METHOD_LABELS[m]} | " + ' | '.join(triple(s) for s in v) + ' |' for m, v in room.items()]
    room_rows.append('| 格子（3×3・4×4・5×5・6×6 の中点、1 通り） | ' + ' | '.join(f'{v:.1f}' for v in grid_best) + ' |')
    ras_rows = [f"| {METHOD_LABELS[m]} | " + ' | '.join(triple(s) for s in v) + ' |' for m, v in ras.items()]
    ras_rows.append('| 格子（1 通り） | ' + ' | '.join(f'{v:.1f}' for v in ras_grid) + ' |')
    ell = gpbo.ell_study(fmin)
    write_csv(out / 'bo_ell.csv', ('length_scale', 'median', 'min', 'max'), [(str(e), f'{s[0]:.2f}', f'{s[1]:.2f}', f'{s[2]:.2f}') for e, s in ell])
    ell_rows = [f"| {'尤度で選ぶ（5 つから）' if e == 'ml' else e} | {triple(s)} |" for e, s in ell]
    dim = gpbo.dimension_study()
    write_csv(out / 'bo_dim.csv', ('variables', 'method', 'median', 'min', 'max'), [(d, m, f'{s[0]:.3f}', f'{s[1]:.3f}', f'{s[2]:.3f}') for (d, m), s in dim.items()])
    dim_rows = [f"| {d} | {dim[(d, 'random')][0]:.2f} | {dim[(d, 'de')][0]:.2f} | {dim[(d, 'ei')][0]:.2f} | {dim[(d, 'ei')][0] / dim[(d, 'random')][0]:.2f} |" for d in gpbo.DIM_LIST]
    kern = gpbo.kernel_study()
    write_csv(out / 'gp_kernel.csv', ('length_scale', 'condition_number', 'cholesky_vs_qr'),
              [(r['ell'], f"{r['cond']:.1e}", mag(r['chol_vs_qr'])) for r in kern])
    kern_rows = [f"| {r['ell']} | {r['cond']:.1e} | {mag(r['chol_vs_qr'])} |" for r in kern]
    curves = {m: [math.log10(max(gpbo.median([r[i] for r in room_runs[m]]) - fmin, 0.05)) for i in range(gpbo.BUDGET)] for m in ('random', 'nelder-mead', 'de', 'ei')}
    xs = list(range(1, gpbo.BUDGET + 1))
    svgplot.line_chart(
        out / 'bo_room.svg',
        [{'name': 'random', 'x': xs, 'y': curves['random'], 'color': '#6b7785', 'dash': '2 3'}, {'name': 'Nelder-Mead', 'x': xs, 'y': curves['nelder-mead'], 'color': '#2a9d8f', 'dash': '7 4'},
         {'name': 'differential evolution', 'x': xs, 'y': curves['de'], 'color': '#8a5a44', 'dash': '9 3 2 3'}, {'name': 'Bayesian (EI)', 'x': xs, 'y': curves['ei'], 'color': '#1f6fb2'}],
        title='Best value so far against the number of runs, room with two weights',
        desc='Median over 16 seeds of J minus its least value (log10, floored at -1.3), against the number of model runs 1 to 36, for random search, Nelder-Mead, differential evolution and Bayesian optimization with expected improvement. Nelder-Mead ends lowest; Bayesian optimization leads random search and differential evolution; the Bayesian curve stops at the floor of its 400 candidates.',
        x_label='number of model runs', y_label='log10 of (best J - least J)')
    return {'gp_pick_rows': pick_rows, 'bo_room_rows': room_rows, 'bo_ras_rows': ras_rows, 'bo_ell_rows': ell_rows, 'bo_dim_rows': dim_rows, 'gp_kernel_rows': kern_rows,
            'bo_nm_stuck': str(sum(1 for r in room_runs['nelder-mead'] if r[-1] - fmin > 100)), 'bo_room_floor': f'{room_floor:.2f}', 'bo_ras_floor': f'{ras_floor:.1f}', 'bo_room_min': f'{fmin:.2f}', 'bo_reps': str(gpbo.REPS), 'bo_budget': str(gpbo.BUDGET)}


# --- L2-8 ---------------------------------------------------------------------------------------------------------------

def nsga_part(out):
    st = nsga2.study()
    g, l17, runs = st['grid'], st['l17'], st['nsga']
    final, archive = [r['final'] for r in runs], [r['archive'] for r in runs]
    ws, eps = st['ws'], st['eps']
    rows = [f"| 格子 {g['points']} 点（基準） | {g['points']} | {g['front']} | 100.0 | - |",
            f"| L1-7 の 17 設計 | {l17['designs']} | {l17['front']} | {pct(l17['share'])} | - |",
            f"| 重み付き和（12 個の λ、Nelder–Mead 法） | {12 * nsga2.NM_EVALS} | 12（異なる設計 {spread_int([r['distinct'] for r in ws])}） | {triple_pct([r['final'] for r in ws])} | {triple_pct([r['archive'] for r in ws])} |",
            f"| ε 制約法（12 個の上限、罰則と Nelder–Mead 法） | {12 * nsga2.NM_EVALS} | 12（異なる設計 {spread_int([r['distinct'] for r in eps])}） | {triple_pct([r['final'] for r in eps])} | {triple_pct([r['archive'] for r in eps])} |",
            f"| NSGA-II（個体 {nsga2.POP}、{nsga2.GENS} 世代） | {runs[0]['evals']} | {nsga2.POP} | {triple_pct(final)} | {triple_pct(archive)} |"]
    gen_rows = [f"| {k} | {nsga2.POP * (k + 1)} | {triple_pct([r['history'][k] for r in runs])} |" for k in nsga2.GEN_MARKS]
    write_csv(out / 'nsga_methods.csv', ('method', 'evaluations', 'designs_shown', 'hv_share_final_median', 'hv_share_final_min', 'hv_share_final_max', 'hv_share_all_designs_median'),
              [('grid', g['points'], g['front'], '1.0000', '', '', ''), ('L1-7', l17['designs'], l17['front'], f"{l17['share']:.4f}", '', '', '')] +
              [(name, 12 * nsga2.NM_EVALS, 12, f"{nsga2.median([r['final'] for r in rs]):.4f}", f"{min(r['final'] for r in rs):.4f}", f"{max(r['final'] for r in rs):.4f}",
                f"{nsga2.median([r['archive'] for r in rs]):.4f}") for name, rs in (('weighted_sum', ws), ('epsilon', eps))] +
              [('nsga2', runs[0]['evals'], nsga2.POP, f'{nsga2.median(final):.4f}', f'{min(final):.4f}', f'{max(final):.4f}', f'{nsga2.median(archive):.4f}')])
    write_csv(out / 'nsga_generations.csv', ('generation', 'evaluations', 'hv_share_median', 'hv_share_min', 'hv_share_max'),
              [(k, nsga2.POP * (k + 1), *(f'{v:.4f}' for v in (nsga2.median([r['history'][k] for r in runs]), min(r['history'][k] for r in runs), max(r['history'][k] for r in runs)))) for k in nsga2.GEN_MARKS])
    write_csv(out / 'nsga_reference.csv', ('quantity', 'value'),
              [('grid_points', g['points']), ('grid_front', g['front']), ('grid_hull', g['hull']), ('hull_share_of_front_hv', f"{g['hull_share']:.4f}"),
               ('front_points_above_hull', f"{g['front_above']:.4f}"), ('nsga2_front_above_hull_median', f"{nsga2.median([r['above'] for r in runs]):.4f}"),
               ('weighted_sum_picks_above_hull_median', f"{nsga2.median([r['above'] for r in ws]):.4f}"), ('l17_designs', l17['designs']), ('l17_front', l17['front']),
               ('l17_hv_share', f"{l17['share']:.4f}"), ('nsga2_designs_dominating_l17_median', f"{nsga2.median([r['dominated_l17'] for r in runs]):g}"),
               ('l17_unselected', len(nsga2.l17_unselected())), ('nsga2_dominating_l17_unselected_median', f"{nsga2.median([r['dominated_unselected'] for r in runs]):g}")])
    first = runs[0]
    write_csv(out / 'nsga_front_seed0.csv', ('cost_yen', 'deviation_kh'), [(f'{a:.1f}', f'{b:.2f}') for a, b in first['front_list']])
    svgplot.scatter_chart(
        out / 'nsga_front.svg',
        [{'name': 'grid front (reference)', 'x': [p[0] for p in g['points_list']], 'y': [p[1] for p in g['points_list']], 'color': '#c9d3df'},
         {'name': 'weighted sum picks', 'x': [p[0] for p in st['ws'][0]['picks']], 'y': [p[1] for p in st['ws'][0]['picks']], 'color': '#c1121f'},
         {'name': 'NSGA-II (seed 142)', 'x': [p[0] for p in first['front_list']], 'y': [p[1] for p in first['front_list']], 'color': '#1f6fb2'},
         {'name': 'L1-7 designs', 'x': [p[0] for p in l17['list']], 'y': [p[1] for p in l17['list']], 'color': '#2a9d8f'}],
        title='Cost and deviation: the reference front, 17 designs of L1-7, weighted sums and NSGA-II',
        desc='Cost in yen against the deviation sum in K h for one day of the chapter 36 room. Grey: the front of a 121 by 121 grid over the day and night heating weights, bowed toward the origin side only partly (it has dents). Green: the 17 designs of L1-7. Red: the 12 best designs of weighted sums (they pile up at a few points). Blue: the 40 designs of NSGA-II after 1200 runs, spread along the whole front including the dents.',
        x_label='cost (yen per day)', y_label='deviation (K h)')
    hv_series = [{'name': 'NSGA-II median', 'x': [nsga2.POP * (k + 1) for k in range(nsga2.GENS + 1)], 'y': [100 * nsga2.median([r['history'][k] for r in runs]) for k in range(nsga2.GENS + 1)], 'color': '#1f6fb2'},
                 {'name': 'NSGA-II minimum', 'x': [nsga2.POP * (k + 1) for k in range(nsga2.GENS + 1)], 'y': [100 * min(r['history'][k] for r in runs) for k in range(nsga2.GENS + 1)], 'color': '#8fb4d9', 'dash': '2 3'},
                 {'name': 'L1-7 (17 designs)', 'x': [nsga2.POP, nsga2.POP * (nsga2.GENS + 1)], 'y': [100 * l17['share']] * 2, 'color': '#2a9d8f', 'dash': '7 4'},
                 {'name': 'weighted sum hull', 'x': [nsga2.POP, nsga2.POP * (nsga2.GENS + 1)], 'y': [100 * g['hull_share']] * 2, 'color': '#c1121f', 'dash': '9 3 2 3'}]
    svgplot.line_chart(
        out / 'nsga_hv.svg', hv_series, title='Hypervolume share of the NSGA-II front against the number of runs',
        desc='Percent of the reference front hypervolume dominated by the non-dominated members of the NSGA-II population, median and minimum over 16 seeds, against 40 to 1200 model runs; it rises from about 89 percent at the random start to 97 percent by 400 runs. Dashed lines: the 17 designs of L1-7 (84 percent) and the best that any weighted sum can reach (88 percent).',
        x_label='number of model runs', y_label='hypervolume share (%)')
    nsga_above = nsga2.median([r['above'] for r in runs])
    return {'nsga_rows': rows, 'nsga_gen_rows': gen_rows, 'nsga_grid_points': str(g['points']), 'nsga_front': str(g['front']), 'nsga_hull': str(g['hull']),
            'nsga_hull_share': pct(g['hull_share']), 'nsga_above_ref': pct(g['front_above']), 'nsga_above': pct(nsga_above, 0), 'nsga_above_range': f"{pct(min(r['above'] for r in runs), 0)}〜{pct(max(r['above'] for r in runs), 0)}",
            'nsga_dom17': spread_int([r['dominated_l17'] for r in runs]), 'nsga_dom11': spread_int([r['dominated_unselected'] for r in runs]), 'nsga_n11': str(len(nsga2.l17_unselected())),
            'nsga_ws_above': pct(nsga2.median([r['above'] for r in ws]), 1), 'nsga_reps': str(len(runs)), 'nsga_evals': str(runs[0]['evals'])}


def build(out):
    out = Path(out)
    values = {}
    for part in (bayes_part, gp_part, nsga_part):
        values.update(part(out))
    (out / 'claims.json').write_text(json.dumps(CLAIMS(values), ensure_ascii=False, indent=0) + '\n', encoding='utf-8')
    (out / 'README.md').write_text('\n'.join([
        '# data/optimization-l2c', '',
        'Results of the third set of L2 pages of the optimization deep dive (L2-5 Bayesian estimation, L2-6 Gaussian processes and Bayesian optimization, L2-8 NSGA-II), standard library Python only.', '',
        '- How: `python3 src/Python/figures/fig_optimization_l2c.py` (about 25 seconds). Code: src/Python/optimization/bayes.py, gpbo.py, nsga2.py and mpcday.py.',
        '- Random numbers: `random.Random(seed).random()` only (seeds 142 and up; the Metropolis normals are Box-Muller from two such numbers). The sequence of random() for an integer seed is the part of Python that is documented as stable across versions. The one exception is differential_evolution of L1-6 (gpbo.py, the DE rows of bo_room.csv, bo_rastrigin.csv and bo_dim.csv), which uses `sample` and `randrange`; their sequences can change with the Python version. The values were produced with Python 3.14.7; if a version changed a sequence, the affected rows would differ and tests/test_optimization_experiments_l2c.py would fail until the data and the pages are rebuilt.',
        '- The chains and the Bayesian-optimization runs also depend on exp, log, erf and sqrt of the platform to the last bit; a different libm can in principle flip one accept/reject decision. The tests check properties, and the CSV files keep 2 to 4 digits.',
        '- bayes_*.csv: the 1R1C room of chapter 33 (L1-3 data, seed 33): a linear Gaussian posterior, random walk Metropolis on (ln G, ln C) for the first 3600 s (7 points), the (Q, G, C) fit with an exactly flat direction, and credible intervals over 60 noise realisations.',
        '- gp_*.csv and bo_*.csv: the room of chapter 36 with the one-step MPC (mpcday.py equals hvac_capstone.simulate and horizon.run_gradient to rounding), J = 30 E + 3 S2; Rastrigin of L1-6; Rosenbrock; 16 seeds.',
        '- claims.json: the strings that the three pages must contain (CLAIMS of this module); tests/test_optimization_experiments_l2c.py reads it, build_figures.py --check keeps it equal to a fresh build.',
        '- nsga_*.csv: cost and deviation of the same room with the MPC weight for the day and for the night; the reference front is a 121 x 121 grid; L1-7 designs are read from data/optimization/pareto_designs.csv.', ''
    ]), encoding='utf-8')
    return values


def CLAIMS(values):
    v = values
    claims = []
    for key in ('bayes_lin_rows', 'bayes_fit_rows', 'bayes_prop_rows', 'bayes_post_rows', 'bayes_seed_rows', 'bayes_null_rows', 'bayes_cov_rows', 'bayes_err_rows',
                'gp_pick_rows', 'bo_room_rows', 'bo_ras_rows', 'bo_ell_rows', 'bo_dim_rows', 'gp_kernel_rows', 'nsga_rows', 'nsga_gen_rows'):
        claims += v[key]
    for key in ('bayes_axis_ratio', 'bayes_g_ratio', 'bayes_rhat', 'bayes_ess', 'bayes_accept', 'bayes_null_sd', 'bayes_null_n', 'bayes_cov_width', 'bayes_steps', 'bayes_runs',
                'bo_nm_stuck', 'bo_room_floor', 'bo_ras_floor', 'bo_room_min', 'bo_reps', 'bo_budget',
                'nsga_grid_points', 'nsga_front', 'nsga_hull', 'nsga_hull_share', 'nsga_above_ref', 'nsga_above', 'nsga_dom17', 'nsga_dom11', 'nsga_reps', 'nsga_evals'):
        claims.append(v[key])
    seen = []
    for c in claims:
        if c not in seen:
            seen.append(c)
    return seen


if __name__ == '__main__':
    if '--rows' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for name, value in build(Path(tmp)).items():
                print(f'## {name}')
                print('\n'.join(value) if isinstance(value, list) else value)
    else:
        svgplot.main(build, TOPIC)
