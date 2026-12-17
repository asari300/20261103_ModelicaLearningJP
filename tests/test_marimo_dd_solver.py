"""ソルバーの掘り下げ資料の marimo ノートブック src/marimo/dd_solver_*.py の試験（S150）。marimo を import しない（core で回る）。

- 静的: 構文、`marimo.App(` と `app.run()`、`# no-mo:` の行、外部 URL なし、`/home/` なし、参照するパスの実在、対応するページへのリンク、
  ノートの中に算法を書かない（セル以外の関数がない）、README・索引・対応ページの一覧に載っている
- 数値: 部品 src/marimo/_dd_solver.py を既定の値と、ページが載せる格子の値で計算し、data/solvers/・data/solver-cosim/・data/solver-fmu-types/ の CSV と文字列で照合する
実際の marimo の実行は CI の marimo ジョブ（scripts/marimo_check.sh）。
"""
import ast
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_solver as dd  # noqa: E402

NOTEBOOKS = sorted((ROOT / 'src/marimo').glob('dd_solver_*.py'))
PAGES = ROOT / 'book/deep-dive/solvers'
PATH_REF = re.compile(r'(?:\.\./\.\./)?((?:book|data|src|doc)/[A-Za-z0-9_./-]+\.(?:md|svg|csv|py|json))')
EXTERNAL = re.compile(r'(?:<(?:script|link|iframe|img)\b[^>]*\b(?:src|href)\s*=\s*["\']?(?:https?:)?//|@import|fonts\.(?:googleapis|gstatic)\.com|https?://)', re.I)
# ノート → 対応するページ（冒頭の 3 行に書くページ）
PAGE_OF = {
    'dd_solver_explicit_implicit.py': ('l1-3-explicit-implicit.md', 'l1-5-stiffness.md'),
    'dd_solver_order.py': ('l1-4-order-accuracy.md', 'l2-1-runge-kutta-butcher.md'),
    'dd_solver_step_control.py': ('l1-6-step-control.md', 'l2-2-dormand-prince.md'),
    'dd_solver_stability.py': ('l2-3-stability-regions.md',),
    'dd_solver_events.py': ('l1-7-dae-events.md', 'l3-6-other-fmu-types.md', 'l3-9-borrowing-solvers.md'),
    'dd_solver_cosim.py': ('l3-7-master-algorithm.md',),
    # S166: 新しい 10 ページのうち 8 ページ（元の 6 本と同じ検査を受ける。計算の照合は test_marimo_dd_solver_extra.py）
    'dd_solver_init.py': ('l1-9-initialization.md',),
    'dd_solver_clock.py': ('l1-10-clocks.md',),
    'dd_solver_beyond_ode.py': ('l1-11-beyond-ode.md',),
    'dd_solver_dense_output.py': ('l2-9-dense-output.md',),
    'dd_solver_stiff_methods.py': ('l2-11-radau-ros-imex.md',),
    'dd_solver_scale.py': ('l2-10-sparse-krylov.md', 'l3-11-parallel-gpu.md'),
}


def read(path):
    return Path(path).read_text(encoding='utf-8')


def csv(rel):
    return dd.csv_rows(rel)


