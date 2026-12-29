"""Modelica 言語と道具の掘り下げ資料 arrays の L1-2（record・enumeration・型の別名）と L2-1（配列の規則と条件付き宣言）の試験（S255）。
標準ライブラリだけ、通信しない、omc を呼ばない。

- 記録（data/language-arrays/ の l12_*・l21_*、手元の omc 1.28.0-dev.beta.2）が、厳密に決まる量（式と変数の数、指数の厳密解、表の和、WallDirect との最大差）と合うこと
- ページの地の文の定性的な主張（5.4）を 1 つずつ。「最大」は全部の行・全部の層・全部のセルで測る（記録は arrays.py の関数で測った値）
- STRICT の照合（_dd_language.arrays_l12_*・arrays_l21_*）を、omc を使わずに、厳密解から作った代役の結果で動かす。正しい結果では通り、1 つずらすと落ちる
omc を動かすのは src/Modelica/language-experiments/arrays/refresh_arrays_l12_l21.py と、ノート src/marimo/dd_language_arrays.py だけ。
"""
import csv
import json
import math
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
import arrays as A  # noqa: E402
import envelope  # noqa: E402
import fig_language_arrays_l12 as fig  # noqa: E402
import _dd_language as dd  # noqa: E402

sys.path.insert(0, str(ROOT / 'tests'))
import test_marimo_dd_language as tm  # noqa: E402  代役の壁の結果（synthetic）を借りる

