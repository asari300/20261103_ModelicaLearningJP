"""「理由は調べていません」としていた 46 文のうち、実験で切り分けた結果 data/open-causes-2026-12b/ の性質と、ページの数字の照合（S194）。

標準ライブラリだけ。omc・FMPy・Rumoca・ネットワークは使わない。omc の実行結果は CSV を読むだけ
（再実行は src/Modelica/open-causes-2026-12b/refresh_open_causes_2026_12b.py）。Python の実験のうち速いものは、ここで計算し直して CSV と照合する。
時間の測定（parallel_*.csv、cpu_speed.csv）は記録で、定数と比べない（比の形だけを確かめる）。
"""
import csv
import json
import math
import statistics
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/open-causes-2026-12b'
BOOK = ROOT / 'book'
for sub in ('src/Python/optimization', 'src/Python/solvers', 'tests'):
    sys.path.insert(0, str(ROOT / sub))
import open_causes2_opt as oo  # noqa: E402
import open_causes2_solvers as osv  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402


def table(name):
    with (DATA / name).open(newline='') as f:
        return list(csv.DictReader(f))


def page(rel):
    return (BOOK / 'deep-dive' / rel).read_text(encoding='utf-8')


def first(rows, **kw):
    hit = [r for r in rows if all(r[k] == str(v) for k, v in kw.items())]
    assert len(hit) == 1, (kw, len(hit))
    return hit[0]


class Provenance(unittest.TestCase):
    def test_names_the_omc_version_and_the_difference_from_the_pages(self):
        p = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertIn('1.28.0-dev.beta.2', p['omc'])
        self.assertIn('1.27.2', p['omc_note'])
        self.assertEqual(p['msl'], '4.1.0')

    def test_readme_exists_and_names_every_csv(self):
        text = (DATA / 'README.md').read_text(encoding='utf-8')
        for f in DATA.glob('*.csv'):
            self.assertIn(f.name, text, msg=f.name)


