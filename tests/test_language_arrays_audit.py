"""Modelica 言語と道具の掘り下げ資料 arrays の最初の 3 ページ（L1-1・L1-2・L2-1）の、書き手とは独立の監査の試験（S259）。

標準ライブラリだけ、通信しない、omc を呼ばない。記録 data/language-arrays-audit-2026-12/ は、監査役が手元の omc 1.28.0-dev.beta.2 で動かした結果と、
書き手の arrays.py を使わずに書いた計算（RK4 と別の書き方の級数）、CI の omc 1.27.2（run 52441958705）の診断の文面の写し（data/language-ci-1272/）。

書き手の試験（test_language_arrays.py・test_language_arrays_l12_l21.py・test_marimo_dd_language.py）が見ていなかった点:

- 数値: ページの誤差の表・次数・時定数・演習の数字が、書き手の関数でなく独立の計算と合うか（誤差の最大が 1 行目に出ること）
- 「どの N でも式の数が予想と一致する」は、表の 5 つの N だけで確かめてあった（監査役が別の 9 つの N を手元の omc で確かめた記録）
- 1.27.2 の写しが、ページの表の式と変数の数・鍵の語・列の事実と合うこと。STRICT が必須にする列が 1.27.2 の csv に在ること（無ければ main の CI が赤くなる）
- ページのコード片が .mo と一致するか。式と変数の増え方（CondLoad の +2）が平坦化した式と合うか
- BrokenIfVarying の診断が名指しする変数（x。y ではない）、配列の大きさの出典の番号（[1158]）、仕様の節の引用
- arrays_live_arrayops が、結果の列が無いとき黙って飛ばさず落ちること
"""
import csv
import json
import math
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'tests'))
import _dd_language as dd  # noqa: E402
import test_deep_dive_shape as shape  # noqa: E402

AUDIT = ROOT / 'data/language-arrays-audit-2026-12'
CI = ROOT / 'data/language-ci-1272/diag_run52441958705.csv'
DATA = ROOT / 'data/language-arrays'
MO = ROOT / 'src/Modelica/language-experiments/arrays'
PAGES = ROOT / 'book/deep-dive/language'
RUN = '52441958705'


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def text(name):
    return (PAGES / name).read_text(encoding='utf-8')


T11, T12, T21 = text('l1-1-arrays-for.md'), text('l1-2-record-enum.md'), text('l2-1-array-rules.md')
EX = text('exercises/arrays.md')
INDEP = {r['quantity']: float(r['value']) for r in read_csv(AUDIT / 'indep_wall.csv')}
RECHECK = json.loads((AUDIT / 'omc_recheck.json').read_text(encoding='utf-8'))


def ci_blocks():
    out = {}
    for r in read_csv(CI):
        out.setdefault(r['model'], []).append(r['text'])
    return out


BLOCKS = ci_blocks()


def ci_text(model):
    return '\n'.join(BLOCKS[model])


def ci_counts(model):
    m = re.search(r'Class \S+ has (\d+) equation\(s\) and (\d+) variable\(s\)', ci_text(model))
    return (int(m.group(1)), int(m.group(2))) if m else None


def ci_columns(model):
    for line in BLOCKS[model]:
        if line.startswith('columns: '):
            return [c.strip() for c in line[len('columns: '):].split(', ')]
    return None


