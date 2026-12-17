"""最適化の掘り下げ資料 L2-9（制約の実務）・L1-12（停止基準・単位・初期値）・L1-13（同定の妥当性確認）・L3-9（並列評価）・L2-10（最適実験計画）・L2-11（不確かさのもとでの最適化）の実験の性質（S157）。
標準ライブラリだけ、通信しない。

対象: src/Python/optimization/{constraints,startstop,validate,parallel,oed,robust}.py と src/Python/figures/fig_optimization_extra_a.py。
ページの数字は、build が書いた data/optimization-extra-a/claims.json の文字列が 6 ページに入っていること、と CSV の性質で見る（build は約 1 分かかるので、ここでは回さない。
data が新しいことは scripts/build_figures.py --check と tests/test_book_figures.py が見る）。ここでの試験は 30 秒以内に収める。
並列の実測の時間は機械に依存するので、照合しない（結果が逐次と一致すること、評価の回数、待つ回数だけを見る）。
"""
import csv
import functools
import json
import math
import multiprocessing
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))

import constraints  # noqa: E402
import doe  # noqa: E402
import gpbo  # noqa: E402
import kkt  # noqa: E402
import mpcday  # noqa: E402
import oed  # noqa: E402
import parallel  # noqa: E402
import robust  # noqa: E402
import search  # noqa: E402
import startstop  # noqa: E402
import validate  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

DATA = ROOT / 'data/optimization-extra-a'
OPT = ROOT / 'book/deep-dive/optimization'
PAGES = tuple(OPT / n for n in ('l2-9-constraints.md', 'l1-12-stop-scale-start.md', 'l1-13-validate-fit.md', 'l3-9-parallel.md', 'l2-10-experiment-design.md', 'l2-11-uncertain-opt.md'))


def read_csv(name):
    with (DATA / name).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


class Constraints(unittest.TestCase):
    def test_guess_check_fix_finds_the_active_set_and_the_kkt_point(self):
        cons = constraints.constraints()
        sub = {n: cons[n] for n in ('circle', 'xcap', 'ylow')}
        rounds, ok = constraints.guess_check_fix(sub)
        self.assertTrue(ok)
        last = rounds[-1]
        self.assertEqual(sorted(last['active']), ['circle', 'xcap'])
        self.assertTrue(all(v > 0 for v in last['lam'].values()))
        self.assertAlmostEqual(last['x'][0], 0.7, places=12)
        self.assertAlmostEqual(last['x'][1], math.sqrt(1 - 0.49), places=12)
        x, lam, res, _ = constraints.equality_solve(cons, ['circle'], (1.0, 1.0))
        ref_x, ref_lam, _ = kkt.reference()
        self.assertAlmostEqual(lam['circle'], ref_lam, places=9)            # the equality problem is L2-2's P
        self.assertAlmostEqual(x[0], ref_x[0], places=9)

    def test_a_loose_constraint_is_dropped_and_a_weak_one_is_kept(self):
        for cx, active in ((0.83, False), (0.8, True)):
            c = constraints.constraints(cx)
            rounds, ok = constraints.guess_check_fix({n: c[n] for n in ('circle', 'xcap', 'ylow')})
            self.assertTrue(ok)
            self.assertEqual('xcap' in rounds[-1]['active'], active, cx)

    def test_penalty_violation_shrinks_like_one_over_mu_only_when_feasible(self):
        feas = [constraints.penalty_solution(['circle'], mu)[1]['circle'] for mu in (1e3, 1e4)]
        infe = [max(constraints.penalty_solution(['circle', 'line'], mu)[1].values()) for mu in (1e3, 1e4)]
        self.assertAlmostEqual(feas[0] / feas[1], 10.0, delta=0.2)
        self.assertAlmostEqual(1e4 * feas[1], kkt.reference()[1], delta=2e-3)        # mu * violation -> the multiplier of L2-2
        self.assertGreater(infe[1], 0.9 * infe[0])                                   # the violation stops shrinking
        self.assertGreater(infe[1], 0.4)

    def test_the_unit_of_a_constraint_scales_the_violation_by_one_over_s_squared(self):
        v = {s: constraints.penalty_solution(['circle'], 100.0, scale=s)[1]['circle'] for s in (1.0, 10.0)}
        self.assertAlmostEqual(v[1.0] / v[10.0], 100.0, delta=2.0)

    def test_the_room_active_set_matches_l22(self):
        room = kkt.Room()
        rounds, q, ok, up, low, nu = constraints.room_active_set(room, 6.0)
        self.assertTrue(ok)
        self.assertEqual((len(up), len(low)), (32, 0))
        self.assertAlmostEqual(rounds[-1]['cost'], 14.3191, places=3)              # L2-2 and L3-4
        self.assertAlmostEqual(sum(nu.values()), 15.2266, places=2)
        self.assertTrue(all(0.0 <= v <= 6.0 + 1e-9 for v in q))

    def test_the_minimum_cap_is_the_boundary_of_feasibility(self):
        room = kkt.Room()
        for t_min in (19.0, 20.5):
            cap = constraints.minimum_cap(room, t_min)
            for c, expect in ((cap + 1e-4, True), (cap - 1e-4, False)):
                temps = constraints.room_temperature(room, [c] * room.n)
                low = min(v for k, v in enumerate(temps) if 8.0 <= (k + 1) * room.dt <= 18.0)
                self.assertEqual(low >= t_min, expect)
        self.assertAlmostEqual(constraints.minimum_cap(room, 21.0), 6.05, places=2)

    def test_room_temperature_matches_the_cost_of_the_quadratic_form(self):
        room = kkt.Room()
        q = [3.0 + math.sin(k) for k in range(room.n)]
        t = constraints.room_temperature(room, q)
        direct = room.dt * sum((v - 21.0) ** 2 + 0.002 * x * x for v, x in zip(t, q))
        self.assertAlmostEqual(direct, room.cost(q), places=8)


