#!/usr/bin/env python3
"""手元の omc で arrays の L2-2（関数の規則）の例を実行し、記録を data/language-arrays/ に足す（S263）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/arrays/refresh_arrays_l22.py
- L1-1・L1-2・L2-1 の記録（refresh_language_arrays.py・refresh_arrays_l12_l21.py が書くファイル）は 1 行も変えない。ここが書くのは l22_*・provenance_s263.json だけ
- omc を呼ぶのは omc_run.run_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- 実行の method・tolerance・区間数はモデルの experiment 注釈と同じ値。omc のメッセージの絶対パスは <REPO>・<MSL>・<TMP>、開発版の内部の位置は <OMC-SRC> に置き換える
"""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(HERE))
import arrays as A  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() と write_csv() を使う（実行はしない）

OUT = ROOT / 'data/language-arrays'
SHARE = 'arrays'

GOOD = ('FnWallG', 'FnRecord', 'FnDefaults', 'FnInterp')
VERSION_DEPENDENT = ('FnRecordOut', 'FnRecordCopy', 'FnArrayOut', 'FnVector', 'FnInline', 'FnHoldSmooth', 'FnHoldRamp', 'FnHoldNoDer', 'FnHoldInterp', 'FnHoldExtDer', 'FnHoldExt', 'FnUnset', 'WarnFnImpure')
BROKEN = ('BrokenFnType', 'BrokenFnEq', 'BrokenFnInput', 'BrokenFnArgs', 'BrokenFnSlot', 'BrokenFnDer', 'BrokenFnWhen', 'BrokenFnTime')
PREDICTED = {'FnWallG': 2, 'FnRecord': 6, 'FnRecordOut': 6, 'FnRecordCopy': 6, 'FnDefaults': 3, 'FnInline': 3, 'FnInterp': 1, 'FnArrayOut': 4, 'FnVector': 3,
             'FnHoldSmooth': 2, 'FnHoldRamp': 2, 'FnHoldNoDer': 2, 'FnHoldInterp': 2, 'FnHoldExt': 2, 'FnHoldExtDer': 2, 'FnUnset': 1, 'WarnFnImpure': 1}


def experiment(model):
    text = (HERE / f'{model}.mo').read_text(encoding='utf-8')
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in re.search(r'experiment\(([^)]*)\)', text).group(1).split(','))}
    return dict(stop_time=kv['StopTime'], tolerance=kv['Tolerance'], intervals=int(round((kv['StopTime'] - kv['StartTime']) / kv['Interval'])))


def clean(s):
    """omc の内部の位置（開発版は、配布元のビルドの絶対パスを含む）を <OMC-SRC> に置き換える。"""
    return re.sub(r'\[/(?:var|opt|usr)/[^\]\n]*?:writable\]', '[<OMC-SRC>:writable]', s)


def run(model):
    R.guard(model)
    r = O.run_language_model(SHARE, model, **experiment(model))
    r['diag'] = clean(r['diag'])
    r['check_text'] = clean(r['check_text'])
    return r


def g(x):
    return f'{x:.6e}'


def diag_entry(r):
    c = r['check']
    return {'omc': r['omc'], 'check_text': r['check_text'], 'diag': r['diag'], 'equations': c['equations'], 'variables': c['variables'],
            'completed': c['completed'], 'ok': r['ok'], 'produced_result': r['result'] is not None}