class IntervalMissIsBias(unittest.TestCase):
    """optimization L1-13: 区間が外れるのは、区間が狭いからではなく、推定値の中心が偏るから。page の前の説明（独立が崩れて狭くなる）は当たらない。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('interval_decomposition.csv')

    def test_formula_is_wider_than_the_spread_with_a_lag(self):
        for r in self.rows:
            if r['lag_s'] != '0':
                self.assertGreater(float(r['formula_sd_over_spread']), 1.3, msg=r)

    def test_bias_separates_hypotheses(self):
        for lag in ('300', '600'):
            for p in ('G', 'C'):
                r = first(self.rows, lag_s=lag, parameter=p)
                self.assertGreater(abs(float(r['bias_in_spreads'])), 4.0)          # H1 (bias): large
                self.assertLessEqual(float(r['cover_plant_spread']), 0.02)          # the empirical width does not rescue the interval
                self.assertGreaterEqual(float(r['cover_centre_formula']), 0.98)     # the formula's width is enough around the centre
        for p in ('G', 'C'):
            r = first(self.rows, lag_s='0', parameter=p)
            self.assertGreaterEqual(float(r['cover_plant_formula']), 0.93)         # control: no lag, no miss

    def test_recompute_with_fewer_seeds_gives_the_same_picture(self):
        r = oo.interval_decomposition(300, n=40)
        self.assertGreater(r['sd_ratio_g'], 1.2)
        self.assertLess(r['bias_in_spreads_g'], -3.0)
        self.assertGreater(r['bias_in_spreads_c'], 3.0)
        self.assertGreaterEqual(r['cover_centre_formula_g'], 0.9)
        self.assertLessEqual(r['cover_plant_spread_g'], 0.1)

    def test_page(self):
        t = page('optimization/l1-13-validate-fit.md')
        self.assertNotIn('偏りと狭さの寄与は切り分けていません', t)
        self.assertIn('原因は偏りです', t)
        g, c = first(self.rows, lag_s='300', parameter='G'), first(self.rows, lag_s='300', parameter='C')
        for s in (f"{abs(float(g['bias_in_spreads'])):.1f} 倍", f"{float(c['bias_in_spreads']):.1f} 倍", f"{float(g['formula_sd_over_spread']):.2f}", f"{float(c['formula_sd_over_spread']):.2f}"):
            self.assertIn(s.replace('1.35', '1.35').replace('1.41', '1.41'), t, msg=s)


class ParetoPower(unittest.TestCase):
    """optimization L1-7: 逸脱を 2 乗すると凸になるのは、前線が直線に近いためで、2 乗に限らない。"""

    def test_recompute_matches_csv(self):
        csv_rows = {(r['column'], r['transformed'], float(r['power'])): int(r['supported']) for r in table('pareto_power.csv')}
        for r in oo.power_scan() + oo.power_scan_cost():
            key = (r['column'], 'penalty' if r in oo.power_scan() else 'cost', r['power'])
            self.assertEqual(csv_rows[key], r['supported'], msg=key)

    def test_dev_front_is_nearly_a_line_and_s2_is_curved(self):
        ch = {c: [float(r['lambda_at_switch']) for r in table('pareto_chords.csv') if r['column'] == c] for c in ('dev', 'sq')}
        self.assertLess(max(ch['dev']) / min(ch['dev']), 1.5)
        self.assertGreater(max(ch['sq']) / min(ch['sq']), 100)

    def test_power_above_one_and_a_half_selects_every_design(self):
        s = {float(r['power']): int(r['supported']) for r in table('pareto_power.csv') if r['column'] == 'dev' and r['transformed'] == 'penalty'}
        self.assertEqual((s[0.5], s[1.0], s[1.5], s[3.0]), (2, 4, 15, 15))

    def test_page(self):
        t = page('optimization/l1-7-pareto-front.md')
        self.assertNotIn('は、調べていません。', t.split('この違いが出る理由')[1][:60] if 'この違いが出る理由' in t else '')
        self.assertNotIn('この違いが出る理由（2 乗にすると前線が凸になりやすいのか）は、調べていません', t)
        self.assertIn('前線の形によります', t)


class BayesCoverage(unittest.TestCase):
    """optimization L2-5:116: 90 % の区間が真値を含む割合が 85 % 前後なのは、チェーンの長さでなく、固定した真値での被覆だから。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('bayes_coverage_runs.csv')

    def hits(self, truth, tau, steps):
        r = [x for x in self.rows if x['truth_from'] == truth and x['tau'] == tau and x['steps'] == steps]
        return len(r), sum(int(x['hit_g']) for x in r), sum(int(x['hit_c']) for x in r), sum(int(x['lin_hit_g']) for x in r)

    def test_fixed_truth_is_below_nominal_and_the_prior_draw_is_not(self):
        n, g, c, _ = self.hits('plant', '1', '4000')
        self.assertEqual(n, 600)
        self.assertLess(g / n, 0.88)
        self.assertLess(c / n, 0.88)
        n, g, c, _ = self.hits('prior', '1', '4000')
        self.assertGreaterEqual(g / n, 0.88)
        self.assertGreaterEqual(c / n, 0.88)

    def test_not_a_matter_of_chain_length(self):
        n, g, _, _ = self.hits('plant', '1', '20000')
        self.assertEqual(n, 200)
        self.assertLess(g / n, 0.9)

    def test_a_weaker_prior_is_worse_at_a_fixed_truth(self):
        h = {tau: self.hits('plant', tau, '4000')[1] for tau in ('1', '3', '10')}
        self.assertGreater(h['1'], h['3'])
        self.assertGreater(h['3'], h['10'])

    def test_not_chance(self):
        # 600 回で 90 % の被覆なら 540 ± 7.3。観測 512 は 3.8 標準偏差下
        n, g, _, _ = self.hits('plant', '1', '4000')
        z = (g - 0.9 * n) / math.sqrt(n * 0.9 * 0.1)
        self.assertLess(z, -3.0)
        self.assertLess(oo.binomial_tail(60, 0.9, 51), 0.15)

    def test_page(self):
        t = page('optimization/l2-5-bayes.md')
        self.assertNotIn('原因は切り分けていません', t)
        self.assertIn('偶然ではありません', t)
        n, g, _, _ = self.hits('prior', '1', '4000')
        self.assertIn(f'{g} / {n}', t)


class RidgeScale(unittest.TestCase):
    """optimization L2-5:70: 尾根のある事後分布でも、最適な提案幅の l は約 3（ガウスの 2.38 より大きい）。"""

    def test_best_l_per_seed(self):
        rows = table('ridge_scale.csv')
        for target, lo, hi in (('ridge', 2.9, 3.6), ('gauss', 2.38, 2.38)):
            best = []
            for seed in sorted({int(r['seed']) for r in rows if r['target'] == target}):
                rs = [r for r in rows if r['target'] == target and int(r['seed']) == seed]
                best.append(float(max(rs, key=lambda r: float(r['esjd']))['l']))
            self.assertGreaterEqual(len(best), 10, msg=target)
            self.assertTrue(lo <= statistics.median(best) <= hi, msg=(target, best))

    def test_page(self):
        t = page('optimization/l2-5-bayes.md')
        self.assertNotIn('尾根のある事後分布は確かめていません', t)
        self.assertIn('この窓の尾根では、最適な l は約 3', t)       # S195: 範囲を「尾根のある事後分布」一般から、試した 1 つの窓の尾根に弱めた


