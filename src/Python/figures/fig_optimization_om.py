#!/usr/bin/env python3
"""Optimization deep dive L3-1 (omc -override sweep), L3-3 (forward sensitivities) and L3-4 (omc optimize), S137.

The inputs are the CSVs in data/optimization-om/ written by src/Modelica/optimization-experiments/refresh_optimization_om.py
(OpenModelica 1.27.2, MSL 4.1.0, Ipopt as bundled, run on the local machine).  This module never calls omc: it
checks the committed CSVs against the Python results of the same problems (data/optimization/grid_sweep.csv of L1-1, the
closed form of chapter 33 in fig_identification, and a Python solve of the same discretized problem), draws two
figures and writes the table rows that the three pages contain verbatim.  build() raises when a value disagrees.

    python3 src/Python/figures/fig_optimization_om.py --rows      # print the table rows of the pages
"""
import csv
import json
import math
import shutil
import sys
from pathlib import Path

import svgplot
import fig_identification as ident

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'optimization-om'
SOURCE = ROOT / 'data' / TOPIC
PYTHON_GRID = ROOT / 'data/optimization/grid_sweep.csv'
CHAPTERS = ('book/deep-dive/optimization/l3-1-omc-override-sweep.md', 'book/deep-dive/optimization/l3-3-omc-forward-sensitivity.md',
            'book/deep-dive/optimization/l3-4-omc-optimize.md')
SENS_T = 10000.0
GRID_R = ('0.0', '1.0', '2.0', '3.0', '4.0', '5.0', '6.0')
GRID_CAP = ('2.0', '3.0', '4.0', '5.0', '6.0', '8.0')


def read_csv(name, root=SOURCE):
    with (Path(root) / name).open(newline='') as f:
        return list(csv.DictReader(f))


class Data:
    def __init__(self, root=SOURCE):
        self.probe = read_csv('override_probe.csv', root)
        self.sweep = read_csv('sweep_grid.csv', root)
        self.sens_ida = read_csv('sens_ida.csv', root)
        self.sens_fd = read_csv('sens_fd.csv', root)
        self.traps = read_csv('sens_traps.csv', root)
        self.runs = read_csv('opt_runs.csv', root)
        self.ref = read_csv('opt_reference.csv', root)
        self.batch_u = read_csv('opt_batch_u.csv', root)
        self.room_q = read_csv('opt_room_q.csv', root)
        self.no_opt = {r['case']: r for r in read_csv('opt_no_optimica.csv', root)}
        self.python_grid = {(r['resistance_k_per_kw'], r['heater_limit_kw']): r for r in read_csv('grid_sweep.csv', PYTHON_GRID.parent)}

    def run(self, cls, np_):
        rows = [r for r in self.runs if r['class'] == cls and r['np'] == str(np_)]
        assert len(rows) == 1, (cls, np_)
        return rows[0]

    def ref_value(self, prefix):
        rows = [r for r in self.ref if r['item'].startswith(prefix)]
        assert len(rows) == 1, prefix
        return float(rows[0]['value'])

    def probe_row(self, case):
        rows = [r for r in self.probe if r['case'] == case]
        assert len(rows) == 1, case
        return rows[0]

    def ida(self, tol, name):
        rows = [r for r in self.sens_ida if (r['tolerance'], r['parameter']) == (tol, name)]
        assert len(rows) == 1, (tol, name)
        return rows[0]

    def fd(self, tol, name, h):
        rows = [r for r in self.sens_fd if (r['tolerance'], r['parameter'], r['h']) == (tol, name, h)]
        assert len(rows) == 1, (tol, name, h)
        return rows[0]


def sci(x, digits=2):
    return f'{float(x):.{digits}e}'


# ---- table rows (the pages contain these lines verbatim) -----------------------------------------------------------

PROBE_ORDER = ('none', 'a', 'b', 'g', 'f', 'e', 'n', 'useA', 'unknown', 'stoptime', 'text', 'twice', 'file', 'both', 'missing_file')
WARN_TEXT = {'not_possible': '変更できないと警告', 'not_found': '名前が無いと警告', 'again': '同じ名前を 2 回指定したと警告',
             'small': '小さい値か 0 と警告', 'file_missing': 'ファイルを開けず終了'}


