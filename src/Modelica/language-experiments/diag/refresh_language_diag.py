#!/usr/bin/env python3
"""手元の omc で diag の例を実行し、記録を data/language-diag/ に書く（S256、language L1-5・L2-8）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/diag/refresh_language_diag.py
- omc を呼ぶのは omc_run.run_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- 実行の method・tolerance・区間数はモデルの experiment 注釈と同じ値。omc のメッセージの絶対パスは <REPO>・<MSL>・<TMP> に置き換えてから書く
- 書くのは counts.csv・exact.csv・diag.json・provenance.json。試験は書いた記録を読むだけで、omc を呼ばない
"""
import csv
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/arrays'))
import diag as D  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() を使う（実行はしない）

OUT = ROOT / 'data/language-diag'
SHARE = 'diag'
GROWTH = ('Grow1', 'Grow2', 'Grow3')
REDUCTION = ('ReduceFull', 'ReduceHalf', 'ReduceMin', 'ReduceCut')
KINDS = ('BrokenSyntax', 'BrokenName', 'BrokenType', 'BrokenAssert', 'WarnStart')
SINGULAR = ('SingFixed', 'SingFew', 'SingMany', 'SingSquare')
CONNECT = ('ConnOk', 'ConnForgot', 'ConnDoubleFix')
MODELS = GROWTH + REDUCTION + KINDS + SINGULAR + CONNECT


def run(model):
    R.guard(model)
    text = (HERE / f'{model}.mo').read_text(encoding='utf-8')
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in re.search(r'experiment\(([^)]*)\)', text).group(1).split(','))}
    return O.run_language_model(SHARE, model, stop_time=kv['StopTime'], tolerance=kv['Tolerance'], intervals=int(round((kv['StopTime'] - kv['StartTime']) / kv['Interval'])), method='dassl')


def clean(s):
    """omc の内部の位置（開発版は、配布元のビルドの絶対パスを含む）を <OMC-SRC> に置き換える。"""
    return re.sub(r'\[/(?:var|opt|usr)/[^\]\n]*?:writable\]', '[<OMC-SRC>:writable]', s)


def g(x):
    return f'{x:.9g}'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    runs = {m: run(m) for m in MODELS}
    counts = []
    for m, r in runs.items():
        c = r['check']
        if m in ('BrokenSyntax', 'BrokenName', 'BrokenType'):       # 検査が数を数える前に止まる。式の構造は読めない
            pred = ['', '', '']
        else:
            s = D.structure(m)
            pred = [s['equations'], s['unknowns'], s['matching']]
        counts.append([m, c['equations'] if c['equations'] is not None else '', c['variables'] if c['variables'] is not None else '', *pred, r['ok'], r['result'] is not None])
    with (OUT / 'counts.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['model', 'equations', 'variables', 'predicted_equations', 'predicted_unknowns', 'matching', 'ok', 'has_result'])
        w.writerows(counts)

    exact = []
    last = lambda m: {k: v[-1] for k, v in runs[m]['result'].items()}  # noqa: E731
    r = runs['Grow1']['result']
    exact.append(['Grow1 max_error_vs_exact_all_rows', g(max(abs(v - D.room_exact(t)) for t, v in zip(r['time'], r['T'])))])
    r = runs['WarnStart']['result']
    exact += [['WarnStart T_first_row', g(r['T'][0])], ['WarnStart max_error_vs_exact_T0_3_all_rows', g(max(abs(v - D.room_exact(t, 3.0)) for t, v in zip(r['time'], r['T'])))]]
    r = runs['BrokenAssert']['result']
    exact += [['BrokenAssert last_time', g(r['time'][-1])], ['BrokenAssert last_T', g(r['T'][-1])], ['BrokenAssert rows', len(r['time'])],
              ['BrokenAssert max_error_vs_exact_all_rows', g(max(abs(v - D.room_exact(t)) for t, v in zip(r['time'], r['T'])))]]
    for name, want in D.sing_exact().items():
        exact.append([f'SingFixed {name}', g(last('SingFixed')[name])])
    for m in ('ConnOk', 'ConnForgot'):
        for name in ('wall.a.Q', 'wall.b.Q', 'left.p.Q', 'right.p.Q', 'wall.a.T', 'wall.b.T'):
            exact.append([f'{m} {name}', g(last(m)[name])])
    with (OUT / 'exact.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['name', 'value'])
        w.writerows(exact)

    diag = {}
    for m, r in runs.items():
        c = r['check']
        diag[m] = {'omc': r['omc'], 'check_text': clean(r['check_text']), 'diag': clean(r['diag']), 'stages': {k: clean(v) for k, v in r['stages'].items()}, 'equations': c['equations'], 'variables': c['variables'],
                   'too_few': c['too_few'], 'too_many': c['too_many'], 'completed': c['completed'], 'ok': r['ok'], 'produced_result': r['result'] is not None,
                   'sim_messages': clean(r['sim_messages']) if m == 'BrokenAssert' else ''}
    (OUT / 'diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    prov = {
        'omc': O.omc_version(), 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/diag/refresh_language_diag.py',
        'models': 'src/Modelica/language-experiments/diag/*.mo (19 models)',
        'explicit_run': {'method': 'dassl', 'note': 'tolerance, stop time and interval are read from the experiment annotation of each model; the method is passed to simulate'},
        'stages': 'diag.json keeps the messages of each stage: load (loadFile), check (checkModel), sim (simulate: translation, build and run)',
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). The new models of this session are run on 1.27.2 by the openmodelica job of CI after the merge into main (the run number is written in the work log by the parent)',
        'diag_1_27_2': 'for the four broken models of arrays the text in 1.27.2 is in data/language-ci-1272/ (CI run 52433045849)',
        'dassl_warning': 'this version warns that dassl is deprecated (use ida); the run still works',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