class SwitchNoise(unittest.TestCase):
    """optimization L1-4:90: 切り替えが標本の間にあると、目的関数も勾配も誤差が大きい（1 つの例）。"""

    def test_recompute_matches_csv(self):
        csv_rows = {(r['case'], r['tol']): r for r in table('switch_noise.csv')}
        for r in oo.switch_noise_rows(tols=(1e-3,), steps=(1e-8,)):
            c = csv_rows[r['case'], '0.001']
            self.assertAlmostEqual(float(c['objective_error_max']), r['objective_error_max'], delta=1e-6 * max(1.0, r['objective_error_max']))
            self.assertAlmostEqual(float(c['grad_rel_error_h1e-08']), r['grad_rel_error_h1e-08'], places=6)

    def test_off_grid_switch_is_worse_than_smooth(self):
        rows = {(r['case'], r['tol']): r for r in table('switch_noise.csv')}
        for tol in ('0.001', '1e-05', '1e-07'):
            self.assertGreater(float(rows['switch between sample times', tol]['objective_error_max']), 5 * float(rows['smooth', tol]['objective_error_max']))
        self.assertGreater(float(rows['switch between sample times', '0.001']['grad_rel_error_h1e-08']), 100 * float(rows['smooth', '0.001']['grad_rel_error_h1e-08']))

    def test_page(self):
        t = page('optimization/l1-4-search-methods.md')
        self.assertNotIn('測っていません【未確認】', t)
        self.assertIn('1.5e-01', t)


class NominalDesign(unittest.TestCase):
    """optimization L2-10:94: 公称値が 0.25〜4 倍ずれても、最良の設計が動くのは端だけ。"""

    def test_best_square_wave_and_pulse_never_move(self):
        rows = table('nominal_design.csv')
        for fam in ('square wave, period', 'pulse, length (h)'):
            chosen = {r['chosen'] for r in rows if r['family'] == fam}
            self.assertEqual(len(chosen), 1, msg=(fam, chosen))

    def test_efficiency_is_high_even_when_it_moves(self):
        rows = [r for r in table('nominal_design.csv')]
        self.assertGreaterEqual(min(float(r['efficiency']) for r in rows), 0.93)
        moved = [r for r in rows if r['chosen'] != r['best_at_true']]
        for r in moved:
            self.assertIn((r['nominal'], float(r['scale'])), (('C', 0.25), ('G', 4.0)), msg=r)

    def test_recompute_two_scales(self):
        csv_rows = {(r['family'], r['nominal'], float(r['scale'])): r for r in table('nominal_design.csv')}
        for r in oo.nominal_sensitivity_rows(scales=(0.25, 1.0)):
            c = csv_rows[r['family'], r['nominal'], r['scale']]
            self.assertEqual(c['chosen'], str(r['chosen']))
            self.assertAlmostEqual(float(c['efficiency']), r['efficiency'], places=3)

    def test_page(self):
        t = page('optimization/l2-10-experiment-design.md')
        self.assertNotIn('ほかの族は確かめていません', t)
        self.assertIn('300 本の族', t)


