"""最適化・スイープ・同定の掘り下げ資料の実験（S127）。標準ライブラリだけ、通信しない。

コード: src/Python/optimization/{doe,sensitivity,identify,search}.py。ページの数値とコードの出力の一致は
fig_optimization.py の CLAIMS（build_figures.py --check が見る）で、ここでは実験そのものの性質と、その一致をもう一度 1 本で確かめる。
36 章・33 章の数値と食い違わないこと（同じ条件なら同じ値）も見る。
"""
import csv
import math
import os
import random
import statistics
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/optimization', 'src/Python/figures', 'scripts'):
    sys.path.insert(0, str(ROOT / sub))

import build_figures as bf  # noqa: E402
import doe  # noqa: E402
import fig_optimization  # noqa: E402
import identify as idf  # noqa: E402
import search as sr  # noqa: E402
import sensitivity as sens  # noqa: E402
import gradient as gd  # noqa: E402
import globalopt as go  # noqa: E402
import montecarlo as mc  # noqa: E402
import cost  # noqa: E402

ident = idf.ident
PAGES = ROOT / 'book/deep-dive/optimization'


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


class SweepAndDesign(unittest.TestCase):
    def test_grid_keeps_failed_runs_as_rows(self):
        rows = doe.grid_sweep()
        self.assertEqual((len(rows), sum(r['status'] == 'ok' for r in rows), sum(r['status'] == 'error' for r in rows)), (42, 36, 6))
        self.assertTrue(all(r['r'] == 0.0 for r in rows if r['status'] == 'error'))
        self.assertTrue(all(r['error'] for r in rows if r['status'] == 'error'))

    def test_same_condition_gives_the_chapter_36_numbers(self):
        sweep = {(float(r['resistance_k_per_kw']), r['controller']): r for r in read_csv(ROOT / 'data/capstone-sweep/r_sweep.csv')}
        for r in (1.0, 2.0, 3.0, 4.0, 6.0):
            self.assertAlmostEqual(doe.run_room(r, cap=6.0)['energy'], float(sweep[(r, 'mpc')]['electric_kwh']), places=3)
        self.assertAlmostEqual(doe.run_room(2.0)['energy'], 47.855, places=3)

    def test_patched_constants_are_restored(self):
        before = (doe.hv.MAX_HEAT, doe.hv.SETPOINT, doe.hv.COP, doe.hv.CAPACITY)
        with doe.patched(cap=1.0, setpoint=25.0, cop=9.0, capacity=7.0):
            self.assertEqual(doe.hv.MAX_HEAT, 1.0)
        with self.assertRaises(ValueError):
            doe.run_room(-1.0, cap=2.0)
        self.assertEqual((doe.hv.MAX_HEAT, doe.hv.SETPOINT, doe.hv.COP, doe.hv.CAPACITY), before)

    def test_saturated_corner_equals_limit_times_hours_over_cop(self):
        # 上限に張り付くと、電力量は 上限 * 24 h / COP
        self.assertAlmostEqual(doe.run_room(1.0, cap=2.0)['energy'], 2.0 * 24 / doe.hv.COP, places=9)

    def test_run_count_is_a_power_and_time_is_runs_times_t_run(self):
        table = doe.run_count_table()
        self.assertEqual([n for _, n, _ in table], [10 ** k for k in range(1, 7)])
        self.assertTrue(all(abs(t - n * 12.0) < 1e-6 for _, n, t in table))

    def test_timing_is_positive_and_consistent(self):
        runs, total, each = doe.timing(rs=(2.0, 3.0), caps=(4.0, 6.0))
        self.assertEqual(runs, 4)
        self.assertGreater(total, 0)
        self.assertAlmostEqual(each * runs, total, places=12)

    def test_latin_hypercube_has_one_point_per_stratum_on_every_axis(self):
        for k in (2, 5):
            pts = doe.latin_hypercube(16, k, random.Random(1))
            for axis in range(k):
                self.assertEqual(doe.strata_hit(pts, axis, 16), 16)
        self.assertLess(doe.strata_hit(doe.random_design(16, 2, random.Random(doe.SEED)), 0, 16), 16)

    def test_seed_reproduces_and_another_seed_differs(self):
        a = doe.design_hash(doe.latin_hypercube(16, 2, random.Random(doe.SEED)))
        self.assertEqual(a, doe.design_hash(doe.latin_hypercube(16, 2, random.Random(doe.SEED))))
        self.assertNotEqual(a, doe.design_hash(doe.latin_hypercube(16, 2, random.Random(doe.SEED + 1))))

    def test_lhs_estimates_the_mean_better_than_random_and_the_midpoint_grid_is_best_in_two_variables(self):
        est = doe.mean_estimates(n=16, reps=40, reference_m=12)
        self.assertLess(est['lhs']['rmse'], est['random']['rmse'])
        self.assertLess(abs(est['grid_err']), est['lhs']['rmse'])
        self.assertEqual(est['lhs']['hit'], 16.0)