class NotebookFiles(unittest.TestCase):
    def test_the_notebooks_exist(self):
        self.assertEqual({p.name for p in NOTEBOOKS}, set(PAGE_OF))

    def test_each_is_a_marimo_script_without_algorithms(self):
        for path in NOTEBOOKS:
            text = read(path)
            with self.subTest(path.name):
                tree = ast.parse(text)
                self.assertRegex(text, r'(?m)^app = marimo\.App\(')
                self.assertRegex(text, r'if __name__ == "__main__":\n    app\.run\(\)\n$')
                self.assertRegex(text, r'(?m)^# no-mo: ')
                # セル（`def _(...)`）だけ。積分器・実験の関数をノートに書き写さない
                self.assertEqual({n.name for n in tree.body if isinstance(n, ast.FunctionDef)}, {'_'})
                self.assertNotIn('run_modelica(', text)

    def test_no_external_url_and_no_absolute_home_path(self):
        for path in NOTEBOOKS + [ROOT / 'src/marimo/_dd_solver.py', ROOT / 'src/marimo/_dd_solver_extra.py']:
            text = read(path)
            with self.subTest(path.name):
                self.assertIsNone(EXTERNAL.search(text))
                self.assertNotIn('/home/', text)

    def test_referenced_paths_exist_and_the_page_is_linked_near_the_top(self):
        for path in NOTEBOOKS:
            text = read(path)
            refs = set(PATH_REF.findall(text))
            with self.subTest(path.name):
                for ref in sorted(refs):
                    self.assertTrue((ROOT / ref).is_file(), ref)
                head = text[:text.index('## スライド 1')]
                for page in PAGE_OF[path.name]:
                    self.assertIn(f'book/deep-dive/solvers/{page}', head, '冒頭の 3 行に対応ページのリンクが必要')
                self.assertIn('動かすもの', head)
                self.assertIn('見るもの', head)
                self.assertIn('確かめること', head)

    def test_listed_in_the_readme_the_index_and_the_pages(self):
        readme, index = read(ROOT / 'src/marimo/README.md'), read(PAGES / 'index.md')
        for name, pages in PAGE_OF.items():
            with self.subTest(name):
                self.assertIn(f'[{name}]({name})', readme)
                self.assertIn(f'src/marimo/{name}', index)
        # 字数に余裕のあるページは、ノートを 1 行で案内する（無いページは index の表から）
        guided = [p for p in PAGES.glob('l*.md') if 'src/marimo/dd_solver_' in read(p)]
        self.assertTrue(guided)

    def test_the_notebook_a_page_names_exists(self):
        for page in PAGES.glob('l*.md'):
            for name in re.findall(r'src/marimo/(dd_solver_\w+\.py)', read(page)):
                with self.subTest(f'{page.name}: {name}'):
                    self.assertIn(name, PAGE_OF)
                    self.assertIn(page.name, PAGE_OF[name])


class ExplicitImplicit(unittest.TestCase):
    def test_limit_scan_rows(self):
        rows = {r['dt_s']: r for r in csv('solvers/limit_scan.csv')}
        for dt in dd.fig_solvers.LIMIT_DTS:
            r, want = dd.limit_row(1000.0, dt), rows[f'{dt:.10g}']
            self.assertEqual(f"{r['magnitude']:.4g}", want['abs_x_after_steps'], dt)
            self.assertEqual(f"{r['explicit']:.3g}", want['factor_explicit'], dt)
        # スライダーの 2/λ の倍率が、ページの刻みの列になる
        grid = {dd.snapped_dt(1000.0, f) for f in dd.LIMIT_FACTORS}
        self.assertTrue(set(dd.fig_solvers.LIMIT_DTS) <= grid)

    def test_two_mode_rows(self):
        for r in csv('solvers/two_mode.csv'):
            got = dd.two_mode_row(float(r['dt_s']))
            self.assertEqual(str(got['diverged_at'] or ''), r['explicit_diverged_at_step'])
            self.assertEqual('' if got['explicit_error'] is None else f"{got['explicit_error']:.4g}", r['explicit_error_after_0.1_s_v'])
            self.assertEqual(f"{got['implicit_error']:.4g}", r['implicit_error_after_0.1_s_v'])
            self.assertEqual(got['steps'], int(r['steps_to_5_s']))


class Order(unittest.TestCase):
    def test_default_rows_equal_order_slopes_csv_and_experiments_order_table(self):
        tables = [dd.ORDER_TABLES[n] for n in dd.ORDER_DEFAULT]
        rows, csv_rows = dd.order_rows(tables, dd.ex.HALVINGS), csv('solvers/order_slopes.csv')
        self.assertEqual(len(rows), len(csv_rows))
        for r, c, ref in zip(rows, csv_rows, dd.ex.order_table()):
            self.assertEqual(f"{r['dt']:.10g}", c['dt_s'])
            for name in dd.ORDER_DEFAULT:
                key = name.lower()
                self.assertEqual(f"{r['err'][name]:.6g}", c[f'max_error_{key}_v'])
                self.assertEqual('' if r['order'][name] is None else f"{r['order'][name]:.3f}", c[f'order_{key}'])
                self.assertEqual(r['err'][name], ref[2][name])


