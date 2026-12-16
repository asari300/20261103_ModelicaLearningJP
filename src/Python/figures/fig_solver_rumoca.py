#!/usr/bin/env python3
"""Solver deep dive L3-4 (the solvers of Rumoca v0.10.4), S135.

The inputs are the CSVs in data/solver-rumoca/ written by src/Modelica/solver-experiments/refresh_solver_rumoca.py
(Rumoca v0.10.4 CLI, run on the local machine).  This module never calls rumoca: it checks the committed CSVs against the
CI record of the `rumoca` job, draws one figure and writes the table rows that the page contains verbatim.

    python3 src/Python/figures/fig_solver_rumoca.py --rows      # print the table rows of the page
"""
import csv
import json
import math
import shutil
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'solver-rumoca'
SOURCE = ROOT / 'data' / TOPIC
CHAPTERS = ('book/deep-dive/solvers/l3-4-rumoca-solvers.md',)
# the CI `rumoca` job (run 42466555449, Decay, `--t-end 10 --dt 0.1`, default solver and tolerance) printed this largest error
RECORDED = (('1.94e-7', 'src/Modelica/rumoca/README.md', 'run 42466555449'),)
SOLVER_ORDER = ('auto', 'bdf', 'rk-like', 'velimplicit')


def read_csv(name):
    with (SOURCE / name).open(newline='') as f:
        return list(csv.DictReader(f))


class Data:
    def __init__(self):
        self.runs = read_csv('runs.csv')
        self.tolerance = read_csv('tolerance.csv')
        self.dt = read_csv('dt.csv')
        self.events = read_csv('events.csv')
        self.vdp = read_csv('vdp.csv')
        self.dae = read_csv('dae.csv')
        self.flags = read_csv('flags.csv')

    def run(self, model, solver):
        rows = [r for r in self.runs if (r['model'], r['solver']) == (model, solver)]
        assert len(rows) == 1, (model, solver)
        return rows[0]

    def tol(self, model, solver, how, tolerance=None):
        rows = [r for r in self.tolerance if r['model'] == model and r['solver'] == solver and r['how'] == how and (tolerance is None or r['tolerance'] == tolerance)]
        assert len(rows) == 1, (model, solver, how, tolerance)
        return rows[0]

    def dtrow(self, model, solver, dt):
        rows = [r for r in self.dt if (r['model'], r['solver'], r['dt']) == (model, solver, dt)]
        assert len(rows) == 1, (model, solver, dt)
        return rows[0]

    def event(self, model, solver):
        rows = [r for r in self.events if (r['model'], r['solver']) == (model, solver)]
        assert len(rows) == 1, (model, solver)
        return rows[0]

    def dae_row(self, model, solver):
        rows = [r for r in self.dae if (r['model'], r['solver']) == (model, solver)]
        assert len(rows) == 1, (model, solver)
        return rows[0]

    def vdp_row(self, solver):
        rows = [r for r in self.vdp if r['solver'] == solver]
        assert len(rows) == 1, solver
        return rows[0]


def e(x):
    """The csv strings are 4 significant digits; the pages print them as they are."""
    return x


def row_choice(d, model):
    cells = []
    for s in SOLVER_ORDER:
        r = d.run(model, s)
        cells.append(r['max_error'] + ('（bdf と同じ出力）' if s == 'auto' and r['same_as_bdf'] == 'yes' else ''))
    return f'| {model} | ' + ' | '.join(cells) + ' |'


def row_room(d, solver):
    r = d.run('RoomControl', solver)
    return f"| {solver} | {r['switches']} | {r['switch_time_error_s']} |"


TOL_STEPS = ('1e-3', '1e-4', '1e-6', '1e-8', '1e-10')


def row_tol(d, tol):
    cells = [d.tol(m, s, '--rtol --atol', tol)['max_error'] for m, s in (('RC', 'bdf'), ('RC', 'rk-like'), ('Stiff2', 'bdf'), ('Stiff2', 'rk-like'))]
    return f'| {tol} | ' + ' | '.join(cells) + ' |'


def row_tol_only(d, how):
    r = d.tol('Stiff2', 'bdf', how)
    return f"| {how}（1e-8） | {r['max_error']} |"


def row_dt(d, model, solver):
    cells = [d.dtrow(model, solver, dt)['max_error'] for dt in ('0.1', '0.01', '0.001', '(none)')]
    return f'| {model}・{solver} | ' + ' | '.join(cells) + ' |'


def row_event(d, model, solver):
    r = d.event(model, solver)
    if model == 'Ball':
        return f"| Ball | {solver} | {r['first_event_time_error_s']} | |"
    return f"| Thermostat | {solver} | {r['switches']} | {r['max_switch_time_error_s']} |"


