#!/usr/bin/env python3
"""Solver deep dive L3-7 (the master algorithm of a co-simulation) and L3-8 (what "solver" means in other CAE), S139.

L3-7: the experiments of src/Python/solvers/cosim.py (standard library only; a two-subsystem thermal system of this module's own, no FMU)
are written to data/solver-cosim/ as CSV and one SVG, and the table rows that the page contains verbatim are made here.
L3-8: no new run.  The OpenFOAM numbers are read from data/recorded-convergence/ (the CI record of run 42460522590, chapter 26) and the
settings from src/OpenFOAM/solid-slab/system/{fvSchemes,fvSolution}; nothing in data/ outside data/solver-cosim/ is written.

    python3 src/Python/figures/fig_solver_cosim.py --rows      # print the table rows of the pages
"""
import csv
import math
import re
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'solvers'))
import cosim  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'solver-cosim'
CHAPTERS = ('book/deep-dive/solvers/l3-7-master-algorithm.md', 'book/deep-dive/solvers/l3-8-solver-in-other-cae.md')
SLAB = ROOT / 'src/OpenFOAM/solid-slab/README.md'
RECORDED = (('0.098342', str(SLAB.relative_to(ROOT)), 'run 42460522590'), ('0.024771', str(SLAB.relative_to(ROOT)), 'run 42460522590'),
            ('0.0063351', str(SLAB.relative_to(ROOT)), 'run 42460522590'), ('0.0069695', str(SLAB.relative_to(ROOT)), 'run 42460522590'),
            ('0.0034818', str(SLAB.relative_to(ROOT)), 'run 42460522590'), ('0.0017403', str(SLAB.relative_to(ROOT)), 'run 42460522590'))
LABEL = {'jacobi-hold': 'Jacobi 型・保持', 'gs-hold': 'Gauss-Seidel 型・保持', 'jacobi-linear': 'Jacobi 型・1 次外挿', 'gs-linear': 'Gauss-Seidel 型・外挿と補間'}
STABILITY_ROWS = (('jacobi-euler', 'Jacobi 型、部品は Euler 1 回'), ('gs-euler', 'Gauss-Seidel 型、部品は Euler 1 回'), ('jacobi-linear', 'Jacobi 型、部品は厳密、1 次外挿'),
                  ('jacobi-hold', 'Jacobi 型、部品は厳密、保持'), ('gs-hold', 'Gauss-Seidel 型、部品は厳密、保持'), ('gs-linear', 'Gauss-Seidel 型、部品は厳密、外挿と補間'))
TOLERANCES = (1e-2, 1e-3, 1e-4)
LOOPS = (0.5, 2.0, 10.0)


def g(x, digits=4):
    """Significant digits without the leading zero of the exponent (2e-06 -> 2e-6)."""
    return f'{x:.{digits}g}'.replace('e-0', 'e-').replace('e+0', 'e+')


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def compute():
    explicit, order = cosim.explicit_table()
    implicit = {mode: [(h, *cosim.run_implicit(mode, h)) for h in cosim.H_LIST] for mode in ('jacobi', 'gs')}
    limits = {(s, r): cosim.stability_limit(s, r) for s, _ in STABILITY_ROWS for r in cosim.RATIOS}
    analytic = {(s, r): cosim.analytic_limit(s, r) for s in ('jacobi-euler', 'gs-euler') for r in cosim.RATIOS}
    loops = {(x, m): cosim.run_loop(x, m) for x in LOOPS for m in ('plain', 'relaxed', 'aitken')}
    variable = {t: cosim.variable_step(t) for t in TOLERANCES}
    fixed = {t: cosim.run_explicit('gs-hold', variable[t][2]) for t in TOLERANCES}
    return dict(explicit=explicit, order=order, implicit=implicit, limits=limits, analytic=analytic, loops=loops, variable=variable, fixed=fixed)


