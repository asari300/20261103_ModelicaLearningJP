"""最適化の掘り下げ資料の marimo ノートブック src/marimo/dd_optimization_*.py の試験（S151）。marimo を import しない（core で回る）。

- 静的: 構文、`marimo.App(` と `app.run()`、`# no-mo:` の行、外部 URL なし、`/home/` なし、参照するパスの実在、対応するページへのリンク、
  ノートの中に算法を書かない（セル以外の関数がない）、README・索引・対応ページの一覧に載っている
- 数値: 部品 src/marimo/_dd_optimization.py を既定の値で計算し、data/optimization*/ の CSV と文字列で照合する
- 乱数: random() だけを使う計算（無作為な点・局所探索・多スタート）は CSV と一致を assert する。shuffle・choice・sample・randrange を使う計算
  （ラテン超方格・Morris・差分進化）は Python の版で列が変わりうる（data/optimization-l2b/README.md、l2c/README.md）ので、
  CSV との一致を assert にせず、性質（各軸の区間に 1 点ずつ、など）だけを見る（CI の core は 3.12、CSV は 3.14.7 で作成）
実際の marimo の実行は CI の marimo ジョブ（scripts/marimo_check.sh）。
"""
import ast
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_optimization as dd  # noqa: E402

PAGES = ROOT / 'book/deep-dive/optimization'
PATH_REF = re.compile(r'(?:\.\./\.\./)?((?:book|data|src|doc)/[A-Za-z0-9_./-]+\.(?:md|svg|csv|py|json))')
EXTERNAL = re.compile(r'(?:<(?:script|link|iframe|img)\b[^>]*\b(?:src|href)\s*=\s*["\']?(?:https?:)?//|@import|fonts\.(?:googleapis|gstatic)\.com|https?://)', re.I)
# ノート → 対応するページ（冒頭の 3 行に書くページ）
PAGE_OF = {
    'dd_optimization_sweep.py': ('l1-1-sweep-and-doe.md',),
    'dd_optimization_sensitivity.py': ('l1-2-sensitivity.md', 'l2-3-adjoint.md'),
    'dd_optimization_identify.py': ('l1-3-identification.md', 'l2-1-least-squares-qr-svd.md', 'l2-5-bayes.md'),
    'dd_optimization_search.py': ('l1-4-search-methods.md', 'l1-5-gradient-methods.md', 'l1-6-global-methods.md'),
    'dd_optimization_pareto.py': ('l1-7-pareto-front.md', 'l2-8-nsga2.md'),
    'dd_optimization_mpc.py': ('l1-9-multistep-mpc.md', 'l2-7-shooting.md'),
    'dd_optimization_constrained.py': ('l2-2-kkt-sqp-interior-point.md',),
}


def read(path):
    return Path(path).read_text(encoding='utf-8')


NOTEBOOKS = [ROOT / 'src/marimo' / name for name in PAGE_OF]        # S151 の 7 本。新しいページの本数は tests/test_marimo_dd_optimization_extra.py（S167）


def csv(rel):
    return dd.csv_rows(rel)


def sci2(x):
    return f'{x:.2e}'


