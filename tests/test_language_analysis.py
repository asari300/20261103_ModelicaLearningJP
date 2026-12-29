"""Modelica 言語と道具の掘り下げ資料 analysis（L1-6 linearize と状態空間の入口、L2-10 極・固有値・伝達関数、S275）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- 手計算の行列・特性多項式・伝達関数・ステップ応答（analysis.py）が、既知の根・RK4・ブロック線図から導いた式と食い違わないこと。.mo の定数が Python の定数と同じこと
- 記録（data/language-analysis/、手元の omc 1.28.0-dev.beta.2）が、手計算の行列と合うこと。linearize が書くファイルの形・状態の並び・数値の誤差は版で変わるので、
  厳密な量としては照合せず、記録とページが同じであることだけを見る（ページの数字は記録から写す）
- ページの数字・主張を 1 つずつ。「確かめる問い」の形と解答の数字の再計算
- ノートの STRICT の照合（_dd_language.analysis_live_all）を、omc なしで（代役の結果で）動かす。必須は、式と変数の数、状態の時間応答の誤差、放射の部屋の T の誤差と、
  S283 から linearize の結果のうち CI の omc 1.27.2 と手元で同じだった量（状態・入力・出力の数と名前の並び、手計算の行列との一致、放射の部屋の A・B と線形化した点、記号の線形化）
- CI の omc 1.27.2（run 52532929014）の LANG-DIAG の写し data/language-ci-1272/diag_run52532929014.csv が、手元の記録と 1 行ずつ比べた結果（107 行のうち 84 行が同じ）、ページの数字、必須の許容と合うこと
omc を動かすのは src/Modelica/language-experiments/analysis/refresh_language_analysis.py と、ノート src/marimo/dd_language_analysis.py だけ。
"""
import ast
import csv
import io
import json
import math
import random
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import analysis as AL  # noqa: E402
import data_io as DIO  # noqa: E402
import language_events as EV  # noqa: E402
import omc_run as O  # noqa: E402
import regress as RG  # noqa: E402      # S287: the exercises of L3-6
import _dd_language as dd  # noqa: E402
import test_deep_dive_shape as S  # noqa: E402

DATA = ROOT / 'data/language-analysis'
MO = ROOT / 'src/Modelica/language-experiments/analysis'
PAGES = ROOT / 'book/deep-dive/language'
P6 = PAGES / 'l1-6-linearize.md'
P10 = PAGES / 'l2-10-poles-tf.md'
EXERCISES = PAGES / 'exercises/analysis.md'
NOTEBOOK = ROOT / 'src/marimo/dd_language_analysis.py'
CI_RUN = '52532929014'
CI_COPY = ROOT / 'data/language-ci-1272/diag_run52532929014.csv'


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def page(p):
    return p.read_text(encoding='utf-8')


def mo(name):
    return (MO / f'{name}.mo').read_text(encoding='utf-8')


COUNTS = {r['case']: r for r in rows('counts.csv')}
MATRICES = {(r['case'], r['matrix']): r for r in rows('matrices.csv')}
RESPONSE = {r['model']: r for r in rows('response.csv')}
RAD = {(r['mods'], float(r['linearized_at'])): r for r in rows('rad.csv')}
SWEEP = {(r['model'], float(r['Kp'])): r for r in rows('sweep.csv')}
POLES = rows('poles.csv')
LIN = json.loads((DATA / 'linearize.json').read_text(encoding='utf-8'))
DIAG = json.loads((DATA / 'diag.json').read_text(encoding='utf-8'))
PROV = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
MODELS = sorted(['LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID', 'LinRad', 'LinNoIO'])
HAND = {'LinRoom1': AL.room1_hand(), 'LinRoom2': AL.room2_hand(), 'LinLoopP': AL.loop_hand('P'), 'LinLoopPI': AL.loop_hand('PI'), 'LinLoopPID': AL.loop_hand('PID')}


def param(text, name):
    return float(re.search(rf'parameter Real {name} = ([\d.e+-]+)', text).group(1))


def worst_relative(got, want):
    return dd.al_worst_relative(got, want)


def pole_text(poles):
    return [f'{p.real:.4e}{p.imag:+.4e}j' for p in poles]


class ModelsAndConstants(unittest.TestCase):
    def test_every_model_file_is_listed_and_uses_msl_410_only(self):
        files = sorted(p.stem for p in MO.glob('*.mo'))
        self.assertEqual(files, MODELS)
        for name in files:
            text = mo(name)
            self.assertIn('uses(Modelica(version = "4.1.0"))', text, name)
            self.assertNotIn('Modelica.', text.replace('uses(Modelica(', ''), name)       # MSL の部品を使わない（07 章の見張りの外。PID は式で書く）

    def test_the_constants_of_the_python_module_are_those_of_the_models(self):
        for name in ('LinRoom1', 'LinLoopP', 'LinLoopPI', 'LinLoopPID'):
            text = mo(name)
            for key, value in (('C', AL.C), ('G', AL.G), ('Qmax', AL.QMAX)):
                self.assertEqual(param(text, key), value, (name, key))
        for key, value in (('Kp', AL.KP), ('Ki', AL.KI)):
            for name in ('LinLoopP', 'LinLoopPI', 'LinLoopPID'):
                if f'parameter Real {key} ' in mo(name):
                    self.assertEqual(param(mo(name), key), value, (name, key))
        self.assertEqual((param(mo('LinLoopPID'), 'Kd'), param(mo('LinLoopPID'), 'Tf')), (AL.KD, AL.TF))
        for key, value in (('C1', AL.C1), ('C2', AL.C2), ('G1', AL.G1), ('G2', AL.G2), ('Gw', AL.GW), ('Qmax', AL.QMAX)):
            self.assertEqual(param(mo('LinRoom2'), key), value, key)
        for key, value in (('C', AL.RC), ('Gr', AL.GR), ('Gc', AL.GC), ('Tout', AL.TOUT)):
            self.assertEqual(param(mo('LinRad'), key), value, key)
        self.assertIn(f'u(start = {AL.U_RAD:g})', mo('LinRad'))
        self.assertEqual(param(mo('LinRad'), 'T0'), 300.0)
        for name in MODELS:
            self.assertIn('experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200)', mo(name), name)
        self.assertEqual((AL.STOP, AL.INTERVAL, AL.TOLERANCE), (20000.0, 200.0, 1e-10))

    def test_the_models_differ_where_the_pages_say(self):
        for name in MODELS:
            text = mo(name)
            self.assertEqual('input Real' in text, name != 'LinNoIO', name)
            self.assertEqual('output Real y' in text, name != 'LinNoIO', name)
        self.assertIn('Real u = 0.5', mo('LinNoIO'))
        self.assertIn('u = Kp * (r - T);', mo('LinLoopP'))
        self.assertIn('der(xI) = e;', mo('LinLoopPI'))
        self.assertNotIn('xf', mo('LinLoopPI'))
        self.assertIn('Tf * der(xf) = e - xf;', mo('LinLoopPID'))
        self.assertIn('u = Kp * e + Ki * xI + Kd * (e - xf) / Tf;', mo('LinLoopPID'))
        text = mo('LinRoom2')
        self.assertLess(text.index('Real Tliving'), text.index('Real Tbedroom'))      # 宣言は居間、寝室の順（omc の並びは名前の順で、逆）
        self.assertIn('output Real y', text)
        self.assertEqual(mo('LinRad').count('T ^ 4'), 1)


class ExactComputation(unittest.TestCase):
    def test_the_characteristic_polynomial_and_the_roots_of_a_known_matrix(self):
        a = [[0.0, 1.0], [-2.0, -3.0]]
        self.assertEqual(AL.char_poly(a)[0], [1.0, 3.0, 2.0])
        got = sorted(r.real for r in AL.eigenvalues(a))
        self.assertAlmostEqual(got[0], -2.0, places=12)
        self.assertAlmostEqual(got[1], -1.0, places=12)
        c = AL.eigenvalues([[0.0, 1.0], [-5.0, -2.0]])
        self.assertAlmostEqual(c[0].real, -1.0, places=12)
        self.assertAlmostEqual(abs(c[0].imag), 2.0, places=12)
        self.assertAlmostEqual(c[0].imag, -c[1].imag, places=12)

    def test_roots_make_the_polynomial_vanish_whatever_the_scale(self):
        for p in ([1.0, 0.0137, 7.6e-6, 6e-9], [1.0, 7e-4, 6e-7], [1e6, 1.37e4, 7.6, 6e-3]):
            for r in AL.roots(p):
                self.assertLess(abs(AL.poly_eval(p, r)), 1e-9 * max(abs(c) for c in p) * max(1.0, abs(r)) ** (len(p) - 1) + 1e-30)

    def test_the_block_diagram_gives_the_same_polynomials_as_the_state_space_matrices(self):
        for kind in ('P', 'PI', 'PID'):
            h = AL.loop_hand(kind)
            num, den = AL.transfer_function(h['A'], h['B'], h['C'], h['D'])
            bnum, bden = AL.loop_poly(kind)
            self.assertEqual(len(den), len(bden), kind)
            for x, y in zip(den, bden):
                self.assertAlmostEqual(x, y, delta=1e-12 * max(abs(x), 1e-9) + 1e-18)
            num = num[len(num) - len(bnum):]
            for x, y in zip(num, bnum):
                self.assertAlmostEqual(x, y, delta=1e-12 * max(abs(x), 1e-9) + 1e-18)
        self.assertEqual(AL.room2_poly(), [1.0, 8.2e-4, 7.6e-8])
        h = AL.room2_hand()
        for x, y in zip(AL.char_poly(h['A'])[0], AL.room2_poly()):
            self.assertAlmostEqual(x, y, delta=1e-12 * abs(y))

    def test_the_hand_matrices_are_the_ones_the_pages_print(self):
        self.assertEqual(AL.room1_hand()['A'], [[-1e-4]])
        self.assertAlmostEqual(AL.room1_hand()['B'][0][0], 3e-3, places=15)
        a = AL.room2_hand()['A']
        for got, want in zip([x for r in a for x in r], [-5.2e-4, 4e-4, 2e-4, -3e-4]):
            self.assertAlmostEqual(got, want, places=15)
        self.assertEqual(AL.room2_hand()['states'], ['Tbedroom', 'Tliving'])
        pid = AL.loop_hand('PID')
        for got, want in zip(pid['A'][0], [-3.7e-3, 6e-7, -3e-3]):
            self.assertAlmostEqual(got, want, places=15)
        self.assertEqual(pid['A'][1], [-1.0, 0.0, 0.0])
        self.assertAlmostEqual(AL.loop_hand('PI')['A'][0][0], -7e-4, places=15)

    def test_the_three_by_three_page_numbers(self):
        h = AL.loop_hand('PID')
        den = AL.char_poly(h['A'])[0]
        for got, want in zip(den, [1.0, 0.0137, 7.6e-6, 6e-9]):
            self.assertAlmostEqual(got, want, delta=1e-12 * want)
        ps = AL.eigenvalues(h['A'])
        self.assertEqual(pole_text(ps), ['-1.3157e-02+0.0000e+00j', '-2.7149e-04-6.1832e-04j', '-2.7149e-04+6.1832e-04j'])
        self.assertAlmostEqual(sum(p.real for p in ps), -0.0137, places=12)           # 根の和は tr(A) と -a2
        prod = ps[0] * ps[1] * ps[2]
        self.assertAlmostEqual(prod.real, -6e-9, delta=1e-15)                         # 根の積は -a0
        self.assertAlmostEqual(abs(prod.imag), 0.0, delta=1e-15)
        g, b, kp, ki, kd, tf = AL.G / AL.C, AL.QMAX / AL.C, AL.KP, AL.KI, AL.KD, AL.TF
        self.assertAlmostEqual(g + 1 / tf + b * (kp + kd / tf), 0.0137, places=12)    # a2
        self.assertAlmostEqual((g + b * (kp + ki * tf)) / tf, 7.6e-6, places=15)      # a1
        self.assertAlmostEqual(b * ki / tf, 6e-9, places=18)                          # a0

    def test_two_by_two_stability_is_trace_negative_and_determinant_positive(self):
        rng = random.Random(275)
        for _ in range(300):
            a = [[rng.uniform(-3, 3), rng.uniform(-3, 3)], [rng.uniform(-3, 3), rng.uniform(-3, 3)]]
            tr, det = a[0][0] + a[1][1], a[0][0] * a[1][1] - a[0][1] * a[1][0]
            stable = all(r.real < 0 for r in AL.eigenvalues(a))
            self.assertEqual(stable, tr < 0 and det > 0, a)

    def test_the_step_response_by_residues_is_the_rk4_solution(self):
        ts = [i * 400.0 for i in range(0, 51)]
        for name, hand, gain, u in (('room2', AL.room2_hand(), 0.5, [0.5]), ('PI', AL.loop_hand('PI'), 1.0, [1.0]), ('PID', AL.loop_hand('PID'), 1.0, [1.0]), ('P', AL.loop_hand('P'), 1.0, [1.0])):
            y = AL.step_of(hand, ts, gain)
            n = len(hand['A'])
            t_rk, y_rk = AL.simulate_rk4(hand['A'], hand['B'], hand['C'], [0.0] * n, u, 20000.0, 2.0)
            for t, v in zip(ts, y):
                self.assertAlmostEqual(v, y_rk[int(round(t / 2.0))], delta=1e-6, msg=(name, t))
            self.assertLess(abs(y[0]), 1e-12, name)

    def test_the_final_value_is_h_of_zero_and_the_page_table(self):
        for kind, h0 in (('P', 6 / 7), ('PI', 1.0), ('PID', 1.0)):
            h = AL.loop_hand(kind)
            num, den = AL.transfer_function(h['A'], h['B'], h['C'], h['D'])
            self.assertAlmostEqual(num[-1] / den[-1], h0, places=12)
        h = AL.room2_hand()
        num, den = AL.transfer_function(h['A'], h['B'], h['C'], h['D'])
        self.assertAlmostEqual(num[-1] / den[-1], 15.789473684210526, places=9)
        self.assertAlmostEqual(AL.step_of(h, [1e9], 0.5)[0], 7.894736842105265, places=6)
        self.assertAlmostEqual(AL.step_of(h, [20000.0], 0.5)[0], 6.79234333, places=7)
        for kp, h0 in ((0.05, 0.6), (0.2, 6 / 7), (0.5, 0.9375), (1.0, 30 / 31)):
            hh = AL.loop_hand('P', kp=kp)
            self.assertAlmostEqual(hh['B'][0][0] / -hh['A'][0][0], h0, places=12)

    def test_the_peaks_of_the_closed_loops(self):
        ts = [i * 20.0 for i in range(0, 1000)]
        for kind, peak, at in (('PI', 1.2921111, 3360.0), ('PID', 1.2457563, 3940.0)):
            y = AL.step_of(AL.loop_hand(kind), ts)
            self.assertAlmostEqual(max(y), peak, places=6)
            self.assertEqual(ts[y.index(max(y))], at)
        self.assertLess(max(AL.step_of(AL.loop_hand('P'), ts)), 6 / 7 + 1e-9)       # P 制御は 1 次なので、行き過ぎない

    def test_the_radiation_room_slope_follows_the_ode_and_the_trajectory_cools_it(self):
        def f(t):
            return (AL.U_RAD - AL.GR * (t ** 4 - AL.TOUT ** 4) - AL.GC * (t - AL.TOUT)) / AL.RC
        for t in (300.0, 350.0, 320.0):
            h = 1e-3
            self.assertAlmostEqual(AL.rad_a(t), (f(t + h) - f(t - h)) / (2 * h), delta=1e-12)
        self.assertAlmostEqual(AL.rad_a(300.0), -5.65e-5, places=12)
        self.assertAlmostEqual(AL.rad_a(350.0), -8.825e-5, places=12)
        self.assertAlmostEqual(AL.rad_a(320.0), -6.8036e-5, places=12)
        t = AL.rad_series([20000.0], 350.0)[0]
        self.assertAlmostEqual(t, 313.3467873, places=5)
        self.assertAlmostEqual(AL.rad_t(20000.0, 350.0), t, places=9)
        self.assertAlmostEqual(AL.rad_a(350.0) / AL.rad_a(t), 1.3782, places=4)
        self.assertEqual(AL.RAD_B, 5e-6)

    def test_the_parser_reads_the_real_files_of_the_record(self):
        ss = AL.parse_linearized(DIAG['LinRoom2']['linearized_model_mo'])
        self.assertEqual((ss['n'], ss['m'], ss['p']), (2, 1, 1))
        self.assertEqual(ss['states'], ['Tbedroom', 'Tliving'])
        self.assertEqual((ss['inputs'], ss['outputs']), (['u'], ['y']))
        self.assertEqual(ss['C'], [[1.0, 0.0]])
        self.assertEqual(ss['A'], LIN['LinRoom2']['A'])
        self.assertEqual(ss['B'], [[0.0], [0.002999999999481105]])
        empty = AL.parse_linearized(DIAG['LinNoIO']['linearized_model_mo'])
        self.assertEqual((empty['n'], empty['m'], empty['p']), (1, 0, 0))
        self.assertEqual(empty['B'], [[]])
        self.assertEqual((empty['C'], empty['D'], empty['u0'], empty['inputs']), ([], [], [], []))
        with self.assertRaises(ValueError):
            AL.parse_linearized(DIAG['LinRoom2']['linearized_model_mo'].replace('[1, 0];', '[1, 0, 7];'))

    def test_max_abs_diff_refuses_matrices_of_different_sizes(self):
        self.assertEqual(AL.max_abs_diff([[1.0, 2.0]], [[1.0, 2.5]]), 0.5)
        with self.assertRaises(ValueError):
            AL.max_abs_diff([[1.0]], [[1.0, 2.0]])


