"""src/Modelica/external/verify_chemical.py・verify_powersystems.py の判定と、ci.yml の ibpsa-aixlib ジョブへ足した step の形（S111）。

OpenModelica も Chemical も PowerSystems も使わず、つじつまの合う合成のデータで確かめる（実際の結果の確認は CI のジョブ）。
"""
import importlib.util
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f'src/Modelica/external/{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vc, vp = load('verify_chemical'), load('verify_powersystems')
LOG_C = 'Check of Chemical.X completed successfully.\nClass Chemical.X has 264 equation(s) and 264 variable(s).'
LOG_P = 'Check of PowerSystems.X completed successfully.\nClass PowerSystems.X has 208 equation(s) and 208 variable(s).'


def chem_data(**override):
    t = [i / 100 for i in range(101)]
    d_t = vc.Q * 1.0 / (vc.M * vc.CP_MSL)
    z = {'time': t, 'solution.solution.T': [vc.T0 + d_t * x for x in t], 'solution.mass': [1.0] * 101,
         'solution.heatPort.Q_flow': [vc.Q] * 101}
    z.update(override)
    return z


def ps_data(**override):
    t = [i / 1000 for i in range(101)]
    w = 2 * math.pi * vp.F
    v1 = [vp.V * math.cos(w * x) for x in t]
    v2 = [vp.V * math.sin(w * x) for x in t]
    p = vp.V ** 2 / vp.R
    s = vp.S
    z = {'time': t, s + 'p[1]': [p] * 101, s + 'p[2]': [0.0] * 101, s + 'v[1]': v1, s + 'v[2]': v2,
         s + 'i[1]': [a / vp.R for a in v1], s + 'i[2]': [a / vp.R for a in v2],
         s + 'v_norm': [vp.V] * 101, s + 'i_norm': [vp.V / vp.R] * 101, s + 'cos_phi': [1.0] * 101,
         'meter_pu.p[1]': [p / vp.S_NOM] * 101, 'meter_pu.v_norm': [vp.V / vp.V_NOM] * 101,
         'meter_pu.i_norm': [vp.V / vp.R / (vp.S_NOM / vp.V_NOM)] * 101, 'meter_pu.cos_phi': [1.0] * 101}
    z.update(override)
    return z


class ChemicalCheck(unittest.TestCase):
    def problems(self, log=LOG_C, **override):
        return vc.check(log, chem_data(**override))[0]

    def test_consistent_run_passes(self):
        self.assertEqual(self.problems(), [])

    def test_a_failed_check_model_is_reported(self):
        self.assertIn('checkModel', ' '.join(self.problems(log='Error: x')))
        self.assertIn('checkModel', ' '.join(self.problems(log=LOG_C.replace('264 variable', '263 variable'))))

    def test_a_stopped_simulation_is_reported(self):
        d = chem_data()
        short = {k: v[:50] for k, v in d.items()}
        self.assertIn('stopped at', ' '.join(vc.check(LOG_C, short)[0]))

    def test_a_wrong_heat_capacity_is_reported(self):
        d_t = 2 * vc.Q / (vc.M * vc.CP_MSL)
        hot = [vc.T0 + d_t * x for x in chem_data()['time']]
        self.assertIn('implied cp', ' '.join(self.problems(**{'solution.solution.T': hot})))

    def test_mass_that_changes_is_reported(self):
        self.assertIn('mass drifts', ' '.join(self.problems(**{'solution.mass': [1.0] * 100 + [0.99]})))

    def test_a_non_uniform_rise_is_reported(self):
        d = chem_data()
        d_t = vc.Q / (vc.M * vc.CP_MSL)
        step = [vc.T0 if x < 0.9 else vc.T0 + d_t for x in d['time']]
        self.assertIn('not uniform', ' '.join(self.problems(**{'solution.solution.T': step})))

    def test_a_changing_heat_flow_is_reported(self):
        self.assertIn('not constant', ' '.join(self.problems(**{'solution.heatPort.Q_flow': [vc.Q] * 100 + [0.0]})))

    def test_assertion_warnings_are_counted_not_judged(self):
        problems, info = vc.check(LOG_C + '\nassertion has been violated\nassertion has been violated', chem_data())
        self.assertEqual((problems, info['assertion_warnings_at_t0']), ([], 2))


