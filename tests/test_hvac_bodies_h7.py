"""hvac 掘り下げ資料の第 7 バッチ 2 ページ（気象ファイル L3-6、空調機と VAV の組立 L3-7）と確かめる問い 6 問の本文の独立の監査（S239、記号 h7）。

標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。
監査で再現した誤りを再計算と記録で固定し、直したページの文が記録の値と合うことを見る。
足した記録は data/hvac-bodies-audit-2026-12-h7/（手元の omc 1.28.0-dev.beta.2 で作った CSV・txt と、記録を作る build_h7_records.py・run_h7_omc.py。この試験は読むだけ）。
環境変数 H7_BEFORE_DIR に「<ファイル名>.before」を置いたフォルダを渡すと、直す前の本文で試験を回せる（直す前に落ちることの確認用。通常は未設定）。
"""
import csv
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'data/hvac-bodies-audit-2026-12-h7'))
import build_h7_records as B    # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
REC = ROOT / 'data/hvac-bodies-audit-2026-12-h7'
BEFORE = os.environ.get('H7_BEFORE_DIR')

L36, L37 = 'l3-6-weather-reader.md', 'l3-7-ahu-vav-assembly.md'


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


def sentence(text, key):
    """The first sentence (up to 。) of the prose that contains key."""
    for line in text.split('\n## 出典')[0].splitlines():
        if line.startswith(('#', '|')):
            continue
        for s in line.split('。'):
            if key in s:
                return s
    raise AssertionError(f'no sentence with {key!r}')