class Sensitivity(unittest.TestCase):
    def test_first_rows_equal_chapter_33(self):
        scan = {int(e): (f, c) for e, _, f, c in sens.fd_errors() if e == int(e)}
        for row in read_csv(ROOT / 'data/identification/fd_step.csv'):
            h = float(row['relative_step'])
            if row['forward_rel_error']:
                e = round(-math.log10(h))
                self.assertAlmostEqual(scan[e][0] / float(row['forward_rel_error']), 1.0, places=2)
                self.assertAlmostEqual(scan[e][1] / float(row['central_rel_error']), 1.0, places=2)
            else:
                self.assertAlmostEqual(scan[12][1] / float(row['central_rel_error']), 1.0, places=2)

    def test_best_step_and_rounding_error(self):
        rows = sens.fd_errors()
        hc, ec = sens.best_step(rows, 3)
        hf, ef = sens.best_step(rows, 2)
        self.assertTrue(1e-7 < hc < 1e-4)
        self.assertTrue(1e-9 < hf < 1e-6)
        self.assertLess(ec, ef)
        small = [r for r in rows if r[1] <= 1e-12]
        self.assertTrue(all(r[3] > 1e3 * ec for r in small))        # rounding error dominates

    def test_closed_form_jacobian_matches_central_differences(self):
        self.assertLess(sens.jacobian_gap(), 1e-8)

    def test_morris_is_exact_for_linear_and_sees_interaction(self):
        summary, runs = sens.morris(lambda x: (3 * x[0] + 1 * x[1] + 0 * x[2],), 3, 6, random.Random(5))
        self.assertEqual(runs, 6 * 4)
        self.assertAlmostEqual(summary[0][0][0], 3.0, places=9)
        self.assertAlmostEqual(summary[1][0][0], 1.0, places=9)
        self.assertEqual(summary[2][0][0], 0.0)
        self.assertAlmostEqual(summary[0][0][1], 0.0, places=9)
        inter, _ = sens.morris(lambda x: (x[0] * x[1],), 2, 20, random.Random(5))
        self.assertGreater(inter[0][0][1], 0.05)

    def test_cop_does_not_change_the_deviation(self):
        low = doe.run_room(3.0, cop=2.0)
        high = doe.run_room(3.0, cop=4.0)
        self.assertEqual(low['dev'], high['dev'])
        self.assertAlmostEqual(low['energy'] / high['energy'], 2.0, places=9)


