"""hvac 掘り下げ資料の最初の 9 ページの本文の独立の監査（S219、記号 h1）。

標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。
監査で再現した誤りを再計算で固定し、直したページの文が再計算の値と合うことを見る。
足した記録は data/hvac-bodies-audit-2026-12/（`python3 tests/test_hvac_bodies_h1.py --write` で作り直す）。
MSL の係数は手元の Modelica 4.1.0+maint.om の Media/IdealGases/Common/SingleGasesData.mo（Air・H2O の低温側の組）と
Media/Air/MoistAir.mo の h_off からの転記。
"""
import csv
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import hx as H          # noqa: E402
import psychro as P     # noqa: E402
import pumpfan as F     # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
REC = ROOT / 'data/hvac-bodies-audit-2026-12'
T0 = 273.15


def page(name):
    return (DEEP / name).read_text(encoding='utf-8')


# ---- 湿り空気 ---------------------------------------------------------------------------------------------------

def altitude_rows():
    """26 ℃・50 % の x。z の標準大気の圧力で正しい値と、海面の圧力で出した値。"""
    x0 = P.x_from_phi(26 + T0, 0.5)
    rows = []
    for z in (500, 1000, 1500, 2000):
        xz = P.x_from_phi(26 + T0, 0.5, P.pressure_at_altitude(z))
        rows.append((z, (xz / x0 - 1) * 100, (1 - x0 / xz) * 100))
    return rows


def sonntag_ice_rows():
    out = []
    for t in (-5, -10, -20, -30, -40, -45):
        s = P.APPROX['Sonntag'](t + T0)
        out.append((t, (s / P.p_ice(t + T0) - 1) * 100, (s / P.p_liquid(t + T0) - 1) * 100))
    return out


def coil_phi_rows():
    out = []
    for phi in (0.6, 0.8):
        x1 = P.x_from_phi(32 + T0, phi)
        for adp in (10, 14, 18):
            r = P.cool_dehumidify(32 + T0, x1, adp + T0, 0.9)
            out.append((phi, adp, r['phi2'] * 100))
    return out


def condensate_rows():
    x1 = P.x_from_phi(32 + T0, 0.6)
    r = P.cool_dehumidify(32 + T0, x1, 10 + T0, 0.9)
    air = (r['q_s'] + r['q_l']) / 1000
    at_t2 = r['q_cond'] / 1000
    at_adp = r['w'] * P.CP_W * 10 / 1000
    return air, at_t2, at_adp


def spray_water_rows():
    x1 = P.x_from_phi(22 + T0, 0.2)
    tw, _ = P.t_wet_bulb(22 + T0, x1)
    T2, x2 = P.humidify_adiabatic(22 + T0, x1, 0.8)
    out = []
    for tw_water in (tw - T0, 20.0):
        h2 = P.enthalpy(22 + T0, x1) + (x2 - x1) * P.CP_W * tw_water
        out.append((tw_water, P.temperature_from_h(h2, x2) - T0))
    return out


def dew_mechanism():
    f = P.APPROX['Antoine']
    td = P.t_dew(P.x_from_phi(26 + T0, 0.5))
    e26 = f(26 + T0) / P.p_ws(26 + T0) - 1
    ed = f(td) / P.p_ws(td) - 1
    dl = math.log(P.p_ws(td + 0.5)) - math.log(P.p_ws(td - 0.5))
    pred = (math.log(1 + e26) - math.log(1 + ed)) / dl
    actual = P.invert(f, 0.5 * f(26 + T0), 288.0) - td
    return e26 * 100, ed * 100, dl, pred, actual


# MSL: SingleGasNasa の 7 係数（低温側の組）。h = R_s (-a1/T + a2 ln T + a3 T + a4 T^2/2 + ... + b1)
AIR_LOW = ([10099.5016, -196.827561, 5.00915511, -0.00576101373, 1.06685993e-05, -7.94029797e-09, 2.18523191e-12], -176.796731)
H2O_LOW = ([-39479.6083, 575.573102, 0.931782653, 0.00722271286, -7.34255737e-06, 4.95504349e-09, -1.336933246e-12], -33039.7431)
R_NASA, MM_A, MM_W = 8.314510, 0.0289651159, 0.01801528


