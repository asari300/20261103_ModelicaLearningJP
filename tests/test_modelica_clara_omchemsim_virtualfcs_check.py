"""src/Modelica/external/verify_clara.py・verify_omchemsim.py・verify_virtualfcs.py の判定と、ci.yml の ibpsa-aixlib ジョブへ足した step の形（S117）。

OpenModelica も ClaRa も TILMedia も OMChemSim も VirtualFCS も使わず、つじつまの合う合成のデータで確かめる（実際の結果の確認は CI のジョブ）。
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


vc, vo, vv = load('verify_clara'), load('verify_omchemsim'), load('verify_virtualfcs')
LOG = 'Check of X completed successfully.\nClass X has 57 equation(s) and 57 variable(s).\nLOG_SUCCESS | The simulation finished successfully.'


class ClaraCheck(unittest.TestCase):
    # 実際の試し運転（2026-12-10）の h。IF97 の値は verify-clara.mos が書いたもの
    H = {'LS': 3338484.5, 'RH': 3572786.8, 'HP_out': 2933792.4, 'LP_out': 2151251.0, 'pump_in': 121388.4, 'pump_out': 155443.5}
    REF = {'h_LS': 3338565.4, 'h_RH': 3572693.8, 'h_HP_out_isentropic': 2933820.0, 'h_LP_out_isentropic': 2151189.8,
           'h_sat_liquid_4kPa': 121403.6, 'h_pump_out_isentropic': 155186.6, 'T_sat_4kPa': 302.11}

    def data(self, h=None, **override):
        h = dict(self.H, **(h or {}))
        v = {'LS_h': h['LS'], 'LS_p': 25.02e6, 'HP_out_h': h['HP_out'], 'HP_out_p': 5.6e6, 'RH_h': h['RH'], 'RH_p': 5.1e6,
             'LP_out_h': h['LP_out'], 'LP_out_p': 4000.0, 'pump_in_h': h['pump_in'], 'pump_in_p': 4000.0,
             'pump_out_h': h['pump_out'], 'pump_out_p': 33.92e6,
             'm_boiler': 417.0, 'm_turb': 417.0, 'm_cond': 417.0, 'm_pump': 417.0}
        d = {k: [x] * 3 for k, x in v.items()}
        d.update({'time': [0.0, 1.0, 2.0], 'ref': dict(self.REF)})
        d.update(override)
        return d

    def problems(self, log=LOG, **kw):
        return vc.check(log, self.data(**kw))[0]

    def test_consistent_run_passes(self):
        problems, info = vc.check(LOG, self.data())
        self.assertEqual(problems, [])
        self.assertAlmostEqual(info['eta_model'], 0.4689, places=3)
        self.assertAlmostEqual(info['net_power_MW'], 747.3, places=0)

    def test_a_failed_check_model_or_simulation_is_reported(self):
        self.assertIn('checkModel', ' '.join(self.problems(log='Error: x')))
        self.assertIn('checkModel', ' '.join(self.problems(log=LOG.replace('57 variable', '56 variable'))))
        self.assertIn('did not finish', ' '.join(self.problems(log=LOG.replace('The simulation finished successfully', 'x'))))

    def test_a_state_that_differs_from_if97_is_reported(self):
        self.assertIn('h_LS', ' '.join(self.problems(h={'LS': self.H['LS'] * 1.002})))
        self.assertIn('h_pump_out', ' '.join(self.problems(h={'pump_out': self.H['pump_out'] * 1.01})))

    def test_a_non_isentropic_turbine_is_reported(self):
        self.assertIn('h_LP_out', ' '.join(self.problems(h={'LP_out': self.H['LP_out'] + 100000})))

    def test_changed_pressure_or_mass_flow_is_reported(self):
        self.assertIn('pressure HP_out_p', ' '.join(self.problems(HP_out_p=[5.5e6] * 3)))
        self.assertIn('mass flow m_cond', ' '.join(self.problems(m_cond=[416.0] * 3)))

    def test_a_cycle_that_changes_with_time_is_reported(self):
        self.assertIn('changes with time', ' '.join(self.problems(LS_h=[self.H['LS'], self.H['LS'], self.H['LS'] + 1.0])))

    def test_efficiency_above_the_carnot_bound_is_reported(self):
        # 復水器の放熱を 0 にしたような取り違え（LP の出口が復水器の出口と同じ h）。IF97 の参照も同じ値にして、効率の比較だけを通す
        h = {'LP_out': self.H['pump_in']}
        ref = dict(self.REF, h_LP_out_isentropic=self.H['pump_in'])
        self.assertIn('Carnot', ' '.join(vc.check(LOG, self.data(h=h, ref=ref))[0]))


def om_data(**override):
    """入口 z（0.33・0.33・0.34）、気相のモル分率 V、K から、気液平衡の式で組んだ出口。水の K は IF97 の飽和圧力から。"""
    z, v, T, P = (0.33, 0.33, 0.34), 0.4344526, 353.88, 101325.0
    k = (1.825272, 1.083854, vo.psat_water(T) / P)
    x = tuple(z[c] / (1 + v * (k[c] - 1)) for c in range(3))
    y = tuple(k[c] * x[c] for c in range(3))
    xs = {1: z, 2: x, 3: y}
    d = {'time': [0.0, 1.0], 'B1.Q': 2e6, 'S1.P': 202650.0, 'S2.P': P, 'S1.T': 320.0, 'S2.T': T,
         'S1.Pbubl': 27826.0, 'S2.Pbubl': 113884.0, 'S2.Pdew': 85118.0, 'S1.xvap': 0.0, 'S2.xvap': v,
         'S1.F_p[1]': 100.0, 'S2.F_p[1]': 100.0, 'S2.F_p[2]': 100 * (1 - v), 'S2.F_p[3]': 100 * v,
         'S1.Fm_p[1]': 3190.14, 'S2.Fm_p[1]': 3190.14, 'S1.H_p[1]': -39226.0, 'S2.H_p[1]': -19226.0,
         'S2.H_p[2]': -36000.0, 'S2.H_p[3]': (-19226.0 - (1 - v) * -36000.0) / v}
    for c in range(3):
        d[f'S1.F_pc[1,{c + 1}]'] = 100 * z[c]
        d[f'S2.F_pc[1,{c + 1}]'] = 100 * z[c]
        d[f'S2.F_pc[2,{c + 1}]'] = 100 * (1 - v) * x[c]
        d[f'S2.F_pc[3,{c + 1}]'] = 100 * v * y[c]
        d[f'S2.K_c[{c + 1}]'] = k[c]
        for p in (1, 2, 3):
            d[f'S2.x_pc[{p},{c + 1}]'] = xs[p][c]
    d = {name: ([a, a] if not isinstance(a, list) else a) for name, a in d.items()}
    d.update(override)
    return d


class OmchemsimCheck(unittest.TestCase):
    data = staticmethod(om_data)

    def problems(self, log=LOG, **kw):
        return vo.check(log, self.data(**kw))[0]

    def test_psat_water_reproduces_the_if97_check_values(self):
        for T, mpa in ((300.0, 0.353658941e-2), (500.0, 0.263889776e1), (600.0, 0.123443146e2)):
            self.assertAlmostEqual(vo.psat_water(T) / 1e6, mpa, places=6)    # IF97 の表は 9 桁
        self.assertAlmostEqual(vo.psat_water(373.124) / 1e3, 101.325, delta=0.01)   # 大気圧での沸点 99.974 C

    def test_consistent_run_passes(self):
        self.assertEqual(self.problems(), [])

    def test_a_failed_run_is_reported(self):
        self.assertIn('checkModel', ' '.join(self.problems(log='Error: x')))
        self.assertIn('did not finish', ' '.join(self.problems(log=LOG.replace('The simulation finished successfully', 'x'))))

    def test_a_lost_mole_is_reported(self):
        self.assertIn('molar flow', ' '.join(self.problems(**{'S2.F_p[1]': [99.0, 99.0]})))
        self.assertIn('liquid + vapour', ' '.join(self.problems(**{'S2.F_p[3]': [40.0, 40.0]})))

    def test_wrong_mass_flow_or_energy_balance_is_reported(self):
        self.assertIn('mass flow', ' '.join(self.problems(**{'S2.Fm_p[1]': [3000.0, 3000.0]})))
        self.assertIn('F (H_out - H_in)', ' '.join(self.problems(**{'S2.H_p[1]': [-19000.0, -19000.0]})))

    def test_a_wrong_phase_state_is_reported(self):
        self.assertIn('two-phase', ' '.join(self.problems(**{'S2.Pdew': [120000.0, 120000.0]})))
        self.assertIn('subcooled', ' '.join(self.problems(**{'S1.Pbubl': [300000.0, 300000.0]})))

    def test_a_wrong_saturation_pressure_of_water_is_reported(self):
        d = self.data()
        d['S2.K_c[3]'] = [d['S2.K_c[3]'][0] * 1.05] * 2
        self.assertIn('IF97', ' '.join(vo.check(LOG, d)[0]))

    def test_a_flowsheet_that_changes_with_time_is_reported(self):
        self.assertIn('changes with time', ' '.join(self.problems(**{'S2.T': [353.88, 354.0]})))


def cell_data(**override):
    n = 721
    t = [10.0 * i for i in range(n)]
    cur = [2.599 if x <= 3600 else -2.6055 for x in t]      # 台形則の区間数（充電 360、放電 359）に合わせ、実際の試し運転のように 7200 s で SOC が 4e-4 だけ残る
    soc = [vv.SOC0 + vv.cumtrapz(t, cur)[k] / vv.CAP_C for k in range(n)]
    temp = [vv.T_AMB - 5.0 + 10.0 * (1 - math.exp(-x / 1500.0)) for x in t]
    q_conv = [vv.GC * (T - vv.T_AMB) for T in temp]
    q_rad = [vv.GR * vv.SIGMA * (T ** 4 - vv.T_AMB ** 4) for T in temp]
    # 発熱を、熱容量の変化と対流・放射の損失の和に合わせる: Q_gen = m cp dT/dt + Q_conv + Q_rad
    q_gen = [vv.M_CP * (temp[min(k + 1, n - 1)] - temp[max(k - 1, 0)]) / (t[min(k + 1, n - 1)] - t[max(k - 1, 0)]) + q_conv[k] + q_rad[k] for k in range(n)]
    L = vv.L
    d = {'time': t, L + 'pin_p.i': cur, L + 'pin_p.v': [3.3] * n, L + 'chargeCounter.SOC': soc, 'BMS.chargeCounter.SOC': list(soc),
         L + 'heatCapacitor.T': temp, L + 'heatSource.Q_flow': q_gen, 'convection.Q_flow': q_conv, 'bodyRadiation.Q_flow': q_rad}
    d.update(override)
    return d


class VirtualfcsCheck(unittest.TestCase):
    def problems(self, log=LOG, **kw):
        return vv.check(log, cell_data(**kw))[0]

    def test_consistent_run_passes(self):
        problems, info = vv.check(LOG, cell_data())
        self.assertEqual(problems, [])
        self.assertAlmostEqual(info['soc_max'], 1.0, places=3)

    def test_a_failed_run_is_reported(self):
        self.assertIn('checkModel', ' '.join(self.problems(log='Error: x')))
        self.assertIn('did not finish', ' '.join(self.problems(log=LOG.replace('The simulation finished successfully', 'x'))))

    def test_soc_that_ignores_the_current_is_reported(self):
        n = 721
        wrong = [min(1.0, 0.9 * k / 360) for k in range(n)]
        self.assertIn('integrated current', ' '.join(self.problems(**{vv.L + 'chargeCounter.SOC': wrong, 'BMS.chargeCounter.SOC': list(wrong)})))

    def test_a_cell_and_bms_that_disagree_are_reported(self):
        d = cell_data()
        bms = [s + 1e-3 for s in d['BMS.chargeCounter.SOC']]
        self.assertIn('differ', ' '.join(vv.check(LOG, cell_data(**{'BMS.chargeCounter.SOC': bms}))[0]))

    def test_a_broken_thermal_balance_is_reported(self):
        d = cell_data()
        self.assertIn('thermal balance', ' '.join(self.problems(**{vv.L + 'heatSource.Q_flow': [q * 1.2 for q in d[vv.L + 'heatSource.Q_flow']]})))

    def test_a_wrong_convection_law_is_reported(self):
        d = cell_data()
        self.assertIn('convection', ' '.join(self.problems(**{'convection.Q_flow': [q * 1.01 for q in d['convection.Q_flow']]})))

    def test_a_stopped_simulation_is_reported(self):
        short = {k: v[:300] for k, v in cell_data().items()}
        self.assertIn('stopped at', ' '.join(vv.check(LOG, short)[0]))


class CiJob(unittest.TestCase):
    LIBS = (('CLARA', 'clara', 'ClaRaLibrary/ClaRa'), ('TILMEDIA', 'tilmedia', 'TLK-Thermo/TILMediaClaRa'),
            ('OMCHEMSIM', 'omchemsim', 'FOSSEE/OMChemSim'), ('VIRTUALFCS', 'virtualfcs', 'Virtual-FCS/VirtualFCS'))

    def setUp(self):
        text = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8').split('\njobs:\n', 1)[1]
        self.body = re.search(r'(?m)^  ibpsa-aixlib:\n(.*?)(?=^  [a-z][a-z-]*:\n|\Z)', text, re.S).group(1)

    def test_commits_are_pinned_verified_and_cached(self):
        for name, key, repo in self.LIBS:
            self.assertRegex(self.body, rf'(?m)^      {name}_COMMIT: [0-9a-f]{{40}}$')
            self.assertIn(f'key: {key}-${{{{ env.{name}_COMMIT }}}}', self.body)
            self.assertIn(f'rev-parse HEAD)" = "${name}_COMMIT"', self.body)
            self.assertIn(f'github.com/{repo}.git', self.body)

    def test_the_fetch_comes_before_the_verification_and_the_runs(self):
        verify = self.body.index('commit を確かめる')
        for needle in ('ClaRa を commit', 'TILMedia ClaRa を commit', 'OMChemSim を commit', 'VirtualFCS を commit'):
            self.assertLess(self.body.index(needle), verify)
        for needle in ('verify-clara.mos', 'verify-omchemsim.mos', 'verify-virtualfcs.mos'):
            self.assertLess(verify, self.body.index(needle))

    def test_the_three_examples_and_verifiers_run(self):
        for needle in ('verify-clara.mos', 'verify_clara.py', 'verify-omchemsim.mos', 'verify_omchemsim.py', 'verify-virtualfcs.mos', 'verify_virtualfcs.py'):
            self.assertIn(needle, self.body)

    def test_the_mos_files_read_the_environment_the_job_sets(self):
        for mos, vars_ in (('verify-clara.mos', ('CLARA_ROOT', 'TILMEDIA_ROOT')), ('verify-omchemsim.mos', ('OMCHEMSIM_ROOT',)), ('verify-virtualfcs.mos', ('VIRTUALFCS_ROOT',))):
            text = (ROOT / 'src/Modelica/external' / mos).read_text(encoding='utf-8')
            for var in vars_:
                self.assertIn(f'getEnvironmentVar("{var}")', text)
                self.assertIn(f'{var}="$RUNNER_TEMP/', self.body)

    def test_clara_is_cloned_into_a_directory_named_clara(self):
        # ClaRa の package.mo は within ; package ClaRa で、ディレクトリ名が ClaRa でないと omc が読み込みに失敗する（S117 の試し運転）
        self.assertIn('modelica-clara/ClaRa', self.body)
        self.assertIn('/ClaRa/package.mo', (ROOT / 'src/Modelica/external/verify-clara.mos').read_text(encoding='utf-8'))

    def test_the_job_stays_within_its_time_limit_and_does_not_fetch_the_unused_libraries(self):
        self.assertRegex(self.body, r'(?m)^    timeout-minutes: 20$')
        for lib in ('SMArtInt', 'Modelica_DeviceDrivers'):
            self.assertNotIn(f'github.com/xrg-simulation/{lib}', self.body)
            self.assertNotIn(f'modelica-{lib.lower()}', self.body)


if __name__ == '__main__':
    unittest.main()