class StopScaleStart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ts, cls.y = search.data()

    def test_the_gradient_rule_stops_closer_to_the_minimum_than_the_step_and_change_rules(self):
        hist = startstop.descent_history(self.ts, self.y, iterations=130)
        table = {r['rule']: r for r in startstop.stop_table(hist, 1e-6)}
        self.assertLess(table['gradient']['error'], table['step']['error'])
        self.assertLess(table['step']['error'], table['f change']['error'])
        self.assertLess(table['f change']['iteration'], table['step']['iteration'])
        self.assertLess(table['step']['iteration'], table['gradient']['iteration'])
        self.assertGreater(table['f change']['error'], 1e-5)              # 'the objective barely moves' is not 'arrived'

    def test_a_relative_tolerance_does_not_depend_on_the_unit_of_the_objective(self):
        rows = {r['scale']: r for r in startstop.unit_study(self.ts, self.y, scales=(1e-2, 1.0, 1e2))}
        self.assertEqual({r['rel_iter'] for r in rows.values()}, {11})
        self.assertTrue(all(r['rel_err'] < 1e-6 for r in rows.values()))
        self.assertLessEqual(rows[1.0]['abs_iter'], 14)

    def test_damped_gauss_newton_succeeds_from_every_start_and_the_plain_one_does_not(self):
        out = startstop.start_study(self.ts, self.y)
        self.assertEqual((len(out['gn']['fail']), len(out['gn-damped']['fail']), len(out['nelder-mead']['fail'])), (17, 0, 0))
        self.assertEqual(len(out['bfgs']['fail']), 3)
        self.assertIn((500.0, 1.0e6), out['gn']['fail'])
        self.assertNotIn((100.0, 1.0e6), out['gn']['fail'])                   # the start of the data itself works

    def test_csv_agrees(self):
        stop = {r['tolerance']: r for r in read_csv('stop_rules.csv')}
        self.assertLess(float(stop['1e-06']['gradient_error']), float(stop['1e-06']['step_error']))
        units = {r['scale']: r for r in read_csv('stop_units.csv')}
        self.assertEqual(units['10000']['abs_iter'], '1000')                  # never stops by the absolute tolerance
        grid = {r['method']: r for r in read_csv('start_grid.csv')}
        self.assertEqual((grid['gn']['succeeded'], grid['gn']['failed']), ('32', '17'))


