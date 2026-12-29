"""Modelica 言語と道具の掘り下げ資料 arrays（L1-1 配列と for 方程式、S249）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- 記録（data/language-arrays/、手元の omc 1.28.0-dev.beta.2 の結果）が、厳密に決まる量（N からの式の数、定常の直線、N 個の ODE の厳密解、連続の解析解）と合うこと
- ページの数字・診断の鍵の語が記録と同じこと（主張ごとに 1 つ）。「最大」は全部の行・全部のセルで測る（src/Python/language/arrays.py の errors）
- omc のメッセージの 2 つの版の書き方（1.27.2 は `Class X has N equation(s)…`、1.28.0-dev は `globally balanced with N equation(s)…`）を、同じ関数が読むこと
- 「確かめる問い」（exercises/arrays.md）の形と、解答の数字の再計算
omc を動かすのは src/Modelica/language-experiments/arrays/refresh_language_arrays.py と、ノート src/marimo/dd_language_arrays.py だけ。
"""
import csv
import json
import math
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import arrays as A  # noqa: E402
import envelope  # noqa: E402
import fig_language_arrays as fig  # noqa: E402
import omc_run as O  # noqa: E402

DATA = ROOT / 'data/language-arrays'
FIG = ROOT / 'data/language-arrays-fig'
MO = ROOT / 'src/Modelica/language-experiments/arrays'
PAGE = ROOT / 'book/deep-dive/language/l1-1-arrays-for.md'
EXERCISES = ROOT / 'book/deep-dive/language/exercises/arrays.md'
TOL = 1000 * A.TOLERANCE          # ノートの許容（Tolerance の 1000 倍。手元の測定は Tolerance の 10 倍ほど）


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def page():
    return PAGE.read_text(encoding='utf-8')


def sci(x, digits=2):
    """ページの書き方: 1.23e-1（指数の先頭の 0 なし）。"""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{x:.{digits}e}')


DIAG = json.loads((DATA / 'diag.json').read_text(encoding='utf-8'))
PROV = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))


