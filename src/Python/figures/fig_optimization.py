#!/usr/bin/env python3
"""Optimization deep dive, level 1 (S127, S129, S133): sweep and design of experiments, sensitivity, Gauss-Newton identification, search methods,
gradient methods, global methods, Monte Carlo, cost and reproducibility; S133: Pareto front, multi-step MPC, response surface.

The computations are in src/Python/optimization/ (doe, sensitivity, identify, search; S129: gradient, globalopt, montecarlo, cost; S133: pareto, horizon, surrogate).  The room, the MPC and the
objective are those of chapter 36, the 1R1C room and its synthetic data are those of chapter 33; nothing is rewritten.
This module writes data/optimization/ (CSV and SVG) and says which numbers the pages of book/deep-dive/optimization/ must contain.
Wall-clock timing is not written here: it changes from run to run (python3 src/Python/optimization/doe.py --time, cost.py --time).
"""
import csv
import math
import random
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'optimization'))
import doe  # noqa: E402
import identify as idf  # noqa: E402
import search as sr  # noqa: E402
import sensitivity as sens  # noqa: E402
import gradient as gd  # noqa: E402
import globalopt as go  # noqa: E402
import montecarlo as mc  # noqa: E402
import cost  # noqa: E402
import horizon as hz  # noqa: E402
import pareto as pa  # noqa: E402
import surrogate as sg  # noqa: E402

ident = idf.ident
TOPIC = 'optimization'
CHAPTERS = ('book/deep-dive/optimization/l1-1-sweep-and-doe.md',
            'book/deep-dive/optimization/l1-2-sensitivity.md',
            'book/deep-dive/optimization/l1-3-identification.md',
            'book/deep-dive/optimization/l1-4-search-methods.md',
            'book/deep-dive/optimization/l1-5-gradient-methods.md',
            'book/deep-dive/optimization/l1-6-global-methods.md',
            'book/deep-dive/optimization/l1-7-pareto-front.md',
            'book/deep-dive/optimization/l1-8-monte-carlo.md',
            'book/deep-dive/optimization/l1-9-multistep-mpc.md',
            'book/deep-dive/optimization/l1-10-surrogate.md',
            'book/deep-dive/optimization/l1-11-cost-reproducibility.md')

GRID_SHOW_R = doe.GRID_R
WINDOWS = (1800, 3600, 7200, 14400, 21600)
SPLIT_DEGREES = (1, 2, 3, 4, 5, 6, 7, 8)
SPLIT_SHOWN = (1, 2, 3, 4, 6, 8)


def sci(x, digits=1):
    """2.97e-02 style with a two digit exponent (the style of chapter 33)."""
    return f'{x:.{digits}e}'


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def span(seconds):
    if seconds < 3600:
        return f'{seconds / 60:.0f} 分'
    if seconds < 172800:
        return f'{seconds / 3600:.1f} 時間'
    return f'{seconds / 86400:.1f} 日'


# --- page 1: sweep and design of experiments -----------------------------------------------------------------

def sweep_part(out):
    rows = doe.grid_sweep()
    write_csv(out / 'grid_sweep.csv', ('resistance_k_per_kw', 'heater_limit_kw', 'status', 'energy_kwh', 'deviation_kh', 'error'),
              [(f"{r['r']:.1f}", f"{r['cap']:.1f}", r['status'], '' if r['energy'] is None else f"{r['energy']:.3f}",
                '' if r['dev'] is None else f"{r['dev']:.2f}", r['error']) for r in rows])
    by = {(r['r'], r['cap']): r for r in rows}
    grid_rows = {}
    for rv in doe.GRID_R:
        cells = ['誤り' if by[(rv, q)]['status'] == 'error' else f"{by[(rv, q)]['energy']:.2f}" for q in doe.GRID_CAP]
        grid_rows[f'{rv:.1f}'] = f"| {rv:.1f} | " + ' | '.join(cells) + ' |'
    errors = [r for r in rows if r['status'] == 'error']
    counts = doe.run_count_table()
    write_csv(out / 'run_count.csv', ('variables', 'runs', 'total_seconds_at_12_s'), [(k, n, f'{t:.0f}') for k, n, t in counts])
    count_rows = [f'| {k} | {n} | {t:.0f} s（{span(t)}） |' for k, n, t in counts]
    return {'grid_rows': grid_rows, 'grid_total': str(len(rows)), 'grid_ok': str(len(rows) - len(errors)), 'grid_err': str(len(errors)),
            'grid_err_text': errors[0]['error'], 'count_rows': count_rows}


