"""手元で実行したライブラリ（SciPy・SALib・Optuna・pydoe・pymoo・scikit-optimize）の結果 data/optimization-libs-run/ の性質と、L3-6・L3-15 のページの数字の照合（S163）。

標準ライブラリだけ。ライブラリは import せず、実行もしない（CSV を読むだけ）。結果の再実行は src/Modelica/optimization-experiments/refresh_optimization_libs.py（使い捨ての venv）。
"""
import ast
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/optimization-libs-run'
OPT = ROOT / 'book/deep-dive/optimization'
L36, L315 = (OPT / 'l3-6-py-libs.md').read_text(encoding='utf-8'), (OPT / 'l3-15-libs-run.md').read_text(encoding='utf-8')
LIBS = {'numpy', 'scipy', 'SALib', 'optuna', 'pydoe', 'pyDOE', 'pymoo', 'skopt', 'sklearn'}
sys.path.insert(0, str(ROOT / 'src/Python/figures'))


def table(name):
    with (DATA / name).open(newline='') as f:
        return list(csv.DictReader(f))


class NothingImportsTheLibraries(unittest.TestCase):
    def test_the_figure_module_and_this_test_do_not_import_them(self):
        for path in (ROOT / 'src/Python/figures/fig_optimization_libs.py', Path(__file__)):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                names = [a.name.split('.')[0] for a in node.names] if isinstance(node, ast.Import) else ([node.module.split('.')[0]] if isinstance(node, ast.ImportFrom) and node.module else [])
                self.assertFalse(set(names) & LIBS, f'{path.name}: {names}')


class Provenance(unittest.TestCase):
    def setUp(self):
        self.prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))

    def test_versions_equal_the_pins_and_the_page(self):
        pins = {}
        for line in (ROOT / 'requirements-optlibs.txt').read_text(encoding='utf-8').splitlines():
            m = re.match(r'^([A-Za-z0-9._-]+)==(\S+) --hash=sha256:[0-9a-f]{64}$', line)
            if m:
                pins[m.group(1).lower().replace('_', '-')] = m.group(2)
        self.assertEqual(len(pins), self.prov['wheels_total'], 'every line of requirements-optlibs.txt is pinned with a hash')
        self.assertEqual(len(pins), 45)
        for name, version in self.prov['versions'].items():
            self.assertEqual(pins[name.lower().replace('_', '-')], version, name)
            self.assertIn(version, L36, name)
        self.assertEqual(self.prov['date'], '2026-12-17')
        self.assertEqual(self.prov['python'], '3.14.7')

    def test_the_resource_limits_were_kept(self):
        r = self.prov['resources']
        self.assertGreaterEqual(r['min_available_mb'], 2000)
        self.assertLessEqual(sum(r['seconds'].values()), 600)                # 全体で 10 分以内
        self.assertEqual(set(r['seconds']), {'ident', 'global', 'sens', 'budget', 'skopt', 'nsga', 'defaults'})
        self.assertLessEqual(self.prov['install']['venv_mb_after'], 1500)
        self.assertIn('workers=1', self.prov['threads'])

    def test_install_sizes_are_in_the_page(self):
        top = {r['package'].lower(): r for r in table('install.csv') if r['top_level'] == 'yes'}
        self.assertEqual(set(top), {'scipy', 'salib', 'optuna', 'pydoe', 'pymoo', 'scikit-optimize'})
        for r in top.values():
            self.assertIn(f"| {r['package']} | {r['version']} | {int(r['installed_kb']) / 1024:.1f} |", L36)
        i = self.prov['install']
        self.assertIn(f"依存を含めて {i['wheels']} の wheel、{i['seconds']} 秒", L36)
        self.assertIn(f"{i['venv_mb_before']} MB が {i['venv_mb_after']} MB", L36)


