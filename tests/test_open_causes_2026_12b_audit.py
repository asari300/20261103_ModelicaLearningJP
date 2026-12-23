"""S194 が実験で解いた 22 文の、書き手とは独立の監査（S195）。再現した誤りと「実験が結論を見分けていない」ものを、ページの文と data/open-causes-2026-12b-audit/ で守る。

標準ライブラリだけ。omc・ネットワークは使わない（omc の結果は CSV を読むだけ。再実行は src/Modelica/open-causes-2026-12b/audit_omc_s195.py）。
時間の測定（parallel_load.csv）は記録で、定数と比べない。
"""
import csv
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/open-causes-2026-12b-audit'
S194 = ROOT / 'data/open-causes-2026-12b'
BOOK = ROOT / 'book'
for sub in ('src/Python/optimization', 'src/Python/solvers', 'tests'):
    sys.path.insert(0, str(ROOT / sub))
import audit2_opt as ao  # noqa: E402
import audit2_solvers as asv  # noqa: E402
import open_causes2_solvers as osv  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402


def table(name, base=DATA):
    with (base / name).open(newline='') as f:
        return list(csv.DictReader(f))


def page(rel):
    return (BOOK / 'deep-dive' / rel).read_text(encoding='utf-8')


def first(rows, **kw):
    hit = [r for r in rows if all(r[k] == str(v) for k, v in kw.items())]
    assert len(hit) == 1, (kw, len(hit))
    return hit[0]


class Provenance(unittest.TestCase):
    def test_names_the_omc_version(self):
        p = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertIn('1.28.0-dev.beta.2', p['omc'])
        self.assertIn('1.27.2', p['omc_note'])

    def test_readme_names_every_csv(self):
        text = (DATA / 'README.md').read_text(encoding='utf-8')
        for f in DATA.glob('*.csv'):
            self.assertIn(f.name, text, msg=f.name)


class DirectVsCgUnits(unittest.TestCase):
    """solvers L2-10: S194 は帯 Cholesky を乗加算で、CG を flop（乗加算の 2 倍）で数え、比が 2 倍ずれた。両方を乗加算にそろえる。"""

    def test_recount_in_multiply_adds(self):
        r1 = osv.direct_vs_cg_rows(((1, (800,)),))[0]
        self.assertGreater(r1['cg_madds'] / r1['direct_madds'], 1000)
        self.assertLess(r1['cg_madds'] / r1['direct_madds'], 2000)           # S194 のページの 3000 は flop と乗加算の混ぜ
        r32, r64 = (osv.direct_vs_cg_rows(((2, (n,)),))[0] for n in (32, 64))
        self.assertAlmostEqual(math.log(r32['cg_madds'] / r32['direct_madds']), 0.0, delta=0.15)   # 並ぶのは n = 1024
        self.assertGreater(r64['direct_madds'] / r64['cg_madds'], 1.5)                             # n = 4096 では CG が 1.8 倍少ない
        r3 = osv.direct_vs_cg_rows(((3, (6,)),))[0]
        self.assertGreater(r3['direct_madds'] / r3['cg_madds'], 4.5)
        self.assertLess(r3['direct_madds'] / r3['cg_madds'], 6.0)

    def test_the_cg_count_is_nnz_plus_five_vectors_per_iteration(self):
        r = osv.direct_vs_cg_rows(((2, (16,)),))[0]
        n = 16 * 16
        self.assertEqual(r['cg_madds'], r['cg_iterations'] * (5 * n + 5 * n))

    def test_tolerance_changes_the_ratio_by_less_than_a_third(self):
        for tol in (1e-6, 1e-10):
            base = osv.cg_iterations(32, 2, 1e-8)
            self.assertLess(abs(osv.cg_iterations(32, 2, tol) - base) / base, 0.15)

    def test_page(self):
        t = page('solvers/l2-10-sparse-krylov.md')
        self.assertNotIn('1/3000', t)
        self.assertNotIn('n = 4096 で並び、', t)
        for s in ('演算数（乗加算）', '1/1600', 'n = 1024 で並び', 'n = 4096 では CG が 1/1.8', 'CG が 1/5.2'):
            self.assertIn(s, t)


