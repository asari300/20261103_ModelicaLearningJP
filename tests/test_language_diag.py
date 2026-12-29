"""Modelica 言語と道具の掘り下げ資料 diag（L1-5 エラーと警告の読み方、L2-8 式の過不足と構造的特異、S256）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- 式と未知数の対応（最大マッチング）が、全探索と同じ答えを返すこと。.mo の式から作った対応表が、omc の式・変数の数と合うこと（厳密に決まる量）
- 記録（data/language-diag/、手元の omc 1.28.0-dev.beta.2）が、厳密解（室の指数、2 室の定常、壁の熱流）と合うこと。壊したモデルは「結果が出ない」
- ページの数字・診断の鍵の語・段の主張が記録と同じこと（主張ごとに 1 つ）
- 1.27.2 の文面の写し（data/language-ci-1272/、CI の run 52433045849）と、手元の 1.28.0-dev の文面の「同じ所・違う所」
- 「確かめる問い」（exercises/diag.md）の形と、解答の数字の再計算
omc を動かすのは src/Modelica/language-experiments/diag/refresh_language_diag.py と、ノート src/marimo/dd_language_diag.py だけ。
"""
import csv
import itertools
import json
import math
import random
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import diag as D  # noqa: E402

DATA = ROOT / 'data/language-diag'
CI = ROOT / 'data/language-ci-1272'
ARR = ROOT / 'data/language-arrays'
MO = ROOT / 'src/Modelica/language-experiments/diag'
PAGES = ROOT / 'book/deep-dive/language'
P5 = PAGES / 'l1-5-read-diagnostics.md'
P8 = PAGES / 'l2-8-singular-systems.md'
EXERCISES = PAGES / 'exercises/diag.md'
TOL = 1000 * D.TOLERANCE          # ノートの許容（Tolerance の 1000 倍）
RUN = '52433045849'


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


DIAG = json.loads((DATA / 'diag.json').read_text(encoding='utf-8'))
EXACT = {r['name']: float(r['value']) for r in rows('exact.csv')}
COUNTS = {r['model']: r for r in rows('counts.csv')}
ARR_DIAG = json.loads((ARR / 'diag.json').read_text(encoding='utf-8'))


def page(p):
    return p.read_text(encoding='utf-8')


def ci_lines(model):
    with (CI / f'diag_run{RUN}.csv').open(newline='', encoding='utf-8') as f:
        return [r['text'] for r in csv.DictReader(f) if r['model'] == model]


MODELS = ['BrokenAssert', 'BrokenName', 'BrokenSyntax', 'BrokenType', 'ConnDoubleFix', 'ConnForgot', 'ConnOk', 'Grow1', 'Grow2', 'Grow3', 'ReduceCut', 'ReduceFull',
          'ReduceHalf', 'ReduceMin', 'SingFew', 'SingFixed', 'SingMany', 'SingSquare', 'WarnStart']


class ModelsAndExperiments(unittest.TestCase):
    def test_every_model_uses_msl_410_only_and_has_an_experiment(self):
        files = sorted(p for p in MO.glob('*.mo') if not p.stem.startswith('Init'))       # Init* は S270（L2-9）。tests/test_language_diag_init.py が見る
        self.assertEqual([p.stem for p in files], MODELS)
        for p in files:
            text = p.read_text(encoding='utf-8')
            self.assertIn('uses(Modelica(version = "4.1.0"))', text, p.name)
            stop = '20000' if p.stem[:4] in ('Grow', 'Brok', 'Warn', 'Redu') else '1'
            interval = '200' if stop == '20000' else '1'
            self.assertIn(f'experiment(StartTime = 0, StopTime = {stop}, Tolerance = 1e-10, Interval = {interval})', text, p.name)
            self.assertNotIn('Modelica.', text.replace('uses(Modelica(', ''), p.name)         # MSL の部品を使わない（07 章の見張りの外）

    def test_the_room_constants_of_the_python_module_are_those_of_grow1(self):
        text = (MO / 'Grow1.mo').read_text(encoding='utf-8')
        for name, value in (('C', D.C), ('G', D.G), ('Tout', D.T_OUT), ('Q', D.Q)):
            m = re.search(rf'parameter Real {name} = ([\d.e+-]+)', text)
            self.assertEqual(float(m.group(1)), value, name)

    def test_the_sing_constants_are_those_of_the_models(self):
        text = (MO / 'SingFixed.mo').read_text(encoding='utf-8')
        for name, value in (('GAB', D.G_AB), ('GAo', D.G_AO), ('GBo', D.G_BO), ('Tset', D.T_SET), ('Tout', D.T_OUT)):
            self.assertEqual(float(re.search(rf'parameter Real {name} = ([\d.e+-]+)', text).group(1)), value, name)


def brute_force(incidence):
    """全部の割り当てを試して、最大の数を返す（小さな例だけ）。"""
    unknowns = sorted({u for row in incidence for u in row})
    best = 0
    for k in range(len(incidence), 0, -1):
        for eqs in itertools.combinations(range(len(incidence)), k):
            for us in itertools.permutations(unknowns, k):
                if all(u in incidence[e] for e, u in zip(eqs, us)):
                    return k
    return best


