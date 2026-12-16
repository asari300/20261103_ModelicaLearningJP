#!/usr/bin/env python3
"""Optimization deep dive L3-2 (FMI capability flags seen from sweeps, sensitivities and MPC), S144.

The inputs are the CSVs in data/optimization-fmi/ written by src/Modelica/optimization-experiments/refresh_optimization_fmi.py
(OpenModelica 1.27.2 exports ThermalPlant as FMI 2.0 CS and ME FMUs, with and without -d=fmuExperimental; the C thermal FMU of
src/C/thermal-fmu is built with cc; FMPy 0.3.26 drives them).  This module never calls omc or FMPy: it checks the committed
CSVs against closed forms and Python recursions of the same problem, copies the CSVs, writes comparison.csv and README.md, and
writes the table rows that the page contains verbatim.  build() raises when a value disagrees.

    python3 src/Python/figures/fig_optimization_fmi.py --rows      # print the table rows of the page
"""
import csv
import json
import math
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'optimization-fmi'
SOURCE = ROOT / 'data' / TOPIC
CHAPTERS = ('book/deep-dive/optimization/l3-2-fmi-flags.md',)
C, G0, T_ENV, Q0 = 1000.0, 10.0, 293.15, 500.0
STEP = 10.0
OMC_CS, OMC_ME, OMC_CS_X, OMC_ME_X, C_CS = 'omc CS', 'omc ME', 'omc CS (-d=fmuExperimental)', 'omc ME (-d=fmuExperimental)', 'C thermal FMU (CS)'
ORDER = (OMC_CS, OMC_ME, OMC_CS_X, OMC_ME_X, C_CS)
JA = {OMC_CS: 'omc の CS', OMC_ME: 'omc の ME', OMC_CS_X: 'omc の CS（`-d=fmuExperimental`）', OMC_ME_X: 'omc の ME（`-d=fmuExperimental`）', C_CS: 'C 製の熱 FMU（CS）'}
WHEN_JA = {'instantiated': 'インスタンス化の直後（初期化の前）', 'init': '初期化モードの中', 'after_exit_init': '初期化の後、最初の刻みの前', 'after_3_steps': '3 刻み進めた後'}
EFFECT_JA = {'G=20 used from the start': '最初から 20 で動いた', 'G=20 used from the next step': '次の刻みから 20 で動いた', 'ignored (value kept)': '10 のまま（効かない）'}


def read_csv(name, root=SOURCE):
    with (Path(root) / name).open(newline='') as f:
        return list(csv.DictReader(f))


def analytic_t(t, g):
    return T_ENV + Q0 / g * (1.0 - math.exp(-t * g / C))


def analytic_dt_dg(t, g):
    a = t * g / C
    return Q0 * (-(1.0 - math.exp(-a)) / g ** 2 + (t / C) * math.exp(-a) / g)


def euler_run(g, steps):
    temp = T_ENV
    for _ in range(steps):
        temp = temp + STEP * (g * (T_ENV - temp) + Q0) / C
    return temp


class Data:
    def __init__(self, root=SOURCE):
        self.flags = read_csv('capability_flags.csv', root)
        self.params = read_csv('parameters.csv', root)
        self.timing = read_csv('parameter_timing.csv', root)
        self.calls = read_csv('fmi_calls.csv', root)
        self.sweep = read_csv('sweep_results.csv', root)
        self.check = read_csv('sweep_check.csv', root)
        self.mpc = read_csv('mpc_replay.csv', root)
        self.fd = read_csv('sensitivity_fd.csv', root)

    def flag(self, fmu, key):
        rows = [r for r in self.flags if (r['fmu'], r['flag']) == (fmu, key)]
        assert len(rows) == 1, (fmu, key)
        return rows[0]['value']

    def variability(self, fmu, name):
        rows = [r for r in self.params if (r['fmu'], r['name']) == (fmu, name)]
        assert len(rows) == 1, (fmu, name)
        return rows[0]['variability']

    def call(self, fmu, name):
        rows = [r for r in self.calls if (r['fmu'], r['call']) == (fmu, name)]
        assert len(rows) == 1, (fmu, name)
        return rows[0]

    def t600(self, fmu, procedure, g):
        rows = [r for r in self.sweep if (r['fmu'], r['procedure'], r['g_w_per_k']) == (fmu, procedure, g)]
        assert len(rows) == 1, (fmu, procedure, g)
        return float(rows[0]['t600_k'])