class LsOnOtherOdeSolvers(unittest.TestCase):
    """solvers L2-10: `-ls` が ODE のヤコビアンの解法に届かないことの対照。ODE ソルバー自身の旗 `-idaLS=spgmr` は歩数を変える。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('ls_other_solvers.csv')

    def test_ls_flags_leave_the_ode_untouched_on_ida_and_cvode(self):
        for solver in ('ida', 'cvode'):
            rows = [r for r in self.rows if r['model'] == 'OpenCauses.ChainOde' and r['solver'] == solver and r['flags'].startswith('-ls=')]
            self.assertEqual(len(rows), 3)
            self.assertEqual(len({(r['steps'], r['f_calls'], r['jac_calls']) for r in rows}), 1)
            self.assertTrue(all(float(r['max_diff_from_default']) == 0.0 for r in rows), msg=solver)

    def test_the_idals_control_changes_the_ode(self):
        ls = first(self.rows, model='OpenCauses.ChainOde', solver='ida', flags='-ls=lapack')
        sp = first(self.rows, model='OpenCauses.ChainOde', solver='ida', flags='-idaLS=spgmr')
        self.assertGreater(int(sp['steps']), 4 * int(ls['steps']))
        self.assertEqual(sp['jac_calls'], '0')

    def test_the_algebraic_loop_does_react_to_ls(self):
        rows = [r for r in self.rows if r['model'] == 'OpenCauses.LinLoop' and r['flags'].startswith('-ls=')]
        self.assertTrue(any(float(r['max_diff_from_default']) > 0.0 for r in rows))

    def test_gbode_default_is_esdirk4_and_jacobian_threads_is_not_listed(self):
        g = table('gbm_default.csv')
        d, e = first(g, flags='-s=gbode'), first(g, flags='-s=gbode -gbm=esdirk4')
        self.assertEqual((d['steps'], d['f_calls']), (e['steps'], e['f_calls']))
        self.assertIn('esdirk4', d['method_names_in_solver_log'])
        self.assertEqual(first(g, flags='-help (is -jacobianThreads listed?)')['method_names_in_solver_log'], 'not listed')

    def test_page(self):
        t = page('solvers/l2-10-sparse-krylov.md')
        self.assertIn('`ida`・`cvode` でも最大差は 0 です（`-idaLS=spgmr` は歩数を変える対照）', t)
        self.assertNotIn('`-lssMinSize` などが `dassl` の Newton 行列に及ぶか', t)       # ida・cvode・dassl の ODE で確かめた
        self.assertIn('omc 1.28.0-dev.beta.2 では、これらはモデルの代数方程式の線形系にだけ', t)


class EstimatorAcceptedSteps(unittest.TestCase):
    """solvers L2-2: 反例の `λh = 5` は DOPRI5 の安定の限界 3.3066 の外で、刻み制御は採用しない。採用された歩での反例は van der Pol にある。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('estimator_accepted.csv')

    def test_the_page_problem_is_conservative_on_every_accepted_step(self):
        for rtol in ('0.001', '1e-06', '1e-09'):
            r = first(self.rows, problem='decay lam=5 (the page)', rtol=rtol)
            self.assertEqual(r['below_true_error'], '0')
            self.assertLess(5.0 * float(r['largest_accepted_h']), 3.3066)

    def test_accepted_steps_below_the_true_error_exist_elsewhere(self):
        r = first(self.rows, problem='van der Pol mu=1', rtol='1e-06')
        self.assertEqual((int(r['compared']), int(r['below_true_error'])), (103, 3))
        self.assertGreater(int(first(self.rows, problem='van der Pol mu=1', rtol='0.001')['below_true_error']), 10)

    def test_recompute_two_cases(self):
        f, y0, t_end = osv.ESTIMATOR_PROBLEMS['van der Pol mu=1']
        acc, rej, ratios, _ = asv.accepted_steps(f, y0, t_end, 1e-6)
        self.assertEqual((len(ratios), sum(r < 1.0 for r in ratios)), (103, 3))
        f, y0, t_end = osv.ESTIMATOR_PROBLEMS['decay lam=5 (the page)']
        _, _, ratios, hmax = asv.accepted_steps(f, y0, t_end, 1e-3)
        self.assertTrue(all(r >= 1.0 for r in ratios))
        self.assertLess(5.0 * hmax, 3.3066)

    def test_page(self):
        t = page('solvers/l2-2-dormand-prince.md')
        self.assertNotIn('刻みが大きい（`λh = 5`）減衰などでは、真の誤差を下回ります', t)
        for s in ('採用された歩でも、van der Pol（μ = 1、rtol 1e-6）では 103 歩中 3 歩が下回りました', '安定の限界 3.3 の外で採用されません'):
            self.assertIn(s, t)
        self.assertIn('保守的になる傾向は一般には成り立ちません', t)