class ModelsAndExperiments(unittest.TestCase):
    def test_every_model_uses_msl_410_only_and_has_an_experiment(self):
        files = sorted(MO.glob('*.mo'))
        self.assertEqual([p.stem for p in files], ['ArrayOps', 'BrokenCondRef', 'BrokenEnumCompare', 'BrokenEnumIndex', 'BrokenExtraEq', 'BrokenFnArgs', 'BrokenFnDer', 'BrokenFnEq', 'BrokenFnInput', 'BrokenFnSlot', 'BrokenFnTime', 'BrokenFnType', 'BrokenFnWhen', 'BrokenIfVarying', 'BrokenIndexOverrun', 'BrokenMissingEq', 'BrokenRangeMinus', 'BrokenRecordHalf', 'BrokenSliceSize', 'BrokenVarSize', 'CondLoad', 'EnumProbe', 'FnArrayOut', 'FnDefaults', 'FnHoldExt', 'FnHoldExtDer', 'FnHoldInterp', 'FnHoldNoDer', 'FnHoldRamp', 'FnHoldSmooth', 'FnInline', 'FnInterp', 'FnRecord', 'FnRecordCopy', 'FnRecordOut', 'FnUnset', 'FnVector', 'FnWallG', 'LayerFlat', 'LayerTable', 'NodeRecord', 'RangeProbe', 'RangeProbeOriginal', 'RangeSizeA', 'RangeSizeB', 'RangeSubscriptFirst', 'RangeSubscriptLast', 'SizeInferred', 'SliceEnd', 'SliceProbe', 'TypeMinViolated', 'WallDirect', 'WallFaceFlux', 'WallIfN', 'WallSlice', 'WallSteady', 'WarnFnImpure'])
        for p in files:
            text = p.read_text(encoding='utf-8')
            self.assertIn('uses(Modelica(version = "4.1.0"))', text, p.name)
            self.assertRegex(text, r'experiment\(StartTime = 0, StopTime = [\d.e+-]+, Tolerance = 1e-10, Interval = [\d.]+\)', p.name)
            self.assertNotRegex(text, r'Buildings|AixLib|IBPSA', p.name)
            self.assertTrue(text.startswith('within ;\nmodel ' + p.stem), p.name)
            self.assertNotIn('/home/', text)

    def test_wall_models_carry_the_constants_that_the_exact_solutions_use(self):
        # 厳密解（arrays.py）が使う定数と、モデルの宣言が同じこと
        for name in ('WallDirect', 'WallFaceFlux', 'WallSteady'):
            text = (MO / f'{name}.mo').read_text(encoding='utf-8')
            for decl in ('L = 0.2', 'k = 1.4', 'rho = 2240', 'c = 840', 'Tleft = 1', 'Tright = 0', 'N(min = 2) = 8'):
                self.assertIn(decl, text, f'{name}: {decl}')
            if name != 'WallSteady':
                self.assertIn(f'StopTime = {int(A.STOP)}', text)
        self.assertEqual((A.L, A.K, A.RHO, A.CP, A.T_LEFT, A.T_RIGHT), (0.2, 1.4, 2240.0, 840.0, 1.0, 0.0))
        self.assertEqual((A.STOP, A.TOLERANCE, A.INTERVAL), (7200.0, 1e-10, 60.0))

    def test_broken_models_say_so_in_their_names_and_descriptions(self):
        for p in sorted(MO.glob('Broken*.mo')):
            self.assertIn('Broken on purpose', p.read_text(encoding='utf-8'), p.name)

    def test_the_concrete_is_the_one_of_hvac_l2_12(self):
        # ページが「物性は hvac L2-12 と同じ」と書く。引かれた側（src/Python/hvac/envelope.py）の今の値と照合する
        self.assertEqual(envelope.MATERIALS['concrete'], (A.K, A.RHO, A.CP))
        self.assertIn('l2-12-wall-finite-difference.md', page())
        self.assertTrue((ROOT / 'book/deep-dive/hvac/l2-12-wall-finite-difference.md').is_file())


class CountsOfEquations(unittest.TestCase):
    def test_counts_follow_n_and_2n_plus_1(self):
        got = {(r['model'], int(r['N'])): (int(r['equations']), int(r['variables'])) for r in rows('counts.csv')}
        for n in A.SIZES:
            self.assertEqual(got[('WallDirect', n)], (n, n))
            self.assertEqual(got[('WallFaceFlux', n)], (2 * n + 1, 2 * n + 1))
        self.assertEqual(got[('WallSteady', 8)], (8, 8))
        self.assertEqual(got[('ArrayOps', 5)], (12, 12))          # z 5 + dotSum 1 + y 5 + dotLoop 1。N = 5 のとき 2N + 2
        self.assertEqual(got[('RangeProbe', 5)], (14, 14))         # nFill 1 + a 4 + b 5 + nA・lastA・nB・firstB 4（S253。元の形は 5 だった）
        for r in rows('counts.csv'):
            self.assertEqual((int(r['equations']), int(r['variables'])), (int(r['predicted_equations']), int(r['predicted_variables'])), r)

    def test_the_equation_count_is_the_sum_of_the_loop_lengths(self):
        # WallDirect: 端 2 本 + for i in 2:N - 1（N - 2 本）、WallFaceFlux: 面 q の 2 本 + for i in 2:N（N - 1 本）+ for i in 1:N（N 本）= 2N + 1
        for n in A.SIZES:
            self.assertEqual(2 + len(range(2, n - 1 + 1)), n)
            self.assertEqual(2 + len(range(2, n + 1)) + len(range(1, n + 1)), 2 * n + 1)

    def test_page_table_is_the_record(self):
        text = page()
        for r in rows('counts.csv'):
            if r['model'] == 'WallDirect':
                ff = next(x for x in rows('counts.csv') if x['model'] == 'WallFaceFlux' and x['N'] == r['N'])
                self.assertIn(f"| {r['N']} | {r['equations']}・{r['variables']} | {ff['equations']}・{ff['variables']} |", text)

    def test_the_n_equals_1_failure_is_the_end_cell_reading_t2(self):
        d = DIAG['WallDirect(N=1)']
        self.assertFalse(d['completed'])
        self.assertIn("Subscript '2' for dimension 1 (size = 1) of T is out of bounds.", d['diag'])
        source = (MO / 'WallDirect.mo').read_text(encoding='utf-8')
        self.assertIn('C * der(T[1]) = 2 * G * (Tleft - T[1]) + G * (T[2] - T[1]);', source)