class OmcOptimica(unittest.TestCase):
    """optimization L3-4: `objective=` は 1.28.0-dev.beta.2 では効く。1.27.2 で効かなかったのは版の違いと読める。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('objective_forms.csv')

    def test_objective_equals_the_mayer_form(self):
        a = float(first(self.rows, **{'class': 'V0', 'np': 1})['ipopt_objective'])
        b = float(first(self.rows, **{'class': 'V3', 'np': 1})['ipopt_objective'])
        self.assertAlmostEqual(a, b, places=6)
        self.assertAlmostEqual(a, -0.5578488, places=6)
        self.assertAlmostEqual(float(first(self.rows, **{'class': 'R0', 'np': 1})['ipopt_objective']), float(first(self.rows, **{'class': 'R2', 'np': 1})['ipopt_objective']), places=5)

    def test_function_of_finaltime_forms_do_not_build(self):
        for c in ('V1', 'V2', 'V4', 'R1'):
            r = [x for x in self.rows if x['class'] == c][0]
            self.assertEqual(r['build'], 'failed', msg=c)
            self.assertIn('to be a function', r['build_error'])

    def test_page(self):
        t = page('optimization/l3-4-omc-optimize.md')
        self.assertNotIn('原因は切り分けていません', t)
        self.assertIn('1.28.0-dev.beta.2', t)
        self.assertIn('-0.5578', t)
        # 固定している版（1.27.2）についての警告は弱めない
        self.assertIn('この教材が固定する 1.27.2 では', t)
        self.assertIn('Optimica の形の結果を、最適解として使わないでください', t)


class OverrideRule(unittest.TestCase):
    """optimization L3-1: 束縛が変えられるパラメータを含まなければ、従属していても変えられる。17 通りの範囲。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = {r['name']: r for r in table('override_map.csv')}

    def test_seventeen_patterns(self):
        self.assertEqual(len(self.rows), 17)

    def test_rule(self):
        changed = {n for n, r in self.rows.items() if r['changed'] == 'yes'}
        self.assertEqual(changed, {'a', 'p1', 'p2', 'p3', 'p6', 'p9', 'p10', 'p11', 'p13'})
        for n in ('p4', 'p5', 'p8', 'p12'):          # 変えられるパラメータ（a・p1・p2）を含む束縛
            self.assertEqual(self.rows[n]['changed'], 'no', msg=n)

    def test_evaluate_is_not_the_cause(self):
        self.assertEqual(self.rows['p1']['changed'], 'yes')        # 2*e (e が Evaluate) は変えられる
        self.assertEqual(self.rows['e']['changed'], 'no')

    def test_page(self):
        t = page('optimization/l3-1-omc-override-sweep.md')
        self.assertNotIn('原因は切り分けていません', t)
        self.assertIn('変えられるパラメータを含まなければ変えられました', t)


class AcceptableIter(unittest.TestCase):
    """optimization L1-12: acceptable_iter の既定は 15（omc 1.28.0-dev.beta.2 の同梱 Ipopt の実行で読んだ値）。"""

    def test_default_equals_explicit_fifteen(self):
        rows = {r['acceptable_iter_in_ipopt_opt']: r for r in table('acceptable_iter.csv')}
        self.assertEqual(rows['not written']['iterations'], rows['15']['iterations'])
        self.assertEqual((rows['3']['iterations'], rows['8']['iterations']), ('3', '8'))
        self.assertEqual(rows['not written']['iterations'], '15')

    def test_page(self):
        t = page('optimization/l1-12-stop-scale-start.md')
        self.assertNotIn('【未確認】Ipopt が `acceptable_tol` を使うときの', t)
        self.assertIn('`acceptable_iter` の既定の値', t)
        self.assertIn('15 と読めた', t)


