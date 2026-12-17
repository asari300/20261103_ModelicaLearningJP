#!/usr/bin/env python3
"""Solver deep dive L2-8 (comparison of methods), S145.

No new run.  This module only reads the CSVs that earlier sessions wrote (data/solvers/, data/solver-om/, data/solver-rumoca/,
data/solver-fmu-types/, data/solver-borrow/) and puts the numbers of the same problems side by side in data/solver-summary/summary.csv.
When an input changes, the output changes and `scripts/build_figures.py --check` finds it.  The table rows that the page contains
verbatim are made here (CLAIMS), so the page cannot drift from the CSVs.

    python3 src/Python/figures/fig_solver_summary.py --rows      # print the table rows of the page
"""
import csv
import sys
from pathlib import Path

import svgplot  # noqa: F401  (main() of the standard entry point lives there)

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'solver-summary'
CHAPTERS = ('book/deep-dive/solvers/l2-8-comparison.md',)
PY, OM, RUM = 'Python（標準ライブラリ、手元）', 'omc 1.27.2', 'Rumoca 0.10.4'
FIELDS = ('problem', 'method', 'tool', 'condition', 'cost_kind', 'cost', 'max_error', 'switches', 'source')


def read(rel):
    with (ROOT / 'data' / rel).open(newline='') as f:
        return list(csv.DictReader(f))


def g(x):
    """Four significant digits, as the pages print them (2.719e-06, 0.001847)."""
    return f'{float(x):.4g}'


def one(rows, **where):
    found = [r for r in rows if all(r[k] == v for k, v in where.items())]
    assert len(found) == 1, (where, len(found))
    return found[0]