class Record(unittest.TestCase):
    def test_the_record_agrees_with_the_hand_quantities(self):
        checks = dd.analysis_record_checks()
        self.assertGreaterEqual(len(checks), 100)
        self.assertEqual(dd.failures(checks), [])

    def test_every_run_is_balanced_and_the_dimensions_are_the_page_dimensions(self):
        want = {'LinRoom1': (3, 1, 1, 1), 'LinRoom2': (4, 2, 1, 1), 'LinLoopP': (4, 1, 1, 1), 'LinLoopPI': (6, 2, 1, 1), 'LinLoopPID': (7, 3, 1, 1), 'LinNoIO': (3, 1, 0, 0)}
        for case, (eq, n, m, p) in want.items():
            r = COUNTS[case]
            self.assertEqual((int(r['equations']), int(r['variables']), int(r['n_states']), int(r['n_inputs']), int(r['n_outputs'])), (eq, eq, n, m, p), case)
            self.assertEqual(r['ok'], 'True', case)
        for case, r in COUNTS.items():
            self.assertEqual(r['equations'], r['variables'], case)
            self.assertEqual(r['ok'], 'True', case)

    def test_the_state_order_is_alphabetical_not_the_order_of_declaration(self):
        self.assertEqual(COUNTS['LinRoom2']['states'], 'Tbedroom Tliving')
        self.assertEqual(COUNTS['LinLoopPID']['states'], 'T xI xf')
        self.assertEqual(LIN['LinRoom2']['C'], [[1.0, 0.0]])
        self.assertEqual(LIN['LinRoom2']['B'][0][0], 0.0)
        self.assertGreater(LIN['LinRoom2']['B'][1][0], 0.0)           # 暖房は 2 番目の状態（居間）
        text = mo('LinRoom2')
        self.assertLess(text.index('Real Tliving'), text.index('Real Tbedroom'))

    def test_the_default_linearization_has_a_small_error_and_the_symbolic_one_has_none(self):
        for case in ('LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID'):
            worst = max(worst_relative(LIN[case][k], HAND[case][k]) for k in 'ABCD')
            self.assertLess(worst, 1e-5, case)
        worst = max(worst_relative(LIN['LinLoopPID'][k], HAND['LinLoopPID'][k]) for k in 'ABCD')
        self.assertGreater(worst, 9e-6)                                # 9.2e-6（ページの数字）
        self.assertAlmostEqual(worst_relative(LIN['LinLoopPID']['A'], HAND['LinLoopPID']['A']), 9.2499e-6, places=9)
        sym = max(worst_relative(LIN['LinLoopPID+symbolic'][k], HAND['LinLoopPID'][k]) for k in 'ABCD')
        self.assertLess(sym, 1e-15)
        self.assertEqual(LIN['LinLoopPID+symbolic']['states'], LIN['LinLoopPID']['states'])
        a = LIN['LinLoopPID']['A']
        self.assertEqual(a[0][0], -0.003699999986778255)
        self.assertEqual(a[0][1], 5.999944500321598e-07)
        self.assertAlmostEqual(abs(a[0][0] / -0.0037 - 1), 3.57e-9, delta=1e-11)
        self.assertEqual(DIAG['LinLoopPID']['symbolic_A'][0][:2], [-0.0037, 6e-07])
        self.assertEqual(DIAG['LinLoopPID']['numeric_A'], a)

    def test_the_time_response_matches_the_transfer_function_of_the_hand_matrices(self):
        for m, r in RESPONSE.items():
            self.assertLess(float(r['max_error_vs_tf_of_hand_matrices']), dd.tolerance_of('analysis', m), m)
            self.assertLess(float(r['max_error_vs_tf_of_omc_matrices']), 3e-6, m)
            self.assertEqual(int(r['rows']), 102, m)
        self.assertEqual(sorted(RESPONSE), ['LinLoopP', 'LinLoopPI', 'LinLoopPID', 'LinRoom1', 'LinRoom2'])
        self.assertGreater(float(RESPONSE['LinLoopPID']['max_error_vs_tf_of_omc_matrices']), 2.5e-6)      # 有限差分に見える誤差が時間応答に出る
        self.assertAlmostEqual(float(RESPONSE['LinLoopPID']['last_value']), 0.996574885, places=8)
        self.assertAlmostEqual(float(RESPONSE['LinRoom2']['last_value']), 6.79234333, places=7)
        self.assertEqual(RESPONSE['LinRoom2']['column'], 'Tbedroom')

    def test_the_slope_of_the_radiation_room_depends_on_the_point(self):
        a = {k: float(v['A_omc']) for k, v in RAD.items()}
        self.assertEqual(sorted(a), [('T0=300', 0.0), ('T0=350', 0.0), ('T0=350', 20000.0)])
        self.assertAlmostEqual(a[('T0=300', 0.0)], -5.65e-5, delta=5e-10)
        self.assertAlmostEqual(a[('T0=350', 0.0)], -8.825e-5, delta=5e-10)
        self.assertAlmostEqual(a[('T0=350', 20000.0)], -6.4033e-5, delta=5e-10)
        self.assertAlmostEqual(a[('T0=350', 0.0)] / a[('T0=350', 20000.0)], 1.38, places=2)
        self.assertAlmostEqual(float(RAD[('T0=350', 20000.0)]['T_at_linearization_omc']), 313.3467873, places=5)
        for r in RAD.values():
            self.assertAlmostEqual(float(r['B_omc']), 5e-6, delta=1e-13)
            self.assertLess(float(r['max_T_error_all_rows']), dd.AL_RAD_TOL)

    def test_without_input_and_output_the_file_has_empty_matrices_and_no_diagnostic(self):
        r = COUNTS['LinNoIO']
        self.assertEqual((r['n_states'], r['n_inputs'], r['n_outputs']), ('1', '0', '0'))
        self.assertEqual(DIAG['LinNoIO']['diag'], '')
        self.assertIn('zeros(n, m)', DIAG['LinNoIO']['linearized_model_mo'])
        self.assertTrue(DIAG['LinNoIO']['has_result'])
        self.assertAlmostEqual(LIN['LinNoIO']['A'][0][0], -1e-4, places=11)

    def test_the_linearization_time_is_the_stop_time_and_the_message_says_so(self):
        for m in ('LinRoom1', 'LinRoom2', 'LinLoopPID'):
            self.assertEqual(DIAG[m]['lin_time_message'], ['Linearization will be performed at point of time: 0.000000'])
            self.assertTrue(DIAG[m]['file_created_message'])
        self.assertAlmostEqual(LIN['LinRad(T0=350)@20000']['x0'][0], AL.rad_series([20000.0], 350.0)[0], places=5)
        self.assertEqual(LIN['LinRad(T0=350)@0']['x0'], [350.0])

    def test_p_poles_move_left_in_proportion_and_stay_real(self):
        prev = 0.0
        for kp in (0.05, 0.5, 1.0):
            r = SWEEP[('LinLoopP', kp)]
            pole = complex(r['poles_from_omc_A'])
            self.assertEqual(pole.imag, 0.0)
            self.assertAlmostEqual(pole.real, -(AL.G + AL.QMAX * kp) / AL.C, delta=1e-14)
            self.assertLess(pole.real, prev)
            prev = pole.real
            self.assertLess(float(r['max_pole_diff']), 1.5e-12)

    def test_pi_poles_are_complex_for_small_kp_and_the_slow_pole_gets_slower_for_large_kp(self):
        text = {kp: SWEEP[('LinLoopPI', kp)]['poles_from_omc_A'] for kp in (0.05, 0.5, 1.0)}
        self.assertEqual(text[0.05].count('j'), 2)
        self.assertIn('-1.250000e-04', text[0.05])
        self.assertIn('-7.644446e-04j', text[0.05])
        slow = {}
        for kp in (0.5, 1.0):
            ps = [complex(x) for x in text[kp].split()]
            self.assertTrue(all(p.imag == 0 for p in ps), kp)
            slow[kp] = max(p.real for p in ps)
        self.assertAlmostEqual(slow[0.5], -6.0e-4, delta=1e-8)
        self.assertAlmostEqual(slow[1.0], -2.0743e-4, delta=1e-8)
        self.assertLess(abs(slow[1.0]), abs(slow[0.5]))
        self.assertAlmostEqual(1 / abs(slow[0.5]), 1667, delta=1)
        self.assertAlmostEqual(1 / abs(slow[1.0]), 4821, delta=1)
        # wn は Kp によらず、減衰比は (g + b Kp) / (2 wn)
        wn = math.sqrt(AL.QMAX / AL.C * AL.KI)
        self.assertAlmostEqual(wn, 7.746e-4, places=7)
        self.assertAlmostEqual((AL.G / AL.C + AL.QMAX / AL.C * 0.2) / (2 * wn), 0.4518, places=4)
        for kp in (0.05, 0.2):
            for p in AL.eigenvalues(AL.loop_hand('PI', kp=kp)['A']):
                self.assertAlmostEqual(abs(p), wn, places=12)
        # 28 章が書いている PI の wn と zeta と一致する（章は書き直さない）
        ch = page(ROOT / 'book/chapters/28-controls.md')
        self.assertIn('wn = sqrt(30*2e-4/10000) = 7.75e-4', ch)
        self.assertIn('zeta = 7/(2*10000*7.75e-4) = 0.45', ch)

    def test_the_order_goes_up_by_one_with_each_term(self):
        for kind, n in (('P', 1), ('PI', 2), ('PID', 3)):
            self.assertEqual(len(AL.loop_hand(kind)['A']), n)
        self.assertEqual([int(COUNTS[m]['n_states']) for m in ('LinLoopP', 'LinLoopPI', 'LinLoopPID')], [1, 2, 3])
        self.assertEqual([len([p for p in POLES if p['model'] == m]) for m in ('LinLoopP', 'LinLoopPI', 'LinLoopPID')], [1, 2, 3])

    def test_chapter_28_numbers_the_page_cites_are_in_the_chapter(self):
        ch = page(ROOT / 'book/chapters/28-controls.md')
        self.assertIn('tau_cl = 10000/7 = 1428.6 s', ch)
        self.assertIn('| 式の偏差 K | 3.750 | 2.143 | 0.938 | 0.484 |', ch)
        self.assertIn('K_L = Kp*Qmax/G', ch)
        self.assertEqual(page(ROOT / 'book/chapters/28-controls.md').splitlines()[0], '# PID・オンオフ・1 ステップ MPC：同一プラントでの比較')
        for kp, e in ((0.2, 2.143), (0.5, 0.938), (1.0, 0.484)):
            hh = AL.loop_hand('P', kp=kp)
            self.assertAlmostEqual(15 * (1 - hh['B'][0][0] / -hh['A'][0][0]), e, places=3)
        self.assertAlmostEqual(-1 / AL.eigenvalues(AL.loop_hand('P')['A'])[0].real, 1428.6, places=1)

    def test_the_record_has_no_absolute_paths_and_names_the_version(self):
        for p in DATA.glob('*'):
            text = p.read_text(encoding='utf-8')
            self.assertNotIn('/home/', text, p.name)
            self.assertNotIn('/tmp/', text, p.name)
        self.assertEqual(PROV['omc'], 'v1.28.0-dev.beta.2+cmake')
        self.assertNotIn('not_run_with', PROV)                          # S283: 1.27.2 では CI の run 52532929014 で動いた
        self.assertIn('52532929014', PROV['run_with_1272'])
        self.assertIn('diag_run52532929014.csv', PROV['run_with_1272'])
        self.assertIn('--linearizationDumpLanguage=modelica', PROV['linearize'])
        self.assertEqual(PROV['explicit_run']['method'], 'dassl')
        self.assertEqual(AL.DUMP_FLAG, '--linearizationDumpLanguage=modelica')