def main():
    version = O.omc_version()
    runs = {m: run(m) for m in GOOD + VERSION_DEPENDENT + BROKEN}

    R.write_csv('l22_counts.csv', ['model', 'equations', 'variables', 'predicted_equations', 'predicted_variables'],
                [[m, runs[m]['check']['equations'], runs[m]['check']['variables'], n, n] for m, n in PREDICTED.items()])

    err = []
    r = runs['FnWallG']['result']
    err += [['FnWallG', k, g(v)] for k, v in A.fn_wall_errors(r).items()]
    err += [['FnRecord', k, g(v)] for k, v in A.fn_record_errors(runs['FnRecord']['result']).items()]
    err += [['FnRecordOut', k, g(v)] for k, v in A.fn_record_errors(runs['FnRecordOut']['result']).items()]
    err += [['FnRecordCopy', k, g(v)] for k, v in A.fn_record_errors(runs['FnRecordCopy']['result']).items()]
    for m in ('FnDefaults', 'FnInline'):
        err += [[m, k, g(v)] for k, v in A.fn_defaults_errors(runs[m]['result']).items()]
    err += [['FnVector', f'p[{k}]', g(v)] for k, v in A.fn_vector_errors(runs['FnVector']['result']).items()]
    err.append(['FnInterp', 'T', g(A.fn_interp_error(runs['FnInterp']['result']))])
    res = runs['FnArrayOut']['result']
    err.append(['FnArrayOut', 'T', g(max(abs(v - A.fn_first_order(A.wall_g(A.FN_D3, A.FN_K3), A.FN_C, t)) for t, v in zip(res['time'], res['T'])))])
    R.write_csv('l22_errors.csv', ['model', 'quantity', 'max_error_vs_exact_all_rows'], err)

    inl, dfl = runs['FnInline']['result'], runs['FnDefaults']['result']
    R.write_csv('l22_inline.csv', ['column', 'max_diff_all_rows'], [[c, g(max(abs(a - b) for a, b in zip(inl[c], dfl[c])))] for c in ('pDefault', 'pNamed', 'pFull')])

    hold = []
    for m, f in (('FnHoldSmooth', A.hold_smooth), ('FnHoldRamp', A.hold_ramp), ('FnHoldNoDer', A.hold_ramp), ('FnHoldInterp', A.hold_table), ('FnHoldExtDer', A.hold_erf)):
        e = A.hold_errors(runs[m]['result'], f)
        hold.append([m, 'yes', g(e['T']), g(e['Q']), e['rows_Q']])
    hold.append(['FnHoldExt', 'no', '', '', ''])
    R.write_csv('l22_hold.csv', ['model', 'produced_result', 'max_T_error', 'max_Q_error', 'rows_Q'], hold)

    cp = runs['FnRecordCopy']['result']
    cl = runs['FnRecordOut']['result']
    R.write_csv('l22_values.csv', ['name', 'value'],
                [['FnRecordOut Gt', f"{cl['Gt'][-1]:.9g}"], ['FnRecordOut Ct', f"{cl['Ct'][-1]:.9g}"], ['FnRecordCopy Gt', f"{cp['Gt'][-1]:.9g}"], ['FnRecordCopy Ct', f"{cp['Ct'][-1]:.9g}"],
                 ['FnArrayOut R[1]', f"{runs['FnArrayOut']['result']['R[1]'][-1]:.9g}"], ['FnArrayOut R[2]', f"{runs['FnArrayOut']['result']['R[2]'][-1]:.9g}"],
                 ['FnArrayOut R[3]', f"{runs['FnArrayOut']['result']['R[3]'][-1]:.9g}"]])

    d = {m: diag_entry(runs[m]) for m in ('BrokenFnType', 'BrokenFnEq', 'BrokenFnInput', 'BrokenFnArgs', 'BrokenFnSlot', 'BrokenFnDer', 'BrokenFnWhen', 'BrokenFnTime', 'WarnFnImpure', 'FnUnset', 'FnHoldExt')}
    (OUT / 'l22_diag.json').write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    cols = {m: sorted(runs[m]['result']) for m in GOOD + VERSION_DEPENDENT if runs[m]['result'] is not None}
    prov = {
        'omc': version, 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/arrays/refresh_arrays_l22.py',
        'about': 'records of L2-2 (S263). The records of L1-1, L1-2 and L2-1 are not touched',
        'explicit_run': {'method': 'dassl', 'note': 'tolerance, stop time and interval are read from the experiment annotation of each model; the method is passed to simulate'},
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). Not run before the merge into main',
        'columns_of_result_csv_this_version': cols,
        'observation_unconfirmed_cause': 'FnRecordCopy (function body: half := lay; half.d := lay.d / 2) returned the thickness of the input unchanged in this version (Gt = G, Ct = C); the constructor form (FnRecordOut) and a field-by-field copy returned the halved thickness. Cause not investigated; 1.27.2 not run',
    }
    (OUT / 'provenance_s263.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