class MaximumMatching(unittest.TestCase):
    def test_it_agrees_with_trying_every_assignment_on_random_small_systems(self):
        rng = random.Random(256)
        for _ in range(300):
            n_eq, n_un = rng.randint(1, 5), rng.randint(1, 5)
            inc = [[f'u{j}' for j in range(n_un) if rng.random() < 0.4] for _ in range(n_eq)]
            self.assertEqual(D.max_matching(inc)[0], brute_force(inc), inc)

    def test_the_matching_it_returns_is_a_valid_assignment(self):
        rng = random.Random(7)
        for _ in range(100):
            inc = [[f'u{j}' for j in range(5) if rng.random() < 0.4] for _ in range(5)]
            size, match = D.max_matching(inc)
            self.assertEqual(size, len(match))
            self.assertEqual(len(set(match.values())), size)                # 1 つの未知数は 1 本の式にだけ
            self.assertTrue(all(u in inc[e] for e, u in match.items()))

    def test_every_recorded_count_is_the_count_of_the_equations_written_in_the_file(self):
        seen = 0
        for model, r in COUNTS.items():
            if r['predicted_equations'] == '':
                continue
            seen += 1
            s = D.structure(model)
            self.assertEqual((int(r['equations']), int(r['variables'])), (s['equations'], s['unknowns']), model)
            self.assertEqual(int(r['matching']), s['matching'], model)
        self.assertEqual(seen, 16)

    def test_omc_too_few_and_too_many_are_the_differences_of_the_counts(self):
        for model in ('Grow3', 'ReduceFull', 'ReduceHalf', 'ReduceMin', 'SingFew'):
            self.assertEqual(D.omc_diff(model), 1, model)
            self.assertTrue(DIAG[model]['too_few'] and not DIAG[model]['too_many'], model)
            self.assertEqual(D.structure(model)['equations'] - D.structure(model)['matching'], 0)      # 割り当てられない式は無い
        self.assertEqual(D.omc_diff('SingMany'), -1)
        self.assertTrue(DIAG['SingMany']['too_many'])
        self.assertEqual(D.structure('SingMany')['equations'] - D.structure('SingMany')['matching'], 1)

    def test_only_the_matching_tells_a_square_but_singular_system(self):
        for model in ('SingSquare', 'ConnDoubleFix'):
            s = D.structure(model)
            self.assertEqual(s['equations'], s['unknowns'], model)
            self.assertLess(s['matching'], s['equations'], model)
            self.assertFalse(s['solvable'])
            self.assertFalse(DIAG[model]['too_few'] or DIAG[model]['too_many'])        # omc の検査は数が合っていると言う
            self.assertTrue(DIAG[model]['completed'])
        self.assertEqual(D.structure('SingSquare')['matching'], 3)
        self.assertEqual(D.structure('ConnDoubleFix')['matching'], 9)
        for model in ('SingFixed', 'ConnOk', 'ConnForgot', 'Grow1', 'Grow2', 'ReduceCut'):
            self.assertTrue(D.structure(model)['solvable'], model)

    def test_sing_square_leaves_qb_and_three_equations_over_two_unknowns(self):
        s = D.structure('SingSquare')
        self.assertEqual(s['free_unknowns'], ['QB'])
        self.assertEqual(s['surplus_equations'], ['TA = Tset', 'TB = Tset', 'TA = TB'])
        eqs, inc, _ = D.incidence_of('SingSquare')
        three = [row for e, row in zip(eqs, inc) if e in s['surplus_equations']]
        self.assertEqual({u for row in three for u in row}, {'TA', 'TB'})               # 3 本の式が 2 つの未知数しか含まない
        self.assertFalse(any('QB' in row for row in inc))

    def test_the_unknown_omc_names_is_one_of_the_candidates_not_the_only_one(self):
        named = {'Grow3': 'TW', 'ReduceFull': 'QA', 'ReduceHalf': 'TW', 'ReduceMin': 'TW', 'SingFew': 'TB'}
        for model, var in named.items():
            self.assertIn(f'Variable {var} does not have any remaining equation to be solved in.', DIAG[model]['diag'], model)
            free = D.structure(model)['free_unknowns']
            self.assertIn(var, free, model)
            self.assertGreater(len(free), 1, model)
        self.assertEqual(set(D.structure('Grow3')['free_unknowns']), {'TA', 'TB', 'TW'})
        self.assertEqual(set(D.structure('SingMany')['surplus_equations']), {'TA = Tset', 'TB = Tset', 'TA = TB'})
        self.assertIn('Equation 5 (size: 1) TA = TB is not big enough', DIAG['SingMany']['diag'])

    def test_the_variable_in_the_fewest_equations_without_der_is_the_missing_one(self):
        for model in ('Grow3', 'ReduceFull', 'ReduceHalf', 'ReduceMin'):
            self.assertEqual(D.suspect(model), 'TB', model)
        self.assertEqual(D.appears_in('Grow3'), {'TA': 2, 'TB': 1, 'TW': 2})
        text = (MO / 'Grow3.mo').read_text(encoding='utf-8')
        self.assertNotIn('der(TB)', text)
        self.assertIn('fixed = true', re.search(r'Real TB[^;]*;', text).group(0))        # 状態のつもりで宣言した変数に、der の式が無い
        self.assertTrue(all(D.appears_in('ReduceFull')[u] > 0 for u in ('QA', 'TA', 'TW')))   # 名指しされた QA には式がある

    def test_the_hand_written_connect_equations_are_the_flattened_counts(self):
        for model, (eq, var) in {'ConnOk': (8, 8), 'ConnForgot': (8, 8), 'ConnDoubleFix': (10, 10)}.items():
            s = D.structure(model)
            self.assertEqual((s['equations'], s['unknowns']), (eq, var), model)
            self.assertEqual((int(COUNTS[model]['equations']), int(COUNTS[model]['variables'])), (eq, var), model)

    def test_a_connection_set_of_k_members_makes_k_equations(self):
        # 仕様 9.2: ポテンシャルは k - 1 本の等号、flow は 1 本の和。ConnOk の 2 つの接続集合（k = 2）は 2 本ずつ、ConnDoubleFix の 3 要素の集合（k = 3）は 3 本
        def connect_equations(model):
            return [e for e in D.CONN_EQS[model] if e[0].startswith('connect')]
        self.assertEqual(len(connect_equations('ConnOk')), 2 * 2)
        self.assertEqual(len(connect_equations('ConnDoubleFix')), 2 + 3)

    def test_the_fix_of_sing_square_is_to_put_the_balance_of_room_b_back(self):
        fixed = D.equations_of((MO / 'SingFixed.mo').read_text(encoding='utf-8'))
        square = D.equations_of((MO / 'SingSquare.mo').read_text(encoding='utf-8'))
        few = D.equations_of((MO / 'SingFew.mo').read_text(encoding='utf-8'))
        many = D.equations_of((MO / 'SingMany.mo').read_text(encoding='utf-8'))
        self.assertEqual(sorted(set(fixed) - set(square)), [e for e in fixed if e.startswith('0 = QB')])
        self.assertEqual(set(square) - set(fixed), {'TA = TB'})
        self.assertEqual(set(fixed) - set(few), {'TB = Tset'})
        self.assertEqual(set(many) - set(fixed), {'TA = TB'})


class RecordsAgreeWithExactSolutions(unittest.TestCase):
    def test_a_correct_room_matches_the_exponential_on_every_row(self):
        self.assertLessEqual(EXACT['Grow1 max_error_vs_exact_all_rows'], TOL)
        self.assertLessEqual(EXACT['WarnStart max_error_vs_exact_T0_3_all_rows'], TOL)
        self.assertEqual(EXACT['WarnStart T_first_row'], 3)

    def test_the_two_rooms_and_the_wall_match_the_steady_solutions(self):
        for name, want in D.sing_exact().items():
            self.assertAlmostEqual(EXACT[f'SingFixed {name}'], want, delta=TOL, msg=name)
        for name, want in D.conn_exact().items():
            self.assertAlmostEqual(EXACT[f'ConnOk {name}'], want, delta=TOL, msg=name)

    def test_the_forgotten_connection_gives_zero_flows_and_an_unheld_outside_end(self):
        for name in ('wall.a.Q', 'wall.b.Q', 'left.p.Q', 'right.p.Q'):
            self.assertEqual(EXACT[f'ConnForgot {name}'], 0, name)
        self.assertEqual(EXACT['ConnForgot wall.b.T'], EXACT['ConnForgot wall.a.T'])           # 流れが 0 なので壁の両端は同じ温度
        self.assertEqual(EXACT['ConnForgot wall.b.T'], 20)
        self.assertEqual(EXACT['ConnOk wall.b.T'], 0)
        self.assertEqual(DIAG['ConnForgot']['diag'], '')                                     # 診断が 1 つも出ない
        self.assertTrue(DIAG['ConnForgot']['ok'])

    def test_the_assertion_stops_the_run_before_the_end_and_before_the_level_is_passed(self):
        stop = 20000.0
        last_t, last_row = EXACT['BrokenAssert last_time'], EXACT['BrokenAssert rows']
        self.assertLess(last_t, stop)
        self.assertEqual(last_t, D.assert_row_before(5.0))                # 5 に達する前の、最後の出力の時刻
        self.assertLess(EXACT['BrokenAssert last_T'], 5.0)
        self.assertEqual(last_row, last_t / D.INTERVAL + 1)
        self.assertLessEqual(EXACT['BrokenAssert max_error_vs_exact_all_rows'], TOL)         # 止まる前の行は正しい
        self.assertTrue(DIAG['BrokenAssert']['ok'])                       # 結果ファイルがあるので ok。完走したかは別
        self.assertIn('assertion has been violated at time 2800', DIAG['BrokenAssert']['sim_messages'])
        self.assertAlmostEqual(D.time_to_reach(5.0), 2772.6, places=1)

    def test_which_models_give_a_result(self):
        good = {'Grow1', 'Grow2', 'ReduceCut', 'BrokenAssert', 'WarnStart', 'SingFixed', 'ConnOk', 'ConnForgot'}
        for model in MODELS:
            self.assertEqual(DIAG[model]['produced_result'], model in good, model)
            if model not in good:
                self.assertFalse(DIAG[model]['ok'], model)


