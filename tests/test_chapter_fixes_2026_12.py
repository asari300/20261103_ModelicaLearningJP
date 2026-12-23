"""章の演習の監査（S186〜S188）が見つけた、章の本文の誤りの直し（S189）。標準ライブラリだけ、通信しない、omc・cargo を呼ばない。

どの項目も、先に再計算・コードの挙動・記録のファイルで事実を決め、章の文がそれに合うことを見る（直す前はここが落ちた）。

- 1: 08 章「ソルバ名・許容誤差・出力間隔は記録に無く【未確認】」。CI の run 48304977822 のログに dassl・1e-6・500 区間がある（data/chapter-fixes-2026-12/）
- 2: 09 章「1.75 乗は f の変化を無視した見積もり」。1.75 乗は f ∝ Re^(-1/4) を含む。この管の局所の指数は約 1.95 で、f の指数は約 -0.05
- 3: 11 章の表の「14.62（09 章）」の行は 14.6223 kg/s の値（Re 372354、611.8 kW）。14.62 なら Re 372295、611.7 kW
- 4: 16 章 `STATUS.md:14` は 16 行、「記録のある t_run は 12 s だけ」は README に 2.9 s・10.2 s の記録がある（条件が違うので並べない）
- 5: 20 章「残る 9 個は既定の false」。maxOutputDerivativeOrder は整数で既定 0、false は 8 個
- 6: 23 章「手元の cargo は未実行」「後始末の 4 件は CI の記録が無い」。手元で 7 件成功・1 件 ignore（実 FMU の試験は手元では未実行）。CI の rust ジョブ run 51244138043 のログに fmi_shutdown.rs の 4 件成功がある
- 7: 31 章「decode_dpt9 は弾かない」。同じ章の 38 行もコードも弾く
- 8: 33 章「G が 1 % ずれた残差は雑音の 0.6 倍」。残差 99 kJ = 雑音の実現値 -93 kJ + ずれの動き 192 kJ（雑音の 1.1 倍）
- 9: 演習 20 のヒントの「原理の節」は、実際は節「FMI 2 と FMI 3 の違い」
- 字数: 8 章の字（doc/sessions/S047-book-plan/inventory.py と同じ数え方）は、直す前の値を超えない
"""
import csv
import importlib.util
import math
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/figures', 'src/Python/controls'):
    sys.path.insert(0, str(ROOT / sub))
import adapters  # noqa: E402
import fig_catalog_matrix as fcm  # noqa: E402
import fig_fmu_anatomy as fa  # noqa: E402
import fig_pipe_flow as pf  # noqa: E402
import fig_solver_om as so  # noqa: E402

CH = ROOT / 'book/chapters'
DATA = ROOT / 'data/chapter-fixes-2026-12'


def text(path):
    return Path(path).read_text(encoding='utf-8')


def chapter(n):
    return text(next(CH.glob(f'{n:02d}-*.md')))


def lines(path):
    return text(path).splitlines()


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:70]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:70]}')