class Validation(unittest.TestCase):
    def test_diagnostics_of_white_and_correlated_series(self):
        rng = random.Random(1)
        white = [rng.random() - 0.5 for _ in range(400)]
        d = validate.diagnostics(white)
        self.assertLess(abs(d['r1']), 0.15)
        self.assertAlmostEqual(d['dw'], 2.0 * (1.0 - d['r1']), delta=0.05)
        slow = [math.sin(0.2 * k) for k in range(400)]
        s = validate.diagnostics(slow)
        self.assertGreater(s['r1'], 0.9)
        self.assertLess(s['dw'], 0.2)
        self.assertAlmostEqual(validate.diagnostics([(-1.0) ** k * 0.5 for k in range(100)])['r1'], -1.0, delta=0.05)

    def test_a_tiny_lag_is_the_exact_response(self):
        for t in (600.0, 3600.0, 21600.0):
            self.assertAlmostEqual(validate.response(t, 0.01), validate.response(t, 0.0), delta=1e-4)
        self.assertAlmostEqual(validate.response(0.0, 300.0), validate.ident.TOUT, places=9)
        self.assertLess(validate.response(21600.0, 600.0), validate.response(21600.0, 0.0))

    def test_folds_cover_each_sample_once(self):
        for blocked in (True, False):
            idx = sorted(i for f in validate.folds(37, 4, blocked) for i in f)
            self.assertEqual(idx, list(range(37)))
        self.assertEqual(validate.folds(37, 4, True)[0], list(range(10)))
        self.assertEqual(validate.folds(37, 4, False)[1][:3], [1, 5, 9])

    def test_a_wrong_structure_is_flagged_and_the_intervals_miss(self):
        exact, lagged = validate.study(0.0, n=40), validate.study(300.0, n=40)
        self.assertLess(exact['flag_dw'], 0.15)
        self.assertGreater(lagged['flag_dw'], 0.6)
        self.assertLess(lagged['median_dw'], 1.5)
        self.assertGreater(exact['cover_g'], 0.8)
        self.assertLess(lagged['cover_g'], 0.3)
        self.assertLess(lagged['median_g'], 100.0)

    def test_csv_agrees(self):
        rows = {r['lag_s']: r for r in read_csv('valid_residuals.csv')}
        self.assertLess(float(rows['0']['share_flagged_by_r1']), 0.1)
        self.assertGreaterEqual(float(rows['0']['coverage_G']), 0.9)
        self.assertEqual(float(rows['600']['share_flagged_by_r1']), 1.0)
        self.assertLess(float(rows['300']['median_rms_k']), 1.4 * 0.115)         # the RMS alone barely shows the wrong structure
        self.assertAlmostEqual(float(rows['0']['mean_excess_kurtosis']), -1.2, delta=0.2)   # uniform noise
        cv = {r['model']: r for r in read_csv('valid_cv.csv')}
        self.assertGreater(float(cv['poly6']['blocked_rms_k']), 10 * float(cv['poly6']['interleaved_rms_k']))
        self.assertLess(float(cv['1R1C']['blocked_rms_k']), 0.2)
        self.assertLess(float(cv['1R1C']['interleaved_rms_k']), 0.2)


class Parallel(unittest.TestCase):
    def test_deferred_de_gives_the_same_result_with_a_pool_as_with_map(self):
        f = functools.partial(parallel.saa_cost_n, 5)
        serial = parallel.de(f, parallel.BOUNDS, 6, 3, 157, mapper=map)
        with multiprocessing.Pool(2) as pool:
            pooled = parallel.de(f, parallel.BOUNDS, 6, 3, 157, mapper=pool.map)
        self.assertEqual(serial, pooled)
        self.assertEqual(serial[2], 6 * 4)                                        # pop * (generations + 1) evaluations
        self.assertEqual(len(serial[3]), 4)
        self.assertEqual(serial[3], sorted(serial[3], reverse=True))              # the best never gets worse

    def test_immediate_and_deferred_differ_and_are_both_deterministic(self):
        f = gpbo.rastrigin_unit
        a = parallel.de(f, [(0.0, 1.0)] * 2, 8, 6, 5, deferred=False)
        b = parallel.de(f, [(0.0, 1.0)] * 2, 8, 6, 5, deferred=True)
        self.assertEqual(a, parallel.de(f, [(0.0, 1.0)] * 2, 8, 6, 5, deferred=False))
        self.assertNotEqual(a[1], b[1])
        self.assertEqual(a[2], b[2])

    def test_batch_bayesian_optimization_counts_rounds_and_evaluations(self):
        for batch, rounds in ((1, 9), (4, 3)):
            rng = random.Random(3)
            raw, r = parallel.bayes_opt_batch(gpbo.room_unit, 13, rng, gpbo.grid_candidates(2), batch)
            self.assertEqual(len(raw), 13)
            self.assertEqual(r, rounds)
        a = parallel.bayes_opt_batch(gpbo.room_unit, 13, random.Random(3), gpbo.grid_candidates(2), 4)
        self.assertEqual(a, parallel.bayes_opt_batch(gpbo.room_unit, 13, random.Random(3), gpbo.grid_candidates(2), 4))

    def test_the_heavy_objective_is_the_mean_of_robust_day_costs(self):
        x = (5.0, math.log10(0.002))
        mean = sum(robust.day(5.0, r)[0] for r in parallel._R) / len(parallel._R)
        self.assertAlmostEqual(parallel.saa_cost(x), mean, delta=1e-6 * mean)

    def test_csv_agrees(self):
        eq = {r['quantity']: r['value'] for r in read_csv('par_equal.csv')}
        self.assertEqual((eq['evaluations'], eq['pool_result_identical']), ('60', '1'))
        bo = read_csv('par_bo.csv')
        self.assertEqual({(r['batch'], r['rounds']) for r in bo}, {('1', '32'), ('4', '9')})
        believer = {(r['problem'], r['believer']): float(r['median']) for r in bo if r['batch'] == '4'}
        self.assertLess(believer[('rastrigin', '1')], believer[('rastrigin', '0')])      # filling with the believer beats the top 4


