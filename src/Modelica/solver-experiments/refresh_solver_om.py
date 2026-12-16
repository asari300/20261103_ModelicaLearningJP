#!/usr/bin/env python3
"""手元の omc でソルバーの旗を切り替えて実行し、結果の表を data/solver-om/ に書き直す（S131、L3-1 と L3-5）。

使い方（リポジトリ直下）: python3 src/Modelica/solver-experiments/refresh_solver_om.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_solver_om.py）は書いた CSV から作り、omc を要らない
- モデルを omc で 1 回ずつ buildModel し、できた実行体を旗を変えて何度も動かす（simulate が内部でする手順と同じ）
- 作業用のビルド物と FMU は一時フォルダに置き、コミットしない。書くのは data/solver-om/ の CSV と provenance.json だけ
- 実行時間は回ごとに変わるので CSV に入れない。歩数・評価回数・誤差は決まった値で、CSV に入れる
- FMU の部分は FMPy（requirements-fmi.txt）が要る。入っていなければその部分は飛ばし、既存の FMU の CSV は書き換えない
"""
import csv
import datetime
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import fig_room_control as room  # noqa: E402

OUT = ROOT / 'data/solver-om'
MSL = '4.1.0'
STOP = {'RC': 5.0, 'Stiff2': 5.0, 'RoomControl': 86400.0}
FULL = {'RC': 'ModelicaLearningJP.RC', 'Stiff2': 'SolverExperiments.Stiff2', 'RoomControl': 'ModelicaLearningJP.RoomControl'}
METHODS = ('dassl', 'ida', 'cvode', 'gbode', 'euler', 'rungekutta', 'symSolver', 'symSolverSsc', 'qss', 'optimization', 'auto')
TOLERANCES = ('1e-3', '1e-4', '1e-5', '1e-6', '1e-7', '1e-8', '1e-9', '1e-10')
TOL_METHODS = ('dassl', 'ida', 'cvode', 'gbode')
INTERVALS = (50, 500, 5000)
FMU_STEPS = (30.0, 10.0, 3.0, 1.0, 0.3, 0.1)       # 通信刻み [s]
FMU_CASE = (1000.0, 10.0, 293.15, 500.0, 293.15)  # C, G, TEnv, Q, T0（verify_results.FMU_CASE と同じ）
TIMEOUT = 600

METHOD_COLUMNS = ('model', 'method', 'build', 'completed', 'rows', 'last_time_s', 'steps', 'f_calls', 'jac_calls',
                  'error_test_failures', 'convergence_failures', 'state_events', 'switches', 'max_error', 'note')
TOLERANCE_COLUMNS = ('model', 'method', 'tolerance', 'steps', 'f_calls', 'jac_calls', 'max_error')
INTERVAL_COLUMNS = ('model', 'method', 'intervals', 'steps', 'f_calls', 'max_error')
FLAG_COLUMNS = ('model', 'method', 'build', 'flags', 'accepted', 'completed', 'steps', 'f_calls', 'jac_calls', 'max_error', 'note')


def omc_run(omc, mos, cwd):
    done = subprocess.run([omc, str(mos)], cwd=cwd, capture_output=True, text=True, timeout=1800)
    return done.stdout + done.stderr


def build_mos(folder, models, options=()):
    lines = [f'setCommandLineOptions("{o}"); getErrorString();' for o in options]
    lines += [f'loadModel(Modelica, {{"{MSL}"}}); getErrorString();',
              f'loadFile("{ROOT / "src/Modelica/ModelicaLearningJP/package.mo"}"); getErrorString();',
              f'loadFile("{ROOT / "src/Modelica/solver-experiments/SolverExperiments.mo"}"); getErrorString();',
              f'cd("{folder}");']
    lines += [f'buildModel({FULL[m]}, stopTime={STOP[m]:g}, outputFormat="csv"); getErrorString();' for m in models]
    return '\n'.join(lines) + '\n'


