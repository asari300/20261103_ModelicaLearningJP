#!/usr/bin/env python3
"""手元の omc で arrays の例を実行し、記録を data/language-arrays/ に書き直す（S249、language L1-1）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/arrays/refresh_language_arrays.py
- omc を呼ぶのは omc_run.run_language_model だけ（このスクリプトと、ノートの src/marimo/_dd_language.py が呼ぶ）。試験は書いた記録を読むだけで、omc を呼ばない
- 実行の前に idle CPU 40 % 以上・利用可能メモリ 2000 MB 以上・omc が動いていないことを待つ（60 秒おき、最大 15 回。満たさなければ実行しない）
- 一時フォルダで 1 プロセスずつ。実行の method・tolerance・区間数はモデルの experiment 注釈と同じ値で、版の既定に任せない
- omc のメッセージの絶対パスは <REPO>・<MSL>・<TMP> に置き換えてから書く
"""
import csv
import datetime
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import arrays as A  # noqa: E402
import omc_run as O  # noqa: E402

OUT = ROOT / 'data/language-arrays'
SHARE = 'arrays'
INTERVALS = int(A.STOP / A.INTERVAL)
BROKEN = ('BrokenIndexOverrun', 'BrokenMissingEq', 'BrokenExtraEq', 'BrokenRangeMinus')


