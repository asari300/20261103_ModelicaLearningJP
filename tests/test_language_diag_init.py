"""Modelica 言語と道具の掘り下げ資料 diag の続き（L2-9 初期化の失敗を読む、L3-2 診断のフラグと版ごとの文面、S270）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- 初期条件の数え方（与えた条件 - 状態）が、記録の警告の語と同じ向きであること。厳密に決まる量（2 状態の固有値分解、4 次式の根、比例ヒーターの指数）が、別の計算と合うこと
- 記録（data/language-diag/init_*、手元の omc 1.28.0-dev.beta.2）が、ページの数字・診断の鍵の語と同じこと（主張ごとに 1 つ）
- 旗（-d=・-lv=）が結果の値を変えず、診断だけを足すこと
- 版の表（L3-2）の 1.27.2 の値が、data/language-ci-1272/ の写しと同じこと。引いた数字が、引かれた側（L1-5・L1-3・L2-4 の記録）の今の値と同じこと
- L1-5 の直し 2 点（BrokenAssert の 1.27.2 の行数、「は 5 に」の空白）
- 確かめる問い L2-9・L3-2 の形と、解答の数字の再計算
- ノートの STRICT の照合（omc なし、代役の結果で）
omc を動かすのは src/Modelica/language-experiments/diag/refresh_language_diag_init.py と、ノート src/marimo/dd_language_diag.py だけ。
"""
import contextlib
import csv
import importlib.util
import io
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
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import _dd_language as dd  # noqa: E402
import diag as D  # noqa: E402
import omc_run as O  # noqa: E402
import test_deep_dive_shape as shape  # noqa: E402

DATA = ROOT / 'data/language-diag'
CI = ROOT / 'data/language-ci-1272'
MO = ROOT / 'src/Modelica/language-experiments/diag'
PAGES = ROOT / 'book/deep-dive/language'
TOL = 1000 * D.TOLERANCE
RUN = '52487171643'
RUN2 = '52490696887'
RUN3 = '52495073518'


