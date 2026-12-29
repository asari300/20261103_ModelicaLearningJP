"""Modelica 言語と道具の掘り下げ資料 data の L1-7「結果ファイルの読み方と作図」・L2-11「時系列を入力にする」（S280）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- MATv4 の読み手（src/Python/language/data_io.py）: 合成のバイト列（符号つきの別名・転置の形・壊れたファイル）と、コミットした 2 つの .mat（手元の omc 1.28.0-dev.beta.2 が書いた）。
  .mat の中身（行列の名前・並び・別名の符号）は版で変わりうるので、1.27.2 の値としては照合しない。記録とページが同じであることだけを見る
- 表を読む室の厳密解（data_io.room_exact）: 独立の数値積分（4 次のルンゲ・クッタ）と合うこと。表の出力 table_y の性質。記録（data/language-data/、手元の omc）の誤差が厳密解と合うこと
- ページの数字と主張を 1 つずつ（記録から写す）。診断は鍵の語だけ。ページが 1.27.2 について書いたこと（run 52545461330 のログの行だけ・【未確認】。S284 の試験は test_language_data_nodes.py）
- 確かめる問い（exercises/data.md）の解答の数字の再計算
- omc_run の拡張（output_format・variable_filter・inputs・result_bytes・mods の引用符）が、今までの呼び出しの mos を変えないこと
- ノートの STRICT の照合（_dd_language.data_live_*）を、omc なしで（代役の結果で）動かす。必須は T の厳密解との最大誤差（と csv の式・変数の数）だけ。mat の中身・滑らか・周期・壊した形は落とさない
omc を動かすのは src/Modelica/language-experiments/data/refresh_language_data.py と、ノート src/marimo/dd_language_data.py だけ。
"""
import csv
import io
import json
import math
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import data_io as D  # noqa: E402
import language_events as E  # noqa: E402
import omc_run as O  # noqa: E402
import _dd_language as dd  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

DATA = ROOT / 'data/language-data'
MO = ROOT / 'src/Modelica/language-experiments/data'
PAGES = ROOT / 'book/deep-dive/language'
P7 = PAGES / 'l1-7-result-files.md'
P11 = PAGES / 'l2-11-time-tables.md'
EXERCISES = PAGES / 'exercises/data.md'
T7, T11 = P7.read_text(encoding='utf-8'), P11.read_text(encoding='utf-8')


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def plain_diag():
    """The messages of omc in diag.json as one text: the backslash before a quote is taken away and a line break with its `|` markers becomes a space."""
    def strings(x):
        if isinstance(x, str):
            yield x
        elif isinstance(x, dict):
            for v in x.values():
                yield from strings(v)
        elif isinstance(x, list):
            for v in x:
                yield from strings(v)
    return '\n'.join(re.sub(r'\n(?:\|\s*)+', ' ', t.replace('\\"', '"')) for t in strings(DIAG))


def sci(x, digits=1):
    """The page's way of writing 4.4e-9."""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{x:.{digits}e}')


FILES = {r['model']: r for r in rows('files.csv')}
TABLES = {r['key']: r for r in rows('tables.csv')}
BROKEN = {r['key']: r for r in rows('broken.csv')}
DIAG = json.loads((DATA / 'diag.json').read_text(encoding='utf-8'))
LAYOUT = rows('layout.csv')
ROOM_MAT, THERMO_MAT = DATA / 'ResultRoom.mat', DATA / 'ThermoWhen.mat'


# ---- 合成の MATv4 -----------------------------------------------------------------------------------------------------------------------

def matrix(name, rows_, cols, values, kind='d'):
    """MATv4 の 1 つの行列（little endian）。values は列優先。kind: d = double、i = int32、t = 文字（uint8）。"""
    mopt, fmt = {'d': (0, 'd'), 'i': (20, 'i'), 't': (51, 'B')}[kind]
    nm = name.encode('ascii') + b'\0'
    return struct.pack('<5i', mopt, rows_, cols, 0, len(nm)) + nm + struct.pack(f'<{len(values)}{fmt}', *values)


def chars(strings, height):
    """文字列の並びを、1 列が 1 つの文字列（NUL で詰める）の文字行列の値（列優先）にする。"""
    return [b for s in strings for b in s.encode('ascii').ljust(height, b'\0')]


def build_result(times, rows2, rows1, variables, descriptions=None, trans='binTrans'):
    """rows2: data_2 の行（先頭が時刻）、rows1: data_1 の行（2 列。先頭の行は開始と終了の時刻）。"""
    names = [v[0] for v in variables]
    descriptions = descriptions or ['' for _ in names]
    info = [x for _n, t, i in variables for x in (t, i, 0, -1 if t == 0 else 0)]
    ac = [b for j in range(11) for b in (a.encode('ascii').ljust(11, b'\0')[j] for a in ('Atrajectory', '1.1', '', trans))]
    h = max(len(n) for n in names)
    dh = max(1, max(len(d) for d in descriptions))
    n2, n1 = len(rows2), len(rows1)
    cols2 = [rows2[i][j] for j in range(len(times)) for i in range(n2)]
    cols1 = [rows1[i][j] for j in range(2) for i in range(n1)]
    return (matrix('Aclass', 4, 11, ac, 't') + matrix('name', h, len(names), chars(names, h), 't') + matrix('description', dh, len(names), chars(descriptions, dh), 't')
            + matrix('dataInfo', 4, len(names), info, 'i') + matrix('data_1', n1, 2, cols1) + matrix('data_2', n2, len(times), cols2))


TIMES = [0.0, 1.0, 2.0, 3.0]
VARS = [('time', 0, 1), ('x', 2, 2), ('y', 2, 3), ('ny', 2, -3), ('k', 1, 2)]
ROWS2 = [TIMES, [0.0, 1.0, 4.0, 9.0], [5.0, 6.0, 7.0, 8.0]]
ROWS1 = [[0.0, 3.0], [42.0, 42.0]]
SYNTH = build_result(TIMES, ROWS2, ROWS1, VARS)


class Reader(unittest.TestCase):
    def test_a_synthetic_file_reads_back(self):
        r = D.read_mat_result(SYNTH)
        self.assertEqual(r['time'], TIMES)
        self.assertEqual(r['x'], ROWS2[1])
        self.assertEqual(r['y'], ROWS2[2])
        self.assertEqual(r['k'], [42.0] * 4)         # a parameter repeats its one value in every row

    def test_a_negative_index_is_a_negated_alias(self):
        r = D.read_mat_result(SYNTH)
        self.assertEqual(r['ny'], [-v for v in ROWS2[2]])
        self.assertEqual(max(abs(a + b) for a, b in zip(r['y'], r['ny'])), 0.0)

    def test_parameters_can_be_left_out(self):
        self.assertNotIn('k', D.read_mat_result(SYNTH, parameters=False))

    def test_the_layout_is_what_the_page_says(self):
        lay = D.mat_layout(SYNTH)
        self.assertEqual(lay['aclass'], ['Atrajectory', '1.1', '', 'binTrans'])
        self.assertEqual(lay['names'], ['time', 'x', 'y', 'ny', 'k'])
        self.assertEqual(lay['info'][3], (2, -3, 0, 0))
        self.assertEqual(lay['info'][0], (0, 1, 0, -1))
        self.assertEqual((lay['data_2'][0], lay['data_2'][1]), (3, 4))       # data_2: a row per variable, a column per time
        self.assertEqual((lay['data_1'][0], lay['data_1'][1]), (2, 2))

    def test_raw_matrices_keep_the_order_and_the_shape_on_disk(self):
        m = D.read_matv4(SYNTH)
        self.assertEqual(list(m), ['Aclass', 'name', 'description', 'dataInfo', 'data_1', 'data_2'])
        self.assertEqual((m['name']['rows'], m['name']['cols']), (4, 5))     # name: a column per variable
        self.assertEqual((m['dataInfo']['rows'], m['dataInfo']['cols']), (4, 5))
        self.assertTrue(m['name']['text'] and not m['data_2']['text'])
        self.assertEqual(D.strings(m['name']), ['time', 'x', 'y', 'ny', 'k'])
        self.assertEqual(D.columns(m['dataInfo'])[4], [1, 2, 0, 0])

    def test_what_the_reader_does_not_read_is_a_value_error_not_a_guess(self):
        for bad in (SYNTH[:15],                                                  # the header is cut
                    SYNTH[:-9],                                                  # the last matrix is cut
                    struct.pack('>5i', 0, 1, 1, 0, 2) + b'a\0' + struct.pack('>d', 1.0),    # big endian (the file is little endian only)
                    struct.pack('<5i', 0, 1, 1, 1, 2) + b'a\0' + struct.pack('<2d', 1.0, 2.0),   # a complex matrix
                    struct.pack('<5i', 0, 1, 1, 0, 2) + b'a\0'):                 # no numbers
            with self.assertRaises(ValueError):
                D.read_matv4(bad)
        with self.assertRaises(ValueError):
            D.read_mat_result(matrix('data_1', 1, 1, [1.0]))                   # not a result file
        other = build_result(TIMES, ROWS2, ROWS1, VARS, trans='binNorml')
        with self.assertRaises(ValueError):
            D.read_mat_result(other)                                           # Aclass is not binTrans

    def test_compare_columns_and_repeated_times(self):
        a = {'time': [0.0, 1.0, 1.0], 'x': [1.0, 2.0, 3.0]}
        b = {'time': [0.0, 1.0, 1.0], 'x': [1.0, 2.0, 3.5]}
        self.assertEqual(D.compare_columns(a, b), {'time': 0.0, 'x': 0.5})
        self.assertAlmostEqual(D.compare_columns(a, b, relative=True)['x'], 0.5 / 3.0)
        self.assertEqual(D.repeated_times(a), {1.0: [1, 2]})
        with self.assertRaises(ValueError):
            D.compare_columns(a, {'time': [0.0], 'x': [1.0]})
        with self.assertRaises(KeyError):
            D.compare_columns(a, b, ['nope'])


