"""最適化の掘り下げ資料 L2-3（前進感度と随伴）・L2-4（Sobol 指数）・L2-7（射撃と選点）の実験（S140）。標準ライブラリだけ、通信しない。

対象: src/Python/optimization/{adjoint,sobol,shooting}.py と src/Python/figures/fig_optimization_l2b.py。
ページの数字は build() の出力と同じ文字列が 3 ページに入っていること（CLAIMS）で見る。build は約 8 秒で、クラスごとに 1 回だけ。
乱数は random.Random(種).random() だけ（整数の種では系列が版をまたいで保証される）。
"""
import csv
import math
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'scripts'))

import adjoint  # noqa: E402
import kkt  # noqa: E402
import shooting  # noqa: E402
import sobol  # noqa: E402


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


class ForwardSensitivityAndAdjoint(unittest.TestCase):
    def test_forward_sensitivity_converges_with_the_order_of_rk4_to_the_closed_form(self):
        rows = adjoint.step_study()
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(a['err_g'] / b['err_g'], 10.0)           # halving the step divides the error by about 16
            self.assertGreater(a['err_c'] / b['err_c'], 10.0)
        self.assertLess(rows[-1]['err_g'], 1e-9)

    def test_sensitivity_equation_and_central_difference_of_the_same_solver_agree(self):
        c = {r['name']: r for r in adjoint.comparison()}
        fwd, fd = c['forward sensitivity (RK4, 20 steps)'], c['central difference (RK4, h = 1e-5)']
        self.assertAlmostEqual(fwd['sg'], fd['sg'], places=8)
        self.assertAlmostEqual(fwd['sc'], fd['sc'], places=8)
        ida = c['omc IDA (tolerance 1e-10, L3-3)']
        self.assertAlmostEqual(ida['err_g'], 3.32e-09, places=11)        # the numbers of the L3-3 page
        self.assertAlmostEqual(ida['err_c'], 2.95e-06, places=8)

    def test_the_four_gradients_agree(self):
        for n in (1, 4, 96):
            p = adjoint.test_point(n)
            adj = adjoint.Room(96, n).gradient_adjoint(p)
            fwd = adjoint.Room(96, n).gradient_forward(p)
            cen = adjoint.Room(96, n).gradient_fd(p, central=True)
            scale = max(abs(v) for v in adj)
            self.assertLess(max(abs(a - b) for a, b in zip(adj, fwd)) / scale, 1e-13)
            self.assertLess(max(abs(a - b) for a, b in zip(adj, cen)) / scale, 1e-6)

    def test_counts_grow_with_n_for_differences_and_forward_but_not_for_the_adjoint(self):
        rows = adjoint.count_study()
        self.assertTrue(all(r['adjoint'] == 2 * 96 for r in rows))
        for r in rows:
            self.assertEqual(r['fd_central'], 2 * r['n'] * 96)
            self.assertEqual(r['fd_forward'], (r['n'] + 1) * 96)
            self.assertEqual(r['forward'], (r['n'] + 1) * 96)
        self.assertLess(rows[0]['forward'], rows[0]['fd_central'] + 1)

    def test_continuous_adjoint_differs_from_the_exact_gradient_by_o_h_and_the_discrete_one_does_not(self):
        rows = adjoint.adjoint_study()
        for a, b in zip(rows, rows[1:]):
            self.assertAlmostEqual(a['diff'] / b['diff'], 2.0, delta=0.5)
        self.assertTrue(all(r['err_discrete'] < 1e-9 for r in rows))
        self.assertTrue(all(r['err_continuous'] > 1e-3 for r in rows))


class SobolIndices(unittest.TestCase):
    def test_the_ishigami_moments_behind_the_closed_form(self):
        def simpson(f, n=2000):
            h = 2 * math.pi / n
            return sum((1 if i in (0, n) else 4 if i % 2 else 2) * f(-math.pi + i * h) for i in range(n + 1)) * h / 3.0 / (2 * math.pi)
        self.assertAlmostEqual(simpson(lambda x: x ** 4), math.pi ** 4 / 5.0, places=6)
        self.assertAlmostEqual(simpson(lambda x: x ** 8), math.pi ** 8 / 9.0, places=3)
        e = sobol.ishigami_exact()
        self.assertAlmostEqual(e['var'], 13.8446, places=4)
        self.assertAlmostEqual(sum(e['s1']), 0.7563, places=4)
        self.assertAlmostEqual(e['st'][2], 0.2437, places=4)

    def test_estimators_on_an_additive_function_and_on_a_pure_interaction(self):
        (s, st), = sobol.estimate(lambda x: (x[0] + 2.0 * x[1],), 2, 4000, 1)[0]
        self.assertAlmostEqual(s[0], 0.2, delta=0.05)
        self.assertAlmostEqual(s[1], 0.8, delta=0.05)
        self.assertAlmostEqual(st[0], 0.2, delta=0.05)
        (s, st), = sobol.estimate(lambda x: ((x[0] - 0.5) * (x[1] - 0.5),), 2, 4000, 1)[0]
        self.assertLess(abs(s[0]), 0.1)                                  # no first order effect, all of it is interaction
        self.assertAlmostEqual(st[0], 1.0, delta=0.1)

    def test_number_of_runs_is_n_times_k_plus_2(self):
        self.assertEqual(sobol.estimate(lambda x: (x[0],), 3, 10, 1)[1], 50)

    def test_the_estimate_is_reproducible_for_a_seed(self):
        a = sobol.estimate(sobol.ishigami, 3, 200, 7)[0]
        b = sobol.estimate(sobol.ishigami, 3, 200, 7)[0]
        self.assertEqual(a, b)