class ExactQuantities(unittest.TestCase):
    def test_steady_state_is_the_straight_line(self):
        for r in rows('steady.csv'):
            self.assertLessEqual(float(r['max_error_vs_line']), TOL, r)
        self.assertEqual([r['N'] for r in rows('steady.csv')], ['4', '8', '32'])
        # 厳密解の側: 直線は、端に半セルの 2G を置いた式の定常解（残差が 0）
        for n in (2, 8, 32):
            s = A.steady(n)
            g, dx = 1.0, A.L / n
            self.assertAlmostEqual(2 * g * (A.T_LEFT - s[0]) + g * (s[1] - s[0]), 0.0, delta=1e-12)
            self.assertAlmostEqual(g * (s[-2] - s[-1]) + 2 * g * (A.T_RIGHT - s[-1]), 0.0, delta=1e-12)
            self.assertAlmostEqual(s[0] - A.T_LEFT, -(A.T_LEFT - A.T_RIGHT) * dx / (2 * A.L), delta=1e-12)

    def test_the_ode_exact_solution_satisfies_the_ode(self):
        # semi_discrete が、モデルの式（C dT/dt = ...）の解であること。数値の微分と式の右辺を比べる
        n, t, h = 8, 5000.0, 1e-3
        T = A.semi_discrete(n, t)
        up, dn = A.semi_discrete(n, t + h), A.semi_discrete(n, t - h)
        dx = A.L / n
        c, g = A.RHO * A.CP * dx, A.K / dx
        for i in range(n):
            left = 2 * g * (A.T_LEFT - T[0]) if i == 0 else g * (T[i - 1] - T[i])
            right = 2 * g * (A.T_RIGHT - T[-1]) if i == n - 1 else g * (T[i + 1] - T[i])
            self.assertAlmostEqual(c * (up[i] - dn[i]) / (2 * h), left + right, delta=1e-6 * g)
        self.assertTrue(all(abs(v) < 1e-12 for v in A.semi_discrete(n, 0.0)))

    def test_continuum_solution_meets_the_boundary_and_initial_values(self):
        self.assertAlmostEqual(A.continuum(0.0, 1000.0), A.T_LEFT, delta=1e-9)
        self.assertAlmostEqual(A.continuum(A.L, 1000.0), A.T_RIGHT, delta=1e-9)
        self.assertAlmostEqual(A.continuum(0.25 * A.L, 1e6), 0.75, delta=1e-9)

    def test_record_errors_match_the_exact_solution_of_the_ode(self):
        # 記録の「連続の解析解との最大誤差」は、omc の結果から測った。N 個の ODE の厳密解から測った値と、許容（Tolerance の 1000 倍）以内で合う
        for r in rows('errors.csv'):
            n = int(r['N'])
            self.assertAlmostEqual(float(r['max_error_vs_continuum']), A.space_error(n), delta=TOL, msg=r)

    def test_the_solver_difference_is_far_below_the_space_error_for_every_n(self):
        for r in rows('errors.csv'):
            solver, space = float(r['max_diff_vs_ode_exact']), float(r['max_error_vs_continuum'])
            self.assertLessEqual(solver, TOL, r)
            self.assertGreaterEqual(space / solver, 1e5, r)          # 本文「5 桁以上小さい」。最小は N = 32 の約 8e5 倍
            self.assertEqual(int(r['rows']), 62)                       # 3600 s から 7200 s まで 60 s ごとの 61 行 + 終端の重複 1 行

    def test_errors_fall_by_about_a_quarter_each_doubling_over_the_whole_range(self):
        errs = {int(r['N']): float(r['max_error_vs_continuum']) for r in rows('errors.csv')}
        self.assertEqual(sorted(errs), list(A.SIZES))
        orders = []
        for a, b in zip(A.SIZES, A.SIZES[1:]):
            self.assertLess(errs[b], errs[a], (a, b))                  # どの倍加でも減る
            orders.append(A.order(errs[a], errs[b]))
        self.assertTrue(all(1.8 <= o <= 2.2 for o in orders), orders)    # 2 次（端まで。N = 2 → 4 から 16 → 32 まで）
        for r, o in zip(rows('errors.csv')[1:], orders):
            self.assertAlmostEqual(float(r['order_vs_half_N']), o, delta=1e-3)

    def test_the_largest_error_over_the_rows_is_at_the_first_row(self):
        # 本文と解答の「誤差は早い時刻に最大」: 3600 s の行の誤差が、3600〜7200 s の最大と同じ（全部の行で測ってこの値）
        for n in A.SIZES:
            self.assertAlmostEqual(A.space_error(n, 3600.0, 3600.0), A.space_error(n), delta=1e-15, msg=n)
            self.assertGreater(A.space_error(n, 3600.0, 3600.0), A.space_error(n, 7200.0, 7200.0), n)

    def test_two_ways_of_writing_the_wall_give_the_same_temperatures(self):
        r = rows('styles.csv')
        self.assertEqual(len(r), 1)
        self.assertEqual((r[0]['pair'], r[0]['N']), ('WallDirect vs WallFaceFlux', '8'))
        self.assertLessEqual(float(r[0]['max_diff_all_rows']), TOL)

    def test_array_operations_and_ranges(self):
        v = {r['name']: float(r['value']) for r in rows('arrayops.csv')}
        n = 5
        w, vv = [0.5] * n, list(range(1, n + 1))
        self.assertEqual(v['dotLoop'], v['dotSum'])
        self.assertEqual(v['dotSum'], sum(a * b for a, b in zip(w, vv)))
        for i in range(1, n + 1):
            self.assertEqual(v[f'z[{i}]'], v[f'y[{i}]'])
            self.assertEqual(v[f'z[{i}]'], w[i - 1] * vv[i - 1])
        # 1:N-1 は 1:(N-1)（N - 1 個、最後は N - 1）。(1:N) .- 1 は 0 から N - 1（N 個、添字 1 は 0）
        self.assertEqual((v['nFill'], v['nA'], v['lastA'], v['nB'], v['firstB']), (n, n - 1, n - 1, n, 0))
        self.assertEqual(len(range(1, (n - 1) + 1)), v['nA'])
        self.assertNotEqual(len(range(1, n + 1)) - 1, v['nB'])           # (1:N) - 1 の読み（N - 1 個）は違う


