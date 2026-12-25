"""hvac 掘り下げ資料の第 5 バッチ 4 ページ（熱負荷 2、快適と国内の規準 2）と確かめる問い 12 問の本文の独立の監査（S234、記号 h5）。

標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。
監査で再現した誤りを再計算で固定し、直したページの文が再計算の値と合うことを見る。
足した記録は data/hvac-bodies-audit-2026-12-h5/（記録を作る build_h5_records.py。重い走査はその CSV を読み、軽いものはこの試験が自分で計算し直す）。
環境変数 H5_BEFORE_DIR に「<ファイル名>.before」を置いたフォルダを渡すと、直す前の本文で試験を回せる（直す前に落ちることの確認用。通常は未設定）。
"""
import csv
import math
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import comfort as K     # noqa: E402
import heatpump as HP   # noqa: E402
import loads as L       # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
REC = ROOT / 'data/hvac-bodies-audit-2026-12-h5'
BEFORE = os.environ.get('H5_BEFORE_DIR')
T0 = 273.15


def read(path):
    path = Path(path)
    if BEFORE and (Path(BEFORE) / (path.name + '.before')).is_file():
        return (Path(BEFORE) / (path.name + '.before')).read_text(encoding='utf-8')
    return path.read_text(encoding='utf-8')


def page(name):
    return read(DEEP / name)


def prose_chars(text):
    body = text.split('\n## 出典')[0]
    body = re.sub(r'^```.*?^```\n?', '', body, flags=re.M | re.S)
    lines = [ln for ln in body.splitlines() if ln.strip() and not ln.startswith(('#', '|'))]
    return sum(len(re.sub(r'\s', '', ln)) for ln in lines)