class BdfStartup(unittest.TestCase):
    """solvers L2-8: index 3 の BDF2 の y3 の「1 次」は、厳密な出発値から始めた始動の歩の誤差で、始動の後は 2 次。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('bdf_startup.csv')

    def order(self, index, k, subset, n_to):
        return float(first(self.rows, index=index, k=k, variable='y3' if index == 3 else 'y2', subset=subset, n_to=n_to)['order'])

    def test_operator_form_equals_s194_linear_solve_form(self):
        for index, k in ((3, 2), (3, 4), (2, 3)):
            a = asv.bdf_operator_errors(index, k, 160)
            b = osv.bdf_dae_errors(index, k, 160)
            self.assertAlmostEqual(a[0], b[1], delta=1e-9 + 1e-7 * b[1])
            if index == 3:
                self.assertAlmostEqual(a[1], b[2], delta=1e-9 + 1e-7 * b[2])

    def test_bdf2_y3_is_first_order_over_all_steps_and_second_order_after_the_start_up(self):
        for n_to in (80, 160, 320):
            self.assertAlmostEqual(self.order(3, 2, 'all steps', n_to), 1.0, delta=0.05)
            self.assertAlmostEqual(self.order(3, 2, 'after start-up', n_to), 2.0, delta=0.05)
        e_all = float(first(self.rows, index=3, k=2, variable='y3', subset='all steps', n_to=320)['error_to'])
        e_after = float(first(self.rows, index=3, k=2, variable='y3', subset='after start-up', n_to=320)['error_to'])
        self.assertGreater(e_all, 100 * e_after)

    def test_bdf4_y3_loses_one_order_to_the_start_up_only(self):
        self.assertAlmostEqual(self.order(3, 4, 'all steps', 80), 3.0, delta=0.1)
        self.assertGreater(self.order(3, 4, 'after start-up', 80), 3.8)

    def test_index_two_order_is_k(self):
        for k in (1, 2, 3):
            self.assertAlmostEqual(self.order(2, k, 'all steps', 80), k, delta=0.05)

    def test_page(self):
        t = page('solvers/l2-8-comparison.md')
        self.assertIn('index 3 の BDF2 の y3 は始動の歩を含めると 1 次（始動の後は 2 次。自作の 1 例）', t)
        self.assertNotIn('BDF2 の y3 は 1 次（自作の 1 例）', t)


class NewtonStaleJacobian(unittest.TestCase):
    """solvers L3-10: 1 回で打ち切った Newton が安定だったのは、歩ごとにヤコビアンを作り直した（線形陰的 Euler）から。最初の歩のものを使い続けると発散する。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('newton_stale.csv')

    def test_fresh_jacobian_is_stable_and_stale_is_not_for_strong_nonlinearity(self):
        for kappa in ('5000', '500000'):
            for steps in ('4', '10', '40'):
                self.assertEqual(first(self.rows, kappa=kappa, steps=steps, iterations=1, jacobian='every step')['stable'], 'True')
                self.assertEqual(first(self.rows, kappa=kappa, steps=steps, iterations=1, jacobian='never (from y0)')['stable'], 'False')
        for steps in ('4', '10', '40'):
            self.assertEqual(first(self.rows, kappa='50', steps=steps, iterations=1, jacobian='never (from y0)')['stable'], 'True')

    def test_recompute(self):
        self.assertEqual(asv.newton_stale_run(5000.0, 4, 1, 0)[0], False)
        self.assertEqual(asv.newton_stale_run(5000.0, 4, 1, 1)[0], True)
        self.assertEqual(asv.newton_stale_run(50.0, 10, 1, 0)[0], True)

    def test_page(self):
        t = page('solvers/l3-10-fixed-realtime.md')
        for s in ('これは歩ごとにヤコビアンを作り直した場合で', 'κ = 5e3 以上の 4・10・40 歩のすべてで発散しました'):
            self.assertIn(s, t)