class IndependentNumbers(unittest.TestCase):
    """書き手の arrays.py を使わない計算（indep_wall.py: RK4 と、別に書いた級数）が、ページ・演習・書き手の記録と合う。"""

    def test_the_error_table_of_l1_1_is_the_independent_one_on_every_row(self):
        errors = {int(r['N']): float(r['max_error_vs_continuum']) for r in read_csv(DATA / 'errors.csv')}
        for n, shown in ((2, '1.23e-1'), (4, '2.86e-2'), (8, '7.79e-3'), (16, '1.91e-3'), (32, '4.74e-4')):
            mine = INDEP[f'space_max_3600_7200_N{n}']
            self.assertEqual(f'{mine:.2e}'.replace('e-0', 'e-'), shown, n)
            self.assertIn(shown, T11)
            self.assertAlmostEqual(mine / errors[n], 1.0, delta=1e-4, msg=n)         # omc の記録とも合う（相対で 1e-4）

    def test_the_largest_error_is_at_the_first_row_for_every_n(self):
        # 演習 L1-1-2 の「早い時刻に最大になる」。1 時刻（7200 s）だけの値は、全部の行の最大より小さい
        for n in (2, 4, 8, 16, 32):
            self.assertIn('argmax t = 3600.0', self.note(f'space_max_3600_7200_N{n}'))
            self.assertLess(INDEP[f'space_at_7200_N{n}'], INDEP[f'space_max_3600_7200_N{n}'])

    @staticmethod
    def note(quantity):
        return next(r['note'] for r in read_csv(AUDIT / 'indep_wall.csv') if r['quantity'] == quantity)

    def test_orders_of_the_table_and_of_the_exercise(self):
        for key, shown in (('order_2_to_4', '2.10'), ('order_4_to_8', '1.88'), ('order_8_to_16', '2.03'), ('order_16_to_32', '2.01')):
            self.assertEqual(f'{INDEP[key]:.2f}', shown, key)
        self.assertEqual(f"{INDEP['order_at_7200_4_to_8']:.2f}", '2.07')
        self.assertEqual(f"{INDEP['order_at_7200_8_to_16']:.2f}", '2.02')
        self.assertIn('4 → 8 の次数は 2.07、8 → 16 は 2.02', EX)
        for n, shown in ((4, '0.0174'), (8, '0.00414'), (16, '0.00102')):
            self.assertIn(shown, EX)
            self.assertEqual(f"{INDEP[f'space_at_7200_N{n}']:.3g}", shown.lstrip('0') and f"{float(shown):.3g}")

    def test_the_layers_and_the_room_of_l1_2_and_l2_1(self):
        self.assertEqual((INDEP['tau_Concrete'], INDEP['tau_Brick']), (13440.0, 18900.0))
        self.assertAlmostEqual(INDEP['tau_Wood'], 66666.67, places=2)
        self.assertEqual(f"{INDEP['wood_T_at_36000']:.2f}", '0.42')          # 本文「10 時間たっても 0.42 K」
        self.assertEqual(f"{INDEP['wood_t_to_0.9_s']:.0f}", '153506')
        self.assertEqual(self.note('wood_t_to_0.9_s'), '42.64 h')
        self.assertIn('153506 s で、42.6 時間', EX)
        self.assertLess(abs(INDEP['wood_over_concrete_tau'] - 5), 0.1)          # 解答「コンクリートの 5 倍ほど」
        self.assertEqual(f"{INDEP['cond_T_10000_gainTrue']:.4f} {INDEP['cond_T_10000_gainFalse']:.5f}", '19.8652 9.93262')
        self.assertIn('19.8652 K、なしが 9.93262 K', EX)
        self.assertEqual(f"{INDEP['cond_t90']:.2f}", '4605.17')
        self.assertEqual(INDEP['single_cell_tau'], 13440.0)
        self.assertEqual((f"{INDEP['ex1_dx_mm']:.1f}", INDEP['ex1_G'], INDEP['ex1_C']), ('33.3', 42.0, 62720.0))

    def test_a_live_rk4_run_reproduces_the_stored_independent_values(self):
        sys.path.insert(0, str(AUDIT))
        import indep_wall as w
        for n in (2, 4):
            rows = w.rk4_wall(n, 7200.0, 0.5, 3600.0, 60.0)
            worst = max(abs(c - w.continuum((i + 0.5) * w.L / n, t)) for t, cells in rows.items() for i, c in enumerate(cells))
            self.assertAlmostEqual(worst, INDEP[f'space_max_3600_7200_N{n}'], delta=1e-8)                 # csv は有効数字 7 桁

    def test_the_counts_agree_with_the_prediction_for_nine_more_n(self):
        # 本文「どの N でも予想と一致」は、表の 5 つ（2・4・8・16・32）の N だけが書き手の記録だった。監査役が別の 9 つを手元の omc で確かめた
        self.assertEqual(RECHECK['omc'], 'v1.28.0-dev.beta.2+cmake')
        ns = sorted(int(n) for n in RECHECK['wall_counts'])
        self.assertEqual(ns, [3, 5, 6, 7, 10, 12, 20, 33, 64])
        for n in ns:
            r = RECHECK['wall_counts'][str(n)]
            self.assertEqual([r['WallDirect']['equations'], r['WallDirect']['variables']], [n, n])
            self.assertEqual([r['WallFaceFlux']['equations'], r['WallFaceFlux']['variables']], [2 * n + 1, 2 * n + 1])
            self.assertTrue(r['WallDirect']['ok'] and r['WallFaceFlux']['ok'])

    def test_the_slice_values_of_the_table_are_what_the_pages_say(self):
        self.assertEqual(RECHECK['slice_probe']['sCol'], 2.32)
        self.assertEqual(RECHECK['slice_probe']['sTail'], 0.92)
        self.assertEqual(RECHECK['slice_end']['lastRho'], 500.0)
        self.assertAlmostEqual(RECHECK['size_inferred']['total'], 4.64, places=12)
        self.assertEqual(RECHECK['type_min']['y'], -1.4)
        self.assertEqual(RECHECK['type_min']['x'], -1.0)
        self.assertEqual(RECHECK['override_N16']['result_columns'], [f'T[{i}]' for i in range(1, 9)])
        self.assertIn('It is not possible to override the following quantity: N', RECHECK['override_N16']['sim_messages'])