class Properties(unittest.TestCase):
    def test_nelder_mead_paths_are_identical_and_only_the_stop_differs(self):
        for r in table('nm_path.csv'):
            self.assertEqual(r['first_difference'], 'none')
            self.assertEqual(r['identical_evaluations'], r['own_evaluations'])
            self.assertGreater(int(r['scipy_evaluations']), int(r['own_evaluations']))

    def test_every_converged_fit_reaches_the_same_optimum(self):
        for r in table('ident_runs.csv'):
            g, c = float(r['G_w_per_k']), float(r['C_j_per_k'])
            if r['call'] in ('Nelder-Mead (defaults)', 'BFGS (jac=None)') and (r['coordinates'], r['start']) in (('log', 'near'), ('log', 'far'), ('raw', 'near')) and r['call'] == 'BFGS (jac=None)' and r['coordinates'] == 'raw':
                self.assertGreater(abs(g - 100.9607), 0.01)                    # 精度の損失で止まった行
                continue
            self.assertAlmostEqual(g, 100.9607, delta=0.01)
            self.assertAlmostEqual(c, 986844.2, delta=100.0)
        noise = table('ident_noise.csv')
        self.assertEqual(len(noise), 20)
        for r in noise:
            for k in ('lm_rel_diff_G', 'lm_rel_diff_C', 'trf_rel_diff_G', 'trf_rel_diff_C'):
                self.assertLess(float(r[k]), 1e-6, k)

    def test_sobol_formula_gap_comes_from_the_standardisation(self):
        rows = table('sobol_formula.csv')
        self.assertGreater(float(rows[0]['max_abs_diff_S1_raw_Y']), 0.02)
        for r in rows:
            self.assertLess(float(r['max_abs_diff_S1_standardised_Y']), 1e-12)
            self.assertLess(float(r['max_abs_diff_ST_raw_Y']), 1e-12)
            self.assertLess(float(r['max_abs_diff_ST_standardised_Y']), 1e-12)
        errs = [float(r['salib_rms_error']) for r in table('sobol_ishigami.csv') if r['second_order'] == 'without']
        self.assertEqual(errs, sorted(errs, reverse=True))

    def test_differential_evolution_with_the_same_settings_is_statistically_close(self):
        for r in table('global_2d.csv') + table('global_5d.csv'):
            if r['own_success_percent']:
                se = float(r['se_percent'])
                own_n = 200 if r['dimension'] == '2' else 40
                p = float(r['own_success_percent']) / 100
                own_se = 100 * (p * (1 - p) / own_n) ** 0.5
                diff = abs(float(r['success_percent']) - float(r['own_success_percent']))
                self.assertLess(diff, 3 * (se ** 2 + own_se ** 2) ** 0.5, r['solver'])
        other = {r['solver']: r for r in table('global_other.csv')}
        self.assertEqual(other['shgo defaults, minimum at the centre of the box']['success_percent'], '100.0')
        self.assertEqual(other['shgo defaults, minimum moved to (1.234, -0.777)']['success_percent'], '0.0')

    def test_unscrambled_qmc_ignores_the_seed_and_finds_the_centre(self):
        rows = [r for r in table('budget_optuna.csv') if 'scramble=False' in r['method']]
        self.assertEqual(len(rows), 8)
        for r in rows:
            self.assertEqual(r['median_gap'], r['min_gap'])
            self.assertEqual(r['median_gap'], r['max_gap'])
            if r['problem'] == 'rastrigin':
                self.assertEqual(r['median_gap'], '0.00')

    def test_pymoo_is_close_to_the_own_nsga2_and_optuna_is_not_better_on_the_archive(self):
        rows = {r['implementation']: r for r in table('nsga_hv.csv')}
        own = rows['own nsga2.py']
        pymoo = rows['pymoo NSGA2(pop_size=40), 30 generations']
        self.assertAlmostEqual(float(pymoo['final_hv_share_median']), float(own['final_hv_share_median']), delta=0.01)
        self.assertEqual(own['final_hv_share_median'], rows['stored in L2-8 (own)']['final_hv_share_median'])
        for r in rows.values():
            self.assertEqual(r['evaluations'], '1200')
        optuna = rows['Optuna NSGAIISampler(population_size=50), 1200 trials (default)']
        self.assertLess(float(optuna['archive_hv_share_median']), float(own['archive_hv_share_median']))

    def test_the_defaults_check_counts_and_the_known_discrepancies(self):
        rows = table('defaults_check.csv')
        diff = {r['item']: r for r in rows if r['status'] != 'same'}
        self.assertEqual(diff['import name of pyDOE 1.8.0']['observed'], 'pydoe')
        self.assertIn('torch', diff['GPSampler runs after pip install optuna']['observed'])
        self.assertIn(f'{len(rows)} 項目比べました。{sum(r["status"] == "same" for r in rows)} 項目は一致し、残りの {len(diff)} 項目', L36)

    def test_latin_hypercube_designs_fill_every_stratum(self):
        rows = {r['design']: r for r in table('lhs_designs.csv')}
        for name, r in rows.items():
            if 'random_design' in name:
                self.assertLess(float(r['strata_hit_of_16_mean']), 11)
            else:
                self.assertEqual((r['strata_hit_of_16_mean'], r['strata_hit_min']), ('16.00', '16'), name)