class Identification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ts = ident.sample_times()
        cls.y = ident.measure(random.Random(ident.SEED))

    def test_gauss_newton_converges_to_a_stationary_point(self):
        r = idf.gauss_newton(self.ts, self.y)
        self.assertLessEqual(r['iterations'], 10)
        self.assertFalse(r['diverged'])
        j = idf.jacobian(self.ts, r['g'], r['c'])
        res = [v - ident.response(t, r['c'], r['g']) for t, v in zip(self.ts, self.y)]
        grad = [sum(row[i] * e for row, e in zip(j, res)) for i in range(2)]
        self.assertLess(max(abs(g) for g in grad), 1e-6)             # J^T r = 0
        self.assertTrue(all(a >= b for a, b in zip([t[3] for t in r['trace']][3:], [t[3] for t in r['trace']][4:])))

    def test_three_parameter_form_equals_chapter_33(self):
        a = idf.gauss_newton_3(self.ts, self.y)
        b = ident.fit_1r1c(self.ts, self.y)
        self.assertAlmostEqual(a['g'] / b['g'], 1.0, places=6)
        self.assertAlmostEqual(a['c'] / b['c'], 1.0, places=6)
        self.assertEqual(f"{a['g']:.2f}", '100.69')
        self.assertEqual(f"{a['c']:.0f}", '992891')

    def test_far_start_diverges_without_damping_and_converges_with_it(self):
        plain = idf.gauss_newton(self.ts, self.y, start=idf.FAR_START)
        self.assertTrue(plain['diverged'])
        self.assertGreater(plain['trace'][1][3], plain['trace'][0][3])
        damped = idf.gauss_newton(self.ts, self.y, start=idf.FAR_START, damped=True)
        near = idf.gauss_newton(self.ts, self.y)
        self.assertFalse(damped['diverged'])
        self.assertAlmostEqual(damped['g'] / near['g'], 1.0, places=6)

    def test_condition_number_falls_with_the_window_and_matches_monte_carlo(self):
        rows = idf.window_table(self.ts, (1800, 3600, 7200, 14400, 21600))
        conds = [r['cond'] for r in rows]
        self.assertEqual(conds, sorted(conds, reverse=True))
        self.assertGreater(rows[0]['sd_g'], 1.0)                      # not identifiable from 1800 s
        mc = idf.monte_carlo(self.ts, n=300)
        self.assertLess(abs(mc['sd_g'] / rows[-1]['sd_g'] - 1), 0.15)
        self.assertLess(abs(mc['sd_c'] / rows[-1]['sd_c'] - 1), 0.15)

    def test_overfitting_in_the_time_ordered_split(self):
        s = idf.split_experiment(degrees=tuple(range(1, 9)))
        polys = [r for r in s['rows'] if r['model'].startswith('poly')]
        train = [r['train'] for r in polys]
        self.assertTrue(all(a >= b - 1e-9 for a, b in zip(train, train[1:])))
        best = min(polys, key=lambda r: r['valid'])
        self.assertEqual(best['model'], 'poly3')
        self.assertGreater(polys[-1]['valid'], 100 * s['rows'][-1]['valid'])
        self.assertEqual((s['n_train'], s['n_valid']), (19, 18))


