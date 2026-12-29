"""Modelica 言語と道具の掘り下げ資料 diag の 2 ページ（L1-5・L2-8）の、書き手とは独立の監査の試験（S262）。

標準ライブラリだけ、通信しない、omc を呼ばない。記録 data/language-diag-audit-2026-12/ は、監査役が手元の omc 1.28.0-dev.beta.2 で動かした結果（omc_recheck.json・
omc_probes.json・flatten_omc_1.28.txt）と、diag.py を使わずに書いた計算（indep_numbers.py の厳密解、indep_matching.py の平坦化した式からの総当たりの最大マッチング）、
CI の omc 1.27.2（run 52452157985）の診断の文面の写し（data/language-ci-1272/diag_run52452157985.csv）。

書き手の試験（test_language_diag.py）が見ていなかった点:

- 厳密解を書き手の diag.py でなく別の書き方で。assert の最後の行が、出力の間隔を変えても「5 に達した時刻を間隔で切り下げた格子点」になること
- 対応表を .mo でなく平坦化した式（instantiateModel）から作り、総当たりで数え直した最大マッチングと候補の集合
- 「現れる式がいちばん少なく der を持たない変数を疑う」手順の反例（SingFew）
- 診断の位置が指すもの（式か、名指しした変数の宣言か）、Warning: だけなら結果は出る・Error: と並ぶ Warning: は別
- 検査の文が版で違うこと（1.28.0-dev は Error の行を足す）、BrokenAssert の文が LANG-DIAG に出ない仕組み、ConnDoubleFix の診断が 2 つの版で同じこと
- つなぎ忘れで「足りない」と言われる形（flow の無いコネクタ）
- STRICT が必須にする列が 1.27.2 の csv に在ること（無ければ main の CI が赤くなる）
"""
import csv
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'data/language-diag-audit-2026-12'))
import _dd_language as dd  # noqa: E402
import diag as DG  # noqa: E402
import indep_matching as IM  # noqa: E402
import test_deep_dive_shape as shape  # noqa: E402

AUDIT = ROOT / 'data/language-diag-audit-2026-12'
CI = ROOT / 'data/language-ci-1272/diag_run52452157985.csv'
REC = ROOT / 'data/language-diag'
MO = ROOT / 'src/Modelica/language-experiments/diag'
PAGES = ROOT / 'book/deep-dive/language'
RUN = '52452157985'
EARLIER_RUN = '52433045849'
IMBALANCED = ('Grow3', 'ReduceFull', 'ReduceHalf', 'ReduceMin', 'SingFew', 'SingMany')


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


T15 = (PAGES / 'l1-5-read-diagnostics.md').read_text(encoding='utf-8')
T28 = (PAGES / 'l2-8-singular-systems.md').read_text(encoding='utf-8')
EX = (PAGES / 'exercises/diag.md').read_text(encoding='utf-8')
RECHECK = json.loads((AUDIT / 'omc_recheck.json').read_text(encoding='utf-8'))
PROBES = json.loads((AUDIT / 'omc_probes.json').read_text(encoding='utf-8'))
DIAG_JSON = json.loads((REC / 'diag.json').read_text(encoding='utf-8'))
COUNTS = {r['model']: r for r in read_csv(REC / 'counts.csv')}
INDEP = {r['quantity']: float(r['value']) for r in read_csv(AUDIT / 'indep_numbers.csv')}
BLOCKS = {}
for _r in read_csv(CI):
    BLOCKS.setdefault(_r['model'], []).append(_r['text'])


def ci_text(model):
    return '\n'.join(BLOCKS[model])


def ci_columns(model):
    for line in BLOCKS[model]:
        if line.startswith('columns: '):
            return [c.strip() for c in line[len('columns: '):].split(', ')]
    return None


def exact_room(t, t0=0.0):
    """T(t) with the expm1 form: Tinf = Q / G = 10, tau = C / G = 4000 (written in this test, not taken from diag.py)."""
    return t0 * math.exp(-t / 4000.0) + 10.0 * -math.expm1(-t / 4000.0)