class Diagnostics(unittest.TestCase):
    def test_key_phrases_of_each_broken_model(self):
        d = DIAG
        self.assertIn("Subscript '9' for dimension 1 (size = 8) of T is out of bounds.", d['BrokenIndexOverrun']['diag'])
        self.assertFalse(d['BrokenIndexOverrun']['completed'])
        self.assertIsNone(d['BrokenIndexOverrun']['equations'])
        m = d['BrokenMissingEq']
        self.assertEqual((m['equations'], m['variables'], m['too_few'], m['too_many']), (7, 8, True, False))
        self.assertIn('Too few equations, under-determined system. The model has 7 equation(s) and 8 variable(s).', m['diag'])
        self.assertIn('Variable T[1] does not have any remaining equation', m['diag'])
        e = d['BrokenExtraEq']
        self.assertEqual((e['equations'], e['variables'], e['too_few'], e['too_many']), (9, 8, False, True))
        self.assertIn('Too many equations, over-determined system. The model has 9 equation(s) and 8 variable(s).', e['diag'])
        r = d['BrokenRangeMinus']
        self.assertIn('Cannot resolve type of expression (1:N) - 1. The operands have types Integer[N], Integer.', r['diag'])
        for name, one in d.items():
            self.assertFalse(one['produced_result'], name)             # どれも結果が出ない
            self.assertEqual(one['omc'], 'v1.28.0-dev.beta.2+cmake', name)
            self.assertNotIn('/home/', one['diag'] + one['check_text'], name)      # パスは <REPO> に置き換えてある
        self.assertIn('<REPO>', m['diag'])

    def test_the_overrun_index_is_n_plus_1_and_the_missing_cell_is_n_minus_1(self):
        n = 8
        text = (MO / 'BrokenIndexOverrun.mo').read_text(encoding='utf-8')
        self.assertIn('for i in 2:N loop', text)
        self.assertIn('T[i + 1]', text)
        self.assertIn(f"Subscript '{n + 1}'", DIAG['BrokenIndexOverrun']['diag'])           # 9 = N + 1。範囲の上端
        text = (MO / 'BrokenMissingEq.mo').read_text(encoding='utf-8')
        rng = re.search(r'for i in 2:N - (\d+) loop', text)
        self.assertEqual(int(rng.group(1)), 2)
        covered = {1, n} | set(range(2, n - 2 + 1))                      # 端の 2 本と for が作る式のセル
        self.assertEqual(sorted(set(range(1, n + 1)) - covered), [n - 1])  # 式の無いセルは T[7]。診断が挙げる T[1] ではない
        self.assertEqual(len(covered), DIAG['BrokenMissingEq']['equations'])
        extra = (MO / 'BrokenExtraEq.mo').read_text(encoding='utf-8')
        self.assertIn('T[N] = Tright;', extra)
        self.assertEqual(DIAG['BrokenExtraEq']['equations'], n + 1)

    def test_page_table_quotes_the_record(self):
        text = page()
        section = text.split('## 壊した例を読む')[1].split('## 数値例')[0]
        for line in section.splitlines():
            m = re.match(r'^\| (\w+(?:（N = 1）)?) \|.*\| `(.+)` \|$', line)
            if m:
                key = {'WallDirect（N = 1）': 'WallDirect(N=1)'}.get(m.group(1), m.group(1))
                self.assertIn(m.group(2), DIAG[key]['diag'], line)
        self.assertEqual(len(re.findall(r'^\| (?:Broken|WallDirect)', section, re.M)), 5)
        self.assertIn('Variable T[1] does not have any remaining equation', section)

    def test_check_model_text_of_the_two_versions_is_read_by_one_function(self):
        new = 'Check of X completed successfully.\nThe model is globally balanced with 17 equation(s) and variable(s).\n0 of these are trivial equation(s).'
        old = 'Check of ModelicaLearningJP.RC completed successfully.\nClass ModelicaLearningJP.RC has 1 equation(s) and 1 variable(s).'
        few = 'Check of X completed successfully.\nThe model has 7 equation(s) and 8 variables(s).\n0 of these are trivial equation(s).\nError: The model has 1 equation(s) too few.'
        failed = 'Check of X failed with 1 error(s).'
        p = O.parse_check(new)
        self.assertEqual((p['equations'], p['variables'], p['balanced'], p['completed']), (17, 17, True, True))
        p = O.parse_check(old)
        self.assertEqual((p['equations'], p['variables'], p['balanced']), (1, 1, True))
        p = O.parse_check(few)
        self.assertEqual((p['equations'], p['variables'], p['balanced'], p['too_few']), (7, 8, False, True))
        p = O.parse_check(failed)
        self.assertEqual((p['completed'], p['failed'], p['equations'], p['balanced']), (False, True, None, None))
        # 1.27.2 の書き方は 03 章が CI の印字として引いている。本文の「1.27.2 は Class X has N equation(s)…」はそれ
        self.assertIn('Class ModelicaLearningJP.RC has 1 equation(s) and 1 variable(s).', (ROOT / 'book/chapters/03-language.md').read_text(encoding='utf-8'))

    def test_scrub_replaces_absolute_paths(self):
        home = '/' + 'home' + '/user'          # 絶対パスは試験の入力にだけ組み立てる（書いたファイルに残さない）
        text = f'[{O.ROOT}/src/Modelica/x.mo:1:1-1:2:writable] Error in {home}/.openmodelica/libraries/Modelica 4.1.0+maint.om/Blocks/package.mo and /tmp/lang_abc/run.mos'
        out = O.scrub(text)
        self.assertNotIn('/home/', out)
        self.assertNotIn('/tmp/', out)
        self.assertIn('<REPO>/src/Modelica/x.mo', out)
        self.assertIn('<MSL>/Blocks/package.mo', out)