def design_part(out):
    n = 16
    designs = {'random': doe.random_design(n, 2, random.Random(doe.SEED)), 'lhs': doe.latin_hypercube(n, 2, random.Random(doe.SEED))}
    write_csv(out / 'designs.csv', ('method', 'i', 'u_resistance', 'u_heater_limit'),
              [(m, i, f'{p[0]:.6f}', f'{p[1]:.6f}') for m, pts in designs.items() for i, p in enumerate(pts)])
    for m, title in (('random', 'Random design, 16 points (seed 127)'), ('lhs', 'Latin hypercube design, 16 points (seed 127)')):
        pts = designs[m]
        svgplot.scatter_chart(
            out / f'design_{m}.svg', [{'name': m, 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': '#c1121f' if m == 'random' else '#1f6fb2'}],
            title=title,
            desc=f'16 points in the unit square (axes: thermal resistance and heater limit, scaled to 0-1). {"Some strata of each axis hold two points and others none." if m == "random" else "Every one of the 16 strata of each axis holds exactly one point."}',
            x_label='resistance (0-1)', y_label='heater limit (0-1)', x_min=0.0, x_max=1.0, y_min=0.0, y_max=1.0, width=480, height=420)
    est = doe.mean_estimates()
    write_csv(out / 'design_error.csv', ('design', 'points', 'strata_hit_of_16', 'error_or_rmse_kwh'),
              [('midpoint grid', est['grid_n'], '4.0', f"{abs(est['grid_err']):.3f}"),
               ('random', 16, f"{est['random']['hit']:.2f}", f"{est['random']['rmse']:.3f}"),
               ('latin hypercube', 16, f"{est['lhs']['hit']:.2f}", f"{est['lhs']['rmse']:.3f}")])
    h1, h2 = doe.design_hash(designs['lhs']), doe.design_hash(doe.latin_hypercube(n, 2, random.Random(doe.SEED)))
    h3 = doe.design_hash(doe.latin_hypercube(n, 2, random.Random(doe.SEED + 1)))
    return {'ref_mean': f"{est['reference']:.2f}",
            'design_rows': [f"| 格子（中点） | 16 | 4.0 | {abs(est['grid_err']):.2f} |",
                            f"| 無作為 | 16 | {est['random']['hit']:.1f} | {est['random']['rmse']:.2f} |",
                            f"| ラテン超方格 | 16 | {est['lhs']['hit']:.1f} | {est['lhs']['rmse']:.2f} |"],
            'hash_seed': h1, 'hash_again': h2, 'hash_other': h3}


# --- page 2: sensitivity -------------------------------------------------------------------------------------

def sensitivity_part(out):
    rows = sens.fd_errors()
    write_csv(out / 'fd_step_scan.csv', ('exponent_of_h', 'relative_step', 'forward_rel_error', 'central_rel_error'),
              [(f'{e:g}', f'{h:.3e}', f'{f:.3e}', f'{c:.3e}') for e, h, f, c in rows])
    whole = [r for r in rows if r[0] == int(r[0])]
    series = [{'name': 'forward', 'x': [-r[0] for r in rows], 'y': [math.log10(r[2]) for r in rows], 'color': '#c1121f', 'dash': '7 4'},
              {'name': 'central', 'x': [-r[0] for r in rows], 'y': [math.log10(r[3]) for r in rows], 'color': '#1f6fb2'}]
    svgplot.line_chart(
        out / 'fd_step_scan.svg', series,
        title='Finite difference error of S_G against the relative step',
        desc='log10 of the relative error of the forward and central difference of the scaled sensitivity S_G at t = tau, against log10 of the relative step h from 1e-14 to 1e-1. Truncation error falls with h, rounding error grows as h gets small; the central difference has its minimum near h = 3e-6, the forward difference near 3e-8.',
        x_label='log10 of relative step h (-)', y_label='log10 of relative error (-)')
    hf, ef = sens.best_step(rows, 2)
    hc, ec = sens.best_step(rows, 3)
    eps = 2.220446049250313e-16
    gap = sens.jacobian_gap()
    fd_rows = [f'| 1e-{int(e)} | {sci(f)} | {sci(c)} |' for e, _, f, c in whole]
    summary, runs = sens.room_morris()
    write_csv(out / 'morris.csv', ('parameter', 'unit', 'low', 'high', 'mu_star_energy_kwh', 'sigma_energy_kwh', 'mu_star_deviation_kh', 'sigma_deviation_kh'),
              [(name, unit, lo, hi, f'{s[0][0]:.3f}', f'{s[0][1]:.3f}', f'{s[1][0]:.3f}', f'{s[1][1]:.3f}')
               for (name, unit, (lo, hi)), s in zip(sens.PARAMS, summary)])
    labels = {'R': 'R（熱抵抗）', 'cap': '暖房の上限', 'setpoint': '設定温度', 'cop': 'COP', 'capacity': '熱容量'}
    morris_rows = [f"| {labels[name]} {lo:g}〜{hi:g}{'' if unit == '-' else ' ' + unit} | {s[0][0]:.2f} | {s[0][1]:.2f} | {s[1][0]:.2f} | {s[1][1]:.2f} |"
                   for (name, unit, (lo, hi)), s in zip(sens.PARAMS, summary)]
    return {'fd_rows': fd_rows, 'best_central': (sci(hc), sci(ec)), 'best_forward': (sci(hf), sci(ef)),
            'theory_forward': sci(math.sqrt(eps)), 'theory_central': sci(eps ** (1 / 3)), 'jac_gap': sci(gap),
            'morris_rows': morris_rows, 'morris_runs': str(runs), 'morris_delta': f'{sens.DELTA:.4f}'}


# --- page 3: identification ----------------------------------------------------------------------------------

def identification_part(out):
    ts = ident.sample_times()
    y = ident.measure(random.Random(ident.SEED))
    fit = idf.gauss_newton(ts, y)
    plain = idf.gauss_newton(ts, y, start=idf.FAR_START)
    damped = idf.gauss_newton(ts, y, start=idf.FAR_START, damped=True)
    three = idf.gauss_newton_3(ts, y)
    ref3 = ident.fit_1r1c(ts, y)
    write_csv(out / 'gn_trace.csv', ('run', 'iteration', 'G_w_per_k', 'C_j_per_k', 'sse_k2', 'largest_log_step'),
              [(name, k, f'{g:.4f}', f'{c:.1f}', f'{s:.6g}', '' if st is None else f'{st:.3e}')
               for name, res in (('near start', fit), ('far start, plain', plain), ('far start, damped', damped)) for k, g, c, s, st in res['trace']])
    trace_rows = [f"| {k} | {g:.2f} | {c:.0f} | {s:.3g} | {'-' if st is None else sci(st)} |" for k, g, c, s, st in fit['trace']]
    plain_rows = [f"| {k} | {g:.2f} | {c:.0f} | {s:.3g} |" for k, g, c, s, _ in plain['trace']]
    n = len(ts)
    rms = math.sqrt(fit['sse'] / (n - 2))
    wins = idf.window_table(ts, WINDOWS)
    write_csv(out / 'window.csv', ('window_s', 'points', 'condition_number', 'predicted_sd_g_percent', 'predicted_sd_c_percent', 'correlation'),
              [(w['window'], w['points'], f"{w['cond']:.3f}", f"{w['sd_g'] * 100:.3f}", f"{w['sd_c'] * 100:.3f}", f"{w['rho']:.3f}") for w in wins])
    win_rows = [f"| {w['window']} | {w['points']} | {w['cond']:.1f} | {w['sd_g'] * 100:.2f} | {w['sd_c'] * 100:.2f} | {w['rho']:.2f} |" for w in wins]
    mc = idf.monte_carlo(ts)
    full = wins[-1]
    split = idf.split_experiment(degrees=SPLIT_DEGREES)
    write_csv(out / 'split.csv', ('model', 'parameters', 'train_rms_k', 'validation_rms_k'),
              [(r['model'], r['params'], f"{r['train']:.4f}", f"{r['valid']:.4f}") for r in split['rows']])
    split_rows = []
    for r in split['rows']:
        name = r['model']
        if name.startswith('poly') and int(name[4:]) not in SPLIT_SHOWN:
            continue
        label = '1R1C（G と C）' if name == '1R1C' else f'多項式 {name[4:]} 次'
        split_rows.append(f"| {label} | {r['params']} | {r['train']:.3f} | {r['valid']:.3f} |")
    polys = [r for r in split['rows'] if r['model'] != '1R1C']
    svgplot.line_chart(
        out / 'split_rms.svg',
        [{'name': 'train (first half)', 'x': [r['params'] - 1 for r in polys], 'y': [math.log10(r['train']) for r in polys], 'color': '#2a9d8f'},
         {'name': 'validation (second half)', 'x': [r['params'] - 1 for r in polys], 'y': [math.log10(r['valid']) for r in polys], 'color': '#c1121f', 'dash': '7 4'}],
        title='Polynomial fit: RMS on the training and the validation half',
        desc=f'log10 of the RMS error in kelvin against the polynomial degree 1 to 8, fitted to the first 10800 s of the synthetic step test. The training error keeps falling; the error on the later samples is smallest at degree 3 and then rises by orders of magnitude. The 1R1C model with two parameters has a validation RMS of {split["rows"][-1]["valid"]:.3f} K.',
        x_label='polynomial degree (-)', y_label='log10 of RMS (K)',
        hlines=((math.log10(split['rows'][-1]['valid']), '1R1C validation', '4 3', 0),))
    return {
        'fit': fit, 'trace_rows': trace_rows, 'plain_rows': plain_rows, 'far_damped_iters': str(damped['iterations']),
        'fit_g': f"{fit['g']:.2f}", 'fit_c': f"{fit['c']:.0f}", 'fit_iters': str(fit['iterations']), 'fit_sse': f"{fit['sse']:.3f}",
        'fit_rms': f'{rms:.3f}', 'fit_g_err': f"{(fit['g'] / ident.G - 1) * 100:.2f}", 'fit_c_err': f"{(fit['c'] / ident.C - 1) * 100:.2f}",
        'three_g': f"{three['g']:.2f}", 'three_c': f"{three['c']:.0f}", 'three_iters': str(three['iterations']),
        'ref3_g': f"{ref3['g']:.2f}", 'ref3_c': f"{ref3['c']:.0f}",
        'win_rows': win_rows, 'mc_sd_g': f"{mc['sd_g'] * 100:.2f}", 'mc_sd_c': f"{mc['sd_c'] * 100:.2f}",
        'mc_iters': f"{mc['mean_iterations']:.1f}", 'mc_max_iters': str(mc['max_iterations']),
        'pred_sd_g': f"{full['sd_g'] * 100:.2f}", 'pred_sd_c': f"{full['sd_c'] * 100:.2f}", 'sigma': f'{idf.SIGMA:.3f}',
        'split_rows': split_rows, 'split_g': f"{split['g']:.2f}", 'split_c': f"{split['c']:.0f}",
        'n_train': str(split['n_train']), 'n_valid': str(split['n_valid']),
        'plain_div_iter': str(len(plain['trace']) - 1), 'plain_div_sse': f"{plain['trace'][-1][3]:.0f}", 'start_sse': f"{plain['trace'][0][3]:.0f}",
    }


# --- page 4: search methods ----------------------------------------------------------------------------------

def search_part(out):
    ts, y = sr.data()
    f1 = sr.sse_of_c(ts, y)
    gx, gf, gcount = sr.golden_section(f1, 2e5, 5e6, 1.0)
    theory = math.ceil(math.log((5e6 - 2e5) / 1.0) / math.log(1 / sr.PHI)) + 2
    bimodal = {k: sr.golden_section(sr.bimodal, a, b, 1e-8) for k, (a, b) in {'both': (-2, 2), 'right': (0, 2)}.items()}
    sse = lambda g, c: idf.sse_gc(ts, y, g, c)
    scaled = lambda u, v: idf.sse_gc(ts, y, 100.0 * u, 1e6 * v)
    logged = lambda a, b: idf.sse_gc(ts, y, math.exp(a), math.exp(b))
    runs = {
        'raw 1': sr.nelder_mead(sse, [60.0, 1.6e6], [1.0, 1.0]),
        'raw 10': sr.nelder_mead(sse, [60.0, 1.6e6], [6.0, 1.6e5]),
        'scaled': sr.nelder_mead(scaled, [0.6, 1.6], [0.1, 0.1]),
        'log': sr.nelder_mead(logged, [math.log(60.0), math.log(1.6e6)], [0.1, 0.1]),
    }
    nm_g_c = {'raw 1': lambda x: (x[0], x[1]), 'raw 10': lambda x: (x[0], x[1]),
              'scaled': lambda x: (100 * x[0], 1e6 * x[1]), 'log': lambda x: (math.exp(x[0]), math.exp(x[1]))}
    table = [('golden section on C (G fixed at 100)', gcount, '100.0000', f'{gx:.1f}', f'{gf:.6f}')]
    for name, r in runs.items():
        g, c = nm_g_c[name](r[0])
        table.append((f'Nelder-Mead, {name}', r[2], f'{g:.4f}', f'{c:.1f}', f'{r[1]:.6f}'))
    gnr = idf.gauss_newton(ts, y)
    table.append(('Gauss-Newton (iterations)', gnr['iterations'], f"{gnr['g']:.4f}", f"{gnr['c']:.1f}", f"{gnr['sse']:.6f}"))
    write_csv(out / 'search_evals.csv', ('method', 'evaluations', 'G_w_per_k', 'C_j_per_k', 'sse_k2'), table)
    gn = gnr
    labels = ['Gauss-Newton', 'Nelder-Mead log', 'Nelder-Mead scaled', 'Nelder-Mead raw 10 percent', 'Nelder-Mead raw 1']
    values = [gn['iterations'], runs['log'][2], runs['scaled'][2], runs['raw 10'][2], runs['raw 1'][2]]
    svgplot.bar_chart(out / 'search_evals.svg', labels, values,
                      title='Evaluations of the sum of squares to fit G and C',
                      desc=f"Gauss-Newton needs {values[0]} iterations, each with one residual and one closed form Jacobian. Nelder-Mead needs {values[1]} evaluations in log coordinates, {values[2]} in scaled coordinates, {values[3]} with initial edges of 10 percent in raw coordinates and {values[4]} with an initial edge of 1 in raw coordinates.",
                      y_label='evaluations or iterations', width=720, height=420)
    errs, ref = sr.gradient_errors(ts, y)
    noise = {tol: sr.objective_noise(ts, y, tol) for tol in sr.GRAD_TOLS}
    write_csv(out / 'gradient_noise.csv', ('tolerance',) + tuple(f'error_at_h_{h:.0e}' for h in sr.GRAD_STEPS) + ('objective_error_max',),
              [(str(tol), *(f'{e:.3e}' for e in row), '' if tol == 'exact' else f'{noise[tol]:.3e}') for tol, row in errs.items()])
    series = []
    for (tol, row), color, dash in zip(errs.items(), ('#444444', '#c1121f', '#2a9d8f', '#1f6fb2', '#8a5a44'), ('', '7 4', '2 3', '9 3 2 3', '')):
        series.append({'name': 'closed form' if tol == 'exact' else f'tol {tol:.0e}', 'x': [math.log10(h) for h in sr.GRAD_STEPS],
                       'y': [math.log10(max(e, 1e-12)) for e in row], 'color': color, 'dash': dash})
    svgplot.line_chart(out / 'gradient_noise.svg', series,
                       title='Error of the finite difference gradient against the relative step, for several solver tolerances',
                       desc='log10 of the relative error of the central difference of the sum of squares with respect to ln C, for step size controller tolerances 1e-3 to 1e-9 and for the closed form response. A coarse tolerance gives a floor that does not depend on the step; a fine tolerance lets the error rise again when the step is smaller than the noise of the numerical objective.',
                       x_label='log10 of relative step h (-)', y_label='log10 of relative error (-)')
    grad_rows = []
    for tol, row in errs.items():
        label = '閉形式の応答' if tol == 'exact' else f'{tol:.0e}'.replace('e-0', 'e-')
        extra = '-' if tol == 'exact' else sci(noise[tol])
        grad_rows.append(f'| {label} | ' + ' | '.join(sci(e) for e in row) + f' | {extra} |')
    return {
        'golden_x': f'{gx:.0f}', 'golden_n': str(gcount), 'golden_theory': str(theory), 'golden_f': f'{gf:.3f}',
        'bi_both': (f"{bimodal['both'][0]:.4f}", f"{bimodal['both'][1]:.4f}", str(bimodal['both'][2])),
        'bi_right': (f"{bimodal['right'][0]:.4f}", f"{bimodal['right'][1]:.4f}", str(bimodal['right'][2])),
        'nm': {k: str(v[2]) for k, v in runs.items()}, 'nm_g': f"{100 * runs['scaled'][0][0]:.2f}", 'nm_c': f"{1e6 * runs['scaled'][0][1]:.0f}",
        'gn_iters': str(gn['iterations']), 'grad_rows': grad_rows, 'grad_ref': f'{ref:.1f}',
    }

# --- page 5: gradient methods (S129) -------------------------------------------------------------------------------

METHOD_JA = {'steepest': '最急降下', 'newton': 'ニュートン法', 'bfgs': 'BFGS'}


def gradient_part(out):
    ts, y = sr.data()
    rows = gd.compare_methods(ts, y)
    lm = {name: gd.levenberg_marquardt(ts, y, start) for name, start in (('near', gd.START_LOG), ('far', gd.FAR_LOG))}
    write_csv(out / 'gradient_methods.csv', ('method', 'variables', 'start', 'iterations', 'f_evals', 'grad_evals', 'stopped', 'G_w_per_k', 'C_j_per_k', 'sse_k2'),
              [(r['method'], r['variables'], r['start'], r['iterations'], r['f_evals'], r['g_evals'], r['stopped'],
                f"{math.exp(r['x'][0]) if r['variables'] == 'log' else r['x'][0]:.4f}",
                f"{math.exp(r['x'][1]) if r['variables'] == 'log' else r['x'][1]:.1f}", f"{r['f']:.6f}") for r in rows] +
              [('levenberg-marquardt', 'log', name, r['iterations'], r['f_evals'], r['g_evals'], r['stopped'],
                f"{math.exp(r['x'][0]):.4f}", f"{math.exp(r['x'][1]):.1f}", f"{r['f']:.6f}") for name, r in lm.items()])
    by = {(r['method'], r['start'], r['variables']): r for r in rows}
    method_rows = []
    for name in ('steepest', 'newton', 'bfgs'):
        a, b = by[(name, 'near', 'log')], by[(name, 'far', 'log')]
        method_rows.append(f"| {METHOD_JA[name]} | {a['iterations']} | {a['f_evals']} | {a['g_evals']} | {b['iterations']} | {b['f_evals']} | {b['g_evals']} |")
    a, b = lm['near'], lm['far']
    method_rows.append(f"| Levenberg–Marquardt 法 | {a['iterations']} | {a['f_evals']} | {a['g_evals']} | {b['iterations']} | {b['f_evals']} | {b['g_evals']} |")
    raw_rows = []
    for name in ('steepest', 'bfgs'):
        r = by[(name, 'near', 'raw')]
        raw_rows.append(f"| {METHOD_JA[name]}（G と C のまま） | {r['iterations']} | {r['f_evals']} | {r['g_evals']} | {'収束' if r['stopped'] == 'converged' else '収束せず'} | {r['x'][0]:.1f} |")
    series = []
    for name, color, dash in (('steepest', '#c1121f', '7 4'), ('bfgs', '#1f6fb2', ''), ('newton', '#2a9d8f', '2 3')):
        tr = by[(name, 'near', 'log')]['trace']
        series.append({'name': name, 'x': list(range(len(tr))), 'y': [math.log10(max(v, 1e-12)) for v in tr], 'color': color, 'dash': dash})
    svgplot.line_chart(
        out / 'gradient_convergence.svg', series,
        title='Largest gradient component against the iteration, sum of squares of G and C',
        desc=f"log10 of the largest absolute gradient component (K^2) in ln G and ln C from the start G = 60, C = 1.6e6. Newton needs {by[('newton', 'near', 'log')]['iterations']} iterations, BFGS {by[('bfgs', 'near', 'log')]['iterations']}, steepest descent {by[('steepest', 'near', 'log')]['iterations']}; the steepest descent line falls with a constant slope, the others bend downward.",
        x_label='iteration (-)', y_label='log10 of the largest gradient component (K^2)')
    fd = {}
    for tol in gd.FD_TOLS:
        for h in gd.FD_STEPS:
            fd[(tol, h)] = gd.fd_bfgs(ts, y, tol, h)
    write_csv(out / 'gradient_fd.csv', ('tolerance', 'step_h', 'iterations', 'objective_evals', 'stopped', 'G_w_per_k', 'C_j_per_k', 'sse_k2'),
              [('closed form' if tol is None else f'{tol:.0e}', f'{h:.0e}', r['iterations'], r['evals'], r['stopped'],
                f"{math.exp(r['x'][0]):.3f}", f"{math.exp(r['x'][1]):.0f}", f"{r['f']:.8f}") for (tol, h), r in fd.items()])
    fd_rows = []
    for tol in gd.FD_TOLS:
        cells = []
        for h in gd.FD_STEPS:
            r = fd[(tol, h)]
            cells.append(f"{r['iterations']} / {r['evals']}" if r['stopped'] == 'converged' else f"停止せず / {r['evals']}")
        label = '閉形式の応答' if tol is None else f'{tol:.0e}'.replace('e-0', 'e-')
        fd_rows.append(f"| {label} | " + ' | '.join(cells) + f" | {math.exp(fd[(tol, 1e-6)]['x'][1]):.0f} |")
    near = {name: by[(name, 'near', 'log')] for name in ('steepest', 'newton', 'bfgs')}
    big, small = idf.eig2(gd.fd_hessian(gd.grad_exact(ts, y), near['bfgs']['x']))     # eigenvalues of the Hessian at the minimum
    kappa = big / small
    return {'gd_method_rows': method_rows, 'gd_raw_rows': raw_rows, 'gd_fd_rows': fd_rows, 'gd_g': f"{math.exp(near['bfgs']['x'][0]):.2f}",
            'gd_c': f"{math.exp(near['bfgs']['x'][1]):.0f}", 'gd_sse': f"{near['bfgs']['f']:.3f}", 'gd_gtol': f'{gd.GTOL:.0e}',
            'gd_kappa': f'{kappa:.1f}', 'gd_rate': f'{(kappa - 1) / (kappa + 1):.3f}'}


# --- page 6: global methods (S129) ---------------------------------------------------------------------------------

def global_part(out):
    rows = go.study()
    write_csv(out / 'global_study.csv', ('method', 'dimension', 'budget', 'trials', 'success_percent', 'median_evaluations'),
              [(r['method'], r['dim'], '' if r['budget'] is None else r['budget'], r['reps'], f"{r['success'] * 100:.1f}", f"{r['median_evals']:.1f}") for r in rows])
    table = []
    for r in rows:
        label = {'NM 1 start': '局所探索 1 回（Nelder–Mead）', 'multistart': '多スタート（Nelder–Mead）', 'DE pop 20': '差分進化（個体数 20）', 'DE pop 50': '差分進化（個体数 50）'}[r['method']]
        budget = '-' if r['budget'] is None else str(r['budget'])
        table.append(f"| {label} | {r['dim']} | {budget} | {r['success'] * 100:.1f} | {r['median_evals']:.0f} |")
    two = [r for r in rows if r['dim'] == 2 and r['budget'] is not None]
    series = []
    for label, color, dash in (('multistart', '#c1121f', '7 4'), ('DE pop 20', '#1f6fb2', '')):
        pts = [r for r in two if r['method'] == label]
        series.append({'name': label, 'x': [math.log10(r['budget']) for r in pts], 'y': [r['success'] * 100 for r in pts], 'color': color, 'dash': dash})
    svgplot.line_chart(
        out / 'global_success.svg', series,
        title='Success rate against the budget of evaluations, 2 variable Rastrigin function',
        desc='Percent of 200 seeded runs that end in the global minimum, against log10 of the budget of evaluations from 200 to 2000. Differential evolution rises from 5 percent to about 98 percent; the multistart Nelder-Mead stays below 10 percent.',
        x_label='log10 of the budget (-)', y_label='success (%)', y_min=0.0, y_max=100.0)
    fail = go.failing_seed()
    room = go.room_multistart()
    write_csv(out / 'global_room.csv', ('start', 'G_w_per_k', 'C_j_per_k', 'sse_k2', 'evaluations'),
              [(i, f"{r['g']:.4f}", f"{r['c']:.1f}", f"{r['sse']:.6f}", r['evals']) for i, r in enumerate(room)])
    return {'go_rows': table, 'go_fail_seed': str(fail['seed']), 'go_fail_f': f"{fail['f']:.4f}", 'go_fail_again': f"{fail['again']:.4f}",
            'go_room_total': str(sum(r['evals'] for r in room)), 'go_room_min': str(min(r['evals'] for r in room)),
            'go_room_max': str(max(r['evals'] for r in room)),
            'go_room_spread': sci(max(r['c'] for r in room) / min(r['c'] for r in room) - 1.0), 'go_room_sse': f"{room[0]['sse']:.3f}",
            'go_local_min': '0.995'}


# --- page 8: Monte Carlo (S129) ------------------------------------------------------------------------------------

def monte_carlo_part(out):
    import statistics
    first = mc.gain_samples(ident.REPS, random.Random(mc.CH33_SEED))
    ordered = sorted(first)
    rows, sigma = mc.error_table()
    write_csv(out / 'mc_error.csv', ('n', 'rmse_of_mean', 'sigma_over_sqrt_n', 'relative_scatter_of_std'),
              [(r['n'], f"{r['rmse']:.6f}", f"{r['theory']:.6f}", f"{r['sd_scatter']:.4f}") for r in rows])
    svgplot.line_chart(
        out / 'mc_error.svg',
        [{'name': 'error of the Monte Carlo mean (rms of 200 seeds)', 'x': [math.log10(r['n']) for r in rows], 'y': [math.log10(r['rmse']) for r in rows], 'color': '#1f6fb2'},
         {'name': 'sigma over sqrt N', 'x': [math.log10(r['n']) for r in rows], 'y': [math.log10(r['theory']) for r in rows], 'color': '#c1121f', 'dash': '7 4'}],
        title='Error of the Monte Carlo mean against the number of draws',
        desc='log10 of the root mean square error of the sample mean of the gain of chapter 33 against log10 of the number of draws N from 10 to 10000, with the line sigma over square root of N. A hundredfold more draws give a tenfold smaller error.',
        x_label='log10 of the number of draws N (-)', y_label='log10 of the error (K/(W s))')
    dists = mc.distribution_table()
    write_csv(out / 'mc_distribution.csv', ('distribution', 'std', 'p2_5', 'p97_5', 'min', 'max'),
              [(d['dist'], f"{d['std']:.4f}", f"{d['lo']:.4f}", f"{d['hi']:.4f}", f"{d['min']:.4f}", f"{d['max']:.4f}") for d in dists])
    name = {'uniform': '一様（半幅 0.2 K と 2 %）', 'normal': '正規（標準偏差は一様と同じ）', 'normal2': '正規（半幅を 2 標準偏差に）'}
    dist_rows = [f"| {name[d['dist']]} | {d['std']:.4f} | {d['lo']:.3f} | {d['hi']:.3f} | {d['min']:.3f} | {d['max']:.3f} |" for d in dists]
    lin = mc.linearisation_table()
    write_csv(out / 'mc_linearisation.csv', ('power_half_width', 'first_order_std', 'monte_carlo_std', 'exact_std', 'mean_shift'),
              [(l['p_rel'], f"{l['linear']:.4f}", f"{l['mc']:.4f}", f"{l['exact']:.4f}", f"{l['shift']:.5f}") for l in lin])
    lin_rows = [f"| ±{l['p_rel'] * 100:.0f} % | {l['linear']:.4f} | {l['mc']:.4f} | {l['exact']:.4f} | {l['shift']:.4f} |" for l in lin]
    err_rows = [f"| {r['n']} | {r['rmse']:.5f} | {r['theory']:.5f} | {r['sd_scatter'] * 100:.1f} |" for r in rows]
    return {'mc_first_std': f'{statistics.stdev(first):.4f}', 'mc_first_lo': f'{mc.percentile(ordered, 0.025):.3f}', 'mc_first_hi': f'{mc.percentile(ordered, 0.975):.3f}',
            'mc_err_rows': err_rows, 'mc_sigma': f'{sigma:.4f}', 'mc_exact_mean': f'{mc.exact_mean_gain():.4f}',
            'mc_dist_rows': dist_rows, 'mc_lin_rows': lin_rows}


# --- page 11: cost and reproducibility (S129) ----------------------------------------------------------------------

T_RUN = 12.0                      # s, the SimpleHouse record of chapter 16
WORKERS = (1, 2, 4, 8, 16)


def cost_part(out):
    ts, y = sr.data()
    _, morris_runs = sens.room_morris()
    golden_n = sr.golden_section(sr.sse_of_c(ts, y), 2e5, 5e6, 1.0)[2]
    nm_n = sr.nelder_mead(lambda a, b: idf.sse_gc(ts, y, math.exp(a), math.exp(b)), [math.log(60.0), math.log(1.6e6)], [0.1, 0.1])[2]
    bfgs_fd = gd.fd_bfgs(ts, y, None, 1e-6)
    de_n = 20 * 50
    grid_n = len(doe.GRID_R) * len(doe.GRID_CAP)
    # rounds: the runs one worker of 4 does one after the other.  Golden section and Nelder-Mead choose the next point from the
    # previous result (S202: all n in a row); BFGS can put the 4 evaluations of one central difference gradient side by side.
    bfgs_rounds = bfgs_fd['evals'] - 3 * bfgs_fd['g_evals']
    counts = [('格子', '各変数の値の数の積', f'{len(doe.GRID_R)} × {len(doe.GRID_CAP)}', grid_n, math.ceil(grid_n / 4), ''),
              ('ラテン超方格・無作為', '点の数 N（自由）', '16 点', 16, 4, ''),
              ('Morris の要素効果', 'r (k + 1)', f'r = 12、k = 5', morris_runs, math.ceil(morris_runs / 4), ''),
              ('黄金分割（1 変数）', 'log(幅 / 許容) / log(1.618) + 2', '区間 4.8e6 を 1 まで', golden_n, golden_n, '、ほぼ並列にできない'),
              ('Nelder–Mead 法', '変数の数 k とともに増える（この教材は k = 2 だけ）', 'G と C（対数）', nm_n, nm_n, '、ほぼ並列にできない'),
              ('BFGS と中心差分の勾配', '反復 × (2 k + 線探索)', 'G と C、h = 1e-6', bfgs_fd['evals'], bfgs_rounds, '、勾配の 4 回だけ並列'),
              ('差分進化', '個体数 × 世代', '20 × 50', de_n, de_n // 4, ''),
              ('モンテカルロ法', '標本数 N', '33 章の 1000 回', 1000, 250, '')]
    write_csv(out / 'cost_counts.csv', ('method', 'rule', 'example', 'runs', 'total_seconds_at_12_s', 'wall_seconds_4_workers'),
              [(m, r, e, n, f'{cost.cpu_time(n, T_RUN):.0f}', f'{cost.wall_time(rounds, T_RUN, 1):.0f}') for m, r, e, n, rounds, _ in counts])
    count_rows = [f'| {m} | {r} | {e} | {n} | {cost.cpu_time(n, T_RUN):.0f} s（{span(cost.cpu_time(n, T_RUN))}） | '
                  f'{cost.wall_time(rounds, T_RUN, 1):.0f} s（{span(cost.wall_time(rounds, T_RUN, 1))}{note}） |'
                  for m, r, e, n, rounds, note in counts]
    wall_rows = []
    write_rows = []
    for w in WORKERS:
        wall = cost.wall_time(1000, T_RUN, w)
        write_rows.append((w, f'{wall:.0f}', f'{cost.cpu_time(1000, T_RUN):.0f}', f'{cost.cpu_time(1000, T_RUN) / wall:.2f}'))
        wall_rows.append(f'| {w} | {wall:.0f} s（{span(wall)}） | {cost.cpu_time(1000, T_RUN):.0f} s | {cost.cpu_time(1000, T_RUN) / wall:.2f} |')
    write_csv(out / 'cost_wall.csv', ('workers', 'wall_seconds', 'cpu_seconds', 'speedup'), write_rows)
    text = cost.run_records()
    (out / 'run_records.csv').write_text(text, encoding='utf-8', newline='')
    digest = cost.results_hash(text)
    again = cost.results_hash(cost.run_records())
    other = cost.results_hash(cost.run_records(seed=cost.SEED + 1))
    broken = cost.results_hash(cost.run_records(bad=3))
    bad_text = cost.run_records(bad=3)
    n_err = sum(1 for line in bad_text.splitlines()[1:] if ',error,' in line)
    sums, exact = cost.sum_by_workers()
    write_csv(out / 'sum_by_workers.csv', ('workers', 'sum', 'difference_from_1_worker'), [(w, repr(t), f'{d:.3e}') for w, t, d in sums] + [('fsum', repr(exact), '')])
    sum_rows = [f'| {w} | {t:.6f} | {d:.1e} |' for w, t, d in sums]
    return {'cost_rows': count_rows, 'cost_wall_rows': wall_rows, 'cost_hash': digest, 'cost_hash_again': again, 'cost_hash_other': other,
            'cost_hash_error': broken, 'cost_error_rows': str(n_err), 'cost_sum_rows': sum_rows, 'cost_sum_fsum': f'{exact:.6f}',
            'cost_runs': str(len(text.splitlines()) - 1), 'cost_first_row': text.splitlines()[1], 'cost_bad_row': bad_text.splitlines()[4]}


# --- page 7: weighted sum and Pareto front (S133) ------------------------------------------------------------------

SQ_LAMBDAS = (0.0, 1.0, 3.0, 10.0, 100.0, 1000.0)
PENALTY_MUS = (0.01, 0.03, 0.1, 0.3, 10.0)
TOY_LAMBDAS = (0.5, 1.0, 2.0)
STRATEGY_JA = {'exception': '何も返さない（例外のまま）', 'nan': 'nan を返す', 'zero': '0 を返す', 'large': '1e9 を返す'}


def pareto_part(out):
    ds = pa.designs()
    sq = [(d['cost'], d['sq']) for d in ds]
    dv = [(d['cost'], d['dev']) for d in ds]
    front_sq, hull_sq = pa.pareto_front(sq), pa.supported(sq)
    front_dv, hull_dv = pa.pareto_front(dv), pa.supported(dv)
    write_csv(out / 'pareto_designs.csv', ('design', 'cost_yen', 'sq_deviation_k2h', 'deviation_kh', 'energy_kwh', 'front_sq', 'weighted_sq', 'front_dev', 'weighted_dev'),
              [(d['name'], f"{d['cost']:.2f}", f"{d['sq']:.3f}", f"{d['dev']:.3f}", f"{d['energy']:.4f}", int(i in front_sq), int(i in hull_sq), int(i in front_dv), int(i in hull_dv))
               for i, d in enumerate(ds)])
    name = lambda i: ds[i]['name']
    nice = lambda n: {'pid': 'PID', 'hysteresis': 'ヒステリシス', 'mpc': '1 ステップ MPC'}.get(n, f'w = {n[2:]}')
    ctrl_rows = []
    for i, d in enumerate(ds[:3]):
        doms = [name(j) for j in range(len(ds)) if j != i and pa.dominates(sq[j], sq[i])]
        ctrl_rows.append(f"| {nice(d['name'])} | {d['energy']:.2f} | {d['cost']:.1f} | {d['sq']:.2f} | {d['dev']:.2f} | "
                         + ('なし（非支配）' if not doms else f'{len(doms)} 設計（例: {nice(doms[0])}）') + ' |')
    lam_rows, lam_csv = [], []
    for lam in SQ_LAMBDAS:
        i = pa.weighted_choice(sq, lam)
        lam_rows.append(f"| {lam:g} | {nice(name(i))} | {ds[i]['cost']:.1f} | {ds[i]['sq']:.2f} |")
        lam_csv.append(('sq', f'{lam:g}', name(i), f'{sq[i][0]:.2f}', f'{sq[i][1]:.3f}'))
    bp_sq = pa.breakpoints(sq, hull_sq)
    bp_dv = pa.breakpoints(dv, hull_dv)
    edges = [0.0] + bp_dv + [math.inf]
    dev_rows = []
    for k, i in enumerate(hull_dv):
        lo, hi = edges[k], edges[k + 1]
        span_text = f'{hi:.2f} より小さい' if k == 0 else (f'{lo:.2f} より大きい' if k == len(hull_dv) - 1 else f'{lo:.2f} から {hi:.2f}')
        dev_rows.append(f"| {span_text} | {nice(name(i))} | {ds[i]['cost']:.1f} | {ds[i]['dev']:.2f} |")
        lam_csv.append(('dev', span_text, name(i), f'{dv[i][0]:.2f}', f'{dv[i][1]:.3f}'))
    write_csv(out / 'pareto_lambda.csv', ('penalty', 'lambda', 'chosen_design', 'cost_yen', 'penalty_value'), lam_csv)
    missed = [i for i in front_dv if i not in hull_dv]
    eps_i = pa.epsilon_choice(dv, pa.LIMIT)
    pen_rows, pen_csv = [], []
    for mu in PENALTY_MUS:
        i = pa.penalty_choice(dv, pa.LIMIT, mu)
        over = max(0.0, dv[i][1] - pa.LIMIT)
        pen_rows.append(f"| {mu:g} | {nice(name(i))} | {ds[i]['cost']:.1f} | {ds[i]['dev']:.2f} | {over:.2f} |")
        pen_csv.append((f'{mu:g}', name(i), f'{dv[i][0]:.2f}', f'{dv[i][1]:.3f}', f'{over:.3f}'))
    write_csv(out / 'pareto_penalty.csv', ('mu', 'chosen_design', 'cost_yen', 'deviation_kh', 'excess_over_limit_kh'), pen_csv)
    toy = [(n, x, y) for n, x, y in pa.TOY]
    toy_rows, toy_csv = [], []
    for lam in TOY_LAMBDAS:
        js = [x + lam * y for _, x, y in toy]
        toy_rows.append(f'| {lam:g} | ' + ' | '.join(f'{j:.1f}' for j in js) + ' |')
        toy_csv.append((f'{lam:g}', *(f'{j:.3f}' for j in js)))
    write_csv(out / 'pareto_toy.csv', ('lambda', 'J_A', 'J_B', 'J_C'), toy_csv)
    fails = {s: pa.search_with_failures(s) for s in pa.STRATEGIES}
    write_csv(out / 'pareto_failure.csv', ('strategy', 'status', 'w', 'j', 'evaluations', 'failed_runs'),
              [(s, r['status'], f"{r['w']:.6f}", '' if r['j'] is None else f"{r['j']:.3f}", r['evals'], r['failed']) for s, r in fails.items()])
    fail_rows = []
    for s, r in fails.items():
        if r['status'] == 'stopped':
            fail_rows.append(f"| {STRATEGY_JA[s]} | {r['evals']} 回目の評価で中断（w = {r['w']:.2f}） | - | - |")
        else:
            fail_rows.append(f"| {STRATEGY_JA[s]} | {r['evals']} 回（うち失敗 {r['failed']} 回） | {r['w']:.4f} | {r['j']:.2f} |")
    kinds = {i: ('weighted' if i in hull_dv else 'front' if i in front_dv else 'dominated') for i in range(len(ds))}
    series = []
    for kind, label, color in (('dominated', 'dominated', '#8a8a8a'), ('front', 'non-dominated, no weight selects it', '#c1121f'), ('weighted', 'selected by some weight', '#1f6fb2')):
        idx = [i for i in range(len(ds)) if kinds[i] == kind]
        series.append({'name': label, 'x': [dv[i][0] for i in idx], 'y': [dv[i][1] for i in idx], 'color': color})
    svgplot.scatter_chart(
        out / 'pareto_front.svg', series,
        title='Cost and deviation of 17 designs of the room at R = 3 K/kW',
        desc=f'Electricity cost in yen against the deviation sum |e| dt in K h for {len(ds)} designs. {len(front_dv)} are non-dominated; only {len(hull_dv)} of them minimise the weighted sum for some weight, the other {len(missed)} lie above the line between neighbours.',
        x_label='cost for 24 h (yen)', y_label='sum of |T - 21| dt (K h)')
    toy_hull = pa.supported([(x, y) for _, x, y in toy])
    return {
        'pa_designs': str(len(ds)), 'pa_front_sq': str(len(front_sq)), 'pa_hull_sq': str(len(hull_sq)),
        'pa_front_dev': str(len(front_dv)), 'pa_hull_dev': str(len(hull_dv)), 'pa_missed': str(len(missed)),
        'pa_ctrl_rows': ctrl_rows, 'pa_lam_rows': lam_rows, 'pa_dev_rows': dev_rows, 'pa_pen_rows': pen_rows, 'pa_toy_rows': toy_rows,
        'pa_fail_rows': fail_rows, 'pa_bp_first': f'{bp_sq[0]:.2f}', 'pa_bp_last': f'{bp_sq[-1]:.1f}', 'pa_bp_dev': [f'{b:.2f}' for b in bp_dv],
        'pa_eps_name': nice(name(eps_i)), 'pa_eps_cost': f'{dv[eps_i][0]:.1f}', 'pa_eps_dev': f'{dv[eps_i][1]:.2f}', 'pa_limit': f'{pa.LIMIT:g}',
        'pa_eps_on_hull': str(eps_i in hull_dv), 'pa_toy_hull': str(len(toy_hull)),
        'pa_nan_first': str(pa.min_with_nan([math.nan, 3.0, 2.0])), 'pa_nan_second': f'{pa.min_with_nan([3.0, math.nan, 2.0]):.1f}',
        'pa_opt_w': f"{fails['large']['w']:.4f}",
    }


# --- page 9: multi-step MPC (S133) ----------------------------------------------------------------------------------

HORIZONS = (1, 2, 4, 8, 16)
BINARY_RUN = (1, 2, 4, 8)
BINARY_COUNT_ONLY = (16, 24)


def horizon_part(out):
    rows_csv, rows3, rows2, bin_rows, res2 = [], [], [], [], {}
    for resistance in (3.0, 2.0):
        for n in HORIZONS:
            r = hz.run_gradient(n, resistance)
            rows_csv.append(('gradient', n, f'{resistance:.1f}', f"{r['energy']:.3f}", f"{r['dev']:.3f}", f"{r['sq']:.3f}", r['solves'], r['evals'], f"{r['per_solve']:.1f}"))
            if resistance == 3.0:
                rows3.append(f"| {n} | {r['energy']:.2f} | {r['dev']:.2f} | {r['sq']:.2f} | {r['per_solve']:.1f} | {r['evals']} | {2 ** n} |")
            else:
                res2[n] = r
                rows2.append(f"| {n} | {r['energy']:.2f} | {r['dev']:.2f} |")
    per = {n: next(float(r[8]) for r in rows_csv if r[0] == 'gradient' and r[1] == n and r[2] == '3.0') for n in HORIZONS}
    for n in BINARY_RUN:
        r = hz.run_binary(n, 3.0)
        rows_csv.append(('binary', n, '3.0', f"{r['energy']:.3f}", f"{r['dev']:.3f}", f"{r['sq']:.3f}", r['solves'], r['evals'], f"{r['per_solve']:.1f}"))
        bin_rows.append(f"| {n} | {r['energy']:.2f} | {r['dev']:.2f} | {r['sq']:.2f} | {2 ** n} | {r['evals']} |")
    for n in BINARY_COUNT_ONLY:
        bin_rows.append(f"| {n} | 未実行 | 未実行 | 未実行 | {2 ** n} | {96 * 2 ** n} |")
    write_csv(out / 'horizon_closed_loop.csv', ('method', 'steps', 'resistance_k_per_kw', 'energy_kwh', 'deviation_kh', 'sq_deviation_k2h', 'solves', 'evaluations', 'evaluations_per_solve'), rows_csv)
    svgplot.line_chart(
        out / 'horizon_evals.svg',
        [{'name': 'projected gradient (evaluations per solve)', 'x': list(HORIZONS), 'y': [math.log10(per[n]) for n in HORIZONS], 'color': '#1f6fb2'},
         {'name': 'all on/off sequences (2^N)', 'x': list(HORIZONS), 'y': [math.log10(2 ** n) for n in HORIZONS], 'color': '#c1121f', 'dash': '7 4'}],
        title='Evaluations per solve against the prediction horizon N',
        desc='log10 of the evaluations of one solve against the number of steps N from 1 to 16. The enumeration of all on/off sequences needs 2^N; the projected gradient method, warm started, needs 2.0 gradient evaluations at N = 1 and 246.3 at N = 16.',
        x_label='prediction horizon N (steps of 0.25 h)', y_label='log10 of evaluations per solve (-)')
    ch36 = hz.cap.run('mpc', 3.0)               # chapter 36's one-step MPC: N = 1 must give the same numbers
    r2 = res2
    r2_text = (f"電力量は N = 1 の {r2[1]['energy']:.2f} が N = 4 で {r2[4]['energy']:.2f}、逸脱は {r2[1]['dev']:.2f} が {r2[4]['dev']:.2f} で止まり")
    assert (f"{r2[8]['energy']:.2f}", f"{r2[8]['dev']:.2f}") == (f"{r2[4]['energy']:.2f}", f"{r2[4]['dev']:.2f}") == (f"{r2[16]['energy']:.2f}", f"{r2[16]['dev']:.2f}")
    return {'hz_rows': rows3, 'hz_rows_r2': rows2, 'hz_r2_text': r2_text, 'hz_bin_rows': bin_rows, 'hz_ch36_e': f"{ch36['energy']:.2f}", 'hz_ch36_dev': f"{ch36['dev']:.2f}",
            'hz_tol': f'{hz.TOL:.0e}'.replace('e-0', 'e-'), 'hz_tau_steps': f"{3.0 * hz.hv.CAPACITY / hz.hv.DT:.0f}"}



# --- page 10: response surface (S133) -------------------------------------------------------------------------------

def surrogate_part(out):
    rows, (lo, hi) = sg.study()
    write_csv(out / 'surrogate_fit.csv', ('degree', 'coefficients', 'train_rms_kwh', 'validation_rms_kwh', 'validation_max_kwh', 'leave_one_out_rms_kwh'),
              [(r['degree'], r['coefficients'], f"{r['train']:.4f}", f"{r['valid']:.4f}", f"{r['valid_max']:.4f}", f"{r['loo']:.4f}") for r in rows])
    fit_rows = [f"| {r['degree']} 次 | {r['coefficients']} | {r['train']:.3f} | {r['valid']:.3f} | {r['valid_max']:.2f} | {r['loo']:.3f} |" for r in rows]
    ext = sg.extrapolation()
    write_csv(out / 'surrogate_extrapolation.csv', ('resistance_k_per_kw', 'heater_limit_kw', 'true_kwh', 'quadratic_kwh', 'error_kwh'),
              [(f"{e['r']:.1f}", f'{sg.EXTRAPOLATION_CAP:.1f}', f"{e['true']:.3f}", f"{e['pred']:.3f}", f"{e['pred'] - e['true']:.3f}") for e in ext])
    ext_rows = [f"| {e['r']:.1f} | {e['true']:.2f} | {e['pred']:.2f} | {e['pred'] - e['true']:+.2f} |" for e in ext]
    svgplot.line_chart(
        out / 'surrogate_extrapolation.svg',
        [{'name': 'room model (24 h electricity)', 'x': [e['r'] for e in ext], 'y': [e['true'] for e in ext], 'color': '#1f6fb2'},
         {'name': 'quadratic response surface', 'x': [e['r'] for e in ext], 'y': [e['pred'] for e in ext], 'color': '#c1121f', 'dash': '7 4'}],
        title='Quadratic response surface against the room model along R (heater limit 6 kW)',
        desc='Electricity for 24 h in kWh against the thermal resistance R from 1 to 8 K/kW. The fit used samples with R from 2 to 6. Inside that range the surface is within 4 kWh; below 2 the model is flat at 48 kWh while the surface rises, and above 6 the model keeps falling while the surface rises again.',
        x_label='thermal resistance R (K/kW)', y_label='electricity for 24 h (kWh)')
    by = {r['degree']: r for r in rows}
    inside = max(abs(e['pred'] - e['true']) for e in ext if 2.0 <= e['r'] <= 6.0)
    return {'sg_fit_rows': fit_rows, 'sg_ext_rows': ext_rows, 'sg_lo': f'{lo:.2f}', 'sg_hi': f'{hi:.2f}', 'sg_inside': f'{inside:.2f}',
            'sg_ratio4': f"{by[4]['valid'] / by[4]['train']:.0f}", 'sg_first': f"{by[1]['valid'] / by[1]['train']:.2f}"}


def build(out):
    out = Path(out)
    values = {}
    for part in (sweep_part, design_part, sensitivity_part, identification_part, search_part, gradient_part, global_part, monte_carlo_part, cost_part,
                 pareto_part, horizon_part, surrogate_part):
        values.update(part(out))
    values.pop('fit', None)
    return values


def CLAIMS(values):
    v = values
    claims = list(v['grid_rows'].values()) + [v['grid_total'], v['grid_ok'], v['grid_err'], v['grid_err_text']] + v['count_rows']
    claims += v['design_rows'] + [v['ref_mean'], v['hash_seed'], v['hash_other']]
    claims += v['fd_rows'] + list(v['best_central']) + list(v['best_forward']) + [v['theory_forward'], v['theory_central'], v['jac_gap']]
    claims += v['morris_rows'] + [v['morris_runs']]
    claims += v['trace_rows'] + v['plain_rows'] + v['win_rows'] + v['split_rows']
    claims += [v['fit_g'], v['fit_c'], v['fit_iters'], v['fit_sse'], v['fit_rms'], v['fit_g_err'], v['fit_c_err'], v['far_damped_iters'],
               v['three_g'], v['three_c'], v['mc_sd_g'], v['mc_sd_c'], v['mc_iters'], v['pred_sd_g'], v['pred_sd_c'], v['sigma'],
               v['split_g'], v['split_c'], v['n_train'], v['n_valid']]
    claims += [v['golden_x'], v['golden_n'], v['golden_theory'], v['golden_f'], *v['bi_both'], *v['bi_right'], *v['nm'].values(), v['nm_g'], v['nm_c']]
    claims += v['grad_rows'] + [v['grad_ref']]
    claims += v['gd_method_rows'] + v['gd_raw_rows'] + v['gd_fd_rows'] + [v['gd_g'], v['gd_c'], v['gd_sse'], v['gd_kappa'], v['gd_rate']]
    claims += v['go_rows'] + [v['go_fail_seed'], v['go_fail_f'], v['go_room_total'], v['go_room_min'], v['go_room_max'], v['go_room_spread']]
    claims += [v['mc_first_std'], v['mc_first_lo'], v['mc_first_hi'], v['mc_sigma'], v['mc_exact_mean']] + v['mc_err_rows'] + v['mc_dist_rows'] + v['mc_lin_rows']
    claims += v['cost_rows'] + v['cost_wall_rows'] + [v['cost_hash'], v['cost_hash_other'], v['cost_hash_error'], v['cost_error_rows'], v['cost_first_row'], v['cost_bad_row']] + v['cost_sum_rows'] + [v['cost_sum_fsum']]
    claims += v['pa_ctrl_rows'] + v['pa_lam_rows'] + v['pa_dev_rows'] + v['pa_pen_rows'] + v['pa_toy_rows'] + v['pa_fail_rows']
    claims += [v['pa_designs'], v['pa_front_dev'], v['pa_hull_dev'], v['pa_missed'], v['pa_bp_first'], v['pa_bp_last'], *v['pa_bp_dev'],
               v['pa_eps_cost'], v['pa_eps_dev'], v['pa_limit'], v['pa_opt_w'], v['pa_nan_second']]
    claims += v['hz_rows'] + [v['hz_r2_text']] + v['hz_bin_rows'] + [v['hz_ch36_e'], v['hz_ch36_dev'], v['hz_tol'], v['hz_tau_steps']]
    claims += v['sg_fit_rows'] + v['sg_ext_rows'] + [v['sg_lo'], v['sg_hi'], v['sg_inside'], v['sg_ratio4']]
    seen = []
    for c in claims:
        if c not in seen:
            seen.append(c)
    return seen


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
