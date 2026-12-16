#!/usr/bin/env python3
"""手元の omc で書き出した FMU と、この教材の C 製の熱 FMU を FMPy で動かし、最適化・感度・MPC の側から見た能力フラグの表を data/optimization-fmi/ に書き直す（S144、L3-2）。

使い方（リポジトリ直下。FMPy 0.3.26 と numpy の入った Python で。cc と omc が要る）:
    <python> src/Modelica/optimization-experiments/refresh_optimization_fmi.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_optimization_fmi.py）は書いた CSV から作り、omc も FMPy も要らない
- FMU は一時フォルダに書き出し、コミットしない。書くのは data/optimization-fmi/ の CSV と provenance.json だけ
- omc は 2 回呼ぶ（既定と `-d=fmuExperimental`）。ThermalPlant を CS と ME で書き出す。C 製の FMU は src/C/thermal-fmu/build.py で作る
- 実行時間は CSV に入れない（標準出力に出すだけ。ページには桁だけを書く）
- 動かなかった呼び出しは、その状態を CSV に残す（例外にしない）
"""
import concurrent.futures
import contextlib
import csv
import datetime
import io
import json
import math
import multiprocessing
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Modelica/solver-experiments'))
import refresh_solver_om as om  # noqa: E402  (omc_run と FMU_CASE を借りる)

OUT = ROOT / 'data/optimization-fmi'
C, G0, T_ENV, Q0, T0 = om.FMU_CASE          # 1000 J/K, 10 W/K, 293.15 K, 500 W, 293.15 K
STEP = 10.0
G_SWEEP = (5.0, 10.0, 20.0, 40.0, 80.0)
H_REL = (1e-1, 1e-3, 1e-5, 1e-7, 1e-9)
CANDIDATES = (0.0, 250.0, 500.0, 750.0, 1000.0)
HISTORY, HORIZON, T_TARGET = 60, 6, 340.0
LABELS = {'omc_cs': 'omc CS', 'omc_me': 'omc ME', 'omc_cs_exp': 'omc CS (-d=fmuExperimental)', 'omc_me_exp': 'omc ME (-d=fmuExperimental)',
          'c_cs': 'C thermal FMU (CS)'}
FLAG_KEYS = ('canGetAndSetFMUstate', 'canSerializeFMUstate', 'providesDirectionalDerivative', 'canBeInstantiatedOnlyOncePerProcess',
             'canHandleVariableCommunicationStepSize', 'canInterpolateInputs', 'maxOutputDerivativeOrder', 'canRunAsynchronuously',
             'canNotUseMemoryManagementFunctions', 'completedIntegratorStepNotNeeded')
COLUMNS = {
    'capability_flags.csv': ('fmu', 'flag', 'value'),
    'parameters.csv': ('fmu', 'name', 'causality', 'variability', 'initial'),
    'parameter_timing.csv': ('fmu', 'when', 'status', 'effect'),
    'fmi_calls.csv': ('fmu', 'call', 'declared', 'status', 'detail'),
    'sweep_results.csv': ('fmu', 'procedure', 'g_w_per_k', 't600_k', 'analytic_t600_k'),
    'sweep_check.csv': ('fmu', 'procedure', 'points', 'agrees_with_new_instance', 'max_abs_diff_k'),
    'mpc_replay.csv': ('strategy', 'fmu', 'candidates', 'history_steps', 'horizon_steps', 'dostep_calls', 'end_temperatures_k', 'best_q_w', 'agrees_with_replay'),
    'sensitivity_fd.csv': ('fmu', 'relative_step', 'fd_dT_dG', 'analytic_dT_dG', 'rel_error', 'fmu_runs'),
}


def write_csv(name, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLUMNS[name])
        w.writerows([r.get(c, '') for c in COLUMNS[name]] for r in rows)


def analytic_t(t, g, q=Q0):
    """入力一定のときの厳密解（T0 = TEnv）。"""
    return T_ENV + q / g * (1.0 - math.exp(-t * g / C))


def analytic_dt_dg(t, g, q=Q0):
    a = t * g / C
    return q * (-(1.0 - math.exp(-a)) / g ** 2 + (t / C) * math.exp(-a) / g)


