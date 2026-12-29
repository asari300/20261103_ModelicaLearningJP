"""Modelica 言語と道具の掘り下げ資料 arrays の L2-2（関数の規則）の試験（S263）。標準ライブラリだけ、通信しない、omc を呼ばない。

- 記録（data/language-arrays/ の l22_*、手元の omc 1.28.0-dev.beta.2）が、厳密に決まる量（式と変数の数、関数の値を通した状態の応答、導関数から決まる熱量）と合うこと
- arrays.py の厳密解を、別の計算（RK4 の数値積分・中心差分）で確かめる
- ページの地の文の数字と定性的な主張を 1 つずつ。「最大」は全部の行で測った記録の値
- STRICT の照合（_dd_language.arrays_l22_*）を、omc を使わずに、厳密解から作った代役の結果で動かす。正しい結果では通り、1 つずらすと落ちる。
  STRICT が必須で読む列は状態（der を持つ変数）だけであること（CI の 1.27.2 の csv は、パラメータに等しい変数の列を出さないことがある）
omc を動かすのは src/Modelica/language-experiments/arrays/refresh_arrays_l22.py と、ノート src/marimo/dd_language_arrays.py だけ。
"""
import contextlib
import csv
import io
import json
import math
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
import arrays as A  # noqa: E402
import _dd_language as dd  # noqa: E402

DATA = ROOT / 'data/language-arrays'
MO = ROOT / 'src/Modelica/language-experiments/arrays'
PAGE = ROOT / 'book/deep-dive/language/l2-2-functions.md'
TOL = 1000 * 1e-10

GOOD = ('FnWallG', 'FnRecord', 'FnDefaults', 'FnInterp')
VERSION_DEPENDENT = ('FnRecordOut', 'FnRecordCopy', 'FnArrayOut', 'FnVector', 'FnInline', 'FnHoldSmooth', 'FnHoldRamp', 'FnHoldNoDer', 'FnHoldInterp', 'FnHoldExtDer', 'FnHoldExt', 'FnUnset', 'WarnFnImpure')
BROKEN = ('BrokenFnType', 'BrokenFnEq', 'BrokenFnInput', 'BrokenFnArgs', 'BrokenFnSlot', 'BrokenFnDer', 'BrokenFnWhen', 'BrokenFnTime')
# STRICT が必須で読む列と、その変数が状態（der を持つ）であること
REQUIRED_STATES = {'FnWallG': ('T3', 'T2'), 'FnRecord': ('T', 'Tt'), 'FnDefaults': ('pDefault', 'pNamed', 'pFull'), 'FnInterp': ('T',)}


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def read(path):
    return Path(path).read_text(encoding='utf-8')


def e1(x):
    """1 桁の小数と、0 を詰めない指数（ページの書き方）: 1.1e-10・1.1e-9。"""
    m, _, e = f'{float(x):.1e}'.partition('e')
    return f'{m}e{int(e)}'


PAGE_TEXT = read(PAGE)
ERR = {(r['model'], r['quantity']): float(r['max_error_vs_exact_all_rows']) for r in rows('l22_errors.csv')}
HOLD = {r['model']: r for r in rows('l22_hold.csv')}
DIAG = json.loads(read(DATA / 'l22_diag.json'))
VALUES = {r['name']: float(r['value']) for r in rows('l22_values.csv')}


def prose_chars(text):
    body = text.split('\n## 出典')[0]
    body = re.sub(r'^```.*?^```\n?', '', body, flags=re.M | re.S)
    return sum(len(re.sub(r'\s', '', l)) for l in body.splitlines() if l.strip() and not l.startswith(('#', '|')))


class Models(unittest.TestCase):
    def test_every_model_file_exists_and_gives_an_experiment_annotation(self):
        for m in GOOD + VERSION_DEPENDENT + BROKEN:
            text = read(MO / f'{m}.mo')
            with self.subTest(m):
                self.assertTrue(text.startswith(f'within ;\nmodel {m}\n'))
                self.assertRegex(text, r'experiment\(StartTime = 0, StopTime = [\d.e+]+, Tolerance = [\d.e-]+, Interval = [\d.e+]+\)')
                self.assertNotRegex(text, r'Modelica\.')           # 07 章の見張り: MSL の名前を使わない
                self.assertIn('language arrays, L2-2', text)

    def test_the_states_that_strict_reads_are_states(self):
        for model, names in REQUIRED_STATES.items():
            text = read(MO / f'{model}.mo')
            src = read(ROOT / 'src/marimo/_dd_language.py')
            for n in names:
                with self.subTest(f'{model} {n}'):
                    self.assertIn(f'der({n})', text)
                    self.assertIn(f"'{n}'", src)

    def test_annotations_stand_after_the_algorithm_of_the_function(self):
        for m, key in (('FnInline', 'annotation(Inline = true);'), ('FnHoldRamp', 'annotation(derivative = ramp_der);')):
            text = read(MO / f'{m}.mo')
            with self.subTest(m):
                self.assertLess(text.index('algorithm') if 'algorithm' in text else 0, text.index(key))

    def test_the_two_hold_models_differ_only_in_the_annotation(self):
        ramp, no = read(MO / 'FnHoldRamp.mo'), read(MO / 'FnHoldNoDer.mo')
        self.assertIn('derivative = ramp_der', ramp)
        self.assertNotIn('derivative', no.replace('derivative annotation', ''))
        self.assertNotIn('ramp_der', no)

    def test_the_record_copy_model_differs_from_the_record_out_model_in_one_statement(self):
        out, cp = read(MO / 'FnRecordOut.mo'), read(MO / 'FnRecordCopy.mo')
        self.assertIn('half := Layer(k = lay.k, rho = lay.rho, c = lay.c, d = lay.d / 2);', out)
        self.assertIn('    half := lay;\n    half.d := lay.d / 2;', cp)
        self.assertNotIn('half := lay;', out)


