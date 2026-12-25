"""空調・熱の掘り下げ資料の marimo ノートブック src/marimo/dd_hvac_*.py の、地の文の主張の試験（S245）。marimo を import しない（core で回る）。

S241 の試験（tests/test_marimo_dd_hvac.py）は、f-string で埋める数字をページの CSV と照合している。ここでは、手で書いた言葉の主張
（比例・反比例・大小・単調・極限・原因）を、部品 src/marimo/_dd_hvac.py の関数を「部品で選べる範囲の端・中・既定の値」で呼んで確かめる。
各試験は、(1) 主張が関数の値で成り立つこと（または、成り立つ範囲）と、(2) 直した文がノートに在り、誤っていた文が無いことを守る。
data/marimo-hvac-claims-2026-12/claims.csv が、拾った主張の一覧（成り立つ・条件つき・誤り・確かめられない）。
数値は標準ライブラリだけの Python（src/Python/hvac/）の計算で、omc・FMPy・ネットワークは使わない。R134a の物性は data/hvac-refcycle-omc/ の記録を読むだけ。
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_hvac as dd  # noqa: E402

hx, pf, rc, vent, S = dd.hx, dd.pf, dd.rc, dd.vent, dd.S
T0 = 273.15


def note(name):
    return (ROOT / 'src/marimo' / name).read_text(encoding='utf-8')


class Base(unittest.TestCase):
    """ノートの本文（self.text）に、直した文が在り、誤っていた文が無いことを確かめる。失敗の表示にノート全文を出さない。"""
    text = ''

    def has(self, s):
        self.assertTrue(s in self.text, 'ノートに無い文: ' + s)

    def lacks(self, s):
        self.assertFalse(s in self.text, 'ノートに残っている誤った文: ' + s)


class PsychroClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_psychro.py')

    def test_cooling_at_constant_x_reaches_100_at_dew(self):
        for t in range(0, 41, 5):
            for phi in range(10, 101, 10):
                dew = dd.state_row(float(t), phi / 100)['dew']
                self.assertAlmostEqual(dd.phi_after_cooling(float(t), phi / 100, dew), 1.0, places=6)
                self.assertGreater(dd.phi_after_cooling(float(t), phi / 100, dew - 1.0), 1.0)

    def test_latent_heat_falls_with_adp(self):
        for t in (20, 26, 32, 40):
            for phi in (30, 60, 90):
                prev = None
                for adp in range(4, 25):
                    q_l = dd.coil_row(float(t), phi / 100, float(adp), 0.9)['q_l']
                    if prev is not None:
                        self.assertLessEqual(q_l, prev + 1e-9, (t, phi, adp))
                    prev = q_l

    def test_shr_has_a_minimum_near_adp_9_at_the_default_inlet(self):
        # 既定の入口（32 ℃・60 %・接触率 0.9）で、顕熱比は ADP 4〜24 ℃ に最小がある。ADP 10 ℃ 以上では 1 に近づく一方、9 ℃ より下では上がる
        shr = {a: dd.coil_row(32.0, 0.6, float(a), 0.9)['shr'] for a in range(4, 25)}
        self.assertEqual(min(shr, key=shr.get), 9)
        for a in range(10, 24):
            self.assertLess(shr[a], shr[a + 1])
        self.assertGreater(shr[4], shr[9])
        self.assertEqual(shr[24], 1.0)
        # ノートの slide 3 の表（ADP 10〜22）は単調に増える。表の外では言い方を条件つきにする
        table = [dd.coil_row(32.0, 0.6, a, 0.9)['shr'] for a in (10.0, 14.0, 18.0, 22.0)]
        self.assertEqual(table, sorted(table))
        self.has('9 ℃ 前後で最小')
        self.has('この表（ADP 10 ℃ 以上）では顕熱比')
        self.lacks('装置露点を上げると潜熱が減り、顕熱比が 1 に近づく。')

    def test_standard_pressure_to_altitude_raises_x(self):
        for t in range(0, 41, 10):
            for phi in range(10, 101, 30):
                xs = [dd.state_row(float(t), phi / 100, dd.pressure_at(z))['x'] for z in (0.0, 500.0, 1000.0, 1500.0, 2000.0)]
                self.assertEqual(xs, sorted(xs))
                self.assertLess(xs[0], xs[-1])
        ps = [dd.pressure_at(z) for z in (0.0, 500.0, 1000.0, 1500.0, 2000.0)]
        self.assertEqual(ps, sorted(ps, reverse=True))

    def test_the_best_of_five_formulas_does_not_change_but_the_best_magnus_form_does(self):
        ranges = ((0, 40), (0, 60), (60, 100))
        five = [min(dd.APPROX_NAMES, key=lambda n: dd.approx_range_pct(n, lo, hi)) for lo, hi in ranges]
        self.assertEqual(five, ['Buck'] * 3)
        magnus = ('Tetens', 'Sonntag', 'Bolton')
        best = [min(magnus, key=lambda n: dd.approx_range_pct(n, lo, hi)) for lo, hi in ranges]
        self.assertEqual(best, ['Bolton', 'Sonntag', 'Tetens'])
        self.lacks('どの式が最良かは温度の範囲で変わる')
        self.has('5 つの中の最良は 3 つの範囲とも Buck')
        self.has('Tetens・Sonntag・Bolton）の中の最良は範囲で入れ替わる')

    def test_coil_outlet_is_on_the_line_only_when_the_adp_is_drier_than_the_inlet(self):
        c = dd.coil_row(32.0, 0.6, 10.0, 0.9)
        self.assertAlmostEqual(c['T2'], c['T1'] + 0.9 * (10.0 + T0 - c['T1']), places=9)
        self.assertAlmostEqual(c['x2'], c['x1'] + 0.9 * (c['x_adp'] - c['x1']), places=12)
        for t, phi in ((20, 0.3), (26, 0.5), (32, 0.6), (40, 0.9)):
            for adp in range(4, 25):
                c = dd.coil_row(float(t), phi, float(adp), 0.9)
                if c['x_adp'] >= c['x1']:
                    self.assertEqual(c['x2'], c['x1'], (t, phi, adp))
                    self.assertEqual(c['q_l'], 0.0)
                else:
                    self.assertLess(c['x2'], c['x1'])
        # ADP が入口の乾球温度より高いと、空気は冷えずに暖まる（スライダーでは入口 20 ℃・ADP 21〜24 ℃）
        warm = dd.coil_row(20.0, 0.3, 24.0, 0.9)
        self.assertGreater(warm['t2'], 20.0)
        self.assertLess(warm['q_s'], 0.0)
        self.has('ADP の飽和の絶対湿度が入口の絶対湿度以上なら除湿は起きず')
        self.has('ADP が入口の乾球温度より高いと')
        self.lacks('ADP が入口の絶対湿度より高い（飽和が入口より湿っている）と')

    def test_formula_range_floor_is_5_degc(self):
        self.assertEqual(dd.formula_row('Buck', 0.0)['hi'], 5.0)
        self.assertEqual(dd.formula_row('Buck', 5.0)['hi'], 5.0)
        self.assertEqual(dd.formula_row('Buck', 20.0)['hi'], 20.0)
        self.has('5 ℃ 未満を選んだときは 0〜5 ℃')

    def test_x_and_mass_fraction_differ_by_the_basis(self):
        r = dd.state_row(26.0, 0.5)
        self.assertAlmostEqual(r['X'], r['x'] / (1.0 + r['x']), places=12)
        self.assertLess(r['X'], r['x'])


class HxClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_hx.py')

    def test_counter_beats_parallel_unless_cr_is_zero(self):
        for ua in sorted({*dd.UA_OPTIONS, dd.fhx.UA}):
            for mh in (0.1, 0.4, 0.5, 1.0):
                for mc in (0.1, 0.4, 0.8, 1.0):
                    c = dd.exchanger_flows('counter', ua, mh, mc)['q']
                    p = dd.exchanger_flows('parallel', ua, mh, mc)['q']
                    self.assertGreater(c, p, (ua, mh, mc))
                    c0 = dd.exchanger_flows('counter', ua, mh, mc, True)['q']
                    p0 = dd.exchanger_flows('parallel', ua, mh, mc, True)['q']
                    self.assertEqual(c0, p0)
        for n in (0.1, 1.0, 6.0):
            self.assertEqual(hx.eps('counter', n, 0.0), hx.eps('parallel', n, 0.0))
            self.assertAlmostEqual(hx.eps_single_stream(n), hx.eps('counter', n, 0.0), places=15)

    def test_eps_rises_with_ntu_and_parallel_stops_at_one_over_one_plus_cr(self):
        for flow in ('counter', 'parallel'):
            for cr in (0.0, 0.5, 1.0):
                es = [hx.eps(flow, 0.1 * i, cr) for i in range(1, 61)]
                self.assertEqual(es, sorted(es))
        for cr in (0.0, 0.1, 0.5, 0.9, 1.0):
            for i in range(1, 200):
                self.assertLessEqual(hx.eps('parallel', 0.05 * i, cr), 1.0 / (1.0 + cr) + 1e-12)

    def test_the_limit_shown_is_the_value_at_ntu_1000_not_the_limit(self):
        # 向流で Cr = 1 だけは、極限は 1 だが NTU = 1000 の値は 0.9990（表示は 4 桁）。ほかは 4 桁で極限と同じ
        self.assertEqual(f"{dd.eps_limit('counter', 1.0):.4f}", '0.9990')
        self.assertEqual(f"{dd.eps_limit('counter', 0.9):.4f}", '1.0000')
        self.assertEqual(f"{dd.eps_limit('parallel', 0.5):.4f}", f'{1 / 1.5:.4f}')
        self.lacks('限りなく大きくした')
        self.has('NTU = 1000 のときの有効度は')
        self.has('Cr = 1 の向流だけは')

    def test_part_load_keeps_more_than_the_flow_and_a_flow_dependent_ua_keeps_less(self):
        for air in ('a', 'b'):
            for r in dd.R_OPTIONS:
                for i in range(2, 20):
                    f = 0.05 * i
                    x = dd.coil_part_load(air, f, r)
                    self.assertGreater(x['frac_const'], f)
                    self.assertGreater(x['frac_var'], f)
                    self.assertLess(x['frac_var'], x['frac_const'])
                    self.assertLess(x['ua_var'], hx.coil_nominal(dd.fhx.EPS_NOM, dd.fhx.T_W, dd.fhx.T_A, dd.fhx.M_W, dd.fhx.AIR[air], r=r)['ua'])

    def test_r_is_a_ratio_of_conductances_and_a_larger_r_raises_the_water_resistance_share(self):
        shares = []
        for r in sorted(dd.R_OPTIONS):
            nom = hx.coil_nominal(dd.fhx.EPS_NOM, dd.fhx.T_W, dd.fhx.T_A, dd.fhx.M_W, dd.fhx.AIR['a'], r=r)
            self.assertAlmostEqual(nom['ha_a'] / nom['ha_w'], r, places=12)
            res_w, res_a = 1.0 / nom['ha_w'], 1.0 / nom['ha_a']
            self.assertAlmostEqual(res_w / (res_w + res_a), r / (1.0 + r), places=12)
            shares.append(res_w / (res_w + res_a))
        self.assertEqual(shares, sorted(shares))
        self.lacks('空気側 ÷ 水側の抵抗の比 R')
        self.has('空気側 ÷ 水側の熱伝達（hA）の比 R')

    def test_cell_errors_are_negative_and_roughly_halve_per_doubling(self):
        errs = [dd.cells_row(n) for n in dd.CELL_OPTIONS]
        for e in errs:
            self.assertLess(e['counter']['err'], 0.0)
            self.assertLess(e['parallel']['err'], 0.0)
        self.assertAlmostEqual(errs[0]['counter']['q'], errs[0]['parallel']['q'], places=6)
        for flow in ('counter', 'parallel'):
            ratios = [errs[i + 1][flow]['err'] / errs[i][flow]['err'] for i in range(len(errs) - 1)]
            for r in ratios:
                self.assertGreater(r, 0.49)
                self.assertLess(r, 0.62)
            self.assertGreater(ratios[0], 0.55)       # N が 1 から 2 のときは 0.56〜0.61 倍で、約半分ではない
            self.assertLess(ratios[-1], 0.51)
        self.lacks('N を 2 倍にすると約半分になる')
        self.has('N を 2 倍にすると誤差は 0.5〜0.6 倍で、N が大きいほど 0.5 倍に近づく')

    def test_ua_times_lmtd_drifts_from_q_when_the_end_differences_get_small(self):
        worst = {}
        none_at = set()
        for flow in ('counter', 'parallel'):
            for ua in sorted({*dd.UA_OPTIONS, dd.fhx.UA}):
                for i in range(1, 11):
                    for j in range(1, 11):
                        r = dd.exchanger_flows(flow, ua, 0.1 * i, 0.1 * j)
                        if r['lmtd'] is None:
                            none_at.add(ua)
                        else:
                            worst[ua] = max(worst.get(ua, 0.0), abs(r['q_lmtd'] / r['q'] - 1.0))
        self.assertEqual(none_at, {10000.0, 40000.0})
        self.assertLess(max(v for u, v in worst.items() if u <= 5000.0), 1e-6)
        self.assertGreater(worst[10000.0], 1e-4)
        self.assertLess(worst[10000.0], 1e-3)
        self.assertGreater(worst[40000.0], 1e-2)
        self.has('UA が 10000 W/K 以上だと端の差が小さく')

    def test_exchanger_needs_no_outlet_to_start(self):
        r = dd.exchanger_flows('counter', dd.fhx.UA, 0.5, 0.4)
        self.assertAlmostEqual(r['ntu'], dd.fhx.UA / (0.4 * dd.fhx.CP), places=9)
        self.assertAlmostEqual(r['cr'], 0.8, places=12)


class PumpfanClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_pumpfan.py')

    def test_two_pumps_do_not_double_the_flow_at_full_speed_only(self):
        for hs in range(0, 11):
            base = dd.pump_point(float(hs), 1.0, 'single')['v_l_s']
            for c in ('2 parallel', '2 series'):
                ratio = dd.pump_point(float(hs), 1.0, c)['v_l_s'] / base
                self.assertGreater(ratio, 1.1)
                self.assertLess(ratio, 1.5)
        # 回転数を下げて静揚程を上げると、1 台は流れず、直列 2 台は流れる（比が定義できない）
        self.assertEqual(dd.pump_point(10.0, 0.5, 'single')['v_l_s'], 0.0)
        self.assertGreater(dd.pump_point(8.0, 0.5, '2 series')['v_l_s'], 0.0)
        self.has('全速で、同じポンプ 2 台でも')

    def test_series_overtakes_parallel_between_5_and_6_m(self):
        def faster(hs):
            return dd.pump_point(float(hs), 1.0, '2 series')['v_l_s'] > dd.pump_point(float(hs), 1.0, '2 parallel')['v_l_s']
        self.assertFalse(faster(0))
        self.assertFalse(faster(5))
        self.assertTrue(faster(6))
        self.assertTrue(faster(10))

    def test_static_head_moves_the_operating_point_to_the_left(self):
        for c in dd.CONFIGS:
            for r in (0.5, 0.7, 1.0):
                vs = [dd.pump_point(float(hs), r, c)['v_l_s'] for hs in range(0, 11)]
                self.assertEqual(vs, sorted(vs, reverse=True), (c, r))

    def test_similarity_holds_without_static_head_and_breaks_with_it(self):
        for r in (0.5, 0.65, 0.8, 0.95):
            a = dd.affinity_row(0.0, r)
            self.assertAlmostEqual(a['v_ratio'], r, places=6)
            self.assertAlmostEqual(a['p_ratio'], r ** 3, places=6)
            for s in (0.1, 0.3, 0.6, 0.9):
                self.assertLess(dd.affinity_row(s, r)['v_ratio'], r)
        for s in (0.3, 0.6, 0.9):
            cut = dd.affinity_row(s, 1.0)['cutoff']
            self.assertEqual(dd.affinity_row(s, cut - 0.01)['v_ratio'], 0.0)
            self.assertGreater(dd.affinity_row(s, cut + 0.02)['v_ratio'], 0.0)

    def test_the_departure_from_similarity_grows_with_the_static_fraction(self):
        for r in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
            gap = [r - dd.affinity_row(s, r)['v_ratio'] for s in (0.0, 0.3, 0.6, 0.9)]
            self.assertEqual(gap, sorted(gap), r)
            dev = [abs(dd.affinity_row(s, r)['p_ratio'] / r ** 3 - 1.0) for s in (0.0, 0.3, 0.6, 0.9)]
            self.assertEqual(dev, sorted(dev), r)

    def test_throttling_always_costs_more_and_speed_control_beats_the_cube_only_without_static_head(self):
        for kind in ('const', 'curve'):
            for s in (0.0, 0.1, 0.3, 0.6, 0.9):
                for ff in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
                    r = dd.part_load_row(kind, s, ff)
                    self.assertLess(r['speed'], r['throttle'], (kind, s, ff))
                    if s == 0.0:
                        self.assertAlmostEqual(r['speed'], r['cube'], places=6)
                    else:
                        self.assertGreater(r['speed'], r['cube'])
        # スライド 4 の表（流量 60 %、効率 一定）では、絞りは回転数制御の 1.8 倍以上
        for s in (0.0, 0.3, 0.6):
            r = dd.part_load_row('const', s, 0.6)
            self.assertGreater(r['throttle'] / r['speed'], 1.8)
        self.has('静揚程があると、同じ流量で比べた動力は流量の 3 乗より大きい')
        self.lacks('同じ流量で比べると、動力は流量の 3 乗より大きい')

    def test_a_lighter_air_gives_a_lower_static_pressure(self):
        for fixed in (0.0, 50.0):
            lo, hi = dd.fan_row(1.0, fixed), dd.fan_row(1.2, fixed)
            self.assertLess(lo['dp'], hi['dp'])
        self.assertAlmostEqual(dd.fan_row(1.0, 0.0)['V'], dd.fan_row(1.2, 0.0)['V'], places=12)
        for rho in (0.8, 1.2, 1.4):
            self.assertAlmostEqual(pf.fan_dp(1.0, rho) / rho, pf.fan_dp(1.0, 1.2) / 1.2, places=9)

    def test_the_pump_curve_is_three_points_and_a_straight_line_outside(self):
        self.assertEqual(pf.PUMP, ((0.0, 20.0), (0.010, 14.0), (0.020, 0.0)))
        slope = pf.H0(0.030) - pf.H0(0.025)
        self.assertAlmostEqual(pf.H0(0.025) - pf.H0(0.020), slope, places=9)
        self.assertEqual(dd.V_DESIGN, 0.012)


class EnvelopeClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_envelope.py')

    def test_u_does_not_depend_on_the_insulation_position_but_boundary_temperatures_do(self):
        for i in range(0, 9):
            d = 0.025 * i
            self.assertAlmostEqual(dd.wall_row('inside', d)['u'], dd.wall_row('outside', d)['u'], places=12)
        a, b = dd.wall_row('inside', 0.05)['profile'], dd.wall_row('outside', 0.05)['profile']
        self.assertNotAlmostEqual(a[2], b[2], places=1)
        self.assertEqual(dd.ev.RSI, 0.13)
        self.assertEqual(dd.ev.RSE, 0.04)
        self.assertEqual((dd.fev.T_OUT - T0, dd.fev.T_IN - T0, dd.fev.T_REF - T0), (0.0, 20.0, 20.0))

    def test_dew_point_is_above_the_cold_side_of_the_inside_insulation_only(self):
        w = dd.wall_row('inside', 0.05)
        o = dd.wall_row('outside', 0.05)
        self.assertLess(w['profile'][2], w['dew'])
        self.assertGreater(o['profile'][2], o['dew'])

    def test_a_thicker_insulation_does_not_give_u_in_inverse_proportion(self):
        u1, u4 = dd.wall_row('inside', 0.05)['u'], dd.wall_row('inside', 0.2)['u']
        self.assertGreater(u4, u1 / 4.0)
        self.assertAlmostEqual(dd.wall_row('inside', 0.0)['u'], dd.ev.u_value(dd.CONSTRUCTIONS['bare']), places=12)

    def test_the_period_decides_the_decrement_and_the_position_changes_it(self):
        i, o = dd.dynamic_row('inside', 86400.0, 1), dd.dynamic_row('outside', 86400.0, 1)
        self.assertGreater(i['dec_exact'], 2.0 * o['dec_exact'])
        decs = [dd.dynamic_row('inside', p, 1)['dec_exact'] for p in dd.PERIODS]
        self.assertEqual(decs, sorted(decs))
        self.assertGreater(decs[-1] / decs[0], 100.0)
        self.assertAlmostEqual(dd.wall_row('inside', 0.05)['capacity'], dd.wall_row('outside', 0.05)['capacity'], places=6)

    def test_rc_error_is_second_order_only_for_enough_cells(self):
        for order in ('inside', 'outside'):
            for p in dd.PERIODS:
                e = {m: dd.dynamic_row(order, p, m)['e_dec'] for m in (1, 2, 4, 8, 16, 32)}
                for m in (8, 16):
                    ratio = e[m] / e[2 * m]
                    self.assertGreater(ratio, 3.3, (order, p, m))
                    self.assertLess(ratio, 4.1, (order, p, m))
        # 周期 1 h で、セルが少ないと誤差が大きく符号も変わる
        e1 = {m: dd.dynamic_row('inside', 3600.0, m)['e_dec'] for m in (1, 4)}
        self.assertGreater(e1[1], 1.0)
        self.assertLess(e1[4], 0.0)
        self.lacks('セルを増やすと RC 近似は解析解に 2 次で近づく。')
        self.has('セルが 8 個以上なら、セルを 2 倍にすると減衰率の相対誤差は 1/3.3〜1/4 倍')

    def test_radiation_linearisation_error_scaling_holds_for_small_temperature_differences(self):
        for dt in (1.0, 2.0, 4.0, 8.0, 16.0):
            a, b = dd.radiation_row(dt), dd.radiation_row(2.0 * dt)
            self.assertGreater(b['err_m'] / a['err_m'], 3.7, dt)
            self.assertLess(b['err_m'] / a['err_m'], 4.05, dt)
            self.assertGreater(b['err_r'] / a['err_r'], 1.9, dt)
            self.assertLess(b['err_r'] / a['err_r'], 2.05, dt)
        # 200 K では、50 K からの増え方が 2 乗（16 倍）・1 乗（4 倍）より緩い
        self.assertLess(dd.radiation_row(200.0)['err_m'] / dd.radiation_row(50.0)['err_m'], 12.0)
        self.assertLess(dd.radiation_row(200.0)['err_r'] / dd.radiation_row(50.0)['err_r'], 3.0)
        self.has('ΔT が 30 K ほどまでは')
        self.lacks('平均温度を使うと誤差は ΔT の 2 乗で、室温を使うと 1 乗で増える。温度差')

    def test_small_temperature_differences_are_small_only_for_the_mean_temperature(self):
        self.assertLess(abs(dd.radiation_row(5.0)['err_m']), 1e-4)
        self.assertLess(abs(dd.radiation_row(10.0)['err_m']), 3e-4)
        self.has('10 K でも 0.03 % 以下')
        self.assertAlmostEqual(dd.radiation_row(5.0)['err_r'] * 100.0, -2.5, delta=0.1)
        self.assertAlmostEqual(dd.radiation_row(10.0)['err_r'] * 100.0, -5.0, delta=0.1)
        self.lacks('どちらも小さい。')
        self.has('室温のほうは 5 K で約 2.5 %、10 K で約 5 %')

    def test_radiation_scales_with_emissivity_and_the_relative_error_does_not_depend_on_it(self):
        a, b = dd.radiation_row(10.0, 0.1), dd.radiation_row(10.0, 0.9)
        self.assertAlmostEqual(b['exact'] / a['exact'], 9.0, places=9)
        self.assertAlmostEqual(a['err_m'], b['err_m'], places=12)

    def test_surface_conventions(self):
        self.assertEqual(dd.ev.inner_surface(1.0, 293.15, 273.15, 0.9, 'standard')[1], 1.0 / 0.13)
        ts, h, _ = dd.ev.inner_surface(1.0, 293.15, 273.15, 0.9, 'fixed')
        self.assertAlmostEqual(h - dd.ev.h_rad_exact(0.9, ts, 293.15), 3.0, places=9)

    def test_no_time_constant_function_in_envelope(self):
        src = (ROOT / 'src/Python/hvac/envelope.py').read_text(encoding='utf-8')
        self.assertNotIn('time_const', src)


class RefcycleClaims(Base):
    def test_heating_cop_is_cooling_cop_plus_one_in_every_row(self):
        self.assertEqual(len(dd.CASES), 476)
        for c in dd.CASES:
            b = rc.balance(c)
            self.assertAlmostEqual(b['cop_h'] - b['cop_c'], 1.0, places=12)

    def test_cooling_cop_is_proportional_to_eta_and_heating_cop_is_not(self):
        base = rc.balance(rc.one(dd.CASES, 3, eta=1.0))
        for eta in dd.ETA_LIST:
            b = rc.balance(rc.one(dd.CASES, 3, eta=eta))
            self.assertAlmostEqual(b['cop_c'] / eta, base['cop_c'], places=9)
        self.assertNotAlmostEqual(rc.balance(rc.one(dd.CASES, 3, eta=0.5))['cop_h'] / 0.5, base['cop_h'], places=1)
        # 圧縮機の損失が凝縮器へ回るから比例しない、の対照: 損失を放熱に数えない（q_c = q_e + 等エントロピー仕事）と暖房 COP も η に比例する
        for eta in dd.ETA_LIST:
            c = rc.one(dd.CASES, 3, eta=eta)
            b = rc.balance(c)
            q_c_without_losses = (c['h1'] - c['h4']) + (c['h2s'] - c['h1'])
            self.assertAlmostEqual(q_c_without_losses / b['w'] / eta, base['cop_h'], places=9)

    def test_lower_evaporating_temperature_lowers_both_cops_and_their_ratio(self):
        rows = [dd.cycle_row(dd.pick_case(1, Te=te)) for te in dd.TE_LIST]
        for key in ('cop_c', 'carnot_c', 'ratio_c'):
            vals = [r[key] for r in rows]
            self.assertEqual(vals, sorted(vals), key)
        self.assertLess(rows[0]['cop_c'], rows[0]['carnot_c'])

    def test_most_of_the_gap_to_carnot_is_the_expansion_valve(self):
        shares = []
        for c in dd.CASES:
            if c['g'] in (0, 1, 2):
                cx = rc.expander_cop(c, c['Te'], c['Tc'])[0]
                ideal, carnot = rc.balance(c)['cop_c'], rc.carnot_cool(c['Te'], c['Tc'])
                shares.append((cx - ideal) / (carnot - ideal))
        self.assertEqual(len(shares), 29)
        self.assertGreater(min(shares), 0.98)
        self.assertLess(max(shares), 1.0)

    def test_eta_down_raises_work_and_discharge_temperature(self):
        rows = [dd.cycle_row(rc.one(dd.CASES, 3, eta=eta)) for eta in dd.ETA_LIST]
        self.assertEqual([r['w'] for r in rows], sorted((r['w'] for r in rows), reverse=True))
        self.assertEqual([r['t2'] for r in rows], sorted((r['t2'] for r in rows), reverse=True))

    def test_the_place_of_the_superheat_decides_the_sign_of_the_cop_change(self):
        for eta in (1.0, 0.7):
            for d in (5.0, 10.0, 20.0):
                s = dd.superheat_row(d, eta)
                self.assertGreater(s['cop_change'], 0.0)
                self.assertLess(s['useless_change'], 0.0)

    def test_the_msl_function_is_off_only_in_a_band_of_evaporating_temperatures(self):
        off = [te for te in dd.TE_LIST if abs(dd.isentropic_row(te)['ds_msl']) > 0.5]
        self.assertEqual(off, [-10.0, -7.5, -5.0, -2.5, 0.0, 2.5, 5.0])
        self.assertTrue(all(dd.isentropic_row(te)['over'] > 0.05 for te in off))

    def test_waterfall_order_and_density_of_state_1(self):
        for eta in dd.ETA_LIST:
            w = dd.waterfall(eta)
            self.assertGreater(w['carnot'], w['expander'])
            self.assertGreater(w['expander'], w['ideal'])
            self.assertGreaterEqual(w['ideal'], w['real'])
        self.assertAlmostEqual(dd.cycle_row(rc.one(dd.CASES, 0))['d1'], 14.43, delta=0.01)


class VentClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_vent.py')

    def test_the_rise_above_outdoor_is_inverse_to_ach_and_proportional_to_people(self):
        for people in (1, 2, 6):
            for volume in (40.0, 120.0, 200.0):
                k = [(dd.co2_row(a, people, volume)['css'] - vent.C_OUT) * a / people for a in (0.2, 0.5, 1.0, 2.0, 5.0)]
                for v in k:
                    self.assertAlmostEqual(v, k[0], places=6)
        self.has('上乗せ分は反比例して下がる')
        self.lacks('CO2 の定常値は換気回数に反比例')

    def test_heat_loss_is_proportional_to_ach(self):
        k = [dd.ventilation_load_row(a)['gv'] / a for a in (0.3, 0.5, 1.0, 2.0, 5.0)]
        for v in k:
            self.assertAlmostEqual(v, k[0], places=9)

    def test_1000_ppm_is_reached_only_if_the_steady_value_is_above_it(self):
        for a in (0.2, 0.6, 1.0, 2.4, 5.0):
            for people in (1, 2, 4, 6):
                for volume in (40.0, 120.0, 200.0):
                    r = dd.co2_row(a, people, volume)
                    self.assertEqual(r['t1000'] is None, r['css'] <= 1000.0)

    def test_the_table_share_is_not_an_order_of_magnitude_below_the_envelope_only_at_2_per_h(self):
        # 表の 4 行（0.3〜2 回/h）で、換気の G は外皮の G の 13〜86 %。0.3 回/h では 1 桁近く小さい
        shares = [dd.ventilation_load_row(a) for a in (0.3, 0.5, 1.0, 2.0)]
        ratios = [r['gv'] / r['g_env'] for r in shares]
        self.assertAlmostEqual(ratios[0] * 100.0, 13.0, delta=0.5)
        self.assertAlmostEqual(ratios[-1] * 100.0, 86.0, delta=0.5)
        self.assertEqual(ratios, sorted(ratios))
        self.has('この表では外皮の熱損失係数の 13〜86 %')
        self.lacks('CO2 を下げるには換気を増やすしかないが')
        self.has('人数を変えずに CO2 を下げる方法は換気を増やすことだけ')

    def test_natural_ventilation_is_a_small_fraction_of_the_50_pa_value_and_falls_with_the_exponent(self):
        for n50 in (1.0, 5.0, 10.0):
            for dt in (5.0, 20.0, 30.0):
                for h in (1.0, 3.0, 6.0):
                    for low in (1.0, 2.0, 0.5):
                        achs = [dd.stack_row(n50, n, dt, h, low) for n in (0.5, 0.65, 1.0)]
                        self.assertGreater(min(a['ratio'] for a in achs), 6.0)
                        self.assertEqual([a['ach'] for a in achs], sorted((a['ach'] for a in achs), reverse=True))
        r = [dd.stack_row(5.0, n, 20.0, 3.0)['ach'] for n in (0.5, 0.65, 1.0)]
        self.assertGreater(r[0] / r[2], 5.0)

    def test_dp0_is_the_floor_level_pressure_difference_and_is_negative(self):
        for low in (1.0, 2.0, 0.5):
            r = dd.stack_row(5.0, 0.65, 20.0, 3.0, low)
            self.assertLess(r['dp0'], 0.0)
            self.assertGreater(r['dp0'] + r['dp_stack'], 0.0)
        r = dd.stack_row(5.0, 0.65, 20.0, 3.0, 0.5)
        self.assertGreater(abs(r['dp0']), abs(r['dp0'] + r['dp_stack']))          # 床のほうが大きい組み合わせがあり、「最大（上端）」とは限らない
        self.lacks('圧力差の最大（上端）')
        self.has('床の高さ（下の漏れ）の圧力差（内 - 外')
        self.lacks('煙突効果の圧力差（高さの差あたり）')
        self.has('煙突効果の圧力差（上下の漏れの合計）')

    def test_without_a_temperature_difference_the_natural_flow_vanishes(self):
        achs = [dd.stack_row(5.0, 0.65, dt, 3.0)['ach'] for dt in (0.01, 0.1, 1.0, 5.0)]
        self.assertEqual(achs, sorted(achs))
        self.assertLess(achs[0], 0.01 * achs[-1] * 5.0)
        self.assertEqual(vent.stack_dp(3.0, T0, T0), 0.0)

    def test_two_rooms_long_constant_falls_to_the_lumped_value_and_short_one_to_zero(self):
        c1, c2, g1o, g2o = dd.fvt.C1, dd.fvt.C2, dd.fvt.G1O, dd.fvt.G2O
        lumped = (c1 + c2) / (g1o + g2o) / 3600.0
        rows = [dd.two_room_row(g) for g in dd.G12_OPTIONS]
        longs, shorts = [r['tau_long'] for r in rows], [r['tau_short'] for r in rows]
        self.assertEqual(longs, sorted(longs, reverse=True))
        self.assertEqual(shorts, sorted(shorts, reverse=True))
        self.assertAlmostEqual(rows[0]['tau_long'], c2 / g2o / 3600.0, places=9)
        self.assertAlmostEqual(rows[0]['tau_short'], c1 / g1o / 3600.0, places=9)
        self.assertAlmostEqual(dd.two_room_row(1e9)['tau_long'], lumped, places=4)
        self.assertLess(dd.two_room_row(1e9)['tau_short'], 1e-6)
        for r in rows:
            self.assertGreaterEqual(r['tau_long'], lumped - 1e-9)
        self.has('長い時定数は 1 室にまとめた値に近づき、短い時定数は 0 に近づく')
        self.lacks('2 つの時定数が近づく')

    def test_the_inlet_concentration_and_the_default_are_the_outdoor_value(self):
        self.assertEqual(vent.C_OUT, 420.0)
        r = dd.co2_row(1.0)
        self.assertAlmostEqual(vent.co2_at(0.0, 420.0, vent.flow_from_ach(1.0, dd.VOLUME), dd.VOLUME, 2 * vent.G_PERSON), 420.0, places=9)
        self.assertAlmostEqual(r['tau'], 1.0, places=12)


class SolarClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_solar.py')

    def test_a_summer_south_wall_gets_less_than_in_winter_except_at_65_degrees(self):
        for lat in (dd.LAT, 0.0, 20.0, 50.0, -35.0):
            s, w = dd.wall_by_latitude(lat)
            self.assertLess(s, w, lat)
        s, w = dd.wall_by_latitude(65.0)
        self.assertGreater(s, w)
        self.has('65 度では逆')

    def test_the_summer_value_is_zero_up_to_the_declination_and_never_falls_with_latitude(self):
        vals = [dd.wall_by_latitude(float(lat))[0] for lat in range(-35, 71, 5)]
        self.assertEqual(vals, sorted(vals))
        self.assertEqual(dd.wall_by_latitude(23.0)[0], 0.0)
        self.assertGreater(dd.wall_by_latitude(24.0)[0], 0.0)

    def test_the_sun_is_behind_the_south_wall_all_day_at_low_latitudes(self):
        m, d = [(m, d) for n, m, d in dd.DATES if n == 'summer'][0]
        dec = S.day_dec_eot(dd.YEAR, m, d, dd.LON)[0]
        for lat in (-35.0, 0.0, 20.0, 23.0):
            for i in range(0, 1441):
                om = -180.0 + i * 0.25
                if S.altitude_azimuth(lat, dec, om)[0] > 0.0:
                    self.assertLessEqual(S.cos_incidence(S.sun_vector(lat, dec, om), 90, 0), 0.0, (lat, om))

    def test_the_gap_to_winter_is_widest_near_25_degrees_and_closes_at_62_7(self):
        gap = {lat: (lambda sw: sw[1] - sw[0])(dd.wall_by_latitude(float(lat))) for lat in range(0, 66, 1)}
        peak = max(gap, key=gap.get)
        self.assertIn(peak, (24, 25, 26))
        for lat in range(0, peak):
            self.assertLess(gap[lat], gap[lat + 1])
        for lat in range(peak, 62):
            self.assertGreater(gap[lat], gap[lat + 1])
        self.assertGreater(gap[62], 0.0)
        self.assertLess(gap[63], 0.0)
        self.assertGreater(gap[20], gap[0])       # 0〜20 度では差が広がる
        self.lacks('緯度が高いほど夏至の値は大きくなり、冬至との差が縮む。')
        self.has('冬至との差は 25 度付近で最大')
        self.has('62.7 度')

    def test_declination_and_noon_altitude_of_tokyo(self):
        decs = {n: dd.sun_day(dd.LAT, dd.LON, m, d)['dec'] for n, m, d in dd.DATES}
        self.assertEqual(max(decs, key=decs.get), 'summer')
        self.assertEqual(min(decs, key=decs.get), 'winter')
        for n, m, d in dd.DATES:
            r = dd.sun_day(dd.LAT, dd.LON, m, d)
            self.assertAlmostEqual(r['alt_noon'], 90.0 - dd.LAT + r['dec'], places=2)

    def test_the_south_wall_prefers_winter_and_the_horizontal_surface_summer(self):
        dates = {n: (m, d) for n, m, d in dd.DATES}
        wall = [dd.surface_day(dd.LAT, dd.LON, *dates[k], 90.0, 0.0)['wh'] for k in ('summer', 'winter')]
        flat = [dd.surface_day(dd.LAT, dd.LON, *dates[k], 0.0, 0.0)['wh'] for k in ('summer', 'winter')]
        self.assertLess(wall[0], wall[1])
        self.assertGreater(flat[0], flat[1])

    def test_azimuth_convention_east_gets_the_morning_sun(self):
        morning, afternoon = S.sun_vector(dd.LAT, 0.0, -60.0), S.sun_vector(dd.LAT, 0.0, 60.0)
        self.assertGreater(S.cos_incidence(morning, 90, -90), 0.0)
        self.assertLess(S.cos_incidence(afternoon, 90, -90), 0.0)
        self.assertGreater(S.cos_incidence(afternoon, 90, 90), 0.0)

    def test_transmittance_falls_fast_beyond_60_degrees_and_absorption_peaks_near_68(self):
        tau = {t: dd.pane_row(t)['tau'] for t in (0, 60, 85)}
        self.assertGreater((tau[60] - tau[85]) / 25.0, 4.0 * (tau[0] - tau[60]) / 60.0)
        rho = {t: dd.pane_row(t)['rho'] for t in (0, 60, 85)}
        self.assertGreater((rho[85] - rho[60]) / 25.0, 4.0 * (rho[60] - rho[0]) / 60.0)
        alpha = {t: dd.pane_row(t)['alpha'] for t in range(0, 90, 2)}
        peak = max(alpha, key=alpha.get)
        self.assertIn(peak, (66, 68, 70))
        self.assertGreater(alpha[peak], alpha[60])
        self.assertLess(alpha[84], alpha[peak])
        self.lacks('吸収は途中で増える')
        self.has('吸収は 68 度付近で最大になり、それより斜めでは減る')

    def test_the_default_overhang_blocks_the_summer_noon_and_passes_most_of_the_winter_noon(self):
        def frac(month, day, hour, depth, gap, height):
            return dd.overhang_row(dd.LAT, dd.LON, month, day, float(hour), 0.0, depth, gap, height)['sunlit']
        for hour in (11, 12, 13):
            self.assertEqual(frac(6, 21, hour, 0.5, 0.2, 1.5), 0.0)
        self.assertAlmostEqual(frac(12, 21, 12, 0.5, 0.2, 1.5), 0.935, delta=0.005)
        self.assertAlmostEqual(frac(12, 21, 12, 1.5, 0.2, 1.5), 0.54, delta=0.01)
        self.has('既定の庇（出 0.5 m）は')
        self.lacks('庇は、夏の昼の高い太陽をさえぎり、冬の低い太陽は通す。')

    def test_the_summer_noon_shadow_is_total_only_for_a_deep_enough_overhang(self):
        # 既定の出 0.5 m では、庇までの高さ 0.3 m 以下・窓の高さ 0.5〜2 m のどこでも 0。出 0.25 m 以下では日が当たる
        for gap in (0.0, 0.1, 0.2, 0.3):
            for height in (0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0):
                for hour in (11, 12, 13):
                    self.assertEqual(dd.overhang_row(dd.LAT, dd.LON, 6, 21, float(hour), 0.0, 0.5, gap, height)['sunlit'], 0.0, (gap, height, hour))
        for depth in (0.0, 0.25):
            self.assertGreater(dd.overhang_row(dd.LAT, dd.LON, 6, 21, 12.0, 0.0, depth, 0.2, 1.5)['sunlit'], 0.0)
        self.assertGreater(dd.overhang_row(dd.LAT, dd.LON, 6, 21, 12.0, 0.0, 0.5, 0.5, 2.0)['sunlit'], 0.0)
        self.has('既定の出（0.5 m）では、庇までの高さが 0.3 m 以下')
        self.lacks('ので、出や高さを動かしても変わらない。既定は春分')

    def test_chart_keeps_only_the_hours_with_the_sun_up(self):
        for lat in (dd.LAT, 0.0, 20.0, 50.0, 65.0, -35.0):
            for n, m, d in dd.DATES:
                hs, alts = dd.altitude_curve(lat, dd.LON, m, d)
                self.assertTrue(all(a > 0.0 for a in alts))
                self.assertEqual(len(hs), len(alts))


if __name__ == '__main__':
    unittest.main()