class Provenance(unittest.TestCase):
    def test_the_record_says_which_version_made_it_and_what_was_not_run(self):
        self.assertEqual(PROV['omc'], 'v1.28.0-dev.beta.2+cmake')
        self.assertEqual(PROV['msl'], '4.1.0')
        self.assertEqual(PROV['explicit_run']['method'], 'dassl')
        self.assertEqual((PROV['explicit_run']['tolerance'], PROV['explicit_run']['stop_time'], PROV['explicit_run']['intervals']), (A.TOLERANCE, A.STOP, 120))
        self.assertIn('cvode', ' '.join(PROV['default_of_this_omc']['log_lines']))        # 本文「method を渡さないと cvode を選ぶ」
        self.assertIn("method = 'auto'", PROV['default_of_this_omc']['simulation_options'])
        self.assertIn('dassl', PROV['default_of_omc_1.27.2'])
        self.assertIn('Not run again', PROV['default_of_omc_1.27.2'])
        self.assertIn('1.27.2', PROV['not_run_with'])
        self.assertIn('main', PROV['not_run_with'])
        self.assertIn('globally balanced', PROV['check_model_text'])
        for file in DATA.iterdir():
            if file.suffix in ('.csv', '.json', '.svg'):
                self.assertNotIn('/home/', file.read_text(encoding='utf-8'), file.name)

    def test_the_page_says_what_ci_1_27_2_ran(self):
        # S259: main に入ったあと、CI の run 52441958705（omc 1.27.2）で実行された。「main に入ったあとで確かめます」「文面は【未確認】」は、事実に置き換えた
        text = page()
        self.assertIn('CI の 1.27.2（run 52441958705）でも、照合は通りました', text)
        self.assertIn('鍵の語は 2 つの版で同じです', text)
        self.assertNotIn('main に入ったあと', text)
        self.assertNotIn('1.27.2 の文面は【未確認】', text)
        self.assertIn('1.28.0-dev.beta.2', text)