class Records(unittest.TestCase):
    def test_the_record_agrees_with_the_exact_quantities(self):
        checks = dd.arrays_l22_record_checks()
        self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
        self.assertGreater(len(checks), 50)

    def test_counts_are_the_predicted_ones_by_hand(self):
        hand = {'FnWallG': 2, 'FnRecord': 6, 'FnRecordOut': 6, 'FnRecordCopy': 6, 'FnDefaults': 3, 'FnInline': 3, 'FnInterp': 1, 'FnArrayOut': 4, 'FnVector': 3,
                'FnHoldSmooth': 2, 'FnHoldRamp': 2, 'FnHoldNoDer': 2, 'FnHoldInterp': 2, 'FnHoldExt': 2, 'FnHoldExtDer': 2, 'FnUnset': 1, 'WarnFnImpure': 1}
        got = {r['model']: (int(r['equations']), int(r['variables'])) for r in rows('l22_counts.csv')}
        self.assertEqual(got, {m: (n, n) for m, n in hand.items()})

    def test_errors_of_the_function_value_responses_are_all_rows_and_below_the_tolerance(self):
        for (model, q), v in ERR.items():
            if model == 'FnRecordCopy' and q == 'Tt':
                continue
            with self.subTest(f'{model} {q}'):
                self.assertLessEqual(v, TOL)
        self.assertEqual(len(ERR), 19)

    def test_the_inline_annotation_does_not_change_a_value(self):
        for r in rows('l22_inline.csv'):
            self.assertEqual(float(r['max_diff_all_rows']), 0.0, r)
        self.assertEqual(len(rows('l22_inline.csv')), 3)

    def test_the_hold_models_give_the_heat_of_the_derivative_in_every_row(self):
        for m in ('FnHoldSmooth', 'FnHoldRamp', 'FnHoldNoDer', 'FnHoldInterp', 'FnHoldExtDer'):
            with self.subTest(m):
                self.assertEqual(HOLD[m]['produced_result'], 'yes')
                self.assertLess(float(HOLD[m]['max_T_error']), 1e-12)
                self.assertLess(float(HOLD[m]['max_Q_error']), 1e-12)
                self.assertGreater(int(HOLD[m]['rows_Q']), 100)
        self.assertEqual(HOLD['FnHoldExt']['produced_result'], 'no')

    def test_the_provenance_names_the_version_and_does_not_claim_1_27_2(self):
        prov = json.loads(read(DATA / 'provenance_s263.json'))
        self.assertEqual(prov['omc'], 'v1.28.0-dev.beta.2+cmake')
        self.assertEqual(prov['msl'], '4.1.0')
        self.assertIn('Not run before the merge into main', prov['not_run_with'])
        self.assertEqual(prov['explicit_run']['method'], 'dassl')
        for m in GOOD:
            self.assertIn(m, prov['columns_of_result_csv_this_version'])

    def test_the_diagnostic_files_hold_no_absolute_path(self):
        text = read(DATA / 'l22_diag.json') + read(DATA / 'provenance_s263.json')
        self.assertNotIn('/home/', text)
        self.assertNotIn('/var/lib/', text)


class IndependentChecks(unittest.TestCase):
    """arrays.py の厳密解を、別の計算で確かめる（RK4 の数値積分・中心差分・足し算）。"""

    def test_wall_conductance_is_the_inverse_of_the_sum_of_resistances(self):
        r3 = 0.1 / 1.4 + 0.1 / 0.8 + 0.05 / 0.12
        self.assertAlmostEqual(A.wall_g(A.FN_D3, A.FN_K3), 1.0 / r3, places=12)
        self.assertAlmostEqual(1.0 / A.wall_g(A.FN_D2, A.FN_K2), 0.1 / 1.4 + 0.1 / 0.8, places=12)

    def test_the_piecewise_exact_solution_agrees_with_rk4(self):
        def u(t):
            return A.interp(t, A.FN_INTERP_T, A.FN_INTERP_U)
        h, t, y, worst = 1.0, 0.0, 0.0, 0.0
        tau = A.FN_INTERP_TAU
        while t < 14400.0 - 1e-9:
            def f(tt, yy):
                return (u(tt) - yy) / tau
            k1 = f(t, y)
            k2 = f(t + h / 2, y + h / 2 * k1)
            k3 = f(t + h / 2, y + h / 2 * k2)
            k4 = f(t + h, y + h * k3)
            y += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            t += h
            if abs(t % 60.0) < 1e-9 or abs(t % 60.0 - 60.0) < 1e-9:
                worst = max(worst, abs(y - A.fn_interp_exact(t)))
        self.assertLess(worst, 1e-7)

    def test_the_heat_of_each_hold_function_is_c_times_the_numerical_derivative(self):
        h = 1e-3
        for f, times in ((A.hold_smooth, (1000.0, 30000.0, 70000.0)), (A.hold_ramp, (1000.0, 5000.0, 9000.0)), (A.hold_erf, (3000.0, 7200.0, 12000.0)),
                         (A.hold_table, (1000.0, 5000.0, 9000.0, 12000.0))):
            for t in times:
                num = A.HOLD_C * (f(t + h)[0] - f(t - h)[0]) / (2 * h)
                self.assertAlmostEqual(f(t)[1], num, delta=1e-4 * max(1.0, abs(num)), msg=(f.__name__, t))

    def test_the_hold_table_function_has_no_heat_at_the_corners(self):
        for t in A.HOLD_TABLE_T:
            self.assertIsNone(A.hold_table(t)[1])

    def test_psat_agrees_with_the_formula_written_out(self):
        self.assertAlmostEqual(A.psat(20.0), 611.2 * math.exp(17.62 * 20.0 / (243.12 + 20.0)), places=9)
        self.assertAlmostEqual(A.psat(20.0, b=237.7, a=17.27), 611.2 * math.exp(17.27 * 20.0 / (237.7 + 20.0)), places=9)
        self.assertAlmostEqual(A.psat(20.0, 17.62, 243.12, 600.0) / A.psat(20.0), 600.0 / 611.2, places=12)