class NotebookFiles(unittest.TestCase):
    def test_the_seven_notebooks_exist(self):
        self.assertEqual(len(PAGE_OF), 7)
        for path in NOTEBOOKS:
            self.assertTrue(path.is_file(), path.name)

    def test_each_is_a_marimo_script_without_algorithms(self):
        for path in NOTEBOOKS:
            text = read(path)
            with self.subTest(path.name):
                tree = ast.parse(text)
                self.assertRegex(text, r'(?m)^app = marimo\.App\(')
                self.assertRegex(text, r'if __name__ == "__main__":\n    app\.run\(\)\n$')
                self.assertRegex(text, r'(?m)^# no-mo: ')
                # セル（`def _(...)`）だけ。探索法・積分器・最適化の算法をノートに書き写さない
                self.assertEqual({n.name for n in tree.body if isinstance(n, ast.FunctionDef)}, {'_'})
                self.assertNotIn('run_modelica(', text)

    def test_no_external_url_and_no_absolute_home_path(self):
        for path in NOTEBOOKS + [ROOT / 'src/marimo/_dd_optimization.py']:
            text = read(path)
            with self.subTest(path.name):
                self.assertIsNone(EXTERNAL.search(text))
                self.assertNotIn('/home/', text)

    def test_the_helper_calls_the_existing_functions_and_defines_no_algorithm(self):
        # 部品に置くのは束ね・表・図・CSV の読み出しだけ。最適化の算法（反復の本体）は src/Python/optimization/ にある
        text = read(ROOT / 'src/marimo/_dd_optimization.py')
        for name in ('doe.', 'sens.', 'idf.', 'sr.', 'gd.', 'go.', 'pa.', 'hz.', 'shooting.', 'kkt.', 'lsq.', 'bayes.', 'adjoint.'):
            self.assertIn(name, text)
        self.assertNotRegex(text, r'(?m)^def (golden|nelder|newton|bfgs|gauss|householder|metropolis|nsga2)')

    def test_referenced_paths_exist_and_the_page_is_linked_near_the_top(self):
        for path in NOTEBOOKS:
            text = read(path)
            refs = set(PATH_REF.findall(text))
            with self.subTest(path.name):
                for ref in sorted(refs):
                    self.assertTrue((ROOT / ref).is_file(), ref)
                head = text[:text.index('## スライド 1')]
                for page in PAGE_OF[path.name]:
                    self.assertIn(f'book/deep-dive/optimization/{page}', head, '冒頭の 3 行に対応ページのリンクが必要')
                self.assertIn('動かすもの', head)
                self.assertIn('見るもの', head)
                self.assertIn('確かめること', head)

    def test_listed_in_the_readme_and_the_index(self):
        readme, index = read(ROOT / 'src/marimo/README.md'), read(PAGES / 'index.md')
        self.assertIn('[_dd_optimization.py](_dd_optimization.py)', readme)
        for name in PAGE_OF:
            with self.subTest(name):
                self.assertIn(f'[{name}]({name})', readme)
                self.assertIn(f'src/marimo/{name}', index)

    def test_the_notebook_a_page_names_exists_and_belongs_to_it(self):
        guided = 0
        for page in PAGES.glob('l*.md'):
            for name in re.findall(r'src/marimo/(dd_optimization_\w+\.py)', read(page)):
                guided += 1
                with self.subTest(f'{page.name}: {name}'):
                    self.assertTrue((ROOT / 'src/marimo' / name).is_file())
                    if name in PAGE_OF:                  # 新しいノート（S167）の所属は test_marimo_dd_optimization_extra.py が見る
                        self.assertIn(page.name, PAGE_OF[name])
        self.assertGreater(guided, 0)


