#!/usr/bin/env python3
"""手元の omc で events の例を実行し、記録を data/language-events/ に書く（S260、language L1-3・L2-7）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/events/refresh_language_events.py
- omc を呼ぶのは omc_run.run_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- 実行の method・tolerance・区間数はモデルの experiment 注釈と同じ値。統計（事象の数・刻み数）は -lv=LOG_STATS の出力から読む
- omc のメッセージの絶対パスは <REPO>・<MSL>・<TMP> に置き換える。診断の上流のビルドのパスは <OMC-SRC> に置き換える
- 書くのは switching.csv・counters.csv・smooth.csv・counts.csv・diag.json・provenance.json。試験は書いた記録を読むだけで、omc を呼ばない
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
import language_events as E  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() を使う（実行はしない）

OUT = ROOT / 'data/language-events'
SHARE = 'events'
BANDS = ((3.0, 6.0), (4.0, 5.0), (4.4, 4.6), (4.45, 4.55))
THERMO = ('ThermoWhen', 'ThermoIfPre', 'ThermoCount', 'ThermoReinit', 'ThermoNoInit', 'ThermoStartOn')
BROKEN = ('BrokenTwoWhens', 'BrokenDerInWhen', 'BrokenNoEventWhen', 'BrokenLoop')
RAMPS = ('RampIf', 'RampMinMax', 'RampNoEvent', 'RampSmooth0', 'RampSmoothStep')
STEPS = ('StepTimeIf', 'StepTimeNoEvent', 'StepTimeSmooth')
STATS = '-lv=LOG_STATS'


def run(model, mods=''):
    R.guard(model + mods)
    text = (HERE / f'{model}.mo').read_text(encoding='utf-8')
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in re.search(r'experiment\(([^)]*)\)', text).group(1).split(','))}
    return O.run_language_model(SHARE, model, mods=mods, stop_time=kv['StopTime'], tolerance=kv['Tolerance'],
                                intervals=int(round((kv['StopTime'] - kv['StartTime']) / kv['Interval'])), method='dassl', flags=STATS)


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


def col(result, name):
    return result[name] if name in result else None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    runs = {}
    switching, counters, smooth, counts = [], [], [], []

    # 1. サーモスタットの幅と、事象の数・入切の数
    for model in ('ThermoWhen', 'ThermoIfPre'):
        for lo, hi in BANDS if model == 'ThermoWhen' else BANDS[:1]:
            mods = '' if (lo, hi) == (E.TLOW, E.THIGH) else f'Tlow={lo:g},Thigh={hi:g}'
            r = run(model, mods)
            runs[(model, mods)] = r
            res = r['result']
            st = E.parse_stats(r['sim_messages'])
            sw, on = E.count_switches(lo, hi)
            switching.append([model, g(lo), g(hi), sw, on, st['state_events'], st['steps'], g(res['onTime'][-1]), g(E.on_time(E.STOP, lo, hi)),
                              g(max(abs(v - E.temperature(t, lo, hi)) for t, v in zip(res['time'], res['T']))),
                              g(max(abs(v - E.on_time(t, lo, hi)) for t, v in zip(res['time'], res['onTime']))), g(E.period(lo, hi)), g(E.duty(lo, hi)), len(res['time'])])

    # 2. 入の数・切り替えの数（edge・change）、reinit のメーター、when の条件が最初から真のとき
    r = run('ThermoCount')
    runs[('ThermoCount', '')] = r
    res = r['result']
    sw, on = E.count_switches()
    counters.append(['ThermoCount nOn_last', col(res, 'nOn')[-1] if col(res, 'nOn') else '', on])
    counters.append(['ThermoCount nSwitch_last', col(res, 'nSwitch')[-1] if col(res, 'nSwitch') else '', sw])
    r = run('ThermoReinit')
    runs[('ThermoReinit', '')] = r
    res = r['result']
    n, e_end = E.energy_meter()
    counters += [['ThermoReinit nReset_last', col(res, 'nReset')[-1], n], ['ThermoReinit E_last', g(res['E'][-1]), g(e_end)],
                 ['ThermoReinit E_max_all_rows', g(max(res['E'])), g(E.E_LIMIT)]]
    for model in ('ThermoNoInit', 'ThermoStartOn'):
        r = run(model)
        runs[(model, '')] = r
        res = r['result']
        st = E.parse_stats(r['sim_messages'])
        counters += [[f'{model} T_max', g(max(res['T'])), g(max(E.temperature(t) for t in res['time'])) if model == 'ThermoStartOn' else '0'],
                     [f'{model} state_events', st['state_events'], '' if model == 'ThermoStartOn' else '0'], [f'{model} onTime_last', g(res['onTime'][-1]), g(E.on_time(E.STOP)) if model == 'ThermoStartOn' else '0']]

    # 3. 壊した例
    for model in BROKEN:
        runs[(model, '')] = run(model)

    # 4. 滑らかな置き換え: 帯（状態による切り替え）と、時刻による切り替え
    for model in RAMPS + STEPS:
        mods_list = ('',) if model != 'StepTimeSmooth' else ('', 'h=400')
        for mods in mods_list:
            r = run(model, mods)
            runs[(model, mods)] = r
            res = r['result']
            st = E.parse_stats(r['sim_messages'])
            h = 400.0 if mods else E.H
            if model in ('RampIf', 'RampMinMax', 'RampNoEvent', 'RampSmooth0'):
                exact = [E.ramp_exact(t) for t in res['time']]
                eq = E.ramp_equilibrium()
            elif model == 'RampSmoothStep':
                exact = E.smoothstep_series(res["time"])
                eq = E.smoothstep_equilibrium()
            elif model == 'StepTimeSmooth':
                exact = [E.smooth_time_exact(t, E.T1, h) for t in res['time']]
                eq = ''
            else:
                exact = [E.step_time_exact(t) for t in res['time']]
                eq = ''
            smooth.append([model, mods, st['state_events'], st['time_events'], st['steps'], st['calls'], st['error_test_failures'],
                           g(max(abs(v - x) for v, x in zip(res['T'], exact))), g(res['T'][-1]), g(eq) if eq != '' else '', g(exact[-1]), len(res['time'])])

    for (model, mods), r in runs.items():
        c = r['check']
        counts.append([model, mods, c['equations'] if c['equations'] is not None else '', c['variables'] if c['variables'] is not None else '', r['ok'], r['result'] is not None,
                       g(r['result']['time'][-1]) if r['result'] else ''])

    write_csv('switching.csv', ['model', 'Tlow', 'Thigh', 'switchings_exact', 'switch_ons_exact', 'state_events', 'steps', 'onTime_end', 'onTime_end_exact', 'max_T_error_all_rows',
                                'max_onTime_error_all_rows', 'period_exact', 'duty_exact', 'rows'], switching)
    write_csv('counters.csv', ['name', 'omc', 'exact'], counters)
    write_csv('smooth.csv', ['model', 'mods', 'state_events', 'time_events', 'steps', 'f_calls', 'error_test_failures', 'max_T_error_all_rows', 'T_end', 'equilibrium', 'reference_T_end', 'rows'], smooth)
    write_csv('counts.csv', ['model', 'mods', 'equations', 'variables', 'ok', 'has_result', 'last_time'], counts)
    diag = {}
    for (model, mods), r in runs.items():
        if model in BROKEN:
            c = r['check']
            diag[model] = {'omc': r['omc'], 'check_text': clean(r['check_text']), 'diag': clean(r['diag']), 'stages': {k: clean(v) for k, v in r['stages'].items()},
                           'sim_messages': clean(r['sim_messages'])[:1200], 'equations': c['equations'], 'variables': c['variables'], 'too_many': c['too_many'], 'ok': r['ok'],
                           'produced_result': r['result'] is not None, 'last_time': r['result']['time'][-1] if r['result'] else None}
    (OUT / 'diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    prov = {
        'omc': O.omc_version(), 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/events/refresh_language_events.py',
        'models': 'src/Modelica/language-experiments/events/*.mo',
        'explicit_run': {'method': 'dassl', 'flags': STATS, 'note': 'tolerance, stop time and interval are read from the experiment annotation of each model'},
        'statistics': 'state events, time events, steps, f calls and error test failures are read from the -lv=LOG_STATS output; the wording is that of this version and the numbers can differ in another version or solver',
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). The models of this session are run on 1.27.2 by the openmodelica job of CI after the merge into main',
        'dassl_warning': 'this version warns that dassl is deprecated (use ida); the run still works',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
