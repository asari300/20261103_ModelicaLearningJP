"""空調・熱の掘り下げ資料の marimo ノートブックのうち、第 3 束 src/marimo/dd_hvac_{tmyvav,renewables,plant}.py の、地の文の主張の試験（S251）。marimo を import しない（core で回る）。

S247 の試験（tests/test_marimo_dd_hvac.py の ClaimsTmyvav・ClaimsRenewables・ClaimsPlant）は、f-string で埋める数字をページの CSV と照合し、主張のいくつかを
関数の値で確かめている。ここでは、手で書いた言葉の主張（比例・大小・単調・極限・原因・条件）を、部品 src/marimo/_dd_hvac.py の関数を、部品で選べる範囲の端・中・
既定の値と、できるだけ細かい格子で呼んで確かめる。各試験は、(1) 主張が関数の値で成り立つこと（または、成り立つ範囲）と、(2) 直した文がノートに在り、誤っていた文が
無いことを守る。data/marimo-hvac-claims-2026-12/claims_b3.csv が、拾った主張の一覧（成り立つ・条件つき・誤り）。
数値は標準ライブラリだけの Python（src/Python/hvac/）の計算で、omc・FMPy・ネットワークは使わない。
"""
import csv
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_hvac as dd  # noqa: E402

pln, rnw, tmv = dd.pln, dd.rnw, dd.tmv
REC = ROOT / 'data/marimo-hvac-claims-2026-12/l39_tcon_reversal.csv'


def note(name):
    return (ROOT / 'src/marimo' / name).read_text(encoding='utf-8')


def rising(xs):
    return all(a < b for a, b in zip(xs, xs[1:]))


def falling(xs):
    return all(a > b for a, b in zip(xs, xs[1:]))


def nonincreasing(xs):
    return all(b <= a + 1e-12 for a, b in zip(xs, xs[1:]))


class Base(unittest.TestCase):
    """ノートの本文（self.text）に、直した文が在り、誤っていた文が無いことを確かめる。失敗の表示にノート全文を出さない。"""
    text = ''

    def has(self, s):
        self.assertTrue(s in self.text, 'ノートに無い文: ' + s)

    def lacks(self, s):
        self.assertFalse(s in self.text, 'ノートに残っている誤った文: ' + s)


class TmyvavClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_tmyvav.py')

    def test_solar_time_moves_4_minutes_per_degree_and_the_standard_meridian_gives_only_the_equation_of_time(self):
        for d in range(0, 365, 7):
            for lat in dd.TV_LATS.values():
                a, b = dd.tv_sun_day(d, lat, 130.0), dd.tv_sun_day(d, lat, 141.35)
                self.assertAlmostEqual((b['solar_h'] - a['solar_h']) * 60.0, 4.0 * 11.35, places=6)
                s = dd.tv_sun_day(d, lat, 135.0)
                self.assertAlmostEqual((s['solar_h'] - 12.0) * 60.0, s['eot_min'], places=6)

    def test_the_altitude_difference_is_within_1_degree_at_every_site_and_the_yearly_maximum_is_the_same(self):
        spread, yearly = 0.0, {}
        for d in range(0, 365, 5):
            m = []
            for lat in dd.TV_LATS.values():
                for lon in dd.TV_LONS.values():
                    s = dd.tv_sun_day(d, lat, lon)
                    v = max(abs(s['max_diff']), abs(s['min_diff']))
                    m.append(v)
                    yearly[(lat, lon)] = max(yearly.get((lat, lon), 0.0), v)
            spread = max(spread, max(m) - min(m))
        self.assertLess(max(yearly.values()), 1.0)
        self.assertLessEqual(spread, 0.06)
        for v in yearly.values():
            self.assertAlmostEqual(v, 0.93, delta=0.01)

    def test_tokyo_noon_is_before_12_all_year_and_the_difference_sign_depends_on_the_day(self):
        for d in range(0, 365, 3):
            self.assertLess(dd.tv_sun_day(d)['solar_noon_clock_h'], 12.0)
        rows = [dd.tv_sun_day(d) for d in dd.TV_DAYS.values()]
        self.assertLess(rows[0]['max_diff'], 0.0)                  # 3/21 は終日、負だけ
        for r in rows[1:]:                                          # 6/21 と 12/21 は負と正の両方
            self.assertLess(r['min_diff'], 0.0)
            self.assertGreater(r['max_diff'], 0.0)
        # 一年で、正だけの日は無い。負だけの日と両方の日がある（符号が季節できれいに変わるわけではない）
        kinds = {('neg' if s['max_diff'] < 0 else 'pos' if s['min_diff'] > 0 else 'both') for s in (dd.tv_sun_day(d) for d in range(0, 365, 5))}
        self.assertEqual(kinds, {'neg', 'both'})
        self.has('基準との差は日によって違い、表の 1 行目は負だけ、2 行目と 3 行目は負と正の両方になる')
        self.lacks('基準との差は季節で符号が変わる')

    def test_the_30_minute_shift_is_the_best_and_the_unshifted_error_is_several_times_larger(self):
        for d in range(0, 365, 60):
            rms = {s: dd.tv_read_day(d, s)['rms'] for s in (0.0, 600.0, 1200.0, 1500.0, 1800.0, 2100.0, 2400.0, 3000.0, 3600.0)}
            self.assertEqual(min(rms, key=rms.get), 1800.0, d)
            self.assertGreater(rms[0.0] / rms[1800.0], 5.0, d)
            r0 = dd.tv_read_day(d, 0.0)
            self.assertGreaterEqual(r0['peak_read'] - r0['peak_truth'], -1e-9, d)

    def test_the_sky_temperature_claims(self):
        for dry in range(-10, 41, 5):
            for gap in range(0, 31, 5):
                row = [dd.tv_sky_row(float(dry), float(dry - gap), 0.1 * k) for k in range(11)]
                self.assertTrue(rising([r['t_sky'] for r in row]), (dry, gap))
                self.assertLess(row[0]['delta'], -8.0, (dry, gap))
                for r in row[:6]:
                    self.assertLess(r['delta'], 0.0, (dry, gap))
        for dry in range(-10, 41, 5):
            for c in (0.0, 0.5, 1.0):
                self.assertTrue(falling([dd.tv_sky_row(float(dry), float(dry - g), c)['t_sky'] for g in range(0, 31, 5)]), (dry, c))
        for dry in (35.0, 40.0):
            self.assertGreater(dd.tv_sky_row(dry, dry - 5.0, 1.0)['delta'], 0.0)
            self.assertGreater(dd.tv_sky_row(dry, dry, 1.0)['delta'], 0.0)

    def test_the_fan_curve_and_the_damper_claims(self):
        for r in (0.4, 0.6, 0.8, 1.0, 1.2):
            f = dd.tv_fan_row(r)
            self.assertAlmostEqual(f['at_nom'], 230.0 * r * r, places=9)
        for dp in range(20, 201, 20):
            self.assertTrue(rising([dd.tv_damper_row(0.01 * k, float(dp))['m'] for k in range(101)]), dp)

    def test_closing_branch_2_at_a_fixed_speed_and_holding_the_pressure(self):
        ys = dd.TV_Y2
        self.assertTrue(rising([dd.tv_fixed(y)['p_node'] for y in ys]))
        self.assertTrue(rising([dd.tv_fixed(y)['m1'] for y in ys]))
        self.assertAlmostEqual(dd.tv_vav_row(ys[-1])['m1_rise_pct'], 37.0, delta=0.6)
        self.assertTrue(falling([dd.TV_VAV.main_dp(dd.tv_fixed(y)['m_fan']) for y in ys]))
        for p in (60.0, 100.0, 300.0):
            held = [dd.tv_vav_row(y, p) for y in ys[::5]]
            self.assertLess(max(h['held']['m1'] for h in held) - min(h['held']['m1'] for h in held), 1e-9)
            ok = [h for h in held if not h['clipped']]
            self.assertTrue(falling([h['held']['speed'] for h in ok]))
            for h in ok:
                self.assertAlmostEqual(h['power_ratio'] / h['speed_cubed'], 1.0, delta=0.02)
        self.assertAlmostEqual(dd.tv_vav_row(ys[-1], 100.0)['held']['m1'], 0.30, places=6)
        self.assertTrue(dd.tv_vav_row(1.0, 300.0)['clipped'])
        self.assertFalse(dd.tv_vav_row(1.0, 100.0)['clipped'])

    def test_the_processing_time_sentence_has_no_machine_specific_number(self):
        self.lacks('1 つの計算が 0.2 秒ほど')
        self.has('速度一定（1 つの計算は短く、図の 21 点は初めだけ少し待つ）')


class RenewablesClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_renewables.py')

    # ---- 地中熱 ----
    def test_the_rise_grows_with_time_and_is_logarithmic_only_for_long_times(self):
        for k in dd.RN_KS:
            self.assertTrue(rising([dd.rn_ground_row(t, k)['rise'] for _, t in dd.RN_TIMES]))
        asym = dd.RN_Q / (4.0 * math.pi * 2.5) * math.log(10.0)
        ts = dict(dd.RN_TIMES)
        slope = lambda t: dd.rn_ground_row(10.0 * t)['rise'] - dd.rn_ground_row(t)['rise']      # noqa: E731
        for t in (ts['1d'], 2 * ts['1d'], 5 * ts['1d'], 30 * ts['1d']):
            self.assertAlmostEqual(slope(t) / asym, 1.0, delta=0.04, msg=t)
        self.assertGreater(abs(slope(ts['5min']) / asym - 1.0), 0.3)
        self.assertGreater(abs(slope(ts['1h']) / asym - 1.0), 0.1)
        self.has('## スライド 1: 地中の温度は、長い時間では時間の対数で増える')
        self.lacks('## スライド 1: 地中の温度は時間の対数で増える')

    def test_doubling_the_conductivity_lowers_the_rise_by_less_than_half_from_one_hour_and_raises_it_at_5_minutes(self):
        ts = dict(dd.RN_TIMES)
        self.assertGreater(dd.rn_ground_row(ts['5min'], 5.0)['rise'], dd.rn_ground_row(ts['5min'], 2.5)['rise'])
        for lab, t in dd.RN_TIMES:
            if lab == '5min':
                continue
            ratio = dd.rn_ground_row(t, 5.0)['rise'] / dd.rn_ground_row(t, 2.5)['rise']
            self.assertTrue(0.5 < ratio < 1.0, (lab, ratio))

    def test_two_boreholes_differ_from_one_only_at_the_displayed_digits_from_30_and_5_days(self):
        ts = dict(dd.RN_TIMES)
        for k in dd.RN_KS:
            for lab, t in dd.RN_TIMES:
                one = dd.rn_ground_row(t, k, 1, None)['rise']
                r6, r3 = dd.rn_ground_row(t, k, 2, 6.0)['rise'], dd.rn_ground_row(t, k, 2, 3.0)['rise']
                self.assertTrue(r3 >= r6 >= one, (k, lab))
                self.assertEqual(f'{r6:.3f}' != f'{one:.3f}', t >= ts['30d'], (k, lab, 6))
                self.assertEqual(f'{r3:.3f}' != f'{one:.3f}', t >= ts['5d'], (k, lab, 3))
                if t < ts['30d']:
                    self.assertLess(r6 - one, 1e-3)            # 厳密には 1 本より大きい（差は表示の桁より小さい）
        self.has('それより短い時間は、表示の桁では 1 本と同じ')
        self.lacks('（それより短い時間は 1 本と同じ）')

    def test_the_omc_record_agrees_within_1_percent_only_at_3_of_the_10_selectable_times(self):
        inside = []
        for lab, t, om in dd.rn_ground_omc():
            r = dd.rn_ground_row(t)['rise']
            pct = 100.0 * (om - r) / r
            if abs(pct) <= 1.0:
                inside.append(lab)
            else:
                self.assertGreater(abs(pct), 1.0)
        self.assertEqual(inside, ['2d', '5d', '30d'])
        signs = [(om - dd.rn_ground_row(t)['rise']) > 0 for _, t, om in dd.rn_ground_omc()]
        self.assertEqual(signs, [True] * 6 + [False] * 4)           # 5 日まで omc が大きく、30 日から小さい
        self.has('選べる 10 点のうち 2 日・5 日・30 日の 3 点だけ')
        self.has('その外では上の表のとおり 1 % を超えて外れる')
        self.lacks('その外では上の表のとおり大きく外れる')

    # ---- 集熱器 ----
    def test_the_collector_claims(self):
        suns = list(dd.RN_COL_SUN.values())
        for t in range(20, 91, 10):
            for m in (0.01, 0.03, 0.1, 0.2):
                for n in dd.RN_SEG:
                    rows = [dd.rn_col_row(s, float(t), m, n) for s in suns]
                    self.assertTrue(falling([r['iam'] for r in rows]))
                    self.assertTrue(falling([r['g_tot'] for r in rows]))
                    self.assertTrue(falling([r['eta'] for r in rows]), (t, m, n))
        for s in suns:
            for m in (0.01, 0.1):
                for n in dd.RN_SEG:
                    self.assertTrue(falling([dd.rn_col_row(s, float(t), m, n)['eta'] for t in range(20, 91, 10)]), (s, m, n))
        self.has('入射角が大きいほど（そのとき入射角の補正も傾斜面の日射も小さい）')
        self.lacks('（そのとき入射角の補正も小さい）')

    def test_less_flow_raises_the_outlet_and_lowers_the_use_only_when_the_collector_collects(self):
        n_c = n_r = 0
        for s in dd.RN_COL_SUN.values():
            for t in range(20, 91, 10):
                for n in dd.RN_SEG:
                    for k in range(1, 20):
                        lo, hi = dd.rn_col_row(s, float(t), 0.01 * k, n), dd.rn_col_row(s, float(t), 0.01 * (k + 1), n)
                        if lo['use'] > 0 and hi['use'] > 0:
                            n_c += 1
                            self.assertGreater(lo['t_out'], hi['t_out'])
                            self.assertLess(lo['use'], hi['use'])
                        elif lo['use'] < 0 and hi['use'] < 0:
                            n_r += 1
                            self.assertLess(lo['t_out'], hi['t_out'])
                            self.assertGreater(lo['use'], hi['use'])
        self.assertGreater(n_c, 500)
        self.assertGreater(n_r, 20)

    def test_ten_segments_beat_three_only_when_the_collector_collects(self):
        n_pos = n_neg = 0
        for s in dd.RN_COL_SUN.values():
            a, b = dd.rn_col_row(s, 80.0, 0.01, 3), dd.rn_col_row(s, 80.0, 0.01, 10)
            if a['use'] > 0:
                n_pos += 1
                self.assertGreater(b['use'], a['use'], s)
            else:
                n_neg += 1
                self.assertLess(b['use'], a['use'], s)          # 集熱しない条件では逆（10 区間のほうが損失が大きい）
        self.assertEqual((n_pos, n_neg), (5, 1))
        self.has('80 ℃・0.01 kg/s で集熱している（有効な熱が正の）条件では、3 区間より有効な熱が大きい')
        self.lacks('80 ℃・0.01 kg/s では 3 区間より有効な熱が大きい')

    def test_the_collector_sun_positions_are_the_summer_solstice(self):
        # RenewablesExperiments.mo の Collector は dayNo = 172（6 月 21 日）。正午の入射角は、夏至で |緯度 − 赤緯 − 傾き| = 17.8°、冬至なら 29.1°
        mo = (ROOT / 'src/Modelica/hvac-experiments/renewables/RenewablesExperiments.mo').read_text(encoding='utf-8')
        self.assertIn('dayNo(unit = "1") = 172', mo)
        inc = dd.rn_col_row('hsol_12', 40.0, 0.1)['inc']
        self.assertAlmostEqual(inc, abs(35.68 - 23.45 - 30.0), delta=0.05)
        self.assertGreater(abs(35.68 + 23.45 - 30.0) - inc, 10.0)
        self.has('夏至の 6 つの時刻の太陽が当たる（直達と拡散の日射の強さは時刻によらず一定に置く）')
        self.has('label="太陽の位置（夏至）"')
        self.lacks('冬至の 6 つの時刻')
        self.lacks('太陽の位置（冬至）')

    def test_the_stagnation_temperature_exceeds_the_omc_record_only_where_the_taper_acts(self):
        rec = dd.rn_stag_records()
        lo, hi = rec['stag_300'], rec['stag_900']
        self.assertFalse(dd.rn_stag_row(lo['gain'])['over_taper'])
        self.assertAlmostEqual(lo['py'], lo['omc'], delta=0.05)         # 絞りの外では一致
        self.assertTrue(dd.rn_stag_row(hi['gain'])['over_taper'])
        self.assertGreater(hi['py'], hi['omc'] + 50.0)                  # 絞りの内では Python が高い（記録はこの 1 条件）
        t = [dd.rn_stag_row(g)['t'] for g in range(100, 701, 50)]
        self.assertTrue(rising(t))
        self.assertEqual([g for g in range(100, 701, 50) if dd.rn_stag_row(g)['over_taper']], list(range(350, 701, 50)))
        self.has('絞りを含める omc では止まった水の温度が Python の値より低くなる（記録にあるのは取得の大きい 1 条件だけ）')
        self.has('絞りを含める omc では、この値より低く止まる')
        self.has('絞りを含めた omc より高く出る（記録にあるのは 1 条件）')
        self.lacks('Python の値は omc の記録より高くなる')
        self.lacks('omc の記録はこの値より低く止まる')

    # ---- 放熱器 ----
    def test_the_radiator_claims(self):
        for t in (35, 55, 75):
            for f in (0.1, 0.4, 0.7):
                q = [dd.rn_rad_row(float(t), f, n)['q'] for n in (5, 10, 20)]
                self.assertTrue(rising(q), (t, f))                       # 公称の 0.7 以下では要素が多いほど大きい
            for f in (0.2, 0.5, 0.8):
                self.assertGreater(dd.rn_rad_row(float(t), f)['q'] / dd.rn_rad_row(float(t), 1.0)['q'], f)
        for t in (35, 65):
            self.assertTrue(falling([dd.rn_rad_row(float(t), 1.0, n)['q'] for n in (5, 10, 20)]))     # 公称に近い流量の低温では逆
        sizes = [dd.rn_rad_row(float(t), 1.0)['size'] for t in range(35, 76, 10)]
        self.assertTrue(falling(sizes))                                   # 供給温度が低いほど大きさが増える
        for t in (35, 55, 75):
            r1, r3 = dd.rn_rad_row(float(t), 1.0), dd.rn_rad_row(float(t), 3.0)
            self.assertLess(r3['q'] / r1['q'] - 1.0, 0.11)                # 3 倍の流量でも 1 割ほど
            if t < 75:
                self.assertLess(r3['q'], 1000.0)               # 流量を 3 倍にしても公称の 1000 W に届かず、大きさ（1 より大きい倍数）を増やす必要がある
                self.assertGreater(r1['size'], 1.0)

    # ---- PV と電池 ----
    def test_the_pv_claims(self):
        for lat in dd.RN_LATS.values():
            w, s = dd.rn_best_tilt(12, 21, 0.0, lat), dd.rn_best_tilt(6, 21, 0.0, lat)
            self.assertGreater(w[0], s[0])
            self.assertGreater(dd.rn_pv_row(90.0, 0.0, 12, 21, lat)['e'], dd.rn_pv_row(0.0, 0.0, 12, 21, lat)['e'])
            self.assertLess(dd.rn_pv_row(90.0, 0.0, 6, 21, lat)['e'], dd.rn_pv_row(0.0, 0.0, 6, 21, lat)['e'])
            win = [dd.rn_pv_row(float(t), 0.0, 12, 21, lat)['e'] for t in range(0, 91, 5)]
            k = win.index(max(win))
            self.assertTrue(rising(win[:k + 1]))
            self.assertTrue(falling(win[k:]))
            self.assertGreater(k, 0)
            self.assertLess(k, 18)                                         # 冬至は最適な傾きより先では下がる（壁は最大より少ない）
            self.assertLess(win[-1], max(win))
            for m, d in dd.RN_DAYS.values():
                for t in range(0, 91, 5):
                    e, w_ = dd.rn_pv_row(float(t), -90.0, m, d, lat)['e'], dd.rn_pv_row(float(t), 90.0, m, d, lat)['e']
                    self.assertLess(abs(e - w_) / max(e, w_), 1e-3, (lat, m, d, t))
        self.has('## スライド 4: 冬は最適な傾きまで傾けるほど効き、電池は 2 割弱を失う')
        self.lacks('## スライド 4: 傾けるほど冬に効き、電池は 2 割弱を失う')

    def test_the_battery_round_trip_is_081_and_the_model_does_not_clamp_the_soc(self):
        for p in range(500, 3001, 500):
            for h in range(1, 11):
                self.assertAlmostEqual(dd.rn_bat_row(float(p), float(h))['ratio'], 0.81, places=9)
        self.assertTrue(dd.rn_soc_run(2000.0, 10.0, 12.0)['out_of_range'])
        self.assertTrue(dd.rn_soc_run(3000.0, 10.0, 0.0)['max'] > 1.0)
        self.assertFalse(dd.rn_soc_run(500.0, 1.0, 0.0)['out_of_range'])

    def test_a_bigger_battery_never_raises_the_import_and_the_soc_rounds_to_a_negative_zero_at_times(self):
        shown_negative_zero = False
        for tilt in range(0, 91, 15):
            imp = []
            for e in range(0, 21):
                d = dd.rn_day(float(tilt), 0.0, max(float(e), 0.001), e > 0)
                imp.append(d['bal']['import'])
                self.assertGreaterEqual(min(d['soc']), -1e-12)
                self.assertLessEqual(max(d['soc']), 1.0 + 1e-12)
                shown_negative_zero = shown_negative_zero or f"{min(d['soc']):.3f}" == '-0.000'
            self.assertTrue(nonincreasing(imp), tilt)
            first_zero = next((i for i, v in enumerate(imp) if v < 1e-9), len(imp))
            self.assertTrue(falling(imp[:first_zero + 1]), tilt)           # 0 になるまでは、大きくするごとに減る
            self.assertTrue(all(v < 1e-9 for v in imp[first_zero:]))
        self.assertTrue(shown_negative_zero)
        self.has('電池を大きくすると買電が減る（0 になれば 0 のまま）')
        self.has('丸めの誤差で負の 0 と出ることがある')