class Gbode(unittest.TestCase):
    """solvers L1-8・L2-11: ほかの 5 モデルでも gbode の差が小さく、radauIIA3 の f は esdirk4 より少ない。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('gbode_other_models.csv')

    def get(self, model, solver, gbm, tol):
        return first(self.rows, model=model, solver=solver, gbm=gbm, tolerance=tol)

    def test_radau_uses_fewer_f_calls_than_esdirk4_in_every_case(self):
        n = 0
        for model in {r['model'] for r in self.rows}:
            for tol in ('1e-06', '1e-08'):
                e, r3 = self.get(model, 'gbode', 'esdirk4', tol), self.get(model, 'gbode', 'radauIIA3', tol)
                self.assertLess(int(r3['f_calls']), int(e['f_calls']), msg=(model, tol))
                n += 1
        self.assertEqual(n, 10)

    def test_gbode_has_the_smallest_difference_in_every_case(self):
        for model in {r['model'] for r in self.rows}:
            for tol in ('1e-06', '1e-08'):
                g = float(self.get(model, 'gbode', 'esdirk4', tol)['max_diff_from_reference'])
                for s in ('dassl', 'cvode'):
                    self.assertLess(g, float(self.get(model, s, '', tol)['max_diff_from_reference']), msg=(model, tol, s))

    def test_f_calls_are_two_to_four_times_dassl(self):
        ratios = []
        for model in {r['model'] for r in self.rows}:
            for tol in ('1e-06', '1e-08'):
                ratios.append(int(self.get(model, 'gbode', 'esdirk4', tol)['f_calls']) / int(self.get(model, 'dassl', '', tol)['f_calls']))
        self.assertGreaterEqual(min(ratios), 2.1)
        self.assertLessEqual(max(ratios), 4.4)

    def test_the_page_chain_rows_are_reproduced_on_this_version(self):
        self.assertEqual([self.get('StiffExperiments.Chain', 'dassl', '', '1e-06')[k] for k in ('steps', 'f_calls', 'jac_calls')], ['147', '178', '20'])
        self.assertEqual([self.get('StiffExperiments.Chain', 'gbode', 'esdirk4', '1e-06')[k] for k in ('steps', 'f_calls', 'jac_calls')], ['64', '527', '5'])

    def test_pages(self):
        self.assertNotIn('ほかのモデルは調べていません', page('solvers/l1-8-choosing.md'))
        self.assertIn('2.2〜4.3 倍', page('solvers/l1-8-choosing.md'))
        self.assertNotIn('別の問題では確かめていません', page('solvers/l2-11-radau-ros-imex.md'))
        self.assertIn('ほか 4 問題も 1.28.0-dev で同じ向き', page('solvers/l2-11-radau-ros-imex.md'))


class NonlinearInit(unittest.TestCase):
    """solvers L1-9: 3 モデル x 5 つの -nls x 8 開始値の 120 通りで 119 通りが成功。失敗は newton の、ヤコビアンが 0 の開始値だけ。"""

    def test_counts(self):
        rows = table('init_other_models.csv')
        self.assertEqual(len(rows), 120)
        bad = [r for r in rows if r['completed'] != 'yes']
        self.assertEqual([(r['model'], r['nls'], r['start']) for r in bad], [('OpenCauses.Cubic', 'newton', '0.5773502692')])

    def test_the_root_depends_on_the_start(self):
        rows = [r for r in table('init_other_models.csv') if r['model'] == 'OpenCauses.Cubic' and r['nls'] == 'mixed']
        self.assertEqual(len({round(float(r['initial_y']), 4) for r in rows}), 3)

    def test_page(self):
        t = page('solvers/l1-9-initialization.md')
        self.assertNotIn('【未確認】`Heater` 以外の非線形の初期化での omc の挙動', t)
        self.assertIn('119 通りが成功', t)


class LsScope(unittest.TestCase):
    """solvers L2-10:70: -ls はモデルの代数方程式の線形系に働き、ODE の Newton 行列には働かない。"""

    def test_ode_is_unchanged_and_the_loop_is_changed(self):
        rows = table('ls_scope.csv')
        ode = [r for r in rows if r['model'] == 'OpenCauses.ChainOde' and r['completed'] == 'yes']
        self.assertEqual({(r['steps'], r['f_calls'], r['jac_calls']) for r in ode}, {('252', '302', '40')})
        loop = {r['flags']: r for r in rows if r['model'] == 'OpenCauses.LinLoop'}
        self.assertEqual(loop['(default)']['solver_words_in_log_ls'], 'klu')
        self.assertEqual(loop['-ls=lapack']['solver_words_in_log_ls'], 'lapack')
        self.assertEqual(loop['-ls=lis -lssMinSize=10']['solver_words_in_log_ls'], 'lis')

    def test_umfpack_fails_in_this_omc(self):
        for r in table('ls_scope.csv'):
            if r['flags'] == '-ls=umfpack':
                self.assertEqual(r['completed'], 'no')

    def test_page(self):
        t = page('solvers/l2-10-sparse-krylov.md')
        self.assertNotIn('確かめていません【未確認】', t)
        self.assertIn('これらはモデルの代数方程式の線形系にだけ働きました', t)


class DirectVsCg(unittest.TestCase):
    """solvers L2-10:68: 帯の直接法と前処理なしの CG の演算数。1 次元は直接法、3 次元は小さい n から CG。

    S195: S194 は直接法を乗加算で、CG を flop（乗加算の 2 倍）で数え、比が 2 倍ずれていた。どちらも乗加算にそろえ、列名を *_madds にした（並ぶのは n = 4096 でなく n = 1024）。
    """

    @classmethod
    def setUpClass(cls):
        cls.rows = table('direct_vs_cg.csv')

    def test_recompute_two_rows(self):
        for d, ns in ((3, 6), (1, 50)):
            r = osv.direct_vs_cg_rows(((d, (ns,)),))[0]
            c = first(self.rows, d=d, n_side=ns)
            self.assertEqual((int(c['direct_madds']), int(c['cg_iterations']), int(c['cg_madds'])), (r['direct_madds'], r['cg_iterations'], r['cg_madds']))

    def test_crossovers(self):
        d1 = first(self.rows, d=1, n_side=800)
        self.assertGreater(int(d1['cg_madds']), 1000 * int(d1['direct_madds']))
        d2 = first(self.rows, d=2, n_side=32)            # S195: 並ぶのは n = 1024（S194 は n = 4096 としていた）
        self.assertLess(abs(math.log(int(d2['cg_madds']) / int(d2['direct_madds']))), 0.2)
        d3 = first(self.rows, d=3, n_side=6)
        self.assertGreater(int(d3['direct_madds']), 2 * int(d3['cg_madds']))

    def test_page(self):
        t = page('solvers/l2-10-sparse-krylov.md')
        self.assertNotIn('この教材では確かめていません [788]', t)


class EstimatorTracksTheLowerOrder(unittest.TestCase):
    """solvers L2-2:104: |y5 - y4| が y5 の真の誤差以上になるのは刻みが小さいときで、一般には成り立たない。"""

    def test_recompute_matches_csv(self):
        rows = osv.estimator_rows()
        csv_rows = table('estimator_ratio.csv')
        self.assertEqual(len(rows), len(csv_rows))
        for r, c in zip(rows, csv_rows):
            self.assertEqual((r['problem'], f"{r['h']:.6g}"), (c['problem'], c['h']))
            self.assertAlmostEqual(r['median_ratio5'], float(c['median_ratio5']), delta=1e-4 * r['median_ratio5'])

    def test_small_step_conservative_and_large_step_not(self):
        rows = table('estimator_ratio.csv')
        page_small = first(rows, problem='decay lam=5 (the page)', h='0.03')
        self.assertGreaterEqual(float(page_small['min_ratio5']), 16.0)
        page_large = first(rows, problem='decay lam=5 (the page)', h='1')
        self.assertEqual(float(page_large['frac_estimate_ge_true5']), 0.0)
        below = [r for r in rows if float(r['median_ratio5']) < 1.0]
        self.assertGreaterEqual(len(below), 5)

    def test_page(self):
        t = page('solvers/l2-2-dormand-prince.md')
        self.assertNotIn('一般に成り立つかは確かめていません', t)
        self.assertIn('保守的になる傾向は一般には成り立ちません', t)


class ReferenceOrder(unittest.TestCase):
    """solvers L1-4:95: 同じ方法の細かい刻みを基準にすると次数がずれる。より高次の方法を基準にすると厳密解と一致する。"""

    def test_recompute_matches_csv(self):
        rows = osv.reference_order_rows()
        csv_rows = table('reference_order.csv')
        self.assertEqual(len(rows), len(csv_rows))
        for r, c in zip(rows, csv_rows):
            self.assertEqual((r['method'], r['reference'], r['ref_div']), (c['method'], c['reference'], int(c['ref_div'])))
            self.assertAlmostEqual(r['order'], float(c['order']), places=4)

    def test_values(self):
        rows = table('reference_order.csv')
        self.assertAlmostEqual(float(first(rows, method='Euler', reference='same method', ref_div=2)['order']), 1.598, places=3)
        self.assertAlmostEqual(float(first(rows, method='Euler', reference='exact', ref_div=0)['order']), float(first(rows, method='Euler', reference='RK4', ref_div=2)['order']), places=4)
        self.assertGreater(float(first(rows, method='Euler', reference='same method', ref_div=64)['order']) - 1.0, 0.0)
        self.assertLess(abs(float(first(rows, method='Euler', reference='three grids', ref_div=0)['order']) - 1.0), 0.05)

    def test_page(self):
        t = page('solvers/l1-4-order-accuracy.md')
        self.assertNotIn('【未確認】の部分があります', t)
        self.assertIn('1.60', t)


class NewtonCut(unittest.TestCase):
    """solvers L3-10:72: 1 回で打ち切った Newton は安定だが、精度が落ちる。"""

    def test_stable_on_every_problem_and_inaccurate(self):
        rows = table('newton_cut.csv')
        self.assertGreaterEqual(len({r['problem'] for r in rows}), 5)
        one = [r for r in rows if r['method'] == '1 iteration']
        self.assertTrue(all(r['stable'] == 'True' for r in one))
        for p in {r['problem'] for r in rows}:
            ns = {int(r['steps']) for r in rows if r['problem'] == p}
            self.assertGreaterEqual(len(ns), 4, msg=p)
        e1 = float(first(rows, problem='chain n=20 kappa=500000', steps=4, method='1 iteration')['max_error'])
        ef = float(first(rows, problem='chain n=20 kappa=500000', steps=4, method='to residual 1e-12')['max_error'])
        self.assertGreater(e1, 1000 * ef)

    def test_recompute_one_case(self):
        name = "cubic y'=-y^3, y0=10"
        f, jac, y0, t_end, exact, _ = osv.newton_cut_problems()[name]
        ref = exact(t_end)
        y = list(y0)
        for _ in range(4):
            y = osv.be_step(f, jac, y, t_end / 4, 1)
        err = max(abs(a - b) for a, b in zip(y, ref))
        self.assertAlmostEqual(err, float(first(table('newton_cut.csv'), problem=name, steps=4, method='1 iteration')['max_error']), places=5)

    def test_page(self):
        t = page('solvers/l3-10-fixed-realtime.md')
        self.assertNotIn('強い非線形や大きな刻みでは確かめていません', t)
        self.assertIn('0.176', t)


class BdfOnDae(unittest.TestCase):
    """solvers L2-8:41: 定刻み BDF の次数は、線形の index 2 で k のまま、index 3 の代数変数 y3 では BDF1・2 で 1 次に落ちる（1 例）。"""

    def test_recompute_matches_csv(self):
        rows = osv.bdf_order_rows()
        csv_rows = table('bdf_index.csv')
        for r, c in zip(rows, csv_rows):
            self.assertEqual((r['index'], r['k']), (int(c['index']), int(c['k'])))
            self.assertAlmostEqual(r['error_y2'], float(c['error_y2']), delta=1e-9 + 1e-6 * r['error_y2'])

    def test_orders(self):
        rows = table('bdf_index.csv')
        for k in (1, 2, 3):
            self.assertAlmostEqual(float(first(rows, index=2, k=k)['order_y2']), k, delta=0.05)
        for k, want in ((1, 1.0), (2, 1.0), (3, 3.0)):
            self.assertAlmostEqual(float(first(rows, index=3, k=k)['order_y3']), want, delta=0.05)

    def test_page(self):
        t = page('solvers/l2-8-comparison.md')
        self.assertNotIn('高 index への収束は【未確認】', t)
        self.assertIn('BDF2 の y3 は始動の歩を含めると 1 次', t)       # S195: 始動の後は 2 次（test_open_causes_2026_12b_audit.py）


class ParallelRecord(unittest.TestCase):
    """solvers L3-11・optimization L1-11: 4 並列で 1 つの仕事の時間が伸びる。起動と負荷の偏りは小さく、論理 CPU の割り当てでも差は小さい。原因は未解明。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = table('parallel_record.csv')

    def test_task_time_grows_with_workers_and_start_cost_is_small(self):
        w = {int(r['workers']): r for r in self.rows if r['start_method'] == 'fork'}
        self.assertGreater(float(w[4]['task_inside_s']), 1.2 * float(w[1]['task_inside_s']))
        for r in self.rows:
            self.assertLess(float(r['cold_s']) - float(r['warm_s']), 0.2, msg=r)

    def test_prediction_from_the_slower_task_time_explains_the_wall_time(self):
        w = {int(r['workers']): r for r in self.rows if r['start_method'] == 'fork'}
        pred = 16 / 4 * float(w[4]['task_inside_s'])
        self.assertLess(abs(pred - float(w[4]['warm_s'])) / float(w[4]['warm_s']), 0.15)

    def test_layouts_differ_by_few_percent(self):
        a, b = [float(r['warm_s']) for r in table('parallel_pinned.csv')]
        self.assertLess(abs(a - b) / min(a, b), 0.08)

    def test_threads_flag_is_rejected_by_this_omc(self):
        rows = table('jacobian_threads.csv')
        self.assertEqual(rows[0]['completed'], 'yes')
        for r in rows[1:]:
            self.assertEqual(r['completed'], 'no')
            self.assertIn('invalid command line option', r['note'])

    def test_pages(self):
        t = page('solvers/l3-11-parallel-gpu.md')
        self.assertNotIn('調べていません【未確認】', t)
        self.assertNotIn('これらのフラグで速くなるかを確かめていません', t)
        self.assertIn('invalid command line option', t)
        self.assertIn('伸びの原因は未解明です', t)
        o = page('optimization/l1-11-cost-reproducibility.md')
        self.assertNotIn('（切り分けていません）', o)
        self.assertIn('原因は未解明', o)