def row_vdp(d, solver):
    r = d.vdp_row(solver)
    if r['completed'] == 'yes':
        return f"| {solver} | 完了 | {r['x_end']} |"
    return f"| {solver} | 完了せず（{r['note']}） | |"


def row_dae(d, model, solver):
    r = d.dae_row(model, solver)
    return f"| {model}・{solver} | {r['max_error'] or '（厳密解なし）'} | {r['constraint_residual'] or '（拘束なし）'} | {r['integrated_by_solve'] or '（すべて）'} |"


def all_rows(d):
    rows = {}
    rows['choice'] = [row_choice(d, m) for m in ('Decay', 'RC', 'Stiff2', 'RoomControl')]
    rows['room'] = [row_room(d, s) for s in SOLVER_ORDER]
    rows['tolerance'] = [row_tol(d, t) for t in TOL_STEPS]
    rows['tolerance only'] = [row_tol_only(d, how) for how in ('--rtol only', '--atol only')]
    rows['dt'] = [row_dt(d, m, s) for m, s in (('Stiff2', 'bdf'), ('Stiff2', 'rk-like'), ('Stiff2', 'velimplicit'))]
    rows['events'] = [row_event(d, 'Ball', s) for s in ('bdf', 'rk-like')] + [row_event(d, 'Thermostat', s) for s in ('auto', 'bdf', 'rk-like')]
    rows['vdp'] = [row_vdp(d, s) for s in ('auto', 'bdf', 'rk-like', 'velimplicit')]
    rows['dae'] = [row_dae(d, 'Dae1', 'bdf'), row_dae(d, 'Dae2', 'bdf'), row_dae(d, 'Pendulum', 'bdf'), row_dae(d, 'Pendulum', 'rk-like')]
    return rows


def compare(d):
    """(item, record, local, result). A value that differs is a problem."""
    local = d.run('Decay', 'auto')['max_error']
    ok = float(local) == float('1.94e-7')
    return [('Decay auto, largest error (CI run 42466555449)', '1.94e-7', local, 'agree' if ok else 'DIFFER')]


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
        raise AssertionError('local Rumoca results differ from the CI record: ' + ', '.join(bad))
    with (out / 'comparison.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('item', 'record', 'local', 'result'))
        w.writerows(rows)
    series = []
    for (m, s), color, dash in zip((('RC', 'bdf'), ('RC', 'rk-like'), ('Stiff2', 'bdf'), ('Stiff2', 'rk-like')), ('#1f6fb2', '#c1121f', '#2a9d8f', '#8a5a44'), ('', '7 4', '2 3', '9 3 2 3')):
        pts = [(math.log10(float(r['tolerance'])), lg(r['max_error'])) for r in d.tolerance if r['model'] == m and r['solver'] == s and r['how'] == '--rtol --atol']
        series.append({'name': f'{m} {s}', 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': color, 'dash': dash})
    svgplot.line_chart(
        out / 'tolerance_error.svg', series,
        title='Rumoca v0.10.4: largest error against --rtol = --atol (log10 scale)',
        desc='RC and Stiff2 run with the Rumoca v0.10.4 CLI, solver bdf and rk-like, with --rtol and --atol set to the same value from 1e-3 to 1e-10. log10 of the largest error against log10 of the tolerance. Both solvers fall as the tolerance tightens, about one decade of error per decade of tolerance for rk-like; bdf flattens near 1e-9.',
        x_label='log10 of tolerance', y_label='log10 of largest error')
    (out / 'README.md').write_text('\n'.join([
        '# data/solver-rumoca', '',
        'Results of the Rumoca solvers for the solver deep dive (L3-4), run on the local machine.', '',
        f'- Rumoca: {prov["rumoca"]} (release binary, SHA-256 {prov["sha256"]}, the same as the CI `rumoca` job); run on {prov["date"]} (local, not CI).',
        f'- How: `{prov["command"]}` from the repository root. The script refuses any other binary. It runs `rumoca sim` with `--solver`, `--rtol`/`--atol`, `--dt` and with experiment annotations, on four models of the textbook, the official Rumoca examples and small DAEs.',
        '- Wall times (wall_s) are rounded and vary from run to run; the page uses only their order of magnitude.',
        '- The figure and comparison.csv come from src/Python/figures/fig_solver_rumoca.py, which does not call rumoca; build() stops when the local Decay value disagrees with the CI record.',
        '- Not stored: the rumoca binary, the simulation outputs and the cache (they are rebuilt in a temporary folder).', ''
    ]), encoding='utf-8')
    return {'rows': all_rows(d), 'agree': str(sum(1 for r in rows if r[-1] == 'agree')), 'items': str(len(rows)), 'rumoca': prov['rumoca'], 'date': prov['date']}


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
