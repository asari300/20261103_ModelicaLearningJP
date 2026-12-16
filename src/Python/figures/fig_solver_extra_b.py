#!/usr/bin/env python3
"""Solver deep dive, five pages added in S159: L1-11 beyond the ODE (PDE by the method of lines, SDE, DDE), L2-11 Radau IIA / Rosenbrock / IMEX,
L2-12 sensitivity, L3-11 parallel / GPU / large systems, L3-12 more tools (no experiment).

The experiments are in src/Python/solvers/{beyond_ode,stiff_rri,sens_solver,parallel_cost}.py (standard library only).  build() writes the CSV and three SVGs to
data/solver-extra-b/ and makes the table rows that the pages contain verbatim.  omc_stiff.csv, parallel_measured.json and provenance.json are written by
src/Modelica/solver-experiments/refresh_solver_extra_b.py (omc 1.27.2 and one wall-time record on the local machine); this module only copies them.

    python3 src/Python/figures/fig_solver_extra_b.py --rows      # print the table rows of the pages
"""
import csv
import json
import math
import shutil
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'solvers'))
import beyond_ode  # noqa: E402
import parallel_cost  # noqa: E402
import sens_solver  # noqa: E402
import stiff_rri as sr  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'solver-extra-b'
SOURCE = ROOT / 'data' / TOPIC
CHAPTERS = tuple(f'book/deep-dive/solvers/{n}.md' for n in ('l1-11-beyond-ode', 'l2-11-radau-ros-imex', 'l2-12-sensitivity', 'l3-11-parallel-gpu', 'l3-12-more-tools'))
OMC_NAMES = {('dassl', ''): 'dassl', ('cvode', ''): 'cvode', ('gbode', 'impl_euler'): 'gbode・impl_euler', ('gbode', 'sdirk2'): 'gbode・sdirk2', ('gbode', 'esdirk4'): 'gbode・esdirk4',
             ('gbode', 'radauIIA2'): 'gbode・radauIIA2', ('gbode', 'radauIIA3'): 'gbode・radauIIA3'}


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
    v['order_ns'] = sr.order_table(*sr.NONSTIFF)
    v['order_st'] = sr.order_table(*sr.STIFF)
    v['stab'] = sr.stability_values()
    v['chain'] = sr.chain_table()
    v['cheapest'] = sr.cheapest()
    v['imex'] = sr.imex_table()
    v['heat'] = beyond_ode.heat_table()
    v['strong'] = beyond_ode.strong_errors()
    v['weak'] = beyond_ode.weak_errors()
    pieces = beyond_ode.dde_pieces()
    v['dde'] = [(n, *beyond_ode.dde_euler(n)) for n in beyond_ode.DDE_STEPS]
    v['dde_ignored'] = beyond_ode.dde_ignored()
    v['dde_jumps'] = beyond_ode.dde_jumps(pieces)
    v['sens_err'] = sens_solver.error_table()
    v['sens_cost'] = sens_solver.cost_table()
    v['par'] = parallel_cost.table()
    v['par_ens'] = parallel_cost.ensemble_table()
    return v


def read_omc():
    with (SOURCE / 'omc_stiff.csv').open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def read_parallel():
    return json.loads((SOURCE / 'parallel_measured.json').read_text(encoding='utf-8'))