def csv_rows(name):
    with (REC / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def quantities(name):
    return {r['quantity']: r['value'] for r in csv_rows(name)}


class Records(unittest.TestCase):
    def test_the_records_are_git_trackable_names_and_hold_no_machine_name(self):
        for p in (q for q in REC.iterdir() if q.is_file()):
            self.assertNotEqual(p.suffix, '.log', p.name)
            text = p.read_text(encoding='utf-8')
            for bad in ('/home/', '/tmp/', 'Users/'):
                self.assertNotIn(bad, text, p.name)

    def test_the_records_equal_a_recomputation(self):
        # build_h7_records.py is deterministic; the Denver rows need the local library file and are not recomputed here
        def cells(rows):
            return [[str(v) for v in r] for r in rows]
        for name, func in (('cloud_days.csv', B.cloud_rows), ('dehumidification.csv', B.dehumid_rows)):
            got = cells(func())
            self.assertEqual(got, [[r['quantity'], r['value']] for r in csv_rows(name)], name)
        self.assertEqual(cells(B.power_rows()), [list(r.values()) for r in csv_rows('fan_power_points.csv')])

    def test_the_fluctuation_control_of_seed_1_equals_the_record(self):
        want = [list(r.values()) for r in csv_rows('shift_with_fluctuation.csv') if r['seed'] in ('0', '1')]
        self.assertEqual(len(want), 3)
        self.assertEqual([[str(v) for v in r] for r in B.fluct_rows(seeds=(1,))], want)

    def test_omc_version_and_libraries_are_recorded(self):
        text = (REC / 'omc_libs.txt').read_text(encoding='utf-8')
        self.assertIn('1.28.0-dev', text)
        self.assertIn('getVersion(Buildings) = 12.1.2', text)
        self.assertIn('getVersion(Modelica) = 4.1.0', text)


class WeatherPageClaims(unittest.TestCase):
    def test_the_synthetic_year_has_a_cloud_factor_per_day_and_21_june_is_not_clear(self):
        q = quantities('cloud_days.csv')
        self.assertEqual(q['day_171_zero_based_is_21_June'], 'True')
        self.assertLess(float(q['cloud_factor_day_171']), 1.0)
        self.assertEqual((q['days_with_factor_1'], q['days']), ('144', '365'))
        text = page(L36)
        self.assertIn('6 月 21 日（雲の係数 0.48）', text)
        self.assertNotIn('晴れの日', text)
        self.assertNotIn('晴天の日射の式を 1 時間', text)
        self.assertIn('日ごとに一定の雲の係数', text)

    def test_the_figure_source_does_not_call_21_june_a_clear_day(self):
        src = (ROOT / 'src/Python/figures/fig_hvac_tmyvav.py').read_text(encoding='utf-8')
        svg = (ROOT / 'data/hvac-tmyvav/reader_shift.svg').read_text(encoding='utf-8')
        for text in (src, svg):
            self.assertNotIn('clear synthetic day', text)
            self.assertNotIn('20 June', text)
            self.assertIn('21 June', text)

    def test_the_twenty_times_is_for_a_smooth_truth_and_falls_with_fluctuation(self):
        rows = csv_rows('shift_with_fluctuation.csv')
        by = {}
        for r in rows:
            by.setdefault(r['fluctuation_held_for'], []).append(float(r['ratio_unshifted_over_shifted']))
        self.assertEqual((len(by['10 min']), len(by['30 min'])), (10, 10))
        self.assertEqual(round(by['smooth'][0], 1), 7.1)
        self.assertEqual(round(sum(by['10 min']) / 10, 1), 1.2)
        self.assertEqual(round(sum(by['30 min']) / 10, 1), 1.4)
        self.assertLess(max(by['10 min']), 1.3)
        self.assertLess(max(by['30 min']), 1.5)
        text = page(L36)
        self.assertIn('7.1 倍から 1.2 倍（1.4 倍）', text)
        self.assertIn('種 10 通り', text)
        self.assertIn('実データでの倍率は【未確認】', text)

    def test_the_0_oclock_row_is_a_property_of_the_converter_not_the_reader(self):
        self.assertEqual(quantities('denver_checks.csv')['row_0_equals_row_1_in_columns_2_to_30'], 'True')
        s = sentence(page(L36), '12 月 31 日 24 時の記録')
        self.assertIn('変換のプログラム', s)
        self.assertIn('[1103]', page(L36).split('12 月 31 日 24 時の記録')[1][:20])
        self.assertNotIn('は 1 時の行の複製です', page(L36))

    def test_max_zero_is_taken_by_the_reader_and_not_multiplied(self):
        text = page(L36)
        self.assertNotIn('掛けていて', text)
        self.assertIn('`max(0, …)`', text)
        self.assertNotIn('`max(0, …)` を掛け', text)

    def test_6_0_k_is_the_yearly_maximum(self):
        text = page(L36)
        self.assertIn('最大で 6.0 K 食い違い', text)
        self.assertNotIn('を 6.0 K 食い違い', text)

    def test_the_clipping_explains_about_half_of_the_denver_integral_gap(self):
        q = quantities('denver_checks.csv')
        raw, clipped = float(q['global_akima_integral_kWh_m2']), float(q['global_akima_clipped_integral_kWh_m2'])
        self.assertAlmostEqual(raw, float(q['global_table_sum_kWh_m2']), places=2)
        self.assertAlmostEqual(clipped - raw, 0.135, places=2)
        # omc 1670.481 - table 1670.220 = 0.261: the clipping is about half
        self.assertAlmostEqual((clipped - raw) / 0.261, 0.5, delta=0.05)
        s = sentence(page(L36), '約半分')
        self.assertIn('+0.26 のうち +0.14', s)
        self.assertIn('1670.36', page(L36))
        self.assertIn('残りは【未確認】', page(L36))
        self.assertNotIn('差の原因は確かめていません', page(L36))

    def test_the_default_solver_of_the_local_omc_is_named_with_the_step_count(self):
        self.assertIn('既定の cvode で 28,424 歩', page(L36))

    def test_the_assert_time_follows_the_output_interval(self):
        rows = {r['output_interval_s']: int(r['first_assertion_at_s']) for r in csv_rows('assert_interval.csv')}
        self.assertEqual(rows, {'3600': 266400, '1800': 264600, '1200': 265200})
        end = 259200 + 3600
        self.assertEqual(end + 1800, 264600)
        for interval, t in rows.items():
            self.assertGreaterEqual(t, end + 1800)
            self.assertEqual(t % int(interval), 0)
        self.assertIn('間隔を 1800 秒にすると 264,600 秒で止まりました', page(L36))
        self.assertIn('出力の間隔を 1800 秒にした実行では 264600 秒', read(DEEP / 'exercises/tmyvav.md'))

    def test_the_page_stays_within_the_length_limit(self):
        self.assertLessEqual(prose_chars(page(L36)), 4000)


class AhuVavPageClaims(unittest.TestCase):
    def test_the_pi_power_ratio_is_the_motor_part_load_curve_and_not_the_cube_law(self):
        by = {(r['motor_efficiency_method'], r['run']): r for r in csv_rows('fan_power_controls.csv')}
        speed = float(by[('GenericCurve', 'PI holds 100 Pa')]['speed'])
        p_pi_gen = float(by[('GenericCurve', 'PI holds 100 Pa')]['P_electric_W'])
        p_fix = float(by[('GenericCurve', 'speed 1 (set point out of reach)')]['P_electric_W'])
        p_pi_const = float(by[('NotProvided', 'PI holds 100 Pa')]['P_electric_W'])
        p_fix_const = float(by[('NotProvided', 'speed 1 (set point out of reach)')]['P_electric_W'])
        self.assertAlmostEqual(p_fix, p_fix_const, places=3)
        self.assertAlmostEqual(p_pi_gen / p_fix, 0.4704, places=3)
        self.assertAlmostEqual(p_pi_const / p_fix_const, speed ** 3, places=3)
        self.assertAlmostEqual(speed ** 3, 0.393, places=3)
        hyd = {r['point']: float(r['hydraulic_W']) for r in csv_rows('fan_power_points.csv')}
        self.assertAlmostEqual(hyd['damper 2 at 0.1, PI holds 100 Pa'] / hyd['damper 2 at 0.1, speed 1'], 0.393, places=3)
        s = sentence(page(L37), '電力の比 0.47')
        self.assertIn('モーター効率', s)
        self.assertIn('部分負荷', s)
        text = page(L37)
        self.assertIn('速度の 3 乗 0.393', text)
        self.assertIn('`NotProvided`', text)
        self.assertIn('0.47', text)

    def test_the_coil_is_a_sensible_only_ideal_coil_and_the_page_says_so(self):
        q = quantities('dehumidification.csv')
        self.assertEqual(float(q['dew_point_degC']), 14.2)
        self.assertGreater(float(q['dew_point_degC']), 13.0)
        self.assertEqual(float(q['latent_W']), 1152.0)
        self.assertAlmostEqual(float(q['latent_over_sensible']), 0.111, places=3)
        text = page(L37)
        self.assertIn('顕熱だけの理想のコイル', text)
        self.assertIn('露点は 14.2 °C', text)
        self.assertIn('潜熱 1152 W（顕熱の 11 %）', text)

    def test_the_unverified_list_names_the_wet_coil_and_the_downstream_fan_of_vavreheat(self):
        tail = page(L37).split('## 出典')[1]
        self.assertIn('潜熱を扱うコイル', tail)
        self.assertIn('`fanSup` はコイルの下流', tail)
        self.assertIn('1.14・1・0.42', tail)

    def test_the_constant_load_condition_is_written(self):
        self.assertIn('負荷が変わらないまま絞ると、再熱のない VAV は温度が保てません', page(L37))
        self.assertNotIn('再熱のない VAV は、絞ると温度が保てません', page(L37))

    def test_the_shortfall_is_stated_against_the_true_heat(self):
        q_true, q_nofan = 10583.0, 10348.0
        self.assertAlmostEqual((q_true / q_nofan - 1) * 100, 2.3, delta=0.05)
        self.assertAlmostEqual((1 - q_nofan / q_true) * 100, 2.2, delta=0.05)
        text = page(L37)
        self.assertIn('実際の熱量はこれより 2.3 % 大きくなります', text)
        self.assertNotIn('2.3 % 足りません', text)

    def test_the_checkmodel_warnings_are_all_unit_messages_in_two_files(self):
        q = quantities('checkmodel_warnings.csv')
        self.assertEqual(int(q['warnings']), 40)
        self.assertEqual(int(q['INCONSISTENT due to specified unit information']) + int(q['The units of following sub-expressions need to be equal']), 40)
        self.assertEqual(int(q['INCONSISTENT equations in ThermalZones/Detailed/BaseClasses/SkyRadiationExchange.mo']), 16)
        self.assertEqual(int(q['INCONSISTENT equations in HeatTransfer/Windows/BaseClasses/GasConvection.mo']), 4)
        text = page(L37)
        self.assertIn('警告 40 はすべて単位の不整合で、`SkyRadiationExchange.mo` が 16 式、`GasConvection.mo` が 4 式', text)
        self.assertNotIn('が中心です', text)

    def test_the_vavreheat_record_names_both_files_of_the_warnings(self):
        rows = {r['quantity']: r['value'] for r in csv.DictReader((ROOT / 'data/hvac-tmyvav-omc/vavreheat.csv').open(encoding='utf-8', newline=''))}
        self.assertEqual(rows['files named by the warnings'].split(), ['HeatTransfer/Windows/BaseClasses/GasConvection.mo', 'ThermalZones/Detailed/BaseClasses/SkyRadiationExchange.mo'])
        script = (ROOT / 'src/Modelica/hvac-experiments/tmyvav/refresh_hvac_tmyvav.py').read_text(encoding='utf-8')
        self.assertIn('(?:ThermalZones|HeatTransfer|Fluid|Examples)', script)

    def test_the_page_stays_within_the_length_limit(self):
        self.assertLessEqual(prose_chars(page(L37)), 4000)


class IndexCoverageGlossary(unittest.TestCase):
    def test_the_index_rows_do_not_keep_the_template_phrase(self):
        index = read(DEEP / 'index.md')
        row = next(ln for ln in index.splitlines() if ln.startswith('| L3-7 | ['))
        self.assertNotIn('書くときに確かめる', row)
        self.assertIn('checkModel だけ', row)
        self.assertIn('EPW の変換は載せていない', next(ln for ln in index.splitlines() if ln.startswith('| L3-6 | [')))

    def test_the_coverage_depth_text_names_what_was_not_run(self):
        rows = {r['id']: r for r in csv.DictReader(read(ROOT / 'data/curriculum-gaps-2026-12/coverage.csv').splitlines())}
        self.assertIn('顕熱だけの理想のコイル', rows['P04']['深さ'])
        self.assertIn('checkModel だけ', rows['P04']['深さ'])
        self.assertIn('EPW の変換', rows['P14']['深さ'])
        self.assertIn('寸法決め', rows['P29']['深さ'])
        for key in ('P04', 'P14', 'P29'):
            self.assertEqual(rows[key]['状態'], '有')

    def test_the_glossary_says_the_twenty_times_is_for_a_smooth_synthetic_year(self):
        line = next(ln for ln in read(ROOT / 'book/glossary.md').splitlines() if ln.startswith('- **ReaderTMY3 と日射の 30 分のずれ**'))
        self.assertIn('滑らかな合成の年', line)
        self.assertIn('1.2〜1.4 倍', line)


if __name__ == '__main__':
    unittest.main()