def _h_raw(rec, T, rs):
    a, b1 = rec
    return rs * (-a[0] / T + a[1] * math.log(T) + a[2] * T + a[3] * T ** 2 / 2 + a[4] * T ** 3 / 3 + a[5] * T ** 4 / 4 + a[6] * T ** 5 / 5 + b1)


def _cp(rec, T, rs):
    a = rec[0]
    return rs * (a[0] / T ** 2 + a[1] / T + a[2] + a[3] * T + a[4] * T ** 2 + a[5] * T ** 3 + a[6] * T ** 4)


def msl_enthalpy_dry(t_c):
    rs = R_NASA / MM_A
    return _h_raw(AIR_LOW, T0 + t_c, rs) - _h_raw(AIR_LOW, 298.15, rs) + 25104.684


def msl_enthalpy_steam(t_c):
    rs = R_NASA / MM_W
    return _h_raw(H2O_LOW, T0 + t_c, rs) - _h_raw(H2O_LOW, 298.15, rs) + 46479.819 + 2501014.5


def msl_terms():
    """t, MSL の乾き空気の比熱、乾き空気の項（J/kg(DA)）、水蒸気の項、合計の差（MSL − Python）。"""
    out = []
    for t in (-10, 0, 10, 20, 30, 40, 50):
        x = P.x_from_phi(t + T0, 0.5)
        dry = msl_enthalpy_dry(t) - 1006.0 * t
        vap = x * (msl_enthalpy_steam(t) - (2501000.0 + 1860.0 * t))
        out.append((t, _cp(AIR_LOW, T0 + t, R_NASA / MM_A), dry, vap, dry + vap))
    return out


def msl_with_cp(cpa):
    out = []
    for t in (-10, 0, 10, 20, 30, 40, 50):
        x = P.x_from_phi(t + T0, 0.5)
        out.append((t, msl_enthalpy_dry(t) + x * msl_enthalpy_steam(t) - (cpa * t + x * (2501000.0 + 1860.0 * t))))
    return out


# ---- 熱交換器 -----------------------------------------------------------------------------------------------------

FP_ARGS = (4180 * 0.5, 4180 * 0.4, 353.15, 293.15)


def fixed_point_rows():
    out = []
    for ua in (500, 1000, 1500, 1600, 1700, 1800, 1900, 2500):
        q, n, why = H.q_fixed_point('counter', ua, *FP_ARGS, limit=5000)
        out.append((ua, q, n, why))
    return out


def map_slope(ua):
    q_exact, _ = H.q_from_lmtd('counter', ua, *FP_ARGS)

    def g(q):
        th = FP_ARGS[2] - q / FP_ARGS[0]
        tc = FP_ARGS[3] + q / FP_ARGS[1]
        d1, d2 = H.end_differences('counter', FP_ARGS[2], FP_ARGS[3], th, tc)
        return ua * H.lmtd(d1, d2)
    h = 1e-3 * q_exact
    return abs((g(q_exact + h) - g(q_exact - h)) / (2 * h))


def slope_one_ua():
    lo, hi = 1000.0, 2500.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if map_slope(mid) < 1:
            lo = mid
        else:
            hi = mid
    return lo


def counter_minus_parallel_min():
    worst = 0.0
    for i in range(0, 21):
        cr = i / 20
        for j in range(1, 201):
            ntu = j * 0.05
            worst = min(worst, H.eps_counter(ntu, cr) - H.eps_parallel(ntu, cr))
    return worst


NOM = H.coil_nominal(0.6, 353.15, 283.15, 0.25, 0.8)


def eps_part_load(f, dep):
    return H.coil_duty(NOM, f, 353.15, 283.15, dep)[1]


