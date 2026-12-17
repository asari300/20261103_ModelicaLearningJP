#!/usr/bin/env python3
"""Solver deep dive, five pages added in S156: L1-9 initialization, L1-10 clocks, L2-9 dense output, L2-10 sparse and Krylov, L3-10 fixed steps.

The experiments are in src/Python/solvers/{dense_out,init_cons,sparse_krylov,fixed_rt,clocked}.py (standard library only).  build() writes the CSV
and three SVGs to data/solver-extra-a/ and makes the table rows that the pages contain verbatim.  The omc results (omc_init.csv, provenance.json)
are written by src/Modelica/solver-experiments/refresh_solver_extra_a.py; this module only copies them and never calls omc.

    python3 src/Python/figures/fig_solver_extra_a.py --rows      # print the table rows of the pages
"""
import csv
import math
import shutil
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'solvers'))
import clocked  # noqa: E402
import dense_out  # noqa: E402
import fixed_rt  # noqa: E402
import init_cons  # noqa: E402
import sparse_krylov  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'solver-extra-a'
SOURCE = ROOT / 'data' / TOPIC
CHAPTERS = tuple(f'book/deep-dive/solvers/{n}.md' for n in ('l1-9-initialization', 'l1-10-clocks', 'l2-9-dense-output', 'l2-10-sparse-krylov', 'l3-10-fixed-realtime'))
SHOWN_STARTS = (-30, -10, 0, 5, 10, 30)
HELD_OUT = {'plain': '素の Newton', 'damped': '減衰つき', 'h10': 'ホモトピー 10 歩', 'h30': 'ホモトピー 30 歩'}


def g(x, digits=4):
    """Significant digits without the leading zero of the exponent (2e-06 -> 2e-6)."""
    return f'{x:.{digits}g}'.replace('e-0', 'e-').replace('e+0', 'e+')


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def compute():
    v = {}
    v['interp'] = [(h, dense_out.fixed_errors(h)) for h in dense_out.FIXED_STEPS]
    v['outputs'] = dense_out.output_table()
    v['events'] = [(rt, dense_out.level_event(rt, at, 'secant'), dense_out.level_event(rt, at, 'dense')) for rt, at in dense_out.EVENT_TOLS]
    v['basin'] = init_cons.basin()
    v['fill'] = sparse_krylov.fill_table()
    v['scale'] = sparse_krylov.scale_table()
    v['size'] = sparse_krylov.size_table()
    v['fixed'] = fixed_rt.table()
    v['loop'] = [(ts, *clocked.sampled_response(ts)) for ts in clocked.TICKS_E1]
    v['critical'] = clocked.critical_ts()
    v['align'] = clocked.alignment_errors()
    v['adaptive'] = [(None, clocked.adaptive_run(None))] + [(ts, clocked.adaptive_run(ts)) for ts in clocked.E3_TICKS]
    return v


def slope_row(rows, keys):
    return [dense_out.slope(rows[-2][1][k], rows[-1][1][k]) for k in keys]


def rows_dense(v):
    keys = ('node', 'linear', 'hermite', 'dense')
    out = [f'| {g(h)} | ' + ' | '.join(g(e[k]) for k in keys) + ' |' for h, e in v['interp']]
    out.append('| 傾き（0.05 と 0.025） | ' + ' | '.join(f'{s:.2f}' for s in slope_row(v['interp'], keys)) + ' |')
    outs = []
    for n, stop, free in v['outputs']:
        outs.append(f"| {n} | {stop['attempts']} | {stop['evaluations']} | {g(stop['max_error'], 3)} | {free['attempts']} | {free['evaluations']} | {g(free['max_error'], 3)} |")
    events = [f"| {g(rt)} | {g(sec[0], 3)} | {g(den[0], 3)} | {sec[1]} |" for rt, sec, den in v['events']]
    return {'dense_interp': out, 'dense_outputs': outs, 'dense_events': events}