class CommittedMatFiles(unittest.TestCase):
    def test_sizes_are_small_and_as_recorded(self):
        for m, path in (('ResultRoom', ROOM_MAT), ('ThermoWhen', THERMO_MAT)):
            self.assertLessEqual(path.stat().st_size, 200_000)
            self.assertEqual(path.stat().st_size, int(FILES[m]['mat_bytes']))
        self.assertEqual(sorted(p.name for p in DATA.glob('*.mat')), ['ResultRoom.mat', 'ThermoWhen.mat'])

    def test_the_layout_record_is_the_file(self):
        lay = D.mat_layout(ROOM_MAT)
        self.assertEqual(lay['aclass'], DIAG['layout']['aclass'])
        self.assertEqual(list(D.read_matv4(ROOM_MAT)), DIAG['layout']['order_in_file'])
        shapes = {k: [v['rows'], v['cols']] for k, v in D.read_matv4(ROOM_MAT).items()}
        self.assertEqual(shapes, DIAG['layout']['shapes_on_disk'])
        got = [[n, str(t), str(abs(i)), '-1' if i < 0 else '1', str(a), str(b), d] for n, d, (t, i, a, b) in zip(lay['names'], lay['descriptions'], lay['info'])]
        self.assertEqual(got, [[r['name'], r['table'], r['index'], r['sign'], r['interpolation'], r['extrapolation'], r['description']] for r in LAYOUT])
        self.assertEqual(len(lay['names']), int(FILES['ResultRoom']['mat_columns']))

    def test_mat_columns_are_the_csv_columns_and_the_parameters(self):
        for m, path in (('ResultRoom', ROOM_MAT), ('ThermoWhen', THERMO_MAT)):
            got = D.read_mat_result(path)
            self.assertEqual(len(got), int(FILES[m]['mat_columns']))
            self.assertEqual(len(got['time']), int(FILES[m]['rows']))
            self.assertEqual(list(got), DIAG[m]['mat_columns'])
            only = [n for n in got if n not in DIAG[m]['csv_columns']]
            self.assertEqual(only, DIAG[m]['mat_only'])
            self.assertEqual(only, FILES[m]['mat_only_columns'].split())
            self.assertEqual(len(DIAG[m]['csv_columns']), int(FILES[m]['csv_columns']))
            self.assertEqual(len(only) + len(DIAG[m]['csv_columns']), len(got))

    def test_the_room_in_the_mat_file_is_the_exact_room(self):
        r = D.read_mat_result(ROOM_MAT)
        err = max(abs(v - D.result_room_exact(t)) for t, v in zip(r['time'], r['T']))
        self.assertLess(err, 2e-8)
        self.assertEqual(sci(err), '4.8e-9')
        self.assertEqual(r['tau'][0], D.C / D.G)
        self.assertEqual(r['Gcopy'][0], r['G'][0])
        self.assertEqual(max(abs(a + b) for a, b in zip(r['T'], r['Tneg'])), 0.0)
        self.assertEqual(r['T'], r['Tcopy'])
        self.assertLess(max(abs(q - D.G * (t - r['Tout'][0])) for q, t in zip(r['Qloss'], r['T'])), 1e-6)

    def test_the_record_of_the_room_rows_is_the_mat_file(self):
        r = D.read_mat_result(ROOM_MAT)
        got = rows('room_rows.csv')
        self.assertEqual(len(got), len(r['time']))
        for g, t, T in zip(got, r['time'], r['T']):
            self.assertAlmostEqual(float(g['time_s']), t, delta=1e-6 * max(1, t))
            self.assertAlmostEqual(float(g['T']), T, delta=1e-6)
            self.assertAlmostEqual(float(g['T_exact']), D.result_room_exact(t), delta=1e-6)

    def test_the_thermostat_in_the_mat_file_is_the_exact_thermostat(self):
        r = D.read_mat_result(THERMO_MAT)
        err = max(abs(v - E.temperature(t)) for t, v in zip(r['time'], r['T']))
        self.assertEqual(sci(err), '2.1e-8')
        got = rows('thermo_rows.csv')
        self.assertEqual(len(got), len(r['time']))
        for g, T, h in zip(got, r['T'], r['heater']):
            self.assertAlmostEqual(float(g['T']), T, delta=1e-6)
            self.assertEqual(float(g['heater']), h)

    def test_event_rows_two_rows_one_time(self):
        r = D.read_mat_result(THERMO_MAT)
        rep = D.repeated_times(r)
        self.assertEqual(len(r['time']), 232)
        self.assertEqual(len(rep), 16)
        self.assertEqual(len(rep), int(FILES['ThermoWhen']['repeated_times']))
        flips = [t for t, idx in rep.items() if len({r['heater'][i] for i in idx}) > 1]
        self.assertEqual(len(flips), 7)
        self.assertEqual(len(flips), len(E.switch_times()))                 # 入切の回数
        self.assertEqual(len(flips), int(FILES['ThermoWhen']['pairs_where_heater_differs']))
        self.assertEqual(sum(1 for idx in rep.values() if len(idx) == 2), 16)
        # 入切の 7 回は 2 つずつ（14）、最初の事象に 1 つ、終わりの時刻に 1 つ
        grid = [t for t in rep if t % 1000 != 0]
        self.assertEqual(len(grid), 15)
        self.assertIn(r['time'][-1], rep)
        self.assertEqual(len(rows('thermo_pairs.csv')), 16)

    def test_the_reader_agrees_with_the_csv_record(self):
        for m in FILES.values():
            self.assertLess(float(m['max_csv_mat_difference']), 1e-11)
        self.assertEqual(FILES['ResultRoom']['worst_column'], 'Qloss')
        self.assertEqual(sci(float(FILES['ResultRoom']['max_csv_mat_difference'])), '5.7e-14')
        self.assertEqual(sci(float(FILES['ThermoWhen']['max_csv_mat_difference'])), '3.6e-12')


# ---- 表を読む室の厳密解 ------------------------------------------------------------------------------------------------------------------

