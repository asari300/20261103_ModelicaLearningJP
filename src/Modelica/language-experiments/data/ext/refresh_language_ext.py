#!/usr/bin/env python3
"""手元の omc で data/ext の 7 モデル（動く 4・壊した 3）を 1 回ずつ実行し、記録を data/language-data/ext/ に書く（S285、language L3-3 外部関数）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/data/ext/refresh_language_ext.py
- omc を呼ぶのは omc_run.run_language_model だけ。7 回（モデルごとに 1 回）。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- 書くのは runs.csv（動く 4 つ）・broken.csv（壊した 3 つの止まった段）・object.csv（ExternalObject の呼ばれた回数）・provenance.json。試験は書いた記録を読むだけで、omc を呼ばない
"""
import csv
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/arrays'))
import ext as E  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() を使う（実行はしない）

OUT = ROOT / 'data/language-data/ext'


def g(x):
    return f'{x:.9g}'


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def run(model, stop, intervals):
    R.guard(model)
    return O.run_language_model(E.SHARE, model, stop_time=stop, tolerance=E.TOLERANCE, intervals=intervals, method='dassl')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    version = O.omc_version()
    runs, broken, objects, compilers = [], [], [], set()
    for model, (stop, n) in E.RUNS.items():
        r = run(model, stop, n)
        assert r['ok'], (model, r['diag'], r['sim_messages'])
        res = r['result']
        err = E.errors(model, res)
        made, freed = E.object_messages(r['sim_messages'])
        runs.append([model, version, r['check']['equations'], r['check']['variables'], len(res['time']), len(res), g(err['T_exact']), g(err['T_twin']),
                     g(err.get('Tout_twin', 0.0)) if 'Tout_twin' in err else '', g(err.get('Q_twin', 0.0)) if 'Q_twin' in err else ''])
        if model == 'ExtObject':
            objects.append([model, ' '.join(map(str, made)), ' '.join(map(str, freed)), r['sim_messages'].count('LOG_STDOUT')])
    for model, (stop, n) in E.BROKEN.items():
        r = run(model, stop, n)
        f = E.failure(r)
        compilers.add(E.compiler_of(r))
        broken.append([model, r['check']['equations'], r['check']['variables'], r['check']['completed'], r['result'] is not None, f['stage'], f['line'], E.compiler_of(r)])
    write_csv('runs.csv', ['model', 'omc', 'equations', 'variables', 'rows', 'columns', 'max_T_error_all_rows', 'max_T_minus_Tmo', 'max_Tout_minus_ToutMo', 'max_Q_minus_QMo'], runs)
    write_csv('broken.csv', ['model', 'equations', 'variables', 'check_completed', 'has_result', 'stage', 'first_error_line', 'compiler'], broken)
    write_csv('object.csv', ['model', 'points_of_each_constructed_table', 'evaluations_counted_by_each_destructor', 'stdout_message_lines'], objects)
    prov = {'omc': version, 'date': datetime.date.today().isoformat(), 'method': 'dassl', 'tolerance': E.TOLERANCE, 'share': E.SHARE, 'omc_runs': len(E.RUNS) + len(E.BROKEN),
            'compilers_seen': sorted(compilers),
            'note': 'Local record (omc 1.28.0-dev.beta.2). The CI omc 1.27.2 is checked in the first run after the merge; until then the pages say 1.27.2 was not run for these models.'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