def rows_rri(v, omc):
    stab = {('ros2' if m == 'ros2' else m[0]): val for m, val in v['stab']}
    order = []
    for (m, _, s_ns), (_, _, s_st) in zip(v['order_ns'], v['order_st']):
        order.append(f"| {sr.name(m)} | {s_ns:.2f} | {s_st:.2f} | {g(stab['ros2' if m == 'ros2' else m[0]], 3)} |")
    order.append(f"| 台形則 | - | - | {g(stab['Trapezoid'], 3)} |")
    stiff = [f"| {sr.name(m)} | " + ' | '.join(g(e, 3) for e in errs) + ' |' for m, errs, _ in v['order_st']]
    chain = []
    for m, steps, err, cost, worst in v['chain']:
        if steps == 10:
            chain.append(f"| {sr.name(m)} | {g(err, 3)} | {cost['f']} | {cost['jac']} | {cost['lu']} | {cost['solve']} | {cost['ops']} | {worst} |")
    cheap = []
    for tg in sr.TARGETS:
        cells = []
        for m in sr.METHODS:
            hit = v['cheapest'][('ros2' if m == 'ros2' else m[0], tg)]
            cells.append('届かない' if hit is None else f'{hit[0]} 歩 / {hit[1]}')
        cheap.append(f'| {g(tg)} | ' + ' | '.join(cells) + ' |')
    imex_err, imex_ops = [], []
    names = {'explicit': '陽的 Euler', 'imex': 'IMEX Euler', 'be': '後退 Euler（Newton）'}
    grid = {(m, s): r for m, s, r in v['imex']}
    for m in ('explicit', 'imex', 'be'):
        imex_err.append(f'| {names[m]} | ' + ' | '.join('不安定' if not grid[(m, s)]['stable'] else g(grid[(m, s)]['max_error'], 3) for s in sr.IMEX_STEPS) + ' |')
        imex_ops.append(f'| {names[m]} | ' + ' | '.join('-' if not grid[(m, s)]['stable'] else str(grid[(m, s)]['ops']) for s in sr.IMEX_STEPS) + ' |')
    ref5 = sr.rk4_reference()[4]
    omc_rows = [f"| {OMC_NAMES[(r['solver'], r['gbm'])]} | {r['steps']} | {r['f_calls']} | {r['jacobian_evals']} | {g(abs(float(r['u5_end']) - ref5), 2)} |" for r in omc]
    return {'rri_order': order, 'rri_stiff': stiff, 'rri_chain': chain, 'rri_cheapest': cheap, 'imex_err': imex_err, 'imex_ops': imex_ops, 'rri_omc': omc_rows}


def rows_beyond(v):
    heat = [f"| {r['m']} | {g(abs(r['lam']), 4)} | {g(r['limit'], 3)} | {r['steps']} | {r['ops']} | {g(r['be_err'], 3)} | {r['be_ops']} |" for r in v['heat']]
    levels = beyond_ode.LEVELS
    sde = []
    for i, n in enumerate(levels):
        s_st = f"{beyond_ode.slope(v['strong'][levels[i - 1]], v['strong'][n]):.2f}" if i else '-'
        s_wk = f"{beyond_ode.slope(v['weak'][levels[i - 1]], v['weak'][n]):.2f}" if i else '-'
        sde.append(f"| {n} | {g(v['strong'][n], 3)} | {s_st} | {g(v['weak'][n], 3)} | {s_wk} |")
    dde = []
    for i, (n, end, mx) in enumerate(v['dde']):
        sl = f"{beyond_ode.slope(v['dde'][i - 1][1], end):.2f}" if i else '-'
        dde.append(f'| {n} | {g(end, 3)} | {g(mx, 3)} | {sl} |')
    ignored, exact = v['dde_ignored']
    j = v['dde_jumps']
    extra = [f"| 遅延を無視した y' = -2y の t = 6 の値 | {g(ignored, 3)} |", f'| 遅延ありの厳密な t = 6 の値 | {g(exact, 3)} |',
             f"| y' の t = 0 の左右の値 | {g(j['dy0'][0], 3)} と {g(j['dy0'][1], 3)} |", f"| y'' の t = 1 の左右の値 | {g(j['ddy1'][0], 3)} と {g(j['ddy1'][1], 3)} |"]
    return {'beyond_heat': heat, 'beyond_sde': sde, 'beyond_dde': dde, 'beyond_dde_extra': extra}


def rows_sens(v):
    err = [f"| {g(rt)} | {label} | {r['steps']} | {r['rejected']} | {r['evaluations']} | {g(r['max_y'], 3)} | {g(r['max_s'], 3)} |" for rt, label, r in v['sens_err']]
    cost = [f'| {n} | {a} | {b} | {c} | {d} | {g(diff, 2)} |' for n, a, b, c, d, diff in v['sens_cost']]
    return {'sens_err': err, 'sens_cost': cost}


