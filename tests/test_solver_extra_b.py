"""ソルバー資料の欠けている主題 B（S159）: L1-11 ODE の外の方程式・L2-11 Radau IIA/Rosenbrock/IMEX・L2-12 感度・L3-11 並列/GPU・L3-12 追加のツール
の実験の性質と、ページの数字が実験の出力と一致することを見る。標準ライブラリだけ。omc・並列の実測は呼ばない（omc_stiff.csv・parallel_measured.json は読むだけ）。

コード: src/Python/solvers/{stiff_rri,beyond_ode,sens_solver,parallel_cost}.py、表の行と図: src/Python/figures/fig_solver_extra_b.py。
"""
import csv
import json
import math
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/solvers', 'src/Python/figures', 'scripts', 'tests'):
    sys.path.insert(0, str(ROOT / sub))

import beyond_ode as bo  # noqa: E402
import build_figures as bf  # noqa: E402
import fig_solver_extra_b as fig  # noqa: E402
import parallel_cost as pc  # noqa: E402
import sens_solver as ss  # noqa: E402
import stiff_rri as sr  # noqa: E402
from test_deep_dive_shape import check_page, prose_chars, reference_urls  # noqa: E402

DEEP = ROOT / 'book/deep-dive/solvers'
DATA = ROOT / 'data/solver-extra-b'
_V = {}


def values():
    if not _V:
        _V.update(fig.compute())
    return _V


class RadauRosenbrock(unittest.TestCase):
    def test_tables_satisfy_the_order_and_stage_order_conditions(self):
        for table in (sr.BE1, sr.RADAU2, sr.RADAU3):
            rb, rc = sr.order_conditions(table)
            self.assertLess(max(rb, rc), 1e-12, table[0])
        self.assertEqual(sr.orders(sr.BE1), (1, 1))
        self.assertEqual(sr.orders(sr.TRAPEZOID), (2, 2))
        self.assertEqual(sr.orders(sr.RADAU2), (3, 2))     # 次数 2s-1、段次数 s
        self.assertEqual(sr.orders(sr.RADAU3), (5, 3))

    def test_slopes_without_and_with_stiffness(self):
        ns = {sr.name(m): s for m, _, s in values()['order_ns']}
        st = {sr.name(m): s for m, _, s in values()['order_st']}
        for name, lo, hi in (('後退 Euler', 0.9, 1.1), ('ROS2', 1.6, 2.2), ('Radau IIA 2 段', 2.8, 3.2), ('Radau IIA 3 段', 4.6, 5.4)):
            self.assertTrue(lo <= ns[name] <= hi, (name, ns[name]))
        # 次数低下: 剛い設定では、Radau の傾きが段次数の近くに下がる
        self.assertTrue(1.8 <= st['Radau IIA 2 段'] <= 2.3, st)
        self.assertTrue(2.7 <= st['Radau IIA 3 段'] <= 3.3, st)
        self.assertLess(st['Radau IIA 3 段'], ns['Radau IIA 3 段'] - 1.5)
        self.assertLess(st['Radau IIA 2 段'], ns['Radau IIA 2 段'] - 0.8)

    def test_stability_function_at_minus_one_million(self):
        r = {('ros2' if m == 'ros2' else m[0]): v for m, v in values()['stab']}
        for key in ('Backward Euler', 'ros2', 'Radau IIA 2', 'Radau IIA 3'):
            self.assertLess(abs(r[key]), 1e-5, key)            # L 安定: 剛い成分が消える
        self.assertAlmostEqual(r['Trapezoid'], -1.0, places=4)   # A 安定だが L 安定でない

    def test_ros2_has_no_newton_iteration(self):
        for m, steps, _, cost, worst in values()['chain']:
            if m == 'ros2':
                self.assertEqual((cost['f'], cost['jac'], cost['lu'], cost['solve'], worst), (2 * steps, steps, steps, 2 * steps, 0), steps)
            else:
                self.assertGreater(worst, 0)

    def test_cheapest_method_changes_with_the_tolerance(self):
        c = values()['cheapest']
        ops = lambda key, tol: c[(key, tol)][1] if c[(key, tol)] else math.inf        # noqa: E731
        keys = ('Backward Euler', 'ros2', 'Radau IIA 2', 'Radau IIA 3')
        best = {tol: min(keys, key=lambda k: ops(k, tol)) for tol in sr.TARGETS}
        self.assertEqual(best[1e-4], 'ros2')
        self.assertEqual(best[1e-6], 'ros2')
        # S164: 倍々の候補では 1e-8 の最安が Radau IIA 3 に見えた。7 % 刻みの候補では 2 段が最安
        self.assertEqual(best[1e-8], 'Radau IIA 2')
        self.assertEqual(best[1e-10], 'Radau IIA 3')
        self.assertIsNone(c[('Backward Euler', 1e-10)])
        self.assertIsNotNone(c[('ros2', 1e-10)])
        self.assertEqual(sr.SEARCH_STEPS[0], 3)
        self.assertEqual(sr.SEARCH_STEPS[-1] <= 3000, True)
        # 順位が候補の粗さで入れ替わること（倍々の候補で 1e-8 の最安は 3 段、1e-10 は ros2 が届かない）
        coarse = sr.cheapest(sr.DOUBLING_STEPS)
        coarse_best = min(keys, key=lambda k: coarse[(k, 1e-8)][1] if coarse[(k, 1e-8)] else math.inf)
        self.assertEqual(coarse_best, 'Radau IIA 3')
        self.assertIsNone(coarse[('ros2', 1e-10)])

    def test_imex_is_stable_beyond_the_explicit_limit_and_cheaper_than_backward_euler(self):
        rows = {(m, s): r for m, s, r in values()['imex']}
        limit = sr.imex_limit()
        for s in sr.IMEX_STEPS:
            h = sr.T_IMEX / s
            self.assertEqual(rows[('explicit', s)]['stable'], h < limit, s)
            self.assertTrue(rows[('imex', s)]['stable'] and rows[('be', s)]['stable'], s)
            self.assertLess(rows[('imex', s)]['ops'], rows[('be', s)]['ops'], s)
            self.assertLess(rows[('imex', s)]['max_error'], 2 * rows[('be', s)]['max_error'])
        e = [rows[('imex', s)]['max_error'] for s in sr.IMEX_STEPS]
        for a, b in zip(e, e[1:]):
            self.assertTrue(1.7 < a / b < 2.3, (a, b))          # 1 次

    def test_recorded_omc_results(self):
        with (DATA / 'omc_stiff.csv').open(newline='', encoding='utf-8') as f:
            rows = {(r['solver'], r['gbm']): r for r in csv.DictReader(f)}
        steps = {k: int(r['steps']) for k, r in rows.items()}
        self.assertGreater(steps[('gbode', 'impl_euler')], steps[('gbode', 'sdirk2')])
        self.assertGreater(steps[('gbode', 'sdirk2')], steps[('gbode', 'radauIIA2')])
        self.assertGreater(steps[('gbode', 'radauIIA2')], steps[('gbode', 'radauIIA3')])
        self.assertLess(steps[('gbode', 'esdirk4')], steps[('gbode', 'radauIIA2')])
        ref = values()['chain']
        self.assertTrue(all(abs(float(r['u5_end']) - 0.32214956) < 1e-6 for r in rows.values()))
        self.assertTrue(ref)