class StepControl(unittest.TestCase):
    def test_tolerance_trace_and_late_step(self):
        for r in csv('solvers/adaptive_tolerance.csv'):
            s = dd.adaptive_run(float(r['rtol']))
            self.assertEqual((s['accepted'], s['rejected'], s['evaluations'], f"{s['max_error']:.4g}"),
                             (int(r['accepted_steps']), int(r['rejected_steps']), int(r['f_evaluations']), r['max_error_v']), r['rtol'])
        attempts = dd.adaptive_run(1e-3)['attempts']
        trace = csv('solvers/adaptive_trace.csv')
        self.assertEqual(len(attempts), len(trace))
        for a, c in zip(attempts, trace):
            self.assertEqual((f"{a['t']:.6g}", f"{a['h']:.6g}", f"{a['norm']:.4g}", 'yes' if a['accepted'] else 'no'), (c['t_s'], c['h_s'], c['error_norm'], c['accepted']))
        for c in csv('solvers/adaptive_late_step.csv'):
            lam = float(c['lambda_per_s'])
            h, n = dd.ad.late_step(lam, 1e-3, dd.atol_for(1e-3))
            self.assertEqual((f'{h:.4g}', n, f'{lam * h:.3f}'), (c['median_accepted_step_after_1_s'], int(c['accepted_steps_counted']), c['lambda_times_step']))
        self.assertEqual(set(dd.STIFF_LAMBDAS), {float(c['lambda_per_s']) for c in csv('solvers/adaptive_late_step.csv')})

    def test_fixed_against_adaptive(self):
        for c in csv('solvers/fixed_vs_adaptive.csv'):
            got = dd.fixed_vs_adaptive(float(c['lambda_per_s']), float(c['rtol']))
            self.assertEqual((got['accepted'], got['rejected'], got['evaluations'], got['fixed_steps'], got['fixed_evaluations'], f"{got['ratio']:.3f}"),
                             (int(c['adaptive_accepted']), int(c['adaptive_rejected']), int(c['adaptive_f_evaluations']), int(c['fixed_steps']),
                              int(c['fixed_f_evaluations']), c['fixed_over_adaptive_evaluations']))


class Stability(unittest.TestCase):
    def test_limits_and_stepper(self):
        for c in csv('solvers/stability_limits.csv'):
            real, imag = dd.real_axis_limits(c['method'])
            self.assertEqual('' if real is None else f'{real:.4f}', c['real_axis_limit'], c['method'])
            self.assertEqual('' if imag is None else f'{imag:.4f}', c['imag_axis_limit'], c['method'])
        for c in csv('solvers/stability_stepper.csv'):
            grown, predicted = dd.stepper_growth(c['method'], dd.fig_solvers.STEPPER_LAMBDA, float(c['dt_s']))
            self.assertEqual((f'{grown:.4g}', f'{predicted:.4g}'), (c['abs_x_after_200_steps'], c['abs_R_to_the_200']), c['method'])

    def test_the_slider_grid_reaches_the_csv_points_and_the_region_chart_has_a_point(self):
        steps = {round(0.1 * k, 1) for k in range(0, 61)}
        for c in csv('solvers/stability_stepper.csv'):
            self.assertIn(round(-float(c['z']), 1), steps)
            self.assertEqual(float(f'{-float(c["z"]) / 1000.0:.10g}'), float(c['dt_s']))
        svg = dd.region_chart('RK4', complex(-2.9, 0.0))
        self.assertIn('<svg', svg)
        self.assertIsNone(dd.region_chart('Backward Euler', complex(-10.0, 0.0)))