class FmuDirectional(unittest.TestCase):
    """optimization L3-2:89: 4 モデル x 2 つの旗の 8 本の FMU は、どれも宣言が false で、同じ未実装の文言を持つ。FMU は呼んでいない。"""

    def test_all_eight(self):
        rows = table('fmu_directional.csv')
        self.assertEqual(len(rows), 8)
        for r in rows:
            self.assertEqual((r['built'], r['provides_directional_derivative'], r['stub_text_in_binary']), ('yes', 'false', 'yes'))

    def test_page(self):
        t = page('optimization/l3-2-fmi-flags.md')
        self.assertNotIn('別のモデルで返るかは【未確認】', t)


class OmcSentencesNameTheirVersion(unittest.TestCase):
    """omc の結果のうち 1.28.0-dev.beta.2 でだけ確かめた文は、版を主語に書く（教材と CI が固定する版は 1.27.2）。"""

    def test_each_sentence_names_the_dev_version_next_to_the_claim(self):
        want = {
            'solvers/l2-10-sparse-krylov.md': 'omc 1.28.0-dev.beta.2 では、これらはモデルの代数方程式の線形系にだけ',
            'optimization/l3-1-omc-override-sweep.md': 'omc 1.28.0-dev.beta.2 の 17 通りでは、',
            'solvers/l1-8-choosing.md': 'omc 1.28.0-dev.beta.2 では、ほかの 5 モデルでも',
            'solvers/l2-11-radau-ros-imex.md': 'ほか 4 問題も 1.28.0-dev で',
            'optimization/l3-2-fmi-flags.md': 'omc 1.28.0-dev.beta.2 の 4 モデルの FMU 8 本',
            'solvers/l3-11-parallel-gpu.md': '手元の omc 1.28.0-dev.beta.2 の実行体は `-jacobianThreads`',
            'optimization/l3-4-omc-optimize.md': '1.28.0-dev.beta.2 では -0.5578',
        }
        for rel, s in want.items():
            self.assertIn(s, page(rel), msg=rel)