def integrate(rows_, stop, T0=10.0, dt=2.0, **kw):
    """独立の数値積分（4 次のルンゲ・クッタ）: dT/dt = K (u(t) - T)、u = Tout + Q/G の表の出力。刻みの終わりは左側の値（ジャンプの手前）で評価する。"""
    u_rows = D.sum_rows(rows_)
    out, T, t, n = {}, T0, 0.0, int(round(stop / dt))
    out[0.0] = T
    for _ in range(n):
        f1 = D.K * (D.table_y(u_rows, t, side='right', **kw) - T)
        um = D.table_y(u_rows, t + dt / 2, side='right', **kw)
        f2 = D.K * (um - (T + dt / 2 * f1))
        f3 = D.K * (um - (T + dt / 2 * f2))
        f4 = D.K * (D.table_y(u_rows, t + dt, side='left', **kw) - (T + dt * f3))
        T += dt / 6 * (f1 + 2 * f2 + 2 * f3 + f4)
        t += dt
        out[t] = T
    return out


class ExactRoom(unittest.TestCase):
    def check(self, rows_, stop, tol=2e-6, **kw):
        ref = integrate(rows_, stop, **kw)
        times = [t for t in ref if t % 100 == 0]
        got = D.room_exact(rows_, times, t_end=stop, **kw)
        self.assertLess(max(abs(a - ref[t]) for a, t in zip(got, times)), tol)

    def test_linear_against_an_independent_integration(self):
        self.check(D.TABLE, 18000)

    def test_constant_segments(self):
        self.check(D.TABLE, 18000, mode='constant', tol=2e-5)

    def test_extrapolations(self):
        self.check(D.TABLE, 28800, extrapolation='last2')
        self.check(D.TABLE, 28800, extrapolation='hold')
        self.check(D.TABLE, 28800, extrapolation='periodic')

    def test_a_start_time_and_a_jump(self):
        self.check(D.TABLE, 28800, shift=7200.0)
        self.check(D.JUMP_ROWS, 18000, tol=1e-5)

    def test_the_table_output(self):
        r = [(0, 20), (2, 8), (4, 2)]
        self.assertEqual(D.table_y(r, 3600), 14.0)
        self.assertEqual(D.table_y(r, 18000), -1.0)                          # last two points, 5 h
        self.assertEqual(D.table_y(r, 18000, extrapolation='hold'), 2)
        self.assertEqual(D.table_y(r, 18000, extrapolation='periodic'), 14.0)
        self.assertEqual(D.table_y(r, 3600, mode='constant'), 20)
        self.assertEqual(D.table_y(r, 7200, mode='constant'), 8)
        jump = [(0, 1), (1, 1), (1, 5), (2, 5)]
        self.assertEqual((D.table_y(jump, 3600, side='left'), D.table_y(jump, 3600, side='right')), (1, 5))
        self.assertEqual(D.table_y(r, 100, shift=200.0), 0.0)                 # before startTime the output is the offset
        with self.assertRaises(ValueError):
            D.table_y([(1, 1), (0, 2)], 0.0)

    def test_the_equilibrium_of_a_constant_input(self):
        rows_ = [(0, 10, 500), (100, 10, 500)]
        self.assertAlmostEqual(D.room_exact(rows_, [3e5], t_end=3e5, T0=0.0)[0], 10 + 500 / D.G, places=6)

    def test_the_two_table_files(self):
        self.assertEqual((MO / 'tout_q.txt').read_text(encoding='utf-8').splitlines()[:2], ['#1', 'double tab(6,3)   # a synthetic table of this textbook'])
        self.assertEqual((MO / 'tout_q.txt').read_text(encoding='utf-8'), D.table_text('tab', D.TABLE))
        self.assertEqual((MO / 'tout_q.csv').read_text(encoding='utf-8'), D.table_csv(D.TABLE, header='hour,Tout,Q'))
        for text in ((MO / 'tout_q.txt').read_text(encoding='utf-8').splitlines()[2:], (MO / 'tout_q.csv').read_text(encoding='utf-8').splitlines()[1:]):
            got = [tuple(float(x) for x in re.split(r'[\s,]+', line.strip())) for line in text]
            self.assertEqual(got, [tuple(float(v) for v in r) for r in D.TABLE])
        self.assertEqual(D.table_mods([[0, 1.5, 2]]), 'table=[0,1.5,2]')


class TableRecord(unittest.TestCase):
    def test_every_error_is_inside_the_tolerance_and_recomputed(self):
        for key, r in TABLES.items():
            if not r['max_T_error_all_rows']:
                self.assertEqual(key, 'smooth')
                continue
            self.assertLess(float(r['max_T_error_all_rows']), 1.5e-8, key)
            self.assertLess(float(r['max_Tout_error_all_rows']), 1e-12, key)
            self.assertLess(float(r['max_Q_error_all_rows']), 1e-12, key)
            _mods, stop, kw, _inputs = D.TABLE_RUNS[key]
            kw = dict(kw)
            rows_ = kw.pop('rows', D.TABLE)
            last = D.room_exact(rows_, [float(r['last_time'])], T0=10.0, t_end=stop, **kw)[0]
            self.assertAlmostEqual(last, float(r['T_last']), delta=1e-7, msg=key)
            for col, rows2 in (('Tout_last', [(x[0], x[1]) for x in rows_]), ('Q_last', [(x[0], x[2]) for x in rows_])):
                mode, ex = kw.get('mode', 'linear'), kw.get('extrapolation', 'last2')
                self.assertAlmostEqual(float(r[col]), D.table_y(rows2, float(r['last_time']), mode=mode, extrapolation=ex, shift=kw.get('shift', 0.0)), delta=1e-6, msg=(key, col))

    def test_the_runs_are_the_ones_of_the_refresh_script(self):
        self.assertEqual(set(TABLES), set(D.TABLE_RUNS))
        self.assertEqual(set(BROKEN), set(D.TABLE_BROKEN))
        for key, r in TABLES.items():
            self.assertEqual(r['mods'], D.TABLE_RUNS[key][0], key)
            self.assertEqual(int(r['stop_s']), D.TABLE_RUNS[key][1], key)

    def test_equations_and_variables(self):
        for key, r in TABLES.items():
            self.assertEqual((r['equations'], r['variables']), ('8', '8'), key)
        by = rows('byhand.csv')[0]
        self.assertEqual((by['equations'], by['variables'], by['time_events']), ('3', '3', '0'))
        self.assertLess(float(by['max_T_error_all_rows']), 1.5e-8)

    def test_time_events_are_where_the_nodes_are(self):
        self.assertEqual([TABLES[k]['time_events'] for k in ('linear', 'constant', 'smooth', 'noevents')], ['4', '4', '0', '0'])
        self.assertEqual(TABLES['jump']['time_events'], '2')
        for r in TABLES.values():
            self.assertEqual(r['state_events'], '0')
        # 外挿を替えても、表の内側の節点は同じ 4 つ。外の事象は、外挿の形で増える
        self.assertEqual([TABLES[k]['time_events'] for k in ('hold', 'last2', 'periodic', 'shift')], ['5', '5', '7', '6'])

    def test_files_read_the_same_as_the_table_in_the_model(self):
        for r in rows('files_read.csv'):
            self.assertEqual((r['max_T_difference_vs_inline'], r['same_row_count']), ('0', 'True'))
        for key in ('file_txt', 'file_csv'):
            for col in ('time_events', 'steps', 'T_last', 'rows', 'error_test_failures'):
                self.assertEqual(TABLES[key][col], TABLES['linear'][col], (key, col))

    def test_the_smooth_reading_passes_the_nodes_and_differs_between_them(self):
        s = rows('smooth.csv')[0]
        self.assertEqual(s['max_node_difference_Tout_Q'], '0')
        self.assertEqual(sci(float(s['max_Tout_difference_vs_linear_common_times'])), '2.0e+0')
        self.assertEqual(sci(float(s['max_T_difference_vs_linear_common_times'])), '1.2e+0')
        self.assertEqual(TABLES['smooth']['max_T_error_all_rows'], '')       # no exact solution is written for it

    def test_broken_forms_pass_the_check_and_stop_at_the_initialization(self):
        for key, r in BROKEN.items():
            self.assertEqual((r['equations'], r['variables'], r['check_completed']), ('8', '8', 'True'), key)
        for key in ('nonmonotone', 'column_range', 'missing_file', 'smooth_duplicate'):
            self.assertEqual(BROKEN[key]['has_result'], 'False', key)
        self.assertEqual((BROKEN['no_extrapolation']['has_result'], BROKEN['no_extrapolation']['last_time'], BROKEN['no_extrapolation']['stop_s']), ('True', '18000', '28800'))

    def test_the_diagnostics_by_keywords(self):
        diag = json.loads((DATA / 'diag.json').read_text(encoding='utf-8'))
        text = plain_diag()
        for needle in ('ExternalCombiTimeTable failed', 'not monotonically increasing', 'out of range for table matrix', 'Not possible to open file', 'not strictly increasing',
                       'Extrapolation error: Time must be less or equal than the shifted maximum abscissa value'):
            self.assertIn(needle, text, needle)

    def test_provenance_and_no_absolute_paths(self):
        prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertIn('1.28.0-dev', prov['omc'])
        self.assertIn('1.27.2', prov['not_run_with'])
        self.assertEqual(prov['explicit_run']['tolerance'], 1e-10)
        for p in DATA.iterdir():
            if p.suffix in ('.csv', '.json'):
                text = p.read_text(encoding='utf-8')
                self.assertNotIn('/home/', text, p.name)
                self.assertNotIn('/tmp/', text, p.name)
        for p in DATA.glob('*.mat'):
            self.assertNotIn(b'/home/', p.read_bytes(), p.name)

    def test_the_figure_is_drawn_from_the_record(self):
        import fig_language_data as F
        self.assertEqual(F.CHAPTERS, ('book/deep-dive/language/l1-7-result-files.md', 'book/deep-dive/language/l2-11-time-tables.md'))
        for svg in ('l17_thermo.svg', 'l211_tables.svg'):
            self.assertLessEqual((ROOT / 'data/language-data-fig' / svg).stat().st_size, 40000, svg)


