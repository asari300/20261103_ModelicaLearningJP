"""hvac 掘り下げ資料の第 9 バッチ 2 ページ（チラーと冷却塔 L3-9、熱源プラントの組立 L3-8）と確かめる問い 6 問の本文の独立の監査（S242、記号 h9）。

標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。
監査で再現した誤りを再計算と記録で固定し、直したページの文が記録の値と合うことを見る。
足した記録は data/hvac-bodies-audit-2026-12-h9/（手元の omc 1.28.0-dev.beta.2 で作った CSV と、記録を作る build_h9_records.py・run_h9_omc.py。この試験は読むだけで、速い記録だけ作り直して照合する）。
環境変数 H9_BEFORE_DIR に「<ファイル名>.before」を置いたフォルダを渡すと、直す前の本文で試験を回せる（直す前に落ちることの確認用。通常は未設定）。
"""
import csv
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'data/hvac-bodies-audit-2026-12-h9'))
import build_h9_records as B    # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
REC = ROOT / 'data/hvac-bodies-audit-2026-12-h9'
BEFORE = os.environ.get('H9_BEFORE_DIR')

L39, L38 = 'l3-9-chiller-cooling-tower.md', 'l3-8-plant-assembly.md'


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


def table_rows(text, first_cell):
    """The cells of the table rows whose first cell starts with first_cell."""
    return [[c.strip() for c in ln.strip('|').split('|')] for ln in text.splitlines() if ln.startswith('|') and ln.strip('| ').startswith(first_cell)]


class Records(unittest.TestCase):
    def test_the_records_are_git_trackable_names_and_hold_no_machine_name(self):
        for p in (q for q in REC.iterdir() if q.is_file()):
            self.assertNotEqual(p.suffix, '.log', p.name)
            text = p.read_text(encoding='utf-8')
            for bad in ('/home/', '/tmp/', 'Users/'):
                self.assertNotIn(bad, text, p.name)

    def test_the_fast_records_equal_a_recomputation(self):
        # build_h9_records.py is deterministic; the long ones (the day runs, the Merkel solves, the staging grid) are not recomputed here
        def cells(rows):
            return [[str(v) for v in r] for r in rows]
        for name, func in (('eir_nominal.csv', B.eir_nominal), ('carnot_low_load.csv', B.carnot_low_load), ('sens_evap.csv', B.sens_evap),
                           ('tcon_f04_curves.csv', B.tcon_cap_rows), ('pump_density.csv', B.pump_density), ('plant_cop.csv', B.plant_cop), ('evap_bound.csv', B.evap_bound)):
            self.assertEqual(cells(func()), [list(r.values()) for r in csv_rows(name)], name)

    def test_the_omc_ice_records_say_which_version_made_them(self):
        q = quantities('ice_checks.csv')
        self.assertTrue(any('1.28.0-dev' in v for v in q.values()))
        self.assertEqual(q['ice_soc_max'], '0.9490')