class PlantClaims(Base):
    LOADS = [round(0.1 + 0.05 * i, 2) for i in range(19)]
    SETS = (7.22, 8.89, 10.0, 12.78)

    def setUp(self):
        self.text = note('dd_hvac_plant.py')

    def test_the_cop_is_constant_below_a_part_load_ratio_of_0_10_not_below_a_load_of_0_10(self):
        spread_plr = spread_load = 0.0
        for ts in self.SETS:
            for t in range(13, 27):
                base = None
                for k in range(1, 51):
                    r = dd.pl_chiller_row(0.02 * k, float(t), ts)['eir']
                    if math.isnan(r['COP']) or r['plr1'] > 0.10:
                        continue
                    base = base or r['COP']
                    spread_plr = max(spread_plr, abs(r['COP'] - base))
                cs = [dd.pl_chiller_row(0.02 * k, float(t), ts)['eir']['COP'] for k in range(1, 6)]       # 負荷 0.02〜0.10
                spread_load = max(spread_load, max(cs) - min(cs))
        self.assertLess(spread_plr, 1e-9)
        self.assertGreater(spread_load, 0.1)
        self.has('部分負荷率 0.10 以下では COP が一定になる')
        self.lacks('負荷 0.10 以下では COP が一定になる')

    def test_the_carnot_cop_falls_with_load_and_the_eir_cop_has_one_maximum_then_falls_at_low_load(self):
        for ts in self.SETS:
            for t in range(13, 27):
                fs = [0.05 * i for i in range(1, 21)]
                carnot = [dd.pl_chiller_row(f, float(t), ts)['carnot']['COP'] for f in fs]
                self.assertTrue(falling(carnot), (ts, t))
                eir = [c for c in (dd.pl_chiller_row(f, float(t), ts)['eir']['COP'] for f in fs) if not math.isnan(c)]
                k = eir.index(max(eir))
                self.assertTrue(all(eir[i] <= eir[i + 1] + 1e-12 for i in range(k)), (ts, t))
                self.assertTrue(all(eir[i] >= eir[i + 1] - 1e-12 for i in range(k, len(eir) - 1)), (ts, t))
                self.assertLess(eir[0], max(eir) - 1e-9, (ts, t))

    def test_the_cop_maximum_load_at_8_89(self):
        ks = []
        for t in range(13, 27):
            cs = [(dd.pl_chiller_row(0.01 * k, float(t), 8.89)['eir']['COP'], 0.01 * k) for k in range(5, 101)]
            ks.append(max(cs)[1])
        self.assertGreaterEqual(min(ks), 0.77)
        self.assertLessEqual(max(ks), 0.95)
        c = max((dd.pl_chiller_row(0.01 * k, 26.67, 8.89)['eir']['COP'], 0.01 * k) for k in range(5, 101))[1]
        self.assertAlmostEqual(c, 0.76, delta=0.02)

    def test_raising_the_evaporator_outlet_by_1_K_raises_the_carnot_cop_by_a_few_percent_to_more_than_two_tenths(self):
        loads, tcons = self.LOADS, list(range(13, 27))
        pct = {(t, f): dd.pl_eva_sens(f, float(t)) for t in tcons for f in loads}
        cm = [v['carnot'] for v in pct.values()]
        self.assertGreater(min(cm), 4.0)
        self.assertLess(min(cm), 5.0)
        self.assertGreater(max(cm), 20.0)            # 2 割を超える（「2 割ほど」では足りない）
        for t in tcons:
            self.assertTrue(falling([pct[(t, f)]['carnot'] for f in loads]))
        for f in loads:
            self.assertTrue(falling([pct[(t, f)]['carnot'] for t in tcons]))
        for t in range(13, 18):
            for f in loads:
                self.assertGreater(pct[(t, f)]['eir'], 0.0, (t, f))
        for t in (24, 25, 26):
            for f in (0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.65, 0.7):
                self.assertLess(pct[(t, f)]['eir'], 0.0, (t, f))
        self.has('冷水の出口温度を 8.89 ℃ から 1 K 上げると、カルノー形の COP は選べるどの条件でも数 % から 2 割を超えるまで上がる')
        self.has('冷水の出口を 8.89 ℃ から 1 K 上げたときの COP の変化')
        self.lacks('数 % から 2 割ほど上がる')

    def test_the_reversal_of_the_cold_condenser_range_depends_on_the_outlet_and_reaches_0_65_at_8_89(self):
        with REC.open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        rev = {}
        for r in rows:
            if r['grid'] == 'fine_0.01' and r['reversal'] == 'True':
                rev.setdefault(float(r['t_set_c']), []).append(float(r['flow_fraction']))
        self.assertAlmostEqual(max(rev[8.89]), 0.65, places=9)
        self.assertAlmostEqual(min(rev[8.89]), 0.10, places=9)           # 0.10〜0.14 でも逆（上がり方は 0.2 % ほどと小さい）
        self.assertEqual(sorted(rev[8.89]), [round(0.01 * k, 2) for k in range(10, 66)])
        for k in range(15, 66):
            self.assertIn(round(0.01 * k, 2), rev[8.89])                   # 「0.15〜0.65 で成り立たない」は全部の点で逆
        for k in range(66, 101):
            self.assertNotIn(round(0.01 * k, 2), rev[8.89])
        self.has('冷水の出口 8.89 ℃ の負荷 0.15〜0.65 で成り立たない')
        self.lacks('負荷 0.15〜0.60 で成り立たない')
        for t in range(13, 27):
            for ts in (7.22, 8.89, 10.0, 12.78):
                for f in (0.2, 0.5, 1.0):
                    self.assertGreater(dd.pl_chiller_row(f, float(t), ts)['carnot']['COP'], dd.pl_chiller_row(f, float(t + 1), ts)['carnot']['COP'])
        self.assertTrue(26 < 26.67)

    def test_the_carnot_cop_never_reverses_with_the_condenser_temperature(self):
        for ts in self.SETS:
            for f in self.LOADS:
                cs = [dd.pl_chiller_row(f, 12.78 + 0.1 * i, ts)['carnot']['COP'] for i in range(140)]
                self.assertTrue(falling(cs), (ts, f))

    def test_the_chiller_cannot_carry_some_flows_and_prints_nan_only_at_12_78(self):
        nan = [(ts, t, f) for ts in self.SETS for t in range(13, 27) for f in self.LOADS if math.isnan(dd.pl_chiller_row(f, float(t), ts)['eir']['COP'])]
        self.assertEqual(len(nan), 7)
        self.assertEqual({n[0] for n in nan}, {12.78})
        self.assertTrue(all(n[1] <= 15 and n[2] >= 0.85 for n in nan))
        self.has('冷水の出口 12.78 ℃ で冷却水が低く負荷が大きいと、チラーがその流量を運べず、値は nan と出る')

    def test_the_tower_equations_agree_at_the_design_point_only_for_the_design_inlet_temperature(self):
        wbs = [0.5 * x for x in range(10, 53)]
        coarse = (6.0, 10.0, 14.0, 18.0, 21.0, 23.0, 26.0)
        for t_in, holds in ((33.52, True), (30.0, False), (38.0, False)):
            rows = [(wb, dd.pl_tower_row(wb, t_in)) for wb in coarse]
            below = all(r['york'] > r['fixed'] and r['merkel'] > r['fixed'] for wb, r in rows if wb < 22.0)
            above = all(r['york'] < r['fixed'] for wb, r in rows if wb > 22.0)
            self.assertEqual(below and above, holds, t_in)
        r = dd.pl_tower_row(22.0, 33.52)
        self.assertAlmostEqual(r['york'], r['fixed'], delta=0.01)
        self.assertAlmostEqual(r['merkel'], r['fixed'], delta=0.01)
        self.assertLessEqual(max(abs(dd.pl_tower_row(wb, 33.52)['merkel'] - dd.pl_tower_row(wb, 33.52)['york']) for wb in wbs), 0.5)
        self.assertGreater(max(abs(dd.pl_tower_row(wb, 30.0)['merkel'] - dd.pl_tower_row(wb, 30.0)['york']) for wb in (6.0, 10.0, 14.0, 18.0, 22.0, 26.0)), 0.5)
        self.has('入口水 33.52 ℃（設計）では、York の式は設計点（湿球 22 ℃）で固定アプローチと一致し')
        self.lacks('York の式は、設計点（湿球 22 ℃）で固定アプローチと一致し')

    def test_the_fan_at_signal_0_5_is_below_the_cube_law(self):
        r = dd.pl_tower_row(15.0, 34.0, 0.5, 0.75)
        self.assertLess(r['p_fan'], r['p_fan_cube'])

    def test_the_ice_claims(self):
        for t in range(5, 16):
            for d in range(1, 5):
                for m in (0.2, 0.6, 1.0, 1.4, 2.0):
                    soc = [0.05 * i for i in range(1, 20)]
                    ch = [dd.pl_ice_row('charge', s, -float(t), float(d), m) for s in soc]
                    mel = [dd.pl_ice_row('melt', s, float(t), float(d), m) for s in soc]
                    self.assertTrue(nonincreasing([c['q'] for c in ch]), (t, d, m))
                    self.assertTrue(nonincreasing([c['q'] for c in ch if c['q'] < c['cap'] - 1e-6]))
                    self.assertTrue(all(b >= a - 1e-9 for a, b in zip([abs(x['q']) for x in mel], [abs(x['q']) for x in mel][1:])), (t, d, m))
        zero = [dd.pl_ice_row('charge', 0.95, -5.0, float(d), m)['q'] for d in range(1, 5) for m in (0.2, 1.0, 2.0)]
        self.assertTrue(all(abs(q) < 1e-9 for q in zero))
        self.has('氷槽の充電の熱流量は、上限に当たる間を除いて SOC が増えると減り')

    def test_the_day_claims(self):
        sets = (18, 22, 25, 26, 27, 30, 32)
        py = {s: dd.pl_day(s, False) for s in sets}
        om = {s: dd.pl_omc_day(dd.PL_TAGS[s]) for s in dd.PL_SETPOINTS}
        vr = {s: dd.pl_day(s, True) for s in sets}
        for series in ([py[s]['total'] for s in sets], [om[s]['total'] for s in sets], [vr[s]['total'] for s in sets]):
            self.assertTrue(falling(series[:sets.index(30) + 1]))
            self.assertGreater(series[-1], series[-2])
        self.assertTrue(falling([py[s]['P_fan'] for s in sets]))
        self.assertTrue(falling([om[s]['EFan_kWh'] for s in dd.PL_SETPOINTS]))
        for s in sets:
            self.assertLess(py[s]['cop_plant'], py[s]['cop_chiller'])
            self.assertLess(om[s]['cop_plant'], om[s]['cop_chiller'])
            self.assertLess(vr[s]['P_chw'], py[s]['P_chw'])
            self.assertLess(vr[s]['total'], py[s]['total'])
        # 冷水ポンプの熱を足さないぶん、omc のチラーの電力は 25 ℃ までの設定で 0.8 % ほど高い。26 ℃ 以上はその大きさにならない
        for s in sets:
            r = 100.0 * (om[s]['EChi_kWh'] / py[s]['P_chi'] - 1.0)
            if s <= 25:
                self.assertTrue(0.7 < r < 1.0, (s, r))
            else:
                self.assertGreater(abs(r - 0.8), 0.25, (s, r))
        self.has('塔の出口温度の設定が 25 ℃ までは、omc はそのぶんチラーの電力が 0.8 % ほど高い。26 ℃ 以上では、この差はその大きさにならない')
        self.lacks('（omc はそのぶん、チラーの電力が 0.8 % 高い）')

    def test_the_condenser_water_is_inside_the_record_range_up_to_a_set_point_of_26(self):
        shape, wb = pln.day_profile()
        top = {}
        for s in (24, 26, 27):
            top[s] = max(pln.plant_hour(*pln.profile_at((i + 0.5) * 1800.0, shape, wb)[:2], float(s), 8.89, False)['T_con'] for i in range(48))
        for s in (24, 26):
            self.assertLessEqual(top[s], 26.67, s)
        for s in (27,):
            self.assertGreater(top[s], 26.67, s)
        self.has('27 ℃ 以上の設定は、冷却水が記録の範囲（26.67 ℃ まで）を超える外挿')
        self.lacks('28 ℃ 以上の設定は、冷却水が記録の範囲')

    def test_the_fan_power_at_a_stuck_signal_is_an_upper_bound(self):
        # 設定が高い（信号 0.3 に張り付く）と、Python のファンの電力は omc の記録より大きい。設定が低い（張り付かない）側では、その向きの関係は無い
        for s in (24, 25, 26, 27, 28, 30, 32):
            self.assertGreater(dd.pl_day(s, False)['P_fan'], dd.pl_omc_day(dd.PL_TAGS[s])['EFan_kWh'], s)
        self.assertLess(dd.pl_day(18, False)['P_fan'], dd.pl_omc_day(dd.PL_TAGS[18])['EFan_kWh'])
        self.has('そのときのファンの電力は、実際より大きい側の値（上限）になる')
        self.lacks('そのときのファンの電力は上限になる')

    def test_the_staging_claims(self):
        cap = {t: dd.pl_staging_cap(float(t)) for t in range(13, 27)}
        self.assertGreater(len(set(cap.values())), 3)
        for pumps in (True, False):
            for t in range(13, 27):
                for kw in range(20, 681, 20):
                    r = dd.pl_staging_row(float(kw), float(t), pumps)
                    self.assertIsNotNone(r['two'], (kw, t))                     # 2 台の側は「運べない」と出ない
                    if r['one'] is None:
                        self.assertIsNone(r['ratio'])
                        self.assertGreater(kw, cap[t])
                    else:
                        self.assertGreaterEqual(r['ratio'], 1.0 - 1e-9, (kw, t, pumps))
        self.has('1 台が運べない負荷は、1 台の電力が「1 台では運べない」と出て、2 台 ÷ 1 台は「—」になる')
        self.lacks('2 台のうち 1 台が運べない負荷は「1 台では運べない」と出る')

    def test_the_processing_time_sentence_has_no_machine_specific_number(self):
        self.lacks('1 つが 0.7 秒ほど')
        self.has('（1 つは数秒ほど。図の 11 点は初めの切り替えで十数秒）')


if __name__ == '__main__':
    unittest.main()
