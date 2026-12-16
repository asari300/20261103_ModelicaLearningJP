#!/usr/bin/env python3
"""Solver deep dive L3-6 (other FMU types and their solvers), S135.

The inputs are the CSVs in data/solver-fmu-types/ written by src/Modelica/solver-experiments/refresh_solver_fmu_types.py
(OpenModelica 1.27.2 exports Model Exchange FMUs, FMPy 0.3.26 solves them) and, read only, the Co-Simulation numbers of
data/solver-om/ (S131).  This module never calls omc or FMPy: it checks that the Euler numbers of the two FMU types
agree, draws one figure and writes the table rows that the page contains verbatim.

    python3 src/Python/figures/fig_solver_fmu_types.py --rows      # print the table rows of the page
"""
import csv
import json
import math
import shutil
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'solver-fmu-types'
SOURCE = ROOT / 'data' / TOPIC
CS = ROOT / 'data' / 'solver-om'
CHAPTERS = ('book/deep-dive/solvers/l3-6-other-fmu-types.md',)
STEPS = ('30', '10', '3', '1', '0.3', '0.1')


def read_csv(name, root=SOURCE):
    with (root / name).open(newline='') as f:
        return list(csv.DictReader(f))


class Data:
    def __init__(self):
        self.err = read_csv('me_error.csv')
        self.events = read_csv('me_events.csv')
        self.desc = read_csv('me_description.csv')
        self.export = read_csv('omc_export.csv')
        self.fmpy = read_csv('fmpy_solvers.csv')
        self.cs_error = read_csv('fmu_error.csv', CS)
        self.cs_tol = read_csv('fmu_tolerance.csv', CS)

    def me(self, solver, setting, interval, step=None, tol=None):
        rows = [r for r in self.err if r['solver'] == solver and r['setting'].startswith(setting) and r['output_interval_s'] == interval
                and (step is None or r['step_size_s'] == step) and (tol is None or r['relative_tolerance'] == tol)]
        assert len(rows) == 1, (solver, setting, interval, step, tol)
        return rows[0]

    def cs(self, fmu, step):
        rows = [r for r in self.cs_error if r['fmu'] == fmu and r['step_s'] == step]
        assert len(rows) == 1, (fmu, step)
        return rows[0]

    def ev(self, model, solver, interval, tol=''):
        rows = [r for r in self.events if (r['model'], r['solver'], r['output_interval_s'], r['relative_tolerance']) == (model, solver, interval, tol)]
        assert len(rows) == 1, (model, solver, interval, tol)
        return rows[0]

    def d(self, fmu, key):
        rows = [r for r in self.desc if (r['fmu'], r['key']) == (fmu, key)]
        assert len(rows) == 1, (fmu, key)
        return rows[0]['value']

    def f(self, item):
        rows = [r for r in self.fmpy if r['item'] == item]
        assert len(rows) == 1, item
        return rows[0]['value']


def row_euler(d, step):
    return f"| {step} | {d.me('Euler', 'step_size = output_interval', step)['max_error_K']} | {d.cs('ThermalPlant', step)['max_error_K']} |"


def row_cs_cvode(d, step):
    return f"| {step} | {d.me('CVode', 'output_interval only', step)['max_error_K']} | {d.cs('ThermalPlantCVODE', step)['max_error_K']} |"


TOLS = ('0.001', '0.0001', '1e-05', '1e-06', '1e-08', '1e-10')
CS_BY_TOL = {'0.001': 'fmi2SetupExperiment tolerance = 0.001', '1e-06': 'fmi2SetupExperiment tolerance = 1e-06', '1e-10': 'fmi2SetupExperiment tolerance = 1e-10'}


def row_tol(d, tol):
    me = d.me('CVode', 'relative_tolerance', '10', tol=tol)['max_error_K']
    cs = next((r['max_error_K'] for r in d.cs_tol if r['fmu'] == 'ThermalPlantCVODE' and r['how'] == CS_BY_TOL.get(tol)), '（測っていない）')
    return f'| {tol} | {me} | {cs} |'


def row_euler_options(d):
    rows = []
    for how, kw in (('step_size 1 s、output_interval 10 s', dict(setting='step_size smaller', step='1')), ('step_size 0.1 s、output_interval 10 s', dict(setting='step_size smaller', step='0.1')),
                    ('relative_tolerance 1e-3', dict(setting='relative_tolerance', tol='0.001')), ('relative_tolerance 1e-10', dict(setting='relative_tolerance', tol='1e-10'))):
        r = d.me('Euler', kw['setting'], '10', step=kw.get('step'), tol=kw.get('tol'))
        rows.append(f"| {how} | {r['max_error_K']} |")
    return rows


def row_ball(d, solver, interval, tol=''):
    r = d.ev('Ball', solver, interval, tol)
    return f"| {solver} | {interval} | {tol or '（既定）'} | {r['event_time_error_s']} | {r['velocity_after_error']} |"


def row_room(d, solver, interval, tol=''):
    r = d.ev('RoomControl', solver, interval, tol)
    err = r['max_switch_time_error_s']
    return f"| {solver} | {interval} | {tol or '（既定）'} | {r['switches']} / {r['exact_switches']} | {err or '（個数が違うので比べない）'} |"