def rows_init(v, omc):
    counts = [f'| {name} | {n} | {m} | {init_cons.counts(n, m)[0]} | {init_cons.counts(n, m)[1]} | {init_cons.counts(n, m)[2]} |' for name, n, m in init_cons.EXAMPLES]
    cell = lambda r: '収束せず' if not r[0] else f'{r[1]} 回'
    basin = [f'| {row[0]} | ' + ' | '.join(cell(r) for r in row[1:]) + ' |' for row in v['basin'] if row[0] in SHOWN_STARTS]
    total = len(v['basin'])
    basin.append(f'| 収束した開始値（{total} 個中） | ' + ' | '.join(str(sum(1 for row in v['basin'] if row[k][0])) for k in range(1, 5)) + ' |')
    first = []
    for h in (0.1, 0.01):
        for z0 in (0.0, 0.5, 1.0):
            e, b = init_cons.first_step(h, z0)
            x = init_cons.exact_x(h)
            first.append(f'| {g(h)} | {g(z0)} | {g(e)} | {g(b)} | {g(x)} | {g(abs(e - x), 3)} | {g(abs(b - x), 3)} |')
    label = {'not_fully_specified': '初期条件が足りない', 'over_specified': '初期条件が多すぎる', 'not_evaluable_start': 'コンパイル時に整合を判定できない'}
    omc_rows = []
    for r in omc:
        if r['model'] == 'Heater':
            continue
        warn = '、'.join(label[w] for w in r['build_warnings'].split(';') if w) or 'なし'
        done = '成功' if r['initialized'] == 'yes' else '失敗（矛盾）'
        omc_rows.append(f"| `{r['model']}` | {warn} | {done} | {r['time0'].replace(';', '、') or '結果なし'} |")
    heater = [r for r in omc if r['model'] == 'Heater']
    heater_row = f"| `Heater`（開始値 3 通り、`-nls` 4 通り） | なし | {sum(1 for r in heater if r['initialized'] == 'yes')}／{len(heater)} 通りが成功 | T=4.98904 |"
    omc_rows.append(heater_row)
    return {'init_counts': counts, 'init_basin': basin, 'init_first': first, 'init_omc': omc_rows}


def rows_sparse(v):
    fill = []
    for e in v['fill']:
        cells = [f"{e[k][0]} / {e[k][1]}" for k in ('natural', 'rcm', 'mindeg')]
        fill.append(f"| {e['m']} | {e['n']} | {e['nnz_a']} | {e['n'] ** 2} / {e['dense_ops']} | " + ' | '.join(cells) + ' |')
    scale = [f'| {g(s)} | {a} | {b} | {c} |' for s, a, b, c in v['scale']]
    size = [f'| {m} | {n} | {a} | {b} |' for m, n, a, b in v['size']]
    return {'sparse_fill': fill, 'sparse_scale': scale, 'sparse_size': size}


def rows_fixed(v):
    names = {'euler': '陽的 Euler', 'rk4': 'RK4', 'be1': '後退 Euler・Newton 1 回', 'be2': '後退 Euler・Newton 2 回', 'be3': '後退 Euler・Newton 3 回', 'beN': '後退 Euler・Newton を収束まで'}
    grid = {(m, s): r for m, s, r in v['fixed']}
    err = []
    for m in fixed_rt.METHODS:
        err.append(f'| {names[m]} | ' + ' | '.join('不安定' if not grid[(m, s)]['stable'] else g(grid[(m, s)]['max_error'], 3) for s in fixed_rt.STEPS) + ' |')
    ops = []
    for m in fixed_rt.METHODS:
        r = grid[(m, 80)]
        ops.append(f"| {names[m]} | {r['worst_step_ops']} | {r['worst_iterations'] or '-'} | {'-' if not r['stable'] else r['ops']} |")
    return {'fixed_error': err, 'fixed_ops': ops}


def rows_clock(v):
    loop = [f"| {g(ts)} | {rad:.4f} | {'安定' if rad < 1 else '不安定'} | {g(over, 4) if rad < 1 else '発散'} |" for ts, over, rad in v['loop']]
    align = [f"| {g(h)} | {'割り切る' if aligned else '割り切らない'} | {g(err, 3)} |" for h, aligned, err in v['align']]
    steps = [f"| {'なし（連続）' if ts is None else g(ts)} | {r['steps']} | {r['evaluations']} | {r['ticks']} |" for ts, r in v['adaptive']]
    extra = [f'| 連続の制御器の行き過ぎ量 | {g(clocked.continuous_overshoot(), 4)} % |', f"| 安定の限界の Ts | {g(v['critical'], 4)} s |"]
    return {'clock_loop': loop, 'clock_align': align, 'clock_steps': steps, 'clock_extra': extra}


