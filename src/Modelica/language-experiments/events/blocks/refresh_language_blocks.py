#!/usr/bin/env python3
"""手元の omc で MSL の部品でサーモスタットを組む例（events/blocks/、language L3-8）を実行し、記録を data/language-events/blocks/ に書く（S286）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/events/blocks/refresh_language_blocks.py
- omc を呼ぶのは omc_run の run_language_model と query_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- method は dassl、許容誤差・区間数はモデルの experiment 注釈と同じ値。統計は -lv=LOG_STATS から読む（版・ソルバーで変わる）
- 書くのは blocks_runs.csv・blocks_switches.csv・blocks_complex.csv・blocks_diag.json・msl_blocks.csv・msl_blocks_lines.csv・provenance.json。試験は書いた記録を読むだけで、omc を呼ばない
- MSL の部品の数は omc の getClassNames・getClassInformation で数える（Modelica 4.1.0 を loadModel したもの）。行番号の注記は、手元の写しの本文と照らして確かめる
"""
import csv
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/arrays'))
import analysis as A  # noqa: E402  compare_results・jump_time_errors（L2-12）
import language_events as E  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() を使う（実行はしない）

OUT = ROOT / 'data/language-events/blocks'
SHARE = 'events/blocks'
STATS = '-lv=LOG_STATS'
# (モデル, mods, 入切の列, T の初期値, 初期の入切（None なら T < Tlow）, Tlow, Thigh)。BlkHyst の列は Not の出力（ヒーターが入のとき真）
THERMO = (('BlkHyst', '', 'heaterOn.y', 0.0, None, 3.0, 6.0),
          ('BlkHyst', 'T0=4.5', 'heaterOn.y', 4.5, True, 3.0, 6.0),
          ('BlkHyst', 'T0=4.5,hyst.pre_y_start=true', 'heaterOn.y', 4.5, False, 3.0, 6.0),
          ('BlkOnOff', '', 'ctrl.y', 0.0, None, 3.0, 6.0),
          ('BlkOnOff', 'T0=4.5', 'ctrl.y', 4.5, False, 3.0, 6.0),
          ('BlkOnOff', 'T0=4.5,ctrl.pre_y_start=true', 'ctrl.y', 4.5, True, 3.0, 6.0),
          ('BlkOnOff', 'band=1', 'ctrl.y', 0.0, None, 4.0, 5.0))
# (モデル, mods, 出力の上限 W。None は制限なし)
PCTRL = (('BlkLimiter', '', 500.0), ('BlkLimiter', 'lim.strict=true', 500.0), ('BlkPBlocks', '', None), ('BlkMinMax', '', 500.0), ('BlkMinMax', 'Qmax=1e9,Qmin=-1e9', None))
BROKEN = ('BrokenBlkBand', 'BrokenBlkType', 'BrokenBlkComplex')
OMC_RUNS = 0


def run(share, model, mods=''):
    global OMC_RUNS
    R.guard(model + mods)
    path = ROOT / 'src/Modelica/language-experiments' / share / f'{model}.mo'
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in re.search(r'experiment\(([^)]*)\)', path.read_text(encoding='utf-8')).group(1).split(','))}
    OMC_RUNS += 1
    return O.run_language_model(share, model, mods=mods, stop_time=kv['StopTime'], tolerance=kv['Tolerance'],
                                intervals=int(round((kv['StopTime'] - kv['StartTime']) / kv['Interval'])), method='dassl', flags=STATS)


def clean(s):
    return re.sub(r'\[/(?:var|opt|usr)/[^\]\n]*?:writable\]', '[<OMC-SRC>:writable]', s)


def g(x):
    return f'{x:.9g}'


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([list(r) + [''] * (len(columns) - len(r)) for r in rows])      # 比べない行の列は空


def switch_times(res, col):
    """入切の変数が変わった行の (時刻, 'on'|'off')。時刻 0 の行は数えない。"""
    t, v = res['time'], res[col]
    return [(t[i], 'on' if v[i] == 1.0 else 'off') for i in range(1, len(t)) if v[i] != v[i - 1] and t[i] > 0]


def query(statements):
    global OMC_RUNS
    R.guard('query')
    OMC_RUNS += 1
    return O.query_language_model(SHARE, 'BlkHyst', ['loadModel(Modelica, {"4.1.0"})'] + statements)['outputs'][1:]


def names_of(text):
    return [n.strip() for n in text.strip().strip('{}').split(',') if n.strip()]


