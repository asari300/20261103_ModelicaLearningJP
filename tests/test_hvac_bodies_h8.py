"""hvac 掘り下げ資料の第 11 バッチ 2 ページ（地中熱と太陽熱 L3-10、放熱器・ファンコイル・太陽光発電・蓄電池 L3-11）と確かめる問い 6 問の本文の独立の監査（S240、記号 h8）。

標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。
監査で再現した誤りを再計算で固定し、直したページの文が再計算の値と合うことを見る。
足した記録は data/hvac-bodies-audit-2026-12-h8/（build_h8_records.py の出力。omc の対照は run_h8_omc.py、許容誤差の対照は summarise_tolerance.py の出力。この試験は読むだけ）。
環境変数 H8_BEFORE_DIR に「<ファイル名>.before」を置いたフォルダを渡すと、直す前の本文で試験を回せる（直す前に落ちることの確認用。通常は未設定）。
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
sys.path.insert(0, str(ROOT / 'data/hvac-bodies-audit-2026-12-h8'))
import renewables as RN            # noqa: E402
import build_h8_records as B       # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
REC = ROOT / 'data/hvac-bodies-audit-2026-12-h8'
OMC = ROOT / 'data/hvac-renewables-omc'
BEFORE = os.environ.get('H8_BEFORE_DIR')
DAY = 86400.0


def read(path):
    path = Path(path)
    if BEFORE and (Path(BEFORE) / (path.name + '.before')).is_file():
        return (Path(BEFORE) / (path.name + '.before')).read_text(encoding='utf-8')
    return path.read_text(encoding='utf-8')


def l310():
    return read(DEEP / 'l3-10-ground-solar-thermal.md')


def l311():
    return read(DEEP / 'l3-11-terminals-pv-battery.md')


def exercise():
    return read(DEEP / 'exercises/renewables.md')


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


def num(x):
    return float(x)


class Records(unittest.TestCase):
    def test_the_records_are_git_trackable_names_and_hold_no_machine_name(self):
        for p in (q for q in REC.iterdir() if q.is_file()):
            self.assertNotEqual(p.suffix, '.log', p.name)
            text = p.read_text(encoding='utf-8')
            for bad in ('/home/', '/tmp/', 'Users/'):
                self.assertNotIn(bad, text, p.name)

    def test_the_records_equal_a_recomputation(self):
        # build_h8_records.py is deterministic; the CSV files are what its functions return now (6 significant digits)
        def rounded(rows):
            return [{k: (f'{v:.6g}' if isinstance(v, float) else str(v)) for k, v in r.items()} for r in rows]
        for name, rows in (('ground_independent.csv', B.ground_rows()), ('ground_short.csv', B.short_rows()), ('ground_scale.csv', B.scale_rows()),
                           ('ground_pair.csv', B.pair_rows()), ('year_cycle.csv', B.year_rows()), ('year_maxdiff.csv', [B.year_maxdiff()]),
                           ('borehole_resistance.csv', B.borehole_rows()), ('gain_cap.csv', B.cap_rows()), ('stagnation_sensor.csv', B.stagnation_rows())):
            self.assertEqual(csv_rows(name), rounded(rows), name)

    def test_the_exponential_integral_agrees_with_a_quadrature(self):
        for x in (3.9e-6, 3.9e-5, 0.1, 1.0, 2.0):
            self.assertAlmostEqual(RN.e1(x), B.e1_quadrature(x), delta=1e-12)

    def test_the_provenance_of_the_audit_records(self):
        text = (REC / 'provenance.json').read_text(encoding='utf-8')
        self.assertIn('1.28.0-dev.beta.2', text)
        self.assertIn('1.27.2', text)
        self.assertIn('not run', text)


class Ground(unittest.TestCase):
    def test_the_year_is_counted_the_way_the_rows_are(self):
        # the omc rows are 10-day samples; the table row "10 years" is the 3600-day row (1 year = 360 days), not the 3650-day row that the 10-year run ends with
        page = l310()
        table = page.split('| 経過 |')[1].split('1 % 以内で合うのは')[0]
        self.assertIn('| 1080 日 |', table)
        self.assertIn('| 3600 日 |', table)
        self.assertNotIn('| 3 年 |', table)
        self.assertNotIn('| 10 年 |', table)
        self.assertIn('1 年 = 360 日', sentence(page, '表の 1080・3600 日'))
        ts = RN.t_b()
        self.assertEqual(f'{3600 * DAY / ts:.2f}', '0.32')
        self.assertEqual(f'{3600 * DAY / RN.t_b(5.0):.2f}', '0.65')
        self.assertIn('`t/ts` = 0.32', page)
        self.assertIn('`t/ts` = 0.65', page)
        self.assertNotIn('0.33', page)
        self.assertNotIn('0.66', page)
        self.assertIn('1 年 = 365 日', page)

    def test_the_one_percent_range_is_a_range_of_table_rows(self):
        rows = B.omc_rows('g1_short.csv') + [r for r in B.omc_rows('g1_k25.csv') if r[0] > 2592000.0]
        ok = [t / DAY for t, d in rows if t > 0 and abs(d / RN.rise_constant(t, B.Q) - 1) <= 0.01]
        self.assertEqual((min(ok), max(ok)), (2.0, 70.0))
        self.assertIn('（表の行の範囲）', sentence(l310(), '1 % 以内で合うのは'))

    def test_the_largest_difference_of_the_yearly_cycle_is_over_all_rows(self):
        m = B.year_maxdiff()
        self.assertEqual(m['rows'], 365)
        self.assertEqual(f"{m['all_rows']:.2f}", '0.31')
        self.assertEqual(f"{m['every_36th_row']:.2f}", '0.17')       # what the page quoted before the audit: 11 rows of 365
        page = l310()
        self.assertIn('365 行の全部で 0.31 K', page)
        self.assertNotIn('0.17 K', page)

    def test_the_long_side_is_the_finite_length(self):
        rows = {(num(r['k_W_mK']), int(r['days'])): r for r in csv_rows('ground_independent.csv')}
        a, b = rows[(2.5, 3600)], rows[(5.0, 3600)]
        self.assertEqual((f"{num(a['omc_vs_ils_percent']):.1f}", f"{num(a['fls_vs_ils_percent']):.1f}"), ('-5.6', '-4.9'))
        self.assertEqual((f"{num(b['omc_vs_ils_percent']):.1f}", f"{num(b['fls_vs_ils_percent']):.1f}"), ('-7.5', '-6.7'))
        self.assertAlmostEqual(num(a['fls_vs_ils_percent']) / num(a['omc_vs_ils_percent']), 0.87, delta=0.02)
        self.assertAlmostEqual(num(b['fls_vs_ils_percent']) / num(b['omc_vs_ils_percent']), 0.89, delta=0.02)
        for r in csv_rows('ground_scale.csv'):
            self.assertLess(abs(num(r['relative_difference_percent'])), 0.1)
        s = sentence(l310(), '自前で計算すると')
        for key in ('−4.9 %', '−5.6 %', '約 9 割'):
            self.assertIn(key, s)
        page = l310()
        self.assertIn('有限線熱源は −6.7 %', page)
        self.assertIn('`g(5.0, t) = g(2.5, 2t)` に 0.1 % 以内で重なり', page)
        self.assertNotIn('無限線熱源が無限に長いためです', page)

    def test_the_short_side_is_the_cylindrical_source(self):
        rows = csv_rows('ground_short.csv')
        self.assertEqual(len(rows), 14)
        self.assertLess(max(abs(num(r['omc_vs_formula_percent'])) for r in rows), 0.06)
        last = rows[-1]
        self.assertEqual(f"{num(last['g_chs_finite_volume']):.3f}", '0.717')
        self.assertEqual(f"{num(last['g_omc_table']):.3f}", '0.711')
        self.assertEqual(f'{B.TAIL:.4f}', '0.0064')
        self.assertAlmostEqual(B.TAIL / num(last['g_omc_table']), 0.009, delta=0.0005)
        page = l310()
        s = sentence(page, '半径方向の有限体積法')
        for key in ('14 行', '0.06 % 以内', '0.0064', '`u` = 100'):
            self.assertIn(key, page)
        self.assertIn('1 時間で `g` の 0.9 %', s + '。' + sentence(page, '`u` = 100'))
        self.assertNotIn('円筒熱源の式は独立に計算していないので、確かめていません', page)
        self.assertNotIn('円筒熱源 `CHS` の式の独立の計算', page.split('\n## 出典')[1].split('【未確認】')[1])

    def test_the_two_borehole_misfit_is_of_the_total_not_of_the_increment(self):
        rows = {num(r['spacing_m']): r for r in csv_rows('ground_pair.csv')}
        self.assertEqual([f"{num(rows[s]['ils_total_K']):.2f}" for s in (6.0, 3.0)], ['14.34', '15.64'])
        self.assertEqual([f"{num(rows[s]['fls_total_K']):.2f}" for s in (6.0, 3.0)], ['13.35', '14.59'])
        self.assertEqual([f"{num(rows[s]['omc_vs_ils_total_percent']):.1f}" for s in (6.0, 3.0)], ['-8.2', '-8.0'])
        self.assertEqual([f"{num(rows[s]['omc_vs_fls_total_percent']):.1f}" for s in (6.0, 3.0)], ['-1.4', '-1.4'])
        self.assertLess(num(rows[6.0]['omc_vs_ils_increment_percent']), -17.0)       # the increments differ by 18 %, not 8 %
        page = l310()
        self.assertIn('| 2 本、間隔 6 m | 13.17 | 14.34 | 13.35 |', page)
        self.assertIn('| 2 本、間隔 3 m | 14.39 | 15.64 | 14.59 |', page)
        self.assertIn('−1.4 %', page)
        self.assertIn('壁温の合計', page)
        self.assertNotIn('増分は 3.00 K と 4.30 K で、omc の値は', page)

    def test_the_apparent_resistance_is_defined(self):
        rows = {num(r['time_s']): r for r in csv_rows('borehole_resistance.csv')}
        self.assertEqual(f"{num(rows[3600.0]['r_apparent_over_30_W_per_m']):.3f}", '0.068')
        self.assertEqual(f"{num(rows[3600.0]['r_over_wall_heat']):.3f}", '0.100')
        self.assertEqual(f"{num(rows[432000.0]['r_apparent_over_30_W_per_m']):.3f}", '0.090')
        self.assertEqual(f"{num(rows[432000.0]['r_over_wall_heat']):.3f}", '0.090')
        s = sentence(l310(), '見かけの抵抗')
        self.assertIn('流体に入れた 30 W/m', s)
        self.assertIn('| 1 時間 | 2056（68.5 %） | 0.068 | 0.100 |', l310())

    def test_the_geometry_the_page_leaves_out_is_stated(self):
        mo = (ROOT / 'src/Modelica/hvac-experiments/renewables/RenewablesExperiments.mo').read_text(encoding='utf-8')
        self.assertIn('dBor = 1', mo)
        page = l310()
        self.assertIn('埋設深さ 1 m', page)
        self.assertIn('`BoreholeLoop` で 0', page)
        self.assertIn('数値積分と 1e-12 以内で一致', page)

    def test_the_override_statement_names_the_omc_version(self):
        page = l310()
        s = sentence(page, '`-override` が効かないことがあります')
        self.assertIn('1.28.0-dev.beta.2', s)
        self.assertIn('1.27.2 では未実行', s)
        self.assertIn('手元の omc では', [ln for ln in page.splitlines() if '設定が効いたと読む' in ln][0])


class Collector(unittest.TestCase):
    def test_the_sign_of_the_loss_temperature_difference_is_stated(self):
        rows = list(csv.DictReader((OMC / 'collector.csv').open()))
        self.assertTrue(all(float(r['QLoss_W']) < 0 for r in rows if float(r['TIn_K']) > 293.15))
        self.assertGreater(RN.col_loss(50.0), 0.0)
        self.assertIn('`dT` は外気 − 流体で、集熱中は負', l310())

    def test_the_sensor_reads_the_mean_of_both_sides_at_zero_flow(self):
        for r in csv_rows('stagnation_sensor.csv'):
            self.assertAlmostEqual(num(r['sensor_C']), num(r['mean_of_20_and_last_volume_C']), delta=1e-6)
        control = csv_rows('sensor_sink_control.csv')
        self.assertEqual([num(r['sink_C']) for r in control], [20.0, 10.0, 30.0])
        for r in control:
            self.assertAlmostEqual(num(r['sensor_C']), 0.5 * (num(r['sink_C']) + num(r['last_volume_C'])), delta=1e-5)
        page = l310()
        s = sentence(page, '流れが 0 のとき、センサーは')
        self.assertIn('両側の温度の平均', s)
        self.assertIn('69.5 ℃・79.5 ℃', page)
        self.assertNotIn('水温を測らないからです', page)

    def test_the_gain_is_cut_between_128_and_130_degrees(self):
        f = {num(r['T_fluid_C']): num(r['gain_factor']) for r in csv_rows('gain_cap.csv')}
        self.assertEqual((f[128.0], f[129.0], f[130.0]), (1.0, 0.5, 0.0))
        stag = [r for r in csv.DictReader((OMC / 'stagnation.csv').open()) if r['case'] == 'stag_900']
        self.assertAlmostEqual(float(stag[-1]['QGain_W']) / float(stag[0]['QGain_W']), f[128.98], delta=1e-3)
        page = l310()
        self.assertIn('130 ℃で 0、129 ℃で半分', page)
        self.assertIn('頭打ち', page)
        self.assertNotIn('129.0 ℃で止まります', page)
        ex = exercise()
        self.assertIn('130 ℃で 0', ex)
        self.assertIn('129 ℃で半分', ex)
        self.assertNotIn('129 ℃で 0 にする', ex)

    def test_the_stagnation_inputs_are_named(self):
        page = l310()
        self.assertIn('法線面の直達 300 W/m²（水平面の拡散 50 W/m²）', page)
        self.assertIn('直達 900 W/m²（水平面の拡散 100 W/m²）', page)
        self.assertIn('法線面の直達 900 W/m²（水平面の拡散 100 W/m²）', exercise())

    def test_the_record_and_the_glass_cross(self):
        rows = csv_rows('iam_vs_pane.csv')
        sign = [num(r['record_iam']) - num(r['single_pane_tau_over_tau0']) for r in rows]
        cross = [int(rows[i]['incidence_deg']) for i in range(1, 89) if (sign[i] > 0) != (sign[i - 1] > 0)]
        self.assertEqual(cross, [77])
        page = l310()
        self.assertIn('77° 付近で大小が入れ替わります', page)
        self.assertNotIn('大きさが逆', page)

    def test_the_diffuse_input_names_the_output_and_the_albedo(self):
        mo = (ROOT / 'src/Modelica/hvac-experiments/renewables/RenewablesExperiments.mo').read_text(encoding='utf-8')
        self.assertIn('rho = 0.2', mo)
        page = l310()
        s = sentence(page, '入力へ')
        self.assertIn('`DiffusePerez`', s)
        self.assertIn('`H`', s)
        self.assertIn('地面の反射率 0.2', page)


class Terminals(unittest.TestCase):
    def test_the_pv_factor_is_not_an_area(self):
        page = l311()
        self.assertIn('`A·fAct·η` = 3.240 m²', page)
        self.assertNotIn('実効面積は 3.240', page)

    def test_the_peak_is_at_a_quarter_to_twelve_and_the_tilt_is_a_five_degree_search(self):
        g, _load, pv = RN.day_profile()
        self.assertEqual(g.index(max(g)) * 0.25, 11.75)
        self.assertEqual(f'{max(g):.0f}', '714')
        scan1 = {t: RN.day_energy(12, 21, t, 0.0) for t in range(0, 91)}
        scan5 = max(scan1[t] for t in range(0, 91, 5))
        self.assertEqual(max(scan1, key=scan1.get), 63)
        self.assertLess(max(scan1.values()) - scan5, 0.01)
        summer = {t: RN.day_energy(6, 21, t, 0.0) for t in (0, 2)}
        self.assertLess(abs(summer[2] - summer[0]), 0.01)
        page = l311()
        self.assertIn('ピーク（11 時 45 分）の `G`', page)
        self.assertIn('5° 刻み', page)
        self.assertIn('1° 刻みでも差は 0.01 kWh/m² 未満', page)

    def test_the_fan_coil_description_and_its_cooling_coil_are_both_said(self):
        page = l311()
        s = sentence(page, 'FanCoil4Pipe')
        self.assertIn('ライブラリの説明では「顕熱だけ」', s)
        self.assertIn('結露を扱う `WetCoilEffectivenessNTU`', page)
        self.assertIn('確かめていません', sentence(page, '結露を扱う'))

    def test_the_radiator_size_is_the_conductance_factor(self):
        page = l311()
        self.assertIn('`UAEle` が 9.35 倍', page)
        self.assertIn('| 1000 W に要る `UAEle` の倍率 |', page)

    def test_the_battery_warning_is_once_per_crossing_not_once(self):
        log = (OMC / 'log_bat_over.txt').read_text(encoding='utf-8')
        self.assertEqual(log.count('Warning: Battery is above maximum charge.'), 1)
        self.assertEqual(log.count('Variable violating min/max constraint'), 1)
        page = l311()
        self.assertIn('超えたままの間は出ません', page)
        self.assertNotIn('警告は `when` の変化で 1 回だけ出ます', page)

    def test_the_day_balance_defines_its_two_shares(self):
        page = l311()
        self.assertIn('発電のうち系統へ売らない割合', page)
        self.assertIn('負荷のうち系統から買わない割合', page)
        g, load, pv = RN.day_profile()
        pb, _ = RN.control(pv, load, use_battery=False)
        bal = RN.energy_balance(g, load, pv, pb)
        self.assertAlmostEqual(bal['self_use_share'], (bal['pv'] - bal['export']) / bal['pv'], places=12)
        self.assertAlmostEqual(bal['self_sufficiency'], 1.0 - bal['import'] / bal['load'], places=12)

    def test_the_source_lines_of_the_radiator_heat(self):
        sources = l311().split('\n## 出典')[1]
        self.assertIn('対流と放射の熱（136〜159 行）', sources)

    def test_the_coverage_row_names_the_flow_range_that_was_run(self):
        text = read(ROOT / 'data/curriculum-gaps-2026-12/coverage.csv')
        row = next(ln for ln in text.splitlines() if ln.startswith('P24,'))
        self.assertIn('流量は公称の 0.1〜3.0 倍', row)

    def test_the_glossary_says_what_the_sensor_reads(self):
        text = read(ROOT / 'book/glossary.md')
        line = next(ln for ln in text.splitlines() if ln.startswith('- **空だき（集熱器）**'))
        self.assertIn('両側の平均', line)


class Shape(unittest.TestCase):
    def test_the_pages_stay_within_the_length(self):
        for text in (l310(), l311()):
            self.assertLessEqual(prose_chars(text), 4000)
            self.assertGreaterEqual(prose_chars(text), 2500)


if __name__ == '__main__':
    unittest.main()