def euler_run(g, steps, q=Q0, t_start=T_ENV, switch=None):
    """omc の CS の FMU が通信刻みごとに行う前進 Euler を、そのまま Python で書いた値。switch = (何刻み目で, 新しい G)。"""
    temp = t_start
    for k in range(steps):
        if switch is not None and k == switch[0]:
            g = switch[1]
        temp = temp + STEP * (g * (T_ENV - temp) + q) / C
    return temp


# ---- 書き出し --------------------------------------------------------------------------------------------------

def export_all(omc, tmp):
    folder = Path(tmp) / 'fmu'
    folder.mkdir()
    plant = ROOT / 'src/Modelica/ThermalPlant/ThermalPlant.mo'
    for experimental in (False, True):
        mos = folder / f'build_{int(experimental)}.mos'
        suffix = 'x' if experimental else ''
        lines = ['setCommandLineOptions("-d=fmuExperimental"); getErrorString();'] if experimental else []
        lines += [f'loadFile("{plant}"); getErrorString();', f'cd("{folder}");',
                  f'buildModelFMU(ThermalPlant, version="2.0", fmuType="cs", fileNamePrefix="TPCS{suffix}"); getErrorString();',
                  f'buildModelFMU(ThermalPlant, version="2.0", fmuType="me", fileNamePrefix="TPME{suffix}"); getErrorString();']
        mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        om.omc_run(omc, mos, folder)
    subprocess.run([sys.executable, str(ROOT / 'src/C/thermal-fmu/build.py'), str(folder / 'ThermalNative.fmu')], check=True, capture_output=True)
    paths = {'omc_cs': folder / 'TPCS.fmu', 'omc_me': folder / 'TPME.fmu', 'omc_cs_exp': folder / 'TPCSx.fmu', 'omc_me_exp': folder / 'TPMEx.fmu',
             'c_cs': folder / 'ThermalNative.fmu'}
    for key, p in paths.items():
        if not p.is_file():
            raise SystemExit(f'FMU not built: {key}')
    return paths


# ---- 宣言を読む ------------------------------------------------------------------------------------------------

def read_xml(path):
    with zipfile.ZipFile(path) as z:
        return ElementTree.fromstring(z.read('modelDescription.xml'))


def part_declarations(paths):
    flag_rows, par_rows = [], []
    for key, path in paths.items():
        root = read_xml(path)
        iface = root.find('CoSimulation') if root.find('CoSimulation') is not None else root.find('ModelExchange')
        for k in FLAG_KEYS:
            if k in ('canHandleVariableCommunicationStepSize', 'canInterpolateInputs', 'maxOutputDerivativeOrder', 'canRunAsynchronuously') and iface.tag != 'CoSimulation':
                continue
            if k == 'completedIntegratorStepNotNeeded' and iface.tag != 'ModelExchange':
                continue
            flag_rows.append({'fmu': LABELS[key], 'flag': k, 'value': iface.get(k) if iface.get(k) is not None else '（なし）'})
        for v in root.find('ModelVariables'):
            if v.get('name') in ('C', 'G', 'T0', 'Q', 'TEnv', 'T'):
                par_rows.append({'fmu': LABELS[key], 'name': v.get('name'), 'causality': v.get('causality') or '（なし）',
                                 'variability': v.get('variability') or '（なし）', 'initial': v.get('initial') or '（なし）'})
    write_csv('capability_flags.csv', flag_rows)
    write_csv('parameters.csv', par_rows)


# ---- FMPy の薄い包み -------------------------------------------------------------------------------------------