class PageAndFigures(unittest.TestCase):
    def test_the_numbers_of_the_page_are_the_record(self):
        text = page()
        for r in rows('errors.csv'):
            order = format(float(r['order_vs_half_N']), '.2f') if r['order_vs_half_N'] else ''
            self.assertIn(f"| {r['N']} | {sci(float(r['max_error_vs_continuum']))} | {order} |".replace('|  |', '| |'), text)
        steady = max(float(r['max_error_vs_line']) for r in rows('steady.csv'))
        self.assertIn(f'{steady:.1e}'.replace('e-0', 'e-') + ' K', text)
        diffs = [float(r['max_diff_vs_ode_exact']) for r in rows('errors.csv')]
        self.assertIn(f"{sci(min(diffs), 1)}〜{sci(max(diffs), 1)} K", text)
        self.assertIn(f"{sci(float(rows('styles.csv')[0]['max_diff_all_rows']), 1)} K", text)
        self.assertIn('許容は `Tolerance` の 1000 倍（1e-7 K）', text)
        self.assertAlmostEqual(TOL, 1e-7, delta=1e-20)
        self.assertIn('7.5', text)
        v = {r['name']: float(r['value']) for r in rows('arrayops.csv')}
        self.assertEqual((v['dotLoop'], v['dotSum']), (7.5, 7.5))

    def test_every_figure_is_the_one_the_record_draws(self):
        with tempfile.TemporaryDirectory() as tmp:
            fig.build(tmp)
            for name in ('l11_error.svg', 'l11_profile.svg'):
                self.assertEqual((Path(tmp) / name).read_text(encoding='utf-8'), (FIG / name).read_text(encoding='utf-8'), name)
        text = page()
        for name in ('l11_error.svg', 'l11_profile.svg'):
            self.assertIn(f'../../../data/language-arrays-fig/{name}', text)

    def test_the_profile_record_is_the_exact_solution_at_the_last_time(self):
        for r in rows('profile.csv'):
            n, x = int(r['N']), float(r['x_m'])
            self.assertAlmostEqual(float(r['T_continuum']), A.continuum(x, A.STOP), delta=1e-8)
            i = round(x / (A.L / n) + 0.5)
            self.assertAlmostEqual(float(r['T_omc']), A.semi_discrete(n, A.STOP)[i - 1], delta=TOL)

    def test_sources_are_the_four_spec_chapters(self):
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        for n, chapter in ((1154, 'arrays'), (1155, 'equations'), (1156, 'operators-and-expressions'), (1157, 'statements-and-algorithm-sections')):
            self.assertRegex(refs, rf'(?m)^\[{n}\] https://specification\.modelica\.org/maint/3\.6/{chapter}\.html .*〔一部、2026-12-26〕$')
        ledger = json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))['sources']
        got = {s['id']: s for s in ledger if 1154 <= s['id'] <= 1157}
        self.assertEqual(sorted(got), [1154, 1155, 1156, 1157])
        self.assertTrue(all(s['read_level'] == 'partial' for s in got.values()))


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

