"""最適化の掘り下げ資料 L2-12（混合整数）・L2-13（状態推定）・L1-14（多忠実度と強化学習）・L1-15（イベントと階層モデルの感度）・L3-10（商用ツールの補遺）・L3-11（自動微分と FMI 3.0）の実験の性質（S160）。
標準ライブラリだけ、通信しない、omc を呼ばない。

対象: src/Python/optimization/{mixedint,estimate,multifid,eventnoise,autodiff}.py と src/Python/figures/fig_optimization_extra_b.py。
ページの数字は、build が書いた data/optimization-extra-b/claims.json の文字列が 6 ページに入っていること、と CSV の性質で見る（build は約 1 分かかるので、ここでは回さない。
data が新しいことは scripts/build_figures.py --check が見る）。omc_*.csv は手元の omc 1.27.2 の結果の記録で、ここでは値の性質だけ見る。ここでの試験は 30 秒以内に収める。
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
sys.path.insert(0, str(ROOT / 'tests'))

import adjoint  # noqa: E402
import autodiff  # noqa: E402
import estimate  # noqa: E402
import eventnoise  # noqa: E402
import mixedint  # noqa: E402
import mpcday  # noqa: E402
import multifid  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

DATA = ROOT / 'data/optimization-extra-b'
OPT = ROOT / 'book/deep-dive/optimization'
PAGES = tuple(OPT / n for n in ('l2-12-mixed-integer.md', 'l2-13-state-estimation.md', 'l1-14-multifidelity-rl.md', 'l1-15-noise-events.md', 'l3-10-commercial-more.md', 'l3-11-ad-fmi3.md'))


def read_csv(name):
    with (DATA / name).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


class MixedInteger(unittest.TestCase):
    def test_branch_and_bound_equals_brute_force_for_every_rule(self):
        d = mixedint.Design(8)
        best = mixedint.brute_force(d)[0]
        for rule in ('first', 'most-fractional'):
            for order in ('depth', 'best'):
                r = mixedint.branch_and_bound(d, rule, order)
                self.assertAlmostEqual(r['cost'], best, places=9, msg=(rule, order))
                self.assertLess(r['nodes'], 2 ** 8)

    def test_the_relaxation_is_a_lower_bound_and_rounding_is_not_optimal(self):
        d = mixedint.Design(12)
        r = mixedint.branch_and_bound(d)
        z, bound = mixedint.relax(d, {})
        self.assertLessEqual(bound, r['cost'] + 1e-9)
        self.assertAlmostEqual(bound, r['root_bound'], places=9)
        self.assertGreater(r['rounded_cost'], 5 * r['cost'])                   # rounding at 0.5 switches the heater on all day
        self.assertGreater(r['heuristic_cost'], r['cost'] + 1.0)
        self.assertEqual(sorted(set(r['z'])), [0.0, 1.0])
        self.assertAlmostEqual(r['cost'], d.cost(r['z']), places=9)

    def test_an_integral_relaxation_needs_one_node(self):
        r = mixedint.branch_and_bound(mixedint.Design(12, resistance=2.0))
        self.assertEqual(r['nodes'], 1)
        self.assertEqual(set(r['z']), {1.0})

    def test_the_nodes_stay_far_below_the_number_of_leaves(self):
        r = mixedint.branch_and_bound(mixedint.Design(16))
        self.assertLess(r['nodes'], 200)                                       # 65,536 leaves


class StateEstimation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = [estimate.truth(estimate.SEED0 + k) for k in range(3)]

    def test_mhe_with_the_arrival_cost_equals_the_kalman_filter(self):
        for ys, temps, ds in self.data:
            kf = estimate.kalman(ys)
            for n in (3, 12):
                for k in (24, 36):
                    t_hat, d_hat = estimate.mhe(ys, k, n, kf, True)
                    self.assertAlmostEqual(t_hat, kf[0][k][0][0], places=7)
                    self.assertAlmostEqual(d_hat, kf[0][k][0][1], places=5)

    def test_without_the_arrival_cost_the_window_changes_the_answer(self):
        ys = self.data[0][0]
        kf = estimate.kalman(ys)
        vals = {n: estimate.mhe(ys, 24, n, kf, False)[1] for n in (3, 6, 36)}
        self.assertGreater(max(vals.values()) - min(vals.values()), 10.0)

    def test_the_process_noise_of_d_matters_and_the_filter_beats_the_raw_measurement(self):
        def rms_t(sd):
            out = []
            for ys, temps, ds in self.data:
                f, _ = estimate.kalman(ys, sd)
                out.append(estimate.rms([f[j][0][0] - temps[j] for j in range(estimate.N_SAMPLES)]))
            return sum(out) / len(out)
        raw = sum(estimate.rms([y - t for y, t in zip(ys, temps)]) for ys, temps, _ in self.data) / 3
        self.assertGreater(rms_t(0.001), 2.5 * rms_t(75.0))
        self.assertLess(rms_t(75.0), raw)

    def test_ekf_finds_g_close_to_the_batch_fit(self):
        for seed in (160000, 160001):
            rng = random.Random(seed)
            ys = [estimate.ident.response(t) + estimate.ident.noise(rng) for t in estimate.ident.sample_times()]
            for g0 in (25.0, 60.0, 150.0):
                g = estimate.ekf_g(ys, g0)[0]
                self.assertLess(abs(g - estimate.batch_g(ys, g0)) / 100.0, 0.02)
                self.assertLess(abs(g - 100.0) / 100.0, 0.02)


class MultiFidelity(unittest.TestCase):
    def test_the_fine_model_is_the_chapter_36_day(self):
        for a, b in ((-2.0, -2.0), (-1.0, -3.0)):
            self.assertAlmostEqual(multifid.cost(a, b, multifid.FINE), mpcday.scalar_cost(a, b), places=9)

    def test_a_finer_coarse_model_ranks_better_and_a_bigger_shortlist_loses_less(self):
        old = multifid.COARSE
        try:
            res = {}
            for dt in (1.0, 0.5):
                multifid.COARSE = dt
                res[dt] = multifid.screening(100, 160000)
        finally:
            multifid.COARSE = old
        self.assertGreater(res[0.5]['rho'], res[1.0]['rho'])
        for dt in res:
            reg = res[dt]['regret']
            self.assertGreaterEqual(reg[1], reg[10] - 1e-9)

    def test_dynamic_programming_is_not_beaten_by_q_learning(self):
        p = multifid.table(3.0)
        policy = multifid.dynamic_programming(p)
        dp = multifid.run_policy(policy, 3.0)
        q = multifid.q_learning(p, 300, 160000, {300})[300]
        self.assertLessEqual(dp, multifid.run_policy(q, 3.0) + 1e-9)
        self.assertLess(dp, multifid.run_mpc(3.0))

    def test_csv_agrees(self):
        rows = {r['episodes']: r for r in read_csv('rl_curve.csv')}
        self.assertAlmostEqual(float(rows['10000']['j_median']), float(rows['100000']['j_median']), places=1)
        self.assertGreater(float(rows['100']['j_max']), 1.5 * float(rows['100000']['j_median']))
        two = read_csv('mf_twolevel.csv')
        self.assertEqual(len(two), 10)
        self.assertTrue(all(abs(float(r['j_two_level']) - float(r['j_fine_only'])) < 1e-6 for r in two))
        screen = {(r['coarse_dt_h'], r['top_k']): r for r in read_csv('mf_screen.csv')}
        self.assertLess(float(screen[('0.5', '10')]['regret_median']), float(screen[('1.0', '10')]['regret_median']))


class EventNoise(unittest.TestCase):
    def test_the_step_end_objective_is_a_staircase_with_zero_gradients(self):
        f = lambda p: eventnoise.day(p, 0.25, 'step end')[0]
        zero = sum(abs(eventnoise.central_difference(f, 19.5 + 0.025 * k, 1e-3)) < 1e-9 for k in range(41))
        self.assertGreater(zero, 30)
        g = lambda p: eventnoise.day(p, 0.25, 'located')[0]
        self.assertEqual(sum(abs(eventnoise.central_difference(g, 19.5 + 0.025 * k, 1e-3)) < 1e-9 for k in range(41)), 0)

    def test_located_events_leave_one_jump_where_the_switch_count_changes(self):
        j1, s1 = eventnoise.day(19.71, 0.25, 'located')
        j2, s2 = eventnoise.day(19.73, 0.25, 'located')
        self.assertEqual((s1, s2), (14, 12))
        self.assertGreater(j2 - j1, 25.0)

    def test_central_difference_of_the_located_objective_is_stable_in_h(self):
        g = lambda p: eventnoise.day(p, 0.25, 'located')[0]
        d = [eventnoise.central_difference(g, 19.6, h) for h in (1e-3, 1e-4)]
        self.assertAlmostEqual(d[0], d[1], delta=0.01)
        self.assertAlmostEqual(d[1], -54.87, delta=0.01)

    def test_gradient_descent_ends_at_a_local_minimum_right_of_the_jump(self):
        g = lambda p: eventnoise.day(p, 0.25, 'located')[0]
        p, k, _ = eventnoise.gradient_descent(g, 20.4)
        self.assertAlmostEqual(p, 20.0676, delta=0.01)
        self.assertGreater(g(p), 1168.64 + 20.0)
        ends = {round(eventnoise.gradient_descent(g, 19.5 + 0.1 * i)[0], 2) for i in range(11)}
        self.assertEqual(ends, {20.0, 20.07})

    def test_omc_records(self):
        hier = read_csv('omc_hier.csv')
        self.assertLess(float(hier[0]['rel_error']), 1e-6)
        self.assertEqual(hier[0]['ida_G_dT_dG_k'], hier[1]['ida_G_dT_dG_k'])
        self.assertEqual(hier[2]['sensitivity_variable'], '(none)')
        rows = {(r['parameter'], r['time_s']): r for r in read_csv('omc_event_sens.csv')}
        before = rows[('G', '172.8')]
        self.assertAlmostEqual(float(before['ida']), float(before['fd_h1e-4']), places=7)       # before the first switch they agree
        after = rows[('G', '21600')]
        self.assertGreater(abs(float(after['fd_h1e-4'])), 2 * abs(float(after['ida'])))          # after the events they do not
        tlow = rows[('Tlow', '21600')]
        self.assertEqual(float(tlow['ida']), 0.0)
        self.assertGreater(abs(float(tlow['fd_h1e-4'])), 3 * abs(float(tlow['fd_h1e-2'])))      # grows like 1/h


class AutoDiff(unittest.TestCase):
    def test_dual_numbers_follow_the_rules(self):
        self.assertAlmostEqual(autodiff.derivative(lambda x: x * x * x + 2 * x, 1.5), 3 * 1.5 ** 2 + 2, places=12)
        self.assertAlmostEqual(autodiff.derivative(lambda x: 1.0 / x, 2.0), -0.25, places=12)
        self.assertAlmostEqual(autodiff.derivative(lambda x: autodiff.exp(2 * x), 0.3), 2 * math.exp(0.6), places=12)
        self.assertAlmostEqual(autodiff.derivative(lambda x: autodiff.sin(x) * x, 0.7), math.sin(0.7) + 0.7 * math.cos(0.7), places=12)
        self.assertAlmostEqual(autodiff.derivative(lambda x: x ** 3, 2.0), 12.0, places=12)

    def test_the_room_gradient_equals_the_discrete_adjoint(self):
        for n in (8, 96):
            p = adjoint.test_point(n)
            ref = adjoint.Room(96, n).gradient_adjoint(p)
            got = autodiff.room_gradient(p)
            scale = max(abs(v) for v in ref)
            self.assertLess(max(abs(a - b) for a, b in zip(got, ref)) / scale, 1e-12)

    def test_finite_differences_get_worse_for_a_tiny_step(self):
        p = adjoint.test_point(8)
        ref = adjoint.Room(96, 8).gradient_adjoint(p)
        scale = max(abs(v) for v in ref)
        gap = lambda h: max(abs(a - b) for a, b in zip(adjoint.Room(96, 8).gradient_fd(p, central=True, step=h), ref)) / scale
        self.assertLess(gap(1e-5), 1e-8)
        self.assertGreater(gap(1e-13), 1e-3)

    def test_ad_follows_the_located_switch_and_is_blind_to_the_step_end_one(self):
        f = lambda p: eventnoise.day(p, 0.25, 'located')[0]
        for p in (19.6, 20.3):
            self.assertAlmostEqual(autodiff.thermostat_gradient(p, 0.25, 'located'), eventnoise.central_difference(f, p, 1e-4), delta=1e-3)
            self.assertEqual(autodiff.thermostat_gradient(p, 0.25, 'step end'), 0.0)

    def test_omc_exports_every_parameter_as_fixed_and_refuses_fmi3(self):
        rows = read_csv('omc_tunable_probe.csv')
        self.assertEqual(len(rows), 6)
        self.assertEqual({r['variability'] for r in rows}, {'fixed'})
        self.assertIn('Only version 1.0 & 2.0 are supported', read_csv('omc_fmi3_export.csv')[0]['result'])
        prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertIn('no FMU was executed', prov['not_run'])


class DataAndPages(unittest.TestCase):
    def test_the_data_folder_has_the_files(self):
        names = {p.name for p in DATA.iterdir()}
        for n in ('README.md', 'claims.json', 'provenance.json', 'mi_scale.csv', 'mi_pattern.csv', 'mi_rules.csv', 'mi_resistance.csv', 'est_kf.csv', 'est_mhe.csv', 'est_ekf.csv',
                  'mf_screen.csv', 'mf_twolevel.csv', 'rl_curve.csv', 'rl_reference.csv', 'ev_staircase.csv', 'ev_fd.csv', 'ev_ad.csv', 'ad_fd_error.csv', 'ad_summary.csv',
                  'commercial_b.csv', 'omc_hier.csv', 'omc_event_sens.csv', 'omc_tunable_probe.csv', 'omc_fmi3_export.csv'):
            self.assertIn(n, names)
        self.assertEqual(len(names), 24)
        readme = (DATA / 'README.md').read_text(encoding='utf-8')
        self.assertIn('No wall clock times', readme)

    def test_every_claim_is_in_the_six_pages(self):
        import build_figures
        claims = json.loads((DATA / 'claims.json').read_text(encoding='utf-8'))
        self.assertGreater(len(claims), 80)
        texts = ''.join(p.read_text(encoding='utf-8') for p in PAGES)
        self.assertEqual(build_figures.missing_claims(claims, texts), [])

    def test_the_commercial_table_matches_the_csv_and_the_sources(self):
        page = (OPT / 'l3-10-commercial-more.md').read_text(encoding='utf-8')
        for r in read_csv('commercial_b.csv'):
            self.assertIn(f"| {r['tool']} | {r['public_document_says']} | [{r['source']}]（{r['read_level']}） |", page)
        for n in range(832, 839):
            self.assertIn(f'- [{n}]', page)

    def test_the_pages_are_within_the_length_and_say_what_was_not_run(self):
        for p in PAGES:
            n = prose_chars(p.read_text(encoding='utf-8'))
            self.assertTrue(2500 <= n <= 4000, f'{p.name}: {n}')
        self.assertIn('実行していません', (OPT / 'l3-10-commercial-more.md').read_text(encoding='utf-8'))
        ad = (OPT / 'l3-11-ad-fmi3.md').read_text(encoding='utf-8')
        self.assertIn('FMU を実行して、方向微分と随伴微分の値を、有限差分や二重数と照合する実験はしていません', ad)
        self.assertIn('Unknown FMU version 3.0', ad)

    def test_the_pages_say_jacobian_in_katakana(self):
        for p in PAGES:
            self.assertNotIn('Jacobian', p.read_text(encoding='utf-8'), p.name)
        self.assertIn('ヤコビアン', (OPT / 'l3-11-ad-fmi3.md').read_text(encoding='utf-8'))

    def test_the_sources_use_only_the_numbers_of_this_session_and_reused_ones(self):
        import re
        mine, reused = set(range(832, 860)), {500, 572, 660, 661}
        used = set()
        for p in PAGES:
            used |= {int(x) for x in re.findall(r'^- \[(\d+)\] ', p.read_text(encoding='utf-8'), re.M)}
        self.assertTrue(used <= mine | reused, sorted(used - mine - reused))
        self.assertTrue(set(range(832, 857)) <= used)


if __name__ == '__main__':
    unittest.main()