class Fmu:
    """FMU を 1 つ展開し、CS のインスタンスを何度でも作る。"""

    def __init__(self, path):
        from fmpy import extract, read_model_description
        self.md = read_model_description(str(path))
        self.dir = extract(str(path))
        self.vr = {v.name: v.valueReference for v in self.md.modelVariables}
        self.path = str(path)

    def slave(self, name='i', logging=False):
        from fmpy.fmi2 import FMU2Slave
        f = FMU2Slave(guid=self.md.guid, unzipDirectory=self.dir, modelIdentifier=self.md.coSimulation.modelIdentifier, instanceName=name)
        f.instantiate(loggingOn=logging)
        return f

    def model(self, name='i', logging=False):
        from fmpy.fmi2 import FMU2Model
        f = FMU2Model(guid=self.md.guid, unzipDirectory=self.dir, modelIdentifier=self.md.modelExchange.modelIdentifier, instanceName=name)
        f.instantiate(loggingOn=logging)
        return f

    def start(self, f, g=None, run_init=True):
        """setupExperiment → （G を設定）→ enterInitializationMode → exitInitializationMode。入力 Q と TEnv も設定する。"""
        f.setupExperiment(startTime=0.0)
        if g is not None:
            f.setReal([self.vr['G']], [g])
        if run_init:
            f.enterInitializationMode()
            f.exitInitializationMode()

    def inputs(self, f, q=Q0):
        f.setReal([self.vr['Q'], self.vr['TEnv']], [q, T_ENV])

    def run(self, f, steps, first=0, q=Q0):
        for k in range(first, first + steps):
            self.inputs(f, q)
            f.doStep(STEP * k, STEP)
        return f.getReal([self.vr['T']])[0]


def attempt(fn):
    """FMI の呼び出しを 1 回試し、('ok', 戻り値) か ('error N', None) を返す。"""
    from fmpy.fmi1 import FMICallException
    try:
        return 'ok', fn()
    except FMICallException as e:
        return f'error {e.status}', None


def quiet(fn):
    """FMU のログを標準出力へ流す呼び出しを、出力ごと捕まえる。"""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        status, value = attempt(fn)
    return status, value, buf.getvalue()


# ---- パラメータを変えられる時点 ---------------------------------------------------------------------------------

def part_parameter_timing(fmus):
    rows = []
    for key in ('omc_cs', 'c_cs'):
        fmu = fmus[key]
        ref = {g: _run_fresh(fmu, g, 10) for g in (G0, 20.0)}
        for when in ('instantiated', 'init', 'after_exit_init', 'after_3_steps'):
            f = fmu.slave()
            fmu.start(f, run_init=False)
            if when in ('init', 'after_exit_init', 'after_3_steps'):
                f.enterInitializationMode()
            if when in ('after_exit_init', 'after_3_steps'):
                f.exitInitializationMode()
            first = 0
            if when == 'after_3_steps':
                fmu.run(f, 3)
                first = 3
            status, _ = attempt(lambda: f.setReal([fmu.vr['G']], [20.0]))
            if when == 'instantiated':
                f.enterInitializationMode()
            if when in ('instantiated', 'init'):
                f.exitInitializationMode()
            t_end = fmu.run(f, 10 - first, first=first)
            if status != 'ok':
                effect = 'ignored (value kept)'
            elif abs(t_end - ref[20.0]) < 1e-9:
                effect = 'G=20 used from the start'
            elif abs(t_end - ref[G0]) < 1e-9:
                effect = 'ignored (value kept)'
            elif key == 'omc_cs' and when == 'after_3_steps' and abs(t_end - euler_run(G0, 10, switch=(3, 20.0))) < 1e-9:
                effect = 'G=20 used from the next step'
            else:
                effect = 'other'
            rows.append({'fmu': LABELS[key], 'when': when, 'status': status, 'effect': effect})
            f.terminate()
            f.freeInstance()
    write_csv('parameter_timing.csv', rows)


def _run_fresh(fmu, g, steps):
    f = fmu.slave()
    fmu.start(f, g=g)
    t = fmu.run(f, steps)
    f.terminate()
    f.freeInstance()
    return t


# ---- 状態・方向微分の呼び出し ----------------------------------------------------------------------------------

def declared(path, key):
    root = read_xml(path)
    iface = root.find('CoSimulation') if root.find('CoSimulation') is not None else root.find('ModelExchange')
    return iface.get(key) if iface.get(key) is not None else '（なし）'