class Ci1272(unittest.TestCase):
    """CI の run 52475830341（omc 1.27.2）の診断の写しと、ページが 1.27.2 について書いたこと（S269）。"""
    RUN = '52475830341'

    @classmethod
    def setUpClass(cls):
        cls.rows = list(csv.DictReader(io.StringIO(read(ROOT / f'data/language-ci-1272/diag_run{cls.RUN}.csv'))))
        cls.by = {}
        for r in cls.rows:
            cls.by.setdefault(r['model'], []).append(r['text'])

    def test_the_copy_holds_the_25_models_of_the_page_and_no_path_of_a_machine(self):
        self.assertEqual(len(self.by), 25)
        self.assertEqual(set(self.by), set(GOOD + VERSION_DEPENDENT + BROKEN) | {'FnRecordOut'})
        text = '\n'.join(r['text'] for r in self.rows)
        for bad in ('/home/', '/var/lib/jenkins', '/runner', '@users.noreply'):
            self.assertNotIn(bad, text)
        for m, lines in self.by.items():
            self.assertTrue(lines[0].startswith('omc OpenModelica 1.27.2'), m)

    def test_the_run_is_in_the_run_ledger_as_a_failure_of_the_openmodelica_job_only(self):
        runs = {r['run']: r for r in csv.DictReader(io.StringIO(read(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')))}
        r = runs[self.RUN]
        self.assertEqual((r['sha'], r['branch'], r['conclusion'], r['jobs'], r['jobs_not_success']), ('fa31e77', 'main', 'failure', '15', 'openmodelica:failure;precice:skipped'))

    def test_the_external_function_without_derivative_was_not_stopped_by_1_27_2(self):
        lines = self.by['FnHoldExt']
        self.assertIn('columns: time, der(T), Q, T', lines)
        self.assertIn('Check of FnHoldExt completed successfully.', lines)
        self.assertIn('Class FnHoldExt has 2 equation(s) and 2 variable(s).', lines)
        self.assertEqual(self.by['FnHoldExtDer'][1], 'columns: time, der(T), Q, T')
        self.assertTrue(any('is non-existent' in d for d in DIAG['FnHoldExt']['diag'].splitlines()))      # 手元の版は止める
        # ページの数字: 112 W（ログの AssertionError の行）、厳密解の Q の最大は約 63 W = C × 2 × (2/√π) / 3600
        self.assertIn('112 W', PAGE_TEXT)
        q_max = A.HOLD_C * 2.0 * (2.0 / math.sqrt(math.pi)) / 3600.0
        self.assertAlmostEqual(q_max, 62.7, delta=0.1)
        self.assertIn('112.259 W', PAGE_TEXT)
        self.assertGreater(112.259, q_max)               # 誤差が厳密解の最大より大きい = 値が違うだけでなく向きも違う

    def test_the_eight_broken_models_all_stopped_in_1_27_2_and_the_wording_differs_for_two(self):
        for m in BROKEN:
            self.assertFalse(any(t.startswith('columns:') for t in self.by[m]), m)          # 結果が無い（columns の行は結果が出たときだけ）
            self.assertTrue(any('Error' in t for t in self.by[m]), m)
        self.assertIn('Function double has more than one algorithm section or external declaration.', ' '.join(self.by['BrokenFnEq']))
        self.assertIn('Equations are not allowed in function.', ' '.join(self.by['BrokenFnEq']))
        self.assertIn('Slot Tc already filled in a function call in component .', ' '.join(self.by['BrokenFnSlot']))
        self.assertIn('Function double has more than one algorithm section or external declaration.', PAGE_TEXT)
        self.assertIn('Slot Tc already filled in a function call in component .', PAGE_TEXT)

    def test_the_columns_and_the_warning_that_the_page_writes(self):
        self.assertIn('columns: time, T, Tt, der(T), der(Tt), C, Ct, G, Gt', self.by['FnRecord'])
        self.assertIn('columns: time, T, Tt, der(T), der(Tt), C, Ct, G, Gt', self.by['FnRecordOut'])
        self.assertIn('columns: time, T, Tt, der(T), der(Tt), C, Ct, G, Gt', self.by['FnRecordCopy'])
        self.assertIn('columns: time, T, der(T), R[1], R[2], R[3]', self.by['FnArrayOut'])
        self.assertIn('columns: time, T, der(T)', self.by['FnUnset'])
        self.assertTrue(any(t.endswith("Warning: Pure function 'WarnFnImpure.viaCounter' contains a call to impure function 'WarnFnImpure.counter'.") for t in self.by['WarnFnImpure']))
        self.assertIn('columns: time, T, der(T)', self.by['WarnFnImpure'])          # 結果も出た
        for w in ('time, der(T), Q, T', 'time, T, Tt, der(T), der(Tt), C, Ct, G, Gt', 'time, T, der(T), R[1], R[2], R[3]', 'time, T, der(T)'):
            self.assertIn(w, PAGE_TEXT)
        self.assertIn('`WarnFnImpure` は手元と同じ警告（`Pure function ... contains a call to impure function ...`）が出て、結果も出た', PAGE_TEXT)

    def test_the_page_says_the_record_copy_did_not_take_effect_in_1_27_2_and_the_value_is_not_required(self):
        # S279: run 52516679096 のログで読んだ。値は照合しない（手元と同じ「効かない」は、版で変わりうる形なので観察のまま）
        self.assertNotIn('ログにも無い', PAGE_TEXT)
        self.assertIn('1.27.2 でも書き換えは効きませんでした（手元と同じ）', PAGE_TEXT)
        self.assertTrue(any(c.name.startswith('FnRecordCopy の値は見ない') for c in StrictChecks().run_checks(dd.arrays_l22_version_dependent)))
        lines = [r['text'] for r in csv.DictReader(io.StringIO(read(ROOT / 'data/language-ci-1272/diag_run52516679096.csv'))) if r['model'] == 'FnRecordCopy']
        self.assertIn('rows: 62, G: 14, Gt: 14 (28 if the change takes effect, 14 if not), Ct: 188160 (94080 or 188160), T - Tt at the last row: 0', lines)
        for w in ('`G` = 14', '`Gt` = 14', '`Ct` = 188160', '28 と 94080', '`T - Tt` は 0'):
            self.assertIn(w, PAGE_TEXT)

    def test_the_q_of_the_external_function_in_1_27_2_is_a_straight_line_of_time(self):
        """S279: run 52516679096 の `FnHoldExt|Q …` の行。Q の標本 21 点は C 2 u / 3600（u = (time − 7200) / 3600）の直線の上。ページはそれを観察として書き、原因は【未確認】。"""
        lines = [r['text'] for r in csv.DictReader(io.StringIO(read(ROOT / 'data/language-ci-1272/diag_run52516679096.csv'))) if r['model'] == 'FnHoldExt']
        q_rows = next(x for x in lines if x.startswith('Q rows:'))
        self.assertTrue(q_rows.startswith('Q rows: positive 121, negative 120, zero 1; distinct |Q| (121)'))
        self.assertTrue(q_rows.endswith('sign or zero changes: 2, first at t = 7200.0'))
        samples = next(x for x in lines if x.startswith('Q samples'))
        pts = [(float(a), float(b)) for a, b in (s.split(':') for s in samples.split(': ', 1)[1].split(', '))]
        self.assertEqual(len(pts), 21)
        for time_, q in pts:
            u = (time_ - 7200.0) / 3600.0
            self.assertAlmostEqual(A.HOLD_C * 2.0 * u / 3600.0, q, delta=0.06, msg=time_)          # ログは 4 桁に丸めた値
        self.assertIn('max |C der(T) - Q| over the rows: 8.52651e-14; der(T) min -0.00111111, max 0.00111111', lines)
        self.assertIn('C dT/dt by the finite difference of the T column: min 1.18719, max 62.6819', lines)
        for w in ('正 121 行・負 120 行・0 が 1 行（7200 s）', '8.5e-14', '±0.00111111', '1.19〜62.68 W', '2u/3600', '(2/√π) exp(−u²)/3600'):
            self.assertIn(w, PAGE_TEXT)
        self.assertIn('外部の関数の微分を何に置き換えたかは【未確認】', PAGE_TEXT)
        self.assertNotIn('このログからは読めない', PAGE_TEXT)


class Page(unittest.TestCase):
    def test_the_shape(self):
        n = prose_chars(PAGE_TEXT)
        self.assertGreaterEqual(n, 2500)
        self.assertLessEqual(n, 4000)
        for word in ('## 数値例', '## よくある誤り', '## もっと深く', '## 出典'):
            self.assertIn(word, PAGE_TEXT)

    def test_the_numbers_of_the_wall_function_are_the_computed_ones(self):
        g3, g2 = A.wall_g(A.FN_D3, A.FN_K3), A.wall_g(A.FN_D2, A.FN_K2)
        for want in (f'{g3:.3f}', f'{g2:.3f}', f'{A.FN_C / g3:.0f}', f'{A.FN_C / g2:.0f}', e1(ERR[('FnWallG', 'T3')]), e1(ERR[('FnWallG', 'T2')])):
            self.assertTrue(want in PAGE_TEXT, want)
        for i, (d, k, shown) in enumerate(zip(A.FN_D3, A.FN_K3, ('0.0714', '0.125', '0.4167'))):
            self.assertIn(shown, PAGE_TEXT)
            self.assertAlmostEqual(d / k, float(shown), places=3)
            if f'FnArrayOut R[{i + 1}]' in VALUES:
                self.assertAlmostEqual(VALUES[f'FnArrayOut R[{i + 1}]'], d / k, places=6)

    def test_the_numbers_of_the_record_function(self):
        g0, c0 = A.layer_gc('Concrete')
        g1, c1 = A.layer_gc('Concrete', 0.5)
        for want in (f'{g0:.0f}', f'{c0:.0f}', f'{g1:.0f}', f'{c1:.0f}', f'{c0 / g0:.0f}', f'{c1 / g1:.0f}', e1(ERR[('FnRecord', 'T')]), e1(ERR[('FnRecord', 'Tt')])):
            self.assertTrue(want in PAGE_TEXT, want)
        self.assertAlmostEqual(c0 / g0 / (c1 / g1), 4.0, places=9)             # 時定数は 4 分の 1
        self.assertIn('4 分の 1', PAGE_TEXT)
        self.assertAlmostEqual(VALUES['FnRecordCopy Gt'], g0, places=6)          # 書き換えが効かず、元の G
        self.assertAlmostEqual(VALUES['FnRecordOut Gt'], g1, places=6)
        self.assertIn(f"{ERR[('FnRecordCopy', 'Tt')]:.2f}", PAGE_TEXT)

    def test_the_numbers_of_the_defaults_and_vector_calls(self):
        for want in (f'{A.psat(20.0):.1f}', f'{A.psat(20.0, b=237.7, a=17.27):.1f}', f'{A.psat(20.0, 17.62, 243.12, 600.0):.1f}', e1(ERR[('FnDefaults', 'pDefault')]),
                     e1(ERR[('FnVector', 'p[1]')]), e1(ERR[('FnInterp', 'T')]), *(f'{A.psat(tc):.0f}' for tc in (5.0, 15.0, 25.0))):
            self.assertTrue(want in PAGE_TEXT, want)
        self.assertEqual({e1(ERR[('FnDefaults', c)]) for c in ('pDefault', 'pNamed', 'pFull')}, {'4.5e-10'})      # 「3 つの圧力の最大誤差は 4.5e-10」
        self.assertEqual({e1(ERR[('FnVector', f'p[{i}]')]) for i in (1, 2, 3)}, {'4.2e-10'})

    def test_the_table_of_the_hold_models_is_the_record(self):
        for m in ('FnHoldSmooth', 'FnHoldRamp', 'FnHoldNoDer', 'FnHoldInterp', 'FnHoldExtDer'):
            line = [l for l in PAGE_TEXT.splitlines() if l.startswith(f'| {m} ')]
            self.assertEqual(len(line), 1, m)
            self.assertIn(f'{e1(HOLD[m]["max_Q_error"])} W', line[0])
            self.assertIn('出た', line[0])
        ext = [l for l in PAGE_TEXT.splitlines() if l.startswith('| FnHoldExt ')][0]
        self.assertIn('出ない', ext)

    def test_the_derivative_claims(self):
        # 「Modelica で書いた 3 つの関数は、derivative がなくても omc が微分した」= 注釈のない 3 つは結果が出て、Q が厳密
        for m in ('FnHoldSmooth', 'FnHoldNoDer', 'FnHoldInterp'):
            self.assertEqual(HOLD[m]['produced_result'], 'yes')
            self.assertNotIn('derivative =', read(MO / f'{m}.mo'))
        # 「external の関数は、ないと止まった」: checkModel は通り（式 2・変数 2）、診断の鍵は non-existent と Pantelides
        d = DIAG['FnHoldExt']
        self.assertTrue(d['completed'])
        self.assertEqual((d['equations'], d['variables']), (2, 2))
        self.assertFalse(d['produced_result'])
        self.assertIn('is non-existent', d['diag'])
        self.assertIn('Method Pantelides failed', d['diag'])
        self.assertIn('external "C"', read(MO / 'FnHoldExt.mo'))
        self.assertNotIn('derivative =', read(MO / 'FnHoldExt.mo'))
        self.assertIn('derivative = erfC_der', read(MO / 'FnHoldExtDer.mo'))
        self.assertIn('`Pantelides failed`', PAGE_TEXT)

    def test_the_diagnostic_keys_quoted_by_the_page_are_in_the_record(self):
        keys = {'BrokenFnType': 'Type mismatch for positional argument 1 in BrokenFnType.psat(Tc="20").', 'BrokenFnInput': 'Trying to assign to input component x.', 'BrokenFnEq': 'Equations are not allowed in function.', 'BrokenFnDer': 'der is not allowed in a function.',
                'BrokenFnTime': 'time is not allowed in a function.', 'BrokenFnArgs': 'was not given by the function call, and does not have a default value.',
                'BrokenFnSlot': 'Slot Tc is already filled in call of psat.', 'BrokenFnWhen': 'A when-statement may not be used inside a function',
                'WarnFnImpure': 'contains a call to impure function', 'FnHoldExt': 'is non-existent.'}
        for m, key in keys.items():
            with self.subTest(m):
                self.assertIn(key, DIAG[m]['diag'])
                if m not in ('BrokenFnWhen', 'WarnFnImpure'):          # この 2 つの診断は、ページには引かず、記録にだけある
                    self.assertIn(key.rstrip('.'), PAGE_TEXT)
        # 壊れた形はどれも結果が出ない。警告だけの WarnFnImpure は結果が出る
        for m in ('BrokenFnInput', 'BrokenFnEq', 'BrokenFnDer', 'BrokenFnTime', 'BrokenFnArgs', 'BrokenFnSlot', 'BrokenFnWhen'):
            self.assertFalse(DIAG[m]['produced_result'], m)
            self.assertFalse(DIAG[m]['ok'], m)
        self.assertTrue(DIAG['WarnFnImpure']['produced_result'])
        self.assertIn('Warning', DIAG['WarnFnImpure']['diag'])
        self.assertNotIn('Error', DIAG['WarnFnImpure']['diag'])
        self.assertEqual(DIAG['FnUnset']['diag'], '')

    def test_the_page_cites_only_the_run_of_the_1_27_2_facts_and_no_absolute_path(self):
        runs = set(re.findall(r'(?<![0-9.])(\d{11})(?![0-9])', PAGE_TEXT))
        self.assertEqual(runs, {'52475830341', '52487171643', '52516679096'})         # S269: 1.27.2 の事実の run。S271: FnHoldExt の Q の値が読めた次の run。S279: Q の形と FnRecordCopy の値が読めた run
        self.assertIn('main の fa31e77', PAGE_TEXT)
        self.assertIn('main の d731e01', PAGE_TEXT)
        self.assertIn('main の 6b4dac1', PAGE_TEXT)
        self.assertNotIn('1.27.2 では未実行', PAGE_TEXT)
        self.assertNotIn('/home/', PAGE_TEXT)
        self.assertIn('【未確認】', PAGE_TEXT.split('\n## 出典\n')[1])

    def test_the_rules_of_the_specification_that_the_page_names(self):
        # 仕様の禁止の一覧（12.2）に time は無い。S271 で 3.6.7（time は「モデルとブロックで使える」）を読み、禁じる文は見つからなかった、と書き直した
        self.assertIn('禁止の一覧（12.2）に `time` は無く', PAGE_TEXT)
        self.assertIn('関数での使用を禁じる文は見つかりませんでした', PAGE_TEXT)
        self.assertIn('12.2', PAGE_TEXT)
        for word in ('12.3 の純粋な関数', '12.4.1 の位置と名前の引数', '12.4.6 のベクトル化', '12.6 の record の生成関数', '12.7 の `smoothOrder`・`derivative`', '12.8 の `Inline`'):
            self.assertIn(word, PAGE_TEXT)

    def test_the_page_says_the_ci_requires_only_the_four_responses_and_the_type_error(self):
        self.assertIn('4 つの状態の応答と、型の合わない呼び出し（`BrokenFnType`）の失敗だけ', PAGE_TEXT)
        self.assertEqual(dd.L22_BROKEN, ('BrokenFnType',))
        self.assertEqual(set(dd.L22_BROKEN_VERSION), {'BrokenFnEq', 'BrokenFnInput', 'BrokenFnArgs', 'BrokenFnSlot', 'BrokenFnDer', 'BrokenFnWhen', 'BrokenFnTime'})

    def test_the_page_is_in_the_entry_and_the_reference_is_in_the_ledger(self):
        index = read(ROOT / 'book/deep-dive/language/index.md')
        self.assertRegex(index, r'\| L2-2 \| \[関数の規則\]\(l2-2-functions\.md\) \|.*\| あり \|')
        refs = read(ROOT / 'book/references.md')
        self.assertRegex(refs, r'(?m)^\[1200\] https://specification\.modelica\.org/maint/3\.6/functions\.html .*〔一部、2026-12-29〕$')
        ledger = {s['id']: s for s in json.loads(read(ROOT / 'doc/research/sources-book.json'))['sources']}
        self.assertEqual(ledger[1200]['url'], 'https://specification.modelica.org/maint/3.6/functions.html')
        self.assertEqual(ledger[1200]['read_level'], 'partial')


# --- STRICT の照合を、omc なしで（代役の結果） ---------------------------------------------------------------------------------------------

def fake_run(shift=0.0, gives_result=(), hide=(), drop=None):
    """run_language_model の代役: 厳密解から作った結果と、検査の数を返す。"""
    drop = drop or {}
    t36 = [600.0 * i for i in range(61)]
    t1h = [60.0 * i for i in range(61)]
    t4h = [60.0 * i for i in range(241)]
    t1d = [600.0 * i for i in range(145)]
    t3h = [60.0 * i for i in range(181)]
    g3, g2 = A.wall_g(A.FN_D3, A.FN_K3), A.wall_g(A.FN_D2, A.FN_K2)
    gc, cc = A.layer_gc('Concrete')
    gt, ct = A.layer_gc('Concrete', 0.5)
    counts = {'FnWallG': 2, 'FnRecord': 6, 'FnRecordOut': 6, 'FnRecordCopy': 6, 'FnDefaults': 3, 'FnInline': 3, 'FnInterp': 1, 'FnArrayOut': 4, 'FnVector': 3, 'FnUnset': 1, 'WarnFnImpure': 1}

    def hold(f, times, stop=None):
        return {'time': times, 'T': [f(t)[0] for t in times], 'Q': [f(t)[1] if f(t)[1] is not None else 0.0 for t in times]}

    def results(model):
        if model == 'FnWallG':
            return {'time': t36, 'T3': [A.fn_first_order(g3, A.FN_C, t) + shift for t in t36], 'T2': [A.fn_first_order(g2, A.FN_C, t) for t in t36]}
        if model in ('FnRecord', 'FnRecordOut'):
            return {'time': t36, 'T': [A.fn_first_order(gc, cc, t) for t in t36], 'Tt': [A.fn_first_order(gt, ct, t) for t in t36]}
        if model == 'FnRecordCopy':
            return {'time': t36, 'T': [A.fn_first_order(gc, cc, t) for t in t36], 'Tt': [A.fn_first_order(gc, cc, t) for t in t36]}
        if model in ('FnDefaults', 'FnInline'):
            return {'time': t1h, **{c: [ps * (1.0 - math.exp(-t / 600.0)) for t in t1h] for c, ps in A.FN_PSAT.items()}}
        if model == 'FnVector':
            return {'time': t1h, **{f'p[{i + 1}]': [A.psat(tc) * (1.0 - math.exp(-t / 600.0)) for t in t1h] for i, tc in enumerate((5.0, 15.0, 25.0))}}
        if model == 'FnInterp':
            return {'time': t4h, 'T': [A.fn_interp_exact(t) for t in t4h]}
        if model == 'FnArrayOut':
            return {'time': t36, 'T': [A.fn_first_order(g3, A.FN_C, t) for t in t36]}
        if model == 'FnHoldSmooth':
            return hold(A.hold_smooth, t1d)
        if model in ('FnHoldRamp', 'FnHoldNoDer'):
            return hold(A.hold_ramp, [60.0 * i for i in range(181)])
        if model == 'FnHoldInterp':
            return hold(A.hold_table, t4h)
        if model == 'FnHoldExtDer':
            return hold(A.hold_erf, t4h)
        if model in ('FnUnset', 'WarnFnImpure'):
            return {'time': [0.0, 1.0], 'T': [0.0, 0.5]}
        return None        # FnHoldExt と壊したモデル

    def run(share, model, mods='', simulate=True, flags=''):
        base = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': 'first line', 'ok': True, 'simulate': simulate}
        r = results(model) if model not in hide else None
        if model in gives_result and r is None:
            r = {'time': [0.0, 1.0], 'T': [0.0, 1.0]}
        if r is not None:
            r = {k: v for k, v in r.items() if k not in drop.get(model, ())}
        n = counts.get(model, 2)
        if r is None:
            return {**base, 'ok': False, 'check': {'equations': None if model.startswith('Broken') else n, 'variables': None if model.startswith('Broken') else n, 'completed': not model.startswith('Broken')}, 'result': None}
        return {**base, 'check': {'equations': n, 'variables': n, 'completed': True}, 'result': r if simulate else None}
    return run


class StrictChecks(unittest.TestCase):
    def run_checks(self, fn, **kw):
        with mock.patch.object(dd, 'run_language_model', fake_run(**kw)):
            return fn()

    def test_exact_results_pass(self):
        checks = self.run_checks(dd.arrays_l22_live_all)
        self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
        self.assertGreaterEqual(len(checks), 15)
        checks = self.run_checks(dd.arrays_l22_version_dependent)
        self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
        self.assertGreaterEqual(len(checks), 25)

    def test_a_state_response_off_by_more_than_the_tolerance_fails_with_the_numbers(self):
        checks = self.run_checks(dd.arrays_l22_live_all, shift=1e-5)
        bad = dd.failures(checks)
        self.assertTrue(any('FnWallG の T3' in c.name for c in bad))
        with self.assertRaises(AssertionError) as caught:
            dd.require(checks, strict=True)
        for word in ('記録', '今', '許容'):
            self.assertIn(word, str(caught.exception))

    def test_the_type_error_that_produces_a_result_fails(self):
        bad = dd.failures(self.run_checks(dd.arrays_l22_live_all, gives_result=('BrokenFnType',)))
        self.assertTrue(any('BrokenFnType' in c.name for c in bad))

    def test_the_rule_violations_that_a_version_may_miss_do_not_fail_in_either_case(self):
        for gives in ((), ('BrokenFnEq', 'BrokenFnInput', 'BrokenFnArgs', 'BrokenFnSlot', 'BrokenFnDer', 'BrokenFnWhen', 'BrokenFnTime')):
            checks = self.run_checks(dd.arrays_l22_version_dependent, gives_result=gives)
            self.assertEqual(dd.failures(checks), [])
            for m in dd.L22_BROKEN_VERSION:
                self.assertTrue(any(c.name.startswith(f'{m}: 結果は') for c in checks), m)
        checks = self.run_checks(dd.arrays_l22_live_all)
        for m in dd.L22_BROKEN_VERSION:
            self.assertFalse(any(m in c.name for c in checks), m)       # STRICT では要求しない（S257 の final の置換が 1.27.2 で通った）

    def test_a_correct_model_without_a_result_fails_with_a_list(self):
        for model in GOOD:
            checks = self.run_checks(dd.arrays_l22_live_all, hide=(model,))
            self.assertTrue(dd.failures(checks), model)
            with self.assertRaises(AssertionError):
                dd.require(checks, strict=True)

    def test_a_missing_column_of_a_required_state_is_a_readable_failure(self):
        for model, names in REQUIRED_STATES.items():
            for n in names:
                checks = self.run_checks(dd.arrays_l22_live_all, drop={model: (n,)})
                bad = [c for c in dd.failures(checks) if '列が無い' in c.name and n in c.name]
                with self.subTest(f'{model} {n}'):
                    self.assertTrue(bad)
                    self.assertIn('この版の csv に在る列', bad[0].name)

    def test_the_version_dependent_forms_do_not_fail_without_a_result_or_a_column(self):
        checks = self.run_checks(dd.arrays_l22_version_dependent, hide=VERSION_DEPENDENT)
        self.assertEqual(dd.failures(checks), [])
        self.assertTrue(any('結果が出なかった' in c.name for c in checks))
        checks = self.run_checks(dd.arrays_l22_version_dependent, drop={'FnHoldRamp': ('Q',), 'FnVector': ('p[2]',), 'FnArrayOut': ('T',)})
        self.assertEqual(dd.failures(checks), [])
        self.assertTrue(any('列が無かった' in c.name and 'FnHoldRamp' in c.name for c in checks))

    def test_a_wrong_value_of_a_version_dependent_form_fails_when_the_result_is_there(self):
        base = fake_run()

        def run(share, model, mods='', simulate=True, flags=''):
            r = base(share, model, mods, simulate, flags)
            if model == 'FnHoldNoDer':
                r['result'] = {**r['result'], 'Q': [q + 1e-3 for q in r['result']['Q']]}
            return r
        with mock.patch.object(dd, 'run_language_model', run):
            bad = dd.failures(dd.arrays_l22_version_dependent())
        self.assertTrue(any('FnHoldNoDer' in c.name for c in bad))

    # S269: CI の 1.27.2（run 52475830341）は、derivative の無い external の erf（FnHoldExt）を止めず、Q が厳密解から最大 112 W ずれた結果を出した
    def test_a_model_that_the_local_version_stops_is_never_required_when_another_version_gives_a_result(self):
        base = fake_run()
        wrong = {'time': [60.0 * i for i in range(241)], 'T': [20.0 + 0.1 * i for i in range(241)], 'Q': [112.0 * (i % 2) - 3.0 for i in range(241)]}

        def run(share, model, mods='', simulate=True, flags=''):
            r = base(share, model, mods, simulate, flags)
            if model == 'FnHoldExt':
                r = {**r, 'ok': True, 'result': wrong}
            return r
        out = io.StringIO()
        with mock.patch.object(dd, 'run_language_model', run), contextlib.redirect_stdout(out):
            checks = dd.arrays_l22_version_dependent()
        self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
        self.assertTrue(any(c.name.startswith('FnHoldExt') and '値は照合しない' in c.name for c in checks))
        lines = [l for l in out.getvalue().splitlines() if l.startswith('LANG-DIAG|FnHoldExt|')]
        text = '\n'.join(lines)
        for word in ('rows: 241', 'max |T - exact|', 'max |Q - exact|', 'Q min', 'Q max'):
            self.assertIn(word, text)

    def test_the_models_that_the_local_version_stops_or_changes_are_only_recorded(self):
        base = fake_run()
        wild = {'time': [0.0, 1.0], 'T': [1e9, -1e9], 'Q': [1e9, -1e9], 'Tt': [5.0, 6.0], 'Gt': [1.0, 2.0]}

        def run(share, model, mods='', simulate=True, flags=''):
            r = base(share, model, mods, simulate, flags)
            if model in ('FnHoldExt', 'FnRecordCopy', 'FnUnset', 'WarnFnImpure') or model.startswith('BrokenFn'):
                r = {**r, 'ok': True, 'result': wild}
            return r
        with mock.patch.object(dd, 'run_language_model', run), contextlib.redirect_stdout(io.StringIO()):
            checks = dd.arrays_l22_version_dependent()
        self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
        self.assertEqual(dd.L22_LOCAL_STOP, ('FnHoldExt',))

    def test_the_notebook_calls_the_checks_inside_the_one_strict_cell_and_guarded(self):
        nb = read(ROOT / 'src/marimo/dd_language_arrays.py')
        self.assertIn('dd.guarded("L2-2", lambda: dd.arrays_l22_live_all())', nb)
        self.assertIn('dd.guarded("L2-2（版で変わる形）", lambda: dd.arrays_l22_version_dependent())', nb)
        self.assertLess(nb.index('mo.stop(not (run_omc.value or dd.STRICT))'), nb.index('dd.arrays_l22_live_all()'))
        self.assertEqual(nb.count('dd.arrays_l22_live_all()'), 1)
        self.assertIn('l2-2-functions.md', nb.split('mo.md("""')[1])


if __name__ == '__main__':
    unittest.main()