class SolverOptionsRecorded(T):
    """1: 08 章。CI のログの simulationOptions（dassl・1e-6・500 区間）が章に書かれ、【未確認】から外れる。"""

    @classmethod
    def setUpClass(cls):
        with (DATA / 'ci_omc_simulate_options.csv').open(newline='') as f:
            cls.rows = {r['model']: r for r in csv.DictReader(f)}
        cls.ch = chapter(8)

    def test_the_record_is_the_three_models_of_the_chapter(self):
        self.assertEqual(sorted(self.rows), ['HeatCapacity', 'RC', 'SpringMass'])
        for r in self.rows.values():
            self.assertEqual((r['method'], r['tolerance'], r['number_of_intervals'], r['run']), ('dassl', '1e-6', '500', '48304977822'))
        self.assertEqual((self.rows['SpringMass']['stop_time_s'], self.rows['HeatCapacity']['stop_time_s']), ('20.0', '600.0'))

    def test_verify_mos_only_gives_a_stop_time_so_the_options_are_the_defaults(self):
        for line in lines(ROOT / 'src/Modelica/verify.mos'):
            if line.startswith('simulate('):
                for key in ('method', 'tolerance', 'numberOfIntervals', 'startTime'):
                    self.assertNotIn(key + '=', line)

    def test_the_chapter_says_what_the_log_printed(self):
        for s in ('dassl', '1e-6', '500 区間', '48304977822'):
            self.assertIn(s, self.ch.split('## 制約と出典')[0])

    def test_the_unconfirmed_notes_are_gone_but_the_cause_of_the_heat_difference_stays(self):
        self.assertNotIn('出力間隔は記録に無く', self.ch)
        self.assertNotIn('積分法・許容誤差・出力間隔', self.ch)
        self.assertIn('3.99e-4 K の原因', self.ch.split('## 制約と出典')[1])   # 残る【未確認】は、部品版と式版の熱の差の原因

    def test_the_notebook_and_the_explainer_do_not_copy_the_old_sentence(self):
        self.assertNotIn('記録に無い【未確認】', text(ROOT / 'src/marimo/ch08_spring_heat_balance.py'))
        self.assertNotIn('記録に無く【未確認】', text(ROOT / 'book/figures/explainers/ch08-spring-heat-balance.src.html'))
        self.assertNotIn('記録に無く【未確認】', text(ROOT / 'book/figures/explainers/ch08-spring-heat-balance.html'))


class ExponentOfFlow(T):
    """2: 09 章。1.75 乗は f の変化を含む（f ∝ Re^(-1/4)）。この管では局所の指数が 1.95、f の指数が -0.05。"""

    def test_local_exponent_of_the_pressure_drop_at_the_operating_point(self):
        m = pf.solve()
        exponent = math.log2(pf.pressure_drop(2 * m)[0] / pf.pressure_drop(m)[0])
        self.assertAlmostEqual(exponent, 1.952, places=3)
        f_exponent = math.log2(pf.friction(pf.pressure_drop(2 * m)[1]) / pf.friction(pf.pressure_drop(m)[1]))
        self.assertAlmostEqual(f_exponent, exponent - 2, places=9)        # dp ∝ f v^2 なので、指数 = 2 + f の指数
        self.assertAlmostEqual(f_exponent, -0.048, places=3)              # 1.75 乗なら -0.25（Blasius）

    def test_the_chapter_does_not_call_the_1_75_estimate_one_that_ignores_f(self):
        ch = chapter(9)
        self.assertNotIn('f の変化を無視した別の見積もり', ch)
        self.assertIn('1.95', ch)
        self.assertIn('Re^(-1/4)', ch)


class RowOfTheTable(T):
    """3: 11 章の表の最初の行。見出しの流量で計算し直すと、行の Re・Q・tau になる。"""

    @classmethod
    def setUpClass(cls):
        rows = [l for l in lines(CH / '11-buildings.md') if l.startswith('| ') and '09 章' in l]
        assert len(rows) == 1, rows
        cls.cells = [c.strip() for c in rows[0].strip('|').split('|')]

    def test_the_first_row_is_computed_with_the_flow_in_its_header(self):
        m = float(re.match(r'[\d.]+', self.cells[0]).group(0))
        v = m / (pf.RHO * pf.AREA)
        re_number = pf.RHO * v * pf.D / pf.MU
        shown = [float(c) for c in self.cells[1:]]
        self.assertEqual([f'{v:.2f}', f'{re_number:.0f}', f'{pf.L / v:.3f}', f'{m * 4184 * 10 / 1000:.1f}'], [f'{shown[0]:.2f}', f'{shown[1]:.0f}', f'{shown[2]:.3f}', f'{shown[3]:.1f}'])

    def test_the_header_is_the_solution_of_chapter_9_not_its_rounding(self):
        self.assertTrue(self.cells[0].startswith(f'{pf.solve():.4f}'), self.cells[0])
        self.assertEqual([f'{4 * 14.62 / (math.pi * pf.D * pf.MU):.0f}'], ['372295'])   # 丸めた 14.62 だと Re は 372295