class OmcRunLinearize(unittest.TestCase):
    """src/Python/language/omc_run.py の linearize_at（S275）は、今までの呼び出しの .mos を変えない。"""

    def sim(self, **extra):
        return {'share': 'analysis', 'simulate': True, 'args': {'stopTime': 20000.0, 'tolerance': 1e-10, 'numberOfIntervals': 100, 'method': '"dassl"'}, 'flags': '', 'options': '', **extra}

    def test_an_old_call_has_no_linearize_line(self):
        text = O._mos('LinRoom1', 'LinRoom1', '', '/x', self.sim())
        self.assertNotIn('linearize(', text)
        self.assertIn('simulate(LinRoom1, stopTime=20000.0, tolerance=1e-10, numberOfIntervals=100, method="dassl", outputFormat="csv", fileNamePrefix="run");', text)
        old = {k: v for k, v in self.sim().items() if k != 'options'}
        self.assertEqual(O._mos('LinRoom1', 'LinRoom1', '', '/x', old), text)

    def test_linearize_comes_after_the_simulate_with_the_same_arguments(self):
        text = O._mos('LinRoom1', 'LinRoom1', '', '/x', self.sim(linearize_at=0.0))
        lines = text.splitlines()
        i = next(k for k, l in enumerate(lines) if l.startswith('simulate('))
        j = next(k for k, l in enumerate(lines) if l.startswith('linearize('))
        self.assertGreater(j, i)
        self.assertEqual(lines[j], 'linearize(LinRoom1, tolerance=1e-10, numberOfIntervals=100, method="dassl", stopTime=0.0);')
        self.assertIn('@@LANGERR:lin@@', text)
        self.assertEqual(text.count('linearize('), 1)

    def test_a_linearize_only_call_has_no_simulate_and_the_options_come_first(self):
        text = O._mos('LinRoom1', 'LinRoom1', '', '/x', self.sim(simulate=False, linearize_at=20000.0, options='--linearizationDumpLanguage=modelica'))
        self.assertNotIn('simulate(', text)
        self.assertTrue(text.startswith('setCommandLineOptions("--linearizationDumpLanguage=modelica");'))
        self.assertIn('stopTime=20000.0);', text)

    def test_the_result_has_a_linearized_key_only_when_asked_for(self):
        with mock.patch.object(O, 'omc_path', return_value='/nonexistent/omc'):
            with self.assertRaises(FileNotFoundError):
                O.run_language_model('analysis', 'LinRoom1', omc='/nonexistent/omc', stop_time=1.0, tolerance=1e-6, intervals=1, linearize_at=0.0)
        text = (ROOT / 'src/Python/language/omc_run.py').read_text(encoding='utf-8')
        self.assertIn("**({'linearized': scrub(linearized, extra)} if linearize_at is not None else {})", text)
        self.assertIn("(linearize_at is None or bool(linearized))", text)


# ---- ページと主張 -------------------------------------------------------------------------------------------------------

class PagesAndClaims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p6, cls.p10 = page(P6), page(P10)

    def test_the_length_is_within_the_range_and_the_sources_are_cited(self):
        for text in (self.p6, self.p10):
            self.assertTrue(2500 <= S.prose_chars(text) <= 4000, S.prose_chars(text))   # S289: 3900 から 4000 へ（監査の指示）
        for n in (1227, 1215, 1252, 1340):
            self.assertIn(f'[{n}]', self.p6)
        for n in (1227, 1252):
            self.assertIn(f'[{n}]', self.p10)

    def test_the_version_facts_are_stated_and_the_one_run_number_is_only_in_the_sources(self):
        # S283: 1.27.2 は CI の run 52532929014（main 0c38c2c、15 ジョブ success）で動いた。本文に run の番号は書かず、出典の節にだけ書く
        for text in (self.p6, self.p10):
            body, _, src = text.partition('\n## 出典')
            self.assertNotIn('1.27.2 では未実行', text)
            self.assertNotIn('未実行', body)
            self.assertIn('1.28.0-dev.beta.2', text)
            self.assertIn('1.27.2', body)
            self.assertNotRegex(body, r'run\s*\d{6,}|\b5\d{10}\b')
            # S289: L1-6 の出典は結果の行数を確かめた run 52568212029 も書く（その run の写しは tests/test_language_analysis_audit.py が見る）
            self.assertEqual(set(re.findall(r'\b5\d{10}\b', src)), {CI_RUN} | ({'52568212029'} if text is self.p6 else set()))
            self.assertIn('data/language-ci-1272/diag_run52532929014.csv', src)
            self.assertIn('【未確認】', text)

    def test_the_prerequisite_lines_point_where_the_pages_say(self):
        ch3 = page(ROOT / 'book/chapters/03-language.md').splitlines()
        self.assertIn('| `input` `output` |', ch3[28])                    # 03-language.md:29
        self.assertEqual(ch3[54], '## equation と algorithm')             # 03-language.md:55
        self.assertIn('input Real x;', ch3[60])
        self.assertTrue(page(ROOT / 'book/chapters/28-controls.md').startswith('# PID・オンオフ・1 ステップ MPC'))
        for token in ('`28-controls.md:1`', '`03-language.md:29`', '`03-language.md:55`'):
            self.assertIn(token, self.p6)

    def test_the_l16_table_is_the_record(self):
        for case, eq, states, diff in (('LinRoom1', 3, 'T', '8.9e-13'), ('LinRoom2', 4, 'Tbedroom、Tliving', '1.8e-12'), ('LinLoopP', 4, 'T', '1.3e-12'),
                                       ('LinLoopPI', 6, 'T、xI', '3.1e-10'), ('LinLoopPID', 7, 'T、xI、xf', '3.1e-10')):
            self.assertEqual(int(COUNTS[case]['equations']), eq)
            self.assertEqual(f"{float(MATRICES[(case, 'A')]['max_abs_diff_vs_hand']):.1e}", diff, case)
            self.assertRegex(self.p6, rf'\| `{case}` \| {states} \| {eq} \| {re.escape(diff)} \|')
        self.assertIn('要素ごとの相対差が 9.3e-6 以内', self.p6)
        self.assertLess(max(worst_relative(LIN[c][k], HAND[c][k]) for c in HAND for k in 'ABCD'), 9.3e-6)

    def test_the_l16_numerical_error_numbers_are_the_record(self):
        a = LIN['LinLoopPID']['A']
        self.assertEqual(f'{a[0][0]!r}', '-0.003699999986778255')   # S289: ページは `LinLoopPID` の A の 1 行目の値を書かなくなった（字数）。記録はここで確かめる
        self.assertEqual(f'{abs(a[0][0] / -0.0037 - 1):.1e}', '3.6e-09')
        self.assertIn('相対 1.9e-9 から 9.25e-6 ずれました。最大は `LinLoopPID` の 6e-7 の要素（`5.9999445e-07`）で、絶対差は 5.5e-12 です', self.p6)
        self.assertEqual(f'{6e-7 - a[0][1]:.1e}', '5.5e-12')
        self.assertEqual(f"{min(max(worst_relative(LIN[c][k], HAND[c][k]) for k in 'ABCD') for c in HAND):.1e}", '1.9e-09')
        self.assertAlmostEqual(a[0][1], 5.9999445e-07, delta=1e-14)
        self.assertEqual(f'{abs(a[0][1] / 6e-7 - 1):.1e}', '9.2e-06')
        self.assertIn('手計算との相対差は 1.8e-16', self.p6)
        self.assertEqual(f"{max(worst_relative(LIN['LinLoopPID+symbolic'][k], HAND['LinLoopPID'][k]) for k in 'ABCD'):.1e}", '1.8e-16')

    def test_the_l16_radiation_table_is_the_record(self):
        for key, t, a_omc in ((('T0=300', 0.0), '300', '-5.65e-5'), (('T0=350', 0.0), '350', '-8.825e-5'), (('T0=350', 20000.0), '313.3468', '-6.4033e-5')):
            r = RAD[key]
            self.assertEqual(f"{float(r['T_at_linearization_omc']):.4f}".rstrip('0').rstrip('.'), t)
            self.assertAlmostEqual(float(r['A_omc']), float(a_omc), delta=5e-10)
            self.assertIn(a_omc, self.p6)
        self.assertIn('1.38 倍（-8.825e-5 と -6.4033e-5）', self.p6)

    def test_the_l16_claims(self):
        for s in ('`Linearization will be performed at point of time: 0.000000`', '`Tbedroom` が `x[1]`、`Tliving` が `x[2]` で、出力の `C` は `[1, 0]`',
                  '`m = 0`、`p = 0`', '`zeros` の空の行列', '時刻は `stopTime` でした', '状態は P で 1 個、PI で 2 個、PID で 3 個', 'A だけは `-1e-4` のまま',
                  '検査は通り（式 3・変数 3）'):
            self.assertIn(s, self.p6)
        self.assertEqual(LIN['LinNoIO']['B'], [[]])
        self.assertEqual(LIN['LinNoIO']['A'][0][0], -9.999999911499492e-05)

    def test_the_l16_decision_about_the_msl_pid_is_in_the_page_and_the_models(self):
        self.assertIn('MSL の PID を使うと', self.p6)
        for name in ('LinLoopP', 'LinLoopPI', 'LinLoopPID'):
            self.assertNotIn('Modelica.Blocks', mo(name))

    def test_the_l210_numbers_of_the_page_are_the_record(self):
        poles = {(p['model'], int(p['index'])): complex(float(p['hand_re']), float(p['hand_im'])) for p in POLES}
        self.assertAlmostEqual(poles[('LinRoom1', 0)].real, -1e-4, places=12)
        self.assertEqual(f'{poles[("LinRoom2", 0)].real:.4e} {poles[("LinRoom2", 1)].real:.4e}', '-7.1348e-04 -1.0652e-04')
        for s in ('`-1.0652e-4` と `-7.1348e-4`', '時定数は約 9388 s と 1402 s', '`tr = -8.2e-4`', '= 7.6e-8`', '判別式は `3.684e-7`', '定常値 7.89 K（u = 0.5）に届かず 6.792 K',
                  '1.6e-12 以内', '`-0.013157`（実数）と `-2.7149e-4 ± 6.1832e-4 j`', '和は `-0.0137`', '積は `-6e-9`'):
            self.assertIn(s, self.p10)
        self.assertAlmostEqual(1 / 1.0652e-4, 9388, delta=1)
        self.assertAlmostEqual(1 / 7.1348e-4, 1402, delta=1)
        self.assertAlmostEqual((8.2e-4) ** 2 - 4 * 7.6e-8, 3.684e-7, places=12)
        self.assertLess(max(float(p['abs_diff']) for p in POLES if p['model'] == 'LinRoom2'), 1.6e-12)
        self.assertAlmostEqual(AL.step_of(AL.room2_hand(), [20000.0], 0.5)[0], 6.792, places=3)

    def test_the_l210_step_response_numbers_are_the_record(self):
        errs = [float(r['max_error_vs_tf_of_hand_matrices']) for r in RESPONSE.values()]
        self.assertEqual((f'{min(errs):.1e}', f'{max(errs):.2e}'), ('7.9e-10', '2.84e-09'))
        self.assertIn('最大誤差は 7.9e-10 K から 2.84e-9 K', self.p10)
        self.assertEqual(f"{float(RESPONSE['LinLoopPID']['max_error_vs_tf_of_omc_matrices']):.1e}", '2.7e-06')
        self.assertIn('PID で 2.7e-6 K まで', self.p10)
        for s in ('3360 s で最大 1.292 K（行き過ぎ 29%）', '3940 s で 1.246 K', '1.5e-12 以内', '最大 3.4e-9 ずれました'):
            self.assertIn(s, self.p10)
        self.assertLess(max(float(r['max_pole_diff']) for k, r in SWEEP.items() if k[0] == 'LinLoopP'), 1.5e-12)
        self.assertEqual(f"{max(float(p['abs_diff']) for p in POLES if p['model'] == 'LinLoopPID'):.1e}", '3.4e-09')

    def test_the_l210_p_gain_table_is_the_sweep(self):
        for kp, pole, tau, h0 in ((0.05, '-2.5e-4', '4000', '0.6'), (0.2, '-7e-4', '1428.6', '0.857'), (0.5, '-1.6e-3', '625', '0.9375'), (1.0, '-3.1e-3', '322.6', '0.968')):
            self.assertRegex(self.p10, rf'\| {kp} \| {re.escape(pole)} \| {tau} \| {h0} \|')
            p = AL.eigenvalues(AL.loop_hand('P', kp=kp)['A'])[0].real
            self.assertAlmostEqual(p, float(pole), delta=1e-12)
            self.assertAlmostEqual(-1 / p, float(tau), places=1)
        self.assertIn('偏差は `15 (1 - H(0))` K で、Kp = 0.2・0.5・1.0 の 2.143・0.938・0.484 K は 28 章の表と同じ', self.p10)

    def test_the_l210_pi_table_is_the_sweep(self):
        for kp, text in ((0.05, '-1.25e-4 ± 7.644e-4 j'), (0.2, '-3.5e-4 ± 6.910e-4 j'), (0.5, '-1.0e-3、-6.0e-4'), (1.0, '-2.8926e-3、-2.0743e-4')):
            self.assertRegex(self.p10, rf'\| {kp} \| {re.escape(text)} \|')
        ps = AL.eigenvalues(AL.loop_hand('PI', kp=0.2)['A'])
        self.assertEqual(pole_text(ps), ['-3.5000e-04-6.9101e-04j', '-3.5000e-04+6.9101e-04j'])
        self.assertIn('減衰比 0.452', self.p10)
        self.assertIn('`wn = sqrt(b Ki) = 7.746e-4` rad/s は Kp によらず', self.p10)
        self.assertIn('時定数 1667 s）から `-2.0743e-4`（4821 s）', self.p10)

    def test_the_l210_table_of_transfer_functions(self):
        for s in ('1.2e-6 / (s² + 8.2e-4 s + 7.6e-8)', '6e-4 / (s + 7e-4)', '(6e-4 s + 6e-7) / (s² + 7e-4 s + 6e-7)', '(3.6e-3 s² + 6.6e-6 s + 6e-9) / (s³ + 0.0137 s² + 7.6e-6 s + 6e-9)'):
            self.assertIn(s, self.p10)
        h = AL.room2_hand()
        num, den = AL.transfer_function(h['A'], h['B'], h['C'], h['D'])
        self.assertAlmostEqual(num[-1], 1.2e-6, places=15)
        self.assertEqual(f'{num[-1] / den[-1]:.2f}', '15.79')

    def test_the_pages_link_to_files_that_exist(self):
        for text, base in ((self.p6, P6), (self.p10, P10)):
            for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', text):
                if target.startswith('http'):
                    continue
                self.assertTrue((base.parent / target).resolve().exists(), (base.name, target))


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
    want = abs(float(token))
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