class Sweep(unittest.TestCase):
    def test_grid_and_run_count_rows(self):
        live = dd.sweep_rows()
        self.assertEqual(len(live), 42)
        for c, r in zip(csv('optimization/grid_sweep.csv'), live):
            self.assertEqual((c['status'], c['energy_kwh'], c['deviation_kh']),
                             (r['status'], '' if r['energy'] is None else f"{r['energy']:.3f}", '' if r['dev'] is None else f"{r['dev']:.2f}"))
        for c, (k, n, t) in zip(csv('optimization/run_count.csv'), dd.doe.run_count_table()):
            self.assertEqual((c['runs'], c['total_seconds_at_12_s']), (str(n), f'{t:.0f}'))
        self.assertTrue(math.isnan(dd.energy_column(live)[0]))

    def test_random_design_equals_the_csv_but_the_lhs_is_checked_by_property(self):
        def flat(points):
            return [f'{v:.6f}' for p in points for v in p]
        self.assertEqual(flat(dd.design_points('random', 16, dd.DEFAULT_SEED)), flat(dd.csv_design_points('random')))       # random() だけ。版によらない
        for pts in (dd.design_points('lhs', 16, dd.DEFAULT_SEED), dd.csv_design_points('lhs')):
            for axis in (0, 1):
                self.assertEqual(dd.doe.strata_hit(pts, axis, 16), 16)          # 各軸の 16 区間に 1 点ずつ
        ok, n = dd.csv_match(zip(flat(dd.design_points('lhs', 16, dd.DEFAULT_SEED)), flat(dd.csv_design_points('lhs'))))
        self.assertEqual(n, 32)
        self.assertTrue(0 <= ok <= n)        # shuffle の列は版で変わりうるので、一致の数は assert にしない
        self.assertEqual(dd.design_row('grid', 16, 0)['hit'], 4.0)

    def test_error_study_rows(self):
        e = dd.error_study()
        c = {r['design']: r for r in csv('optimization/design_error.csv')}
        self.assertEqual(f"{abs(e['grid_err']):.3f}", c['midpoint grid']['error_or_rmse_kwh'])
        self.assertEqual((f"{e['random']['hit']:.2f}", f"{e['random']['rmse']:.3f}"), (c['random']['strata_hit_of_16'], c['random']['error_or_rmse_kwh']))
        self.assertEqual(f"{e['lhs']['hit']:.2f}", c['latin hypercube']['strata_hit_of_16'])        # 性質（16 区間のすべて）
        self.assertLess(e['lhs']['rmse'], e['random']['rmse'])                                         # 性質。末尾の桁は版で変わりうる
        self.assertLess(abs(e['grid_err']), e['lhs']['rmse'])


class Sensitivity(unittest.TestCase):
    def test_finite_difference_scan_and_the_chart(self):
        for c, r in zip(csv('optimization/fd_step_scan.csv'), dd.fd_scan()):
            self.assertEqual((c['relative_step'], c['forward_rel_error'], c['central_rel_error']), (f'{r[1]:.3e}', f'{r[2]:.3e}', f'{r[3]:.3e}'), c['exponent_of_h'])
        svg = dd.fd_chart(7.0)
        self.assertTrue('<svg' in svg and svg.isascii())

    def test_adjoint_counts_and_forward_sensitivity(self):
        for c, r in zip(csv('optimization-l2b/adj_counts.csv'), dd.adjoint.count_study()):
            self.assertEqual((c['fd_forward'], c['fd_central'], c['forward_sensitivity'], c['adjoint']), tuple(str(r[k]) for k in ('fd_forward', 'fd_central', 'forward', 'adjoint')))
        for c in csv('optimization-l2b/adj_rk4_steps.csv'):
            r = dd.rk4_row(int(c['steps']))
            self.assertEqual((f"{r['sg']:.8f}", f"{r['sc']:.8f}"), (c['S_G'], c['S_C']))
        self.assertTrue(dd.count_chart(dd.adjoint.count_study(), 8).isascii())

    def test_morris_shape_and_the_csv_by_property(self):
        rows, runs = dd.morris_rows(12, 127)
        self.assertEqual((len(rows), runs), (5, 72))                    # r (k + 1)。choice と shuffle を使うので値は assert にしない
        csv_rows = csv('optimization/morris.csv')
        self.assertEqual([r['name'] for r in rows], [c['parameter'] for c in csv_rows])
        ok, n = dd.csv_match((f"{r['mu_e']:.3f}", c['mu_star_energy_kwh']) for r, c in zip(rows, csv_rows))
        self.assertEqual(n, 5)
        self.assertEqual(sorted(dd.morris_rank(12, 127)), sorted(r['name'] for r in rows))
        self.assertTrue(0 <= ok <= n)


