"""最適化の掘り下げ資料の実験、その 2（S133）。標準ライブラリだけ、通信しない。

対象: src/Python/optimization/{pareto,horizon,surrogate}.py（L1-7・L1-9・L1-10）。ページの数値とコードの出力の一致は
fig_optimization.py の CLAIMS（build_figures.py --check と tests/test_optimization_experiments.py の PagesMatchTheOutput）が見る。
ここは実験そのものの性質と、36 章・L1-1 の数値と食い違わないこと（同じ条件なら同じ値）を、軽い条件で確かめる。
重い図のモジュールの build は呼ばない（別ファイルに分けた理由。試験の時間を増やさない）。
"""
import csv
import itertools
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))

import doe  # noqa: E402
import horizon as hz  # noqa: E402
import pareto as pa  # noqa: E402
import surrogate as sg  # noqa: E402


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


class MultiStepMpc(unittest.TestCase):
    def test_one_step_solve_is_the_closed_form_of_chapter_36(self):
        for n, temperature in ((0, 19.0), (20, 17.0), (40, 20.5), (70, 21.3)):
            q, evals = hz.solve(temperature, n, 1, 3.0)
            self.assertAlmostEqual(q[0], hz.one_step_closed_form(temperature, n, 3.0), places=6)
            self.assertLessEqual(evals, 3)

    def test_one_step_day_equals_the_chapter_36_mpc(self):
        for resistance in (2.0, 3.0):
            ch36 = hz.cap.run('mpc', resistance)
            mine = hz.run_gradient(1, resistance)
            self.assertAlmostEqual(mine['energy'], ch36['energy'], places=3)
            self.assertAlmostEqual(mine['dev'], ch36['dev'], places=3)
            self.assertAlmostEqual(mine['sq'], ch36['sq'], places=3)
        sweep = {(float(r['resistance_k_per_kw']), r['controller']): r for r in read_csv(ROOT / 'data/capstone-sweep/r_sweep.csv')}
        self.assertAlmostEqual(hz.run_gradient(1, 3.0)['energy'], float(sweep[(3.0, 'mpc')]['electric_kwh']), places=3)

    def test_the_gradient_is_the_central_difference_of_the_cost(self):
        d = hz.forcing(10, 4, 3.0)
        q = [1.0, 4.0, 0.5, 6.0]
        exact = hz.gradient(18.0, d, q, 3.0, hz.W)
        for k in range(4):
            up, down = list(q), list(q)
            up[k] += 1e-6
            down[k] -= 1e-6
            fd = (hz.cost(18.0, d, up, 3.0, hz.W) - hz.cost(18.0, d, down, 3.0, hz.W)) / 2e-6
            self.assertAlmostEqual(exact[k], fd, places=6)

    def test_the_solution_satisfies_the_optimality_conditions_inside_the_box(self):
        d = hz.forcing(30, 8, 3.0)
        q, _ = hz.solve(18.0, 30, 8, 3.0, tol=1e-9)
        gr = hz.gradient(18.0, d, q, 3.0, hz.W)
        for qk, gk in zip(q, gr):
            self.assertTrue(0.0 <= qk <= hz.hv.MAX_HEAT)
            if 1e-9 < qk < hz.hv.MAX_HEAT - 1e-9:
                self.assertAlmostEqual(gk, 0.0, places=4)
            elif qk <= 1e-9:
                self.assertGreaterEqual(gk, -1e-4)
            else:
                self.assertLessEqual(gk, 1e-4)

    def test_the_continuous_optimum_is_no_worse_than_every_on_off_sequence(self):
        for n, temperature in ((0, 19.0), (36, 20.0), (60, 18.0)):
            d = hz.forcing(n, 4, 3.0)
            q, _ = hz.solve(temperature, n, 4, 3.0, tol=1e-9)
            best = min(hz.cost(temperature, d, seq, 3.0, hz.W) for seq in itertools.product((0.0, hz.hv.MAX_HEAT), repeat=4))
            self.assertLessEqual(hz.cost(temperature, d, q, 3.0, hz.W), best + 1e-9)

    def test_enumeration_counts_two_to_the_n_candidates_per_solve(self):
        for steps in (1, 2, 3):
            r = hz.run_binary(steps, 3.0)
            self.assertEqual((r['solves'], r['evals'], r['per_solve']), (96, 96 * 2 ** steps, 2 ** steps))

    def test_longer_horizon_helps_at_first_and_the_evaluations_grow(self):
        a, b, c = (hz.run_gradient(n, 3.0) for n in (1, 4, 8))
        self.assertLess(b['dev'], a['dev'])
        self.assertLess(b['sq'], a['sq'])
        self.assertLess(c['per_solve'] * 2, 2 ** 8)
        self.assertLess(a['per_solve'], b['per_solve'])
        self.assertLess(b['per_solve'], c['per_solve'])
        self.assertLess(abs(c['dev'] - b['dev']), 0.05)             # the gain stops: about the same from N = 4 to 8

    def test_capacity_limited_room_gives_no_gain_from_looking_ahead(self):
        r = hz.run_gradient(4, 2.0)
        self.assertAlmostEqual(r['energy'], 2.0 * 24 / hz.hv.COP * 3.0, places=2)    # 6 kW all day: 48 kWh, as hysteresis in chapter 36
        self.assertAlmostEqual(hz.run_gradient(8, 2.0)['dev'], r['dev'], places=2)

    def test_the_planner_is_put_back_and_a_negative_weight_is_refused(self):
        before = hz.hv.PID
        with self.assertRaises(ValueError):
            hz.run_gradient(1, 3.0, weight=-0.01)
        with self.assertRaises(ZeroDivisionError):
            with hz.policy(lambda n, t: 1 / 0):
                hz.hv.simulate('pid', 3.0)
        self.assertIs(hz.hv.PID, before)