def eps_crossing(dep):
    lo, hi = 0.1, 0.76
    for _ in range(50):
        mid = (lo + hi) / 2
        if eps_part_load(mid, dep) > 0.6:
            lo = mid
        else:
            hi = mid
    return lo


def _reg_step(x, y1, y2, xs):
    if x > xs:
        return y1
    if x < -xs:
        return y2
    return (x / xs) * ((x / xs) ** 2 - 3) * (y2 - y1) / 4 + (y1 + y2) / 2


def buildings_a(z):
    """Buildings 12.1.2 epsilon_ntuZ の向流: Z < 0.97 で a = Z、それ以上で smoothMin(Z, 0.98, 0.01)（regStep 経由）。"""
    return z if z < 0.97 else _reg_step(0.98 - z, z, 0.98, 0.01)


def buildings_eps_diff(dep):
    f = 0.75
    z = NOM['c_w'] * f / NOM['c_a']
    cmin = min(NOM['c_w'] * f, NOM['c_a'])
    ua = H.coil_ua(NOM, f, 1.0, dep)
    ntu = ua / cmin
    a = buildings_a(z)
    eps_b = (1 - math.exp(-ntu * (1 - a))) / (1 - a * math.exp(-ntu * (1 - a)))
    return z, a, (eps_b / H.eps_counter(ntu, z) - 1) * 100


# ---- ポンプ・ファン -----------------------------------------------------------------------------------------------

def friction_rows():
    """omc の PumpPipe（静圧 0 m）の配管の損失に対する、Python の Colebrook（Δ/3.7）と 0.27 Δ の相対差。"""
    rho, mu, d, ln, eps = F.RHO, F.MU, F.PIPE_D, F.PIPE_L, F.PIPE_EPS
    area = math.pi * d * d / 4
    delta = eps / d

    def dp_027(m):
        re = d * m / (area * mu)
        f = 0.02
        for _ in range(100):
            f = (-2.0 * math.log10(0.27 * delta + 2.51 / (re * math.sqrt(f)))) ** -2
        v = m / (rho * area)
        return f * ln / d * rho * v * v / 2
    rows = []
    with (ROOT / 'data/hvac-pumpfan-omc/pump_pipe.csv').open() as fh:
        for r in csv.DictReader(fh):
            if r['model'] != 'PumpPipe' or r['nPar'] != '1' or float(r['height_m']) != 0.0:
                continue
            m, dp_o = float(r['m_flow']), float(r['dp_pump'])
            n = float(r['N_rpm']) / 1200
            pump = F.RHO * F.G * n * n * F.H0(float(r['V_flow']) / n)
            rows.append((float(r['N_rpm']), pump / dp_o - 1, F.pipe_dp(m) / dp_o - 1, dp_027(m) / dp_o - 1))
    return rows


# ---- 記録 -------------------------------------------------------------------------------------------------------