class Identify(unittest.TestCase):
    def test_window_rows_equal_the_csv(self):
        for c, r in zip(csv('optimization/window.csv'), dd.window_table()):
            self.assertEqual((c['points'], c['condition_number'], c['predicted_sd_g_percent'], c['predicted_sd_c_percent'], c['correlation']),
                             (str(r['points']), f"{r['cond']:.3f}", f"{r['sd_g'] * 100:.3f}", f"{r['sd_c'] * 100:.3f}", f"{r['rho']:.3f}"))
        for c, r in zip(csv('optimization-l2/lsq_window.csv'), dd.lsq_window_rows()):
            self.assertEqual((c['sigma_1'], c['sigma_2'], c['cond'], c['weak_ln_g'], c['weak_ln_c']), (f"{r['s1']:.4f}", f"{r['s2']:.4f}", f"{r['cond']:.2f}", f"{r['weak_g']:.4f}", f"{r['weak_c']:.4f}"))
            self.assertLess(r['normal_vs_qr'], 1e-12)       # 丸めの床の値。桁は機種で変わりうるので上限だけ

    def test_bayes_linear_rows_equal_the_csv(self):
        for c in csv('optimization-l2c/bayes_linear.csv'):
            p = dd.posterior_row(int(c['window_s']))
            self.assertEqual((c['sd_G_flat_pct'], c['sd_C_flat_pct'], c['sd_G_prior_pct'], c['sd_C_prior_pct'], c['mle_G'], c['mle_C'], c['map_G'], c['map_C']),
                             (f"{p['flat_sd_g'] * 100:.2f}", f"{p['flat_sd_c'] * 100:.2f}", f"{p['post_sd_g'] * 100:.2f}", f"{p['post_sd_c'] * 100:.2f}",
                              f"{p['mle_g']:.2f}", f"{p['mle_c']:.0f}", f"{p['map_g']:.2f}", f"{p['map_c']:.0f}"), c['window_s'])

    def test_the_default_fit_is_the_page_fit_and_the_noise_scale_works(self):
        f = dd.window_fit(3600)
        self.assertEqual((f"{f['g']:.2f}", f"{f['c']:.0f}"), ('78.91', '1000767'))                       # bayes_linear.csv の 3600 s
        self.assertEqual(dd.noisy_window(3600, 1.0)[1], dd.bayes.subset(3600)[1])                         # 倍率 1 は同じデータ
        quiet, loud = dd.window_fit(3600, 0.25), dd.window_fit(3600, 2.0)
        self.assertAlmostEqual(loud['sd_g'] / quiet['sd_g'], 8.0, places=6)                               # 予測した標準偏差は雑音に比例
        self.assertGreater(abs(dd.window_fit(3600, 1.0, 34)['g'] - f['g']), 0.0)                           # 種を変えると推定値が変わる
        self.assertEqual(len(dd.seed_fits(3600, 1.0, range(33, 41))), 8)

    def test_the_shortest_window_reports_a_failed_fit_instead_of_raising(self):
        # S153: 1800 s（4 点）で種 9 のとき、G が 0 に落ちて ZeroDivisionError になり、ノートのセルが落ちた
        self.assertTrue(dd.window_fit(1800, 1.0, 9)['failed'])
        self.assertFalse(dd.window_fit(1800, 1.0, 33)['failed'])
        fits = dd.seed_fits(1800, 1.0, range(33, 41))
        self.assertEqual(len(fits), 8)
        self.assertTrue(any(math.isnan(g) for _, g, _ in fits))

    def test_polynomial_study_equals_the_csv_within_an_order_of_magnitude(self):
        live = {(r['design'], r['degree']): r for r in dd.lsq_poly_live()}
        for c in csv('optimization-l2/lsq_poly.csv'):
            r = live[(c['design'], int(c['degree']))]
            self.assertEqual(f"{r['cond']:.2e}", c['cond_a'])
            for key, col in (('normal', 'err_normal'), ('qr', 'err_qr'), ('svd', 'err_svd')):
                self.assertLess(abs(math.log10(max(r[key], 1e-18)) - math.log10(float(c[col]))), 1.0, (c['design'], c['degree'], key))


