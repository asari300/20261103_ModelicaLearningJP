"""S290: 独立の監査の試験。Modelica 言語と道具の掘り下げ資料の `data` の 3 ページ（L1-7 結果ファイルの読み方・L2-11 時系列を入力にする・L3-3 外部関数）。
標準ライブラリだけ、通信しない、omc を呼ばない。

書き手の試験（test_language_data.py・test_language_data_nodes.py・test_language_ext.py）は、記録と本文を、書き手の src/Python/language/data_io.py・ext.py が計算した値と突き合わせていた。ここは別の道:
- MATv4 の読み手を別に書いた（data/language-data-audit-2026-12/indep_data.py。struct で頭の 5 つの int32・名前・数。変換をせず、保存の寸法と中身から向きを決める）。
  コミットした .mat 2 つを読み、書き手の読み手と全部の値で比べる。`name`・`description`・`dataInfo` は列が 1 変数、`data_1`・`data_2` は行が 1 変数（手引きの「全部を転置」は前の 3 つに当たる）
- 表を読む室の厳密解を、MSL の説明の文から書いた表の評価（区間ごとの指数関数の連結と、別に書いた Runge-Kutta）で計算し直し、手元の omc の結果（omc_probes_a.json。全部の行で測った）と比べる
- 書き手の NODE_TOL = 1e-3 s の照合を、書き手の試験に無い形（遅れ・早まり・行き来・2 つ前の区間の値・境）の代役の結果で突く
- 外部関数は、仕様 3.6 の 12.9（12.9.5 の例と 12.9.6 の一覧まで）と、手元の omc の実験（omc_probes_b.json。出力が 2 つ・Integer・Boolean・列挙型・String・暗黙の呼び出しの配列・行優先・Include の無い関数の prototype・型の食い違い）
- 1.27.2 の写し（run 52545461330・52555870175）の行と、ページの表
omc を動かすのは data/language-data-audit-2026-12/omc_probes_a.py と omc_probes_b.py だけ（手元で 1 回ずつ）。
"""
import csv
import hashlib
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'data/language-data-audit-2026-12'
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'tests'))
import data_io as D  # noqa: E402  書き手の読み手（比べる相手）

# 別の監査にも似た名前があるので、名前でなくパスで読む（core の群は 1 つのプロセスで全部の試験を回す）
_spec = importlib.util.spec_from_file_location('data_audit_indep_data', AUDIT / 'indep_data.py')
IN = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(IN)

DATA = ROOT / 'data/language-data'
CI = ROOT / 'data/language-ci-1272'
DEEP = ROOT / 'book/deep-dive/language'
T7 = (DEEP / 'l1-7-result-files.md').read_text(encoding='utf-8')
T11 = (DEEP / 'l2-11-time-tables.md').read_text(encoding='utf-8')
T33 = (DEEP / 'l3-3-external-functions.md').read_text(encoding='utf-8')
PA = json.loads((AUDIT / 'omc_probes_a.json').read_text(encoding='utf-8'))
PB = json.loads((AUDIT / 'omc_probes_b.json').read_text(encoding='utf-8'))
MATS = {'ResultRoom': DATA / 'ResultRoom.mat', 'ThermoWhen': DATA / 'ThermoWhen.mat'}