def build_models(omc, tmp):
    """(ビルド名, モデル, 追加の omc の旗) ごとに buildModel して、実行体のフォルダを返す。"""
    plan = {'default': (('RC', 'Stiff2', 'RoomControl'), ()),
            'impEuler': (('RC', 'Stiff2'), ('--symSolver=impEuler',)),
            'expEuler': (('RC',), ('--symSolver=expEuler',)),
            'symjac': (('Stiff2',), ('--generateDynamicJacobian=symbolic',))}
    folders = {}
    for name, (models, options) in plan.items():
        folder = Path(tmp) / name
        folder.mkdir()
        mos = folder / 'build.mos'
        mos.write_text(build_mos(folder, models, options), encoding='utf-8')
        log = omc_run(omc, mos, folder)
        for m in models:
            if not (folder / FULL[m]).is_file():
                raise SystemExit(f'build failed: {name} {m}\n{log[-2000:]}')
        folders[name] = folder
    return folders


def exact_error(model, rows):
    """出力の行ごとの厳密解との差の最大。値が有限でなければ inf。厳密解の時刻の範囲（StopTime まで）だけを見る。"""
    stop = STOP[model]
    worst = 0.0
    segs = room.segments() if model == 'RoomControl' else None
    for r in rows:
        t = float(r['time'])
        if t > stop + 1e-9:
            continue
        if model == 'RC':
            diffs = [float(r['v']) - (1 - math.exp(-t))]
        elif model == 'Stiff2':
            diffs = [float(r['a']) - math.exp(-t),
                     float(r['b']) - 1000 / 999 * (math.exp(-t) - math.exp(-1000 * t))]
        else:
            diffs = [float(r['T']) - room.at(segs, min(t, stop))[0]]
        if not all(math.isfinite(d) for d in diffs):
            return math.inf
        worst = max(worst, max(abs(d) for d in diffs))
    return worst


def stat(log, pattern):
    m = re.search(pattern, log)
    return int(m.group(1)) if m else ''


def run_exe(folder, model, flags, tag, init_xml=None):
    """実行体を旗つきで 1 回動かす。(統計と結果の辞書, ログ) を返す。"""
    exe = folder / FULL[model]
    result = folder / f'{tag}.csv'
    result.unlink(missing_ok=True)
    cmd = [str(exe), *flags, '-lv=LOG_SOLVER,LOG_STATS' if any(f.startswith('-cvode') for f in flags) else '-lv=LOG_STATS', f'-r={result}', '-outputFormat=csv']
    if init_xml:
        cmd.append(f'-f={init_xml}')
    done = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, timeout=TIMEOUT)
    log = done.stdout + done.stderr
    rows = []
    if result.is_file():
        with result.open(newline='') as f:
            rows = list(csv.DictReader(f))
    info = {'completed': 'yes' if 'The simulation finished successfully' in log else 'no',
            'rows': len(rows),
            'last_time_s': f'{float(rows[-1]["time"]):.10g}' if rows else '',
            'steps': stat(log, r'(\d+) steps taken'), 'f_calls': stat(log, r'(\d+) calls of functionODE'),
            'jac_calls': stat(log, r'(\d+) evaluations of jacobian'),
            'error_test_failures': stat(log, r'(\d+) error test failures'),
            'convergence_failures': stat(log, r'(\d+) convergence test failures'),
            'state_events': stat(log, r'(\d+) state events')}
    finite = all(math.isfinite(float(v)) for r in rows for k, v in r.items() if k != 'time') if rows else True
    reached = bool(rows) and float(rows[-1]['time']) >= STOP[model] - 1e-6
    if not rows or not reached:
        info['max_error'] = ''
    else:
        err = exact_error(model, rows)
        info['max_error'] = 'inf' if not math.isfinite(err) else f'{err:.4g}'
    notes = []
    for text, label in (('is deprecated', 'deprecated'), ('unrecognized option', 'unrecognized_option'),
                        ('Integrator failed', 'integrator_failed'), ('terminated by an assert', 'assert_abort'),
                        ('under development', 'under_development'), ('Unknown value', 'unknown_flag_value'),
                        ('Switching to', 'jacobian_fallback')):
        if text in log:
            notes.append(label)
    lmm = re.search(r'CVODE linear multistep method (\w+)', log)
    if lmm:
        notes.append(f'cvode_lmm={lmm.group(1)}')   # LOG_SOLVER が印字した、実際に選ばれた方法
    if 'not recommended' in log:
        notes.append('not_recommended_combination')
    if not finite:
        notes.append('nan_in_result')
    if rows and float(rows[-1]['time']) > STOP[model] + 1e-6:
        notes.append('past_stop_time')
    info['note'] = ';'.join(notes)
    info['switches'] = sum(1 for a, b in zip(rows, rows[1:]) if a.get('heater') != b.get('heater')) if model == 'RoomControl' else ''
    return info, log


