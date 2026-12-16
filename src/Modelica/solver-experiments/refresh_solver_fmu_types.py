#!/usr/bin/env python3
"""手元の omc で Model Exchange（ME）の FMU を書き出し、FMPy の 2 つの積分器（CVode・Euler）で解いた結果の表を data/solver-fmu-types/ に書き直す（S135、L3-6）。

使い方（リポジトリ直下。FMPy 0.3.26 と numpy の入った Python で）: <python> src/Modelica/solver-experiments/refresh_solver_fmu_types.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_solver_fmu_types.py）は書いた CSV から作り、omc も FMPy も要らない
- FMU は一時フォルダに書き出し、コミットしない。書くのは data/solver-fmu-types/ の CSV と provenance.json だけ
- 書き出しの手順と、厳密解との差の測り方は refresh_solver_om.py（S131、Co-Simulation の FMU）と同じ。CS の数字は data/solver-om/ にあり、ここでは書き換えない
- 実行時間は CSV に入れない
"""
import csv
import datetime
import json
import math
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Modelica/solver-experiments'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import fig_room_control as room  # noqa: E402
import refresh_solver_om as om  # noqa: E402

OUT = ROOT / 'data/solver-fmu-types'
STEPS = (30.0, 10.0, 3.0, 1.0, 0.3, 0.1)
TOLS = (1e-3, 1e-4, 1e-5, 1e-6, 1e-8, 1e-10)
ROOM_STEPS = (60.0, 10.0, 1.0)

COLUMNS = {
    'me_error.csv': ('solver', 'setting', 'output_interval_s', 'step_size_s', 'relative_tolerance', 'rows', 'max_error_K'),
    'me_events.csv': ('model', 'solver', 'output_interval_s', 'relative_tolerance', 'rows', 'event_time_error_s', 'velocity_after_error', 'switches', 'exact_switches', 'max_switch_time_error_s'),
    'me_description.csv': ('fmu', 'key', 'value'),
    'omc_export.csv': ('request', 'result', 'note'),
    'fmpy_solvers.csv': ('item', 'value'),
}


def write_csv(name, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLUMNS[name])
        w.writerows([r.get(c, '') for c in COLUMNS[name]] for r in rows)


def export(omc, tmp):
    """ThermalPlant と RoomControl を ME の FMU（FMI 2.0）に書き出す。FMI 3.0 と me_cs の書き出しも試し、結果を返す。"""
    folder = Path(tmp) / 'fmu'
    folder.mkdir()
    mos = folder / 'me.mos'
    mos.write_text('\n'.join([
        f'loadFile("{ROOT / "src/Modelica/ThermalPlant/ThermalPlant.mo"}"); getErrorString();',
        f'loadFile("{ROOT / "src/Modelica/ModelicaLearningJP/package.mo"}"); getErrorString();',
        f'cd("{folder}");',
        'buildModelFMU(ThermalPlant, version="2.0", fmuType="me", fileNamePrefix="ThermalPlantME"); getErrorString();',
        'buildModelFMU(ModelicaLearningJP.RoomControl, version="2.0", fmuType="me", fileNamePrefix="RoomControlME"); getErrorString();',
        f'loadFile("{ROOT / "src/Modelica/solver-experiments/RumocaExperiments.mo"}"); getErrorString();',
        'buildModelFMU(RumocaExperiments.Ball, version="2.0", fmuType="me", fileNamePrefix="BallME"); getErrorString();',
        'buildModelFMU(ThermalPlant, version="2.0", fmuType="me_cs", fileNamePrefix="ThermalPlantMECS"); getErrorString();',
        'buildModelFMU(ThermalPlant, version="3.0", fmuType="me", fileNamePrefix="ThermalPlantME3"); getErrorString();']) + '\n', encoding='utf-8')
    log = om.omc_run(omc, mos, folder)
    rows = []
    for request, name in (('version 2.0, fmuType me', 'ThermalPlantME'), ('version 2.0, fmuType me (RoomControl)', 'RoomControlME'),
                          ('version 2.0, fmuType me_cs', 'ThermalPlantMECS'), ('version 3.0, fmuType me', 'ThermalPlantME3')):
        made = (folder / f'{name}.fmu').is_file()
        note = ''
        if not made:
            line = next((l for l in log.splitlines() if 'Unknown FMU version' in l), '')
            note = line.replace('Error: ', '').strip()
        rows.append({'request': request, 'result': 'exported' if made else 'not exported', 'note': note})
    for name in ('ThermalPlantME', 'RoomControlME', 'BallME'):
        if not (folder / f'{name}.fmu').is_file():
            raise SystemExit(f'ME FMU build failed: {name}\n{log[-2000:]}')
    write_csv('omc_export.csv', rows)
    return folder


