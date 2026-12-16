"""最適化の掘り下げ資料 L2-5（ベイズ推定）・L2-6（ガウス過程とベイズ最適化）・L2-8（NSGA-II）の実験の性質（S142）。標準ライブラリだけ、通信しない。

対象: src/Python/optimization/{bayes,gpbo,nsga2,mpcday}.py と src/Python/figures/fig_optimization_l2c.py。
ページの数字は、build が書いた data/optimization-l2c/claims.json の文字列が 3 ページに入っていること、と CSV の性質で見る（build は約 25 秒かかるので、
ここでは回さない。data が新しいことは scripts/build_figures.py --check と tests/test_book_figures.py が見る）。ここでの試験は 15 秒以内に収める。
乱数は random.Random(種).random() だけ（差分進化だけ sample と randrange を使う）。
"""
import csv
import json
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'scripts'))

import bayes  # noqa: E402
import gpbo  # noqa: E402
import horizon  # noqa: E402
import identify  # noqa: E402
import mpcday  # noqa: E402
import nsga2  # noqa: E402
import pareto  # noqa: E402

DATA = ROOT / 'data/optimization-l2c'
PAGES = ('book/deep-dive/optimization/l2-5-bayes.md', 'book/deep-dive/optimization/l2-6-gp-bo.md', 'book/deep-dive/optimization/l2-8-nsga2.md')


def read_csv(name):
    with (DATA / name).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