class BeyondOde(unittest.TestCase):
    def test_method_of_lines_stiffness_grows_like_one_over_dx_squared(self):
        h = values()['heat']
        for a, b in zip(h, h[1:]):
            self.assertTrue(3.4 < b['lam'] / a['lam'] < 4.3, (a['m'], b['m']))
            self.assertTrue(3.4 < b['steps'] / a['steps'] < 4.3, (a['m'], b['m']))       # 陽的の歩数は m の 2 乗
            self.assertTrue(7 < b['ops'] / a['ops'] < 9, (a['m'], b['m']))
            self.assertTrue(b['bad_blows_up'] and a['bad_blows_up'])                       # 限界の 1.5 倍で発散
            self.assertLess(b['be_ops'] / a['be_ops'], 2.2)                                # 後退 Euler は m にほぼ比例
        self.assertTrue(all(abs(r['be_err'] - h[0]['be_err']) < 0.003 for r in h))

    def test_euler_maruyama_orders(self):
        s, w = values()['strong'], values()['weak']
        for n in bo.LEVELS[-3:]:
            prev = n // 2
            self.assertTrue(0.4 < bo.slope(s[prev], s[n]) < 0.6, n)
            self.assertTrue(0.95 < bo.slope(w[prev], w[n]) < 1.05, n)
        self.assertAlmostEqual(w[4], abs((1 + 0.5 / 4) ** 4 - math.exp(0.5)), places=14)

    def test_dde_method_of_steps(self):
        pieces = bo.dde_pieces()
        self.assertEqual([float(c) for c in pieces[0]], [1.0, -2.0])         # 0 <= t <= 1 で y = 1 - 2t
        j = values()['dde_jumps']
        self.assertEqual((j['dy0'], j['ddy1']), ((0.0, -2.0), (0.0, 4.0)))
        ignored, exact = values()['dde_ignored']
        self.assertLess(exact, -0.7)
        self.assertTrue(0 < ignored < 1e-5)
        e = [x for _, x, _ in values()['dde']]
        for a, b in zip(e, e[1:]):
            self.assertTrue(1.9 < a / b < 2.1, (a, b))                        # 1 次