class DiagnosticsAndStages(unittest.TestCase):
    def test_a_syntax_error_is_reported_when_the_file_is_loaded_and_the_rest_follows_from_it(self):
        d = DIAG['BrokenSyntax']['stages']
        self.assertIn("Parse error: Equations can not contain assignments (':=')", d['load'])
        self.assertNotIn('not found', d['load'])
        self.assertIn('Class BrokenSyntax not found in scope <top>.', d['check'])
        self.assertNotIn('Parse error', d['check'])
        self.assertIsNone(DIAG['BrokenSyntax']['equations'])
        self.assertFalse(DIAG['BrokenSyntax']['completed'])

    def test_name_and_type_errors_stop_the_check_before_the_equations_are_counted(self):
        for model, key in (('BrokenName', 'Variable Tou not found in scope BrokenName.'), ('BrokenType', 'Type mismatch in binding rooms = 2.5, expected subtype of Integer')):
            d = DIAG[model]
            self.assertIn(key, d['stages']['check'], model)
            self.assertEqual(d['stages']['load'], '', model)
            self.assertIsNone(d['equations'], model)
            self.assertIn('failed with 1 error(s)', d['check_text'], model)

    def test_a_missing_equation_passes_the_check_and_stops_the_translation(self):
        d = DIAG['ReduceFull']
        self.assertIn('Check of ReduceFull completed successfully.', d['check_text'])
        self.assertEqual((d['equations'], d['variables']), (3, 4))
        self.assertIn('Too few equations, under-determined system.', d['stages']['sim'])
        self.assertFalse(d['produced_result'])

    def test_a_square_singular_system_passes_the_check_and_stops_in_the_translation(self):
        d = DIAG['SingSquare']
        self.assertIn('globally balanced with 4 equation(s)', d['check_text'])
        self.assertIn('structurally singular', d['stages']['sim'])
        self.assertIn('Found equation without time-dependent variables: Tset = Tset', d['stages']['sim'])
        self.assertEqual(d['stages']['check'], '')
        self.assertIn('Found equation without time-dependent variables: right2.T0 = right.T0', DIAG['ConnDoubleFix']['stages']['sim'])
        self.assertIn('globally balanced with 10 equation(s)', DIAG['ConnDoubleFix']['check_text'])

    def test_warnings_leave_a_complete_result_and_one_of_them_names_no_variable(self):
        d = DIAG['WarnStart']
        sim = d['stages']['sim']
        self.assertEqual(len(re.findall(r'Warning:', sim)), 2)
        self.assertNotIn('Error:', d['diag'])
        self.assertIn('Parameter G has no value, and is fixed during initialization (fixed=true), using available start value (start=50) as default value.', sim)
        self.assertIn('The initial conditions are not fully specified.', sim)
        last = [l for l in sim.splitlines() if 'initial conditions' in l][0]
        self.assertNotRegex(last, r'\b(T|G)\b')                            # 変数を特定する語が無い（フラグの案内だけ）
        self.assertIn('-d=initialization', last)

    def test_the_shrinking_steps_keep_the_same_error_and_the_cut_removes_it(self):
        for model in ('ReduceFull', 'ReduceHalf', 'ReduceMin'):
            self.assertIn('Too few equations', DIAG[model]['diag'], model)
            self.assertEqual(int(COUNTS[model]['variables']) - int(COUNTS[model]['equations']), 1, model)
        self.assertEqual([D.code_lines(m) for m in ('ReduceFull', 'ReduceHalf', 'ReduceMin')], [22, 14, 9])
        self.assertLess(D.code_lines('ReduceHalf'), D.code_lines('ReduceFull'))
        self.assertLess(D.code_lines('ReduceMin'), D.code_lines('ReduceHalf'))
        self.assertEqual(D.code_lines('ReduceCut'), 20)
        self.assertNotIn('Too few', DIAG['ReduceCut']['diag'])
        self.assertTrue(DIAG['ReduceCut']['ok'])

    def test_building_up_one_part_at_a_time_breaks_at_the_last_part(self):
        self.assertEqual([(int(COUNTS[m]['equations']), int(COUNTS[m]['variables'])) for m in ('Grow1', 'Grow2', 'Grow3')], [(1, 1), (2, 2), (2, 3)])
        self.assertEqual([DIAG[m]['ok'] for m in ('Grow1', 'Grow2', 'Grow3')], [True, True, False])
        self.assertEqual([D.code_lines(m) for m in ('Grow1', 'Grow2', 'Grow3')], [10, 14, 17])

    def test_the_diagnostic_line_has_a_position_a_level_and_a_sentence(self):
        line = DIAG['BrokenName']['diag'].splitlines()[0]
        self.assertRegex(line, r'^\[<REPO>/src/Modelica/language-experiments/diag/BrokenName\.mo:\d+:\d+-\d+:\d+:writable\] Error: ')
        self.assertIn('Class X', 'Class X')                                 # 位置の無い診断の例は BrokenSyntax の 2 行目
        self.assertRegex(DIAG['BrokenSyntax']['stages']['check'].splitlines()[1], r'^Error: Class BrokenSyntax not found')
        self.assertFalse(any('Notification' in d['diag'] for d in DIAG.values()))

    def test_no_absolute_path_or_host_name_is_kept(self):
        text = (DATA / 'diag.json').read_text(encoding='utf-8')
        for word in ('/home/', '/var/lib', 'jenkins', '/tmp/'):
            self.assertNotIn(word, text)


