"""熱流体・設備の掘り下げ資料の湿り空気（S216、L1-1・L1-2・L2-1・L3-1）。標準ライブラリだけ、omc・FMPy・通信を呼ばない。

コード: src/Python/hvac/psychro.py。ここでは実験そのものの性質（定義の往復、保存則、既知の値）と、4 ページが図の生成コード fig_hvac_psychro.py の出力と
同じ数字を含むこと、omc の記録（data/hvac-psychro-omc/、手元の omc 1.28.0-dev.beta.2 の実行結果。CI の 1.27.2 では未実行）の読み方を見る。
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/hvac', 'src/Python/figures', 'scripts'):
    sys.path.insert(0, str(ROOT / sub))

import build_figures as bf  # noqa: E402
import fig_hvac_psychro as fig  # noqa: E402
import psychro as P  # noqa: E402

T0 = P.T0


class Definitions(unittest.TestCase):
    def test_saturation_pressure_reference_values(self):
        self.assertAlmostEqual(P.p_ws(273.16), 611.657, delta=0.01)          # 三重点（MSL の sublimationPressureIce の定数と一致）
        self.assertAlmostEqual(P.p_ws(373.15), 101417.99, delta=0.1)         # 100 degC。大気圧 101325 Pa より 92.7 Pa 高い
        self.assertGreater(P.p_liquid(263.15), P.p_ice(263.15))               # -10 degC: 過冷却水の飽和圧は氷より高い

    def test_ratio_of_molar_masses_is_the_one_of_msl(self):
        self.assertAlmostEqual(P.K_MW, 0.621964713077499, places=14)

    def test_round_trips(self):
        for t, phi in ((10, .8), (26, .5), (35, .5), (40, .9)):
            T, x = fig.state(t, phi)
            self.assertAlmostEqual(P.phi_from_x(T, x), phi, places=12)
            self.assertAlmostEqual(P.x_from_X(P.X_from_x(x)), x, places=15)
            self.assertAlmostEqual(P.temperature_from_h(P.enthalpy(T, x), x), T, places=9)

    def test_dew_point_is_where_the_relative_humidity_reaches_one(self):
        T, x = fig.state(26, .5)
        td = P.t_dew(x)
        self.assertAlmostEqual(P.phi_from_x(td, x), 1.0, places=9)
        self.assertAlmostEqual(td - T0, 14.78, delta=0.005)
        self.assertLess(P.phi_from_x(td - 0.5, x), 2.0)
        self.assertGreater(P.phi_from_x(td - 0.5, x), 1.0)

    def test_wet_bulb_lies_between_dew_point_and_dry_bulb_and_both_solvers_agree(self):
        for t, phi in ((10, .8), (26, .5), (35, .3), (5, .9)):
            T, x = fig.state(t, phi)
            wb, n_b = P.t_wet_bulb(T, x)
            wb2, n_s = P.t_wet_bulb(T, x, method='secant')
            self.assertGreater(wb, P.t_dew(x))
            self.assertLess(wb, T)
            self.assertAlmostEqual(wb, wb2, places=6)
            self.assertLess(n_s, n_b)
        T, x = fig.state(26, 1.0)
        self.assertAlmostEqual(P.t_wet_bulb(T, x)[0], T, places=6)           # 飽和なら 3 つの温度が一致する

    def test_density_of_dry_air_and_the_effect_of_vapour(self):
        T = 293.15
        self.assertAlmostEqual(P.density_moist(T, 0.0), P.P_ATM / (P.R_A * T), places=12)
        self.assertLess(P.density_moist(T, 0.01), P.density_moist(T, 0.0))   # 水蒸気は乾き空気より軽い

    def test_altitude_pressure(self):
        self.assertAlmostEqual(P.pressure_at_altitude(0), 101325.0, places=6)
        self.assertAlmostEqual(P.pressure_at_altitude(1000), 89874.75, delta=0.01)
        T, x0 = fig.state(26, .5)
        self.assertAlmostEqual(P.x_from_phi(T, .5, P.pressure_at_altitude(1000)) / x0 - 1, 0.1298, delta=0.0002)


class Processes(unittest.TestCase):
    def test_coil_heats_add_up_to_the_enthalpy_drop(self):
        T1, x1 = fig.state(32, .6)
        for adp in (10, 14, 18, 22, 24):
            r = P.cool_dehumidify(T1, x1, adp + T0, 0.9)
            drop = P.enthalpy(T1, x1) - P.enthalpy(r['T2'], r['x2'])
            self.assertAlmostEqual(r['q_s'] + r['q_l'], drop, places=6)
            self.assertLessEqual(r['phi2'], 1.0)
        dry = P.cool_dehumidify(T1, x1, 24 + T0, 0.9)                         # ADP が入口の露点 23.26 degC より高い: 除湿しない
        self.assertEqual(dry['w'], 0.0)
        self.assertEqual(dry['shr'], 1.0)
        wet = P.cool_dehumidify(T1, x1, 10 + T0, 0.9)
        self.assertLess(wet['shr'], 0.5)
        self.assertLess(wet['q_cond'] / (wet['q_s'] + wet['q_l']), 0.012)     # 凝縮水の持ち去るエンタルピーは 1.1 %

    def test_mixing_conserves_water_and_enthalpy_and_flags_fog(self):
        xo = P.x_from_phi(-20 + T0, .9)
        xr = P.x_from_phi(22 + T0, .5)
        T, x, fog = P.mix(0.5, -20 + T0, xo, 0.5, 22 + T0, xr)
        self.assertAlmostEqual(x, 0.5 * (xo + xr), places=15)
        self.assertAlmostEqual(P.enthalpy(T, x), 0.5 * (P.enthalpy(-20 + T0, xo) + P.enthalpy(22 + T0, xr)), places=6)
        self.assertGreater(fog, 0.0)
        self.assertEqual(P.mix(0.5, 0 + T0, P.x_from_phi(T0, .9), 0.5, 22 + T0, xr)[2], 0.0)

    def test_adiabatic_humidifier_cools_and_steam_does_not(self):
        T1, x1 = fig.state(22, .2)
        Ta, xa = P.humidify_adiabatic(T1, x1, 0.8)
        Ts, xs = P.humidify_steam(T1, x1, xa - x1)
        self.assertLess(Ta, T1 - 9.0)
        self.assertGreater(Ts, T1)
        self.assertLess(Ts - T1, 1.0)
        self.assertAlmostEqual(xa, xs, places=15)

    def test_room_with_latent_load(self):
        r = P.room_loads()
        self.assertAlmostEqual(r['q_env'], 3000.0, places=9)                  # (32 - 26)/2 K/kW
        self.assertAlmostEqual(r['sensible'] + r['latent'], r['total'], places=9)
        self.assertAlmostEqual(r['latent'] / r['sensible'], 0.246, delta=0.001)
        self.assertGreater(r['phi_unremoved'], 0.85)
        self.assertLess(P.room_loads(phi_out=0.3)['latent'], 0.0)             # 外気が室内より乾いていれば、換気の潜熱は負になる
        self.assertGreater(P.room_loads(phi_out=0.8)['phi_unremoved'], 1.0)   # 1 を超える = この式の範囲の外（飽和・結露）


class Formulas(unittest.TestCase):
    def test_every_formula_is_close_to_the_reference_in_its_range(self):
        for name, f in P.APPROX.items():
            lo, hi = P.APPROX_RANGE_C[name]
            lo = max(lo, 0.0)
            self.assertLess(P.max_rel_error(f, lo, min(hi, 100.0))[0], 0.05, name)

    def test_the_ranking_of_the_formulas_depends_on_the_range(self):
        short = P.max_rel_error(P.APPROX['Bolton'], 0, 40)[0], P.max_rel_error(P.APPROX['Sonntag'], 0, 40)[0]
        wide = P.max_rel_error(P.APPROX['Bolton'], 0, 60)[0], P.max_rel_error(P.APPROX['Sonntag'], 0, 60)[0]
        self.assertLess(short[0], short[1])
        self.assertGreater(wide[0], wide[1])

    def test_buck_is_the_closest_over_0_to_100(self):
        errs = {n: P.max_rel_error(f, 0, 100)[0] for n, f in P.APPROX.items()}
        self.assertEqual(min(errs, key=errs.get), 'Buck')
        self.assertLess(errs['Buck'], 0.0012)
        self.assertAlmostEqual(P.rel_error(P.APPROX['Antoine'], 0), -0.0498, delta=0.0001)

    def test_below_zero_the_water_formulas_follow_liquid_not_ice(self):
        sg = P.APPROX['Sonntag']
        for t in (-20, -10, -5):
            self.assertLess(abs(P.rel_error(sg, t, ref=P.p_liquid)), 0.004)
            self.assertGreater(abs(P.rel_error(sg, t)), 0.05)

    def test_dew_point_error_of_a_formula(self):
        self.assertLess(abs(P.dew_error_k(P.APPROX['Buck'], 26.0)), 0.01)
        self.assertGreater(P.dew_error_k(P.APPROX['Antoine'], 5.0), 0.4)


class Pages(unittest.TestCase):
    """4 ページは、図の生成コードの出力と同じ数字（表の行と文中の数字）を含む。書いたページだけ見る。"""

    @classmethod
    def setUpClass(cls):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            cls.values = fig.build(Path(tmp))
        cls.claims = fig.page_claims(cls.values)

    def test_each_written_page_holds_its_numbers(self):
        for key, rel in fig.PAGES.items():
            path = ROOT / rel
            if not path.is_file():
                continue
            text = path.read_text(encoding='utf-8')
            for claim in self.claims[key]:
                self.assertTrue(bf.contains_token(text, claim), f'{rel}: {claim!r}')

    def test_the_figure_contract_is_met(self):
        self.assertEqual(bf.contract_errors(fig), [])

    def test_l3_1_names_the_versions_and_the_run_class(self):
        path = ROOT / fig.PAGES['l3-1']
        if not path.is_file():
            self.skipTest('L3-1 is not written yet')
        text = path.read_text(encoding='utf-8')
        for word in ('1.28.0-dev.beta.2', '1.27.2', '4.1.0', '未実行'):
            self.assertIn(word, text)


class OmcRecord(unittest.TestCase):
    """data/hvac-psychro-omc/ は手元の omc の実行結果（読むだけ）。Python と合わない量が h だけで、差が 2 つの部分の和であることを見る。"""

    def test_provenance(self):
        prov = json.loads((ROOT / 'data/hvac-psychro-omc/provenance.json').read_text(encoding='utf-8'))
        self.assertTrue(prov['omc'].startswith('v1.28.0-dev'))
        self.assertEqual(prov['msl'], '4.1.0')
        self.assertIn('not CI', prov['note'])

    def test_every_quantity_but_enthalpy_agrees_and_enthalpy_splits_into_two_parts(self):
        comp, attrib, extra = fig.omc_comparison()                            # 許容を超えると AssertionError
        worst = extra['worst']
        self.assertLess(worst['psat'][1], 1e-9)
        self.assertLess(worst['T_dew'][0], 1e-6)
        self.assertGreater(worst['h_dry'][0], 50.0)                           # 50 J/kg 以上ずれる
        self.assertLess(worst['h_dry'][1], 6e-4)                              # が、相対では 0.06 % 未満
        for a in attrib:
            self.assertAlmostEqual(a[3], a[4] + a[5], delta=1e-3)
        self.assertEqual(extra['n_sweep'], 61)

    def test_mass_fraction_is_not_the_humidity_ratio(self):
        w = fig.read_omc('WrongX')[0]
        self.assertAlmostEqual(w['phi_right'], 0.5, delta=1e-5)
        self.assertAlmostEqual(w['phi_wrong'], 0.5052, delta=1e-4)
        b = fig.read_omc('BasePoint')[0]
        self.assertAlmostEqual(b['m.x_water'], P.x_from_phi(299.15, .5), places=9)
        self.assertAlmostEqual(b['m.x_water'], b['m.Xi[1]'] / (1 - b['m.Xi[1]']), places=12)   # x_water は X/(1-X)

    def test_csv_have_the_expected_columns(self):
        with (ROOT / 'data/hvac-psychro-omc/SweepT.csv').open(newline='') as f:
            header = next(csv.reader(f))
        for name in ('T', 'psat', 'x_dry', 'h_dry', 'T_dew', 'rho', 'st.X[1]'):
            self.assertIn(name, header)


if __name__ == '__main__':
    unittest.main()