def probe_warning(text):
    if not text:
        return 'なし'
    kind = text.split(':')[0]
    return WARN_TEXT[kind]


def row_probe(r):
    flags = f"`{r['flags']}`" if r['flags'] else '（なし）'
    if r['rc'] != '0':
        return f"| {flags} | （結果なし） | | | | | | | {probe_warning(r['warnings'])}（終了コード {r['rc']}） |"
    cells = ' | '.join(r[k] for k in ('y_a', 'y_b', 'y_g', 'y_e', 'y_f', 'y_n', 'y_if'))
    return f"| {flags} | {cells} | {probe_warning(r['warnings'])} |"


def row_sweep(d, r):
    cells = []
    for cap in GRID_CAP:
        row = next(x for x in d.sweep if x['r'] == r and x['cap'] == cap)
        cells.append('誤り' if row['status'] == 'error' else f"{float(row['energy_kwh']):.2f}")
    return f'| {r} | ' + ' | '.join(cells) + ' |'


def row_ida(d, tol):
    g, c = d.ida(tol, 'G'), d.ida(tol, 'C')
    sg = 100.0 * float(g['ida'])
    sc = 1e6 * float(c['ida'])
    return f"| {tol} | {sg:.6f} | {sci(g['rel_error'])} | {sc:.6f} | {sci(c['rel_error'])} |"


def row_fd(d, h):
    cells = [sci(d.fd(tol, p, h)['rel_error']) for p in ('G', 'C') for tol in ('1e-6', '1e-10')]
    return f'| {h} | ' + ' | '.join(cells) + ' |'


TRAP_TEXT = {
    'dassl_with_idaSensitivity': ('`-s=dassl -idaSensitivity`', '動いた。結果には `$Sensitivities` の変数があるが、値はすべて 0'),
    'ida_without_idaSensitivity': ('`-s=ida`（`-idaSensitivity` なし）', '動いた。結果に `$Sensitivities` の変数はない'),
    'csv_output_with_sensitivities': ('`-s=ida -idaSensitivity -outputFormat=csv`', None),
    'built_without_calculateSensitivities': ('`--calculateSensitivities` なしでビルドして `-s=ida -idaSensitivity`', None),
    'manual_lotkavolterra': ('手引きの Lotka-Volterra（パラメータ `mu1`・`mu2`・`lambda1`・`lambda2`、状態 `x`・`y`）', None),
    'probe_parameters_with_sensitivities': ('`OverrideProbe`（`a`・`b = 3a`・`e`・`g = 2e`・`f`・`n`・`useA`）で感度が付いたパラメータ', None),
}


def row_trap(d, case):
    r = next(x for x in d.traps if x['case'] == case)
    name, text = TRAP_TEXT[case]
    if case == 'built_without_calculateSensitivities':
        text = f"止まった（終了コード {r['rc']}）。`IDASensInit: One of the function inputs is illegal` と出て、結果ファイルは時間変化の表を持たない不完全なものになる"
    if case == 'csv_output_with_sensitivities':
        cols, sc = (x.split(': ')[1] for x in r['result'].split('; ')[1:3])
        text = f'動いた。csv の列は {cols} 個（`time`・`T`・`der(T)`）で、感度の列は {sc} 個'
    if case == 'manual_lotkavolterra':
        n, nz = r['result'].split('; ')[0].split(': ')[1], r['result'].split(': ')[-1]
        text = f'動いた。感度の変数は {n} 個（4 パラメータ × 2 状態）で、{nz} 個が 0 でない値'
    if case == 'probe_parameters_with_sensitivities':
        names = r['result'].split(': ')[1].split()
        text = '、'.join(f'`{n}`' for n in names) + ' だけ'
    return f'| {name} | {text} |'


def run_value(r):
    return r['ipopt_objective'] if r['case'].startswith('room_mayer') else r['value']