def csv_rows(name):
    with (REC / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


L19, L217, L218, L312 = 'l1-9-heat-load.md', 'l2-17-peak-load-sizing.md', 'l2-18-thermal-comfort.md', 'l3-12-domestic-codes.md'
LOADS_EX = DEEP / 'exercises/loads.md'
COMFORT_EX = DEEP / 'exercises/comfort.md'


def line_of(text, start):
    for ln in text.splitlines():
        if ln.startswith(start):
            return ln
    raise AssertionError(f'no line starts with {start!r}')


class HeatLoadL19(unittest.TestCase):
    def test_the_daily_sum_holds_in_the_periodic_state_only(self):
        r = L.room_day(L.summer_outdoor(), L.T_COOL)
        self.assertAlmostEqual(sum(r['load_s']), sum(r['gain_s']), places=6)
        row = csv_rows('first_day_mass.csv')[0]
        c, ua = L.C_MASS, L.UA_MASS
        a, th, got = math.exp(-3600.0 / (c / ua)), 0.0, 0.0
        for k in range(24):
            ss = r['rad'][k] / ua
            te = ss + (th - ss) * a
            got += r['rad'][k] - c * (te - th) / 3600.0
            th = te
        self.assertAlmostEqual(sum(r['rad']) - got, float(row['left_in_mass_wh']), places=6)
        self.assertAlmostEqual(float(row['left_in_mass_wh']), 1670.8, delta=0.1)
        text = page(L19)
        self.assertIn('同じ日が毎日くり返す周期の定常では 1 日の合計は変わらず', text)
        self.assertIn('最初の日は、放射分のうち 1671 W·h が質量に残り', text)

    def test_minus_180_and_180_are_the_same_window(self):
        a = max(L.room_day(L.summer_outdoor(), L.T_COOL, azimuth=-180.0, c_mass=1e6, ua_mass=240.0, f_sol=0.3)['load_s'])
        b = max(L.room_day(L.summer_outdoor(), L.T_COOL, azimuth=180.0, c_mass=1e6, ua_mass=240.0, f_sol=0.3)['load_s'])
        self.assertAlmostEqual(a, b, places=6)
        s = {r['grid']: r for r in csv_rows('scan_summary.csv')}
        old, new = s['grid -180..180 (25 azimuths, -180 and 180 are the same direction)'], s['grid -165..180 (24 distinct azimuths)']
        self.assertEqual((old['cases_where_mass_raises_the_peak'], old['cases']), ('63', '1500'))
        self.assertEqual((new['cases_where_mass_raises_the_peak'], new['cases']), ('49', '1440'))
        self.assertAlmostEqual(float(new['largest_ratio']), 1.029, delta=0.001)
        text = page(L19)
        self.assertIn('-165〜180°（15° 刻みの 24 通り。-180° と 180° は同じ北向き）', text)
        self.assertIn('1440 通りのうち、顕熱の最大が質量なしより大きくなったのは 49 通り', text)
        self.assertNotIn('1500 通り', text)
        self.assertNotIn('63 通り', text)
        ex = read(LOADS_EX)
        self.assertIn('1440 通りの走査で、49 通りは', ex)
        self.assertNotIn('1500 通り', ex)

    def test_why_the_mass_raises_the_peak_is_the_outdoor_temperature_not_the_internal_gain(self):
        rows = csv_rows('scan_mass.csv')
        self.assertEqual(len(rows), 49)
        self.assertEqual(sum(int(r['still_raises_without_window_sun']) for r in rows), 0)
        self.assertEqual(sum(int(r['still_raises_with_constant_outdoor_temperature']) for r in rows), 7)
        self.assertEqual(sum(int(r['still_raises_without_internal_gains']) for r in rows), 42)
        # the worst case again, live: three more room_day pairs
        worst = max(rows, key=lambda r: float(r['ratio_peak_with_mass_to_without']))
        az, f, cm, um = float(worst['azimuth_deg']), float(worst['f_solar_radiant']), float(worst['c_mass_j_per_k']), float(worst['ua_mass_w_per_k'])
        t = L.summer_outdoor()
        flat = [29.0] * 24

        def raises(tt, **kw):
            a = max(L.room_day(tt, L.T_COOL, azimuth=az, c_mass=0.0, f_sol=f, **kw)['load_s'])
            b = max(L.room_day(tt, L.T_COOL, azimuth=az, c_mass=cm, ua_mass=um, f_sol=f, **kw)['load_s'])
            return b > a + 1e-9
        self.assertTrue(raises(t))
        self.assertFalse(raises(t, area=0.0))
        self.assertEqual(raises(flat), bool(int(worst['still_raises_with_constant_outdoor_temperature'])))
        text = page(L19)
        self.assertIn('49 通りは、日射を 0 にすると 0 通り、外気温を一定にすると 7 通りに減ります', text)
        self.assertIn('遅れた日射が外気温の山と重なるためで、内部発熱を 0 にしても 42 通り残ります', text)
        self.assertNotIn('遅れた日射が外気温や内部発熱の山と重なるためと考えられますが、重なりの有無は切り分けていません', text)
        self.assertIn('窓の日射の放射の割合 0・0.3・0.7・1', text)
        self.assertIn('遅れた日射が外気温の山と重なる条件', read(LOADS_EX))
        self.assertNotIn('外気温や内部発熱の山と重なる方位・条件', read(LOADS_EX))

    def test_w_per_m2_is_per_floor_area_in_the_mistakes(self):
        self.assertIn('89.8〜152.8 W/m²（床面積あたり）', page(L19))

    def test_the_heating_design_numbers_of_the_text_hold(self):
        tw = L.winter_outdoor()
        wint = L.room_day(tw, L.T_HEAT, month=1, day=15, x_out=None)
        design = L.heating_design(min(tw))
        night = L.heating_design(min(tw), n=L.N_INF)
        self.assertAlmostEqual(design, 3321.3, delta=0.1)
        self.assertAlmostEqual(design - night, 805.0, delta=0.5)
        self.assertAlmostEqual(night + wint['load_s'][3], wint['mass'][3], delta=1e-6)
        self.assertAlmostEqual(wint['mass'][3], 70.55, delta=0.01)

    def test_the_lag_of_one_hour_is_not_an_artefact_of_the_hourly_step(self):
        # the peak of the window-only load falls one hour after the gain peak for tau 1.74 .. 13.89 h and the peak is lower the longer the time constant (checked on a fine grid)
        prev = None
        for i in range(0, 481):
            tau = i * 0.1
            w, ld = L.window_lag(90.0, tau * 3600.0 * 480.0, 480.0)
            if prev is not None:
                self.assertLessEqual(max(ld), prev + 1e-9, tau)
            prev = max(ld)
        self.assertEqual(L.peak(w)[1], 15)

    def test_the_sentence_about_the_domestic_codes_is_a_link(self):
        text = page(L19)
        self.assertNotRegex(text, r'L3-12[^\n]*準備中')
        self.assertIn('[L3-12](l3-12-domestic-codes.md)', text)


class PeakLoadL217(unittest.TestCase):
    def test_not_every_shortage_hour_is_among_the_hours_above_the_design_temperature(self):
        rows = csv_rows('shortage_hours.csv')
        self.assertEqual([(r['shortage_hours'], r['shortage_inside'], r['shortage_outside']) for r in rows], [('6', '5', '1'), ('9', '9', '0'), ('5', '3', '2')])
        self.assertEqual([r['hours_at_or_above'] for r in rows], ['88', '88', '88'])
        self.assertEqual([r['occupied_hours_at_or_above'] for r in rows], ['78', '70', '80'])
        gaps = [float(r[k]) for r in rows for k in ('gap_min_k', 'gap_max_k') if float(r[k]) > 0.0]
        self.assertGreaterEqual(min(gaps), 0.1)
        self.assertLessEqual(max(gaps), 0.25)
        loads, temps = L.annual_cooling(1)
        td = L.exceed_temp(temps, 0.01)
        cap = L.design_day_peak(td)
        short = [i for i, x in enumerate(loads) if x > cap and L.OCC[i % 24]]
        self.assertEqual((len(short), sum(1 for i in short if temps[i] >= td), sum(1 for x in temps if x >= td)), (6, 5, 88))
        text = page(L217)
        self.assertIn('温度が設計値以上の時間は 88 時間で、有人は 78・70・80 時間（種 1・2・3）です', text)
        self.assertIn('これに入るのは 5・9・3 時間で、残りの 1・0・2 時間は設計値より 0.1〜0.25 K 低い時間です', text)
        self.assertNotIn('そのうち不足になるのは、負荷の山が重なる有人の時間だけです', text)

    def test_the_design_day_mean_is_an_assumption_that_moves_the_count_by_one_hour(self):
        rows = {float(r['mean_below_max_k']): r for r in csv_rows('design_day_mean.csv')}
        self.assertEqual([rows[k]['shortage_hours_seed1'] for k in (2.0, 4.0, 6.0)], ['5', '6', '7'])
        self.assertAlmostEqual(float(rows[4.0]['capacity_w']), L.design_day_peak(float(rows[4.0]['design_degc_seed1'])), places=6)
        text = page(L217)
        self.assertIn('外気の最高がその温度で、日平均はそれより 4 K 低い', text)
        self.assertIn('日平均を最高より 2 K 低くすると種 1 の不足は 5 時間、6 K 低いと 7 時間です', text)

    def test_the_rated_capacity_is_split_between_the_outdoor_temperature_and_the_water_temperature(self):
        cl = HP.climate('cold-dry')
        td = L.below_temp([T - T0 for T, _ in cl], 0.01)
        tw = min(60.0, max(30.0, 45.0 - td))
        vsw = HP.sized_vsw(HP.ETA, 1.0)

        def cap(toa, w):
            return HP.duty(HP.heating_point(HP.c2k(toa), HP.c2k(w)), vsw)['Q_h']
        rated = cap(7.0, 35.0)
        self.assertAlmostEqual(tw, 54.59, delta=0.01)
        self.assertAlmostEqual(cap(td, 35.0) / rated, 0.5006, delta=0.0005)
        self.assertAlmostEqual(cap(7.0, tw) / rated, 0.8283, delta=0.0005)
        self.assertAlmostEqual(cap(td, tw) / rated, 0.3741, delta=0.0005)
        self.assertAlmostEqual(1.0 / (cap(td, tw) / rated), 2.673, delta=0.001)
        rows = {r['case']: float(r['capacity_over_rated']) for r in csv_rows('capacity_split.csv')}
        self.assertAlmostEqual(rows['design outdoor temperature and the water of the heating curve'], 0.3741, delta=0.0005)
        text = page(L217)
        for s in ('暖房曲線（L2-10）の送水温度は、-9.6 ℃で 54.6 ℃です', '外気の低下だけなら 0.50 倍、送水の上昇だけなら 0.83 倍で、両方で 0.37 倍です'):
            self.assertIn(s, text)
        ex = read(LOADS_EX)
        self.assertIn('設計点（外気 -9.6 ℃、送水 54.6 ℃）の能力は定格点（外気 7 ℃・送水 35 ℃）の 0.37 倍', ex)

    def test_the_part_load_factor_divides_the_power_and_the_cd0_change_is_the_backup_heater(self):
        cl = HP.climate('cold-dry')
        td = L.below_temp([T - T0 for T, _ in cl], 0.01)
        e = {}
        for k in (1.0, 2.0):
            rated, _ = L.rated_for_design(td, k)
            for cd in (0.0, 0.25):
                s = HP.season(cl, q_cap_design=rated, cd=cd)
                e[(k, cd)] = s['e_hp'] + s['e_bk']
        self.assertGreater(e[(2.0, 0.25)], e[(2.0, 0.0)])
        self.assertAlmostEqual(e[(2.0, 0.0)] / e[(1.0, 0.0)] - 1.0, -0.0027, delta=0.0001)
        self.assertAlmostEqual(HP.plf_linear(0.5, 0.25), 0.875, places=12)
        self.assertIn('電力をこの係数で割ります', page(L217))

    def test_same_orientation_does_not_always_give_one(self):
        t = L.summer_outdoor()
        w = L.room_day(t, L.T_COOL, azimuth=90.0)['load']
        w0 = L.room_day(t, L.T_COOL, azimuth=90.0, c_mass=0.0)['load']
        self.assertAlmostEqual(L.simultaneity([w, w])[2], 1.0, places=12)
        self.assertAlmostEqual(L.simultaneity([w, w0])[2], 0.989, delta=0.0005)
        text = page(L217)
        self.assertNotIn('向きが同じ室は 1 です', text)
        self.assertIn('同じ室を 2 つ並べると 1 です', text)
        self.assertIn('片方の熱容量を 0 にすると 0.989 です', text)

    def test_the_diversity_factor_of_heat_networks_points_the_other_way(self):
        text = page(L217)
        self.assertIn('熱供給網の設計では同じ語が 1 以下の向きでも使われる（CIBSE の指針）', text)

    def test_the_warm_up_starts_from_a_lower_room_temperature(self):
        gn = L.g_envelope() + L.g_vent(L.N_INF)
        q, ts = L.warmup_power(0.0, 20.0, 13, 1, gn, 12e6)
        self.assertAlmostEqual(ts, 13.05, delta=0.01)
        self.assertAlmostEqual(q / 1000.0, 25.0, delta=0.05)
        for hw in (1, 2, 4, 8):
            qs = [L.warmup_power(0.0, 20.0, 14 - hw, hw, gn, i * 0.5e6)[0] for i in range(2, 200)]
            self.assertEqual(qs, sorted(qs), hw)

    def test_the_sentence_about_the_domestic_codes_is_a_link(self):
        text = page(L217)
        self.assertNotRegex(text, r'L3-12[^\n]*準備中')
        self.assertIn('[L3-12](l3-12-domestic-codes.md)', text)


class ComfortL218(unittest.TestCase):
    def test_the_fourth_power_difference_belongs_to_the_distance_table(self):
        dist = max(abs(K.person_case(d, w)['mrt_view'] - K.person_case(d, w)['mrt_view4']) for d in (0.5, 1.0, 2.0, 3.0, 4.0) for w in ('single', 'u2'))
        area = max(abs(K.person_case(d, 'single', width)['mrt_view'] - K.person_case(d, 'single', width)['mrt_view4']) for d in (1.0, 4.0) for width in (2.0, 4.0, 8.0))
        self.assertAlmostEqual(dist, 0.25, delta=0.005)
        self.assertAlmostEqual(area, 0.20, delta=0.005)
        text = page(L218)
        self.assertIn('窓からの距離の表（形態係数の重み）では、温度の線形の重み付き平均は 4 乗の平均（放射の式）より最大 0.25 K（窓の面積の表では 0.20 K）ずれます', text)

    def test_the_view_factor_is_checked_by_sampling_directions_independently(self):
        for r in csv_rows('viewfactor_mc.csv'):
            self.assertAlmostEqual(float(r['closed_form']), float(r['direction_sampling']), delta=3e-4, msg=r['distance_m'])
        import build_h5_records as B   # noqa: E402  (data/hvac-bodies-audit-2026-12-h5 is on sys.path below)
        self.assertAlmostEqual(B.view_mc(4.0, 0.5, K.PERSON_Z, 4.0, 20000), K.view_factors(4.0, 0.5)['window'], delta=1e-3)

    def test_the_breakeven_depends_on_the_envelope_and_the_body_not_on_the_split_or_the_outdoor_air(self):
        n0 = K.breakeven_ach()
        for f in (0.3, 1.0):
            for to in (-10.0, 5.0):
                self.assertAlmostEqual(K.breakeven_ach(f_rad=f, t_out_c=to), n0, places=9)
        self.assertAlmostEqual(n0, K.g_so() * K.T_PERSON_HC / K.h_r() / K.g_vent(1.0), places=9)
        text = page(L218)
        self.assertIn('外皮の `G_so` と人体の `h_c`・`h_r` の仮定で動きます', text)

    def test_the_wikipedia_statement_about_pmv_is_attributed_as_the_article_writes_it(self):
        text = page(L218)
        self.assertIn('Wikipedia は、快適域を PMV の推奨の限度 -0.5〜+0.5 の内側とし、ASHRAE 55 は居住者の 80 % 以上の満足を求めると書きます', text)
        self.assertNotIn('ASHRAE 55 は PMV の範囲を -0.5〜+0.5', text)

    def test_the_answers_of_the_exercises_hold(self):
        r = K.person_case(1.5, 'single')
        self.assertEqual([round(r[k], 1) for k in ('mrt_view', 'mrt_area', 'top_view', 'top_area')], [19.8, 21.0, 20.6, 21.4])
        self.assertAlmostEqual(r['top_area'] - r['top_view'], 0.77, delta=0.005)
        self.assertAlmostEqual(K.g_so() * 3.0 / K.h_r(), 65.0, delta=0.05)


class DomesticCodesL312(unittest.TestCase):
    def test_the_excerpt_is_the_text_of_the_e_gov_responses(self):
        rows = csv_rows('law_check.csv')
        self.assertGreaterEqual(len(rows), 8)
        self.assertTrue(all(r['found_verbatim'] == '1' for r in rows), [r for r in rows if r['found_verbatim'] != '1'])
        revisions = {r['response']: r['revision'] for r in rows if r['response'] in ('1083', '1084')}
        self.assertEqual(revisions['1083'], '427AC0000000053_20260731_508AC0000000075')
        self.assertEqual(revisions['1084'], '428M60000C00001_20260401_506M60000C00002')
        text = page(L312)
        self.assertIn('[1083] [建築物のエネルギー消費性能の向上等に関する法律（e-Gov 法令検索 API）]', text)
        self.assertIn('2026-07-31 施行の版', text)
        self.assertIn('2026-04-01 施行の版', text)

    def test_the_sources_check_table_has_no_open_row(self):
        rows = csv_rows('sources_check.csv')
        self.assertGreaterEqual(len(rows), 30)
        self.assertEqual({r['result'] for r in rows} - {'confirmed', 'corrected', 'not fetched', 'not checked'}, set())
        for r in rows:
            if r['result'] == 'corrected':
                self.assertTrue(r['fix'])

    def test_update_frequency_is_what_the_page_of_the_institute_says(self):
        text = page(L312)
        self.assertIn('原則として年 2 回（4 月と 10 月）の更新としながら、更新履歴にはほかの月の日付も並び', text)
        self.assertNotIn('年 2 回更新され', text)

    def test_the_energy_row_is_not_called_close(self):
        text = page(L312)
        self.assertNotIn('| 近い。', text)
        self.assertIn('量の種類が似るだけ', text)
        self.assertIn('同じ量と言えるものはありません', text)

    def test_the_paraphrase_of_the_law_keeps_the_scope_of_the_text(self):
        text = page(L312)
        self.assertIn('政令で定める規模以下のものを除き', text)
        self.assertIn('政令で定める建築設備で消費されるものに限る', text)

    def test_the_exercise_does_not_state_what_was_not_read(self):
        ex = read(COMFORT_EX)
        self.assertIn('遮蔽の扱いは告示にあり、読んでいない', ex)
        self.assertNotIn('日射の遮蔽の扱いは別である', ex)


class StaleMentionsAndSources(unittest.TestCase):
    def test_no_hvac_page_calls_a_written_page_preparing(self):
        index = read(DEEP / 'index.md')
        state = {m.group(1): m.group(2) for m in re.finditer(r'^\| (L[123]-\d+) \|.*\|\s*(あり|準備中)\s*\|$', index, re.M)}
        self.assertGreaterEqual(len(state), 39)
        bad = []
        for path in sorted(DEEP.glob('*.md')) + sorted((DEEP / 'exercises').glob('*.md')):
            for n, line in enumerate(read(path).splitlines(), 1):
                if '準備中' not in line or line.startswith('|'):
                    continue
                labels = set(re.findall(r'(?<!\[)(L[123]-\d+)', line))
                for m in re.finditer(r'L([123])-(\d+)〜L\1-(\d+)', line):
                    labels |= {f'L{m.group(1)}-{i}' for i in range(int(m.group(2)), int(m.group(3)) + 1)}
                for lab in sorted(labels):
                    if state.get(lab) == 'あり':
                        bad.append(f'{path.name}:{n}: {lab}')
        self.assertEqual(bad, [])

    def test_the_eight_lines_are_links_with_the_same_text_as_the_other_pages(self):
        want = {
            'l1-5-refrigeration-cycle.md': ['[L2-9](l2-9-heat-pump-part-load.md)'],
            'l2-8-cycle-losses.md': ['[L2-9](l2-9-heat-pump-part-load.md)'],
            'l2-2-effectiveness-ntu.md': ['[L2-5](l2-5-control-valve.md)'],
            'l2-3-affinity-power.md': ['[L2-5](l2-5-control-valve.md)'],
            'l1-2-air-processes.md': ['[L1-3](l1-3-heat-exchanger.md)', '[L2-2](l2-2-effectiveness-ntu.md)'],
            'l3-1-moistair-media.md': ['[L3-4](l3-4-r134a-media.md)'],
            'l1-6-wall-heat-transmission.md': ['[L1-7](l1-7-solar-position.md)', '[L2-14](l2-14-window-solar-gain.md)', '[L1-9](l1-9-heat-load.md)'],
            'l2-13-convection-radiation.md': ['[L2-14](l2-14-window-solar-gain.md)', '[L2-18](l2-18-thermal-comfort.md)'],
        }
        for name, links in want.items():
            text = page(name)
            for link in links:
                label, target = re.match(r'\[([^\]]+)\]\(([^)]+)\)$', link).groups()
                self.assertRegex(text, rf'\[{re.escape(label)}[^\]]*\]\({re.escape(target)}\)', f'{name}: {link}')
                self.assertTrue((DEEP / target).is_file())

    def test_the_hot_line_numbers_did_not_move(self):
        # coverage.csv names l1-6:82 (熱橋), l2-13:41 (形態係数), l1-9:13, l2-18:86 (PMV), l3-12:17; the files must keep those words on the same lines
        for name, n, word in (('l1-6-wall-heat-transmission.md', 82, '熱橋'), ('l2-13-convection-radiation.md', 41, '形態係数'), ('l1-9-heat-load.md', 13, '熱負荷'), ('l2-18-thermal-comfort.md', 86, 'PMV'),
                              ('l3-12-domestic-codes.md', 17, '建築物省エネ法')):
            self.assertIn(word, page(name).splitlines()[n - 1], f'{name}:{n}')

    def test_extended_amedas_is_no_longer_unknown_to_be_sold(self):
        text = page('l1-8-weather-data.md')
        self.assertNotIn('有償かどうかは【未確認】', text)
        self.assertIn('標準年 1995 年版（1980〜1995 年に基づく）が気象データシステム社のページから購入できると書きます [1080]', text)
        self.assertIn('拡張アメダス全体の価格は【未確認】', text)
        self.assertRegex(text, r'- \[1080\] \[[^\]]+\]\(https://www\.kenken\.go\.jp/becc/building\.html\)')
        self.assertIn('[1080] https://www.kenken.go.jp/becc/building.html', read(ROOT / 'book/references.md'))

    def test_energyplus_sources_are_pinned_to_the_tag(self):
        refs = read(ROOT / 'book/references.md')
        sources = read(ROOT / 'doc/research/sources-book.json')
        for n in (1051, 1052, 1053, 1054, 1055):
            m = re.search(rf'^\[{n}\] (https://raw\.githubusercontent\.com/NREL/EnergyPlus/\S+)', refs, re.M)
            self.assertIn('/v26.2.0/', m.group(1), n)
            self.assertNotIn('/develop/', m.group(1), n)
            self.assertIn(f'"id": {n},', sources)
            block = sources.split(f'"id": {n},')[1].split('"read_level"')[0]
            self.assertIn(f'"url": "{m.group(1)}"', block)
            self.assertEqual(block.count('"date": "2026-12-25"'), 2, n)
        for name, nums in ((L19, (1051, 1053)), (L217, (1051, 1052, 1054, 1055))):
            text = page(name)
            self.assertNotIn('NREL/EnergyPlus/develop/', text, name)
            for n in nums:
                self.assertRegex(text, rf'- \[{n}\] \[[^\]]*タグ v26\.2\.0[^\]]*\]\(https://raw\.githubusercontent\.com/NREL/EnergyPlus/v26\.2\.0/')

    def test_glossary_entries_state_their_conditions(self):
        g = read(ROOT / 'book/glossary.md')
        line = line_of(g, '- **熱取得と冷房負荷**')
        self.assertIn('周期の定常', line)
        self.assertIn('外気温の山', line)
        self.assertNotIn('熱取得の最大は負荷の最大より大きく、時刻も早い。', line)

    def test_coverage_rows_say_what_the_pages_cover(self):
        text = read(ROOT / 'data/curriculum-gaps-2026-12/coverage.csv')
        p17 = line_of(text, 'P17,')
        self.assertIn('形態係数は小さな球と長方形の窓だけ（L2-18）', p17)
        v11 = line_of(text, 'V11,')
        self.assertIn('HASP・SHASE は読んだ資料に出てこない', v11)

    def test_character_limits(self):
        for name in (L19, L217, L218, L312, 'l1-5-refrigeration-cycle.md', 'l2-8-cycle-losses.md', 'l2-2-effectiveness-ntu.md', 'l2-3-affinity-power.md', 'l1-2-air-processes.md', 'l3-1-moistair-media.md',
                     'l1-6-wall-heat-transmission.md', 'l2-13-convection-radiation.md', 'l1-8-weather-data.md'):
            self.assertLessEqual(prose_chars(page(name)), 4000, name)
            self.assertGreaterEqual(prose_chars(page(name)), 2500, name)


sys.path.insert(0, str(REC))

if __name__ == '__main__':
    unittest.main()
