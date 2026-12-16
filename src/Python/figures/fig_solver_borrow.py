#!/usr/bin/env python3
"""Solver deep dive L3-9 (borrowing a solver), S141.

The inputs are the CSVs in data/solver-borrow/ written by src/Modelica/solver-experiments/refresh_solver_borrow.py
(OpenModelica 1.27.2 exports the FMUs, FMPy 0.3.26 and 0.3.32 open them) and, read only, the ME numbers of data/solver-fmu-types/ (S135).
This module never calls omc or FMPy: it checks that the right-hand side taken from the FMU gives the same numbers as the formula,
that the borrowed forward Euler and FMPy CVode agree with the L3-6 numbers, draws one figure and writes the table rows the page contains verbatim.

    python3 src/Python/figures/fig_solver_borrow.py --rows      # print the table rows of the page
"""
import csv
import json
import math
import shutil
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'solver-borrow'
SOURCE = ROOT / 'data' / TOPIC
ME = ROOT / 'data' / 'solver-fmu-types'
CHAPTERS = ('book/deep-dive/solvers/l3-9-borrowing-solvers.md',)
SERIES = ('Euler', 'RK4', 'Dormand-Prince 5(4)', 'Backward Euler')
COLORS = {'Euler': '#c1121f', 'RK4': '#1f6fb2', 'Dormand-Prince 5(4)': '#2a9d3f', 'Backward Euler': '#8a5cc2'}


def read_csv(name, root=SOURCE):
    with (root / name).open(newline='') as f:
        return list(csv.DictReader(f))


class Data:
    def __init__(self):
        self.rhs = read_csv('rhs_borrow.csv')
        self.events = read_csv('events_borrow.csv')
        self.cvode = read_csv('cvode_events.csv')
        self.cs = read_csv('cs_reinit.csv')
        self.me = read_csv('me_error.csv', ME)

    def r(self, integrator, setting):
        rows = [r for r in self.rhs if r['integrator'] == integrator and r['setting'] == setting]
        assert len(rows) == 1, (integrator, setting)
        return rows[0]

    def e(self, variant, step):
        rows = [r for r in self.events if r['variant'] == variant and r['step_s'] == step]
        assert len(rows) == 1, (variant, step)
        return rows[0]

    def c(self, fmpy, variant):
        rows = [r for r in self.cvode if r['fmpy'] == fmpy and r['variant'] == variant]
        assert len(rows) == 1, (fmpy, variant)
        return rows[0]

    def s(self, name):
        rows = [r for r in self.cs if r['fmu'] == name]
        assert len(rows) == 1, name
        return rows[0]


def row_rhs(d, integrator, setting):
    r = d.r(integrator, setting)
    return f"| {integrator} | {setting} | {r['f_calls']} | {r['max_error_K']} |"


def row_cvode_me(d, tol):
    r = d.r('FMPy CVode (ME)', f'relative_tolerance = {tol}')
    return f"| FMPy CVode（ME の FMU） | relative_tolerance = {tol} | （数えていない） | {r['max_error_K']} |"


def row_events(d, variant, step, label):
    r = d.e(variant, step)
    return f"| {label} | {step} | {r['switches']} / {r['exact_switches']} | {r['final_T_K']} |"


def row_cvode(d, fmpy, variant, label):
    r = d.c(fmpy, variant)
    return f"| {fmpy} | {label} | {r['switches']} / {r['exact_switches']} |"


CS_LABELS = (('OpenModelica CS, default (forward Euler)', 'OpenModelica の CS（既定、前進 Euler）'), ('OpenModelica CS, CVODE', 'OpenModelica の CS（CVODE）'),
             ('OpenModelica CS, CVODE, re-initialised at every fmi2DoStep', 'OpenModelica の CS（CVODE、fmi2DoStep ごとに初期化し直す）'))


def row_cs(d, name, label):
    r = d.s(name)
    return f"| {label} | {r['closed_loop_max_diff_K']} | {r['step6_diff_K']} | {r['step20_diff_K']} |"


def all_rows(d):
    rows = {}
    rows['rhs'] = [row_rhs(d, 'Euler', 'h = 30 s'), row_rhs(d, 'Euler', 'h = 10 s'), row_rhs(d, 'RK4', 'h = 30 s'), row_rhs(d, 'RK4', 'h = 10 s'), row_rhs(d, 'RK4', 'h = 3 s'),
                   row_rhs(d, 'Dormand-Prince 5(4)', 'rtol = 0.001, atol = 1e-06'), row_rhs(d, 'Dormand-Prince 5(4)', 'rtol = 1e-06, atol = 1e-09'),
                   row_rhs(d, 'Dormand-Prince 5(4)', 'rtol = 1e-09, atol = 1e-12'), row_rhs(d, 'Backward Euler', 'h = 30 s'), row_rhs(d, 'Backward Euler', 'h = 10 s'),
                   row_cvode_me(d, '0.001'), row_cvode_me(d, '1e-06'), row_cvode_me(d, '1e-08')]
    rows['events'] = [row_events(d, 'RK4, no event handling', '10', 'RK4、イベントの処理なし'),
                      row_events(d, 'RK4, event indicators checked at the end of each step', '10', 'RK4、刻みの終わりで事象指標を見る'),
                      row_events(d, 'RK4, event indicators checked at the end of each step', '1', 'RK4、刻みの終わりで事象指標を見る')]
    rows['cvode'] = [row_cvode(d, '0.3.26', 'stock', 'そのまま'), row_cvode(d, '0.3.26', 'maximum step 100 s', '最大刻みを 100 s にする'),
                     row_cvode(d, '0.3.26', 'maximum step 10 s', '最大刻みを 10 s にする'),
                     row_cvode(d, '0.3.26', 'CVode re-initialised after every state event', 'イベントのたびに CVode を初期化し直す（包みで足した）'),
                     row_cvode(d, '0.3.32', 'stock', 'そのまま')]
    rows['cs'] = [row_cs(d, name, label) for name, label in CS_LABELS]
    return rows