# ---- .mo ---------------------------------------------------------------------------------------------------------------------------------

class Models(unittest.TestCase):
    def test_the_files_and_the_version(self):
        for name in ('ResultRoom', 'TableRoom', 'TableByHand'):
            text = (MO / f'{name}.mo').read_text(encoding='utf-8')
            self.assertIn('uses(Modelica(version = "4.1.0"))', text, name)
            self.assertIn('Tolerance = 1e-10', text, name)
            self.assertNotIn('/home/', text)

    def test_only_tableroom_names_msl(self):
        named = {p.name for p in MO.glob('*.mo') if re.search(r'\bModelica\.\w', p.read_text(encoding='utf-8'))}
        self.assertEqual(named, {'TableRoom.mo'})
        rel = 'language-experiments/data/TableRoom.mo'
        watch = (ROOT / 'tests/test_ch07_msl_usage.py').read_text(encoding='utf-8')
        self.assertIn(f"'{rel}'", watch)
        self.assertIn('CombiTimeTable', (MO / 'TableRoom.mo').read_text(encoding='utf-8'))

    def test_the_constants_are_those_of_data_io(self):
        for name in ('ResultRoom', 'TableRoom', 'TableByHand'):
            text = (MO / f'{name}.mo').read_text(encoding='utf-8')
            for key, value in (('C', D.C), ('G', D.G)):
                m = re.search(rf'parameter Real {key} = ([\d.e+-]+)', text)
                self.assertEqual(float(m.group(1)), value, (name, key))
        text = (MO / 'TableRoom.mo').read_text(encoding='utf-8')
        self.assertIn('[0, 10, 0; 1, 4, 600; 2, 8, 600; 3, 8, 0; 4, 0, 0; 5, 6, 300]', text)
        self.assertEqual(D.TABLE, ((0, 10, 0), (1, 4, 600), (2, 8, 600), (3, 8, 0), (4, 0, 0), (5, 6, 300)))
        self.assertIn('timeScale = 3600', text)
        self.assertIn('StopTime = 18000', text)
        self.assertIn('StopTime = 20000', (MO / 'ResultRoom.mo').read_text(encoding='utf-8'))

    def test_result_room_has_the_variables_the_page_names(self):
        text = (MO / 'ResultRoom.mo').read_text(encoding='utf-8')
        for part in ('Real tau = C / G', 'Gcopy = G', 'Tcopy = T', 'Tneg = -T', 'Qloss = G * (T - Tout)'):
            self.assertIn(part.replace(' ', ''), text.replace(' ', ''), part)

    def test_by_hand_is_the_function_of_l22(self):
        by = (MO / 'TableByHand.mo').read_text(encoding='utf-8')
        arrays = (ROOT / 'src/Modelica/language-experiments/arrays/FnInterp.mo').read_text(encoding='utf-8')
        fn = re.search(r'function interp.*?end interp;', arrays, re.S).group(0)
        plain = lambda t: re.sub(r'\s+', ' ', re.sub(r'"[^"]*"', '""', t))        # 説明の文字列は違ってよい
        self.assertIn(plain(fn), plain(by))

    def test_the_refresh_script_uses_the_shared_runs(self):
        text = (MO / 'refresh_language_data.py').read_text(encoding='utf-8')
        self.assertIn('D.TABLE_RUNS', text)
        self.assertNotIn('/home/', text)


# ---- ページ -----------------------------------------------------------------------------------------------------------------------------