class VersionsOneAndTwo(unittest.TestCase):
    """CI の 1.27.2（run 52433045849）と手元の 1.28.0-dev.beta.2 の、L1-1 の壊した 4 モデルの文面。"""

    def test_the_key_sentences_are_the_same(self):
        too_few = 'Too few equations, under-determined system. The model has 7 equation(s) and 8 variable(s).'
        too_many = 'Too many equations, over-determined system. The model has 9 equation(s) and 8 variable(s).'
        subscript = "[<REPO>/src/Modelica/language-experiments/arrays/BrokenIndexOverrun.mo:13:5-13:66:writable] Error: Subscript '9' for dimension 1 (size = 8) of T is out of bounds."
        warn = 'Warning: Variable T[1] does not have any remaining equation to be solved in.'
        for text, model in ((too_few, 'BrokenMissingEq'), (too_many, 'BrokenExtraEq'), (subscript, 'BrokenIndexOverrun')):
            self.assertIn(text, ARR_DIAG[model]['diag'], model)
            self.assertTrue(any(text in line for line in ci_lines(model)), model)
        self.assertIn(warn, ARR_DIAG['BrokenMissingEq']['diag'])
        self.assertTrue(any(warn in line for line in ci_lines('BrokenMissingEq')))

    def test_the_count_line_differs(self):
        new = ARR_DIAG['BrokenMissingEq']['check_text']
        self.assertIn('The model has 7 equation(s) and 8 variables(s).', new)
        old = ci_lines('BrokenMissingEq')
        self.assertIn('Class BrokenMissingEq has 7 equation(s) and 8 variable(s).', old)
        self.assertFalse(any('variables(s)' in line for line in old))

    def test_the_last_line_of_the_check_and_the_first_line_of_a_failed_check_are_only_in_the_new_version(self):
        self.assertIn('Error: The model has 1 equation(s) too few.', ARR_DIAG['BrokenMissingEq']['check_text'])
        self.assertFalse(any('too few.' in line for line in ci_lines('BrokenMissingEq')))
        self.assertIn('Check of BrokenIndexOverrun failed with 1 error(s).', ARR_DIAG['BrokenIndexOverrun']['check_text'])
        self.assertFalse(any('failed with' in line for line in ci_lines('BrokenIndexOverrun')))

    def test_the_end_of_the_range_minus_sentence_differs(self):
        self.assertTrue(ARR_DIAG['BrokenRangeMinus']['diag'].endswith('The operands have types Integer[N], Integer.'))
        old = [line for line in ci_lines('BrokenRangeMinus') if 'Cannot resolve type' in line]
        self.assertEqual(len(old), 1)
        self.assertTrue(old[0].endswith('Integer[N], Integer in component <NO_COMPONENT>.'))
        self.assertIn('Cannot resolve type of expression (1:N) - 1.', old[0])

    def test_the_key_words_of_all_four_are_in_both_versions(self):
        for model, key in (('BrokenMissingEq', 'Too few'), ('BrokenExtraEq', 'Too many'), ('BrokenIndexOverrun', 'out of bounds'), ('BrokenRangeMinus', 'Cannot resolve type')):
            self.assertIn(key, ARR_DIAG[model]['diag'], model)
            self.assertTrue(any(key in line for line in ci_lines(model)), model)