def msl_rows():
    """Modelica.Blocks の下の部品（Blocks.<package> の直下と、その中の package の直下）を omc で数える。[(package, parent, name, restriction, partial, line)]"""
    top = list(E.BLOCK_PACKAGES) + ['Examples']
    out = query([f'getClassNames(Modelica.Blocks.{p})' for p in top])
    rows, subs = [], []
    infos = query([f'getClassInformation(Modelica.Blocks.{p}.{n})' for p, o in zip(top, out) for n in names_of(o)])
    flat = [(p, n) for p, o in zip(top, out) for n in names_of(o)]
    for (p, n), info in zip(flat, infos):
        kind, partial, line = E.parse_class_info(info)
        rows.append((p, '', n, kind, partial, line))
        if kind == 'package':
            subs.append((p, n))
    if subs:
        out2 = query([f'getClassNames(Modelica.Blocks.{p}.{n})' for p, n in subs])
        flat2 = [(p, n, c) for (p, n), o in zip(subs, out2) for c in names_of(o)]
        infos2 = query([f'getClassInformation(Modelica.Blocks.{p}.{n}.{c})' for p, n, c in flat2])
        for (p, n, c), info in zip(flat2, infos2):
            kind, partial, line = E.parse_class_info(info)
            rows.append((p, n, c, kind, partial, line))
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bad = E.check_block_anchors(Path.home() / '.openmodelica/libraries')
    assert not bad, bad
    runs, switches, diag, complex_rows = [], [], {}, []
    ref_run = run('events', 'ThermoWhen')
    ref = ref_run['result']
    rst = E.parse_stats(ref_run['sim_messages'])
    runs.append(['ThermoWhen', '', ref_run['check']['equations'], ref_run['check']['variables'], ref_run['ok'], True, len(ref['time']), rst['state_events'], rst['time_events'], rst['steps'],
                 g(max(abs(v - E.temperature(t)) for t, v in zip(ref['time'], ref['T']))), 'thermostat', g(ref['onTime'][-1]), g(E.on_time(E.STOP)), '', '', '', '', '', '', ''])
    for model, mods, col, t0, on0, lo, hi in THERMO:
        r = run(SHARE, model, mods)
        res = r['result']
        st = E.parse_stats(r['sim_messages'])
        c = r['check']
        label = model + (f'({mods})' if mods else '')
        got = switch_times(res, col)
        exact_sw = E.switch_times(lo, hi, E.STOP, t0, on0)
        sw_err = max((abs(a[0] - b[0]) for a, b in zip(got, exact_sw)), default=0.0)
        t_err = max(abs(v - E.temperature(t, lo, hi, t0, on0)) for t, v in zip(res['time'], res['T']))
        vs = ('', '', '', '', '', '')
        if (model, mods) in (('BlkHyst', ''), ('BlkOnOff', '')):         # ThermoWhen との比べ方は analysis.compare_results（L2-12）。事象の時刻の 1e-6 s 以内は同じ事象の行
            alias = {**res, 'heater': res[col]}
            kw = dict(time_tol=1e-6, hold=('heater',))
            new_side = A.compare_results(ref, alias, ['T', 'onTime', 'heater'], at='new', **kw)
            both = A.compare_results(ref, alias, ['T', 'onTime', 'heater'], at='both', **kw)
            jumps = A.jump_time_errors(ref, alias, 'heater', 1e-6)
            vs = (new_side.compared, g(new_side.diff['T'].max), g(new_side.diff['onTime'].max), g(both.diff['T'].max), g(both.diff['heater'].max), g(max(jumps)))
        runs.append([model, mods, c['equations'], c['variables'], r['ok'], True, len(res['time']), st['state_events'], st['time_events'], st['steps'], g(t_err),
                     'thermostat', g(res['onTime'][-1]), g(E.on_time(E.STOP, lo, hi, t0, on0)), len(got), len(exact_sw), g(sw_err), int(res[col][0]), *vs])
        for i, ((t_omc, k), (t_ref, _)) in enumerate(zip(got, exact_sw), 1):
            switches.append([model, mods, i, k, g(t_omc), g(t_ref)])
        diag[label] = {'omc': r['omc'], 'check_text': clean(r['check_text']), 'diag': clean(r['diag']), 'sim_messages': clean(r['sim_messages'])[:600], 'columns': len(res)}
    for model, mods, qmax in PCTRL:
        r = run(SHARE, model, mods)
        res = r['result']
        st = E.parse_stats(r['sim_messages'])
        c = r['check']
        label = model + (f'({mods})' if mods else '')
        t_err = max(abs(v - E.p_control_exact(t, qmax=qmax)) for t, v in zip(res['time'], res['T']))
        runs.append([model, mods, c['equations'], c['variables'], r['ok'], True, len(res['time']), st['state_events'], st['time_events'], st['steps'], g(t_err),
                     'p_control' + ('' if qmax is None else f' limit {qmax:g}'), '', '', '', '', '', '', '', '', ''])
        diag[label] = {'omc': r['omc'], 'check_text': clean(r['check_text']), 'diag': clean(r['diag']), 'sim_messages': clean(r['sim_messages'])[:600], 'columns': len(res)}
    r = run(SHARE, 'BlkComplex')
    res, c = r['result'], r['check']
    for k, w in enumerate((1e-5, 1e-4, 1e-3), 1):
        h, gain, phase = E.rc_response(w)
        cf_gain, cf_phase = E.rc_closed_form(w)
        complex_rows.append([k, g(w), g(res[f'gain{k}'][-1]), g(res[f'phase{k}'][-1]), g(gain), g(phase), g(cf_gain), g(cf_phase), g(h[0]), g(h[1])])
    runs.append(['BlkComplex', '', c['equations'], c['variables'], r['ok'], True, len(res['time']), '', '', '', g(max(max(abs(res[f'gain{k}'][-1] - E.rc_closed_form(w)[0]), abs(res[f'phase{k}'][-1] - E.rc_closed_form(w)[1])) for k, w in ((1, 1e-5), (2, 1e-4), (3, 1e-3)))),
                 'rc_closed_form', '', '', '', '', '', '', '', '', ''])
    diag['BlkComplex'] = {'omc': r['omc'], 'check_text': clean(r['check_text']), 'diag': clean(r['diag']), 'columns': len(res), 'rebuilt': {'reBack': res['reBack'][-1], 'imBack': res['imBack'][-1]}}
    for model in BROKEN:
        r = run(SHARE, model)
        c = r['check']
        res = r['result']
        runs.append([model, '', c['equations'] if c['equations'] is not None else '', c['variables'] if c['variables'] is not None else '', r['ok'], res is not None, '', '', '', '', '',
                     '', '', '', '', '', '', '', '', '', ''])
        diag[model] = {'omc': r['omc'], 'check_text': clean(r['check_text']), 'diag': clean(r['diag'])[:1500], 'stages': {k: clean(v)[:1500] for k, v in r['stages'].items()},
                       'sim_messages': clean(r['sim_messages'])[:900], 'ok': r['ok'], 'produced_result': res is not None, 'check_completed': c['completed']}
    write_csv('blocks_runs.csv', ['model', 'mods', 'equations', 'variables', 'ok', 'has_result', 'rows', 'state_events', 'time_events', 'steps', 'max_T_error_all_rows', 'reference', 'onTime_end', 'onTime_end_exact',
                                  'switchings', 'switchings_exact', 'max_switch_time_error', 'on_at_start', 'compared_vs_ThermoWhen', 'max_T_diff_vs_ThermoWhen', 'max_onTime_diff_vs_ThermoWhen', 'max_T_diff_both_sides_vs_ThermoWhen', 'max_heater_diff_vs_ThermoWhen', 'max_jump_time_diff_vs_ThermoWhen'], runs)
    write_csv('blocks_switches.csv', ['model', 'mods', 'index', 'direction', 'omc_time', 'exact_time'], switches)
    write_csv('blocks_complex.csv', ['k', 'w', 'gain_omc', 'phase_omc', 'gain_cdiv', 'phase_cdiv', 'gain_closed', 'phase_closed', 'H_re', 'H_im'], complex_rows)
    (OUT / 'blocks_diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    rows = msl_rows()
    write_csv('msl_blocks.csv', ['package', 'parent', 'name', 'restriction', 'partial', 'line'], [(p, a, n, k, int(pt), ln) for p, a, n, k, pt, ln in rows])
    write_csv('msl_blocks_lines.csv', ['key', 'file', 'line', 'text'], E.BLOCK_ANCHORS)
    prov = {'omc': O.omc_version(), 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
            'command': 'python3 src/Modelica/language-experiments/events/blocks/refresh_language_blocks.py', 'models': 'src/Modelica/language-experiments/events/blocks/*.mo',
            'omc_runs': OMC_RUNS,
            'explicit_run': {'method': 'dassl', 'flags': STATS, 'note': 'tolerance, stop time and interval are read from the experiment annotation of each model'},
            'msl_counts': 'getClassNames and getClassInformation of omc on Modelica 4.1.0 (loadModel); msl_blocks_lines.csv holds the line and the text that was on it in the local copy Modelica 4.1.0+maint.om and Complex 4.1.0+maint.om',
            'not_run_with': 'omc 1.27.2 (the version the book and CI pin). The models of this session are run on 1.27.2 by the openmodelica job of CI after the merge into main',
            'statistics': 'state events and steps are read from the -lv=LOG_STATS output; the wording and the numbers can differ in another version or solver'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT.relative_to(ROOT), 'omc runs', OMC_RUNS, 'msl classes', len(rows))


if __name__ == '__main__':
    main()
