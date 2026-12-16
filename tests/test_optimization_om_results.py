"""手元の omc の結果 CSV（data/optimization-om/）の形と、L3-1・L3-3・L3-4 のページが書く数字の一致を見る（S137）。omc は呼ばない。"""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/optimization-om'
PAGES = ROOT / 'book/deep-dive/optimization'


def table(name, root=DATA):
    return list(csv.DictReader((root / name).read_text(encoding='utf-8').splitlines()))


def page(name):
    return (PAGES / name).read_text(encoding='utf-8')


def by(rows, key):
    return {r[key]: r for r in rows}


class CommittedResults(unittest.TestCase):
    def test_provenance_names_the_versions(self):
        prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertEqual((prov['omc'], prov['msl']), ('OpenModelica 1.27.2', '4.1.0'))
        self.assertTrue(prov['ipopt'].startswith('3.14'))

    def test_every_comparison_with_the_python_results_agrees(self):
        rows = table('comparison.csv')
        self.assertGreaterEqual(len(rows), 12)
        self.assertEqual({r['result'] for r in rows}, {'agree'})

    def test_no_local_path_in_the_committed_files(self):
        for path in DATA.iterdir():
            text = path.read_text(encoding='utf-8')
            for bad in ('/home/', '/Users/', '/tmp/'):
                self.assertNotIn(bad, text, path.name)


class Sweep(unittest.TestCase):
    def test_42_points_36_ok_and_the_six_r_zero_points_fail(self):
        rows = table('sweep_grid.csv')
        self.assertEqual(len(rows), 42)
        failed = [r for r in rows if r['status'] == 'error']
        self.assertEqual(len(failed), 6)
        self.assertEqual({r['r'] for r in failed}, {'0.0'})
        self.assertEqual({r['rc'] for r in failed}, {'255'})
        self.assertEqual({r['rc'] for r in rows if r['status'] == 'ok'}, {'0'})

    def test_same_numbers_as_the_python_sweep_of_l1_1(self):
        py = {(r['resistance_k_per_kw'], r['heater_limit_kw']): r for r in table('grid_sweep.csv', ROOT / 'data/optimization')}
        for r in table('sweep_grid.csv'):
            p = py[(r['r'], r['cap'])]
            self.assertEqual(p['status'], r['status'])
            if r['status'] == 'ok':
                self.assertAlmostEqual(float(p['energy_kwh']), float(r['energy_kwh']), delta=5e-4 + 1e-9)
                self.assertAlmostEqual(float(p['deviation_kh']), float(r['deviation_kh']), delta=5e-3 + 1e-9)

    def test_page_numbers_follow_the_csv(self):
        rows = table('sweep_grid.csv')
        de = max(abs(float(r['energy_kwh']) - float(py['energy_kwh'])) for r in rows if r['status'] == 'ok'
                 for py in table('grid_sweep.csv', ROOT / 'data/optimization') if (py['resistance_k_per_kw'], py['heater_limit_kw']) == (r['r'], r['cap']))
        dd = max(abs(float(r['deviation_kh']) - float(py['deviation_kh'])) for r in rows if r['status'] == 'ok'
                 for py in table('grid_sweep.csv', ROOT / 'data/optimization') if (py['resistance_k_per_kw'], py['heater_limit_kw']) == (r['r'], r['cap']))
        text = page('l3-1-omc-override-sweep.md')
        self.assertIn('4.2e-4', text)
        self.assertEqual(round(de * 1e4, 1), 4.2)
        self.assertIn('4.9e-3', text)
        self.assertEqual(round(dd * 1e3, 1), 4.9)
        point = next(r for r in rows if (r['r'], r['cap']) == ('3.0', '4.0'))
        self.assertIn(f"{float(point['energy_kwh']):.2f} kWh", text)