class Pages(unittest.TestCase):
    def test_size_and_shape(self):
        for name, text in (('l1-7', T7), ('l2-11', T11)):
            self.assertLessEqual(prose_chars(text), 4000, name)      # S284: 1.27.2 の事実を足して、上限を 3800 から 4000 に
            self.assertGreaterEqual(prose_chars(text), 2500, name)
            for needle in ('## 数値例（この教材で実行したもの）', '## よくある誤り', '## もっと深く', '## 出典', '【未確認】', 'run 52545461330', 'exercises/data.md', '- 確認日: 2026-12-30'):
                self.assertIn(needle, text, (name, needle))
        for needle in ('[1267]', '[1217]', '03-language.md:125'):
            self.assertIn(needle, T7)
        for needle in ('[1268]', '[1269]'):
            self.assertIn(needle, T11)

    def test_the_prerequisite_line_of_l17_is_the_run_section_of_chapter_3(self):
        line = (ROOT / 'book/chapters/03-language.md').read_text(encoding='utf-8').splitlines()[124]
        self.assertTrue(line.startswith('#'), line)

    def test_links_and_files_exist(self):
        for page, text in ((P7, T7), (P11, T11)):
            for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', text):
                if target.startswith('http'):
                    continue
                self.assertTrue((page.parent / target).resolve().exists(), (page.name, target))
            for rel in re.findall(r'`((?:src|data|tests)/[\w./-]+)`', text):
                if rel.endswith(('.py', '.mo', '.csv')) and '*' not in rel:
                    self.assertTrue((ROOT / rel).exists(), rel)

    def test_l17_numbers_are_the_record(self):
        room, th = FILES['ResultRoom'], FILES['ThermoWhen']
        for needle in (f"（{room['csv_bytes']} バイト）", f"{room['rows']} 行 {room['csv_columns']} 列", f"（{room['mat_bytes']} バイト）", '14 の名前', '最大誤差 4.8e-9', '最大差は 5.7e-14（`Qloss` の列）',
                       f"{th['rows']} 行で、csv は {th['csv_bytes']} バイト・{th['csv_columns']} 列、mat は {th['mat_bytes']} バイト・{th['mat_columns']} 列", '最大差は 3.6e-12（時刻の列）', '最大誤差 2.1e-8',
                       f"同じ時刻が 2 行並ぶ時刻は {th['repeated_times']} あります", f"違う組は {th['pairs_where_heater_differs']} つ", '約 2e-10 s 後', '4 × 11', '11 × 14', '47 × 14', '4 × 14', '7 × 2', '4 × 22',
                       '`ResultRoom.mat` 2063 バイト、`ThermoWhen.mat` 12539 バイト', '9 列', 'パラメータ 6 つ'):
            self.assertIn(needle, T7, needle)
        self.assertEqual(sci(float(room['max_csv_mat_difference']), 1), '5.7e-14')
        self.assertEqual(f"{int(room['mat_bytes']) / int(room['csv_bytes']):.2f}", '0.66')
        self.assertEqual(f"{int(th['mat_bytes']) / int(th['csv_bytes']):.2f}", '0.81')
        self.assertIn('0.66 倍と 0.81 倍', T7)
        self.assertEqual(int(room['rows']) - 1, 21)             # 21 時刻 + 終わりの時刻がもう 1 行
        self.assertEqual(int(th['rows']) - 201, 31)             # 1000 s ごとの 201 行 + 事象の行
        self.assertIn('1000 s ごとの 201 行', T7)
        self.assertIn('区間数 20 なのに 22 行', T7)               # 終わりの時刻の行が 2 回ある（csv も mat も）
        self.assertEqual(DIAG['ResultRoom']['repeated_times'], {'20000.0': [20, 21]})
        self.assertEqual(list(D.repeated_times(D.read_mat_result(ROOM_MAT))), [20000.0])
        self.assertEqual(len(rows('thermo_rows.csv')), 232)

    def test_l17_layout_claims(self):
        by = {r['name']: r for r in LAYOUT}
        self.assertEqual([r['name'] for r in LAYOUT if r['extrapolation'] == '-1'], ['time'])      # 「-1 は time だけ」
        self.assertTrue(all(r['interpolation'] == '0' for r in LAYOUT))
        self.assertEqual((by['Tneg']['table'], by['Tneg']['index'], by['Tneg']['sign']), ('2', '2', '-1'))
        self.assertEqual((by['der(Tneg)']['index'], by['der(Tneg)']['sign']), ('3', '-1'))
        self.assertEqual((by['Tcopy']['table'], by['Tcopy']['index'], by['T']['index']), ('2', '2', '2'))
        self.assertNotEqual(by['Gcopy']['index'], by['G']['index'])                                  # 自分の行を持った
        self.assertEqual([by[n]['index'] for n in ('C', 'G', 'Gcopy', 'Q', 'Tout', 'tau')], ['2', '3', '4', '5', '6', '7'])
        self.assertEqual({by[n]['table'] for n in ('C', 'G', 'Gcopy', 'Q', 'Tout', 'tau')}, {'1'})
        self.assertEqual((by['time']['table'], by['time']['index']), ('0', '1'))
        for needle in ('| `Tneg` | 2 | -2 |', '| `der(Tneg)` | 2 | -3 |', '| `T`・`Tcopy` | 2 | 2 |', '| `der(T)` | 2 | 3 |', '| `Qloss` | 2 | 4 |', '| `C`・`G`・`Gcopy`・`Q`・`Tout`・`tau` | 1 | 2〜7 |'):
            self.assertIn(needle, T7, needle)
        self.assertEqual(DIAG['layout']['order_in_file'], ['Aclass', 'name', 'description', 'dataInfo', 'data_1', 'data_2'])
        self.assertEqual(DIAG['layout']['data_1_first_row'], [0.0, 20000.0])

    def test_l17_the_csv_has_no_parameters_and_the_filter_keeps_them_in_the_mat_file(self):
        csv_cols = DIAG['ResultRoom']['csv_columns']
        for p in ('C', 'G', 'Q', 'tau', 'Tout', 'Gcopy'):
            self.assertNotIn(p, csv_cols)
            self.assertIn(p, DIAG['ResultRoom']['mat_columns'])
        f = {r['format']: r for r in rows('filter.csv')}
        self.assertEqual((f['csv']['columns'], f['csv']['column_count']), ('time T Qloss', '3'))
        self.assertEqual((f['mat']['column_count'], f['mat']['columns']), ('9', 'time T Qloss C G Gcopy Q Tout tau'))
        self.assertNotIn('Tcopy', f['mat']['columns'])
        self.assertEqual(f['csv']['variableFilter'], 'T|Qloss')

    def test_l17_the_event_rows_claims(self):
        r = D.read_mat_result(THERMO_MAT)
        rep = D.repeated_times(r)
        self.assertGreater(min(rep), 0)
        self.assertIn(r['time'][-1], rep)
        self.assertEqual(7 * 2 + 1 + 1, len(rep))           # 入切 7 回 × 2、最初の事象、終わりの時刻 = 16
        self.assertEqual(max(len(v) for v in rep.values()), 2)
        res = D.read_mat_result(ROOM_MAT)
        self.assertEqual(list(D.repeated_times(res)), [20000.0])        # ResultRoom は事象が無いのに終わりの時刻が 2 行
        self.assertEqual(int(FILES['ResultRoom']['pairs_where_heater_differs']), 0)

    def test_l17_the_gap_between_the_two_rows_of_a_switch_is_about_two_e_minus_ten(self):
        pairs = rows('thermo_pairs.csv')
        self.assertEqual(len(pairs), 16)
        self.assertEqual(sum(1 for p in pairs if p['heater_first'] != p['heater_second']), 7)
        r = D.read_mat_result(THERMO_MAT)
        # 事象の組の 2 つ目の組（直後の同じ時刻の組）との時刻の差が、2e-10 s の桁（記録の時刻は 9 桁なので、mat から測る）
        times = r['time']
        gaps = [times[i + 2] - times[i] for i, t in enumerate(times[:-2]) if t == times[i + 1] and times[i + 2] == times[i + 3] and 0 < times[i + 2] - t < 1e-6]
        self.assertTrue(gaps)
        self.assertTrue(all(1e-10 < g < 1e-9 for g in gaps), gaps)

    def test_l17_what_the_page_says_about_the_version_and_the_reader(self):
        src = T7.split('## 出典')[1]
        for needle in ('1.27.2 は CI の run 52545461330（', '52555870175 のログの行', '【未確認】手引きの `data_2` の説明', '`binNormal` の形（読んでいない）', '1.27.2 の `.mat` の `description` の中身'):
            self.assertIn(needle, src, needle)
        self.assertIn('読めるのは、手元で観察した形（little endian、`binTrans`）だけで、ほかは `ValueError` にして、推測で読みません', T7)
        self.assertIn('ほかは【未確認】です', T7)
        self.assertNotIn('1.27.2 で確かめ', T7)

    def test_l211_numbers_are_the_record(self):
        e = {k: float(v['max_T_error_all_rows']) for k, v in TABLES.items() if v['max_T_error_all_rows']}
        for needle in (f"{sci(e['linear'])}", f"{sci(e['constant'])}", f"{sci(e['last2'])}、{sci(e['hold'])}、{sci(e['periodic'])}", f"誤差は {sci(e['noevents'])}", f"（誤差 {sci(e['shift'])}）", f"誤差 {sci(e['jump'])}）",
                       f"誤差は {sci(float(rows('byhand.csv')[0]['max_T_error_all_rows']))}", '最大 5e-13', 'Tout` が最大 2.0 度、`T` が 1.2 度'):
            self.assertIn(needle, T11, needle)
        self.assertEqual(max(float(r['max_Tout_error_all_rows']) for r in TABLES.values() if r['max_Tout_error_all_rows']), 7.10542736e-15)
        self.assertLess(max(float(r['max_Q_error_all_rows']) for r in TABLES.values() if r['max_Q_error_all_rows']), 5e-13)
        self.assertEqual(f"{e['noevents'] / e['linear']:.0f}", '3')
        self.assertIn('（3 倍）', T11)
        self.assertIn(f"誤差の検定の失敗は {TABLES['linear']['error_test_failures']} から {TABLES['noevents']['error_test_failures']} に増えました", T11)
        by = rows('byhand.csv')[0]
        for needle in (f"刻みは {by['steps']}（表で `HoldLastPoint` は {TABLES['hold']['steps']}）", f"{by['error_test_failures']} 回（表は {TABLES['hold']['error_test_failures']} 回）", '式 3・変数 3（表の部品は式 8・変数 8）'):
            self.assertIn(needle, T11, needle)
        for needle in ('内側の節点 4 つで時間事象が 4 回', '滑らかは 0 回', 'Tout` は 24 度、`Q` は 1200 W', '6 度・300 W', '8 度・0 W', '時間事象 2 回', '7200 s', '外気 0 度の 7200 s のあと'):
            self.assertIn(needle, T11, needle)
        self.assertEqual((TABLES['last2']['Tout_last'], TABLES['last2']['Q_last'], TABLES['hold']['Tout_last'], TABLES['hold']['Q_last'], TABLES['periodic']['Tout_last'], TABLES['periodic']['Q_last']),
                         ('24', '1200', '6', '300', '8', '0'))

    def test_l211_claims_about_smoothness_and_extrapolation(self):
        # 線形のままでは、入切が 1 時間かけた傾きになる: 表の Q は 1 時間で 0 → 600 になる
        q = [(r[0], r[2]) for r in D.TABLE]
        self.assertEqual([D.table_y(q, h * 3600.0 / 4) for h in (0, 1, 2, 3, 4)], [0.0, 150.0, 300.0, 450.0, 600.0])
        self.assertEqual([D.table_y(q, h * 3600.0 / 4, mode='constant') for h in (0, 1, 3, 4)], [0.0, 0.0, 0.0, 600.0])
        self.assertEqual(D.table_y(q, 3 * 3600.0, mode='constant'), 0.0)
        self.assertIn('**スケジュールは一定で書く**のが素直です', T11)
        # 外挿の既定は LastTwoPoints（上の 24 度・1200 W は、最後の 2 行の直線）
        self.assertEqual(D.table_y([(r[0], r[1]) for r in D.TABLE], 8 * 3600.0), 24.0)
        self.assertEqual(D.table_y(q, 8 * 3600.0), 1200.0)
        # 滑らかな補間は節点で表の値を通り、時間事象を作らない（記録）
        self.assertEqual(TABLES['smooth']['time_events'], '0')
        self.assertIn('滑らかな補間には厳密解を書いていません', T11)
        # NoExtrapolation は結果が出ても、終わりに届かない
        self.assertEqual(BROKEN['no_extrapolation']['last_time'], '18000')
        for needle in ('**検査（式 8・変数 8）も実行の開始も通り**', '18000 s に止まります', '結果の最後の時刻を、頼んだ終わりの時刻と比べます'):
            self.assertIn(needle, T11, needle)

    def test_l211_the_broken_forms_and_the_keys_of_the_diagnostics(self):
        diag = plain_diag()
        rowsets = (('nonmonotone', 'NoName(2,1) (=2.000000) > NoName(3,1) (=1.000000)'), ('column_range', 'The column index 5 is out of range for table matrix "NoName(6,3)"'),
                   ('missing_file', 'Not possible to open file "nofile.txt": No such file or directory'), ('smooth_duplicate', 'not strictly increasing because'))
        for key, needle in rowsets:
            self.assertIn(needle, diag, key)
        for needle in ('`NoName(2,1) (=2.000000) > NoName(3,1) (=1.000000)`', 'not monotonically increasing because NoName(2,1) (=2.000000) > NoName(3,1) (=1.000000)',
                       'The column index 5 is out of range for table matrix "NoName(6,3)"', 'Not possible to open file "nofile.txt": No such file or directory',
                       'The constructor of external object Modelica.Blocks.Types.ExternalCombiTimeTable failed.'):
            self.assertIn(needle.strip('`'), T11, needle)
        for key in ('nonmonotone', 'column_range', 'missing_file', 'smooth_duplicate'):
            self.assertEqual(BROKEN[key]['has_result'], 'False', key)
        self.assertIn('次の 4 つは `checkModel` が通り（式 8・変数 8）', T11)

    def test_l211_what_the_page_says_about_the_files(self):
        for needle in ('先頭が `#1`', '`double tab(6,3)`', '拡張子 `.csv` で選ばれ、`tableName` は要りません', '`nHeaderLines`', '数字でない行は読めません', '最大差 0',
                       '相対の `fileName` は、手元の実行では omc の作業フォルダの下でした', '第三者の気象データではありません', '第三者の気象データも置きません'):
            self.assertIn(needle, T11, needle)
        src = T11.split('## 出典')[1]
        for needle in ('1.27.2 は CI の run 52545461330・52555870175 のログの行だけ', '【未確認】相対の `fileName` の解決の規則', '`timeEvents = AtDiscontinuities`', '1.27.2 が一定の補間の節点を状態事象として探す理由'):
            self.assertIn(needle, src, needle)
        self.assertEqual(sorted(p.name for p in MO.glob('tout_q.*')), ['tout_q.csv', 'tout_q.txt'])

    def test_l211_names_the_files_by_the_ch07_watch(self):
        self.assertIn('07 章の見張りが名前で許す 1 ファイル', T11)

    def test_references_exist_in_the_ledger(self):
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        sources = json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))
        ids = {s['id'] for s in (sources if isinstance(sources, list) else sources['sources'])}
        for n, url in ((1267, 'https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/technical_details.html'),
                       (1268, 'https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Sources.mo'),
                       (1269, 'https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Types.mo')):
            self.assertIn(f'[{n}] {url}', refs)
            self.assertIn(n, ids)
        self.assertIn(1217, ids)

    def test_the_entry_lists_both_pages(self):
        index = (PAGES / 'index.md').read_text(encoding='utf-8')
        self.assertIn('l1-7-result-files.md', index)
        self.assertIn('l2-11-time-tables.md', index)
        self.assertIn('dd_language_data.py', (ROOT / 'src/marimo/README.md').read_text(encoding='utf-8'))


