#!/usr/bin/env python3
"""手元の omc で状態機械の例（events/sm/、language L3-1）を実行し、記録を data/language-events/sm_*.* に書く（S272）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/events/sm/refresh_language_sm.py
- omc を呼ぶのは omc_run.run_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- method は dassl、許容誤差・区間数はモデルの experiment 注釈と同じ値。統計は -lv=LOG_STATS から読む（版・ソルバーで変わる）
- 書くのは sm_runs.csv・sm_switches.csv・sm_diag.json・sm_provenance.json。試験は書いた記録を読むだけで、omc を呼ばない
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
import language_events as E  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() を使う（実行はしない）

OUT = ROOT / 'data/language-events'
SHARE = 'events/sm'
STATS = '-lv=LOG_STATS'
# (モデル, mods, 入切を表す列, 入のときの値, 参照: 連続のサーモスタットか、時計に載ったサーモスタットか)
GOOD = (('SmWhen', '', 'mode', 2.0, None), ('SmStateGraph', '', 'heating.active', 1.0, None), ('SmSpec', '', 'h', 1.0, 1.0), ('SmSpec', 'dt=10', 'h', 1.0, 10.0))
BROKEN = ('BrokenSmNoRoot', 'BrokenSmNoInitial', 'BrokenSmSamePriority', 'BrokenSmNoInitialState', 'BrokenSmNoClock')


def run(model, mods=''):
    R.guard(model + mods)
    text = (HERE / f'{model}.mo').read_text(encoding='utf-8')
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in re.search(r'experiment\(([^)]*)\)', text).group(1).split(','))}
    return O.run_language_model(SHARE, model, mods=mods, stop_time=kv['StopTime'], tolerance=kv['Tolerance'],
                                intervals=int(round((kv['StopTime'] - kv['StartTime']) / kv['Interval'])), method='dassl', flags=STATS)


def clean(s):
    return re.sub(r'\[/(?:var|opt|usr)/[^\]\n]*?:writable\]', '[<OMC-SRC>:writable]', s)


def g(x):
    return f'{x:.9g}'


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def switch_times(res, col, on_value):
    """入切の変数が変わった行の時刻（行の時刻。時計に載った版は tick の時刻。時刻 0 の行の変化（初期化）は数えない）。"""
    t, v = res['time'], res[col]
    return [(t[i], 'on' if v[i] == on_value else 'off') for i in range(1, len(t)) if v[i] != v[i - 1] and t[i] > 0]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    runs, switches, diag = [], [], {}
    for model, mods, col, on_value, dt in GOOD:
        r = run(model, mods)
        res = r['result']
        st = E.parse_stats(r['sim_messages'])
        c = r['check']
        label = model + (f'({mods})' if mods else '')
        if dt is None:
            exact_t, exact_on = E.temperature, E.on_time(E.STOP)
            ref_sw = E.switch_times()
        else:
            exact_t, exact_on = (lambda t, dt=dt: E.clocked_temperature(t, dt)), E.clocked_on_time(E.STOP, dt)
            ref_sw = E.clocked_switch_times(dt)
        got = switch_times(res, col, on_value)
        cont = E.switch_times()
        runs.append([model, mods, c['equations'], c['variables'], r['ok'], True, len(res['time']), st['state_events'], st['steps'],
                     g(max(abs(v - exact_t(t)) for t, v in zip(res['time'], res['T']))), g(max(res['T'])), 'continuous' if dt is None else f'clock {dt:g} s',
                     g(res['onTime'][-1]), g(exact_on), len(got), g(max(abs(a[0] - b[0]) for a, b in zip(got, ref_sw)))])
        for i, ((t_omc, k), (t_ref, k_ref)) in enumerate(zip(got, ref_sw), 1):
            switches.append([model, mods, i, k, g(t_omc), g(cont[i - 1][0]), g(t_ref)])
        diag[label] = {'omc': r['omc'], 'check_text': clean(r['check_text']), 'sim_messages': clean(r['sim_messages'])[:900], 'columns': len(res)}
    for model in BROKEN:
        r = run(model)
        res = r['result']
        c = r['check']
        row = [model, '', c['equations'] if c['equations'] is not None else '', c['variables'] if c['variables'] is not None else '', r['ok'], res is not None]
        if res:
            st = E.parse_stats(r['sim_messages'])
            row += [len(res['time']), st['state_events'], st['steps'], '', g(max(res['T'])), '', g(res['onTime'][-1]), '', '', '']
        else:
            row += [''] * 10
        runs.append(row)
        diag[model] = {'omc': r['omc'], 'check_text': clean(r['check_text']), 'diag': clean(r['diag'])[:1500], 'stages': {k: clean(v)[:1500] for k, v in r['stages'].items()},
                       'sim_messages': clean(r['sim_messages'])[:900], 'ok': r['ok'], 'produced_result': res is not None,
                       'T_max': max(res['T']) if res else None, 'onTime_last': res['onTime'][-1] if res else None}
    write_csv('sm_runs.csv', ['model', 'mods', 'equations', 'variables', 'ok', 'has_result', 'rows', 'state_events', 'steps', 'max_T_error_all_rows', 'T_max', 'reference', 'onTime_end', 'onTime_end_exact',
                              'switchings', 'max_switch_time_error'], runs)
    write_csv('sm_switches.csv', ['model', 'mods', 'index', 'direction', 'omc_time', 'exact_continuous', 'exact_reference'], switches)
    (OUT / 'sm_diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    prov = {'omc': O.omc_version(), 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
            'command': 'python3 src/Modelica/language-experiments/events/sm/refresh_language_sm.py', 'models': 'src/Modelica/language-experiments/events/sm/*.mo',
            'explicit_run': {'method': 'dassl', 'flags': STATS, 'note': 'tolerance, stop time and interval are read from the experiment annotation of each model'},
            'not_run_with': 'omc 1.27.2 (the version the book and CI pin). The models of this session are run on 1.27.2 by the openmodelica job of CI after the merge into main; none of them is required there yet except SmWhen',
            'statistics': 'state events and steps are read from the -lv=LOG_STATS output; the wording and the numbers can differ in another version or solver'}
    (OUT / 'sm_provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