class BayesianEstimation(unittest.TestCase):
    def test_cholesky_solves_and_refuses_an_indefinite_matrix(self):
        a = [[4.0, 2.0, 0.6], [2.0, 3.0, 0.4], [0.6, 0.4, 2.0]]
        low = bayes.cholesky(a)
        x = bayes.chol_solve(low, [1.0, 2.0, 3.0])
        for row, b in zip(a, [1.0, 2.0, 3.0]):
            self.assertAlmostEqual(sum(r * v for r, v in zip(row, x)), b, places=12)
        with self.assertRaises(ValueError):
            bayes.cholesky([[1.0, 2.0], [2.0, 1.0]])

    def test_box_muller_numbers_are_standard_normal(self):
        draw = bayes.Normals(random.Random(1))
        v = [draw() for _ in range(20000)]
        mean = sum(v) / len(v)
        self.assertAlmostEqual(mean, 0.0, delta=0.03)
        self.assertAlmostEqual(sum((x - mean) ** 2 for x in v) / len(v), 1.0, delta=0.05)

    def test_a_gaussian_prior_is_the_tikhonov_term_and_the_flat_prior_is_l1_3(self):
        rows = {r['window']: r for r in bayes.linear_study((1800, 21600))}
        for r in rows.values():
            self.assertLess(r['tikhonov_gap'], 1e-9)             # mean of the posterior = L2-1's Tikhonov step with lambda = sigma^2 / tau^2
        ts, _ = bayes.subset(1800)
        sg, sc, _ = identify.predicted_spread(identify.jacobian(ts, bayes.ident.G, bayes.ident.C))
        self.assertAlmostEqual(rows[1800]['flat_sd_g'], sg, places=12)   # sigma^2 (J^T J)^-1 of L1-3 is the posterior covariance with a flat prior
        self.assertAlmostEqual(rows[1800]['flat_sd_c'], sc, places=12)
        self.assertLess(rows[1800]['post_sd_g'], 0.5 * rows[1800]['flat_sd_g'])      # a weak data window: the prior matters
        self.assertGreater(rows[21600]['post_sd_g'], 0.999 * rows[21600]['flat_sd_g'])   # the full data: it does not

    def test_map_equals_the_least_squares_fit_when_the_data_are_long_and_the_prior_vague(self):
        ts, y = bayes.subset(21600)
        th = bayes.map_estimate(ts, y)
        fit = identify.gauss_newton(ts, y)
        self.assertAlmostEqual(math.exp(th[0]) / fit['g'], 1.0, delta=1e-3)
        self.assertAlmostEqual(math.exp(th[1]) / fit['c'], 1.0, delta=1e-3)
        lp = bayes.log_likelihood(th, ts, y)
        for d in ((0.01, 0.0), (-0.01, 0.0), (0.0, 0.01), (0.0, -0.01)):
            self.assertLess(bayes.log_likelihood((th[0] + d[0], th[1] + d[1]), ts, y), lp + 1.0)

    def test_metropolis_recovers_a_known_gaussian_and_the_autocorrelation_time_of_an_ar1_chain(self):
        logp = lambda x: -0.5 * (x[0] ** 2 + (x[1] / 2.0) ** 2)
        low = bayes.tuned([[1.0, 0.0], [0.0, 4.0]])
        chain, acc = bayes.metropolis(logp, (0.0, 0.0), low, 20000, random.Random(5))
        self.assertTrue(0.15 < acc < 0.5)
        self.assertAlmostEqual(sum(s[0] for s in chain) / len(chain), 0.0, delta=0.15)
        mean, cov = bayes.moments(chain)
        self.assertAlmostEqual(math.sqrt(cov[0][0]), 1.0, delta=0.1)
        self.assertAlmostEqual(math.sqrt(cov[1][1]), 2.0, delta=0.2)
        draw = bayes.Normals(random.Random(9))
        phi, x, ar = 0.9, 0.0, []
        for _ in range(20000):
            x = phi * x + math.sqrt(1 - phi * phi) * draw()
            ar.append(x)
        self.assertAlmostEqual(bayes.autocorrelation_time(ar), (1 + phi) / (1 - phi), delta=6.0)     # theory 19
        iid = [draw() for _ in range(20000)]
        self.assertAlmostEqual(bayes.autocorrelation_time(iid), 1.0, delta=0.3)

    def test_r_hat_flags_chains_that_disagree(self):
        draw = bayes.Normals(random.Random(2))
        same = [[draw() for _ in range(500)] for _ in range(4)]
        self.assertLess(bayes.r_hat(same), 1.05)
        shifted = [[v + 3.0 * k for v in c] for k, c in enumerate(same)]
        self.assertGreater(bayes.r_hat(shifted), 2.0)

    def test_the_ridge_and_the_samplers_for_a_short_window(self):
        pc = bayes.posterior_chains(steps=3000, burn=500)
        sm = bayes.summarize(pc['chains'], pc['cov'])
        self.assertTrue(all(0.2 < a < 0.45 for a in pc['acceptance']))
        self.assertGreater(sm['axis_ratio'], 8.0)                # a long and a short axis: a ridge
        self.assertLess(sm['corr'], -0.5)
        self.assertGreater(sm['g_hi_over_lo'], 3.0)              # G is known only to a factor of several
        self.assertLess(sm['sd'][1], 0.1)                        # C is known to a few percent
        self.assertLess(pc['rhat_g'], 1.2)

    def test_the_flat_direction_of_the_three_parameter_fit_is_the_prior(self):
        ts, y = bayes.subset(21600)
        f, mean = bayes.room3_log_posterior(ts, y, tau=1e12)     # no prior to speak of
        theta = (math.log(bayes.ident.Q), bayes.TRUTH[0], bayes.TRUTH[1])
        for s in (-0.5, 0.7):
            moved = tuple(v + s for v in theta)                   # (Q, G, C) -> e^s (Q, G, C): the same temperature curve
            self.assertAlmostEqual(f(moved), f(theta), delta=1e-6)
        sample = bayes.null_study(steps=3000, burn=500, chains=2)
        self.assertAlmostEqual(sample['sd_along_null'], 1.0, delta=0.2)      # the prior sd
        self.assertLess(sample['axis_sd'][1], 0.05)

    def test_a_chain_is_reproducible_for_a_seed(self):
        ts, y, th, cov = bayes.posterior_setup()
        a = bayes.metropolis(lambda t: bayes.log_posterior(t, ts, y), th, bayes.tuned(cov), 200, random.Random(7))
        b = bayes.metropolis(lambda t: bayes.log_posterior(t, ts, y), th, bayes.tuned(cov), 200, random.Random(7))
        self.assertEqual(a, b)