class Search(unittest.TestCase):
    def test_methods_at_the_near_start_equal_the_csv(self):
        rows = {r['key']: r for r in dd.fit_methods(dd.idf.START)}
        se = {r['method']: r for r in csv('optimization/search_evals.csv')}
        for key, method in (('golden', 'golden section on C (G fixed at 100)'), ('NM raw 1', 'Nelder-Mead, raw 1'), ('NM raw 10pct', 'Nelder-Mead, raw 10'),
                            ('NM scaled', 'Nelder-Mead, scaled'), ('NM log', 'Nelder-Mead, log'), ('GN', 'Gauss-Newton (iterations)')):
            self.assertEqual(str(rows[key]['count']), se[method]['evaluations'], key)
            self.assertEqual(f"{rows[key]['sse']:.6f}", se[method]['sse_k2'], key)
        gm = {r['method']: r for r in csv('optimization/gradient_methods.csv') if r['variables'] == 'log' and r['start'] == 'near'}
        for key, method in (('steepest', 'steepest'), ('Newton', 'newton'), ('BFGS', 'bfgs'), ('LM', 'levenberg-marquardt')):
            self.assertEqual((str(rows[key]['count']), str(rows[key]['f_evals']), str(rows[key]['g_evals'])), (gm[method]['iterations'], gm[method]['f_evals'], gm[method]['grad_evals']), key)
        self.assertTrue(dd.count_bar(list(rows.values())).isascii())
        self.assertTrue(dd.trace_chart(list(rows.values())).isascii())

    def test_far_start_plain_gauss_newton_does_not_reach_the_minimum(self):
        far = {r['key']: r for r in dd.fit_methods(dd.idf.FAR_START)}
        self.assertEqual(far['GN']['status'], 'diverged')
        for key in ('BFGS', 'LM', 'Newton', 'steepest'):
            self.assertEqual(far[key]['status'], 'converged', key)
            self.assertEqual(f"{far[key]['g']:.2f}", '100.96')

    def test_bimodal_golden_section_equals_the_page(self):
        text = read(PAGES / 'l1-4-search-methods.md')
        for a, b in ((-2.0, 2.0), (0.0, 2.0)):
            x, f, n = dd.bimodal_run(a, b)
            self.assertIn(f'| [{a:g}, {b:g}] | {x:.4f} | {f:.4f} | {n} |', text)

    def test_one_start_and_multistart_success_rates_equal_the_csv_and_de_is_checked_by_property(self):
        g = {(r['method'], r['budget']): r for r in csv('optimization/global_study.csv') if r['dimension'] == '2'}
        for method, budget in (('NM 1 start', None), ('multistart', 200), ('multistart', 1000)):      # random() だけ。版によらない
            rate, med = dd.success_rate(method, budget, 200)
            c = g[(method, '' if budget is None else str(budget))]
            self.assertEqual((f'{rate:.1f}', f'{med:.1f}'), (c['success_percent'], c['median_evaluations']), (method, budget))
        rate, med = dd.success_rate('DE pop 20', 1000, 40)          # sample と randrange を使う。値は assert にせず、範囲だけ
        self.assertTrue(0.0 <= rate <= 100.0 and 20 <= med <= 1000)

    def test_a_trial_is_reproducible_for_a_seed_and_differs_for_another(self):
        a, b = dd.rastrigin_trial('NM 1 start', 129), dd.rastrigin_trial('NM 1 start', 129)
        self.assertEqual((a['best'], a['evals']), (b['best'], b['evals']))
        self.assertEqual(len(a['history']), a['evals'])
        self.assertTrue(all(x >= y for x, y in zip(a['history'], a['history'][1:])))     # ここまでの最良値は増えない
        other = [dd.rastrigin_trial('NM 1 start', s)['best'] for s in range(130, 140)]
        self.assertTrue(any(abs(v - a['best']) > 1e-6 for v in other))
        self.assertTrue(dd.history_chart([('a', a['history'])]).isascii())