def cae_record():
    """The CI record of chapter 26 (read, not run) and the settings of the case: (space errors, time differences, settings)."""
    space = [r['ci_error_K'] for r in read_csv(ROOT / 'data/recorded-convergence/convergence_space.csv')]
    time = [r['ci_difference_K'] for r in read_csv(ROOT / 'data/recorded-convergence/convergence_time.csv')]
    schemes = (ROOT / 'src/OpenFOAM/solid-slab/system/fvSchemes').read_text(encoding='utf-8')
    solution = (ROOT / 'src/OpenFOAM/solid-slab/system/fvSolution').read_text(encoding='utf-8')
    ddt = re.search(r'ddtSchemes\s*\{\s*default\s+(\w+);', schemes).group(1)
    pick = lambda key: re.search(rf'\b{key}\s+([^;\s]+);', solution).group(1)
    return dict(space=space, time=time, ddt=ddt, solver=pick('solver'), tolerance=pick('tolerance'), rel_tol=pick('relTol'), max_iter=pick('maxIter'))


def rows_explicit(v):
    out = []
    for i, (h, n, errs) in enumerate(v['explicit']):
        out.append(f"| {g(h, 4)} | {n} | " + ' | '.join(g(errs[s]) for s in cosim.SCHEMES) + f" | {g(v['implicit']['gs'][i][1])} |")
    out.append('| 傾き（500 s と 250 s） | | ' + ' | '.join(f"{v['order'][s]:.2f}" for s in cosim.SCHEMES) + f" | {v['implicit_order']:.2f} |")
    return out


def rows_stability(v):
    out = []
    for key, label in STABILITY_ROWS:
        cells = []
        for r in cosim.RATIOS:
            x = v['limits'][(key, r)]
            cells.append(f'{x:.2f}' if x is not None else f'{cosim.H_CAP:g} まで限界なし')
        out.append(f'| {label} | ' + ' | '.join(cells) + ' |')
    return out


def rows_implicit(v):
    out = []
    for (h, err, mean_j, max_j), (_, _, mean_g, max_g) in zip(v['implicit']['jacobi'], v['implicit']['gs']):
        out.append(f'| {g(h)} | {g(err)} | {g(mean_j)} / {max_j} | {g(mean_g)} / {max_g} |')
    return out


def rows_loop(v):
    show = lambda n: '収束せず' if n is None else f'{n} 回'
    return [f"| {g(x, 3)} | " + ' | '.join(show(v['loops'][(x, m)]) for m in ('plain', 'relaxed', 'aitken')) + ' |' for x in LOOPS]


def rows_variable(v):
    out = []
    for t in TOLERANCES:
        acc, rej, evals, err, biggest = v['variable'][t]
        out.append(f"| {g(t, 1)} | {acc} | {rej} | {evals} | {g(err)} | {g(v['fixed'][t])} | {g(biggest, 4)} |")
    return out


def rows_cae(record):
    ratio = lambda a: [math.log2(float(a[i]) / float(a[i + 1])) for i in range(len(a) - 1)]
    sp, tm = ratio(record['space']), ratio(record['time'])
    return [f"| 空間（20・40・80 セル、刻み 0.0125 s） | {' → '.join(record['space'])} | {sp[0]:.2f}・{sp[1]:.2f} |",
            f"| 時間（40 セル、刻み 1・0.5・0.25・0.125 s の解どうしの差） | {' → '.join(record['time'])} | {tm[0]:.2f}・{tm[1]:.2f} |"]


def all_rows(v, record):
    return {'explicit': rows_explicit(v), 'stability': rows_stability(v), 'implicit': rows_implicit(v), 'loop': rows_loop(v), 'variable': rows_variable(v), 'cae': rows_cae(record),
            'settings': [f"| `fvSchemes` | `ddtSchemes` の `default` | {record['ddt']} |",
                         f"| `fvSolution` | `solvers` の `e` | {record['solver']}、tolerance {record['tolerance']}、relTol {record['rel_tol']}、maxIter {record['max_iter']} |"]}


def prepare():
    v = compute()
    v['implicit_order'] = math.log2(v['implicit']['gs'][-2][1] / v['implicit']['gs'][-1][1])
    return v