def idle_and_memory():
    def read():
        f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
        return f[3] + f[4], sum(f)
    i0, t0 = read()
    time.sleep(1.0)
    i1, t1 = read()
    avail = next(int(line.split()[1]) // 1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
    return 100.0 * (i1 - i0) / max(1, t1 - t0), avail


def guard(name):
    for attempt in range(15):
        idle, avail = idle_and_memory()
        busy = subprocess.run(['pgrep', '-x', 'omc'], capture_output=True).returncode == 0
        if idle >= 40.0 and avail >= 2000 and not busy:
            return
        print(f'{name}: waiting (idle {idle:.0f} %, available {avail} MB), attempt {attempt + 1}/15', flush=True)
        time.sleep(60)
    raise SystemExit(f'{name}: not run (CPU / memory)')


def run(model, **kw):
    guard(model + kw.get('mods', ''))
    return O.run_language_model(SHARE, model, **kw)


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def g(x):
    return f'{x:.6e}'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    exp = dict(stop_time=A.STOP, tolerance=A.TOLERANCE, intervals=INTERVALS)
    version = O.omc_version()

    # 1. checkModel の式と変数の数（シミュレーションなし）
    counts = []
    for model, style in (('WallDirect', 'direct'), ('WallFaceFlux', 'faceflux')):
        for n in A.SIZES:
            r = run(model, mods=f'N={n}', simulate=False)
            c = r['check']
            counts.append([model, n, c['equations'], c['variables'], *A.predicted_counts(style, n)])
    for model, style, n in (('WallSteady', 'steady', 8), ('ArrayOps', None, 5), ('RangeProbe', None, 5)):
        r = run(model, simulate=False)
        c = r['check']
        counts.append([model, n, c['equations'], c['variables'], *(A.predicted_counts(style, n) if style else (c['equations'], c['variables']))])
    write_csv('counts.csv', ['model', 'N', 'equations', 'variables', 'predicted_equations', 'predicted_variables'], counts)

    # 2. 過渡応答: 連続の解析解との最大誤差（空間）、N 個の ODE の厳密解との最大差（ソルバー）
    errs, runs = [], {}
    for n in A.SIZES:
        r = run('WallDirect', mods=f'N={n}', **exp)
        runs[n] = r
        e = A.errors(r['result'])
        errs.append([n, g(e['space']), g(e['solver']), e['rows']])
    prev = None
    rows = []
    for n, space, solver, used in errs:
        rows.append([n, space, solver, used, '' if prev is None else f'{A.order(prev, float(space)):.3f}'])
        prev = float(space)
    write_csv('errors.csv', ['N', 'max_error_vs_continuum', 'max_diff_vs_ode_exact', 'rows', 'order_vs_half_N'], rows)

    # 3. 同じ N = 8 を 2 通りに書いたときの最大差
    ff = run('WallFaceFlux', mods='N=8', **exp)
    d = runs[8]['result']
    worst = max(abs(a - b) for i in range(1, 9) for a, b in zip(d[f'T[{i}]'], ff['result'][f'T[{i}]']))
    write_csv('styles.csv', ['pair', 'N', 'max_diff_all_rows'], [['WallDirect vs WallFaceFlux', 8, g(worst)]])

    # 4. 定常: 初期方程式 der(T[i]) = 0 から始めた解と直線の最大誤差
    steady = []
    for n in (4, 8, 32):
        r = run('WallSteady', mods=f'N={n}', stop_time=60.0, tolerance=A.TOLERANCE, intervals=1)
        steady.append([n, g(A.steady_error(r['result']))])
    write_csv('steady.csv', ['N', 'max_error_vs_line'], steady)

    # 5. 配列の演算と範囲
    ops = run('ArrayOps', stop_time=1.0, tolerance=A.TOLERANCE, intervals=1)['result']
    probe = run('RangeProbe', stop_time=1.0, tolerance=A.TOLERANCE, intervals=1)['result']
    write_csv('arrayops.csv', ['name', 'value'], [[k, f'{ops[k][-1]:.9g}'] for k in ['dotLoop', 'dotSum'] + [f'{p}[{i}]' for p in 'zy' for i in range(1, 6)]]
              + [[k, f'{probe[k][-1]:.0f}'] for k in ('nFill', 'nA', 'lastA', 'nB', 'firstB')])

    # 6. t = STOP のときの断面（図 2 用。長い形: N, 中心の x, omc の値, 連続の解析解）
    prof = []
    for n in (4, 8, 32):
        for i in range(1, n + 1):
            x = A.x_cell(n, i)
            prof.append([n, f'{x:.6f}', f'{runs[n]["result"][f"T[{i}]"][-1]:.9g}', f'{A.continuum(x, A.STOP):.9g}'])
    write_csv('profile.csv', ['N', 'x_m', 'T_omc', 'T_continuum'], prof)

    # 7. 壊したモデルの診断（checkModel と simulate のメッセージ。絶対パスは置き換え済み）
    diag = {}
    for model in BROKEN:
        r = run(model, stop_time=10.0, tolerance=A.TOLERANCE, intervals=10)
        diag[model] = {'omc': r['omc'], 'check_text': r['check_text'], 'diag': r['diag'], 'equations': r['check']['equations'], 'variables': r['check']['variables'],
                       'too_few': r['check']['too_few'], 'too_many': r['check']['too_many'], 'completed': r['check']['completed'], 'produced_result': r['result'] is not None}
    r = run('WallDirect', mods='N=1', simulate=False)      # 端のセルを別に書く形は N = 1 では書けない（i = 1 の式が T[2] を読む）
    diag['WallDirect(N=1)'] = {'omc': r['omc'], 'check_text': r['check_text'], 'diag': r['diag'], 'equations': r['check']['equations'], 'variables': r['check']['variables'],
                               'too_few': r['check']['too_few'], 'too_many': r['check']['too_many'], 'completed': r['check']['completed'], 'produced_result': False}
    (OUT / 'diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    # 8. 版の既定の積分法（method を渡さない 1 回。ログから選ばれた積分法を読む）
    probe = run('WallDirect', mods='N=4', method=None, flags='-lv=LOG_SOLVER', **exp)
    chosen = [l for l in probe['sim_messages'].splitlines() if 'chooses solver method' in l or 'recognized solver' in l]
    default = {'simulation_options': probe['sim_options'], 'log_lines': [l.split('|', 2)[-1].strip() for l in chosen]}

    prov = {
        'omc': version,
        'msl': O.MSL,
        'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/arrays/refresh_language_arrays.py',
        'models': 'src/Modelica/language-experiments/arrays/*.mo; N is changed with a derived class (loadString "model W = WallDirect(N=8);") in src/Python/language/omc_run.py',
        'explicit_run': {'method': 'dassl', 'tolerance': A.TOLERANCE, 'stop_time': A.STOP, 'intervals': INTERVALS,
                         'note': 'the same values as the experiment annotation of the wall models; the method is passed to simulate and not left to the default of the version'},
        'default_of_this_omc': default,
        'default_of_omc_1.27.2': 'dassl, from the record of an earlier session (solvers L3-1: a run without method on the then local 1.27.2 chose dassl). Not run again for this series',
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). To be confirmed by the openmodelica job of CI after the merge into main (the run number is written in the work log by the parent)',
        'check_model_text': 'this version prints "The model is globally balanced with N equation(s) and variable(s)."; 1.27.2 prints "Class X has N equation(s) and N variable(s)." (S196). omc_run.parse_check reads both',
        'dassl_warning': 'this version warns that dassl is deprecated (use ida); the run still works',
        'timing': 'wall times are not stored',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
