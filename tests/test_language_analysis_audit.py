"""S289: 独立の監査の試験。Modelica 言語と道具の掘り下げ資料の `analysis` の 3 ページ（L1-6・L2-10・L2-12）。標準ライブラリだけ、通信しない、omc を呼ばない。

書き手の試験（test_language_analysis.py）は、記録と本文を、書き手の src/Python/language/analysis.py が計算した値と突き合わせていた。ここは別の道:
- 数字は data/language-analysis-audit-2026-12/indep_analysis.py（.mo の文字列から読んだ分数の定数・主小行列式の特性多項式・有理数の補間で作る分子・2 次の公式と Cardano の根・
  行列指数のステップ応答・RK4 の刻み 1 s・自前の走査の比較）で計算し直し、記録（data/language-analysis/）と、本文の数字・CI の写しと比べる
- 本文の主張は、手元の omc の実験の記録（omc_probes_lin.json・omc_probes_cmp.json。状態の並び・線形化する時刻・入力と出力の無い形・数値微分の刻み・diffSimulationResults）と、
  CI の 1.27.2 の写し（run 52532929014・52568212029）に合うこと
- compare_results は、自前の走査（indep_analysis.max_difference）と 300 組の乱数の結果で同じ値を返す。端（NaN・長さの違い・空・重ならない時刻・3 行の同じ時刻）は自分の入力で突く

omc を動かすのは data/language-analysis-audit-2026-12/omc_probes.py だけ（手元で 3 回。lin・cmp・cmp2 の群ごとに 1 回。写しは omc_probes_*.json）。
"""
import csv
import importlib.util
import json
import math
import random
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'data/language-analysis-audit-2026-12'
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import analysis as AL  # noqa: E402
import _dd_language as dd  # noqa: E402
import test_deep_dive_shape as S  # noqa: E402

# 別の監査にも同じ名前の部品があるので、名前でなくパスで読む（core の群は 1 つのプロセスで全部の試験を回す）
_spec = importlib.util.spec_from_file_location('analysis_audit_indep_analysis', AUDIT / 'indep_analysis.py')
IA = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(IA)

DATA = ROOT / 'data/language-analysis'
PAGES = ROOT / 'book/deep-dive/language'
CI = ROOT / 'data/language-ci-1272'
P6 = (PAGES / 'l1-6-linearize.md').read_text(encoding='utf-8')
P10 = (PAGES / 'l2-10-poles-tf.md').read_text(encoding='utf-8')
P12 = (PAGES / 'l2-12-compare-results.md').read_text(encoding='utf-8')
LIN = json.loads((DATA / 'linearize.json').read_text(encoding='utf-8'))
MODELS = {'LinRoom1': IA.room1(), 'LinRoom2': IA.room2(), 'LinLoopP': IA.loop('P'), 'LinLoopPI': IA.loop('PI'), 'LinLoopPID': IA.loop('PID')}
GAIN = {'LinRoom1': 0.5, 'LinRoom2': 0.5}
NEW_RUN = '52568212029'