class PageLimits(unittest.TestCase):
    PAGES = ('optimization/l1-4-search-methods.md', 'optimization/l1-7-pareto-front.md', 'optimization/l1-11-cost-reproducibility.md', 'optimization/l1-12-stop-scale-start.md',
             'optimization/l1-13-validate-fit.md', 'optimization/l2-10-experiment-design.md', 'optimization/l2-5-bayes.md', 'optimization/l3-1-omc-override-sweep.md',
             'optimization/l3-2-fmi-flags.md', 'optimization/l3-4-omc-optimize.md', 'solvers/l1-4-order-accuracy.md', 'solvers/l1-8-choosing.md', 'solvers/l1-9-initialization.md',
             'solvers/l2-10-sparse-krylov.md', 'solvers/l2-11-radau-ros-imex.md', 'solvers/l2-2-dormand-prince.md', 'solvers/l2-8-comparison.md', 'solvers/l3-10-fixed-realtime.md',
             'solvers/l3-11-parallel-gpu.md')

    def test_prose_chars_within_four_thousand(self):
        for rel in self.PAGES:
            self.assertLessEqual(prose_chars(page(rel)), 4000, msg=rel)

    def test_no_open_reason_sentence_is_left_in_the_settled_pages(self):
        for rel in self.PAGES:
            t = page(rel)
            for s in ('原因は切り分けていません', '理由は調べていません', '切り分けていません）'):
                self.assertNotIn(s, t, msg=(rel, s))