# ---- 確かめる問い -----------------------------------------------------------------------------------------------------------------------

NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')
KINDS = {'手計算', '実行', '誤り'}


def tokens(text):
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'`[^`]*\.(?:py|md|csv|json|mat)`', '', text)
    text = re.sub(r'\bL[123]-\d+(?:-\d+)?', '', text)
    return [t.replace('−', '-') for t in NUM.findall(text)]


def significant(token):
    body = token.lstrip('-')
    return '.' in body or 'e' in body or int(body) >= 10


def matches(token, value):
    body = token.lstrip('-')
    digits = re.split('e', body)[0].replace('.', '').lstrip('0')
    want = abs(float(token))
    if value is None or not math.isfinite(value):
        return False
    low = len(digits.rstrip('0')) or 1
    for sig in range(low, max(low, len(digits)) + 1):
        if float(f'{abs(value):.{sig}g}') == want:
            return True
    return float(f'{abs(value):.1g}') == want and len(digits) <= 1


def parse_exercises():
    text = EXERCISES.read_text(encoding='utf-8')
    body, _, answers = text.partition('\n## 解答\n')
    problems = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S)}
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S)}
    return text, problems, ans


CHECKS = {}


def check(pid):
    def deco(fn):
        CHECKS[pid] = fn
        return fn
    return deco


EX_TABLE = [(0, 20), (2, 8), (4, 2)]


@check('L1-7-1')
def _():
    lay = [(0, 1), (2, 2), (2, 3), (2, -3), (1, 2)]
    return [float(max(abs(i) for t, i in lay if t in (0, 2))), float(max(abs(i) for t, i in lay if t in (0, 1))), -3.0]


CI = ROOT / 'data/language-ci-1272/diag_run52545461330.csv'      # S284: CI の 1.27.2 のログの行の写し


def ci_lines(label):
    with CI.open(newline='', encoding='utf-8') as f:
        return [r['text'] for r in csv.DictReader(f) if r['model'] == label]


def ci_number(label, pattern):
    hits = [m.group(1) for t in ci_lines(label) for m in [re.search(pattern, t)] if m]
    assert len(hits) == 1, (label, pattern, hits)
    return float(hits[0])


@check('L1-7-2')
def _():
    r = D.read_mat_result(ROOM_MAT)
    return [float(len(r)), r['tau'][0], r['T'][-1] + r['Tneg'][-1], D.C, D.G, ci_number('ResultRoom(mat)', r'variables: (\d+)')]