class GaussianProcessAndBayesianOptimization(unittest.TestCase):
    def test_the_incremental_posterior_equals_the_textbook_one(self):
        rng = random.Random(3)
        cands = [(rng.random(), rng.random()) for _ in range(40)]
        obs = [3, 11, 17, 25, 30, 38]
        ys = [math.sin(5 * cands[k][0]) + cands[k][1] for k in obs]
        ell = 0.3
        gp = gpbo.GP(cands, ell)
        for k, y in zip(obs, ys):
            gp.add(k, y)
        mu, var, log_ml = gpbo.posterior([cands[k] for k in obs], ys, cands, ell)
        for c in range(len(cands)):
            self.assertAlmostEqual(gp.mean(c), mu[c], places=7)
            self.assertAlmostEqual(gp.var(c), var[c], places=7)
        self.assertAlmostEqual(gp.log_marginal(), log_ml, places=7)

    def test_posterior_interpolates_the_data_and_returns_to_the_prior_far_away(self):
        xs = [(0.2,), (0.5,), (0.8,)]
        ys = [1.0, -0.5, 0.3]
        mu, var, _ = gpbo.posterior(xs, ys, xs + [(50.0,)], 0.2)
        for m, v, y in zip(mu, var, ys):
            self.assertAlmostEqual(m, y, places=4)
            self.assertLess(v, 1e-4)
        self.assertAlmostEqual(mu[-1], 0.0, places=9)
        self.assertAlmostEqual(var[-1], 1.0, places=9)

    def test_cholesky_and_the_qr_of_l2_1_give_the_same_weights_and_the_condition_number_grows_with_the_length_scale(self):
        rng = random.Random(4)
        xs = [(rng.random(), rng.random()) for _ in range(12)]
        ys = [rng.random() for _ in xs]
        k = [[gpbo.kernel(a, b, 0.3) + (gpbo.NOISE if i == j else 0.0) for j, b in enumerate(xs)] for i, a in enumerate(xs)]
        chol = bayes.chol_solve(bayes.cholesky(k), ys)
        qr = gpbo.qr_alpha(xs, ys, 0.3)
        for a, b in zip(chol, qr):
            self.assertAlmostEqual(a, b, places=6)
        self.assertLess(gpbo.kernel_condition(xs, 0.1), gpbo.kernel_condition(xs, 0.3))
        self.assertLess(gpbo.kernel_condition(xs, 0.3), gpbo.kernel_condition(xs, 1.0))
        self.assertLess(gpbo.kernel_condition(xs, 1.0), 1.0 / gpbo.NOISE * 13)       # the nugget bounds it by (n + noise) / noise

    def test_expected_improvement_matches_a_numerical_integral_and_the_limits(self):
        mu, sd, best = 0.3, 0.7, 0.0
        n, lo, hi = 20000, mu - 10 * sd, mu + 10 * sd
        h = (hi - lo) / n
        total = 0.0
        for i in range(n):
            y = lo + (i + 0.5) * h
            total += max(best - y, 0.0) * math.exp(-0.5 * ((y - mu) / sd) ** 2) / (sd * math.sqrt(2 * math.pi)) * h
        self.assertAlmostEqual(gpbo.expected_improvement(mu, sd, best), total, places=6)
        self.assertEqual(gpbo.expected_improvement(1.0, 0.0, 0.0), 0.0)
        self.assertAlmostEqual(gpbo.expected_improvement(-1.0, 0.0, 0.0), 1.0, places=12)
        self.assertLess(gpbo.expected_improvement(0.5, 0.2, 0.0), gpbo.expected_improvement(0.5, 0.6, 0.0))     # more uncertainty, more to gain

    def test_the_day_with_one_weight_equals_the_chapter_36_mpc_closed_loop(self):
        for w in (1e-4, 0.02, 1.0):
            e, d, s = mpcday.day(w, w)
            r = horizon.run_gradient(1, 3.0, w)
            self.assertAlmostEqual(e / r['energy'], 1.0, places=9)
            self.assertAlmostEqual(d / r['dev'], 1.0, places=9)
            self.assertAlmostEqual(s / r['sq'], 1.0, places=9)
        self.assertNotAlmostEqual(mpcday.day(1e-3, 1.0)[0], mpcday.day(1.0, 1e-3)[0], places=2)   # day and night are different variables

    def test_bayesian_optimization_respects_the_budget_never_repeats_and_is_reproducible(self):
        cands = gpbo.grid_candidates(2, 10)
        f = lambda u: (u[0] - 0.3) ** 2 + (u[1] - 0.7) ** 2
        a = gpbo.bayes_opt(f, 2, 14, random.Random(1), cands, ells=(0.2, 0.4))
        b = gpbo.bayes_opt(f, 2, 14, random.Random(1), cands, ells=(0.2, 0.4))
        self.assertEqual(a, b)
        self.assertEqual(len(a[0]), 14)
        self.assertEqual(len(set(a[1])), 14)
        self.assertLess(min(a[0]), 0.02)
        self.assertLess(min(gpbo.running_best(a[0])), min(gpbo.random_search(f, 2, 5, random.Random(1))))   # 14 runs beat 5 random runs here

    def test_searches_keep_to_the_budget(self):
        f = gpbo.rosenbrock_unit
        for method in ('random', 'nelder-mead', 'de', 'ei', 'ei-ml'):
            self.assertEqual(len(gpbo.run_method(method, f, 2, 27, 11)), 27, method)