class PowerSystemsCheck(unittest.TestCase):
    def problems(self, log=LOG_P, **override):
        return vp.check(log, ps_data(**override))[0]

    def test_the_expected_power_follows_from_the_parameters(self):
        self.assertAlmostEqual(vp.V ** 2 / vp.R, 8323.2)
        self.assertAlmostEqual(vp.V / vp.V_NOM, 1.02)
        self.assertAlmostEqual(vp.R / (vp.V_NOM ** 2 / vp.S_NOM), 1.25)

    def test_consistent_run_passes(self):
        self.assertEqual(self.problems(), [])

    def test_a_failed_check_model_is_reported(self):
        self.assertIn('checkModel', ' '.join(self.problems(log='Error: x')))

    def test_a_wrong_power_is_reported(self):
        self.assertIn('active power', ' '.join(self.problems(**{vp.S + 'p[1]': [8000.0] * 101})))

    def test_reactive_power_in_a_resistor_is_reported(self):
        self.assertIn('reactive', ' '.join(self.problems(**{vp.S + 'p[2]': [100.0] * 101})))

    def test_pu_that_disagrees_with_si_is_reported(self):
        self.assertIn('P_pu', ' '.join(self.problems(**{'meter_pu.p[1]': [0.9] * 101})))
        self.assertIn('I_pu', ' '.join(self.problems(**{'meter_pu.i_norm': [0.9] * 101})))

    def test_a_wrong_frequency_is_reported(self):
        d = ps_data()
        slow = [vp.V * math.cos(2 * math.pi * 60 * x) for x in d['time']]
        self.assertIn('50.0 Hz', ' '.join(self.problems(**{vp.S + 'v[1]': slow, vp.S + 'i[1]': [a / vp.R for a in slow]})))

    def test_a_current_that_is_not_ohmic_is_reported(self):
        self.assertIn('proportional', ' '.join(self.problems(**{vp.S + 'i[1]': [0.0] * 101})))


class CiJob(unittest.TestCase):
    def setUp(self):
        text = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8').split('\njobs:\n', 1)[1]
        self.body = re.search(r'(?m)^  ibpsa-aixlib:\n(.*?)(?=^  [a-z][a-z-]*:\n|\Z)', text, re.S).group(1)

    def test_commits_are_pinned_verified_and_cached(self):
        for name, key, repo in (('CHEMICAL', 'chemical', 'modelica-3rdparty/Chemical'), ('POWERSYSTEMS', 'powersystems', 'modelica-3rdparty/PowerSystems')):
            self.assertRegex(self.body, rf'(?m)^      {name}_COMMIT: [0-9a-f]{{40}}$')
            self.assertIn(f'key: {key}-${{{{ env.{name}_COMMIT }}}}', self.body)
            self.assertIn(f'rev-parse HEAD)" = "${name}_COMMIT"', self.body)
            self.assertIn(f'github.com/{repo}.git', self.body)

    def test_both_examples_and_both_verifiers_run(self):
        for needle in ('verify-chemical.mos', 'verify_chemical.py', 'verify-powersystems.mos', 'verify_powersystems.py'):
            self.assertIn(needle, self.body)
        self.assertLess(self.body.index('commit を確かめる'), self.body.index('verify-chemical.mos'))

    def test_the_mos_files_read_the_environment_the_job_sets(self):
        for mos, var in (('verify-chemical.mos', 'CHEMICAL_ROOT'), ('verify-powersystems.mos', 'POWERSYSTEMS_ROOT')):
            self.assertIn(f'getEnvironmentVar("{var}")', (ROOT / 'src/Modelica/external' / mos).read_text(encoding='utf-8'))
            self.assertIn(f'export {var}=', self.body)


if __name__ == '__main__':
    unittest.main()