class CiCopy(unittest.TestCase):
    def test_provenance_says_where_the_lines_come_from(self):
        text = page(CI / 'provenance.md')
        for word in (RUN, '5294536', '2026-12-29', 'openmodelica', '1.27.2', '90 日'):
            self.assertIn(word, text)

    def test_the_copy_is_clean(self):
        text = (CI / f'diag_run{RUN}.csv').read_text(encoding='utf-8')
        for word in ('/home/', '@', 'Error -', 'runner', 'jenkins'):
            self.assertNotIn(word, text)
        for line in text.splitlines():
            self.assertLessEqual(len(line), 260, line[:60])
        self.assertFalse(any(line.split(',', 2)[2].startswith('clang ') for line in text.splitlines()[1:]))

    def test_every_model_block_starts_with_the_version(self):
        with (CI / f'diag_run{RUN}.csv').open(newline='', encoding='utf-8') as f:
            rs = list(csv.DictReader(f))
        models = list(dict.fromkeys(r['model'] for r in rs))
        self.assertGreaterEqual(len(models), 20)
        for m in models:
            self.assertEqual([r['text'] for r in rs if r['model'] == m][0], 'omc OpenModelica 1.27.2', m)

    def test_the_run_is_in_the_ci_tables(self):
        with (ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv').open(newline='', encoding='utf-8') as f:
            run = [r for r in csv.DictReader(f) if r['run'] == RUN]
        self.assertEqual(len(run), 1)
        self.assertEqual((run[0]['sha'], run[0]['conclusion'], run[0]['jobs'], run[0]['branch']), ('5294536', 'success', '15', 'main'))
        with (ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv').open(newline='', encoding='utf-8') as f:
            jobs = [r for r in csv.DictReader(f) if r['run'] == RUN]
        self.assertEqual(len(jobs), 15)
        self.assertEqual({j['conclusion'] for j in jobs}, {'success'})


class PageL15(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = page(P5)

    def test_the_table_of_kinds_has_the_keys_of_the_record(self):
        for model, key in (('BrokenSyntax', "Parse error: Equations can not contain assignments (':=')"), ('BrokenName', 'Variable Tou not found in scope BrokenName.'),
                           ('BrokenType', 'Type mismatch in binding rooms = 2.5, expected subtype of Integer'), ('ReduceFull', 'Too few equations, under-determined system.'),
                           ('BrokenAssert', 'The following assertion has been violated at time 2800.000000'), ('WarnStart', 'The initial conditions are not fully specified.')):
            self.assertIn(key, self.text, model)
            self.assertIn(key, DIAG[model]['diag'] + DIAG[model]['sim_messages'], model)

    def test_the_numbers_of_the_text_are_those_of_the_record(self):
        self.assertIn('2772.6 s', self.text)
        self.assertAlmostEqual(D.time_to_reach(5.0), 2772.6, places=1)
        self.assertIn('2600 s（14 行）', self.text)
        self.assertEqual((EXACT['BrokenAssert last_time'], EXACT['BrokenAssert rows']), (2600, 14))
        self.assertIn('3.8e-9', self.text)
        self.assertLess(EXACT['WarnStart max_error_vs_exact_T0_3_all_rows'], 4e-9)
        self.assertGreater(EXACT['WarnStart max_error_vs_exact_T0_3_all_rows'], 3.7e-9)
        self.assertIn('22 行から 9 行', self.text)
        self.assertIn('| 0 | ReduceFull（室 2 つ、壁、比例制御のヒーター） | 22 | 3・4 | はい |', self.text)
        self.assertIn('| 1 | ReduceHalf（ヒーターと制御を除く） | 14 | 2・3 | はい |', self.text)
        self.assertIn('| 2 | ReduceMin（壁と、誰も式を書かない室） | 9 | 1・2 | はい |', self.text)
        self.assertIn('| 切る | ReduceCut（室 B を定数にする） | 20 | 3・3 | いいえ（結果が出る） |', self.text)
        self.assertIn('（式 2、変数 3）', self.text)
        self.assertIn('`TB` は 1 本だけです', self.text)

    def test_named_variable_claims(self):
        self.assertIn('`TW` です。`Variable TW does not have any remaining equation to be solved in.`', self.text)
        self.assertIn('omc は `QA` を名指ししますが', self.text)
        self.assertIn('`TA`・`TB`・`TW` のどれでもありえます', self.text)

    def test_the_version_table_says_what_the_records_say(self):
        for row in ('| 数の行 | `Class BrokenMissingEq has 7 equation(s) and 8 variable(s).` | `The model has 7 equation(s) and 8 variables(s).` |',
                    '| 検査の文の最後 | 誤りの行が無い | `Error: The model has 1 equation(s) too few.` |',
                    '| 失敗の検査の 1 行目 | 無い | `Check of BrokenIndexOverrun failed with 1 error(s).` |',
                    '| `BrokenRangeMinus` の文末 | `Integer[N], Integer in component <NO_COMPONENT>.` | `Integer[N], Integer.` |'):
            self.assertIn(row, self.text)
        self.assertIn(f'run {RUN}', self.text)
        self.assertIn('main の 5294536、2026-12-29', self.text)

    def test_it_says_what_the_new_models_did_on_1272(self):
        self.assertIn('新しい 19 のモデルを CI の 1.27.2（run 52452157985）で実行したところ、式と変数の数、壊した例が結果を出さないこと', self.text)
        self.assertIn('`TA`・`TB`・壁の両面の温度は、結果の csv に列が無く、値は読めていません（原因は【未確認】）', self.text)
        self.assertNotIn('run 52446793682', self.text)
        self.assertNotIn('全部が 1.27.2 で通', self.text)               # 合わなかった量があることを隠さない
        self.assertEqual(len([p for p in MO.glob('*.mo') if not p.stem.startswith('Init')]), 19)

    def test_the_references_it_cites_are_the_sections_that_were_read(self):
        self.assertIn('[1158]', self.text)
        self.assertIn('[1155]', self.text)
        self.assertIn('4.7 の Balanced Models', self.text)
        self.assertIn('8.3.7 の assert', self.text)

    def test_the_script_commands_exist(self):
        self.assertIn('python3 src/Modelica/language-experiments/diag/refresh_language_diag.py', self.text)
        self.assertTrue((MO / 'refresh_language_diag.py').is_file())
        self.assertIn('tests.test_language_diag', self.text)


class PageL28(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = page(P8)

    def test_the_incidence_tables_of_the_page_are_the_incidence_of_the_files(self):
        _, inc_fixed, _ = D.incidence_of('SingFixed')
        _, inc_square, _ = D.incidence_of('SingSquare')
        want = {'E1': inc_fixed[0], 'E2': inc_fixed[1], 'E3': inc_fixed[2], 'E4': inc_fixed[3]}
        page_rows = {}
        section = None
        for line in self.text.splitlines():
            if line.startswith('## '):
                section = line
            m = re.match(r'^\| (E\d) `[^`]+` \| (.+) \|$', line)
            if m:
                page_rows.setdefault('square' if '対応表を自分で' in (section or '') else 'fixed', {})[m.group(1)] = m.group(2).split('、')
        norm = lambda d: {k: sorted(v) for k, v in d.items()}  # noqa: E731
        self.assertEqual(norm(page_rows['fixed']), norm(want))
        self.assertEqual(norm(page_rows['square']), norm({'E1': inc_square[0], 'E3': inc_square[1], 'E4': inc_square[2], 'E5': inc_square[3]}))
        self.assertEqual(inc_fixed[1], ['TA', 'TB', 'QB'])

    def test_the_equation_texts_of_the_tables_are_in_the_files(self):
        for model in ('SingFixed', 'SingSquare'):
            src = (MO / f'{model}.mo').read_text(encoding='utf-8')
            for expr in ('0 = QA + GAB * (TB - TA) + GAo * (Tout - TA)', 'TA = Tset', 'TB = Tset'):
                self.assertIn(expr, src, model)
        self.assertIn('E1 `0 = QA + GAB*(TB - TA) + GAo*(Tout - TA)`', self.text)

    def test_the_exact_solution_and_the_record_agree_with_the_text(self):
        self.assertIn('`TA = TB = 20`、`QA = 400`、`QB = 500`', self.text)
        self.assertEqual((EXACT['SingFixed TA'], EXACT['SingFixed TB'], EXACT['SingFixed QA'], EXACT['SingFixed QB']), (20, 20, 400, 500))
        self.assertEqual(D.sing_exact()['QA'], D.G_AO * (D.T_SET - D.T_OUT))
        self.assertEqual(D.sing_exact()['QB'], D.G_BO * (D.T_SET - D.T_OUT))

    def test_the_three_broken_models_have_the_counts_and_keys_of_the_table(self):
        for row, model, eq, var, key in (('| SingFew | E4（室 B の設定値）を消す | 3・4 |', 'SingFew', 3, 4, 'Too few equations, under-determined system.'),
                                         ('| SingMany | `TA = TB` を足す | 5・4 |', 'SingMany', 5, 4, 'Too many equations, over-determined system.'),
                                         ('| SingSquare | E2（室 B の収支）を `TA = TB` に替える | 4・4 |', 'SingSquare', 4, 4, 'structurally singular')):
            self.assertIn(row, self.text)
            self.assertIn(key, DIAG[model]['diag'])
            self.assertEqual((DIAG[model]['equations'], DIAG[model]['variables']), (eq, var))
            self.assertFalse(DIAG[model]['produced_result'])

    def test_the_matching_claims(self):
        self.assertIn('最大マッチング）は 3 で、4 本のうち 1 本は割り当てられません', self.text)
        self.assertEqual(D.structure('SingSquare')['matching'], 3)
        self.assertIn('最大マッチングは 10 本中 9 本', self.text)
        self.assertEqual(D.structure('ConnDoubleFix')['matching'], 9)
        self.assertIn('`SingMany` は 5 本の式に 4 つの未知数（割り当てられない式は 1 本）', self.text)
        self.assertEqual(D.structure('SingMany')['equations'] - D.structure('SingMany')['matching'], 1)
        self.assertEqual(D.structure('SingFew')['unknowns'] - D.structure('SingFew')['matching'], 1)

    def test_the_connect_table(self):
        self.assertIn('| ConnOk | 正しい | 8・8 | 壁を流れる熱 800 W（20 K × 40 W/K） |', self.text)
        self.assertIn('| ConnForgot | 壁の外側をつなぎ忘れた | 8・8 | 診断なし。熱流がすべて 0、壁の外側の温度は 20 |', self.text)
        self.assertIn('| ConnDoubleFix | 外側に 2 つ目の温度源をつないだ | 10・10 | 出ない。', self.text)
        self.assertEqual(EXACT['ConnOk wall.a.Q'], D.CONN_G * (D.CONN_LEFT - D.CONN_RIGHT))
        self.assertEqual(DIAG['ConnForgot']['diag'], '')
        for m in ('ConnOk', 'ConnForgot', 'ConnDoubleFix'):
            self.assertEqual(DIAG[m]['equations'], DIAG[m]['variables'], m)                  # どの接続の誤りも、数は変わらない
        self.assertFalse(DIAG['ConnDoubleFix']['produced_result'])

    def test_unconnected_flow_variables_get_a_zero_equation_in_the_hand_written_incidence(self):
        zero = [e for e, _ in D.CONN_EQS['ConnForgot'] if 'not connected' in e]
        self.assertEqual(len(zero), 2)
        self.assertEqual(len(D.CONN_EQS['ConnForgot']), len(D.CONN_EQS['ConnOk']))

    def test_it_links_down_and_says_what_was_not_made(self):
        for link in ('../solvers/l1-9-initialization.md', '../solvers/l3-4-rumoca-solvers.md', 'l1-5-read-diagnostics.md', 'exercises/diag.md'):
            self.assertIn(link, self.text)
            self.assertTrue((PAGES / link).resolve().is_file(), link)
        self.assertIn('数値的な特異', self.text)
        self.assertIn('【未実行】', self.text)
        self.assertIn('作れませんでした', self.text)
        self.assertIn('新しいモデルを CI の 1.27.2（run 52452157985）で実行したところ', self.text)
        self.assertIn('原因は【未確認】', self.text)

    def test_the_references(self):
        self.assertIn('[1160]', self.text)
        self.assertIn('9.2 の接続集合', self.text)
        self.assertIn('[1158]', self.text)


class Docs(unittest.TestCase):
    def test_the_index_lists_the_two_pages_and_the_exercise_file(self):
        text = page(PAGES / 'index.md')
        self.assertIn('| L1-5 | [エラーと警告の読み方と最小例への縮小](l1-5-read-diagnostics.md) |', text)
        self.assertIn('| L2-8 | [式の過不足と構造的特異](l2-8-singular-systems.md) |', text)
        self.assertIn('exercises/diag.md', text)
        self.assertIn('src/marimo/dd_language_diag.py', text)

    def test_the_glossary_has_the_new_terms(self):
        text = page(ROOT / 'book/glossary.md')
        for term in ('最小例', '最大マッチング', '構造的に特異'):
            self.assertIn(term, text)

    def test_the_references_are_in_the_list_and_in_the_ledger(self):
        refs = page(ROOT / 'book/references.md')
        ledger = json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))
        ids = {s['id'] for s in ledger['sources']} if isinstance(ledger, dict) and 'sources' in ledger else None
        for n in (1160,):
            self.assertIn(f'[{n}] https://specification.modelica.org/maint/3.6/connectors-and-connections.html', refs)
            if ids is not None:
                self.assertIn(n, ids)

    def test_the_coverage_rows_point_to_the_pages(self):
        with (ROOT / 'data/curriculum-gaps-2026-12/coverage.csv').open(newline='', encoding='utf-8') as f:
            rs = {r['id']: r for r in csv.DictReader(f)}
        for rid in ('L23', 'D02'):
            self.assertEqual(rs[rid]['状態'], '有', rid)
            self.assertTrue(any(p in rs[rid]['場所'] for p in ('l1-5-read-diagnostics.md', 'l2-8-singular-systems.md')), rid)


# ---- 確かめる問い -------------------------------------------------------------------------------------------------------

NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')
KINDS = {'手計算', '実行', '誤り'}


def tokens(text):
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'`[^`]*\.(?:py|md|csv|json)`', '', text)
    text = re.sub(r'\bL[123]-\d+(?:-\d+)?', '', text)
    return [t.replace('−', '-') for t in NUM.findall(text)]


def significant(token):
    body = token.lstrip('-')
    return '.' in body or 'e' in body or int(body) >= 10


def matches(token, value):
    body = token.lstrip('-')
    digits = re.split('e', body)[0].replace('.', '').lstrip('0')
    want = float(token)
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
    # L2-9・L3-2 の問いは S270 の tests/test_language_diag_init.py が見る（この試験は L1-5・L2-8 の 6 問）
    problems = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S) if m.group(1).startswith(('L1-5-', 'L2-8-'))}
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S) if m.group(1).startswith(('L1-5-', 'L2-8-'))}
    return text, problems, ans