def part_calls(fmus, paths):
    rows = []
    for key in ('c_cs', 'omc_cs', 'omc_cs_exp', 'omc_me', 'omc_me_exp'):
        fmu = fmus[key]
        is_cs = key.endswith('cs') or key.endswith('cs_exp')
        f = fmu.slave(logging=True) if is_cs else fmu.model(logging=True)
        if key != 'c_cs':
            attempt(lambda: f.setDebugLogging(True, ['logStatusError']))
        fmu.start(f)
        if is_cs:
            fmu.run(f, 10)
        else:
            f.newDiscreteStates()   # exitInitializationMode のあとのイベントモードのまま、状態を取る
        status, _, log = quiet(lambda: f.getDirectionalDerivative([fmu.vr['T']], [fmu.vr['Q']], [1.0]))
        detail = 'log: ' + log.strip().replace('\n', ' / ') if log.strip() else ''
        rows.append({'fmu': LABELS[key], 'call': 'fmi2GetDirectionalDerivative', 'declared': declared(paths[key], 'providesDirectionalDerivative'),
                     'status': status, 'detail': detail})
        status, state = attempt(lambda: f.getFMUState())
        rows.append({'fmu': LABELS[key], 'call': 'fmi2GetFMUstate', 'declared': declared(paths[key], 'canGetAndSetFMUstate'), 'status': status, 'detail': ''})
        if status == 'ok':
            before = f.getReal([fmu.vr['C'], fmu.vr['G']])
            status2, _ = attempt(lambda: f.setFMUState(state))
            after = f.getReal([fmu.vr['C'], fmu.vr['G']])
            kept = all(abs(a - b) < 1e-9 for a, b in zip(before, after))
            detail = 'C and G read back unchanged' if kept else 'C and G read back below 1e-300 after the restore'
            if is_cs:
                step_status, _ = attempt(lambda: f.doStep(STEP * 10, STEP))
                detail += f'; the next fmi2DoStep: {step_status}'
            rows.append({'fmu': LABELS[key], 'call': 'fmi2SetFMUstate', 'declared': declared(paths[key], 'canGetAndSetFMUstate'), 'status': status2, 'detail': detail})
            attempt(lambda: f.freeFMUState(state))
    write_csv('fmi_calls.csv', rows)


# ---- 掃引の手順 ------------------------------------------------------------------------------------------------

def _worker(args):
    """別プロセスで 1 点を、点ごとに新しいインスタンスで動かす（掃引の並列）。"""
    path, g = args
    fmu = Fmu(path)
    t = _run_fresh(fmu, g, 60)
    shutil.rmtree(fmu.dir, ignore_errors=True)
    return t


def part_sweep(fmus, paths):
    results, checks = [], []
    for key in ('omc_cs', 'c_cs'):
        fmu = fmus[key]
        label = LABELS[key]
        vals = {}
        times = {}
        # a. 点ごとに新しいインスタンス
        t0 = time.perf_counter()
        vals['new instance per point'] = [_run_fresh(fmu, g, 60) for g in G_SWEEP]
        times['new instance per point'] = (time.perf_counter() - t0) / len(G_SWEEP)
        # b. 1 つのインスタンスを fmi2Reset して使い回す
        f = fmu.slave()
        out = []
        t0 = time.perf_counter()
        for g in G_SWEEP:
            fmu.start(f, g=g)
            out.append(fmu.run(f, 60))
            f.reset()
        times['fmi2Reset on one instance'] = (time.perf_counter() - t0) / len(G_SWEEP)
        vals['fmi2Reset on one instance'] = out
        f.freeInstance()
        # c. FMPy の simulate_fmu（点ごとに FMU を展開し直す）
        from fmpy import simulate_fmu
        out = []
        t0 = time.perf_counter()
        for g in G_SWEEP:
            r = simulate_fmu(fmu.path, stop_time=600.0, output_interval=STEP, start_values={'G': g, 'Q': Q0, 'TEnv': T_ENV}, output=['T'])
            out.append(float(r['T'][-1]))
        times['simulate_fmu(start_values)'] = (time.perf_counter() - t0) / len(G_SWEEP)
        vals['simulate_fmu(start_values)'] = out
        # d. 3 つの別プロセス
        ctx = multiprocessing.get_context('spawn')
        t0 = time.perf_counter()
        with concurrent.futures.ProcessPoolExecutor(max_workers=3, mp_context=ctx) as pool:
            vals['3 worker processes'] = list(pool.map(_worker, [(fmu.path, g) for g in G_SWEEP]))
        times['3 worker processes'] = (time.perf_counter() - t0) / len(G_SWEEP)
        # e. 同じプロセスで 2 つのインスタンスを交互に進める
        a, b = fmu.slave('a'), fmu.slave('b')
        fmu.start(a, g=G_SWEEP[1])
        fmu.start(b, g=G_SWEEP[3])
        for k in range(60):
            fmu.inputs(a)
            a.doStep(STEP * k, STEP)
            fmu.inputs(b)
            b.doStep(STEP * k, STEP)
        two = [a.getReal([fmu.vr['T']])[0], b.getReal([fmu.vr['T']])[0]]
        a.freeInstance()
        b.freeInstance()
        for proc, v in vals.items():
            for g, t in zip(G_SWEEP, v):
                results.append({'fmu': label, 'procedure': proc, 'g_w_per_k': f'{g:g}', 't600_k': f'{t:.12g}', 'analytic_t600_k': f'{analytic_t(600.0, g):.12g}'})
            ref = vals['new instance per point']
            diff = max(abs(x - y) for x, y in zip(v, ref))
            checks.append({'fmu': label, 'procedure': proc, 'points': len(G_SWEEP), 'agrees_with_new_instance': 'yes' if diff < 1e-9 else 'no', 'max_abs_diff_k': f'{diff:.3g}'})
        ref = vals['new instance per point']
        diff = max(abs(two[0] - ref[1]), abs(two[1] - ref[3]))
        checks.append({'fmu': label, 'procedure': 'two instances stepped alternately (G = 10 and 40)', 'points': 2,
                       'agrees_with_new_instance': 'yes' if diff < 1e-9 else 'no', 'max_abs_diff_k': f'{diff:.3g}'})
        print(f'time per point {label}: ' + ', '.join(f'{k} {1e3 * v:.2f} ms' for k, v in times.items()))
    write_csv('sweep_results.csv', results)
    write_csv('sweep_check.csv', checks)


