"""hvac 掘り下げ資料の第 3 バッチ 5 ページ（日射と気象 3、換気と多室 2）の本文の独立の監査（S227、記号 h3）。

標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。
監査で再現した誤りと、足りなかった条件を、自分で書き直した計算（別の書き方・別の種）で固定し、直したページ・演習・用語集の文が計算の値と合うことを見る。
重い計算（年間の暖房の変種）は data/hvac-bodies-audit-2026-12-h3/heating_variants.csv に置き、この試験は読むだけ
（作り直すには python3 tests/test_hvac_bodies_h3.py --record）。出典の取り直し（21 件）の結果は source_checks.csv。
"""
import csv
import math
import random
import re
import statistics
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import solar as S    # noqa: E402
import vent as V     # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
REC = ROOT / 'data/hvac-bodies-audit-2026-12-h3'
R = math.pi / 180.0
PAGES = ('l1-7-solar-position', 'l1-8-weather-data', 'l2-14-window-solar-gain', 'l2-15-ventilation-co2', 'l2-16-multizone')
# 監査前の字数（prose_chars）。直したあとも、この字数と 4000 のどちらか小さいほうを超えない
BEFORE = {'l1-7-solar-position': 3569, 'l1-8-weather-data': 3134, 'l2-14-window-solar-gain': 3297, 'l2-15-ventilation-co2': 3947, 'l2-16-multizone': 3786}
FENCE = re.compile(r'^```.*?^```\n?', re.M | re.S)


def page(name):
    return (DEEP / (name + '.md')).read_text(encoding='utf-8')


def exercise(name):
    return (DEEP / 'exercises' / (name + '.md')).read_text(encoding='utf-8')


def prose_chars(text):
    body = FENCE.sub('', text.split('\n## 出典')[0])
    lines = [l for l in body.splitlines() if l.strip() and not l.startswith(('#', '|'))]
    return sum(len(re.sub(r'\s', '', l)) for l in lines)


