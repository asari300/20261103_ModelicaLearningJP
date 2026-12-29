#!/usr/bin/env python3
"""手元の omc で annot の例を実行し、記録を data/language-annot/ に書く（S266、language L1-4・L2-5）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/annot/refresh_language_annot.py
- omc を呼ぶのは omc_run.run_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- 実行の method・tolerance・区間数はモデルの experiment 注釈と同じ値（注釈の無い AnnotNoExp と壊した BrokenAnnot は AnnotPlain と同じ値）。experiment の既定を見る実行だけ、引数を渡さない（defaults=True）
- omc のメッセージの絶対パスは <REPO>・<MSL>・<TMP> に置き換える。診断の上流のビルドのパスは <OMC-SRC> に置き換える
- 書くのは counts.csv・accuracy.csv・hide.csv・experiment.csv・override.csv・flags.csv・units.csv・diag.json・provenance.json。試験は書いた記録を読むだけで、omc を呼ばない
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
import annot as A  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() を使う（実行はしない）

OUT = ROOT / 'data/language-annot'
SHARE = 'annot'
ROOM = ('AnnotPlain', 'AnnotRich', 'AnnotHide', 'AnnotEval', 'AnnotNoExp', 'AnnotVendor', 'AnnotFlags', 'AnnotUsesOld', 'AnnotUsesNone')
UNITS = ('UnitRoomPlain', 'UnitRoomDegC', 'UnitRoomDegF', 'UnitTrapWrong', 'UnitTrapRight')
CHECKS = ('UnitCheckGood', 'UnitCheckBad', 'UnitCheckTrap', 'UnitCheckDot', 'UnitCheckString', 'UnitBadOff')
BROKEN = ('BrokenAnnot',)


def experiment(model):
    """モデルの experiment 注釈の値。注釈の無い AnnotNoExp と壊した BrokenAnnot は AnnotPlain と同じ値を使う。"""
    text = (HERE / f'{"AnnotPlain" if model in ("AnnotNoExp", "BrokenAnnot") else model}.mo').read_text(encoding='utf-8')
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in re.search(r'experiment\(([^)]*)\)', text).group(1).split(','))}
    return {'stop_time': kv['StopTime'], 'tolerance': kv['Tolerance'], 'intervals': int(round((kv['StopTime'] - kv['StartTime']) / kv['Interval']))}


def run(model, flags='', **override):
    R.guard(model + flags)
    kw = experiment(model)
    kw.update(override)
    return O.run_language_model(SHARE, model, method='dassl', flags=flags, **kw)


def run_defaults(model, **given):
    R.guard(model + ' defaults')
    kw = {'stop_time': None, 'tolerance': None, 'intervals': None}
    kw.update(given)
    return O.run_language_model(SHARE, model, method=None, defaults=True, **kw)


def clean(s):
    """omc の内部の位置（開発版は、配布元のビルドの絶対パスを含む）を <OMC-SRC> に置き換える。"""
    return re.sub(r'\[/(?:var|opt|usr)/[^\]\n]*?:writable\]', '[<OMC-SRC>:writable]', s)


def g(x):
    return f'{x:.9g}'


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def cols(r):
    return ' '.join(r['result']) if r['result'] else ''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    runs = {}
    counts, accuracy, hide, experiments, overrides, flags_rows, units = [], [], [], [], [], [], []

    def count_row(key, r, flags=''):
        c = r['check']
        counts.append([key, flags, c['equations'] if c['equations'] is not None else '', c['variables'] if c['variables'] is not None else '', r['ok'],
                       r['result'] is not None, g(r['result']['time'][-1]) if r['result'] else '', cols(r)])

    # 1. 部屋の同じ式を、注釈だけ変えて動かす
    for m in ROOM + BROKEN:
        r = run(m)
        runs[m] = r
        count_row(m, r)
        if r['result']:
            res = r['result']
            accuracy.append([m, g(A.room_error(res)), g(res['T'][-1]), g(A.room_exact(res['time'][-1])),
                             g(max(abs(v - A.qloss_exact(t)) for t, v in zip(res['time'], res['Qloss']))) if 'Qloss' in res else ''])
    plain = runs['AnnotPlain']['result']
    for m in ('AnnotRich', 'AnnotHide', 'AnnotEval', 'AnnotNoExp', 'AnnotVendor'):
        res = runs[m]['result']
        hide.append([m, '', 'Qloss' in res, A.max_difference(plain, res)])
    r = run('AnnotHide', flags='-ignoreHideResult')
    runs['AnnotHide+ignoreHideResult'] = r
    count_row('AnnotHide', r, '-ignoreHideResult')
    hide.append(['AnnotHide', '-ignoreHideResult', 'Qloss' in r['result'], A.max_difference(plain, r['result'])])
    hide = [[a, b, c, g(d)] for a, b, c, d in hide]

    # 2. experiment の既定
    for case, model, given in (('引数なし', 'AnnotPlain', {}), ('stopTime だけ 10000', 'AnnotPlain', {'stop_time': 10000.0}), ('tolerance だけ 1e-6', 'AnnotPlain', {'tolerance': 1e-6}),
                               ('引数なし', 'AnnotNoExp', {})):
        r = run_defaults(model, **given)
        runs[f'defaults:{model}:{case}'] = r
        o = A.parse_options(r['sim_options'])
        experiments.append([model, case, o.get('startTime', ''), o.get('stopTime', ''), o.get('numberOfIntervals', ''), o.get('tolerance', ''), o.get('method', ''),
                            g(r['result']['time'][-1]) if r['result'] else '', len(r['result']['time']) if r['result'] else ''])

    # 3. Evaluate と -override
    for m in ('AnnotPlain', 'AnnotEval'):
        r = run(m, flags='-override=Q=1000')
        runs[f'{m}+override'] = r
        res = r['result']
        overrides.append([m, 'Q=1000', g(res['T'][-1]), g(A.room_exact(res['time'][-1], 500.0)), g(A.room_exact(res['time'][-1], 1000.0)),
                          'not possible to override' in r['sim_messages'], g(A.room_error(res, 1000.0))])

    # 4. __OpenModelica_simulationFlags
    for m, flags in (('AnnotFlags', ''), ('AnnotPlain', '')):
        r = runs[m]
        o = A.parse_options(r['sim_options'])
        flags_rows.append([m, o.get('simflags', ''), 'STATISTICS' in r['sim_messages'], g(A.room_error(r['result']))])

    # 5. 単位
    plain_u = None
    for m in UNITS + CHECKS:
        kw = {'stop_time': A.USTOP, 'tolerance': 1e-10, 'intervals': int(A.USTOP / A.UINTERVAL)}
        r = run(m, **kw)
        runs[m] = r
        count_row(m, r)
        res = r['result']
        if m == 'UnitRoomPlain':
            plain_u = res
        tset = A.TSET_WRONG if m in ('UnitTrapWrong', 'UnitCheckTrap') else A.TSET_K
        exact_ok = m not in ('UnitCheckBad', 'UnitBadOff')
        diag = r['diag']
        units.append([m, g(res['T'][-1]), g(A.unit_room_exact(A.USTOP, tset)) if exact_ok else '', g(A.unit_room_error(res, tset)) if exact_ok else '',
                      g(A.max_difference(plain_u, res)) if (plain_u is not None and m in UNITS) else '', 'INCONSISTENT' in diag, diag.count('Warning:')])

    write_csv('counts.csv', ['model', 'flags', 'equations', 'variables', 'ok', 'has_result', 'last_time', 'columns'], counts)
    write_csv('accuracy.csv', ['model', 'max_T_error_all_rows', 'T_last', 'T_last_exact', 'max_Qloss_error_all_rows'], accuracy)
    write_csv('hide.csv', ['model', 'flags', 'has_Qloss', 'max_T_difference_vs_AnnotPlain'], hide)
    write_csv('experiment.csv', ['model', 'case', 'startTime', 'stopTime', 'numberOfIntervals', 'tolerance', 'method', 'last_time', 'rows'], experiments)
    write_csv('override.csv', ['model', 'override', 'T_last', 'T_last_exact_Q500', 'T_last_exact_Q1000', 'warned_not_possible', 'max_T_error_vs_Q1000'], overrides)
    write_csv('flags.csv', ['model', 'simflags', 'statistics_in_messages', 'max_T_error_all_rows'], flags_rows)
    write_csv('units.csv', ['model', 'T_last', 'T_last_exact', 'max_T_error_all_rows', 'max_T_difference_vs_UnitRoomPlain', 'inconsistent_warning', 'warnings'], units)
    diag = {}
    for key in BROKEN + ('AnnotUsesOld', 'AnnotUsesNone', 'UnitCheckBad', 'UnitCheckString', 'UnitBadOff', 'UnitCheckTrap'):
        r = runs[key]
        c = r['check']
        diag[key] = {'omc': r['omc'], 'check_text': clean(r['check_text']), 'diag': clean(r['diag']), 'stages': {k: clean(v) for k, v in r['stages'].items()},
                     'sim_messages': clean(r['sim_messages'])[:1200], 'equations': c['equations'], 'variables': c['variables'], 'ok': r['ok'],
                     'produced_result': r['result'] is not None}
    diag['AnnotEval+override'] = {'omc': runs['AnnotEval+override']['omc'], 'sim_messages': clean(runs['AnnotEval+override']['sim_messages'])[:1200]}
    (OUT / 'diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    prov = {
        'omc': O.omc_version(), 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/annot/refresh_language_annot.py',
        'models': 'src/Modelica/language-experiments/annot/*.mo',
        'explicit_run': {'method': 'dassl', 'note': 'tolerance, stop time and interval are read from the experiment annotation of each model (AnnotNoExp, which has none, takes those of AnnotPlain)'},
        'default_run': {'method': 'not passed', 'note': 'the experiment.csv runs pass no stopTime, tolerance or numberOfIntervals (omc_run defaults=True), so omc takes the experiment annotation or its own default; the method is also left to omc'},
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). The models of this session are run on 1.27.2 by the openmodelica job of CI after the merge into main',
        'dassl_warning': 'this version warns that dassl is deprecated (use ida); the run still works',
        'unit_checking': 'the UnitCheck* models switch it on with the annotation __OpenModelica_commandLineOptions = "--unitChecking"; UnitBadOff has the same unit error without it',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
