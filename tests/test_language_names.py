"""Modelica 言語と道具の掘り下げ資料 names の L2-3（名前の解決と import）と L2-4（inner・outer と置換の落とし穴）の試験（S257）。
標準ライブラリだけ、通信しない、omc を呼ばない。

- 記録（data/language-names/、手元の omc 1.28.0-dev.beta.2）が、厳密に決まる量（選ばれた宣言の値、式と変数の数、部屋の温度の厳密解）と合うこと
- ページの地の文の定性的な主張（5.4）を 1 つずつ。「最大」は全部の行で測る
- STRICT の照合（_dd_language.names_live_all・names_live_version_dependent）を、omc を使わずに、厳密解から作った代役の結果で動かす。正しい結果では通り、1 つずらすと落ちる
omc を動かすのは src/Modelica/language-experiments/names/refresh_names.py と、ノート src/marimo/dd_language_names.py だけ。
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
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import names as NM  # noqa: E402
import fig_language_names as fig  # noqa: E402
import _dd_language as dd  # noqa: E402

DATA = ROOT / 'data/language-names'
MO = ROOT / 'src/Modelica/language-experiments/names'
P23 = ROOT / 'book/deep-dive/language/l2-3-name-lookup.md'
P24 = ROOT / 'book/deep-dive/language/l2-4-inner-outer.md'
EX = ROOT / 'book/deep-dive/language/exercises/names.md'
T23, T24, TEX = (p.read_text(encoding='utf-8') for p in (P23, P24, EX))
TOL = 1000 * 1e-10


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


DIAG = json.loads((DATA / 'diag.json').read_text(encoding='utf-8'))
LOOKUP = {(r['model'], r['variable']): r for r in rows('lookup.csv')}
INNER = {(r['model'], r['column']): r for r in rows('inner.csv')}


def mo(name):
    return (MO / f'{name}.mo').read_text(encoding='utf-8')


def prose_chars(text):
    import test_deep_dive_shape as s
    return s.prose_chars(text)


def sci(x):
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{x:.1e}')


def first_error(model):
    return next(l for l in DIAG[model]['diag'].splitlines() if 'Error:' in l).split('Error: ', 1)[1]


class Models(unittest.TestCase):
    # S288: MediaLab.mo（L2-6）は MSL の Media を引くことが主題で、07 章の見張りの表（tests/test_ch07_msl_usage.py）に名前で載る。ここは名前の探索の 15 ファイル
    FILES = sorted(p.stem for p in MO.glob('*.mo') if p.stem != 'MediaLab')

    def test_every_model_file_is_a_one_file_package_for_msl_410_and_names_no_msl_class(self):
        self.assertEqual(len(self.FILES), 15)
        for name in self.FILES:
            text = mo(name)
            self.assertIn('uses(Modelica(version = "4.1.0"))', text, name)
            self.assertTrue(text.startswith(f'within ;\npackage {name}\n'), name)
            self.assertNotRegex(text.replace('uses(Modelica(', ''), r'\bModelica\.', name)      # 07 章の見張り: hvac-experiments の外で MSL の名前を書かない
            self.assertNotIn('/home/', text)

    def test_every_class_that_is_run_has_an_experiment_annotation(self):
        runs = [*NM.LOOKUP, *NM.LOOKUP_VERSION_DEPENDENT, *NM.INNER, *NM.INNER_VERSION_DEPENDENT, *NM.BROKEN_ANY, *NM.ACCEPTED]
        for model in runs:
            e = dd.experiment_of('names', model)
            self.assertEqual(e['tolerance'], 1e-10, model)
            self.assertEqual(e['start'], 0.0)
            self.assertIn(e['stop'], (1.0, 10000.0), model)
        self.assertEqual(dd.experiment_of('names', 'InnerLab.Nested'), {'start': 0.0, 'stop': 10000.0, 'tolerance': 1e-10, 'interval': 100.0})
        self.assertAlmostEqual(dd.tolerance_of('names', 'InnerLab.Nested'), 1e-7, delta=1e-20)

    def test_the_file_of_a_dotted_class_is_the_first_name(self):
        # 持ち分 names は、パッケージ 1 つを 1 ファイルに書き、点つきの名前で動かす（omc_run の変更。点の無い名前の動きは変わらない）
        sim = {'share': 'names', 'simulate': True, 'args': {'stopTime': 1.0, 'tolerance': 1e-10, 'numberOfIntervals': 1, 'method': '"dassl"'}, 'flags': ''}
        mos = dd.O._mos('NameLab.Examples.FromLocal', 'NameLab.Examples.FromLocal', '', '/x', sim)
        self.assertIn('/names/NameLab.mo")', mos)
        self.assertIn('checkModel(NameLab.Examples.FromLocal)', mos)
        mos = dd.O._mos('WallDirect', 'WallDirect', '', '/x', {**sim, 'share': 'arrays'})
        self.assertIn('/arrays/WallDirect.mo")', mos)                    # 点の無い名前は今までどおり
        self.assertEqual(dd.experiment_of('arrays', 'WallDirect')['stop'], 7200.0)

    def test_the_room_models_use_the_constants_the_exact_solution_uses(self):
        text = mo('InnerLab')
        self.assertIn('parameter Real C = 1e5 "J/K";', text)
        self.assertIn('parameter Real G = 50 "W/K";', text)
        self.assertIn('parameter Real k = 0.5', text)
        self.assertEqual((NM.C, NM.G, NM.K_INSULATED, NM.T_END), (1e5, 50.0, 0.5, 10000.0))
        self.assertEqual(NM.time_constant(), 2000.0)
        self.assertEqual(NM.T_END / NM.time_constant(), 5.0)

    def test_every_lookup_model_reads_its_value_through_a_state_over_the_one_second_run(self):
        # 値は、変数 y を 1 s 積分した状態 Iy の終わりの値で読む（NM.state_of）。式と変数は、読む変数 1 つにつき 1 つずつ増える
        text = mo('NameLab') + mo('ImportClash')
        for model, (expect, counts) in {**NM.LOOKUP, **NM.LOOKUP_VERSION_DEPENDENT}.items():
            body = re.search(rf'model {model.split(".")[-1] if model != "ImportClash.Use" else "Use"}\b.*?end \w+;', text, re.S).group(0)
            for var in expect:
                self.assertIn(f'Real I{var}(start = 0, fixed = true)', body, model)
                self.assertIn(f'der(I{var}) = {var};', body, model)
            self.assertEqual(counts, (2 * len(expect), 2 * len(expect)), model)
            self.assertEqual(dd.experiment_of('names', model)['stop'], 1.0)
        self.assertIn('IkShown', mo('BrokenConstrainedAccess'))
        self.assertEqual(NM.ACCEPTED['BrokenConstrainedAccess.UseInsulated'], ('IkShown', 0.5))
        self.assertEqual(dd.experiment_of('names', 'BrokenConstrainedAccess.UseInsulated')['stop'], 1.0)

    def test_the_five_values_of_v_are_where_the_page_says(self):
        text = mo('NameLab')
        self.assertIn('constant Real v = 1 "the value of v in the package NameLab itself";', text)
        self.assertEqual(re.findall(r'package Lib(\d)\n    constant Real v = (\d+);', text), [('1', '10'), ('2', '20')])
        self.assertIn('model Parent\n    constant Real v = 3', text)
        self.assertIn('model FromLocal\n      constant Real v = 2;', text)


class L23Lookup(unittest.TestCase):
    def test_the_values_in_the_record_are_the_declarations_that_the_rule_picks(self):
        for model, (expect, counts) in {**NM.LOOKUP, **NM.LOOKUP_VERSION_DEPENDENT}.items():
            for var, want in expect.items():
                r = LOOKUP[(model, var)]
                self.assertEqual(float(r['value']), want, f'{model} {var}')
                self.assertEqual((int(r['equations']), int(r['variables'])), counts, model)
                self.assertEqual((r['equations'], r['variables']), (r['predicted_equations'], r['predicted_variables']), model)

    def v(self, model, var='y'):
        return float(LOOKUP[(f'NameLab.Examples.{model}', var)]['value'])

    def test_a_name_that_is_not_declared_in_the_class_is_found_in_the_package_two_levels_up(self):
        self.assertEqual(self.v('FromEnclosing'), 1.0)
        self.assertNotIn('constant Real v', re.search(r'model FromEnclosing.*?end FromEnclosing;', mo('NameLab'), re.S).group(0))
        self.assertIn('2 段外', T23)

    def test_a_local_declaration_an_inherited_one_and_an_import_are_nearer_than_the_enclosing_package(self):
        self.assertEqual((self.v('FromLocal'), self.v('FromInherited'), self.v('ImportQualified'), self.v('ImportUnqualified')), (2.0, 3.0, 10.0, 10.0))
        self.assertTrue(all(self.v(m) != 1.0 for m in ('FromLocal', 'FromInherited', 'ImportQualified', 'ImportUnqualified')))      # 外側の 1 は選ばれない
        self.assertIn('継承した 3 と import した 10 は、どちらも外側の 1 より先に選ばれます', T23)

    def test_within_one_class_a_declaration_beats_a_qualified_import_beats_a_dot_star_import(self):
        self.assertEqual(self.v('LocalBeatsUnqualified'), 2.0)                 # 宣言 > .*（Lib1.v = 10）
        self.assertEqual(self.v('QualifiedBeatsUnqualified'), 20.0)            # 修飾 Lib2.v > .* Lib1.v
        self.assertEqual(self.v('QualifiedBeatsUnqualified', 'z'), 11.0)       # w は修飾で持ち込んでいないので、.* の Lib1.w
        self.assertIn('宣言、修飾つきの import、`.*` の import の順', T23)
        self.assertIn('| QualifiedBeatsUnqualified | `import NameLab.Lib1.*;` と `import NameLab.Lib2.v;` | 20 |', T23)

    def test_the_multi_import_is_the_sum_of_two_single_imports_and_a_constant_can_be_imported(self):
        self.assertEqual(self.v('ImportMulti'), NM.LOOKUP_VERSION_DEPENDENT['NameLab.Examples.ImportMulti'][0]['y'])
        self.assertEqual(self.v('ImportMulti'), 20.0 + 21.0)
        self.assertEqual(self.v('ImportRenamed'), 20.0)
        self.assertIn('import NameLab.Lib2.{v, w};', mo('NameLab'))
        self.assertIn('クラスだけでなく `constant` も import できました', T23)

    def test_an_import_is_not_inherited_the_parent_reads_the_import_and_the_child_the_package(self):
        self.assertEqual((self.v('ImportNotInherited', 'yp'), self.v('ImportNotInherited', 'yc')), (10.0, 1.0))
        text = mo('NameLab')
        self.assertIn('model ParentWithImport\n    import NameLab.Lib1.v;', text)
        self.assertIsNone(re.search(r'(?m)^\s*import\b', re.search(r'model ImportNotInherited.*?end ImportNotInherited;', text, re.S).group(0)))
        self.assertIn('親の値は 10 で、子の値は外側の 1', T23)

    def test_the_leading_dot_starts_at_the_top_and_reads_through_a_component_with_the_name_of_the_package(self):
        self.assertEqual((self.v('LeadingDot', 'y'), self.v('LeadingDot', 'z')), (10.0, 5.0))
        self.assertIn('`Lib1` は 5、`.NameLab.Lib1.v` は 10', T23)

    def test_an_encapsulated_package_reads_the_outer_name_only_by_import_or_leading_dot(self):
        self.assertEqual(float(LOOKUP[('NameLab.Sealed.WithImport', 'y')]['value']), 1.0)
        self.assertEqual(float(LOOKUP[('NameLab.Sealed.WithDot', 'y')]['value']), 1.0)
        self.assertIn('import NameLab.v;', re.search(r'model WithImport.*?end WithImport;', mo('NameLab'), re.S).group(0))
        self.assertIn('Real y = .NameLab.v;', mo('NameLab'))
        d = DIAG['BrokenEncapsulated.Sealed.Use']
        self.assertFalse(d['produced_result'])
        self.assertIn('Variable v not found in scope Use.', d['diag'])
        self.assertIn('encapsulated package Sealed', mo('BrokenEncapsulated'))
        self.assertIn('constant Real v = 1;', mo('BrokenEncapsulated'))

    def test_the_five_broken_models_produce_no_result_and_the_page_table_has_their_first_error(self):
        broken = ('BrokenNotFound', 'BrokenAmbiguous', 'BrokenQualifiedClash', 'BrokenEncapsulated.Sealed', 'BrokenShadowed')
        self.assertIn('名前の探索で壊した 5 つのモデルは、どれも結果が出ませんでした', T23)
        for name in broken:
            model = f'{name}.Use'
            self.assertFalse(DIAG[model]['produced_result'], model)
            self.assertFalse(DIAG[model]['ok'], model)
            self.assertIn(NM.BROKEN[model], DIAG[model]['diag'])
        for model, text in (('BrokenNotFound.Use', 'Variable vv not found in scope Use.'), ('BrokenAmbiguous.Use', 'v found in several unqualified import statements.'),
                            ('BrokenQualifiedClash.Use', 'Qualified import name v already exists in this scope.'), ('BrokenEncapsulated.Sealed.Use', 'Variable v not found in scope Use.'),
                            ('BrokenShadowed.Use', 'Variable Lib1.v not found in scope Use.')):
            self.assertIn(f'`{text}`', T23)
            self.assertIn(text, DIAG[model]['diag'])

    def test_with_two_or_more_errors_the_first_one_is_the_cause_and_the_next_one_is_its_result(self):
        for model, cause in (('BrokenAmbiguous.Use', 'v found in several unqualified import statements.'), ('BrokenQualifiedClash.Use', 'Qualified import name v already exists in this scope.')):
            errors = [l.split('Error: ', 1)[1] for l in DIAG[model]['diag'].splitlines() if 'Error:' in l]
            self.assertEqual(errors, [cause, 'Variable v not found in scope Use.'], model)
        self.assertEqual(len([l for l in DIAG['BrokenNotFound.Use']['diag'].splitlines() if 'Error:' in l]), 1)

    def test_not_found_is_the_same_message_for_a_typo_an_encapsulated_stop_and_a_hidden_package(self):
        # 「見つからない」だけでは原因は分からない: 3 つの原因が同じ型の文（not found in scope）になる
        for model in ('BrokenNotFound.Use', 'BrokenEncapsulated.Sealed.Use', 'BrokenShadowed.Use'):
            self.assertRegex(first_error(model), r'^Variable \S+ not found in scope Use\.$')
        self.assertIn('綴りの誤りか、探索が止まったか、同名の部品に隠されたかは分かりません', T23)

    def test_omc_accepts_an_import_and_a_local_declaration_with_the_same_name_and_reads_the_local_one(self):
        r = LOOKUP[('ImportClash.Use', 'y')]
        self.assertEqual(float(r['value']), 2.0)
        self.assertNotIn('ImportClash.Use', DIAG)                                # 診断なし
        self.assertIn('import ImportClash.Lib1.v;', mo('ImportClash'))
        self.assertIn('constant Real v = 2;', mo('ImportClash'))
        self.assertIn('omc は通し、ローカルの 2 を読みました', T23)
        self.assertNotIn('【未確認】', T23.split('## 出典')[0])             # S267: 5.3.1 と 13.2.2 に禁じる文が無いことを原文で確かめた。本文は事実だけ

    def test_the_page_table_of_values_is_the_record(self):
        table = {}
        for line in T23.splitlines():
            m = re.match(r'^\| (\w+) \| .+ \| (\d+) \| .+ \|$', line)
            if m and m.group(1) not in ('モデル', 'Broken'):
                table[m.group(1)] = int(m.group(2))
        self.assertEqual(len(table), 9)
        for model, y in table.items():
            self.assertEqual(float(LOOKUP[(f'NameLab.Examples.{model}', 'y')]['value']), y, model)


class L24InnerOuter(unittest.TestCase):
    def val(self, model, col):
        return float(INNER[(f'InnerLab.{model}', col)]['final'])

    def err(self, model, col):
        return float(INNER[(f'InnerLab.{model}', col)]['max_error_all_rows'])

    def test_the_record_is_the_exact_solution_on_every_row_with_the_counts_that_are_predicted(self):
        for model, (cols, counts) in {**NM.INNER, **NM.INNER_VERSION_DEPENDENT}.items():
            for col, tout, g, k in cols:
                r = INNER[(model, col)]
                self.assertLess(float(r['max_error_all_rows']), TOL, (model, col))
                self.assertAlmostEqual(float(r['final']), NM.room_exact(NM.T_END, tout, g, k), delta=TOL, msg=(model, col))
                self.assertEqual((int(r['equations']), int(r['variables'])), counts, model)
                self.assertEqual((r['equations'], r['variables']), (r['predicted_equations'], r['predicted_variables']), model)

    def test_the_largest_error_is_measured_on_every_row_of_the_result_not_on_the_last_one(self):
        prof = rows('inner_profile.csv')
        self.assertEqual(len(prof), 102)                                         # 0〜10000 s、100 s ごと、終端は 2 行
        self.assertEqual(prof[-1]['time_s'], prof[-2]['time_s'])
        for col, tout in (('roomA', 10.0), ('annex_room', 20.0)):
            worst = max(abs(float(r[col]) - NM.room_exact(float(r['time_s']), tout)) for r in prof)
            self.assertLessEqual(worst, self.err('Nested', 'roomA.T' if col == 'roomA' else 'annex.room.T') + 6e-8)      # 6e-8: 有効数字 9 桁への丸め（20 K 付近で 5e-8）
        self.assertGreater(max(abs(float(r['roomA']) - 10.0) for r in prof), 9.9)    # 全部の行を使っていれば、始めの行（0 K）との差が大きい

    def test_the_nearer_inner_is_read_by_the_room_in_the_annex(self):
        self.assertAlmostEqual(self.val('Nested', 'roomA.T'), 10 * (1 - math.exp(-5)), delta=1e-7)
        self.assertAlmostEqual(self.val('Nested', 'annex.room.T'), 20 * (1 - math.exp(-5)), delta=1e-7)
        self.assertGreater(self.val('Nested', 'annex.room.T'), 1.9 * self.val('Nested', 'roomA.T'))
        text = mo('InnerLab')
        self.assertIn('inner Site site(Tout = 20);', re.search(r'model Annex.*?end Annex;', text, re.S).group(0))
        self.assertNotIn('Tout', re.search(r'model Room\b.*?end Room;', text, re.S).group(0).replace('site.Tout', ''))      # Room の中に、どの inner かは書かれていない
        for col in ('roomA.T', 'annex.room.T'):
            self.assertIn(sci(self.err('Nested', col)), T24)
        self.assertIn('式と変数は 8 と 8 でした', T24)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(fig.CLAIMS(fig.build(tmp))[0], sci(self.err('Nested', 'roomA.T')))

    def test_the_page_table_of_the_two_rooms_is_the_record(self):
        for col, text9 in (('roomA.T', '9.93262053'), ('annex.room.T', '19.8652411')):
            self.assertEqual(text9, INNER[('InnerLab.Nested', col)]['final'])
            self.assertEqual(T24.count(f'| {text9} | {text9} |'), 1)

    def test_without_an_inner_omc_adds_one_with_the_default_value_and_warns(self):
        d = DIAG['NoInner.Use']
        self.assertTrue(d['produced_result'])
        self.assertIn('An inner declaration for outer component site could not be found and was automatically generated.', d['diag'])
        self.assertIn('Warning:', d['diag'])
        self.assertNotIn('Error:', d['diag'])
        r = INNER[('NoInner.Use', 'room.T')]
        self.assertEqual(float(r['final']), 0.0)                                  # 足された Site の Tout は既定の 0
        self.assertIsNone(re.search(r'(?m)^\s*inner\b', mo('NoInner')))                      # inner を 1 つも書かない
        self.assertIn('An inner declaration for outer component site could not be found and was automatically generated.', T24)
        self.assertIn('室温は 0 のまま', T24)

    def test_a_subtype_is_decided_by_the_elements_and_not_by_extends(self):
        self.assertAlmostEqual(self.val('InnerStructural', 'room.T'), self.val('SubtypeInner', 'room.T'), delta=1e-9)
        text = mo('InnerLab')
        weather = re.search(r'model Weather\b.*?end Weather;', text, re.S).group(0)
        self.assertNotIn('extends', weather)
        self.assertIn('parameter Real Tout = 0;', weather)
        self.assertNotIn('Real Tout', re.search(r'model Weather\b.*?end Weather;', mo('BrokenInnerType'), re.S).group(0))
        self.assertIn('parameter Real Text = 10;', mo('BrokenInnerType'))
        self.assertIn('Variable site.Tout not found in scope Room.', DIAG['BrokenInnerType.Use']['diag'])
        self.assertFalse(DIAG['BrokenInnerType.Use']['produced_result'])

    def test_an_outer_with_a_modification_is_an_error(self):
        d = DIAG['BrokenOuterMod.Use']
        self.assertFalse(d['produced_result'])
        self.assertIn("Modifier '(Tout = 5)' found on outer element site.", d['diag'])
        self.assertIn("`Modifier '(Tout = 5)' found on outer element site.`", T24)

    def test_inner_outer_is_not_a_pass_through_the_inner_side_is_a_new_site(self):
        self.assertEqual(self.val('InnerOuterBare', 'zone.room.T'), 0.0)             # 外側の 10 K は届かない
        self.assertAlmostEqual(self.val('InnerOuterOffset', 'zone.room.T'), NM.room_exact(NM.T_END, 10.0 + 5.0), delta=TOL)
        self.assertAlmostEqual(self.val('InnerOuterOffset', 'zone.room.T'), 14.8989308, delta=1e-7)
        text = mo('InnerLab')
        self.assertIn('inner outer Site site;', re.search(r'model Zone\b.*?end Zone;', text, re.S).group(0))
        self.assertIn('inner outer Site site(Tout = site.Tout + 5);', text)
        self.assertIn('14.8989308 K', T24)
        self.assertIn('`zone.room.T` は 0 のままでした', T24)

    def test_a_replaced_wall_changes_the_time_constant_and_the_default_stays_for_the_other_room(self):
        self.assertAlmostEqual(self.val('Redeclared', 'roomA.T'), NM.room_exact(NM.T_END, 10.0), delta=TOL)
        self.assertAlmostEqual(self.val('Redeclared', 'roomB.T'), 10 * (1 - math.exp(-2.5)), delta=1e-7)
        self.assertEqual(self.val('Redeclared', 'roomB.T') < self.val('Redeclared', 'roomA.T'), True)
        self.assertEqual(NM.time_constant(NM.G, NM.K_INSULATED), 2 * NM.time_constant())
        self.assertIn('roomA が 9.93262053 K、roomB が 9.17915001 K', T24)
        self.assertAlmostEqual(self.val('EachWall', 'rooms[1].T'), self.val('EachWall', 'rooms[2].T'), delta=1e-9)
        self.assertAlmostEqual(self.val('EachWall', 'rooms[1].T'), self.val('Redeclared', 'roomB.T'), delta=1e-7)
        self.assertIn('Room rooms[2](redeclare each Insulated wall);', mo('InnerLab'))

    def test_a_modifier_in_the_declaration_is_lost_at_a_redeclaration_and_one_in_constrainedby_stays(self):
        lost, kept = self.val('DeclModifier', 'room.T'), self.val('ConstrModifier', 'room.T')
        self.assertAlmostEqual(lost, self.val('Redeclared', 'roomB.T'), delta=1e-7)       # G = 80 が消え、G = 50 の Insulated と同じ
        self.assertAlmostEqual(kept, 10 * (1 - math.exp(-4)), delta=1e-7)                  # G = 80、k = 0.5: τ = 2500 s
        self.assertGreater(kept, lost)
        text = mo('InnerLab')
        self.assertIn('replaceable Plain wall(G = 80) constrainedby Layer;', text)
        self.assertIn('replaceable Plain wall constrainedby Layer(G = 80);', text)
        self.assertIn('（`DeclModifier`、最終 9.17915001 K は `G = 50` の値）', T24)
        self.assertIn('（`ConstrModifier`、9.81684361 K）', T24)
        self.assertAlmostEqual(float(INNER[('InnerLab.ConstrModifier', 'room.T')]['final']), 9.81684361, delta=1e-7)

    def test_a_wall_that_is_not_a_subtype_of_the_constraining_type_stops_in_the_room_not_in_the_use(self):
        d = DIAG['BrokenRedeclareType.Use']
        self.assertFalse(d['produced_result'])
        self.assertIn('Variable wall.Q not found in scope Room.', d['diag'])
        text = mo('BrokenRedeclareType')
        leaky = re.search(r'model Leaky\b.*?end Leaky;', text, re.S).group(0)
        self.assertIn('input Real Ta;', leaky)
        self.assertNotIn('Real Q', leaky)
        self.assertIn('Room room(redeclare Leaky wall);', text)
        self.assertIn('診断は、置換を書いた `Use` の行でなく、読む側の `Room` の行を指します', T24)

    def test_reading_an_element_that_only_the_replacement_has_works_only_for_that_replacement(self):
        self.assertFalse(DIAG['BrokenConstrainedAccess.Use']['produced_result'])
        self.assertIn('Variable room.wall.k not found in scope Use.', DIAG['BrokenConstrainedAccess.Use']['diag'])
        self.assertTrue(DIAG['BrokenConstrainedAccess.UseInsulated']['produced_result'])
        self.assertEqual(DIAG['BrokenConstrainedAccess.UseInsulated']['value'], {'IkShown': 0.5})
        self.assertIn('Room room;\n    Real kShown = room.wall.k', mo('BrokenConstrainedAccess'))
        self.assertIn('Room room(redeclare Insulated wall);\n    Real kShown = room.wall.k', mo('BrokenConstrainedAccess'))
        self.assertIn('【未確認】', T24.split('## 出典')[0])

    def test_a_final_replaceable_wall_cannot_be_redeclared_and_each_comes_after_redeclare(self):
        d = DIAG['BrokenFinalRedeclare.Use']
        self.assertFalse(d['produced_result'])
        self.assertIn('Redeclaration of final component wall is not allowed.', d['diag'])
        self.assertIn('final replaceable Plain wall', mo('BrokenFinalRedeclare'))
        e = DIAG['BrokenEachOrder.Use']
        self.assertFalse(e['produced_result'])
        self.assertIn('No viable alternative near token: redeclare', e['diag'])
        self.assertIn('each redeclare Insulated wall', mo('BrokenEachOrder'))
        for text in ('Redeclaration of final component wall is not allowed.', 'No viable alternative near token: redeclare', 'Variable wall.Q not found in scope Room.', 'Variable room.wall.k not found in scope Use.'):
            self.assertIn(f'`{text}`', T24)

    def test_the_pages_say_what_the_1272_run_showed_and_what_is_still_not_confirmed(self):
        # CI の omc 1.27.2 の実行（2026-12-29）で分かったこと。run の番号は出典の節にだけ書く（S267。台帳 ci_runs.csv に行がある）
        for text in (T23, T24):
            self.assertIn('CI の 1.27.2 でも', text)
            self.assertIn('鍵の語も同じでした', text)
            self.assertIn('【未確認】', text)                                       # 診断の全文は鍵の語だけ突き合わせた
            self.assertNotIn('main に入ったあとの run', text)                        # 未実行のときの言い方は、もう使わない
            self.assertNotRegex(text.split('## 出典')[0], r'run \d{6,}')           # 本文には書かない
            self.assertIn('run 52470382787', text.split('## 出典')[1])
        self.assertIn('`ImportClash` もローカルの 2 を読みました', T23)
        self.assertIn('`BrokenFinalRedeclare` は止まらず、検査に診断が無く、置換が効いた結果が出ました', T24)
        self.assertIn('仕様は禁じる [1172] ので見逃しです', T24)
        self.assertIn('| BrokenFinalRedeclare | `final replaceable` の壁を `redeclare` する | `Redeclaration of final component wall is not allowed.` |', T24)      # 表の見出しは 1.28.0-dev.beta.2 と版を明記している
        self.assertIn('診断・結果（1.28.0-dev.beta.2）', T24)


class Pages(unittest.TestCase):
    def test_prose_length_is_inside_the_range(self):
        for name, text in (('L2-3', T23), ('L2-4', T24)):
            n = prose_chars(text)
            self.assertTrue(2500 <= n <= 4000, f'{name}: {n}')

    def test_the_chapter_lines_the_pages_start_from_are_still_there(self):
        six = (ROOT / 'book/chapters/06-design.md').read_text(encoding='utf-8').splitlines()
        nine = (ROOT / 'book/chapters/09-fluid-media.md').read_text(encoding='utf-8').splitlines()
        self.assertTrue(six[10].startswith('## 原理: 部品に分ける単位とパッケージの構成'))     # 06-design.md:11
        self.assertTrue(six[28].startswith('## 置換: replaceable と redeclare'))              # 06-design.md:29
        self.assertIn('inner Modelica.Fluid.System', nine[46])                                  # 09-fluid-media.md:47
        self.assertIn('`06-design.md:11`', T23)
        self.assertIn('`09-fluid-media.md:47`', T24)
        self.assertIn('`06-design.md:29`', T24)

    def test_sources_are_in_the_ledger_and_the_references_with_the_level_summary(self):
        ledger = {s['id']: s for s in json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))['sources']}
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        for n, chapter in ((1170, 'scoping-name-lookup-and-flattening'), (1171, 'packages'), (1172, 'inheritance-modification-and-redeclaration')):
            self.assertIn(chapter, ledger[n]['url'])
            self.assertEqual((ledger[n]['read_level'], ledger[n]['checked_on']), ('partial', '2026-12-29'))      # S267: 原文の節を読み直して summary から上げた
            line = next(l for l in refs.splitlines() if l.startswith(f'[{n}] '))
            self.assertIn(ledger[n]['url'], line)
            self.assertIn('〔一部、2026-12-29〕', line)
        self.assertEqual(sorted(int(x) for x in set(re.findall(r'(?<![\]\w])\[(\d+)\](?!\()', T23.split('## 出典')[0]))), [1170, 1171])
        self.assertEqual(sorted(int(x) for x in set(re.findall(r'(?<![\]\w])\[(\d+)\](?!\()', T24.split('## 出典')[0]))), [1170, 1172, 1222, 1223])

    def test_the_index_marks_the_two_pages_and_the_notebook_and_the_exercises(self):
        index = (ROOT / 'book/deep-dive/language/index.md').read_text(encoding='utf-8')
        for label, name in (('L2-3', 'l2-3-name-lookup.md'), ('L2-4', 'l2-4-inner-outer.md')):
            self.assertRegex(index, rf'\| {label} \| \[[^\]]+\]\({name}\) \|.*\| あり \|')
        self.assertIn('src/marimo/dd_language_names.py', index)
        self.assertIn('[exercises/names.md](exercises/names.md)', index)

    def test_the_coverage_rows_point_to_the_pages(self):
        cov = {r['id']: r for r in csv.DictReader((ROOT / 'data/curriculum-gaps-2026-12/coverage.csv').read_text(encoding='utf-8').splitlines())}
        for key, page, anchor in (('L09', 'l2-4-inner-outer.md', 'いちばん近い inner'), ('L16', 'l2-3-name-lookup.md', '静的に探される')):
            self.assertEqual(cov[key]['状態'], '有')
            path, line = cov[key]['場所'].rsplit(':', 1)
            self.assertEqual(path, f'book/deep-dive/language/{page}')
            self.assertIn(anchor, (ROOT / path).read_text(encoding='utf-8').splitlines()[int(line) - 1])
            self.assertEqual(cov[key]['錨の語'], anchor)

    def test_the_glossary_has_the_new_terms(self):
        glossary = (ROOT / 'book/glossary.md').read_text(encoding='utf-8')
        for term in ('名前の探索（静的）', 'import', '`encapsulated`', '`inner`・`outer`', '制約の型（`constrainedby`）'):
            self.assertIn(f'- **{term}**：', glossary)


class Exercises(unittest.TestCase):
    def test_six_questions_three_per_page_and_six_answers(self):
        self.assertEqual(re.findall(r'^### 問 (L2-[34]-\d)', TEX, re.M), ['L2-3-1', 'L2-3-2', 'L2-3-3', 'L2-4-1', 'L2-4-2', 'L2-4-3'])
        self.assertEqual(re.findall(r'^### 答 (L2-[34]-\d)', TEX, re.M), ['L2-3-1', 'L2-3-2', 'L2-3-3', 'L2-4-1', 'L2-4-2', 'L2-4-3'])
        self.assertIn('| 手計算・実行・誤り | 6 |', (ROOT / 'book/deep-dive/language/index.md').read_text(encoding='utf-8'))

    def answers(self, label):
        return TEX.split(f'### 答 {label}\n', 1)[1].split('\n### ', 1)[0]

    def test_l23_1_values(self):
        a = self.answers('L2-3-1')
        self.assertEqual(NM.LOOKUP_VERSION_DEPENDENT['NameLab.Examples.ImportMulti'][0]['y'], 41.0)
        self.assertIn('y は 41 です', a)
        self.assertEqual(NM.LOOKUP['NameLab.Examples.QualifiedBeatsUnqualified'][0], {'y': 20.0, 'z': 11.0})
        self.assertIn('y は 20 です', a)
        self.assertIn('z は 11 です', a)
        self.assertIn('v found in several unqualified import statements.', a)
        self.assertIn('v found in several unqualified import statements.', DIAG['BrokenAmbiguous.Use']['diag'])

    def test_l23_2_the_lists_come_from_the_table(self):
        a = self.answers('L2-3-2')
        ten = [(m, k) for m, (e, c) in NM.LOOKUP.items() for k, v in e.items() if v == 10.0]
        one = [(m, k) for m, (e, c) in NM.LOOKUP.items() for k, v in e.items() if v == 1.0]
        self.assertEqual(len(ten), 4)
        self.assertEqual(len(one), 4)
        for m, k in ten + one:
            self.assertIn(m.split('.')[-1], a)
        self.assertEqual(sorted(m.split('.')[-1] for m, k in ten), ['ImportNotInherited', 'ImportQualified', 'ImportUnqualified', 'LeadingDot'])
        self.assertEqual(sorted(m.split('.')[-1] for m, k in one), ['FromEnclosing', 'ImportNotInherited', 'WithDot', 'WithImport'])
        self.assertIn('4 つです', a)

    def test_l23_3_the_diagnostic_and_the_two_fixes(self):
        a = self.answers('L2-3-3')
        self.assertIn('import NameLab.v;', a)
        self.assertIn('.NameLab.v', a)
        self.assertEqual((float(LOOKUP[('NameLab.Sealed.WithImport', 'y')]['value']), float(LOOKUP[('NameLab.Sealed.WithDot', 'y')]['value'])), (1.0, 1.0))
        self.assertIn('Variable v not found in scope Use.', DIAG['BrokenEncapsulated.Sealed.Use']['diag'])

    def test_l24_1_hand_values(self):
        a = self.answers('L2-4-1')
        self.assertEqual((NM.time_constant(NM.G, 1.0), NM.time_constant(NM.G, 0.5), NM.time_constant(80.0, 0.5)), (2000.0, 4000.0, 2500.0))
        self.assertIn('2000 s', a)
        self.assertIn('4000 s', a)
        self.assertIn('2500 s', a)
        self.assertEqual(f'{NM.room_exact(10000.0, 10.0, NM.G, 0.5):.5f}', '9.17915')
        self.assertEqual(f'{NM.room_exact(10000.0, 10.0, 80.0, 0.5):.5f}', '9.81684')
        self.assertIn('9.17915 K', a)
        self.assertIn('9.81684 K', a)

    def test_l24_2_computed_values(self):
        a = self.answers('L2-4-2')
        self.assertEqual((f'{NM.room_exact(2000.0, 10.0):.5f}', f'{NM.room_exact(2000.0, 20.0):.4f}'), ('6.32121', '12.6424'))
        self.assertIn('6.32121 K', a)
        self.assertIn('12.6424 K', a)
        self.assertEqual(f'{-NM.time_constant() * math.log(0.1):.2f}', '4605.17')
        self.assertIn('4605.17 s', a)
        self.assertEqual(f'{NM.room_exact(10000.0, 15.0):.4f}', '14.8989')
        self.assertIn('14.8989 K', a)
        self.assertAlmostEqual(NM.room_exact(-NM.time_constant() * math.log(0.1), 10.0), 9.0, delta=1e-9)

    def test_l24_3_the_warning_and_the_value_with_an_inner(self):
        a = self.answers('L2-4-3')
        self.assertIn('automatically generated', DIAG['NoInner.Use']['diag'])
        self.assertEqual(float(INNER[('NoInner.Use', 'room.T')]['final']), 0.0)
        self.assertEqual(f'{float(INNER[("InnerLab.SubtypeInner", "room.T")]["final"]):.5f}', '9.93262')
        self.assertIn('9.93262 K', a)
        self.assertIn('0 K のまま', a)


# ---- STRICT の照合を、omc を使わずに動かす ----

def fake_runs(perturb=0.0, accept=(), versions=None, drop=(), final=None):
    """omc の代役: 厳密解から作った結果。壊したモデルは結果なし。accept に入れた壊したモデルは、結果が出たことにする。versions に入れた名前は結果なし（版で結果が出ない形）。"""
    versions = versions or ()

    def table(cols, tmax):
        times = [tmax / 100 * i for i in range(101)]
        return {'time': times, **{col: [NM.room_exact(t, tout, g, k) + perturb for t in times] for col, tout, g, k in cols}}

    def fake(share, model, mods='', simulate=True, flags=''):
        self_check = {'completed': True}
        base = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'simulate': simulate}
        if model in versions:
            return {**base, 'check': {'equations': None, 'variables': None, **self_check}, 'ok': False, 'result': None}
        if model in NM.LOOKUP or model in NM.LOOKUP_VERSION_DEPENDENT:
            expect, counts = {**NM.LOOKUP, **NM.LOOKUP_VERSION_DEPENDENT}[model]
            res = {'time': [0.0, 1.0], **{NM.state_of(k): [v + perturb] * 2 for k, v in expect.items() if NM.state_of(k) not in drop}}
            return {**base, 'check': {'equations': counts[0], 'variables': counts[1], **self_check}, 'ok': True, 'result': res}
        if model in NM.INNER or model in NM.INNER_VERSION_DEPENDENT:
            cols, counts = {**NM.INNER, **NM.INNER_VERSION_DEPENDENT}[model]
            tab = table(cols, 10000.0)
            return {**base, 'check': {'equations': counts[0], 'variables': counts[1], **self_check}, 'ok': True, 'result': {k: v for k, v in tab.items() if k not in drop}}
        if model in NM.BROKEN_VERSION_DEPENDENT:
            # final を止めない版: 結果が出る。final='redeclared' は置換が効いた値、'plain' は効かない値、'garbage' はどちらでもない値。None は結果なし
            col, tout, g, k = NM.BROKEN_VERSION_DEPENDENT[model][1]
            if final is None:
                return {**base, 'check': {'equations': None, 'variables': None, 'completed': False}, 'ok': False, 'result': None}
            kind = {'redeclared': (g, k), 'plain': (g, 1.0), 'garbage': (g, 3.0)}[final]
            return {**base, 'check': {'equations': 4, 'variables': 4, **self_check}, 'ok': True, 'result': table([(col, tout, *kind)], 10000.0)}
        if model in NM.ACCEPTED:
            return {**base, 'check': {'equations': 5, 'variables': 5, **self_check}, 'ok': True, 'result': {'time': [0.0, 1.0], NM.ACCEPTED[model][0]: [NM.ACCEPTED[model][1]] * 2}}
        if model in accept:
            return {**base, 'check': {'equations': 1, 'variables': 1, **self_check}, 'ok': True, 'result': {'time': [0.0, 1.0], 'y': [0.0, 0.0]}}
        return {**base, 'check': {'equations': None, 'variables': None, 'completed': False}, 'ok': False, 'result': None}

    return fake


class StrictChecks(unittest.TestCase):
    def run_all(self, fn, **kw):
        with mock.patch.object(dd, 'run_language_model', fake_runs(**kw)):
            return fn()

    def test_with_exact_results_the_strict_checks_pass_and_cover_every_model(self):
        checks = self.run_all(dd.names_live_all)
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(dd.require(checks, strict=True), (len(checks), 0))
        n = len(NM.LOOKUP) * 2 + sum(len(e) for e, c in NM.LOOKUP.values()) + len(NM.INNER) * 2 + sum(len(c) for c, n in NM.INNER.values()) + len(NM.BROKEN)
        self.assertEqual(len(checks), n)
        self.assertEqual((len(NM.LOOKUP), len(NM.INNER), len(NM.BROKEN), len(NM.BROKEN_VERSION_DEPENDENT)), (12, 5, 10, 1))

    def test_one_shifted_value_fails_and_says_what_the_quantity_the_record_and_the_tolerance_are(self):
        checks = self.run_all(dd.names_live_all, perturb=1e-6)
        bad = dd.failures(checks)
        self.assertTrue(bad)
        with self.assertRaises(AssertionError) as ctx:
            dd.require(checks, strict=True)
        self.assertIn('記録', str(ctx.exception))
        self.assertIn('許容', str(ctx.exception))
        self.assertEqual(dd.require(checks, strict=False)[1], len(bad))                   # STRICT でなければ落とさない

    def test_a_wrong_count_fails(self):
        real = fake_runs()

        def wrong(share, model, mods='', simulate=True, flags=''):
            r = real(share, model, mods, simulate, flags)
            if model == 'InnerLab.Nested':
                r['check']['equations'] = 7
            return r

        with mock.patch.object(dd, 'run_language_model', wrong):
            bad = dd.failures(dd.names_live_all())
        self.assertEqual([c.name for c in bad], ['InnerLab.Nested の式の数'])

    def test_a_broken_model_that_omc_accepts_fails_the_strict_check(self):
        bad = dd.failures(self.run_all(dd.names_live_all, accept=('BrokenAmbiguous.Use',)))
        self.assertEqual([c.name for c in bad], ['BrokenAmbiguous.Use は結果を出さない'])

    def test_the_version_dependent_forms_are_not_required_but_a_wrong_value_fails(self):
        checks = self.run_all(dd.names_live_version_dependent)
        self.assertEqual(dd.failures(checks), [])
        names = {*NM.LOOKUP_VERSION_DEPENDENT, *NM.INNER_VERSION_DEPENDENT, *NM.ACCEPTED, *NM.BROKEN_VERSION_DEPENDENT}
        none = self.run_all(dd.names_live_version_dependent, versions=tuple(names))           # 版で結果が出ない: 落とさない
        self.assertEqual(dd.failures(none), [])
        self.assertEqual(len(none), len(names))
        self.assertTrue(all('結果が出なかった' in c.name for c in none))
        shifted = self.run_all(dd.names_live_version_dependent, perturb=1e-6)                    # 結果が出て、値が違えば落ちる
        self.assertTrue(dd.failures(shifted))

    def test_a_final_redeclare_that_one_version_lets_through_is_not_required_to_fail(self):
        # CI の 1.27.2 は final replaceable の redeclare を止めず、検査の出力に診断が無く結果が出た（実行の警告はログに出ず不明）。仕様は禁じるが、止めるかは版で違う。必須にしない
        model = 'BrokenFinalRedeclare.Use'
        self.assertNotIn(model, NM.BROKEN)
        self.assertEqual(NM.BROKEN_VERSION_DEPENDENT[model][0], 'Redeclaration of final component')
        self.assertEqual(NM.BROKEN_ANY[model], 'Redeclaration of final component')
        self.assertEqual(len(NM.BROKEN_ANY), len(NM.BROKEN) + 1)
        self.assertEqual(dd.failures(self.run_all(dd.names_live_all, accept=(model,))), [])           # 結果が出ても STRICT は落ちない
        self.assertEqual(dd.failures(self.run_all(dd.names_live_all)), [])                             # 結果が出なくても落ちない
        for final in (None, 'redeclared', 'plain', 'garbage'):                                         # 結果なし・置換が効いた・効かない・どちらでもない: どれも落とさない
            checks = self.run_all(dd.names_live_version_dependent, final=final)
            self.assertEqual(dd.failures(checks), [], final)
            mine = [c for c in checks if c.name.startswith(model)]
            self.assertEqual(len(mine), 1, final)
        got = [c for c in self.run_all(dd.names_live_version_dependent, final='redeclared') if c.name.startswith(model)][0]
        self.assertAlmostEqual(got.now, NM.room_exact(NM.T_END, 10.0, NM.G, NM.K_INSULATED), delta=1e-7)       # 見えた値は記録に残る（落とさないが、次の run で読める）
        self.assertIn('redeclare が効けば', got.name)
        self.assertEqual(len(self.run_all(dd.names_live_all)) + len(self.run_all(dd.names_live_version_dependent, final=None)), 76)

    def test_a_missing_column_is_a_failed_check_with_the_columns_that_exist_and_not_an_exception(self):
        # CI の 1.27.2 は、定数だけに束縛した変数の列が csv に出ないことがあった（S258）。値は状態 I<変数> で読む。状態の列が無いときも KeyError にしない
        bad = dd.failures(self.run_all(dd.names_live_all, drop=('Iy',)))
        self.assertTrue(bad)
        self.assertTrue(all('の列が無い' in c.name and 'csv に在る列' in c.name for c in bad))
        bad = dd.failures(self.run_all(dd.names_live_all, drop=('roomA.T',)))
        self.assertEqual(len(bad), 2)                                                      # roomA.T は Nested と Redeclared の 2 つにある
        self.assertTrue(all('roomA.T の列が無い' in c.name for c in bad))
        # 版で変わる形も、結果が出たなら列は必須（S267: 1.27.2 の csv に Iy・部屋の温度・IkShown の列が在り、STRICT の値の照合も通った）。final の redeclare の room.T だけは、値が分からないので在れば見る
        bad = dd.failures(self.run_all(dd.names_live_version_dependent, drop=('Iy', 'zone.room.T', 'IkShown')))
        self.assertTrue(bad)
        self.assertTrue(all('の列が無い' in c.name for c in bad))
        self.assertEqual(dd.failures(self.run_all(dd.names_live_version_dependent, final='redeclared', drop=('nothing',))), [])

    def test_an_unexpected_exception_in_one_model_becomes_one_failed_check_and_the_other_models_still_run(self):
        real = fake_runs()

        def boom(share, model, mods='', simulate=True, flags=''):
            if model == 'NameLab.Examples.FromLocal':
                raise RuntimeError('boom')
            return real(share, model, mods, simulate, flags)

        with mock.patch.object(dd, 'run_language_model', boom):
            checks = dd.names_live_all()
        bad = dd.failures(checks)
        self.assertEqual(len(bad), 1)
        self.assertIn('FromLocal は例外で止まった', bad[0].name)
        self.assertGreater(len(checks), 60)

    def test_the_record_checks_pass_on_the_record_and_fail_on_a_changed_one(self):
        checks = dd.names_record_checks()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreater(len(checks), 60)
        real = dd.read_rows

        def changed(share, name):
            out = [dict(r) for r in real(share, name)]
            if name == 'lookup.csv':
                out[0]['value'] = '2'
            return out

        with mock.patch.object(dd, 'read_rows', changed):
            bad = dd.failures(dd.names_record_checks())
        self.assertEqual(len(bad), 1)
        self.assertIn('FromEnclosing', bad[0].name)


class NotebookSection(unittest.TestCase):
    text = (ROOT / 'src/marimo/dd_language_names.py').read_text(encoding='utf-8')

    def test_the_notebook_runs_the_checks_behind_the_button_or_strict(self):
        self.assertEqual(self.text.count('dd.names_live_all()'), 1)
        self.assertEqual(self.text.count('dd.names_live_version_dependent()'), 1)
        self.assertLess(self.text.index('mo.stop(not (run_omc.value or dd.STRICT))'), self.text.index('dd.names_live_all()'))

    def test_the_counts_in_the_prose_of_the_notebook_are_the_counts_of_the_tables(self):
        self.assertIn(f'名前の探索の {len(NM.LOOKUP)} 個、部屋の {len(NM.INNER)} 個、壊したモデル {len(NM.BROKEN_ANY)} 個', self.text)
        self.assertIn(f'結果が出ないことを要求するのは {len(NM.BROKEN)} 個', self.text)

    def test_the_lookup_rows_are_the_record_and_the_chart_is_the_exact_solution(self):
        rows_ = dd.names_lookup_rows()
        self.assertEqual(len(rows_), len(LOOKUP))
        self.assertIn(('Examples.FromLocal', 'y', 2.0), rows_)
        svg = dd.names_room_chart()
        self.assertIn('<svg', svg)
        self.assertIn('roomA (Tout 10 K)', svg)


if __name__ == '__main__':
    unittest.main()