@check('L1-7-3')
def _():
    f = {r['format']: r for r in rows('filter.csv')}
    return [float(f['csv']['column_count']), float(f['mat']['column_count']), float(len(f['mat']['columns'].split()) - len(f['csv']['columns'].split()))]


@check('L2-11-1')
def _():
    return [D.table_y(EX_TABLE, 3600.0), D.table_y(EX_TABLE, 18000.0), D.table_y(EX_TABLE, 18000.0, extrapolation='hold'), D.table_y(EX_TABLE, 18000.0, extrapolation='periodic')]


@check('L2-11-2')
def _():
    a = D.room_exact(D.TABLE, [18000.0])[0]
    b = D.room_exact(D.TABLE, [28800.0], extrapolation='hold', t_end=28800)[0]
    assert abs(b - float(TABLES['hold']['T_last'])) < 1e-7      # 記録の T_last と 1e-7 より小さい差で合う
    return [a, b, 1e-7]


@check('L2-11-3')
def _():
    b = BROKEN['no_extrapolation']
    return [float(b['equations']), float(b['last_time']), float(b['stop_s'])]


# S285: the problems of L3-3 (the page of the ext share).  The values come from src/Python/language/ext.py and the record data/language-data/ext/.
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import ext as EXT  # noqa: E402


@check('L3-3-1')
def _():
    return [3.0, 4.0, float(EXT.row_major_offset((3, 4), (2, 3))), float(EXT.row_major_offset((3, 4), (3, 1)))]


@check('L3-3-2')
def _():
    runs = {r['model']: r for r in rows('ext/runs.csv')}
    err = float(runs['ExtObject']['max_T_error_all_rows'])
    return [EXT.exact('ExtLoss', [20000.0])[0], EXT.exact('ExtInterp', [9000.0])[0], 1e-7 / err, err]


@check('L3-3-3')
def _():
    b = {r['model']: r for r in rows('ext/broken.csv')}
    stages = [r['stage'] for r in b.values()]
    return [float(b['BrokenExtType']['equations']), float(stages.count('link')), float(stages.count('c-compile'))]


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.ans = parse_exercises()

    def test_shape(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（Modelica 言語と道具の掘り下げ資料）data'))
        self.assertEqual(set(self.problems), set(self.ans))
        self.assertEqual(list(self.problems), ['L1-7-1', 'L1-7-2', 'L1-7-3', 'L2-11-1', 'L2-11-2', 'L2-11-3', 'L3-3-1', 'L3-3-2', 'L3-3-3'])
        for pid, (kinds, body) in self.problems.items():
            self.assertTrue(set(kinds.split('・')) <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
        self.assertIn('## L1-7 ', self.text)
        self.assertIn('## L2-11 ', self.text)
        self.assertIn('## L3-3 ', self.text)
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(CHECKS), set(self.problems))
        self.assertEqual({k: v[0] for k, v in self.problems.items()}, {'L1-7-1': '手計算', 'L1-7-2': '実行', 'L1-7-3': '誤り', 'L2-11-1': '手計算', 'L2-11-2': '実行', 'L2-11-3': '誤り', 'L3-3-1': '手計算', 'L3-3-2': '実行', 'L3-3-3': '誤り'})

    def test_practice_problems_name_the_call(self):
        for pid, (kinds, body) in self.problems.items():
            if '実行' in kinds.split('・'):
                self.assertRegex(body, r'[a-z_]+\.[a-z_]+\(', pid)

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for pid, (kinds, body) in self.problems.items():
            given = {t.lstrip('-') for t in tokens(body)}
            got = [t for t in tokens(self.ans[pid]) if significant(t) and t.lstrip('-') not in given]
            values = CHECKS[pid]()
            for t in got:
                self.assertTrue(any(matches(t, v) for v in values), f'{pid}: 解答の数字 {t} に対応する計算が無い')
            for v in values:
                self.assertTrue(any(matches(t, v) for t in tokens(self.ans[pid])), f'{pid}: 計算した値 {v!r} が解答に書かれていない')
            verified += len(set(got))
        self.assertGreaterEqual(verified, 8)

    def test_the_answers_name_the_cause(self):
        self.assertIn('`variableFilter` は時系列の変数を絞るが、`data_1` のパラメータは残る', self.ans['L1-7-3'])
        self.assertIn('符号を反転した別名', self.ans['L1-7-1'])
        self.assertIn('最後の時刻を、頼んだ終わりと比べる', self.ans['L2-11-3'])
        self.assertIn('届かない', self.ans['L2-11-3'])

    def test_the_given_numbers_of_the_problems_are_not_the_ones_of_the_page(self):
        self.assertIn('[0, 20; 2, 8; 4, 2]', self.problems['L2-11-1'][1])                 # 本文の表は 6 行
        self.assertIn('（表, 番号）', self.problems['L1-7-1'][1])

    def test_the_example_values_of_problem_one_are_what_the_reader_gives(self):
        vars_ = [('time', 0, 1), ('x', 2, 2), ('y', 2, 3), ('ny', 2, -3), ('k', 1, 2)]
        got = D.mat_layout(build_result([0.0, 1.0], [[0.0, 1.0], [1.0, 2.0], [3.0, 3.0]], [[0.0, 1.0], [7.0, 7.0]], vars_))
        self.assertEqual((got['data_2'][0], got['data_1'][0]), (3, 2))
        self.assertEqual(D.read_mat_result(build_result([0.0, 1.0], [[0.0, 1.0], [1.0, 2.0], [3.0, 3.0]], [[0.0, 1.0], [7.0, 7.0]], vars_))['ny'][0], -3.0)


# ---- omc_run の拡張 ---------------------------------------------------------------------------------------------------------------------

SIM = {'share': 'data', 'simulate': True, 'args': {'stopTime': 1.0, 'tolerance': 1e-6, 'numberOfIntervals': 10, 'method': '"dassl"'}, 'flags': '', 'options': ''}


class OmcRunExtension(unittest.TestCase):
    def mos(self, mods='', **extra):
        return O._mos('TableRoom', 'TableRoom_x' if mods else 'TableRoom', mods, '/work', {**SIM, **extra})

    def test_the_default_is_csv_and_has_no_variable_filter(self):
        text = self.mos()
        self.assertIn('outputFormat="csv", fileNamePrefix="run"', text)
        self.assertNotIn('variableFilter', text)
        self.assertIn('simulate(TableRoom, stopTime=1.0, tolerance=1e-06, numberOfIntervals=10, method="dassl", outputFormat="csv", fileNamePrefix="run");', text)

    def test_the_mat_format_and_the_filter(self):
        text = self.mos(format='mat', args={**SIM['args'], 'variableFilter': '"T|Qloss"'})
        self.assertIn('variableFilter="T|Qloss", outputFormat="mat"', text)

    def test_quotes_in_a_modification_are_escaped_inside_the_string(self):
        text = self.mos('tableOnFile=true,fileName="t.txt"')
        self.assertIn('loadString("model TableRoom_x = TableRoom(tableOnFile=true,fileName=\\"t.txt\\");");', text)
        plain = self.mos('N=8')
        self.assertIn('loadString("model TableRoom_x = TableRoom(N=8);");', plain)

    def test_the_arguments_and_the_old_call_forms(self):
        import inspect
        sig = inspect.signature(O.run_language_model)
        for name, default in (('output_format', 'csv'), ('variable_filter', None), ('inputs', ()), ('result_bytes', False), ('mods', ''), ('method', 'dassl'), ('defaults', False)):
            self.assertEqual(sig.parameters[name].default, default, name)
        with self.assertRaises(ValueError):
            O.run_language_model('data', 'ResultRoom', stop_time=1.0, tolerance=1e-6, intervals=10, output_format='xml', omc='/nonexistent-omc')

    def test_try_result_reads_both_formats_and_gives_none_for_a_bad_file(self):
        self.assertEqual(O._try_result(ROOM_MAT, 'mat')['tau'][0], 4000.0)
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / 'bad.mat'
            bad.write_bytes(b'not a mat file at all, more than twenty bytes')
            self.assertIsNone(O._try_result(bad, 'mat'))
            self.assertIsNone(O._try_result(Path(d) / 'missing.mat', 'mat'))


# ---- ノートの STRICT の照合を、omc なしで（代役の結果で）動かす ------------------------------------------------------------------------------

def check_dict(eq, var, ok=True):
    return {'equations': eq, 'variables': var, 'completed': ok, 'too_few': False, 'too_many': False, 'failed': not ok, 'balanced': None if eq is None else eq == var}


def fake_factory(perturb=0.0, only=None, boom=None, drop=(), eq_wrong=None, no_mat=False, broken_mat=False):
    """代役の _data_run: 厳密解（に perturb を足したもの）を返す。only が (model, mods) ならその 1 本だけに perturb を足す。"""
    def fake(share, model, stop, intervals, mods='', fmt='csv', inputs=(), flags=''):
        if boom and boom in (model + mods):
            raise RuntimeError('boom')
        t = [stop * i / intervals for i in range(intervals + 1)]
        base = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'simulate': True, 'sim_messages': '', 'build_log': '', 'ok': True}
        hit = perturb if (only is None or only == (model, mods)) else 0.0
        if model == 'ResultRoom':
            res = {'time': t, 'T': [D.result_room_exact(x) + hit for x in t], 'Qloss': [D.G * D.result_room_exact(x) for x in t]}
            n = 4
        elif model == 'ThermoWhen':
            res = {'time': t, 'T': [E.temperature(x) + hit for x in t], 'heater': [1.0 for _ in t]}
            n = 3
        else:
            key = next((k for k, v in D.TABLE_RUNS.items() if v[0] == mods and v[1] == stop), None)
            if key is None:
                res = None if any(w in mods for w in ('nofile', 'columns', '2,8,600;3')) else {'time': [0.0, 18000.0], 'T': [10.0, 7.0]}
                n = 8
            else:
                _m, _s, kw, _i = D.TABLE_RUNS[key]
                kw = dict(kw or {})
                rows_ = kw.pop('rows', D.TABLE)
                ex = D.room_exact(rows_, t, T0=10.0, t_end=stop, **kw) if _i is not None and D.TABLE_RUNS[key][2] is not None else [10.0 for _ in t]
                mode, ext = kw.get('mode', 'linear'), kw.get('extrapolation', 'last2')
                res = {'time': t, 'T': [v + hit for v in ex], 'Tout': [D.table_y([(r[0], r[1]) for r in rows_], x, mode=mode, extrapolation=ext, shift=kw.get('shift', 0.0)) for x in t],
                       'Q': [D.table_y([(r[0], r[2]) for r in rows_], x, mode=mode, extrapolation=ext, shift=kw.get('shift', 0.0)) for x in t]}
                for col in drop:
                    res.pop(col, None)
                n = 8
        if eq_wrong == model:
            n += 1
        out = {**base, 'check': check_dict(n, n), 'result': res}
        if fmt == 'mat':
            out['result_bytes'] = None if no_mat else (b'not a mat file' if broken_mat else ROOM_MAT.read_bytes())
        return out
    return fake