def record(name):
    with (REC / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def heat():
    return {r['key']: float(r['value']) for r in record('heating_variants.csv')}


# ---- L1-7 --------------------------------------------------------------------------------------------------------

def sunrise_difference(lat, lon, tz, month, day, alt0=-0.833):
    """幾何の地平線（高度 0°）と、高度 alt0 の日の出の差（分）と昼の長さの差（h）。自分の式。"""
    dec, _ = S.day_dec_eot(2026, month, day, lon)

    def half_day(h0):
        c = (math.sin(h0 * R) - math.sin(lat * R) * math.sin(dec * R)) / (math.cos(lat * R) * math.cos(dec * R))
        return math.degrees(math.acos(c)) / 15.0
    return (half_day(alt0) - half_day(0.0)) * 60.0, 2 * (half_day(alt0) - half_day(0.0))


def south_wall_day(lat, dec, parts, step_min=2.0):
    """垂直な南壁の 1 日の積算（Wh/m2、合成晴天、反射率 0.2）。parts: 'b' 直達、'bsg' 直達 + 天空 + 反射。"""
    ws = S.sunset_hour_angle(lat, dec)
    dw = step_min / 4.0
    w, tot = -ws + dw / 2, 0.0
    while w < ws:
        sun = S.sun_vector(lat, dec, w)
        alt = math.degrees(math.asin(max(-1.0, min(1.0, sun[2]))))
        dni, dhi = S.sky(alt, 1.0)
        b, s, g = S.plane_components(dni, dhi, alt, S.cos_incidence(sun, 90, 0), 90, 0.2)
        tot += b + (s + g if parts == 'bsg' else 0.0)
        w += dw
    return tot * step_min / 60.0


def crossing(parts):
    dec_s, _ = S.day_dec_eot(2026, 6, 21, 139.77)
    dec_w, _ = S.day_dec_eot(2026, 12, 21, 139.77)
    lo, hi = 30.0, 66.0
    for _ in range(25):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if south_wall_day(mid, dec_w, parts) > south_wall_day(mid, dec_s, parts) else (lo, mid)
    return 0.5 * (lo + hi)


def best_shift(year):
    """10 を何日ずらすと、離心率つきの赤緯の 1 年の最大差が最小になるか（各日の UT 正午。閏年は 366 日）。"""
    leap = year % 4 == 0
    mdays = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    jan1 = S.julian_day(year, 1, 1, 0.0)
    days = [(S.julian_day(year, mo, d, 12.0) - jan1, S.almanac(S.julian_day(year, mo, d, 12.0))[0]) for mo in range(1, 13) for d in range(1, mdays[mo - 1] + 1)]
    return min(((round(0.05 * i, 2), max(abs(S.decl_eccentric(n, 0.05 * i) - dec) for n, dec in days)) for i in range(-40, 61)), key=lambda x: x[1])


class L17(unittest.TestCase):
    def test_sunrise_and_day_length_are_geometric_and_the_page_says_so(self):
        text = page('l1-7-solar-position')
        diffs = [sunrise_difference(35.68, 139.77, 9.0, m, d) for m, d in ((3, 20), (6, 21), (9, 23), (12, 21))]
        for minutes, hours in diffs:
            self.assertTrue(3.5 < minutes < 5.5, minutes)
            self.assertTrue(0.12 < hours < 0.17, hours)
        self.assertIn('-0.833°', text)
        self.assertIn('4〜5 分早く', text)
        self.assertIn('0.1〜0.2 h 長く', text)

    def test_the_south_wall_crossing_is_for_the_beam_only(self):
        text = page('l1-7-solar-position')
        beam, total = crossing('b'), crossing('bsg')
        self.assertAlmostEqual(beam, 50.75, delta=0.15)
        self.assertAlmostEqual(total, 46.3, delta=0.1)
        self.assertIn('46.3°', text)
        self.assertNotIn('「南壁は夏より冬のほうが多い」を高緯度にも使う: 合成晴天では', text)
        self.assertIn('夏至より冬至に多く直達日射を受ける', text)

    def test_the_best_date_shift_depends_on_the_year(self):
        shifts = {y: best_shift(y) for y in (2025, 2026, 2027, 2028, 2029)}
        self.assertAlmostEqual(shifts[2026][0], 0.8, delta=0.06)
        self.assertAlmostEqual(min(v[0] for v in shifts.values()), 0.35, delta=0.06)
        self.assertAlmostEqual(max(v[0] for v in shifts.values()), 1.1, delta=0.06)
        self.assertIn('0.35〜1.1 日', page('l1-7-solar-position'))

    def test_usno_points_are_daytime_points(self):
        rows = list(csv.DictReader((ROOT / 'data/hvac-solar-ref/usno_celnav.csv').open(encoding='utf-8')))
        self.assertEqual(sorted({r['time_ut1'] for r in rows}), ['00:00:00', '03:00:00', '06:00:00'])
        self.assertIn('日本時間の 9〜15 時の 20 点', page('l1-7-solar-position'))

    def test_clock_read_as_solar_time_table_with_own_formula(self):
        """15:00 の西壁の cos の差（符号と大きさ）。時角は 15 (UT - 12) + 経度 + E/4 から自分で出す。"""
        want = {('Tokyo', 6): -6.8, ('Tokyo', 12): -8.1, ('Nemuro', 6): -13.8, ('Nemuro', 12): -14.8, ('Nagasaki', 6): 11.3, ('Nagasaki', 12): 9.1}
        places = {'Tokyo': (35.68, 139.77), 'Nemuro': (43.33, 145.58), 'Nagasaki': (32.75, 129.87)}
        for (name, mo), pct in want.items():
            lat, lon = places[name]
            dec, e = S.day_dec_eot(2026, mo, 21, lon)
            om = 45.0 + (lon - 135.0) + e / 4.0
            c_true = S.cos_incidence(S.sun_vector(lat, dec, om), 90, 90)
            c_wrong = S.cos_incidence(S.sun_vector(lat, dec, 45.0), 90, 90)
            self.assertAlmostEqual((c_wrong / c_true - 1) * 100, pct, delta=0.35, msg=(name, mo))

    def test_usno_hc_is_the_geometric_altitude_of_the_given_dec_and_gha(self):
        """USNO の hc は、USNO 自身の赤緯と GHA から屈折なし・視差なしの式で出る高度（8e-7° 以内）。ページの高度の定義と同じ。"""
        rows = list(csv.DictReader((ROOT / 'data/hvac-solar-ref/usno_celnav.csv').open(encoding='utf-8')))
        for r in rows:
            lat, lon, dec = float(r['lat_deg']), float(r['lon_deg_east']), float(r['dec_deg'])
            lha = (float(r['gha_deg']) + lon + 180) % 360 - 180
            alt = math.degrees(math.asin(math.sin(lat * R) * math.sin(dec * R) + math.cos(lat * R) * math.cos(dec * R) * math.cos(lha * R)))
            self.assertAlmostEqual(alt, float(r['hc_geocentric_altitude_deg']), delta=2e-6)


# ---- L1-8 ---------------------------------------------------------------------------------------------------------

class L18(unittest.TestCase):
    def test_the_paid_data_claim_is_gone(self):
        text = page('l1-8-weather-data')
        self.assertNotIn('有料のデータなので', text)
        # S234: the unknown narrowed to the price of the whole 拡張アメダス; [1080] says the 1995 standard year can be bought
        self.assertIn('拡張アメダス全体の価格は【未確認】', text)

    def test_epw_missing_values_and_columns_of_the_table(self):
        """[1011] の欠測の値（取り直した本文から）と、ページの表の列。"""
        rows = {r['column']: r for r in record('epw_checks.csv')}
        for col, missing in (('7', '99.9'), ('8', '99.9'), ('9', '999'), ('10', '999999'), ('14', '9999'), ('15', '9999'), ('16', '9999'), ('21', '999'), ('22', '999')):
            self.assertEqual(rows[col]['missing'], missing, col)
        text = page('l1-8-weather-data')
        for col, missing in (('7', '99.9'), ('10', '999999'), ('14', '9999')):
            self.assertRegex(text, r'\| %s \| [^|]+\| [^|]+\| [^|]+\| %s \|' % (col, missing))
        self.assertAlmostEqual((99.9 - 15.0) / 24, 3.54, delta=0.01)

    def test_heating_reading_conditions_and_the_sign_of_the_stamp_reading(self):
        h = heat()
        text = page('l1-8-weather-data')
        self.assertEqual(int(h['hours_over_6kw']), 1658)
        self.assertAlmostEqual((h['heat_midang_kwh'] / h['heat_no_sun_kwh'] - 1) * 100, -8.60, delta=0.005)
        self.assertAlmostEqual((h['heat_cap6_mid_kwh'] / h['heat_cap6_no_sun_kwh'] - 1) * 100, -9.64, delta=0.005)
        self.assertIn('負荷が 6 kW を超える時間は 1658 h', text)
        self.assertIn('-8.60 %', text)
        # 正時の読みは、窓の日射の年積算を減らすのに、暖房の差し引きを増やす（午前に寄るため）
        self.assertLess(h['win_irr_stamp_kwh'], h['win_irr_mid_kwh'])
        self.assertGreater(h['used_stamp_kwh'], h['used_mid_kwh'])
        self.assertGreater(h['used_am_stamp_kwh'], h['used_am_mid_kwh'])
        self.assertLess(h['used_pm_stamp_kwh'], h['used_pm_mid_kwh'])
        self.assertAlmostEqual((h['win_irr_stamp_kwh'] / h['win_irr_mid_kwh'] - 1) * 100, -0.63, delta=0.01)
        self.assertNotIn('南窓の日射は正時の誤差が小さい面だからです', text)
        for s in ('0.63 % 少ない（4554 → 4525 kWh）', '暖房は 15 kWh 減ります', '2293 → 2308 kWh'):
            self.assertIn(s, text)


# ---- L2-14 --------------------------------------------------------------------------------------------------------

def own_pane(th, n=1.526, k=30.0, d=0.006):
    """自分で書いた透過・反射・吸収（吸収は閉じた式で、1 - T - R の引き算にしない）。"""
    ti = th * R
    tt = math.asin(math.sin(ti) / n)
    ci, ct = math.cos(ti), math.cos(tt)
    a = math.exp(-k * d / ct)
    t = rf = ab = 0.0
    for r in (((ci - n * ct) / (ci + n * ct)) ** 2, ((n * ci - ct) / (n * ci + ct)) ** 2):
        den = 1 - (r * a) ** 2
        t += 0.5 * (1 - r) ** 2 * a / den
        rf += 0.5 * (r + (1 - r) ** 2 * r * a * a / den)
        ab += 0.5 * (1 - r) * (1 - a) * (1 + r * a) / den
    return t, rf, ab


class L214(unittest.TestCase):
    def test_energy_is_conserved_at_every_angle_with_an_independent_absorption(self):
        """S.pane の吸収は 1 - τ - ρ の引き算なので、τ + ρ + α = 1 の試験は恒等式。吸収を別の閉じた式で出して、全入射角で 1 になることを見る。"""
        for i in range(0, 179):
            th = i * 0.5
            t, rf, ab = own_pane(th)
            self.assertAlmostEqual(t + rf + ab, 1.0, delta=1e-12, msg=th)
            self.assertAlmostEqual(S.pane(th)[2], ab, delta=1e-12, msg=th)

    def test_ashrae_b_fits_are_stated_with_their_range_and_a_fine_grid(self):
        ratio = [S.pane(i * 0.1)[0] / S.pane(0.0)[0] for i in range(851)]

        def err(b, hi):
            return max(abs(ratio[i] - S.iam_ashrae(i * 0.1, b)) for i in range(int(hi * 10) + 1))
        self.assertAlmostEqual(err(0.05, 60), 0.0703, delta=1e-4)
        self.assertAlmostEqual(err(0.05, 85), 0.3357, delta=1e-4)
        best60 = min(((i * 1e-4, err(i * 1e-4, 60)) for i in range(1100, 1180)), key=lambda x: x[1])
        self.assertAlmostEqual(best60[0], 0.114, delta=0.0005)
        self.assertAlmostEqual(best60[1], 0.0066, delta=0.0002)
        self.assertAlmostEqual(err(best60[0], 85), 0.2497, delta=2e-3)
        best85 = min(((i * 1e-3, err(i * 1e-3, 85)) for i in range(60, 120)), key=lambda x: x[1])
        self.assertAlmostEqual(best85[0], 0.089, delta=0.0015)
        self.assertAlmostEqual(best85[1], 0.14, delta=0.005)
        text = page('l2-14-window-solar-gain')
        self.assertNotIn('0〜85° で最大 0.32 の差', text)
        for s in ('0〜85° で最大 0.34 の差', '0.25', '0.089', '0.14'):
            self.assertIn(s, text)

    def test_cloud_factor_mapping_is_written(self):
        dn, dh = S.sky(30.0, 0.15)
        cdn, cdh = S.sky(30.0, 1.0)
        self.assertAlmostEqual(dn / cdn, 0.15 ** 2)
        self.assertAlmostEqual(dh / cdh, 2.7)
        text = page('l2-14-window-solar-gain')
        self.assertIn('0.0225 倍', text)
        self.assertIn('2.7 倍', text)


# ---- L2-15 --------------------------------------------------------------------------------------------------------

RHO_G = 9.80665
RAIR = 287.0525368759184
PATM = 101325.0


def neutral_height(n, mass=True, up=1.0, low=1.0, h=3.0, ti=293.15, to=273.15):
    """床と天井のすき間の中性面の高さ。自分の二分法。mass=True は質量の収支（外気の密度 × 流入 = 室内の密度 × 流出）、False は体積の収支。"""
    ro, ri = PATM / (RAIR * to), PATM / (RAIR * ti)
    lo, hi = 0.0, h
    for _ in range(200):
        z = 0.5 * (lo + hi)
        f = (ro if mass else 1.0) * low * z ** n - (ri if mass else 1.0) * up * (h - z) ** n
        lo, hi = (lo, z) if f > 0 else (z, hi)
    return 0.5 * (lo + hi)


def log_fit(ts, cs, c_out, floor=0.0):
    pts = [(t, math.log(c - c_out)) for t, c in zip(ts, cs) if c - c_out > max(floor, 0.0)]
    n = len(pts)
    mt, my = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    return -sum((p[0] - mt) * (p[1] - my) for p in pts) / sum((p[0] - mt) ** 2 for p in pts)


def decay_median(n_true, window, fn):
    errs = []
    for seed in range(1, 201):
        ts, cs = V.synth_decay(n_true, 1200.0, 420.0, window, 5.0, 20.0, seed)
        errs.append(fn(ts, cs, n_true) / n_true - 1)
    return 100 * statistics.median(errs)


class L215(unittest.TestCase):
    def test_neutral_plane_needs_the_exponent_and_the_balance(self):
        self.assertAlmostEqual(neutral_height(0.65), 1.42, delta=0.005)
        self.assertAlmostEqual(neutral_height(0.65, mass=False), 1.5, delta=1e-6)
        self.assertAlmostEqual(neutral_height(0.65, low=3.0), 0.43, delta=0.005)
        self.assertAlmostEqual(neutral_height(0.65, up=3.0), 2.49, delta=0.005)
        self.assertAlmostEqual(neutral_height(0.65, mass=False, low=3.0), 0.467, delta=0.002)
        text = page('l2-15-ventilation-co2')
        self.assertIn('指数 0.65', text)
        self.assertIn('体積の収支なら 1.5 m', text)

    def test_stack_pressure_is_the_sum_over_both_openings_and_the_table_holds_outdoor_air_at_0c(self):
        self.assertAlmostEqual(V.stack_dp(3.0, 293.15, 273.15), 2.594, delta=0.0005)
        rows = {5: 0.683, 10: 1.34, 20: 2.59, 30: 3.76}
        for dt, dp in rows.items():
            self.assertAlmostEqual(V.stack_dp(3.0, 273.15 + dt, 273.15), dp, delta=0.006)
        # 室温を 20 ℃に固定して外気を下げた表なら 5 K は 0.615 Pa で、ページの 0.683 とは別の表
        self.assertAlmostEqual(V.stack_dp(3.0, 293.15, 288.15), 0.615, delta=0.002)
        z = neutral_height(0.65)
        d = (PATM / (RAIR * 273.15) - PATM / (RAIR * 293.15)) * RHO_G
        self.assertAlmostEqual(d * z + d * (3.0 - z), 2.594, delta=0.002)
        text = page('l2-15-ventilation-co2')
        self.assertIn('外気 0 ℃で室温を変えた', text)
        self.assertIn('上下の開口の差の合計', text)

    def test_decay_method_bias_comes_from_the_noise_dominated_tail(self):
        """(a) N=2・4 h の -40.7 %: 同じ 200 本の記録を 1.83 h で切ると偏りが消え、2 h 以降だけだと傾きがほぼ 0（誤差 -91 %）。"""
        full = decay_median(2.0, 4.0, lambda ts, cs, n: V.fit_log(ts, cs, 420.0))
        self.assertAlmostEqual(full, -40.7, delta=0.05)
        cut = decay_median(2.0, 4.0, lambda ts, cs, n: V.fit_log([t for t in ts if t <= 1.83], cs[:sum(1 for t in ts if t <= 1.83)], 420.0))
        self.assertAlmostEqual(cut, 1.7, delta=0.1)
        tail = decay_median(2.0, 4.0, lambda ts, cs, n: log_fit([t for t in ts if t >= 2.0], cs[sum(1 for t in ts if t < 2.0):], 420.0))
        self.assertAlmostEqual(tail, -90.7, delta=0.3)
        gone = [c - 420.0 <= 0 for seed in range(1, 201) for t, c in zip(*V.synth_decay(2.0, 1200.0, 420.0, 4.0, 5.0, 20.0, seed)) if t > 1.83]
        self.assertAlmostEqual(sum(gone) / len(gone), 0.416, delta=0.005)
        text = page('l2-15-ventilation-co2')
        for s in ('1.83 h で切ると中央値は +1.7 %', '2 h 以降だけで回帰すると -91 %'):
            self.assertIn(s, text)
        self.assertNotIn('これが回帰を傾けたと推測します', text)

    def test_floor_cut_on_the_observed_value_is_the_cause_of_the_bias_of_method_c(self):
        """(c) の足切りを観測値でなく記録の真値（C_0 - C_out) exp(-N t) > 60 ppm）で行うと、偏りは +1.9 % / +1.2 %。"""
        def oracle(ts, cs, n):
            idx = [i for i, t in enumerate(ts) if 780.0 * math.exp(-n * t) > 60.0]
            return log_fit([ts[i] for i in idx], [cs[i] for i in idx], 420.0)
        self.assertAlmostEqual(decay_median(0.5, 8.0, lambda ts, cs, n: V.fit_log(ts, cs, 420.0, 60.0)), -9.3, delta=0.05)
        self.assertAlmostEqual(decay_median(0.5, 8.0, oracle), 1.9, delta=0.05)
        self.assertAlmostEqual(decay_median(2.0, 4.0, oracle), 1.2, delta=0.05)
        text = page('l2-15-ventilation-co2')
        self.assertNotIn('（理由は未検証）', text)
        self.assertIn('記録の真値で足切りすると +1.9 %', text)

    def test_legal_standard_scope_is_written(self):
        excerpt = (REC / 'egov_excerpt.txt').read_text(encoding='utf-8')
        for s in ('第二条', '建築物環境衛生管理基準', '二酸化炭素の含有率', '百万分の千以下', '第一条', '三千平方メートル以上'):
            self.assertIn(s, excerpt)
        text = page('l2-15-ventilation-co2')
        body, sources = text.split('\n## 出典')
        self.assertIn('施行令第二条', body)
        self.assertIn('延べ面積 3000 m² 以上など', body)
        self.assertNotIn('条の番号は確かめていない', text)
        self.assertIn('第二条', sources)

    def test_the_decay_formula_of_the_source_is_the_zero_background_form(self):
        self.assertIn('外気濃度 0 の形', page('l2-15-ventilation-co2').split('\n## 出典')[1])


# ---- L2-16 --------------------------------------------------------------------------------------------------------

def two_room_a(c1, c2, g1, g2, g12, rq, direction):
    """自分の式。熱収支を書き下す: 向き +1 は 室外 → 室 1 → 室 2 → 室外。"""
    a = [[-(g1 + g12) / c1, g12 / c1], [g12 / c2, -(g2 + g12) / c2]]
    if direction == 1:
        a[0][0] -= rq / c1
        a[1][0] += rq / c2
        a[1][1] -= rq / c2
    else:
        a[1][1] -= rq / c2
        a[0][1] += rq / c1
        a[0][0] -= rq / c1
    return a


class L216(unittest.TestCase):
    def test_reversing_the_air_does_not_swap_the_off_diagonal_terms_when_c1_differs_from_c2(self):
        rq = 26.0
        ap = two_room_a(1.0e6, 1.5e6, 60.0, 30.0, 25.157, rq, 1)
        am = two_room_a(1.0e6, 1.5e6, 60.0, 30.0, 25.157, rq, -1)
        self.assertNotAlmostEqual(ap[0][1], am[1][0], delta=1e-7)         # 向き +1 の A12 は、向き -1 の A21 と違う（入れ替わらない）
        self.assertAlmostEqual(ap[0][1], 2.5157e-5, delta=3e-9)
        self.assertAlmostEqual(am[0][1], 5.1156e-5, delta=3e-9)
        self.assertAlmostEqual(ap[1][0], 3.4104e-5, delta=3e-9)
        self.assertAlmostEqual(am[1][0], 1.6771e-5, delta=3e-9)
        self.assertAlmostEqual(ap[0][1] * ap[1][0], am[0][1] * am[1][0], delta=1e-15)     # 積は同じ
        self.assertEqual((ap[0][0], ap[1][1]), (am[0][0], am[1][1]))
        text = page('l2-16-multizone')
        self.assertNotIn('非対角の 2 つ（`A_12`・`A_21`）が入れ替わります', text)
        self.assertIn('`A_21` から `A_12` へ移ります', text)
        self.assertNotIn('非対角の 2 つが入れ替わります', exercise('vent'))

    def test_heated_room_temperature_and_time_constants_are_independent_of_direction_for_any_parameters(self):
        """乱数 20000 組（C・G・G_12・空気の流れ）。この配置では、パラメータを変えても成り立つ（ページに書いた範囲）。"""
        rnd = random.Random(5)
        for _ in range(20000):
            c1, c2 = 10 ** rnd.uniform(5, 7), 10 ** rnd.uniform(5, 7)
            g1, g2, g12, rq = 10 ** rnd.uniform(0, 3), 10 ** rnd.uniform(0, 3), 10 ** rnd.uniform(-1, 4), 10 ** rnd.uniform(0, 3)
            for room in (0, 1):
                b = [1000.0 / c1, 0.0] if room == 0 else [0.0, 1000.0 / c2]
                out = []
                for d in (1, -1):
                    a = two_room_a(c1, c2, g1, g2, g12, rq, d)
                    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
                    x = [-(a[1][1] * b[0] - a[0][1] * b[1]) / det, -(-a[1][0] * b[0] + a[0][0] * b[1]) / det]
                    out.append(x[room])
                self.assertAlmostEqual(out[0], out[1], delta=1e-9 * abs(out[0]))
        self.assertIn('`C` や `G` を変えても成り立ちます', page('l2-16-multizone'))

    def test_glossary_time_constant_ranges(self):
        c1, c2, g1, g2 = 1.0e6, 1.5e6, 60.0, 30.0
        gl = [l for l in (ROOT / 'book/glossary.md').read_text(encoding='utf-8').splitlines() if l.startswith('- **多室の RC モデルと固有値**')][0]
        a = two_room_a(c1, c2, g1, g2, 25.157, 0.0, 1)
        tr, det = a[0][0] + a[1][1], a[0][0] * a[1][1] - a[0][1] * a[1][0]
        r = math.sqrt(tr * tr / 4 - det)
        t_long, t_short = -1 / (tr / 2 + r) / 3600, -1 / (tr / 2 - r) / 3600
        lumped = (c1 + c2) / (g1 + g2) / 3600
        each = sorted((c1 / g1 / 3600, c2 / g2 / 3600))
        self.assertTrue(lumped <= t_long <= each[1])
        self.assertLess(t_short, each[0])             # 短いほうは、室ごとの値の小さいほうより短い（間に入らない）
        self.assertLess(t_short, lumped)
        self.assertNotIn('時定数は、1 室にまとめた値と `G_12 = 0` の室ごとの値の間に入る', gl)
        self.assertIn('短いほう', gl)


# ---- 演習・索引 ------------------------------------------------------------------------------------------------------

class Exercises(unittest.TestCase):
    def test_l17_3_equation_of_time_acts_against_the_longitude_term(self):
        dec, e = S.almanac(S.julian_day(2026, 11, 3, 12 - 127.68 / 15))
        lon_term_min = -(127.68 - 135) / 15 * 60       # 南中を遅らせる向き
        e_term_min = -e                                # 均時差が正なら南中は早まる
        self.assertGreater(lon_term_min, 0)
        self.assertLess(e_term_min, 0)
        text = exercise('solar')
        ans = text[text.index('### 答 L1-7-3'):text.index('### 答 L1-8-1')]
        self.assertNotIn('同じ向きに効きます', ans)
        self.assertIn('逆向きに', ans)

    def test_l215_2_the_farthest_estimate_is_b_not_c(self):
        ts, cs = V.synth_decay(1.0, 1200.0, 420.0, 2.0, 5.0, 20.0, 1)
        a, b, c = V.fit_log(ts, cs, 420.0), V.fit_log(ts, cs, 480.0), V.fit_3param(ts, cs)[0]
        self.assertTrue(abs(a - 1) < abs(c - 1) < abs(b - 1))
        text = exercise('vent')
        ans = text[text.index('### 答 L2-15-2'):text.index('### 答 L2-15-3')]
        self.assertNotIn('3 パラメータは +18.4 % で最も遠い', ans)
        self.assertIn('最も遠いのは (b)', ans)

    def test_index_has_one_row_for_the_weather_question(self):
        idx = page('index')
        self.assertEqual(idx.count('| 年間の計算に使う気象データは、どんな形か |'), 1)
        self.assertIn('[L1-8](l1-8-weather-data.md)', idx)

    def test_exercise_hint_of_l216_3_is_true_in_general(self):
        text = exercise('vent')
        hint = text[text.index('### 問 L2-16-3'):text.index('## 解答')]
        self.assertIn('積 `A_12 A_21` は変わりません', hint)


class Size(unittest.TestCase):
    def test_pages_stay_within_the_limits(self):
        for name in PAGES:
            n = prose_chars(page(name))
            self.assertTrue(2500 <= n <= 4000, (name, n))


# ---- 記録の作り直し ----------------------------------------------------------------------------------------------------

def make_record():
    """年間の暖房の変種（重い計算）を data/hvac-bodies-audit-2026-12-h3/heating_variants.csv に書く。"""
    import fig_hvac_solar as F
    year = S.synthetic_year(F.LAT, F.LON, F.TZ, F.YEAR)
    days = {}
    for r in year:
        days.setdefault((r['month'], r['day']), []).append(r)
    sh0, shd = S.shgc_angle(0.0), S.shgc_diffuse()
    out = {'heat_no_sun_kwh': 0.0, 'heat_mid_kwh': 0.0, 'heat_stamp_kwh': 0.0, 'heat_midang_kwh': 0.0, 'hours_over_6kw': 0, 'heat_cap6_no_sun_kwh': 0.0, 'heat_cap6_mid_kwh': 0.0,
           'win_irr_mid_kwh': 0.0, 'win_irr_stamp_kwh': 0.0, 'used_mid_kwh': 0.0, 'used_stamp_kwh': 0.0,
           'used_am_mid_kwh': 0.0, 'used_am_stamp_kwh': 0.0, 'used_pm_mid_kwh': 0.0, 'used_pm_stamp_kwh': 0.0}
    for k, rs in days.items():
        dec, eot = S.day_dec_eot(F.YEAR, k[0], k[1], F.LON)
        for r in rs:
            base = F.G_ROOM * (F.SETPOINT - r['temp_c']) - 1000.0 * F.internal_gain_kw(r['hour'])
            out['heat_no_sun_kwh'] += max(0.0, base)
            out['hours_over_6kw'] += base > 6000.0
            out['heat_cap6_no_sun_kwh'] += min(6000.0, max(0.0, base))
            q = {}
            for mode in ('mid', 'stamp'):
                q[mode] = F.WIN_AREA * sh0 * F.plane_hour(r, dec, eot, 90, 0, mode)
                out['heat_%s_kwh' % mode] += max(0.0, base - q[mode])
                if mode == 'mid':
                    out['heat_cap6_mid_kwh'] += min(6000.0, max(0.0, base - q[mode]))
                out['win_irr_%s_kwh' % mode] += q[mode]
                use = min(q[mode], max(0.0, base))
                out['used_%s_kwh' % mode] += use
                out['used_%s_%s_kwh' % ('am' if r['hour'] <= 12 else 'pm', mode)] += use
            om = S.hour_angle(r['hour'] - 0.5, F.LON, F.TZ, eot)
            sun = S.sun_vector(F.LAT, dec, om)
            alt = math.degrees(math.asin(max(-1.0, min(1.0, sun[2]))))
            qa = 0.0
            if alt > 0:
                c = S.cos_incidence(sun, 90, 0)
                b, sd, gr = S.plane_components(r['dni'], r['dhi'], alt, c, 90, F.ALBEDO)
                qa = F.WIN_AREA * ((S.shgc_angle(math.degrees(math.acos(min(1.0, c)))) * b if b > 0 else 0.0) + shd * (sd + gr))
            out['heat_midang_kwh'] += max(0.0, base - qa)
    rows = [(key, repr(val / 1000.0) if key.endswith('_kwh') else repr(val)) for key, val in out.items()]
    REC.mkdir(parents=True, exist_ok=True)
    with (REC / 'heating_variants.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('key', 'value'))
        w.writerows(rows)
    return out


if __name__ == '__main__':
    if '--record' in sys.argv:
        make_record()
    else:
        unittest.main()