def read_omc():
    with (SOURCE / 'omc_init.csv').open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def all_rows(v):
    out = {}
    out.update(rows_dense(v))
    out.update(rows_init(v, read_omc()))
    out.update(rows_sparse(v))
    out.update(rows_fixed(v))
    out.update(rows_clock(v))
    return out


def build(out):
    out = Path(out)
    v = compute()
    shutil.copyfile(SOURCE / 'omc_init.csv', out / 'omc_init.csv') if SOURCE != out else None
    shutil.copyfile(SOURCE / 'omc_init_nls.csv', out / 'omc_init_nls.csv') if SOURCE != out else None
    shutil.copyfile(SOURCE / 'provenance.json', out / 'provenance.json') if SOURCE != out else None
    write_csv(out / 'dense_interp.csv', ('h_s', 'node_max', 'linear_max', 'hermite_max', 'dense_max'),
              [(g(h, 6), *(g(e[k], 6) for k in ('node', 'linear', 'hermite', 'dense'))) for h, e in v['interp']])
    write_csv(out / 'dense_outputs.csv', ('outputs', 'stop_attempts', 'stop_f_evals', 'stop_max_error', 'dense_attempts', 'dense_f_evals', 'dense_max_error'),
              [(n, s['attempts'], s['evaluations'], g(s['max_error'], 6), d['attempts'], d['evaluations'], g(d['max_error'], 6)) for n, s, d in v['outputs']])
    write_csv(out / 'dense_events.csv', ('rtol', 'secant_error_s', 'dense_error_s', 'f_evals', 'step_s'),
              [(g(rt), g(sec[0], 6), g(den[0], 6), sec[1], g(sec[2], 6)) for rt, sec, den in v['events']])
    write_csv(out / 'init_basin.csv', ('start', 'plain_ok', 'plain_iter', 'damped_ok', 'damped_iter', 'hom10_ok', 'hom10_iter', 'hom30_ok', 'hom30_iter'),
              [(row[0], *(x for r in row[1:] for x in (int(r[0]), r[1]))) for row in v['basin']])
    write_csv(out / 'init_first_step.csv', ('h_s', 'z0', 'explicit_euler_x', 'backward_euler_x', 'exact_x'),
              [(g(h, 6), g(z0), g(init_cons.first_step(h, z0)[0], 8), g(init_cons.first_step(h, z0)[1], 8), g(init_cons.exact_x(h), 8)) for h in (0.1, 0.01) for z0 in (0.0, 0.5, 1.0)])
    write_csv(out / 'sparse_fill.csv', ('m', 'n', 'nnz_a', 'order', 'nnz_lu', 'factor_ops'),
              [(e['m'], e['n'], e['nnz_a'], k, *e[k]) for e in v['fill'] for k in ('natural', 'rcm', 'mindeg')])
    write_csv(out / 'sparse_gmres.csv', ('case', 'value', 'none', 'ilu0'),
              [('scale', g(s), a, c) for s, a, b, c in v['scale']] + [('grid', m, a, b) for m, n, a, b in v['size']])
    write_csv(out / 'fixed_steps.csv', ('method', 'steps', 'dt_s', 'stable', 'max_error', 'ops', 'worst_step_ops', 'worst_iterations'),
              [(m, s, g(fixed_rt.T_END / s, 6), int(r['stable']), '' if r['max_error'] is None else g(r['max_error'], 6), r['ops'], r['worst_step_ops'], r['worst_iterations']) for m, s, r in v['fixed']])
    write_csv(out / 'clock_loop.csv', ('Ts_s', 'overshoot_percent', 'spectral_radius'), [(g(ts), g(o, 6), g(r, 6)) for ts, o, r in v['loop']])
    write_csv(out / 'clock_align.csv', ('step_s', 'divides_Ts', 'max_error'), [(g(h, 6), int(a), g(e, 6)) for h, a, e in v['align']])
    write_csv(out / 'clock_steps.csv', ('Ts_s', 'attempts', 'f_evals', 'ticks'), [('' if ts is None else g(ts), r['steps'], r['evaluations'], r['ticks']) for ts, r in v['adaptive']])
    # figures
    hs = [math.log10(h) for h, _ in v['interp']]
    series = [{'name': name, 'x': hs, 'y': [math.log10(e[k]) for _, e in v['interp']], 'color': c, 'dash': d}
              for name, k, c, d in (('linear', 'linear', '#c1121f', ''), ('cubic Hermite', 'hermite', '#e76f51', '7 4'), ('quartic dense output', 'dense', '#1f6fb2', ''), ('step nodes', 'node', '#2a9d8f', '2 3'))]
    svgplot.line_chart(out / 'dense_interp.svg', series, title='Largest error between the nodes of fixed Dormand-Prince steps (log10 scale)',
                       desc='Linear interpolation has slope 2, cubic Hermite about 4 and the quartic dense output about 5; the nodes themselves are most accurate. Own Python experiment.',
                       x_label='log10 of step h (s)', y_label='log10 of largest error')
    fill_series = [{'name': name, 'x': [math.log10(e['n']) for e in v['fill']], 'y': [math.log10(e[k][0]) for e in v['fill']], 'color': c, 'dash': d}
                   for name, k, c, d in (('natural', 'natural', '#c1121f', ''), ('reverse Cuthill-McKee', 'rcm', '#e76f51', '7 4'), ('minimum degree', 'mindeg', '#1f6fb2', ''))]
    fill_series.append({'name': 'dense n^2', 'x': [math.log10(e['n']) for e in v['fill']], 'y': [math.log10(e['n'] ** 2) for e in v['fill']], 'color': '#2a9d8f', 'dash': '2 3'})
    svgplot.line_chart(out / 'sparse_fill.svg', fill_series, title='Nonzeros of L+U of the 2D heat grid matrix against the number of unknowns n (log10 scale)',
                       desc='The natural order grows faster than n log n; minimum degree keeps the factors smallest; a dense factor would need n squared entries. Own Python experiment.',
                       x_label='log10 of n', y_label='log10 of nonzeros of L+U')
    scan = [0.05 + 0.05 * i for i in range(30)]
    svgplot.line_chart(out / 'clock_radius.svg', [{'name': 'spectral radius', 'x': scan, 'y': [clocked.radius(t) for t in scan], 'color': '#1f6fb2', 'dash': ''}],
                       title='Spectral radius of the sampled loop against the sample period Ts (stable below 1)',
                       desc='The exactly discretized loop of a lag plus an integrator with proportional gain 4 becomes unstable above about 0.55 s. Own Python experiment.',
                       x_label='sample period Ts (s)', y_label='spectral radius', y_min=0.8, y_max=1.6, hlines=((1.0, 'limit 1', '4 3', 0),))
    (out / 'README.md').write_text('\n'.join([
        '# data/solver-extra-a', '',
        'Results for five pages of the solver deep dive added in S156: L1-9 initialization, L1-10 clocks, L2-9 dense output, L2-10 sparse and Krylov, L3-10 fixed steps.', '',
        '- The CSV and SVG files are made by `python3 scripts/build_figures.py` from the standard-library Python in src/Python/solvers/ (dense_out, init_cons, sparse_krylov, fixed_rt, clocked).',
        '  They are deterministic and compared byte for byte by `--check`.  Cost is counted (evaluations, operations), never timed.',
        '- omc_init.csv, omc_init_nls.csv and provenance.json are written by `python3 src/Modelica/solver-experiments/refresh_solver_extra_a.py` (OpenModelica 1.27.2, run on the local machine).',
        '  The tests and the figure module only read them; they never call omc.', ''
    ]), encoding='utf-8')
    return {'rows': all_rows(v)}


def CLAIMS(values):
    return [line for lines in values['rows'].values() for line in lines]


if __name__ == '__main__':
    if '--rows' in sys.argv:
        for name, lines in all_rows(compute()).items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
    else:
        svgplot.main(build, TOPIC)
