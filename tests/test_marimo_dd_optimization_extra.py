"""最適化の掘り下げ資料の新しいページ（L1-12・L1-13・L1-15・L2-9〜L2-13・L3-11）の marimo ノートブック 7 本の試験（S167）。marimo を import しない（core で回る）。

- 静的: S151 の試験（test_marimo_dd_optimization.py）と同じ。構文、`marimo.App(` と `app.run()`、`# no-mo:` の行、外部 URL なし、`/home/` なし、参照するパスの実在、
  対応ページへのリンク、ノートの中に算法を書かない（セル以外の関数がない）、README・索引・対応ページの一覧に載っている
- 数値: 部品 src/marimo/_dd_optimization_extra.py の `check_*`（既定の値で計算した結果と data/optimization-extra-a・-extra-b の CSV の照合）が全行一致すること
- 乱数: これらの計算は random.Random(種).random() だけ（shuffle・choice・sample・randrange は使わない）なので、Python の版によらず assert で照合する
- 格子: スライダー・ドロップダウンの全域（端の値を含む）で、部品の関数が例外を出さないこと（ブラウザの確認の前の、関数の側の確認）
実際の marimo の実行は CI の marimo ジョブ（scripts/marimo_check.sh）。
"""
import ast
import math
import re
import statistics
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_optimization_extra as dx  # noqa: E402

PAGES = ROOT / 'book/deep-dive/optimization'
PATH_REF = re.compile(r'(?:\.\./\.\./)?((?:book|data|src|doc)/[A-Za-z0-9_./-]+\.(?:md|svg|csv|py|json))')
EXTERNAL = re.compile(r'(?:<(?:script|link|iframe|img)\b[^>]*\b(?:src|href)\s*=\s*["\']?(?:https?:)?//|@import|fonts\.(?:googleapis|gstatic)\.com|https?://)', re.I)
PAGE_OF = {
    'dd_optimization_stop_start.py': ('l1-12-stop-scale-start.md',),
    'dd_optimization_validate.py': ('l1-13-validate-fit.md',),
    'dd_optimization_feasible_integer.py': ('l2-9-constraints.md', 'l2-12-mixed-integer.md'),
    'dd_optimization_experiment_design.py': ('l2-10-experiment-design.md',),
    'dd_optimization_robust.py': ('l2-11-uncertain-opt.md',),
    'dd_optimization_estimation.py': ('l2-13-state-estimation.md',),
    'dd_optimization_events.py': ('l1-15-noise-events.md', 'l3-11-ad-fmi3.md'),
}
NOTEBOOKS = [ROOT / 'src/marimo' / name for name in PAGE_OF]
HELPER = ROOT / 'src/marimo/_dd_optimization_extra.py'


def read(path):
    return Path(path).read_text(encoding='utf-8')


class NotebookFiles(unittest.TestCase):
    def test_the_seven_notebooks_exist_and_no_other_new_one_is_unlisted(self):
        old = {'sweep', 'sensitivity', 'identify', 'search', 'pareto', 'mpc', 'constrained'}
        found = {p.name for p in (ROOT / 'src/marimo').glob('dd_optimization_*.py')}
        self.assertEqual(found - set(PAGE_OF), {f'dd_optimization_{n}.py' for n in old})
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
                self.assertEqual({n.name for n in tree.body if isinstance(n, ast.FunctionDef)}, {'_'})        # セル（`def _(...)`）だけ
                self.assertNotIn('run_modelica(', text)
                self.assertIn('## スライド 1', text)
                self.assertIn('## ページの数字との照合', text)

    def test_no_external_url_and_no_absolute_home_path(self):
        for path in NOTEBOOKS + [HELPER]:
            text = read(path)
            with self.subTest(path.name):
                self.assertIsNone(EXTERNAL.search(text))
                self.assertNotIn('/home/', text)

    def test_the_helper_calls_the_existing_functions_and_defines_no_algorithm(self):
        text = read(HELPER)
        for name in ('ss.', 'va.', 'cn.', 'mi.', 'oed.', 'rb.', 'est.', 'ev.', 'autodiff.', 'adjoint.', 'kkt.'):
            self.assertIn(name, text)
        self.assertNotRegex(text, r'(?m)^def (golden|nelder|newton|bfgs|gauss|kalman|branch|simplex|gradient_descent|guess_check|relax)')
        self.assertNotRegex(text, r'import (scipy|numpy)')          # 依存を足さない
        self.assertNotRegex(text, r'random\.(shuffle|choice|sample|randrange)')       # 版に依存する乱数は使わない

    def test_referenced_paths_exist_and_the_page_is_linked_near_the_top(self):
        for path in NOTEBOOKS:
            text = read(path)
            with self.subTest(path.name):
                for ref in sorted(set(PATH_REF.findall(text))):
                    self.assertTrue((ROOT / ref).is_file(), ref)
                head = text[:text.index('## スライド 1')]
                for page in PAGE_OF[path.name]:
                    self.assertIn(f'book/deep-dive/optimization/{page}', head, '冒頭の 3 行に対応ページのリンクが必要')
                for word in ('動かすもの', '見るもの', '確かめること'):
                    self.assertIn(word, head)

    def test_listed_in_the_readme_and_the_index_and_the_pages_name_them(self):
        readme, index = read(ROOT / 'src/marimo/README.md'), read(PAGES / 'index.md')
        self.assertIn('[_dd_optimization_extra.py](_dd_optimization_extra.py)', readme)
        for name, pages in PAGE_OF.items():
            with self.subTest(name):
                self.assertIn(f'[{name}]({name})', readme)
                self.assertIn(f'src/marimo/{name}', index)
                for page in pages:
                    self.assertIn(page.replace('.md', ''), index)
        # 入口から全ページに届くので、ページから入口の表に載るノートの名前が正しいこと
        for page in PAGES.glob('l*.md'):
            for name in re.findall(r'src/marimo/(dd_optimization_\w+\.py)', read(page)):
                if name in PAGE_OF:
                    self.assertIn(page.name, PAGE_OF[name])