def ja_flag(v):
    return '（なし。既定は false）' if v == '（なし）' else v


def row_flags(d, fmu):
    keys = ('canGetAndSetFMUstate', 'providesDirectionalDerivative', 'canBeInstantiatedOnlyOncePerProcess')
    cells = ' | '.join(ja_flag(d.flag(fmu, k)) for k in keys)
    return f"| {JA[fmu]} | {cells} | {d.variability(fmu, 'G')} |"


def row_timing(d, fmu, when):
    r = next(x for x in d.timing if (x['fmu'], x['when']) == (fmu, when))
    status = '受理' if r['status'] == 'ok' else 'fmi2Error'
    return f"| {JA[fmu]} | {WHEN_JA[when]} | {status} | {EFFECT_JA[r['effect']]} |"


def row_calls(d, fmu):
    dd, get = d.call(fmu, 'fmi2GetDirectionalDerivative'), d.call(fmu, 'fmi2GetFMUstate')
    dd_cell = 'fmi2Error' if dd['status'] == 'error 3' else dd['status']
    if 'Function not implemented' in dd['detail']:
        dd_cell += '（「Function not implemented」）'
    get_cell = 'fmi2OK' if get['status'] == 'ok' else 'fmi2Error'
    if get['status'] != 'ok':
        after = '（保存できないので試せない）'
    else:
        st = d.call(fmu, 'fmi2SetFMUstate')
        after = '戻した直後に C と G が 1e-300 未満になった'
        if 'fmi2DoStep: error 3' in st['detail']:
            after += '。次の `fmi2DoStep` は fmi2Error'
    return f'| {JA[fmu]} | {dd_cell} | {get_cell} | {after} |'


PROCEDURES = (('new instance per point', '点ごとに新しいインスタンス（基準）'), ('fmi2Reset on one instance', '1 つのインスタンスを `fmi2Reset`'),
              ('simulate_fmu(start_values)', '`simulate_fmu` の `start_values`'), ('3 worker processes', '3 つの別プロセス'),
              ('two instances stepped alternately (G = 10 and 40)', '同じプロセスの 2 インスタンスを交互に（G = 10・40）'))


def row_sweep(d, proc):
    name, ja = next(p for p in PROCEDURES if p[0] == proc)
    cells = []
    for fmu in (OMC_CS, C_CS):
        r = next(x for x in d.check if (x['fmu'], x['procedure']) == (fmu, name))
        cells.append(f"{'一致' if r['agrees_with_new_instance'] == 'yes' else '不一致'}（最大差 {r['max_abs_diff_k']} K）")
    points = next(x for x in d.check if (x['fmu'], x['procedure']) == (OMC_CS, name))['points']
    return f'| {ja} | {points} | {cells[0]} | {cells[1]} |'


def row_mpc(d, strategy, fmu):
    r = next(x for x in d.mpc if (x['strategy'], x['fmu']) == (strategy, fmu))
    return r


MPC_JA = {('replay the history for every candidate', OMC_CS): '候補ごとに履歴を最初から流し直す（omc の CS）',
          ('replay the history for every candidate', C_CS): '候補ごとに履歴を最初から流し直す（C 製）',
          ('restore the state once, set it for every candidate', OMC_CS_X): '状態を 1 回取り、候補ごとに戻す（omc の CS、`-d=fmuExperimental`）',
          ('restore the state once, set it for every candidate and set C, G, T0 again', OMC_CS_X): '同上、戻した後に C・G・T0 を `fmi2SetReal` で入れ直す'}


def row_mpc_line(d, key):
    r = row_mpc(d, *key)
    agree = r['agrees_with_replay']
    if agree == 'no' or agree.startswith('no ('):
        first = float(r['end_temperatures_k'].split(';')[0])
        end = f'壊れた（1 候補目の終端が {first:.3g} K に発散し、2 候補目で `fmi2DoStep` が fmi2Error）'
        best = '（出なかった）'
    else:
        end = '流し直しの 5 値と一致' if agree == 'yes' and key[1] != OMC_CS else ('（基準）' if key[1] == OMC_CS else '比べない（更新式が違う）')
        best = f"{r['best_q_w']} W"
    return f"| {MPC_JA[key]} | {r['dostep_calls']} | {end} | {best} |"