class ExperimentDesign(unittest.TestCase):
    def test_the_jacobian_is_the_closed_form_sensitivity_for_a_constant_input(self):
        j = oed.jacobian(oed.constant(1500.0), oed.ident.G, oed.ident.C)
        for k in (1, 6, 36):
            exact = oed.ident.sensitivities(600.0 * k)
            self.assertAlmostEqual(j[k][0], exact[0], delta=1e-6 * abs(exact[0]))
            self.assertAlmostEqual(j[k][1], exact[1], delta=1e-6 * abs(exact[1]))

    def test_double_power_halves_the_standard_deviation_and_keeps_the_condition_number(self):
        a, b = oed.criteria(oed.constant(1500.0)), oed.criteria(oed.constant(3000.0))
        self.assertAlmostEqual(a['sd_g'] / b['sd_g'], 2.0, places=6)
        self.assertAlmostEqual(a['cond'], b['cond'], places=6)
        self.assertAlmostEqual(a['sd_g'], 0.0066, delta=2e-4)                 # L1-3's prediction for the 6 h step (0.66 %)

    def test_a_pulse_beats_a_constant_input_of_the_same_energy(self):
        const, pulse = oed.criteria(oed.constant(1500.0)), oed.criteria(oed.pulse(3000.0, 3.0))
        self.assertEqual(sum(oed.constant(1500.0)), sum(oed.pulse(3000.0, 3.0)))
        self.assertLess(pulse['sd_g'], const['sd_g'] / 2.0)
        self.assertLess(pulse['cond'], const['cond'])
        self.assertEqual(oed.square(21600.0), oed.pulse(3000.0, 3.0))
        rows, best = oed.period_scan()
        self.assertEqual(best, 21600)
        short = [r for r in rows if r['period'] <= 2400]
        self.assertTrue(all(r['sd_g'] > 0.85 * const['sd_g'] for r in short))        # fast switching is averaged by the room

    def test_the_pulse_length_has_an_interior_optimum(self):
        rows = oed.length_table()
        sd = [r['sd_g'] for r in rows]
        self.assertEqual(sd.index(min(sd)), 3)                                    # 4 hours

    def test_prediction_matches_a_fit_of_noisy_data(self):
        q = oed.pulse(3000.0, 3.0)
        pred = oed.criteria(q)
        mc = oed.monte_carlo(q, n=60)
        self.assertAlmostEqual(mc['sd_g'] / pred['sd_g'], 1.0, delta=0.25)
        self.assertAlmostEqual(mc['sd_c'] / pred['sd_c'], 1.0, delta=0.25)
        rows = {r['design']: r for r in read_csv('oed_montecarlo.csv')}
        for r in rows.values():
            self.assertAlmostEqual(float(r['mc_sd_G_pct']) / float(r['predicted_sd_G_pct']), 1.0, delta=0.15)
            self.assertAlmostEqual(float(r['mc_sd_C_pct']) / float(r['predicted_sd_C_pct']), 1.0, delta=0.15)