DATA = ROOT / 'data/language-arrays'
FIG = ROOT / 'data/language-arrays-records-fig'
MO = ROOT / 'src/Modelica/language-experiments/arrays'
P12 = ROOT / 'book/deep-dive/language/l1-2-record-enum.md'
P21 = ROOT / 'book/deep-dive/language/l2-1-array-rules.md'
TOL = 1000 * 1e-10


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def jload(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def sci(x, digits=1):
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{x:.{digits}e}')


def mo(name):
    return (MO / f'{name}.mo').read_text(encoding='utf-8')


T12, T21 = P12.read_text(encoding='utf-8'), P21.read_text(encoding='utf-8')
D12, D21 = jload('l12_diag.json'), jload('l21_diag.json')
COUNTS12 = {r['model']: r for r in rows('l12_counts.csv')}
COUNTS21 = {(r['model'], r['mods']): r for r in rows('l21_counts.csv')}
VAL12 = {r['name']: r['value'] for r in rows('l12_values.csv')}
VAL21 = {r['name']: r['value'] for r in rows('l21_values.csv')}


def prose_chars(text):
    sys.path.insert(0, str(ROOT / 'tests'))
    import test_deep_dive_shape as s
    return s.prose_chars(text)


class Models(unittest.TestCase):
    NEW = ('LayerTable', 'LayerFlat', 'NodeRecord', 'EnumProbe', 'TypeMinViolated', 'BrokenRecordHalf', 'BrokenEnumIndex', 'BrokenEnumCompare',
           'WallSlice', 'WallIfN', 'CondLoad', 'SliceProbe', 'SliceEnd', 'SizeInferred', 'BrokenSliceSize', 'BrokenVarSize', 'BrokenCondRef', 'BrokenIfVarying')

    def test_the_new_models_use_msl_410_only_and_name_no_msl_class(self):
        for name in self.NEW:
            text = mo(name)
            self.assertIn('uses(Modelica(version = "4.1.0"))', text, name)
            self.assertRegex(text, r'experiment\(StartTime = 0, StopTime = [\d.e+-]+, Tolerance = 1e-10, Interval = [\d.]+\)', name)
            self.assertTrue(text.startswith(f'within ;\nmodel {name}\n'), name)
            self.assertNotRegex(text.replace('uses(Modelica(', ''), r'\bModelica\.', name)      # 07 章の見張り: hvac-experiments の外で MSL の名前を書かない
            self.assertNotIn('/home/', text)

    def test_the_layer_table_of_the_model_is_the_one_the_exact_solution_uses(self):
        text = mo('LayerTable')
        for name, (k, rho, c, d) in A.LAYERS.items():
            self.assertIn(name, text)
        for want in ('Layer(k = 1.4, rho = 2240, c = 840)', 'Layer(k = 0.8, rho = 1800, c = 840)', 'Layer(k = 0.12, rho = 500, c = 1600, d = 0.1)'):
            self.assertIn(want, text)
        self.assertIn('parameter Real d(min = 0, unit = "m") = 0.1', text)           # 既定値の厚さ（前の 2 層は d を書かない）
        self.assertTrue(all(v[3] == 0.1 for v in A.LAYERS.values()))
        self.assertEqual(A.LAYER_TOUT, 1.0)
        self.assertIn('parameter Real Tout = 1', text)

    def test_the_concrete_layer_is_the_concrete_of_l1_1_and_hvac_l2_12(self):
        self.assertEqual(A.LAYERS['Concrete'][:3], (A.K, A.RHO, A.CP))
        self.assertEqual(envelope.MATERIALS['concrete'], (A.K, A.RHO, A.CP))
        self.assertIn('コンクリートの物性は L1-1 と同じ', T12)

    def test_chapter_3_still_says_record_is_not_used(self):
        # 前提の `03-language.md:22`（引かれた側の今の行）
        lines = (ROOT / 'book/chapters/03-language.md').read_text(encoding='utf-8').splitlines()
        self.assertIn('| record | 値の束 | この章では使わない |', lines[21])
        self.assertIn('`03-language.md:22`', T12)


class L12Record(unittest.TestCase):
    def test_counts_are_the_number_of_layers_and_of_record_fields(self):
        for model in ('LayerTable', 'LayerFlat', 'NodeRecord', 'EnumProbe', 'TypeMinViolated'):
            r = COUNTS12[model]
            self.assertEqual((r['equations'], r['variables']), (r['predicted_equations'], r['predicted_variables']), model)
        self.assertEqual((COUNTS12['LayerTable']['equations'], COUNTS12['LayerTable']['variables']), (str(len(A.LAYERS)),) * 2)
        self.assertEqual((COUNTS12['LayerFlat']['equations'], COUNTS12['LayerFlat']['variables']), ('3', '3'))
        self.assertIn('式の数は層の数の 3 本で、変数も 3 個です。record も列挙型も、式と変数の数を増やしません', T12)

    def test_record_variable_counts_one_unknown_per_field(self):
        fields = re.findall(r'^\s+Real (\w+)\(unit', re.search(r'record Node.*?end Node;', mo('NodeRecord'), re.S).group(0), re.M)
        self.assertEqual(fields, ['T', 'q'])
        r = COUNTS12['NodeRecord']
        self.assertEqual((int(r['equations']), int(r['variables'])), (len(fields), len(fields)))     # 変数 a は 2 個、record 方程式は 2 本
        self.assertIn('式 2・変数 2', T12)
        self.assertIn('スカラー 2 本に数えられます', T12)

    def test_node_record_values_are_the_exact_midpoint_and_flux(self):
        want = A.midpoint(1.4, 0.1, 20, 0)
        self.assertAlmostEqual(float(VAL12['NodeRecord a.T']), want['T'], delta=1e-9)
        self.assertAlmostEqual(float(VAL12['NodeRecord a.q']), want['q'], delta=1e-6)
        self.assertEqual((want['T'], round(want['q'], 9)), (10.0, 280.0))
        self.assertIn('`a.T` が 10、`a.q` が 280 W/m²', T12)

    def test_max_errors_of_the_layers_are_measured_on_every_row_and_every_layer(self):
        errs = {r['material']: float(r['max_error_vs_exact']) for r in rows('l12_layers.csv')}
        self.assertEqual(set(errs), set(A.LAYERS))
        self.assertTrue(all(e < TOL for e in errs.values()))
        profile = rows('l12_profile.csv')
        self.assertEqual(len(profile), int(A.LAYER_STOP / A.LAYER_INTERVAL) + 2)          # 全部の行（0 から 36000 s、600 s ごと。終端の時刻は 2 行）
        self.assertEqual(profile[-1]['time_s'], profile[-2]['time_s'])
        for m, e in errs.items():
            worst = max(abs(float(r[f'T_{m}']) - A.layer_exact(m, float(r['time_s']))) for r in profile)
            self.assertLessEqual(worst, e + 1e-9, m)                                      # 記録の行（9 桁）で測り直しても記録の最大誤差の近く
        for m, e in errs.items():
            self.assertIn(f'{sci(e)} K', T12)
        self.assertIn('許容 1e-7 K より小さい値', T12)

    def test_record_and_flat_models_give_the_same_result(self):
        self.assertEqual(float(rows('l12_styles.csv')[0]['max_diff_all_rows']), 0.0)
        self.assertIn('全部の行・全部の層で最大差は 0 K', T12)
        # LayerFlat の物性は、LayerTable の表と同じ値
        flat = mo('LayerFlat')
        for key, v in (('kC', 1.4), ('rhoC', 2240), ('cC', 840), ('kB', 0.8), ('rhoB', 1800), ('cB', 840), ('kW', 0.12), ('rhoW', 500), ('cW', 1600)):
            self.assertRegex(flat, rf'parameter Real {key} = {v};')
        self.assertEqual(len(re.findall(r'parameter Real \w+ = [\d.]+;', flat)) - 2, 10 - 1)   # Tout と d を除く 9 個の物性、d を足して 10
        self.assertIn('スカラーのパラメータ 10 個（物性 9 個と厚さ）', T12)

    def test_the_wood_layer_is_the_slowest_on_every_row(self):
        for r in rows('l12_profile.csv')[1:]:
            self.assertLess(float(r['T_Wood']), float(r['T_Brick']), r['time_s'])
            self.assertLess(float(r['T_Brick']), float(r['T_Concrete']), r['time_s'])
        taus = {m: A.layer_tau(m) for m in A.LAYERS}
        self.assertEqual(sorted(taus, key=taus.get), ['Concrete', 'Brick', 'Wood'])
        for m, text in (('Concrete', '13440'), ('Brick', '18900'), ('Wood', '66667')):
            self.assertEqual(f'{taus[m]:.0f}', text)
            self.assertIn(f'{text} s', T12)
        self.assertAlmostEqual(A.layer_exact('Wood', 36000.0), 0.4173, places=4)
        self.assertIn('10 時間たっても 0.42 K', T12)

    def test_enumeration_values_are_ordinal_and_ordered(self):
        v = {k.split(' ', 1)[1]: float(x) for k, x in VAL12.items() if k.startswith('EnumProbe ') and 'derived' not in k}
        self.assertEqual((v['idx'], v['back'], v['earlier'], v['isWood'], v['kSel']), (2, 3, 1, 0, 0.8))        # m = Brick（宣言の 2 番目）
        self.assertIn('`Integer(m)` が 2、`Integer(Material(3))` が 3、`m < Wood` が真、`m == Wood` が偽、`k[m]` が 0.8', T12)
        self.assertIn('type Material = enumeration(Concrete, Brick, Wood);', mo('EnumProbe'))
        self.assertAlmostEqual(v['kSum'], 1.4 + 0.8 + 0.12, places=9)

    def test_the_diagnostics_are_the_keys_of_the_page(self):
        d = D12['BrokenRecordHalf']
        self.assertEqual((d['equations'], d['variables'], d['too_few'], d['produced_result']), (1, 2, True, False))
        self.assertIn('Too few equations, under-determined system. The model has 1 equation(s) and 2 variable(s).', d['diag'])
        self.assertIn('Variable a.q does not have any remaining equation', d['diag'])          # 足りないのは a.q（record の 2 つ目の要素）
        self.assertIn("Subscript '2' has type Integer, expected type enumeration Material(Concrete, Brick, Wood).", D12['BrokenEnumIndex']['diag'])
        self.assertIn('Cannot resolve type of expression mat == 2.', D12['BrokenEnumCompare']['diag'])
        for m in ('BrokenEnumIndex', 'BrokenEnumCompare'):
            self.assertFalse(D12[m]['completed'])
            self.assertFalse(D12[m]['produced_result'])
        for key in ('Too few equations, under-determined system. The model has 1 equation(s) and 2 variable(s).', "Subscript '2' has type Integer, expected type enumeration", 'Cannot resolve type of expression mat == 2.'):
            self.assertIn(key, T12)

    def test_a_value_below_min_is_not_stopped_in_this_version(self):
        d = D12['TypeMinViolated']
        self.assertEqual((d['completed'], d['ok'], d['produced_result'], d['diag']), (True, True, True, ''))
        self.assertEqual(float(VAL12['TypeMinViolated y']), -1.4)
        text = mo('TypeMinViolated')
        self.assertIn('min = 0', text)
        self.assertIn('parameter Conductivity k = -1.4', text)
        self.assertIn('Real x(start = -1, min = 0', text)
        self.assertIn('checkModel も実行も通り、診断は空で、`y = k` は -1.4 でした（omc 1.28.0-dev.beta.2）', T12)
        # S259: 1.27.2（run 52441958705）は検査と実行が通り、x・der(x) の列は出たが y の列は無かった。「同じかどうか未確認」は事実に置き換えた
        self.assertIn('1.27.2（CI の run 52441958705）でも検査と実行は通りましたが、`y` の列は無く、値は確かめられていません', T12)

    def test_the_enumeration_change_through_a_derived_class_is_recorded_as_unconfirmed(self):
        # 観察（原因は未確認）: 派生クラスの修飾で m を Wood にすると k[m] が Concrete の値のまま。ページはこの経路を使わず、解説書と記録に書く
        self.assertEqual((float(VAL12['EnumProbe derived m=Wood idx']), float(VAL12['EnumProbe derived m=Wood kSel'])), (3.0, 1.4))
        self.assertIn('Cause not investigated', jload('provenance_s255.json')['observation_unconfirmed_cause'])
        self.assertNotIn('EnumProbe(m', T12)

    def test_spec_statements_of_the_page_are_in_the_sources(self):
        for n in (1154, 1155, 1158, 1159):
            self.assertIn(f'[{n}]', T12)
        self.assertIn('public の要素だけを置けて', T12)
        self.assertIn('assert(min <= value and value <= max)', T12)


class L21Record(unittest.TestCase):
    def test_a_slice_equation_counts_one_equation_per_element(self):
        for n in (2, 4, 8, 16):
            r = COUNTS21[('WallSlice', f'N={n}')]
            self.assertEqual((int(r['equations']), int(r['variables'])), (n, n))
            self.assertEqual(1 + len(range(2, n - 1 + 1)) + 1, n)             # 端 1 本 + 内側 N - 2 本 + 端 1 本
        self.assertIn('内側の式は N - 2 本で、全部で 1 + (N - 2) + 1 = N 本です', T21)
        self.assertIn('N = 2、4、8、16 のすべてで式 N・変数 N を数えました', T21)

    def test_the_slice_form_and_the_for_form_are_the_same_wall_on_every_row_and_cell(self):
        for r in rows('l21_walls.csv'):
            if r['pair'] in ('WallSlice vs WallDirect', 'WallIfN vs WallDirect'):
                self.assertEqual(float(r['max_diff_all_rows']), 0.0, r)
                self.assertLess(float(r['solver_error_vs_ode_exact']), TOL, r)
        got = {(r['pair'], r['N']) for r in rows('l21_walls.csv')}
        self.assertIn(('WallSlice vs WallDirect', '8'), got)
        self.assertIn(('WallSlice vs WallDirect', '16'), got)
        self.assertIn('N = 8 と 16 で、全部の行・全部のセルで 0 K でした', T21)

    def test_the_slice_equation_has_the_sizes_the_page_says(self):
        text = mo('WallSlice')
        self.assertIn('C * der(T[2:N - 1]) = G * (T[1:N - 2] - T[2:N - 1]) + G * (T[3:N] - T[2:N - 1]);', text)
        for n in range(3, 20):
            self.assertEqual({len(range(2, n)), len(range(1, n - 1)), len(range(3, n + 1))}, {n - 2})      # 3 つのスライスは同じ長さ N - 2
        n = 8
        self.assertEqual((len(range(1, n)), len(range(2, n))), (7, 6))                                       # BrokenSliceSize の Real[7] と Real[6]
        self.assertIn('T[1:N - 1] - T[2:N - 1]', mo('BrokenSliceSize'))
        self.assertIn('N = 8 で、7 個と 6 個の差は 1', T21)

    def test_if_equation_with_a_parameter_condition_has_branches_of_different_sizes(self):
        text = mo('WallIfN')
        then_part, else_part = re.search(r'if N == 1 then(.*?)else(.*?)end if;', text, re.S).groups()
        self.assertEqual(then_part.count('der('), 1)
        self.assertEqual(else_part.count('der('), 3)              # 端 2 本と for の中の 1 行（N のとき N 本に展開）
        for n in (1, 2, 4, 8):
            r = COUNTS21[('WallIfN', f'N={n}')]
            self.assertEqual((int(r['equations']), int(r['variables'])), (n, n))
        self.assertIn('N = 1、2、4、8 で、式・変数の数は N・N でした', T21)

    def test_single_cell_has_an_exact_solution_and_the_record_agrees_on_every_row(self):
        e = float([r for r in rows('l21_walls.csv') if r['pair'].startswith('WallIfN N=1')][0]['max_diff_all_rows'])
        self.assertLess(e, TOL)
        self.assertEqual(sci(e), '1.6e-10')
        self.assertIn('1.6e-10 K', T21)
        self.assertEqual(A.single_cell_exact(0.0), 0.0)
        self.assertAlmostEqual(A.single_cell_exact(1e9), 0.5, places=9)                                       # 両面 1 K と 0 K の平均へ
        self.assertAlmostEqual(A.single_cell_exact(7200.0), 0.2074, places=4)

    def test_the_conditional_component_adds_two_equations_and_two_variables(self):
        t, f = COUNTS21[('CondLoad', 'withGain=true')], COUNTS21[('CondLoad', 'withGain=false')]
        self.assertEqual((int(f['equations']), int(f['variables'])), (9, 9))
        self.assertEqual((int(t['equations']), int(t['variables'])), (11, 11))
        # 手で数える: 容量 3 変数・2 式、コンダクタンス 4 変数・2 式、固定温度 2 変数・1 式、接続 2 本が各 2 式 = 9。熱源は 2 変数・1 式と、接続の点の温度の等式 1 本
        self.assertEqual((3 + 4 + 2, 2 + 2 + 1 + 2 * 2), (9, 9))
        self.assertEqual((9 + 2, 9 + 1 + 1), (11, 11))
        self.assertIn('式・変数は 9・9、`true` で 11・11 で、2 つ増えました', T21)

    def test_the_room_temperature_follows_the_exact_exponential_on_every_row(self):
        errs = {r['withGain']: float(r['max_error_vs_exact']) for r in rows('l21_cond.csv')}
        self.assertTrue(all(e < TOL for e in errs.values()))
        self.assertEqual((sci(errs['false']), sci(errs['true'])), ('4.8e-9', '9.6e-9'))
        for r in rows('l21_cond_profile.csv'):
            self.assertAlmostEqual(float(r['T_gain']), A.cond_exact(float(r['time_s']), True), delta=TOL)
            self.assertAlmostEqual(float(r['T_nogain']), A.cond_exact(float(r['time_s']), False), delta=TOL)
            self.assertLess(float(r['T_nogain']), float(r['T_gain']) + 1e-12)                                  # 熱源ありが、どの行でもなしより低くない
        self.assertEqual((A.cond_steady(False), A.cond_steady(True), A.COND_C / A.COND_G), (10.0, 20.0, 2000.0))
        self.assertIn('熱源なしは 10 K、ありは 20 K', T21)
        self.assertIn('4.8e-9 K、ありが 9.6e-9 K', T21)

    def test_slices_of_the_table_and_the_inferred_size(self):
        v = {k: float(x) for k, x in VAL21.items()}
        self.assertAlmostEqual(v['SliceProbe sCol'], 1.4 + 0.8 + 0.12, places=9)
        self.assertAlmostEqual(v['SliceProbe sTail'], 0.8 + 0.12, places=9)
        self.assertEqual((v['SliceProbe row[1]'], v['SliceProbe row[2]']), (0.8, 1800.0))
        self.assertEqual((v['SliceProbe nRows'], v['SliceProbe nCols']), (3, 2))
        self.assertAlmostEqual(v['SizeInferred total'], 2 * (1.4 + 0.8 + 0.12), places=9)
        self.assertAlmostEqual(v['SizeInferred total'], 2 * v['SliceProbe sCol'], places=9)
        for want in ('`sum(tab[:, 1])` は 2.32', '`sum(tab[2:3, 1])` は 0.92', '合計は 4.64', '`a` の和 2.32 の 2 倍', '`tab[end, 2]` は 500'):
            self.assertIn(want, T21)
        self.assertIn('tab[2:end, 1]', mo('SliceEnd'))
        self.assertEqual(float([r for r in rows('l21_values.csv') if r['name'] == 'SliceEnd lastRho'][0]['value']), 500.0)

    def test_the_diagnostics_are_the_keys_of_the_page(self):
        self.assertIn('Dimensions must be parameter or constant expression (in n).', D21['BrokenVarSize']['diag'])
        self.assertIn('The operands have types Real[7], Real[6].', D21['BrokenSliceSize']['diag'])
        c = D21['BrokenCondRef(withGain=false)']
        self.assertEqual((c['ok'], c['produced_result']), (False, False))
        self.assertIn("'gain.p.Q' refers to a component with a false condition.", c['diag'])
        t = D21['BrokenCondRef(withGain=true)']
        self.assertEqual((t['ok'], t['produced_result'], t['equations'], t['variables']), (True, True, 12, 12))     # true では通る
        for key in ('Dimensions must be parameter or constant expression (in n).', 'The operands have types Real[7], Real[6].', "'gain.p.Q' refers to a component with a false condition."):
            self.assertIn(key, T21)
        self.assertIn('`withGain = true` では 12・12 で通り', T21)

    def test_check_model_passes_and_the_run_stops_when_the_branches_differ(self):
        d = D21['BrokenIfVarying']
        self.assertEqual((d['completed'], d['equations'], d['variables'], d['produced_result'], d['ok']), (True, 2, 2, False, False))
        self.assertIn('Too few equations, under-determined system. The model has 1 equation(s) and 2 variable(s).', d['diag'])
        self.assertNotIn('branch', d['diag'].lower())                       # 「枝の数が違う」とは言わない
        src = mo('BrokenIfVarying')
        self.assertIn('if x > 0.5 then', src)
        self.assertIn('checkModel を「式 2・変数 2」で通し', T21)
        self.assertIn('「枝の数が違う」とは言わず', T21)

    def test_override_of_a_structural_parameter_is_a_warning_and_the_size_stays(self):
        ov = {r['flag']: r for r in rows('l21_override.csv')}
        self.assertEqual((ov['-override=N=16']['T_columns_in_result'], ov['-override=N=16']['message_says_structural']), ('8', 'True'))
        self.assertEqual(ov['-override=Tleft=2']['T_columns_in_result'], '8')
        self.assertEqual(ov['-override=Tleft=2']['message_says_structural'], 'False')
        self.assertLess(float(ov['-override=Tleft=2']['max_abs_T_minus_2_T_base_all_rows']), TOL)
        self.assertEqual(sci(float(ov['-override=Tleft=2']['max_abs_T_minus_2_T_base_all_rows'])), '2.6e-9')
        self.assertIn('結果は 8 セルのままでした', T21)
        self.assertIn('差は 2.6e-9 K でした', T21)

    def test_the_spec_statements_of_the_page(self):
        for n in (1154, 1155, 1158):
            self.assertIn(f'[{n}]', T21)
        self.assertIn('全部の枝で式の数が同じでなければならないと定めます', T21)
        self.assertIn('条件付きの部品は、修飾と接続にしか使えません', T21)


class PagesFiguresAndSources(unittest.TestCase):
    def test_the_length_is_in_the_range_and_below_the_margin(self):
        for text in (T12, T21):
            self.assertTrue(2500 <= prose_chars(text) <= 3900, prose_chars(text))

    def test_no_ci_run_number_no_absolute_path_and_the_version_is_not_claimed(self):
        for text in (T12, T21):
            # S259: 教材に書いてよい run の番号は 52441958705 だけ（このセッションの起動の文。ci_runs.csv に行がある）
            self.assertEqual(set(re.findall(r'run (\d{6,})', text)), {'52441958705'})
            self.assertNotIn('/home/', text)
            self.assertIn('CI の 1.27.2（run 52441958705）でも、照合は通りました', text)
            self.assertNotIn('main に入ったあと', text)
            self.assertIn('1.28.0-dev.beta.2', text)
            self.assertIn('【未確認】', text)

    def test_the_figures_are_the_ones_the_record_draws(self):
        with tempfile.TemporaryDirectory() as tmp:
            fig.build(tmp)
            for name in ('l12_layers.svg', 'l21_cond.svg'):
                self.assertEqual((Path(tmp) / name).read_text(encoding='utf-8'), (FIG / name).read_text(encoding='utf-8'), name)
        self.assertIn('../../../data/language-arrays-records-fig/l12_layers.svg', T12)
        self.assertIn('../../../data/language-arrays-records-fig/l21_cond.svg', T21)

    def test_the_sources_are_in_the_references_and_the_ledger(self):
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        for n, chapter in ((1158, 'class-predefined-types-and-declarations'), (1159, 'overloaded-operators')):
            self.assertRegex(refs, rf'(?m)^\[{n}\] https://specification\.modelica\.org/maint/3\.6/{chapter}\.html .*〔一部、2026-12-29〕$')
        ledger = {s['id']: s for s in json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))['sources']}
        self.assertEqual({n: ledger[n]['read_level'] for n in (1158, 1159)}, {1158: 'partial', 1159: 'partial'})
        # S255 の 2 ページが引いた台帳の番号は、この 2 件だけ（番号の枠は後続の持ち分と重なるので、上限では守れない。題で見る。L2-11 など桁が増えた題は数えない。S280）
        self.assertEqual(sorted(n for n, s in ledger.items() if n >= 1150 and re.search(r'language L(?:1-2|2-1)(?!\d)', s['title'])), [1158, 1159])
        for n in (1154, 1155, 1156, 1157):                                             # 既存の項目は変えない
            self.assertEqual(ledger[n]['checked_on'], '2026-12-26')

    def test_the_index_links_the_two_pages_and_the_records_say_ci_is_not_run(self):
        index = (ROOT / 'book/deep-dive/language/index.md').read_text(encoding='utf-8')
        self.assertRegex(index, r'(?m)^\| L1-2 \| \[record・enumeration・型の別名\]\(l1-2-record-enum\.md\) \|.*\| あり \|$')
        self.assertRegex(index, r'(?m)^\| L2-1 \| \[配列の規則と条件付き宣言\]\(l2-1-array-rules\.md\) \|.*\| あり \|$')
        self.assertIn('1.27.2', jload('provenance_s255.json')['not_run_with'])
        self.assertIn('not available', jload('provenance_s255.json')['diag_1_27_2'])

    def test_the_l1_1_records_are_not_written_by_this_session(self):
        # 新しい記録は l12_*・l21_*・provenance_s255.json だけ。L1-1 の provenance.json は 1.28.0-dev.beta.2 の L1-1 の記録のまま
        self.assertEqual(jload('provenance.json')['omc'], 'v1.28.0-dev.beta.2+cmake')
        refresh = (MO / 'refresh_arrays_l12_l21.py').read_text(encoding='utf-8')
        self.assertNotRegex(refresh, r"write_csv\('(counts|errors|steady|styles|arrayops|profile)\.csv'")
        self.assertNotIn("OUT / 'diag.json'", refresh)
        self.assertNotIn("OUT / 'provenance.json'", refresh)