CHECKS = {}


def check(pid):
    def deco(fn):
        CHECKS[pid] = fn
        return fn
    return deco


@check('L1-6-1')
def _():
    c, g, q = 2e5, 50.0, 1000.0
    return [-g / c, q / c, 1.0, 0.0, 1 / (g / c)]


@check('L1-6-2')
def _():
    return [AL.rad_a(320.0), AL.rad_a(320.0) / AL.rad_a(300.0), AL.rad_a(300.0), AL.rad_a(313.3468), float(RAD[('T0=350', 20000.0)]['A_omc'])]


@check('L1-6-3')
def _():
    h = AL.room2_hand()
    return [h['A'][0][0], h['A'][0][1], h['A'][1][0], h['A'][1][1], 3e-3, AL.eigenvalues(h['A'])[0].real, AL.eigenvalues(h['A'])[1].real]


@check('L2-10-1')
def _():
    a = [[-3e-3, 1e-3], [2e-3, -4e-3]]
    tr, det = a[0][0] + a[1][1], a[0][0] * a[1][1] - a[0][1] * a[1][0]
    ev = sorted(r.real for r in AL.eigenvalues(a))
    return [tr, det, 1.2e-5, 2e-6, tr * tr - 4 * det, ev[0], ev[1], -1 / ev[0], -1 / ev[1]]


@check('L2-10-2')
def _():
    p2 = AL.eigenvalues(AL.loop_hand('P', kp=2.0)['A'])[0].real
    p5 = AL.eigenvalues(AL.loop_hand('P', kp=5.0)['A'])[0].real
    h5 = AL.loop_hand('P', kp=5.0)
    return [p2, p5, p5 / p2, h5['B'][0][0], -h5['A'][0][0], h5['B'][0][0] / -h5['A'][0][0]]


@check('L2-10-3')
def _():
    ps = sorted(r.real for r in AL.eigenvalues(AL.loop_hand('PI', kp=2.0)['A']))
    old = [complex(x).real for x in SWEEP[('LinLoopPI', 0.5)]['poles_from_omc_A'].split()]
    return [old[0], old[1], ps[0], ps[1], 1 / abs(old[1]), 1 / abs(ps[1])]


@check('L2-12-1')
def _():
    ratio = 4.2e-7 / 1e-9
    return [ratio, 1000 * 1e-9, 1000 / ratio]


@check('L2-12-2')
def _():
    ref = {'time': [0, 1, 2, 3, 4], 'y': [0, 1, 4, 9, 16]}
    new = {'time': [0, 2, 4], 'y': [0, 4, 16]}
    return [AL.compare_results(ref, new, ['y'], at=at).diff['y'].max for at in ('ref', 'new', 'both')]


@check('L2-12-3')
def _():
    ref = {'time': [0, 1, 1, 2], 'h': [0, 0, 1, 1]}
    new = {'time': [0, 1.2, 1.2, 2], 'h': [0, 0, 1, 1]}
    return [AL.compare_results(ref, new, ['h']).diff['h'].max, AL.jump_time_errors(ref, new, 'h')[0]]


@check('L3-6-1')
def _():
    return [1e-4 / 9.25e-6, 1e-5 / 7.7e-8, RG.margin(1e-5, 7.7e-8)]


@check('L3-6-2')
def _():
    allowed = RG.allowed_difference(1e-8)
    tight = RG.allowed_difference(1e-10)
    return [1000.0, allowed, RG.margin(allowed, 4e-6), tight, 4e-6 / tight]