class LedgerAndCandidates(unittest.TestCase):
    """S172 の台帳に S194 の結果が入り、(u) の 46 文がすべて 3 つの結論のどれかになっている。上流の候補は 12 件。"""

    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / 'doc/audit/2026-12-23-s172-unknowns-ledger.md').read_text(encoding='utf-8')

    def test_counts_add_up_to_180(self):
        rows = {}
        for line in self.text.split('\n'):
            parts = [c.strip() for c in line.strip('|').split('|')]
            if len(parts) == 3 and (parts[0].startswith('(') or parts[0] == '合計') and parts[1].isdigit():
                rows[parts[0]] = (int(parts[1]), int(parts[2]) if parts[2].isdigit() else None)
        self.assertEqual(sum(v[0] for k, v in rows.items() if k != '合計'), 180)
        self.assertEqual(rows['合計'], (180, 52))

    def test_every_settled_row_names_s194_and_the_three_outcomes(self):
        lines = [ln for ln in self.text.split('\n') if ln.startswith('| book/') and 'S194' in ln]
        self.assertEqual(len(lines), 46)
        self.assertEqual(sum(1 for ln in lines if '| u | S194: 試したが未解明' in ln), 5)
        self.assertEqual(sum(1 for ln in lines if '| d | S194 で (d) へ' in ln), 19)
        self.assertEqual(sum(1 for ln in lines if ln.split('|')[3].strip() in ('a', 'b', 'c')), 22)

    def test_no_row_is_left_as_not_started(self):
        self.assertNotIn('今回は影響の大きい項目を先にし、着手していない', self.text)

    def test_upstream_candidates_were_only_appended(self):
        t = (ROOT / 'doc/reports/2026-12-17-upstream-candidates.md').read_text(encoding='utf-8')
        heads = [ln for ln in t.split('\n') if ln.startswith('## ') and ln[3:4].isdigit()]
        self.assertEqual(len(heads), 12)
        self.assertIn('まだ送らない', t.split('## 10.')[1])


if __name__ == '__main__':
    unittest.main()
