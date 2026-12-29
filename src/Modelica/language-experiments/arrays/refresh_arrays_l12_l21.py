#!/usr/bin/env python3
"""手元の omc で arrays の L1-2・L2-1 の例を実行し、記録を data/language-arrays/ に足す（S255）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/arrays/refresh_arrays_l12_l21.py
- L1-1 の記録（refresh_language_arrays.py が書く 8 ファイルと provenance.json）は 1 行も変えない。ここが書くのは l12_*・l21_*・provenance_s255.json だけ
- omc を呼ぶのは omc_run.run_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- 実行の method・tolerance・区間数はモデルの experiment 注釈と同じ値。omc のメッセージの絶対パスは <REPO>・<MSL>・<TMP> に置き換えてから書く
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
sys.path.insert(0, str(HERE))
import arrays as A  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() と write_csv() を使う（実行はしない）

OUT = ROOT / 'data/language-arrays'
SHARE = 'arrays'


def experiment(model):
    text = (HERE / f'{model}.mo').read_text(encoding='utf-8')
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in re.search(r'experiment\(([^)]*)\)', text).group(1).split(','))}
    return dict(stop_time=kv['StopTime'], tolerance=kv['Tolerance'], intervals=int(round((kv['StopTime'] - kv['StartTime']) / kv['Interval'])))


def run(model, mods='', simulate=True, flags=''):
    R.guard(model + mods)
    kw = experiment(model) if simulate else {}
    return O.run_language_model(SHARE, model, mods=mods, simulate=simulate, flags=flags, **kw)


def g(x):
    return f'{x:.6e}'


def diag_entry(r, produced=None):
    c = r['check']
    return {'omc': r['omc'], 'check_text': r['check_text'], 'diag': r['diag'], 'equations': c['equations'], 'variables': c['variables'], 'too_few': c['too_few'],
            'too_many': c['too_many'], 'completed': c['completed'], 'ok': r['ok'], 'produced_result': r['result'] is not None if produced is None else produced}


def last(result):
    return {k: v[-1] for k, v in result.items()}


def main():
    version = O.omc_version()

    # ---- L1-2 ----
    counts = []
    for model, mods, pred in (('LayerTable', '', (3, 3)), ('LayerFlat', '', (3, 3)), ('NodeRecord', '', (2, 2)), ('EnumProbe', '', (6, 6)), ('TypeMinViolated', '', (2, 2))):
        c = run(model, mods, simulate=False)['check']
        counts.append([model, mods, c['equations'], c['variables'], *pred])
    R.write_csv('l12_counts.csv', ['model', 'mods', 'equations', 'variables', 'predicted_equations', 'predicted_variables'], counts)

    table = run('LayerTable')['result']
    flat = run('LayerFlat')['result']
    errs = A.layer_errors(table)
    R.write_csv('l12_layers.csv', ['material', 'tau_s', 'max_error_vs_exact'], [[m, f'{A.layer_tau(m):.1f}', g(errs[m])] for m in A.LAYERS])
    R.write_csv('l12_styles.csv', ['pair', 'max_diff_all_rows'], [['LayerTable vs LayerFlat', g(A.layer_flat_diff(table, flat))]])
    R.write_csv('l12_profile.csv', ['time_s', *[f'T_{m}' for m in A.LAYERS], *[f'exact_{m}' for m in A.LAYERS]],
                [[f'{t:.0f}', *[f'{table[f"T[Material.{m}]"][i]:.9g}' for m in A.LAYERS], *[f'{A.layer_exact(m, t):.9g}' for m in A.LAYERS]] for i, t in enumerate(table['time'])])

    values = []
    a = last(run('NodeRecord')['result'])
    values += [['NodeRecord a.T', f"{a['a.T']:.9g}"], ['NodeRecord a.q', f"{a['a.q']:.9g}"]]
    e = last(run('EnumProbe')['result'])
    values += [[f'EnumProbe {k}', f'{e[k]:.9g}'] for k in ('idx', 'back', 'earlier', 'isWood', 'kSel', 'kSum')]
    tm = run('TypeMinViolated')
    values += [['TypeMinViolated y', f"{last(tm['result'])['y']:.9g}"], ['TypeMinViolated ok', str(tm['ok'])]]
    # 観察（原因は未確認）: 列挙値を派生クラスの修飾で替えると、k[m] が元の値のままになった。ソースの既定を替えたときは 0.12
    w = last(run('EnumProbe', mods='m=EnumProbe.Material.Wood')['result'])
    values += [['EnumProbe derived m=Wood idx', f"{w['idx']:.9g}"], ['EnumProbe derived m=Wood kSel', f"{w['kSel']:.9g}"]]
    R.write_csv('l12_values.csv', ['name', 'value'], values)

    d12 = {m: diag_entry(run(m, simulate=True)) for m in ('BrokenRecordHalf', 'BrokenEnumIndex', 'BrokenEnumCompare', 'TypeMinViolated')}
    (OUT / 'l12_diag.json').write_text(json.dumps(d12, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    # ---- L2-1 ----
    counts = []
    for n in (2, 4, 8, 16):
        c = run('WallSlice', f'N={n}', simulate=False)['check']
        counts.append(['WallSlice', f'N={n}', c['equations'], c['variables'], n, n])
    for n in (1, 2, 4, 8):
        c = run('WallIfN', f'N={n}', simulate=False)['check']
        counts.append(['WallIfN', f'N={n}', c['equations'], c['variables'], n, n])
    for gain, pred in (('true', 11), ('false', 9)):
        c = run('CondLoad', f'withGain={gain}', simulate=False)['check']
        counts.append(['CondLoad', f'withGain={gain}', c['equations'], c['variables'], pred, pred])
    for model, pred in (('SliceProbe', 11), ('SliceEnd', 5), ('SizeInferred', 4)):
        c = run(model, simulate=False)['check']
        counts.append([model, '', c['equations'], c['variables'], pred, pred])
    R.write_csv('l21_counts.csv', ['model', 'mods', 'equations', 'variables', 'predicted_equations', 'predicted_variables'], counts)

    walls = []
    for n in (8, 16):
        direct = run('WallDirect', f'N={n}')['result']
        sl = run('WallSlice', f'N={n}')['result']
        walls.append(['WallSlice vs WallDirect', n, g(A.max_diff_cells(sl, direct, n)), g(A.errors(sl)['solver'])])
    direct8 = run('WallDirect', 'N=8')['result']
    if8 = run('WallIfN', 'N=8')['result']
    walls.append(['WallIfN vs WallDirect', 8, g(A.max_diff_cells(if8, direct8, 8)), g(A.errors(if8)['solver'])])
    one = run('WallIfN', 'N=1')['result']
    walls.append(['WallIfN N=1 vs exact single cell', 1, g(max(abs(v - A.single_cell_exact(t)) for t, v in zip(one['time'], one['T[1]']))), ''])
    R.write_csv('l21_walls.csv', ['pair', 'N', 'max_diff_all_rows', 'solver_error_vs_ode_exact'], walls)

    cond = []
    prof = {}
    for gain in (True, False):
        r = run('CondLoad', f'withGain={str(gain).lower()}')
        prof[gain] = r['result']
        cond.append([str(gain).lower(), r['check']['equations'], r['check']['variables'], g(A.cond_max_error(r['result'], gain))])
    R.write_csv('l21_cond.csv', ['withGain', 'equations', 'variables', 'max_error_vs_exact'], cond)
    R.write_csv('l21_cond_profile.csv', ['time_s', 'T_gain', 'T_nogain', 'exact_gain', 'exact_nogain'],
                [[f'{t:.0f}', f"{prof[True]['room.T'][i]:.9g}", f"{prof[False]['room.T'][i]:.9g}", f'{A.cond_exact(t, True):.9g}', f'{A.cond_exact(t, False):.9g}'] for i, t in enumerate(prof[True]['time'])])

    vals = []
    for model in ('SliceProbe', 'SliceEnd', 'SizeInferred'):
        r = last(run(model)['result'])
        vals += [[f'{model} {k}', f'{v:.9g}'] for k, v in sorted(r.items()) if k != 'time' and not k.startswith('der(')]
    R.write_csv('l21_values.csv', ['name', 'value'], vals)

    base = run('WallSlice')['result']
    ov = []
    for flag in ('-override=N=16', '-override=Tleft=2'):
        r = run('WallSlice', flags=flag)
        res = r['result']
        ncols = sum(1 for k in res if re.fullmatch(r'T\[\d+\]', k))
        ratio = max(abs(res[f'T[{i}]'][j] - 2 * base[f'T[{i}]'][j]) for i in range(1, ncols + 1) for j in range(len(base['time']))) if flag.endswith('Tleft=2') else ''
        ov.append([flag, ncols, str('structural' in r['sim_messages']), g(ratio) if ratio != '' else ''])
    R.write_csv('l21_override.csv', ['flag', 'T_columns_in_result', 'message_says_structural', 'max_abs_T_minus_2_T_base_all_rows'], ov)

    d21 = {}
    for model, mods in (('BrokenSliceSize', ''), ('BrokenVarSize', ''), ('BrokenCondRef', 'withGain=false'), ('BrokenCondRef', 'withGain=true'), ('BrokenIfVarying', '')):
        d21[model + (f'({mods})' if mods else '')] = diag_entry(run(model, mods))
    (OUT / 'l21_diag.json').write_text(json.dumps(d21, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    prov = {
        'omc': version, 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/arrays/refresh_arrays_l12_l21.py',
        'about': 'records of L1-2 and L2-1 (S255). The records of L1-1 (provenance.json and the files that refresh_language_arrays.py writes) are not touched',
        'explicit_run': {'method': 'dassl', 'note': 'tolerance, stop time and interval are read from the experiment annotation of each model; the method is passed to simulate'},
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). To be confirmed by the openmodelica job of CI after the merge into main (the run number is written in the work log by the parent)',
        'diag_1_27_2': 'the text of the diagnostics of the broken models in 1.27.2 is not available: the capture of getErrorString() was empty in the CI run of S252/S253 (unconfirmed)',
        'observation_unconfirmed_cause': 'EnumProbe with the enumeration parameter changed through a derived class (loadString "model E = EnumProbe(m = EnumProbe.Material.Wood);") gave Integer(m) = 3 but k[m] = 1.4 (the value for Concrete); with Wood as the default in the source k[m] = 0.12. Cause not investigated; the pages do not change an enumeration through a derived class',
        'dassl_warning': 'this version warns that dassl is deprecated (use ida); the run still works',
    }
    (OUT / 'provenance_s255.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