def read_rows(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def page(name):
    return (PAGES / name).read_text(encoding='utf-8')


def load_script(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CASES = {r['label']: r for r in read_rows(DATA / 'init_cases.csv')}
VALUES = {r['name']: float(r['value']) for r in read_rows(DATA / 'init_values.csv')}
DIAG = json.loads((DATA / 'init_diag.json').read_text(encoding='utf-8'))
T29 = page('l2-9-init-failures.md')
T32 = page('l3-2-diag-flags.md')
T15 = page('l1-5-read-diagnostics.md')
EXERCISES = PAGES / 'exercises/diag.md'
INIT_MODELS = ['InitAlg', 'InitFew', 'InitNonlin', 'InitOver', 'InitStart']


def param(model, name):
    return float(re.search(rf'parameter Real {name}\s*=\s*([\d.e+-]+)', (MO / f'{model}.mo').read_text(encoding='utf-8')).group(1))


def ci_rows(name):
    return read_rows(CI / name)


def ci_text(name, model):
    return '\n'.join(r['text'] for r in ci_rows(name) if r['model'] == model)


def sim(label):
    return DIAG[label]['stages']['sim']


class Models(unittest.TestCase):
    def test_the_five_models_use_msl_410_only_and_have_the_same_experiment(self):
        files = sorted(p.stem for p in MO.glob('Init*.mo'))
        self.assertEqual(files, INIT_MODELS)
        for m in files:
            text = (MO / f'{m}.mo').read_text(encoding='utf-8')
            self.assertRegex(text, r'uses\(Modelica\(version\s*=\s*"4\.1\.0"\)\)', m)
            self.assertRegex(text, r'experiment\(StartTime\s*=\s*0,\s*StopTime\s*=\s*20000,\s*Tolerance\s*=\s*1e-10,\s*Interval\s*=\s*200\)', m)
            self.assertNotIn('Modelica.', text, m)

    def test_the_constants_of_the_python_module_are_those_of_the_models(self):
        for name, value in (('CA', D.CA), ('CW', D.CW), ('GAW', D.GAW), ('GWo', D.GWO), ('Tout', D.T_OUT), ('Q', D.Q_IN)):
            self.assertEqual(param('InitFew', name), value, name)
        for name, value in (('C', D.C), ('Gr', D.NL_GR), ('Gc', D.NL_GC), ('Tout', D.NL_TOUT), ('Q', D.NL_Q)):
            self.assertEqual(param('InitNonlin', name), value, name)
        for name, value in (('C', D.C), ('G', D.G), ('Tout', D.T_OUT), ('Tset', D.AL_TSET), ('Kp', D.AL_KP)):
            self.assertEqual(param('InitAlg', name), value, name)
        for m in ('InitOver', 'InitStart'):
            for name, value in (('C', D.C), ('G', D.G), ('Tout', D.T_OUT), ('Q', D.Q)):
                self.assertEqual(param(m, name), value, (m, name))

    def test_the_start_values_and_fixed_flags_are_what_the_page_says(self):
        def src(m):
            return re.sub(r'\s+', ' ', (MO / f'{m}.mo').read_text(encoding='utf-8'))
        self.assertIn('TA(start = 3, fixed = true)', src('InitFew'))
        self.assertIn('TW(start = 8', src('InitFew'))
        self.assertIn('T(start = 0, fixed = true)', src('InitOver'))
        self.assertIn('initial equation der(T) = 0;', src('InitOver'))
        self.assertIn('Qh(start = 0, fixed = true)', src('InitAlg'))
        self.assertIn('T(start = 3', src('InitStart'))
        self.assertIn('initial equation T = 0;', src('InitStart'))
        self.assertIn('T(start = 300', src('InitNonlin'))


def rk4(f, x, t_end, h):
    t = 0.0
    while t < t_end - 1e-9:
        k1 = f(x)
        k2 = f([a + h / 2 * b for a, b in zip(x, k1)])
        k3 = f([a + h / 2 * b for a, b in zip(x, k2)])
        k4 = f([a + h * b for a, b in zip(x, k3)])
        x = [a + h / 6 * (b + 2 * c + 2 * d + e) for a, b, c, d, e in zip(x, k1, k2, k3, k4)]
        t += h
    return x


class ExactQuantities(unittest.TestCase):
    def test_the_two_state_solution_agrees_with_a_runge_kutta_integration_at_several_times(self):
        def f(x):
            return list(D.two_state_derivatives(*x))
        for t in (1000.0, 5000.0, 20000.0):
            x = rk4(f, [3.0, 8.0], t, 5.0)
            got = D.two_state_exact(t, 3.0, 8.0)
            self.assertAlmostEqual(got[0], x[0], delta=1e-6, msg=t)
            self.assertAlmostEqual(got[1], x[1], delta=1e-6, msg=t)

    def test_the_two_state_solution_starts_at_the_given_values_and_goes_to_the_steady_state(self):
        a, w = D.two_state_exact(0.0, 3.0, 8.0)
        self.assertAlmostEqual(a, 3.0, places=12)
        self.assertAlmostEqual(w, 8.0, places=12)
        a, w = D.two_state_exact(1e9, 3.0, 8.0)
        da, dw = D.two_state_derivatives(a, w)
        self.assertLess(max(abs(da), abs(dw)), 1e-12)
        da, dw = D.two_state_derivatives(3.0, 8.0)
        self.assertAlmostEqual(da, 0.005, places=12)
        self.assertAlmostEqual(dw, -0.00074, places=12)

    def test_the_nonlinear_initial_equation_has_two_real_roots_that_are_zeros_of_the_residual(self):
        lo, hi = D.nonlin_roots()
        self.assertLess(lo, 0)
        self.assertGreater(hi, 0)
        for r in (lo, hi):
            self.assertAlmostEqual(D.nonlin_residual(r), 0.0, delta=1e-9)
        signs = [D.nonlin_residual(t / 10.0) > 0 for t in range(-20000, 20001)]         # f is concave: at most two zeros
        self.assertEqual(sum(1 for a, b in zip(signs, signs[1:]) if a != b), 2)

    def test_with_the_heater_at_minus_1000_w_the_maximum_of_the_residual_is_negative_so_there_is_no_real_root(self):
        top = max(D.nonlin_residual(t / 100.0, -1000.0) for t in range(-30000, 30001))
        self.assertLess(top, 0)
        self.assertAlmostEqual(D.nonlin_max_residual(-1000.0), top, delta=0.01)
        self.assertEqual(D.nonlin_roots(-1000.0), [])
        self.assertAlmostEqual(-(D.NL_GC / (4 * D.NL_GR)) ** (1 / 3), -107.7217, places=3)

    def test_the_proportional_heater_solution_satisfies_the_balance_and_goes_to_the_steady_state(self):
        h = 1e-3
        for t in (100.0, 3000.0, 15000.0):
            T, Qh = D.alg_exact(t)
            dT = (D.alg_exact(t + h)[0] - D.alg_exact(t - h)[0]) / (2 * h)
            self.assertAlmostEqual(D.C * dT, Qh + D.G * (D.T_OUT - T), delta=1e-6)
            self.assertAlmostEqual(Qh, D.AL_KP * (D.AL_TSET - T), places=9)
        self.assertEqual(D.alg_exact(0.0), (0.0, 2000.0))
        self.assertAlmostEqual(D.alg_exact(1e9)[0], 2000.0 / 150.0, places=9)

    def test_the_steady_state_of_the_room_of_initover_is_10(self):
        self.assertEqual(D.Q / D.G + D.T_OUT, 10.0)


class CountingConditions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.refresh = load_script(MO / 'refresh_language_diag_init.py')

    def test_the_rule_gives_the_difference_of_every_recorded_case(self):
        for label, r in CASES.items():
            model, _mods, edits, _opt, _fl = self.refresh.CASES[label]
            b = D.init_balance_of(model, edits)
            self.assertEqual((int(r['states']), int(r['given']), int(r['difference'])), (b['states'], b['given'], b['difference']), label)

    def test_the_differences_of_the_page_table(self):
        want = {'few': -1, 'few_fixed': 0, 'over': 1, 'over_start10': 1, 'over_free': 0, 'alg': 1, 'alg_free': 0, 'alg_tfree': 0, 'start': 0, 'start_fixed': 1, 'nl': 0}
        for label, diff in want.items():
            self.assertEqual(int(CASES[label]['difference']), diff, label)

    def test_a_state_is_a_variable_with_der_and_a_given_condition_is_fixed_true_or_an_initial_equation(self):
        b = D.init_balance_of('InitFew')
        self.assertEqual((b['states'], b['given']), (2, 1))
        b = D.init_balance_of('InitOver')
        self.assertEqual((b['states'], b['given']), (1, 2))
        b = D.init_balance_of('InitAlg')
        self.assertEqual((b['states'], b['given']), (1, 2))
        self.assertEqual(D.init_balance('model M\n Real x;\nequation\n der(x) = 1;\ninitial equation\n x = 0;\n der(x) = 1;\nannotation(experiment(StopTime = 1));\nend M;\n')['given'], 2)

    def test_the_warning_words_follow_the_sign_of_the_difference(self):
        for label, r in CASES.items():
            diff = int(r['difference'])
            self.assertEqual(r['says_not_fully'] == 'True' or r['says_assuming_fixed'] == 'True', diff < 0, label)
            self.assertEqual(r['says_over'] == 'True' or r['says_redundant'] == 'True', diff > 0, label)

    def test_inconsistent_is_said_exactly_when_the_given_conditions_contradict(self):
        said = {l for l, r in CASES.items() if r['says_inconsistent'] == 'True'}
        self.assertEqual(said, {'over', 'over_d', 'over_lv', 'alg', 'start_fixed'})
        self.assertEqual((CASES['over_start10']['says_over'], CASES['over_start10']['has_result'], CASES['over_start10']['says_inconsistent']), ('True', 'True', 'False'))

    def test_which_cases_give_a_result(self):
        no_result = {l for l, r in CASES.items() if r['has_result'] == 'False'}
        self.assertEqual(no_result, {'over', 'over_d', 'over_lv', 'nl_none', 'nl_none_nls', 'nl_none_init', 'alg', 'start_fixed'})

    def test_the_check_passes_and_counts_equal_for_every_run_and_do_not_count_the_initial_conditions(self):
        for label, r in CASES.items():
            self.assertEqual(r['equations'], r['variables'], label)
            self.assertEqual(int(r['equations']), dd.DI_COUNTS[r['model']], label)
            self.assertIn('completed successfully', DIAG[label]['check_text'], label)
        self.assertEqual(CASES['over']['equations'], '1')


class Records(unittest.TestCase):
    def test_the_first_rows_are_the_given_conditions_and_the_errors_are_below_the_tolerance(self):
        for label in ('few', 'few_fixed', 'few_d', 'few_lv'):
            self.assertEqual((VALUES[f'{label} TA_first'], VALUES[f'{label} TW_first']), (3.0, 8.0), label)
            da, dw = D.two_state_derivatives(3.0, 8.0)
            self.assertAlmostEqual(VALUES[f'{label} der_TA_first'], da, places=9)
            self.assertAlmostEqual(VALUES[f'{label} der_TW_first'], dw, places=9)
            self.assertLess(VALUES[f'{label} max_error_vs_exact_all_rows'], TOL, label)
        self.assertEqual((VALUES['over_free T_first'], VALUES['over_start10 T_first']), (10.0, 10.0))
        self.assertEqual((VALUES['over_free max_T_minus_10_all_rows'], VALUES['over_start10 max_T_minus_10_all_rows']), (0.0, 0.0))
        self.assertEqual((VALUES['alg_free T_first'], VALUES['alg_free Qh_first']), (0.0, 2000.0))
        self.assertAlmostEqual(VALUES['alg_free der_T_first'], 0.01, places=9)
        self.assertLess(VALUES['alg_free max_error_T_vs_exact_all_rows'], TOL)
        self.assertEqual(VALUES['start T_first'], 0.0)
        self.assertLess(VALUES['start max_error_vs_exact_T0_0_all_rows'], TOL)

    def test_the_flags_do_not_change_the_values(self):
        for k in ('TA_first', 'TW_first', 'TA_last', 'TW_last'):
            self.assertEqual({VALUES[f'{label} {k}'] for label in ('few', 'few_fixed', 'few_d', 'few_lv')}, {VALUES[f'few {k}']}, k)

    def test_the_two_roots_are_the_ones_omc_chose_for_start_300_and_start_minus_300(self):
        lo, hi = D.nonlin_roots()
        self.assertAlmostEqual(VALUES['nl T_first'], hi, delta=1e-6)
        self.assertAlmostEqual(VALUES['nl_neg T_first'], lo, delta=1e-6)
        self.assertEqual((round(VALUES['nl T_first'], 4), round(VALUES['nl_neg T_first'], 4)), (299.3147, -324.9332))
        self.assertLess(abs(VALUES['nl residual_of_T_first']), 1e-6)
        self.assertLess(abs(VALUES['nl_neg residual_of_T_first']), 1e-6)
        self.assertEqual((VALUES['nl T_max_minus_min_all_rows'], VALUES['nl_neg T_max_minus_min_all_rows']), (0.0, 0.0))
        self.assertAlmostEqual(VALUES['nl max_residual_for_Q_minus_1000'], D.nonlin_max_residual(-1000.0), places=4)

    def test_the_contradiction_lines_show_the_difference_between_start_and_the_steady_value(self):
        self.assertIn('0 != -10 = $START.T - T', DIAG['over']['sim_messages'])
        self.assertEqual(0.0 - (D.Q / D.G + D.T_OUT), -10.0)
        self.assertIn('0 != -20 = $START.T - T', DIAG['alg']['sim_messages'])
        self.assertEqual(0.0 - (D.AL_TSET - 0.0 / D.AL_KP), -20.0)
        self.assertEqual((VALUES['alg_tfree T_first'], VALUES['alg_tfree Qh_first']), (D.AL_TSET, 0.0))
        self.assertIn('0 != 3 = T', DIAG['start_fixed']['sim_messages'])

    def test_the_inconsistent_line_is_in_the_run_messages_and_the_warnings_are_in_the_translation(self):
        for label in ('over', 'alg', 'start_fixed'):
            self.assertIn('The initialization problem is inconsistent due to the following equation', DIAG[label]['sim_messages'], label)
            self.assertIn('Error in initialization. Storing results and exiting.', DIAG[label]['sim_messages'], label)
            self.assertIn('The initial conditions are over specified.', sim(label), label)
        self.assertIn('The initial conditions are not fully specified.', sim('few'))
        self.assertNotIn('inconsistent', DIAG['over_start10']['sim_messages'])

    def test_the_translation_of_a_model_with_no_initialization_problem_has_no_diagnostic(self):
        for label in ('few_fixed', 'over_free', 'alg_free', 'alg_tfree', 'start', 'nl'):
            self.assertEqual(sim(label).strip(), '', label)

    def test_the_compile_flag_names_the_variable_and_the_run_flag_does_not(self):
        self.assertIn('Assuming fixed start value for the following 1 variables:', sim('few_d'))
        self.assertIn('TW:VARIABLE(start = 8.0 fixed = true )', sim('few_d'))
        self.assertNotIn('TW', DIAG['few_lv']['sim_messages'])
        self.assertNotIn('TW', sim('few') + DIAG['few']['sim_messages'])
        self.assertIn('The initial conditions are not fully specified.', sim('few_lv'))
        self.assertNotIn('not fully specified', sim('few_d'))
        self.assertIn('The following 1 initial equations are redundant', sim('over_d'))
        self.assertNotIn('redundant', sim('over'))

    def test_the_run_flags_add_lines_to_the_messages_and_the_errors_are_there_without_the_flag(self):
        self.assertNotIn('### START INITIALIZATION ###', DIAG['over']['sim_messages'])
        for label in ('over_lv', 'few_lv', 'nl_none_init'):
            self.assertIn('### START INITIALIZATION ###', DIAG[label]['sim_messages'], label)
        self.assertRegex(DIAG['over']['sim_messages'], r'LOG_INIT\s+\| error\s+\| The initialization problem is inconsistent')
        self.assertRegex(DIAG['over_lv']['sim_messages'], r'LOG_INIT\s+\| error\s+\| The initialization problem is inconsistent')
        self.assertNotIn('Solution status', DIAG['nl_none']['sim_messages'])
        self.assertIn('Solution status', DIAG['nl_none_nls']['sim_messages'])

    def test_the_nonlinear_failure_has_no_diagnostic_in_translation_and_the_iteration_ends_at_the_maximum_of_the_residual(self):
        self.assertEqual(sim('nl_none').strip(), '')
        for key in ('Solving non-linear system 3 failed at time=0.', 'simulation terminated by an assertion at initialization'):
            self.assertIn(key, DIAG['nl_none']['sim_messages'])
        nls = DIAG['nl_none_nls']['sim_messages']
        self.assertIn('Solution status: FAILED', nls)
        self.assertIn('4418', nls)
        self.assertIn('-107.7376', nls)
        self.assertIn('Solution status: SOLVED', DIAG['nl_nls']['sim_messages'])

    def test_the_start_value_hint_of_the_failed_run_names_t_although_there_is_no_root(self):
        msg = DIAG['nl_none_init']['sim_messages']
        self.assertIn('Real T(start=300', msg)
        self.assertEqual(D.nonlin_roots(-1000.0), [])

    def test_nothing_machine_specific_is_kept(self):
        for name in ('init_diag.json', 'init_cases.csv', 'init_values.csv', 'provenance_s270.json'):
            text = (DATA / name).read_text(encoding='utf-8')
            for bad in ('/home/', '/tmp/', 'jenkins', 'lang_'):
                self.assertNotIn(bad, text, (name, bad))
        self.assertNotRegex(json.dumps(DIAG), r'run_\w+\.c:\d+')

    def test_the_provenance_says_the_models_are_not_run_on_1272(self):
        prov = json.loads((DATA / 'provenance_s270.json').read_text(encoding='utf-8'))
        self.assertIn('1.28.0-dev.beta.2', prov['omc'])
        self.assertIn('1.27.2', prov['not_run_with'])
        self.assertEqual(prov['explicit_run']['method'], 'dassl')
        self.assertIn(f'{len(CASES)} runs', prov['models'])
        self.assertEqual({r['omc'] for r in DIAG.values()}, {prov['omc']})


class PageL29(unittest.TestCase):
    def test_the_size_and_the_form(self):
        n = shape.prose_chars(T29)
        self.assertGreaterEqual(n, 2500)
        self.assertLessEqual(n, 4000)      # S278: the upper limit of the series is 4000 (the writer's 3900 was a margin that the audit used)
        for s in ('## 初期条件は数えられる', '## 数値例（この教材で実行したもの）', '## よくある誤り', '## もっと深く', '## 出典', '[316]'):
            self.assertIn(s, T29)

    def test_the_table_rows_are_the_records(self):
        rows = re.findall(r'^\| (`Init\w+`(?:（`[^`]+`）)?) \| ([+-]?\d) \| (.+?) \| (.+?) \|$', T29, re.M)
        self.assertEqual(len(rows), 11)
        by = {(r['model'], r['mods']): r for r in CASES.values() if not r['options'] and not r['flags']}
        for name, diff, words, result in rows:
            m = re.match(r'`(\w+)`(?:（`([^`]+)`）)?$', name)
            r = by[(m.group(1), m.group(2) or '')]
            self.assertEqual(int(diff.replace('+', '')), int(r['difference']), name)
            self.assertEqual(result.startswith('出る'), r['has_result'] == 'True', name)
            self.assertEqual('not fully specified' in words, r['says_not_fully'] == 'True', name)
            self.assertEqual('over specified' in words, r['says_over'] == 'True', name)
            self.assertEqual('inconsistent' in words, r['says_inconsistent'] == 'True', name)

    def test_the_numbers_of_the_text_are_those_of_the_records(self):
        self.assertIn('（299.3147 K と -324.9332 K）', T29)
        self.assertEqual((round(D.nonlin_roots()[1], 4), round(D.nonlin_roots()[0], 4)), (299.3147, -324.9332))
        self.assertIn('f の最大値が -107.3', T29)
        self.assertEqual(round(D.nonlin_max_residual(-1000.0), 1), -107.3)
        self.assertIn('反復が 4418 回', T29)
        self.assertIn('最後の T は -107.7', T29)
        self.assertIn('`InitFew` が 6.8e-9、`InitAlg`（`Qh(fixed=false)`）が 6.2e-9、`InitStart` が 4.8e-9', T29)
        self.assertEqual(f"{VALUES['few max_error_vs_exact_all_rows']:.1e}", '6.8e-09')
        self.assertEqual(f"{VALUES['alg_free max_error_T_vs_exact_all_rows']:.1e}", '6.2e-09')
        self.assertEqual(f"{VALUES['start max_error_vs_exact_T0_0_all_rows']:.1e}", '4.8e-09')
        self.assertIn('`Qh` の最初の行は式が決めた 2000、`der(T)` は 0.01', T29)
        self.assertIn('`TW` の最初の行は `start` の 8 でした', T29)
        self.assertIn('T の最初の行は 0 で、3 は使われません', T29)

    def test_the_diagnostics_it_quotes_are_in_the_records(self):
        for label, key in (('few', 'The initial conditions are not fully specified.'), ('few_d', 'Assuming fixed start value for the following 1 variables:'),
                           ('over', 'The initial conditions are over specified.'),
                           ('over', 'The initialization problem is inconsistent due to the following equation: 0 != -10 = $START.T - T'),
                           ('alg', '0 != -20 = $START.T - T'), ('start_fixed', '0 != 3 = T'), ('nl_none', 'Solving non-linear system 3 failed at time=0.'),
                           ('nl_none', 'simulation terminated by an assertion at initialization'), ('nl_none_nls', 'Solution status: FAILED')):
            self.assertIn(key, T29, key)
            self.assertIn(key, sim(label) + DIAG[label]['sim_messages'], (label, key))

    def test_the_claims_of_the_sections(self):
        for s in ('与えた条件の数は `fixed = true` を付けた連続の変数の数と、`initial equation` の式の数の和', '`over specified` の警告は残りますが、結果は出て、T は 10 のまま動きません',
                  '冗長か矛盾かは `inconsistent` の行で見分けます', '解が無いので、`start` を変えても直りません', '名指しされた変数は原因とは限りません', '`0 != 3 = T` で結果が出ません',
                  '実数の解が 2 つあります'):
            self.assertIn(s, T29)
        self.assertEqual(len(D.nonlin_roots()), 2)

    def test_it_says_the_new_models_were_not_run_on_1272_and_marks_the_unconfirmed(self):
        # S278: run 52511427736 ran the five models on 1.27.2; what is still not run there is said (the tables of the audit are local only)
        self.assertIn('CI の 1.27.2 でも 5 本は動き', T29)
        self.assertIn('足し方を変えた表と境目の実験は手元だけで、1.27.2 では未実行', T29)
        self.assertNotIn('この 5 本は CI の 1.27.2 で未実行', T29)
        self.assertIn('8.6.1', T29)
        self.assertIn('【未確認】', T29)

    def test_the_links_and_the_commands_exist(self):
        for rel in ('../solvers/l1-9-initialization.md', 'l1-5-read-diagnostics.md', 'l3-2-diag-flags.md', 'l2-8-singular-systems.md', 'exercises/diag.md'):
            self.assertTrue((PAGES / rel).is_file(), rel)
            self.assertIn(f']({rel})', T29)
        self.assertIn('python3 src/Modelica/language-experiments/diag/refresh_language_diag_init.py', T29)
        self.assertIn('tests.test_language_diag_init', T29)


class PageL32(unittest.TestCase):
    def test_the_size_and_the_form(self):
        n = shape.prose_chars(T32)
        self.assertGreaterEqual(n, 2500)
        self.assertLessEqual(n, 3900)
        for s in ('## 診断が出る 3 つの場所', '## 版で変わる診断', '## 数値例（この教材で実行したもの）', '## よくある誤り', '## もっと深く', '## 出典', '[310]', '[322]', '[1227]'):
            self.assertIn(s, T32)

    def test_the_flag_table_is_the_records(self):
        self.assertIn('`-d=initialization` は `TW` を挙げる。`-lv=LOG_INIT` は初期化の開始と終わりの行だけで、変数名は無い', T32)
        self.assertIn('反復 4418 回と `FAILED`', T32)
        self.assertIn('`-lv=LOG_INIT` は `no suitable start values` の警告', T32)
        self.assertIn('旗は結果の値を変えません', T32)
        self.assertIn('TW:VARIABLE', sim('few_d'))
        self.assertIn('have no suitable start values', DIAG['nl_none_init']['sim_messages'])

    def test_the_version_table_row_by_row(self):
        new = json.loads((DATA / 'diag.json').read_text(encoding='utf-8'))
        # the count line
        self.assertIn('| 検査の数の行（`Grow1`） | `The model is globally balanced with 1 equation(s) and variable(s).` | `Class Grow1 has 1 equation(s) and 1 variable(s).` |', T32)
        self.assertIn('Class Grow1 has 1 equation(s) and 1 variable(s).', ci_text('diag_run52452157985.csv', 'Grow1'))
        self.assertIn('The model is globally balanced with 1 equation(s) and variable(s).', new['Grow1']['check_text'])
        # SingFew
        self.assertIn('| `SingFew` の検査 | 数の行のあとに `Error: The model has 1 equation(s) too few.` | 数の行だけ。`Too few equations` は翻訳の段（両版）で出る |', T32)
        self.assertIn('Error: The model has 1 equation(s) too few.', new['SingFew']['check_text'])
        self.assertIn('Too few equations', new['SingFew']['stages']['sim'])
        old = ci_text('diag_run52452157985.csv', 'SingFew')
        self.assertIn('Too few equations', old)
        self.assertNotIn('equation(s) too few', old)
        # BrokenAssert
        ba = ci_text(f'values_run{RUN}.csv', 'BrokenAssert')
        self.assertIn('| `BrokenAssert` | 14 行・最後の時刻 2600 s | 14 行・2600 s。`assert` の文はログに無い |', T32)
        self.assertEqual(re.match(r'rows: (\d+), last time: ([\d.]+)', ba).groups(), ('14', '2600.0'))
        exact = {r['name']: float(r['value']) for r in read_rows(DATA / 'exact.csv')}
        self.assertEqual((exact['BrokenAssert rows'], exact['BrokenAssert last_time']), (14.0, 2600.0))
        self.assertNotIn('assertion has been violated', ci_text('diag_run52452157985.csv', 'BrokenAssert'))
        # BrokenLoop
        self.assertEqual(re.match(r'rows: (\d+), last time: ([\d.]+)', ci_text(f'values_run{RUN}.csv', 'BrokenLoop')).groups(), ('8', '500.0'))
        counts = {r['model']: r for r in read_rows(ROOT / 'data/language-events/counts.csv')}
        self.assertEqual(float(counts['BrokenLoop']['last_time']), 600.0)
        self.assertIn('| `BrokenLoop` | 結果は 600 s の行まで | 結果は 8 行で、500 s まで |', T32)
        # StepTimeIf
        self.assertIn('| `StepTimeIf` の `LOG_STATS` | 状態事象 0・時間事象 1 | 状態事象 1・時間事象 0 |', T32)
        stats = ci_text('diag_run52464546783.csv', 'StepTimeIf')
        self.assertRegex(stats, r'1 state events?, 0 time events?')
        # FnHoldExt
        self.assertIn('| `FnHoldExt`（`derivative` の無い外部関数） | 翻訳で止まる（`is non-existent`） | 止まらず、`Q` が最大 112.259 W ずれる |', T32)
        hold = ci_text(f'values_run{RUN}.csv', 'FnHoldExt')
        self.assertIn('max |Q - exact|: 112.259', hold)
        # BrokenFinalRedeclare: the 1.27.2 value of run 52490696887 against the L2-4 records
        self.assertIn('`final` を無視して置換が効く（`room.T` の最後は 9.17915001 K。置換が無視されたなら 9.93262053 K）', T32)
        line = ci_text(f'values_run{RUN2}.csv', 'BrokenFinalRedeclare.Use')
        self.assertEqual(line, 'room.T last: 9.17915001, redeclare took effect: 9.17915001, redeclare ignored: 9.93262053')
        inner = {(r['model'], r['column']): r for r in read_rows(ROOT / 'data/language-names/inner.csv')} if 'column' in read_rows(ROOT / 'data/language-names/inner.csv')[0] else {}
        if inner:
            took = float(inner[('InnerLab.Redeclared', 'roomB.T')][[k for k in inner[('InnerLab.Redeclared', 'roomB.T')] if k not in ('model', 'column')][0]])
            self.assertEqual(took, 9.17915001)
        self.assertTrue(any(r[0] == 'InnerLab.Redeclared' and r[1] == 'roomB.T' and r[2] == '9.17915001' for r in csv.reader(open(ROOT / 'data/language-names/inner.csv', encoding='utf-8'))))
        self.assertTrue(any(r[0] == 'InnerLab.Redeclared' and r[1] == 'roomA.T' and r[2] == '9.93262053' for r in csv.reader(open(ROOT / 'data/language-names/inner.csv', encoding='utf-8'))))
        local = json.loads((ROOT / 'data/language-names/diag.json').read_text(encoding='utf-8'))['BrokenFinalRedeclare.Use']
        self.assertFalse(local['produced_result'])
        self.assertIn('Redeclaration of final component wall is not allowed.', json.dumps(local))
        self.assertIn('| `BrokenFinalRedeclare` | 検査が `Redeclaration of final component wall is not allowed.` で失敗 |', T32)
        ci_names = ci_text('diag_run52470382787.csv', 'BrokenFinalRedeclare.Use')
        self.assertIn('Check of BrokenFinalRedeclare.Use completed successfully.', ci_names)
        self.assertNotIn('Redeclaration of final', ci_names)
        # UnitBadOff: the same warning, a different way of writing the expression (the rule: do not compare the position and the way an expression is written)
        self.assertIn('| `UnitBadOff`（単位の検査の旗なし） | 検査で `INCONSISTENT due to specified unit information` の警告。式は `Kp*(Tset - T)` | 同じ警告で、式は `Kp * (Tset - T)`。旗なしでも出る理由は【未確認】 |', T32)
        unit = ci_text(f'values_run{RUN3}.csv', 'UnitBadOff')
        self.assertIn('Warning: The following equation is INCONSISTENT due to specified unit information: Q = Kp * (Tset - T) + Tset', unit)
        local_unit = json.loads((ROOT / 'data/language-annot/diag.json').read_text(encoding='utf-8'))['UnitBadOff']
        self.assertIn('INCONSISTENT due to specified unit information: Q = Kp*(Tset - T) + Tset', local_unit['diag'])
        self.assertIn('completed successfully with 2 warning(s)', local_unit['check_text'])
        # SingFixed columns, ConnDoubleFix
        self.assertIn('| `SingFixed` の `TA`・`TB` | 結果の csv に列がある | 列が無い |', T32)
        self.assertIn('columns: time, QA, QB', ci_text('diag_run52452157985.csv', 'SingFixed'))
        self.assertNotIn(' TA', ci_text('diag_run52452157985.csv', 'SingFixed').split('columns:')[1].splitlines()[0])
        self.assertIn('| `ConnDoubleFix` | `Found equation without time-dependent variables` | 同じ |', T32)
        for text in (ci_text('diag_run52452157985.csv', 'ConnDoubleFix'), new['ConnDoubleFix']['stages']['sim']):
            self.assertIn('Found equation without time-dependent variables', text)

    def test_the_rules_for_quoting_a_text_of_a_version(self):
        for s in ('位置、括弧の中の式の書き方（`C*der(T)` と `C * der(T)`）、周りの行は版で変わるので照合しません', 'ログに無いことは出さなかった証拠になりません',
                  '手元の版が止める・警告するモデルは、ほかの版で結果が出たときの値を、CI のログへ出すだけにします', '引く側の数字は引かれた側の今の値と試験で照合します'):
            self.assertIn(s, T32)
        self.assertIn('| `BrokenDerInWhen` の文 | `C*der(T)` | `C * der(T)` |', page('l1-3-discrete-events.md'))

    def test_the_log_format_is_the_notebook_one(self):
        src = (ROOT / 'src/marimo/_dd_language.py').read_text(encoding='utf-8')
        self.assertIn('print(f\'LANG-DIAG|{label}|{line.rstrip().replace("Error:", "Error -")}\')', src)
        self.assertIn('`Error:` は `Error -` に替えて出ます', T32)

    def test_the_scripting_text_is_what_the_manual_says_and_the_remaining_is_marked_unconfirmed(self):
        self.assertIn('`setCommandLineOptions("-d=initialization")`', T32)
        self.assertIn('【未確認】`-d=` の旗の全体', T32)
        self.assertIn('ほかの旗は手元だけです', T32)      # S278: three flag runs were run on 1.27.2 (run 52511427736), the others are local only
        self.assertNotIn('旗の文面は CI の 1.27.2 で未実行', T32)
        self.assertTrue((PAGES / '../optimization/l3-2-fmi-flags.md').is_file())
        self.assertIn('](../optimization/l3-2-fmi-flags.md)', T32)

    def test_the_runs_it_cites_are_in_the_ledger_and_the_copies(self):
        runs = {r['run']: r for r in read_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        cited = re.findall(r'(\d{11})', T32.split('- 確認日')[1].splitlines()[0])
        self.assertEqual(len(cited), 8)      # S278: 52433045849 and 52441958705 have no row of this page (arrays only), they are dropped
        self.assertEqual(cited, sorted(cited))
        self.assertIn(RUN, cited)
        self.assertIn(RUN2, cited)
        self.assertIn(RUN3, cited)
        provenance = (CI / 'provenance.md').read_text(encoding='utf-8')
        for n in cited:
            self.assertIn(n, runs, n)
            self.assertIn(n, provenance, n)


class L15Fixes(unittest.TestCase):
    def test_no_japanese_character_touches_an_ascii_digit_in_the_fixed_phrase(self):
        self.assertNotRegex(T15, r'[ぁ-んァ-ヶ一-龥]5 に')
        self.assertNotIn('は5 に', T15)

    def test_the_prose_of_l1_5_did_not_grow(self):
        # S287: 3995 -> 4000（章の上限）。`Error:` の言い切りに、監査の反例（初期条件の Error: で結果が出る）の除外を足し、重なっていた 1 文と言い回しを縮めて 3998
        self.assertLessEqual(shape.prose_chars(T15), 4000)

    def test_the_1272_rows_of_broken_assert_are_a_fact_now(self):
        ba = next(r['text'] for r in ci_rows(f'values_run{RUN}.csv') if r['model'] == 'BrokenAssert')
        self.assertEqual(ba, 'rows: 14, last time: 2600.0, last T: 4.779542230744856')
        body, _, sources = T15.partition('## 出典')
        self.assertIn('14 行で、最後の時刻は 2600 s、最後の T は 4.7795422（手元と行数・時刻が同じ）', body)
        self.assertIn(f'run {RUN}', sources)
        self.assertNotIn(RUN, body)
        self.assertNotIn('次の run のログで読める', T15)
        self.assertIn('出したかは分からない', T15)
        exact = {r['name']: float(r['value']) for r in read_rows(DATA / 'exact.csv')}
        self.assertEqual((exact['BrokenAssert rows'], exact['BrokenAssert last_time']), (14.0, 2600.0))
        self.assertLess(abs(exact['BrokenAssert last_T'] - 4.779542230744856), 1e-8)


class CiLedgerAndCopy(unittest.TestCase):
    def test_the_values_copies_have_the_rows_and_the_runs_are_in_the_ledger(self):
        rows = ci_rows(f'values_run{RUN}.csv')
        self.assertEqual([r['model'] for r in rows], ['FnHoldExt', 'BrokenAssert', 'ThermoNoInit', 'BrokenLoop'])
        self.assertEqual(rows[2]['text'], 'rows: 202, last time: 20000.0, T max: 0.0')
        rows2 = ci_rows(f'values_run{RUN2}.csv')
        self.assertEqual([r['model'] for r in rows2], ['FnHoldExt', 'BrokenAssert', 'ThermoNoInit', 'BrokenLoop', 'BrokenFinalRedeclare.Use'])
        self.assertEqual([r['text'] for r in rows2[:4]], [r['text'] for r in rows])           # the same values in two runs
        runs = {r['run']: r for r in read_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        self.assertEqual((runs[RUN]['sha'], runs[RUN]['conclusion'], runs[RUN]['jobs'], runs[RUN]['jobs_not_success']), ('d731e01', 'success', '15', ''))
        self.assertEqual((runs[RUN2]['sha'], runs[RUN2]['conclusion'], runs[RUN2]['jobs'], runs[RUN2]['jobs_not_success']), ('06be1e6', 'success', '15', ''))
        rows3 = ci_rows(f'values_run{RUN3}.csv')
        self.assertEqual([r['model'] for r in rows3], [r['model'] for r in rows2] + ['UnitBadOff'])
        self.assertEqual([r['text'] for r in rows3[:5]], [r['text'] for r in rows2])
        self.assertEqual((runs[RUN3]['sha'], runs[RUN3]['conclusion'], runs[RUN3]['jobs'], runs[RUN3]['jobs_not_success']), ('8fe8538', 'success', '15', ''))
        for n in (RUN, RUN2, RUN3):
            jobs = [r for r in read_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if r['run'] == n]
            self.assertEqual(len(jobs), 15, n)
            self.assertTrue(all(j['conclusion'] == 'success' for j in jobs), n)
            self.assertEqual([j['job'] for j in jobs], sorted(j['job'] for j in jobs), n)

    def test_the_ledger_stays_in_ascending_order(self):
        ids = [int(r['run']) for r in read_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(ids), len(set(ids)))

    def test_the_provenance_describes_the_copies(self):
        text = (CI / 'provenance.md').read_text(encoding='utf-8')
        first = text.split('## run 52487171643')[1].split('## run 52490696887')[0]
        for s in ('d731e01', 'values_run52487171643.csv', '15 ジョブすべて success', '4.779542230744856', '112.259', '診断の文面の写しではない'):
            self.assertIn(s, first)
        second = text.split('## run 52490696887')[1].split('## run 52495073518')[0]
        for s in ('06be1e6', 'values_run52490696887.csv', '15 ジョブすべて success', '9.17915001', '9.93262053'):
            self.assertIn(s, second)

    def test_the_copies_are_clean(self):
        for n in (RUN, RUN2, RUN3):
            text = (CI / f'values_run{n}.csv').read_text(encoding='utf-8')
            for bad in ('/home/', '/tmp/', 'jenkins', 'Error -'):
                self.assertNotIn(bad, text)
        third = (CI / 'provenance.md').read_text(encoding='utf-8').split('## run 52495073518')[1]
        for s in ('8fe8538', 'values_run52495073518.csv', '15 ジョブすべて success', 'UnitBadOff', '【未確認】'):
            self.assertIn(s, third)

    def test_the_extraction_script_keeps_the_five_models_once_and_only_the_value_lines(self):
        mod = load_script(MO / 'extract_ci_1272_values.py')
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / 'in.txt', Path(tmp) / 'out.csv'
            src.write_text('LANG-DIAG|BrokenAssert|rows: 14, last time: 2600.0, last T: 4.7\nLANG-DIAG|BrokenAssert|rows: 14, last time: 2600.0, last T: 4.7\n'
                           'LANG-DIAG|Grow1|rows: 3\nLANG-DIAG|BrokenAssert|columns: time\nLANG-DIAG|ThermoNoInit|rows: 2, last time: 1.0, T max: 0.0\n'
                           'LANG-DIAG|BrokenFinalRedeclare.Use|room.T last: 9.1, redeclare took effect: 9.1, redeclare ignored: 9.9\nLANG-DIAG|BrokenFinalRedeclare.Use|columns: time\n', encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                mod.main(str(src), str(dst))
            got = read_rows(dst)
        self.assertEqual([(r['model'], r['line']) for r in got], [('BrokenAssert', '1'), ('ThermoNoInit', '5'), ('BrokenFinalRedeclare.Use', '6')])


class Docs(unittest.TestCase):
    def test_the_index_lists_the_two_pages(self):
        text = page('index.md')
        self.assertIn('[初期化の失敗を読む](l2-9-init-failures.md)', text)
        self.assertIn('[診断のフラグと版ごとの文面](l3-2-diag-flags.md)', text)
        self.assertNotIn('L2-9・L3-2（準備中）', text)
        self.assertIn('exercises/diag.md', text)

    def test_the_glossary_has_the_new_terms(self):
        glossary = (ROOT / 'book/glossary.md').read_text(encoding='utf-8')
        for term in ('初期条件の数', '冗長な初期条件', 'デバッグの旗'):
            self.assertIn(term, glossary)

    def test_the_new_source_is_in_the_ledger_and_the_references_and_the_reused_ones_have_a_new_check(self):
        ledger = {s['id']: s for s in json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))['sources']}
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        self.assertEqual(ledger[1227]['url'], 'https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html')
        self.assertIn('[1227] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html', refs)
        for n in (310, 316, 322):
            self.assertTrue(any(c['date'] == '2026-12-29' and 'S270' in c['how'] for c in ledger[n]['checks']), n)
            self.assertIn(f'[{n}]', refs)

    def test_the_coverage_rows_point_to_the_pages(self):
        text = (ROOT / 'data/curriculum-gaps-2026-12/coverage.csv').read_text(encoding='utf-8')
        self.assertIn('book/deep-dive/language/l3-2-diag-flags.md:16,setCommandLineOptions', text)
        self.assertIn('setCommandLineOptions', T32.splitlines()[15])      # the anchor is on that line of the page


# ---- 確かめる問い ---------------------------------------------------------------------------------------------------------

NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')
NEW = ('L2-9-', 'L3-2-')


def tokens(text):
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'`[^`]*\.(?:py|md|csv|json)`', '', text)
    text = re.sub(r'\bL[123]-\d+(?:-\d+)?', '', text)
    text = re.sub(r'\d+\.\d+\.\d+(?:-\w+)?', '', text)           # 版の番号（1.27.2）
    return [t.replace('−', '-') for t in NUM.findall(text)]


def significant(token):
    body = token.lstrip('-')
    return '.' in body or 'e' in body or int(body) >= 10


def matches(token, value):
    """token（符号つき）が、value の有効数字を何桁か取った値と同じか。"""
    body = token.lstrip('-')
    digits = body.split('e')[0].replace('.', '').lstrip('0')
    want = float(token)
    if value is None or not math.isfinite(value):
        return False
    low = len(digits.rstrip('0')) or 1
    return any(float(f'{value:.{sig}g}') == want for sig in range(low, max(low, len(digits)) + 1))


def parse_exercises():
    text = EXERCISES.read_text(encoding='utf-8')
    body, _, answers = text.partition('\n## 解答\n')
    problems = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S) if m.group(1).startswith(NEW)}
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S) if m.group(1).startswith(NEW)}
    return text, problems, ans