def compare(d):
    """(item, value 1, value 2, result): the FMU's right-hand side and the formula give the same error; the borrowed Euler and FMPy's CVode agree with L3-6."""
    out = []
    for r in d.rhs:
        if r['max_error_formula_rhs_K']:
            out.append((f"{r['integrator']}, {r['setting']}: FMU right-hand side against the formula", r['max_error_K'], r['max_error_formula_rhs_K'],
                        'agree' if r['max_error_K'] == r['max_error_formula_rhs_K'] else 'DIFFER'))
    for h in ('30', '10', '3', '1'):
        mine = d.r('Euler', f'h = {h} s')['max_error_K']
        l36 = [x['max_error_K'] for x in d.me if x['solver'] == 'Euler' and x['setting'].startswith('step_size = output_interval') and x['output_interval_s'] == h]
        out.append((f'Euler, h = {h} s: rk.EULER on the FMU against FMPy Euler (L3-6)', mine, l36[0], 'agree' if [mine] == l36 else 'DIFFER'))
    for tol in ('0.001', '1e-06', '1e-08'):
        mine = d.r('FMPy CVode (ME)', f'relative_tolerance = {tol}')['max_error_K']
        l36 = [x['max_error_K'] for x in d.me if x['solver'] == 'CVode' and x['setting'] == 'relative_tolerance' and x['relative_tolerance'] == tol]
        out.append((f'FMPy CVode, relative_tolerance {tol}: this run against L3-6', mine, l36[0], 'agree' if [mine] == l36 else 'DIFFER'))
    return out


def lg(x):
    return math.log10(max(float(x), 1e-16))


def build(out):
    out = Path(out)
    d = Data()
    prov = json.loads((SOURCE / 'provenance.json').read_text(encoding='utf-8'))
    for path in sorted(SOURCE.glob('*.csv')) + [SOURCE / 'provenance.json']:
        if path.parent != out:
            shutil.copyfile(path, out / path.name)
    rows = compare(d)
    bad = [r[0] for r in rows if r[-1] != 'agree']
    if bad:
        raise AssertionError('numbers differ: ' + ', '.join(bad))
    with (out / 'comparison.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('item', 'value', 'other', 'result'))
        w.writerows(rows)
    series = []
    for name in SERIES:
        pts = [(lg(r['f_calls']), lg(r['max_error_K'])) for r in d.rhs if r['integrator'] == name]
        series.append({'name': name, 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': COLORS[name], 'dash': ''})
    svgplot.line_chart(
        out / 'borrowed_error_vs_calls.svg', series,
        title='ThermalPlant: largest error against the number of derivative calls, own integrators on the FMU right-hand side (log10 scale)',
        desc='The right-hand side of the Model Exchange FMU (fmi2GetDerivatives) is handed to forward Euler, RK4, adaptive Dormand-Prince 5(4) and backward Euler of this textbook. Each point is one step size or tolerance. The horizontal axis is log10 of the number of calls of fmi2GetDerivatives in 600 s, the vertical axis log10 of the largest error against the analytic solution.',
        x_label='log10 of the number of derivative calls', y_label='log10 of largest error (K)')
    (out / 'README.md').write_text('\n'.join([
        '# data/solver-borrow', '',
        'Results of handing the equations of an FMU to other integrators, for the solver deep dive (L3-9), run on the local machine.', '',
        f'- OpenModelica: {prov["omc"]} (exports the FMUs); FMPy {", ".join(prov["fmpy_runs"])} (opens them; each version ran the parts listed in provenance.json); numpy {prov["numpy"]}; run on {prov["date"]} (local, not CI).',
        f'- How: `{prov["command"]}` from the repository root, once in a Python that has FMPy 0.3.26 (all parts) and once in one that has FMPy 0.3.32 (`--parts cvode`).',
        '- rhs_borrow.csv: the derivative of the Model Exchange FMU of ThermalPlant (`fmi2GetDerivatives`) is the right-hand side of the integrators in src/Python/solvers/. The last column is the same run with the formula written in Python.',
        '- events_borrow.csv: RoomControl as a Model Exchange FMU, solved by RK4 without and with a check of the event indicators at the end of each step.',
        '- cvode_events.csv: RoomControl solved by FMPy CVode; FMPy 0.3.26 re-initialises CVode after an event only when the FMU reports a change of states, 0.3.30 and later always do. The "re-initialised" row wraps CVodeSolver at run time; the library is not changed.',
        '- cs_reinit.csv: the Co-Simulation FMU of OpenModelica with CVODE, as exported and with one line of its bundled source changed so that CVODE is re-initialised at every fmi2DoStep (rebuilt with cmake from the sources in the FMU).',
        '- The figure and comparison.csv come from src/Python/figures/fig_solver_borrow.py, which calls neither omc nor FMPy; build() stops when the FMU numbers differ from the formula numbers or from the L3-6 numbers.',
        '- Not stored: the FMUs (they are rebuilt in a temporary folder) and wall times.', ''
    ]), encoding='utf-8')
    return {'rows': all_rows(d), 'agree': str(sum(1 for r in rows if r[-1] == 'agree')), 'items': str(len(rows)), 'omc': prov['omc'], 'date': prov['date']}


def CLAIMS(values):
    return [line for lines in values['rows'].values() for line in lines]


if __name__ == '__main__':
    if '--rows' in sys.argv:
        for name, lines in all_rows(Data()).items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
    else:
        svgplot.main(build, TOPIC)