class Events(unittest.TestCase):
    def test_heater_ball_and_crossings(self):
        for c in csv('solvers/heater_fixed.csv'):
            r = dd.heater_row(int(c['steps']))
            self.assertEqual((f"{r['dt']:.6g}", f"{r['jump']:.4g}", f"{r['located']:.4g}"), (c['dt_s'], c['max_error_jump_inside_step'], c['max_error_event_located']))
        for c in csv('solvers/ball_bounce.csv'):
            r = dd.ball_row(float(c['dt_s']))
            self.assertEqual((f"{r['naive']:.4g}", str(r['n_naive']), f"{r['located']:.4g}", str(r['n_located'])),
                             (c['error_step_end_check_m'], c['impacts_step_end_check'], c['error_located_m'], c['impacts_located']))
        for c in csv('solvers/missed_crossings.csv'):
            self.assertEqual(str(dd.evt.crossings_seen(float(c['step_s']))), c['zero_crossings_found_of_2'])

    def test_thermostat_grid_reproduces_the_records(self):
        rows = {r['output_interval_s']: r for r in csv('solver-fmu-types/me_events.csv') if r['model'] == 'RoomControl' and r['solver'] == 'Euler'}
        for h in (1.0, 10.0):
            t, want = dd.thermostat_switches(h), rows[f'{h:g}']
            self.assertEqual(str(len(t['found'])), want['switches'])
            self.assertEqual(str(len(t['exact'])), want['exact_switches'])
            self.assertEqual(f"{max(t['delay']):.4g}" if t['delay'] else '', want['max_switch_time_error_s'])
        self.assertTrue(set(rows) <= {f'{h:g}' for h in dd.THERMOSTAT_STEPS})


class Cosim(unittest.TestCase):
    def test_explicit_and_implicit_rows(self):
        cols = {'jacobi-hold': 'jacobi_hold_max_K', 'gs-hold': 'gs_hold_max_K', 'jacobi-linear': 'jacobi_linear_max_K', 'gs-linear': 'gs_linear_max_K'}
        g = dd.fmt
        for c in csv('solver-cosim/explicit_error.csv'):
            h = float(c['H_s'])
            for scheme, col in cols.items():
                self.assertEqual(f'{dd.cosim_error(scheme, h):.6g}'.replace('e-0', 'e-'), c[col].replace('e-0', 'e-'), (scheme, h))
        for c in csv('solver-cosim/implicit_iterations.csv'):
            h = float(c['H_s'])
            for mode in ('jacobi', 'gs'):
                err, mean, longest = dd.cosim_implicit(mode, h)
                self.assertEqual(f'{err:.6g}'.replace('e-0', 'e-'), c['max_error_K'].replace('e-0', 'e-'))
                self.assertEqual((g(mean), str(longest)), (c[f'{mode}_mean_passes'], c[f'{mode}_max_passes']))

    def test_stability_limits(self):
        for c in csv('solver-cosim/stability_limits.csv'):
            limit = dd.cosim.stability_limit(c['scheme'], float(c['C2_over_C1']))
            self.assertEqual('' if limit is None else f'{limit:.4f}', c['lam_H_max'], (c['scheme'], c['C2_over_C1']))
        # 限界の少し内側は発散しない、少し外側は発散する
        for scheme, ratio, limit in (('gs-euler', 4.0, 6.25), ('jacobi-euler', 4.0, 2.0)):
            c1 = dd.cosim.C1
            unit = dd.cosim.lam(c1, ratio * c1)
            self.assertLess(dd.cosim_stability(scheme, ratio, (limit - 0.25) / unit)[0], 1.0)
            self.assertGreater(dd.cosim_stability(scheme, ratio, (limit + 0.25) / unit)[0], 1.0)

    def test_the_chart_is_ascii_svg(self):
        svg = dd.cosim_chart(1000.0)
        self.assertIn('<svg', svg)
        self.assertTrue(svg.isascii())


if __name__ == '__main__':
    unittest.main()