class Nsga2(unittest.TestCase):
    def test_non_dominated_sort_on_a_small_set_and_against_the_definition(self):
        pts = [(1, 5), (2, 3), (3, 1), (2, 4), (4, 4), (5, 5)]
        self.assertEqual([sorted(f) for f in nsga2.non_dominated_sort(pts)], [[0, 1, 2], [3], [4], [5]])
        rng = random.Random(6)
        cloud = [(rng.random(), rng.random()) for _ in range(60)]
        self.assertEqual(sorted(nsga2.non_dominated_sort(cloud)[0]), sorted(pareto.pareto_front(cloud)))
        self.assertEqual(sorted(i for f in nsga2.non_dominated_sort(cloud) for i in f), list(range(60)))
        self.assertEqual([sorted(f) for f in nsga2.non_dominated_sort([(1, 1), (1, 1), (2, 2)])], [[0, 1], [2]])      # equal points do not dominate

    def test_crowding_distance(self):
        pts = [(0, 4), (1, 2), (2, 1), (4, 0)]
        d = nsga2.crowding_distance(pts, [0, 1, 2, 3])
        self.assertEqual((d[0], d[3]), (math.inf, math.inf))
        self.assertAlmostEqual(d[1], 0.5 + 0.75)
        self.assertAlmostEqual(d[2], 0.75 + 0.5)

    def test_hypervolume_on_known_sets_and_against_pixel_counting(self):
        self.assertAlmostEqual(nsga2.hypervolume([(1, 1)], (3, 3)), 4.0)
        self.assertAlmostEqual(nsga2.hypervolume([(1, 2), (2, 1)], (3, 3)), 3.0)
        self.assertAlmostEqual(nsga2.hypervolume([(1, 2), (2, 1), (2.5, 2.5), (4, 0.1)], (3, 3)), 3.0)    # a dominated point and one beyond the reference add nothing
        rng = random.Random(8)
        pts = [(rng.random() * 3, rng.random() * 3) for _ in range(8)]
        n, count = 300, 0
        for i in range(n):
            for j in range(n):
                x, y = (i + 0.5) * 3 / n, (j + 0.5) * 3 / n
                count += any(p[0] <= x and p[1] <= y for p in pts)
        self.assertAlmostEqual(nsga2.hypervolume(pts, (3.0, 3.0)), count * (3 / n) ** 2, delta=0.06)

    def test_operators_stay_in_the_box_and_conserve_the_mean(self):
        rng = random.Random(10)
        for _ in range(200):
            p1, p2 = [rng.random() for _ in range(3)], [rng.random() for _ in range(3)]
            c1, c2 = nsga2.sbx(p1, p2, rng)
            self.assertTrue(all(0.0 <= v <= 1.0 for v in c1 + c2))
            m = nsga2.mutate(c1, rng)
            self.assertTrue(all(0.0 <= v <= 1.0 for v in m))
        c1, c2 = nsga2.sbx([0.4, 0.5], [0.6, 0.5], random.Random(2), eta=15.0)
        self.assertAlmostEqual(c1[0] + c2[0], 1.0, places=12)          # the children are symmetric about the parents' mean (no clipping here)

    def test_selection_keeps_the_first_front_and_the_ends_of_the_cut_one(self):
        pts = [(0, 4), (1, 3), (2, 2), (3, 1), (4, 0), (5, 5), (6, 6)]
        keep = nsga2.select(pts, 3)
        self.assertEqual(len(keep), 3)
        self.assertIn(0, keep)
        self.assertIn(4, keep)                                         # the extreme points have infinite crowding distance
        self.assertEqual(sorted(nsga2.select(pts, 6)), [0, 1, 2, 3, 4, 5])

    def test_zdt_fronts_convex_and_concave(self):
        def zdt(kind):
            def f(x):
                g = 1.0 + 9.0 * x[1]
                f1 = x[0]
                return f1, g * (1.0 - math.sqrt(f1 / g)) if kind == 1 else g * (1.0 - (f1 / g) ** 2)
            return f
        _, objs, hist, evals, _ = nsga2.nsga2(zdt(1), 2, 40, 30, random.Random(3))
        front = nsga2.first_front(objs)
        self.assertEqual(evals, 1240)
        exact = 0.1 + 2.0 / 3.0 + 0.11                                  # area under the true front 1 - sqrt(f1) up to the reference (1.1, 1.1)
        self.assertGreater(nsga2.hypervolume(front, (1.1, 1.1)), 0.97 * exact)
        self.assertGreaterEqual(hist[-1], hist[0])
        _, objs, _, _, _ = nsga2.nsga2(zdt(2), 2, 40, 30, random.Random(3))
        front = sorted(nsga2.first_front(objs))
        self.assertGreater(len(front), 25)
        inner = [p for p in front if 0.05 < p[0] < 0.95]
        self.assertGreater(len(inner), 15)
        for lam in (0.3, 1.0, 3.0):                                     # the front is concave: no weighted sum picks an inner point
            best = min(front, key=lambda p: p[0] + lam * p[1])
            self.assertTrue(best[0] < 0.05 or best[1] < 0.05)

    def test_nsga2_is_reproducible_and_counts_evaluations(self):
        f = lambda u: (u[0], 1.0 - u[0] + u[1])
        a = nsga2.nsga2(f, 2, 12, 5, random.Random(4))
        b = nsga2.nsga2(f, 2, 12, 5, random.Random(4))
        self.assertEqual(a, b)
        self.assertEqual(a[3], 72)
        self.assertEqual(len(a[4]), 72)

    def test_the_l1_7_designs_are_read_from_the_recorded_csv(self):
        designs, names = nsga2.l17_designs()
        self.assertEqual(len(designs), 17)
        self.assertEqual(len(pareto.pareto_front(designs)), 15)
        self.assertEqual(names[:3], ['pid', 'hysteresis', 'mpc'])

    def test_a_weighted_sum_picks_only_hull_points_of_a_front_with_dents(self):
        front = nsga2.front_2d([nsga2.objective(((i + 0.5) / 30, (j + 0.5) / 30)) for i in range(30) for j in range(30)])
        hull = nsga2.lower_hull(front)
        self.assertLess(len(hull), 0.1 * len(front))
        for lam in (1.0, 5.0, 20.0, 100.0):
            self.assertIn(min(front, key=lambda p: p[0] + lam * p[1]), hull)
        self.assertTrue(any(nsga2.above_hull(p, hull) for p in front))