class IndependentNumbers(unittest.TestCase):
    def test_the_exact_room_solution_matches_the_rows_of_omc_and_the_records(self):
        g1 = RECHECK['models']['Grow1']
        err = max(abs(v - exact_room(t)) for t, v in zip(g1['time'], g1['T']))
        self.assertLess(err, 1e-7)                       # 1000 x Tolerance (the page's allowance)
        self.assertAlmostEqual(err, INDEP['Grow1 max |omc - exact| over all rows'], places=15)
        rec = {r['name']: float(r['value']) for r in read_csv(REC / 'exact.csv')}
        self.assertAlmostEqual(err, rec['Grow1 max_error_vs_exact_all_rows'], places=12)
        ws = RECHECK['models']['WarnStart']
        self.assertEqual(ws['T'][0], 3.0)
        self.assertAlmostEqual(max(abs(v - exact_room(t, 3.0)) for t, v in zip(ws['time'], ws['T'])), rec['WarnStart max_error_vs_exact_T0_3_all_rows'], places=12)
        # the start value is really used: the answer for T0 = 0 is 3 away
        self.assertGreater(max(abs(v - exact_room(t, 0.0)) for t, v in zip(ws['time'], ws['T'])), 2.9)

    def test_the_time_to_reach_5_and_the_last_row_of_the_assertion_model(self):
        t5 = 4000.0 * math.log(2)
        self.assertAlmostEqual(t5, 2772.5887222, places=6)
        self.assertIn('2772.6', T15)
        ba = RECHECK['models']['BrokenAssert']
        self.assertEqual((ba['rows'], ba['time'][-1]), (14, 2600.0))
        self.assertLess(ba['T'][-1], 5.0)
        self.assertGreater(exact_room(2800.0), 5.0)      # the next output is past 5: the assertion fails there
        self.assertIn('結果の最後の行は 2600 s（14 行）', T15)

    def test_the_last_row_is_the_grid_point_below_the_crossing_for_other_intervals_too(self):
        # the page's reading (the exercise uses 200 s only): the assertion is evaluated at the output points, so the run stops at the first one past 5
        t5 = 4000.0 * math.log(2)
        for interval, r in PROBES['assert_interval'].items():
            i = float(interval)
            self.assertEqual(r['last_time'], math.floor(t5 / i) * i, interval)
            self.assertEqual(r['message_time'], (math.floor(t5 / i) + 1) * i, interval)
        self.assertEqual(sorted(PROBES['assert_interval']), sorted(['50', '100', '200', '500', '1000', '2500']))
        self.assertIn('診断の 2800 s は 5 に達した後の最初の出力の時刻です', T15)

    def test_the_two_room_steady_state_and_the_wall_flows(self):
        for k, want in (('QA', 400.0), ('QB', 500.0), ('TA', 20.0), ('TB', 20.0)):
            self.assertEqual(INDEP[f'SingFixed {k}'], want)
            self.assertEqual(RECHECK['models']['SingFixed']['last_row'][k], want)
        co = RECHECK['models']['ConnOk']['last_row']
        self.assertEqual((co['wall.a.Q'], co['wall.b.Q'], co['left.p.Q'], co['right.p.Q']), (800.0, -800.0, -800.0, 800.0))
        cf = RECHECK['models']['ConnForgot']['last_row']
        self.assertEqual([cf[k] for k in ('wall.a.Q', 'wall.b.Q', 'left.p.Q', 'right.p.Q')], [0.0] * 4)
        self.assertEqual((cf['wall.b.T'], cf['right.p.T']), (20.0, 0.0))
        for s in ('QA = 400', 'QB = 500', '800 W', '熱流がすべて 0、壁の外側の温度は 20'):
            self.assertTrue(s in T28 or s.replace(' = ', ' ') in T28, s)