# ---- MPC の予測のやり直し ---------------------------------------------------------------------------------------

def part_mpc(fmus):
    rows = []
    best = lambda ends: CANDIDATES[min(range(len(ends)), key=lambda i: abs(ends[i] - T_TARGET))]

    def replay(fmu):
        """候補ごとに新しいインスタンスで、履歴を最初から流し直してから予測区間を進める。"""
        calls, ends = 0, []
        for q in CANDIDATES:
            f = fmu.slave()
            fmu.start(f)
            fmu.run(f, HISTORY)
            fmu.run(f, HORIZON, first=HISTORY, q=q)
            calls += HISTORY + HORIZON
            ends.append(f.getReal([fmu.vr['T']])[0])
            f.terminate()
            f.freeInstance()
        return calls, ends

    calls, ends_replay = replay(fmus['omc_cs'])
    rows.append({'strategy': 'replay the history for every candidate', 'fmu': LABELS['omc_cs'], 'candidates': len(CANDIDATES), 'history_steps': HISTORY,
                 'horizon_steps': HORIZON, 'dostep_calls': calls, 'end_temperatures_k': ';'.join(f'{e:.9g}' for e in ends_replay), 'best_q_w': f'{best(ends_replay):g}',
                 'agrees_with_replay': 'yes'})
    calls, ends = replay(fmus['c_cs'])
    rows.append({'strategy': 'replay the history for every candidate', 'fmu': LABELS['c_cs'], 'candidates': len(CANDIDATES), 'history_steps': HISTORY,
                 'horizon_steps': HORIZON, 'dostep_calls': calls, 'end_temperatures_k': ';'.join(f'{e:.9g}' for e in ends), 'best_q_w': f'{best(ends):g}',
                 'agrees_with_replay': 'not compared (exponential update, not Euler)'})
    # 状態を 1 回取り、候補ごとに戻す（omc の -d=fmuExperimental の FMU）。戻したあとは C・G・T0 を入れ直す必要があった
    fmu = fmus['omc_cs_exp']
    for workaround in (False, True):
        f = fmu.slave()
        fmu.start(f)
        fmu.run(f, HISTORY)
        state = f.getFMUState()
        calls, ends, failed = HISTORY, [], 0
        for q in CANDIDATES:
            f.setFMUState(state)
            if workaround:
                f.setReal([fmu.vr['C'], fmu.vr['G'], fmu.vr['T0']], [C, G0, T0])
            status, t = attempt(lambda: fmu.run(f, HORIZON, first=HISTORY, q=q))
            calls += HORIZON
            if status == 'ok':
                ends.append(t)
            else:
                failed += 1
                ends.append(float('nan'))
                break
        name = 'restore the state once, set it for every candidate' + (' and set C, G, T0 again' if workaround else '')
        agree = 'yes' if len(ends) == len(CANDIDATES) and max(abs(a - b) for a, b in zip(ends, ends_replay)) < 1e-9 else 'no'
        rows.append({'strategy': name, 'fmu': LABELS['omc_cs_exp'], 'candidates': len(CANDIDATES), 'history_steps': HISTORY, 'horizon_steps': HORIZON,
                     'dostep_calls': calls, 'end_temperatures_k': ';'.join(f'{e:.9g}' for e in ends),
                     'best_q_w': '' if failed else f'{best(ends):g}', 'agrees_with_replay': agree if not failed else 'no (fmi2DoStep failed at the second candidate)'})
        try:
            f.freeFMUState(state)
        except Exception:  # noqa: BLE001  壊れたインスタンスの後始末。結果には関係しない
            pass
        f.freeInstance()
    write_csv('mpc_replay.csv', rows)