def csv_rows(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def prose(text):
    return text.split('\n## 出典')[0]


def sci(x, digits=3):
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{x:.{digits}e}')


def worst_relative(got, want):
    return max([abs(a - float(b)) / abs(float(b)) if b else abs(a) for rg, rw in zip(got, want) for a, b in zip(rg, rw)] + [0.0])


class IndependentLinearization(unittest.TestCase):
    def test_the_parameters_are_scanned_from_the_model_files(self):
        self.assertEqual(IA.scan_params('LinRoom2')['C2'], 500000)
        self.assertEqual(IA.scan_params('LinLoopPID')['Tf'], 100)
        self.assertEqual({k: float(v) for k, v in IA.scan_params('LinLoopPID').items()}, {'C': 1e6, 'G': 100.0, 'Qmax': 3000.0, 'Kp': 0.2, 'Ki': 2e-4, 'Kd': 100.0, 'Tf': 100.0})
        for m in ('LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID', 'LinRad', 'LinNoIO'):
            self.assertEqual(IA.scan_experiment(m), {'start': 0.0, 'stop': 20000.0, 'tol': 1e-10, 'interval': 200.0}, m)

    def test_the_matrices_built_from_the_equations_are_the_record_of_omc_to_the_error_of_the_default_linearization(self):
        for name, ss in MODELS.items():
            self.assertEqual(ss['states'], sorted(ss['states']) if name == 'LinRoom2' else ss['states'])
            self.assertEqual(LIN[name]['states'], ss['states'], name)
            worst = 0.0
            for k in 'ABCD':
                worst = max(worst, worst_relative(LIN[name][k], ss[k]))
            self.assertLess(worst, 1e-4, name)
        # the page numbers of the table of L1-6: the worst relative difference of every model and the largest one
        want = {'LinRoom1': 8.850e-9, 'LinRoom2': 8.850e-9, 'LinLoopP': 1.877e-9, 'LinLoopPI': 1.596e-6, 'LinLoopPID': 9.250e-6}
        for name, ss in MODELS.items():
            got = max(worst_relative(LIN[name][k], ss[k]) for k in 'ABCD')
            self.assertAlmostEqual(got, want[name], delta=0.0006 * want[name] + 1e-15, msg=name)
        self.assertIn('9.3e-6 以内', P6)
        sym = LIN['LinLoopPID+symbolic']
        # against the exact fractions the symbolic matrices are the same doubles (0.0): the 1.8e-16 of the page is the rounding of the float hand matrices of the writer
        self.assertLessEqual(max(worst_relative(sym[k], MODELS['LinLoopPID'][k]) for k in 'ABCD'), 1.8e-16)

    def test_the_error_of_the_default_linearization_is_small_in_every_element_and_is_1e_5_only_in_the_smallest(self):
        # the page says "1e-5 程度の誤差" for the matrices: the relative error is 1e-5 only for the element 6e-7; the absolute error of every element is below 3.2e-10,
        # and below 2e-11 for the elements that are not exactly 1
        ss = MODELS['LinLoopPID']
        lin = LIN['LinLoopPID']
        rel, ab = {}, {}
        for r, (row, rowh) in enumerate(zip(lin['A'], ss['A'])):
            for c, (a, h) in enumerate(zip(row, rowh)):
                if h != 0:
                    rel[(r, c)] = abs(a - float(h)) / abs(float(h))
                    ab[(r, c)] = abs(a - float(h))
        self.assertEqual(max(rel, key=rel.get), (0, 1))
        self.assertAlmostEqual(rel[(0, 1)], 9.25e-6, delta=1e-8)
        self.assertAlmostEqual(ab[(0, 1)], 5.5e-12, delta=1e-13)
        self.assertEqual(sorted(rel.values())[-2] < 1.1e-8, True)
        self.assertLess(max(v for k, v in ab.items() if k != (1, 0)), 2e-11)

    def test_the_transfer_functions_of_the_page_table(self):
        want = {'LinRoom2': ('1.2e-6', ['1', '8.2e-4', '7.6e-8'], 15.79), 'LinLoopP': ('6e-4', ['1', '7e-4'], 0.857), 'LinLoopPI': (None, ['1', '7e-4', '6e-7'], 1.0),
                'LinLoopPID': (None, ['1', '0.0137', '7.6e-6', '6e-9'], 1.0)}
        for name, (num0, den, h0) in want.items():
            num, d = IA.transfer(MODELS[name])
            for c, w in zip(d, den):
                self.assertAlmostEqual(float(c), float(w), delta=1e-12 * max(1.0, abs(float(w)) / 1e-12) * 0 + abs(float(w)) * 1e-12)
            self.assertAlmostEqual(float(num[-1] / d[-1]), h0, delta=0.005 * h0)
        num, d = IA.transfer(MODELS['LinLoopPID'])
        self.assertEqual([f'{float(c):.4g}' for c in num], ['0', '0.0036', '6.6e-06', '6e-09'])
        num, d = IA.transfer(MODELS['LinLoopPI'])
        self.assertEqual([f'{float(c):.4g}' for c in num], ['0', '0.0006', '6e-07'])
        for s in ('1.2e-6 / (s² + 8.2e-4 s + 7.6e-8)', '6e-4 / (s + 7e-4)', '(6e-4 s + 6e-7) / (s² + 7e-4 s + 6e-7)', '(3.6e-3 s² + 6.6e-6 s + 6e-9) / (s³ + 0.0137 s² + 7.6e-6 s + 6e-9)'):
            self.assertIn(s, P10)

    def test_the_poles_of_the_page(self):
        r2 = IA.roots_real_poly(IA.char_poly(MODELS['LinRoom2']['A']))
        self.assertEqual([f'{z.real:.4e}' for z in r2], ['-7.1348e-04', '-1.0652e-04'])
        a, b = MODELS['LinRoom2']['A'], None
        tr, dt = a[0][0] + a[1][1], a[0][0] * a[1][1] - a[0][1] * a[1][0]
        self.assertEqual((float(tr), float(dt)), (-8.2e-4, 7.6e-8))
        self.assertEqual(f'{float(tr * tr - 4 * dt):.4g}', '3.684e-07')
        self.assertEqual([round(-1 / z.real) for z in r2], [1402, 9388])
        r3 = IA.roots_real_poly(IA.char_poly(MODELS['LinLoopPID']['A']))
        self.assertEqual(f'{r3[0].real:.5f}', '-0.01316')
        self.assertEqual((f'{r3[1].real:.4e}', f'{abs(r3[1].imag):.4e}'), ('-2.7149e-04', '6.1832e-04'))
        self.assertAlmostEqual(sum(z.real for z in r3), -0.0137, places=12)
        self.assertAlmostEqual(r3[0].real * abs(r3[1]) ** 2, -6e-9, delta=1e-20)
        for s in ('-0.013157', '-2.7149e-4 ± 6.1832e-4 j', '`-0.0137`', '`-6e-9`', '7.89 K', '6.792 K'):
            self.assertIn(s, P10 if s != '`-0.0137`' else P10.replace('（`tr(A)` と同じ）', ''))
        # the pole nearest the filter pole -1/Tf is not that near: the coupling to the room moves it by 32 %
        self.assertAlmostEqual(r3[0].real / -0.01, 1.3157, places=3)

    def test_the_coefficients_of_the_third_degree_equation_are_the_block_diagram_ones(self):
        p = IA.scan_params('LinLoopPID')
        g, b = p['G'] / p['C'], p['Qmax'] / p['C']
        a2 = g + 1 / p['Tf'] + b * (p['Kp'] + p['Kd'] / p['Tf'])
        a1 = (g + b * (p['Kp'] + p['Ki'] * p['Tf'])) / p['Tf']
        a0 = b * p['Ki'] / p['Tf']
        self.assertEqual([float(x) for x in (a2, a1, a0)], [0.0137, 7.6e-06, 6e-09])
        self.assertEqual([x for x in IA.char_poly(MODELS['LinLoopPID']['A'])], [1, a2, a1, a0])

    def test_the_step_response_is_the_matrix_exponential_and_the_partial_fractions_of_the_page_agree(self):
        for name, ss in MODELS.items():
            num, den = IA.transfer(ss)
            for t in (1000.0, 5000.0, 20000.0):
                y = IA.step_output(ss, t, GAIN.get(name, 1.0))
                self.assertAlmostEqual(y, IA.partial_fractions(num, den, t, GAIN.get(name, 1.0)), delta=1e-9, msg=(name, t))
        self.assertAlmostEqual(IA.step_output(MODELS['LinRoom1'], 20000.0, 0.5), 15 * (1 - math.exp(-2)), delta=1e-9)
        for r in csv_rows(DATA / 'response.csv'):
            self.assertAlmostEqual(float(r['last_value_tf_hand']), IA.step_output(MODELS[r['model']], 20000.0, GAIN.get(r['model'], 1.0)), delta=1e-8 * abs(float(r['last_value_tf_hand'])), msg=r['model'])
        self.assertAlmostEqual(IA.step_output(MODELS['LinRoom2'], 20000.0, 0.5), 6.792, places=3)
        self.assertAlmostEqual(0.5 * 1.2e-6 / 7.6e-8, 7.89, places=2)
        for kind, t_peak, peak in (('LinLoopPI', 3360.0, 1.292), ('LinLoopPID', 3940.0, 1.246)):
            best = max((IA.step_output(MODELS[kind], 20.0 * k), 20.0 * k) for k in range(1001))
            self.assertEqual(best[1], t_peak)
            self.assertAlmostEqual(best[0], peak, places=3)
        self.assertIn('最大 1.292 K（行き過ぎ 29%）', P10)

    def test_the_largest_errors_and_the_ratios_of_the_record_are_those_of_the_page(self):
        resp = csv_rows(DATA / 'response.csv')
        errs = [float(r['max_error_vs_tf_of_hand_matrices']) for r in resp]
        self.assertEqual((sci(min(errs), 1), sci(max(errs), 2)), ('7.9e-10', '2.84e-9'))
        self.assertIn('7.9e-10 K から 2.84e-9 K', P10)
        self.assertEqual(sci(max(float(r['max_error_vs_tf_of_omc_matrices']) for r in resp), 1), '2.7e-6')
        self.assertIn('2.7e-6 K', P10)

    def test_the_pole_tables_of_the_gain_sweeps(self):
        want = {('P', '0.05'): -2.5e-4, ('P', '0.2'): -7e-4, ('P', '0.5'): -1.6e-3, ('P', '1.0'): -3.1e-3}
        for (kind, kp), pole in want.items():
            z = IA.roots_real_poly(IA.char_poly(IA.loop(kind, {'Kp': kp})['A']))
            self.assertAlmostEqual(z[0].real, pole, delta=1e-15)
            self.assertAlmostEqual(-1 / pole, {'0.05': 4000, '0.2': 1428.6, '0.5': 625, '1.0': 322.6}[kp], delta=0.06)
            num, den = IA.transfer(IA.loop(kind, {'Kp': kp}))
            self.assertAlmostEqual(float(num[-1] / den[-1]), {'0.05': 0.6, '0.2': 0.857, '0.5': 0.9375, '1.0': 0.968}[kp], delta=5e-4)
            self.assertAlmostEqual(15 * (1 - float(num[-1] / den[-1])), {'0.2': 2.143, '0.5': 0.938, '1.0': 0.484}.get(kp, 15 * (1 - float(num[-1] / den[-1]))), delta=1e-3)
        pi = {kp: IA.roots_real_poly(IA.char_poly(IA.loop('PI', {'Kp': kp})['A'])) for kp in ('0.05', '0.2', '0.5', '1.0')}
        self.assertEqual(f'{pi["0.05"][0].real:.4g} {pi["0.05"][0].imag:.4g}', '-0.000125 -0.0007644')
        self.assertEqual(f'{pi["0.2"][0].real:.4g} {pi["0.2"][0].imag:.4g}', '-0.00035 -0.000691')
        self.assertEqual([f'{z.real:.5g}' for z in pi['0.5']], ['-0.001', '-0.0006'])
        self.assertEqual([f'{z.real:.5g}' for z in pi['1.0']], ['-0.0028926', '-0.00020743'])
        wn = math.sqrt(3e-3 * 2e-4)
        self.assertEqual(f'{wn:.4e}', '7.7460e-04')
        self.assertEqual(f'{(1e-4 + 3e-3 * 0.2) / (2 * wn):.3f}', '0.452')
        self.assertEqual((round(-1 / pi['0.5'][1].real), round(-1 / pi['1.0'][1].real)), (1667, 4821))
        for s in ('-1.25e-4 ± 7.644e-4 j', '-3.5e-4 ± 6.910e-4 j', '-2.8926e-3、-2.0743e-4', '`-6.0e-4`（時定数 1667 s）', '`-2.0743e-4`（4821 s）'):
            self.assertIn(s.replace('`', ''), P10.replace('`', ''))

    def test_the_eigenvalues_of_the_matrices_of_the_two_versions(self):
        hand2 = IA.roots_real_poly(IA.char_poly(MODELS['LinRoom2']['A']))
        a272 = [[-0.00052, 0.0004], [0.0001999999982299898, -0.0002999999973449848]]
        z272 = IA.roots_real_poly([1, -(a272[0][0] + a272[1][1]), a272[0][0] * a272[1][1] - a272[0][1] * a272[1][0]])
        self.assertEqual(sci(max(abs(a - b) for a, b in zip(z272, hand2)), 1), '2.0e-12')
        aloc = LIN['LinRoom2']['A']
        zloc = IA.roots_real_poly([1, -(aloc[0][0] + aloc[1][1]), aloc[0][0] * aloc[1][1] - aloc[0][1] * aloc[1][0]])
        self.assertEqual(sci(max(abs(a - b) for a, b in zip(zloc, hand2)), 1), '1.6e-12')
        pid = IA.roots_real_poly(IA.char_poly([[__import__('fractions').Fraction(x) for x in row] for row in LIN['LinLoopPID']['A']]))
        hand3 = IA.roots_real_poly(IA.char_poly(MODELS['LinLoopPID']['A']))
        self.assertEqual(sci(max(abs(a - b) for a, b in zip(pid, hand3)), 1), '3.4e-9')
        self.assertIn('1.6e-12 以内', P10)
        self.assertIn('2.0e-12 以内', P10)
        self.assertIn('3.4e-9', P10)

    def test_the_radiation_room_numbers(self):
        self.assertAlmostEqual(IA.rad_slope(300.0), -5.65e-5, delta=1e-12)
        self.assertAlmostEqual(IA.rad_slope(350.0), -8.825e-5, delta=1e-12)
        t_end = IA.rad_trajectory(350.0, [20000.0])[0]
        self.assertAlmostEqual(t_end, 313.3468, places=4)
        self.assertAlmostEqual(IA.rad_slope(350.0) / IA.rad_slope(t_end), 1.38, places=2)
        got = {(r['mods'], float(r['linearized_at'])): float(r['A_omc']) for r in csv_rows(DATA / 'rad.csv')}
        for (mods, at), a in got.items():
            t = {'T0=300': 300.0, 'T0=350': 350.0}[mods] if at == 0 else t_end
            self.assertAlmostEqual(a / IA.rad_slope(t) - 1, 0.0, delta=5e-7)
        # the record has the point of the linearization from omc: it is the exact T at stopTime
        for r in csv_rows(DATA / 'rad.csv'):
            if float(r['linearized_at']) == 20000.0:
                self.assertAlmostEqual(float(r['T_at_linearization_omc']), t_end, delta=2e-5)
        self.assertAlmostEqual(IA.rad_slope(320.0), -6.8036e-5, delta=1e-9)


class IndependentComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref, cls.coarse, cls.tol6 = IA.read_rows('ref'), IA.read_rows('coarse'), IA.read_rows('tol6')

    def test_the_record_is_the_runs_and_the_exact_solution_agrees_in_every_row(self):
        for key, res, err in (('ref', self.ref, 2.1404e-8), ('coarse', self.coarse, 2.1404e-8), ('tol6', self.tol6, 1.064e-4)):
            exact, legs = IA.thermo_exact(res['time'])
            worst = max(abs(a - b) for a, b in zip(res['T'], exact))
            self.assertAlmostEqual(worst, err, delta=1e-3 * err, msg=key)
        self.assertEqual([f'{leg[0]:.3f}' for leg in legs[1:]], ['3665.163', '6437.752', '8676.215', '11448.804', '13687.267', '16459.855', '18698.319'])
        self.assertEqual((len(self.ref['time']), len(self.coarse['time']), len(self.tol6['time'])), (232, 62, 232))

    def test_the_numbers_of_the_page(self):
        d = {at: IA.max_difference(self.ref, self.coarse, 'T', at=at) for at in ('ref', 'new', 'both')}
        self.assertEqual((sci(d['ref'][0]), d['ref'][1]), ('3.173e-2', 300.0))
        self.assertEqual((sci(d['new'][0]), round(d['new'][1], 6)), ('5.895e-4', 666.666667))
        self.assertEqual((sci(d['both'][0]), d['both'][1]), ('3.173e-2', 300.0))
        self.assertEqual((d['both'][2], d['both'][3]), (294, 0))
        self.assertEqual(IA.max_difference(self.ref, self.coarse, 'heater')[0], 1.0)
        self.assertEqual(IA.max_difference(self.ref, self.coarse, 'heater', tol=1e-6)[0], 0.0)
        self.assertEqual(sci(IA.max_difference(self.ref, self.tol6, 'T', tol=1e-6)[0]), '1.064e-4')
        for n in ('3.173e-2', '5.895e-4', '1.064e-4'):
            self.assertIn(n, P12)
        # the interpolation floor: the exact solution at the rows of the two results, compared in the same way
        ex = lambda res: {'time': res['time'], 'T': IA.thermo_exact(res['time'])[0]}      # noqa: E731
        self.assertEqual(sci(IA.max_difference(ex(self.ref), ex(self.coarse), 'T')[0]), '3.173e-2')
        # the nominal scale and the point scale
        self.assertEqual(sci(d['both'][0] / 10), '3.173e-3')
        self.assertEqual(sci(IA.max_difference(self.ref, self.tol6, 'T', tol=1e-6)[0] / 10), '1.064e-5')
        self.assertEqual(sci(d['both'][0] / 10), '3.173e-3')

    def test_what_the_sixteen_pairs_are(self):
        # in every result, 16 times have two rows each (7 switches x 2, the crossing at 1426.7 s, the end time); the rows of a switch are 4, in 2 pairs about 2e-10 s apart.
        # Between ref and coarse the only equal times are the 11 grid points (0, 2000, ..., 20000): no row of an event has the time of the other result.
        for res in (self.ref, self.coarse, self.tol6):
            pairs = [g for g in IA.groups_of(res['time'], 0.0) if g[1] > g[0]]
            self.assertEqual(len(pairs), 16)
            self.assertEqual({g[1] - g[0] + 1 for g in pairs}, {2})
            self.assertEqual(len([g for g in IA.groups_of(res['time'], 1e-6) if g[1] > g[0]]), 9 if res is not self.tol6 else 13)
        common = set(self.ref['time']) & set(self.coarse['time'])
        self.assertEqual(sorted(common), [2000.0 * k for k in range(11)])
        shifts = []
        for t_exact in (3665.162928508, 6437.751653007, 8676.214807887, 11448.803532386, 13687.266685431, 16459.855409930, 18698.318562206):
            a = [t for t in self.ref['time'] if abs(t - t_exact) < 1e-5]
            b = [t for t in self.coarse['time'] if abs(t - t_exact) < 1e-5]
            self.assertEqual((len(a), len(b)), (4, 4))
            shifts += [abs(x - y) for x, y in zip(a, b)]
            self.assertEqual(len(set(a)), 2)
            self.assertTrue(1e-11 < abs(a[2] - a[0]) < 5e-10, (a[2] - a[0]))
        self.assertTrue(min(shifts) > 0 and max(shifts) < 1e-9, (min(shifts), max(shifts)))

    def test_the_switching_times_of_tol6_and_the_time_tolerance_that_does_not_join_every_pair(self):
        ga = [self.ref['time'][i] for i, j in IA.groups_of(self.ref['time'], 1e-6) if self.ref['heater'][i] != self.ref['heater'][j]]
        gb = [self.tol6['time'][i] for i, j in IA.groups_of(self.tol6['time'], 1e-6) if self.tol6['heater'][i] != self.tol6['heater'][j]]
        self.assertEqual((len(ga), len(gb)), (7, 7))
        self.assertEqual(sci(max(abs(x - y) for x, y in zip(ga, gb)), 1), '6.0e-2')
        gc = [self.coarse['time'][i] for i, j in IA.groups_of(self.coarse['time'], 1e-6) if self.coarse['heater'][i] != self.coarse['heater'][j]]
        self.assertLess(max(abs(x - y) for x, y in zip(ga, gc)), 1e-9)
        # for tol6 the two pairs of a switch are 1.6e-6 s apart for 4 of the 7 switches: time_tol = 1e-6 does not join them (it still finds the 7 jumps)
        pairs = [g for g in IA.groups_of(self.tol6['time'], 1e-6) if g[1] > g[0]]
        self.assertEqual(len(pairs), 13)
        self.assertEqual(len([g for g in pairs if g[1] - g[0] + 1 == 2]), 10)
        self.assertEqual(len([g for g in IA.groups_of(self.tol6['time'], 2e-6) if g[1] > g[0]]), 9)

    def test_the_result_without_event_rows(self):
        keep = [i for i, t in enumerate(self.ref['time']) if abs(t / 100 - round(t / 100)) < 1e-9]
        grid = {c: [v[i] for i in keep] for c, v in self.ref.items()}
        self.assertEqual((len(grid['time']), grid['time'][-2:]), (202, [20000.0, 20000.0]))
        h = IA.max_difference(self.ref, grid, 'heater')
        self.assertEqual((f'{h[0]:.4f}', round(h[1])), ('0.9832', 18698))
        t = IA.max_difference(self.ref, grid, 'T')
        self.assertEqual((sci(t[0]), round(t[1])), ('6.230e-2', 11449))
        self.assertEqual(IA.switch_times(grid), [])

    def test_the_point_scale_at_100_s(self):
        best = (0.0, None)
        for k, t in enumerate(self.ref['time']):
            v = IA.value_at(self.coarse['time'], self.coarse['T'], 0.0, t, 'right')
            if self.ref['T'][k] != 0:
                rel = abs(self.ref['T'][k] - v) / abs(self.ref['T'][k])
                best = max(best, (rel, t))
        self.assertEqual((f'{100 * best[0]:.1f}', best[1]), ('6.7', 100.0))
        self.assertEqual(self.ref['T'][0], 0.0)

    def test_the_margins_are_the_constants_the_checks_use(self):
        # the page's three margins: the tolerance each check really uses over the largest error measured
        self.assertEqual(dd.SAFETY, 1000)
        tol = 1000 * IA.scan_experiment('LinRoom1')['tol']
        resp = [float(r['max_error_vs_tf_of_hand_matrices']) for r in csv_rows(DATA / 'response.csv')]
        self.assertEqual(round(tol / max(resp)), 35)
        runs = csv_rows(DATA / 'compare_runs.csv')
        self.assertEqual(f'{min(1000 * float(r["tolerance"]) / float(r["max_T_error_all_rows"]) for r in runs):.1f}', '4.7')
        rad = [float(r['max_T_error_all_rows']) for r in csv_rows(DATA / 'rad.csv')]
        self.assertEqual(round(dd.AL_RAD_TOL / max(rad), -1), 130)
        self.assertEqual(dd.AL_RAD_TOL, 1e-5)
        self.assertEqual(dd.tolerance_of('analysis', 'LinRoom1'), tol)
        ratios = [e / 1e-10 for e in resp]
        self.assertEqual((f'{min(ratios):.1f}', round(max(ratios))), ('7.9', 28))
        self.assertEqual((round(min(e / 1e-10 for e in rad)), round(max(e / 1e-10 for e in rad))), (250, 768))
        mine = [float(r['max_T_error_all_rows']) / float(r['tolerance']) for r in runs]
        self.assertEqual((round(min(mine)), round(max(mine))), (37, 214))
        # the number 1.064e-4 K against the tolerance 1e-3 of tol6 (SAFETY x 1e-6)
        self.assertLess(1.064e-4, 1000 * 1e-6)


def rnd_result(rng, n, t0, t1):
    ts = sorted(round(rng.uniform(t0, t1), 1) for _ in range(n))
    times, vals = [], []
    for t in ts:
        k = rng.choice([1, 1, 1, 2, 3])
        for m in range(k):
            times.append(t)
            vals.append(math.sin(t) + (0.3 * m if k > 1 else 0.0))
    return {'time': times, 'y': vals}


class CompareResultsAgainstTheOwnScan(unittest.TestCase):
    def test_three_hundred_random_pairs_give_the_same_value_the_same_count_and_the_same_outside(self):
        rng = random.Random(289)
        for _ in range(300):
            a = rnd_result(rng, rng.randint(2, 8), 0, 10)
            b = rnd_result(rng, rng.randint(2, 8), rng.choice([0, 0, 2]), rng.choice([10, 8]))
            for at in ('ref', 'new', 'both'):
                for same in ('sides', 'left', 'right'):
                    mine = IA.max_difference(a, b, 'y', at=at, same=same)
                    theirs = AL.compare_results(a, b, ['y'], at=at, same_time=same)
                    self.assertAlmostEqual(mine[0], theirs.diff['y'].max, delta=1e-12)
                    self.assertEqual((mine[2], mine[3]), (theirs.compared, theirs.outside))

    def test_a_nan_is_not_a_difference_of_zero(self):
        # S289: a NaN against a number gave a largest difference of 0.0 (`nan > best` is false), so a result with a NaN in it looked equal to the other
        ref = {'time': [0.0, 1.0, 2.0], 'y': [0.0, 1.0, float('nan')]}
        new = {'time': [0.0, 1.0, 2.0], 'y': [0.0, 1.0, 2.0]}
        self.assertEqual(AL.compare_results(ref, new, ['y']).diff['y'].max, math.inf)
        self.assertEqual(AL.compare_results(new, ref, ['y']).diff['y'].max, math.inf)
        self.assertEqual(AL.compare_results(ref, new, ['y'], scale=10.0).diff['y'].max, math.inf)
        self.assertEqual(AL.compare_results(ref, new, ['y'], scale='point').diff['y'].max, math.inf)
        self.assertEqual(AL.compare_results(ref, ref, ['y']).diff['y'].max, 0.0)               # the same NaN in both is no difference
        inf = {'time': [0.0, 1.0], 'y': [1.0, math.inf]}
        self.assertEqual(AL.compare_results(inf, inf, ['y']).diff['y'].max, 0.0)
        self.assertEqual(AL.compare_results(inf, {'time': [0.0, 1.0], 'y': [1.0, 5.0]}, ['y']).diff['y'].max, math.inf)

    def test_a_column_of_another_length_than_the_time_is_a_clear_error(self):
        # S289: it was an IndexError (list index out of range) for the result being walked, and a silent cut for the other one
        short = {'time': [0.0, 1.0, 2.0], 'y': [0.0, 1.0]}
        full = {'time': [0.0, 1.0, 2.0], 'y': [0.0, 1.0, 2.0]}
        for a, b in ((short, full), (full, short)):
            for at in ('ref', 'new', 'both'):
                with self.assertRaises(ValueError) as cm:
                    AL.compare_results(a, b, ['y'], at=at)
                self.assertIn('y', str(cm.exception))

    def test_the_other_edges_are_as_the_page_and_the_docstring_say(self):
        full = {'time': [0.0, 1.0, 2.0], 'y': [0.0, 1.0, 2.0]}
        with self.assertRaises(ValueError):
            AL.compare_results({'time': [], 'y': []}, full, ['y'])
        with self.assertRaises(ValueError):
            AL.compare_results(full, {'time': [], 'y': []}, ['y'], at='ref')
        with self.assertRaises(KeyError) as cm:
            AL.compare_results(full, {'time': [0.0, 1.0]}, ['y'])
        self.assertIn('time', str(cm.exception))
        with self.assertRaises(ValueError):
            AL.compare_results({'time': [0.0, 2.0, 1.0], 'y': [0.0, 1.0, 2.0]}, full, ['y'])
        # no overlap in time: nothing is measured, nothing is hidden: `compared` is 0 and `outside` counts every row (the largest difference of 0.0 alone would pass a check)
        far = {'time': [5.0, 6.0], 'y': [0.0, 1.0]}
        c = AL.compare_results(full, far, ['y'])
        self.assertEqual((c.diff['y'].max, c.compared, c.outside), (0.0, 0, 5))
        # three rows of one time: the first is the left value, the others the right value of the other result
        ref = {'time': [0.0, 1.0, 1.0, 1.0, 2.0], 'y': [0.0, 1.0, 5.0, 2.0, 3.0]}
        new = {'time': [0.0, 1.0, 1.0, 2.0], 'y': [0.0, 1.0, 2.0, 3.0]}
        self.assertEqual(AL.compare_results(ref, new, ['y']).diff['y'].max, 3.0)
        self.assertEqual(IA.max_difference(ref, new, 'y')[0], 3.0)
        # one row only: it is a node, not a curve
        one = AL.compare_results({'time': [0.0], 'y': [1.0]}, {'time': [0.0, 1.0], 'y': [1.5, 2.0]}, ['y'])
        self.assertEqual((one.diff['y'].max, one.compared, one.outside), (0.5, 2, 1))
        # the rows within time_tol are counted from the FIRST row of the group (not chained): 0, 0.6e-6 are one group, 1.2e-6 starts the next
        self.assertEqual(AL._groups([0.0, 0.6e-6, 1.2e-6, 5.0], 1e-6), [0, 0, 1, 2])
        self.assertEqual([len(g) for g in [IA.groups_of([0.0, 0.6e-6, 1.2e-6, 5.0], 1e-6)]], [3])


# ---- 手元の omc の実験の記録（omc_probes.py が書いた JSON。omc は動かさない） --------------------------------------------------

LINP = json.loads((AUDIT / 'omc_probes_lin.json').read_text(encoding='utf-8'))
CMPP = json.loads((AUDIT / 'omc_probes_cmp.json').read_text(encoding='utf-8'))
CMP2P = json.loads((AUDIT / 'omc_probes_cmp2.json').read_text(encoding='utf-8'))


def a_matrix(text):
    body = text.split('parameter Real A[n, n] =')[1].split('];')[0]
    return [[float(x) for x in row.split(',')] for row in body.strip().lstrip('[').split(';')]


def state_names(text):
    return [m.group(1) for m in re.finditer(r"Real 'x_(.*?)' = x\[\d+\];", text)]


def x0_of(text):
    return [float(v) for v in re.search(r'parameter Real x0\[n\] = \{([^}]*)\};', text).group(1).split(',')]


class OmcProbeRecords(unittest.TestCase):
    """手元の omc 1.28.0-dev.beta.2 の実験。1.27.2 では動かしていない（ページもそう書く）。"""

    def test_the_records_are_of_the_local_omc_and_succeeded(self):
        for rec in (LINP, CMPP, CMP2P):
            self.assertEqual(rec['omc_returncode'], 0)
            self.assertEqual(rec['stderr'], '')
        self.assertTrue(LINP['omc'].startswith('v1.28.0-dev.beta.2'))
        for case in LINP['cases'].values():
            self.assertTrue(case['file'] and 'parameter Real A[n, n]' in case['file'])
            self.assertNotIn('/home/', json.dumps(case))

    def test_the_states_are_in_the_order_of_the_names_not_of_the_declaration(self):
        c = LINP['cases']
        self.assertEqual(state_names(c['names_ab']['file']), ['xa', 'xb'])           # declared (xb, xa)
        self.assertEqual(state_names(c['names_case']['file']), ['A', 'B', 'a', 'b'])  # declared (b, A, a, B): the capitals come first
        self.assertEqual(state_names(c['names_idx']['file']), [f'x[{i}]' for i in range(1, 12)])

    def test_without_stopTime_it_linearizes_at_the_experiment_StopTime(self):
        c = LINP['cases']
        self.assertIn('stopTime = 2e4', c['time_default']['stdout'])
        self.assertIn('stopTime = 5000.0', c['time_5000']['stdout'])
        self.assertIn('Linearization will be performed at point of time: 20000.000000', c['time_default']['stdout'])
        self.assertIn('Linearization will be performed at point of time: 5000.000000', c['time_5000']['stdout'])
        self.assertIn('Linearization will be performed at point of time: 0.000000', c['noflag']['stdout'])
        for key, t_end in (('time_default', 20000.0), ('time_5000', 5000.0)):
            self.assertAlmostEqual(x0_of(c[key]['file'])[0], IA.rad_trajectory(300.0, [t_end])[0], delta=1e-6)
        self.assertNotAlmostEqual(x0_of(c['time_default']['file'])[0], 300.0, places=1)   # the guide's default 1.0 s would give 300.0

    def test_the_default_linearization_writes_the_file_without_the_dump_flag(self):
        # the guide (1.27) says the default of --linearizationDumpLanguage is none; the local 1.28.0-dev wrote the file anyway and listed the options
        out = LINP['cases']['noflag']['stdout']
        self.assertIn('Linear model is created at <TMP>/noflag/linearized_model.mo', out)
        self.assertIn('The options are: --linearizationDumpLanguage=none, modelica, matlab, julia, python.', out)

    def test_the_shapes_of_a_model_without_input_or_without_output_or_with_neither(self):
        c = {k: v['file'] for k, v in LINP['cases'].items()}
        self.assertIn('parameter Integer m = 1', c['io_in_only'])
        self.assertIn('parameter Integer p = 0', c['io_in_only'])
        self.assertIn('parameter Real C[p, n] = zeros(p, n);', c['io_in_only'])
        self.assertIn('parameter Real D[p, m] = zeros(p, m);', c['io_in_only'])
        self.assertIn('parameter Integer m = 0', c['io_out_only'])
        self.assertIn('parameter Integer p = 1', c['io_out_only'])
        self.assertIn('parameter Real B[n, m] = zeros(n, m);', c['io_out_only'])
        self.assertIn('parameter Real u0[m] = zeros(0);', c['io_out_only'])
        for key in ('io_in_only', 'io_out_only', 'io_noio'):
            self.assertNotIn('Warning', LINP['cases'][key]['stdout'])
        self.assertIn('parameter Integer m = 0', c['io_noio'])
        self.assertIn('parameter Integer p = 0', c['io_noio'])

    def test_the_error_of_the_default_linearization_depends_on_the_step_of_the_numerical_derivative(self):
        want = IA.loop('PID')['A']
        small = float(want[0][1])
        self.assertEqual(small, 6e-7)
        rel = {k: abs(a_matrix(LINP['cases'][k]['file'])[0][1] / small - 1) for k in LINP['cases'] if k.startswith('delta_')}
        self.assertEqual({k: sci(v, 1) for k, v in rel.items()},
                         {'delta_default': '9.2e-6', 'delta_1e-3': '1.1e-9', 'delta_1e-5': '4.0e-9', 'delta_1e-8': '4.2e-6', 'delta_1e-10': '4.7e-3', 'delta_1e-12': '2.8e-1'})
        # the default step written out gives the same matrix to the last digit (the guide: sqrt(DBL_EPSILON * 2e1))
        explicit = CMPP['delta_explicit']
        self.assertAlmostEqual(explicit['value'], math.sqrt(sys.float_info.epsilon * 20), delta=0)
        self.assertEqual(a_matrix(explicit['file']), a_matrix(LINP['cases']['delta_default']['file']))
        # the record of the page is that default
        self.assertEqual(a_matrix(LINP['cases']['delta_default']['file'])[0][1], LIN['LinLoopPID']['A'][0][1])
        # the largest absolute difference of any element of the default LinLoopPID against the hand matrix: 3.1e-10 (the -1 elements), the 6e-7 one is 5.5e-12
        got = a_matrix(LINP['cases']['delta_default']['file'])
        self.assertEqual(sci(abs(got[0][1] - 6e-7), 1), '5.5e-12')
        self.assertEqual(sci(max(abs(float(w) - g) for rw, rg in zip(want, got) for w, g in zip(rw, rg) if float(w) != 0), 1), '3.1e-10')

    def test_the_reference_csv_of_the_probe_is_the_record_of_the_page(self):
        r = IA.read_rows('ref')
        self.assertEqual((CMPP['refcsv']['rows'], CMPP['refcsv']['time'], CMPP['refcsv']['T'], CMPP['refcsv']['heater']), (232, r['time'], r['T'], r['heater']))

    def test_diffSimulationResults_calls_the_two_results_equal_where_compare_results_reads_3e_2_K(self):
        for key in ('diff_default', 'diffvar_default', 'diffheat_default', 'diff_loose', 'diffvar_loose', 'diffheat_loose', 'same'):
            self.assertTrue(CMPP['stages'][key].startswith('(true, {})'), key)
        c = {k: v['stdout'] for k, v in CMP2P['cases'].items()}
        for key in ('coarse_rel1e-4', 'coarse_rel1e-5', 'coarse_rel1e-6', 'coarse_rel1e-6_mm1e-6', 'tol6_default', 'tol4_default'):
            self.assertTrue(c[key].startswith('(true, {})'), key)
        for key in ('tol4_range1e-6', 'tol4_range1e-6_rel1e-6'):
            self.assertTrue(c[key].startswith('(false, {'), key)
            self.assertEqual(sorted(re.findall(r'"([^"]+)"', c[key].split('\n')[0])), ['T', 'der(T)', 'onTime'])
        # the same two results, read by compare_results: 3.173e-2 K (the page)
        ref, coarse = IA.read_rows('ref'), IA.read_rows('coarse')
        self.assertEqual(sci(IA.max_difference(ref, coarse, 'T')[0]), '3.173e-2')


# ---- CI の 1.27.2 の写し・台帳 ----------------------------------------------------------------------------------------------

class NewRunCopy(unittest.TestCase):
    def test_the_new_copy_is_the_old_one_plus_the_rows_lines(self):
        old = csv_rows(CI / 'diag_run52532929014.csv')
        new = csv_rows(CI / f'diag_run{NEW_RUN}.csv')
        rows = [r for r in new if r['text'].startswith('rows:')]
        self.assertEqual((len(old), len(new), len(rows)), (107, 115, 8))
        self.assertEqual([(r['model'], r['text']) for r in new if not r['text'].startswith('rows:')], [(r['model'], r['text']) for r in old])
        self.assertEqual({r['text'] for r in rows}, {'rows: 102, last time: 20000.0'})
        self.assertEqual([r['model'] for r in rows], ['LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID', 'LinRad(T0=300)', 'LinRad(T0=350)', 'LinNoIO'])
        for model in {r['model'] for r in new}:
            self.assertEqual([int(r['line']) for r in new if r['model'] == model], list(range(1, 1 + len([r for r in new if r['model'] == model]))))
        self.assertTrue(all('/home/' not in r['text'] for r in new))

    def test_the_rows_are_the_rows_of_the_local_record_for_the_five_models(self):
        got = {r['model']: int(r['rows']) for r in csv_rows(DATA / 'response.csv')}
        self.assertEqual(got, {m: 102 for m in ('LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID')})

    def test_the_ledger_has_the_run_and_its_openmodelica_job(self):
        runs = {r['run']: r for r in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        r = runs[NEW_RUN]
        self.assertEqual((r['branch'], r['sha'], r['conclusion'], r['jobs'], r['jobs_not_success'], r['created_at']), ('main', '2116fd2', 'success', '15', '', '2026-12-29T16:51:41Z'))
        jobs = [j for j in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if j['run'] == NEW_RUN]
        self.assertEqual(len(jobs), 15)
        self.assertEqual({j['conclusion'] for j in jobs}, {'success'})
        self.assertEqual([j['job_id'] for j in jobs if j['job'] == 'openmodelica'], ['162653040360'])

    def test_the_provenance_has_the_section_of_the_run(self):
        prov = (CI / 'provenance.md').read_text(encoding='utf-8')
        sec = prov.split('## run 52568212029')[1]
        for s in ('162653040360', '2116fd2', 'rows: 102, last time: 20000.0', 'diag_run52568212029.csv', '【未確認】'):
            self.assertIn(s, sec)


class PagesAfterTheAudit(unittest.TestCase):
    def test_the_lengths_are_within_the_limits_of_the_brief(self):
        self.assertLessEqual(S.prose_chars(P6), 4000)
        self.assertLessEqual(S.prose_chars(P10), 4000)
        self.assertLessEqual(S.prose_chars(P12), 3900)

    def test_ompython_is_no_longer_claimed(self):
        # the guide page [1252] is the OMMatlab page: it does not contain the word OMPython
        for page in (P6, P10):
            self.assertNotIn('OMPython', prose(page))
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        self.assertNotIn('OMPython・OMMatlab の節', refs)
        self.assertNotIn('OMPython・OMMatlab の節', P10 + P6)
        ledger = json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))
        item = [x for x in ledger['sources'] if x['id'] == 1252][0]
        self.assertNotIn('OMPython・OMMatlab', item['title'])

    def test_l16_states_what_the_probes_and_the_new_run_show(self):
        body = prose(P6)
        for s in ('8 回の実行とも 102 行でした', '`-deltaXLinearize`', '大文字が小文字の前で、配列は添字の数の順でした',
                  '渡さないと experiment の StopTime で、手引きの既定 1.0 ではありません',
                  '表の 5 モデルで手計算と相対 1.9e-9 から 9.25e-6 ずれました', '絶対差は 5.5e-12', '刻みを 1e-3 にすると',
                  '既定の値を明示しても同じ行列でした', '4.7e-3', '手元は旗なしでも書きました。1.27.2 は未確認'):
            self.assertIn(s, body)
        self.assertNotIn('1e-5 程度', body)
        self.assertIn(f'run {NEW_RUN}', P6)
        self.assertIn(f'data/language-ci-1272/diag_run{NEW_RUN}.csv', P6)
        self.assertIn('[1340]', P6)
        self.assertIn('Simulation Runtime Flags', P6)
        self.assertNotIn('結果の行数（次の run から', P6)

    def test_l210_filter_root_is_left_of_the_filter_pole(self):
        z = IA.roots_real_poly(IA.char_poly(MODELS['LinLoopPID']['A']))[0].real
        self.assertLess(z, -0.01)
        self.assertEqual(f'{z:.4f}', '-0.0132')
        self.assertIn('-1/Tf = -0.01` より左（`-0.0132`）にあります', P10)
        self.assertNotIn('に近い値です', P10)

    def test_l212_sixteen_pairs_and_the_typo(self):
        self.assertIn('結果それぞれの中で時刻がちょうど等しい行の組は 16 組だけ', P12)
        self.assertIn('5e-10 s 以内でずらして', P12)
        self.assertIn('8 と 600 になりました', P12)
        self.assertNotIn('600になりました', P12)
        self.assertIn('omc_probes_cmp.json', P12)
        self.assertIn('(true, {})', P12)

    def test_the_new_source_is_in_the_list_and_the_ledger_and_the_count_table_agrees(self):
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        self.assertRegex(refs, r'(?m)^\[1340\] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html — .*〔一部、2026-12-30〕$')
        ledger = json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))
        item = [x for x in ledger['sources'] if x['id'] == 1340][0]
        self.assertEqual((item['read_level'], item['checked_on']), ('partial', '2026-12-30'))
        self.assertIn('-deltaXLinearize', item['evidence'])


if __name__ == '__main__':
    unittest.main()