class Search(unittest.TestCase):
    def test_golden_section_count_follows_the_theory(self):
        x, fx, n = sr.golden_section(lambda v: (v - 2.0) ** 2, 0.0, 10.0, 1e-6)
        self.assertAlmostEqual(x, 2.0, places=5)
        self.assertEqual(n, math.ceil(math.log(10.0 / 1e-6) / math.log(1 / sr.PHI)) + 2)

    def test_golden_section_on_the_sse_of_c(self):
        ts, y = sr.data()
        f = sr.sse_of_c(ts, y)
        x, fx, n = sr.golden_section(f, 2e5, 5e6, 1.0)
        self.assertEqual(n, math.ceil(math.log(4.8e6) / math.log(1 / sr.PHI)) + 2)
        self.assertLess(abs((f(x * (1 + 1e-6)) - f(x * (1 - 1e-6)))) / fx, 1e-6)   # stationary

    def test_bimodal_function_gives_different_minima_for_different_brackets(self):
        both = sr.golden_section(sr.bimodal, -2, 2, 1e-8)
        right = sr.golden_section(sr.bimodal, 0, 2, 1e-8)
        self.assertAlmostEqual(both[0], -1.3008, places=3)
        self.assertAlmostEqual(right[0], 1.1309, places=3)
        self.assertLess(both[1], right[1])

    def test_nelder_mead_finds_the_rosenbrock_minimum(self):
        x, fx, n, why = sr.nelder_mead(sr.rosenbrock, [-1.2, 1.0], [0.1, 0.1])
        self.assertEqual(why, 'converged')
        self.assertAlmostEqual(x[0], 1.0, places=6)
        self.assertAlmostEqual(x[1], 1.0, places=6)

    def test_scaling_changes_the_evaluations_but_not_the_answer(self):
        ts, y = sr.data()
        raw = sr.nelder_mead(lambda g, c: idf.sse_gc(ts, y, g, c), [60.0, 1.6e6], [1.0, 1.0])
        logd = sr.nelder_mead(lambda a, b: idf.sse_gc(ts, y, math.exp(a), math.exp(b)), [math.log(60.0), math.log(1.6e6)], [0.1, 0.1])
        gn = idf.gauss_newton(ts, y)
        self.assertLess(logd[2], raw[2])
        self.assertAlmostEqual(raw[0][0] / gn['g'], 1.0, places=5)
        self.assertAlmostEqual(math.exp(logd[0][1]) / gn['c'], 1.0, places=5)
        self.assertLess(gn['iterations'], logd[2] / 10)

    def test_adaptive_solver_error_follows_the_tolerance(self):
        ts, y = sr.data()
        errors = [sr.objective_noise(ts, y, tol, n=11) for tol in (1e-3, 1e-5, 1e-7)]
        self.assertTrue(errors[0] > errors[1] > errors[2])
        # an adaptive solution agrees with the closed form to the order of the tolerance
        c = ident.C
        sol = sr.adaptive_response(ts, c, ident.G, 1e-8)
        self.assertLess(max(abs(a - ident.response(t, c, ident.G)) for t, a in zip(ts, sol)), 1e-5)

    def test_fine_tolerance_lets_the_difference_gradient_get_worse_at_small_steps(self):
        ts, y = sr.data()
        errs, ref = sr.gradient_errors(ts, y, tols=(1e-9,), steps=(1e-4, 1e-10))
        self.assertGreater(errs[1e-9][1], 100 * errs[1e-9][0])