@check('L3-6-3')
def _():
    row = next(r['text'] for r in csv.DictReader((ROOT / 'data/language-ci-1272/values_run52487171643.csv').open(encoding='utf-8')) if r['model'] == 'FnHoldExt')
    q, exact = (float(re.search(rf'{k}: ([\d.]+)', row).group(1)) for k in ('max \\|Q - exact\\|', 'exact Q max'))
    return [q / exact]


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.ans = parse_exercises()

    def test_shape(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（Modelica 言語と道具の掘り下げ資料）analysis'))
        self.assertEqual(set(self.problems), set(self.ans))
        self.assertEqual(list(self.problems), ['L1-6-1', 'L1-6-2', 'L1-6-3', 'L2-10-1', 'L2-10-2', 'L2-10-3', 'L2-12-1', 'L2-12-2', 'L2-12-3', 'L3-6-1', 'L3-6-2', 'L3-6-3'])
        for pid, (kinds, body) in self.problems.items():
            self.assertTrue(set(kinds.split('・')) <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
        self.assertIn('## L1-6 ', self.text)
        self.assertIn('## L2-10 ', self.text)
        self.assertIn('## L2-12 ', self.text)
        self.assertIn('## L3-6 ', self.text)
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
        self.assertGreaterEqual(verified, 15)

    def test_problem_answers_name_the_cause(self):
        self.assertIn('`states` の列は `Tbedroom Tliving` で、名前の順に並ぶ', self.ans['L1-6-3'])
        self.assertIn('宣言の順に読むと、暖房が寝室に入ると取り違える', self.ans['L1-6-3'])
        self.assertIn('固有値（-7.1348e-4 と -1.0652e-4）は、状態を入れ替えても変わらない', self.ans['L1-6-3'])
        self.assertIn('遅い極は -6.0e-4 から -1.0e-4 に右へ動く', self.ans['L2-10-3'])
        self.assertEqual(COUNTS['LinRoom2']['states'], 'Tbedroom Tliving')
        wrong = [[-3e-4, 2e-4], [4e-4, -5.2e-4]]          # 問のとおりに読んだ A は、状態を入れ替えた行列
        right = AL.room2_hand()['A']
        self.assertEqual([[wrong[1][1], wrong[1][0]], [wrong[0][1], wrong[0][0]]], [[right[0][0], right[0][1]], [right[1][0], right[1][1]]])
        for a, b in zip(AL.eigenvalues(wrong), AL.eigenvalues(right)):
            self.assertAlmostEqual(a.real, b.real, places=12)

    def test_the_given_numbers_of_the_problems_are_not_the_ones_of_the_page(self):
        self.assertIn('最大の熱 1000 W', self.problems['L1-6-1'][1])                     # 本文は 3000 W
        self.assertIn('Kp = 2.0 と 5.0', self.problems['L2-10-2'][1])                    # 本文の表は 0.05〜1.0
        self.assertIn('Kp を 0.5 から 2.0', self.problems['L2-10-3'][1])                  # 本文の Kp は 0.5 から 1.0


# ---- ノートの STRICT の照合を、omc なしで（代役の結果で）動かす ---------------------------------------------------------------

def check_dict(eq, var, ok=True):
    return {'equations': eq, 'variables': var, 'completed': ok, 'too_few': False, 'too_many': False, 'failed': not ok, 'balanced': None if eq is None else eq == var}


def lin_text(model, hand, swap=False, x0=None, a_scale=1.0):
    """omc の linearized_model.mo と同じ形の文（数値の誤差なし。a_scale で A を縮める・伸ばす）。x0 は線形化した点（既定は 0）。"""
    hand = {**hand, 'A': [[v * a_scale for v in r] for r in hand['A']]}
    n, m, p = len(hand['A']), len(hand['B'][0]), len(hand['C'])
    x0 = [0.0] * n if x0 is None else x0
    states = list(hand['states'])
    if swap:
        states = states[::-1]
    rows = lambda mat: ';\n\t'.join(', '.join(repr(float(x)) for x in r) for r in mat)       # noqa: E731
    lines = [f'model linearized_model "{model}"', f'  parameter Integer n = {n} "number of states";', f'  parameter Integer m = {m} "number of inputs";',
             f'  parameter Integer p = {p} "number of outputs";', '', f'  parameter Real x0[n] = {{{", ".join(repr(float(v)) for v in x0)}}};', '  parameter Real u0[m] = {1};', '',
             f'  parameter Real A[n, n] =\n\t[{rows(hand["A"])}];', '', f'  parameter Real B[n, m] =\n\t[{rows(hand["B"])}];', '', f'  parameter Real C[p, n] =\n\t[{rows(hand["C"])}];', '',
             f'  parameter Real D[p, m] =\n\t[{rows(hand["D"])}];', '', '  Real x[n](start=x0);']
    inp, outp = dd.AL_IO[model]
    lines += [f"  Real 'x_{s}' = x[{i + 1}];" for i, s in enumerate(states)] + [f"  Real 'u_{inp}' = u[1];", f"  Real 'y_{outp}' = y[1];", 'end linearized_model;']
    return '\n'.join(lines) + '\n'


def fake_factory(perturb=0.0, rad_perturb=0.0, drop=(), wrong_count=None, no_file=False, swap=False, calls=None, explode=None, a_scale=1.0, symbolic_scale=1.0, rad_x0_shift=0.0, rad_a_scale=1.0, io=None):
    def fake(share, model, stop_time=None, tolerance=None, intervals=None, method=None, flags='', defaults=False, simulate=True, mods='', omc=None, keep=False, options='', linearize_at=None):
        if calls is not None:
            calls.append((model, mods, simulate, linearize_at, options))
        if explode == model:
            raise RuntimeError('boom')
        t = [stop_time * i / intervals for i in range(intervals + 1)]
        base = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'simulate': simulate, 'sim_messages': '', 'build_log': '', 'sim_options': '', 'stages': {}}
        count = {'LinRoom1': 3, 'LinRoom2': 4, 'LinLoopP': 4, 'LinLoopPI': 6, 'LinLoopPID': 7, 'LinNoIO': 3, 'LinRad': 3}[model]
        if wrong_count and model == 'LinRoom1':
            count = wrong_count
        res = None
        if simulate:
            if model in HAND:
                col = dd.AL_COLUMN[model]
                res = {'time': t, col: [v + (perturb if model == 'LinLoopPI' else 0.0) for v in AL.step_of(HAND[model], t, dd.AL_GAIN[model])]}
            elif model == 'LinNoIO':
                res = {'time': t, 'T': [AL.room1_exact(x) for x in t]}
            else:
                t0 = float(mods.split('=')[1])
                res = {'time': t, 'T': [v + rad_perturb for v in AL.rad_series(t, t0)]}
            for key in drop:
                if key[0] == model:
                    res.pop(key[1], None)
        out = {**base, 'check': check_dict(count, count), 'ok': True, 'result': res}
        if linearize_at is not None:
            if no_file:
                out['linearized'] = ''
            elif model in HAND:
                text = lin_text(model, HAND[model], swap, a_scale=symbolic_scale if 'symbolic' in options.lower() else a_scale)
                if io == model:                                  # 入力の名前を変える（名前の並びの照合が落ちること）
                    text = text.replace(f"'u_{dd.AL_IO[model][0]}'", "'u_other'")
                out['linearized'] = text
            elif model == 'LinNoIO':
                out['linearized'] = DIAG['LinNoIO']['linearized_model_mo']
            else:
                t0 = float(mods.split('=')[1])
                tl = AL.rad_series([linearize_at], t0)[0]
                out['linearized'] = lin_text(model, {'A': [[AL.rad_a(tl) * rad_a_scale]], 'B': [[AL.RAD_B]], 'C': [[1.0]], 'D': [[0.0]], 'states': ['T']}, x0=[tl + rad_x0_shift])
        return out
    return fake


class StrictChecksWithoutOmc(unittest.TestCase):
    def run_all(self, **kw):
        with mock.patch.object(dd.O, 'run_language_model', fake_factory(**kw)):
            buf = io.StringIO()
            with redirect_stdout(buf):
                checks = dd.analysis_live_all()
        self.log = buf.getvalue()
        return checks

    def test_exact_results_pass_every_check(self):
        checks = self.run_all()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreaterEqual(len(checks), 30)
        self.assertEqual(dd.require(checks, strict=True), (len(checks), 0))

    def test_what_is_required_is_what_the_page_says(self):
        # S283: 1.27.2（run 52532929014）と手元で同じだった量が必須。起きたことの記録（0・0・0・ok）は別（下の試験）
        names = [c.name for c in self.run_all() if c.tol != 0.0 or c.record != 0.0 or c.now != 0.0]
        text = ' '.join(names)
        for key in ('式の数', '変数の数', '最大誤差（手計算の行列の伝達関数のステップ応答、全部の行）', '最大誤差（RK4、全部の行）', '最大誤差（厳密解、全部の行）',
                    '状態・入力・出力の数（n, m, p）', '状態・入力・出力の名前の並び', 'の A（手計算との要素ごとの最大の相対差）', 'の D（手計算との要素ごとの最大の相対差）',
                    '線形化した点の T', 'A（-(4 Gr T^3 + Gc)/C との相対差）', 'B（1/C との相対差）', 'LinLoopPID symbolic の A（'):
            self.assertIn(key, text)
        self.assertNotIn('時刻', text)                                  # linearize のメッセージの文（Linearization will be performed ...）は 1.27.2 のログに無いので見ない

    def test_the_linearize_notes_are_kept_and_never_fail(self):
        for kw in ({}, {'no_file': True}, {'swap': True}):
            checks = self.run_all(**kw)
            notes = [c for c in checks if (c.record, c.now, c.tol) == (0.0, 0.0, 0.0)]          # 起きたことの記録
            self.assertEqual(len(notes), 10, kw)
            self.assertTrue(all(c.ok for c in notes))

    def test_a_missing_file_fails_once_per_linearize_call(self):
        bad = dd.failures(self.run_all(no_file=True))
        self.assertEqual(len(bad), 10)
        self.assertTrue(all('linearize はファイルを書かなかった' in c.name for c in bad), [c.name for c in bad])
        self.assertIn('linearize: no linearized_model.mo was written', self.log)

    def test_a_swapped_state_order_fails_where_there_are_two_states_or_more(self):
        bad = dd.failures(self.run_all(swap=True))
        self.assertEqual(sorted(c.name.split(' の')[0] for c in bad), ['LinLoopPI', 'LinLoopPID', 'LinLoopPID symbolic', 'LinRoom2'])
        self.assertTrue(all('名前の並び' in c.name for c in bad))
        self.assertIn('states differ from the hand order', self.log)
        self.assertIn('LANG-DIAG|LinRoom2|linearize: n=2, m=1, p=1, states=Tliving Tbedroom', self.log)
        self.run_all()
        self.assertIn('worst relative difference to the hand matrices', self.log)

    def test_a_wrong_input_name_fails(self):
        bad = dd.failures(self.run_all(io='LinLoopP'))
        self.assertEqual([c.name.split(' の')[0] for c in bad], ['LinLoopP'])
        self.assertIn('名前の並び', bad[0].name)

    def test_the_matrices_must_agree_with_the_hand_ones_to_the_numerical_error_of_the_default_linearization(self):
        self.assertEqual(dd.failures(self.run_all(a_scale=1 + 1e-5)), [])                 # 既定の線形化の誤差（手元・1.27.2 とも最大 9.25e-6）の外ではない
        bad = dd.failures(self.run_all(a_scale=1 + 1e-3))
        self.assertEqual(sorted(c.name.split(' の')[0] for c in bad), ['LinLoopP', 'LinLoopPI', 'LinLoopPID', 'LinRoom1', 'LinRoom2'])
        self.assertTrue(all('の A（' in c.name for c in bad), [c.name for c in bad])

    def test_the_symbolic_linearization_must_be_exact(self):
        bad = dd.failures(self.run_all(symbolic_scale=1 + 1e-9))
        self.assertEqual([c.name.split(' の')[0] for c in bad], ['LinLoopPID symbolic'])
        self.assertEqual(dd.failures(self.run_all(a_scale=1 + 1e-5)), [])                 # 数値の線形化の誤差は、記号の方には許さない（上の試験の裏）

    def test_the_radiation_room_slope_and_the_point_must_agree_with_the_formula(self):
        bad = dd.failures(self.run_all(rad_a_scale=1 + 1e-3))
        self.assertEqual(len(bad), 3)                                                    # T0 = 300・350 と 20000 s の 3 つ
        self.assertTrue(all('A（-(4 Gr T^3 + Gc)/C との相対差）' in c.name for c in bad))
        bad = dd.failures(self.run_all(rad_x0_shift=1e-3))
        self.assertEqual(len(bad), 3)
        self.assertTrue(all('線形化した点の T' in c.name for c in bad))
        self.assertEqual(dd.failures(self.run_all(rad_x0_shift=1e-7)), [])

    def test_the_rows_of_each_result_are_printed_for_the_ci_log(self):
        # S283: 行数と最後の時刻（1.27.2 の行数は run 52568212029 のログで確かめた。S289）
        self.run_all()
        for label in ('LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID', 'LinNoIO', 'LinRad(T0=300)', 'LinRad(T0=350)'):
            self.assertRegex(self.log, rf'LANG-DIAG\|{re.escape(label)}\|rows: \d+, last time: 20000\.0')

    def test_omc_is_called_ten_times_and_no_model_runs_twice_with_the_same_arguments(self):
        calls = []
        self.run_all(calls=calls)
        self.assertEqual(len(calls), 10)
        self.assertEqual(len(set(calls)), 10)
        keys = [(m, mods, at, opt) for m, mods, sim, at, opt in calls]
        self.assertEqual(len(set(keys)), len(keys))
        self.assertEqual(sorted(m for m, *_ in calls).count('LinRad'), 3)
        self.assertEqual([c for c in calls if c[4].endswith('--generateSymbolicLinearization')][0][0], 'LinLoopPID')
        for m, mods, sim, at, opt in calls:
            self.assertTrue(opt.startswith('--linearizationDumpLanguage=modelica'), calls)
        self.assertEqual(sum(1 for c in calls if not c[2]), 2)           # simulate を持たないのは、20000 s の線形化と記号の線形化だけ
        self.assertEqual(dd.AL_RUNS, {})                                  # 1 回の呼び出しの外に残さない

    def test_a_result_that_moves_by_more_than_the_tolerance_fails(self):
        bad = dd.failures(self.run_all(perturb=1e-4))
        self.assertEqual(len(bad), 1)
        self.assertIn('LinLoopPI', bad[0].name)
        with self.assertRaises(AssertionError):
            dd.require(self.run_all(perturb=1e-4), strict=True)
        self.assertEqual(len(dd.failures(self.run_all(rad_perturb=1e-3))), 2)       # T0 = 300 と 350

    def test_a_wrong_equation_count_fails(self):
        bad = dd.failures(self.run_all(wrong_count=5))
        self.assertEqual(len(bad), 2)
        self.assertTrue(all('LinRoom1' in c.name for c in bad))

    def test_a_missing_state_column_fails_and_says_which_columns_exist(self):
        bad = dd.failures(self.run_all(drop=[('LinRoom2', 'Tbedroom')]))
        self.assertEqual(len(bad), 1)
        self.assertIn('Tbedroom の列が無い', bad[0].name)
        self.assertIn('time', bad[0].name)

    def test_an_unexpected_exception_becomes_one_failing_check_and_the_rest_runs(self):
        checks = self.run_all(explode='LinRoom2')
        bad = dd.failures(checks)
        self.assertEqual(len(bad), 2)            # 必須の照合の節と、線形化を記録する節の 2 つが、LinRoom2 で止まる（どちらも 1 つの落ちる照合になり、残りは動く）
        for c in bad:
            self.assertIn('例外で止まった', c.name)
        self.assertGreaterEqual(len(checks), 15)

    def test_what_happened_is_printed_to_the_log(self):
        self.run_all()
        for key in ('LANG-DIAG|LinRoom2|linearize: n=2', 'LANG-DIAG|LinRoom2|A = ', 'LANG-DIAG|LinNoIO|linearize: n=1, m=0, p=0', 'LANG-DIAG|LinRad(T0=350)@20000|linearize',
                    'LANG-DIAG|LinLoopPID symbolic|linearize'):
            self.assertIn(key, self.log)

    def test_the_runs_pass_the_experiment_values_and_the_method(self):
        calls = []
        seen = {}

        def spy(share, model, **kw):
            seen[model] = kw
            return fake_factory(calls=calls)(share, model, **kw)
        with mock.patch.object(dd.O, 'run_language_model', spy):
            with redirect_stdout(io.StringIO()):
                dd.analysis_live_all()
        for model, kw in seen.items():
            self.assertEqual((kw['stop_time'], kw['tolerance'], kw['intervals'], kw['method']), (20000.0, 1e-10, 100, 'dassl'), model)

    def test_the_tolerances_are_justified_by_the_record(self):
        self.assertAlmostEqual(dd.tolerance_of('analysis', 'LinRoom1'), 1e-7, places=15)
        self.assertGreater(dd.AL_RAD_TOL, 100 * max(float(r['max_T_error_all_rows']) for r in RAD.values()) / 10)       # 手元の最大 7.7e-8 に十分な余裕
        self.assertLess(dd.AL_RAD_TOL, 1e-4)
        self.assertGreater(dd.AL_LIN_RTOL, 10 * 9.25e-6)
        self.assertLess(dd.AL_LIN_RTOL, 1e-3)
        self.assertEqual(dd.AL.DUMP_FLAG, '--linearizationDumpLanguage=modelica')

    def test_the_helper_tables_of_the_notebook(self):
        rows_ = dd.analysis_pole_rows('P', (0.05, 0.2))
        self.assertEqual([r[0] for r in rows_], [0.05, 0.2])
        self.assertAlmostEqual(rows_[1][1][0].real, -7e-4, places=14)
        svg = dd.analysis_step_chart(('P', 'PI'), kp=0.2)
        self.assertIn('<svg', svg)
        self.assertTrue(dd.al_relative_ok([[1.0, 0.0]], [[1.0 + 1e-6, 0.0]]))
        self.assertFalse(dd.al_relative_ok([[1.0, 0.0]], [[1.0 + 1e-3, 0.0]]))
        self.assertFalse(dd.al_relative_ok([[1.0, 1e-6]], [[1.0, 0.0]]))


# ---- CI の omc 1.27.2 の写し（S283） -------------------------------------------------------------------------------------------

def ci_lines(label):
    with CI_COPY.open(newline='', encoding='utf-8') as f:
        return [r['text'] for r in csv.DictReader(f) if r['model'] == label]


def ci_matrices(label):
    out = {}
    for t in ci_lines(label):
        for k in 'ABCD':
            if t.startswith(f'{k} = ['):
                out[k] = ast.literal_eval(t[4:])
    return out


def ci_structure(label):
    m = re.fullmatch(r'linearize: n=(\d+), m=(\d+), p=(\d+), states=(.*), inputs=(.*), outputs=(.*), x0=(.*)', next(t for t in ci_lines(label) if t.startswith('linearize:')))
    return {'n': int(m.group(1)), 'm': int(m.group(2)), 'p': int(m.group(3)), 'states': m.group(4).split(), 'inputs': m.group(5).split(), 'outputs': m.group(6).split(), 'x0': ast.literal_eval(m.group(7))}


CI_LABELS = ('LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID', 'LinRad(T0=300)', 'LinRad(T0=350)', 'LinNoIO', 'LinRad(T0=350)@20000', 'LinLoopPID symbolic')
CI_LOCAL = {'LinRad(T0=300)': 'LinRad(T0=300)@0', 'LinRad(T0=350)': 'LinRad(T0=350)@0', 'LinLoopPID symbolic': 'LinLoopPID+symbolic'}       # 写しの名前 -> 手元の記録（linearize.json）の名前


class Ci1272(unittest.TestCase):
    """S283: run 52532929014（main 0c38c2c、15 ジョブ success、omc 1.27.2）の `openmodelica` ジョブのログの写し。
    ページの 1.27.2 の値、必須にした量の許容、手元の記録との比べ（同じ所と違う所）をこの写しに当てる。"""

    def test_the_copy_has_the_ten_labels_and_no_paths(self):
        with CI_COPY.open(newline='', encoding='utf-8') as f:
            rows_ = list(csv.DictReader(f))
        self.assertEqual(len(rows_), 107)
        self.assertEqual(list(dict.fromkeys(r['model'] for r in rows_)), list(CI_LABELS))
        for r in rows_:
            self.assertNotRegex(r['text'], r'/home/|/runner|runner@|@|/var/lib/jenkins|/tmp/')
            self.assertLessEqual(len(r['text']), 324)
        for label in CI_LABELS:
            if label in ('LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID', 'LinRad(T0=300)', 'LinRad(T0=350)', 'LinNoIO'):
                self.assertEqual(ci_lines(label)[0], 'omc OpenModelica 1.27.2', label)

    def test_the_structure_is_the_one_of_the_hand_matrices(self):
        want = {'LinRoom1': (1, 1, 1, ['T'], ['u'], ['y']), 'LinRoom2': (2, 1, 1, ['Tbedroom', 'Tliving'], ['u'], ['y']), 'LinLoopP': (1, 1, 1, ['T'], ['r'], ['y']),
                'LinLoopPI': (2, 1, 1, ['T', 'xI'], ['r'], ['y']), 'LinLoopPID': (3, 1, 1, ['T', 'xI', 'xf'], ['r'], ['y']), 'LinLoopPID symbolic': (3, 1, 1, ['T', 'xI', 'xf'], ['r'], ['y']),
                'LinNoIO': (1, 0, 0, ['T'], [], []), 'LinRad(T0=300)': (1, 1, 1, ['T'], ['u'], ['y']), 'LinRad(T0=350)': (1, 1, 1, ['T'], ['u'], ['y']),
                'LinRad(T0=350)@20000': (1, 1, 1, ['T'], ['u'], ['y'])}
        for label, (n, m, p, st, inp, outp) in want.items():
            got = ci_structure(label)
            self.assertEqual((got['n'], got['m'], got['p'], got['states'], got['inputs'], got['outputs']), (n, m, p, st, inp, outp), label)
            base = label.split('(')[0].split(' ')[0]
            self.assertEqual(dd.AL_IO[base], (inp[0] if inp else '', outp[0] if outp else ''), label)
            self.assertEqual(dd.AL_STATES[base].split(), st, label)
        self.assertEqual(ci_matrices('LinNoIO')['B'], [[]])
        self.assertEqual((ci_matrices('LinNoIO')['C'], ci_matrices('LinNoIO')['D']), ([], []))

    def test_the_worst_relative_differences_to_the_hand_matrices_are_the_logged_lines_and_the_page_numbers(self):
        # ログの 'worst relative difference to the hand matrices' の行を、写した行列から自分で計算し直した値と比べる。必須の許容 AL_LIN_RTOL は、最悪の 10 倍以上
        want = {'LinRoom1': '8.850e-09', 'LinRoom2': '8.850e-09', 'LinLoopP': '1.877e-09', 'LinLoopPI': '1.596e-06', 'LinLoopPID': '9.250e-06', 'LinLoopPID symbolic': '1.765e-16'}
        hands = {'LinRoom1': HAND['LinRoom1'], 'LinRoom2': HAND['LinRoom2'], 'LinLoopP': HAND['LinLoopP'], 'LinLoopPI': HAND['LinLoopPI'], 'LinLoopPID': HAND['LinLoopPID'], 'LinLoopPID symbolic': HAND['LinLoopPID']}
        for label, text in want.items():
            m = ci_matrices(label)
            worst = max(worst_relative(m[k], hands[label][k]) for k in 'ABCD')
            self.assertEqual(f'{worst:.3e}', text, label)
            self.assertIn(f'worst relative difference to the hand matrices: {text}', ci_lines(label))
            if 'symbolic' not in label:
                self.assertGreater(dd.AL_LIN_RTOL, 10 * worst, label)
            else:
                self.assertLess(worst, 1e-12)
        self.assertGreater(dd.AL_LIN_RTOL, 10 * 9.250e-06)                    # 必須の許容 1e-4 は、1.27.2 の最悪（9.250e-06）の 10 倍より大きく、数値微分の誤差（1e-5 の桁）を見逃さない
        self.assertLess(dd.AL_LIN_RTOL, 1e-3)
        self.assertEqual(dd.AL_SYMBOLIC_RTOL, 1e-12)

    def test_the_copy_equals_the_local_record_except_two_elements_and_one_column(self):
        # 手元の記録（data/language-analysis/linearize.json、1.28.0-dev.beta.2）と、写した行列・点・名前を要素ごとに比べる。違うのは 2 つの要素だけ
        different = []
        for label in CI_LABELS:
            loc = LIN[CI_LOCAL.get(label, label)]
            got, st = ci_matrices(label), ci_structure(label)
            for k in ('n', 'm', 'p', 'states', 'inputs', 'outputs', 'x0'):
                self.assertEqual(st[k], loc[k], (label, k))
            for k in 'ABCD':
                self.assertEqual(len(got[k]), len(loc[k]), (label, k))
                for i, (rg, rl) in enumerate(zip(got[k], loc[k])):
                    for j, (a, b) in enumerate(zip(rg, rl)):
                        if a != b:
                            different.append((label, k, i + 1, j + 1, a, b))
        self.assertEqual([d[:4] for d in different], [('LinRoom2', 'A', 2, 2), ('LinRad(T0=350)@20000', 'A', 1, 1)])
        (_, _, _, _, a1, b1), (_, _, _, _, a2, b2) = different
        self.assertEqual((a1, b1), (-0.0002999999973449848, -0.0003000000005988919))                  # 1.27.2、手元
        self.assertEqual((a2, b2), (-6.403268834756969e-05, -6.403268672579176e-05))
        self.assertEqual(f'{abs(a1 / b1 - 1):.1e}', '1.1e-08')
        self.assertEqual(f'{abs(a2 / b2 - 1):.1e}', '2.5e-08')
        for label in CI_LABELS:                                       # 数と名前が同じなら、式と変数の数も同じ（検査の文の言い方だけが違う）
            if label in ('LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID', 'LinNoIO'):
                n = COUNTS[label]['equations']
                self.assertTrue(any(re.fullmatch(rf'Class {label} has {n} equation\(s\) and {n} variable\(s\)\.', t) for t in ci_lines(label)), label)
                if label in DIAG:                                         # 手元の記録に検査の文を持つモデル（言い方が違うことの確認）
                    self.assertIn(f'The model is globally balanced with {n} equation(s) and variable(s).', DIAG[label]['check_text'])

    def test_the_result_columns_agree_with_the_local_ones_except_der_y_of_the_model_without_io(self):
        cols = {label: next(t for t in ci_lines(label) if t.startswith('columns:'))[len('columns: '):].split(', ') for label in CI_LABELS if any(t.startswith('columns:') for t in ci_lines(label))}
        self.assertEqual(cols['LinNoIO'], ['time', 'T', 'der(T)', 'u', 'y'])                  # 手元は 'time, T, der(T), u, der(y), y'（ページの表）
        self.assertEqual(cols['LinRoom2'], ['time', 'Tbedroom', 'Tliving', 'der(Tbedroom)', 'der(Tliving)', 'u', 'y'])
        self.assertEqual(cols['LinLoopPID'], ['time', 'T', 'xI', 'xf', 'der(T)', 'der(xI)', 'der(xf)', 'e', 'r', 'u', 'y'])

    def test_the_radiation_room_slope_follows_the_formula_at_the_logged_point(self):
        for label, t, a in (('LinRad(T0=300)', 300.0, -5.649997638928567e-05), ('LinRad(T0=350)', 350.0, -8.824999957932311e-05), ('LinRad(T0=350)@20000', 313.3467873206858, -6.403268834756969e-05)):
            st, m = ci_structure(label), ci_matrices(label)
            self.assertEqual(st['x0'], [t])
            self.assertEqual(m['A'], [[a]])
            self.assertLess(abs(a / AL.rad_a(t) - 1), 1e-6)                                   # 式との相対差は 3e-7 以下（必須の許容 1e-4 の 1/100 以下）
        self.assertLess(abs(313.3467873206858 - AL.rad_series([20000.0], 350.0)[0]), dd.AL_RAD_TOL)     # 20000 s で線形化した点は stopTime の時刻の T

    def test_the_eigenvalues_of_the_logged_matrices_are_the_page_numbers(self):
        # L2-10 の本文: 1.27.2 の A の固有値と、手計算の A の固有値との差
        diffs = {}
        for label, hand in (('LinRoom1', HAND['LinRoom1']), ('LinRoom2', HAND['LinRoom2']), ('LinLoopP', HAND['LinLoopP']), ('LinLoopPI', HAND['LinLoopPI']), ('LinLoopPID', HAND['LinLoopPID'])):
            ev, eh = AL.eigenvalues(ci_matrices(label)['A']), AL.eigenvalues(hand['A'])
            diffs[label] = max(abs(x - y) for x, y in zip(ev, eh))
        self.assertEqual(f"{diffs['LinRoom2']:.1e}", '2.0e-12')
        self.assertEqual(f"{diffs['LinLoopPID']:.1e}", '3.4e-09')
        self.assertEqual(f"{diffs['LinLoopPID']:.4e}", f"{max(float(r['abs_diff']) for r in POLES if r['model'] == 'LinLoopPID'):.4e}")      # 手元と同じ（A が全部の桁で同じ）

    def test_the_run_and_the_job_are_in_the_ledger_as_all_success(self):
        d = ROOT / 'data/ci-run-numbers-2026-12'
        runs = {r['run']: r for r in csv.DictReader((d / 'ci_runs.csv').open(newline='', encoding='utf-8'))}
        jobs = [r for r in csv.DictReader((d / 'ci_jobs.csv').open(newline='', encoding='utf-8'))]
        self.assertEqual((runs[CI_RUN]['conclusion'], runs[CI_RUN]['jobs'], runs[CI_RUN]['jobs_not_success'], runs[CI_RUN]['branch'], runs[CI_RUN]['sha']), ('success', '15', '', 'main', '0c38c2c'))
        mine = [j for j in jobs if j['run'] == CI_RUN]
        self.assertEqual(len(mine), 15)
        self.assertEqual({j['conclusion'] for j in mine}, {'success'})
        self.assertEqual([j['job'] for j in mine], sorted(j['job'] for j in mine))
        om = next(j for j in mine if j['job'] == 'openmodelica')
        self.assertEqual(om['job_id'], '162530776835')
        order = [int(r) for r in runs]
        self.assertEqual(order, sorted(order))

    def test_the_provenance_has_a_section_with_the_run_and_what_it_shows(self):
        text = (ROOT / 'data/language-ci-1272/provenance.md').read_text(encoding='utf-8')
        self.assertIn('## run 52532929014', text)
        sec = text.split('## run 52532929014')[1]
        for s in ('0c38c2c', '15 ジョブすべて success', 'diag_run52532929014.csv', '162530776835', 'OpenModelica 1.27.2', '107 行', '84 行', '23 行'):
            self.assertIn(s, sec)
        self.assertNotRegex(sec, r'/home/|/runner|runner@|@users|/tmp/')


# ---- S283: L2-12 結果の比較の作法 -----------------------------------------------------------------------------------------------

P12 = PAGES / 'l2-12-compare-results.md'
CI_DIR = ROOT / 'data/language-ci-1272'


def csv_rows(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def cmp_result(key):
    out = {'time': [], 'T': [], 'heater': []}
    for r in rows('compare_rows.csv'):
        if r['key'] == key:
            for c in out:
                out[c].append(float(r[c] if c != 'time' else r['time']))
    return out


def sci(x, digits=3):
    """ページの書き方: 3.173e-2。"""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{x:.{digits}e}')


class CompareFunction(unittest.TestCase):
    """compare_results・jump_times・jump_time_errors（analysis.py）。合成の結果で、決まった形を固定する。"""

    def test_a_result_read_on_another_time_axis_is_compared_by_interpolation(self):
        ref = {'time': [0, 1, 2, 3, 4], 'y': [0, 2, 4, 6, 8]}
        new = {'time': [0, 0.5, 3.5, 4], 'y': [0, 1, 7, 8]}                    # 同じ直線を別の行で
        self.assertEqual(AL.compare_results(ref, new, ['y']).diff['y'].max, 0.0)
        sq = {'time': [0, 1, 2, 3, 4], 'y': [0, 1, 4, 9, 16]}
        sparse = {'time': [0, 2, 4], 'y': [0, 4, 16]}
        got = {at: AL.compare_results(sq, sparse, ['y'], at=at).diff['y'] for at in ('ref', 'new', 'both')}
        self.assertEqual((got['ref'].max, got['ref'].time, got['ref'].ref, got['ref'].new), (1.0, 1, 1, 2.0))
        self.assertEqual(got['new'].max, 0.0)                                  # 疎な結果の行だけで比べると、差が隠れる
        self.assertEqual(got['both'].max, 1.0)

    def test_a_straight_line_across_a_jump_gives_values_that_neither_result_has(self):
        ref = {'time': [0, 1, 1, 2], 'h': [0, 0, 1, 1]}
        new = {'time': [0, 0.9, 1.1, 2], 'h': [0, 0, 1, 1]}                    # 切替が 0.2 s かかる（事象の行が無い）
        self.assertAlmostEqual(AL.compare_results(ref, new, ['h'], at='ref').diff['h'].max, 0.5)
        self.assertEqual(AL.compare_results(ref, new, ['h'], at='ref', hold=('h',)).diff['h'].max, 1.0)
        self.assertEqual(AL.compare_results(ref, new, ['h'], at='new').diff['h'].max, 0.0)
        with self.assertRaises(ValueError) as cm:
            AL.jump_time_errors(ref, new, 'h')
        self.assertIn('1 jumps in ref and 0 in new', str(cm.exception))
        self.assertEqual(AL.jump_times(ref, 'h'), [1])

    def test_overlapping_times_are_compared_left_to_left_and_right_to_right(self):
        ref = {'time': [0, 1, 1, 2], 'y': [0, 1, 5, 6]}
        same = {'time': [0, 1, 1, 2], 'y': [0, 1, 5, 6]}
        other = {'time': [0, 1, 1, 2], 'y': [0, 1, 4, 6]}                      # 右の値だけ違う
        self.assertEqual(AL.compare_results(ref, same, ['y']).diff['y'].max, 0.0)
        for st in ('left', 'right'):                                           # 同じ結果どうしでも、片側に決めると、もう片側の行が相手の別の側と比べられる
            self.assertEqual(AL.compare_results(ref, same, ['y'], same_time=st).diff['y'].max, 4.0, st)
        self.assertEqual(AL.compare_results(ref, other, ['y']).diff['y'].max, 1.0)
        self.assertEqual(AL.compare_results(ref, other, ['y'], same_time='left').diff['y'].max, 4.0)
        self.assertEqual(AL.compare_results(ref, other, ['y'], same_time='right').diff['y'].max, 4.0)
        self.assertEqual(AL.compare_results({'time': [0, 2, 2], 'y': [0, 4, 4]}, {'time': [0, 2, 2], 'y': [0, 4, 4]}, ['y']).diff['y'].max, 0.0)      # 終わりの時刻の 2 行

    def test_times_that_differ_by_rounding_are_one_group_only_with_time_tol(self):
        ref = {'time': [0, 1.0, 1.0, 2], 'h': [0, 0, 1, 1]}
        new = {'time': [0, 1.0, 1.0000000001, 2], 'h': [0, 0, 1, 1]}
        self.assertEqual(AL.compare_results(ref, new, ['h']).diff['h'].max, 1.0)
        self.assertEqual(AL.compare_results(ref, new, ['h'], time_tol=1e-6).diff['h'].max, 0.0)
        self.assertEqual(AL.jump_times(new, 'h'), [])
        self.assertEqual(AL.jump_times(new, 'h', time_tol=1e-6), [1.0])
        self.assertAlmostEqual(AL.jump_time_errors(ref, new, 'h', 1e-6)[0], 0.0, places=15)

    def test_a_missing_column_names_the_columns_that_exist(self):
        ref = {'time': [0, 1], 'a': [0, 1], 'b': [0, 1]}
        with self.assertRaises(KeyError) as cm:
            AL.compare_results(ref, {'time': [0, 1], 'a': [0, 1]}, ['a', 'b'])
        self.assertIn("new has no column ['b']", str(cm.exception))
        self.assertIn("'time', 'a'", str(cm.exception))
        with self.assertRaises(KeyError):
            AL.compare_results(ref, ref, ['c'])

    def test_a_different_row_count_cannot_be_compared_by_index_but_can_by_interpolation(self):
        ref, coarse = cmp_result('ref'), cmp_result('coarse')
        self.assertEqual((len(ref['time']), len(coarse['time'])), (232, 62))
        with self.assertRaises(ValueError) as cm:
            DIO.compare_columns(ref, coarse, ['T'])
        self.assertIn('different lengths', str(cm.exception))
        self.assertTrue(AL.compare_results(ref, coarse, ['T']).diff['T'].max > 0.03)

    def test_a_different_time_range_counts_the_rows_it_cannot_measure(self):
        ref = {'time': list(range(11)), 'y': [float(t) for t in range(11)]}
        new = {'time': list(range(6)), 'y': [float(t) for t in range(6)]}
        c = AL.compare_results(ref, new, ['y'], at='ref')
        self.assertEqual((c.compared, c.outside, c.diff['y'].max), (6, 5, 0.0))
        c = AL.compare_results(ref, new, ['y'], at='both')
        self.assertEqual((c.compared, c.outside), (12, 5))
        self.assertEqual(AL.compare_results(ref, new, ['y'], at='new').outside, 0)
        self.assertEqual((c.rows_ref, c.rows_new), (11, 6))

    def test_the_scale_divides_by_a_nominal_value_or_by_the_reference_at_the_point(self):
        ref = {'time': [0, 1, 2], 'y': [0.0, 10.0, 20.0]}
        new = {'time': [0, 1, 2], 'y': [0.0, 11.0, 20.0]}
        self.assertEqual(AL.compare_results(ref, new, ['y']).diff['y'].max, 1.0)
        self.assertAlmostEqual(AL.compare_results(ref, new, ['y'], scale=20.0).diff['y'].max, 0.05)
        self.assertAlmostEqual(AL.compare_results(ref, new, ['y'], scale={'y': 4.0}).diff['y'].max, 0.25)
        self.assertAlmostEqual(AL.compare_results(ref, new, ['y'], scale='point').diff['y'].max, 0.1)
        self.assertEqual(AL.compare_results(ref, ref, ['y'], scale='point').diff['y'].max, 0.0)           # 0 の点で差が 0 なら 0
        zero = {'time': [0, 1, 2], 'y': [0.0, 10.0, 20.0]}
        off = {'time': [0, 1, 2], 'y': [0.5, 10.0, 20.0]}
        self.assertEqual(AL.compare_results(zero, off, ['y'], scale='point').diff['y'].max, math.inf)

    def test_bad_arguments_and_a_time_that_goes_back_are_refused(self):
        r = {'time': [0, 1], 'y': [0, 1]}
        for kw in ({'at': 'x'}, {'same_time': 'x'}):
            with self.assertRaises(ValueError):
                AL.compare_results(r, r, ['y'], **kw)
        with self.assertRaises(ValueError):
            AL.compare_results({'time': [0, 2, 1], 'y': [0, 1, 2]}, r, ['y'])
        with self.assertRaises(ValueError):
            AL.compare_results({'time': [], 'y': []}, r, ['y'])


class CompareRecordAndPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = page(P12)
        cls.body, _, cls.sources = cls.text.partition('\n## 出典')
        cls.ref, cls.coarse, cls.tol6 = cmp_result('ref'), cmp_result('coarse'), cmp_result('tol6')
        cls.runs = {r['key']: r for r in rows('compare_runs.csv')}

    # --- 記録 ---
    def test_the_record_files_and_the_provenance(self):
        prov = json.loads((DATA / 'compare_provenance.json').read_text(encoding='utf-8'))
        self.assertTrue(prov['omc'].startswith('OpenModelica 1.28.0-dev.beta.2') or '1.28.0-dev.beta.2' in prov['omc'])
        self.assertIn('1.27.2', prov['not_run_with'])
        self.assertEqual(set(prov['explicit_run']['runs']), {'ref', 'coarse', 'tol8', 'tol6', 'tol4'})
        self.assertEqual(prov['explicit_run']['method'], 'dassl')
        for name in ('compare_provenance.json', 'compare_runs.csv', 'compare_tolerance.csv', 'compare_rows.csv'):
            self.assertNotRegex((DATA / name).read_text(encoding='utf-8'), r'/home/|/tmp/|/runner|@')

    def test_the_rows_of_the_record_are_the_runs_and_the_exact_solution_agrees(self):
        self.assertEqual({k: int(v['rows']) for k, v in self.runs.items()}, {'ref': 232, 'coarse': 62, 'tol8': 232, 'tol6': 232, 'tol4': 232})
        self.assertEqual((len(self.ref['time']), len(self.coarse['time']), len(self.tol6['time'])), (232, 62, 232))
        old = rows('../language-data/thermo_rows.csv')                           # events の記録（同じ設定）と同じ時刻
        self.assertEqual(len(old), 232)
        for a, b in zip(self.ref['time'], old):
            self.assertAlmostEqual(a, float(b['time_s']), delta=1e-3)
        for key, res in (('ref', self.ref), ('coarse', self.coarse), ('tol6', self.tol6)):
            err = max(abs(T - EV.temperature(t)) for t, T in zip(res['time'], res['T']))
            self.assertAlmostEqual(err, float(self.runs[key]['max_T_error_all_rows']), delta=1e-12 + 1e-9 * err, msg=key)
            self.assertEqual(AL.jump_times(res, 'heater').__len__(), 7, key)
            self.assertEqual(res['time'][-1], res['time'][-2], key)              # 終わりの時刻は 2 回
        for r in rows('compare_tolerance.csv'):
            run = next(v for v in self.runs.values() if v['tolerance'] == r['tolerance'] and v['intervals'] == r['intervals'])
            self.assertAlmostEqual(float(r['error_over_tolerance']), float(run['max_T_error_all_rows']) / float(run['tolerance']), delta=1e-6 * float(r['error_over_tolerance']))

    def test_the_numbers_of_the_page_come_from_the_functions(self):
        ref, coarse, tol6 = self.ref, self.coarse, self.tol6
        d = {at: AL.compare_results(ref, coarse, ['T'], at=at).diff['T'] for at in ('ref', 'new', 'both')}
        for at, number, time in (('ref', '3.173e-2', 300.0), ('new', '5.895e-4', 2000.0 / 3), ('both', '3.173e-2', 300.0)):
            self.assertEqual(sci(d[at].max), number, at)
            self.assertAlmostEqual(d[at].time, time, places=6)
            self.assertIn(number, self.body)
        exact = lambda res: {'time': res['time'], 'T': [EV.temperature(t) for t in res['time']]}      # noqa: E731
        self.assertEqual(sci(AL.compare_results(exact(ref), exact(coarse), ['T']).diff['T'].max), '3.173e-2')      # 補間の差
        self.assertEqual(AL.compare_results(ref, coarse, ['heater']).diff['heater'].max, 1.0)
        self.assertEqual(AL.compare_results(ref, coarse, ['heater'], time_tol=1e-6).diff['heater'].max, 0.0)
        self.assertEqual(len(DIO.repeated_times(ref)), 16)
        self.assertIn('16 組', self.body)
        self.assertLess(max(AL.jump_time_errors(ref, coarse, 'heater', 1e-6)), 1e-9)
        sw = AL.jump_time_errors(ref, tol6, 'heater', 1e-6)
        self.assertEqual(sci(max(sw), 1), '6.0e-2')
        self.assertEqual(AL.compare_results(ref, tol6, ['heater'], time_tol=1e-6, hold=('heater',)).diff['heater'].max, 1.0)
        self.assertEqual(sci(AL.compare_results(ref, tol6, ['T']).diff['T'].max, 3), '1.064e-4')
        self.assertEqual(sci(AL.compare_results(ref, tol6, ['T'], scale=10.0).diff['T'].max, 3), '1.064e-5')
        self.assertEqual(sci(AL.compare_results(ref, coarse, ['T'], scale=10.0).diff['T'].max, 3), '3.173e-3')
        for n in ('3.173e-3', '1.064e-5', '1.064e-4'):
            self.assertIn(n, self.body)
        point = AL.compare_results(ref, coarse, ['T'], scale='point').diff['T']
        self.assertEqual((f'{100 * point.max:.1f}', point.time), ('6.7', 100.0))
        self.assertIn('100 s の点で 6.7 %', self.body)
        self.assertEqual(AL.compare_results(ref, tol6, ['heater'], time_tol=1e-6, hold=('heater',), scale='point').diff['heater'].max, math.inf)
        self.assertEqual(ref['T'][0], 0.0)                                      # T は 0 °C から始まる

    def test_the_grid_only_result_loses_the_events(self):
        ref = self.ref
        keep = [i for i, t in enumerate(ref['time']) if abs(t / 100 - round(t / 100)) < 1e-9]
        grid = {c: [v[i] for i in keep] for c, v in ref.items()}
        self.assertEqual(len(grid['time']), 202)
        self.assertEqual(grid['time'][-2:], [20000.0, 20000.0])
        h = AL.compare_results(ref, grid, ['heater']).diff['heater']
        self.assertEqual((f'{h.max:.4f}', f'{h.time:.0f}'), ('0.9832', '18698'))
        T = AL.compare_results(ref, grid, ['T']).diff['T']
        self.assertEqual((sci(T.max), f'{T.time:.0f}'), ('6.230e-2', '11449'))
        for n in ('202 行', '0.9832（18698 s）', '6.23e-2 K（11449 s）'):
            self.assertIn(n, self.body)
        self.assertEqual(AL.jump_times(grid, 'heater'), [])

    def test_the_table_of_the_runs_is_the_record(self):
        label = {'ref': '`ref`', 'coarse': '`coarse`', 'tol8': '許容 1e-8', 'tol6': '`tol6`', 'tol4': '許容 1e-4'}
        for key, r in self.runs.items():
            row = next(l for l in self.body.splitlines() if l.startswith(f'| {label[key]} |'))
            cells = [c.strip() for c in row.strip('|').split('|')]
            self.assertEqual(cells[1], r['intervals'])
            self.assertEqual(float(cells[2]), float(r['tolerance']))
            self.assertEqual(cells[3], r['rows'])
            err = float(r['max_T_error_all_rows'])
            self.assertEqual(cells[4], re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{err:.1e}'))
            self.assertEqual(int(cells[5]), round(err / float(r['tolerance'])))
            sw = float(r['max_switch_time_error'])
            self.assertEqual(cells[6], f'{sw:.1f}' if sw >= 1 else re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{sw:.1e}'))

    def test_the_ratios_and_the_safety_margin_of_the_tolerance_section(self):
        resp = [float(r['max_error_vs_tf_of_hand_matrices']) / 1e-10 for r in rows('response.csv')]
        rad = [float(r['max_T_error_all_rows']) / 1e-10 for r in rows('rad.csv')]
        mine = [float(r['max_T_error_all_rows']) / float(r['tolerance']) for r in rows('compare_runs.csv')]
        self.assertEqual((f'{min(resp):.1f}', round(max(resp))), ('7.9', 28))
        self.assertEqual((round(min(rad)), round(max(rad))), (250, 768))
        self.assertEqual((round(min(mine)), round(max(mine))), (37, 214))
        for n in ('7.9〜28 倍', '250〜768 倍', '37〜214 倍'):
            self.assertIn(n, self.body)
        self.assertEqual(dd.SAFETY, 1000)
        tol = {float(r['tolerance']): r for r in rows('compare_tolerance.csv') if r['intervals'] == '200'}
        self.assertEqual(sci(float(tol[1e-6]['max_T_error_all_rows'])), '1.064e-4')
        self.assertIn('許容 1e-3（`SAFETY` 倍）', self.body)
        sw = [float(r['max_switch_time_error']) for r in sorted(self.runs.values(), key=lambda r: float(r['tolerance'])) if r['key'] != 'coarse']
        self.assertEqual((sci(sw[0], 1), f'{sw[-1]:.1f}'), ('1.3e-5', '2.5'))
        self.assertIn('1.3e-5 s から 2.5 s', self.body)

    def test_the_margin_of_each_tolerance_is_the_one_the_ci_checks_use(self):
        # 余裕 = CI が実際に使う許容 ÷ 測った最大誤差。L2-10 の応答とこのページの記録は SAFETY × Tolerance、放射の室の T は固定の AL_RAD_TOL
        resp = min(dd.tolerance_of('analysis', r['model']) / float(r['max_error_vs_tf_of_hand_matrices']) for r in rows('response.csv'))
        mine = min(dd.SAFETY * float(r['tolerance']) / float(r['max_T_error_all_rows']) for r in rows('compare_runs.csv'))
        rad = dd.AL_RAD_TOL / max(float(r['max_T_error_all_rows']) for r in rows('rad.csv'))
        self.assertEqual((round(resp), f'{mine:.1f}', round(rad, -1)), (35, '4.7', 130))
        self.assertEqual(dd.tolerance_of('analysis', 'LinRoom1'), dd.SAFETY * 1e-10)
        self.assertEqual(dd.AL_RAD_TOL, 1e-5)
        for n in ('状態の厳密解との照合の既定は', '固定の許容 1e-5 K の放射の室は約 130 倍', '応答が 35 倍', '記録の照合が 4.7 倍', 'analysis の記録だけ'):
            self.assertIn(n, self.body)
        self.assertNotIn('1.3 倍の余裕', self.body)
        self.assertNotIn('CI のノートは experiment の Tolerance', self.body)
        for path in (ROOT / 'book/glossary.md', ROOT / 'doc/sessions/S283-language-compare-results/slides.html', ROOT / 'log/work/2026-12-30-s283-language-compare-results.md',
                     ROOT / 'doc/sessions/S283-language-compare-results/解説書.md', ROOT / 'doc/sessions/README.md'):
            self.assertNotRegex(path.read_text(encoding='utf-8'), r'(余裕は|最大に対して|倍は) ?1\.3 倍')

    # --- 版の表 ---
    def test_the_version_table_is_what_the_records_of_the_two_sides_say(self):
        values = {r['model']: r['text'] for r in csv_rows(CI_DIR / 'values_run52487171643.csv')}
        self.assertIn('rows: 8, last time: 500.0', values['BrokenLoop'])
        self.assertEqual({r['model']: r['last_time'] for r in rows('../language-events/counts.csv')}['BrokenLoop'], '600')
        sm = {r['model']: r for r in rows('../language-events/sm_runs.csv')}
        self.assertEqual(sm['BrokenSmNoClock']['rows'], '40004')
        ci52516 = csv_rows(CI_DIR / 'diag_run52516679096.csv')
        self.assertTrue(any(r['model'] == 'BrokenSmNoClock' and 'rows: 3,' in r['text'] for r in ci52516))
        self.assertIn('rows: 242', values['FnHoldExt'])
        self.assertIn('max |T - exact|: 7.10543e-15', values['FnHoldExt'])
        self.assertIn('max |Q - exact|: 112.259', values['FnHoldExt'])
        hold = {r['model']: r for r in rows('../language-arrays/l22_hold.csv')}
        self.assertEqual(hold['FnHoldExt']['produced_result'], 'no')
        ci = [r for r in csv_rows(CI_COPY) if r['model'] == 'LinNoIO']
        self.assertIn('columns: time, T, der(T), u, y', [r['text'] for r in ci])
        self.assertIn('time, T, der(T), u, der(y), y', page(P6))
        init = [r['text'] for r in csv_rows(CI_DIR / 'diag_run52511427736.csv') if r['model'].startswith('InitNonlin(Q=-1000)')]
        self.assertTrue(any(re.search(r'number of function evaluations\s*: 6421$', t) for t in init))
        self.assertTrue(any(re.search(r'number of iterations\s*: 4418$', t) for t in init))
        local = (ROOT / 'data/language-diag/init_diag.json').read_text(encoding='utf-8')
        self.assertRegex(local, r'number of function evaluations\s*: 6415')
        self.assertRegex(local, r'number of iterations\s*: 4418')
        units_ci = [r['text'] for r in csv_rows(CI_DIR / 'diag_run52495073518.csv') if r['model'] == 'UnitCheckBad']
        self.assertEqual(sum('INCONSISTENT' in t for t in units_ci), 3)
        units_local = json.loads((ROOT / 'data/language-annot/diag.json').read_text(encoding='utf-8'))['UnitCheckBad']['diag']
        self.assertEqual(units_local.count('INCONSISTENT'), 1)
        table = [l for l in self.body.splitlines() if l.startswith('| `')]
        for n in ('最後の時刻 600 s', '8 行、最後の時刻 500 s', '40004 行', '3 行', '242 行', '112.259 W', '7.1e-15 K', '6415 回', '6421 回', '4418 回', '単位の警告 1 組', '3 組'):
            self.assertTrue(any(n in l for l in table), n)

    # --- 形 ---
    def test_the_length_the_sources_and_the_one_place_of_run_numbers(self):
        self.assertTrue(2500 <= S.prose_chars(self.text) <= 3900, S.prose_chars(self.text))
        self.assertIn('[1217]', self.body)
        self.assertNotRegex(self.body, r'\b5\d{10}\b')                           # run の番号は出典の節にだけ
        ledger = {r['run'] for r in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        for n in re.findall(r'\b5\d{10}\b', self.sources):
            self.assertIn(n, ledger)
        for n in ('52487171643', '52495073518', '52511427736', '52516679096', '52532929014', '52555870175'):
            self.assertIn(n, self.sources)
        self.assertIn('1.27.2 では未実行', self.sources)
        self.assertIn('1.28.0-dev.beta.2', self.sources)
        self.assertNotRegex(self.text, r'/home/|/runner|@users')

    def test_the_example_of_the_run_that_failed_is_the_one_of_the_data_page(self):
        # S283: main の run 52545461330（failure）。8 と 600 は一定の補間の表の節点の跳び。原因は【未確認】。番号は出典の節にだけ、ledger の行と写しは S284 のもの
        for n in ('8 と 600', '1e-3 s 以内', '左右どちらの値でも通します', '節点の約 1e-10 s 後に 2 行書くと分かりました', 'なぜ状態事象として探すのかは【未確認】です'):
            self.assertIn(n, self.body)
        self.assertNotIn('52545461330', self.body)
        self.assertIn('52545461330', self.sources)
        run = next(r for r in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv') if r['run'] == '52545461330')
        self.assertEqual(run['conclusion'], 'failure')
        self.assertTrue((CI_DIR / 'diag_run52545461330.csv').is_file())
        p11 = page(PAGES / 'l2-11-time-tables.md')
        self.assertIn('52545461330', p11)
        self.assertIn('8 と 600', p11)
        self.assertEqual(DIO.NODE_TOL, 1e-3)
        self.assertIn('[L2-11](l2-11-time-tables.md)', self.body)

    def test_the_scripting_api_arguments_are_the_ones_read(self):
        for n in ('relTol = 1e-3', 'relTolDiffMinMax = 1e-4', 'rangeDelta = 0.002', '1norm', '2norm', 'maxerr'):
            self.assertIn(n, self.body)
        ledger = json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))
        entry = next(e for e in (ledger if isinstance(ledger, list) else ledger['sources']) if e['id'] == 1217)
        last = entry['checks'][-1]
        self.assertEqual(last['date'], '2026-12-30')
        self.assertIn('diffSimulationResults', last['how'])
        self.assertIn('[1217]', (ROOT / 'book/references.md').read_text(encoding='utf-8'))

    def test_the_figure_is_made_by_the_module_from_the_record(self):
        sys.path.insert(0, str(ROOT / 'src/Python/figures'))
        import fig_language_compare as F
        with tempfile.TemporaryDirectory() as d:
            values = F.build(d)
            svg = (Path(d) / 'l212_interp.svg').read_bytes()
        self.assertEqual(svg, (ROOT / 'data/language-compare-fig/l212_interp.svg').read_bytes())
        for claim in F.CLAIMS(values):
            self.assertIn(claim, self.body)
        self.assertIn('l212_interp.svg', self.body)

    def test_the_notebook_has_the_section_with_three_widgets_and_no_new_omc_cell(self):
        text = NOTEBOOK.read_text(encoding='utf-8')
        self.assertEqual(text.count('dd.compare_record_checks()'), 1)
        for w in ('mo.ui.slider', 'mo.ui.dropdown(options={"線形', 'mo.ui.dropdown(options={q: q'):
            self.assertIn(w, text)
        self.assertIn('l2-12-compare-results.md', text)
        self.assertEqual(text.count('dd.analysis_live_all()'), 1)
        self.assertNotIn('run_language_model', text)
        self.assertIn('omc は 10 回', text)
        src = (ROOT / 'src/marimo/_dd_language.py').read_text(encoding='utf-8')
        part = src[src.index('# --- compare（S283'):src.index('# --- events（S272')]
        self.assertNotIn('run_language_model', part)
        self.assertNotIn('O.run', part)
        checks = dd.compare_record_checks()
        self.assertEqual(len(checks), 9)
        self.assertEqual(dd.failures(checks), [])

    def test_the_helpers_of_the_notebook_answer_the_three_choices(self):
        for q in dd.CMP_QUANTITIES:
            rows_ = dd.compare_table(q, 1e-3)
            self.assertEqual([r[0] for r in rows_], [dd.CMP_LABEL[k] for k in dd.CMP_KEYS])
        by = {q: {r[0].split('（')[0]: r for r in dd.compare_table(q, 1e-3)} for q in dd.CMP_QUANTITIES}
        self.assertEqual(by['切替の時刻の最大のずれ（s）']['grid'][3], '測れない')
        self.assertEqual(by['切替の時刻の最大のずれ（s）']['tol6'][3], '落ちる')
        self.assertEqual(by['heater の最大差']['coarse'][3], '通る')
        self.assertEqual(by['heater の最大差']['tol6'][3], '落ちる')
        self.assertEqual(by['行数の差']['coarse'][1], 170.0)
        self.assertEqual(dd.compare_table('T の最大差（K）', 1e-3, hold=('T', 'heater'))[0][1] > 1.0, True)          # 段で読むと 1.39 K
        self.assertEqual(dd.compare_table('T の最大差（K）', 1e-1)[0][3], '通る')


class Notebook(unittest.TestCase):
    def test_the_notebook_exists_and_calls_the_strict_checks_once(self):
        text = NOTEBOOK.read_text(encoding='utf-8')
        self.assertEqual(text.count('dd.analysis_live_all()'), 1)
        self.assertNotIn('version_dependent', text)
        for p in ('l1-6-linearize.md', 'l2-10-poles-tf.md', 'l2-12-compare-results.md', 'exercises/analysis.md'):
            self.assertIn(f'book/deep-dive/language/{p}', text)
        self.assertIn('omc は 10 回', text)
        self.assertNotIn('それまでは未実行', text)                       # S283: 1.27.2 は run 52532929014 で動いた
        self.assertIn('52532929014', text)


if __name__ == '__main__':
    unittest.main()