def write_records():
    REC.mkdir(parents=True, exist_ok=True)

    def w(name, header, rows):
        with (REC / name).open('w', newline='') as fh:
            cw = csv.writer(fh)
            cw.writerow(header)
            for r in rows:
                cw.writerow([f'{v:.6g}' if isinstance(v, float) else v for v in r])
    w('altitude.csv', ('z_m', 'x_increase_vs_sea_level_pct', 'sea_level_value_too_small_pct'), altitude_rows())
    w('sonntag_ice.csv', ('t_c', 'sonntag_vs_ice_pct', 'sonntag_vs_water_pct'), sonntag_ice_rows())
    w('coil_phi.csv', ('inlet_phi', 'adp_c', 'outlet_phi_pct'), coil_phi_rows())
    air, at_t2, at_adp = condensate_rows()
    w('condensate.csv', ('air_side_kj_per_kg', 'condensate_at_outlet_air_temp_kj_per_kg', 'condensate_at_adp_kj_per_kg'), [(air, at_t2, at_adp)])
    w('spray_water.csv', ('water_temp_c', 'outlet_t_c'), spray_water_rows())
    w('fixed_point.csv', ('ua_w_per_k', 'q_w', 'iterations', 'stopped'), [(a, q if q is not None else '', n, why) for a, q, n, why in fixed_point_rows()])
    w('part_load_eps.csv', ('water_fraction', 'eps_ua_follows', 'eps_ua_const'), [(f, eps_part_load(f, True), eps_part_load(f, False)) for f in (1.0, 0.9, 0.8, 0.75, 0.7, 0.626, 0.6, 0.5, 0.25, 0.1)])
    z, a, d1 = buildings_eps_diff(True)
    _, _, d2 = buildings_eps_diff(False)
    w('buildings_smoothmin.csv', ('z', 'a_in_buildings', 'eps_diff_ua_follows_pct', 'eps_diff_ua_const_pct'), [(z, a, d1, d2)])
    w('msl_enthalpy_terms.csv', ('t_c', 'msl_cp_dry_j_per_kg_k', 'dry_term', 'vapour_term', 'total_diff'), msl_terms())
    w('msl_cp1004_3.csv', ('t_c', 'msl_minus_python_cp1004_3'), msl_with_cp(1004.3))
    w('friction_027.csv', ('n_rpm', 'pump_curve_vs_omc', 'python_colebrook_vs_omc', 'colebrook_027_vs_omc'), friction_rows())