class NominalDesignEdge(unittest.TestCase):
    """optimization L2-10: 矩形波の最良の周期 21600 s は、族の端（観測の全体の長さ）。動かないことは強い結果ではない。パルスの 4.5 時間は端でない。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('nominal_edge.csv')

    def test_the_best_square_wave_is_the_edge_of_the_family(self):
        self.assertEqual(len(self.rows), 10)
        for r in self.rows:
            self.assertEqual((r['best_period_s'], r['best_is_largest_period']), ('21600', 'True'))
            self.assertEqual(r['best_period_s'], r['horizon_s'])
            self.assertLess(float(r['shorter_neighbour_over_best']), 0.95)

    def test_the_best_pulse_is_inside(self):
        for r in self.rows:
            self.assertEqual(r['best_pulse_h'], '4.5')
            self.assertLess(float(r['pulse_shorter_over_best']), 1.0)
            self.assertLess(float(r['pulse_longer_over_best']), 1.0)

    def test_recompute(self):
        r = ao.nominal_edge_rows(scales=(0.25,))[0]
        self.assertEqual(r['best_is_largest_period'], 'True')

    def test_page(self):
        t = page('optimization/l2-10-experiment-design.md')
        for s in ('探した範囲の端（観測の全体の長さ）', '1 つ短い 20400 s は最良の 85〜94 %', '端なので、動かないのは強い結果ではありません', '端ではなく、前後の 0.5 時間は最良の 90〜99 %'):
            self.assertIn(s, t)


class IntervalReseed(unittest.TestCase):
    """optimization L1-13: 別の種で同じ絵になること。「標準偏差の 4.1 倍」は推定値のばらつきの単位で、式の標準偏差を単位にすると 3.0 倍。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('interval_reseed.csv')

    def test_other_seeds_give_the_same_picture(self):
        for lag in ('300', '600'):
            for p in ('G', 'C'):
                r = first(self.rows, lag_s=lag, parameter=p)
                self.assertGreater(float(r['formula_sd_over_spread']), 1.3)
                self.assertGreaterEqual(float(r['cover_centre_formula']), 0.98)
                self.assertLessEqual(float(r['cover_plant_spread']), 0.02)
        for p in ('G', 'C'):
            self.assertGreaterEqual(float(first(self.rows, lag_s='0', parameter=p)['cover_plant_formula']), 0.9)

    def test_units_of_the_bias(self):
        g = first(self.rows, lag_s='300', parameter='G')
        self.assertAlmostEqual(abs(float(g['bias_in_spreads'])), 4.1, delta=0.2)
        self.assertAlmostEqual(abs(float(g['bias_in_formula_sd'])), 3.0, delta=0.2)
        s194 = first(table('interval_decomposition.csv', S194), lag_s='300', parameter='C')
        self.assertAlmostEqual(abs(float(s194['bias_ln'])) / float(s194['formula_sd_ln_median']), 5.8, delta=0.1)

    def test_recompute_small(self):
        r = ao.interval_reseed(lags=(300.0,), n=30)[0]
        self.assertAlmostEqual(abs(r['bias_in_formula_sd']) / abs(r['bias_in_spreads']), 1.0 / r['formula_sd_over_spread'], places=6)

    def test_page(self):
        t = page('optimization/l1-13-validate-fit.md')
        for s in ('300 通りの推定値のばらつき（標準偏差）の 4.1 倍', '式の標準偏差を単位にすると 3.0 倍と 5.8 倍です'):
            self.assertIn(s, t)
        self.assertNotIn('真値から標準偏差の 4.1 倍', t)