# --- STRICT の照合を、omc なしで（代役の結果） ---------------------------------------------------------------------------------------------

def table_of(columns, times):
    return {'time': list(times), **columns}


def fake_run(layer_shift=0.0, broken_gives_result=None, hide=()):
    """run_language_model の代役: 厳密解から作った結果と、検査の数を返す。"""
    layer_times = [A.LAYER_INTERVAL * i for i in range(61)]
    cond_times = [100.0 * i for i in range(101)]

    def run(share, model, mods='', simulate=True, flags=''):
        base = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': 'first line', 'ok': True, 'simulate': simulate}
        n = int(mods.split('=')[1]) if mods.startswith('N=') else None

        def res(columns, times=(0.0, 1.0)):
            return {**base, 'check': {'equations': 1, 'variables': 1, 'completed': True}, 'result': table_of(columns, times) if simulate else None}

        def with_counts(r, e, v):
            r['check'] = {'equations': e, 'variables': v, 'completed': True}
            return r
        if model in hide:
            return {**base, 'ok': False, 'check': {'equations': None, 'variables': None, 'completed': False}, 'result': None}
        if model == 'LayerTable':
            return with_counts(res({f'T[Material.{m}]': [A.layer_exact(m, t) + layer_shift for t in layer_times] for m in A.LAYERS}, layer_times), 3, 3)
        if model == 'LayerFlat':
            return with_counts(res({f: [A.layer_exact(m, t) for t in layer_times] for m, f in (('Concrete', 'TC'), ('Brick', 'TB'), ('Wood', 'TW'))}, layer_times), 3, 3)
        if model == 'NodeRecord':
            return with_counts(res({'a.T': [10.0, 10.0], 'a.q': [280.0, 280.0]}), 2, 2)
        if model == 'EnumProbe':
            return with_counts(res({'idx': [2.0, 2.0], 'back': [3.0, 3.0], 'earlier': [1.0, 1.0], 'isWood': [0.0, 0.0], 'kSel': [0.8, 0.8], 'kSum': [2.32, 2.32]}), 6, 6)
        if model == 'TypeMinViolated':
            return with_counts(res({'y': [-1.4, -1.4]}), 2, 2)
        if model in ('WallDirect', 'WallSlice', 'WallIfN'):
            cells = n or 8
            result = tm.synthetic(cells) if simulate and not (model == 'WallIfN' and n == 1) else None
            if model == 'WallIfN' and n == 1 and simulate:
                times = [60.0 * i for i in range(121)]
                result = table_of({'T[1]': [A.single_cell_exact(t) for t in times]}, times)
            return {**base, 'check': {'equations': cells, 'variables': cells, 'completed': True}, 'result': result}
        if model == 'CondLoad':
            gain = mods.endswith('true')
            return with_counts(res({'room.T': [A.cond_exact(t, gain) for t in cond_times]}, cond_times), 11 if gain else 9, 11 if gain else 9)
        if model == 'SliceProbe':
            return with_counts(res({'col[1]': [1.4] * 2, 'col[2]': [0.8] * 2, 'col[3]': [0.12] * 2, 'row[1]': [0.8] * 2, 'row[2]': [1800.0] * 2, 'sCol': [2.32] * 2, 'sTail': [0.92] * 2, 'nRows': [3.0] * 2, 'nCols': [2.0] * 2}), 11, 11)
        if model == 'SizeInferred':
            return with_counts(res({'b[1]': [2.8] * 2, 'b[2]': [1.6] * 2, 'b[3]': [0.24] * 2, 'total': [4.64] * 2}), 4, 4)
        if model == 'SliceEnd':
            return with_counts(res({'lastRho': [500.0] * 2, 'tail[1]': [0.8] * 2, 'tail[2]': [0.12] * 2, 'shifted[2]': [0.8] * 2}), 5, 5)
        counts = {'BrokenRecordHalf': (1, 2), 'BrokenIfVarying': (2, 2)}.get(model, (None, None))
        r = {**base, 'ok': False, 'check': {'equations': counts[0], 'variables': counts[1], 'completed': counts[0] is not None}, 'result': None}
        if model == broken_gives_result:
            r.update(ok=True, result=table_of({'x': [0.0, 1.0]}, (0.0, 1.0)))
        return r
    return run


