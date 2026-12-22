#!/usr/bin/env python3
"""手元の omc で、章の外の資料の【未確認】のうち実行で確かめられるものを実行し、data/unknowns-2026-12/ の CSV に書く（S172）。

使い方（リポジトリ直下）: python3 src/Modelica/unknowns-2026-12/refresh_unknowns_2026_12.py
- omc を呼ぶのはこのスクリプトだけ。図・照合（src/Python/figures/fig_unknowns_2026_12.py）は書いた CSV から作り、omc を要らない
- 作業用のビルド物・結果ファイル・ipopt.opt は一時フォルダに置き、コミットしない。実行時間は CSV に入れない
- 既存の補助関数（refresh_solver_om.py、refresh_optimization_om.py）を呼ぶだけで、既存の関数も CSV も変えない
1. gbode_methods.csv: `-s=gbode -gbm=<名前>` の方法名（L2-8・L2-11・L3-1）
2. ipopt_relax.csv: 実行体の作業フォルダに置いた ipopt.opt で bound_relax_factor を 0 にしたときの RoomOCP（L2-2・L2-7）
3. np_refine.csv: optimizerNP 1 と 3 を区間数を増やして比べる（L3-4）
4. omc_libs.csv: 手元の omc が同梱する SUNDIALS ほかの共有ライブラリの版（L3-3）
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
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Modelica/solver-experiments'))
sys.path.insert(0, str(ROOT / 'src/Modelica/optimization-experiments'))
import refresh_optimization_om as oom  # noqa: E402
import refresh_solver_om as som  # noqa: E402

OUT = ROOT / 'data/unknowns-2026-12'
OMC_LIB = Path('/usr/lib/x86_64-linux-gnu/omc')
GBODE = ('dopri45', 'tsit5', 'heun', 'rungekutta', 'esdirk4', 'sdirk2', 'radauIIA2', 'radauIIA3', 'radauIIA5')
GBODE_REJECTED = ('rosenbrock', 'ros2', 'imex')


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([r.get(c, '') for c in columns] for r in rows)


def gbode_part(omc, tmp):
    folder = Path(tmp) / 'gb'
    folder.mkdir()
    mos = folder / 'build.mos'
    mos.write_text(som.build_mos(folder, ('RC', 'Stiff2')), encoding='utf-8')
    som.omc_run(omc, mos, folder)
    rows = []
    for model in ('RC', 'Stiff2'):
        for i, name in enumerate(GBODE + GBODE_REJECTED):
            info, log = som.run_exe(folder, model, ['-s=gbode', f'-gbm={name}'], f'gb_{model}_{i}')
            accepted = 'yes' if info['completed'] == 'yes' else 'no'
            if accepted == 'no':
                hit = next((ln.strip() for ln in log.splitlines() if re.search(r'gbm|Unknown|invalid|not a valid', ln)), log.strip()[:120])
                info['note'] = hit[:160]
            rows.append({'model': model, 'gbm': name, 'accepted': accepted, **info})
            print(f'gbode {model} {name}: accepted={accepted} steps={info["steps"]} err={info["max_error"]}')
    write_csv('gbode_methods.csv', ('model', 'gbm', 'accepted', 'completed', 'steps', 'f_calls', 'jac_calls', 'max_error', 'note'), rows)


def room_run(folder, tag, flags, opt_file=None):
    opt = folder / 'ipopt.opt'
    opt.unlink(missing_ok=True)
    if opt_file is not None:
        opt.write_text(opt_file, encoding='utf-8')
    rc, log, res, _ = oom.run_exe(folder, 'OptimalControl.RoomOCP', ['-s=optimization', '-optimizerNP=1', '-lv=LOG_IPOPT', *flags], tag, fmt='mat')
    opt.unlink(missing_ok=True)
    facts = oom.ipopt_facts(log)
    q = oom.read_mat(res)['q'][1:] if res.is_file() else None
    if q is None:
        facts['message'] = next((ln.strip() for ln in log.splitlines() if re.search(r'rror|nvalid|Unknown', ln)), log.strip()[:120])[:160]
    return rc, facts, q


def ipopt_part(omc, tmp):
    ocp = oom.build(omc, tmp, 'room96', [str(oom.SRC / 'OptimalControl.mo')], ['-g=Optimica'], [
        ('OptimalControl.RoomOCP', 24, 'method="optimization", numberOfIntervals=96, tolerance=1e-8, ', 'mat')])
    q_ref = oom.room_reference()[0]
    cases = (('default', (), None), ('bound_relax_factor 0', (), 'bound_relax_factor 0\n'),
             ('bound_relax_factor 1e-6', (), 'bound_relax_factor 1e-6\n'))
    rows = []
    for i, (label, flags, opt) in enumerate(cases):
        rc, facts, q = room_run(ocp, f'relax_{i}', list(flags), opt)
        if q is None:
            rows.append({'case': label, 'rc': rc, 'iterations': facts['iterations'], 'objective': facts['objective'], 'q_max_minus_6': facts['message']})
            print('ipopt', rows[-1])
            continue
        active = [v for v in q if v > 5.9]
        rows.append({'case': label, 'rc': rc, 'iterations': facts['iterations'], 'objective': facts['objective'],
                     'active_intervals': len(active), 'q_max_minus_6': f'{max(q) - 6.0:.4e}',
                     'q_active_max_abs_diff_python': f'{max(abs(a - b) for a, b in zip(q, q_ref) if b > 5.9):.4e}',
                     'q_free_max_abs_diff_python': f'{max(abs(a - b) for a, b in zip(q, q_ref) if b < 5.9):.4e}',
                     'q_max_abs_diff_python': f'{max(abs(a - b) for a, b in zip(q, q_ref)):.4e}', 'J_reevaluated': f'{oom.room_cost(q):.8f}'})
        print('ipopt', rows[-1])
    write_csv('ipopt_relax.csv', ('case', 'rc', 'iterations', 'objective', 'active_intervals', 'q_max_minus_6', 'q_active_max_abs_diff_python',
                                  'q_free_max_abs_diff_python', 'q_max_abs_diff_python', 'J_reevaluated'), rows)


def refine_part(omc, tmp):
    plan = (('room', 'OptimalControl.RoomOCP', 24, (96, 192, 384)), ('batch', 'OptimalControl.BatchReactorMayer', 1, (16, 32, 64)))
    rows = []
    for problem, cls, stop, ns in plan:
        for n in ns:
            folder = oom.build(omc, tmp, f'rf_{problem}{n}', [str(oom.SRC / 'OptimalControl.mo')], ['-g=Optimica'], [
                (cls, stop, f'method="optimization", numberOfIntervals={n}, tolerance=1e-8, ', 'mat')])
            for np_ in (1, 3):
                rc, log, res, _ = oom.run_exe(folder, cls, ['-s=optimization', f'-optimizerNP={np_}', '-lv=LOG_IPOPT'], f'{problem}{n}_np{np_}', fmt='mat')
                facts = oom.ipopt_facts(log)
                rows.append({'problem': problem, 'np': np_, 'intervals': n, 'rc': rc, 'iterations': facts['iterations'],
                             'ipopt_objective': facts['objective'], 'exit': facts['exit']})
                print('refine', rows[-1])
    write_csv('np_refine.csv', ('problem', 'np', 'intervals', 'rc', 'iterations', 'ipopt_objective', 'exit'), rows)


def nominal_part(omc, tmp):
    """T of ThermalPlant has no nominal attribute.  dassl prints atol = tolerance * nominal of every state with LOG_SOLVER_V (dassl.c, 'Following absolute tolerances')."""
    folder = Path(tmp) / 'nominal'
    folder.mkdir()
    mos = folder / 'build.mos'
    mos.write_text(f'loadFile("{ROOT / "src/Modelica/ThermalPlant/ThermalPlant.mo"}"); getErrorString();\ncd("{folder}");\n'
                   'buildModel(ThermalPlant, stopTime=1, outputFormat="csv"); getErrorString();\n', encoding='utf-8')
    som.omc_run(omc, mos, folder)
    done = subprocess.run([str(folder / 'ThermalPlant'), '-s=dassl', '-lv=LOG_SOLVER_V', f'-r={folder / "n.csv"}', '-outputFormat=csv'], cwd=folder, capture_output=True, text=True, timeout=600)
    log = done.stdout + done.stderr
    tol = re.search(r'The relative tolerance is (\S+)\.', log)
    rows = [{'state': m.group(2), 'atol': m.group(3), 'relative_tolerance': tol.group(1).rstrip('.') if tol else ''} for m in re.finditer(r'(\d+)\. (\S+) -> (\S+)', log)]
    print('nominal', rows)
    write_csv('nominal_atol.csv', ('state', 'atol', 'relative_tolerance'), rows)


def libs_part():
    rows = []
    for p in sorted(OMC_LIB.iterdir()):
        if re.match(r'lib(sundials_[a-z]+|ipopt|dmumps|klu|umfpack)\.so\.[0-9.]+$', p.name) and not p.is_symlink():
            rows.append({'file': p.name})
    write_csv('omc_libs.csv', ('file',), rows)
    print('libs', [r['file'] for r in rows])


def main():
    omc = shutil.which('omc')
    if omc is None:
        print('omc not found', file=sys.stderr)
        return 1
    version = subprocess.run([omc, '--version'], capture_output=True, text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1:]
    with tempfile.TemporaryDirectory() as tmp:
        if not only or 'gbode' in only:
            gbode_part(omc, tmp)
        if not only or 'ipopt' in only:
            ipopt_part(omc, tmp)
        if not only or 'refine' in only:
            refine_part(omc, tmp)
        if not only or 'nominal' in only:
            nominal_part(omc, tmp)
    if not only or 'libs' in only:
        libs_part()
    prov = {'omc': version, 'msl': som.MSL, 'date': datetime.date.today().isoformat(),
            'command': 'python3 src/Modelica/unknowns-2026-12/refresh_unknowns_2026_12.py',
            'timing': 'wall times are not stored (they change from run to run)'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2) + '\n', encoding='utf-8')
    print(f'wrote data/unknowns-2026-12 ({version})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
