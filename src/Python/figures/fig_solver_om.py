#!/usr/bin/env python3
"""Solver deep dive L3-1 (OpenModelica solvers) and L3-5 (solvers inside a Co-Simulation FMU), S131.

The inputs are the CSVs in data/solver-om/ written by src/Modelica/solver-experiments/refresh_solver_om.py
(OpenModelica 1.27.2, MSL 4.1.0, FMPy 0.3.26, run on the local machine).  This module never calls omc or FMPy:
it checks the committed CSVs against the values the CI and the earlier hand runs recorded, draws two figures and
writes the table rows that the two pages contain verbatim.  build() raises when a local value disagrees with a record.

    python3 src/Python/figures/fig_solver_om.py --rows      # print the table rows of the pages
"""
import csv
import json
import math
import shutil
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'solver-om'
SOURCE = ROOT / 'data' / TOPIC
CHAPTERS = ('book/deep-dive/solvers/l3-1-openmodelica-solvers.md', 'book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md')
# records, copied: (string as the record prints it, file, run ID or session)
RECORDED = (
    ('2.7e-6', 'doc/reports/STATUS.md', 'S012'),
    ('0.96', 'doc/reports/STATUS.md', 'run 42459071712'),
    ('0.0924', 'doc/reports/STATUS.md', 'run 42459071712'),
    ('5.79e-4', 'doc/reports/STATUS.md', 'run 42459651986'),
    ('0.02466', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'),
    ('0.0122', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'),
    ('0.0007213', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'),
    ('5.205e-06', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'),
    ('0.04011', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'),
    ('0.01219', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'),
)
# local value (csv string) that must equal the S112 print, for RoomControl with dassl; tolerance -> printed value
S112_DASSL = {'1e-4': '0.02466', '1e-6': '0.0122', '1e-8': '0.0007213', '1e-10': '5.205e-06'}
S112_OTHER = {('cvode', '1e-6'): '0.04011', ('ida', '1e-6'): '0.01219'}

MODEL_LABEL = {'RC': 'RC', 'Stiff2': 'Stiff2', 'RoomControl': 'RoomControl'}
FLAG_NAMES = ('canHandleVariableCommunicationStepSize', 'canInterpolateInputs', 'maxOutputDerivativeOrder', 'canRunAsynchronuously',
              'canBeInstantiatedOnlyOncePerProcess', 'canNotUseMemoryManagementFunctions', 'canGetAndSetFMUstate',
              'canSerializeFMUstate', 'providesDirectionalDerivative')
FLAG_DEFAULT = {'maxOutputDerivativeOrder': '0'}     # FMI 2.0.5 4.3.1: boolean false, unsignedInt 0 when the attribute is absent
FMU_ORDER = ('ThermalPlant', 'ThermalPlantCVODE', 'ThermalPlantTightCVODE', 'ThermalNative')
FMU_LABEL = {'ThermalPlant': 'Euler（既定）', 'ThermalPlantCVODE': 'CVODE（`s:cvode`）',
             'ThermalPlantTightCVODE': 'CVODE（許容誤差 1e-10 で書き出し）', 'ThermalNative': 'C 製（指数の更新）'}


def read_csv(name):
    with (SOURCE / name).open(newline='') as f:
        return list(csv.DictReader(f))


def fmt(x):
    return x


def same_print(local, shown):
    """True when the csv string `local` (4 significant digits) equals the record `shown`, compared as numbers at the digits of `shown`."""
    digits = len(shown.lower().split('e')[0].replace('.', '').lstrip('0').lstrip('-')) or 1
    return float(f'{float(local):.{digits}g}') == float(shown)


class Data:
    def __init__(self, root=SOURCE):
        self.root = Path(root)
        self.methods = read_csv('methods.csv')
        self.tolerance = read_csv('tolerance.csv')
        self.intervals = read_csv('intervals.csv')
        self.flags = read_csv('flags.csv')
        self.fmu_error = read_csv('fmu_error.csv')
        self.fmu_tolerance = read_csv('fmu_tolerance.csv')
        self.fmu_swap = read_csv('fmu_flags_swap.csv')
        self.fmu_desc = read_csv('fmu_description.csv')

    def m(self, model, method, build='default'):
        rows = [r for r in self.methods if (r['model'], r['method'], r['build']) == (model, method, build)]
        assert len(rows) == 1, (model, method, build)
        return rows[0]

    def t(self, model, method, tol):
        rows = [r for r in self.tolerance if (r['model'], r['method'], r['tolerance']) == (model, method, tol)]
        assert len(rows) == 1, (model, method, tol)
        return rows[0]

    def iv(self, model, method, n):
        rows = [r for r in self.intervals if (r['model'], r['method'], r['intervals']) == (model, method, str(n))]
        assert len(rows) == 1, (model, method, n)
        return rows[0]

    def fe(self, fmu, step):
        rows = [r for r in self.fmu_error if r['fmu'] == fmu and float(r['step_s']) == step]
        assert len(rows) == 1, (fmu, step)
        return rows[0]

    def desc(self, fmu, key):
        rows = [r for r in self.fmu_desc if r['fmu'] == fmu and r['key'] == key]
        return rows[0]['value'] if rows else None


# ---- table rows (the pages contain these lines verbatim) -----------------------------------------------------------

def row_method(d, model, method, label=None):
    r = d.m(model, method)
    extra = f" | {r['switches']}" if model == 'RoomControl' else ''
    return f"| {label or method} | {r['steps']} | {r['f_calls']} | {r['max_error']}{extra} |"


METHOD_ROWS = (('dassl', 'dassl'), ('ida', 'ida'), ('cvode', 'cvode'), ('gbode', 'gbode'), ('euler', 'euler'), ('rungekutta', 'rungekutta（非推奨）'))


def outcome(d, model, method, build='default'):
    r = d.m(model, method, build)
    note = r['note'].split(';')
    if 'unrecognized_option' in note:
        return '受理されない（unrecognized option）'
    if 'assert_abort' in note:
        return '止まった（assert。最適化の目的関数がない）'
    if 'integrator_failed' in note:
        return f"止まった（時刻 {r['last_time_s']} で Integrator failed）"
    if 'past_stop_time' in note:
        return f"動いたが、終了時刻を超えて {float(r['last_time_s']):.2f} s まで進み、最大誤差 {r['max_error']}"
    if r['max_error'] == 'inf':
        return '「成功」と出たが、値が nan'
    if r['steps'] == '0':
        return f"「成功」と出たが、値が不正（最大誤差 {r['max_error']}）"
    return f"動いた（歩数 {r['steps']}、最大誤差 {r['max_error']}）"


DEPRECATED_ROWS = (('rungekutta', 'default', '`rungekutta`'), ('symSolver', 'default', '`symSolver`（`--symSolver` なし）'),
                   ('symSolver', 'impEuler', '`symSolver`（`--symSolver=impEuler`）'), ('symSolverSsc', 'default', '`symSolverSsc`（`--symSolver` なし）'),
                   ('symSolverSsc', 'impEuler', '`symSolverSsc`（`--symSolver=impEuler`）'), ('qss', 'default', '`qss`'),
                   ('optimization', 'default', '`optimization`'), ('auto', 'default', '`auto`（最新版の既定）'))


def row_deprecated(d, method, build, label):
    cells = []
    for model in ('RC', 'Stiff2', 'RoomControl'):
        try:
            cells.append(outcome(d, model, method, build))
        except AssertionError:
            cells.append('（実行していない）')
    return f"| {label} | " + ' | '.join(cells) + ' |'


def row_interval(d, label, model, method, field):
    return f"| {label} | " + ' | '.join(d.iv(model, method, n)[field] for n in (50, 500, 5000)) + ' |'


def row_tolerance(d, tol):
    cells = []
    for model in ('RC', 'Stiff2', 'RoomControl'):
        r = d.t(model, 'dassl', tol)
        cells += [r['steps'], r['max_error']]
    return f"| {tol} | " + ' | '.join(cells) + ' |'


def row_tol_solvers(d, tol):
    return f"| {tol} | " + ' | '.join(d.t('RoomControl', m, tol)['max_error'] for m in ('dassl', 'ida', 'cvode', 'gbode')) + ' |'


def flag_cases(d):
    return d.flags


NOTE_TEXT = {'jacobian_fallback': '警告を出して数値ヤコビアンに切り替えた', 'unknown_flag_value': '値を受理せず、選べる値を列挙して終了',
             'not_recommended_combination': '警告（BDF と固定点反復の組は勧めない）'}


def row_flag(r):
    flags = f"`{r['flags']}`" if r['flags'] else '（なし）'
    result = '受理されない' if r['accepted'] == 'no' else f"歩数 {r['steps']}、f 評価 {r['f_calls']}、最大誤差 {r['max_error']}"
    notes = []
    for n in r['note'].split(';') if r['note'] else []:
        notes.append(f"LOG_SOLVER が印字した方法は {n.split('=')[1]}" if n.startswith('cvode_lmm=') else NOTE_TEXT[n])
    build = '' if r['build'] == 'default' else f"（{r['build']}）"
    return f"| {r['model']}・{r['method']}{build} | {flags} | {result} | {'、'.join(notes)} |"


def row_fmu_flag(d, name):
    cells = []
    for fmu in ('ThermalPlant', 'ThermalPlantCVODE', 'ThermalNative'):
        v = d.desc(fmu, f'CoSimulation.{name}')
        cells.append(v if v is not None else f'（なし。既定 {FLAG_DEFAULT.get(name, "false")}）')
    return f"| `{name}` | " + ' | '.join(cells) + ' |'


def row_fmu_error(d, step):
    cells = [d.fe(f, step)['max_error_K'] for f in FMU_ORDER]
    return f"| {step:g} | " + ' | '.join(cells) + ' |'


def row_fmu_tolerance(r):
    return f"| {r['fmu']} | {r['how']} | {r['max_error_K']} |"


def row_fmu_swap(r):
    res = '動いた、最大誤差 ' + r['max_error_K_at_10s'] + ' K' if r['result'] == 'ran' else '動かなかった（fmi2DoStep が fmi2Fatal）'
    return f"| {r['fmu']} | `{r['flags_json']}` | {res} |"


STEPS = (30.0, 10.0, 3.0, 1.0, 0.3, 0.1)


def all_rows(d):
    """name -> list of table lines, for --rows."""
    rows = {}
    for model in ('RC', 'Stiff2', 'RoomControl'):
        rows[f'methods {model}'] = [row_method(d, model, m, lab) for m, lab in METHOD_ROWS]
    rows['deprecated'] = [row_deprecated(d, *x) for x in DEPRECATED_ROWS]
    rows['intervals steps'] = [row_interval(d, f'{lab} の歩数', 'RC', m, 'steps') for m, lab in (('dassl', 'RC・dassl'), ('cvode', 'RC・cvode'), ('euler', 'RC・euler'))]
    rows['intervals error'] = [row_interval(d, f'{lab} の最大誤差', model, m, 'max_error') for model, m, lab in
                               (('Stiff2', 'euler', 'Stiff2・euler'), ('Stiff2', 'rungekutta', 'Stiff2・rungekutta'), ('Stiff2', 'dassl', 'Stiff2・dassl'))]
    rows['tolerance'] = [row_tolerance(d, t) for t in ('1e-3', '1e-4', '1e-6', '1e-8', '1e-10')]
    rows['tolerance solvers'] = [row_tol_solvers(d, t) for t in ('1e-4', '1e-6', '1e-8', '1e-10')]
    rows['flags'] = [row_flag(r) for r in d.flags]
    rows['fmu flags'] = [row_fmu_flag(d, n) for n in FLAG_NAMES]
    rows['fmu error'] = [row_fmu_error(d, s) for s in STEPS]
    rows['fmu tolerance'] = [row_fmu_tolerance(r) for r in d.fmu_tolerance]
    rows['fmu swap'] = [row_fmu_swap(r) for r in d.fmu_swap]
    return rows


# ---- checks against the records ------------------------------------------------------------------------------------

def compare(d):
    """(item, record, local, result) rows. A value that differs is a problem."""
    rows = []

    def add(item, shown, local):
        ok = same_print(local, shown)
        rows.append((item, shown, local, 'agree' if ok else 'DIFFER'))

    add('RC dassl 1e-6 vs analytic (CI, S012)', '2.7e-6', d.m('RC', 'dassl')['max_error'])
    for tol, shown in S112_DASSL.items():
        add(f'RoomControl dassl tolerance {tol} (S112)', shown, d.t('RoomControl', 'dassl', tol)['max_error'])
    for (method, tol), shown in S112_OTHER.items():
        add(f'RoomControl {method} tolerance {tol} (S112)', shown, d.t('RoomControl', method, tol)['max_error'])
    add('ThermalPlant FMU 10 s (CI, run 42459071712)', '0.96', d.fe('ThermalPlant', 10.0)['max_error_K'])
    add('ThermalPlant FMU 1 s (CI, run 42459071712)', '0.0924', d.fe('ThermalPlant', 1.0)['max_error_K'])
    add('ThermalPlantCVODE FMU 10 s (CI, run 42459651986)', '5.79e-4', d.fe('ThermalPlantCVODE', 10.0)['max_error_K'])
    rows.append(('RoomControl dassl switches (CI, S012)', '127', d.m('RoomControl', 'dassl')['switches'],
                 'agree' if d.m('RoomControl', 'dassl')['switches'] == '127' else 'DIFFER'))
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
        raise AssertionError('local omc results differ from the records: ' + ', '.join(bad))
    with (out / 'comparison.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('item', 'record', 'local', 'result'))
        w.writerows(rows)

    series = []
    for m, color, dash in zip(('dassl', 'cvode', 'gbode'), ('#1f6fb2', '#c1121f', '#2a9d8f'), ('', '7 4', '2 3')):
        pts = [(lg(r['f_calls']), lg(r['max_error'])) for r in d.tolerance if r['model'] == 'Stiff2' and r['method'] == m]
        series.append({'name': m, 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': color, 'dash': dash})
    svgplot.line_chart(
        out / 'tolerance_work_precision.svg', series,
        title='OpenModelica Stiff2: error against function evaluations as tolerance goes from 1e-3 to 1e-10 (log10 scale)',
        desc='Stiff2 (eigenvalues -1 and -1000, 5 s) run with the OpenModelica 1.27.2 executable. log10 of the largest error against log10 of the number of right-hand-side evaluations, for dassl, cvode and gbode, with tolerance 1e-3, 1e-4, ..., 1e-10. All three curves fall as the tolerance tightens; Read at the same error, dassl needs the fewest evaluations here, gbode 1.1 to 2.1 times as many and cvode 1.8 to 3.4 times (log-log interpolation).',
        x_label='log10 of f evaluations', y_label='log10 of largest error')
    series = []
    for fmu, color, dash in zip(FMU_ORDER, ('#c1121f', '#1f6fb2', '#8a5a44', '#2a9d8f'), ('', '7 4', '9 3 2 3', '2 3')):
        pts = [(math.log10(float(r['step_s'])), lg(r['max_error_K'])) for r in d.fmu_error if r['fmu'] == fmu]
        series.append({'name': fmu, 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': color, 'dash': dash})
    svgplot.line_chart(
        out / 'fmu_error_vs_step.svg', series,
        title='ThermalPlant FMUs: largest error against the communication step (log10 scale)',
        desc='Largest difference from the analytic solution over 600 s, against the communication step from 30 s to 0.1 s, for four Co-Simulation FMUs run with FMPy: ThermalPlant with the default explicit Euler, ThermalPlantCVODE, ThermalPlantTightCVODE exported with tolerance 1e-10, and the C FMU with an exponential update. Euler falls in proportion to the step, CVODE does not fall steadily, and the C FMU stays at round-off (values below 1e-15 are drawn at 1e-16).',
        x_label='log10 of communication step (s)', y_label='log10 of largest error (K)')
    (out / 'README.md').write_text('\n'.join([
        '# data/solver-om', '',
        'Results of OpenModelica solver options and of Co-Simulation FMUs for the solver deep dive (L3-1, L3-5), run on the local machine.', '',
        f'- OpenModelica: {prov["omc"]}; Modelica Standard Library {prov["msl"]}; FMPy {prov["fmpy"]}; run on {prov["date"]} (local, not CI).',
        f'- How: `{prov["command"]}` from the repository root. It builds the models once with omc, runs the executables with different `-s` and tolerance flags, builds the ThermalPlant FMUs, and runs them with FMPy.',
        '- Wall times are not stored (they change from run to run). Steps, evaluation counts and errors are.',
        '- The figures and comparison.csv come from src/Python/figures/fig_solver_om.py, which does not call omc; build() stops when a value disagrees with the CI or S112 record.',
        '- Not stored: the executables, the FMUs and their unpacked sources (they are rebuilt in a temporary folder).', ''
    ]), encoding='utf-8')
    values = {'rows': all_rows(d), 'agree': str(sum(1 for r in rows if r[-1] == 'agree')), 'items': str(len(rows)),
              'omc': prov['omc'], 'date': prov['date']}
    return values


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