class GradientMethods(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ts, cls.y = gd.data()
        cls.f, cls.grad = staticmethod(gd.sse_log(cls.ts, cls.y)), staticmethod(gd.grad_exact(cls.ts, cls.y))
        cls.gn = idf.gauss_newton(cls.ts, cls.y)

    def test_closed_form_gradient_matches_the_central_difference(self):
        x = gd.START_LOG
        exact = self.grad(*x)
        fd = gd.grad_fd(self.f, 1e-6)(*x)
        for a, b in zip(exact, fd):
            self.assertLess(abs(a - b) / abs(a), 1e-6)

    def test_every_method_reaches_the_gauss_newton_solution_from_both_starts(self):
        for method in ('steepest', 'newton', 'bfgs'):
            for start in (gd.START_LOG, gd.FAR_LOG):
                r = gd.minimize(self.f, self.grad, start, method)
                self.assertEqual(r['stopped'], 'converged', (method, start))
                self.assertAlmostEqual(math.exp(r['x'][0]) / self.gn['g'], 1.0, places=5)
                self.assertAlmostEqual(math.exp(r['x'][1]) / self.gn['c'], 1.0, places=5)
        for start in (gd.START_LOG, gd.FAR_LOG):
            r = gd.levenberg_marquardt(self.ts, self.y, start)
            self.assertEqual(r['stopped'], 'converged')
            self.assertAlmostEqual(math.exp(r['x'][1]) / self.gn['c'], 1.0, places=5)

    def test_iterations_are_ordered_and_the_far_start_breaks_plain_gauss_newton_only(self):
        it = {m: gd.minimize(self.f, self.grad, gd.START_LOG, m)['iterations'] for m in ('steepest', 'newton', 'bfgs')}
        self.assertLess(it['newton'], it['bfgs'])
        self.assertLess(it['bfgs'] * 5, it['steepest'])
        newton = gd.minimize(self.f, self.grad, gd.START_LOG, 'newton')
        self.assertGreater(newton['g_evals'], 4 * newton['iterations'])      # the finite difference Hessian costs 4 gradients per iteration
        self.assertTrue(idf.gauss_newton(self.ts, self.y, start=idf.FAR_START)['diverged'])

    def test_unscaled_steepest_descent_does_not_converge_but_log_variables_do(self):
        raw_f = lambda g, c: idf.sse_gc(self.ts, self.y, g, c)
        raw_grad = lambda g, c: [self.grad(math.log(g), math.log(c))[0] / g, self.grad(math.log(g), math.log(c))[1] / c]
        r = gd.minimize(raw_f, raw_grad, (60.0, 1.6e6), 'steepest', max_iter=300)
        self.assertEqual(r['stopped'], 'max_iter')
        self.assertLess(r['x'][0], 60.0)
        self.assertEqual(gd.minimize(self.f, self.grad, gd.START_LOG, 'steepest')['stopped'], 'converged')

    def test_steepest_descent_rate_follows_the_eigenvalue_ratio(self):
        r = gd.minimize(self.f, self.grad, gd.START_LOG, 'bfgs')
        big, small = idf.eig2(gd.fd_hessian(self.grad, r['x']))
        kappa = big / small
        self.assertTrue(10.0 < kappa < 15.0)                        # about the squared condition number (3.6) of L1-3
        tr = gd.minimize(self.f, self.grad, gd.START_LOG, 'steepest')['trace']
        late = [b / a for a, b in zip(tr[60:90], tr[61:91])]
        self.assertLess(statistics.fmean(late), 1.0)

    def test_tiny_difference_step_never_meets_the_stopping_rule(self):
        ok = gd.fd_bfgs(self.ts, self.y, None, 1e-6)
        bad = gd.fd_bfgs(self.ts, self.y, None, 1e-10)
        self.assertEqual((ok['stopped'], bad['stopped']), ('converged', 'max_iter'))
        self.assertAlmostEqual(math.exp(bad['x'][1]) / self.gn['c'], 1.0, places=5)     # the answer is right, the stop is not
        self.assertEqual(ok['evals'], ok['f_evals'] + 4 * ok['g_evals'])

    def test_coarse_tolerance_moves_the_minimum(self):
        coarse = gd.fd_bfgs(self.ts, self.y, 1e-3, 1e-6)
        fine = gd.fd_bfgs(self.ts, self.y, 1e-5, 1e-6)
        shift = lambda r: abs(math.exp(r['x'][1]) / self.gn['c'] - 1.0)
        self.assertGreater(shift(coarse), 5 * shift(fine))


class GlobalMethods(unittest.TestCase):
    def test_rastrigin_minima(self):
        self.assertEqual(go.rastrigin(0.0, 0.0), 0.0)
        self.assertAlmostEqual(go.local_search(go.rastrigin, [1.0, 0.1])[1], 0.99496, places=4)    # the best local minimum
        self.assertLess(go.local_search(go.rastrigin, [0.2, -0.1])[1], 1e-6)

    def test_the_same_seed_gives_the_same_trial_and_another_seed_another(self):
        run = lambda seed: go.differential_evolution(go.rastrigin, 2, 20, 600, random.Random(seed))
        self.assertEqual(run(go.SEED), run(go.SEED))
        self.assertNotEqual(run(go.SEED)[0][0], run(go.SEED + 1)[0][0])

    def test_a_failed_trial_can_be_reproduced_from_its_seed(self):
        fail = go.failing_seed()
        self.assertEqual(fail['seed'], 177)
        self.assertGreater(fail['f'], go.SUCCESS)
        self.assertEqual(fail['f'], fail['again'])

    def test_differential_evolution_beats_the_multistart_at_the_same_budget_and_is_not_certain(self):
        de = go.trials(go._de(2, 20, 1000), reps=60)
        ms = go.trials(go._multistart(2, 1000), reps=60)
        one = go.trials(go._one_start(2), reps=60)
        self.assertGreater(de['success'], 0.9)
        self.assertLess(de['success'], 1.0 + 1e-9)
        self.assertLess(ms['success'], 0.3)
        self.assertLess(one['success'], ms['success'] + 0.2)
        self.assertGreater(de['success'], ms['success'] + 0.5)

    def test_the_budget_is_respected(self):
        _, used, _ = go.differential_evolution(go.rastrigin, 2, 20, 500, random.Random(1))
        self.assertLessEqual(used, 500)
        _, used, _ = go.multistart(go.rastrigin, 2, 300, random.Random(1))
        self.assertLessEqual(used, 300 + 10)

    def test_the_room_sum_of_squares_has_one_valley(self):
        rows = go.room_multistart(6)
        self.assertLess(max(r['c'] for r in rows) / min(r['c'] for r in rows) - 1.0, 1e-5)
        self.assertLess(max(r['sse'] for r in rows) - min(r['sse'] for r in rows), 1e-9)


class MonteCarlo(unittest.TestCase):
    def test_seed_34_and_1000_runs_are_the_numbers_of_chapter_33(self):
        s = sorted(mc.gain_samples(1000, random.Random(mc.CH33_SEED)))
        row = {r['case']: r for r in read_csv(ROOT / 'data/identification/gain_propagation.csv')}['Monte Carlo 2.5 / 97.5 %']
        self.assertEqual(f'{mc.percentile(s, 0.025):.3f}', row['g_low'])
        self.assertEqual(f'{mc.percentile(s, 0.975):.3f}', row['g_high'])
        std = {r['case']: r for r in read_csv(ROOT / 'data/identification/gain_propagation.csv')}['standard uncertainty']
        self.assertEqual(f'{statistics.stdev(s):.4f}', std['g_high'])

    def test_exact_moments_agree_with_a_large_sample(self):
        s = mc.gain_samples(200000, random.Random(5))
        self.assertAlmostEqual(statistics.fmean(s), mc.exact_mean_gain(), delta=5 * mc.exact_std() / math.sqrt(200000))
        self.assertAlmostEqual(statistics.stdev(s) / mc.exact_std(), 1.0, delta=0.01)
        self.assertAlmostEqual(mc.exact_std(), 0.0589, places=4)

    def test_error_falls_as_one_over_root_n(self):
        rows, sigma = mc.error_table(sizes=(10, 100, 1000), reps=120)
        for r in rows:
            self.assertAlmostEqual(r['rmse'] / r['theory'], 1.0, delta=0.25)
        self.assertAlmostEqual(rows[0]['rmse'] / rows[2]['rmse'], 10.0, delta=3.0)         # 100 times the draws, a tenth of the error
        self.assertTrue(rows[0]['sd_scatter'] > rows[1]['sd_scatter'] > rows[2]['sd_scatter'])

    def test_distribution_assumption_changes_the_extremes_more_than_the_interval(self):
        u, n, n2 = mc.distribution_table(n=5000)
        self.assertAlmostEqual(u['std'], n['std'], delta=0.003)
        self.assertLess((n['hi'] - n['lo']) / (u['hi'] - u['lo']), 1.2)
        self.assertGreater((n['max'] - n['min']) / (u['max'] - u['min']), 1.3)
        self.assertLess(u['max'], 1.2 + 1e-9)                       # the uniform input is bounded: 2.2 / (2 * 0.98) at most
        self.assertLess(n2['std'], u['std'])

    def test_first_order_propagation_holds_for_small_input_error_and_fails_for_large(self):
        small, mid, big = mc.linearisation_table(n=40000)
        self.assertAlmostEqual(small['linear'] / small['exact'], 1.0, delta=1e-3)
        self.assertGreater(1.0 - big['linear'] / big['exact'], 0.15)
        self.assertGreater(big['shift'], 0.05)
        self.assertAlmostEqual(big['mc'] / big['exact'], 1.0, delta=0.02)


class CostAndReproducibility(unittest.TestCase):
    def test_wall_time_and_cpu_time(self):
        self.assertEqual(cost.wall_time(1000, 12.0, 16), 63 * 12.0)
        self.assertEqual(cost.wall_time(1000, 12.0, 1), cost.cpu_time(1000, 12.0))
        self.assertEqual(cost.wall_time(10, 1.0, 4, overhead=2.0), 5.0)
        self.assertLess(cost.cpu_time(1000, 12.0) / cost.wall_time(1000, 12.0, 16), 16.0)

    def test_the_record_is_the_file_and_has_one_row_per_run(self):
        text = cost.run_records()
        self.assertEqual(text.encode('utf-8'), (ROOT / 'data/optimization/run_records.csv').read_bytes())
        self.assertEqual(len(text.splitlines()), 17)
        self.assertEqual(text.splitlines()[0], cost.HEADER)
        self.assertEqual(cost.results_hash(text), cost.results_hash(cost.run_records()))
        self.assertNotEqual(cost.results_hash(text), cost.results_hash(cost.run_records(seed=cost.SEED + 1)))

    def test_a_failed_run_is_a_row_not_an_exception(self):
        rows = cost.run_records(bad=3).splitlines()
        self.assertTrue(rows[4].startswith('3,129,') and ',error,,,' in rows[4])
        self.assertEqual(sum(',error,' in r for r in rows), 1)
        self.assertNotEqual(cost.results_hash(cost.run_records()), cost.results_hash(cost.run_records(bad=3)))

    def test_the_hash_does_not_depend_on_the_process_or_the_hash_seed(self):
        code = ("import sys; sys.path.insert(0, 'src/Python/optimization'); import cost; print(cost.results_hash(cost.run_records()))")
        seen = set()
        for hash_seed in ('0', '1'):
            out = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True, check=True,
                                 env={**os.environ, 'PYTHONHASHSEED': hash_seed})
            seen.add(out.stdout.strip())
        self.assertEqual(seen, {cost.results_hash(cost.run_records())})

    def test_set_iteration_order_of_strings_depends_on_the_hash_seed(self):
        code = "print(''.join(set('abcdefghijkl')))"
        orders = {subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, check=True,
                                 env={**os.environ, 'PYTHONHASHSEED': h}).stdout for h in ('1', '2', '3')}
        self.assertGreater(len(orders), 1)

    def test_summation_order_changes_the_last_digits_and_fsum_is_the_reference(self):
        sums, exact = cost.sum_by_workers()
        values = [t for _, t, _ in sums]
        self.assertGreater(len(set(values)), 1)
        for t in values:
            self.assertLess(abs(t - exact) / abs(exact), 1e-12)

    def test_the_pool_gives_the_serial_result(self):
        n, t_serial, t_pool, t_start = cost.timing(tasks=[(2.0, 4.0), (3.0, 5.0), (4.0, 6.0), (5.0, 3.0)], workers=2)
        self.assertEqual(n, 4)
        self.assertGreater(t_start, 0.0)


