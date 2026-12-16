"""手元の omc の結果 CSV（data/solver-om/）の形と、ページに書く主張の前提を見る（S131）。omc は呼ばない。"""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/solver-om'


def table(name):
    return list(csv.DictReader((DATA / name).read_text(encoding='utf-8').splitlines()))


class CommittedResults(unittest.TestCase):
    def test_provenance_names_the_versions(self):
        prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertEqual((prov['omc'], prov['msl']), ('OpenModelica 1.27.2', '4.1.0'))

    def test_every_compared_value_agrees_with_the_record(self):
        rows = table('comparison.csv')
        self.assertGreaterEqual(len(rows), 10)
        self.assertEqual({r['result'] for r in rows}, {'agree'})

    def test_methods_cover_three_models_and_ten_values_of_s(self):
        rows = table('methods.csv')
        self.assertEqual({r['model'] for r in rows}, {'RC', 'Stiff2', 'RoomControl'})
        self.assertTrue({'dassl', 'ida', 'cvode', 'gbode', 'euler', 'rungekutta',
                         'symSolver', 'symSolverSsc', 'qss', 'optimization'} <= {r['method'] for r in rows})

    def test_deprecated_and_failed_methods_are_recorded_as_they_behaved(self):
        by = {(r['model'], r['method'], r['build']): r for r in table('methods.csv')}
        self.assertIn('nan_in_result', by[('Stiff2', 'euler', 'default')]['note'])
        sym = by[('RC', 'symSolver', 'default')]
        self.assertEqual(sym['completed'], 'no')
        self.assertIn('integrator_failed', sym['note'])
        self.assertIn('deprecated', by[('RC', 'rungekutta', 'default')]['note'])
        self.assertEqual(by[('RC', 'rungekutta', 'default')]['completed'], 'yes')

    def test_fmu_capability_flags_do_not_change_with_the_solver(self):
        flags = {}
        for r in table('fmu_description.csv'):
            if r['key'].startswith('CoSimulation.') and not r['key'].endswith('modelIdentifier'):
                flags.setdefault(r['key'], {})[r['fmu']] = r['value']
        self.assertTrue(flags)
        for key, values in flags.items():
            self.assertEqual(values['ThermalPlant'], values['ThermalPlantCVODE'], key)

    def test_cvode_fmu_ignores_the_importer_tolerance(self):
        rows = table('fmu_tolerance.csv')
        self.assertTrue(rows)
        errors = {r['max_error_K'] for r in rows if r['fmu'] == 'ThermalPlantCVODE'}
        self.assertEqual(len(errors), 1, errors)

    def test_euler_fmu_cannot_switch_to_cvode(self):
        rows = {(r['fmu'], r['flags_json']): r for r in table('fmu_flags_swap.csv')}
        self.assertEqual(rows[('ThermalPlantCVODE', '{"s":"euler"}')]['result'], 'ran')
        self.assertTrue(rows[('ThermalPlant', '{"s":"cvode"}')]['result'].startswith('failed'))

    def test_no_local_path_in_the_committed_files(self):
        for path in DATA.iterdir():
            text = path.read_text(encoding='utf-8')
            self.assertNotIn('/home/', text, path.name)
            self.assertNotIn('/Users/', text, path.name)


if __name__ == '__main__':
    unittest.main()
