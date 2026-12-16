"""手元の omc と FMPy で FMU を動かした結果 CSV（data/optimization-fmi/）の形と、L3-2 のページが書く主張の前提を見る（S144）。omc・FMPy は呼ばない。"""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/optimization-fmi'
PAGE = ROOT / 'book/deep-dive/optimization/l3-2-fmi-flags.md'


def table(name):
    return list(csv.DictReader((DATA / name).read_text(encoding='utf-8').splitlines()))


def flag(fmu, key):
    rows = [r for r in table('capability_flags.csv') if (r['fmu'], r['flag']) == (fmu, key)]
    assert len(rows) == 1, (fmu, key)
    return rows[0]['value']


class Provenance(unittest.TestCase):
    def test_versions(self):
        prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertEqual((prov['omc'], prov['fmpy']), ('OpenModelica 1.27.2', '0.3.26'))

    def test_no_local_path_and_no_pointer_like_values(self):
        for path in DATA.iterdir():
            text = path.read_text(encoding='utf-8')
            for bad in ('/home/', '/Users/', '/tmp/', '0x7f'):
                self.assertNotIn(bad, text, path.name)

    def test_every_comparison_agrees(self):
        rows = table('comparison.csv')
        self.assertGreaterEqual(len(rows), 15)
        self.assertEqual({r['result'] for r in rows}, {'agree'})


class Declarations(unittest.TestCase):
    def test_default_omc_fmus_declare_nothing_for_state_or_derivatives(self):
        for fmu in ('omc CS', 'omc ME'):
            for key in ('canGetAndSetFMUstate', 'canSerializeFMUstate', 'providesDirectionalDerivative', 'canBeInstantiatedOnlyOncePerProcess'):
                self.assertEqual(flag(fmu, key), 'false', (fmu, key))

    def test_fmu_experimental_flips_the_state_flags_and_the_cs_derivative_flag_only(self):
        self.assertEqual([flag('omc CS (-d=fmuExperimental)', k) for k in ('canGetAndSetFMUstate', 'canSerializeFMUstate', 'providesDirectionalDerivative')], ['true'] * 3)
        self.assertEqual([flag('omc ME (-d=fmuExperimental)', k) for k in ('canGetAndSetFMUstate', 'canSerializeFMUstate', 'providesDirectionalDerivative')], ['true', 'true', 'false'])

    def test_c_fmu_declares_only_the_step_size_flag(self):
        fmu = 'C thermal FMU (CS)'
        self.assertEqual(flag(fmu, 'canHandleVariableCommunicationStepSize'), 'true')
        for key in ('canGetAndSetFMUstate', 'providesDirectionalDerivative', 'canBeInstantiatedOnlyOncePerProcess', 'canInterpolateInputs'):
            self.assertEqual(flag(fmu, key), '（なし）', key)

    def test_c_and_g_are_fixed_parameters_everywhere_and_no_tunable_exists(self):
        rows = table('parameters.csv')
        for r in rows:
            if r['name'] in ('C', 'G'):
                self.assertEqual((r['causality'], r['variability']), ('parameter', 'fixed'), r)
        self.assertNotIn('tunable', {r['variability'] for r in rows})


class Calls(unittest.TestCase):
    def test_parameter_timing(self):
        rows = {(r['fmu'], r['when']): r for r in table('parameter_timing.csv')}
        for when in ('instantiated', 'init'):
            for fmu in ('omc CS', 'C thermal FMU (CS)'):
                self.assertEqual(rows[(fmu, when)]['effect'], 'G=20 used from the start')
        self.assertEqual(rows[('C thermal FMU (CS)', 'after_exit_init')]['status'], 'error 3')
        self.assertEqual(rows[('C thermal FMU (CS)', 'after_3_steps')]['effect'], 'ignored (value kept)')
        # omc は fixed の G を初期化の後でも受け付け、効く（仕様の表は tunable だけを許す）
        self.assertEqual(rows[('omc CS', 'after_exit_init')]['status'], 'ok')
        self.assertEqual(rows[('omc CS', 'after_3_steps')]['effect'], 'G=20 used from the next step')

    def test_directional_derivative_is_an_error_everywhere_even_when_declared(self):
        for r in table('fmi_calls.csv'):
            if r['call'] == 'fmi2GetDirectionalDerivative':
                self.assertEqual(r['status'], 'error 3', r['fmu'])
        declared = {r['fmu']: r['declared'] for r in table('fmi_calls.csv') if r['call'] == 'fmi2GetDirectionalDerivative'}
        self.assertEqual(declared['omc CS (-d=fmuExperimental)'], 'true')

    def test_state_calls(self):
        rows = {(r['fmu'], r['call']): r for r in table('fmi_calls.csv')}
        self.assertEqual(rows[('C thermal FMU (CS)', 'fmi2GetFMUstate')]['status'], 'error 3')
        for fmu in ('omc CS', 'omc CS (-d=fmuExperimental)', 'omc ME', 'omc ME (-d=fmuExperimental)'):
            self.assertEqual(rows[(fmu, 'fmi2GetFMUstate')]['status'], 'ok', fmu)
            self.assertIn('below 1e-300', rows[(fmu, 'fmi2SetFMUstate')]['detail'], fmu)
        self.assertIn('fmi2DoStep: error 3', rows[('omc CS (-d=fmuExperimental)', 'fmi2SetFMUstate')]['detail'])


class Sweeps(unittest.TestCase):
    def test_every_procedure_reproduces_the_new_instance_values(self):
        rows = table('sweep_check.csv')
        self.assertEqual(len(rows), 10)
        self.assertEqual({r['agrees_with_new_instance'] for r in rows}, {'yes'})

    def test_five_points_and_the_closed_form(self):
        rows = [r for r in table('sweep_results.csv') if r['fmu'] == 'C thermal FMU (CS)']
        self.assertEqual(len(rows), 20)
        for r in rows:
            self.assertAlmostEqual(float(r['t600_k']), float(r['analytic_t600_k']), places=9)

    def test_mpc_call_counts(self):
        rows = {(r['strategy'], r['fmu']): r for r in table('mpc_replay.csv')}
        counts = sorted(int(r['dostep_calls']) for r in rows.values())
        self.assertEqual(counts, [72, 90, 330, 330])
        failed = next(r for r in rows.values() if r['dostep_calls'] == '72')
        self.assertTrue(failed['agrees_with_replay'].startswith('no'))
        self.assertGreater(float(failed['end_temperatures_k'].split(';')[0]), 1e6)

    def test_central_difference_has_an_optimal_step(self):
        errors = {r['relative_step']: float(r['rel_error']) for r in table('sensitivity_fd.csv')}
        self.assertLess(errors['1e-05'], 1e-8)
        self.assertGreater(errors['1e-09'], 100 * errors['1e-05'])
        self.assertGreater(errors['0.1'], 100 * errors['1e-05'])


class Page(unittest.TestCase):
    def test_page_says_what_was_not_run(self):
        text = PAGE.read_text(encoding='utf-8')
        for word in ('tunable', '未実行', '【未確認】', '2026-12-17'):
            self.assertIn(word, text)


if __name__ == '__main__':
    unittest.main()