class Sensitivity(unittest.TestCase):
    def test_error_control_on_the_sensitivity_costs_steps_and_buys_accuracy(self):
        rows = {(rt, label): r for rt, label, r in values()['sens_err']}
        for rt, _ in ss.TOLERANCES:
            y_only, both = rows[(rt, 'y だけ')], rows[(rt, 'y と s')]
            self.assertGreater(both['steps'], y_only['steps'])
            self.assertGreater(both['evaluations'], y_only['evaluations'])
            self.assertLess(both['max_s'], y_only['max_s'] / 2.5)
            self.assertGreater(y_only['max_s'], 5 * y_only['max_y'])

    def test_sensitivity_matches_central_differences_and_costs_a_little_per_parameter(self):
        rows = values()['sens_cost']
        for n, run, sens, fwd, cen, diff in rows:
            self.assertLess(diff, 1e-9, n)
            self.assertEqual((fwd, cen), ((n + 1) * run, 2 * n * run), n)
        extra = {n: sens - run for n, run, sens, _, _, _ in rows}
        per = (extra[10] - extra[5]) / 5
        self.assertEqual(per, (extra[5] - extra[2]) / 3)
        self.assertEqual(per, 560)                              # 解 3n-2 = 28 を 20 歩
        self.assertEqual(extra[1] - per, 360)                   # 分解 2(n-1) = 18 を 20 歩（全パラメータで共有）
        self.assertLess(rows[-1][2] / rows[-1][1], 2.5)


class Parallel(unittest.TestCase):
    def test_counted_work_agrees_with_the_instrumented_algorithm(self):
        self.assertEqual(pc.checks(), (98, 148))

    def test_work_span_model(self):
        ex, im_ = pc.table()
        self.assertEqual((ex['work'], ex['span']), (3000, 3))
        self.assertEqual(im_['span'], im_['work'] - 3000 + 3)
        self.assertAlmostEqual(im_['limit'], im_['work'] / im_['span'])
        for r in (ex, im_):
            sp = r['speedups']
            self.assertEqual(sp[0], 1.0)
            self.assertTrue(all(a < b for a, b in zip(sp, sp[1:])))
            self.assertTrue(all(x < r['limit'] for x in sp[1:]))
        self.assertGreater(ex['speedups'][-1], 60)
        self.assertLess(im_['speedups'][-1], 1.6)

    def test_ensemble_rounds(self):
        ens = dict(pc.ensemble_table())
        self.assertEqual(ens[16], [1.0, 2.0, 4.0, 8.0, 16.0])
        self.assertAlmostEqual(ens[10][2], 10 / 3)
        self.assertEqual(ens[10][-1], 10.0)

    def test_the_wall_time_record_is_read_for_its_form_only(self):
        rec = json.loads((DATA / 'parallel_measured.json').read_text(encoding='utf-8'))
        self.assertEqual(sorted(rec['seconds']), ['1', '2', '4'])
        self.assertEqual(rec['speedup']['1'], 1.0)
        self.assertTrue(all(v > 0 for v in rec['seconds'].values()))
        self.assertIn('not a result', rec['note'])
        prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertIn('OpenModelica', prov['omc'])


class Pages(unittest.TestCase):
    def test_pages_have_the_form_and_the_length(self):
        for rel in fig.CHAPTERS:
            p = ROOT / rel
            self.assertEqual(check_page(p, reference_urls()), [], rel)
            self.assertLessEqual(prose_chars(p.read_text(encoding='utf-8')), 4000, rel)

    def test_the_table_rows_and_numbers_in_the_pages_come_from_the_experiments(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = fig.build(Path(tmp))
        self.assertEqual(bf.claim_errors(fig, result), [])

    def test_new_source_numbers_are_all_used_and_stay_in_the_range(self):
        used = set()
        for rel in fig.CHAPTERS:
            sources = (ROOT / rel).read_text(encoding='utf-8').split('\n## 出典\n')[1]
            used |= {int(n) for n in re.findall(r'^- \[(\d+)\] \[', sources, re.M)}
        self.assertEqual({n for n in used if 792 <= n < 920}, set(range(792, 820)))

    def test_what_was_not_run_is_said_so(self):
        gpu = (DEEP / 'l3-11-parallel-gpu.md').read_text(encoding='utf-8')
        self.assertIn('GPU は、この教材では実行していません', gpu)
        tools = (DEEP / 'l3-12-more-tools.md').read_text(encoding='utf-8')
        self.assertIn('実験なし', tools)
        self.assertIn('公開の文書では確かめられなかった', tools)
        self.assertIn("[33]", tools)


if __name__ == '__main__':
    unittest.main()