class RidgeScale(unittest.TestCase):
    """optimization L2-5: 提案幅の最適が約 3 になるのは、この窓の尾根の事後分布（ガウスの対照は 2.38）。10 種の乱数の全部で同じ向き（対応のある比較）。"""

    def test_paired_comparison_in_every_seed(self):
        rows = table('ridge_scale.csv', S194)
        e = {(r['target'], int(r['seed']), float(r['l'])): float(r['esjd']) for r in rows}
        for s in range(10):
            self.assertGreater(e[('ridge', s, 3.0)], e[('ridge', s, 2.38)])
            self.assertGreater(e[('gauss', s, 2.38)], e[('gauss', s, 3.0)])

    def test_page(self):
        t = page('optimization/l2-5-bayes.md')
        self.assertIn('この窓の尾根では、最適な l は約 3 です', t)
        self.assertNotIn('尾根のある事後分布の最適な l は約 3', t)


class BayesReseed(unittest.TestCase):
    """optimization L2-5: 別の種（61000 から）で、S194 の 600 回の結果が同じ向きに出ること。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('bayes_reseed.csv')

    def hits(self, truth, tau, steps):
        r = first(self.rows, truth_from=truth, tau=tau, steps=steps)
        return int(r['hits_g']), int(r['hits_c']), int(r['runs'])

    def test_prior_draw_is_calibrated_within_three_binomial_sd(self):
        g, c, n = self.hits('prior', 1, 4000)
        sd = math.sqrt(n * 0.9 * 0.1)
        self.assertLess(abs(g - 0.9 * n), 3 * sd)
        self.assertLess(abs(c - 0.9 * n), 3 * sd)

    def test_fixed_truth_is_below_nominal_and_falls_with_a_wider_prior(self):
        n = self.hits('plant', 1, 4000)[2]
        sd = math.sqrt(n * 0.9 * 0.1)
        g1, g3, g10 = (self.hits('plant', t, 4000)[0] for t in (1, 3, 10))
        self.assertLess(g1, 0.9 * n - 2.5 * sd)         # 別の種では G が 2.9 標準偏差、C が 4.1 標準偏差下（S194 の種では 3.8 と 4.2）
        self.assertLess(self.hits('plant', 1, 4000)[1], 0.9 * n - 3 * sd)
        self.assertGreater(g1, g3)
        self.assertGreater(g3, g10)

    def test_a_ten_times_longer_chain_does_not_rescue_the_wide_prior(self):
        g, c, n = self.hits('plant', 10, 40000)
        self.assertLess(g / n, 0.8)
        self.assertLess(c / n, 0.8)


class ParallelLoad(unittest.TestCase):
    """solvers L3-11・optimization L1-11: S194 は「ほかのプロセスは動かず」と書いたが、測定中の負荷を記録していない。負荷を記録して測り直した（記録で、定数と比べない）。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('parallel_load.csv')

    def test_four_conditions_with_the_load_recorded(self):
        self.assertEqual(len(self.rows), 4)
        for r in self.rows:
            self.assertGreaterEqual(float(r['loadavg_before']), 0.0)
            self.assertGreater(float(r['slowdown']), 1.0)

    def test_pages(self):
        t = page('solvers/l3-11-parallel-gpu.md')
        self.assertNotIn('ほかのプロセスは動かず、', t)
        self.assertIn('測定中の負荷は記録しておらず', t)
        self.assertIn('伸びの原因は未解明です', t)
        o = page('optimization/l1-11-cost-reproducibility.md')
        self.assertIn('ほかのプロセスの影響は除けていません', o)
        self.assertNotIn('起動（0.01〜0.1 s）やほかのプロセスのためではなく', o)


class PageLimits(unittest.TestCase):
    PAGES = ('solvers/l2-10-sparse-krylov.md', 'solvers/l2-8-comparison.md', 'solvers/l2-2-dormand-prince.md', 'solvers/l3-10-fixed-realtime.md', 'solvers/l3-11-parallel-gpu.md',
             'optimization/l2-10-experiment-design.md', 'optimization/l1-13-validate-fit.md', 'optimization/l2-5-bayes.md', 'optimization/l1-11-cost-reproducibility.md')

    def test_prose_chars_within_four_thousand(self):
        for rel in self.PAGES:
            self.assertLessEqual(prose_chars(page(rel)), 4000, msg=rel)


if __name__ == '__main__':
    unittest.main()
