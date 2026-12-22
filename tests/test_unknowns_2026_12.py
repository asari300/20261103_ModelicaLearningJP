"""章の外の【未確認】を計算・実行・ソースの読みで解消した結果 data/unknowns-2026-12/ の性質と、ページの数字の照合（S172）。

標準ライブラリだけ。omc・FMPy・ネットワークは使わない。omc の実行結果は CSV を読むだけ（再実行は src/Modelica/unknowns-2026-12/refresh_unknowns_2026_12.py）。
"""
import ast
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/unknowns-2026-12'
BOOK = ROOT / 'book'
for sub in ('src/Python/optimization', 'src/Python/solvers'):
    sys.path.insert(0, str(ROOT / sub))
import unknowns_opt as uo  # noqa: E402
import unknowns_solvers as us  # noqa: E402


def table(name):
    with (DATA / name).open(newline='') as f:
        return list(csv.DictReader(f))


def page(rel):
    return (BOOK / rel).read_text(encoding='utf-8')


class Ros2MatchesJulia(unittest.TestCase):
    def test_coefficients_equal_the_verwer_form(self):
        for item, a, b in ((r['item'], float(r['value']), float(r['other'])) for r in table('ros2_check.csv') if r['other']):
            self.assertAlmostEqual(a, b, delta=2e-16, msg=item)

    def test_one_step_agrees_with_the_existing_ros2(self):
        f, jac = us.vdp_problem()
        diffs = us.one_step_difference([('vdp', f, jac, [2.0, 0.0], 0.5), ('decay', lambda v: [-1e3 * v[0]], lambda v: [[-1e3]], [1.0], 0.1)])
        self.assertLess(max(d for _, d in diffs), 1e-15)

    def test_order_two_and_l_stable(self):
        errs, slopes = us.order_slope()
        self.assertTrue(all(1.8 < s < 2.0 for s in slopes), slopes)
        self.assertLess(slopes[0], slopes[1] + 1e-12)
        r_inf, local, imag = us.stability_rows()
        self.assertLess(abs(r_inf), 1e-6)
        self.assertLessEqual(imag, 1.0)
        self.assertTrue(all(-1.4 < v < -1.2 for _, v in local), local)


class DifferentialEvolutionRedraw(unittest.TestCase):
    def test_csv_and_a_small_recompute(self):
        rows = {(r['variant'], r['budget'], r['trials']): int(r['successes']) for r in table('de_resample.csv')}
        trials = uo.de_trials(200, budgets=(200,))
        for variant in ('clip', 'resample'):
            self.assertEqual(sum(trials[(variant, 200)]), rows[(variant, '200', '200')], variant)
        self.assertEqual(rows[('clip', '200', '200')], 11)

    def test_redraw_is_not_the_cause(self):
        rows = {(r['variant'], r['budget'], r['trials']): float(r['success_percent']) for r in table('de_resample.csv')}
        for b in ('200', '500', '1000'):
            self.assertLess(abs(rows[('clip', b, '1000')] - rows[('resample', b, '1000')]), 2.0, b)


class LatinHypercubeQuantiles(unittest.TestCase):
    def test_ratios_at_n100(self):
        ratio = {r['quantity']: float(r['ratio']) for r in table('lhs_quantile.csv') if r['n'] == '100'}
        self.assertGreater(ratio['mean'], 40)
        self.assertTrue(2.0 < ratio['sd'] < 3.0)
        self.assertTrue(2.0 < ratio['q50'] < 3.0)
        self.assertTrue(1.2 < ratio['q05'] < 1.7 and 1.2 < ratio['q95'] < 1.7)

    def test_lhs_is_better_for_every_quantity_and_size(self):
        for r in table('lhs_quantile.csv'):
            self.assertLess(float(r['rmse_lhs']), float(r['rmse_random']), r)

    def test_exact_gain_quantiles_are_consistent(self):
        ref = uo.exact_quantile
        self.assertLess(ref(0.05), ref(0.5))
        self.assertLess(ref(0.5), ref(0.95))
        self.assertAlmostEqual(ref(0.5), 1.0, places=6)