def csv_rows(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def prose(text):
    return text.split('\n## 出典')[0]


def sources(text):
    return text.split('\n## 出典')[1]


def ci_lines(run):
    out = {}
    for r in csv_rows(CI / f'diag_run{run}.csv'):
        out.setdefault(r['model'], []).append(r['text'])
    return out


def tables():
    return {r['key']: r for r in csv_rows(DATA / 'tables.csv')}


class IndependentMatReader(unittest.TestCase):
    """L1-7: 自分で書いた読み手が、コミットした 2 つの .mat を書き手の読み手と全部の値で同じに読む。向きは寸法と中身で決める。"""

    def test_the_two_readers_agree_on_every_value(self):
        for name, path in MATS.items():
            mine, theirs = IN.mat_variables(path), D.read_mat_result(path)
            self.assertEqual(set(mine), set(theirs), name)
            for k in mine:
                self.assertEqual(mine[k]['values'], theirs[k], (name, k))

    def test_the_stored_shapes_decide_the_orientation(self):
        # 手引きの n x m（n = 変数の数）に対し、name・description・dataInfo は保存が m x n（列が 1 変数）。data_1・data_2 は手引きの書く寸法のまま（行が 1 変数）
        f = IN.check_orientation(MATS['ResultRoom'])
        self.assertEqual((f['Aclass'], f['name'], f['description'], f['dataInfo'], f['data_1'], f['data_2']), ((4, 11), (11, 14), (47, 14), (4, 14), (7, 2), (4, 22)))
        g = IN.check_orientation(MATS['ThermoWhen'])
        self.assertEqual((g['name'], g['description'], g['dataInfo'], g['data_1'], g['data_2']), ((12, 12), (62, 12), (4, 12), (7, 2), (6, 232)))

    def test_the_stored_name_rows_are_the_longest_name_plus_one(self):
        # 手引きは m を「最長の名前の長さ」と書くが、保存は NUL 1 つ分だけ多い（ページは m を書いていない）
        for name, path in MATS.items():
            mats = IN.mat_parts(path)
            for key in ('name', 'description'):
                longest = max(len(IN.text_of(c)) for c in IN.stored_cols(mats[key]))
                self.assertEqual(mats[key][1], longest + 1, (name, key))

    def test_the_first_row_of_data_1_is_the_time_span_and_the_parameters_follow(self):
        for name, path in MATS.items():
            d1 = IN.stored_rows(IN.mat_parts(path)['data_1'])
            self.assertEqual(d1[0], [0.0, 20000.0], name)
            self.assertEqual([r[0] for r in d1[1:]], [r[1] for r in d1[1:]], name)       # a parameter has the same value at the start and at the stop
        v = IN.mat_variables(MATS['ResultRoom'])
        self.assertEqual({k: x['index'] for k, x in v.items() if x['table'] == 1}, {'C': 2, 'G': 3, 'Gcopy': 4, 'Q': 5, 'Tout': 6, 'tau': 7})

    def test_the_type_word_of_a_text_matrix_is_uint8_text(self):
        # 型の語は 51 = P 5 (uint8) と T 1 (文字)。手引きの「int8」と同じ ASCII の並び
        mats = IN.mat_matrices(MATS['ResultRoom'])
        self.assertEqual([(m[0], m[3], m[4]) for m in mats], [('Aclass', 5, True), ('name', 5, True), ('description', 5, True), ('dataInfo', 2, False), ('data_1', 0, False), ('data_2', 0, False)])

    def test_the_aliases_the_signs_and_the_repeated_times(self):
        v = IN.mat_variables(MATS['ResultRoom'])
        self.assertEqual((v['Tneg']['table'], v['Tneg']['index']), (2, -2))
        self.assertEqual((v['der(Tneg)']['table'], v['der(Tneg)']['index']), (2, -3))
        self.assertEqual(v['T']['index'], v['Tcopy']['index'])
        self.assertTrue(all(a == -b or (a == 0.0 and b == 0.0) for a, b in zip(v['Tneg']['values'], v['T']['values'])))
        self.assertEqual({k: (x['interp'], x['extrap']) for k, x in v.items() if (x['interp'], x['extrap']) != (0, 0)}, {'time': (0, -1)})
        t = v['time']['values']
        self.assertEqual([x for i, x in enumerate(t[:-1]) if t[i + 1] == x], [20000.0])
        self.assertEqual(len(t), 22)
        w = IN.mat_variables(MATS['ThermoWhen'])
        tt = w['time']['values']
        pairs = [i for i in range(len(tt) - 1) if tt[i] == tt[i + 1]]
        self.assertEqual(len(pairs), 16)
        self.assertEqual(sum(1 for i in pairs if w['heater']['values'][i] != w['heater']['values'][i + 1]), 7)

    def test_the_exact_solutions_of_the_two_rooms_hold_over_every_row(self):
        v = IN.mat_variables(MATS['ResultRoom'])
        err = max(abs(a - IN.result_room_exact(t)) for a, t in zip(v['T']['values'], v['time']['values']))
        self.assertAlmostEqual(err, 4.7577e-9, delta=5e-13)
        self.assertEqual(max(abs(q - 50.0 * T) for q, T in zip(v['Qloss']['values'], v['T']['values'])), 0.0)
        w = IN.mat_variables(MATS['ThermoWhen'])
        sw = IN.thermo_switch_times()
        self.assertEqual([round(t, 3) for t, _on, _T in sw], [3665.163, 6437.752, 8676.215, 11448.804, 13687.267, 16459.855, 18698.319])
        err = max(abs(a - IN.thermo_exact(t, sw)) for a, t in zip(w['T']['values'], w['time']['values']))
        self.assertAlmostEqual(err, 2.1404e-8, delta=5e-12)

    def test_the_rows_of_the_thermostat_are_a_100_s_grid_plus_the_event_rows(self):
        # 232 = 201 の格子（100 s ごと）+ 事象の 30 行 + 終わりの時刻のもう 1 行。ページの「1000 s ごと」は 21 行にしかならない
        tt = IN.mat_variables(MATS['ThermoWhen'])['time']['values']
        grid = [x for x in tt if abs(x / 100 - round(x / 100)) < 1e-9]
        self.assertEqual((len(tt), len(set(grid)), len(tt) - len(grid)), (232, 201, 30))
        self.assertEqual(len({x for x in tt if abs(x / 1000 - round(x / 1000)) < 1e-9}), 21)


class FreshRunOfTheRecord(unittest.TestCase):
    """手元の omc 1.28.0-dev.beta.2 で、記録と同じ 2 つの結果を csv と mat で取り直した（omc_probes_a.py の 1 回）。"""

    def test_the_fresh_mat_files_are_the_committed_files_byte_for_byte(self):
        for name, path in MATS.items():
            self.assertEqual(PA['files'][name]['mat_sha256'], hashlib.sha256(path.read_bytes()).hexdigest(), name)
        self.assertEqual((PA['files']['ResultRoom']['mat_bytes'], PA['files']['ThermoWhen']['mat_bytes']), (2063, 12539))

    def test_the_csv_and_the_mat_agree_to_the_last_digit_the_csv_writes(self):
        f = {r['model']: r for r in csv_rows(DATA / 'files.csv')}
        for name in ('ResultRoom', 'ThermoWhen'):
            fresh = PA['files'][name]
            self.assertEqual(fresh['csv_bytes'], int(f[name]['csv_bytes']))
            self.assertAlmostEqual(fresh['max_abs_diff'], float(f[name]['max_csv_mat_difference']), delta=1e-18 + 1e-9 * fresh['max_abs_diff'])
            self.assertEqual(fresh['worst_abs_column'], f[name]['worst_column'])
            self.assertEqual((fresh['rows'], fresh['csv_columns'], fresh['mat_variables']), (int(f[name]['rows']), int(f[name]['csv_columns']), int(f[name]['mat_columns'])))
            self.assertEqual(fresh['mat_only'], f[name]['mat_only_columns'].split())
            self.assertEqual(fresh['max_significant_digits_in_csv'], 16)          # the page: the csv writes 16 digits
            self.assertLess(fresh['max_rel_diff'], 4e-16)
        self.assertAlmostEqual(PA['files']['ResultRoom']['max_abs_diff'], 5.7e-14, delta=5e-16)
        self.assertAlmostEqual(PA['files']['ThermoWhen']['max_abs_diff'], 3.6e-12, delta=5e-14)

    def test_the_filter_keeps_the_parameters_in_the_mat(self):
        self.assertEqual(PA['filter']['csv'], ['time', 'T', 'Qloss'])
        self.assertEqual(PA['filter']['mat'], ['time', 'T', 'Qloss', 'C', 'G', 'Gcopy', 'Q', 'Tout', 'tau'])


class Ci1272Copies(unittest.TestCase):
    """ページの「版で違った所」の表の 1.27.2 の値を、写し（run 52545461330）の行と 1 つずつ。"""

    def test_the_table_of_the_versions_is_the_copy(self):
        c = ci_lines('52545461330')
        res_csv = next(t for t in c['ResultRoom'] if t.startswith('columns:') and 'der(Tcopy)' not in t and 'C,' not in t)
        self.assertEqual(res_csv.count(','), 5)                                                       # 6 columns
        self.assertNotIn('der(Tcopy)', ' '.join(c['ResultRoom']))
        m = c['ResultRoom(mat)']
        self.assertIn('bytes: 1903', m[0])
        self.assertIn('variables: 12', m[0])
        self.assertIn('data_1: 7 x 2, data_2: 4 x 22', m[0])
        self.assertIn('Tneg:2,-2,0,0', m[1])
        self.assertIn('rows csv/mat: 22/22, columns csv/mat: 6/12', m[2])
        self.assertTrue(m[2].split('max relative difference vs csv: ')[1].startswith('2.15'))
        t = c['ThermoWhen(mat)']
        self.assertIn('bytes: 12575', t[0])
        self.assertIn('data_2: 6 x 232', t[0])
        self.assertIn('rows csv/mat: 232/232', t[2])
        self.assertTrue(t[2].split('max relative difference vs csv: ')[1].startswith('3.60'))
        self.assertEqual(c['ResultRoom(csv)'], ['rows: 22, times that appear twice: 1'])
        self.assertEqual(c['ThermoWhen(csv)'], ['rows: 232, times that appear twice: 16'])

    def test_the_page_table_says_what_the_copy_says(self):
        for needle in ('| `ResultRoom` の mat | 2063 バイト・14 変数 | 1903 バイト・12 変数 |', '| `ThermoWhen` の mat | 12539 バイト・12 変数 | 12575 バイト・12 変数 |',
                       '| 行数（`ResultRoom`・`ThermoWhen`） | 22・232 | 同じ |', '| 同じ時刻が 2 行ある時刻 | 1・16 | 同じ |', '| csv と mat の最大の相対差 | （上の絶対差） | 2.2e-16・3.6e-16 |'):
            self.assertIn(needle, T7)

    def test_the_node_rows_of_run_52555870175(self):
        c = ci_lines('52555870175')['TableRoom(constant)']
        self.assertIn('Tout 11 rows near 4 jumping nodes, Q 8 rows near 3 jumping nodes', c[0])
        offsets = [float(x) for line in c[2:6] for x in re.findall(r'\+([0-9.]+e-10) s', line)]
        self.assertEqual((min(offsets), max(offsets)), (1.091e-10, 1.892e-10))
        self.assertEqual(sorted(set(float(x) for x in re.findall(r'\+([0-9.]+e-1[01]) s', ' '.join(c)))), [8.185e-11, 1.091e-10, 1.801e-10, 1.892e-10])
        for line in c[2:6]:                                                                               # each interior node: the node time itself once (left), then two rows at +1e-10 (left, right)
            self.assertIn('exact 1', line)
            self.assertIn('rows within 0.001 s 3', line)
        self.assertIn('4 state events, 0 time events', ' '.join(ci_lines('52545461330')['TableRoom']))
        self.assertIn('`Tout` 11 行・`Q` 8 行', T11)
        self.assertIn('+8.2e-11〜+1.9e-10 s', T11)


class IndependentTables(unittest.TestCase):
    """L2-11: 表の評価は MSL の説明の文から、室の厳密解は区間ごとの指数関数の連結と別の Runge-Kutta から。"""

    def test_the_evaluator_reproduces_the_example_of_the_block_documentation(self):
        doc = [(0, 0), (1, 0), (1, 1), (2, 4), (3, 9), (4, 16)]
        ev = lambda t, side='right': IN.tab_eval(doc, 1, t, scale=1.0, side=side)   # noqa: E731
        self.assertEqual((ev(1.0, 'left'), ev(1.0), ev(1.5), ev(2.0), ev(5.0)), (0.0, 1, 2.5, 4.0, 23.0))   # MSL Sources.mo:1822-1829

    def test_the_closed_form_and_the_runge_kutta_agree_at_every_break_point(self):
        for smooth, extra, stop in (('linear', 'last2', 18000), ('constant', 'last2', 18000), ('linear', 'periodic', 28800), ('linear', 'hold', 28800)):
            segs = IN.u_segments(IN.TABLE, stop, smooth, extra)
            nodes = [a for a, *_ in segs] + [float(stop)]
            self.assertLess(max(abs(a - b) for a, b in zip(IN.room_at(segs, nodes), IN.room_rk4(segs, nodes))), 1e-10, (smooth, extra))

    def test_the_eight_errors_of_the_page_are_those_of_a_fresh_run(self):
        t = tables()
        for key in ('linear', 'constant', 'hold', 'last2', 'periodic', 'shift', 'jump', 'noevents', 'file_txt', 'file_csv'):
            mine = PA['cases'][key]
            self.assertAlmostEqual(mine['max_T_error'], float(t[key]['max_T_error_all_rows']), delta=2e-17 + 1e-8 * mine['max_T_error'], msg=key)
            self.assertLess(mine['max_Tout_error'], 1e-12, key)
            self.assertLess(mine['max_Q_error'], 1e-12, key)
            self.assertEqual((mine['equations'], mine['rows'], mine['time_events'], mine['state_events'], mine['steps'], mine['error_test_failures']),
                             (int(t[key]['equations']), int(t[key]['rows']), int(t[key]['time_events']), int(t[key]['state_events']), int(t[key]['steps']), int(t[key]['error_test_failures'])), key)
        self.assertLess(PA['cases']['linear']['max_Tout_error'], 5e-15)
        self.assertAlmostEqual(PA['cases']['byhand']['max_T_error'], 1.2768e-8, delta=1e-12)       # the room read by the Modelica function of L2-2, held outside (28800 s)
        self.assertEqual((PA['cases']['byhand']['steps'], PA['cases']['byhand']['error_test_failures'], PA['cases']['byhand']['time_events']), (559, 55, 0))

    def test_the_numbers_of_the_page_come_from_these_errors(self):
        for needle in ('4.4e-9', '6.0e-9', '1.1e-8、5.5e-9、4.4e-9', '5.6e-9', '5.8e-9', '1.3e-8（3 倍）', '11 から 57', '559（表で `HoldLastPoint` は 584）', '55 回（表は 3 回）'):
            self.assertIn(needle, T11)

    def test_the_end_values_at_8_hours(self):
        c = PA['cases']
        self.assertEqual([(c[k]['Tout_last'], c[k]['Q_last']) for k in ('last2', 'hold', 'periodic')], [(24.0, 1200.0), (6.0, 300.0), (8.0, 0.0)])
        self.assertAlmostEqual(c['last2']['T_last'], 35.2438356, places=6)

    def test_the_smooth_interpolation_passes_the_nodes_and_differs_from_the_linear_one(self):
        s = PA['smooth_vs_linear']
        self.assertEqual(s['node_values_Tout'], [10.0, 4.0, 8.0, 8.0, 0.0, 6.0])
        self.assertAlmostEqual(s['max_Tout_difference'], 2.0, delta=0.01)
        self.assertAlmostEqual(s['max_T_difference'], 1.2, delta=0.01)

    def test_the_constant_segments_with_last_two_points_extrapolate_linearly(self):
        # MSL の説明（Sources.mo:1774-1778）: 一定の補間でも LastTwoPoints は最後の 2 行の直線。手元の omc も 8 時間で 24 度・1200 W（ページは【未確認】としていた）
        x = PA['cases']
        self.assertEqual((x['x_cs_last2']['Tout_last'], x['x_cs_last2']['Q_last']), (24.0, 1200.0))
        self.assertLess(x['x_cs_last2']['max_T_error'], 1.1e-8)               # 直線の外挿の厳密解（自前）との最大誤差
        self.assertEqual(IN.tab_eval(IN.TABLE, 1, 28800.0, 'constant', 'last2'), 24.0)
        # 同じ 8 時間の端: 保つ 6/300、周期 8/0（滑らかでも同じ）、滑らかの LastTwoPoints は端の導関数で 45/1650
        self.assertEqual([(x[k]['Tout_last'], x[k]['Q_last']) for k in ('x_cs_hold', 'x_cs_per', 'x_cd_hold', 'x_cd_per', 'x_cd_last2')], [(6.0, 300.0), (8.0, 0.0), (6.0, 300.0), (8.0, 0.0), (45.0, 1650.0)])
        self.assertLess(x['x_cs_hold']['max_T_error'], 7e-9)
        self.assertLess(x['x_cs_per']['max_T_error'], 7e-9)

    def test_no_extrapolation_stops_at_the_end_of_the_table_for_the_three_interpolations(self):
        for key in ('x_lin_none', 'x_cs_none', 'x_cd_none'):
            c = PA['cases'][key]
            self.assertEqual(c['equations'], 8, key)                       # 検査は通る
            self.assertTrue(c['has_result'], key)
            self.assertEqual(c['last_time'], 18000.0, key)                 # 頼んだ 28800 s の前の、表の終わりで止まる
            self.assertIn('Extrapolation error: Time must be less or equal', c['message'], key)
            self.assertFalse(c['finished'], key)

    def test_the_four_broken_tables_pass_the_check_and_stop_with_the_sentences_of_the_page(self):
        b = {k: PA['cases'][k] for k in ('b_nonmono', 'b_column', 'b_nofile', 'b_smoothdup')}
        self.assertTrue(all(c['equations'] == 8 and not c['finished'] for c in b.values()))
        self.assertTrue(all('The constructor of external object Modelica.Blocks.Types.ExternalCombiTimeTable failed.' in c['message'] for c in b.values()))
        want = {'b_nonmono': 'not monotonically increasing because NoName(2,1) (=2.000000) > NoName(3,1) (=1.000000)', 'b_column': 'The column index 5 is out of range for table matrix "NoName(6,3)"',
                'b_nofile': 'Not possible to open file "nofile.txt": No such file or directory', 'b_smoothdup': 'not strictly increasing because NoName(2,1) (=1.000000) >= NoName(3,1) (=1.000000)'}
        for k, s in want.items():
            self.assertIn(s, b[k]['message'].replace('\\"', '"'), k)
            self.assertIn(s, T11)

    def test_the_text_table_format_is_the_one_of_the_block_documentation(self):
        # MSL Sources.mo:1898-1908: 先頭の 2 文字は #1、次に `double tab1(6,2)`（型は double か float）、数の区切りは空白・タブ・コンマ・セミコロン、# から行末は注釈
        txt = (ROOT / 'src/Modelica/language-experiments/data/tout_q.txt').read_text(encoding='utf-8').splitlines()
        self.assertEqual(txt[0], '#1')
        self.assertRegex(txt[1], r'^double tab\(6,3\)\s+#')
        self.assertEqual(len([l for l in txt[2:] if l.strip()]), 6)
        for needle in ('先頭が `#1`', '`double tab(6,3)`', '`#` から行末は注釈'):
            self.assertIn(needle, T11)


class NodeToleranceProbes(unittest.TestCase):
    """書き手の NODE_TOL = 1e-3 s の照合（data_io.y_checks）を、書き手の試験に無い形の代役の結果で突く。結果は自分の表の評価の値から組む。"""
    TOL_Y = 1e-9
    NODES = [3600.0 * k for k in (1, 2, 3, 4)]

    @staticmethod
    def side(b, side):
        return (IN.tab_eval(IN.TABLE, 1, b, 'constant', 'last2', side=side), IN.tab_eval(IN.TABLE, 2, b, 'constant', 'last2', side=side))

    def result(self, variant, delta=0.0, stale=False):
        """100 s の格子の結果。内側の節点（1〜4 時間）に variant の行を足す。"""
        times, tout, q = [], [], []
        add = lambda t, v: (times.append(t), tout.append(v[0]), q.append(v[1]))   # noqa: E731
        for i in range(0, 181):
            t = 100.0 * i
            if t in self.NODES:
                lv, rv = self.side(t, 'left'), self.side(t, 'right')
                if variant == 'late':             # 跳びが delta 秒遅れて効く（左の値が節点のあとも続く）
                    add(t, lv), add(t + delta, lv), add(t + delta, rv)
                elif variant == 'early':          # 跳びが delta 秒早く効く
                    add(t - delta, lv), add(t - delta, rv), add(t, rv)
                elif variant == 'chatter':        # 左・右・左・右の行き来
                    add(t, lv), add(t + 1e-10, lv), add(t + 1e-10, rv), add(t + 2e-10, lv), add(t + 2e-10, rv)
                elif variant == 'twice_stale':    # 左の値のつもりで、1 つ前の区間のさらに前の区間の値
                    prev = self.side(t - 7200.0 if t >= 7200.0 else 0.0, 'right')
                    add(t, lv), add(t + 1e-10, prev), add(t + 1e-10, rv)
                elif variant == 'one_row':        # 事象の行が無く、節点の行は右の値だけ
                    add(t, rv)
                else:
                    raise ValueError(variant)
            else:
                add(t, (IN.tab_eval(IN.TABLE, 1, t, 'constant', 'last2'), IN.tab_eval(IN.TABLE, 2, t, 'constant', 'last2')))
        return {'time': times, 'T': [10.0] * len(times), 'Tout': tout, 'Q': q}

    def worst(self, res):
        chk = D.y_checks('constant', res)
        return max(chk['Tout'][0], chk['Q'][0])

    def test_a_jump_that_takes_effect_0p9_ms_late_passes_the_rows_check(self):
        for delta in (1e-6, 1e-4, 9e-4):                                   # 1e-3 itself is a float-rounding edge of `<=`, left out
            self.assertLessEqual(self.worst(self.result('late', delta)), self.TOL_Y, delta)

    def test_a_jump_that_takes_effect_0p9_ms_early_passes_too(self):
        for delta in (1e-4, 9e-4):
            self.assertLessEqual(self.worst(self.result('early', delta)), self.TOL_Y, delta)

    def test_the_window_ends_at_the_tolerance(self):
        self.assertGreater(self.worst(self.result('late', 1.01e-3)), 1.0)           # 窓の外では跳びの大きさ（Tout 4 以上）だけ外れる

    def test_chattering_rows_and_a_missing_event_row_pass(self):
        self.assertLessEqual(self.worst(self.result('chatter')), self.TOL_Y)
        self.assertLessEqual(self.worst(self.result('one_row')), self.TOL_Y)

    def test_a_value_from_two_intervals_back_is_caught(self):
        res = self.result('twice_stale')
        self.assertGreater(self.worst(res), 1.0)

    def test_a_linear_table_is_not_relaxed_a_value_shifted_by_the_tolerance_is_caught(self):
        rows = [(r[0], r[1]) for r in IN.TABLE]
        res = {'time': [], 'Tout': [], 'Q': [], 'T': []}
        for t in (3500.0, 3600.0 - 1e-3, 3600.0, 3600.0 + 1e-3, 3700.0):
            shifted = t - 1e-3 if t == 3600.0 + 1e-3 else t               # 節点のあとの行が、1e-3 s 前の時刻の線形補間の値を持つ
            res['time'].append(t)
            res['Tout'].append(IN.tab_eval(IN.TABLE, 1, shifted, 'linear', 'last2'))
            res['Q'].append(IN.tab_eval(IN.TABLE, 2, t, 'linear', 'last2'))
            res['T'].append(10.0)
        self.assertGreater(D.y_checks('linear', res)['Tout'][0], 1e-7)
        self.assertEqual(D.y_checks('linear', res)['Tout'][2], 0)      # 跳びのある節点が 0

    def test_the_T_check_is_what_catches_a_late_jump_and_it_starts_at_about_3e_5_s(self):
        # 窓（1e-3 s）の中の遅れを、行の照合は通す。通さないのは T の照合（1e-7 K）で、跳びが遅れるときの T の変化は 2.88e-3 K/s × 遅れ
        tol_t = float(re.search(r'DATA_TOL_T = ([0-9.e-]+)', (ROOT / 'src/marimo/_dd_language.py').read_text(encoding='utf-8')).group(1))
        base = PA['cases']['constant']['max_T_error']
        self.assertEqual(tol_t, 1e-7)
        self.assertLess(IN.worst_T_shift(2e-5) + base, tol_t)           # 2e-5 s 遅れは T の照合も通る
        self.assertGreater(IN.worst_T_shift(4e-5) + base, tol_t)        # 4e-5 s 遅れは T の照合が止める
        self.assertGreater(IN.worst_T_shift(9e-4), 10 * tol_t)
        self.assertAlmostEqual(IN.worst_T_shift(1e-3) / 1e-3, 2.88e-3, delta=1e-5)
        self.assertGreater(D.NODE_TOL / 4e-5, 20)                       # 窓は、T の照合が実際に止める遅れの 20 倍以上広い


class WriterHelperAfterTheAudit(unittest.TestCase):
    def test_constant_segments_with_last_two_points_extrapolate_by_the_line_in_the_writers_table_y_too(self):
        # 直す前: data_io.table_y は ConstantSegments のとき LastTwoPoints を定数にしていた（MSL の説明と手元の omc は直線）
        rows = [(r[0], r[1]) for r in D.TABLE]
        self.assertEqual(D.table_y(rows, 28800.0, mode='constant', extrapolation='last2'), 24.0)
        self.assertEqual(D.table_y(rows, 28800.0, mode='constant', extrapolation='hold'), 6)
        self.assertEqual(D.table_y(rows, 28800.0, mode='linear', extrapolation='last2'), 24.0)


class L3Spec(unittest.TestCase):
    """L3-3: 仕様 3.6 の 12.9（引用の表 spec_checks.csv と手元の omc の実験）とページ。"""
    ROWS = csv_rows(AUDIT / 'spec_checks.csv')

    def test_the_table_has_the_columns_and_every_source(self):
        self.assertEqual(list(self.ROWS[0]), ['source', 'section', 'quoted words', 'supports', 'verdict'])
        self.assertGreaterEqual(len(self.ROWS), 39)
        sources_ = {r['source'].split(':')[0] for r in self.ROWS}
        for s in ('Modelica 3.6 12', 'MSL 4.1.0+maint.om Blocks/Sources.mo', 'MSL 4.1.0+maint.om Blocks/Types.mo', "OpenModelica User's Guide 1.27.2 Technical Details"):
            self.assertIn(s, sources_)
        for r in self.ROWS:
            self.assertTrue(r['quoted words'] and r['supports'] and r['verdict'], r)
        sections = {r['section'] for r in self.ROWS if r['source'] == 'Modelica 3.6 12'}
        for s in ('12.9.1.1', '12.9.1.2', '12.9.2', '12.9.3', '12.9.4', '12.9.5.2', '12.9.5.3', '12.9.6.2', '12.9.7'):
            self.assertIn(s, sections)

    def test_the_findings_are_in_the_table(self):
        text = '\n'.join(r['verdict'] for r in self.ROWS)
        for key in ('言い足りない', '欠け', '最長 + 1', '先頭の行は時刻の開始と終了', 'ConstantSegments でも直線'):
            self.assertIn(key, text)

    def test_two_outputs_pointers_and_a_function_value(self):
        a = PB['ExtAuditA']
        self.assertLess(a['max_relative_error'], 1e-12)
        self.assertEqual(a['rows'], 26)
        protos = ' '.join(a['prototypes']['commented'])
        # 12.9.5.2: 関数の値が無く、出力は両方ポインタ。12.9.5.3: 左辺の出力が戻り値で、ほかはポインタ
        self.assertIn('extern void a_two(double (*_x*), double* (*_u1*), int (*_y*), int* (*_u2*))', protos)
        self.assertIn('extern double a_both(double (*_x*), int (*_y*), int* (*_o1*))', protos)

    def test_integer_boolean_enumeration_and_string_follow_the_default_mapping(self):
        protos = ' '.join(PB['ExtAuditA']['prototypes']['commented'])
        self.assertIn('extern double a_kinds(int (*_n*), int (*_b*), int (*_m*), const char* (*_s*))', protos)      # Integer / Boolean / enumeration → int, String → const char *
        self.assertIn('extern const char* a_word(int (*_n*))', protos)                                             # a String returned by value: const char *
        self.assertIn('extern void a_word2(int (*_n*), const char** (*_w*))', protos)                              # a String output: const char **
        # ExtAuditA の r = k + 10 b + 100 m + 1000 len("ab"): m が 1 から数える（low = 1）ことは、全部の行で相対誤差 1e-12 以下で合うことが示す
        self.assertLess(PB['ExtAuditA']['max_relative_error'], 1e-12)

    def test_an_array_without_an_explicit_call_is_followed_by_a_size_t_and_a_matrix_goes_row_major(self):
        b = PB['ExtAuditB']
        self.assertEqual(b['max_relative_error'], 0.0)
        self.assertIn('extern double sumv(const double* (*_x*), size_t);', b['prototypes']['commented'])
        self.assertIn('extern double b_mat(const double* (*_a*), size_t, size_t);', b['prototypes']['commented'])
        self.assertIn('extern void b_fill(double (*_a*), double* (*_y*), size_t);', b['prototypes']['commented'])       # an output array: a pointer and a size_t
        self.assertEqual((b['r_at_0'], b['r_if_column_major']), (230.42, 230.54))                                      # [1 2 3; 4 5 6]: a[1*3+0] = 4 (row-major), column-major would read 5

    def test_a_function_with_an_include_has_its_prototype_only_in_a_comment_and_one_without_gets_a_live_extern(self):
        b = PB['ExtAuditB']['prototypes']
        self.assertEqual(b['live'], ['extern double b_noinc(double /*_x*/);'])
        self.assertEqual(len(b['commented']), 4)
        for k in ('ExtAuditA', 'ExtAuditSilent'):
            self.assertEqual(PB[k]['prototypes']['live'], [], k)

    def test_a_value_type_that_does_not_fit_is_converted_silently(self):
        s = PB['ExtAuditSilent']
        self.assertTrue(s['truncated_not_rounded'])
        self.assertEqual((s['y_at']['6'], s['y_at']['18']), (1.0, 4.0))                                                # time / 4 = 1.5 and 4.5 reach C as 1 and 4
        self.assertEqual(s['prototypes']['commented'], ['extern double c_trunc(double (*_x*));'])

    def test_the_default_type_map_of_the_writers_table_is_the_table_of_the_specification(self):
        import ext
        self.assertEqual(ext.TYPE_MAP['Boolean'], ('int', 'int *'))
        self.assertEqual(ext.TYPE_MAP['String'], ('const char *', 'const char **'))
        self.assertEqual(ext.TYPE_MAP['Real[n]'][0], 'const double *, size_t')


class Ci1272Ext(unittest.TestCase):
    """L3-3 が run 52575472434（S288）の写しについて書いた文を、写しの行と 1 つずつ（S290 が読んだ。誤りは見つからなかった）。"""
    C = ci_lines('52575472434')

    def num(self, model, key):
        return next(float(re.search(re.escape(key) + r': ([0-9.e+-]+)', t).group(1)) for t in self.C[model] if key + ':' in t)

    def test_the_four_that_ran_have_the_counts_of_the_page(self):
        want = {'ExtLoss': ('4 equation(s) and 4 variable(s)', 'rows: 22, columns: 7'), 'ExtLossH': ('4 equation(s) and 4 variable(s)', 'rows: 22, columns: 7'),
                'ExtInterp': ('6 equation(s) and 6 variable(s)', 'rows: 182, columns: 9'), 'ExtObject': ('6 equation(s) and 6 variable(s)', 'rows: 182, columns: 9')}
        for m, (eq, rows) in want.items():
            text = ' | '.join(self.C[m])
            self.assertIn(eq, text, m)
            self.assertIn(rows, text, m)
            self.assertIn('max |T - Tmo|: 0', text, m)
        self.assertEqual(round(self.num('ExtLoss', 'max |T - exact|') * 1e9, 3), 4.745)      # 手元は 4.758e-9: 3 桁目から違う
        self.assertEqual(self.num('ExtLoss', 'max |T - exact|'), self.num('ExtLossH', 'max |T - exact|'))
        self.assertEqual(self.num('ExtInterp', 'max |T - exact|'), self.num('ExtObject', 'max |T - exact|'))
        for needle in ('CI の 1.27.2 も同じ（182 行・9 列、1.3e-8、差 0）', '最大誤差は 4.7e-9 で、手元と 3 桁目から違いました', '（誤差 4.7e-9、差 0）'):
            self.assertIn(needle, T33)

    def test_the_external_object_counts_are_the_same_in_ci(self):
        obj = self.C['ExtObject']
        self.assertEqual([t.split('|')[-1].strip() for t in obj if 'ext_tab_' in t], ['ext_tab_new: 6 points'] * 2 + ['ext_tab_free: 966 evaluations'] * 2)
        self.assertIn('（CI の 1.27.2 も同じ）', T33)

    def test_the_three_broken_ones_stop_in_the_same_stage_at_other_places(self):
        t = ' '.join(self.C['BrokenExtType'])
        self.assertIn('run_functions.c:21:29: error: passing \'double\' to parameter of incompatible type \'const double *\'', t)
        self.assertIn('clang  -Os', t)
        n = ' '.join(self.C['BrokenExtName'])
        self.assertIn('(.text+0x1): undefined reference to `ext_missing\'', n)
        self.assertIn('(.text+0x16): undefined reference to `ext_missing\'', n)
        self.assertIn("omc_BrokenExtName_lossC", n)
        self.assertIn("boxptr_BrokenExtName_lossC", n)
        self.assertIn("./run_includes.h:9:22: error: expected ')'", ' '.join(self.C['BrokenExtC']))
        for m in ('BrokenExtType', 'BrokenExtName', 'BrokenExtC'):
            self.assertIn('4 equation(s) and 4 variable(s)', ' '.join(self.C[m]), m)
        local = {r['model']: r for r in csv_rows(DATA / 'ext/broken.csv')}
        self.assertTrue(local['BrokenExtType']['first_error_line'].startswith('run_functions.c:27:31'))
        self.assertTrue(local['BrokenExtC']['first_error_line'].startswith("./run_includes.h:9:22"))
        for needle in ('位置は手元が `run_functions.c:27:31`、CI が `21:29`', '手元の記録が `.text+0x71`、CI が `0x1` と `0x16`', '`BrokenExtC` は同じ文・同じ位置です'):
            self.assertIn(needle, T33)

    def test_the_run_is_green_on_main(self):
        jobs = [r for r in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if '52575472434' in ','.join(r.values())]
        self.assertEqual(len(jobs), 15)
        self.assertTrue(all('success' in ','.join(r.values()) for r in jobs))


class PagesAfterTheAudit(unittest.TestCase):
    def test_the_lengths_are_within_the_limit_of_4000(self):
        import test_deep_dive_shape as S
        for name, text in (('l1-7', T7), ('l2-11', T11), ('l3-3', T33)):
            n = S.prose_chars(text)
            self.assertGreaterEqual(n, 2500, name)
            self.assertLessEqual(n, 4000, name)

    def test_l17_the_thermostat_grid_is_100_s(self):
        self.assertIn('100 s ごとの 201 行', T7)
        self.assertNotIn('1000 s ごとの 201 行', T7)

    def test_l17_says_which_matrices_are_transposed(self):
        p = prose(T7)
        self.assertIn('手引きが n × m と書く `name`・`description`・`dataInfo` は転置', p)
        self.assertIn('`Aclass`・`data_1`・`data_2` は手引きの書く寸法のまま', p)
        self.assertNotIn('変数ごとの行列は転置して書かれます', p)
        self.assertNotIn('手引きの `data_2` の説明（1 行が 1 変数）と `binTrans`', sources(T7))
        self.assertIn('| `data_1` | double | 7 × 2 | 1 行目は時刻、2〜7 行目がパラメータ。列は開始と終了の値 |', p)

    def test_l211_says_what_constant_segments_and_smooth_do_outside_the_table(self):
        p = prose(T11)
        self.assertIn('一定の補間の `LastTwoPoints` も直線で、24 度・1200 W でした', p)
        self.assertIn('45 度・1650 W', p)
        self.assertNotIn('`ConstantSegments` と `LastTwoPoints` の組の表の外の値', sources(T11))

    def test_l33_says_which_output_is_the_value_the_arrays_after_the_array_and_the_silent_conversion(self):
        p = prose(T33)
        for needle in ('左辺の出力が C の戻り値になり、ほかの出力は', '配列のあとに大きさが `size_t` で続きます', '列挙型は 1 から数えた整数です', '止まらず切り捨てた値', '`ModelicaAllocateString` で確保した文字列のポインタ', '配列は行優先で渡り、入力は `const` のポインタです [1300]（手元の omc で 2 × 3 を確認）'):
            self.assertIn(needle, p)
        self.assertNotIn('戻り値が 1 つで、外部呼び出しを式', p)
        self.assertIn('12.9.5 の例 3 つ', sources(T33))
        self.assertNotIn('12.9.5 の例は冒頭だけ', sources(T33))
        self.assertIn('`ExtInterp` の `T` の最大誤差は 1.3e-8', p)


if __name__ == '__main__':
    unittest.main()