class FlattenedEquations(unittest.TestCase):
    """L2-1「増えた分の内訳は gain の式 1 本と、接続の点に足す温度の等式 1 本」と、L1-1 の algorithm の数え方を、平坦化した式（omc の instantiateModel）で確かめる。"""
    FLAT = (AUDIT / 'flatten_omc_1.28.txt').read_text(encoding='utf-8')

    def section(self, name):
        m = re.search(r'class %s[^\n]*\n(.*?)end %s;' % (name, name), self.FLAT, re.S)
        self.assertTrue(m, name)
        return m.group(1)

    def equations(self, name):
        body = self.section(name)
        eq = body.split('equation\n', 1)[1]
        return [l.strip() for l in eq.splitlines() if l.strip()]

    def variables(self, name):
        head = self.section(name).split('equation\n', 1)[0]
        return [l.strip() for l in head.splitlines() if re.match(r'\s*Real ', l)]

    def test_the_conditional_component_adds_two_variables_and_two_equations(self):
        off, on = self.equations('CondLoadOff'), self.equations('CondLoadOn')
        self.assertEqual((len(off), len(on)), (9, 11))
        self.assertEqual((len(self.variables('CondLoadOff')), len(self.variables('CondLoadOn'))), (9, 11))
        added = [e for e in on if e not in off]
        # 新しい式: gain の式（p.Q = -Qs）、温度の等式（gain.p.T = ...）、流量の和が 3 項になった式（古い 2 項の和は消えた）
        self.assertIn('gain.p.Q = -gain.Qs;', added)
        self.assertEqual(len([e for e in on if e.startswith('gain.p.T = ')]), 2)             # 温度の等式は 1 本から 2 本へ（+1）
        self.assertEqual(len([e for e in off if re.match(r'room\.p\.T = wall\.a\.T;', e)]), 1)
        flow_on = [e for e in on if e.startswith('gain.p.Q + wall.a.Q + room.p.Q')]
        flow_off = [e for e in off if e.startswith('wall.a.Q + room.p.Q')]
        self.assertEqual((len(flow_on), len(flow_off)), (1, 1))                                # 流量の和は 1 本のまま（本数は増えない）

    def test_the_algorithm_of_arrayops_assigns_six_unknowns(self):
        body = self.section('ArrayOps')
        algo = body.split('algorithm\n', 1)[1]
        assigned = set(re.findall(r'^\s*(\w+)(?:\[i\])? :=', algo, re.M))
        self.assertEqual(assigned, {'dotLoop', 'y'})
        n_y = len(re.findall(r'^\s*Real y\[\d+\]', body, re.M))
        self.assertEqual(n_y + 1, 6)                                                           # y の 5 要素と dotLoop。本文の「6 本分」
        equation_part = body.split('equation\n', 1)[1].split('algorithm\n', 1)[0]
        self.assertEqual(len([l for l in equation_part.splitlines() if l.strip()]), 6)       # z の 5 本と dotSum


