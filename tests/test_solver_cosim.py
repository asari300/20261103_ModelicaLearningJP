"""L3-7・L3-8 の実験（S139）: 2 部品の熱の系の連成（Jacobi・Gauss-Seidel、保持・外挿、反復、代数ループ、可変の通信刻み）の性質と、
ページの数字が実験の出力と一致することを見る。標準ライブラリだけ。FMU・FMPy・preCICE・OpenFOAM・omc は呼ばない。

コード: src/Python/solvers/cosim.py、図とページの表の行: src/Python/figures/fig_solver_cosim.py。
"""
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/solvers', 'src/Python/figures', 'scripts'):
    sys.path.insert(0, str(ROOT / sub))

import build_figures as bf  # noqa: E402
import cosim  # noqa: E402
import fig_cosim_step as ch25  # noqa: E402
import fig_solver_cosim as fig  # noqa: E402

PAGES = ('book/deep-dive/solvers/l3-7-master-algorithm.md', 'book/deep-dive/solvers/l3-8-solver-in-other-cae.md')


def slope(a, b):
    return math.log2(a / b)


class Coupling(unittest.TestCase):
    def test_the_system_is_the_one_of_chapter_25(self):
        self.assertEqual((cosim.C1, cosim.C2, cosim.G, cosim.T1_0, cosim.T2_0, cosim.T_END), (ch25.C1, ch25.C2, ch25.G, ch25.T1_0, ch25.T2_0, ch25.T_END))
        self.assertEqual(cosim.exact(5000.0), ch25.exact(5000.0))

    def test_the_chapter_25_numbers_come_back(self):
        # 25 章の表: H = 1000 s で Jacobi 型 0.076 K、Gauss-Seidel 型（A 先）0.102 K
        self.assertAlmostEqual(cosim.run_explicit('jacobi-hold', 16), ch25.run(1000.0, 'jacobi')[0], places=9)
        self.assertAlmostEqual(cosim.run_explicit('gs-hold', 16), ch25.run(1000.0, 'gs_ab')[0], places=9)

    def test_orders(self):
        rows, order = cosim.explicit_table()
        self.assertAlmostEqual(order['jacobi-hold'], 1.0, delta=0.1)
        self.assertAlmostEqual(order['gs-hold'], 1.0, delta=0.1)
        self.assertAlmostEqual(order['jacobi-linear'], 2.0, delta=0.1)
        self.assertAlmostEqual(order['gs-linear'], 2.0, delta=0.1)
        for h, n, errs in rows:
            self.assertLess(errs['jacobi-linear'], errs['jacobi-hold'])
            self.assertLess(errs['gs-linear'], errs['gs-hold'])
        errors = [r[1] for r in fig.prepare()['implicit']['gs']]
        self.assertAlmostEqual(slope(errors[-2], errors[-1]), 2.0, delta=0.1)

    def test_a_consistent_scheme_is_exact_when_the_coupling_is_exact(self):
        # 入力が定数（T2 を固定した 1 部品）なら、1 部品の更新は厳密: 外挿の係数が 0 になる
        self.assertAlmostEqual(cosim.advance(17.0, cosim.C1, 5.0, 5.0, 1000.0), 5.0 + 12.0 * math.exp(-cosim.G * 1000.0 / cosim.C1), places=12)
        # 直線の入力 u = 5 + s t に対する厳密解を、微分方程式の左辺と右辺で確かめる
        tau, s, t0, h = cosim.C1 / cosim.G, 0.001, 17.0, 800.0
        eps = 1e-3
        f = lambda x: cosim.advance(t0, cosim.C1, 5.0, 5.0 + s * x, x)
        rate = (f(h + eps) - f(h - eps)) / (2 * eps)
        self.assertAlmostEqual(rate, (5.0 + s * h - f(h)) / tau, places=7)

    def test_implicit_coupling_gives_the_same_solution_with_either_iteration_and_gs_needs_fewer_passes(self):
        for h in (4000.0, 1000.0):
            j, g = cosim.run_implicit('jacobi', h), cosim.run_implicit('gs', h)
            self.assertAlmostEqual(j[0], g[0], delta=1e-8)
            self.assertLess(g[1], j[1])
        # 反復が打ち切りの許容より多い回数を要する間は、回数が刻みと共に増える（強く結合するほど回数が増える）
        self.assertGreater(cosim.run_implicit('jacobi', 4000.0)[1], cosim.run_implicit('jacobi', 250.0)[1])

    def test_euler_parts_limits_match_the_formulas(self):
        for r in cosim.RATIOS:
            self.assertAlmostEqual(cosim.stability_limit('jacobi-euler', r), 2.0, delta=1e-3)
            self.assertAlmostEqual(cosim.stability_limit('gs-euler', r), cosim.analytic_limit('gs-euler', r), delta=2e-3)
        self.assertAlmostEqual(cosim.stability_limit('gs-euler', 1.0), 4.0, delta=2e-3)
        self.assertAlmostEqual(cosim.stability_limit('gs-euler', 4.0), 6.25, delta=2e-3)

    def test_the_limit_is_where_a_long_run_starts_to_grow(self):
        def grows(scheme, x, ratio=4.0, n=400):
            c1, c2 = cosim.C1, ratio * cosim.C1
            h = x / cosim.lam(c1, c2)
            state = (17.0, 5.0, 17.0, 5.0)
            for k in range(n):
                state = cosim.explicit_step(scheme, state, h, c1, c2, first=(k == 0))
            return abs(state[0] - state[1]) > 12.0
        for scheme in ('jacobi-euler', 'gs-euler', 'jacobi-linear'):
            limit = cosim.stability_limit(scheme, 4.0)
            self.assertFalse(grows(scheme, limit * 0.97), scheme)
            self.assertTrue(grows(scheme, limit * 1.03), scheme)

    def test_exact_parts_with_held_inputs_have_no_limit_and_linear_extrapolation_does(self):
        for r in cosim.RATIOS:
            self.assertIsNone(cosim.stability_limit('jacobi-hold', r))
            self.assertIsNone(cosim.stability_limit('gs-hold', r))
            self.assertIsNone(cosim.stability_limit('gs-linear', r))
        limits = [cosim.stability_limit('jacobi-linear', r) for r in cosim.RATIOS[:3]]
        self.assertTrue(all(x is not None for x in limits))
        self.assertEqual(limits, sorted(limits))

    def test_algebraic_loop(self):
        self.assertIsNotNone(cosim.run_loop(0.5, 'plain'))
        for g in (2.0, 10.0):
            self.assertIsNone(cosim.run_loop(g, 'plain'))
        self.assertIsNotNone(cosim.run_loop(2.0, 'relaxed'))        # omega = 0.25 < 2/(1 + 2) = 0.67
        self.assertIsNone(cosim.run_loop(10.0, 'relaxed'))          # 0.25 > 2/(1 + 10) = 0.18
        self.assertIsNotNone(cosim.run_loop(10.0, 'relaxed', omega=0.15))
        for g in (0.5, 2.0, 10.0):
            self.assertLessEqual(cosim.run_loop(g, 'aitken'), 2)

    def test_variable_step_counts_and_the_fixed_step_comparison(self):
        for tol in fig.TOLERANCES:
            accepted, rejected, evaluations, error, biggest = cosim.variable_step(tol)
            self.assertEqual(evaluations, 3 * (accepted + rejected))
            self.assertGreater(biggest, 250.0)                       # the step grows from the first guess as the solution flattens
            self.assertLess(cosim.run_explicit('gs-hold', evaluations), error)     # the page's finding: no gain on this smooth decay
        self.assertLess(cosim.variable_step(1e-4)[3], cosim.variable_step(1e-2)[3])