def rows_all():
    out = []

    def add(problem, method, tool, condition, cost_kind, cost, err, switches, source):
        out.append(dict(zip(FIELDS, (problem, method, tool, condition, cost_kind, str(cost), err, switches, source))))

    # --- RC: der(v) = 1 - v, 5 s, exact 1 - exp(-t). The same problem in Python (L1-4, L2-2), omc (L3-1) and Rumoca (L3-4)
    slopes, work = read('solvers/order_slopes.csv'), read('solvers/work_for_error.csv')
    for method, col in (('Euler', 'max_error_euler_v'), ('Heun', 'max_error_heun_v'), ('RK4', 'max_error_rk4_v')):
        w = one(work, method=method)
        s = one(slopes, dt_s=w['largest_dt_s'])
        add('rc', method, PY, f"最大誤差 1e-3 V 以下で最大の刻み {w['largest_dt_s']} s", 'f 評価', w['evaluations'], g(s[col]), '', 'solvers/work_for_error.csv、order_slopes.csv')
    for r in read('solvers/adaptive_tolerance.csv'):
        add('rc', 'Dormand-Prince 5(4)', PY, f"可変刻み rtol {r['rtol']}、atol {r['atol']}", 'f 評価', r['f_evaluations'], g(r['max_error_v']), '', 'solvers/adaptive_tolerance.csv')
    methods = read('solver-om/methods.csv')
    for m in ('dassl', 'ida', 'cvode', 'gbode', 'euler', 'rungekutta'):
        r = one(methods, model='RC', method=m, build='default')
        add('rc', m, OM, 'tolerance 1e-6、500 区間', 'f 評価', r['f_calls'], g(r['max_error']), '', 'solver-om/methods.csv')
    runs = read('solver-rumoca/runs.csv')
    for m in ('bdf', 'rk-like', 'velimplicit'):
        r = one(runs, model='RC', solver=m)
        add('rc', m + ('（auto と同じ出力）' if m == 'bdf' else ''), RUM, '許容誤差の既定 1e-6、--dt 0.01', '数えていない', '—', g(r['max_error']), '', 'solver-rumoca/runs.csv')

    # --- stiff: eigenvalues -1 and -1000.  Python two_mode and the omc/Rumoca Stiff2 are different systems with the same eigenvalues
    for r in read('solvers/two_mode.csv'):
        if r['dt_s'] == '0.0025':
            add('stiff', '前進 Euler（陽）', PY + '、2 蓄熱体', f"刻み {r['dt_s']} s", '歩数', r['steps_to_5_s'], f"発散（{r['explicit_diverged_at_step']} 歩目）", '', 'solvers/two_mode.csv')
        if r['dt_s'] == '0.0016':
            add('stiff', '前進 Euler（陽）', PY + '、2 蓄熱体', f"刻み {r['dt_s']} s", '歩数', r['steps_to_5_s'], g(r['explicit_error_after_0.1_s_v']), '', 'solvers/two_mode.csv')
        if r['dt_s'] in ('0.02', '0.0016'):
            add('stiff', '後退 Euler（陰）', PY + '、2 蓄熱体', f"刻み {r['dt_s']} s", '歩数', r['steps_to_5_s'], g(r['implicit_error_after_0.1_s_v']), '', 'solvers/two_mode.csv')
    chain = read('solvers/explicit_vs_implicit.csv')
    for name, label in (('RK4', 'RK4（陽）'), ('backward Euler', '後退 Euler（陰）'), ('BDF2', 'BDF2（陰）')):
        r = one(chain, n='100', method=name)
        add('stiff', label, PY + '、熱伝導の鎖 n=100', f"最大誤差 1e-3 以下の最小の方法。演算（密）{r['ops_dense']}、（三重対角）{r['ops_tridiagonal']}", 'f 評価', r['f_evaluations'], g(r['max_error']), '', 'solvers/explicit_vs_implicit.csv')
    for m in ('dassl', 'ida', 'cvode', 'gbode', 'euler', 'rungekutta'):
        r = one(methods, model='Stiff2', method=m, build='default')
        add('stiff', m, OM + '、Stiff2', 'tolerance 1e-6、500 区間', 'f 評価', r['f_calls'], g(r['max_error']) if r['max_error'] != 'inf' else 'inf', '', 'solver-om/methods.csv')
    for m in ('bdf', 'rk-like', 'velimplicit'):
        r = one(runs, model='Stiff2', solver=m)
        add('stiff', m, RUM + '、Stiff2', '許容誤差の既定 1e-6、--dt 0.01', '数えていない', '—', g(r['max_error']), '', 'solver-rumoca/runs.csv')

    # --- events.  heater: own experiment (L1-7).  RoomControl: the same model in omc, Rumoca, the ME FMU and the borrowed RK4
    for r in read('solvers/heater_fixed.csv'):
        if r['dt_s'] == '0.0625':
            add('event', 'RK4（固定刻み）、切替が歩の中', PY + '、ヒーター', f"刻み {r['dt_s']} s、{r['steps']} 歩", 'f 評価', int(r['steps']) * 4, g(r['max_error_jump_inside_step']), '', 'solvers/heater_fixed.csv')
            add('event', 'RK4（固定刻み）、切替で歩を切る', PY + '、ヒーター', f"刻み {r['dt_s']} s、{r['steps']} 歩", '歩数', r['steps'], g(r['max_error_event_located']), '', 'solvers/heater_fixed.csv')
    for r in read('solvers/heater_adaptive.csv'):
        if r['rtol'] == '1e-06':
            label = 'Dormand-Prince 5(4)、切替を無視' if r['treatment'] == 'jump ignored' else 'Dormand-Prince 5(4)、切替で止めて再開'
            add('event', label, PY + '、ヒーター', f"可変刻み rtol {r['rtol']}", 'f 評価', r['f_evaluations'], g(r['max_error_v']), '', 'solvers/heater_adaptive.csv')
    for m in ('dassl', 'ida', 'cvode', 'gbode', 'euler', 'rungekutta'):
        r = one(methods, model='RoomControl', method=m, build='default')
        add('event', m, OM + '、RoomControl', 'tolerance 1e-6、500 区間', 'f 評価', r['f_calls'], g(r['max_error']), r['switches'], 'solver-om/methods.csv')
    flags = read('solver-om/flags.csv')
    r = one(flags, model='RoomControl', method='dassl', flags='-noRootFinding')
    add('event', 'dassl（`-noRootFinding`）', OM + '、RoomControl', 'tolerance 1e-6、500 区間', 'f 評価', r['f_calls'], g(r['max_error']), '—', 'solver-om/flags.csv')
    for m in ('bdf', 'rk-like', 'velimplicit'):
        r = one(runs, model='RoomControl', solver=m)
        add('event', m + ('（auto と同じ出力）' if m == 'bdf' else ''), RUM + '、RoomControl', '許容誤差の既定 1e-6、--dt 60', '数えていない', '—', g(r['max_error']), r['switches'], 'solver-rumoca/runs.csv')
    me = read('solver-fmu-types/me_events.csv')
    for solver, interval, tol, label, cond in (('CVode', '60', '', 'FMPy の CVode', '出力間隔 60 s'), ('CVode', '60', '1e-08', 'FMPy の CVode', '出力間隔 60 s、relative_tolerance 1e-8'),
                                               ('Euler', '1', '', 'FMPy の Euler', '出力間隔 1 s')):
        r = one(me, model='RoomControl', solver=solver, output_interval_s=interval, relative_tolerance=tol)
        add('event', label, 'FMPy 0.3.26（ME の FMU）', cond, '数えていない', '—', '—', f"{r['switches']}", 'solver-fmu-types/me_events.csv')
    for c in read('solver-borrow/cvode_events.csv'):
        if c['fmpy'] == '0.3.32':
            add('event', 'FMPy の CVode', 'FMPy 0.3.32（ME の FMU）', '既定（毎回初期化し直す）', '数えていない', '—', '—', c['switches'], 'solver-borrow/cvode_events.csv')
    for v, step, label in (('RK4, no event handling', '10', '自作の RK4、イベントの処理なし'), ('RK4, event indicators checked at the end of each step', '1', '自作の RK4、刻みの終わりで事象指標を見る')):
        r = one(read('solver-borrow/events_borrow.csv'), variant=v, step_s=step)
        add('event', label, '自作の積分器（Python）＋ ME の FMU', f'刻み {step} s', '数えていない', '—', '—', r['switches'], 'solver-borrow/events_borrow.csv')
    return out