def row_run(r):
    labels = {'batch_class': '`optimization` クラスの `objective=-x2`', 'batch_class_min': '`optimization` クラスの `objective=x2`（符号が逆）',
              'batch_mayer': '`isMayer` の注釈（`cost = -x2`）', 'room_class': '`optimization` クラスの `objective=J`（積分を状態に）',
              'room_mayer': '`isLagrange` の注釈'}
    plant = '回分反応器' if r['case'].startswith('batch') else '1 状態の部屋'
    if r['case'].startswith('batch'):
        value = f"{float(r['value']):.4f}"
    elif r['case'] == 'room_class':
        value = f"{float(r['value']):.2f}"
    else:
        value = f"{float(r['ipopt_objective']):.4f}"
    return f"| {plant} | {labels[r['case']]} | {r['np']} | {r['iterations']} | {sci(r['ipopt_objective'], 4)} | {value} |"


REF_LABEL = {
    'batch const u=1 (implicit Euler, 16 intervals)': ('回分反応器: u = 1 を一定（暗黙 Euler、16 区間）の x2(1)', 4),
    'batch const u=1 (continuous, closed form)': ('回分反応器: u = 1 を一定（連続の閉形式）の x2(1)', 4),
    'batch optimum (implicit Euler, 16 intervals)': ('回分反応器: 自作の射影勾配法で求めた最大の x2(1)（暗黙 Euler、16 区間）', 10),
    'room J, q = 1 kW for 24 h (implicit Euler, 96 intervals)': ('部屋: q = 1 kW を一定の J（暗黙 Euler、96 区間）', 2),
    'room J, q = 6 kW for 24 h (implicit Euler, 96 intervals)': ('部屋: q = 6 kW を一定の J', 2),
    'room J optimum (implicit Euler, 96 intervals)': ('部屋: 自作の加速つき射影勾配法で求めた最小の J', 5),
    'room J of the omc q (np=1), re-evaluated': ('部屋: omc の q（`optimizerNP=1`）を同じ離散化で評価し直した J', 5),
}


def row_ref(r):
    label, digits = REF_LABEL[r['item']]
    return f"| {label} | {float(r['value']):.{digits}f} |"


def all_rows(d):
    rows = {}
    rows['probe'] = [row_probe(d.probe_row(c)) for c in PROBE_ORDER]
    rows['sweep'] = [row_sweep(d, r) for r in GRID_R]
    rows['sens ida'] = [row_ida(d, t) for t in ('1e-6', '1e-8', '1e-10')]
    rows['sens fd'] = [row_fd(d, h) for h in ('0.1', '0.01', '0.001', '0.0001', '1e-05', '1e-06', '1e-08')]
    rows['sens traps'] = [row_trap(d, c) for c in TRAP_TEXT]
    order = (('BatchReactorClass', 3), ('BatchReactorClass', 1), ('BatchReactorMin', 3), ('BatchReactorMin', 1),
             ('BatchReactorMayer', 3), ('BatchReactorMayer', 1), ('RoomJClass', 1), ('RoomOCP', 1), ('RoomOCP', 3))
    rows['optimize'] = [row_run(d.run(c, n)) for c, n in order]
    rows['optimize reference'] = [row_ref(r) for r in d.ref]
    return rows


# ---- checks against the Python results of the same problems ----------------------------------------------------------

def sweep_agreement(d):
    """(n ok, n error, max |energy difference|, max |deviation difference|, all statuses equal)."""
    n_ok = n_err = 0
    de = dd = 0.0
    same = True
    for r in d.sweep:
        py = d.python_grid[(r['r'], r['cap'])]
        same &= py['status'] == r['status']
        if r['status'] == 'ok':
            n_ok += 1
            de = max(de, abs(float(py['energy_kwh']) - float(r['energy_kwh'])))
            dd = max(dd, abs(float(py['deviation_kh']) - float(r['deviation_kh'])))
        else:
            n_err += 1
    return n_ok, n_err, de, dd, same