KINDS = {'手計算', '実行', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L1-1-1')
def _():
    n = 6
    dx = A.L / n
    return [n - 2, 2 + (n - 2), 2 * n + 1, A.L * 1000, dx * 1000, dx, A.K / dx, A.RHO * A.CP * dx]


@check('L1-1-2')
def _():
    e = {n: A.space_error(n, 7200.0, 7200.0) for n in (4, 8, 16)}
    table = {int(r['N']): float(r['max_error_vs_continuum']) for r in rows('errors.csv')}
    return [e[4], e[8], e[16], A.order(e[4], e[8]), A.order(e[8], e[16]), table[4], e[4]]


@check('L1-1-3')
def _():
    n = 8
    covered = {1, n} | set(range(2, n - 2 + 1))
    missing = sorted(set(range(1, n + 1)) - covered)
    return [DIAG['BrokenMissingEq']['equations'], DIAG['BrokenMissingEq']['variables'], len(range(2, n - 2 + 1)), missing[0], n - 1]



@check('L1-2-1')
def _():
    mid = A.midpoint(0.8, 0.1, 20, 0)
    return [3 * 2, 2 * 2 + 1, mid['T'], mid['q']]


@check('L1-2-2')
def _():
    tau = A.layer_tau('Wood')
    t90 = -tau * math.log(1 - 0.9)
    assert abs(A.layer_exact('Wood', t90) - 0.9) < 1e-12
    return [A.layer_tau('Concrete'), A.layer_tau('Brick'), tau, t90, t90 / 3600, 0.1]


@check('L1-2-3')
def _():
    v = {r['name']: r['value'] for r in rows('l12_values.csv')}
    return [float(v['EnumProbe idx']), float(v['EnumProbe back']), 1.0, 4.0]


@check('L2-1-1')
def _():
    n = 12
    return [len(range(2, n - 1 + 1)), 2 + len(range(2, n - 1 + 1)), len(range(1, n - 1 + 1)), len(range(2, 2 - 1 + 1)), 2 + len(range(2, 2 - 1 + 1)), len(range(1, n - 1 + 1)) - len(range(2, n - 1 + 1))]


@check('L2-1-2')
def _():
    t90 = -(A.COND_C / A.COND_G) * math.log(0.1)
    return [A.cond_steady(False), A.cond_steady(True), A.COND_QS, A.COND_G, A.COND_C, A.COND_C / A.COND_G, A.cond_exact(10000.0, True), A.cond_exact(10000.0, False), 0.1, t90]


@check('L2-1-3')
def _():
    cnt = {(r['model'], r['mods']): (int(r['equations']), int(r['variables'])) for r in rows('l21_counts.csv')}
    d = json.loads((DATA / 'l21_diag.json').read_text(encoding='utf-8'))['BrokenIfVarying']
    return [cnt[('WallIfN', 'N=1')][0], cnt[('WallIfN', 'N=1')][1], cnt[('WallIfN', 'N=8')][0], cnt[('WallIfN', 'N=8')][1], d['variables'], 0.5]


@check('L2-2-1')
def _():
    r = 0.2 / 1.4 + 0.05 / 0.04
    return [0.2 / 1.4, 0.05 / 0.04, r, 1.0 / r, 2e4 * r, 2e4 * r / 3600]


@check('L2-2-2')
def _():
    return [A.psat(20), A.psat(25), A.psat(25) / A.psat(20), (A.psat(25) / A.psat(20) - 1.0) * 100.0, A.psat(20, b=237.7, a=17.27), A.psat(20, b=237.7, a=17.27) - A.psat(20)]


@check('L2-2-3')
def _():
    h = {r['model']: r for r in rows('l22_hold.csv')}
    return [float(h['FnHoldRamp']['max_Q_error']), float(h['FnHoldExtDer']['max_Q_error'])]


NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')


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
    problems = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S)}
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S)}
    return text, problems, ans


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.ans = parse_exercises()

    def test_shape(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（Modelica 言語と道具の掘り下げ資料）arrays'))
        self.assertEqual(set(self.problems), set(self.ans))
        self.assertEqual(list(self.problems), ['L1-1-1', 'L1-1-2', 'L1-1-3', 'L1-2-1', 'L1-2-2', 'L1-2-3', 'L2-1-1', 'L2-1-2', 'L2-1-3', 'L2-2-1', 'L2-2-2', 'L2-2-3'])
        for pid, (kinds, body) in self.problems.items():
            self.assertTrue(set(kinds.split('・')) <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
        self.assertIn('## L1-1 ', self.text)
        self.assertIn('## L1-2 ', self.text)
        self.assertIn('## L2-1 ', self.text)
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
        self.assertGreater(verified, 8)

    def test_the_answer_of_problem_3_names_the_cell_without_an_equation(self):
        ans = self.ans['L1-1-3']
        self.assertIn('`T[7]`', ans)
        self.assertIn('2:N - 1', ans)

    def test_entry_lists_the_file_with_count(self):
        index = (ROOT / 'book/deep-dive/language/index.md').read_text(encoding='utf-8')
        row = re.search(r'\[[^\]]*\]\(exercises/arrays\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口に arrays.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid in CHECKS:
            print(pid, [float(f'{v:.5g}') for v in CHECKS[pid]()])
    else:
        unittest.main()