def row_desc(d):
    return [f"| ThermalPlant の ME | {d.d('ThermalPlantME', 'numberOfEventIndicators')} | {d.d('ThermalPlantME', 'ModelExchange.completedIntegratorStepNotNeeded')} | {d.d('ThermalPlantME', 'ModelExchange.canGetAndSetFMUstate')} | {d.d('ThermalPlantME', 'ModelExchange.providesDirectionalDerivative')} |",
            f"| RoomControl の ME | {d.d('RoomControlME', 'numberOfEventIndicators')} | {d.d('RoomControlME', 'ModelExchange.completedIntegratorStepNotNeeded')} | {d.d('RoomControlME', 'ModelExchange.canGetAndSetFMUstate')} | {d.d('RoomControlME', 'ModelExchange.providesDirectionalDerivative')} |"]


def all_rows(d):
    rows = {}
    rows['euler'] = [row_euler(d, s) for s in STEPS]
    rows['cvode steps'] = [row_cs_cvode(d, s) for s in ('30', '10', '1')]
    rows['cvode tolerance'] = [row_tol(d, t) for t in TOLS]
    rows['euler options'] = row_euler_options(d)
    rows['ball'] = [row_ball(d, 'CVode', '0.1'), row_ball(d, 'CVode', '0.1', '1e-08'), row_ball(d, 'Euler', '0.1'), row_ball(d, 'Euler', '0.01'), row_ball(d, 'Euler', '0.001')]
    rows['room'] = [row_room(d, 'CVode', '60'), row_room(d, 'CVode', '60', '1e-08'), row_room(d, 'Euler', '10'), row_room(d, 'Euler', '1')]
    rows['flags'] = row_desc(d)
    return rows


def compare(d):
    """(item, ME value, CS value, result): the Euler of FMPy on an ME FMU and the Euler inside the OpenModelica CS FMU must agree."""
    rows = []
    for s in STEPS:
        me, cs = d.me('Euler', 'step_size = output_interval', s)['max_error_K'], d.cs('ThermalPlant', s)['max_error_K']
        rows.append((f'Euler, step {s} s: FMPy on the ME FMU against the Euler inside the CS FMU', me, cs, 'agree' if me == cs else 'DIFFER'))
    return rows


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
        raise AssertionError('ME Euler numbers differ from the CS Euler numbers: ' + ', '.join(bad))
    with (out / 'comparison.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('item', 'me', 'cs', 'result'))
        w.writerows(rows)
    me_pts = [(math.log10(float(t)), lg(d.me('CVode', 'relative_tolerance', '10', tol=t)['max_error_K'])) for t in TOLS]
    cs_pts = [(math.log10(float(t)), lg(r['max_error_K'])) for t, how in CS_BY_TOL.items() for r in d.cs_tol if r['fmu'] == 'ThermalPlantCVODE' and r['how'] == how]
    series = [{'name': 'ME FMU, FMPy CVode', 'x': [p[0] for p in me_pts], 'y': [p[1] for p in me_pts], 'color': '#1f6fb2', 'dash': ''},
              {'name': 'CS FMU (OpenModelica CVODE)', 'x': [p[0] for p in cs_pts], 'y': [p[1] for p in cs_pts], 'color': '#c1121f', 'dash': '7 4'}]
    svgplot.line_chart(
        out / 'tolerance_me_vs_cs.svg', series,
        title='ThermalPlant: largest error against the importer relative tolerance, ME and CS FMUs (log10 scale)',
        desc='Largest difference from the analytic solution over 600 s. The ME FMU is solved by FMPy CVode with relative_tolerance from 1e-3 to 1e-10 and its error falls as the tolerance tightens. The OpenModelica Co-Simulation FMU with CVODE gives the same error whatever relative_tolerance the importer passes (three values measured in S131).',
        x_label='log10 of relative_tolerance', y_label='log10 of largest error (K)')
    (out / 'README.md').write_text('\n'.join([
        '# data/solver-fmu-types', '',
        'Results of Model Exchange FMUs solved by FMPy, for the solver deep dive (L3-6), run on the local machine.', '',
        f'- OpenModelica: {prov["omc"]} (exports the FMUs); FMPy {prov["fmpy"]} (solves them); numpy {prov["numpy"]}; run on {prov["date"]} (local, not CI).',
        f'- How: `{prov["command"]}` from the repository root, in a Python that has FMPy. It exports ThermalPlant and RoomControl as Model Exchange FMUs (and a Ball FMU from src/Modelica/solver-experiments/RumocaExperiments.mo), solves them with FMPy CVode and Euler, and records what omc 1.27.2 refuses to export (FMI 3.0).',
        '- The Co-Simulation numbers used for comparison are those of data/solver-om/ (S131); this folder does not change them.',
        '- The figure and comparison.csv come from src/Python/figures/fig_solver_fmu_types.py, which calls neither omc nor FMPy; build() stops when the ME Euler numbers differ from the CS Euler numbers.',
        '- Not stored: the FMUs (they are rebuilt in a temporary folder) and wall times.', ''
    ]), encoding='utf-8')
    return {'rows': all_rows(d), 'agree': str(sum(1 for r in rows if r[-1] == 'agree')), 'items': str(len(rows)), 'omc': prov['omc'], 'fmpy': prov['fmpy'], 'date': prov['date']}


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