class OverrideRules(unittest.TestCase):
    def setUp(self):
        self.rows = by(table('override_probe.csv'), 'case')

    def test_independent_parameter_is_changed_and_the_dependent_one_follows(self):
        r = self.rows['a']
        self.assertEqual((r['y_a'], r['y_b'], r['warnings']), ('5', '15', ''))

    def test_what_cannot_be_overridden_warns_and_keeps_the_default_with_exit_code_0(self):
        base = self.rows['none']
        for case in ('b', 'f', 'e', 'n', 'useA'):
            r = self.rows[case]
            self.assertEqual(r['rc'], '0', case)
            self.assertTrue(r['warnings'].startswith('not_possible:'), case)
            for k in ('y_a', 'y_b', 'y_g', 'y_e', 'y_f', 'y_n', 'y_if'):
                self.assertEqual(r[k], base[k], (case, k))

    def test_a_parameter_that_depends_on_an_evaluated_one_can_be_overridden(self):
        r = self.rows['g']
        self.assertEqual((r['y_g'], r['warnings']), ('1', ''))

    def test_unknown_name_and_experiment_settings_only_warn(self):
        for case in ('unknown', 'stoptime'):
            self.assertEqual(self.rows[case]['rc'], '0')
            self.assertTrue(self.rows[case]['warnings'].startswith('not_found:'))
            self.assertEqual(self.rows[case]['y_a'], '2')

    def test_non_numeric_value_becomes_zero(self):
        r = self.rows['text']
        self.assertEqual((r['y_a'], r['y_b'], r['warnings']), ('0', '0', 'small:a'))

    def test_override_file_and_both_flags(self):
        for case in ('file', 'both'):
            self.assertEqual((self.rows[case]['y_a'], self.rows[case]['y_g']), ('4', '3'), case)
        self.assertEqual(self.rows['both']['warnings'], 'again:a')       # 手引きは「併用できない」。1.27.2 は受け付け、ファイルが勝つ
        self.assertEqual(self.rows['missing_file']['rc'], '1')


class Sensitivities(unittest.TestCase):
    def test_ida_sensitivity_converges_to_the_closed_form_with_the_tolerance(self):
        rows = {(r['tolerance'], r['parameter']): float(r['rel_error']) for r in table('sens_ida.csv')}
        self.assertLess(rows[('1e-10', 'G')], 1e-8)
        self.assertLess(rows[('1e-6', 'G')], 1e-4)
        self.assertGreater(rows[('1e-6', 'G')], rows[('1e-10', 'G')] * 100)
        # C は許容誤差を厳しくしても単調には良くならない（本文が書く）
        self.assertGreater(rows[('1e-10', 'C')], rows[('1e-8', 'C')])

    def test_finite_difference_stops_improving_at_the_integrator_tolerance(self):
        rows = {(r['tolerance'], r['parameter'], r['h']): float(r['rel_error']) for r in table('sens_fd.csv')}
        loose = [rows[('1e-6', 'G', h)] for h in ('0.001', '0.0001', '1e-05', '1e-06')]
        self.assertTrue(all(5e-6 < v < 2e-5 for v in loose), loose)
        best = min((v, h) for (tol, p, h), v in rows.items() if tol == '1e-10' and p == 'G')
        self.assertEqual(best[1], '1e-05')
        self.assertLess(best[0], 1e-9)
        self.assertGreater(rows[('1e-10', 'G', '1e-08')], 10 * best[0])

    def test_traps(self):
        rows = by(table('sens_traps.csv'), 'case')
        self.assertTrue(rows['dassl_with_idaSensitivity']['result'].endswith('C=0 G=0 Q=0 TOut=0'))
        self.assertIn('sensitivity variables in the result: 0', rows['ida_without_idaSensitivity']['result'])
        self.assertIn('sensitivity columns: 0', rows['csv_output_with_sensitivities']['result'])
        r = rows['built_without_calculateSensitivities']
        self.assertEqual(r['rc'], '255')
        self.assertIn('IDASensInit', r['result'])
        self.assertEqual(rows['probe_parameters_with_sensitivities']['result'], 'parameters: a g')
        self.assertIn('d y_b / d a at 1 s = 3', rows['probe_dependent_follows']['result'])
        self.assertEqual(rows['manual_lotkavolterra']['result'], 'sensitivity variables: 8; with a nonzero value: 8')


