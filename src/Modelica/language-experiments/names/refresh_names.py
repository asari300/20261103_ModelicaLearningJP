#!/usr/bin/env python3
"""手元の omc で names（L2-3 名前の解決と import、L2-4 inner・outer と置換の落とし穴）の例を実行し、記録を data/language-names/ に書く（S257）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/names/refresh_names.py
- omc を呼ぶのは omc_run.run_language_model だけ。試験は書いた記録を読むだけで、omc を呼ばない
- 実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（refresh_language_arrays.guard。最大 15 回）
- パッケージ 1 つを 1 ファイルに書き、点つきの名前（NameLab.Examples.FromLocal）で動かす。method・tolerance・区間数はそのクラスの experiment 注釈と同じ値
- omc のメッセージの絶対パスは <REPO>・<MSL>・<TMP> に置き換えてから書く
"""
import csv
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/arrays'))
import names as N  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() だけを使う（実行はしない）

OUT = ROOT / 'data/language-names'
HERE = Path(__file__).resolve().parent
SHARE = 'names'


def experiment(model):
    text = (HERE / f'{model.split(".")[0]}.mo').read_text(encoding='utf-8')
    if '.' in model:
        last = model.rsplit('.', 1)[1]
        text = re.search(rf'\b(?:model|block|record)\s+{last}\b.*?\bend\s+{last}\s*;', text, re.S).group(0)
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in re.search(r'experiment\(([^)]*)\)', text).group(1).split(','))}
    return dict(stop_time=kv['StopTime'], tolerance=kv['Tolerance'], intervals=int(round((kv['StopTime'] - kv['StartTime']) / kv['Interval'])))


def run(model, simulate=True):
    R.guard(model)
    kw = experiment(model) if simulate else {}
    return O.run_language_model(SHARE, model, simulate=simulate, **kw)


def g(x):
    return f'{x:.6e}'


def last(result):
    return {k: v[-1] for k, v in result.items()}


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def diag_entry(r):
    c = r['check']
    return {'omc': r['omc'], 'check_text': r['check_text'], 'diag': r['diag'], 'equations': c['equations'], 'variables': c['variables'],
            'completed': c['completed'], 'ok': r['ok'], 'produced_result': r['result'] is not None}


def main():
    version = O.omc_version()
    OUT.mkdir(parents=True, exist_ok=True)
    diag = {}

    # ---- L2-3: どの宣言が選ばれたか（値）と式・変数の数 ----
    rows = []
    for model, (expect, counts) in {**N.LOOKUP, **N.LOOKUP_VERSION_DEPENDENT}.items():
        r = run(model)
        now = last(r['result'])
        for var, want in expect.items():
            rows.append([model, var, f'{now[N.state_of(var)]:.9g}', f'{want:g}', r['check']['equations'], r['check']['variables'], counts[0], counts[1]])
        if r['diag']:
            diag[model] = diag_entry(r)
    write_csv('lookup.csv', ['model', 'variable', 'value', 'expected', 'equations', 'variables', 'predicted_equations', 'predicted_variables'], rows)

    # ---- L2-4: 室の温度の厳密解との最大誤差（全部の行） ----
    rows, prof = [], {}
    for model, (cols, counts) in {**N.INNER, **N.INNER_VERSION_DEPENDENT}.items():
        r = run(model)
        res = r['result']
        prof[model] = res
        for col, tout, gg, k in cols:
            rows.append([model, col, f'{res[col][-1]:.9g}', f'{N.room_exact(N.T_END, tout, gg, k):.9g}', g(N.room_error(res, col, tout, gg, k)),
                         r['check']['equations'], r['check']['variables'], counts[0], counts[1]])
        if r['diag']:
            diag[model] = diag_entry(r)
    write_csv('inner.csv', ['model', 'column', 'final', 'exact_final', 'max_error_all_rows', 'equations', 'variables', 'predicted_equations', 'predicted_variables'], rows)
    nested, redecl = prof['InnerLab.Nested'], prof['InnerLab.Redeclared']
    write_csv('inner_profile.csv', ['time_s', 'roomA', 'annex_room', 'roomB_insulated', 'exact_10', 'exact_20', 'exact_10_insulated'],
              [[f'{t:.0f}', f"{nested['roomA.T'][i]:.9g}", f"{nested['annex.room.T'][i]:.9g}", f"{redecl['roomB.T'][i]:.9g}",
                f'{N.room_exact(t, 10):.9g}', f'{N.room_exact(t, 20):.9g}', f'{N.room_exact(t, 10, N.G, N.K_INSULATED):.9g}'] for i, t in enumerate(nested['time'])])

    # ---- 壊したモデルと、通ったモデルの診断 ----
    for model in N.BROKEN_ANY:
        diag[model] = diag_entry(run(model))
    for model, (col, want) in N.ACCEPTED.items():
        r = run(model)
        diag[model] = diag_entry(r)
        diag[model]['value'] = {col: r['result'][col][-1]}
    (OUT / 'diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    prov = {
        'omc': version, 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/names/refresh_names.py',
        'models': 'src/Modelica/language-experiments/names/*.mo; one package in one file, run by a dotted class name (NameLab.Examples.FromLocal) with omc_run.run_language_model',
        'explicit_run': {'method': 'dassl', 'note': 'tolerance, stop time and interval are read from the experiment annotation of the class that is run; the method is passed to simulate'},
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). To be confirmed by the openmodelica job of CI after the merge into main (the run number is written in the work log by the parent)',
        'diag_1_27_2': 'the text of the diagnostics of the models of this record in 1.27.2 is not available until the LANG-DIAG lines of a CI run after the merge are collected (unconfirmed)',
        'dassl_warning': 'this version warns that dassl is deprecated (use ida); the run still works',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