class StrictWithoutOmc(unittest.TestCase):
    def run_checks(self, fn, drop=None, **kw):
        base = fake_run(**kw)
        drop = drop or {}

        def run(share, model, mods='', simulate=True, flags=''):
            if flags and model == 'WallSlice':       # -override の代役: N は変わらず、Tleft = 2 は 2 倍
                r = base(share, model, mods, simulate, '')
                if flags.endswith('Tleft=2'):
                    r['result'] = {k: ([2 * x for x in v] if k.startswith('T[') else v) for k, v in r['result'].items()}
                return r
            r = base(share, model, mods, simulate, flags)
            if r['result'] is not None and model in drop:       # 1.27.2 の csv に、ある変数の列が無かったときの代役
                r['result'] = {k: v for k, v in r['result'].items() if k not in drop[model]}
            return r
        with mock.patch.object(dd, 'run_language_model', run):
            return fn()

    def test_exact_results_pass(self):
        for fn, floor in ((dd.arrays_l12_live_all, 20), (dd.arrays_l21_live_all, 30)):
            checks = self.run_checks(fn)
            self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
            self.assertGreater(len(checks), floor)
        for fn in (dd.arrays_l12_version_dependent, dd.arrays_l21_version_dependent):
            self.assertEqual(dd.failures(self.run_checks(fn)), [])

    def test_a_layer_off_by_more_than_the_tolerance_fails_with_the_numbers(self):
        checks = self.run_checks(dd.arrays_l12_live_all, layer_shift=1e-5)
        bad = dd.failures(checks)
        self.assertTrue(any('厳密解との最大誤差' in c.name for c in bad))
        with self.assertRaises(AssertionError) as caught:
            dd.require(checks, strict=True)
        for word in ('記録', '今', '許容'):
            self.assertIn(word, str(caught.exception))

    def test_a_broken_model_that_produces_a_result_fails(self):
        for model, fn in (('BrokenEnumIndex', dd.arrays_l12_live_all), ('BrokenSliceSize', dd.arrays_l21_live_all), ('BrokenIfVarying', dd.arrays_l21_live_all), ('BrokenCondRef', dd.arrays_l21_live_all)):
            bad = dd.failures(self.run_checks(fn, broken_gives_result=model))
            self.assertTrue(any(model in c.name for c in bad), model)

    def test_a_correct_model_without_a_result_fails_with_a_list(self):
        for model, fn in (('LayerTable', dd.arrays_l12_live_all), ('CondLoad', dd.arrays_l21_live_all), ('WallIfN', dd.arrays_l21_live_all)):
            checks = self.run_checks(fn, hide=(model,))
            self.assertTrue(dd.failures(checks), model)
            with self.assertRaises(AssertionError):
                dd.require(checks, strict=True)

    def test_version_dependent_forms_do_not_fail_without_a_result(self):
        for fn in (dd.arrays_l12_version_dependent, dd.arrays_l21_version_dependent):
            checks = self.run_checks(fn, hide=('TypeMinViolated', 'SliceEnd'))
            self.assertEqual(dd.failures(checks), [])
            self.assertTrue(any('結果が出なかった' in c.name for c in checks))

    # S258: CI の 1.27.2 で EnumProbe の結果の csv に kSel の列が無く、KeyError で止まった。列が無いときは、例外でなく読める失敗か、記録だけにする
    def test_a_missing_column_of_a_required_variable_is_a_readable_failure_not_an_exception(self):
        cases = ((dd.arrays_l12_live_all, 'EnumProbe', ('idx',)), (dd.arrays_l12_live_all, 'NodeRecord', ('a.q',)), (dd.arrays_l12_live_all, 'LayerTable', ('T[Material.Wood]',)),
                 (dd.arrays_l12_live_all, 'LayerFlat', ('TW',)), (dd.arrays_l21_live_all, 'CondLoad', ('room.T',)), (dd.arrays_l21_live_all, 'WallSlice', ('T[3]',)),
                 (dd.arrays_l21_live_all, 'WallIfN', ('T[1]',)), (dd.arrays_l21_live_all, 'WallDirect', ('T[8]',)))
        for fn, model, cols in cases:
            checks = self.run_checks(fn, drop={model: cols})
            bad = [c for c in dd.failures(checks) if model in c.name and '列が無い' in c.name]
            self.assertTrue(bad, (model, cols))
            self.assertIn(cols[0], bad[0].name)
            self.assertIn('この版の csv に在る列', bad[0].name)
            with self.assertRaises(AssertionError):
                dd.require(checks, strict=True)

    def test_variables_bound_only_to_parameters_are_optional_when_the_column_is_missing(self):
        # 在れば値を見る。無ければ落とさず記録だけ（同じモデルの、ほかの出る変数は今までどおり見る）
        # S259: 1.27.2（run 52441958705）の csv に列が無かったのは kSel・col・row・tail だけ。kSum・SliceProbe の 4 つ・SizeInferred の 4 つは在った（必須）
        enum = ('kSel',)
        every = {'EnumProbe': enum, 'SliceProbe': ('col[1]', 'col[2]', 'col[3]', 'row[1]', 'row[2]'), 'SizeInferred': ()}
        for fn, models in ((dd.arrays_l12_live_all, ('EnumProbe',)), (dd.arrays_l21_live_all, ('SliceProbe',))):
            full = self.run_checks(fn)
            checks = self.run_checks(fn, drop={m: every[m] for m in models})
            self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
            self.assertTrue(any('列が無い' in c.name and '値は見ない' in c.name for c in checks))
            self.assertLess(len([c for c in checks if '列が無い' not in c.name]), len(full))
        checks = self.run_checks(dd.arrays_l12_live_all, drop={'EnumProbe': enum})
        self.assertTrue(any(c.name == 'EnumProbe idx' for c in checks))            # 出る変数は見る
        checks = self.run_checks(dd.arrays_l12_live_all, drop={'EnumProbe': ('kSel', 'kSum', 'back')})
        self.assertTrue(any('EnumProbe' in c.name and 'back' in c.name and not c.ok for c in checks))   # 要求する変数の欠けは落ちる
        self.assertTrue(any('EnumProbe' in c.name and 'kSum' in c.name and not c.ok for c in checks))    # kSum は 1.27.2 の csv に在ったので必須（S259）

    def test_version_dependent_forms_do_not_fail_when_a_column_is_missing(self):
        for fn, drop in ((dd.arrays_l12_version_dependent, {'TypeMinViolated': ('y',)}), (dd.arrays_l21_version_dependent, {'SliceEnd': ('lastRho', 'tail[2]')})):
            checks = self.run_checks(fn, drop=drop)
            self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
            self.assertTrue(any('列が無い' in c.name for c in checks))

    def test_say_prints_the_column_names_of_a_result_on_one_line_cut_at_30(self):
        import contextlib
        import io
        run = {'model': 'EnumProbe', 'mods': '', 'omc': 'v1', 'check_text': '', 'diag': '', 'simulate': True, 'result': table_of({'idx': [2.0], 'back': [3.0]}, (0.0,))}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            dd.say(run)
        self.assertIn('LANG-DIAG|EnumProbe|columns: time, idx, back', out.getvalue().splitlines())
        wide = {**run, 'result': table_of({f'x[{i}]': [0.0] for i in range(40)}, (0.0,))}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            dd.say(wide)
        line = [l for l in out.getvalue().splitlines() if '|columns:' in l][0]
        self.assertIn('x[28]', line)
        self.assertNotIn('x[29]', line)
        self.assertIn('41', line)                    # 全部の数
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            dd.say({**run, 'result': None})
            dd.say({**run, 'simulate': False, 'result': None})
        self.assertNotIn('columns:', out.getvalue())

    def test_an_unexpected_exception_in_one_section_becomes_a_failing_check_and_the_rest_still_run(self):
        def boom():
            raise KeyError('kSel')
        checks = dd.guarded('L1-2', boom)
        self.assertEqual(len(checks), 1)
        self.assertFalse(checks[0].ok)
        self.assertIn('KeyError', checks[0].name)
        self.assertEqual(dd.guarded('x', lambda: [dd.Check('a', 1, 1, 0, True)])[0].name, 'a')
        with self.assertRaises(FileNotFoundError):                       # omc が無いのは、STRICT のノートが落とす（照合の失敗にしない）
            dd.guarded('x', lambda: (_ for _ in ()).throw(FileNotFoundError('omc')))
        text = (ROOT / 'src/marimo/dd_language_arrays.py').read_text(encoding='utf-8')
        self.assertEqual(text.count('dd.guarded('), 7)       # S263: L2-2 の 2 つを足した

    def test_the_record_checks_pass_and_cover_the_new_files(self):
        for fn in (dd.arrays_l12_record_checks, dd.arrays_l21_record_checks):
            checks = fn()
            self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
        self.assertGreater(len(dd.arrays_l12_record_checks()) + len(dd.arrays_l21_record_checks()), 60)

    def test_the_live_cell_of_the_notebook_runs_all_the_new_checks_behind_the_button_or_strict(self):
        text = (ROOT / 'src/marimo/dd_language_arrays.py').read_text(encoding='utf-8')
        stop = text.index('mo.stop(not (run_omc.value or dd.STRICT))')
        for call in ('dd.arrays_l12_live_all()', 'dd.arrays_l12_version_dependent()', 'dd.arrays_l21_live_all()', 'dd.arrays_l21_version_dependent()'):
            self.assertGreater(text.index(call), stop, call)
            self.assertEqual(text.count(call), 1, call)
        self.assertIn('dd.arrays_l12_record_checks()', text)
        self.assertIn('dd.arrays_l21_record_checks()', text)


if __name__ == '__main__':
    unittest.main()
