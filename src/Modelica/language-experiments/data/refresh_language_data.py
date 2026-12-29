#!/usr/bin/env python3
"""手元の omc で data の例（結果ファイルと時系列の入力）を実行し、記録を data/language-data/ に書く（S280、language L1-7・L2-11）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/data/refresh_language_data.py
- omc を呼ぶのは omc_run.run_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- L1-7: ResultRoom（data）と ThermoWhen（events）を csv と mat で 1 回ずつ。小さい .mat 2 個（ResultRoom.mat・ThermoWhen.mat）をコミットする
- L2-11: TableRoom（MSL の CombiTimeTable）を補間・外挿・ファイル・壊した形で実行し、厳密解（data_io.room_exact）と全部の行で比べる
- python3 .../refresh_language_data.py --only-node-rows: S284。表を読む室の実行だけをやり直し、node_rows.csv（節点の近くの行の数）だけを書く
- 書くのは files.csv・layout.csv・layout.json・thermo_rows.csv・filter.csv・tables.csv・smooth.csv・diag.json・provenance.json と、図の元の room_rows.csv・thermo_rows.csv・tables_rows.csv。
  試験は書いた記録を読むだけで、omc を呼ばない
"""
import csv
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/arrays'))
import data_io as D  # noqa: E402
import language_events as EV  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() を使う（実行はしない）

OUT = ROOT / 'data/language-data'
SHARE = 'data'
TOL = 1e-10
ROWS = [list(r) for r in D.TABLE]


def g(x):
    return f'{x:.9g}'


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def run(share, model, **kw):
    R.guard(f'{model} {kw.get("mods", "")}')
    return O.run_language_model(share, model, **kw)


RUNS, BROKEN = D.TABLE_RUNS, D.TABLE_BROKEN


def node_row_table(results):
    """S284: per run with an exact solution and per column, the nodes where the column jumps, the rows within NODE_TOL of them, how many of those rows have exactly the time
    of the node, and the largest offset of the others (s).  The check of Tout and Q accepts either side of the node for exactly these rows."""
    rows = []
    for key, (_mods, _stop, kw, _inputs) in RUNS.items():
        if kw is None:
            continue
        kw = dict(kw)
        tab = kw.pop('rows', D.TABLE)
        mode, ext, shift = kw.get('mode', 'linear'), kw.get('extrapolation', 'last2'), kw.get('shift', 0.0)
        res = results[key]
        nodes = D.u_breakpoints(tab, max(res['time']), mode=mode, extrapolation=ext, shift=shift)
        for col, i in (('Tout', 1), ('Q', 2)):
            t = [(r[0], r[i]) for r in tab]
            jumps = [b for b in nodes if D.table_y(t, b, mode=mode, extrapolation=ext, side='left', shift=shift) != D.table_y(t, b, mode=mode, extrapolation=ext, side='right', shift=shift)]
            near = [x for x in res['time'] if any(abs(x - b) <= D.NODE_TOL for b in jumps)]
            exact = [x for x in near if x in jumps]
            off = [min(abs(x - b) for b in jumps) for x in near if x not in jumps]
            rows.append([key, col, len(jumps), len(near), len(exact), f'{max(off):.3e}' if off else '0'])
    return rows