class Pareto(unittest.TestCase):
    def test_designs_flags_and_choices_equal_the_csv(self):
        d = dd.designs()
        csv_rows = csv('optimization/pareto_designs.csv')
        self.assertEqual(len(d), 17)
        fs, hs = dd.pareto_sets('sq')
        fd, hd = dd.pareto_sets('dev')
        for i, (c, r) in enumerate(zip(csv_rows, d)):
            self.assertEqual((c['cost_yen'], c['sq_deviation_k2h'], c['deviation_kh']), (f"{r['cost']:.2f}", f"{r['sq']:.3f}", f"{r['dev']:.3f}"))
            self.assertEqual((int(c['front_sq']), int(c['weighted_sq']), int(c['front_dev']), int(c['weighted_dev'])), (int(i in fs), int(i in hs), int(i in fd), int(i in hd)))
        for c in (x for x in csv('optimization/pareto_lambda.csv') if x['penalty'] == 'sq'):
            self.assertEqual(d[dd.pa.weighted_choice(dd.points('sq'), float(c['lambda']))]['name'], c['chosen_design'])
        for c in csv('optimization/pareto_penalty.csv'):
            self.assertEqual(d[dd.pa.penalty_choice(dd.points('dev'), dd.pa.LIMIT, float(c['mu']))]['name'], c['chosen_design'])
        e = dd.pa.epsilon_choice(dd.points('dev'), dd.pa.LIMIT)
        self.assertLessEqual(dd.points('dev')[e][1], dd.pa.LIMIT)

    def test_failure_strategies_equal_the_csv(self):
        live = dd.failure_rows()
        for c in csv('optimization/pareto_failure.csv'):
            r = live[c['strategy']]
            self.assertEqual((c['status'], c['evaluations'], c['failed_runs']), (r['status'], str(r['evals']), str(r['failed'])))

    def test_the_middle_toy_point_is_never_chosen_by_a_weight_and_the_chart_includes_the_nsga_front(self):
        self.assertNotIn('B', dd.toy_choices([10 ** (k / 10) for k in range(-20, 21)]))
        front = dd.nsga_front()
        self.assertEqual(len(front), len(csv('optimization-l2c/nsga_front_seed0.csv')))
        svg = dd.pareto_chart('dev', [(0, 'a')], front)
        self.assertTrue('<svg' in svg and svg.isascii())
        self.assertTrue(dd.pareto_chart('sq').isascii())


class Mpc(unittest.TestCase):
    def test_closed_loop_rows_equal_the_csv(self):
        for c in csv('optimization/horizon_closed_loop.csv'):
            n, r = int(c['steps']), float(c['resistance_k_per_kw'])
            x = dd.gradient_run(n, r) if c['method'] == 'gradient' else dd.binary_run(n, r)
            self.assertEqual((f"{x['energy']:.3f}", f"{x['dev']:.3f}", f"{x['sq']:.3f}", str(x['evals']), f"{x['per_solve']:.1f}"),
                             (c['energy_kwh'], c['deviation_kh'], c['sq_deviation_k2h'], c['evaluations'], c['evaluations_per_solve']), (c['method'], n, r))
        self.assertTrue(dd.evals_chart(4).isascii())

    def test_unstable_rows_and_the_three_shooting_methods_equal_the_csv(self):
        for c in csv('optimization-l2b/shoot_unstable.csv'):
            r = dd.unstable_row(int(c['steps']))
            self.assertEqual((f"{r['lam_t']:g}", f"{r['sens']:.3e}", f"{r['exp_lam_t']:.3e}", f"{r['seg_sens']:.3e}"), (c['lambda_T'], c['dx_dU1'], c['exp_lambda_T'], c['dx_per_segment']))
            self.assertLess(r['err_multiple'], 1e-9)                    # 多重射撃は桁を失わない
        self.assertGreater(dd.unstable_row(40)['err_single'], 1.0)      # 単一射撃は λT = 20 で全桁を失う
        rows, info = dd.room_shooting()
        for c, r in zip(csv('optimization-l2b/shoot_sizes.csv'), rows):
            self.assertEqual((c['method'], c['variables'], c['equality_constraints'], c['multiply_adds']), (r['method'], str(r['variables']), str(r['constraints']), str(r['flops'])))
        self.assertEqual(info['active'], 32)
        self.assertTrue(dd.unstable_chart(1.0).isascii())