class RecordedRunTimes(T):
    """4: 16 章。引く行番号と、記録のある t_run の数（12 s・2.9 s・10.2 s の 3 件。条件が違うので 1 つの式には入れない）。"""

    @classmethod
    def setUpClass(cls):
        cls.ch = chapter(16)
        cls.readme = lines(ROOT / 'src/Modelica/external/README.md')
        cls.status = lines(ROOT / 'doc/reports/STATUS.md')

    def test_the_cited_lines_hold_the_records(self):
        for path, n in re.findall(r'`((?:doc/reports/STATUS|src/Modelica/external/README)\.md):(\d+)`', self.ch):
            body = (self.status if 'STATUS' in path else self.readme)[int(n) - 1]
            self.assertTrue('12 秒' in body, f'{path}:{n}')
        self.assertIn('42466555449', self.status[15])                       # 12 s の行は 16 行（14 行は 12 ジョブの行）

    def test_the_repository_records_three_run_times_of_different_models(self):
        readme, status = '\n'.join(self.readme), '\n'.join(self.status)
        self.assertIn('全体で 12 秒', readme)
        self.assertIn('1000 s を全体 2.9 秒', readme)
        self.assertIn('（全体 10.2 秒）', status)
        self.assertEqual(len(re.findall(r'全体(?:で | )?\d+(?:\.\d+)? 秒', readme)), 3)

    def test_the_chapter_does_not_say_the_only_record_is_12_s(self):
        for s in ('12 s だけ', '記録がある候補は 15 件中', 'STATUS.md:14'):
            self.assertNotIn(s, self.ch)
        for s in ('記録のある `t_run` は 3 件', '2.9 s', '10.2 s', '`t_run` を使える候補は 15 件中 1 件'):   # 15 件中 1 件 は図のモジュールの T_RUN（見積もりに使う 1 件）
            self.assertIn(s, self.ch)
        self.assertEqual(sorted(fcm.T_RUN), ['buildings'])

    def test_the_pages_that_copied_the_sentence_do_not_say_it_either(self):
        for rel, old in (('book/figures/explainers/ch16-library-selection-matrix.src.html', '12 s だけ'),
                         ('book/figures/explainers/ch16-library-selection-matrix.html', '12 s だけ'),
                         ('src/marimo/ch16_library_selection_matrix.py', '12 s だけ'),
                         ('src/marimo/ch16_library_selection_matrix.py', '12 s の 1 件だけ'),
                         ('src/marimo/ch17_domain_map.py', '12 s だけ'),
                         ('book/deep-dive/optimization/l1-11-cost-reproducibility.md', '12 s だけ'),
                         ('book/deep-dive/optimization/index.md', '12 s だけ'),
                         ('book/deep-dive/optimization/l3-1-omc-override-sweep.md', '12 s だけ')):
            self.assertNotIn(old, text(ROOT / rel), rel)


class MaxOutputDerivativeOrder(T):
    """5: 20 章。CoSimulation の任意の属性 10 個のうち、熱 FMU が宣言するのは 1 個。残る 9 個は、8 個が boolean で false、1 個が整数で 0。"""

    def test_nine_defaults_of_which_eight_are_false_and_one_is_zero(self):
        cs = ET.parse(ROOT / 'src/C/thermal-fmu/modelDescription.xml').getroot().find('CoSimulation')
        declared = [k for k in fa.CS_FLAGS if k in cs.attrib]
        rest = [k for k in fa.CS_FLAGS if k not in cs.attrib]
        self.assertEqual((len(fa.CS_FLAGS), declared, len(rest)), (10, ['canHandleVariableCommunicationStepSize'], 9))
        self.assertEqual(so.FLAG_DEFAULT, {'maxOutputDerivativeOrder': '0'})     # 整数の属性はこの 1 つ。残りは boolean
        self.assertIn('maxOutputDerivativeOrder', rest)
        self.assertEqual(len([k for k in rest if k not in so.FLAG_DEFAULT]), 8)

    def test_the_chapter_says_which_default_is_not_false(self):
        ch = chapter(20)
        self.assertNotIn('残る 9 個は既定の false', ch)
        self.assertNotIn('残りは既定の false', ch)
        line = next(l for l in ch.splitlines() if l.startswith('`CoSimulation` 要素の任意の属性は 10 個'))
        self.assertTrue(re.search(r'maxOutputDerivativeOrder[^。]*0', line), line)

    def test_the_hint_of_exercise_20_names_the_real_section(self):
        ex = text(ROOT / 'book/exercises/20-fmi.md')
        self.assertNotIn('原理の節', ex)
        self.assertIn('## FMI 2 と FMI 3 の違い', chapter(20))
        self.assertIn('「FMI 2 と FMI 3 の違い」', ex)