def rows_parallel(v, measured):
    names = {'explicit': '陽的 Euler の 1 歩', 'implicit': '線形陰的 Euler の 1 歩（Newton 1 回）'}
    par = [f"| {names[r['method']]} | {r['work']} | {r['span']} | {g(r['serial_fraction'], 3)} | {g(r['limit'], 4)} | " + ' | '.join(f'{x:.2f}' for x in r['speedups']) + ' |' for r in v['par']]
    ens = [f'| {m} | ' + ' | '.join(f'{x:.2f}' for x in sp) + ' |' for m, sp in v['par_ens']]
    meas = [f"| {p} | {g(measured['seconds'][p], 3)} | {measured['speedup'][p]:.2f} |" for p in ('1', '2', '4')]
    return {'par_amdahl': par, 'par_ensemble': ens, 'par_measured': meas}


def all_rows(v):
    out = {}
    out.update(rows_rri(v, read_omc()))
    out.update(rows_beyond(v))
    out.update(rows_sens(v))
    out.update(rows_parallel(v, read_parallel()))
    return out


def build(out):
    out = Path(out)
    v = compute()
    for name in ('omc_stiff.csv', 'parallel_measured.json', 'provenance.json'):
        if SOURCE != out:
            shutil.copyfile(SOURCE / name, out / name)
    write_csv(out / 'rri_order.csv', ('method', 'regime', 'steps', 'max_error_at_t1'),
              [(sr.name(m), regime, n, g(e, 6)) for regime, tab, steps in (('nonstiff', v['order_ns'], sr.NONSTIFF[1]), ('stiff', v['order_st'], sr.STIFF[1])) for m, errs, _ in tab for n, e in zip(steps, errs)])
    write_csv(out / 'rri_chain.csv', ('method', 'steps', 'max_error', 'f_evals', 'jacobians', 'lu', 'solves', 'ops', 'worst_newton'),
              [(sr.name(m), s, g(e, 6), c['f'], c['jac'], c['lu'], c['solve'], c['ops'], w) for m, s, e, c, w in v['chain']])
    write_csv(out / 'rri_cheapest.csv', ('target', 'method', 'steps', 'ops'),
              [(g(tg), sr.name(m), *(v['cheapest'][('ros2' if m == 'ros2' else m[0], tg)] or ('', ''))) for tg in sr.TARGETS for m in sr.METHODS])
    write_csv(out / 'imex.csv', ('method', 'steps', 'stable', 'max_error', 'ops'),
              [(m, s, int(r['stable']), '' if r['max_error'] is None else g(r['max_error'], 6), r['ops']) for m, s, r in v['imex']])
    write_csv(out / 'heat_mol.csv', ('m', 'lambda_max', 'explicit_limit_s', 'explicit_steps', 'explicit_ops', 'explicit_error', 'blows_up_at_1.5x', 'be_error', 'be_ops'),
              [(r['m'], g(r['lam'], 6), g(r['limit'], 6), r['steps'], r['ops'], g(r['err_ok'], 6), int(r['bad_blows_up']), g(r['be_err'], 6), r['be_ops']) for r in v['heat']])
    write_csv(out / 'sde_errors.csv', ('N', 'strong_error', 'weak_error'), [(n, g(v['strong'][n], 6), g(v['weak'][n], 6)) for n in beyond_ode.LEVELS])
    write_csv(out / 'dde.csv', ('steps_per_delay', 'error_at_t6', 'max_error'), [(n, g(e, 6), g(m, 6)) for n, e, m in v['dde']])
    write_csv(out / 'sens_error.csv', ('rtol', 'error_test_on', 'steps', 'rejected', 'f_evals', 'max_error_y', 'max_error_s'),
              [(g(rt), label, r['steps'], r['rejected'], r['evaluations'], g(r['max_y'], 6), g(r['max_s'], 6)) for rt, label, r in v['sens_err']])
    write_csv(out / 'sens_cost.csv', ('parameters', 'run_ops', 'sensitivity_ops', 'forward_difference_ops', 'central_difference_ops', 'largest_difference'),
              [(n, a, b, c, d, g(e, 3)) for n, a, b, c, d, e in v['sens_cost']])
    write_csv(out / 'parallel_counts.csv', ('method', 'work', 'span', 'workers', 'speedup'),
              [(r['method'], r['work'], r['span'], p, f'{x:.4f}') for r in v['par'] for p, x in zip(parallel_cost.WORKERS, r['speedups'])])
    # figures
    steps = sr.STIFF[1]
    ascii_name = {'後退 Euler': 'backward Euler', 'ROS2': 'ROS2', 'Radau IIA 2 段': 'Radau IIA 2-stage', 'Radau IIA 3 段': 'Radau IIA 3-stage'}
    series = [{'name': ascii_name[sr.name(m)], 'x': [math.log10(n) for n in steps], 'y': [math.log10(e) for e in errs], 'color': c, 'dash': d}
              for (m, errs, _), c, d in zip(v['order_st'], ('#c1121f', '#e76f51', '#2a9d8f', '#1f6fb2'), ('', '7 4', '2 3', ''))]
    svgplot.line_chart(out / 'rri_stiff.svg', series, title='Prothero-Robinson, lambda = -1e6: largest error at t = 1 against the number of steps (log10 scale)',
                       desc='Backward Euler has slope 1, ROS2 about 2, Radau IIA 2-stage about 2 and 3-stage about 3, below the orders 1, 2, 3 and 5 of the non-stiff case. Own Python experiment.',
                       x_label='log10 of the number of steps', y_label='log10 of largest error')
    ns = list(beyond_ode.LEVELS)
    sde = [{'name': 'strong error', 'x': [math.log10(n) for n in ns], 'y': [math.log10(v['strong'][n]) for n in ns], 'color': '#c1121f', 'dash': ''},
           {'name': 'weak error of the mean', 'x': [math.log10(n) for n in ns], 'y': [math.log10(v['weak'][n]) for n in ns], 'color': '#1f6fb2', 'dash': ''}]
    svgplot.line_chart(out / 'sde_errors.svg', sde, title='Euler-Maruyama for geometric Brownian motion: strong and weak error against the number of steps N (log10 scale)',
                       desc='The strong error falls with slope 0.5 and the weak error of the mean with slope 1. Own Python experiment, 2000 paths.',
                       x_label='log10 of N', y_label='log10 of error')
    mol = [{'name': 'explicit Euler at 0.9 of its limit', 'x': [math.log10(r['m']) for r in v['heat']], 'y': [math.log10(r['ops']) for r in v['heat']], 'color': '#c1121f', 'dash': ''},
           {'name': 'backward Euler, 10 steps', 'x': [math.log10(r['m']) for r in v['heat']], 'y': [math.log10(r['be_ops']) for r in v['heat']], 'color': '#1f6fb2', 'dash': ''}]
    svgplot.line_chart(out / 'heat_mol.svg', mol, title='Method of lines for the heat equation: operations to reach t = 0.1 against the number of grid points m (log10 scale)',
                       desc='Explicit Euler needs steps proportional to m squared, so its cost grows like m cubed; backward Euler with a tridiagonal solve grows like m. Own Python experiment.',
                       x_label='log10 of m', y_label='log10 of operations')
    (out / 'README.md').write_text('\n'.join([
        '# data/solver-extra-b', '',
        'Results for five pages of the solver deep dive added in S159: L1-11 beyond the ODE, L2-11 Radau IIA / Rosenbrock / IMEX, L2-12 sensitivity, L3-11 parallel / GPU / large systems, L3-12 more tools.', '',
        '- The CSV and SVG files are made by `python3 scripts/build_figures.py` from the standard-library Python in src/Python/solvers/ (beyond_ode, stiff_rri, sens_solver, parallel_cost).',
        '  They are deterministic (the one random experiment uses a seeded generator) and compared byte for byte by `--check`.  Cost is counted (evaluations, operations), never timed.',
        '- omc_stiff.csv, parallel_measured.json and provenance.json are written by `python3 src/Modelica/solver-experiments/refresh_solver_extra_b.py` (OpenModelica 1.27.2, run on the local machine).',
        '  parallel_measured.json is ONE wall-time record of one machine, not a result: no test compares it with a number.  The tests and the figure module only read these files.', ''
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
