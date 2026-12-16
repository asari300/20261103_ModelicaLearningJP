"""最適化の掘り下げ資料 L2-1（最小二乗）と L2-2（KKT・SQP・内点法）の実験（S138）。標準ライブラリだけ、通信しない。

対象: src/Python/optimization/{lsq,kkt}.py と src/Python/figures/fig_optimization_l2.py。
ページの数字は build() の出力と同じ文字列が 2 ページに入っていること（CLAIMS）で見る。build は約 7 秒で、クラスごとに 1 回だけ。
"""
import csv
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'scripts'))

import kkt  # noqa: E402
import lsq  # noqa: E402


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


class SolversOnKnownProblems(unittest.TestCase):
    A = [[1.0, 0.0], [1.0, 1.0], [1.0, 2.0], [1.0, 3.0]]
    B = [1.0, 3.0, 5.0, 7.0]          # exactly y = 1 + 2 t, so every method must return (1, 2)

    def test_the_three_methods_agree_with_an_exact_line(self):
        for fn in (lsq.normal_equations, lambda a, b: lsq.householder_qr(a, b)[0], lsq.svd_solve):
            x = fn(self.A, self.B)
            self.assertAlmostEqual(x[0], 1.0, places=12)
            self.assertAlmostEqual(x[1], 2.0, places=12)

    def test_the_reference_is_exact_for_the_same_line(self):
        ref = lsq.reference(self.A, self.B)
        self.assertLess(lsq.relative_error([1.0, 2.0], ref), 1e-60)

    def test_singular_values_of_a_known_matrix_and_the_square_of_the_condition_number(self):
        s, _, _ = lsq.jacobi_svd([[3.0, 0.0], [0.0, 4.0], [0.0, 0.0]])
        self.assertAlmostEqual(s[0], 4.0, places=12)
        self.assertAlmostEqual(s[1], 3.0, places=12)
        a = [[1.0, 2.0], [3.0, 5.0], [7.0, 11.0], [13.0, 17.0]]
        ata = [[sum(r[p] * r[q] for r in a) for q in range(2)] for p in range(2)]
        self.assertAlmostEqual(lsq.condition(ata) / lsq.condition(a) ** 2, 1.0, places=9)

    def test_svd_reconstructs_the_matrix(self):
        a = [[1.0, 2.0, 0.5], [3.0, 5.0, 1.0], [7.0, 11.0, -2.0], [13.0, 17.0, 4.0]]
        s, u, v = lsq.jacobi_svd(a)
        for i in range(4):
            for j in range(3):
                self.assertAlmostEqual(sum(s[k] * u[k][i] * v[k][j] for k in range(3)), a[i][j], places=10)

    def test_tikhonov_shrinks_the_solution_and_tends_to_least_squares(self):
        a = [lsq.sg.row(u, 3) for u in lsq.sg.samples()[0]]
        y = lsq.sg.samples()[1]
        norms = [math.sqrt(sum(c * c for c in lsq.tikhonov(a, y, lam))) for lam in (1e-4, 1e-2, 1.0)]
        self.assertTrue(norms[0] > norms[1] > norms[2])
        qr = lsq.householder_qr(a, y)[0]
        near = lsq.tikhonov(a, y, 1e-12)
        self.assertLess(max(abs(p - q) for p, q in zip(near, qr)) / max(abs(q) for q in qr), 1e-6)


class TheThreeExperiments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.window = lsq.window_study()
        cls.rank = lsq.rank_study()

    def test_condition_numbers_equal_the_table_of_l1_3(self):
        l13 = {int(r['window_s']): float(r['condition_number']) for r in read_csv(ROOT / 'data/optimization/window.csv')}
        for r in self.window:
            self.assertAlmostEqual(r['cond'], l13[r['window']], places=2)

    def test_normal_equations_are_enough_for_l1_3(self):
        self.assertLess(max(r['normal_vs_qr'] for r in self.window), 1e-12)

    def test_the_weak_direction_of_the_short_window_is_ln_g(self):
        self.assertGreater(self.window[0]['weak_g'], 0.99)

    def test_polynomial_error_of_the_normal_equations_grows_with_the_condition_number(self):
        rows = [r for r in lsq.polynomial_study() if r['design'] == 'grid100']
        conds = [r['cond'] for r in rows]
        self.assertTrue(all(b > a for a, b in zip(conds, conds[1:])))
        self.assertGreater(rows[-1]['normal'], 1e-4)          # a few digits are left at degree 9
        self.assertLess(rows[-1]['qr'], 1e-8)
        self.assertGreater(rows[-1]['normal'] / rows[-1]['qr'], 1e5)
        self.assertLess(rows[3]['normal'], 1e-9)

    def test_the_common_scaling_of_q_g_c_is_the_null_direction(self):
        s, null = self.rank['s'], self.rank['null']
        self.assertLess(s[2] / s[0], 1e-13)
        for v in null:
            self.assertAlmostEqual(v, 1.0 / math.sqrt(3.0), places=9)

    def test_tikhonov_does_not_move_along_the_null_direction(self):
        for r in self.rank['rows']:
            if r['method'] == 'tikhonov':
                self.assertLess(abs(r['null']), 1e-7)