def row_fd(d, h):
    r = next(x for x in d.fd if x['relative_step'] == h)
    return f"| {h} | {float(r['fd_dT_dG']):.7f} | {r['rel_error']} |"


def all_rows(d):
    rows = {}
    rows['flags'] = [row_flags(d, f) for f in ORDER]
    rows['timing'] = [row_timing(d, f, w) for f in (OMC_CS, C_CS) for w in WHEN_JA]
    rows['calls'] = [row_calls(d, f) for f in ORDER]
    rows['sweep'] = [row_sweep(d, p[0]) for p in PROCEDURES]
    rows['mpc'] = [row_mpc_line(d, k) for k in MPC_JA]
    rows['fd'] = [row_fd(d, h) for h in ('0.1', '0.001', '1e-05', '1e-07', '1e-09')]
    return rows


def compare(d):
    """(item, expected, measured, result) rows that build() requires to agree."""
    rows = []

    def add(item, expected, measured, ok):
        rows.append((item, expected, measured, 'agree' if ok else 'DIFFER'))

    for g in ('5', '10', '20', '40', '80'):
        e = euler_run(float(g), 60)
        m = d.t600(OMC_CS, 'new instance per point', g)
        add(f'omc CS FMU, G = {g}: T(600 s) against the Python Euler recursion of the same step', f'{e:.9f}', f'{m:.9f}', abs(e - m) < 1e-9)
        a = analytic_t(600.0, float(g))
        m = d.t600(C_CS, 'new instance per point', g)
        add(f'C thermal FMU, G = {g}: T(600 s) against the closed form', f'{a:.9f}', f'{m:.9f}', abs(a - m) < 1e-9)
    add('every sweep procedure agrees with the new-instance-per-point values', 'yes', ','.join(sorted({r['agrees_with_new_instance'] for r in d.check})),
        {r['agrees_with_new_instance'] for r in d.check} == {'yes'})
    exact = analytic_dt_dg(100.0, G0)
    best = min(abs(float(r['fd_dT_dG']) - exact) / abs(exact) for r in d.fd)
    add('central difference of the C thermal FMU, best relative error against dT/dG', '< 1e-8', f'{best:.2e}', best < 1e-8)
    replay = next(r for r in d.mpc if r['strategy'].startswith('replay') and r['fmu'] == OMC_CS)
    fixed = next(r for r in d.mpc if r['strategy'].endswith('again'))
    add('restore plus setting C, G, T0 again reproduces the replay end temperatures', replay['end_temperatures_k'], fixed['end_temperatures_k'],
        replay['end_temperatures_k'] == fixed['end_temperatures_k'])
    add('doStep calls: replay = candidates x (history + horizon)', '330', replay['dostep_calls'], int(replay['dostep_calls']) == 5 * (60 + 6))
    add('doStep calls: one restored state = history + candidates x horizon', '90', fixed['dostep_calls'], int(fixed['dostep_calls']) == 60 + 5 * 6)
    return rows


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
        raise AssertionError('committed CSVs disagree with the closed forms: ' + '; '.join(bad))
    with (out / 'comparison.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('item', 'expected', 'measured', 'result'))
        w.writerows(rows)
    (out / 'README.md').write_text('\n'.join([
        '# data/optimization-fmi', '',
        'Capability flags and call results of FMUs seen from sweeps, sensitivities and MPC, for the optimization deep dive (L3-2), run on the local machine.', '',
        f'- OpenModelica: {prov["omc"]} (exports ThermalPlant as FMI 2.0 CS and ME FMUs, with and without `-d=fmuExperimental`); FMPy {prov["fmpy"]}; numpy {prov["numpy"]}; Python {prov["python"]}; run on {prov["date"]} (local, not CI).',
        f'- How: `{prov["command"]}` from the repository root, in a Python that has FMPy, with omc and cc on the PATH. The C thermal FMU is built by src/C/thermal-fmu/build.py.',
        '- The comparison and the page rows come from src/Python/figures/fig_optimization_fmi.py, which calls neither omc nor FMPy; build() stops when a value disagrees with the closed form or the Python Euler recursion.',
        '- Not stored: the FMUs (rebuilt in a temporary folder) and wall times (printed by the script; the page gives orders of magnitude only).', ''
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
        out = SOURCE
        build(out)