class Constrained(unittest.TestCase):
    def test_penalty_barrier_auglag_and_sqp_rows_equal_the_csv(self):
        for c, r in zip(csv('optimization-l2/kkt_penalty.csv'), dd.kkt.penalty_path(dd.MUS_PENALTY)):
            self.assertEqual((c['x'], c['y'], c['violation'], c['lambda_estimate'], c['cond_hessian'], c['newton_steps']),
                             (f"{r['x'][0]:.6f}", f"{r['x'][1]:.6f}", f"{r['violation']:.3e}", f"{r['lam_est']:.6f}", f"{r['cond']:.1f}", str(r['steps'])))
        for c, r in zip(csv('optimization-l2/kkt_barrier.csv'), dd.kkt.barrier_path(dd.MUS_BARRIER)):
            self.assertEqual((c['x'], c['y'], c['g'], c['gap'], c['lambda_estimate'], c['newton_steps']),
                             (f"{r['x'][0]:.6f}", f"{r['x'][1]:.6f}", f"{r['g']:.3e}", f"{r['gap']:.3e}", f"{r['lam_est']:.6f}", str(r['steps'])))
        for c, r in zip(csv('optimization-l2/kkt_auglag.csv'), dd.kkt.augmented_lagrangian()):
            self.assertEqual((c['violation'], c['lambda'], c['newton_steps']), (f"{r['violation']:.3e}", f"{r['lam']:.6f}", str(r['steps'])))
        for c, r in zip(csv('optimization-l2/kkt_sqp.csv'), dd.kkt.sqp()):
            self.assertEqual((c['x'], c['y'], c['lambda']), (f"{r['x'][0]:.8f}", f"{r['x'][1]:.8f}", f"{r['lam']:.8f}"))
        ref = {r['item']: r['value'] for r in csv('optimization-l2/kkt_reference.csv')}
        x, lam, fv = dd.constrained_reference()
        self.assertEqual((f'{x[0]:.8f}', f'{x[1]:.8f}', f'{lam:.8f}', f'{fv:.8f}'), (ref['x'], ref['y'], ref['lambda'], ref['f']))
        for e, d, minus_lam in dd.sensitivity_rows():
            self.assertEqual(f'{d:.8f}', ref[f'df_deps_{e:g}'])
            self.assertAlmostEqual(minus_lam, -lam)

    def test_the_default_paths_and_charts_and_the_tightening_is_monotone(self):
        pen, bar = dd.penalty_rows(4), dd.barrier_rows(6)
        self.assertEqual([r['mu'] for r in pen], list(dd.MUS_PENALTY))
        self.assertEqual([f"{r['mu']:g}" for r in bar], [f'{m:g}' for m in dd.MUS_BARRIER])
        self.assertTrue(all(a['violation'] > b['violation'] > 0 for a, b in zip(pen, pen[1:])))
        self.assertTrue(all(a['gap'] > b['gap'] > 0 for a, b in zip(bar, bar[1:])))
        self.assertTrue(all(r['g'] < 0 for r in bar))        # 障壁法は内側から
        for svg in (dd.path_chart(pen, bar), dd.multiplier_chart(pen, bar)):
            self.assertTrue('<svg' in svg and svg.isascii())

    def test_the_room_multipliers_equal_the_sensitivity_and_the_barrier_rows_equal_the_csv(self):
        room = {r['item']: r['value'] for r in csv('optimization-l2/kkt_room_summary.csv')}
        total, dj, low, n = dd.room_multiplier_check(0.01)
        self.assertEqual((n, f'{total:.6f}', f'{dj:.6f}', f'{low:.6f}'), (int(room['active_upper']), room['nu_sum'], room['dJ_dcap_central'].lstrip('-'), room['nu_min']))
        for c, r in zip(csv('optimization-l2/kkt_room_barrier.csv'), dd.room_barrier_live()):
            self.assertEqual((c['mu'], c['newton_steps'], c['cost']), (f"{r['mu']:g}", str(r['steps']), f"{r['cost']:.6f}"))


if __name__ == '__main__':
    unittest.main()