class OmcRuns(unittest.TestCase):
    def test_gbode_names(self):
        rows = {(r['model'], r['gbm']): r for r in table('gbode_methods.csv')}
        for m in ('dopri45', 'tsit5', 'heun', 'rungekutta', 'esdirk4', 'sdirk2', 'radauIIA2', 'radauIIA3', 'radauIIA5'):
            self.assertEqual(rows[('Stiff2', m)]['completed'], 'yes', m)
        for m in ('rosenbrock', 'ros2', 'imex'):
            self.assertEqual(rows[('Stiff2', m)]['accepted'], 'no', m)
            self.assertIn('Unknown flag value', rows[('Stiff2', m)]['note'])
        self.assertEqual(rows[('Stiff2', 'dopri45')]['steps'], '1557')
        self.assertGreater(int(rows[('Stiff2', 'dopri45')]['steps']), 10 * int(rows[('Stiff2', 'radauIIA5')]['steps']))

    def test_bound_relaxation_explains_the_overshoot(self):
        rows = {r['case']: r for r in table('ipopt_relax.csv')}
        self.assertAlmostEqual(float(rows['default']['q_max_minus_6']), 6e-8, delta=1e-9)
        self.assertLess(abs(float(rows['bound_relax_factor 0']['q_max_minus_6'])), 1e-10)
        self.assertAlmostEqual(float(rows['bound_relax_factor 1e-6']['q_max_minus_6']), 6e-6, delta=1e-8)
        self.assertLess(float(rows['bound_relax_factor 0']['q_free_max_abs_diff_python']), 0.2 * float(rows['default']['q_free_max_abs_diff_python']))
        for r in rows.values():
            self.assertEqual(r['rc'], '0')

    def test_np3_is_converged_and_np1_is_not(self):
        v = {(r['problem'], r['np'], r['intervals']): float(r['ipopt_objective']) for r in table('np_refine.csv')}
        room1 = [v[('room', '1', n)] for n in ('96', '192', '384')]
        room3 = [v[('room', '3', n)] for n in ('96', '192', '384')]
        self.assertTrue(room1[0] < room1[1] < room1[2] < min(room3))
        self.assertLess(max(room3) - min(room3), 3e-5)
        batch1 = [v[('batch', '1', n)] for n in ('16', '32', '64')]
        batch3 = [v[('batch', '3', n)] for n in ('16', '32', '64')]
        self.assertTrue(batch1[0] > batch1[1] > batch1[2] > max(batch3))
        self.assertLess(max(batch3) - min(batch3), 3e-5 + 1e-4)

    def test_libraries_and_nominal(self):
        libs = {r['file'] for r in table('omc_libs.csv')}
        for name in ('libsundials_cvode.so.5.4.0', 'libsundials_ida.so.5.4.0', 'libsundials_kinsol.so.5.4.0', 'libsundials_arkode.so.4.4.0'):
            self.assertIn(name, libs)
        self.assertEqual(table('nominal_atol.csv')[0]['atol'], '1e-06')


class PagesQuoteTheData(unittest.TestCase):
    def test_pages_have_no_stale_sentences(self):
        stale = {'optimization/l2-2-kkt-sqp-interior-point.md': '切って確かめてはいません', 'optimization/l2-7-shooting.md': '設定を切った実行はしていません',
                 'optimization/l3-4-omc-optimize.md': 'どちらが連続の真の値に近いかは調べていません', 'solvers/l2-11-radau-ros-imex.md': '式は記憶による',
                 'solvers/l3-7-master-algorithm.md': '微分が効くかは【未確認】', 'solvers/l3-3-libraries.md': 'SUNDIALS の版は、確かめていません'}
        for rel, text in stale.items():
            self.assertNotIn(text, page('deep-dive/' + rel), rel)

    def test_new_references_are_listed_with_the_same_url(self):
        refs = page('references.md')
        pages = {rel: page(rel) for rel in ('deep-dive/solvers/l2-11-radau-ros-imex.md', 'deep-dive/solvers/l3-7-master-algorithm.md', 'appendix/notebooks/omnotebook.md',
                                             'start/browser.md', 'deep-dive/solvers/l3-4-rumoca-solvers.md', 'deep-dive/optimization/l3-15-libs-run.md')}
        found = 0
        for n in (920, 921, 924, 925, 926, 927, 929, 930, 931):
            line = next(l for l in refs.splitlines() if l.startswith(f'[{n}] '))
            url = line.split()[1]
            self.assertTrue(any(f'({url})' in t or f'`{url}`' in t for t in pages.values()), n)   # 929・930 は確認の根拠で、リンクにせず URL を文字で書く（S177）
            found += 1
        self.assertEqual(found, 9)
        for n in range(920, 950):
            self.assertLessEqual(refs.count(f'\n[{n}] '), 1)


class NoHeavyImports(unittest.TestCase):
    def test_modules_import_no_omc_or_network(self):
        banned = {'fmpy', 'scipy', 'numpy', 'OMPython', 'requests', 'urllib', 'socket', 'subprocess'}
        for path in (ROOT / 'src/Python/optimization/unknowns_opt.py', ROOT / 'src/Python/solvers/unknowns_solvers.py', ROOT / 'src/Python/figures/fig_unknowns_2026_12.py', Path(__file__)):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                names = [a.name.split('.')[0] for a in node.names] if isinstance(node, ast.Import) else ([node.module.split('.')[0]] if isinstance(node, ast.ImportFrom) and node.module else [])
                self.assertFalse(banned & set(names), (path.name, names))


if __name__ == '__main__':
    unittest.main()
