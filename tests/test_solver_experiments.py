"""ソルバー掘り下げ資料の実験（S123）: X01 次数、X02 Butcher 表の検算、X04 剛性。標準ライブラリだけ。

コード: src/Python/solvers/{rk,experiments}.py。ページの数値とコードの出力の一致は fig_solvers.py の CLAIMS（build_figures.py --check と
tests/test_book_figures.py が見る）で、ここでは実験そのものの性質と、その一致をもう一度 1 本で確かめる。
"""
import math
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/solvers', 'src/Python/figures', 'scripts'):
    sys.path.insert(0, str(ROOT / sub))

import build_figures as bf  # noqa: E402
import experiments as ex  # noqa: E402
import fig_solvers  # noqa: E402
import rk  # noqa: E402


class ButcherTables(unittest.TestCase):
    """X02: 係数の検算（L2-2 の準備）。分数で厳密に比べる。"""

    def test_tree_counts_are_the_known_numbers(self):
        self.assertEqual([len(rk.trees(n)) for n in range(1, 7)], [1, 1, 2, 4, 9, 20])

    def test_row_sums_equal_c_and_weights_sum_to_one(self):
        for t in rk.TABLES:
            self.assertEqual(rk.row_sum_errors(t), [0] * t.stages, t.name)
            self.assertEqual(sum(t.b), 1, t.name)
        d = rk.DOPRI5
        self.assertEqual(sum(d.b_hat), 1)

    def test_orders_from_all_tree_conditions(self):
        self.assertEqual({t.name: rk.order_of(t, max_order=6) for t in rk.TABLES},
                         {'Euler': 1, 'Heun': 2, 'RK4': 4, 'Dormand-Prince 5(4)': 5})
        self.assertEqual(rk.order_of(rk.DOPRI5, rk.DOPRI5.b_hat, 6), 4)

    def test_dormand_prince_is_fsal_and_its_5th_order_weights_pass_the_quadrature_conditions(self):
        d = rk.DOPRI5
        self.assertEqual(d.a[-1], d.b)
        self.assertEqual(d.stages, 7)
        self.assertEqual(rk.quadrature_residuals(d), [0] * 5)
        self.assertEqual(rk.quadrature_residuals(d, d.b_hat)[:4], [0] * 4)
        self.assertEqual(rk.quadrature_residuals(d, d.b_hat)[4], F(-71, 270000))   # 4 次の組なので k = 4 は満たさない

    def test_a_wrong_coefficient_is_caught(self):
        d = rk.DOPRI5
        a = [list(r) for r in d.a]
        a[3][2] += F(1, 1000)
        broken = rk.Table('broken', d.c, a, d.b, d.b_hat)
        self.assertNotEqual(rk.row_sum_errors(broken)[3], 0)
        self.assertLess(rk.order_of(broken, max_order=6), 5)
        b = list(d.b)
        b[0] += F(1, 1000)
        self.assertLess(rk.order_of(rk.Table('broken', d.c, d.a, b), max_order=6), 5)

    def test_check_table_summary(self):
        c = ex.check_table(rk.DOPRI5)
        self.assertEqual((c['stages'], c['order'], c['order_conditions'], c['fsal'], c['first_failing_order'], c['order_b_hat']), (7, 5, 17, True, 6, 4))
        self.assertEqual(ex.check_table(rk.RK4)['order_conditions'], 8)

    def test_fixed_step_stepper_reproduces_the_hand_formulas(self):
        f = lambda t, y: 1.0 - y
        self.assertAlmostEqual(rk.step(rk.EULER, f, 0.0, 0.0, 0.1), 0.1, places=15)
        self.assertAlmostEqual(rk.step(rk.HEUN, f, 0.0, 0.0, 0.1), 0.1 * (1.0 + 0.9) / 2, places=15)
        with self.assertRaises(ValueError):
            rk.integrate(rk.EULER, f, 0.0, 1.0, 0.3)