CHECKS = {}


def check(pid):
    def deco(fn):
        CHECKS[pid] = fn
        return fn
    return deco


@check('L1-5-1')
def _():
    counts = D.appears_in('Grow3')
    return [2, 3, counts['TA'], counts['TW'], counts['TB'], 1]


@check('L1-5-2')
def _():
    return [D.C / D.G, D.Q / D.G, D.time_to_reach(5.0), D.assert_row_before(5.0)]


@check('L1-5-3')
def _():
    return [1.0]


@check('L2-8-1')
def _():
    inc = [['T1'], ['T1', 'T2'], ['T2']]
    return [len(inc), 3, D.max_matching(inc)[0]]


@check('L2-8-2')
def _():
    exact = D.sing_exact()
    return [exact['QA'], exact['QB'], D.structure('SingSquare')['matching'], D.structure('ConnDoubleFix')['matching']]


@check('L2-8-3')
def _():
    return [EXACT['ConnForgot wall.b.T'], EXACT['ConnOk wall.a.Q'], 8, 0]


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.ans = parse_exercises()

    def test_shape(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（Modelica 言語と道具の掘り下げ資料）diag'))
        self.assertEqual(set(self.problems), set(self.ans))
        self.assertEqual(list(self.problems), ['L1-5-1', 'L1-5-2', 'L1-5-3', 'L2-8-1', 'L2-8-2', 'L2-8-3'])
        for pid, (kinds, body) in self.problems.items():
            self.assertTrue(set(kinds.split('・')) <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
        self.assertIn('## L1-5 ', self.text)
        self.assertIn('## L2-8 ', self.text)
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(CHECKS), set(self.problems))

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
        self.assertGreaterEqual(verified, 7)       # この持ち分の解答に書いた、問いの文に無い有効な数字の数

    def test_problem_answers_name_the_cause(self):
        self.assertIn('`TB`', self.ans['L1-5-1'])
        self.assertIn('der(TB)', self.ans['L1-5-1'])
        self.assertIn('`:=` を `=` にする', self.ans['L1-5-3'])
        self.assertIn('`Q1`', self.ans['L2-8-1'])
        self.assertIn('構造的に特異', self.ans['L2-8-1'])
        self.assertIn('結果の物理量を、厳密な値と比べます', self.ans['L2-8-3'])

    def test_the_given_system_of_problem_l28_1_is_what_the_answer_says(self):
        inc = [['T1'], ['T1', 'T2'], ['T2']]
        size, match = D.max_matching(inc)
        self.assertEqual(size, 2)
        self.assertEqual(sorted(set(['T1', 'T2', 'Q1']) - set(match.values())), ['Q1'])


# ---- ノートの STRICT の照合を、omc なしで（代役の結果で）動かす -------------------------------------------------------------

sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_language as dd  # noqa: E402
from unittest import mock  # noqa: E402


def fake_runs(overrides=None, result_for=None):
    """omc の代役: .mo の式から作った式・変数の数と、厳密解から作った結果を返す。overrides は {モデル: 返り値の差し替え}。"""
    overrides = overrides or {}
    times = [D.INTERVAL * i for i in range(101)]

    def fake(share, model, mods='', simulate=True, flags=''):
        good = model in dd.DIAG_GOOD
        eq = var = None
        if model not in dd.DIAG_NO_COUNT:
            s = D.structure(model)
            eq, var = s['equations'], s['unknowns']
        result = None
        if model == 'Grow1':
            result = {'time': times, 'T': [D.room_exact(x) for x in times]}
        elif model == 'SingFixed':
            result = {'time': [0.0, 1.0], **{k: [v, v] for k, v in D.sing_exact().items()}}
        elif model == 'ConnOk':
            result = {'time': [0.0, 1.0], **{k: [v, v] for k, v in D.conn_exact().items()}}
        elif model == 'ConnForgot':
            result = {'time': [0.0, 1.0], 'wall.a.Q': [0.0, 0.0], 'wall.b.Q': [0.0, 0.0], 'left.p.Q': [0.0, 0.0], 'right.p.Q': [0.0, 0.0], 'wall.b.T': [20.0, 20.0]}
        elif good:
            result = {'time': [0.0, 1.0], 'x': [0.0, 0.0]}
        elif model == 'BrokenAssert':
            part = [x for x in times if x <= 2600.0]
            result = {'time': part, 'T': [D.room_exact(x) for x in part]}
        elif model == 'WarnStart':
            result = {'time': times, 'T': [D.room_exact(x, 3.0) for x in times]}
        run = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'check': {'equations': eq, 'variables': var, 'completed': eq is not None},
               'ok': result is not None, 'result': result}
        run.update(overrides.get(model, {}))
        return run
    return fake