class FlattenedMatching(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flat = IM.flattened()
        cls.rows = {}
        for m in IM.MODELS:
            unknowns, params, eqs = IM.parse(cls.flat[m])
            names, inc = IM.incidence(unknowns, eqs, 'A')
            size, found = IM.all_maximum_matchings(inc)
            free_u = sorted({u for u in names if any(u not in taken for taken, _ in found)})
            free_e = sorted({i + 1 for _, fe in found for i in fe})
            cls.rows[m] = {'eqs': eqs, 'names': names, 'inc': inc, 'size': size, 'free_u': free_u, 'free_e': free_e}

    def test_counts_and_matching_sizes_of_the_flattened_models_are_the_recorded_ones(self):
        for m, r in self.rows.items():
            c = COUNTS[m]
            self.assertEqual((len(r['eqs']), len(r['names']), r['size']), (int(c['equations']), int(c['variables']), int(c['matching'])), m)

    def test_the_writers_candidates_agree_with_the_exhaustive_search_on_the_flattened_models(self):
        for m in ('Grow3', 'ReduceFull', 'ReduceHalf', 'ReduceMin', 'ReduceCut', 'SingFixed', 'SingFew', 'SingMany', 'SingSquare'):
            s = DG.structure(m)
            self.assertEqual(sorted(s['free_unknowns']), self.rows[m]['free_u'], m)
            self.assertEqual(len(s['surplus_equations']), len(self.rows[m]['free_e']), m)
        for m in ('ConnOk', 'ConnForgot', 'ConnDoubleFix'):            # the writer's connect equations are written by hand: the sizes must agree
            s = DG.structure(m)
            self.assertEqual((s['equations'], s['unknowns'], s['matching']), (len(self.rows[m]['eqs']), len(self.rows[m]['names']), self.rows[m]['size']), m)
            self.assertEqual((len(s['free_unknowns']), len(s['surplus_equations'])), (len(self.rows[m]['free_u']), len(self.rows[m]['free_e'])), m)

    def test_the_candidates_of_the_page_sentences(self):
        self.assertEqual(self.rows['Grow3']['free_u'], ['TA', 'TB', 'TW'])          # 「候補は {TA, TB, TW}」
        self.assertIn('`TA`・`TB`・`TW` のどれでもありえます', T15)
        self.assertEqual(self.rows['SingMany']['free_e'], [3, 4, 5])                 # 「E3・E4・E5 のどれでもありえます」
        self.assertIn('E3・E4・E5 のどれでもありえます', T28)
        self.assertEqual((self.rows['SingSquare']['size'], self.rows['SingSquare']['free_u'], self.rows['SingSquare']['free_e']), (3, ['QB'], [2, 3, 4]))
        self.assertEqual(self.rows['ConnDoubleFix']['size'], 9)                       # 「10 本中 9 本」
        self.assertIn('10 本中 9 本', T28)
        self.assertEqual(self.rows['ConnDoubleFix']['free_u'], ['right.p.Q', 'right2.p.Q'])
        self.assertEqual(len(self.rows['ConnDoubleFix']['free_e']), 4)              # the 4 temperature equations: 2 potential equations + 2 fixed temperatures

    def test_the_surplus_of_conn_double_fix_is_on_the_temperature_side(self):
        eqs = self.rows['ConnDoubleFix']['eqs']
        for i in self.rows['ConnDoubleFix']['free_e']:
            self.assertNotRegex(eqs[i - 1], r'\.Q')
        flows = [e for e in eqs if re.search(r'\.Q', e) and '+' in e and 'wall.G' not in e]
        self.assertEqual(sum(1 for e in flows if 'right2.p.Q' in e and 'right.p.Q' in e), 1)    # one sum for the two sources: 3 flows, 1 sum

    def test_a_connection_set_of_three_members_gives_two_potential_equations_and_one_sum(self):
        eqs = self.rows['ConnDoubleFix']['eqs']
        potential = [e for e in eqs if re.fullmatch(r'wall\.b\.T = right2?\.p\.T', e)]
        self.assertEqual(len(potential), 2)
        self.assertEqual(sum(1 for e in eqs if e.startswith('right2.p.Q + ')), 1)
        self.assertIn('3 つの端の集合から等式が 2 本できます', T28)

    def test_the_fewest_appearances_rule_fails_on_sing_few(self):
        def pick(m):
            r = self.rows[m]
            text = self.flat[m].split('\nequation\n', 1)[1]
            count = {u: sum(1 for row in r['inc'] if u in row) for u in r['names']}
            low = min(count.values())
            tied = [u for u, n in count.items() if n == low]
            return sorted(u for u in tied if f'der({u})' not in text)
        for m in ('Grow3', 'ReduceFull', 'ReduceHalf', 'ReduceMin'):
            self.assertEqual(pick(m), ['TB'], m)
        self.assertEqual(pick('SingFew'), ['QA', 'QB'])                 # not TB, which appears in 2 equations
        self.assertEqual(self.rows['SingFew']['free_u'], ['QA', 'QB', 'TB'])
        self.assertIn('L2-8 の `SingFew` は当てはまりません', T15)
        self.assertIn('`SingFew` の候補は `QA`・`QB`・`TB` の 3 つ', T28)
        # omc names TB for SingFew in both versions
        self.assertIn('Variable TB does not have any remaining equation', DIAG_JSON['SingFew']['diag'])
        self.assertIn('Variable TB does not have any remaining equation', ci_text('SingFew'))

    def test_adding_an_equation_for_a_candidate_translates_but_only_tb_gives_a_run(self):
        g = PROBES['grow3_plus']
        self.assertTrue(g['TB']['builds_and_runs'])
        for k in ('TA', 'TW'):
            self.assertFalse(g[k]['builds_and_runs'])
            self.assertFalse(g[k]['failed_to_build'])            # it is translated (structurally possible) and stops in the initialization
            self.assertTrue(any('Error in initialization' in e for e in g[k]['errors']))


class DiagnosticsAndVersions(unittest.TestCase):
    def test_the_position_of_a_diagnostic_is_an_expression_or_the_declaration_of_the_named_variable(self):
        def line_of(model, text):
            m = re.search(rf'{model}\.mo:(\d+):(\d+)-(\d+):(\d+):writable\]', text)
            return (MO / f'{model}.mo').read_text(encoding='utf-8').splitlines()[int(m.group(1)) - 1].strip() if m else None
        self.assertTrue(line_of('Grow3', DIAG_JSON['Grow3']['diag']).startswith('Real TW('))
        self.assertTrue(line_of('ReduceFull', DIAG_JSON['ReduceFull']['diag']).startswith('Real QA '))
        self.assertTrue(line_of('SingFew', DIAG_JSON['SingFew']['diag']).startswith('Real TB '))
        self.assertTrue(line_of('WarnStart', DIAG_JSON['WarnStart']['diag']).startswith('parameter Real G('))
        self.assertTrue(line_of('BrokenName', DIAG_JSON['BrokenName']['diag']).startswith('C * der(T)'))       # an expression
        self.assertEqual(line_of('SingMany', DIAG_JSON['SingMany']['diag']), 'TA = TB;')
        self.assertIn('位置は誤りを含む式か、名指しした変数の宣言の範囲', T15)
        self.assertNotIn('位置は誤りを含む式の範囲で', T15)

    def test_a_warning_line_next_to_an_error_gives_no_result_and_a_warning_alone_does(self):
        for m in ('Grow3', 'ReduceFull', 'SingFew', 'SingMany'):
            sim = RECHECK['models'][m]['stages']['sim']
            self.assertIn('Error:', sim)
            self.assertIn('Warning:', sim)
            self.assertFalse(RECHECK['models'][m]['has_result'], m)
        ws = RECHECK['models']['WarnStart']
        self.assertIn('Warning:', ws['stages']['sim'])
        self.assertNotIn('Error:', ws['stages']['sim'] + ws['check_text'])
        self.assertTrue(ws['has_result'])
        self.assertIn('`Warning:` だけなら結果は出ます（`Grow3` は `Error:` も並びます）', T15)

    def test_the_stage_of_every_model_is_the_one_the_pages_say(self):
        st = {m: {k: bool(v) for k, v in e['stages'].items()} for m, e in RECHECK['models'].items()}
        self.assertTrue(st['BrokenSyntax']['load'] and st['BrokenSyntax']['check'])                 # the second Error follows from the first
        for m in ('BrokenName', 'BrokenType'):
            self.assertTrue(st[m]['check'] and not st[m]['load'], m)
            self.assertIsNone(RECHECK['models'][m]['check']['equations'])                           # no count is read
        for m in IMBALANCED + ('SingSquare', 'ConnDoubleFix'):
            self.assertTrue(st[m]['sim'] and not st[m]['load'] and not st[m]['check'], m)
            self.assertIsNotNone(RECHECK['models'][m]['check']['equations'], m)
        for m in ('ConnForgot', 'Grow1', 'Grow2', 'ReduceCut', 'SingFixed', 'ConnOk'):
            self.assertFalse(any(st[m].values()), m)                                                # no diagnostic at all
        self.assertTrue(st['WarnStart']['sim'] and not st['WarnStart']['check'])
        self.assertFalse(any(st['BrokenAssert'].values()))                                          # the assertion is in the messages of simulate, not in a stage
        self.assertIn('The following assertion has been violated at time 2800.000000', RECHECK['models']['BrokenAssert']['sim_messages'])

    def test_the_check_of_the_new_version_adds_an_error_line_and_1_27_2_does_not(self):
        for m in IMBALANCED:
            new = RECHECK['models'][m]['check_text']
            self.assertRegex(new, r'Error: The model has 1 equation\(s\) too (few|many)\.', m)
            old = ci_text(m)
            self.assertIn('Check of ' + m + ' completed successfully.', old)
            self.assertRegex(old, rf'Class {m} has \d+ equation\(s\) and \d+ variable\(s\)\.', m)
            self.assertNotIn('equation(s) too', old)
            self.assertRegex(old, r'Error: Too (few|many) equations', m)                          # reported in the simulate stage
        self.assertIn('検査の `Error:` の行は版で違います', T15)
        self.assertIn('| 式の数が合わない 6 モデル', T15)

    def test_every_key_of_the_page_tables_is_in_the_1_27_2_copy_except_the_assertion(self):
        keys = {'BrokenSyntax': ('Parse error: Equations can not contain assignments', 'Class BrokenSyntax not found in scope <top>.'),
                'BrokenName': ('Variable Tou not found in scope BrokenName.',), 'BrokenType': ('Type mismatch in binding rooms = 2.5, expected subtype of Integer',),
                'ReduceFull': ('Too few equations, under-determined system.',), 'Grow3': ('Variable TW does not have any remaining equation to be solved in.',),
                'WarnStart': ('Warning: The initial conditions are not fully specified.', 'Parameter G has no value'), 'SingFew': ('Too few equations, under-determined system.',),
                'SingMany': ('Too many equations, over-determined system.',), 'SingSquare': ('Found equation without time-dependent variables: Tset = Tset', 'System is structurally singular'),
                'ConnDoubleFix': ('Found equation without time-dependent variables: right2.T0 = right.T0',)}
        for m, ks in keys.items():
            for k in ks:
                self.assertIn(k, ci_text(m), (m, k))
        self.assertNotIn('The following assertion has been violated', ci_text('BrokenAssert'))
        self.assertIn('`assert` を除く壊したモデルの鍵の語は、手元の版と同じでした', T15)

    def test_the_assertion_text_is_not_in_the_log_even_for_the_new_version(self):
        # `say` prints check_text + diag; for a model with a result it does not print the messages of simulate, where the assertion is.  So the absence in the 1.27.2 log says nothing.
        ba = RECHECK['models']['BrokenAssert']
        self.assertEqual(ba['stages']['sim'], '')
        self.assertNotIn('assertion', ba['check_text'])
        src = (ROOT / 'src/marimo/_dd_language.py').read_text(encoding='utf-8')
        self.assertIn("if run.get('simulate') and run.get('result') is None:", src)
        self.assertIn('rows: {len(res[', src)                          # the diag section now prints the number of rows of the assertion run
        self.assertIn('出したかは分からない', T15)

    def test_conn_double_fix_has_the_same_diagnostic_in_both_versions_and_no_structurally_singular(self):
        new = RECHECK['models']['ConnDoubleFix']['stages']['sim']
        old = ci_text('ConnDoubleFix')
        for s in ('Found equation without time-dependent variables: right2.T0 = right.T0', 'Found empty set of continuous equations'):
            self.assertIn(s, new)
            self.assertIn(s, old)
        self.assertNotIn('structurally singular', new + old)
        self.assertIn('structurally singular', RECHECK['models']['SingSquare']['stages']['sim'])
        self.assertIn('structurally singular', ci_text('SingSquare'))
        same = PROBES['ConnDoubleFixSame']                           # the same temperature on both sources: the same diagnostic (the defect is structural)
        self.assertIn('Found equation without time-dependent variables: right2.T0 = right.T0', same)
        self.assertIn('温度源を同じ 0 度にしても同じ診断で止まりました', T28)
        self.assertIn('診断に `structurally singular` の語は出ません', T28)

    def test_a_connector_without_flow_can_be_forgotten_to_a_too_few_message(self):
        ok, forgot = PROBES['FlowlessOk'], PROBES['FlowlessForgot']
        self.assertIn('The model is globally balanced with 3 equation(s) and variable(s).', ok.replace('"', ''))
        self.assertIn('The simulation finished successfully', ok)
        self.assertIn('The model has 2 equation(s) and 3 variables(s).', forgot)
        self.assertIn('Too few equations, under-determined system', forgot)
        for text in (ok, forgot):
            self.assertIn('Connector p is not balanced: The number of potential variables (1) is not equal to the number of flow variables (0)', text)
        # the connectors of the models of the page are balanced: one potential, one flow
        for m in ('ConnOk', 'ConnForgot', 'ConnDoubleFix'):
            self.assertRegex((MO / f'{m}.mo').read_text(encoding='utf-8'), r'Real T "[^"]*";\s+flow Real Q')
        self.assertIn('flow` の無いコネクタ（仕様の違反で、omc は `Connector p is not balanced` と警告します）なら作れ', T28)
        self.assertIn('9.3.1）を守るかぎり、つなぎ忘れで「足りない」と言われる形は、作れませんでした', T28)

    def test_the_exercise_system_is_square_but_singular_in_omc_too(self):
        out = PROBES['ExerciseL281']
        self.assertIn('The model is globally balanced with 3 equation(s) and variable(s).', out.replace('"', ''))
        self.assertIn('System is structurally singular', out)
        self.assertIn('Found equation without time-dependent variables: T2 = 20.0', out)
        self.assertIn('翻訳で `structurally singular` と言いました', EX)


class CiCopy(unittest.TestCase):
    def test_the_copy_has_the_19_models_and_is_clean(self):
        self.assertEqual(sorted(BLOCKS), sorted(COUNTS))
        self.assertEqual(len(BLOCKS), 19)
        text = CI.read_text(encoding='utf-8')
        for bad in ('/home/', '/runner', 'runner@', '@users.noreply', '/Users/', '/var/lib/jenkins', 'jenkins', 'clang '):
            self.assertNotIn(bad, text, bad)
        self.assertNotIn('Error -', text)
        for m, lines in BLOCKS.items():
            self.assertEqual(lines[0], 'omc OpenModelica 1.27.2', m)
        self.assertTrue(all(len(r['text']) <= 324 for r in read_csv(CI)))
        prov = (ROOT / 'data/language-ci-1272/provenance.md').read_text(encoding='utf-8')
        self.assertIn(RUN, prov)

    def test_the_counts_of_every_counted_model_are_the_recorded_ones(self):
        for m, c in COUNTS.items():
            if c['equations'] == '':
                continue
            mm = re.search(r'Class \S+ has (\d+) equation\(s\) and (\d+) variable\(s\)', ci_text(m))
            self.assertEqual((int(mm.group(1)), int(mm.group(2))), (int(c['equations']), int(c['variables'])), m)

    def test_models_without_a_result_have_no_columns_line_and_those_with_one_have_it(self):
        for m in dd.DIAG_NO_RESULT:
            self.assertIsNone(ci_columns(m), m)
        for m in dd.DIAG_GOOD + dd.DIAG_VERSION_DEPENDENT:
            self.assertIsNotNone(ci_columns(m), m)

    def test_every_required_column_of_the_strict_checks_is_in_the_1_27_2_csv(self):
        # a required column that the 1.27.2 csv lacks turns the openmodelica job of main red (S258, S259, S261)
        self.assertEqual(ci_columns('Grow1'), ['time', 'T', 'der(T)'])
        for m in ('BrokenAssert', 'WarnStart'):
            self.assertEqual(ci_columns(m)[:2], ['time', 'T'])
        optional = dd.DIAG_OPTIONAL_COLUMNS
        for m, want in (('SingFixed', DG.sing_exact()), ('ConnOk', DG.conn_exact()), ('ConnForgot', {k: 0 for k in ('wall.a.Q', 'wall.b.Q', 'left.p.Q', 'right.p.Q', 'wall.b.T')})):
            required = [k for k in want if k not in optional[m]]
            for k in required:
                self.assertIn(k, ci_columns(m), (m, k))
            for k in optional[m]:
                self.assertNotIn(k, ci_columns(m), (m, k))          # the optional ones are the columns that the 1.27.2 csv lacks
        self.assertEqual(ci_columns('SingFixed'), ['time', 'QA', 'QB'])

    def test_the_run_is_in_the_ci_tables_and_the_pages_name_only_known_runs(self):
        runs = {r['run']: r for r in read_csv(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        self.assertEqual((runs[RUN]['sha'], runs[RUN]['conclusion'], runs[RUN]['jobs'], runs[RUN]['branch']), ('e4b41bc', 'success', '15', 'main'))
        jobs = [r for r in read_csv(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if r['run'] == RUN]
        self.assertEqual(len(jobs), 15)
        self.assertEqual({r['conclusion'] for r in jobs}, {'success'})
        self.assertIn('openmodelica', {r['job'] for r in jobs})
        for page in (T15, T28):
            self.assertLessEqual(set(re.findall(r'(?<![0-9.])(5[0-2]\d{9})(?![0-9])', page)), {RUN, EARLIER_RUN, '52487171643'})        # 52487171643: S270 が足した、BrokenAssert の 1.27.2 の行数の出典（L1-5 の出典の節）
            self.assertIn(RUN, page)


class PagesAndSpec(unittest.TestCase):
    def test_lengths(self):
        for t in (T15, T28):
            self.assertTrue(2500 <= shape.prose_chars(t) <= 4000, shape.prose_chars(t))

    def test_the_spec_sections_that_the_sentences_rely_on_were_read(self):
        rows = read_csv(AUDIT / 'spec_checks.csv')
        self.assertEqual({r['source'] for r in rows}, {'1155', '1158', '1160'})
        for r in rows:
            self.assertTrue(r['section_read'] and r['what_the_section_says'] and r['verdict'])
        for s in ('[1155]', '[1158]', '[1160]'):
            self.assertIn(s, T15 + T28)
        self.assertIn('9.3.1', T28)
        self.assertIn('`u = 0` と `C * der(u) = 0`', T28)

    def test_the_version_table_of_l15_has_the_new_rows_and_keeps_the_old_ones(self):
        for s in ('| 数の行 |', '| 検査の文の最後 |', '| `BrokenAssert`（`diag`、run 52452157985）の結果 |', '| `ConnDoubleFix` の診断 |'):
            self.assertIn(s, T15)
        self.assertIn('結果は 2600 s まで（14 行）', T15)
        self.assertIn('最後の T は 4.7795422（手元と行数・時刻が同じ）', T15)


if __name__ == '__main__':
    unittest.main()
