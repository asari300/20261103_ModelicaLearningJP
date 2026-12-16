"""ソルバー掘り下げ資料の実験（S123、S125、S128）: X01 次数、X02 Butcher 表の検算、X04 剛性、X03 安定関数、X08 可変刻みの Dormand-Prince、
S128 の刻み制御・イベント・BDF・Newton と線形ソルバー。標準ライブラリだけ。

コード: src/Python/solvers/{rk,experiments,stability,adaptive,control,events,multistep,implicit}.py。ページの数値とコードの出力の一致は fig_solvers.py の CLAIMS（build_figures.py --check と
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
import adaptive as ad  # noqa: E402
import control as ct  # noqa: E402
import dae as dx  # noqa: E402
import events as evt  # noqa: E402
import experiments as ex  # noqa: E402
import fig_solvers  # noqa: E402
import implicit as imp  # noqa: E402
import multistep as ms  # noqa: E402
import rk  # noqa: E402
import stability as st  # noqa: E402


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


class SecondOrderFamilyAndImplicitTables(unittest.TestCase):
    """L2-1: 2 段 2 次の族、陰的な表。"""

    def test_family_obeys_the_two_stage_conditions_and_has_order_two(self):
        for t in rk.FAMILY2:
            b1, b2 = t.b
            self.assertEqual((b1 + b2, b2 * t.c[1], b2 * t.a[1][0]), (1, F(1, 2), F(1, 2)), t.name)
            self.assertEqual(rk.order_of(t, max_order=6), 2, t.name)

    def test_the_three_methods_give_the_same_result_on_the_linear_rc_problem(self):
        for dt in (0.5, 0.125):
            errs = [ex.max_error(t, dt) for t in rk.FAMILY2]
            self.assertAlmostEqual(errs[0], errs[1], places=15)
            self.assertAlmostEqual(errs[1], errs[2], places=15)

    def test_the_three_methods_differ_on_the_nonlinear_problem(self):
        errs = [max(abs(y - ex.cubic_exact(t)) for t, y in rk.integrate(m, fig_solvers.CUBIC, 1.0, ex.STOP, 0.0625)) for m in rk.FAMILY2]
        self.assertEqual(errs.index(min(errs)), 1)                  # Heun is the smallest here
        self.assertGreater(max(errs) / min(errs), 1.5)

    def test_implicit_tables_orders_by_the_same_tree_conditions(self):
        self.assertEqual([rk.order_of(t, max_order=6) for t in rk.IMPLICIT], [1, 2, 2])
        for t in rk.IMPLICIT:
            self.assertEqual(rk.row_sum_errors(t), [0] * t.stages, t.name)


class StabilityFunctions(unittest.TestCase):
    """X03: 安定関数。"""

    def test_explicit_polynomials_are_exact(self):
        self.assertEqual([str(c) for c in st.polynomial(rk.RK4)], ['1', '1', '1/2', '1/6', '1/24'])
        self.assertEqual([str(c) for c in st.polynomial(rk.DOPRI5)], ['1', '1', '1/2', '1/6', '1/24', '1/120', '1/600'])
        with self.assertRaises(ValueError):
            st.polynomial(rk.TRAPEZOID)

    def test_polynomial_matches_the_taylor_series_of_exp_up_to_the_order(self):
        for t in rk.TABLES:
            p = rk.order_of(t, max_order=6)
            for k in range(p + 1):
                self.assertEqual(st.polynomial(t)[k], F(1, math.factorial(k)), (t.name, k))
        self.assertNotEqual(st.polynomial(rk.DOPRI5)[6], F(1, 720))

    def test_linear_solve_agrees_with_the_closed_forms_and_with_the_polynomial(self):
        for z in (-0.5 + 0j, -3.0 + 2.0j, -40.0 + 0j, 0.3 - 1.1j):
            self.assertAlmostEqual(st.rational(rk.BACKWARD_EULER, z), 1 / (1 - z), places=12)
            self.assertAlmostEqual(st.rational(rk.TRAPEZOID, z), (1 + z / 2) / (1 - z / 2), places=12)
            for t in rk.TABLES:
                exact = st.horner(st.polynomial(t), z)
                self.assertLess(abs(st.rational(t, z) - exact), 1e-9 * max(1.0, abs(exact)), t.name)

    def test_limits_are_roots_of_abs_r_minus_one(self):
        for t, real, imag in ((rk.EULER, 2.0, 0.0), (rk.HEUN, 2.0, 0.0), (rk.RK4, 2.7853, 2.8284), (rk.DOPRI5, 3.3066, 0.9972)):
            self.assertAlmostEqual(st.real_limit(t), real, places=3)
            self.assertAlmostEqual(abs(st.amplification(t, complex(-st.real_limit(t), 0))), 1.0, places=9)
            self.assertAlmostEqual(st.imaginary_limit(t), imag, places=3)
        self.assertAlmostEqual(st.imaginary_limit(rk.RK4), 2 * math.sqrt(2), places=9)
        self.assertEqual(st.imaginary_limit(rk.HEUN), 0.0)

    def test_rk4_imaginary_polynomial_is_minus_y6_over_72_plus_y8_over_576(self):
        self.assertEqual(st._imaginary_polynomial(st.polynomial(rk.RK4)), {3: F(-1, 72), 4: F(1, 576)})

    def test_explicit_methods_are_never_a_stable_and_the_implicit_two_are(self):
        for t in rk.TABLES:
            self.assertGreater(st.left_half_plane_maximum(t, n=41), 1.0, t.name)
        for t in rk.IMPLICIT[:2]:
            self.assertLessEqual(st.left_half_plane_maximum(t, n=81), 1.0 + 1e-12, t.name)
        self.assertIsNone(st.real_limit(rk.BACKWARD_EULER, hi=20.0))

    def test_l_stable_and_not(self):
        self.assertLess(abs(st.rational(rk.BACKWARD_EULER, -1e9 + 0j)), 1e-8)
        self.assertAlmostEqual(abs(st.rational(rk.TRAPEZOID, -1e9 + 0j)), 1.0, places=6)

    def test_stepper_growth_matches_the_prediction_inside_and_outside_the_limit(self):
        for t, dts in fig_solvers.STEPPER_RUNS:
            inside, outside = (st.fixed_step_growth(t, -1000.0, dt, 200) for dt in dts)
            self.assertLess(inside, 1e-6, t.name)
            self.assertGreater(outside, 1e6, t.name)
            for dt in dts:
                pred = st.amplification(t, complex(-1000.0 * dt, 0)) ** 200
                self.assertAlmostEqual(st.fixed_step_growth(t, -1000.0, dt, 200) / pred, 1.0, places=6)

    def test_boundary_of_euler_is_the_circle_minus_two_cos(self):
        for x, y in st.boundary(rk.EULER, degrees=range(100, 261, 20)):
            self.assertAlmostEqual((x + 1) ** 2 + y ** 2, 1.0, places=5)


class AdaptiveDormandPrince(unittest.TestCase):
    """X08: 可変刻み。"""

    def test_stage_seven_is_the_first_stage_of_the_next_step(self):
        f, _ = ad.problem()
        y, k1 = 0.3, f(0.2, 0.3)
        y5, _, k = ad.dopri_step(f, 0.2, y, 0.1, k1)
        self.assertEqual(k[6], f(0.3, y5))

    def test_evaluations_are_one_plus_six_per_attempt(self):
        for rtol, atol in ad.TOLERANCES:
            r = ad.summary(rtol, atol)
            self.assertEqual(r['evaluations'], 1 + 6 * (r['accepted'] + r['rejected']))

    def test_counts_grow_by_about_the_fifth_root_of_the_tolerance_ratio(self):
        a, b, c = (ad.summary(*t)['accepted'] for t in ad.TOLERANCES)
        self.assertAlmostEqual(b / a, 1000 ** 0.2, delta=0.7)
        self.assertAlmostEqual(c / b, 1000 ** 0.2, delta=0.3)
        self.assertEqual((a, b, c), (18, 62, 240))

    def test_the_big_first_step_is_rejected_and_the_new_step_follows_the_rule(self):
        f, _ = ad.problem()
        attempts, _ = ad.integrate(f, 0.0, ad.T_END, 1e-3, 1e-6, ad.H0)
        first, second = attempts[0], attempts[1]
        self.assertFalse(first['accepted'])
        self.assertAlmostEqual(second['h'], ad.H0 * max(ad.MIN_FACTOR, ad.SAFETY * first['norm'] ** ad.EXPONENT), places=12)
        for a, nxt in zip(attempts, attempts[1:]):
            if a['accepted'] and not nxt['t'] >= ad.T_END - 1e-9 and nxt['t'] > a['t']:
                self.assertLessEqual(nxt['h'], a['h'] * ad.MAX_FACTOR + 1e-12)

    def test_estimate_is_at_least_the_true_local_error_of_the_fourth_order_answer(self):
        local = ad.local_errors()
        for a, est, e4, e5 in local:
            self.assertGreater(est, e4)
        accepted = [(est, e5) for a, est, e4, e5 in local if a['accepted']]
        self.assertLess(max(e5 / est for est, e5 in accepted), 0.7)

    def test_late_step_approaches_the_stability_limit_as_lambda_grows(self):
        limit = st.real_limit(rk.DOPRI5)
        z = [lam * ad.late_step(lam)[0] for lam in fig_solvers.STIFFNESS_LAMBDAS]
        self.assertTrue(all(a < b for a, b in zip(z, z[1:])))
        self.assertLess(z[-1], limit)
        self.assertGreater(z[-1], 0.97 * limit)

    def test_problem_exact_solution_solves_the_equation(self):
        f, exact = ad.problem()
        for t in (0.1, 1.0, 3.0):
            h = 1e-6
            self.assertAlmostEqual((exact(t + h) - exact(t - h)) / (2 * h), f(t, exact(t)), places=5)
        self.assertAlmostEqual(ad.local_exact(ad.LAMBDA, 0.0, 0.0, 0.7), exact(0.7), places=14)


class StepControl(unittest.TestCase):
    """L1-6: 固定刻みと可変刻みの費用の比較、atol の効き、局所誤差の積み上がり。"""

    def test_adaptive_is_cheaper_than_fixed_at_the_same_accuracy_and_more_so_when_stiffer(self):
        r = {(lam, rtol): ct.compare(lam, rtol) for lam in (5.0, 50.0) for rtol in (1e-3, 1e-6)}
        for v in r.values():
            self.assertGreater(v['ratio'], 1.0)
            self.assertLessEqual(v['fixed_error'], v['max_error'])
            self.assertEqual(v['evaluations'], 1 + 6 * (v['accepted'] + v['rejected']))
            self.assertEqual(v['fixed_evaluations'], 1 + 6 * v['fixed_steps'])
        self.assertGreater(r[(50.0, 1e-6)]['ratio'], r[(5.0, 1e-6)]['ratio'])

    def test_a_large_atol_hides_a_decaying_solution_and_a_small_one_does_not(self):
        big, small = ct.decay(1e-6), ct.decay(1e-12)            # (accepted steps, y, exact, relative error)
        self.assertGreater(big[3], 10)
        self.assertLess(small[3], 1e-3)
        self.assertGreater(small[0], big[0])

    def test_the_global_error_grows_with_the_length_of_the_run_for_the_same_rtol(self):
        errs = [ct.growth(1e-6, run)[1] for run in (5.0, 10.0, 20.0, 40.0, 80.0)]
        self.assertEqual(errs, sorted(errs))
        self.assertGreater(errs[-1] / errs[0], 8)
        self.assertGreater(errs[-1], 1e-6)


class EventsAndDae(unittest.TestCase):
    """L1-7: イベントを位置づけると高次法の次数が戻る。零点は 1 歩に 2 個あると見逃す。代数ループは Newton で解く。"""

    def test_located_event_restores_fourth_order_and_the_jump_inside_a_step_does_not(self):
        located = [evt.heater_fixed(n, True) for n in (12, 24, 48, 96)]
        for a, b in zip(located, located[1:]):
            self.assertAlmostEqual(math.log2(a / b), 4, delta=0.5)
        jump = [evt.heater_fixed(n, False) for n in evt.SWITCH_STEPS]
        self.assertTrue(any(b > a for a, b in zip(jump, jump[1:])))        # not monotone: no order is visible
        for n in evt.SWITCH_STEPS:
            self.assertGreater(evt.heater_fixed(n, False), 10 * evt.heater_fixed(n, True))

    def test_adaptive_run_over_the_jump_rejects_more_and_is_worse_than_stopping_at_the_event(self):
        for rtol, atol in evt.TOLERANCES[1:]:
            ign, split = evt.heater_adaptive(rtol, atol, False), evt.heater_adaptive(rtol, atol, True)
            self.assertGreater(ign['rejected'], split['rejected'])
            self.assertGreater(ign['evaluations'], split['evaluations'])
            self.assertGreater(ign['max_error'], split['max_error'])
        loose = evt.heater_adaptive(*evt.TOLERANCES[0], False)
        self.assertGreater(loose['max_error'], 5 * evt.TOLERANCES[0][0])    # the estimator did not see the late switch

    def test_ball_with_the_bisection_finds_every_impact_and_the_step_end_check_does_not(self):
        n, t_inf = evt.ball_impacts()
        self.assertEqual(n, 9)
        self.assertAlmostEqual(t_inf, 4.0637, places=3)
        for dt in evt.BALL_DTS:
            err, count = evt.ball_fixed(dt, True)
            self.assertEqual(count, n)
            self.assertLess(err, 1e-12)
        self.assertLess(evt.ball_fixed(0.1, False)[1], n)

    def test_two_zeros_in_one_step_are_missed(self):
        self.assertEqual([evt.crossings_seen(h) for h in (0.5, 0.25, 0.125, 0.0625)], [0, 0, 0, 2])

    def test_algebraic_loop_needs_several_newton_iterations_per_evaluation(self):
        z, it = evt.algebraic_z(0.0)
        self.assertAlmostEqual(z ** 3 + z, 1.0, places=12)
        evals, iters, x = evt.dae_run(20)
        self.assertEqual(evals, 4 * 20)
        self.assertGreater(iters / evals, 2.5)
        self.assertAlmostEqual(x, evt.dae_run(80)[2], places=4)


class MultistepMethods(unittest.TestCase):
    """L2-4: BDF1-6 の係数、次数、零安定、安定領域、Adams の重み。"""

    def test_known_coefficients(self):
        self.assertEqual(ms.bdf(2), ([F(1), F(-4, 3), F(1, 3)], F(2, 3)))
        self.assertEqual(ms.bdf(3), ([F(1), F(-18, 11), F(9, 11), F(-2, 11)], F(6, 11)))
        self.assertEqual(ms.bdf(6)[1], F(20, 49))

    def test_order_equals_k_by_polynomial_check(self):
        for k in range(1, 8):
            alphas, beta = ms.bdf(k)
            self.assertEqual(ms.order_of(alphas, beta), k)
            self.assertNotEqual(ms.order_residuals(alphas, beta, k + 1)[k + 1], 0)
        self.assertEqual(ms.order_residuals(*ms.bdf(3), 4)[4], F(-36, 11))

    def test_only_bdf7_is_not_zero_stable(self):
        mods = [ms.zero_stability(k) for k in range(1, 8)]
        self.assertTrue(all(m < 1 for m in mods[:6]))
        self.assertGreater(mods[6], 1)

    def test_a_stable_up_to_two_and_the_wedge_narrows(self):
        self.assertIsNone(ms.wedge_angle(1))
        self.assertIsNone(ms.wedge_angle(2))
        angles = [ms.wedge_angle(k) for k in (3, 4, 5, 6)]
        self.assertEqual(angles, sorted(angles, reverse=True))
        self.assertAlmostEqual(angles[0], 86.0, delta=0.5)
        self.assertAlmostEqual(angles[-1], 17.8, delta=0.5)

    def test_the_roots_agree_with_the_wedge_angle_at_modulus_two(self):
        point = lambda deg: 2 * complex(-math.cos(math.radians(deg)), math.sin(math.radians(deg)))
        for k in (3, 4, 5, 6):
            self.assertLess(ms.max_root_modulus(k, point(ms.wedge_angle(k) - 5)), 1.0, k)
        for k, deg in ((4, 80), (5, 70), (6, 45)):          # outside the wedge: unstable (the page's probe table)
            self.assertGreater(ms.max_root_modulus(k, point(deg)), 1.0, (k, deg))

    def test_the_negative_real_axis_is_stable_for_bdf1_to_6(self):
        for k in range(1, 7):
            for z in (-0.1, -1.0, -10.0, -1e3, -1e6):
                self.assertLess(ms.max_root_modulus(k, z), 1.0, (k, z))

    def test_adams_weights_sum_to_one_and_the_real_limits(self):
        for kind in ('AB', 'AM'):
            for p in range(1, 5):
                self.assertEqual(sum(ms.adams(kind, p).values()), 1, (kind, p))
        self.assertEqual(ms.adams('AB', 2), {1: F(3, 2), 2: F(-1, 2)})
        self.assertEqual(ms.adams_real_limit('AB', 1), -2)
        self.assertEqual(ms.adams_real_limit('AB', 3), F(-6, 11))
        self.assertEqual(ms.adams_real_limit('AM', 3), -6)

    def test_observed_order_with_exact_start_is_k_and_the_ramp_start_limits_it(self):
        for k in (2, 3, 4):
            e1, e2 = ms.bdf_run(k, 0.0625), ms.bdf_run(k, 0.03125)
            self.assertAlmostEqual(math.log2(e1 / e2), k, delta=0.15)
        r1, r2 = ms.bdf_run(4, 0.0625, ramp=True), ms.bdf_run(4, 0.03125, ramp=True)
        self.assertLess(math.log2(r1 / r2), 2.2)


class ImplicitInternals(unittest.TestCase):
    """L2-5: 演算回数の閉じた式、Newton 法、Jacobian の差分、陽解法との比較。"""

    def test_instrumented_counts_equal_the_closed_forms(self):
        for n in (8, 16, 32):
            lower, diag, upper = [-1.0] * n, [4.0] * n, [-1.0] * n
            lu, o = imp.dense_factor(imp.dense_from_bands(lower, diag, upper))
            self.assertEqual(o, imp.dense_factor_ops(n))
            self.assertEqual(imp.dense_solve(lu, [1.0] * n)[1], imp.dense_solve_ops(n))
            m, d, o = imp.tri_factor(lower, diag, upper)
            self.assertEqual(o, imp.tri_factor_ops(n))
            self.assertEqual(imp.tri_solve(m, d, upper, [1.0] * n)[1], imp.tri_solve_ops(n))
        self.assertEqual(imp.dense_factor_ops(8), 168)
        self.assertEqual(imp.dense_factor_ops(1000), 333333000)
        self.assertEqual(imp.tri_factor_ops(1000), 1998)

    def test_newton_converges_quadratically_and_the_simplified_version_linearly(self):
        h = imp.newton_step_histories()
        newton, simple = h['newton']['residuals'], h['simplified']['residuals']
        self.assertEqual(h['newton']['iterations'], 5)
        self.assertEqual(h['newton']['factorizations'], 5)
        self.assertEqual(h['simplified']['factorizations'], 1)
        self.assertGreater(h['simplified']['iterations'], 5 * h['newton']['iterations'])
        self.assertLess(newton[3] / newton[2] ** 1.5, 5)             # (super)quadratic: the next residual is well below the previous one squared times a constant
        self.assertLess(simple[-1], 1e-12)
        self.assertEqual(h['newton_fd']['iterations'], h['newton']['iterations'])

    def test_finite_difference_jacobians_match_the_analytic_one_and_the_coloring_needs_three_evaluations(self):
        d = imp.jacobian_difference()
        self.assertLess(d['dense_error'], 1e-6)
        self.assertLess(d['colored_error'], 1e-6)
        self.assertEqual(d['dense_evals'], 20)
        self.assertEqual(d['colored_evals'], 3)
        self.assertLess(imp.matrix_free_product(), 1e-6)

    def test_dense_implicit_loses_at_n_20_and_the_banded_one_wins_at_both_sizes(self):
        cost = lambda n, evals: 3 * n * evals                       # a right-hand side costs 3 n operations (the page's rule)
        for n, dense_wins in ((20, False), (100, True)):
            _, _, evals = imp.cheapest_explicit(n, 0.5, 1e-3)
            explicit = cost(n, evals)
            _, dense = imp.cheapest_implicit(n, 0.5, 1e-3, 'bdf2', False)
            _, tri = imp.cheapest_implicit(n, 0.5, 1e-3, 'bdf2', True)
            self.assertLess(dense['error'], 1e-3)
            self.assertEqual(cost(n, dense['f_evals']) + dense['ops'] < explicit, dense_wins, n)
            self.assertLess(cost(n, tri['f_evals']) + tri['ops'], explicit, n)
            self.assertLess(tri['ops'], dense['ops'])


class PagesOfLevelTwo(unittest.TestCase):
    def test_the_dormand_prince_table_in_the_page_has_every_coefficient(self):
        text = (ROOT / 'book/deep-dive/solvers/l2-2-dormand-prince.md').read_text(encoding='utf-8')
        for row in list(rk.DOPRI5.a) + [rk.DOPRI5.b, rk.DOPRI5.b_hat]:
            for v in row:
                if v != 0:
                    self.assertIn(str(v), text, v)
        self.assertIn('原論文', text)


class PagesMatchTheOutput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # S148: the figure module is built once for the class (it took 5 s per test)
        cls.module = bf.load_module(ROOT / 'src/Python/figures/fig_solvers.py')
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.out = Path(tmp.name)
        cls.values = bf.build_module(cls.module, cls.out)

    def test_numbers_in_the_pages_are_the_output_of_the_experiments(self):
        module, out, values = self.module, self.out, self.values
        self.assertEqual(bf.contract_errors(module), [])
        self.assertEqual(bf.claim_errors(module, values), [])
        for name in ('order_slopes.csv', 'order_slopes.svg', 'amplification.svg', 'stiff_factors.svg', 'two_mode.csv', 'butcher_checks.csv',
                     'family2_errors.csv', 'order_tree_counts.csv', 'tableau_orders.csv', 'adaptive_trace.csv', 'adaptive_tolerance.csv', 'adaptive_late_step.csv',
                     'adaptive_steps.svg', 'stability_limits.csv', 'stability_stepper.csv', 'stability_real_axis.svg', 'stability_regions.svg',
                     'fixed_vs_adaptive.csv', 'work_precision.csv', 'work_precision.svg', 'global_error.csv', 'atol_effect.csv', 'heater_fixed.csv',
                     'heater_adaptive.csv', 'event_errors.svg', 'ball_bounce.csv', 'missed_crossings.csv', 'algebraic_loop.csv',
                     'bdf_coefficients.csv', 'bdf_stability.csv', 'bdf_probe.csv', 'bdf_orders.csv', 'adams.csv', 'bdf_regions.svg',
                     'bdf_regions_left.svg', 'ops_check.csv', 'explicit_vs_implicit.csv', 'newton_residuals.csv', 'jacobian_checks.csv'):
            self.assertEqual((out / name).read_bytes(), (ROOT / 'data/solvers' / name).read_bytes(), name)
        self.assertEqual(len(module.CLAIMS(values)), len(set(module.CLAIMS(values))))

    def test_a_changed_number_in_a_page_is_reported(self):
        module, values = self.module, self.values
        claims = module.CLAIMS(values)
        text = (ROOT / 'book/deep-dive/solvers/l1-4-order-accuracy.md').read_text(encoding='utf-8')
        every_page = '\n'.join(p.read_text(encoding='utf-8') for p in sorted((ROOT / 'book/deep-dive/solvers').glob('l[123]-*.md')))   # all pages of the topic (S132: not a fixed list)
        self.assertEqual(bf.missing_claims(claims, text + every_page), [])
        broken = text.replace('| 0.25 | 20 | 0.0515 |', '| 0.25 | 20 | 0.0516 |')
        self.assertNotEqual(broken, text)
        self.assertTrue(bf.missing_claims([fig_solvers.order_row(values, '0.25')], broken))
        page = (ROOT / 'book/deep-dive/solvers/l2-3-stability-regions.md').read_text(encoding='utf-8')
        self.assertTrue(bf.missing_claims([fig_solvers.limit_row(values, 'RK4', 4)], page.replace('| 2.7853 |', '| 2.7854 |')))


class DaeIndexAndDrift(unittest.TestCase):
    """S132 (L2-6, L2-7): the structural analysis, the drift of the constraint, the index-3 backward Euler.  The page numbers are in fig_solvers.py's CLAIMS."""

    def test_the_matching_gives_the_known_indices_and_the_pendulum_differentiates_the_constraint_twice(self):
        got = {k: dx.analyse(v) for k, v in dx.EXAMPLES.items()}
        self.assertEqual({k: r['index'] for k, r in got.items()}, {'chapter05': 1, 'capacitors': 2, 'pendulum': 3})
        self.assertEqual({k: r['dof'] for k, r in got.items()}, {'chapter05': 1, 'capacitors': 1, 'pendulum': 2})
        diffs = {label: d for label, d, _, _ in got['pendulum']['equations']}
        self.assertEqual(diffs, {'E1': 0, 'E2': 0, 'E3': 0, 'E4': 0, 'E5': 0, "E5'": 1, "E1'": 1, "E2'": 1, "E5''": 2})
        self.assertEqual(got['capacitors']['max_diff'], 1)

    def test_every_matched_variable_is_in_its_equation_and_used_once(self):
        for key, eqs in dx.EXAMPLES.items():
            r = dx.analyse(eqs)
            matched = [m for _, _, _, m in r['equations'] if m is not None]
            self.assertEqual(len(matched), len(set(matched)), key)
            for _, _, inc, m in r['equations']:
                if m is not None:
                    self.assertIn(m, inc)
                    self.assertFalse((m[0], m[1] + 1) in r['variables'], 'only the highest derivative is matched')

    def test_a_system_that_needs_no_differentiation_gets_none(self):
        r = dx.analyse([('a', [('x', 1), ('y', 0)]), ('b', [('y', 0), ('x', 0)])])
        self.assertEqual((r['max_diff'], r['index'], len(r['equations'])), (0, 1, 2))

    def test_the_newton_matrix_of_backward_euler_is_the_jacobian_of_its_residual(self):
        h, prev, u = 0.01, dx.START, [0.4, -0.9, 0.1, 0.05, 8.0]

        def residual(u):
            x, y, vx, vy, lam = u
            return [x - prev[0] - h * vx, y - prev[1] - h * vy, vx - prev[2] + h * lam * x, vy - prev[3] + h * (lam * y + dx.G), x * x + y * y - dx.L ** 2]
        a, eps = dx.be_matrix(u, h), 1e-7
        for j in range(5):
            up = list(u)
            up[j] += eps
            for i, (f1, f0) in enumerate(zip(residual(up), residual(u))):
                self.assertAlmostEqual((f1 - f0) / eps, a[i][j], delta=1e-5, msg=(i, j))

    def test_the_drift_grows_with_time_and_with_the_fourth_power_of_the_step_and_baumgarte_holds_it(self):
        plain, _ = dx.drift_run(0.1)
        plain_half, _ = dx.drift_run(0.05)
        stab, _ = dx.drift_run(0.1, dx.ALPHA, dx.BETA)
        self.assertAlmostEqual(plain_half[2] / plain_half[1], 4.0, delta=0.3)          # windows 10-20 and 20-40 s: the time doubles, the drift quadruples
        self.assertAlmostEqual(plain[2] / plain_half[2], 16.0, delta=1.5)              # the step halves, the drift falls by 2^4
        self.assertLess(max(stab) / min(stab), 1.1)                                    # flat in time
        self.assertLess(stab[2] * 500, plain[2])

    def test_index_three_backward_euler_converges_but_the_condition_number_grows_and_an_inconsistent_start_blows_up_lam(self):
        ref = dx.reference()
        a, b = dx.be_run(0.01, ref), dx.be_run(0.005, ref)
        for key in ('x', 'vx', 'lam'):
            self.assertAlmostEqual(a[key] / b[key], 2.0, delta=0.4, msg=key)           # first order
        self.assertAlmostEqual(b['cond'] / a['cond'], 4.0, delta=0.5)
        starts = dx.inconsistent_starts()
        l1, l2 = (dx.first_step(h, starts['velocity']) for h in (0.005, 0.0025))
        p1, p2 = (dx.first_step(h, starts['position']) for h in (0.005, 0.0025))
        self.assertAlmostEqual(l2 / l1, 2.0, delta=0.3)
        self.assertAlmostEqual(p2 / p1, 4.0, delta=0.5)
        self.assertAlmostEqual(dx.first_step(0.0025, starts['consistent']), dx.lam_consistent(dx.START), delta=0.01)

    def test_the_files_of_the_new_pages_are_the_output_of_the_experiments(self):
        module = bf.load_module(ROOT / 'src/Python/figures/fig_solvers.py')
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            values = module.dae_part(out)
            for name in ('pantelides_structure.csv', 'pantelides_summary.csv', 'constraint_drift.csv', 'constraint_drift.svg',
                         'index3_backward_euler.csv', 'index3_inconsistent_start.csv'):
                self.assertEqual((out / name).read_bytes(), (ROOT / 'data/solvers' / name).read_bytes(), name)
        claims = module.dae_claims(values)
        self.assertEqual(len(claims), len(set(claims)))
        pages = ''.join((ROOT / 'book/deep-dive/solvers' / n).read_text(encoding='utf-8') for n in ('l2-6-dae-math.md', 'l2-7-not-recommended.md'))
        self.assertEqual(bf.missing_claims(claims, pages), [])
        self.assertTrue(bf.missing_claims([module.dae_drift_row(values, '0.05')], pages.replace('| 0.0042 |', '| 0.0043 |')))


if __name__ == '__main__':
    unittest.main()