class ShootingAndCollocation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.info = shooting.room_study()

    def test_sparse_solve_equals_dense_elimination_and_counts_work(self):
        rng = random.Random(3)
        n = 12
        a = [[rng.uniform(-1, 1) if rng.random() < 0.5 or i == j else 0.0 for j in range(n)] for i in range(n)]
        b = [rng.uniform(-1, 1) for _ in range(n)]
        x, flops = shooting.sparse_solve({(i, j): v for i, r in enumerate(a) for j, v in enumerate(r) if v}, b, n)
        for y, z in zip(x, kkt.solve(a, b)):
            self.assertAlmostEqual(y, z, places=9)
        self.assertGreater(flops, 0)

    def test_sizes(self):
        sizes = {r['method']: (r['variables'], r['constraints']) for r in self.rows}
        self.assertEqual(sizes, {'single': (64, 0), 'multiple': (71, 7), 'collocation': (160, 96)})
        self.assertEqual(self.info['active'], 32)
        frac = {r['method']: r['hessian_fraction'] for r in self.rows}
        self.assertEqual(frac['single'], 1.0)
        self.assertTrue(frac['single'] > frac['multiple'] > frac['collocation'])
        flops = {r['method']: r['flops'] for r in self.rows}
        self.assertTrue(flops['single'] > flops['multiple'] > flops['collocation'])
        self.assertLess(self.rows[2]['jacobian_fraction'], 0.02)

    def test_the_three_methods_give_one_solution_equal_to_l2_2_and_to_the_omc_q(self):
        room = kkt.Room()
        j2 = kkt.room_kkt(room, 6.0, range(32))[3]
        for r in self.rows:
            self.assertAlmostEqual(r['cost'], j2, places=9)
            self.assertLess(r['max_dq_single'], 1e-9)
            self.assertLess(r['max_dq_omc'], 1.1e-6)                    # L3-4: 1e-6 kW
            self.assertLess(r['max_free_gradient'], 1e-9)
            self.assertGreater(r['min_multiplier'], 0.0)
            self.assertTrue(r['free_inside'])
        self.assertAlmostEqual(self.rows[0]['cost'], self.info["omc_cost"], places=5)

    def test_the_active_set_is_the_first_32_intervals(self):
        self.assertEqual(shooting.active_set(), list(range(32)))

    def test_unstable_system_single_shooting_loses_digits_and_multiple_shooting_does_not(self):
        rows = shooting.unstable_study()
        for r in rows:
            self.assertAlmostEqual(r['sens'] / r['exp_lam_t'], 1.0 - math.exp(-0.5), delta=1e-9)   # d x_n / d u_1 = e^(lam T) (1 - e^(-lam h))
            self.assertLess(r['err_multiple'], 1e-9)
        errs = [r['err_single'] for r in rows]
        self.assertTrue(errs[0] < errs[1] < errs[2] < errs[3])
        self.assertGreater(errs[2], 1e-3)
        self.assertLess(rows[1]['cond'], 1e11)
        self.assertGreater(rows[1]['cond'], 1e8)


class PagesMatchTheOutput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import fig_optimization_l2b as fig
        cls.fig = fig
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.values = fig.build(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_claim_is_in_the_three_pages(self):
        import build_figures
        texts = ''.join((ROOT / c).read_text(encoding='utf-8') for c in self.fig.CHAPTERS)
        self.assertEqual(build_figures.missing_claims(self.fig.CLAIMS(self.values), texts), [])

    def test_the_data_folder_is_current(self):
        for produced in sorted(self.out.iterdir()):
            self.assertEqual(produced.read_bytes(), (ROOT / 'data' / self.fig.TOPIC / produced.name).read_bytes(), produced.name)
        self.assertEqual(sorted(p.name for p in (ROOT / 'data' / self.fig.TOPIC).iterdir()), sorted(p.name for p in self.out.iterdir()))

    def test_sobol_on_the_room(self):
        rows = read_csv(self.out / 'sobol_room.csv')
        energy = {r['parameter']: r for r in rows if r['output'] == 'energy'}
        dev = {r['parameter']: r for r in rows if r['output'] == 'deviation'}
        top = sorted(energy, key=lambda k: -float(energy[k]['ST']))[:2]
        self.assertEqual(sorted(top), ['R', 'cop'])
        self.assertEqual(float(dev['cop']['S1']), 0.0)                   # COP does not move the temperature
        self.assertEqual(float(dev['cop']['ST']), 0.0)
        self.assertEqual(sorted(dev, key=lambda k: -float(dev[k]['ST']))[:3], ['R', 'cap', 'setpoint'])
        self.assertGreater(sum(float(r['ST']) for r in dev.values()), sum(float(r['S1']) for r in dev.values()) + 0.3)   # interactions
        self.assertLess(sum(float(r['S1']) for r in dev.values()), 0.8)
        self.assertAlmostEqual(float(energy['R']['morris_mu_star']), 20.04, places=2)        # the Morris of L1-2

    def test_sobol_error_falls_like_one_over_sqrt_n(self):
        rows = read_csv(self.out / 'sobol_ishigami.csv')[1:]
        rms = [float(r['rms_error']) for r in rows]
        self.assertTrue(rms[0] > rms[1] > rms[2])
        self.assertTrue(2.0 < rms[0] / rms[1] < 6.0 and 1.5 < rms[1] / rms[2] < 6.0)
        self.assertLess(rms[2], 0.02)
        self.assertEqual(rows[2]['model_runs'], '50000')


if __name__ == '__main__':
    unittest.main()