class KktOnTheTwoVariableProblem(unittest.TestCase):
    def test_the_reference_satisfies_the_kkt_conditions(self):
        x, lam, _ = kkt.reference()
        self.assertGreater(lam, 0.0)
        self.assertAlmostEqual(kkt.g(x), 0.0, places=12)          # active, so complementary
        self.assertLess(kkt.kkt_residual(x, lam), 1e-12)
        self.assertAlmostEqual(lam, 1.4533, places=4)

    def test_the_multiplier_is_minus_the_derivative_of_the_optimal_value(self):
        _, lam, _ = kkt.reference()
        self.assertAlmostEqual(kkt.sensitivity(1e-3), -lam, places=5)
        self.assertLess(abs(kkt.sensitivity(1e-3) + lam), abs(kkt.sensitivity(1e-2) + lam) / 50.0)

    def test_the_unconstrained_minimum_is_infeasible(self):
        self.assertGreater(kkt.g([2.0, 1.0]), 0.0)

    def test_sqp_converges_quadratically(self):
        rows = kkt.sqp()
        res = [r['kkt'] for r in rows]
        self.assertLess(res[5], 1e-12)
        self.assertTrue(all(b < a for a, b in zip(res[:5], res[1:6])))
        self.assertLess(res[4], res[3] ** 1.5)                    # faster than linear

    def test_barrier_gap_is_about_mu_for_one_constraint_and_stays_feasible(self):
        for r in kkt.barrier_path((1e-3, 1e-4, 1e-5)):
            self.assertLess(r['g'], 0.0)
            self.assertAlmostEqual(r['gap'] / r['mu'], 1.0, delta=0.02)
            self.assertAlmostEqual(r['lam_est'], kkt.reference()[1], delta=0.01)

    def test_penalty_condition_number_grows_like_mu_and_the_violation_shrinks_like_one_over_mu(self):
        rows = kkt.penalty_path((100.0, 1000.0, 10000.0))
        self.assertGreater(rows[2]['cond'] / rows[1]['cond'], 8.0)
        self.assertGreater(rows[1]['violation'] / rows[2]['violation'], 8.0)
        self.assertTrue(all(r['violation'] > 0.0 for r in rows))

    def test_augmented_lagrangian_converges_with_mu_fixed(self):
        rows = kkt.augmented_lagrangian()
        self.assertTrue(all(b['violation'] < a['violation'] for a, b in zip(rows, rows[1:])))
        self.assertAlmostEqual(rows[-1]['lam'], kkt.reference()[1], places=5)


class KktOnTheRoomOfL34(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room = kkt.Room()
        cls.q, cls.rows, cls.total = kkt.room_barrier(cls.room, 6.0, (1.0, 0.1, 0.01, 0.001, 1e-4, 1e-5, 1e-6, 1e-7))
        cls.ref = {r['item']: float(r['value']) for r in read_csv(ROOT / 'data/optimization-om/opt_reference.csv')}

    def test_the_cost_agrees_with_the_constant_heating_values_of_l3_4(self):
        self.assertAlmostEqual(self.room.cost([1.0] * 96), self.ref['room J, q = 1 kW for 24 h (implicit Euler, 96 intervals)'], places=4)
        self.assertAlmostEqual(self.room.cost([6.0] * 96), self.ref['room J, q = 6 kW for 24 h (implicit Euler, 96 intervals)'], places=4)

    def test_one_kkt_solve_gives_the_optimum_of_l3_4_and_the_multipliers_are_positive(self):
        up = [k for k in range(96) if self.q[k] > 6.0 - 1e-3]
        q, nu, nl, j = kkt.room_kkt(self.room, 6.0, up)
        self.assertAlmostEqual(j, self.ref['room J optimum (implicit Euler, 96 intervals)'], places=5)
        self.assertEqual(len(up), 32)
        self.assertTrue(all(v > 0.0 for v in nu.values()))
        free = [k for k in range(96) if k not in up]
        g = self.room.gradient(q)
        self.assertLess(max(abs(g[k]) for k in free), 1e-9)
        self.assertTrue(all(0.0 < q[k] < 6.0 for k in free))
        self.assertAlmostEqual(self.rows[-1]['cost'], j, delta=1e-4)

    def test_the_sum_of_the_multipliers_is_the_slope_of_the_optimal_cost_in_the_limit(self):
        up = list(range(32))
        sums = {}
        for cap in (5.99, 6.01):
            q, nu, _, j = kkt.room_kkt(self.room, cap, up)
            self.assertTrue(all(v > 0.0 for v in nu.values()))
            self.assertTrue(all(0.0 < q[k] < cap for k in range(32, 96)))
            sums[cap] = j
        nu_sum = sum(kkt.room_kkt(self.room, 6.0, up)[1].values())
        self.assertAlmostEqual(-(sums[6.01] - sums[5.99]) / 0.02, nu_sum, places=6)

    def test_the_active_intervals_are_those_where_omc_sits_on_the_bound(self):
        omc = [float(r['q_omc_np1']) for r in read_csv(ROOT / 'data/optimization-om/opt_room_q.csv')]
        self.assertEqual(sum(1 for v in omc if v > 6.0 - 1e-3), 32)
        self.assertEqual(sum(1 for v in self.q if v > 6.0 - 1e-3), 32)
        iterations = {(r['case'], r['np']): r for r in read_csv(ROOT / 'data/optimization-om/opt_runs.csv')}[('room_mayer', '1')]
        self.assertEqual(iterations['iterations'], '12')
        self.assertAlmostEqual(float(iterations['ipopt_objective']), kkt.room_kkt(self.room, 6.0, range(32))[3], places=3)


class PagesMatchTheOutput(unittest.TestCase):
    def test_every_claim_is_in_the_two_pages_and_the_data_is_current(self):
        import build_figures
        import fig_optimization_l2 as fig
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            values = fig.build(out)
            texts = ''.join((ROOT / c).read_text(encoding='utf-8') for c in fig.CHAPTERS)
            self.assertEqual(build_figures.missing_claims(fig.CLAIMS(values), texts), [])
            for produced in sorted(out.iterdir()):
                self.assertEqual(produced.read_bytes(), (ROOT / 'data' / fig.TOPIC / produced.name).read_bytes(), produced.name)


if __name__ == '__main__':
    unittest.main()