def compare(d):
    """(item, python, omc, result). A disagreement is a problem."""
    rows = []

    def add(item, python, omc, ok):
        rows.append((item, python, omc, 'agree' if ok else 'DIFFER'))

    n_ok, n_err, de, dd, same = sweep_agreement(d)
    add('sweep: successful runs / failed runs (L1-1 has 36 / 6)', '36/6', f'{n_ok}/{n_err}', (n_ok, n_err) == (36, 6) and same)
    add('sweep: max energy difference [kWh] (the L1-1 csv has 3 decimals)', '<=5e-4', f'{de:.2e}', de <= 5e-4 + 1e-9)
    add('sweep: max deviation difference [K h] (the L1-1 csv has 2 decimals)', '<=5e-3', f'{dd:.2e}', dd <= 5e-3 + 1e-9)
    s_g, s_c = ident.sensitivities(SENS_T)
    g, c = d.ida('1e-10', 'G'), d.ida('1e-10', 'C')
    add('sensitivity: S_G = G dT/dG at 10000 s, ida tolerance 1e-10 [K]', f'{s_g:.6f}', f"{100.0 * float(g['ida']):.6f}",
        abs(100.0 * float(g['ida']) - s_g) <= 1e-6 * abs(s_g))
    add('sensitivity: S_C = C dT/dC at 10000 s, ida tolerance 1e-10 [K]', f'{s_c:.6f}', f"{1e6 * float(c['ida']):.6f}",
        abs(1e6 * float(c['ida']) - s_c) <= 1e-4 * abs(s_c))
    add('optimize: a model built without -g=Optimica stops with the Optimica assert; a file with an optimization class cannot be loaded',
        'assert; load false', f"{'assert' if 'not compiled with -g=Optimica' in d.no_opt['no_optimica']['message'] else 'other'}; load {d.no_opt['load_without_optimica_flag']['rc']}",
        'not compiled with -g=Optimica' in d.no_opt['no_optimica']['message'] and d.no_opt['load_without_optimica_flag']['rc'] == 'false')
    trap = {r['case']: r for r in d.traps}
    add('sensitivity: a build without --calculateSensitivities stops at IDASensInit with an incomplete result file', 'failed, incomplete',
        'failed, incomplete' if ('IDASensInit' in trap['built_without_calculateSensitivities']['result'] and 'incomplete' in trap['built_without_calculateSensitivities']['result']) else 'other',
        'IDASensInit' in trap['built_without_calculateSensitivities']['result'] and 'incomplete' in trap['built_without_calculateSensitivities']['result'])
    add('sensitivity: -s=dassl with -idaSensitivity gives only zeros', 'all 0', trap['dassl_with_idaSensitivity']['result'].split(': ')[1],
        all(v.endswith('=0') for v in trap['dassl_with_idaSensitivity']['result'].split(': ')[1].split()))
    x = d.run('BatchReactorMayer', 1)
    ref = d.ref_value('batch optimum')
    add('optimize: batch x2(1), isMayer, np=1 against the Python optimum', f'{ref:.8f}', f"{float(x['value']):.8f}",
        abs(float(x['value']) - ref) <= 1e-8)
    obj = float(d.run('RoomOCP', 1)['ipopt_objective'])
    jr = d.ref_value('room J optimum')
    add('optimize: room J, isLagrange, np=1 against the Python optimum', f'{jr:.6f}', f'{obj:.6f}', abs(obj - jr) <= 1e-5)
    add('optimize: room q, max |q_omc - q_python| [kW]', '<=1e-4', f"{max(abs(float(r['q_omc_np1']) - float(r['q_python'])) for r in d.room_q):.2e}",
        max(abs(float(r['q_omc_np1']) - float(r['q_python'])) for r in d.room_q) <= 1e-4)
    for name in ('BatchReactorClass', 'BatchReactorMin'):
        r = d.run(name, 1)
        add(f'optimize: {name} (objective= form) is worse than the constant u = 1 on the same discretization',
            f"{d.ref_value('batch const u=1 (implicit'):.6f}", f"{float(r['value']):.6f}", float(r['value']) < d.ref_value('batch const u=1 (implicit'))
    add('optimize: the two objective= forms (x2 and -x2) give the same result', d.run('BatchReactorClass', 1)['value'], d.run('BatchReactorMin', 1)['value'],
        d.run('BatchReactorClass', 1)['value'] == d.run('BatchReactorMin', 1)['value'])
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
        raise AssertionError('local omc results differ from the Python results: ' + '; '.join(bad))
    with (out / 'comparison.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('item', 'python', 'omc', 'result'))
        w.writerows(rows)

    series = []
    for tol, color, dash in (('1e-6', '#1f6fb2', ''), ('1e-10', '#c1121f', '7 4')):
        pts = [(math.log10(float(h)), lg(d.fd(tol, 'G', h)['rel_error'])) for h in ('0.1', '0.01', '0.001', '0.0001', '1e-05', '1e-06', '1e-08')]
        series.append({'name': f'ida tolerance {tol}', 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': color, 'dash': dash})
    svgplot.line_chart(
        out / 'fd_error_vs_step.svg', series,
        title='OpenModelica central difference of dT/dG: relative error against the relative step (log10 scale)',
        desc='Central difference of the temperature at 10000 s with respect to G, from two omc runs with -override=G=..., against the closed form. log10 of the relative error against log10 of the relative step h from 1e-1 to 1e-8, for the integrator tolerance 1e-6 and 1e-10. With 1e-6 the error stops falling near 1e-5 whatever the step; with 1e-10 it reaches about 5e-10 at h = 1e-5 and rises again for smaller steps.',
        x_label='log10 of relative step h', y_label='log10 of relative error')
    series = [{'name': 'omc optimize (np=1)', 'x': [float(r['time_h']) for r in d.room_q], 'y': [float(r['q_omc_np1']) for r in d.room_q], 'color': '#1f6fb2', 'dash': ''},
              {'name': 'Python (same discretization)', 'x': [float(r['time_h']) for r in d.room_q], 'y': [float(r['q_python']) for r in d.room_q], 'color': '#c1121f', 'dash': '7 4'}]
    svgplot.line_chart(
        out / 'optimize_room_q.svg', series,
        title='Heater power of the one-state room found by omc optimize and by a Python solve of the same problem',
        desc='Optimal heater power q (kW, limits 0 and 6) over 24 hours for the one-state room with a smooth outdoor temperature, found by OpenModelica 1.27.2 optimize with Optimica (annotation form, optimizerNP=1, 96 intervals) and by a Python accelerated projected gradient solve of the same implicit Euler problem. The two curves lie on top of each other: 6 kW for the first hours, then falling and rising with the outdoor temperature.',
        x_label='time (h)', y_label='heater power q (kW)')
    (out / 'README.md').write_text('\n'.join([
        '# data/optimization-om', '',
        'Results of OpenModelica `-override` sweeps, forward sensitivities and `optimize` for the optimization deep dive (L3-1, L3-3, L3-4), run on the local machine.', '',
        f'- OpenModelica: {prov["omc"]}; Modelica Standard Library {prov["msl"]}; Ipopt {prov["ipopt"]} (bundled with omc); run on {prov["date"]} (local, not CI).',
        f'- How: `{prov["command"]}` from the repository root. It builds the models once with omc (in a temporary folder), runs the executables with `-override`, `-idaSensitivity` and `-s=optimization`, and writes the CSVs.',
        '- Wall times are not stored (they change from run to run). Values, iteration counts and warnings are.',
        '- The Python references (a projected gradient solve of the same implicit Euler problems) are computed in the same script and stored as opt_reference.csv, opt_batch_u.csv and opt_room_q.csv.',
        '- The figures and comparison.csv come from src/Python/figures/fig_optimization_om.py, which does not call omc; build() stops when a value disagrees with the Python result.',
        '- Not stored: the executables and the result files of the runs (they are rebuilt in a temporary folder).', ''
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
