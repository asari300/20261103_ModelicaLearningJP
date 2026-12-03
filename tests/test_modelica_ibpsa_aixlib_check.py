"""src/Modelica/external/verify_ibpsa.py・verify_aixlib.py の判定と、ci.yml の ibpsa-aixlib ジョブの形（S107）。

OpenModelica も IBPSA も AixLib も使わず、つじつまの合う合成のデータで確かめる（実際の結果の確認は CI のジョブ）。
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


vi, va = load('verify_ibpsa'), load('verify_aixlib')
LOG_IBPSA = 'Check of IBPSA.X completed successfully.\nClass IBPSA.X has 343 equation(s) and 343 variable(s).'
LOG_AIXLIB = 'Check of AixLib.X completed successfully.\nClass AixLib.X has 816 equation(s) and 816 variable(s).'


def ibpsa_data(**override):
    t = [float(i) for i in range(1001)]
    tau = vi.RHO * math.pi * vi.DH ** 2 / 4 * vi.LENGTH / vi.M_FLOW
    arrive = vi.T_STEP + tau

    def out(lag):
        return [vi.T_LO + 19.9 * min(1.0, max(0.0, (x - (arrive - 0.5) - lag) / 1.0)) + 0.0 for x in t]

    t_in = [vi.T_LO if x < vi.T_STEP else vi.T_HI for x in t]
    t_out = out(0.0)
    mixed = [vi.T_LO + 19.9 * min(1.0, max(0.0, (x - arrive) / 60.0)) for x in t]
    carried = vi.M_FLOW * vi.CP * (t_in[-1] - mixed[-1])
    data = {'time': t, 'senTemIn.T': t_in, 'senTemInNoMix.T': list(t_in), 'senTemOutNoMix.T': t_out, 'senTemOut.T': mixed,
            'pip.QEnv_flow': [-carried] * len(t)}
    data.update(override)
    return data


def aixlib_data(**override):
    """発熱がそのまま外壁と窓から出ていく、蓄熱の変化が 0 の 1 年（900 s 間隔）。"""
    n = 365 * 96 + 1
    t = [900.0 * i for i in range(n)]
    span = t[-1] - t[0]
    tout = [288.15 + 12 * math.sin(2 * math.pi * x / span) for x in t]
    zero = [0.0] * n
    gains = (va.GAINS_RAD + va.GAINS_CONV) / span
    z = {'time': t, 'weaBus.TDryBul': tout, va.P + 'TAir': [x + 5 for x in tout],
         va.P + 'intGainsRad.Q_flow': [va.GAINS_RAD / span] * n, va.P + 'intGainsConv.Q_flow': [va.GAINS_CONV / span] * n,
         va.P + 'extWall.Q_flow': [-gains / 2] * n, va.P + 'window.Q_flow': [-gains / 2] * n,
         va.P + 'convHeatSol.Q_flow': zero, va.P + 'radHeatSol[1].Q_flow': zero, va.P + 'radHeatSol[2].Q_flow': zero,
         va.P + 'extWallRC.thermCapExt[1].port.Q_flow': zero, va.P + 'volAir.heatPort.Q_flow': zero,
         va.P + 'extWallRC.thermCapExt[1].T': [293.15] * n, va.P + 'volAir.U': [1.0e5] * n}
    z.update(override)
    return z


class IbpsaCheck(unittest.TestCase):
    def problems(self, log=LOG_IBPSA, **override):
        return vi.check(log, ibpsa_data(**override))[0]

    def test_consistent_run_passes(self):
        self.assertEqual(self.problems(), [])

    def test_a_failed_check_model_is_reported(self):
        self.assertIn('checkModel', ' '.join(self.problems(log='Error: x')))
        self.assertIn('checkModel', ' '.join(self.problems(log=LOG_IBPSA.replace('343 variable', '342 variable'))))

    def test_a_wrong_delay_is_reported(self):
        d = ibpsa_data()
        late = [vi.T_LO] * 400 + [vi.T_HI] * 601
        self.assertIn('plug-flow front', ' '.join(vi.check(LOG_IBPSA, {**d, 'senTemOutNoMix.T': late})[0]))

    def test_water_hotter_than_the_inlet_is_reported(self):
        hot = [vi.T_HI + 5.0] * 1001
        self.assertIn('outside the range', ' '.join(self.problems(**{'senTemOut.T': hot})))

    def test_a_mixed_pipe_that_does_not_lag_is_reported(self):
        d = ibpsa_data()
        self.assertIn('does not lag', ' '.join(vi.check(LOG_IBPSA, {**d, 'senTemOut.T': d['senTemOutNoMix.T']})[0]))

    def test_an_outlet_that_cools_after_the_step_is_reported(self):
        d = ibpsa_data()
        wavy = list(d['senTemOut.T'])
        wavy[700] -= 1.0
        self.assertIn('decreases', ' '.join(vi.check(LOG_IBPSA, {**d, 'senTemOut.T': wavy})[0]))

    def test_an_energy_balance_that_does_not_close_is_reported(self):
        self.assertIn('energy balance', ' '.join(self.problems(**{'pip.QEnv_flow': [-1.0] * 1001})))


class AixlibCheck(unittest.TestCase):
    def test_the_expected_gains_follow_from_the_table(self):
        self.assertAlmostEqual(va.GAINS_RAD, 1.0512e9)
        self.assertAlmostEqual(va.GAINS_CONV, 3.6792e9)

    def problems(self, log=LOG_AIXLIB, **override):
        return va.check(log, aixlib_data(**override))[0]

    def test_consistent_run_passes(self):
        self.assertEqual(self.problems(), [])

    def test_a_failed_check_model_is_reported(self):
        self.assertIn('checkModel', ' '.join(self.problems(log='Error: x')))

    def test_gains_that_do_not_match_the_table_are_reported(self):
        n = len(aixlib_data()['time'])
        self.assertIn('internal gains', ' '.join(self.problems(**{va.P + 'intGainsRad.Q_flow': [0.0] * n})))

    def test_a_wall_that_stores_heat_nobody_sent_is_reported(self):
        n = len(aixlib_data()['time'])
        self.assertIn('wall_energy_J', ' '.join(self.problems(**{va.P + 'extWallRC.thermCapExt[1].T': [293.15] * (n - 1) + [300.0]})))

    def test_a_zone_colder_than_outdoors_is_reported(self):
        d = aixlib_data()
        cold = [x - 5 for x in d['weaBus.TDryBul']]
        self.assertIn('not above outdoor', ' '.join(self.problems(**{va.P + 'TAir': cold})))

    def test_a_weather_file_that_did_not_load_is_reported(self):
        n = len(aixlib_data()['time'])
        self.assertIn('plausible', ' '.join(self.problems(**{'weaBus.TDryBul': [288.15] * n})))

    def test_the_integral_is_the_trapezoid_rule(self):
        self.assertEqual(va.integral([0.0, 1.0, 3.0], [0.0, 2.0, 2.0]), 1.0 + 4.0)


class CiJob(unittest.TestCase):
    def setUp(self):
        text = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8').split('\njobs:\n', 1)[1]
        self.body = re.search(r'(?m)^  ibpsa-aixlib:\n(.*?)(?=^  [a-z][a-z-]*:\n|\Z)', text, re.S).group(1)

    def test_commits_are_pinned_and_cache_keys_carry_them(self):
        for name in ('IBPSA_COMMIT', 'AIXLIB_COMMIT'):
            self.assertRegex(self.body, rf'(?m)^      {name}: [0-9a-f]{{40}}$')
        self.assertIn('key: ibpsa-${{ env.IBPSA_COMMIT }}', self.body)
        self.assertIn('key: aixlib-${{ env.AIXLIB_COMMIT }}', self.body)

    def test_commits_are_verified_after_the_fetch(self):
        self.assertLess(self.body.index('IBPSA を commit で取得する'), self.body.index('commit を確かめる'))
        self.assertIn('rev-parse HEAD)" = "$IBPSA_COMMIT"', self.body)
        self.assertIn('rev-parse HEAD)" = "$AIXLIB_COMMIT"', self.body)

    def test_both_examples_and_both_verifiers_run(self):
        for needle in ('verify-ibpsa.mos', 'verify_ibpsa.py', 'verify-aixlib.mos', 'verify_aixlib.py', 'omc=1.27.2-1'):
            self.assertIn(needle, self.body)


if __name__ == '__main__':
    unittest.main()