CHECKS = {}


def check(pid):
    def deco(fn):
        CHECKS[pid] = fn
        return fn
    return deco


@check('L2-9-1')
def _():
    return [D.two_state_derivatives(3.0, 8.0)[0], D.CA]


@check('L2-9-2')
def _():
    lo, hi = D.nonlin_roots()
    return [lo, hi, D.nonlin_max_residual(-1000.0)]


@check('L2-9-3')
def _():
    return [D.AL_KP * D.AL_TSET]


@check('L3-2-1')
def _():
    return [-(D.NL_GC / (4 * D.NL_GR)) ** (1 / 3), D.NL_GC / (4 * D.NL_GR)]


@check('L3-2-2')
def _():
    ba = next(r['text'] for r in ci_rows(f'values_run{RUN}.csv') if r['model'] == 'BrokenAssert')
    rows, last_time, last_t = re.match(r'rows: (\d+), last time: ([\d.]+), last T: ([\d.]+)', ba).groups()
    return [float(rows), float(last_time), float(last_t)]


@check('L3-2-3')
def _():
    hold = next(r['text'] for r in ci_rows(f'values_run{RUN}.csv') if r['model'] == 'FnHoldExt')
    return [float(re.match(r'rows: (\d+)', hold).group(1)), float(re.search(r'max \|Q - exact\|: ([\d.]+)', hold).group(1))]


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.ans = parse_exercises()

    def test_shape(self):
        self.assertEqual(set(self.problems), set(self.ans))
        self.assertEqual(list(self.problems), ['L2-9-1', 'L2-9-2', 'L2-9-3', 'L3-2-1', 'L3-2-2', 'L3-2-3'])
        self.assertEqual(set(CHECKS), set(self.problems))
        kinds = {pid: set(k.split('・')) for pid, (k, _b) in self.problems.items()}
        self.assertEqual(kinds, {'L2-9-1': {'手計算'}, 'L2-9-2': {'実行'}, 'L2-9-3': {'誤り'}, 'L3-2-1': {'手計算'}, 'L3-2-2': {'実行'}, 'L3-2-3': {'誤り'}})
        for pid, (_k, body) in self.problems.items():
            self.assertGreater(len(body.strip()), 40, pid)
        self.assertIn('全部で 12 問あります', self.text)
        self.assertEqual(len(re.findall(r'^### 問 ', self.text, re.M)), 12)
        self.assertEqual(len(re.findall(r'^### 答 ', self.text, re.M)), 12)

    def test_practice_problems_name_the_call(self):
        for pid, (kinds, body) in self.problems.items():
            if '実行' in kinds.split('・'):
                self.assertRegex(body, r'[A-Za-z_]+\.[A-Za-z_]+', pid)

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
        self.assertGreaterEqual(verified, 9)

    def test_problem_answers_name_the_cause(self):
        self.assertIn('not fully specified', self.ans['L2-9-1'])
        self.assertIn('`TW` に `fixed = true` を足します', self.ans['L2-9-1'])
        self.assertIn('実数の T がありません', self.ans['L2-9-2'])
        self.assertIn('名指しされた `T` の式は原因ではありません', self.ans['L2-9-3'])
        self.assertIn('`Qh` の `fixed = true` を外す', self.ans['L2-9-3'])
        self.assertIn('f がここで最大になります', self.ans['L3-2-1'])
        self.assertIn('止めない版で CI が落ちます', self.ans['L3-2-3'])

    def test_the_given_numbers_of_the_problems_are_those_of_the_models(self):
        p = self.problems
        self.assertIn('`CA = 2e5`、`GAW = 100`、`Q = 500`', p['L2-9-1'][1])
        self.assertEqual((D.CA, D.GAW, D.Q_IN), (2e5, 100.0, 500.0))
        self.assertIn('`Kp = 100`、`Tset = 20`', p['L2-9-3'][1])
        self.assertIn('`Gr = 1e-7`、`Gc = 0.5`', p['L3-2-1'][1])
        self.assertEqual((D.NL_GR, D.NL_GC), (1e-7, 0.5))
        self.assertIn('最後の T は -107.7376', p['L3-2-1'][1])
        self.assertIn('-107.7376', DIAG['nl_none_nls']['sim_messages'])
        self.assertIn('4418', p['L3-2-1'][1])