NODE_COLUMNS = ['key', 'column', 'jumping_nodes', 'rows_within_node_tol', 'rows_at_the_node_time', 'max_offset_s_of_the_others']


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    diag = {}

    # --- L1-7: 同じモデルを csv と mat で ---
    files, layout_rows, filter_rows = [], [], []
    fig_room, fig_thermo = [], []
    for share, model, stop, intervals in (('data', 'ResultRoom', 20000, 20), ('events', 'ThermoWhen', 20000, 200)):
        got = {}
        for fmt in ('csv', 'mat'):
            got[fmt] = run(share, model, stop_time=stop, tolerance=TOL, intervals=intervals, output_format=fmt, result_bytes=True)
            assert got[fmt]['ok'], (model, fmt, got[fmt]['diag'])
        c, m = got['csv']['result'], got['mat']['result']
        diffs = D.compare_columns(c, m, list(c))
        rep = D.repeated_times(c)
        flips = sum(1 for t, rows in rep.items() if 'heater' in c and len({c['heater'][i] for i in rows}) > 1)
        files.append([model, len(c['time']), len(c), len(m), len(got['csv']['result_bytes']), len(got['mat']['result_bytes']), g(max(diffs.values())), max(diffs, key=diffs.get),
                      len(rep), flips, ' '.join(n for n in m if n not in c), got['csv']['check']['equations'], got['csv']['check']['variables']])
        (OUT / f'{model}.mat').write_bytes(got['mat']['result_bytes'])
        mat_only = [n for n in m if n not in c]
        diag[model] = {'omc': got['mat']['omc'], 'csv_columns': list(c), 'mat_columns': list(m), 'mat_only': mat_only, 'repeated_times': {repr(t): rows for t, rows in rep.items()}}
        if model == 'ResultRoom':
            lay = D.mat_layout(got['mat']['result_bytes'])
            raw = D.read_matv4(got['mat']['result_bytes'])
            for name, desc, (table, index, interp, extrap) in zip(lay['names'], lay['descriptions'], lay['info']):
                layout_rows.append([name, table, abs(index), '-1' if index < 0 else '1', interp, extrap, desc])
            diag['layout'] = {'aclass': lay['aclass'], 'order_in_file': list(raw), 'shapes_on_disk': {k: [v['rows'], v['cols']] for k, v in raw.items()},
                              'data_1_first_row': lay['data_1'][2][0], 'data_2_first_values': [row[:3] for row in lay['data_2'][2]]}
            fig_room = [[t, c['T'][i]] for i, t in enumerate(c['time'])]
        else:
            sw = EV.switch_times()
            fig_thermo = [[c['time'][i], c['T'][i], c['heater'][i]] for i in range(len(c['time']))]
            diag['thermo_switches'] = [[g(t), kind] for t, kind in sw]
            pairs = []
            for t, rows in sorted(rep.items()):
                i, j = rows[0], rows[-1]
                pairs.append([g(t), i, j, g(c['T'][i]), c['heater'][i], c['heater'][j]])
            write_csv('thermo_pairs.csv', ['time', 'row_first', 'row_second', 'T', 'heater_first', 'heater_second'], pairs)
    write_csv('files.csv', ['model', 'rows', 'csv_columns', 'mat_columns', 'csv_bytes', 'mat_bytes', 'max_csv_mat_difference', 'worst_column', 'repeated_times', 'pairs_where_heater_differs', 'mat_only_columns', 'equations', 'variables'], files)
    write_csv('layout.csv', ['name', 'table', 'index', 'sign', 'interpolation', 'extrapolation', 'description'], layout_rows)

    # variableFilter
    for fmt in ('csv', 'mat'):
        r = run('data', 'ResultRoom', stop_time=20000, tolerance=TOL, intervals=20, output_format=fmt, variable_filter='T|Qloss')
        filter_rows.append([fmt, 'T|Qloss', ' '.join(r['result']), len(r['result'])])
    write_csv('filter.csv', ['format', 'variableFilter', 'columns', 'column_count'], filter_rows)
    exact = [D.result_room_exact(r[0]) for r in fig_room]
    write_csv('room_rows.csv', ['time_s', 'T', 'T_exact'], [[g(r[0]), g(r[1]), g(e)] for r, e in zip(fig_room, exact)])
    write_csv('thermo_rows.csv', ['time_s', 'T', 'heater'], [[g(a), g(b), g(h)] for a, b, h in fig_thermo])

    # --- L2-11: 表を読む室 ---
    tables = []
    results = {}
    for key, (mods, stop, kw, inputs) in RUNS.items():
        r = run(SHARE, 'TableRoom', mods=mods, stop_time=stop, tolerance=TOL, intervals=int(stop / 100), flags='-lv=LOG_STATS', inputs=inputs)
        assert r['ok'], (key, r['diag'], r['sim_messages'])
        results[key] = r['result']
        st = EV.parse_stats(r['sim_messages'])
        t_err = y1 = y2 = ''
        if kw is not None:
            t_err = g(D.exact_error(key, r['result']))
            y1, y2 = (g(v) for v in D.y_errors(key, r['result']))
        res = r['result']
        tables.append([key, mods, stop, r['check']['equations'], r['check']['variables'], len(res['time']), g(res['time'][-1]), t_err, y1, y2,
                       st['time_events'], st['state_events'], st['steps'], len(D.repeated_times(res)), g(res['T'][-1]), g(res['Tout'][-1]), g(res['Q'][-1]), st['error_test_failures']])
    write_csv('tables.csv', ['key', 'mods', 'stop_s', 'equations', 'variables', 'rows', 'last_time', 'max_T_error_all_rows', 'max_Tout_error_all_rows', 'max_Q_error_all_rows',
                             'time_events', 'state_events', 'steps', 'repeated_times', 'T_last', 'Tout_last', 'Q_last', 'error_test_failures'], tables)

    lin, smooth = results['linear'], results['smooth']
    # 滑らかな補間: 節点の行を通ること、線形との差（同じ時刻の行どうし）
    at_nodes = []
    for t in (0, 3600, 7200, 10800, 14400, 18000):
        idx = smooth['time'].index(float(t))
        i_tab = [r[0] * 3600 for r in ROWS].index(float(t))
        at_nodes.append(max(abs(smooth['Tout'][idx] - ROWS[i_tab][1]), abs(smooth['Q'][idx] - ROWS[i_tab][2])))
    lin_by_time = {t: i for i, t in reversed(list(enumerate(lin['time'])))}
    diff_T = max(abs(smooth['T'][i] - lin['T'][lin_by_time[t]]) for i, t in enumerate(smooth['time']) if t in lin_by_time)
    diff_Tout = max(abs(smooth['Tout'][i] - lin['Tout'][lin_by_time[t]]) for i, t in enumerate(smooth['time']) if t in lin_by_time)
    write_csv('smooth.csv', ['rows_smooth', 'rows_linear', 'max_node_difference_Tout_Q', 'max_T_difference_vs_linear_common_times', 'max_Tout_difference_vs_linear_common_times'],
              [[len(smooth['time']), len(lin['time']), g(max(at_nodes)), g(diff_T), g(diff_Tout)]])
    # 表のファイルから読んだ結果は、表をモデルに書いた結果と同じか
    same = [[k, g(max(abs(a - b) for a, b in zip(results[k]['T'], lin['T']))), len(results[k]['time']) == len(lin['time'])] for k in ('file_txt', 'file_csv')]
    write_csv('files_read.csv', ['key', 'max_T_difference_vs_inline', 'same_row_count'], same)
    # 自分で書いた関数（L2-2 の補間の関数）
    hand = run(SHARE, 'TableByHand', stop_time=28800, tolerance=TOL, intervals=288, flags='-lv=LOG_STATS')
    assert hand['ok'], hand['diag']
    ex = D.room_exact(ROWS, hand['result']['time'], T0=10.0, t_end=28800, extrapolation='hold')
    hst = EV.parse_stats(hand['sim_messages'])
    write_csv('byhand.csv', ['model', 'rows', 'max_T_error_all_rows', 'time_events', 'state_events', 'steps', 'equations', 'variables', 'error_test_failures'],
              [['TableByHand', len(hand['result']['time']), g(max(abs(a - b) for a, b in zip(ex, hand['result']['T']))), hst['time_events'], hst['state_events'], hst['steps'],
                hand['check']['equations'], hand['check']['variables'], hst['error_test_failures']]])
    # 図の元: 3 つの補間の室温
    write_csv('tables_rows.csv', ['time_s', 'T_linear', 'T_constant', 'T_smooth', 'Tout_linear', 'Tout_constant', 'Tout_smooth'],
              [[g(t), g(lin['T'][i]), g(results['constant']['T'][i]), g(smooth['T'][i]), g(lin['Tout'][i]), g(results['constant']['Tout'][i]), g(smooth['Tout'][i])]
               for i, t in enumerate(smooth['time']) if i < len(lin['time']) and t == lin['time'][i] == results['constant']['time'][i]])

    write_csv('node_rows.csv', NODE_COLUMNS, node_row_table(results))

    # 壊した形（結果が出ない・途中で止まる）
    broken = []
    for key, (mods, stop) in BROKEN.items():
        r = run(SHARE, 'TableRoom', mods=mods, stop_time=stop, tolerance=TOL, intervals=int(stop / 100))
        msg = r['sim_messages']
        broken.append([key, r['check']['equations'], r['check']['variables'], r['check']['completed'], r['result'] is not None, g(r['result']['time'][-1]) if r['result'] else '', stop])
        diag[key] = {'omc': r['omc'], 'mods': mods, 'check_text': r['check_text'], 'diag': r['diag'], 'sim_messages': msg, 'ok': r['ok'], 'has_result': r['result'] is not None}
    write_csv('broken.csv', ['key', 'equations', 'variables', 'check_completed', 'has_result', 'last_time', 'stop_s'], broken)
    (OUT / 'diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    prov = {
        'omc': O.omc_version(), 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/data/refresh_language_data.py',
        'models': 'src/Modelica/language-experiments/data/*.mo and events/ThermoWhen.mo',
        'explicit_run': {'method': 'dassl', 'tolerance': TOL, 'note': 'stop time, number of intervals and the options are in tables.csv and files.csv; -lv=LOG_STATS gives the event and step counts'},
        'mat_files': 'ResultRoom.mat and ThermoWhen.mat are the result files of the two runs above (outputFormat = "mat"), committed as written by omc',
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). The models and the MATv4 reader are run on 1.27.2 by the openmodelica job of CI after the merge into main',
        'dassl_warning': 'this version warns that dassl is deprecated (use ida); the run still works',
        'events': 'the numbers of events and steps are read from the -lv=LOG_STATS output of this version and can differ in another version or solver',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


def only_node_rows():
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    for key, (mods, stop, kw, inputs) in RUNS.items():
        if kw is None:
            continue
        r = run(SHARE, 'TableRoom', mods=mods, stop_time=stop, tolerance=TOL, intervals=int(stop / 100), flags='-lv=LOG_STATS', inputs=inputs)
        assert r['ok'], (key, r['diag'], r['sim_messages'])
        results[key] = r['result']
    write_csv('node_rows.csv', NODE_COLUMNS, node_row_table(results))
    print('written', OUT / 'node_rows.csv')


if __name__ == '__main__':
    only_node_rows() if sys.argv[1:] == ['--only-node-rows'] else main()
