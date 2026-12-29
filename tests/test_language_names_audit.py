"""Modelica 言語と道具の資料の names の 2 ページ（L2-3・L2-4）の監査（S267）が確かめたことを守る。標準ライブラリだけ。omc・通信は使わない。

データは data/language-names-audit-2026-12/（手元の omc 1.28.0-dev.beta.2 の再実行の記録 omc_recheck.json・omc_probes.json、書き手の names.py を使わない計算 indep_numbers.py、
仕様の節との突き合わせ spec_checks.csv）と、CI の omc 1.27.2 の写し data/language-ci-1272/diag_run52470382787.csv（run 52470382787）。
書き手の tests/test_language_names.py が見ていなかったこと:

- 1: 数値を別の書き方で（探索の順の解釈器・expm1・全部の行）
- 2: 平坦化した式で、どの inner を読むか（annex.room は annex.site.Tout を読む）
- 3: 壊したモデルの段（load・check・sim）と、診断の位置（置換を書いた行でなく読む側の Room の行）
- 4: 仕様と合わなかった本文（宣言の修飾が残る条件、同名の import が止まる条件、each の語順）と、そのための手元の実験
- 5: 1.27.2 の写し（清潔さ、式と変数の数、鍵の語と位置、列、BrokenFinalRedeclare が止まらないこと）と run の台帳
- 6: ページの字数の上限 4000、出典の番号（[1222]・[1223]、読んだ節）、仕様との突き合わせの表
"""
import csv
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'tests'))
import names as NM  # noqa: E402  期待する式と変数の数・列の名前だけに使う（値の計算には使わない）
import test_deep_dive_shape as shape  # noqa: E402

AUD = ROOT / 'data/language-names-audit-2026-12'
MO = ROOT / 'src/Modelica/language-experiments/names'
P23 = ROOT / 'book/deep-dive/language/l2-3-name-lookup.md'
P24 = ROOT / 'book/deep-dive/language/l2-4-inner-outer.md'
T23, T24 = (p.read_text(encoding='utf-8') for p in (P23, P24))
RECHECK = json.loads((AUD / 'omc_recheck.json').read_text(encoding='utf-8'))['models']
PROBES = json.loads((AUD / 'omc_probes.json').read_text(encoding='utf-8'))
CI_CSV = ROOT / 'data/language-ci-1272/diag_run52470382787.csv'