# ---- ノートの STRICT の照合を、omc なしで（代役の結果で）動かす -------------------------------------------------------------

TIMES = [200.0 * i for i in range(101)]


def fake_init(overrides=None):
    overrides = overrides or {}
    lo, hi = D.nonlin_roots()

    def fake(share, model, mods='', simulate=True, flags='', options=''):
        n = dd.DI_COUNTS[model]
        result = None
        if model == 'InitFew':
            xs = [D.two_state_exact(t, 3.0, 8.0) for t in TIMES]
            result = {'time': TIMES, 'TA': [a for a, _ in xs], 'TW': [b for _, b in xs]}
        elif model == 'InitOver' and mods in ('T(fixed=false)', 'T(start=10)'):
            result = {'time': TIMES, 'T': [10.0] * 101}
        elif model == 'InitAlg' and mods == 'Qh(fixed=false)':
            result = {'time': TIMES, 'T': [D.alg_exact(t)[0] for t in TIMES], 'Qh': [D.alg_exact(t)[1] for t in TIMES]}
        elif model == 'InitStart' and mods == '':
            result = {'time': TIMES, 'T': [D.room_exact(t, 0.0) for t in TIMES]}
        elif model == 'InitNonlin' and mods == '':
            result = {'time': TIMES, 'T': [hi] * 101}
        elif model == 'InitNonlin' and mods == 'T(start=-300)':
            result = {'time': TIMES, 'T': [lo] * 101}
        run = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'sim_messages': f'LOG_X | info | {options or flags}', 'check': {'equations': n, 'variables': n, 'completed': True},
               'ok': result is not None, 'result': result, 'simulate': simulate}
        run.update(overrides.get((model, mods), {}))
        return run
    return fake


