#!/usr/bin/env python3
"""Optimization deep dive, level 1 (S127): sweep and design of experiments, sensitivity, Gauss-Newton identification, search methods.

The computations are in src/Python/optimization/ (doe, sensitivity, identify, search).  The room, the MPC and the
objective are those of chapter 36, the 1R1C room and its synthetic data are those of chapter 33; nothing is rewritten.
This module writes data/optimization/ (CSV and SVG) and says which numbers the pages of book/deep-dive/optimization/ must contain.
Wall-clock timing is not written here: it changes from run to run (python3 src/Python/optimization/doe.py --time).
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

ident = idf.ident
TOPIC = 'optimization'
CHAPTERS = ('book/deep-dive/optimization/l1-1-sweep-and-doe.md',
            'book/deep-dive/optimization/l1-2-sensitivity.md',
            'book/deep-dive/optimization/l1-3-identification.md',
            'book/deep-dive/optimization/l1-4-search-methods.md')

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


def build(out):
    out = Path(out)
    values = {}
    for part in (sweep_part, design_part, sensitivity_part, identification_part, search_part):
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
    seen = []
    for c in claims:
        if c not in seen:
            seen.append(c)
    return seen


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