class CargoRunOnThisMachine(T):
    """6: 23 章。手元の cargo は 2026-12-23 に 7 件成功・1 件 ignore（cargo はここでは呼ばない。ソースの #[test] と #[ignore] を数える）。"""

    def test_the_rust_sources_hold_eight_tests_and_one_ignored(self):
        tests = sorted((ROOT / 'src/Rust/fmi-feedthrough/tests').glob('*.rs'))
        n_test = sum(len(re.findall(r'#\[test\]', text(p))) for p in tests)
        n_ignore = sum(len(re.findall(r'#\[ignore', text(p))) for p in tests)
        self.assertEqual((n_test, n_ignore, n_test - n_ignore), (8, 1, 7))
        self.assertIn('#[ignore', text(ROOT / 'src/Rust/fmi-feedthrough/tests/fmi_reference.rs'))   # ignore は実 FMU の試験（REFERENCE_FMU_DIR が要る）だけ

    def test_the_chapter_says_the_mock_tests_ran_here_and_the_real_fmu_test_did_not(self):
        ch = chapter(23)
        for s in ('手元ではコンパイルもしていない', '手元は未実行', '2・3 本目は未実行'):
            self.assertNotIn(s, ch)
        body = ch.split('## 期待結果と図の読み方')[1].split('## よくある誤り')[0]
        self.assertTrue(re.search(r'7 件成功', ch) and '1.99.1' in ch, 'cargo の版と件数')
        self.assertTrue(re.search(r'(実 FMU|参照 FMU)[^\n|]*未実行', ch), '実 FMU の試験は未実行のまま')
        self.assertIn('2026-12-23', body)

    def test_the_notebook_and_the_explainer_do_not_copy_the_old_row(self):
        for rel in ('src/marimo/ch23_rust_fmi_order.py', 'book/figures/explainers/ch23-rust-ownership-order.src.html',
                    'book/figures/explainers/ch23-rust-ownership-order.html'):
            self.assertNotIn('手元ではコンパイルもしていない', text(ROOT / rel), rel)
        self.assertNotIn('手元では cargo を動かしていない', text(ROOT / 'book/exercises/23-rust.md'))

    def test_ci_runs_fmi_shutdown_and_the_copied_log_lines_match_the_sources_and_the_chapter(self):
        rows = list(csv.DictReader(text(DATA / 'ci_rust_job_tests.csv').splitlines()))
        mock = {r['test_binary']: (int(r['passed']), int(r['ignored'])) for r in rows if 'モック' in r['ci_step']}
        self.assertEqual(mock, {'tests/fmi_reference.rs': (2, 1), 'tests/fmi_shutdown.rs': (4, 0), 'tests/nan_output.rs': (1, 0)})
        for name, (passed, ignored) in mock.items():   # CI のログの件数 = ソースの #[test] の数
            src = text(ROOT / 'src/Rust/fmi-feedthrough' / name)
            self.assertEqual(len(re.findall(r'#\[test\]', src)), passed + ignored, name)
        self.assertEqual(sum(p for p, _ in mock.values()), 7)
        self.assertTrue(all(r['run'] == '51244138043' for r in rows))
        ch = chapter(23)
        self.assertIn('51244138043', ch)
        row = next(l for l in ch.splitlines() if 'fmi_shutdown.rs' in l and l.startswith('|'))
        self.assertIn('CI', row)
        self.assertIn('51244138043', row)
        mock3 = next(l for l in ch.splitlines() if l.startswith('| モック FMU の試験 3 件'))   # fmi_reference 2 + nan_output 1
        self.assertEqual(mock['tests/fmi_reference.rs'][0] + mock['tests/nan_output.rs'][0], 3)
        self.assertIn('51244138043', mock3)

    def test_no_copy_says_that_ci_has_no_record_of_the_shutdown_tests(self):
        for rel in ('book/chapters/23-rust.md', 'book/exercises/23-rust.md', 'src/marimo/ch23_rust_fmi_order.py',
                    'book/figures/explainers/ch23-rust-ownership-order.src.html',
                    'book/figures/explainers/ch23-rust-ownership-order.html'):
            self.assertNotIn('CI の記録は無い', text(ROOT / rel), rel)
            self.assertNotIn('試験は CI で未実行', text(ROOT / rel), rel)


