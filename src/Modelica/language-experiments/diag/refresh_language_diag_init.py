#!/usr/bin/env python3
"""手元の omc で、初期化の例（InitFew・InitOver・InitNonlin・InitAlg・InitStart）を実行し、記録を data/language-diag/ に足す（S270、language L2-9・L3-2）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/diag/refresh_language_diag_init.py
- omc を呼ぶのは omc_run.run_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- 書くのは init_cases.csv・init_values.csv・init_diag.json・provenance_s270.json。既存の記録（counts.csv など）は書き換えない。試験は読むだけで、omc を呼ばない
- `options` は `-d=` の旗（コンパイルの段、setCommandLineOptions）、`flags` は `-lv=` の旗（実行の段、simulate の simflags）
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

# label: (model, mods, edits that stand for the mods in the text of the model file, options (-d=), flags (-lv=))
FIX_TW = ('TW(start = 8)', 'TW(start = 8, fixed = true)')
CASES = {
    'few': ('InitFew', '', [], '', ''),
    'few_fixed': ('InitFew', 'TW(fixed=true)', [FIX_TW], '', ''),
    'few_d': ('InitFew', '', [], '-d=initialization', ''),
    'few_lv': ('InitFew', '', [], '', '-lv=LOG_INIT'),
    'over': ('InitOver', '', [], '', ''),
    'over_start10': ('InitOver', 'T(start=10)', [('T(start = 0, fixed = true)', 'T(start = 10, fixed = true)')], '', ''),
    'over_free': ('InitOver', 'T(fixed=false)', [('fixed = true', 'fixed = false')], '', ''),
    'over_d': ('InitOver', '', [], '-d=initialization', ''),
    'over_lv': ('InitOver', '', [], '', '-lv=LOG_INIT'),
    'nl': ('InitNonlin', '', [], '', ''),
    'nl_nls': ('InitNonlin', '', [], '', '-lv=LOG_NLS'),
    'nl_neg': ('InitNonlin', 'T(start=-300)', [('T(start = 300)', 'T(start = -300)')], '', ''),
    'nl_none': ('InitNonlin', 'Q=-1000', [], '', ''),
    'nl_none_nls': ('InitNonlin', 'Q=-1000', [], '', '-lv=LOG_NLS'),
    'nl_none_init': ('InitNonlin', 'Q=-1000', [], '', '-lv=LOG_INIT'),
    'alg': ('InitAlg', '', [], '', ''),
    'alg_free': ('InitAlg', 'Qh(fixed=false)', [('Qh(start = 0, fixed = true)', 'Qh(start = 0)')], '', ''),
    'alg_tfree': ('InitAlg', 'T(fixed=false)', [('T(start = 0, fixed = true)', 'T(start = 0)')], '', ''),
    'start': ('InitStart', '', [], '', ''),
    'start_fixed': ('InitStart', 'T(fixed=true)', [('T(start = 3)', 'T(start = 3, fixed = true)')], '', ''),
}


def clean(s):
    """omc の内部の位置（開発版のビルドのパス）を <OMC-SRC> に、モデルごとに変わる生成ファイル名（run_06inz.c）を <C-FILE> に置き換える。"""
    s = re.sub(r'\[/(?:var|opt|usr)/[^\]\n]*?:writable\]', '[<OMC-SRC>:writable]', s)
    return re.sub(r'\brun_\w+\.c:\d+:', '<C-FILE>:', s)


def g(x):
    return f'{x:.9g}'


def run(label):
    model, mods, _, options, flags = CASES[label]
    R.guard(label)
    text = (HERE / f'{model}.mo').read_text(encoding='utf-8')
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in re.search(r'experiment\(([^)]*)\)', text).group(1).split(','))}
    return O.run_language_model(SHARE, model, mods=mods, stop_time=kv['StopTime'], tolerance=kv['Tolerance'], intervals=int(round((kv['StopTime'] - kv['StartTime']) / kv['Interval'])),
                                method='dassl', options=options, flags=flags)


def first_last(res, names):
    return {n: (res[n][0], res[n][-1]) for n in names if res is not None and n in res}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    runs = {label: run(label) for label in CASES}
    rows, values, diag = [], [], {}
    for label, r in runs.items():
        model, mods, edits, options, flags = CASES[label]
        bal = D.init_balance_of(model, edits)
        c = r['check']
        res = r['result']
        sim = clean(r['sim_messages'])
        text = clean(r['diag'] + '\n' + sim)
        rows.append([label, model, mods, options, flags, bal['states'], bal['given'], bal['difference'], c['equations'] if c['equations'] is not None else '', c['variables'] if c['variables'] is not None else '',
                     res is not None,
                     'not fully specified' in text, 'over specified' in text, 'inconsistent' in text, 'Assuming fixed start value' in text, 'redundant' in text, 'non-linear system' in text and 'failed' in text])
        diag[label] = {'omc': r['omc'], 'model': model, 'mods': mods, 'options': options, 'flags': flags, 'check_text': clean(r['check_text']), 'stages': {k: clean(v) for k, v in r['stages'].items()},
                       'sim_messages': sim, 'produced_result': res is not None}
    with (OUT / 'init_cases.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['label', 'model', 'mods', 'options', 'flags', 'states', 'given', 'difference', 'equations', 'variables', 'has_result',
                    'says_not_fully', 'says_over', 'says_inconsistent', 'says_assuming_fixed', 'says_redundant', 'says_nls_failed'])
        w.writerows(rows)

    def res(label):
        return runs[label]['result']

    for label in ('few', 'few_fixed', 'few_d', 'few_lv'):
        ta0, tw0 = res(label)['TA'][0], res(label)['TW'][0]
        values += [[f'{label} TA_first', g(ta0)], [f'{label} TW_first', g(tw0)], [f'{label} TA_last', g(res(label)['TA'][-1])], [f'{label} TW_last', g(res(label)['TW'][-1])], [f'{label} der_TA_first', g(res(label)['der(TA)'][0])], [f'{label} der_TW_first', g(res(label)['der(TW)'][0])],
                   [f'{label} max_error_vs_exact_all_rows', g(max(max(abs(a - e[0]), abs(b - e[1])) for t, a, b in zip(res(label)['time'], res(label)['TA'], res(label)['TW']) for e in [D.two_state_exact(t, 3.0, 8.0)]))]]
    for label in ('over_start10', 'over_free'):
        values += [[f'{label} T_first', g(res(label)['T'][0])], [f'{label} max_T_minus_10_all_rows', g(max(abs(v - 10.0) for v in res(label)['T']))]]
    for label in ('nl', 'nl_neg'):
        t0 = res(label)['T'][0]
        values += [[f'{label} T_first', g(t0)], [f'{label} residual_of_T_first', g(D.nonlin_residual(t0))], [f'{label} T_max_minus_min_all_rows', g(max(res(label)['T']) - min(res(label)['T']))]]
    lo, hi = D.nonlin_roots()
    values += [['nl root_negative', g(lo)], ['nl root_positive', g(hi)], ['nl max_residual_for_Q_minus_1000', g(D.nonlin_max_residual(-1000.0))]]
    r = res('alg_free')
    values += [['alg_free T_first', g(r['T'][0])], ['alg_free der_T_first', g(r['der(T)'][0])], ['alg_free Qh_first', g(r['Qh'][0])],
               ['alg_free max_error_T_vs_exact_all_rows', g(max(abs(v - D.alg_exact(t)[0]) for t, v in zip(r['time'], r['T'])))]]
    r = res('alg_tfree')
    values += [['alg_tfree T_first', g(r['T'][0])], ['alg_tfree Qh_first', g(r['Qh'][0])], ['alg_tfree der_T_first', g(r['der(T)'][0])]]
    r = res('start')
    values += [['start T_first', g(r['T'][0])], ['start max_error_vs_exact_T0_0_all_rows', g(max(abs(v - D.room_exact(t, 0.0)) for t, v in zip(r['time'], r['T'])))]]
    with (OUT / 'init_values.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['name', 'value'])
        w.writerows(values)
    (OUT / 'init_diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    prov = {
        'omc': O.omc_version(), 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/diag/refresh_language_diag_init.py',
        'models': f'src/Modelica/language-experiments/diag/Init*.mo (5 models, {len(CASES)} runs with modifications and flags)',
        'explicit_run': {'method': 'dassl', 'note': 'tolerance, stop time and interval are read from the experiment annotation of each model; options (-d=) go to setCommandLineOptions, flags (-lv=) to simulate as simflags'},
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). These models are run on 1.27.2 by the openmodelica job of CI after the merge into main (the run number is written in the work log by the parent)',
        'dassl_warning': 'this version warns that dassl is deprecated (use ida); the run still works',
    }
    (OUT / 'provenance_s270.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