class CsvAgreement(unittest.TestCase):
    """既定の値で、部品が計算した行がページの CSV と全行一致する。比べた行数が少なくないことも見る（空の照合で通らないように）。"""

    def check(self, name, rows):
        n, bad = getattr(dx, f'check_{name}')()
        self.assertEqual(bad, [])
        self.assertEqual(n, rows)

    def test_stop_rules_and_units(self):
        self.check('stop', 8)

    def test_starting_points(self):
        self.check('start', 11)

    def test_validation(self):
        self.check('validate', 9)

    def test_constraints(self):
        self.check('constraints', 39)

    def test_mixed_integer(self):
        self.check('mixed', 25)

    def test_experiment_design(self):
        self.check('oed', 37)

    def test_robust(self):
        self.check('robust', 7)

    def test_state_estimation(self):
        self.check('estimation', 16)

    def test_events_and_automatic_differentiation(self):
        self.check('events', 23)


class SeedsAndDefaults(unittest.TestCase):
    """乱数を使う主題: 既定の種はページと同じで、種を変えると結果が変わる（1 回の結果を一般の結論にしない）。"""

    def test_validation_default_seed_is_the_pages_and_another_seed_moves_the_rates(self):
        self.assertEqual(dx.SEED_VALID, 157000)
        a, b = dx.validation(300.0, 30, 157000), dx.validation(300.0, 30, 158000)
        self.assertEqual(dx.va.study(300.0, 30)['flag_dw'], a['flag_dw'])               # seed0 を省いた呼び出しは同じ（挙動を変えていない）
        self.assertNotEqual((a['flag_r1'], a['cover_g'], a['median_g']), (b['flag_r1'], b['cover_g'], b['median_g']))
        self.assertNotEqual(dx.one_run(300.0, 157000)['r1'], dx.one_run(300.0, 157001)['r1'])

    def test_normality_test_rejects_by_the_number_of_points_and_not_the_37_point_residuals(self):
        # S165: 正規性の検定は 37 点では棄却しない（一様な雑音でも 100 点で約 6 割、200 点で全部）
        self.assertEqual(dx.jb_reject_fit(0.0), 0.0)
        self.assertEqual(dx.jb_reject_noise(37), 0.0)
        self.assertTrue(0.45 <= dx.jb_reject_noise(100) <= 0.70)
        self.assertGreaterEqual(dx.jb_reject_noise(200), 0.99)

    def test_robust_share_within_the_limit_scatters_over_30_design_samples(self):
        # S165: 設計用の標本を取り直すと、標本平均の守る率は 63〜79 % に散り、確率制約が目標の 90 % を満たすのは 30 組中 14 組
        share = dx.redraw_study(20, 30)
        self.assertEqual((round(min(share['mean']) * 100), round(max(share['mean']) * 100)), (63, 79))
        self.assertAlmostEqual(statistics.median(share['mean']), 0.693, places=3)
        self.assertEqual(sum(w >= 0.9 for w in share['chance']), 14)
        a, b = dx.rule_rows(20, 157), dx.rule_rows(20, 158)
        self.assertNotEqual(a[1]['within'], b[1]['within'])

    def test_state_estimation_agrees_with_the_filter_only_with_the_same_noise_setting(self):
        # S165: 到着コストつきの MHE が KF と一致するのは、窓の中の sd_d をそろえたときだけ（252 W）
        same, diff = dx.mhe_study(6, True, 15.0, 15.0), dx.mhe_study(6, True, 15.0, 75.0)
        self.assertLess(same['diff_to_kf'], 1e-6)
        self.assertGreater(diff['diff_to_kf'], 100.0)
        self.assertAlmostEqual(dx.kf_d_error_at_marks(15.0), 82.07, delta=0.05)         # 短い窓が良く見えるのは sd_d = 15 の産物
        self.assertAlmostEqual(dx.kf_d_error_at_marks(75.0), 45.5, delta=0.1)
        self.assertGreater(dx.mhe_study(6, False, 75.0, 75.0)['median'], dx.kf_d_error_at_marks(75.0))
        self.assertNotEqual(dx.kf_run(160000, 75.0)['rd'], dx.kf_run(160001, 75.0)['rd'])

    def test_automatic_differentiation_follows_the_path_taken(self):
        self.assertEqual(dx.ad_at(19.6, 0.25, 'step end'), 0.0)
        self.assertAlmostEqual(dx.ad_at(19.6, 0.25, 'located'), dx.fd_at(19.6, 0.25, 'located', 1e-4), places=2)
        self.assertNotEqual(dx.fd_at(19.6, 0.25, 'step end', 1e-2), dx.fd_at(19.6, 0.25, 'step end', 1e-3))      # 階段は h を縮めても収束しない
        self.assertLess(dx.ad_gap(8), 1e-14)
        self.assertGreater(dx.fd_gap(8, 1e-13), 1e-2)

    def test_the_relaxation_is_a_lower_bound_and_rounding_is_not_optimal(self):
        for nb in (4, 6, 8, 12):
            r = dx.bnb(nb)
            self.assertLessEqual(r['root_bound'], r['cost'] + 1e-9)
            self.assertAlmostEqual(dx.brute(nb), r['cost'], places=9)
        r = dx.bnb(12)
        self.assertEqual(r['nodes'], 41)
        self.assertGreater(r['rounded_cost'], 5 * r['cost'])

    def test_infeasible_penalty_violation_times_mu_keeps_growing_and_the_feasible_one_does_not(self):
        bad, ok = dx.infeasible_rows(2.0), dx.infeasible_rows(1.0)
        self.assertGreater(bad[-1]['mu'] * bad[-1]['line'], 5 * bad[-2]['mu'] * bad[-2]['line'])
        self.assertLess(ok[-1]['mu'] * ok[-1]['line'], 1.5 * ok[-2]['mu'] * ok[-2]['line'])
        self.assertIsNone(dx.min_cap(1000.0))                    # 100 kW でも足りない温度