class OrderExperiment(unittest.TestCase):
    """X01: 刻みの半減で測った次数。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = ex.order_table()

    def test_observed_orders_approach_1_2_4(self):
        row = [r for r in self.rows if r[0] == 0.0078125][0]
        for name, p in (('Euler', 1), ('Heun', 2), ('RK4', 4)):
            self.assertAlmostEqual(row[3][name], p, delta=0.02, msg=name)

    def test_errors_are_positive_and_fall_with_the_step_until_round_off(self):
        for name in ('Euler', 'Heun'):
            errs = [r[2][name] for r in self.rows]
            self.assertTrue(all(a > b > 0 for a, b in zip(errs, errs[1:])), name)
        rk4 = [r[2]['RK4'] for r in self.rows]
        self.assertTrue(all(a > b for a, b in zip(rk4[:8], rk4[1:9])))

    def test_rk4_stops_improving_near_round_off(self):
        last = self.rows[-1]
        self.assertLess(last[3]['RK4'], 3.0)                       # the observed order breaks down
        self.assertGreater(last[2]['RK4'], 1e-16)
        self.assertLess(last[2]['RK4'], 1e-13)
        self.assertGreater(last[2]['RK4'], sys.float_info.epsilon)

    def test_higher_order_needs_fewer_evaluations_for_the_same_error(self):
        work = {m.name: ex.evaluations_for(m)[1] for m in ex.METHODS}
        self.assertEqual(work, {'Euler': 1280, 'Heun': 160, 'RK4': 40})


class StiffnessExperiment(unittest.TestCase):
    """X04: 陽 Euler の安定の限界 2/1000 と、後退 Euler。"""

    def test_limit_is_two_over_lambda(self):
        self.assertEqual(ex.stable_limit(1000.0), 0.002)
        scan = {dt: mag for dt, _, mag in ex.scan_limit((0.0019, 0.00199, 0.002, 0.00201, 0.0021))}
        self.assertLess(scan[0.0019], 1e-3)
        self.assertLess(scan[0.00199], 1.0)
        self.assertAlmostEqual(scan[0.002], 1.0, places=12)
        self.assertGreater(scan[0.00201], 1.0)
        self.assertGreater(scan[0.0021], 1e3)

    def test_amplification_factors(self):
        exact, explicit, implicit = ex.amplification(-10.0)
        self.assertAlmostEqual(explicit, -9.0)
        self.assertGreater(implicit, 0.0)
        self.assertLess(implicit, 1.0)
        for k in range(1, 400):
            z = -0.1 * k
            self.assertTrue(0.0 < ex.amplification(z)[2] < 1.0)
            self.assertEqual(abs(1.0 + z) < 1.0, -2.0 < z < 0.0, z)

    def test_the_two_storages_have_eigenvalues_minus_one_and_minus_thousand(self):
        a = -ex.DIAGONAL
        trace, det = 2 * a, a * a - ex.COUPLING ** 2
        self.assertAlmostEqual(trace, -1001.0)
        self.assertAlmostEqual(det, 1000.0)
        x1, x2 = ex.two_mode_exact(0.0)
        self.assertEqual((x1, x2), (0.5 + 0.5, 0.0))
        x1, x2 = ex.two_mode_exact(1.0)
        self.assertAlmostEqual(x1 + x2, math.exp(-1.0))

    def test_explicit_euler_diverges_above_the_limit_and_implicit_never_does(self):
        for dt in (0.02, 0.01, 0.005, 0.0025):
            self.assertIsNotNone(ex.two_mode_run(dt, 'explicit')[0], dt)
        for dt in (0.02, 0.0025, 0.002, 0.0016):
            diverged, error = ex.two_mode_run(dt, 'implicit')
            self.assertIsNone(diverged, dt)
            self.assertLess(error, 0.01)
        diverged, error = ex.two_mode_run(0.0016, 'explicit')
        self.assertIsNone(diverged)
        self.assertLess(error, 1e-3)
        self.assertGreater(ex.two_mode_run(0.002, 'explicit')[1], 0.4)      # the fast part does not decay at the limit

    def test_implicit_error_is_first_order(self):
        a, b = ex.two_mode_run(0.02, 'implicit')[1], ex.two_mode_run(0.01, 'implicit')[1]
        self.assertAlmostEqual(a / b, 2.0, delta=0.05)

    def test_newton_on_the_cubic_converges_in_a_few_iterations(self):
        rows = ex.newton_implicit_euler(0.5, 10)
        self.assertEqual([n for _, _, n in rows], [5, 5, 5, 5, 4, 4, 4, 4, 4, 4])
        x = rows[-1][1]
        self.assertGreater(x, ex.cubic_exact(5.0))                          # implicit Euler lies above, explicit below
        self.assertLess(ex.explicit_euler_cubic(0.5, 10), ex.cubic_exact(5.0))
        # the converged value solves the last step equation
        previous = rows[-2][1]
        self.assertAlmostEqual(x + 0.5 * x ** 3, previous, places=11)


class PagesMatchTheOutput(unittest.TestCase):
    def test_numbers_in_the_pages_are_the_output_of_the_experiments(self):
        module = bf.load_module(ROOT / 'src/Python/figures/fig_solvers.py')
        self.assertEqual(bf.contract_errors(module), [])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            values = bf.build_module(module, out)
            self.assertEqual(bf.claim_errors(module, values), [])
            for name in ('order_slopes.csv', 'order_slopes.svg', 'amplification.svg', 'stiff_factors.svg', 'two_mode.csv', 'butcher_checks.csv'):
                self.assertEqual((out / name).read_bytes(), (ROOT / 'data/solvers' / name).read_bytes(), name)
        self.assertEqual(len(module.CLAIMS(values)), len(set(module.CLAIMS(values))))

    def test_a_changed_number_in_a_page_is_reported(self):
        module = bf.load_module(ROOT / 'src/Python/figures/fig_solvers.py')
        with tempfile.TemporaryDirectory() as tmp:
            values = bf.build_module(module, Path(tmp))
        claims = module.CLAIMS(values)
        text = (ROOT / 'book/deep-dive/solvers/l1-4-order-accuracy.md').read_text(encoding='utf-8')
        self.assertEqual(bf.missing_claims(claims, text + '\n'.join(
            (ROOT / 'book/deep-dive/solvers' / n).read_text(encoding='utf-8') for n in ('l1-3-explicit-implicit.md', 'l1-5-stiffness.md'))), [])
        broken = text.replace('| 0.25 | 20 | 0.0515 |', '| 0.25 | 20 | 0.0516 |')
        self.assertNotEqual(broken, text)
        self.assertTrue(bf.missing_claims([fig_solvers.order_row(values, '0.25')], broken))


if __name__ == '__main__':
    unittest.main()