class StrictChecksWithoutOmc(unittest.TestCase):
    def run_all(self, **kw):
        with mock.patch.object(dd, 'run_language_model', fake_runs(**kw)):
            return dd.diag_live_all() + dd.diag_live_version_dependent()

    def test_exact_results_pass_every_check(self):
        checks = self.run_all()
        self.assertEqual(dd.failures(checks), [])
        names = ' '.join(c.name for c in checks)
        for word in ('ReduceFull の式の数', 'SingSquare の変数の数', 'ConnDoubleFix は結果を出さない', 'Grow1 の厳密解との最大誤差', 'SingFixed の QA', 'ConnForgot の wall.b.T',
                     'BrokenAssert は途中で止まる', 'WarnStart の最初の行の T'):
            self.assertIn(word, names)
        self.assertGreaterEqual(len(checks), 60)

    def test_a_broken_model_that_produces_a_result_fails(self):
        checks = self.run_all(overrides={'SingSquare': {'result': {'time': [0.0], 'TA': [20.0]}, 'ok': True}})
        bad = dd.failures(checks)
        self.assertEqual([c.name for c in bad], ['SingSquare は結果を出さない'])

    def test_a_wrong_count_fails_with_the_numbers(self):
        checks = self.run_all(overrides={'ConnOk': {'check': {'equations': 9, 'variables': 8, 'completed': True}}})
        bad = dd.failures(checks)
        self.assertEqual([c.name for c in bad], ['ConnOk の式の数'])
        self.assertIn('記録 8、今 9', dd.describe(bad[0]))

    def test_a_value_off_by_more_than_the_tolerance_fails(self):
        run = fake_runs()('diag', 'SingFixed')
        run['result']['QB'] = [500.001, 500.001]
        bad = dd.failures(self.run_all(overrides={'SingFixed': {'result': run['result']}}))
        self.assertEqual([c.name for c in bad], ['SingFixed の QB'])

    def test_a_correct_model_without_a_result_fails_with_a_readable_line(self):
        bad = dd.failures(self.run_all(overrides={'Grow2': {'result': None, 'ok': False, 'diag': 'Error: boom'}}))
        self.assertEqual(len(bad), 1)
        self.assertIn('Grow2 は結果が出なかった', bad[0].name)
        self.assertIn('boom', bad[0].name)

    def test_the_version_dependent_models_do_not_fail_without_a_result_but_must_be_right_with_one(self):
        none = {'result': None, 'ok': False}
        checks = self.run_all(overrides={'BrokenAssert': none, 'WarnStart': none})
        self.assertEqual(dd.failures(checks), [])
        self.assertIn('BrokenAssert は、この版では結果が出なかった', ' '.join(c.name for c in checks))
        times = [D.INTERVAL * i for i in range(101)]
        full = {'result': {'time': times, 'T': [D.room_exact(x) for x in times]}, 'ok': True}       # 最後まで走ったなら、assert が効いていない
        self.assertEqual([c.name for c in dd.failures(self.run_all(overrides={'BrokenAssert': full}))], ['BrokenAssert は途中で止まる（最後の時刻が StopTime より前）', 'BrokenAssert の最後の T は 5 を超えない（止まる前の行だけ）'])
        zero = {'result': {'time': times, 'T': [D.room_exact(x) for x in times]}, 'ok': True}       # 初期値 0 で動いたなら、WarnStart の最初の行が 3 でない
        self.assertEqual([c.name for c in dd.failures(self.run_all(overrides={'WarnStart': zero}))][:1], ['WarnStart の最初の行の T（start を初期値に使う）'])

    def test_a_missing_column_is_a_failing_check_not_a_key_error(self):
        # CI の 1.27.2 の csv には、手元の版より列が少ないことがある（S258）。KeyError で止まらず、列の無さを言う Check が落ちて、残りの節は動く
        base = fake_runs()('diag', 'ConnOk')['result']
        res = {k: v for k, v in base.items() if k != 'wall.a.Q'}
        bad = dd.failures(self.run_all(overrides={'ConnOk': {'result': res}}))
        self.assertEqual(len(bad), 1)
        self.assertIn('wall.a.Q の列が無い', bad[0].name)
        self.assertIn('在る列', bad[0].name)

    def test_columns_that_the_1272_csv_does_not_have_are_not_required(self):
        # CI の 1.27.2（run 52446793682）の csv に無かった列。値がパラメータ 1 つにそのまま等しい変数は出ない（S261。原因は未確認）。落とさず、読める記録だけ
        gone = {'SingFixed': ['TA', 'TB'], 'ConnOk': ['wall.a.T', 'wall.b.T'], 'ConnForgot': ['wall.b.T']}
        base = fake_runs()
        overrides = {m: {'result': {k: v for k, v in base('diag', m)['result'].items() if k not in cols}} for m, cols in gone.items()}
        checks = self.run_all(overrides=overrides)
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(len(checks), len(self.run_all()))                      # 総数は変わらない（在れば値を見る、無ければ通る Check 1 つ）
        names = ' '.join(c.name for c in checks)
        for cols in gone.values():
            for col in cols:
                self.assertIn(f'{col} の列が無い（この版の csv には出ない', names)

    def test_columns_that_are_states_or_computed_are_required(self):
        # 計算を通った変数（QA・QB・熱流）が欠けたら、読める失敗になる
        for model, col in (('SingFixed', 'QA'), ('SingFixed', 'QB'), ('ConnForgot', 'right.p.Q'), ('ConnOk', 'left.p.Q')):
            res = {k: v for k, v in fake_runs()('diag', model)['result'].items() if k != col}
            bad = dd.failures(self.run_all(overrides={model: {'result': res}}))
            self.assertEqual(len(bad), 1, (model, col))
            self.assertIn(f'{col} の列が無い', bad[0].name)

    def test_the_optional_and_required_variables_are_the_ones_the_page_and_the_record_say(self):
        self.assertEqual(sorted(dd.DIAG_OPTIONAL_COLUMNS), ['ConnForgot', 'ConnOk', 'SingFixed'])
        self.assertEqual(dd.DIAG_OPTIONAL_COLUMNS['SingFixed'], ('TA', 'TB'))
        self.assertEqual(dd.DIAG_OPTIONAL_COLUMNS['ConnOk'], ('wall.a.T', 'wall.b.T'))
        self.assertEqual(dd.DIAG_OPTIONAL_COLUMNS['ConnForgot'], ('wall.b.T',))

    def test_a_missing_time_column_in_the_version_dependent_models_fails_without_a_key_error(self):
        times = [D.INTERVAL * i for i in range(101)]
        bad = dd.failures(self.run_all(overrides={'WarnStart': {'result': {'T': [D.room_exact(x, 3.0) for x in times]}, 'ok': True}}))
        self.assertEqual(len(bad), 1)
        self.assertIn('time の列が無い', bad[0].name)

    def test_an_unexpected_exception_in_one_section_is_one_failing_check_and_the_others_still_run(self):
        real = dd.diag_live_grow1
        with mock.patch.object(dd, 'diag_live_grow1', side_effect=ZeroDivisionError('boom')):
            with mock.patch.object(dd, 'run_language_model', fake_runs()):
                checks = dd.diag_live_all()
        bad = dd.failures(checks)
        self.assertEqual(len(bad), 1)
        self.assertIn('Grow1 は例外で止まった', bad[0].name)
        self.assertIn('ZeroDivisionError', bad[0].name)
        self.assertTrue(any(c.name == 'SingFixed の QA' for c in checks))     # 後ろの節は動いた
        self.assertTrue(callable(real))

    def test_the_notebook_cell_wraps_the_sections_with_guarded(self):
        text = (ROOT / 'src/marimo/dd_language_diag.py').read_text(encoding='utf-8')
        self.assertIn("dd.guarded('diag（版で変わる形）', dd.diag_live_version_dependent)", text)
        self.assertEqual(text.count('dd.diag_live_all()'), 1)

    def test_strict_asks_only_for_states_or_variables_decided_by_equations(self):
        # パラメータだけに束縛した変数の値は要求しない（S258）。要求する列は、状態の T と、式から決まる Q・T だけ
        asked = {'T', 'time', 'TA', 'TB', 'QA', 'QB', 'wall.a.Q', 'wall.b.Q', 'left.p.Q', 'right.p.Q', 'wall.a.T', 'wall.b.T'}
        for model, want in (('SingFixed', D.sing_exact()), ('ConnOk', D.conn_exact())):
            self.assertLessEqual(set(want), asked, model)

    def test_strict_does_not_depend_on_this_version_s_diagnostic_text(self):
        checks = self.run_all(overrides={'ReduceFull': {'diag': 'a different sentence', 'check_text': 'Class ReduceFull has 3 equation(s) and 4 variable(s).'}})
        self.assertEqual(dd.failures(checks), [])

    def test_the_record_agrees_with_the_exact_quantities(self):
        checks = dd.diag_record_checks()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreater(len(checks), 40)

    def test_the_lists_cover_every_model_once(self):
        self.assertEqual(sorted(dd.DIAG_GOOD + dd.DIAG_NO_RESULT + dd.DIAG_VERSION_DEPENDENT), MODELS)

    def test_no_result_models_are_the_ones_the_record_says_give_no_result(self):
        for m in dd.DIAG_NO_RESULT:
            self.assertFalse(DIAG[m]['produced_result'], m)
        for m in dd.DIAG_GOOD:
            self.assertTrue(DIAG[m]['produced_result'], m)


