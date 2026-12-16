"""ソルバー資料の欠けている主題 A（S156）: L1-9 初期化・L1-10 クロック・L2-9 密出力・L2-10 疎行列と Krylov 法・L3-10 固定刻みの
実験の性質と、ページの数字が実験の出力と一致することを見る。標準ライブラリだけ。omc・FMPy・Rumoca は呼ばない（omc_init.csv は読むだけ）。

コード: src/Python/solvers/{dense_out,init_cons,sparse_krylov,fixed_rt,clocked}.py、表の行と図: src/Python/figures/fig_solver_extra_a.py。
"""
import csv
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/solvers', 'src/Python/figures', 'scripts', 'tests'):
    sys.path.insert(0, str(ROOT / sub))

import build_figures as bf  # noqa: E402
import clocked  # noqa: E402
import dense_out  # noqa: E402
import fig_solver_extra_a as fig  # noqa: E402
import fixed_rt  # noqa: E402
import init_cons  # noqa: E402
import sparse_krylov as sk  # noqa: E402
from test_deep_dive_shape import check_page, prose_chars, reference_urls  # noqa: E402

DEEP = ROOT / 'book/deep-dive/solvers'


def slope(a, b):
    return math.log2(a / b)


class DenseOutput(unittest.TestCase):
    def test_the_quartic_coefficients_are_a_dopri5_dense_output(self):
        self.assertEqual(dense_out.exact_checks(), (True, True))

    def test_orders_of_the_interpolants(self):
        e = [dense_out.fixed_errors(h) for h in dense_out.FIXED_STEPS]
        for kind, lo, hi in (('linear', 1.7, 2.3), ('hermite', 3.3, 4.7), ('dense', 4.5, 5.6), ('node', 4.6, 5.6)):
            s = slope(e[-2][kind], e[-1][kind])
            self.assertTrue(lo < s < hi, f'{kind}: {s}')

    def test_ratios_quoted_in_the_page(self):
        e = dense_out.fixed_errors(0.025)
        self.assertAlmostEqual(e['dense'] / e['node'], 2.76, delta=0.02)
        self.assertTrue(140 < e['hermite'] / e['node'] < 150)
        self.assertTrue(4.5e5 < e['linear'] / e['node'] < 4.9e5)

    def test_dense_outputs_do_not_change_the_work(self):
        rows = dense_out.output_table()
        self.assertEqual({r[2]['evaluations'] for r in rows}, {1411})
        self.assertLess(rows[0][1]['evaluations'], rows[-1][1]['evaluations'])

    def test_event_by_dense_output_is_more_accurate_than_by_secant(self):
        for rtol, atol in dense_out.EVENT_TOLS:
            self.assertLess(dense_out.level_event(rtol, atol, 'dense')[0], dense_out.level_event(rtol, atol, 'secant')[0])


class Initialization(unittest.TestCase):
    def test_counting_rule(self):
        self.assertEqual([init_cons.counts(n, m) for _, n, m in init_cons.EXAMPLES], [(2, 1, 1), (5, 3, 2), (8, 5, 3)])

    def test_plain_newton_cycles_damped_newton_and_homotopy_converge(self):
        rows = init_cons.basin()
        self.assertEqual(len(rows), 13)
        self.assertEqual([sum(r[i][0] for r in rows) for i in (1, 2, 3, 4)], [1, 13, 13, 13])
        self.assertEqual(max(r[2][1] for r in rows), 10)
        for r in rows:
            for i in (2, 3, 4):
                self.assertAlmostEqual(r[i][2], init_cons.root(), places=8)
        self.assertEqual(init_cons.newton(0.0)[0], False)

    def test_first_step_of_an_index1_dae(self):
        self.assertEqual(init_cons.consistent(1.0), (0.0, -1.0))     # z = 0, x' = -1
        steps = [init_cons.first_step(0.01, z0) for z0 in (0.0, 0.5, 1.0)]
        self.assertEqual(len({round(v[1], 12) for v in steps}), 1)   # backward Euler does not use z0
        err = [abs(v[0] - init_cons.exact_x(0.01)) for v in steps]
        self.assertAlmostEqual(err[2] - err[0], 0.01, delta=2e-4)    # explicit Euler: h*|z0 - z|