class ParetoFront(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = pa.designs()
        cls.sq = [(d['cost'], d['sq']) for d in cls.ds]
        cls.dv = [(d['cost'], d['dev']) for d in cls.ds]

    def test_dominance_follows_the_definition(self):
        self.assertTrue(pa.dominates((1, 1), (1, 2)))
        self.assertTrue(pa.dominates((1, 1), (2, 2)))
        self.assertFalse(pa.dominates((1, 1), (1, 1)))               # equal points do not dominate each other
        self.assertFalse(pa.dominates((1, 3), (2, 2)))
        self.assertEqual(pa.pareto_front([(1, 3), (2, 2), (3, 1), (2, 3), (1, 3)]), [0, 1, 2, 4])

    def test_the_toy_point_above_the_chord_is_never_the_weighted_minimum(self):
        points = [(x, y) for _, x, y in pa.TOY]
        self.assertEqual(pa.pareto_front(points), [0, 1, 2])
        self.assertEqual(pa.supported(points), [0, 2])
        chosen = {pa.weighted_choice(points, 10.0 ** (k / 100.0)) for k in range(-400, 401)}
        self.assertEqual(chosen, {0, 2})

    def test_supported_points_are_exactly_the_ones_a_weight_can_select(self):
        for pts, front, hull in ((self.sq, 15, 15), (self.dv, 15, 4)):
            self.assertEqual((len(pa.pareto_front(pts)), len(pa.supported(pts))), (front, hull))
            chosen = {pa.weighted_choice(pts, 10.0 ** (k / 200.0)) for k in range(-1000, 1001)}
            self.assertEqual(chosen, set(pa.supported(pts)))

    def test_the_three_controllers_of_chapter_36_and_the_weight_family(self):
        self.assertEqual(len(self.ds), 17)
        front = pa.pareto_front(self.sq)
        names = {self.ds[i]['name'] for i in front}
        self.assertIn('mpc', names)
        self.assertNotIn('pid', names)
        self.assertNotIn('hysteresis', names)
        w001 = next(d for d in self.ds if d['name'] == 'w=0.01')
        pid = self.ds[0]
        self.assertTrue(w001['cost'] < pid['cost'] and w001['sq'] < pid['sq'])

    def test_lambda_picks_the_same_design_as_the_chapter_36_table(self):
        three = pa.designs(resistance=2.0, weights=())
        pts = [(d['cost'], d['sq']) for d in three]
        best = {r['lambda_yen_per_k2h']: r['best'] for r in read_csv(ROOT / 'data/capstone-sweep/objective.csv')}
        for lam in (0.0, 1.0, 3.0, 10.0):
            self.assertEqual(three[pa.weighted_choice(pts, lam)]['name'], best[f'{lam:.0f}'])

    def test_epsilon_constraint_reaches_a_design_no_weight_selects(self):
        i = pa.epsilon_choice(self.dv, pa.LIMIT)
        self.assertNotIn(i, pa.supported(self.dv))
        self.assertIn(i, pa.pareto_front(self.dv))
        self.assertLessEqual(self.dv[i][1], pa.LIMIT)
        self.assertIsNone(pa.epsilon_choice(self.dv, 1.0))

    def test_a_larger_penalty_never_allows_a_larger_excess(self):
        excess = []
        for mu in (0.0, 0.01, 0.03, 0.1, 0.3, 1.0, 10.0, 1000.0):
            i = pa.penalty_choice(self.dv, pa.LIMIT, mu)
            excess.append(max(0.0, self.dv[i][1] - pa.LIMIT))
        self.assertEqual(excess, sorted(excess, reverse=True))
        self.assertGreater(excess[1], 100.0)
        self.assertEqual(excess[-1], 0.0)

    def test_what_a_failed_run_returns_decides_where_the_search_ends(self):
        stopped = pa.search_with_failures('exception')
        self.assertEqual((stopped['status'], stopped['w'] < 0), ('stopped', True))
        zero = pa.search_with_failures('zero')
        self.assertTrue(zero['w'] < 0 and zero['j'] == 0.0)           # the failed region looks like the best
        large = pa.search_with_failures('large')
        self.assertTrue(0.0 < large['w'] < 0.05)
        self.assertLessEqual(large['j'], min(pa.objective_of_weight(w) for w in (0.01, 0.02, 0.03)) + 1e-9)
        self.assertEqual(large['failed'], 2)

    def test_min_depends_on_the_place_of_nan(self):
        self.assertTrue(math.isnan(pa.min_with_nan([math.nan, 3.0, 2.0])))
        self.assertEqual(pa.min_with_nan([3.0, math.nan, 2.0]), 2.0)


class ResponseSurface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.span = sg.study()
        cls.by = {r['degree']: r for r in cls.rows}

    def test_term_counts(self):
        self.assertEqual([len(sg.terms(d)) for d in (1, 2, 3, 4)], [3, 6, 10, 15])

    def test_the_samples_are_the_latin_hypercube_of_l1_1(self):
        pts, ys = sg.samples()
        rows = [r for r in read_csv(ROOT / 'data/optimization/designs.csv') if r['method'] == 'lhs']
        self.assertEqual([(f'{u[0]:.6f}', f'{u[1]:.6f}') for u in pts], [(r['u_resistance'], r['u_heater_limit']) for r in rows])
        self.assertEqual(len(ys), 16)

    def test_a_quadratic_is_recovered_exactly(self):
        pts = doe.latin_hypercube(16, 2, random.Random(1))
        f = lambda u: 3.0 - 2.0 * u[0] + 0.5 * u[1] + 4.0 * u[0] ** 2 - u[0] * u[1] + 2.0 * u[1] ** 2
        coef = sg.fit(pts, [f(u) for u in pts], 2)
        for u in ((0.1, 0.9), (0.5, 0.5), (1.5, -0.5)):          # also outside the unit square
            self.assertAlmostEqual(sg.predict(coef, u, 2), f(u), places=8)

    def test_training_error_falls_with_the_degree_and_validation_is_larger(self):
        train = [self.by[d]['train'] for d in (1, 2, 3, 4)]
        self.assertEqual(train, sorted(train, reverse=True))
        self.assertLess(train[-1], 0.02)
        for d in (1, 2, 3, 4):
            self.assertGreater(self.by[d]['valid'], self.by[d]['train'])
        self.assertGreater(self.by[4]['valid'] / self.by[4]['train'], 50.0)
        self.assertLess(self.by[1]['valid'] / self.by[1]['train'], 1.2)
        self.assertEqual((f'{self.span[0]:.2f}', f'{self.span[1]:.2f}'), ('18.02', '54.96'))

    def test_leave_one_out_is_near_the_validation_error_until_the_fit_is_an_interpolation(self):
        for d in (2, 3):
            self.assertLess(abs(self.by[d]['loo'] / self.by[d]['valid'] - 1.0), 0.15)
        self.assertGreater(self.by[4]['loo'], 5 * self.by[4]['valid'])

    def test_extrapolation_is_worse_than_interpolation_and_goes_the_wrong_way(self):
        ext = {e['r']: e for e in sg.extrapolation()}
        inside = max(abs(e['pred'] - e['true']) for r, e in ext.items() if 2.0 <= r <= 6.0)
        self.assertLess(inside, 4.1)
        self.assertGreater(ext[1.0]['pred'] - ext[1.0]['true'], 15.0)
        self.assertGreater(ext[8.0]['pred'] - ext[8.0]['true'], 15.0)
        self.assertLess(ext[8.0]['true'], ext[6.0]['true'])          # the room: more insulation, less electricity
        self.assertGreater(ext[8.0]['pred'], ext[6.0]['pred'])       # the fit: the other way
        self.assertEqual(ext[1.0]['true'], hz.hv.MAX_HEAT * 24 / doe.hv.COP)    # saturated at the limit: 6 kW all day

    def test_the_fit_is_reproducible(self):
        pts, ys = sg.samples()
        self.assertEqual(sg.fit(pts, ys, 2), sg.fit(*sg.samples(), 2))


if __name__ == '__main__':
    unittest.main()