def describe(path, name):
    rows = []
    with zipfile.ZipFile(path) as z:
        root = ElementTree.fromstring(z.read('modelDescription.xml'))
    rows.append((name, 'fmiVersion', root.get('fmiVersion')))
    rows.append((name, 'numberOfEventIndicators', root.get('numberOfEventIndicators')))
    rows.append((name, 'continuousStates', str(len(root.findall('.//Derivatives/Unknown')))))
    me = root.find('ModelExchange')
    for k, v in (me.attrib.items() if me is not None else []):
        if k != 'modelIdentifier':
            rows.append((name, f'ModelExchange.{k}', v))
    cs = root.find('CoSimulation')
    rows.append((name, 'has CoSimulation element', 'yes' if cs is not None else 'no'))
    exp = root.find('DefaultExperiment')
    if exp is not None:
        for k, v in exp.attrib.items():
            rows.append((name, f'DefaultExperiment.{k}', v))
    return rows


def thermal(simulate_fmu, np, path, solver, interval, step=None, tol=None):
    """ThermalPlant の ME の FMU を FMPy で 600 s 動かし、解析解との最大差と行数を返す。"""
    c, g, t_env, q, t0 = om.FMU_CASE
    t_eq = t_env + q / g
    inputs = np.array([(0.0, t_env, q), (600.0, t_env, q)], dtype=[('time', float), ('TEnv', float), ('Q', float)])
    kw = {}
    if step is not None:
        kw['step_size'] = step
    if tol is not None:
        kw['relative_tolerance'] = tol
    r = simulate_fmu(str(path), stop_time=600, solver=solver, output_interval=interval, input=inputs, output=['T'], **kw)
    err = max(abs(T - (t_eq + (t0 - t_eq) * math.exp(-t * g / c))) for t, T in zip(r['time'], r['T']))
    return float(err), len(r['time'])


def part_error(simulate_fmu, np, fmu):
    rows = []

    def add(solver, setting, interval, step=None, tol=None):
        err, n = thermal(simulate_fmu, np, fmu, solver, interval, step, tol)
        rows.append({'solver': solver, 'setting': setting, 'output_interval_s': f'{interval:g}', 'step_size_s': '' if step is None else f'{step:g}',
                     'relative_tolerance': '' if tol is None else f'{tol:g}', 'rows': n, 'max_error_K': f'{err:.4g}'})

    for s in STEPS:
        add('Euler', 'step_size = output_interval', s, step=s)
    for s in STEPS:
        add('CVode', 'output_interval only (FMU DefaultExperiment tolerance)', s)
    for tol in TOLS:
        add('CVode', 'relative_tolerance', 10.0, tol=tol)
    for tol in (1e-3, 1e-10):
        add('Euler', 'relative_tolerance with Euler', 10.0, step=10.0, tol=tol)
    for step in (1.0, 0.1):
        add('Euler', 'step_size smaller than output_interval', 10.0, step=step)
    write_csv('me_error.csv', rows)


def part_events(simulate_fmu, np, folder):
    """イベントのある ME の FMU を、CVode と Euler で解く。Ball は最初の衝突（厳密解あり）、RoomControl は when による切替（厳密解で 127 回）。"""
    rows = []
    g, v0, x0, e = 9.81, 1.0, 10.0, 0.8
    t_hit = (v0 + math.sqrt(v0 * v0 + 2 * g * x0)) / g
    v_after = e * (g * t_hit - v0)
    for solver, interval, tol in (('CVode', 0.1, None), ('CVode', 0.01, None), ('CVode', 0.1, 1e-8), ('Euler', 0.1, None), ('Euler', 0.01, None), ('Euler', 0.001, None)):
        kw = {'step_size': interval} if solver == 'Euler' else {}
        if tol:
            kw['relative_tolerance'] = tol
        r = simulate_fmu(str(folder / 'BallME.fmu'), stop_time=3.5, solver=solver, output_interval=interval, output=['x', 'v'], record_events=True, **kw)
        t, v = r['time'], r['v']
        k = next(i for i in range(1, len(t)) if v[i] > 0 and t[i] > 1.0)   # 衝突の直後の行（イベントの行）
        rows.append({'model': 'Ball', 'solver': solver, 'output_interval_s': f'{interval:g}', 'relative_tolerance': '' if tol is None else f'{tol:g}', 'rows': len(t),
                     'event_time_error_s': f'{abs(float(t[k]) - t_hit):.4g}', 'velocity_after_error': f'{abs(float(v[k]) - v_after):.4g}'})
    exact = [seg[2] for seg in room.segments()[:-1]]
    for solver, interval, tol in (('CVode', 60.0, None), ('CVode', 60.0, 1e-8), ('CVode', 5.0, None), ('Euler', 10.0, None), ('Euler', 1.0, None)):
        kw = {'step_size': interval} if solver == 'Euler' else {}
        if tol:
            kw['relative_tolerance'] = tol
        r = simulate_fmu(str(folder / 'RoomControlME.fmu'), stop_time=86400, solver=solver, output_interval=interval, output=['T', 'heater'], record_events=True, **kw)
        times, heater = r['time'], r['heater']
        found = [float(b) for b, a, c in zip(times[1:], heater, heater[1:]) if a != c]
        err = max((abs(a - b) for a, b in zip(found, exact)), default=0.0) if len(found) == len(exact) else None
        rows.append({'model': 'RoomControl', 'solver': solver, 'output_interval_s': f'{interval:g}', 'relative_tolerance': '' if tol is None else f'{tol:g}', 'rows': len(times),
                     'switches': len(found), 'exact_switches': len(exact), 'max_switch_time_error_s': '' if err is None else f'{err:.4g}'})
        print(f'events RoomControl {solver} {interval} {tol}: switches={len(found)}')
    write_csv('me_events.csv', rows)