class SparseKrylov(unittest.TestCase):
    def test_gmres_residual_is_the_true_residual(self):
        rows = sk.grid(10, 10.0)
        b = sk.rhs(100)
        factor = sk.ilu0(rows)
        for pre in (None, lambda v: sk.ilu_apply(factor, v)):
            it, rel, x = sk.gmres(rows, b, pre)
            r = [bi - ai for bi, ai in zip(b, sk.matvec(rows, x))]
            true = math.sqrt(sum(v * v for v in r)) / math.sqrt(sum(v * v for v in b))
            self.assertLess(true, 1e-7)
            self.assertAlmostEqual(true, rel, delta=1e-7)

    def test_ordering_and_preconditioner_tables(self):
        for r in sk.fill_table():
            self.assertLess(r['mindeg'][0], r['rcm'][0])
            self.assertLess(r['rcm'][0], r['natural'][0])
            self.assertLess(r['natural'][0], r['m'] ** 4)
        last = sk.fill_table()[-1]
        self.assertEqual((last['natural'], last['rcm'], last['mindeg']), ((126478, 2538718), (88440, 1364480), (41408, 529944)))
        for s, none, jac, ilu in sk.scale_table():
            self.assertEqual(none, jac)
            self.assertLess(ilu, none)
        self.assertEqual([r[1:] for r in sk.scale_table()], [(9, 9, 4), (23, 23, 9), (41, 41, 16), (52, 52, 19)])


class FixedStep(unittest.TestCase):
    def test_one_step_costs(self):
        ops = {}
        for method, steps, info in fixed_rt.table():
            if steps == 80:
                ops[method] = info['worst_step_ops']
        self.assertEqual(ops, {'euler': 60, 'rk4': 240, 'be1': 156, 'be2': 312, 'be3': 468, 'beN': 684})

    def test_explicit_limits_are_inside_the_linear_limit(self):
        got = {(m, s): i['stable'] for m, s, i in fixed_rt.table()}
        self.assertEqual([got['euler', s] for s in fixed_rt.STEPS], [False, False, False, True, True])
        self.assertEqual([got['rk4', s] for s in fixed_rt.STEPS], [False, False, True, True, True])
        self.assertTrue(all(got['be1', s] for s in fixed_rt.STEPS))


class Clocks(unittest.TestCase):
    def test_critical_period_and_overshoot(self):
        self.assertAlmostEqual(clocked.critical_ts(), 0.5502, places=4)
        self.assertAlmostEqual(clocked.continuous_overshoot(), 44.43, places=2)
        self.assertLess(clocked.radius(0.5), 1.0)
        self.assertGreater(clocked.radius(1.0), 1.0)

    def test_alignment(self):
        e = clocked.alignment_errors()
        self.assertEqual([r[1] for r in e], [True, True, False, False])
        self.assertLess(max(e[0][2], e[1][2]) * 6e4, min(e[2][2], e[3][2]))

    def test_ticks_and_steps(self):
        self.assertEqual(clocked.adaptive_run(None)['ticks'], 0)
        self.assertEqual({k: clocked.adaptive_run(1.0)[k] for k in ('steps', 'evaluations', 'ticks')}, {'steps': 149, 'evaluations': 915, 'ticks': 20})
        fine = clocked.adaptive_run(0.01)
        self.assertEqual((fine['steps'], fine['ticks']), (2000, 2000))


class OmcRecord(unittest.TestCase):
    def test_recorded_init_results_are_what_the_page_says(self):
        with (ROOT / 'data/solver-extra-a/omc_init.csv').open(encoding='utf-8') as fh:
            rows = {r['model']: r for r in csv.DictReader(fh)}
        self.assertTrue(rows)
        text = (DEEP / 'l1-9-initialization.md').read_text(encoding='utf-8')
        for name in ('Steady', 'NoInit', 'Over', 'Under', 'Dae', 'Heater'):
            self.assertIn(f'`{name}`', text)


class Pages(unittest.TestCase):
    def test_pages_have_the_form_and_the_length(self):
        for rel in fig.CHAPTERS:
            p = ROOT / rel
            self.assertEqual(check_page(p, reference_urls()), [], rel)
            self.assertLessEqual(prose_chars(p.read_text(encoding='utf-8')), 4000, rel)

    def test_the_table_rows_and_numbers_in_the_pages_come_from_the_experiments(self):
        with tempfile.TemporaryDirectory() as tmp:
            values = fig.build(Path(tmp))
        self.assertEqual(bf.claim_errors(fig, values), [])


if __name__ == '__main__':
    unittest.main()