# ---- 差分による感度（FMU の再実行） ------------------------------------------------------------------------------

def part_sensitivity(fmus):
    fmu = fmus['c_cs']
    rows = []
    exact = analytic_dt_dg(100.0, G0)
    for h in H_REL:
        up, dn = _run_fresh(fmu, G0 * (1 + h), 10), _run_fresh(fmu, G0 * (1 - h), 10)
        fd = (up - dn) / (2 * h * G0)
        rows.append({'fmu': LABELS['c_cs'], 'relative_step': f'{h:g}', 'fd_dT_dG': f'{fd:.9g}', 'analytic_dT_dG': f'{exact:.9g}',
                     'rel_error': f'{abs(fd - exact) / abs(exact):.3e}', 'fmu_runs': 2})
    write_csv('sensitivity_fd.csv', rows)


def main():
    omc = shutil.which('omc')
    if omc is None:
        print('omc not found', file=sys.stderr)
        return 1
    try:
        import fmpy
        import numpy as np
    except ImportError:
        print('FMPy (requirements-fmi.txt) is not installed', file=sys.stderr)
        return 1
    if shutil.which('cc') is None:
        print('cc not found (needed for the C thermal FMU)', file=sys.stderr)
        return 1
    version = subprocess.run([omc, '--version'], capture_output=True, text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        paths = export_all(omc, tmp)
        part_declarations(paths)
        fmus = {k: Fmu(p) for k, p in paths.items() if k in ('omc_cs', 'omc_cs_exp', 'c_cs', 'omc_me', 'omc_me_exp')}
        part_parameter_timing(fmus)
        part_calls(fmus, paths)
        part_sweep(fmus, paths)
        part_mpc(fmus)
        part_sensitivity(fmus)
        for fmu in fmus.values():
            shutil.rmtree(fmu.dir, ignore_errors=True)
    prov = {'omc': version, 'fmpy': fmpy.__version__, 'numpy': np.__version__, 'python': sys.version.split()[0], 'date': datetime.date.today().isoformat(),
            'command': '<python with FMPy> src/Modelica/optimization-experiments/refresh_optimization_fmi.py',
            'models': {'ThermalPlant': 'src/Modelica/ThermalPlant/ThermalPlant.mo (C*der(T) = G*(TEnv - T) + Q, exported as FMI 2.0 CS and ME, with and without -d=fmuExperimental)',
                       'ThermalNative': 'src/C/thermal-fmu (FMI 2.0 CS, exponential update, C and G fixed)'},
            'setup': {'C': C, 'G': G0, 'TEnv': T_ENV, 'Q': Q0, 'communication step s': STEP, 'sweep G': list(G_SWEEP)},
            'timing': 'wall times are printed, not stored'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'wrote data/optimization-fmi ({version}, FMPy {fmpy.__version__})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