class Uncertainty(unittest.TestCase):
    def test_the_day_is_the_chapter_36_loop(self):
        r = doe.run_room(3.0)
        e, dev, sq = mpcday.day(robust.W, robust.W, 3.0)
        self.assertAlmostEqual(e, r['energy'], delta=1e-6 * e)
        j, s2 = robust.day(6.0, 3.0)
        self.assertAlmostEqual(j, robust.KAPPA * 6.0 + mpcday.PRICE * e + mpcday.LAMBDA * sq, places=6)
        self.assertAlmostEqual(s2, sq, places=9)

    def test_the_best_cap_falls_as_the_insulation_improves(self):
        best = [min(robust.CAPS, key=lambda c: robust.day(c, r)[0]) for r in (2.0, 3.0, 4.0)]
        self.assertGreater(best[0], best[1])
        self.assertGreater(best[1], best[2])
        self.assertEqual(best, [7.25, 5.0, 3.75])

    def test_the_four_rules_choose_in_the_expected_order(self):
        sample = robust.scenarios(20, robust.SEED)
        caps = {rule: robust.choose(sample, rule) for rule in ('nominal', 'mean', 'worst', 'chance')}
        self.assertLess(caps['nominal'], caps['mean'])
        self.assertLess(caps['mean'], caps['chance'])
        self.assertLessEqual(caps['chance'], caps['worst'])
        test = robust.scenarios(300, robust.SEED + 1)
        within = {rule: robust.evaluate(cap, test)['within'] for rule, cap in caps.items()}
        self.assertLess(within['nominal'], within['mean'])
        self.assertGreater(within['chance'], 0.85)

    def test_csv_agrees(self):
        rows = {r['rule']: r for r in read_csv('rob_rules.csv')}
        self.assertGreater(float(rows['nominal']['p95_cost']), float(rows['mean']['p95_cost']))
        self.assertGreater(float(rows['nominal']['worst_cost']), float(rows['worst']['worst_cost']))
        self.assertGreater(float(rows['worst']['mean_cost']), float(rows['mean']['mean_cost']))      # robustness costs on average
        self.assertAlmostEqual(float(rows['nominal']['mean_cost']), float(rows['mean']['mean_cost']), delta=0.01 * float(rows['mean']['mean_cost']))
        size = {int(r['n']): r for r in read_csv('rob_sample_size.csv')}
        width = lambda n: float(size[n]['max_cap_kw']) - float(size[n]['min_cap_kw'])
        self.assertGreater(width(5), 2 * width(40))
        self.assertLess(abs(float(size[5]['median_out_of_sample_mean_cost']) - float(size[100]['median_out_of_sample_mean_cost'])), 10.0)


class DataAndPages(unittest.TestCase):
    def test_the_data_folder_has_the_files(self):
        names = {p.name for p in DATA.iterdir()}
        for n in ('README.md', 'claims.json', 'cons_infeasible.csv', 'cons_min_cap.csv', 'cons_rounds_p.csv', 'cons_rounds_room.csv', 'cons_caps.csv', 'cons_weak.csv', 'cons_scale.csv',
                  'stop_rules.csv', 'stop_units.csv', 'start_grid.csv', 'start_map_gn.csv', 'valid_residuals.csv', 'valid_cv.csv', 'par_de.csv', 'par_bo.csv', 'par_equal.csv',
                  'oed_designs.csv', 'oed_periods.csv', 'oed_energy.csv', 'oed_length.csv', 'oed_montecarlo.csv', 'rob_rules.csv', 'rob_sample_size.csv', 'rob_by_r.csv'):
            self.assertIn(n, names)
        self.assertEqual(len(names), 26)
        readme = (DATA / 'README.md').read_text(encoding='utf-8')
        self.assertIn('not here', readme)                                         # wall clock times are deliberately not in data/

    def test_every_claim_is_in_the_six_pages(self):
        import build_figures
        claims = json.loads((DATA / 'claims.json').read_text(encoding='utf-8'))
        self.assertGreater(len(claims), 100)
        texts = ''.join(p.read_text(encoding='utf-8') for p in PAGES)
        self.assertEqual(build_figures.missing_claims(claims, texts), [])

    def test_the_pages_are_within_the_length_and_say_what_was_not_run(self):
        for p in PAGES:
            n = prose_chars(p.read_text(encoding='utf-8'))
            self.assertTrue(2500 <= n <= 4000, f'{p.name}: {n}')
        parallel_page = (OPT / 'l3-9-parallel.md').read_text(encoding='utf-8')
        self.assertIn('FMU を複数のプロセスで並列に動かした時間は、この教材では測っていません（未実行）', parallel_page)
        self.assertNotIn('time.sleep', parallel_page)

    def test_the_pages_say_jacobian_in_katakana(self):
        for p in PAGES:
            self.assertNotIn('Jacobian', p.read_text(encoding='utf-8'), p.name)
        self.assertIn('ヤコビアン', (OPT / 'l2-10-experiment-design.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