def render(r):
    cost = r['cost'] if r['cost'] == '—' else f"{r['cost_kind']} {r['cost']}"
    cells = [r['method'], r['tool'], r['condition'], cost, r['max_error']]
    if r['problem'] == 'event':
        cells.append(r['switches'] + ' / 127' if r['switches'] not in ('—', '') else '—')
    cells.append(r['source'])
    return '| ' + ' | '.join(cells) + ' |'


def table_rows(rows=None):
    rows = rows if rows is not None else rows_all()
    return {p: [render(r) for r in rows if r['problem'] == p] for p in ('rc', 'stiff', 'event')}


def build(out):
    out = Path(out)
    rows = rows_all()
    with (out / 'summary.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    (out / 'README.md').write_text('\n'.join([
        '# data/solver-summary', '',
        'The numbers of the same problems (RC, a stiff system, a model with events) solved by different methods, for the solver deep dive (L2-8). No new run.', '',
        '- summary.csv: one row per method and condition. `source` names the CSV under data/ that the number is read from.',
        '- The CSVs are written by earlier sessions (data/solvers/ by Python of this textbook; data/solver-om/ by omc 1.27.2; data/solver-rumoca/ by Rumoca 0.10.4; data/solver-fmu-types/ and data/solver-borrow/ by FMPy).',
        '- Conditions differ between rows (tolerance, step, output grid, tool version). The page prints them next to each number and does not rank the methods.',
        '- Made by src/Python/figures/fig_solver_summary.py, which reads the CSVs and never runs a solver.', ''
    ]), encoding='utf-8')
    return {'rows': table_rows(rows), 'count': str(len(rows))}


def CLAIMS(values):
    return [line for lines in values['rows'].values() for line in lines]


if __name__ == '__main__':
    if '--rows' in sys.argv:
        for name, lines in table_rows().items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
    else:
        svgplot.main(build, TOPIC)