class DataAndPages(unittest.TestCase):
    def test_the_data_folder_has_the_files(self):
        names = {p.name for p in DATA.iterdir()}
        for n in ('README.md', 'claims.json', 'bayes_linear.csv', 'bayes_proposals.csv', 'bayes_posterior.csv', 'bayes_samples.svg', 'bayes_null.csv', 'bayes_coverage.csv', 'bayes_seeds.csv',
                  'gp_demo.csv', 'gp_demo.svg', 'gp_demo_picks.csv', 'gp_kernel.csv', 'bo_room.csv', 'bo_room.svg', 'bo_rastrigin.csv', 'bo_ell.csv', 'bo_dim.csv',
                  'nsga_methods.csv', 'nsga_generations.csv', 'nsga_reference.csv', 'nsga_front.svg', 'nsga_hv.svg', 'nsga_front_seed0.csv'):
            self.assertIn(n, names)

    def test_every_claim_is_in_the_three_pages(self):
        import build_figures
        claims = json.loads((DATA / 'claims.json').read_text(encoding='utf-8'))
        self.assertGreater(len(claims), 80)
        texts = ''.join((ROOT / p).read_text(encoding='utf-8') for p in PAGES)
        self.assertEqual(build_figures.missing_claims(claims, texts), [])

    def test_bayes_results_in_the_data(self):
        lin = {r['window_s']: r for r in read_csv('bayes_linear.csv')}
        self.assertAlmostEqual(float(lin['1800']['sd_G_flat_pct']), 187.78, places=2)             # L1-3's table
        self.assertAlmostEqual(float(lin['21600']['sd_G_flat_pct']), 0.66, places=2)
        self.assertAlmostEqual(float(lin['21600']['mle_G']), 100.96, places=2)
        self.assertLess(float(lin['1800']['sd_G_prior_pct']), 0.5 * float(lin['1800']['sd_G_flat_pct']))
        prop = {r['proposal']: r for r in read_csv('bayes_proposals.csv')}
        self.assertTrue(all(float(prop['tuned']['ess_lnG']) > 3 * float(prop[k]['ess_lnG']) for k in prop if k != 'tuned'))     # the shaped proposal samples best
        self.assertGreater(float(prop['iso0.02']['acceptance']), 0.5)
        self.assertLess(float(prop['iso1.5']['acceptance']), 0.02)
        post = {r['quantity']: r for r in read_csv('bayes_posterior.csv')}
        self.assertGreater(float(post['sd_lnG']['samples']), float(post['sd_lnG']['linear']))     # the non-linear tail is longer than the Gaussian approximation
        self.assertLess(float(post['G_05']['samples']), float(post['G_05']['linear']))
        self.assertLess(float(post['rhat_lnG']['samples']), 1.05)
        null = {r['quantity']: float(r['value']) for r in read_csv('bayes_null.csv') if r['quantity'] != 'axis1_direction'}
        self.assertAlmostEqual(null['sd_along_null'], null['prior_sd'], delta=0.1)
        cov = {r['quantity']: float(r['value']) for r in read_csv('bayes_coverage.csv')}
        self.assertGreater(cov['hits_g'] / cov['runs'], 0.7)
        self.assertLess(cov['max_err_mean_g'], cov['max_err_mle_g'])                              # the prior bounds the worst case

    def test_bayesian_optimization_results_in_the_data(self):
        room = {(r['method'], r['evals']): r for r in read_csv('bo_room.csv')}
        self.assertLess(float(room['ei', '36']['median']), float(room['random', '36']['median']))
        self.assertLess(float(room['nelder-mead', '36']['median']), float(room['ei', '36']['median']))     # on this smooth problem Nelder-Mead wins: reported as it came out
        self.assertGreaterEqual(float(room['ei', '36']['median']), float(room['candidate_floor', '']['median']) - 1e-9)
        dim = {(int(r['variables']), r['method']): float(r['median']) for r in read_csv('bo_dim.csv')}
        ratio = [dim[d, 'ei'] / dim[d, 'random'] for d in (2, 4, 8)]
        self.assertTrue(ratio[0] < ratio[1] < ratio[2])                                            # the advantage over random search shrinks with the dimension
        self.assertGreater(ratio[2], 0.8)
        ell = {r['length_scale']: float(r['max']) for r in read_csv('bo_ell.csv')}
        self.assertGreater(ell['0.05'], 10 * ell['0.2'])
        kern = [float(r['condition_number']) for r in read_csv('gp_kernel.csv')]
        self.assertTrue(kern[0] < kern[1] < kern[2] < kern[3])

    def test_nsga_results_in_the_data(self):
        methods = {r['method']: r for r in read_csv('nsga_methods.csv')}
        ns = float(methods['nsga2']['hv_share_final_median'])
        self.assertGreater(ns, float(methods['L1-7']['hv_share_final_median']))
        self.assertGreater(ns, float(methods['weighted_sum']['hv_share_final_median']))
        self.assertGreater(ns, float(methods['epsilon']['hv_share_final_median']))
        self.assertLess(ns, 1.0)
        self.assertEqual(methods['nsga2']['evaluations'], '1200')
        ref = {r['quantity']: float(r['value']) for r in read_csv('nsga_reference.csv')}
        self.assertLess(ref['hull_share_of_front_hv'], 0.9)
        self.assertGreater(ref['front_points_above_hull'], 0.95)
        self.assertGreater(ref['nsga2_front_above_hull_median'], 0.7)
        gens = [float(r['hv_share_median']) for r in read_csv('nsga_generations.csv')]
        self.assertTrue(gens[0] < gens[1] < gens[2])
        self.assertGreater(ref['hull_share_of_front_hv'], ref['l17_hv_share'] + 0.02)               # even the best weighted sum is above the 17 designs, in the area

    def test_the_new_files_were_not_mixed_into_other_data_folders(self):
        for other in ('optimization', 'optimization-l2', 'optimization-l2b'):
            names = {p.name for p in (ROOT / 'data' / other).iterdir()}
            self.assertFalse(any(n.startswith(('bayes_', 'gp_', 'bo_', 'nsga_')) for n in names), other)


if __name__ == '__main__':
    unittest.main()