class Pages(unittest.TestCase):
    def test_numbers_in_the_pages_are_the_output_of_the_experiments(self):
        with tempfile.TemporaryDirectory() as tmp:
            values = fig.build(Path(tmp))
            claims = fig.CLAIMS(values)
            self.assertGreaterEqual(len(claims), 25)
            text = ''.join((ROOT / p).read_text(encoding='utf-8') for p in PAGES)
            self.assertEqual(bf.missing_claims(claims, text), [])
            # 数字が 1 つ変わると見つかる
            self.assertTrue(bf.missing_claims(claims, text.replace('| 0.3186 |', '| 0.3187 |')))
            self.assertTrue(bf.missing_claims(claims, text.replace('| 6 回 |', '| 7 回 |').replace('| 45 回 |', '| 46 回 |')))

    def test_the_files_in_data_are_what_the_module_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            fig.build(Path(tmp))
            made = {p.name for p in Path(tmp).iterdir()}
            kept = {p.name for p in (ROOT / 'data/solver-cosim').iterdir()}
            self.assertEqual(made, kept)
            for name in made:
                self.assertEqual((Path(tmp) / name).read_bytes(), (ROOT / 'data/solver-cosim' / name).read_bytes(), name)

    def test_the_openfoam_numbers_are_the_ci_record_not_a_new_run(self):
        record = fig.cae_record()
        self.assertEqual(record['space'], ['0.098342', '0.024771', '0.0063351'])
        self.assertEqual(record['time'], ['0.0069695', '0.0034818', '0.0017403'])
        self.assertEqual((record['ddt'], record['solver'], record['tolerance'], record['rel_tol'], record['max_iter']), ('Euler', 'GAMG', '1e-6', '0.1', '10'))
        self.assertEqual(len(fig.RECORDED), 6)
        self.assertEqual(bf.recorded_errors(fig), [])

    def test_pages_stay_under_the_prose_limit(self):
        sys.path.insert(0, str(ROOT / 'tests'))
        import test_deep_dive_shape as shape
        for p in PAGES:
            self.assertLessEqual(shape.prose_chars((ROOT / p).read_text(encoding='utf-8')), 4000, p)


if __name__ == '__main__':
    unittest.main()
