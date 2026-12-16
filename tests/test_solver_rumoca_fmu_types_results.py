"""手元の Rumoca v0.10.4（data/solver-rumoca/）と ME の FMU（data/solver-fmu-types/）の結果 CSV の形と、
L3-4・L3-6 のページに書く主張の前提を見る（S135）。rumoca・omc・FMPy は呼ばない。"""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUMOCA = ROOT / 'data/solver-rumoca'
FMU = ROOT / 'data/solver-fmu-types'
CS = ROOT / 'data/solver-om'
CI_PIN = '1b99d867b62240955feb980af1ef0aa5cf35f8b0901e248b533f57f4879b216b'   # .github/workflows/ci.yml の rumoca ジョブの SHA-256


def table(folder, name):
    return list(csv.DictReader((folder / name).read_text(encoding='utf-8').splitlines()))


def runs():
    return {(r['model'], r['solver']): r for r in table(RUMOCA, 'runs.csv')}


class RumocaResults(unittest.TestCase):
    def test_binary_is_the_one_the_ci_job_pins(self):
        prov = json.loads((RUMOCA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertEqual((prov['rumoca'], prov['sha256']), ('rumoca 0.10.4', CI_PIN))
        self.assertIn(CI_PIN, (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8'))

    def test_every_compared_value_agrees_with_the_ci_record(self):
        rows = table(RUMOCA, 'comparison.csv')
        self.assertTrue(rows)
        self.assertEqual({r['result'] for r in rows}, {'agree'})

    def test_auto_is_identical_to_bdf_and_never_rk_like(self):
        r = runs()
        for model in ('Decay', 'RC', 'Stiff2', 'RoomControl'):
            self.assertEqual(r[(model, 'auto')]['same_as_bdf'], 'yes', model)
            self.assertEqual(r[(model, 'auto')]['same_as_rk_like'], 'no', model)
            self.assertEqual(r[(model, 'auto')]['max_error'], r[(model, 'bdf')]['max_error'], model)
        self.assertEqual(r[('Decay', 'auto')]['max_error'], '1.94e-07')       # CI の 1.94e-7（27 章）と同じ。rk-like は 5.015e-07
        self.assertEqual(r[('Decay', 'rk-like')]['max_error'], '5.015e-07')

    def test_flags_reject_unknown_names_and_accept_velimplicit(self):
        flags = {r['case']: r for r in table(RUMOCA, 'flags.csv')}
        for name in ('euler', 'dopri5', 'BDF'):
            self.assertEqual(flags[f'solver {name}']['exit_code'], '2', name)
        self.assertEqual(flags['solver velimplicit']['exit_code'], '0')
        self.assertEqual(flags['rtol 0']['exit_code'], '1')
        self.assertIn('EX001', flags['rtol 0']['note'])
        self.assertEqual(flags['annotation Solver=rk-like, no --solver']['note'], 'output equals --solver rk-like')

    def test_annotation_tolerance_does_not_change_a_direct_run(self):
        rows = table(RUMOCA, 'tolerance.csv')
        for solver in ('bdf', 'rk-like'):
            by = {r['how']: r['max_error'] for r in rows if (r['model'], r['solver']) == ('Stiff2', solver)}
            self.assertEqual(by['experiment(Tolerance=1e-8)'], by['default'], solver)

    def test_tightening_both_tolerances_lowers_the_error(self):
        rows = [r for r in table(RUMOCA, 'tolerance.csv') if r['how'] == '--rtol --atol' and (r['model'], r['solver']) == ('Stiff2', 'rk-like')]
        errors = [float(r['max_error']) for r in sorted(rows, key=lambda r: -float(r['tolerance']))]
        self.assertGreaterEqual(len(errors), 8)
        self.assertEqual(errors, sorted(errors, reverse=True))

    def test_bdf_value_at_one_second_does_not_depend_on_dt(self):
        rows = [r for r in table(RUMOCA, 'dt.csv') if (r['model'], r['solver']) == ('Stiff2', 'bdf')]
        self.assertEqual(len(rows), 4)
        self.assertEqual(len({r['value_at_1s'] for r in rows}), 1)

    def test_events_dae_and_stiff_runs(self):
        events = {(r['model'], r['solver']): r for r in table(RUMOCA, 'events.csv')}
        self.assertEqual(events[('Thermostat', 'auto')]['switches'], '87（厳密 87）')
        self.assertLess(float(events[('Thermostat', 'bdf')]['max_switch_time_error_s']), float(events[('Thermostat', 'rk-like')]['max_switch_time_error_s']))
        dae = {(r['model'], r['solver']): r for r in table(RUMOCA, 'dae.csv')}
        self.assertEqual(dae[('Pendulum', 'bdf')]['integrated_by_solve'], 'y, vy')
        self.assertLess(float(dae[('Pendulum', 'bdf')]['constraint_residual']), 1e-8)
        vdp = {r['solver']: r for r in table(RUMOCA, 'vdp.csv')}
        self.assertEqual((vdp['bdf']['completed'], vdp['rk-like']['completed'], vdp['velimplicit']['completed']), ('yes', 'yes', 'no'))
        self.assertGreater(float(vdp['rk-like']['wall_s']), 10 * float(vdp['bdf']['wall_s']))


class FmuTypeResults(unittest.TestCase):
    def test_provenance_names_the_versions(self):
        prov = json.loads((FMU / 'provenance.json').read_text(encoding='utf-8'))
        self.assertEqual((prov['omc'], prov['fmpy']), ('OpenModelica 1.27.2', '0.3.26'))

    def test_me_euler_equals_the_co_simulation_euler(self):
        rows = table(FMU, 'comparison.csv')
        self.assertEqual(len(rows), 6)
        self.assertEqual({r['result'] for r in rows}, {'agree'})

    def test_euler_ignores_step_size_below_the_interval_and_the_tolerance(self):
        rows = [r for r in table(FMU, 'me_error.csv') if r['solver'] == 'Euler' and r['output_interval_s'] == '10']
        self.assertEqual(len(rows), 5)
        self.assertEqual({r['max_error_K'] for r in rows}, {'0.9601'})

    def test_cvode_me_follows_the_tolerance_unlike_the_cs_fmu(self):
        rows = [r for r in table(FMU, 'me_error.csv') if r['setting'] == 'relative_tolerance' and r['solver'] == 'CVode']
        errors = [float(r['max_error_K']) for r in sorted(rows, key=lambda r: -float(r['relative_tolerance']))]
        self.assertEqual(len(errors), 6)
        self.assertEqual(errors, sorted(errors, reverse=True))
        cs = {r['max_error_K'] for r in table(CS, 'fmu_tolerance.csv') if r['fmu'] == 'ThermalPlantCVODE'}
        self.assertEqual(len(cs), 1)

    def test_euler_locates_the_event_only_at_the_end_of_a_step(self):
        ball = {(r['solver'], r['output_interval_s'], r['relative_tolerance']): float(r['event_time_error_s']) for r in table(FMU, 'me_events.csv') if r['model'] == 'Ball'}
        e1, e2, e3 = ball[('Euler', '0.1', '')], ball[('Euler', '0.01', '')], ball[('Euler', '0.001', '')]
        self.assertAlmostEqual(e1 / e2, 10, delta=0.5)
        self.assertAlmostEqual(e2 / e3, 10, delta=1.5)
        self.assertLess(ball[('CVode', '0.1', '')], 1e-5)
        self.assertLess(ball[('CVode', '0.1', '1e-08')], ball[('CVode', '0.1', '')])

    def test_room_control_is_recorded_as_it_ran_not_as_a_bug(self):
        room = {(r['solver'], r['output_interval_s'], r['relative_tolerance']): r for r in table(FMU, 'me_events.csv') if r['model'] == 'RoomControl'}
        self.assertEqual({r['exact_switches'] for r in room.values()}, {'127'})
        self.assertEqual(room[('CVode', '60', '')]['switches'], '68')
        self.assertEqual(room[('Euler', '1', '')]['switches'], '127')

    def test_omc_cannot_export_fmi3_and_the_wheel_has_sundials(self):
        export = {r['request']: r for r in table(FMU, 'omc_export.csv')}
        self.assertEqual(export['version 3.0, fmuType me']['result'], 'not exported')
        self.assertIn('Only version 1.0 & 2.0', export['version 3.0, fmuType me']['note'])
        fmpy = {r['item']: r['value'] for r in table(FMU, 'fmpy_solvers.csv')}
        self.assertEqual(fmpy['simulate_fmu solver default'], 'CVode')
        self.assertEqual(fmpy['SUNDIALS version reported by the library'], '5.3.0')

    def test_no_local_path_in_the_committed_files(self):
        for folder in (RUMOCA, FMU):
            for path in folder.iterdir():
                text = path.read_text(encoding='utf-8')
                self.assertNotIn('/home/', text, path.name)
                self.assertNotIn('/Users/', text, path.name)
                self.assertNotIn('/tmp/', text, path.name)


if __name__ == '__main__':
    unittest.main()