class Optimize(unittest.TestCase):
    def setUp(self):
        self.runs = {(r['class'], r['np']): r for r in table('opt_runs.csv')}
        self.ref = {r['item']: float(r['value']) for r in table('opt_reference.csv')}

    def test_every_run_reports_an_optimal_solution_from_the_bundled_ipopt(self):
        self.assertEqual(len(self.runs), 9)
        for r in self.runs.values():
            self.assertEqual((r['rc'], r['ipopt_exit']), ('0', 'Optimal Solution Found.'))
            self.assertTrue(r['ipopt'].startswith('3.14'))

    def test_objective_form_does_not_enter_the_problem(self):
        for name in ('BatchReactorClass', 'BatchReactorMin', 'RoomJClass'):
            for (cls, np_), r in self.runs.items():
                if cls == name:
                    self.assertEqual(float(r['ipopt_objective']), 0.0, (cls, np_))
        a, b = self.runs[('BatchReactorClass', '1')], self.runs[('BatchReactorMin', '1')]
        self.assertEqual(a['value'], b['value'])
        const = self.ref['batch const u=1 (implicit Euler, 16 intervals)']
        self.assertLess(float(a['value']), const)
        room = self.runs[('RoomJClass', '1')]
        self.assertEqual((room['control_min'], room['control_max']), ('3', '3'))

    def test_annotation_form_matches_the_python_optimum_of_the_same_problem(self):
        x = float(self.runs[('BatchReactorMayer', '1')]['value'])
        self.assertAlmostEqual(x, self.ref['batch optimum (implicit Euler, 16 intervals)'], delta=1e-8)
        j = float(self.runs[('RoomOCP', '1')]['ipopt_objective'])
        self.assertAlmostEqual(j, self.ref['room J optimum (implicit Euler, 96 intervals)'], delta=1e-5)
        self.assertGreater(x, self.ref['batch const u=1 (continuous, closed form)'])
        qs = table('opt_room_q.csv')
        self.assertEqual(len(qs), 96)
        self.assertLess(max(abs(float(r['q_omc_np1']) - float(r['q_python'])) for r in qs), 1e-4)
        self.assertEqual(max(float(r['q_omc_np1']) for r in qs) // 1, 6.0)
        self.assertEqual(len(table('opt_batch_u.csv')), 16)

    def test_np3_differs_from_np1(self):
        self.assertNotEqual(self.runs[('BatchReactorMayer', '3')]['value'], self.runs[('BatchReactorMayer', '1')]['value'])
        self.assertNotEqual(self.runs[('RoomOCP', '3')]['ipopt_objective'], self.runs[('RoomOCP', '1')]['ipopt_objective'])

    def test_without_optimica_the_executable_asserts_and_the_file_cannot_be_loaded(self):
        rows = by(table('opt_no_optimica.csv'), 'case')
        self.assertIn('not compiled with -g=Optimica', rows['no_optimica']['message'])
        self.assertEqual(rows['load_without_optimica_flag']['rc'], 'false')

    def test_page_numbers_follow_the_csv(self):
        text = page('l3-4-omc-optimize.md')
        for token in (f"{float(self.runs[('BatchReactorClass', '1')]['value']):.4f}",
                      f"{self.ref['batch const u=1 (implicit Euler, 16 intervals)']:.4f}",
                      f"{self.ref['batch const u=1 (continuous, closed form)']:.4f}",
                      f"{float(self.runs[('BatchReactorMayer', '1')]['value']):.10f}",
                      f"{float(self.runs[('BatchReactorMayer', '3')]['value']):.4f}",
                      f"{float(self.runs[('RoomOCP', '1')]['ipopt_objective']):.4f}",
                      f"{float(self.runs[('RoomOCP', '3')]['ipopt_objective']):.4f}",
                      f"{self.ref['room J optimum (implicit Euler, 96 intervals)']:.5f}"):
            self.assertIn(token, text)

    def test_sensitivity_page_numbers_follow_the_csv(self):
        text = page('l3-3-omc-forward-sensitivity.md')
        ida = {(r['tolerance'], r['parameter']): float(r['rel_error']) for r in table('sens_ida.csv')}
        for token in (f"{ida[('1e-10', 'G')]:.1e}".replace('e-0', 'e-'), f"{ida[('1e-8', 'C')]:.1e}".replace('e-0', 'e-'),
                      f"{ida[('1e-10', 'C')]:.2e}".replace('e-0', 'e-')):
            self.assertIn(token, text)


if __name__ == '__main__':
    unittest.main()