class PageL39(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = page(L39)

    def test_the_hot_gas_clamp_and_the_cycling_ratio_are_two_parameters(self):
        self.assertNotRegex(self.t, r'`PLRMinUnl` 未満[^。]*`CR = PLR/PLRMin`')
        self.assertIn('別の量', self.t)
        self.assertIn('PLR2 = max(PLRMinUnl, PLR1)', self.t)
        self.assertIn('CR = min(PLR1/PLRMin, 1)', self.t)

    def test_the_nominal_cop_gap_is_split_into_the_curve_and_the_shortfall(self):
        q = quantities('eir_nominal.csv')
        s = sentence(self.t, '5.859')
        self.assertIn(f"{float(q['EIRFunT_at_8.89_26.67']):.4f}", s)
        self.assertIn(f"{float(q['python_PLR1_at_the_rated_flow']):.4f}", s)
        self.assertIn(f"{float(q['COP_if_PLR_were_1']):.3f}", s)

    def test_the_cop_is_flat_below_the_hot_gas_limit_and_cr_is_not_the_cause_of_the_fall(self):
        rows = {r['flow_fraction']: r for r in csv_rows('tcon_rise.csv')}
        self.assertEqual(f"{float(rows['0.05']['COP_at_26.67']):.2f}", '1.92')
        self.assertEqual(f"{float(rows['0.1']['COP_at_26.67']):.2f}", '1.92')
        self.assertNotIn('`CR` が 0.50', self.t)
        s = sentence(self.t, '0.10 以下')
        self.assertIn('1.92', s)
        self.assertIn('一定', s)

    def test_the_carnot_low_load_gain_is_split_into_the_approach_and_the_water_rise(self):
        r = {x['flow_fraction']: x for x in csv_rows('carnot_low_load.csv')}['0.05']
        self.assertEqual(f"{float(r['COP_model']):.2f}", '9.28')
        self.assertIn(f"{float(r['COP_approach_frozen']):.2f}", self.t)
        self.assertIn(f"{float(r['COP_condenser_water_rise_frozen']):.2f}", self.t)
        self.assertIn('冷却水の温度上昇', self.t)

    def test_the_cop_rises_with_the_condenser_temperature_inside_the_range_at_part_load(self):
        rows = {r['flow_fraction']: r['COP_rises_inside_12.78_26.67'] == 'True' for r in csv_rows('tcon_rise.csv')}
        for k in ('0.15', '0.2', '0.3', '0.4', '0.5', '0.6', '0.65'):
            self.assertTrue(rows[k], k)
        for k in ('0.66', '0.7', '0.8', '1'):
            self.assertFalse(rows[k], k)
        self.assertNotIn('「冷却水が冷たいほど良い」は範囲の中だけで', self.t)
        self.assertNotIn('記録の範囲（26.67 ℃以下）の中だけです', self.t)
        self.assertRegex(self.t, r'0\.15〜0\.65')

    def test_the_evaporator_set_point_sign_has_its_reason(self):
        s = sentence(self.t, '1 K 上げ')
        self.assertIn('`capFunT`', s)
        r = {x['flow_fraction']: x for x in csv_rows('sens_evap.csv')}
        self.assertIn(f"{100 * (float(r['1.0']['capFunT_ratio']) - 1):.1f}", s)

    def test_the_fixed_approach_is_compared_with_both_york_and_merkel(self):
        self.assertIn('Merkel', sentence(self.t, '過大評価'))

    def test_the_fan_off_outlet_is_one_value_not_a_range_of_tens(self):
        self.assertNotIn('32 ℃台', self.t)
        self.assertIn('約 32 ℃', self.t)

    def test_the_merkel_gap_is_traced_to_the_straight_saturation_line(self):
        self.assertNotIn('切り分けていません', self.t)
        rows = csv_rows('merkel_straight.csv')[:-1]
        with_ua = max(abs(float(r['diff_straight_line_with_UA_factor_K'])) for r in rows)
        without = max(abs(float(r['diff_straight_line_without_UA_factor_K'])) for r in rows)
        s = sentence(self.t, '直線')
        self.assertIn('1.0039', s)
        # the two maxima sit in the verification table (a condition-by-value table), the sentence names the factor
        row = next(ln for ln in self.t.splitlines() if ln.startswith('| Merkel の ε-NTU の弦'))
        self.assertIn(f'{with_ua:.4f}', row)
        self.assertIn(f'{without:.3f}', row)

    def test_the_york_bounds_are_not_attributed_to_the_coefficient_file(self):
        self.assertNotIn('27 係数と入力の範囲', self.t)
        self.assertNotIn('[1141]', sentence(self.t, '−34.4').split('範囲')[1])
        self.assertIn('BoundsYorkCalc', self.t)
        refs = read(ROOT / 'book/references.md')
        self.assertNotRegex(next(ln for ln in refs.splitlines() if ln.startswith('[1141]')), '入力の範囲、湿球')

    def test_the_evaporation_figure_is_not_called_an_upper_bound(self):
        q = {r['TWat_C']: r for r in csv_rows('evap_bound.csv')}
        s = sentence(self.t, 'Q/h_fg')
        self.assertIn(f"{float(q['33.52']['bound_kg_s']):.4f}", s)
        self.assertNotIn('上限としてだけ', s)

    def test_the_ice_discharge_and_empty_time_come_from_the_60_s_record(self):
        c = quantities('ice_checks.csv')
        rows = csv_rows('ice_discharge_start.csv')
        steady = min(float(r['tan_Q_flow_W']) for r in rows if int(float(r['time_s'])) == 43380)
        self.assertNotIn('−27.0 kW', self.t)
        self.assertNotIn('18.8 時間', self.t)
        self.assertIn(f'−{-steady / 1000:.1f} kW', self.t)
        self.assertIn(f"−{-float(c['ice_q_min_W']) / 1000:.1f} kW", self.t)
        self.assertIn(f"{float(c['ice_first_row_below_1e-6_s']) / 3600:.1f} 時間", self.t)

    def test_the_ice_curve_agreement_is_measured_on_every_60_s_row(self):
        c = quantities('ice_checks.csv')
        self.assertEqual(c['ice_curve_rows_over_1e-6'], '1')
        self.assertLess(float(c['ice_curve_max_relative_difference_without_the_switching_instant']), 1e-12)
        self.assertNotIn('2.7e-8', self.t)
        self.assertIn(f"{float(c['ice_curve_max_relative_difference_without_the_switching_instant']):.0e}".replace('e-0', 'e-'), self.t)
        self.assertIn(str(int(c['ice_curve_rows_compared']) - 1), self.t)

    def test_the_soc_start_zero_block_names_the_edge_and_the_control_run(self):
        c = quantities('ice_checks.csv')
        s = sentence(self.t, 'SOC_start = 0')
        self.assertIn('偽から真', s)
        self.assertIn(f"{float(c['delayed_soc_max']):.3f}", self.t)
        self.assertEqual(c['delayed_finished'], 'True')

    def test_the_pcm_numbers_are_shown_with_the_digits_that_reproduce_the_ratio(self):
        self.assertNotIn('5.4 kJ/kg', self.t)
        row = next(ln for ln in self.t.splitlines() if ln.startswith('| `PCM020`'))
        self.assertIn(f'{1341 * 4 / 1000:.2f}', row)
        self.assertIn(f'{38900 / (1341 * 4):.1f}', row)
        self.assertEqual(f'{38900 / (1341 * 4):.1f}', '7.3')
        self.assertIn('ボード', sentence(self.t, '`PCM020`'))

    def test_the_fan_support_points_include_zero(self):
        self.assertIn('（0、0.1、0.3、0.6、1）', self.t)

    def test_the_run_class_and_the_unverified_notes_stay(self):
        self.assertIn('1.27.2 と Buildings v12.1.0 では未実行', self.t)
        self.assertIn('【未確認】', self.t)

    def test_the_prose_fits_the_limit(self):
        self.assertLessEqual(prose_chars(self.t), 4000)


class PageL38(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = page(L38)

    def test_the_plant_cop_numerator_is_the_load(self):
        q = quantities('plant_cop.csv')
        self.assertEqual(f"{float(q['plant_COP_load_over_total']):.2f}", '3.73')
        self.assertNotIn('3.76', self.t)
        s = sentence(self.t, '分子にして')
        self.assertIn('3.73', s)
        self.assertIn('負荷', s)
        self.assertIn(f"{float(q['drop_load_basis_vs_chiller_percent']):.1f} %", self.t)

    def test_the_sweep_table_uses_the_same_definition(self):
        q = quantities('plant_cop.csv')
        want = {'18': 'tcon18', '22': 'base', '24': 'tcon24', '26': 'tcon26', '28': 'tcon28', '30': 'tcon30', '32': 'tcon32'}
        for k, tag in want.items():
            row = table_rows(self.t, k)
            self.assertEqual(len(row), 1, k)
            self.assertEqual(row[0][4], f"{float(q[f'sweep_{tag}_plant_COP_load_over_total']):.2f}", k)

    def test_the_variable_flow_numbers_come_from_the_fine_step_integral(self):
        q = quantities('cube_law.csv')
        self.assertAlmostEqual(float(q['cube_law_fine_steps_kWh']), float(q['omc_variable_flow_pump_kWh']), delta=2e-4)
        self.assertEqual(f"{float(q['exponent_that_reproduces_omc_with_fine_steps']):.2f}", '3.00')
        s = sentence(self.t, '3 乗則')
        self.assertIn(f"{float(q['cube_law_fine_steps_kWh']):.2f}", s)
        self.assertIn('3.00', s)
        self.assertNotIn('3.04', self.t)
        self.assertNotIn('2.99', self.t)
        c = quantities('plant_cop.csv')
        self.assertIn(f"{float(c['variable_flow_plant_COP_load_over_total']):.2f}", sentence(self.t, '総電力は 888.6'))
        self.assertIn(f"{float(q['fraction_of_day_at_the_30_percent_floor']) * 100:.0f} %", self.t)

    def test_the_pump_efficiency_and_the_density_are_read_from_the_source(self):
        q = quantities('pump_density.csv')
        self.assertAlmostEqual(float(q['rho_995.586_eta_0.49_chw_W']), float(q['omc_chw_W']), delta=0.01)
        self.assertAlmostEqual(float(q['rho_995.586_eta_0.49_cw_W']), float(q['omc_cw_W']), delta=0.01)
        self.assertNotIn('ソースを読まず', self.t)
        self.assertIn('0.7 × 0.7', self.t)
        self.assertIn('995.586', self.t)

    def test_the_rated_chilled_water_flow_is_stated_with_the_cp_that_gives_it(self):
        q = quantities('pump_density.csv')
        self.assertEqual(f"{float(q['rated_flow_from_the_capacity_kg_s']):.2f}", '10.34')
        self.assertIn('10.34 kg/s', sentence(self.t, '471.2 kW ÷'))

    def test_the_python_chiller_gap_is_the_pump_heat(self):
        rows = {(r['flow'], r['steps_per_hour'], r['pump_heat_in_the_load']): r for r in csv_rows('plant_pump_heat.csv')}
        with_heat = float(rows[('fixed_flow', '2', 'True')]['chiller_kWh'])
        self.assertAlmostEqual(with_heat, 743.2, delta=1.0)
        self.assertNotIn('チラーの差の原因は切り分けていません', self.t)
        self.assertRegex(self.t, r'冷水ポンプの熱[^。]*' + f'{with_heat:.1f}')

    def test_the_flat_chiller_power_is_a_cancellation(self):
        rows = {(r['curves'], r['TConSet_C']): float(r['chiller_kWh']) for r in csv_rows('plant_counterfactual.csv')}
        self.assertIn('相殺', self.t)
        for key in (('capFunT_frozen', '18'), ('capFunT_frozen', '26'), ('EIRFunT_frozen', '18'), ('EIRFunT_frozen', '26')):
            self.assertIn(f'{rows[key]:.0f}', self.t, key)

    def test_the_two_set_point_sentences_say_what_the_records_show(self):
        self.assertNotIn('設定を上げれば効率が良い、は全負荷だけです', self.t)
        self.assertNotIn('「設定を上げれば最適点がある」は', self.t)

    def test_the_staging_reason_covers_loads_above_the_peak(self):
        rows = {r['TCon_C']: r for r in csv_rows('staging_margin.csv')}
        self.assertEqual(rows['26.67']['two_chillers_win'], '0')
        self.assertIn(f"{min(float(r['closest_ratio_two_over_one']) for r in rows.values()):.2f}", self.t)
        self.assertIn(f"{float(rows['26.67']['COP_at_half_of_1']):.2f}", self.t)
        self.assertIn(f"{float(rows['26.67']['COP_at_half_of_0.76']):.2f}", self.t)
        self.assertNotIn('2 台に分けると各台の負荷率が下がります', self.t)

    def test_the_humidity_basis_is_named(self):
        self.assertIn('乾き空気', sentence(self.t, '9 g/kg'))

    def test_the_common_error_names_the_pump_heat_share(self):
        self.assertNotIn('ファンとポンプで 19.3 % 低く', self.t)

    def test_the_unnumbered_sources_are_listed_as_unverified(self):
        self.assertIn('FlowMachineInterface', self.t)
        self.assertIn('1.27.2 と Buildings v12.1.0 では未実行', self.t)

    def test_the_prose_fits_the_limit(self):
        self.assertLessEqual(prose_chars(self.t), 4000)


class ExercisesAndGlossary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = read(DEEP / 'exercises/plant.md')
        cls.ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', text.partition('\n## 解答\n')[2], re.M | re.S)}
        cls.gloss = read(ROOT / 'book/glossary.md')

    def test_the_answers_carry_the_audited_facts(self):
        self.assertIn('995.586', self.ans['L3-8-1'])
        self.assertIn('3.73', self.ans['L3-8-2'])
        self.assertIn('4.66', self.ans['L3-8-2'])
        self.assertIn('ポンプの熱', self.ans['L3-8-2'])
        self.assertIn('4.6 %、5.7 %、6.3 %', self.ans['L3-9-2'])
        self.assertIn('一定', self.ans['L3-9-1'])

    def test_the_glossary_entries_follow_the_pages(self):
        line = lambda key: next(ln for ln in self.gloss.splitlines() if ln.startswith(key))
        cop = line('- **プラント COP**')
        self.assertIn('3.73', cop)
        self.assertNotIn('3.76', cop)
        plr = line('- **部分負荷率（PLR）**')
        self.assertIn('PLRMin', plr)
        self.assertIn('PLR2', plr)
        self.assertIn('範囲の中', line('- **EIR 曲線（係数法）**'))


if __name__ == '__main__':
    unittest.main()