class DecodeDpt9(T):
    """7: 31 章。decode_dpt9 は 0x7FFF を ValueError で弾く。"""

    def test_the_function_rejects_7fff(self):
        with self.assertRaises(ValueError):
            adapters.decode_dpt9(b'\x7f\xff')
        self.assertAlmostEqual(adapters.decode_dpt9(b'\x7f\xfe'), 670433.28, places=2)

    def test_the_chapter_agrees_with_itself_and_with_the_code(self):
        ch = chapter(31)
        self.assertIn('`decode_dpt9` は `0x7FFF` を `ValueError` で弾く', ch)
        self.assertNotIn('`decode_dpt9` は弾かない', ch)


class ResidualOfTheBalance(T):
    """8: 33 章。G が 1 % ずれた残差 99 kJ = 雑音の実現値 -93 kJ + ずれの動き 192 kJ。192 kJ は雑音 171 kJ の 1.1 倍。"""

    @classmethod
    def setUpClass(cls):
        with (ROOT / 'data/identification/balance.csv').open(newline='') as f:
            cls.rows = {r['case']: float(r['residual_j']) for r in csv.DictReader(f)}

    def test_the_shift_is_the_residual_minus_the_one_with_the_true_g(self):
        true_g, g101, g110 = (self.rows[k] for k in ('measured, true C and G', 'measured, G x 1.01', 'measured, G x 1.10'))
        noise = self.rows['noise std of the residual (Monte Carlo)']
        self.assertEqual((round(g101 / 1e3), round(true_g / 1e3)), (99, -93))
        self.assertEqual(round((g101 - true_g) / 1e3), 192)
        self.assertEqual(round((g101 - true_g) / noise, 1), 1.1)            # 残差そのもの（99 kJ）では 0.6
        self.assertEqual(round(abs(g101) / noise, 1), 0.6)
        self.assertEqual(round((g110 - true_g) / noise), 11)

    def test_the_figure_values_use_the_shift(self):
        text_ = text(ROOT / 'src/Python/figures/fig_identification.py')
        self.assertIn("'bal_g101_sigma': f'{abs(cases[2][1] - cases[0][1]) / sigma_r:.1f}'", text_)

    def test_the_chapter_uses_the_same_wording_as_exercise_33(self):
        ch = chapter(33)
        for s in ('0.6 倍', '見つからず'):
            self.assertNotIn(s, ch)
        for s in ('192 kJ', '1.1 倍'):
            self.assertIn(s, ch)
        self.assertIn('192 kJ', text(ROOT / 'book/exercises/33-validation.md'))

    def test_the_notebook_and_the_explainer_do_not_say_zero_point_six(self):
        self.assertNotIn('見つからない', text(ROOT / 'src/marimo/ch33_identification.py'))
        for rel in ('book/figures/explainers/ch33-identification.src.html', 'book/figures/explainers/ch33-identification.html'):
            self.assertNotIn('雑音の 0.6 倍', text(ROOT / rel), rel)


class CharacterCeiling(T):
    """字数: 8 章は上限を超えているか上限ぎりぎり。inventory.py の 字 を、直す前の値より増やさない。"""

    BEFORE = {8: 6523, 9: 4950, 11: 6119, 16: 4537, 20: 3979, 23: 3495, 31: 3935, 33: 5758}

    def test_no_chapter_grows(self):
        spec = importlib.util.spec_from_file_location('inventory', ROOT / 'doc/sessions/S047-book-plan/inventory.py')
        inv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(inv)
        now = {r['n']: r['字'] for r in inv.inventory()}
        grown = {n: (b, now[n]) for n, b in self.BEFORE.items() if now[n] > b}
        self.assertEqual(grown, {})


if __name__ == '__main__':
    unittest.main()