def init_with_intervals(folder, model, n):
    """_init.xml の stepSize を StopTime / n に替えた写しを作る（-override は実験の設定を受け付けない）。"""
    src = (folder / f'{FULL[model]}_init.xml').read_text(encoding='utf-8')
    new = re.sub(r'stepSize(\s*)=\s*"[^"]*"', lambda m: f'stepSize{m.group(1)}= "{STOP[model] / n:.10g}"', src)
    path = folder / f'{model}_{n}_init.xml'
    path.write_text(new, encoding='utf-8')
    return path


def write_csv(path, columns, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([r.get(c, '') for c in columns] for r in rows)


def methods_part(folders):
    rows = []
    for build, models in (('default', ('RC', 'Stiff2', 'RoomControl')), ('impEuler', ('RC', 'Stiff2')), ('expEuler', ('RC',))):
        methods = METHODS if build == 'default' else ('symSolver', 'symSolverSsc')
        for model in models:
            for method in methods:
                info, log = run_exe(folders[build], model, [f'-s={method}'], f'm_{build}_{model}_{method}')
                rows.append({'model': model, 'method': method, 'build': build, **info})
                print(f'{build} {model} {method}: completed={info["completed"]} steps={info["steps"]} err={info["max_error"]} {info["note"]}')
    write_csv(OUT / 'methods.csv', METHOD_COLUMNS, rows)
    # RoomControl の切替の回数（methods.csv の列には入れず、厳密解は 127 回）
    return {(r['model'], r['method'], r['build']): r for r in rows}


def tolerance_part(folders):
    rows = []
    for model in ('RC', 'Stiff2', 'RoomControl'):
        for method in TOL_METHODS:
            for tol in TOLERANCES:
                info, _ = run_exe(folders['default'], model, [f'-s={method}', f'-tolerance={tol}'], f'tol_{model}_{method}_{tol}')
                if info['completed'] != 'yes':
                    raise SystemExit(f'tolerance run did not complete: {model} {method} {tol}')
                rows.append({'model': model, 'method': method, 'tolerance': tol, **info})
    write_csv(OUT / 'tolerance.csv', TOLERANCE_COLUMNS, rows)


def intervals_part(folders):
    rows = []
    for model in ('RC', 'Stiff2'):
        for method in ('dassl', 'ida', 'cvode', 'gbode', 'euler', 'rungekutta'):
            for n in INTERVALS:
                xml = init_with_intervals(folders['default'], model, n)
                info, _ = run_exe(folders['default'], model, [f'-s={method}'], f'iv_{model}_{method}_{n}', init_xml=xml)
                rows.append({'model': model, 'method': method, 'intervals': n, **info})
    write_csv(OUT / 'intervals.csv', INTERVAL_COLUMNS, rows)


FLAG_CASES = (
    ('Stiff2', 'dassl', 'default', ()),
    ('Stiff2', 'dassl', 'default', ('-jacobian=coloredNumerical',)),
    ('Stiff2', 'dassl', 'default', ('-jacobian=internalNumerical',)),
    ('Stiff2', 'dassl', 'default', ('-jacobian=numerical',)),
    ('Stiff2', 'dassl', 'default', ('-jacobian=coloredSymbolical',)),
    ('Stiff2', 'dassl', 'default', ('-jacobian=symbolical',)),
    ('Stiff2', 'dassl', 'default', ('-jacobian=nonsense',)),
    ('Stiff2', 'dassl', 'symjac', ('-jacobian=coloredSymbolical',)),
    ('Stiff2', 'dassl', 'symjac', ('-jacobian=symbolical',)),
    ('Stiff2', 'cvode', 'default', ()),
    ('Stiff2', 'cvode', 'default', ('-cvodeLinearMultistepMethod=CV_ADAMS',)),
    ('Stiff2', 'cvode', 'default', ('-cvodeLinearMultistepMethod=CV_BDF',)),
    ('Stiff2', 'cvode', 'default', ('-cvodeNonlinearSolverIteration=CV_ITER_FIXED_POINT',)),
    ('Stiff2', 'cvode', 'default', ('-cvodeNonlinearSolverIteration=CV_ITER_NEWTON',)),
    ('RoomControl', 'dassl', 'default', ()),
    ('RoomControl', 'dassl', 'default', ('-noRootFinding',)),
    ('RoomControl', 'ida', 'default', ('-noRootFinding',)),
    ('RoomControl', 'gbode', 'default', ('-gbm=rungekutta', '-gbctrl=const')),
)


def flags_part(folders):
    rows = []
    for i, (model, method, build, flags) in enumerate(FLAG_CASES):
        info, log = run_exe(folders[build], model, [f'-s={method}', *flags], f'fl_{i}')
        accepted = 'no' if ('Unknown value' in log or 'invalid command line option' in log) else 'yes'
        rows.append({'model': model, 'method': method, 'build': build, 'flags': ' '.join(flags), 'accepted': accepted, **info})
        print(f'flags {model} {method} {build} {flags}: accepted={accepted} {info["note"]}')
    write_csv(OUT / 'flags.csv', FLAG_COLUMNS, rows)


# ---- FMU ------------------------------------------------------------------------------------------------------

def fmu_build(omc, tmp):
    folder = Path(tmp) / 'fmu'
    folder.mkdir()
    plant = ROOT / 'src/Modelica/ThermalPlant/ThermalPlant.mo'
    tight = ROOT / 'src/Modelica/solver-experiments/ThermalPlantTight.mo'
    mos = folder / 'fmu.mos'
    mos.write_text('\n'.join([
        f'loadFile("{plant}"); getErrorString();',
        f'loadFile("{tight}"); getErrorString();',
        f'cd("{folder}");',
        'buildModelFMU(ThermalPlant, version="2.0", fmuType="cs"); getErrorString();',
        'setCommandLineOptions("--fmiFlags=s:cvode"); getErrorString();',
        'buildModelFMU(ThermalPlant, version="2.0", fmuType="cs", fileNamePrefix="ThermalPlantCVODE"); getErrorString();',
        'buildModelFMU(ThermalPlantTight, version="2.0", fmuType="cs", fileNamePrefix="ThermalPlantTightCVODE"); getErrorString();']) + '\n',
        encoding='utf-8')
    log = omc_run(omc, mos, folder)
    for name in ('ThermalPlant', 'ThermalPlantCVODE', 'ThermalPlantTightCVODE'):
        if not (folder / f'{name}.fmu').is_file():
            raise SystemExit(f'FMU build failed: {name}\n{log[-2000:]}')
    native = folder / 'ThermalNative.fmu'
    subprocess.run([sys.executable, str(ROOT / 'src/C/thermal-fmu/build.py'), str(native)], check=True, capture_output=True)
    return folder


def fmu_error(simulate_fmu, np, path, step, **kw):
    c, g, t_env, q, t0 = FMU_CASE
    t_eq = t_env + q / g
    inputs = np.array([(0.0, t_env, q), (600.0, t_env, q)], dtype=[('time', float), ('TEnv', float), ('Q', float)])
    r = simulate_fmu(str(path), stop_time=600, output_interval=step, input=inputs, output=['T'], **kw)
    err = max(abs(T - (t_eq + (t0 - t_eq) * math.exp(-t * g / c))) for t, T in zip(r['time'], r['T']))
    return float(err), len(r['time'])


def rewrite_flags(src, dst, text):
    """FMU の zip の resources/*_flags.json を text に替えた写し（無ければ足す）。"""
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zo:
        names = zi.namelist()
        have = False
        for n in names:
            data = zi.read(n)
            if n.endswith('_flags.json'):
                data, have = text.encode(), True
            zo.writestr(n, data)
        if not have:
            zo.writestr(f'resources/{Path(src).stem}_flags.json', text)


def describe(path):
    """modelDescription.xml と同梱物から、能力フラグ・既定の実験・積分法に関わる項目を (キー, 値) で返す。"""
    items = []
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        root = ElementTree.fromstring(z.read('modelDescription.xml'))
        items.append(('fmiVersion', root.get('fmiVersion')))
        items.append(('generationTool', root.get('generationTool') or ''))
        cs = root.find('CoSimulation')
        for k, v in cs.attrib.items():
            items.append((f'CoSimulation.{k}', v))
        exp = root.find('DefaultExperiment')
        for k, v in (exp.attrib.items() if exp is not None else []):
            items.append((f'DefaultExperiment.{k}', v))
        sf = cs.find('SourceFiles')
        items.append(('SourceFiles.count', str(len(list(sf))) if sf is not None else '0'))
        items.append(('binaries', ' '.join(sorted(n.split('/', 1)[1] for n in names if n.startswith('binaries/') and not n.endswith('/')))))
        flags = [n for n in names if n.endswith('_flags.json')]
        items.append(('resources.flags_json', ' '.join(z.read(flags[0]).decode().split()) if flags else '(none)'))
        cfg = [n for n in names if n.endswith('sundials_config.h')]
        if cfg:
            m = re.search(r'#define SUNDIALS_VERSION "([^"]+)"', z.read(cfg[0]).decode())
            items.append(('sources.sundials_version', m.group(1) if m else ''))
        else:
            items.append(('sources.sundials_version', '(none)'))
        items.append(('sources.cvode_solver_c', 'yes' if any(n.endswith('simulation/solver/cvode_solver.c') for n in names) else 'no'))
        init = [n for n in names if n.endswith('_init_fmu.c')]
        if init:
            m = re.search(r'simulationInfo->tolerance = ([0-9.e+-]+);', z.read(init[0]).decode())
            items.append(('sources.init_fmu_tolerance', m.group(1) if m else ''))
        rf = [n for n in names if n.endswith('fmu_read_flags.c')]
        if rf:
            items.append(('sources.read_flags_acted_keys', str(z.read(rf[0]).decode().count('case FMU_FLAG_'))))
    return items


def fmu_part(omc, tmp):
    try:
        import numpy as np
        from fmpy import simulate_fmu
        import fmpy
    except ImportError:
        print('fmpy is not installed: the FMU part is skipped and data/solver-om/fmu_*.csv are not rewritten')
        return None
    folder = fmu_build(omc, tmp)
    fmus = {'ThermalPlant': folder / 'ThermalPlant.fmu', 'ThermalPlantCVODE': folder / 'ThermalPlantCVODE.fmu',
            'ThermalPlantTightCVODE': folder / 'ThermalPlantTightCVODE.fmu', 'ThermalNative': folder / 'ThermalNative.fmu'}
    rows = []
    for name, path in fmus.items():
        for step in FMU_STEPS:
            err, n = fmu_error(simulate_fmu, np, path, step)
            rows.append({'fmu': name, 'step_s': f'{step:g}', 'outputs': n, 'max_error_K': f'{err:.4g}'})
    write_csv(OUT / 'fmu_error.csv', ('fmu', 'step_s', 'outputs', 'max_error_K'), rows)
    cv = fmus['ThermalPlantCVODE']
    tol_rows = []
    for tol in (1e-3, 1e-6, 1e-10):
        err, _ = fmu_error(simulate_fmu, np, cv, 10.0, relative_tolerance=tol)
        tol_rows.append({'fmu': 'ThermalPlantCVODE', 'how': f'fmi2SetupExperiment tolerance = {tol:g}', 'max_error_K': f'{err:.4g}'})
    err, _ = fmu_error(simulate_fmu, np, fmus['ThermalPlantTightCVODE'], 10.0)
    tol_rows.append({'fmu': 'ThermalPlantTightCVODE', 'how': 'experiment(Tolerance=1e-10) at export', 'max_error_K': f'{err:.4g}'})
    write_csv(OUT / 'fmu_tolerance.csv', ('fmu', 'how', 'max_error_K'), tol_rows)
    swap = []
    for src, text in ((fmus['ThermalPlantCVODE'], '{"s":"euler"}\n'), (fmus['ThermalPlant'], '{"s":"cvode"}\n')):
        dst = folder / f'swap_{Path(src).stem}.fmu'
        rewrite_flags(src, dst, text)
        try:
            e10, _ = fmu_error(simulate_fmu, np, dst, 10.0)
            result, err_text = 'ran', f'{e10:.4g}'
        except Exception as exc:  # FMPy は fmi2DoStep の失敗を例外にする
            result, err_text = f'failed ({type(exc).__name__}: {"fatal" if "status 4" in str(exc) else str(exc)[:60]})', ''
        swap.append({'fmu': Path(src).stem, 'flags_json': text.strip(), 'result': result, 'max_error_K_at_10s': err_text})
    write_csv(OUT / 'fmu_flags_swap.csv', ('fmu', 'flags_json', 'result', 'max_error_K_at_10s'), swap)
    desc = []
    for name, path in fmus.items():
        if name.startswith('ThermalNative'):
            root = ElementTree.parse(ROOT / 'src/C/thermal-fmu/modelDescription.xml').getroot()
            cs = root.find('CoSimulation')
            desc += [(name, 'fmiVersion', root.get('fmiVersion')), (name, 'generationTool', root.get('generationTool'))]
            desc += [(name, f'CoSimulation.{k}', v) for k, v in cs.attrib.items()]
        else:
            desc += [(name, k, v) for k, v in describe(path)]
    write_csv(OUT / 'fmu_description.csv', ('fmu', 'key', 'value'), [dict(zip(('fmu', 'key', 'value'), d)) for d in desc])
    return fmpy.__version__


def main():
    omc = shutil.which('omc')
    if omc is None:
        print('omc not found', file=sys.stderr)
        return 1
    version = subprocess.run([omc, '--version'], capture_output=True, text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folders = build_models(omc, tmp)
        methods_part(folders)
        tolerance_part(folders)
        intervals_part(folders)
        flags_part(folders)
        fmpy_version = fmu_part(omc, tmp)
    prov_path = OUT / 'provenance.json'
    old = json.loads(prov_path.read_text()) if prov_path.is_file() else {}
    prov = {'omc': version, 'msl': MSL, 'date': datetime.date.today().isoformat(),
            'command': 'python3 src/Modelica/solver-experiments/refresh_solver_om.py',
            'models': {m: {'class': FULL[m], 'stop_time_s': STOP[m]} for m in FULL},
            'defaults': {'tolerance': '1e-6', 'intervals': 500},
            'fmpy': fmpy_version or old.get('fmpy', ''),
            'timing': 'wall times are not stored (they change from run to run)'}
    prov_path.write_text(json.dumps(prov, indent=2) + '\n', encoding='utf-8')
    print(f'wrote data/solver-om ({version}, MSL {MSL}, fmpy {prov["fmpy"] or "skipped"})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
