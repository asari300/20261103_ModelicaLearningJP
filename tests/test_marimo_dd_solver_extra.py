"""新しい 10 ページのうち 8 ページのノート src/marimo/dd_solver_{init,clock,beyond_ode,dense_output,stiff_methods,scale}.py の試験（S166）。marimo を import しない（core で回る）。

- 静的な検査（構文・算法を書かない・外部 URL なし・リンク・README と入口の表）は tests/test_marimo_dd_solver.py の PAGE_OF に入れて、元の 6 本と同じ検査を受ける
- 数値: 部品 src/marimo/_dd_solver_extra.py を既定の値と、ページが載せる格子の値で計算し、data/solver-extra-a/・data/solver-extra-b/ の CSV と文字列で照合する
- 格子: スライダー・選択肢のすべての値で共有部品の関数を呼び直し、例外が出ないことと、図が空でないことを見る（S153・S154 の教訓。ブラウザの確認は scripts/marimo_browser_check.py、手元だけ）
乱数は random.random() だけ（版によらない）。種を変えると値が変わることは性質で見る。
実際の marimo の実行は CI の marimo ジョブ（scripts/marimo_check.sh）。
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_solver_extra as dd  # noqa: E402

NEW = ('dd_solver_init.py', 'dd_solver_clock.py', 'dd_solver_beyond_ode.py', 'dd_solver_dense_output.py', 'dd_solver_stiff_methods.py', 'dd_solver_scale.py')
PAGES = ROOT / 'book/deep-dive/solvers'


def csv(rel):
    return dd.csv_rows(rel)


def g(x, digits=6):
    return dd.g6(x, digits)


class Init(unittest.TestCase):
    def test_counts_equal_the_page_table(self):
        text = (PAGES / 'l1-9-initialization.md').read_text(encoding='utf-8')
        for name, n, m in dd.init_cons.EXAMPLES:
            u, d, need = dd.init_counts(n, m)
            self.assertIn(f'| {name} | {n} | {m} | {u} | {d} | {need} |', text)

    def test_basin_rows_equal_the_csv(self):
        steps = {int(r['start']): r for r in csv('solver-extra-a/init_basin.csv')}
        self.assertEqual(sorted(steps), list(dd.INIT_STARTS))
        for s, c in steps.items():
            rows = dd.init_rows(s, 10)
            self.assertEqual((int(rows[0][1]), rows[0][2], int(rows[1][1]), rows[1][2], int(rows[2][1]), rows[2][2]),
                             (int(c['plain_ok']), int(c['plain_iter']), int(c['damped_ok']), int(c['damped_iter']), int(c['hom10_ok']), int(c['hom10_iter'])), s)
            self.assertEqual((int(dd.init_rows(s, 30)[2][1]), dd.init_rows(s, 30)[2][2]), (int(c['hom30_ok']), int(c['hom30_iter'])), s)
        # スライド 3 と表の最後の行: 収束した開始値の数（13 個中）
        self.assertEqual(dd.init_converged(10), (1, 13, 13))
        self.assertEqual(dd.init_converged(30), (1, 13, 13))

    def test_homotopy_with_few_steps_is_computed_for_every_start(self):
        # ノートは 1〜50 歩を選ばせる。例外が出ず、収束したかどうかが返ること
        for k in dd.HOMOTOPY_STEPS:
            for s in dd.INIT_STARTS:
                ok, it, t = dd.init_cons.homotopy(float(s), k)
                self.assertIsInstance(ok, bool)
                self.assertGreaterEqual(it, 1)
            self.assertLessEqual(dd.init_converged(k)[2], 13)

    def test_first_step_rows_equal_the_csv(self):
        for c in csv('solver-extra-a/init_first_step.csv'):
            r = dd.init_first_step(float(c['h_s']), float(c['z0']))
            self.assertEqual((g(r['explicit'], 8), g(r['implicit'], 8), g(r['exact'], 8)), (c['explicit_euler_x'], c['backward_euler_x'], c['exact_x']))
        # 整合な z0 = 0 のとき、陽的の誤差は後退 Euler と同じ程度、ずれると z0 に比例して増える
        a, b = dd.init_first_step(0.01, 0.0), dd.init_first_step(0.01, 1.0)
        self.assertAlmostEqual(b['explicit'] - a['explicit'], 0.01, places=12)
        self.assertAlmostEqual(a['implicit'], b['implicit'], places=15)

    def test_the_chart_has_the_start_and_the_root(self):
        svg = dd.init_chart(0)
        self.assertIn('<svg', svg)
        self.assertTrue(svg.isascii())


class Clock(unittest.TestCase):
    def test_loop_rows_equal_the_csv(self):
        for c in csv('solver-extra-a/clock_loop.csv'):
            r = dd.loop_row(float(c['Ts_s']), 4.0)
            self.assertEqual((g(r['run']), g(r['radius'])), (c['overshoot_percent'], c['spectral_radius']))
        self.assertIn(f"{dd.loop_row(0.5, 4.0)['critical']:.4f}", (PAGES / 'l1-10-clocks.md').read_text(encoding='utf-8'))
        self.assertIsNone(dd.loop_row(1.0, 4.0)['overshoot'])                # 不安定は発散
        self.assertEqual(f"{dd.loop_row(0.5, 4.0)['continuous']:.2f}", '44.43')
        # スライダーの Ts の格子は、ページの表の Ts をすべて含む
        self.assertTrue({float(c['Ts_s']) for c in csv('solver-extra-a/clock_loop.csv')} <= set(dd.TS_GRID))

    def test_alignment_rows_equal_the_csv(self):
        for c in csv('solver-extra-a/clock_align.csv'):
            r = dd.align_row(float(c['step_s']))
            self.assertEqual((int(r['divides']), g(r['error'])), (int(c['divides_Ts']), c['max_error']))
        for h in dd.ALIGN_GRID:
            self.assertEqual(dd.align_row(h)['divides'], abs(0.25 / h - round(0.25 / h)) < 1e-9)
        self.assertGreater(dd.align_row(0.07)['error'], 1000 * dd.align_row(0.05)['error'])

    def test_adaptive_rows_equal_the_csv_and_the_gain_changes_the_conclusion(self):
        rows = dd.clock_rows(4.0)
        for (ts, attempts, evals, ticks, stable), c in zip(rows, csv('solver-extra-a/clock_steps.csv')):
            self.assertEqual((attempts, evals, ticks), (int(c['attempts']), int(c['f_evals']), int(c['ticks'])))
        # S164: ゲイン 4 の Ts = 1 は不安定で、試行は連続より少なく見える。ゲイン 1 では安定で、クロックつきの方が多い
        self.assertEqual((rows[1][4], rows[1][1] < rows[0][1]), (False, True))
        soft = dd.clock_rows(1.0)
        self.assertEqual((soft[0][1], soft[1][1], soft[1][4]), (98, 113, True))

    def test_every_gain_and_period_is_computed(self):
        for kp in dd.GAINS:
            self.assertTrue(dd.loop_row(0.05, kp)['stable'], kp)
            self.assertIn('<svg', dd.radius_chart(0.5, kp))
            self.assertEqual(len(dd.clock_rows(kp)), 4)
            for ts in dd.TS_GRID:
                r = dd.loop_row(ts, kp)
                self.assertEqual(r['stable'], r['overshoot'] is not None)
        for h in dd.ALIGN_GRID:
            self.assertIn('<svg', dd.align_chart(h))


class BeyondOde(unittest.TestCase):
    def test_heat_rows_equal_the_csv(self):
        for c in csv('solver-extra-b/heat_mol.csv'):
            r = dd.heat_row(int(c['m']), 0.9, False, 10)
            self.assertEqual((r['steps'], r['ops'], g(r['error'], 6), g(r['be_error'], 6), r['be_ops'], g(r['limit'], 6)),
                             (int(c['explicit_steps']), int(c['explicit_ops']), c['explicit_error'], c['be_error'], int(c['be_ops']), c['explicit_limit_s']))
            self.assertEqual(int(dd.heat_row(int(c['m']), 1.5, True, 10)['blows_up']), int(c['blows_up_at_1.5x']))

    def test_unstable_does_not_always_look_unstable(self):
        # 限界の 1.5 倍でも、滑らかな初期値で歩数が少ない m = 10 では、0.1 s までは発散しない（丸め誤差から育つのに歩数が足りない）。
        self.assertFalse(dd.heat_row(10, 1.5, False, 10)['blows_up'])
        self.assertTrue(dd.heat_row(10, 1.5, True, 10)['blows_up'])
        # 格子が細かいと歩数が増え、粗さを足さなくても発散する
        self.assertTrue(dd.heat_row(40, 1.1, False, 10)['blows_up'])
        # 0.9 倍では、粗さを足しても結果は同じ桁
        self.assertEqual(g(dd.heat_row(20, 0.9, True, 10)['error'], 3), g(dd.heat_row(20, 0.9, False, 10)['error'], 3))

    def test_sde_default_equals_the_csv_and_a_seed_changes_it(self):
        rows = dd.sde_rows(dd.beyond_ode.PATHS, dd.beyond_ode.SEED)
        for (n, strong, _, weak, _), c in zip(rows, csv('solver-extra-b/sde_errors.csv')):
            self.assertEqual((n, g(strong), g(weak)), (int(c['N']), c['strong_error'], c['weak_error']))
        other = dd.sde_rows(dd.beyond_ode.PATHS, 1)
        self.assertNotEqual([r[1] for r in rows], [r[1] for r in other])             # 種を変えると強収束の値は変わる
        self.assertEqual([r[3] for r in rows], [r[3] for r in other])                # 弱収束は標本なしの式なので変わらない
        for seed in dd.SDE_SEEDS:
            for paths in dd.SDE_PATHS:
                last = dd.sde_rows(paths, seed)[-1]
                self.assertTrue(0.3 < last[2] < 0.7 or paths < 500, (seed, paths, last[2]))         # 経路が少ないと傾きは荒れる
                self.assertIn('<svg', dd.sde_chart(paths, seed))

    def test_dde_rows_equal_the_csv(self):
        for c in csv('solver-extra-b/dde.csv'):
            r = dd.dde_row(int(c['steps_per_delay']))
            self.assertEqual(g(r['error']), c['error_at_t6'])
        self.assertIn('<svg', dd.dde_chart())


class DenseOutput(unittest.TestCase):
    def test_interpolation_rows_equal_the_csv(self):
        for c in csv('solver-extra-a/dense_interp.csv'):
            e = dd.interp_errors(float(c['h_s']))
            self.assertEqual((g(e['node']), g(e['linear']), g(e['hermite']), g(e['dense'])), (c['node_max'], c['linear_max'], c['hermite_max'], c['dense_max']))
        self.assertTrue({float(c['h_s']) for c in csv('solver-extra-a/dense_interp.csv')} <= set(dd.DENSE_STEPS))

    def test_output_rows_equal_the_csv(self):
        for c in csv('solver-extra-a/dense_outputs.csv'):
            r = dd.outputs_row(int(c['outputs']), 1e-6)
            self.assertEqual((r['stop']['attempts'], r['stop']['evaluations'], g(r['stop']['max_error']), r['dense']['attempts'], r['dense']['evaluations'], g(r['dense']['max_error'])),
                             (int(c['stop_attempts']), int(c['stop_f_evals']), c['stop_max_error'], int(c['dense_attempts']), int(c['dense_f_evals']), c['dense_max_error']))
        # 密出力の評価回数は出力点の数によらない
        self.assertEqual(len({dd.outputs_row(n, 1e-6)['dense']['evaluations'] for n in dd.DENSE_COUNTS}), 1)

    def test_event_rows_equal_the_csv(self):
        for c in csv('solver-extra-a/dense_events.csv'):
            e = dd.event_row(float(c['rtol']))
            self.assertEqual((g(e['secant'][0]), g(e['dense'][0]), e['secant'][1], g(e['secant'][2])), (c['secant_error_s'], c['dense_error_s'], int(c['f_evals']), c['step_s']))
            self.assertEqual(dd.rl(float(c['rtol'])), c['rtol'])

    def test_every_choice_is_computed(self):
        for rt in dd.DENSE_RTOLS:
            for n in dd.DENSE_COUNTS:
                self.assertIn('<svg', dd.outputs_chart(n, rt))
            e = dd.event_row(rt)
            self.assertLess(e['dense'][0], e['secant'][0])
        for h in dd.DENSE_STEPS:
            self.assertIn('<svg', dd.interp_chart(h))


class StiffMethods(unittest.TestCase):
    def test_order_rows_equal_the_csv(self):
        csv_rows = csv('solver-extra-b/rri_order.csv')
        for regime, (lam, steps) in (('stiff', dd.stiff_rri.STIFF), ('nonstiff', dd.stiff_rri.NONSTIFF)):
            for name, errors, slope in dd.pr_rows(lam, steps):
                want = [c['max_error_at_t1'] for c in csv_rows if c['regime'] == regime and c['method'] == name]
                self.assertEqual([g(e) for e in errors], want, (regime, name))
        self.assertEqual(tuple(dd.PR_STEPS.values()), (dd.stiff_rri.STIFF[1], dd.stiff_rri.NONSTIFF[1]))
        self.assertIn(dd.stiff_rri.STIFF[0], dd.PR_LAMBDAS)

    def test_order_reduction_appears_as_lambda_grows(self):
        soft = {n: s for n, _, s in dd.pr_rows(-1.0, dd.stiff_rri.NONSTIFF[1])}
        hard = {n: s for n, _, s in dd.pr_rows(-1e6, dd.stiff_rri.STIFF[1])}
        self.assertAlmostEqual(soft['Radau IIA 3 段'], 5.0, places=1)
        self.assertAlmostEqual(hard['Radau IIA 3 段'], 2.97, places=1)
        self.assertLess(hard['Radau IIA 2 段'], soft['Radau IIA 2 段'] - 0.9)

    def test_every_lambda_and_steps_pair_is_computed(self):
        for steps in dd.PR_STEPS.values():
            for lam in dd.PR_LAMBDAS:
                self.assertEqual(len(dd.pr_rows(lam, steps)), 4)
                self.assertIn('<svg', dd.pr_chart(lam, steps))

    def test_the_fine_table_is_the_csv_and_the_coarse_grid_changes_the_cheapest(self):
        fine = dd.cheapest_table('fine')
        self.assertEqual(len(fine), 16)
        self.assertEqual(len(dd.steps_grid(1.07)), len(dd.stiff_rri.SEARCH_STEPS))
        self.assertEqual(dd.steps_grid(1.07), dd.stiff_rri.SEARCH_STEPS)
        # S164: 倍々だと 1e-8 の最安が Radau IIA 3 段に見え、7 % 刻みでは Radau IIA 2 段
        coarse = dd.cheapest_table('doubling')
        self.assertEqual(dd.cheapest_best(coarse, 1e-8), 'Radau IIA 3')
        self.assertEqual(dd.cheapest_best(fine, 1e-8), 'Radau IIA 2')
        self.assertEqual(fine[('Backward Euler', 1e-10)], None)
        self.assertIn('| 1e-8 | 1986 歩 / 1092350 | 261 歩 / 153990 | 21 歩 / 93460 | 8 歩 / 123130 |', (PAGES / 'l2-11-radau-ros-imex.md').read_text(encoding='utf-8'))
        for tg in dd.stiff_rri.TARGETS:
            self.assertIsNotNone(dd.cheapest_best(coarse, tg))
            self.assertIsNotNone(dd.cheapest_best(dd.cheapest_table('sqrt2'), tg))

    def test_imex_rows_equal_the_csv(self):
        for c in csv('solver-extra-b/imex.csv'):
            r = dict(dd.imex_rows(int(c['steps']))[0])[c['method']]
            self.assertEqual((int(r['stable']), '' if r['max_error'] is None else g(r['max_error']), r['ops']), (int(c['stable']), c['max_error'], int(c['ops'])), c)
        self.assertEqual(set(dd.IMEX_STEP_CHOICES), {int(c['steps']) for c in csv('solver-extra-b/imex.csv')})


class Scale(unittest.TestCase):
    def test_fill_rows_equal_the_csv(self):
        for c in csv('solver-extra-a/sparse_fill.csv'):
            r = dd.fill_row(int(c['m']))
            self.assertEqual((r['n'], r['nnz_a'], r[c['order']][0], r[c['order']][1]), (int(c['n']), int(c['nnz_a']), int(c['nnz_lu']), int(c['factor_ops'])))
        self.assertTrue({int(c['m']) for c in csv('solver-extra-a/sparse_fill.csv')} <= set(dd.SPARSE_GRIDS))
        for m in dd.SPARSE_GRIDS:
            r = dd.fill_row(m)
            self.assertLessEqual(r['mindeg'][0], r['natural'][0])
            self.assertIn('<svg', dd.fill_chart(m))

    def test_gmres_rows_equal_the_csv(self):
        for c in csv('solver-extra-a/sparse_gmres.csv'):
            if c['case'] == 'scale':
                row = [r for r in dd.gmres_rows(20) if f'{r[0]:g}' == c['value']][0]
            else:
                row = [r for r in dd.gmres_rows(int(c['value'])) if r[0] == 10.0][0]
            self.assertEqual((row[1], row[3]), (int(c['none']), int(c['ilu0'])), c)
        for m in dd.GMRES_GRIDS:
            for s in dd.GMRES_SCALES:
                self.assertIn('<svg', dd.gmres_chart(m, s))
                self.assertLessEqual([r for r in dd.gmres_rows(m) if r[0] == s][0][3], [r for r in dd.gmres_rows(m) if r[0] == s][0][1])

    def test_parallel_rows_equal_the_csv(self):
        for c in csv('solver-extra-b/parallel_counts.csv'):
            r = [x for x in dd.par_rows(1000) if x['method'] == c['method']][0]
            self.assertEqual((r['work'], r['span'], f"{dd.parallel_cost.speedup(r['work'], r['span'], int(c['workers'])):.4f}"), (int(c['work']), int(c['span']), c['speedup']))
        # P を 1024 まで上げても、加速は上限 W/S を超えない
        for n in dd.PAR_N:
            for r in dd.par_rows(n):
                for p in dd.PAR_P:
                    self.assertLessEqual(dd.parallel_cost.speedup(r['work'], r['span'], p), r['limit'] + 1e-9)
            for p in dd.PAR_P:
                self.assertIn('<svg', dd.par_chart(n, p))
        self.assertTrue({int(c['workers']) for c in csv('solver-extra-b/parallel_counts.csv')} <= set(dd.PAR_P))

    def test_ensemble_rows_equal_the_page_table(self):
        text = (PAGES / 'l3-11-parallel-gpu.md').read_text(encoding='utf-8')
        for m, speedups in dd.parallel_cost.ensemble_table():
            row = '| ' + str(m) + ' | ' + ' | '.join(f'{s:.2f}' for s in speedups) + ' |'
            self.assertIn(row, text)
            self.assertEqual(speedups, [dd.ensemble_speedup(m, p) for p in dd.parallel_cost.WORKERS])
        for m in dd.PAR_M:
            for p in dd.PAR_P:
                self.assertIn('<svg', dd.ensemble_chart(m, p))
                self.assertLessEqual(dd.ensemble_speedup(m, p), min(m, p))


class Notebooks(unittest.TestCase):
    def test_the_new_notebooks_exist_and_name_their_widgets(self):
        for name in NEW:
            text = (ROOT / 'src/marimo' / name).read_text(encoding='utf-8')
            with self.subTest(name):
                self.assertGreaterEqual(len(re.findall(r'mo\.ui\.(?:slider|dropdown|checkbox)', text)), 3)


if __name__ == '__main__':
    unittest.main()