class Grid(unittest.TestCase):
    """スライダー・ドロップダウンの全域（端の値を含む）で、部品の関数が例外を出さず、有限の値を返す（S153・S154 の教訓）。"""

    def test_stop_and_start(self):
        for tol in dx.TOLERANCES:
            self.assertTrue(dx.stop_chart(tol).startswith('<?xml'))
            for r in dx.stop_rows(tol):
                self.assertTrue(r['iteration'] is None or r['error'] > 0)
        self.assertTrue(any(r['iteration'] is None for r in dx.stop_rows(1e-10)))        # 届かない基準は None（ノートが「届かない」と出す）
        for g in (1e-4, 1e-6, 1e-8, 1e-10):
            self.assertEqual(len(dx.unit_rows(g)), 5)
        for tol in (1e-2, 1e-3, 1e-4):
            self.assertEqual(sum(v['ok'] + v['fail'] for v in dx.start_summary(tol).values()), 4 * 49)
            for m in dx.START_METHODS:
                self.assertEqual(len(dx.start_map(m, tol)), 7)

    def test_validation(self):
        for lag in dx.LAGS:
            for n in (10, 30, 100, 300):
                self.assertEqual(len(dx.validation(lag, n, 0)['rows']), n)
            run = dx.one_run(lag, 0)
            self.assertTrue(dx.residual_chart(run).startswith('<?xml'))
        for p in (20, 37, 50, 100, 150, 200, 300):
            self.assertTrue(0.0 <= dx.jb_reject_noise(p) <= 1.0)
        for d in range(1, 9):
            self.assertEqual(len(dx.cv_rows(d)), 2)

    def test_constraints_and_mixed_integer(self):
        for k in (0.5, 1.0, 1.3, 1.4, 1.5, 2.0, 2.5):
            self.assertTrue(all(math.isfinite(r['line']) for r in dx.infeasible_rows(k)))
        for i in range(9):
            dx.min_cap(18.0 + 0.5 * i)
        for cx in (0.6, 0.7, 0.8, 0.8152, 0.8153, 0.8162, 0.83, 0.9):
            self.assertTrue(dx.p_rounds(cx)[1])
            self.assertTrue(math.isfinite(dx.weak_row(cx)['lam']))
        for cap in dx.CAPS_ROOM:
            res = dx.room_rounds(cap)
            self.assertTrue(res['ok'])
            self.assertTrue(dx.rounds_chart(res).startswith('<?xml'))
        for mu in (10.0, 100.0, 1000.0, 1e5):
            for s in (0.1, 1.0, 10.0, 1000.0):
                self.assertTrue(math.isfinite(dx.scale_row(mu, s)['violation']))
        for nb in dx.NB_OPTIONS:
            for res_r in dx.RESISTANCES_MIP:
                for rule in dx.RULES:
                    for order in dx.ORDERS:
                        for inc in ((True, False) if nb <= 12 else (True,)):
                            r = dx.bnb(nb, res_r, rule, order, inc)
                            self.assertAlmostEqual(r['cost'], dx.bnb(nb, res_r)['cost'], places=9)      # 規則によらず最適値は同じ
                            self.assertGreaterEqual(r['nodes'], 1)
                if nb <= 12:
                    self.assertAlmostEqual(dx.brute(nb, res_r), dx.bnb(nb, res_r)['cost'], places=9)
                self.assertTrue(dx.mip_chart(dx.bnb(nb, res_r)).startswith('<?xml'))

    def test_experiment_design(self):
        rows = dx.design_rows()
        self.assertEqual(len(rows), 6)
        for sc in (0.25, 0.5, 1.0, 2.0, 4.0):
            scan, best = dx.period_scan(sc)
            self.assertEqual(best, 21600)
            self.assertEqual(dx.best_pulse_hours(sc), 4.5)
            for p in dx.oed.PERIODS:
                self.assertTrue(dx.period_chart(scan, p).startswith('<?xml'))
        for power in (1500.0, 3000.0, 4500.0, 9000.0, 18000.0):
            for h in (0.5, 1.0, 3.0, 6.0):
                self.assertEqual(dx.pulse_row(power, h)['allowed'], power <= 3000.0)
        for key in dx.MC_DESIGNS.values():
            for n in (10, 100, 200):
                self.assertTrue(dx.mc_study(key, n, 0)['sd_g'] > 0)

    def test_robust(self):
        for n in (5, 10, 20, 40, 100):
            for seed in (0, 157, 100000):
                rows = dx.rule_rows(n, seed)
                self.assertEqual([r['rule'] for r in rows], list(dx.RULES_ROB))
        for r in (2.0, 2.5, 3.0, 3.5, 4.0):
            self.assertTrue(dx.best_for_r(r)[0] in dx.rb.CAPS)

    def test_state_estimation(self):
        for seed in (0, 160000, 10_000_000):
            for sd in (0.001, 1.0, 3.0, 15.0, 75.0, 300.0, 1000.0):
                run = dx.kf_run(seed, sd)
                self.assertTrue(math.isfinite(run['rd']))
                self.assertTrue(dx.kf_chart(run, sd).startswith('<?xml'))
        for n in (2, 3, 6, 12, 24, 36):
            for arrival in (True, False):
                for sf, sw in ((15.0, 15.0), (15.0, 75.0), (75.0, 15.0), (75.0, 75.0)):
                    self.assertTrue(math.isfinite(dx.mhe_study(n, arrival, sf, sw)['median']))
        for g0 in (10.0, 25.0, 60.0, 150.0, 400.0):
            self.assertTrue(math.isfinite(dx.ekf_study(g0)['ekf']))

    def test_events_and_automatic_differentiation(self):
        for dt in dx.DTS:
            for detect in dx.DETECTS.values():
                self.assertTrue(dx.stair_chart(dt, detect, 19.6).startswith('<?xml'))
                for h in (1e-1, 1e-2, 1e-3, 1e-4, 1e-5):
                    self.assertTrue(0.0 <= dx.zero_share(dt, detect, h) <= 1.0)
                self.assertEqual(len(dx.descents(dt, detect)), 11)
        for i in range(21):
            p = 19.5 + 0.05 * i
            for d, m in ((0.25, 'step end'), (0.05, 'step end'), (0.25, 'located')):
                self.assertTrue(math.isfinite(dx.fd_at(p, d, m, 1e-5)))
                self.assertTrue(math.isfinite(dx.ad_at(p, d, m)))
        for i in range(11):
            for m in ('step end', 'located'):
                self.assertTrue(math.isfinite(dx.ev.gradient_descent(dx.j_of(0.25, m), 19.5 + 0.1 * i)[0]))
        for n in (1, 2, 4, 8, 16, 32, 96):
            for h in dx.AD_HS:
                self.assertTrue(math.isfinite(dx.fd_gap(n, h)))
            self.assertTrue(dx.gap_chart(n, 1e-5).startswith('<?xml'))


if __name__ == '__main__':
    unittest.main()