class PagesMatchTheCsv(unittest.TestCase):
    def test_every_generated_row_is_in_a_page(self):
        import fig_optimization_libs as fig
        both = L36 + '\n' + L315
        for name, lines in fig.all_rows(DATA).items():
            for line in lines:
                self.assertIn(line, both, f'{name}: {line[:60]}')

    def test_numbers_in_the_prose(self):
        for text in ('G = 100.9607、C = 986844.2', '100.9632、986839.7', '100.9487、987016.3', '15 回（自作 16 回）', '渡さないと前進差分で 45 回', '240 回', '最大 0.0275', '2.8 の約 2.2 倍',
                     '94.5%（約 1950 回）', '95%（約 14400 回）', '19 回で見つけました', '33 回で失敗', '2.30', '4.39', '8.54', '8.42', '3.76', '0.9742 と 0.9714', '0.9937', '約 520 件', '5 行 10 列'):
            self.assertIn(text, L315, text)
        ident = {(r['call'], r['coordinates'], r['start']): r for r in table('ident_runs.csv')}
        self.assertEqual(ident[('BFGS (closed-form gradient)', 'log', 'near')]['evaluations'], '15')
        self.assertEqual(ident[('BFGS (jac=None)', 'log', 'near')]['evaluations'], '45')
        self.assertEqual(ident[('BFGS (jac=None)', 'raw', 'near')]['evaluations'], '240')
        g2 = {r['solver']: r for r in table('global_2d.csv')}
        self.assertEqual(g2['differential_evolution defaults']['success_percent'], '94.5')
        self.assertEqual(g2['differential_evolution rand1bin F 0.5 CR 0.9 pop 20, budget 200']['se_percent'], '2.3')
        self.assertEqual(g2['differential_evolution rand1bin F 0.5 CR 0.9 pop 20, budget 200']['success_percent'], '11.5')
        sob = {r['N']: r for r in table('sobol_formula.csv')}
        self.assertEqual(sob['128']['max_abs_diff_S1_raw_Y'], '0.0275')
        budget = {(r['problem'], r['method'], r['evaluations']): r for r in table('budget_optuna.csv')}
        self.assertEqual(budget[('room', 'Optuna TPESampler (defaults)', '36')]['median_gap'], '4.39')
        self.assertEqual(budget[('rastrigin', 'Optuna TPESampler (defaults)', '36')]['median_gap'], '8.54')
        self.assertEqual(budget[('rastrigin', 'Optuna RandomSampler', '36')]['median_gap'], '8.42')

    def test_the_pages_do_not_claim_what_was_not_run(self):
        self.assertIn('`torch` が無く未実行', L36)
        self.assertIn('未実行', L36.split('## 保守の状態')[0])
        for word in ('最も優れ', '最良のツール', 'おすすめ', '円/月', 'ドル'):
            self.assertNotIn(word, L36 + L315)

    def test_no_local_paths_in_the_new_files(self):
        for path in list(DATA.glob('*')) + [ROOT / 'requirements-optlibs.txt', ROOT / 'src/Modelica/optimization-experiments/refresh_optimization_libs.py']:
            text = path.read_text(encoding='utf-8')
            self.assertNotIn('/home/', text, path.name)
            self.assertNotIn('/var/tmp/', text, path.name)
        self.assertNotIn('/home/', L36 + L315)


if __name__ == '__main__':
    unittest.main()