def build(out):
    out = Path(out)
    v = prepare()
    record = cae_record()
    # E1 and E3: error against the communication step
    write_csv(out / 'explicit_error.csv', ('H_s', 'steps', *(s.replace('-', '_') + '_max_K' for s in cosim.SCHEMES), 'implicit_max_K'),
              [(g(h, 6), n, *(g(errs[s], 6) for s in cosim.SCHEMES), g(v['implicit']['gs'][i][1], 6)) for i, (h, n, errs) in enumerate(v['explicit'])])
    write_csv(out / 'order_slopes.csv', ('scheme', 'order_500_to_250'), [(s, f"{v['order'][s]:.3f}") for s in cosim.SCHEMES] + [('implicit', f"{v['implicit_order']:.3f}")])
    write_csv(out / 'stability_limits.csv', ('scheme', 'C2_over_C1', 'lam_H_max', 'analytic', 'scanned_to'),
              [(s, g(r, 3), '' if v['limits'][(s, r)] is None else f"{v['limits'][(s, r)]:.4f}", '' if v['analytic'].get((s, r)) is None else f"{v['analytic'][(s, r)]:.4f}", g(cosim.H_CAP, 3))
               for s, _ in STABILITY_ROWS for r in cosim.RATIOS])
    write_csv(out / 'implicit_iterations.csv', ('H_s', 'max_error_K', 'jacobi_mean_passes', 'jacobi_max_passes', 'gs_mean_passes', 'gs_max_passes'),
              [(g(h, 6), g(err, 6), g(mj), mxj, g(mg), mxg) for (h, err, mj, mxj), (_, _, mg, mxg) in zip(v['implicit']['jacobi'], v['implicit']['gs'])])
    write_csv(out / 'algebraic_loop.csv', ('G_Rs', 'plain', 'relaxed_0.25', 'aitken'),
              [(g(x, 3), *('' if v['loops'][(x, m)] is None else v['loops'][(x, m)] for m in ('plain', 'relaxed', 'aitken'))) for x in LOOPS])
    write_csv(out / 'variable_step.csv', ('tolerance_K', 'accepted', 'rejected', 'evaluations', 'max_error_K', 'fixed_same_evaluations_max_K', 'largest_H_s'),
              [(g(t, 3), *v['variable'][t][:3], g(v['variable'][t][3], 6), g(v['fixed'][t], 6), g(v['variable'][t][4], 6)) for t in TOLERANCES])
    series = []
    for (name, key, color, dash) in (('Jacobi, hold', 'jacobi-hold', '#c1121f', ''), ('Gauss-Seidel, hold', 'gs-hold', '#e76f51', '7 4'),
                                     ('Jacobi, linear extrapolation', 'jacobi-linear', '#1f6fb2', ''), ('Gauss-Seidel, extrapolation and interpolation', 'gs-linear', '#2a9d8f', '7 4')):
        series.append({'name': name, 'x': [math.log10(h) for h, _, _ in v['explicit']], 'y': [math.log10(e[key]) for _, _, e in v['explicit']], 'color': color, 'dash': dash})
    series.append({'name': 'implicit (iterated to 1e-9)', 'x': [math.log10(h) for h, _, _ in v['explicit']], 'y': [math.log10(r[1]) for r in v['implicit']['gs']], 'color': '#6a4c93', 'dash': '2 3'})
    svgplot.line_chart(out / 'coupling_error.svg', series,
                       title='Largest error of the coupled two-part thermal system against the communication step H (log10 scale)',
                       desc='Explicit coupling with held inputs has slope 1, linear extrapolation has slope 2, and the iterated implicit coupling has slope 2 with a smaller constant. Own Python experiment, no FMU.',
                       x_label='log10 of H (s)', y_label='log10 of largest error (K)')
    (out / 'README.md').write_text('\n'.join([
        '# data/solver-cosim', '',
        'Results of src/Python/solvers/cosim.py for the solver deep dive (L3-7, S139): a two-part thermal system (the system of chapter 25) cut into two subsystems with one state each,',
        'coupled by Jacobi and Gauss-Seidel masters with held and linear inputs, by an iterated (implicit) master, and by a step-doubling variable step.',
        '',
        '- Standard-library Python written for this deep dive.  It is not an FMU, not FMPy, not preCICE and not OMSimulator; rollback is a copy of two floats here.',
        '- Everything is deterministic, so the files are rebuilt by `python3 scripts/build_figures.py` and compared byte for byte by `--check`.',
        '- L3-8 reads data/recorded-convergence/ (a CI record of an OpenFOAM case) and does not write anything here.', ''
    ]), encoding='utf-8')
    return {'rows': all_rows(v, record)}


def CLAIMS(values):
    return [line for lines in values['rows'].values() for line in lines]


if __name__ == '__main__':
    if '--rows' in sys.argv:
        for name, lines in all_rows(prepare(), cae_record()).items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
    else:
        svgplot.main(build, TOPIC)