class TestHvacBodiesH1(unittest.TestCase):
    # ---- 再計算で固定する事実 ----

    def test_altitude_direction_of_the_error(self):
        z, inc, small = altitude_rows()[1]
        self.assertEqual(z, 1000)
        self.assertAlmostEqual(inc, 12.98, places=1)
        self.assertAlmostEqual(small, 11.49, places=1)
        self.assertAlmostEqual(altitude_rows()[2][2], 16.83, places=1)       # 演習 L2-1-3 の 16.8 %

    def test_sonntag_against_ice_grows_below_minus_20(self):
        rows = {t: (ice, water) for t, ice, water in sonntag_ice_rows()}
        self.assertAlmostEqual(rows[-20][0], 22.0, places=1)
        self.assertAlmostEqual(rows[-45][0], 55.1, places=1)
        self.assertLess(abs(rows[-45][1]), 0.5)

    def test_coil_line_leaves_the_saturation_curve_only_for_low_adp(self):
        r = {(phi, adp): v for phi, adp, v in coil_phi_rows()}
        self.assertAlmostEqual(r[(0.8, 10)], 105.0, places=1)
        self.assertAlmostEqual(r[(0.8, 14)], 101.6, places=1)
        self.assertLess(r[(0.8, 18)], 100.0)
        self.assertAlmostEqual(r[(0.8, 18)], 99.5, places=1)

    def test_condensate_enthalpy_depends_on_its_temperature(self):
        air, at_t2, at_adp = condensate_rows()
        self.assertAlmostEqual(air, 44.22, places=2)
        self.assertAlmostEqual(at_t2, 0.48, places=2)
        self.assertAlmostEqual(at_adp, 0.39, places=2)

    def test_spray_water_temperature_hardly_matters(self):
        (_, t_wb_water), (_, t_20) = spray_water_rows()
        self.assertAlmostEqual(t_wb_water, 12.84, places=2)
        self.assertAlmostEqual(t_20 - t_wb_water, 0.14, places=2)

    def test_dew_point_difference_is_the_difference_of_two_formula_errors(self):
        e26, ed, dl, pred, actual = dew_mechanism()
        self.assertAlmostEqual(e26, 0.41, places=2)
        self.assertAlmostEqual(ed, -1.20, places=2)
        self.assertAlmostEqual(dl, 0.0645, places=4)
        self.assertAlmostEqual(pred, 0.25, places=2)
        self.assertAlmostEqual(actual, 0.24, places=2)

    def test_msl_enthalpy_terms_reproduced_from_the_coefficients(self):
        page_terms = {-10: (24.2, -0.0), 0: (-0.1, -0.1), 10: (-21.2, -0.2), 20: (-38.4, -0.2), 30: (-51.1, 0.3), 40: (-58.6, 2.1), 50: (-60.4, 7.6)}
        for t, cp, dry, vap, _ in msl_terms():
            self.assertAlmostEqual(dry, page_terms[t][0], delta=0.06)
            self.assertAlmostEqual(vap, page_terms[t][1], delta=0.06)
        cps = {t: cp for t, cp, *_ in msl_terms()}
        self.assertAlmostEqual(cps[0], 1003.7, places=1)
        self.assertAlmostEqual(cps[50], 1006.1, places=1)
        mean_0_30 = (msl_enthalpy_dry(30) - msl_enthalpy_dry(0)) / 30
        self.assertAlmostEqual(mean_0_30, 1004.3, places=1)

    def test_one_constant_cp_does_not_remove_the_difference_at_all_temperatures(self):
        diff = dict(msl_with_cp(1004.3))
        self.assertAlmostEqual(diff[30], 0.2, places=1)
        self.assertAlmostEqual(diff[50], 32.2, places=1)

    def test_fixed_point_iteration_converges_up_to_the_unit_slope(self):
        ua_one = slope_one_ua()
        self.assertAlmostEqual(ua_one, 1835, delta=2)
        rows = {ua: (q, n, why) for ua, q, n, why in fixed_point_rows()}
        for ua in (500, 1000, 1500, 1600, 1700, 1800):
            self.assertEqual(rows[ua][2], 'converged', ua)
        self.assertEqual(rows[1700][1], 231)
        self.assertEqual(rows[1800][1], 927)
        for ua in (1900, 2500):
            self.assertEqual(rows[ua][2], 'end difference <= 0', ua)

    def test_counter_flow_is_never_below_parallel_flow(self):
        self.assertGreaterEqual(counter_minus_parallel_min(), -1e-12)

    def test_effectiveness_falls_first_when_the_water_flow_is_cut(self):
        self.assertAlmostEqual(eps_part_load(0.75, True), 0.547, places=3)
        self.assertLess(eps_part_load(0.8, True), 0.6)
        self.assertLess(eps_part_load(0.8, False), 0.6)
        self.assertAlmostEqual(eps_crossing(True), 0.626, places=2)
        self.assertAlmostEqual(eps_crossing(False), 0.702, places=2)
        self.assertAlmostEqual(eps_part_load(0.5, True), 0.663, places=3)

    def test_buildings_cap_on_z_reproduces_the_omc_difference(self):
        z, a, d_dep = buildings_eps_diff(True)
        _, _, d_const = buildings_eps_diff(False)
        self.assertAlmostEqual(z, 0.975, places=3)
        self.assertAlmostEqual(a, 0.9761, places=4)
        self.assertAlmostEqual(d_dep, -0.0221, places=4)
        self.assertAlmostEqual(d_const, -0.0231, places=4)

    def test_omc_pipe_loss_follows_the_msl_colebrook_constant(self):
        for n_rpm, pump_err, py_err, c027_err in friction_rows():
            self.assertLess(abs(pump_err), 1e-8, n_rpm)
            self.assertGreater(py_err, 1e-4, n_rpm)
            self.assertLess(abs(c027_err), 1e-8, n_rpm)

    # ---- ページの文が再計算と合う ----

    def test_l2_1_altitude_and_sonntag_and_ranges(self):
        t = page('l2-1-moist-air-formulas.md')
        self.assertNotIn('13.0 % 小さく出ます', t)
        self.assertIn('正しい値より 11.5 % 小さく出ます', t)
        self.assertIn('1000 m で `x` が 11.5 % 小さく出ます', t)
        self.assertIn('55.1', t)
        self.assertIn('-5〜-20 ℃ の 3 点', t)
        self.assertIn('−30〜35 ℃ [941]', t)
        self.assertIn('0.0645', t)

    def test_l1_2_conditions(self):
        t = page('l1-2-air-processes.md')
        self.assertIn('ADP 10 ℃・接触係数 0.9 では', t)
        self.assertIn('99.5', t)
        self.assertIn('コイル表面の 10 ℃ なら 0.39 kJ/kg', t)
        self.assertIn('0.14 K', t)
        self.assertIn('外皮だけの抵抗と読み替えて', t)

    def test_l1_3_threshold_generality_and_source(self):
        t = page('l1-3-heat-exchanger.md')
        self.assertNotIn('1000 W/K 以下でだけ収束', t)
        self.assertIn('1835', t)
        self.assertNotIn('という一般則は成り立ちません', t)
        self.assertIn('向流は並流以上', t)
        self.assertNotIn('相変化がない', t)
        self.assertIn('この前提の特別な場合', t)
        self.assertIn('[959] には書かれていません', t)

    def test_l2_2_part_load_reasons(self):
        t = page('l2-2-effectiveness-ntu.md')
        self.assertNotIn('`ε` が 0.6 から 0.663（50 %）、0.929（10 %）へ上がることです', t)
        self.assertIn('75 % で 0.547', t)
        self.assertIn('63 %', t)
        self.assertIn('-0.0221 %', t)

    def test_l3_1_cp_depends_on_temperature(self):
        t = page('l3-1-moistair-media.md')
        self.assertIn('1003.7', t)
        self.assertIn('1006.1', t)
        self.assertNotIn('係数を読んで再現してはいない', t)

    def test_l3_2_friction_cause(self):
        t = page('l3-2-fluid-movers.md')
        self.assertNotIn('差の原因は切り分けていません', t)
        self.assertIn('0.27', t)

    def test_l2_3_staging_and_headline(self):
        t = page('l2-3-affinity-power.md')
        self.assertIn('台数の入切が向き', t)
        self.assertIn('「流量を半分にすれば動力は 1/8」', t)

    def test_exercise_answers(self):
        self.assertIn('32.2', (DEEP / 'exercises/psychro.md').read_text(encoding='utf-8'))
        # 解答の数字は計算で確かめる規則（test_hvac_psychro_exercises）があり、出典の範囲の数字は解答に書けない。範囲は L2-1 に置く。
        self.assertIn('出典が書く範囲（L2-1 に書いた）を 0〜60 ℃ が超えるから', (DEEP / 'exercises/psychro.md').read_text(encoding='utf-8'))

    def test_records_match_the_code(self):
        for name in ('altitude.csv', 'fixed_point.csv', 'part_load_eps.csv', 'msl_enthalpy_terms.csv', 'friction_027.csv'):
            self.assertTrue((REC / name).is_file(), name)
        with (REC / 'altitude.csv').open() as fh:
            rows = list(csv.DictReader(fh))
        self.assertAlmostEqual(float(rows[1]['sea_level_value_too_small_pct']), altitude_rows()[1][2], places=4)
        with (REC / 'buildings_smoothmin.csv').open() as fh:
            row = next(csv.DictReader(fh))
        self.assertAlmostEqual(float(row['eps_diff_ua_follows_pct']), buildings_eps_diff(True)[2], places=4)

    def test_page_lengths_stay_under_the_limit(self):
        sys.path.insert(0, str(ROOT / 'tests'))
        from test_deep_dive_shape import prose_chars
        for name in ('l1-1-psychrometrics', 'l1-2-air-processes', 'l1-3-heat-exchanger', 'l1-4-pump-fan-curve', 'l2-1-moist-air-formulas',
                     'l2-2-effectiveness-ntu', 'l2-3-affinity-power', 'l3-1-moistair-media', 'l3-2-fluid-movers'):
            n = prose_chars(page(name + '.md'))
            self.assertTrue(2500 <= n <= 4000, f'{name}: {n}')


if __name__ == '__main__':
    if '--write' in sys.argv:
        write_records()
        print('written', REC)
    else:
        unittest.main()