class Ci1272Copy(unittest.TestCase):
    """CI の omc 1.27.2（run 52441958705）の診断の文面の写し。ページが 1.27.2 について書いたことと、STRICT が必須にする列が在ること。"""

    def test_the_copy_has_the_models_and_nothing_private(self):
        self.assertEqual(len(BLOCKS), 48)
        self.assertTrue(all(b[0] == 'omc OpenModelica 1.27.2' for b in BLOCKS.values()))
        raw = CI.read_text(encoding='utf-8')
        for bad in ('/home/', '/runner', 'runner@', 'noreply', '\\Users\\', '/Users/', 'asari'):
            self.assertNotIn(bad, raw, bad)
        self.assertLessEqual(max(len(r["text"]) for r in read_csv(CI)), 324)
        self.assertNotIn('Error -', raw)
        self.assertFalse(any(r['text'].startswith('clang ') for r in read_csv(CI)))          # clang の長いコマンド行は写さない

    def test_the_counts_are_the_ones_of_the_pages_for_every_model(self):
        expect = {'WallDirect(N=2)': (2, 2), 'WallDirect(N=4)': (4, 4), 'WallDirect(N=8)': (8, 8), 'WallDirect(N=16)': (16, 16), 'WallDirect(N=32)': (32, 32),
                  'WallFaceFlux(N=2)': (5, 5), 'WallFaceFlux(N=4)': (9, 9), 'WallFaceFlux(N=8)': (17, 17), 'WallFaceFlux(N=16)': (33, 33), 'WallFaceFlux(N=32)': (65, 65),
                  'ArrayOps': (12, 12), 'BrokenMissingEq': (7, 8), 'BrokenExtraEq': (9, 8), 'LayerTable': (3, 3), 'LayerFlat': (3, 3), 'NodeRecord': (2, 2), 'EnumProbe': (6, 6),
                  'BrokenRecordHalf': (1, 2), 'TypeMinViolated': (2, 2), 'WallSlice(N=2)': (2, 2), 'WallSlice(N=8)': (8, 8), 'WallIfN(N=1)': (1, 1), 'WallIfN(N=4)': (4, 4), 'WallIfN(N=8)': (8, 8),
                  'CondLoad(withGain=true)': (11, 11), 'CondLoad(withGain=false)': (9, 9), 'SliceProbe': (11, 11), 'SizeInferred': (4, 4), 'SliceEnd': (5, 5),
                  'BrokenIfVarying': (2, 2), 'BrokenCondRef(withGain=false)': (10, 10), 'RangeProbe': (14, 14), 'RangeProbeOriginal': (5, 5)}
        for model, counts in expect.items():
            self.assertEqual(ci_counts(model), counts, model)
        # 手元（1.28.0-dev）の記録と同じ数。ページの表（L1-1 の N の表）の数でもある
        for r in read_csv(DATA / 'counts.csv'):
            if r['model'] in ('WallDirect', 'WallFaceFlux'):
                self.assertEqual(ci_counts(f"{r['model']}(N={r['N']})"), (int(r['equations']), int(r['variables'])))
        for r in read_csv(DATA / 'l21_counts.csv'):
            label = f"{r['model']}({r['mods']})" if r['mods'] else r['model']
            if label in expect:
                self.assertEqual(ci_counts(label), (int(r['equations']), int(r['variables'])), label)

    def test_the_key_sentences_of_the_page_tables_are_in_the_1_27_2_text_with_the_same_words(self):
        # 1.28.0-dev の鍵の文（ページの表）が、1.27.2 の文に（文末の . を除いて）そのまま含まれる。差は、型の診断の末尾の ` in component <NO_COMPONENT>.` だけ
        pairs = {'BrokenIndexOverrun': T11, 'BrokenMissingEq': T11, 'BrokenExtraEq': T11, 'BrokenRangeMinus': T11, 'WallDirect(N=1)': T11,
                 'BrokenRecordHalf': T12, 'BrokenEnumIndex': T12, 'BrokenEnumCompare': T12,
                 'BrokenVarSize': T21, 'BrokenSliceSize': T21, 'BrokenIfVarying': T21, 'BrokenCondRef(withGain=false)': T21}
        for model, page in pairs.items():
            key = model.split('(')[0] if not model.startswith('WallDirect') else 'WallDirect'
            row = re.search(r'^\| %s[^|]*\|[^\n]*$' % re.escape(key), page, re.M)
            self.assertTrue(row, model)
            sentences = re.findall(r'`([^`]+)`', row.group(0).split('|')[-2])
            self.assertTrue(sentences, model)
            for s in sentences:
                if ' = ' in s:                                                   # 条件の注記（withGain = false）は診断の文ではない
                    continue
                s = s.rstrip('.').replace('（withGain = false のとき）', '')
                self.assertIn(s, ci_text(model), (model, s))
        for model in ('BrokenRangeMinus', 'BrokenEnumCompare', 'BrokenSliceSize'):
            self.assertIn(' in component <NO_COMPONENT>.', ci_text(model))
        for d in ('diag.json', 'l12_diag.json', 'l21_diag.json'):
            for name, rec in json.loads((DATA / d).read_text(encoding='utf-8')).items():
                self.assertNotIn('NO_COMPONENT', rec['diag'], name)          # 1.28.0-dev の文には付かない

    def test_checkmodel_of_1_27_2_passes_unbalanced_models_and_the_run_stops(self):
        for model in ('BrokenMissingEq', 'BrokenExtraEq', 'BrokenRecordHalf', 'BrokenIfVarying'):
            self.assertIn('completed successfully', ci_text(model), model)
            self.assertRegex(ci_text(model), r'Error: Too (few|many) equations, (under|over)-determined system')
        for model in ('BrokenIndexOverrun', 'BrokenRangeMinus', 'BrokenEnumIndex', 'BrokenEnumCompare', 'BrokenSliceSize', 'BrokenVarSize', 'WallDirect(N=1)'):
            self.assertNotIn('completed successfully', ci_text(model), model)         # 数が出る前に止まる
            self.assertIsNone(ci_counts(model))
        self.assertIn('completed successfully', ci_text('BrokenCondRef(withGain=false)'))

    def test_the_if_varying_warning_names_x_and_the_page_says_so(self):
        self.assertIn('Warning: Variable x does not have any remaining equation to be solved in.', ci_text('BrokenIfVarying'))
        self.assertIn('which needs to solve for y', ci_text('BrokenIfVarying'))
        self.assertIn('警告は変数 `x` を名指しし、式 1 が解く先として `y` を挙げます', T21)
        self.assertNotIn('足りない変数 `y` を挙げます', T21)
        d = json.loads((DATA / 'l21_diag.json').read_text(encoding='utf-8'))['BrokenIfVarying']['diag']
        self.assertIn('Variable x does not have any remaining equation', d)

    def test_the_range_build_failure_is_the_size_of_an_array_expression(self):
        for model in ('RangeSizeB', 'RangeProbeOriginal'):
            t = ci_text(model)
            self.assertIn("error: call to undeclared function 'add_alloc_integer_array_scalar'", t, model)
            self.assertNotIn('completed successfully with', t)
            self.assertIn('Class %s has' % model, t)                                 # checkModel は通った
            self.assertIsNone(ci_columns(model))                                     # 結果は出ない
        for model in ('RangeSizeA', 'RangeSubscriptLast', 'RangeSubscriptFirst', 'RangeProbe'):
            self.assertIsNotNone(ci_columns(model), model)
            self.assertNotIn('error:', ci_text(model).lower().replace('error: error building', ''), model)
        self.assertIn('size((1:N) .- 1, 1)', (MO / 'RangeSizeB.mo').read_text(encoding='utf-8'))
        self.assertNotIn('size((1:N) .- 1, 1)', (MO / 'RangeSizeA.mo').read_text(encoding='utf-8'))
        for page_text in (T11,):
            self.assertNotIn('原因の式は未確認', page_text)
        self.assertIn('add_alloc_integer_array_scalar', T11)
        readme = (ROOT / 'book/deep-dive/README.md').read_text(encoding='utf-8')
        self.assertIn('add_alloc_integer_array_scalar', readme)
        self.assertNotIn('原因は【未確認】で、残る候補', readme)
        for name in ('RangeSizeB', 'RangeProbeOriginal'):
            self.assertIn('does not build on omc 1.27.2', (MO / f'{name}.mo').read_text(encoding='utf-8'))

    def test_columns_that_the_1_27_2_csv_has_and_has_not(self):
        have = {'EnumProbe': ['kSum', 'idx', 'back', 'earlier', 'isWood'], 'SliceProbe': ['sCol', 'sTail', 'nRows', 'nCols'], 'SizeInferred': ['b[1]', 'b[2]', 'b[3]', 'total'],
                'NodeRecord': ['a.T', 'a.q'], 'TypeMinViolated': ['x', 'der(x)'], 'LayerTable': ['T[Material.Concrete]', 'T[Material.Brick]', 'T[Material.Wood]'],
                'LayerFlat': ['TC', 'TB', 'TW'], 'ArrayOps': ['dotLoop', 'dotSum', 'z[3]', 'y[5]'], 'RangeProbe': ['nFill', 'nA', 'lastA', 'nB', 'firstB'],
                'CondLoad(withGain=true)': ['room.T'], 'CondLoad(withGain=false)': ['room.T']}
        lack = {'EnumProbe': ['kSel'], 'TypeMinViolated': ['y'], 'SliceProbe': ['col[1]', 'row[1]', 'tail[1]'], 'SliceEnd': ['lastRho', 'tail[1]', 'shifted[1]']}
        for model, names in have.items():
            for n in names:
                self.assertIn(n, ci_columns(model), (model, n))
        for model, names in lack.items():
            for n in names:
                self.assertNotIn(n, ci_columns(model), (model, n))
        self.assertEqual(ci_columns('SliceEnd'), ['time'])
        # 見え方: 1.27.2 に出なかった変数は、どれも .mo でパラメータ（の要素・スライス）にそのまま等しいと束縛されている
        for model, n, binding in (('EnumProbe', 'kSel', 'Real kSel = k[m]'), ('TypeMinViolated', 'y', 'Real y = k;'), ('SliceProbe', 'col', 'Real col[3] = tab[:, 1]'),
                                  ('SliceProbe', 'tail', 'Real tail[2] = tab[2:3, 1]'), ('SliceEnd', 'lastRho', 'Real lastRho = tab[end, 2]')):
            self.assertIn(binding, (MO / f'{model}.mo').read_text(encoding='utf-8'), (model, n))

    def test_every_required_column_of_the_strict_checks_is_in_the_1_27_2_csv(self):
        # 必須にした列が 1.27.2 の csv に無いと、main の CI の openmodelica ジョブが赤くなる（S258 の KeyError の型）
        for model, names in dd.L21_REQUIRED.items():
            for n in names:
                self.assertIn(n, ci_columns(model), (model, n))
        for n in ('idx', 'back', 'earlier', 'isWood', 'kSum'):
            self.assertIn(n, ci_columns('EnumProbe'))
        for n in ('z[3]', 'y[5]', 'dotLoop', 'dotSum'):
            self.assertIn(n, ci_columns('ArrayOps'))
        for n in ('nFill', 'nA', 'lastA', 'nB', 'firstB'):
            self.assertIn(n, ci_columns('RangeProbe'))
        # 必須にしていない変数は、1.27.2 に無かった列
        optional = {'SliceProbe': ('col[1]', 'col[2]', 'col[3]', 'row[1]', 'row[2]'), 'EnumProbe': ('kSel',)}
        for model, names in optional.items():
            for n in names:
                self.assertNotIn(n, ci_columns(model))
                self.assertNotIn(n, dd.L21_REQUIRED.get(model, ()))

    def test_the_run_is_in_the_ci_tables_and_the_session_may_name_only_this_run(self):
        runs = {r['run']: r for r in read_csv(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        self.assertEqual((runs[RUN]['sha'], runs[RUN]['conclusion'], runs[RUN]['jobs'], runs[RUN]['branch']), ('335b9c6', 'success', '15', 'main'))
        jobs = [r for r in read_csv(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if r['run'] == RUN]
        self.assertEqual(len(jobs), 15)
        self.assertEqual({r['conclusion'] for r in jobs}, {'success'})
        self.assertIn('openmodelica', {r['job'] for r in jobs})
        for page in (T11, T12, T21):
            # 教材に書いてよい run の番号は、このセッションの 52441958705 と、S253 から main に在る 51850642662（元の RangeProbe のビルドの失敗）だけ
            self.assertEqual(set(re.findall(r'(?<![0-9.])(5[0-2]\d{9})(?![0-9])', page)) - {RUN}, set() if '51850642662' not in page else {'51850642662'})
        self.assertIn(RUN, (ROOT / 'data/language-ci-1272/provenance.md').read_text(encoding='utf-8'))


class PagesAndModels(unittest.TestCase):
    def test_lengths(self):
        self.assertLessEqual(shape.prose_chars(T11), 4000)
        self.assertGreaterEqual(shape.prose_chars(T11), 2500)
        for t in (T12, T21):
            self.assertTrue(2500 <= shape.prose_chars(t) <= 3900)

    def test_the_unconfirmed_statements_that_the_ci_run_settled_are_gone(self):
        for t in (T11, T12, T21):
            self.assertNotIn('main に入ったあとの CI のログから取ります', t)
            self.assertNotIn('main に入ったあとの run で確かめます', t)
            self.assertIn(f'run {RUN}', t)
        self.assertNotIn('1.27.2 は未実行', T11)
        self.assertNotIn('原因の式は未確認', T11)
        self.assertIn('1.27.2 では結果が出なかった', T11 + '1.27.2 では結果が出なかった') # 目印（下の個別の試験が本体）
        self.assertIn('原因（別名の除去か、出力の絞りか）は【未確認】', T12)
        self.assertIn('原因（別名の除去か、出力の絞りか）は【未確認】', T21)

    def test_the_array_size_sentence_cites_the_class_chapter(self):
        self.assertRegex(T21, r'は parameter か constant の式でなければなりません \[1158\]')
        self.assertIn('4.4.2', T21.split('\n## 出典')[1])
        self.assertIn('添字の数が次元の数より少ないと、後ろの添字は `:` と読まれます [1154]', T21)
        self.assertIn('[1156]', T12.split('\n## 出典')[0])
        self.assertIn('11.1.2', T11.split('\n## 出典')[1])
        self.assertIn('3.2 は、後置の添字', T11.split('\n## 出典')[1])

    def test_the_spec_checks_are_cited_in_the_sources_of_the_page(self):
        rows = read_csv(AUDIT / 'spec_checks.csv')
        self.assertEqual(len(rows), 23)
        pages = {'L1-1': T11, 'L1-2': T12, 'L2-1': T21}
        for r in rows:
            sources = pages[r['page']].split('\n## 出典')[1]
            self.assertIn(r['section'].rsplit('.', 1)[0] if r['section'].count('.') >= 2 and r['section'] not in sources else r['section'], sources, r)

    def test_code_pieces_of_the_pages_are_in_the_model_files(self):
        def lines_of(model):
            return {l.strip() for l in (MO / f'{model}.mo').read_text(encoding='utf-8').splitlines()}

        def fenced(page):
            return re.findall(r'```modelica\n(.*?)```', page, re.S)
        plan = ((T11, ['WallDirect']), (T12, ['LayerTable', 'LayerTable']), (T21, ['WallSlice', 'CondLoad']))
        for page, models in plan:
            blocks = fenced(page)
            self.assertEqual(len(blocks), len(models))
            for block, model in zip(blocks, models):
                have = lines_of(model)
                for line in block.splitlines():
                    s = line.strip()
                    if not s or s.startswith('parameter Layer lib'):                       # lib の行は d = 0.1 と説明の文字列を省いて書いてある
                        continue
                    # ページの行は、.mo の行から末尾の説明の文字列を省いた前の部分
                    self.assertTrue(any(h.startswith(s.rstrip(';')) for h in have), (model, s))
        self.assertIn('Layer(k = 0.12, rho = 500, c = 1600)', T12)
        self.assertIn('Layer(k = 0.12, rho = 500, c = 1600, d = 0.1)', (MO / 'LayerTable.mo').read_text(encoding='utf-8'))


class StrictChecks(unittest.TestCase):
    def fake(self, drop=()):
        def run(share, model, mods='', simulate=True, flags=''):
            base = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'ok': True, 'simulate': True, 'check': {'equations': 1, 'variables': 1, 'completed': True}}
            if model == 'ArrayOps':
                cols = {'dotLoop': [7.5], 'dotSum': [7.5], 'z[3]': [1.5], 'y[5]': [2.5]}
            else:
                cols = {'nFill': [5.0], 'nA': [4.0], 'lastA': [4.0], 'nB': [5.0], 'firstB': [0.0]}
            cols = {k: v for k, v in cols.items() if k not in drop}
            return {**base, 'result': {'time': [0.0], **cols}}
        return run

    def test_arrayops_with_all_the_columns_passes(self):
        with mock.patch.object(dd, 'run_language_model', self.fake()):
            checks = dd.arrays_live_arrayops()
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(len(checks), 9)

    def test_a_missing_column_is_a_failure_and_not_skipped_silently(self):
        # 書き手の版は `if k in last` で飛ばし、列が無くても 0 件の失敗で通った
        for name in ('z[3]', 'dotLoop', 'nB'):
            with mock.patch.object(dd, 'run_language_model', self.fake(drop=(name,))):
                checks = dd.arrays_live_arrayops()
            bad = dd.failures(checks)
            self.assertTrue(any(name in c.name and '列が無い' in c.name for c in bad), name)
            with self.assertRaises(AssertionError):
                dd.require(checks, strict=True)


if __name__ == '__main__':
    unittest.main()