def part_fmpy(fmpy):
    import inspect
    sig = inspect.signature(fmpy.simulate_fmu).parameters
    rows = [{'item': 'simulate_fmu solver default', 'value': str(sig['solver'].default)},
            {'item': 'simulate_fmu relative_tolerance default', 'value': str(sig['relative_tolerance'].default)},
            {'item': 'simulate_fmu step_size default', 'value': str(sig['step_size'].default)},
            {'item': 'simulate_fmu use_event_mode default (Co-Simulation)', 'value': str(sig['use_event_mode'].default)},
            {'item': 'simulate_fmu early_return_allowed default (Co-Simulation)', 'value': str(sig['early_return_allowed'].default)},
            {'item': 'simulate_fmu set_input_derivatives default (Co-Simulation)', 'value': str(sig['set_input_derivatives'].default)}]
    sd = Path(fmpy.__file__).parent / 'sundials' / 'x86_64-linux'
    rows.append({'item': 'SUNDIALS libraries inside the Linux wheel', 'value': ' '.join(sorted(p.name for p in sd.iterdir()))})
    try:
        from ctypes import byref, c_int, create_string_buffer
        from fmpy.sundials.sundials_version import SUNDIALSGetVersionNumber
        major, minor, patch, label = c_int(), c_int(), c_int(), create_string_buffer(32)
        SUNDIALSGetVersionNumber(byref(major), byref(minor), byref(patch), label, 32)
        rows.append({'item': 'SUNDIALS version reported by the library', 'value': f'{major.value}.{minor.value}.{patch.value}'})
    except Exception as exc:  # 版の問い合わせが無い・失敗したときは、その事実を残す
        rows.append({'item': 'SUNDIALS version reported by the library', 'value': f'not available ({type(exc).__name__})'})
    write_csv('fmpy_solvers.csv', rows)


def main():
    omc = shutil.which('omc')
    if omc is None:
        print('omc not found', file=sys.stderr)
        return 1
    try:
        import numpy as np
        import fmpy
        from fmpy import simulate_fmu
    except ImportError:
        print('FMPy (requirements-fmi.txt) is not installed', file=sys.stderr)
        return 1
    version = subprocess.run([omc, '--version'], capture_output=True, text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = export(omc, tmp)
        part_error(simulate_fmu, np, folder / 'ThermalPlantME.fmu')
        part_events(simulate_fmu, np, folder)
        desc = describe(folder / 'ThermalPlantME.fmu', 'ThermalPlantME') + describe(folder / 'RoomControlME.fmu', 'RoomControlME')
        if (folder / 'ThermalPlantMECS.fmu').is_file():
            desc += describe(folder / 'ThermalPlantMECS.fmu', 'ThermalPlantMECS')
        write_csv('me_description.csv', [dict(zip(('fmu', 'key', 'value'), d)) for d in desc])
    part_fmpy(fmpy)
    prov = {'omc': version, 'fmpy': fmpy.__version__, 'numpy': np.__version__, 'date': datetime.date.today().isoformat(),
            'command': '<python with FMPy> src/Modelica/solver-experiments/refresh_solver_fmu_types.py',
            'models': {'ThermalPlant': 'src/Modelica/ThermalPlant/ThermalPlant.mo (C*der(T) = G*(TEnv - T) + Q, 600 s, analytic solution)',
                       'RoomControl': 'ModelicaLearningJP.RoomControl (86400 s, 127 switches in the exact solution)'},
            'timing': 'wall times are not stored'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'wrote data/solver-fmu-types ({version}, FMPy {fmpy.__version__})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
