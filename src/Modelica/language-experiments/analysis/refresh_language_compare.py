#!/usr/bin/env python3
"""手元の omc で、サーモスタット ThermoWhen（events）を設定を替えて 5 回動かし、結果の比べ方の記録を data/language-analysis/ に書く（S283、language L2-12）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/analysis/refresh_language_compare.py
- omc を呼ぶのは omc_run.run_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- 5 回: ref（200 区間・許容 1e-10。events の記録と同じ設定）、coarse（30 区間）、tol8・tol6・tol4（許容 1e-8・1e-6・1e-4。200 区間）。method は dassl
- 書くのは compare_rows.csv（ref・coarse・tol6 の全部の行。時刻・T・heater を 17 桁で）・compare_runs.csv・compare_tolerance.csv・compare_provenance.json。
  試験は書いた記録を読むだけで、omc を呼ばない。CI の omc のセルは増やさない（STRICT に入らない）
"""
import csv
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/arrays'))
import analysis as AN  # noqa: E402
import data_io as DI  # noqa: E402
import language_events as EV  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() を使う（実行はしない）

OUT = ROOT / 'data/language-analysis'
RUNS = {'ref': (200, 1e-10), 'coarse': (30, 1e-10), 'tol8': (200, 1e-8), 'tol6': (200, 1e-6), 'tol4': (200, 1e-4)}
ROWS_KEPT = ('ref', 'coarse', 'tol6')


def g(x):
    return f'{x:.17g}'


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def main():
    results, runs, tol_rows = {}, [], []
    exact_switches = [t for t, _ in EV.switch_times()]
    for key, (intervals, tol) in RUNS.items():
        R.guard(key)
        r = O.run_language_model('events', 'ThermoWhen', stop_time=EV.STOP, tolerance=tol, intervals=intervals, method='dassl')
        assert r['ok'] and r['result'] is not None, (key, r['diag'])
        res = r['result']
        results[key] = res
        err = max(abs(T - EV.temperature(t)) for t, T in zip(res['time'], res['T']))
        jumps = AN.jump_times(res, 'heater')
        switch_err = max(abs(a - b) for a, b in zip(jumps, exact_switches)) if len(jumps) == len(exact_switches) else ''
        repeated = DI.repeated_times(res)
        runs.append([key, intervals, g(tol), len(res['time']), len(repeated), res['time'][-1], g(err), len(jumps), g(switch_err) if switch_err != '' else '', r['check']['equations'], r['check']['variables']])
        tol_rows.append([g(tol), intervals, len(res['time']), g(err), g(err / tol)])
    write_csv('compare_runs.csv', ['key', 'intervals', 'tolerance', 'rows', 'repeated_times', 'last_time', 'max_T_error_all_rows', 'heater_jumps', 'max_switch_time_error', 'equations', 'variables'], runs)
    write_csv('compare_tolerance.csv', ['tolerance', 'intervals', 'rows', 'max_T_error_all_rows', 'error_over_tolerance'], sorted(tol_rows, key=lambda r: float(r[0])))
    write_csv('compare_rows.csv', ['key', 'time', 'T', 'heater'], [[k, g(t), g(T), g(h)] for k in ROWS_KEPT for t, T, h in zip(results[k]['time'], results[k]['T'], results[k]['heater'])])
    prov = {
        'omc': O.omc_version(), 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/analysis/refresh_language_compare.py',
        'models': 'src/Modelica/language-experiments/events/ThermoWhen.mo',
        'explicit_run': {'method': 'dassl', 'runs': {k: {'intervals': n, 'tolerance': t} for k, (n, t) in RUNS.items()}, 'stop_time': EV.STOP},
        'rows': 'compare_rows.csv holds every row of ref, coarse and tol6 with 17 significant digits; the reference of the errors is the exact solution of language_events.py',
        'not_run_with': 'omc 1.27.2: not run. These runs are local records for L2-12 only; they are not in the notebook, so CI does not run them',
        'dassl_warning': 'this version warns that dassl is deprecated (use ida); the run still works',
    }
    (OUT / 'compare_provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