class StrictChecksWithoutOmc(unittest.TestCase):
    def run_live(self, **kw):
        with mock.patch.object(dd, 'run_language_model', fake_init(**kw)):
            return dd.diag_init_live_all()

    def run_observe(self, **kw):
        buf = io.StringIO()
        with mock.patch.object(dd, 'run_language_model', fake_init(**kw)), contextlib.redirect_stdout(buf):
            checks = dd.diag_init_observe()
        return checks, buf.getvalue()

    def test_exact_results_pass_every_check(self):
        checks = self.run_live()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreaterEqual(len(checks), 20)

    def test_the_observed_cases_never_fail_and_the_flag_runs_print_their_text(self):
        checks, out = self.run_observe()
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(len(checks), len(dd.DI_OBSERVED) + len(dd.DI_FLAG_RUNS))
        self.assertIn('LANG-DIAG|few|rows: 101', out)
        self.assertIn('LANG-DIAG|few -d=initialization|LOG_X | info | -d=initialization', out)
        self.assertIn('LANG-DIAG|nl_none -lv=LOG_NLS|LOG_X | info | -lv=LOG_NLS', out)
        self.assertNotIn('Error:', out)

    def test_the_observed_cases_do_not_fail_when_no_result_comes_out(self):
        over = {(m, mods): {'result': None, 'ok': False} for m, mods in dd.DI_OBSERVED.values()}
        checks, _out = self.run_observe(overrides=over)
        self.assertEqual(dd.failures(checks), [])

    def test_a_good_form_without_a_result_fails_with_a_readable_line(self):
        checks = self.run_live(overrides={('InitStart', ''): {'result': None, 'ok': False, 'diag': 'Error: something'}})
        bad = dd.failures(checks)
        self.assertEqual(len(bad), 1)
        self.assertIn('結果が出なかった', bad[0].name)

    def test_a_wrong_count_a_wrong_start_and_a_wrong_value_fail_with_the_numbers(self):
        checks = self.run_live(overrides={('InitFew', 'TW(fixed=true)'): {'check': {'equations': 3, 'variables': 2, 'completed': True}}})
        self.assertEqual([c.name for c in dd.failures(checks)], ['few_fixed の式の数'])
        checks = self.run_live(overrides={('InitStart', ''): {'result': {'time': TIMES, 'T': [3.0] + [D.room_exact(t, 3.0) for t in TIMES[1:]]}}})
        self.assertIn('start の T の最初の行（initial equation が start に勝つ）', [c.name for c in dd.failures(checks)])
        checks = self.run_live(overrides={('InitNonlin', ''): {'result': {'time': TIMES, 'T': [250.0] * 101}}})
        self.assertIn('nl の最初の行の初期の式の残差（どの根でも 0）', [c.name for c in dd.failures(checks)])

    def test_both_roots_pass_for_the_nonlinear_form(self):
        lo, _hi = D.nonlin_roots()
        checks = self.run_live(overrides={('InitNonlin', ''): {'result': {'time': TIMES, 'T': [lo] * 101}}})
        self.assertEqual(dd.failures(checks), [])           # which root is chosen is the version's business; that it is a root is the spec's

    def test_a_missing_state_column_and_a_missing_algebraic_column_are_failing_checks(self):
        checks = self.run_live(overrides={('InitFew', 'TW(fixed=true)'): {'result': {'time': TIMES, 'TA': [3.0] * 101}}})
        self.assertTrue(dd.failures(checks))
        # S278: the 1.27.2 csv of InitAlg(Qh(fixed=false)) has the column Qh (columns: time, T, der(T), Qh; run 52511427736), so a missing Qh is a failure now
        checks = self.run_live(overrides={('InitAlg', 'Qh(fixed=false)'): {'result': {'time': TIMES, 'T': [D.alg_exact(t)[0] for t in TIMES]}}})
        self.assertEqual(len(dd.failures(checks)), 1)
        self.assertIn('Qh', dd.failures(checks)[0].name)

    def test_the_strict_forms_are_the_ones_without_a_diagnostic_and_the_observed_ones_are_the_others(self):
        for label in dd.DI_GOOD:
            self.assertEqual(CASES[label]['has_result'], 'True', label)
            self.assertEqual(int(CASES[label]['difference']), 0, label)
            self.assertEqual(sim(label).strip(), '', label)
        for label in dd.DI_OBSERVED:
            r = CASES[label]
            self.assertTrue(int(r['difference']) != 0 or r['has_result'] == 'False' or label == 'nl_neg', label)
        self.assertEqual(set(dd.DI_GOOD) | set(dd.DI_OBSERVED) | {'few_d', 'few_lv', 'over_d', 'over_lv', 'nl_nls', 'nl_none_nls', 'nl_none_init', 'alg_tfree'}, set(CASES))
        for label, (model, mods) in {**dd.DI_GOOD, **dd.DI_OBSERVED}.items():
            self.assertEqual((CASES[label]['model'], CASES[label]['mods']), (model, mods), label)

    def test_strict_does_not_depend_on_the_text_of_a_diagnostic(self):
        src = (ROOT / 'src/marimo/_dd_language.py').read_text(encoding='utf-8')
        section = src.split('def diag_init_live_all')[1].split('def diag_init_observe')[0]
        for word in ('Warning', 'inconsistent', 'over specified', "['diag']", 'sim_messages'):
            self.assertNotIn(word, section)

    def test_the_record_checks_pass_and_cover_every_case(self):
        checks = dd.diag_init_record_checks()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreater(len(checks), 80)

    def test_a_changed_record_fails(self):
        rows = [dict(r) for r in read_rows(DATA / 'init_cases.csv')]
        rows[0]['difference'] = '0'
        real = dd.read_rows
        with mock.patch.object(dd, 'read_rows', side_effect=lambda share, name: rows if name == 'init_cases.csv' else real(share, name)):
            self.assertTrue(dd.failures(dd.diag_init_record_checks()))

    def test_the_notebook_calls_the_new_sections_inside_the_same_cell_and_guards_them(self):
        nb = (ROOT / 'src/marimo/dd_language_diag.py').read_text(encoding='utf-8')
        self.assertEqual(nb.count('dd.diag_live_all()'), 1)
        self.assertIn("dd.guarded('diag の初期化', dd.diag_init_live_all)", nb)
        self.assertIn("dd.guarded('diag の初期化（版で変わる形・旗）', dd.diag_init_observe)", nb)
        self.assertIn('dd.diag_init_record_checks()', nb)
        self.assertIn('l2-9-init-failures.md', nb)
        self.assertIn('l3-2-diag-flags.md', nb)
        self.assertNotIn('L2-9（準備中）', nb)
        self.assertIn('初期化の `Init*` も 1.27.2 で動き、診断の鍵の語と値は手元と同じだった', nb)      # S278: run 52511427736 ran them