def ci_blocks():
    """モデル -> 行（写しの 1 つ目のブロック）。"""
    out = {}
    with CI_CSV.open(newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            out.setdefault(r['model'], []).append(r['text'])
    return out


CI = ci_blocks()


def ci_columns(model):
    line = next(t for t in CI[model] if t.startswith('columns:'))
    return [c.strip() for c in line[len('columns:'):].split(',')]


def positions(text):
    """診断の行の位置（行:列-行:列）と、Error か Warning か。"""
    return sorted(set(re.findall(r'\.mo:(\d+:\d+-\d+:\d+):writable\] (Error|Warning):', text)))


def source_line(model_file, line):
    return (MO / f'{model_file}.mo').read_text(encoding='utf-8').splitlines()[line - 1]


def load_indep():
    spec = importlib.util.spec_from_file_location('indep_numbers', AUD / 'indep_numbers.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class IndependentNumbers(unittest.TestCase):
    def test_the_lookup_values_the_rooms_and_the_page_finals_agree_with_a_calculation_that_does_not_use_names_py(self):
        mod = load_indep()
        rows, problems = [], []
        mod.part_a(rows, problems)
        mod.part_b(rows, problems)
        mod.part_c(rows, problems)
        self.assertEqual(problems, [])
        self.assertEqual(sum(1 for r in rows if r[0] == 'lookup'), 17)                 # 14 のモデルの 17 変数（y・z・yp・yc）
        self.assertEqual(sum(1 for r in rows if r[0] == 'room'), 13)
        self.assertEqual(sum(1 for r in rows if r[0] == 'profile'), 3)

    def test_the_lookup_interpreter_gives_the_values_of_the_page_table_and_the_clash_and_the_import_cases(self):
        mod = load_indep()
        table = dict(re.findall(r'^\| (\w+) \| .+ \| (\d+) \| .+ \|$', T23, re.M))
        for model, want in mod.CASES.items():
            short = model.replace('NameLab.Examples.', '')
            if short in table:
                self.assertEqual(want['y'], int(table[short]), model)
        # 同名の import が 2 つあって読むと誤り、読まなければ誤りにならない（探索の解釈器の規則）
        with self.assertRaises(LookupError):
            mod.lookup('v', [mod.scope(uimports=[{'v': 1}, {'v': 2}])])
        self.assertEqual(mod.lookup('w', [mod.scope(uimports=[{'v': 1}, {'v': 2, 'w': 3}])]), 3)

    def test_the_largest_errors_on_the_page_are_the_largest_over_every_row_of_a_new_omc_run(self):
        rows = list(csv.reader((AUD / 'indep_numbers.csv').open(encoding='utf-8')))
        room = {(r[1], r[2]): float(r[5]) for r in rows if r[0] == 'room'}
        self.assertEqual(f"{room[('InnerLab.Nested', 'roomA.T')]:.1e}", '2.0e-09')
        self.assertEqual(f"{room[('InnerLab.Nested', 'annex.room.T')]:.1e}", '4.0e-09')
        self.assertIn('roomA が 2.0e-9 K、annex.room が 4.0e-9 K', T24)
        for model, cols in RECHECK.items():
            if model.startswith('InnerLab.') or model == 'NoInner.Use':
                self.assertEqual(cols['rows'], 102, model)                              # 101 の出力の点と、終わりの時刻の重複 1 行


class FlattenedInstances(unittest.TestCase):
    """instantiateModel の出力（omc_probes.json の flat）から、どの site.Tout が使われたか。"""

    def flat(self, model):
        return PROBES['flat'][model]

    def test_the_room_in_the_annex_reads_the_site_of_the_annex_and_the_room_in_the_building_reads_the_site_of_the_building(self):
        t = self.flat('InnerLab.Nested')
        self.assertIn('parameter Real site.Tout = 10.0', t)
        self.assertIn('parameter Real annex.site.Tout = 20.0', t)
        self.assertIn('roomA.wall.Tb = site.Tout;', t)
        self.assertIn('annex.room.wall.Tb = annex.site.Tout;', t)
        self.assertNotIn('annex.room.wall.Tb = site.Tout', t)
        self.assertIn('`annex.room` は、近い `Annex` の 20 K を読みました', T24)

    def test_inner_outer_without_a_modifier_makes_a_new_site_and_with_a_modifier_reads_the_outer_value(self):
        bare, off = self.flat('InnerLab.InnerOuterBare'), self.flat('InnerLab.InnerOuterOffset')
        self.assertIn('parameter Real zone.site.Tout = 0.0', bare)
        self.assertIn('zone.room.wall.Tb = zone.site.Tout;', bare)
        self.assertNotIn('zone.room.wall.Tb = site.Tout', bare)
        self.assertIn('parameter Real zone.site.Tout = site.Tout + 5.0', off)
        self.assertIn('parameter Real site.Tout = 10.0', off)

    def test_the_declaration_modifier_is_lost_and_the_constraining_one_stays_in_the_flat_equations(self):
        lost, kept = self.flat('InnerLab.DeclModifier'), self.flat('InnerLab.ConstrModifier')
        self.assertIn('parameter Real room.wall.G = 50.0', lost)
        self.assertIn('parameter Real room.wall.k = 0.5', lost)
        self.assertIn('parameter Real room.wall.G = 80.0', kept)
        self.assertIn('parameter Real room.wall.k = 0.5', kept)

    def test_each_wall_replaces_both_rooms_and_redeclared_replaces_only_the_second(self):
        each, red = self.flat('InnerLab.EachWall'), self.flat('InnerLab.Redeclared')
        self.assertEqual(each.count('.wall.k = 0.5'), 2)
        self.assertEqual(red.count('.wall.k = 0.5'), 1)
        self.assertIn('roomB.wall.k = 0.5', red)

    def test_no_inner_adds_a_site_with_the_default_value(self):
        t = self.flat('NoInner.Use')
        self.assertRegex(t, r'parameter Real site\.Tout = 0\.0')


class StagesAndPositions(unittest.TestCase):
    BROKEN = ('BrokenNotFound.Use', 'BrokenAmbiguous.Use', 'BrokenQualifiedClash.Use', 'BrokenEncapsulated.Sealed.Use', 'BrokenShadowed.Use', 'BrokenOuterMod.Use', 'BrokenInnerType.Use',
              'BrokenRedeclareType.Use', 'BrokenConstrainedAccess.Use', 'BrokenEachOrder.Use', 'BrokenFinalRedeclare.Use')

    def test_eleven_broken_models_stop_in_the_check_stage_and_the_syntax_error_in_the_load_stage(self):
        for m in self.BROKEN:
            e = RECHECK[m]
            self.assertFalse(e['has_result'], m)
            self.assertFalse(e['ok'], m)
            st = e['stages']
            self.assertIn('Error:', st['check'] + st['load'], m)
            if m == 'BrokenEachOrder.Use':
                self.assertIn('No viable alternative near token: redeclare', st['load'])         # 文法の誤りは、読み込みの段（package ごと読めない）
                self.assertIn('Failed to load package BrokenEachOrder', st['check'])
            else:
                self.assertEqual(st['load'].strip(), '', m)
                self.assertIn('Error:', st['check'], m)
                self.assertIn('Error:', st['sim'], m)                                          # 実行の段も同じ誤りを繰り返す

    def test_the_diagnostic_of_a_wrong_replacement_is_in_the_room_and_not_in_the_use(self):
        for model, src, needle in (('BrokenRedeclareType.Use', 'BrokenRedeclareType', 'wall.Q'), ('BrokenInnerType.Use', 'BrokenInnerType', 'site.Tout')):
            (line, _), = [(p.split(':')[0], k) for p, k in positions(RECHECK[model]['stages']['check'])]
            text = (MO / f'{src}.mo').read_text(encoding='utf-8').splitlines()
            self.assertIn(needle, text[int(line) - 1])
            room_start = next(i for i, l in enumerate(text, 1) if l.strip() == 'model Room')
            room_end = next(i for i, l in enumerate(text, 1) if l.strip() == 'end Room;')
            self.assertTrue(room_start < int(line) < room_end, f'{model}: line {line} is not inside Room ({room_start}-{room_end})')
        # 読む側が Use の行のものは、Use の行を指す
        (line, _), = [(p.split(':')[0], k) for p, k in positions(RECHECK['BrokenConstrainedAccess.Use']['stages']['check'])]
        self.assertIn('room.wall.k', source_line('BrokenConstrainedAccess', int(line)))
        (line, _), = [(p.split(':')[0], k) for p, k in positions(RECHECK['BrokenFinalRedeclare.Use']['stages']['check'])]
        self.assertIn('redeclare Insulated wall', source_line('BrokenFinalRedeclare', int(line)))
        self.assertIn('診断は、置換を書いた `Use` の行でなく、読む側の `Room` の行を指します', T24)

    def test_the_first_diagnostic_is_the_cause_in_every_model_that_has_two_or_more(self):
        for model, first, second in (('BrokenAmbiguous.Use', 'v found in several unqualified import statements.', 'Variable v not found in scope Use.'),
                                     ('BrokenQualifiedClash.Use', 'Qualified import name v already exists in this scope.', 'Variable v not found in scope Use.')):
            text = RECHECK[model]['stages']['check']
            self.assertLess(text.index(first), text.index(second), model)
            self.assertLess(positions(text)[0][0], positions(text)[1][0], model)          # 1 つ目は import の行、2 つ目は読んだ行
            self.assertIn('Notification: From here:', text)                               # 1 つ目の import を指す補足が、誤りの前にある
        eo = RECHECK['BrokenEachOrder.Use']['stages']
        self.assertIn('No viable alternative', eo['load'])                              # 原因は読み込みの段の 1 つ目。検査の段の 2 つの Error は、その結果（package が読めない）
        self.assertEqual(len(re.findall('Error:', eo['check'])), 2)
        every = [m for m in self.BROKEN if len(re.findall(r'Error:', RECHECK[m]['stages']['check'])) >= 2]
        self.assertEqual(sorted(every), ['BrokenAmbiguous.Use', 'BrokenEachOrder.Use', 'BrokenQualifiedClash.Use'])     # ページの「最初のエラーが原因」が当てはまる全部

    def test_no_inner_is_a_warning_in_the_check_and_the_simulation_and_a_result_comes_out(self):
        e = RECHECK['NoInner.Use']
        self.assertTrue(e['ok'] and e['has_result'])
        self.assertRegex(e['stages']['check'], r'Warning: An inner declaration for outer component site could not be found and was automatically generated\.')
        self.assertNotIn('Error:', e['stages']['check'] + e['stages']['sim'])
        self.assertEqual(e['last_row']['room.T'], 0.0)

    def test_the_accepted_forms_have_no_diagnostic_at_all(self):
        for m in ('ImportClash.Use', 'InnerLab.DeclModifier', 'InnerLab.ConstrModifier', 'InnerLab.InnerOuterBare', 'InnerLab.InnerOuterOffset', 'BrokenConstrainedAccess.UseInsulated'):
            self.assertEqual(''.join(RECHECK[m]['stages'].values()).strip(), '', m)


class ProbesOfTheAudit(unittest.TestCase):
    def last(self, cls, col):
        return PROBES[cls]['last_row'][col]

    def test_without_constrainedby_the_modifier_of_the_declaration_stays_after_a_redeclare(self):
        # 仕様 7.3.2: 制約の節が無いとき、宣言の修飾が以降の置換に引き継がれる。G = 80、k = 0.5 の壁の 10000 s の温度
        self.assertAlmostEqual(self.last('DeclNoConstr.Use', 'room.T'), 10 * (1 - 2.718281828459045 ** -4), delta=1e-7)
        decl = next(r for r in csv.DictReader((ROOT / 'data/language-names/inner.csv').open(encoding='utf-8')) if r['model'] == 'InnerLab.DeclModifier')
        self.assertGreater(self.last('DeclNoConstr.Use', 'room.T'), float(decl['final']) + 0.5)       # constrainedby を書いたときの 9.179 より大きい
        self.assertIn('`constrainedby` を書かないときは宣言の修飾がそうなると書きます [1172]', T24)
        self.assertIn('宣言の `replaceable Plain wall(G = 80) constrainedby Layer` の `G = 80` は', T24)
        self.assertIn('`constrainedby` を書いたときは、その修飾だけが残ります', T24)
        self.assertNotIn('`constrainedby` の修飾だけが残ります', T24)

    def test_reading_an_element_that_the_constraining_type_does_not_have_is_accepted_until_the_wall_is_replaced(self):
        self.assertEqual(self.last('ConstrAccessInside.UseDefault', 'room.kRead'), 0.5)
        self.assertTrue(PROBES['ConstrAccessInside.UseDefault']['has_result'])
        plain = PROBES['ConstrAccessInside.UsePlain']
        self.assertFalse(plain['has_result'])
        self.assertIn('Variable wall.k not found in scope Room.', plain['omc_output'])
        text = (AUD / 'probes/ConstrAccessInside.mo').read_text(encoding='utf-8')
        self.assertIn('replaceable Insulated wall constrainedby Layer;', text)
        self.assertIn('Real kRead = wall.k;', text)
        self.assertIn('制約の型に無い要素へのアクセスの規則（7.3.2 に', T24.split('## 出典')[1])

    def test_a_clash_of_imports_stops_only_when_the_name_is_read(self):
        self.assertTrue(PROBES['ImportsStar.StarUnused']['has_result'])
        self.assertTrue(PROBES['ImportsStar.QualifiedUnused']['has_result'])
        used = PROBES['ImportsStar.StarUsed']
        self.assertFalse(used['has_result'])
        self.assertIn('v found in several unqualified import statements.', used['omc_output'])
        self.assertIn('読んだときだけ止まります', T23)

    def test_each_is_not_needed_by_omc_and_the_grammar_order_is_redeclare_each_final(self):
        no_each, each_final, scalar = PROBES['EachForms.NoEach'], PROBES['EachForms.EachFinal'], PROBES['EachForms.ScalarFinal']
        for p in (no_each, each_final):
            self.assertTrue(p['has_result'])
            self.assertAlmostEqual(p['last_row']['rooms[1].T'], 9.17915001256947, delta=1e-9)
            self.assertAlmostEqual(p['last_row']['rooms[2].T'], 9.17915001256947, delta=1e-9)
        self.assertAlmostEqual(scalar['last_row']['room.T'], 9.17915001256947, delta=1e-9)
        wrong = PROBES['FinalEach.Use']
        self.assertFalse(wrong['has_result'])
        self.assertIn('No viable alternative near token: each', wrong['omc_output'])
        refs = (ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8')
        self.assertIn('redeclare [ each ] [ final ]', refs)
        self.assertIn('配列には `each` を付けます（付けなくても手元の版は 2 室とも替えました）', T24)


class CiRun1272(unittest.TestCase):
    """CI の omc 1.27.2（run 52470382787）の写し。"""

    def test_the_copy_is_clean_and_has_the_36_models_of_the_share(self):
        text = CI_CSV.read_text(encoding='utf-8')
        for bad in ('/home/', '/runner', 'runner@', 'noreply', '/Users/', '/var/lib/jenkins', 'clang ', 'MODELICAPATH /'):
            self.assertNotIn(bad, text, bad)
        self.assertEqual(len(CI), 36)
        want = {*(f'NameLab.Examples.{m}' for m in ('FromEnclosing', 'FromLocal', 'FromInherited', 'ImportQualified', 'ImportRenamed', 'ImportUnqualified', 'ImportMulti',
                                                    'QualifiedBeatsUnqualified', 'LocalBeatsUnqualified', 'ImportNotInherited', 'LeadingDot')),
                'NameLab.Sealed.WithImport', 'NameLab.Sealed.WithDot', 'ImportClash.Use', 'NoInner.Use', 'BrokenConstrainedAccess.UseInsulated', *StagesAndPositions.BROKEN,
                *(f'InnerLab.{m}' for m in ('Nested', 'InnerOuterBare', 'InnerOuterOffset', 'InnerStructural', 'SubtypeInner', 'Redeclared', 'DeclModifier', 'ConstrModifier', 'EachWall'))}
        self.assertEqual(set(CI), want)
        self.assertTrue(all(lines[0] == 'omc OpenModelica 1.27.2' for lines in CI.values()))

    def test_every_model_that_gave_a_result_has_the_counts_of_the_record_and_the_check_passed(self):
        counts = {**{k: v[1] for k, v in NM.LOOKUP.items()}, **{k: v[1] for k, v in NM.LOOKUP_VERSION_DEPENDENT.items()}, **{k: v[1] for k, v in NM.INNER.items()},
                  **{k: v[1] for k, v in NM.INNER_VERSION_DEPENDENT.items()}, 'BrokenConstrainedAccess.UseInsulated': (6, 6), 'BrokenFinalRedeclare.Use': (4, 4)}
        self.assertEqual(len(counts), 12 + 2 + 5 + 5 + 2)
        self.assertEqual(set(counts), set(CI) - set(StagesAndPositions.BROKEN) | {'BrokenFinalRedeclare.Use'})
        for model, (eq, var) in counts.items():
            self.assertIn(f'Class {model} has {eq} equation(s) and {var} variable(s).', CI[model], model)
            self.assertTrue(any(t.startswith(f'Check of {model} completed successfully') for t in CI[model]), model)

    def test_the_key_words_of_the_page_tables_are_in_the_1272_copy_with_the_same_positions_as_the_new_version(self):
        keys = {'BrokenNotFound.Use': ['Variable vv not found in scope Use.'],
                'BrokenAmbiguous.Use': ['v found in several unqualified import statements.', 'Variable v not found in scope Use.'],
                'BrokenQualifiedClash.Use': ['Qualified import name v already exists in this scope.', 'Variable v not found in scope Use.'],
                'BrokenEncapsulated.Sealed.Use': ['Variable v not found in scope Use.'], 'BrokenShadowed.Use': ['Variable Lib1.v not found in scope Use.'],
                'BrokenOuterMod.Use': ["Modifier '(Tout = 5)' found on outer element site."], 'BrokenInnerType.Use': ['Variable site.Tout not found in scope Room.'],
                'BrokenRedeclareType.Use': ['Variable wall.Q not found in scope Room.'], 'BrokenConstrainedAccess.Use': ['Variable room.wall.k not found in scope Use.'],
                'BrokenEachOrder.Use': ['No viable alternative near token: redeclare'],
                'NoInner.Use': ['An inner declaration for outer component site could not be found and was automatically generated.']}
        self.assertEqual(len(keys), 11)
        for model, phrases in keys.items():
            joined = '\n'.join(CI[model])
            for ph in phrases:
                self.assertIn(ph, joined, model)
                self.assertIn(ph, T23 + T24, model)                                              # ページの表・本文にある文と同じ
            old = RECHECK[model]['stages']
            self.assertEqual(positions(joined), positions(old['load'] + old['check']), model)     # 行・列の位置も、手元の版と同じ

    def test_the_final_redeclare_was_not_stopped_the_check_was_clean_and_a_result_came_out(self):
        lines = CI['BrokenFinalRedeclare.Use']
        joined = '\n'.join(lines)
        self.assertNotIn('Redeclaration of final component', joined)
        self.assertNotIn('Error', joined)
        self.assertNotIn('Warning', joined)
        self.assertEqual(ci_columns('BrokenFinalRedeclare.Use'), ['time', 'room.T', 'der(room.T)', 'room.wall.Q', 'room.wall.Ta'])        # 結果が出た（値は写しに無い）
        self.assertIn('`BrokenFinalRedeclare` は止まらず、検査に診断が無く、置換が効いた結果が出ました', T24)
        src = T24.split('## 出典')[1]
        self.assertIn('LANG-DIAG|BrokenFinalRedeclare.Use|room.T last: 9.17915001, redeclare took effect: 9.17915001, redeclare ignored: 9.93262053', src)      # 1.27.2 の値（run 52490696887。この行を出す print は S267 が足したので、1 つ前の run 52487171643 のログには無い。S272）
        self.assertIn('`final` を無視して置換が効いた', src)
        self.assertNotIn('値を照合していない', src)
        self.assertNotIn('次の run のログの', src)
        self.assertAlmostEqual(NM.room_exact(NM.T_END, 10.0, NM.G, NM.K_INSULATED), 9.17915001, places=6)       # 置換が効いた値は Insulated の厳密解
        for text in (T23, T24):
            self.assertIn('run 52470382787', text.split('## 出典')[1])

    def test_the_required_columns_of_the_strict_checks_are_in_the_1272_csv(self):
        for model, (expect, _) in {**NM.LOOKUP, **NM.LOOKUP_VERSION_DEPENDENT}.items():
            cols = ci_columns(model)
            for var in expect:
                self.assertIn(NM.state_of(var), cols, model)       # 状態の積分（値の読み方）
                self.assertIn(var, cols, model)                    # このモデルでは y・z・yp・yc の列も在った
        for model, (cols_expected, _) in {**NM.INNER, **NM.INNER_VERSION_DEPENDENT}.items():
            cols = ci_columns(model)
            for col, *_ in cols_expected:
                self.assertIn(col, cols, model)
        self.assertIn(NM.ACCEPTED['BrokenConstrainedAccess.UseInsulated'][0], ci_columns('BrokenConstrainedAccess.UseInsulated'))
        self.assertIn('room.T', ci_columns('BrokenFinalRedeclare.Use'))

    def test_the_run_is_in_the_ledger_with_15_jobs_that_succeeded_and_the_sha_of_the_merge(self):
        runs = list(csv.DictReader((ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv').open(encoding='utf-8')))
        run = next(r for r in runs if r['run'] == '52470382787')
        self.assertEqual((run['conclusion'], run['jobs'], run['jobs_not_success'], run['branch'], run['sha'], run['event']), ('success', '15', '', 'main', 'a26de6c', 'push'))
        jobs = [r for r in csv.DictReader((ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv').open(encoding='utf-8')) if r['run'] == '52470382787']
        self.assertEqual(len(jobs), 15)
        self.assertTrue(all(j['conclusion'] == 'success' for j in jobs))
        self.assertIn('openmodelica', {j['job'] for j in jobs})
        self.assertEqual([r['run'] for r in runs], sorted((r['run'] for r in runs), key=int))          # run の番号の昇順

    def test_the_provenance_has_a_section_for_the_run(self):
        prov = (ROOT / 'data/language-ci-1272/provenance.md').read_text(encoding='utf-8')
        self.assertIn('## run 52470382787', prov)
        section = prov.split('## run 52470382787')[1]
        for needle in ('diag_run52470382787.csv', 'a26de6c', 'openmodelica', '36 モデル', 'extract_ci_1272.py'):
            self.assertIn(needle, section)


class Notebook(unittest.TestCase):
    SRC = (ROOT / 'src/marimo/_dd_language.py').read_text(encoding='utf-8')

    def test_the_value_of_the_final_redeclare_is_printed_for_the_next_run(self):
        self.assertIn("print(f'LANG-DIAG|BrokenFinalRedeclare.Use|room.T last: {last[col]:.9g}, redeclare took effect: {effect:.9g}, redeclare ignored: {plain:.9g}')", self.SRC)

    def test_the_version_dependent_forms_need_their_columns_when_a_result_comes_out(self):
        section = self.SRC.split('def names_live_version_dependent')[1].split('def names_all')[0]
        self.assertEqual(section.count('optional=True'), 1)                  # 残るのは final の redeclare（値が分からない）だけ
        self.assertIn('last_values(run, [col], out, optional=True)', section.split('def final_redeclare')[1])


class PagesAndLedger(unittest.TestCase):
    def test_the_prose_is_at_most_4000_characters(self):
        for name, text in (('L2-3', T23), ('L2-4', T24)):
            self.assertLessEqual(shape.prose_chars(text), 4000, name)

    def test_the_new_sources_are_in_the_ledger_and_the_references_and_the_three_chapters_were_read_in_the_original(self):
        ledger = {s['id']: s for s in json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))['sources']}
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        for n, key in ((1170, 'scoping'), (1171, 'packages'), (1172, 'inheritance'), (1222, 'interface-or-type'), (1223, 'concrete-syntax')):
            self.assertIn(key, ledger[n]['url'])
            self.assertEqual(ledger[n]['read_level'], 'partial', n)
            self.assertTrue(any('S267' in c['how'] and 'curl -sL' in c['how'] for c in ledger[n]['checks']), n)
            self.assertIn(f'[{n}] ', refs)
        self.assertEqual(sorted(int(x) for x in set(re.findall(r'(?<![\]\w])\[(\d+)\](?!\()', T24.split('## 出典')[0]))), [1170, 1172, 1222, 1223])
        self.assertTrue(set(range(1222, 1224)) <= set(ledger))

    def test_the_spec_table_covers_every_claim_with_a_cited_source_and_the_anchors_are_on_the_lines(self):
        pages = {'L2-3': T23, 'L2-4': T24}
        rows = list(csv.DictReader((AUD / 'spec_checks.csv').open(encoding='utf-8')))
        self.assertEqual(len(rows), 26)
        verdicts = {'合う': 0, '一部合う': 0, '合わない': 0, '節が見つからない': 0}
        for r in rows:
            verdicts[r['verdict']] += 1                                                       # 知らない判定は KeyError で落ちる
            self.assertIn(r['anchor'], pages[r['page']].splitlines()[int(r['line']) - 1], f"{r['page']}:{r['line']}")
            for n in r['source'].split():
                self.assertIn(int(n), (1170, 1171, 1172, 1222, 1223))
        self.assertEqual(verdicts, {'合う': 20, '一部合う': 5, '合わない': 0, '節が見つからない': 1})

    def test_the_glossary_and_the_answer_say_when_the_declaration_modifier_stays(self):
        glossary = (ROOT / 'book/glossary.md').read_text(encoding='utf-8')
        self.assertIn('06 章は拘束型と呼ぶ。`constrainedby` の修飾は替えたあとも残り、`constrainedby` を書かないときは宣言の修飾が残る', glossary)
        ex = (ROOT / 'book/deep-dive/language/exercises/names.md').read_text(encoding='utf-8')
        self.assertIn('`constrainedby` を書かなければ、宣言の修飾が残ります', ex)

    def test_the_decl_vs_qualified_import_order_is_shown_by_import_clash_and_the_page_says_so(self):
        self.assertIn('これは最後の 2 行と `ImportClash` が示します', T23)
        self.assertNotIn('import とローカルの同名の規則は、読んだ範囲に見つかっていません【未確認】', T23)
        self.assertIn('5.3.1 と 13.2.2 にありません', T23)


if __name__ == '__main__':
    unittest.main()