class NotebookClaims(unittest.TestCase):
    """ノートの地の文の主張を 1 つずつ（5.4）。"""

    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / 'src/marimo/dd_language_diag.py').read_text(encoding='utf-8')

    def test_the_stage_depends_on_the_kind_of_error(self):
        self.assertIn('壊れ方の種類ごとに出る段が違う', self.text)
        stages = {m: {k for k, v in DIAG[m]['stages'].items() if v} for m in ('BrokenSyntax', 'BrokenName', 'ReduceFull', 'SingSquare')}
        self.assertIn('load', stages['BrokenSyntax'])
        self.assertNotIn('load', stages['BrokenName'])
        self.assertIn('check', stages['BrokenName'])
        self.assertEqual(stages['ReduceFull'], {'sim'})
        self.assertEqual(stages['SingSquare'], {'sim'})

    def test_a_matching_smaller_than_the_counts_means_it_cannot_be_solved(self):
        self.assertIn('最大マッチングが数より小さければ解けない', self.text)
        for m in ('SingSquare', 'ConnDoubleFix'):
            s = D.structure(m)
            self.assertEqual(s['equations'], s['unknowns'])
            self.assertLess(s['matching'], s['equations'])
            self.assertFalse(DIAG[m]['produced_result'])

    def test_the_named_variable_is_one_of_the_candidates(self):
        self.assertIn('候補の 1 つにすぎない', self.text)
        self.assertIn('TW', D.structure('Grow3')['free_unknowns'])
        self.assertGreater(len(D.structure('Grow3')['free_unknowns']), 1)

    def test_a_forgotten_connection_changes_no_count_and_prints_nothing(self):
        self.assertIn('つなぎ忘れは、`flow` の 0 の式が足されるので式の数が変わらず、診断も出ない', self.text)
        self.assertEqual((DIAG['ConnForgot']['equations'], DIAG['ConnForgot']['variables']), (DIAG['ConnOk']['equations'], DIAG['ConnOk']['variables']))
        self.assertEqual(DIAG['ConnForgot']['diag'], '')

    def test_a_warning_leaves_a_result_and_start_is_used_as_the_initial_value(self):
        self.assertIn('警告が出ても結果は出る', self.text)
        self.assertIn('`start` が初期値に使われる', self.text)
        self.assertTrue(DIAG['WarnStart']['produced_result'])
        self.assertEqual(EXACT['WarnStart T_first_row'], 3)

    def test_shrinking_keeps_the_error_and_the_cut_removes_it(self):
        self.assertIn('誤りが消えた側に、原因は無い', self.text)
        self.assertIn('Too few', DIAG['ReduceMin']['diag'])
        self.assertNotIn('Too few', DIAG['ReduceCut']['diag'])

    def test_the_notebook_says_what_the_ci_version_did(self):
        self.assertIn('QA・QB・熱流は合った', self.text)
        self.assertIn('csv に列が無く、値は読めていない（原因は【未確認】）', self.text)
        self.assertNotIn('全部が 1.27.2 で通', self.text)
        prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertIn('after the merge into main', prov['not_run_with'])
        self.assertEqual(prov['omc'], DIAG['Grow1']['omc'])
        self.assertEqual(prov['explicit_run']['method'], 'dassl')


if __name__ == '__main__':
    unittest.main()