class OmcRunOptions(unittest.TestCase):
    def test_options_become_a_set_command_line_options_call_before_loading_and_are_absent_by_default(self):
        sim_ = {'share': 'diag', 'simulate': False, 'args': {}, 'flags': '', 'options': '-d=initialization'}
        lines = O._mos('InitFew', 'InitFew', '', 'W', sim_).splitlines()
        self.assertEqual(lines[0], 'setCommandLineOptions("-d=initialization"); getErrorString();')
        self.assertTrue(lines[1].startswith('loadModel(Modelica'))
        sim_['options'] = ''
        self.assertTrue(O._mos('InitFew', 'InitFew', '', 'W', sim_).startswith('loadModel(Modelica'))
        del sim_['options']
        self.assertTrue(O._mos('InitFew', 'InitFew', '', 'W', sim_).startswith('loadModel(Modelica'))

    def test_the_notebook_helper_passes_options_only_when_given(self):
        ret = {'model': 'InitFew', 'mods': '', 'omc': 'v', 'check_text': '', 'diag': '', 'simulate': True, 'result': {'time': [0.0]}}
        with mock.patch.object(dd.O, 'run_language_model', return_value=ret) as m, contextlib.redirect_stdout(io.StringIO()):
            dd.run_language_model('diag', 'InitFew')
            self.assertNotIn('options', m.call_args.kwargs)
            dd.run_language_model('diag', 'InitFew', options='-d=initialization')
            self.assertEqual(m.call_args.kwargs['options'], '-d=initialization')


if __name__ == '__main__':
    unittest.main()