class PagesMatchTheOutput(unittest.TestCase):
    """The figure module is built once for the class (about 25 s): both tests read the same build.  Nothing in the numbers changes."""

    @classmethod
    def setUpClass(cls):
        cls.module = bf.load_module(ROOT / 'src/Python/figures/fig_optimization.py')
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.out = Path(cls.tmp.name)
        cls.values = bf.build_module(cls.module, cls.out)

    def test_numbers_in_the_pages_are_the_output_of_the_experiments(self):
        module, values = self.module, self.values
        self.assertEqual(bf.contract_errors(module), [])
        self.assertEqual(bf.claim_errors(module, values), [])
        for p in sorted(self.out.iterdir()):
            self.assertEqual(p.read_bytes(), (ROOT / 'data/optimization' / p.name).read_bytes(), p.name)
        claims = module.CLAIMS(values)
        self.assertEqual(len(claims), len(set(claims)))

    def test_a_changed_number_in_a_page_is_reported(self):
        text = ''.join(p.read_text(encoding='utf-8') for p in sorted(PAGES.glob('l1-*.md')))
        self.assertEqual(bf.missing_claims(self.module.CLAIMS(self.values), text), [])
        broken = text.replace('| 3 | 102.75 | 984313 |', '| 3 | 102.76 | 984313 |')
        self.assertNotEqual(broken, text)
        self.assertTrue(bf.missing_claims(self.module.CLAIMS(self.values), broken))


if __name__ == '__main__':
    unittest.main()