class StrictChecksWithoutOmc(unittest.TestCase):
    def setUp(self):
        out = redirect_stdout(io.StringIO())      # LANG-DIAG の行は、試験の出力に出さない
        out.__enter__()
        self.addCleanup(out.__exit__, None, None, None)

    def test_the_required_part_passes_and_counts(self):
        with mock.patch.object(dd, '_data_run', fake_factory()):
            checks = dd.data_live_all()
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(dd.require(checks, strict=True), (len(checks), 0))
        for what in ('式の数', '変数の数', 'T の厳密解との最大誤差', 'Tout の表との最大差', 'Q の表との最大差'):
            self.assertTrue(any(what in c.name for c in checks), what)
        for key in dd.DATA_TABLE_STRICT:
            self.assertTrue(any(f'TableRoom({key})' in c.name for c in checks), key)

    def test_the_omc_runs_are_at_most_twelve(self):
        calls = []
        base = fake_factory()

        def counting(*a, **k):
            calls.append(a)
            return base(*a, **k)
        with mock.patch.object(dd, '_data_run', counting):
            dd.data_live_all()
            dd.data_live_version_dependent()
        self.assertEqual(len(calls), 12)

    def test_a_wrong_temperature_fails_every_required_run(self):
        with mock.patch.object(dd, '_data_run', fake_factory(perturb=1e-3)):
            bad = dd.failures(dd.data_live_all())
        names = ' '.join(c.name for c in bad)
        for label in ('ResultRoom', 'ThermoWhen', 'TableRoom(linear)', 'TableRoom(constant)', 'TableRoom(file_txt)', 'TableRoom(last2)'):
            self.assertIn(label, names, label)

    def test_a_wrong_count_of_equations_fails(self):
        with mock.patch.object(dd, '_data_run', fake_factory(eq_wrong='ResultRoom')):
            bad = dd.failures(dd.data_live_all())
        self.assertEqual({c.name.split(' の')[1] for c in bad}, {'式の数', '変数の数'})

    def test_a_missing_column_of_the_table_does_not_fail_but_a_missing_time_series_does(self):
        with mock.patch.object(dd, '_data_run', fake_factory(drop=('Tout', 'Q'))):
            self.assertEqual(dd.failures(dd.data_live_all()), [])
        with mock.patch.object(dd, '_data_run', fake_factory(drop=('T',))):
            bad = dd.failures(dd.data_live_all())
        self.assertTrue(any('T' in c.name for c in bad))

    def test_the_mat_part_and_the_version_dependent_part_never_fail_even_when_they_raise(self):
        for kw in ({'no_mat': True}, {'broken_mat': True}):
            with mock.patch.object(dd, '_data_run', fake_factory(**kw)):
                self.assertEqual(dd.failures(dd.data_live_all()), [], kw)
        with mock.patch.object(dd, '_data_run', fake_factory(boom='ContinuousDerivative')):
            self.assertEqual(dd.failures(dd.data_live_version_dependent()), [])

    def test_the_records_pass_the_record_checks(self):
        checks = dd.data_record_checks()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreaterEqual(len(checks), 30)

    def test_a_perturbed_record_fails_the_record_checks(self):
        real = dd.read_rows

        def bad(share, name):
            r = real(share, name)
            if name == 'tables.csv':
                r = [{**x, 'max_T_error_all_rows': '1e-3' if x['key'] == 'linear' else x['max_T_error_all_rows']} for x in r]
            return r
        with mock.patch.object(dd, 'read_rows', bad):
            self.assertTrue(any('linear' in c.name for c in dd.failures(dd.data_record_checks())))

    def test_the_notebook_and_the_helpers(self):
        text = (ROOT / 'src/marimo/dd_language_data.py').read_text(encoding='utf-8')
        for needle in ('dd.data_record_checks()', 'dd.data_live_all()', 'dd.data_live_version_dependent', 'dd.STRICT', 'mo.ui.run_button', 'exercises/data.md', 'l1-7-result-files.md', 'l2-11-time-tables.md'):
            self.assertIn(needle, text, needle)
        self.assertNotIn('/home/', text)
        self.assertEqual(dd.DATA_TABLE_STRICT, ('linear', 'constant', 'file_txt', 'last2'))


class GitTrackedNames(unittest.TestCase):
    def test_the_files_the_tests_read_have_tracked_names(self):
        for p in list(DATA.iterdir()) + list(MO.iterdir()):
            if p.is_file():
                self.assertIn(p.suffix, ('.csv', '.json', '.mat', '.mo', '.txt', '.py'), p.name)
        for p in list(DATA.iterdir()) + [q for q in MO.iterdir() if q.is_file()]:
            if p.suffix != '.pyc':
                self.assertEqual(subprocess.run(['git', 'check-ignore', '-q', str(p)], cwd=ROOT).returncode, 1, p.name)       # 1 = 無視されていない


if __name__ == '__main__':
    unittest.main()
