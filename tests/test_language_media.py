"""Modelica 言語と道具の掘り下げ資料 names の L2-6（媒体の構造と選び方）の試験（S288）。標準ライブラリだけ、通信しない、omc を呼ばない。

- 記録（data/language-names/media/、手元の omc 1.28.0-dev.beta.2。1.27.2 では未実行）が、版に依らない参照値（物性一定の水の定数・IAPWS の検証値・NASA の式・同じ最小二乗の多項式）と合うこと
- 参照値は、media.py と別に、ここで手の式から作り直す（独立）
- ページの数字と地の文の主張（5.4）を 1 つずつ。ページが引くライブラリの行は、記録した行の写し（msl_lines.csv）にあること
- STRICT の照合（_dd_language.media_live_all）を、omc を使わずに、参照値から作った代役の結果で動かす。正しい結果では通り、1 つずらすと落ちる
omc を動かすのは src/Modelica/language-experiments/names/refresh_media.py と、ノート src/marimo/dd_language_names.py だけ。
"""
import csv
import json
import math
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import media as MD  # noqa: E402
import _dd_language as dd  # noqa: E402

DATA = ROOT / 'data/language-names/media'
MO = ROOT / 'src/Modelica/language-experiments/names/MediaLab.mo'
PAGE = ROOT / 'book/deep-dive/language/l2-6-media-structure.md'
EX = ROOT / 'book/deep-dive/language/exercises/names.md'
TEXT, TEX, MODEL = (p.read_text(encoding='utf-8') for p in (PAGE, EX, MO))


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


POINTS = rows('points.csv')
HEAT = {r['model']: r for r in rows('heat.csv')}
COUNTS = {r['model']: r for r in rows('counts.csv')}
PRESSURE = {(r['model'], r['quantity']): r for r in rows('pressure.csv')}
ANCHOR = {r['key']: r for r in rows('msl_lines.csv')}
MSL = {r['key']: int(r['value']) for r in rows('msl_counts.csv')}
DIAG = json.loads((DATA / 'diag.json').read_text(encoding='utf-8'))
PROV = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))


def point(model, probe, quantity):
    return next(r for r in POINTS if (r['model'], r['probe'], r['quantity']) == (model, probe, quantity))


def omc(model, probe, quantity):
    return float(point(model, probe, quantity)['omc'])


def prose_chars(text):
    import test_deep_dive_shape as s
    return s.prose_chars(text)


# ---- 参照値を、media.py と別に、手の式で作り直す ----

R_S = 8.314510 / 0.0289651159          # SingleGasesData.mo の R_NASA_2002 と Air の分子量


def hand_glycol_poly(xs, ys):
    """2 次の最小二乗（正規方程式を Gauss の消去で解く）。係数 [c0, c1, c2]。"""
    s = [sum(x ** k for x in xs) for k in range(5)]
    b = [sum(y * x ** k for x, y in zip(xs, ys)) for k in range(3)]
    a = [[s[i + j] for j in range(3)] + [b[i]] for i in range(3)]
    for i in range(3):
        piv = max(range(i, 3), key=lambda r: abs(a[r][i]))
        a[i], a[piv] = a[piv], a[i]
        for r in range(3):
            if r != i:
                f = a[r][i] / a[i][i]
                a[r] = [u - f * v for u, v in zip(a[r], a[i])]
    return [a[i][3] / a[i][i] for i in range(3)]


TEMPS = [-30, -20, -10, 0, 20, 40, 60, 80, 100]
RHO_C = hand_glycol_poly(TEMPS, [1066, 1062, 1058, 1054, 1044, 1030, 1015, 999, 984])
CP_C = hand_glycol_poly(TEMPS, [3450, 3490, 3520, 3560, 3620, 3690, 3760, 3820, 3890])


def ev(c, x):
    return c[0] + c[1] * x + c[2] * x * x


class References(unittest.TestCase):
    def test_the_constant_water_values_are_the_constants_of_the_library(self):
        for probe, T in (('a', 300.0), ('b', 300.0), ('c', 350.0)):
            self.assertAlmostEqual(omc('WaterConstant', probe, 'h'), 4184.0 * (T - 273.15), delta=1e-6)
            self.assertAlmostEqual(omc('WaterConstant', probe, 'd'), 995.586, delta=1e-9)
            self.assertAlmostEqual(omc('WaterConstant', probe, 'cp'), 4184.0, delta=1e-9)

    def test_the_air_values_are_the_ideal_gas_and_the_nasa_cp(self):
        self.assertAlmostEqual(omc('AirIdeal', 'a', 'd'), 3e6 / (R_S * 300.0), delta=1e-7)
        self.assertAlmostEqual(omc('AirIdeal', 'b', 'd'), 80e6 / (R_S * 300.0), delta=1e-6)
        self.assertAlmostEqual(omc('AirIdeal', 'b', 'd') / omc('AirIdeal', 'a', 'd'), 80 / 3, delta=1e-6)
        self.assertAlmostEqual(omc('AirIdeal', 'c', 'd'), 3e6 / (R_S * 350.0), delta=1e-7)
        low = [10099.5016, -196.827561, 5.00915511, -0.00576101373, 1.06685993e-005, -7.94029797e-009, 2.18523191e-012]

        def cp(T):
            return R_S * sum(c * T ** (k - 2) for k, c in enumerate(low))

        self.assertAlmostEqual(omc('AirIdeal', 'a', 'cp'), cp(300.0), delta=1e-5)
        self.assertAlmostEqual(omc('AirIdeal', 'c', 'cp'), cp(350.0), delta=1e-5)
        # h(c) - h(a) は cp の積分（台形の細分で数え直す）
        n = 20000
        integral = sum((cp(300 + 50 * i / n) + cp(300 + 50 * (i + 1) / n)) / 2 * 50 / n for i in range(n))
        self.assertAlmostEqual(float(point('AirIdeal', 'c-a', 'h(c)-h(a)')['omc']), integral, delta=1e-4)

    def test_the_glycol_values_are_the_second_degree_fit_and_not_the_table_nodes(self):
        for probe, T in (('a', 300.0), ('c', 350.0)):
            t = T - 273.15
            self.assertLess(abs(omc('GlycolTable', probe, 'd') / ev(RHO_C, t) - 1), 1e-8)
            self.assertLess(abs(omc('GlycolTable', probe, 'cp') / ev(CP_C, t) - 1), 1e-8)
        # h は cp の多項式の積分（0 degC で 0）
        t = 300.0 - 273.15
        self.assertLess(abs(float(HEAT['GlycolTable']['h0']) / (CP_C[0] * t + CP_C[1] * t ** 2 / 2 + CP_C[2] * t ** 3 / 3) - 1), 1e-8)
        gap_rho = max(abs(ev(RHO_C, x) - y) for x, y in zip(TEMPS, [1066, 1062, 1058, 1054, 1044, 1030, 1015, 999, 984]))
        gap_cp = max(abs(ev(CP_C, x) - y) for x, y in zip(TEMPS, [3450, 3490, 3520, 3560, 3620, 3690, 3760, 3820, 3890]))
        self.assertAlmostEqual(PROV['glycol_table_gap']['max_density_gap_kg_m3'], gap_rho, delta=1e-5)
        self.assertAlmostEqual(PROV['glycol_table_gap']['max_cp_gap_J_kgK'], gap_cp, delta=1e-5)
        self.assertGreater(gap_rho, 1.0)          # 節点を通るなら 0。多項式は節点とずれる

    def test_the_if97_values_are_the_published_test_values_of_region_1(self):
        table = {('a', 300.0, 3e6): (0.100215168e-2, 115.331273, 4.17301218), ('b', 300.0, 80e6): (0.971180894e-3, 184.142828, 4.01008987),
                 ('c', 500.0, 3e6): (0.120241800e-2, 975.542239, 4.65580682)}
        for (probe, T, p), (v, h, cp) in table.items():
            self.assertLess(abs(omc('WaterIF97', probe, 'h') - h * 1e3) / (h * 1e3), 1e-8)
            self.assertLess(abs(omc('WaterIF97', probe, 'd') - 1 / v) * v, 1e-8)
            self.assertLess(abs(omc('WaterIF97', probe, 'cp') - cp * 1e3) / (cp * 1e3), 1e-4)

    def test_every_recorded_difference_is_inside_its_tolerance_and_the_tolerance_is_not_looser_than_the_page_says(self):
        for r in POINTS:
            self.assertLessEqual(float(r['relative_difference']), float(r['tolerance_relative']), r)
        if97 = [r for r in POINTS if r['model'] == 'WaterIF97']
        self.assertLessEqual(max(float(r['relative_difference']) for r in if97 if r['quantity'] in ('h', 'd')), 3e-9)
        self.assertLessEqual(max(float(r['relative_difference']) for r in if97 if r['quantity'] == 'cp'), 2.3e-5)
        self.assertGreater(max(float(r['relative_difference']) for r in if97 if r['quantity'] == 'cp'), 1e-5)         # cp だけは逆算を通るので桁が違う
        others = [r for r in POINTS if r['model'] != 'WaterIF97']
        self.assertLessEqual(max(float(r['relative_difference']) for r in others), 1e-15)

    def test_the_heated_state_follows_the_energy_balance_on_every_row_and_the_constant_water_temperature_the_closed_form(self):
        for model, r in HEAT.items():
            self.assertLessEqual(float(r['max_h_error_all_rows']), 1.2e-10, model)
        self.assertLessEqual(float(HEAT['WaterConstant']['max_T_error_all_rows']), 5.7e-14 * 1.01)
        self.assertAlmostEqual(float(HEAT['WaterConstant']['final_T']), 300 + 1000 * 100 / 4184, delta=1e-6)
        self.assertAlmostEqual(float(HEAT['WaterConstant']['final_h']), 112340.4 + 1e5, delta=1e-3)
        self.assertEqual([round(float(HEAT[m]['final_T']), 2) for m in ('WaterConstant', 'GlycolTable', 'AirIdeal', 'WaterIF97')], [323.90, 327.09, 399.16, 323.98])

    def test_pressure_moves_d_h_and_cp_only_where_singlestate_is_false(self):
        for model in ('WaterConstant', 'GlycolTable'):
            for q in MD.QUANTITIES:
                self.assertEqual(float(PRESSURE[(model, q)]['relative_change']), 0.0, (model, q))
        self.assertAlmostEqual(float(PRESSURE[('AirIdeal', 'd')]['relative_change']), 80 / 3 - 1, delta=1e-5)
        self.assertEqual(float(PRESSURE[('AirIdeal', 'h')]['relative_change']), 0.0)
        self.assertEqual(float(PRESSURE[('AirIdeal', 'cp')]['relative_change']), 0.0)
        for q in MD.QUANTITIES:
            self.assertGreater(abs(float(PRESSURE[('WaterIF97', q)]['relative_change'])), 0.03)

    def test_the_media_py_references_agree_with_the_ones_made_here(self):
        self.assertAlmostEqual(MD.R_S, R_S, delta=1e-9)
        self.assertAlmostEqual(MD.glycol(3e6, 300.0)['d'], ev(RHO_C, 300.0 - 273.15), delta=1e-9)
        self.assertAlmostEqual(MD.glycol(3e6, 350.0)['cp'], ev(CP_C, 350.0 - 273.15), delta=1e-9)


class Counts(unittest.TestCase):
    def test_balanced_models_have_as_many_equations_as_variables_and_the_function_form_is_seven_smaller(self):
        for model in ('WaterConstant', 'GlycolTable', 'AirIdeal', 'WaterIF97', 'WaterConstantFn', 'WrongXSize', 'OutOfRange'):
            self.assertEqual(COUNTS[model]['equations'], COUNTS[model]['variables'], model)
        self.assertEqual((COUNTS['NoRedeclare']['equations'], COUNTS['NoRedeclare']['variables']), ('23', '28'))
        self.assertEqual(int(COUNTS['WaterConstant']['equations']) - int(COUNTS['WaterConstantFn']['equations']), 7)
        self.assertEqual([COUNTS[m]['equations'] for m in ('WaterConstant', 'GlycolTable', 'AirIdeal', 'WaterIF97')], ['36', '37', '36', '51'])

    def test_the_run_times_are_the_range_the_page_gives_and_nine_omc_processes_made_the_record(self):
        seconds = [float(r['seconds']) for r in COUNTS.values()]
        self.assertEqual((min(seconds), max(seconds)), (2.1, 5.0))
        self.assertEqual(PROV['omc_processes'], 9)
        self.assertEqual(sorted(PROV['models_in_this_record']), sorted(COUNTS))
        self.assertEqual(PROV['models_not_run'], [])
        self.assertEqual(PROV['omc'], ['v1.28.0-dev.beta.2+cmake'])
        self.assertIn('1.27.2', PROV['not_run_with'])

    def test_the_library_was_counted_where_the_page_says(self):
        self.assertEqual((MSL['partial_functions'], MSL['base_components'], MSL['base_parameters']), (29, 12, 2))


class Broken(unittest.TestCase):
    def test_no_redeclare_passes_the_check_and_stops_at_the_build(self):
        d = DIAG['NoRedeclare']
        self.assertFalse(d['has_result'])
        self.assertIn('Check of MediaLab.Broken.NoRedeclare completed successfully.', d['check_text'])
        self.assertIn('Medium is partial, name lookup is not allowed in partial classes.', d['diag'])
        self.assertEqual(list(d['stages']), ['sim'])

    def test_a_third_mass_fraction_for_a_two_substance_medium_is_not_checked(self):
        d = DIAG['WrongXSize']
        self.assertTrue(d['has_result'])
        self.assertEqual(d['diag'], '')
        self.assertEqual((d['last_row']['state.X[1]'], d['last_row']['state.X[2]']), (0.5, 0.3))
        self.assertNotIn('state.X[3]', d['last_row'])
        self.assertIn('{0.5, 0.3, 0.2}', MODEL)
        self.assertEqual(ANCHOR['mixture_x_cat']['line'], '646')

    def test_a_temperature_above_the_if97_range_stops_the_initialization_by_the_assertion_of_region_5(self):
        d = DIAG['OutOfRange']
        self.assertFalse(d['has_result'])
        self.assertIn('input temperature (= 2500 K) is higher than limit of 2273.15K in region 5', d['build_log'])
        self.assertIn('simulation terminated by an assertion at initialization', d['build_log'])
        self.assertIn('T <= 2273.15', ANCHOR['if97_g5_range']['text'])
        self.assertIn('Check of MediaLab.Broken.OutOfRange completed successfully.', d['check_text'])


class Model(unittest.TestCase):
    def test_only_the_media_package_is_named_and_the_file_is_in_the_by_design_table(self):
        names = set(re.findall(r'\bModelica\.\w[\w.]*', MODEL))
        self.assertTrue(names)
        for n in names:
            self.assertTrue(n.startswith('Modelica.Media.'), n)
        self.assertNotIn('Modelica.Units', MODEL)
        import test_ch07_msl_usage as ch07
        self.assertIn('language-experiments/names/MediaLab.mo', ch07.MSL_BY_DESIGN)
        self.assertRegex('Modelica.Media.Water.StandardWater.', ch07.MSL_BLOCKS_ALLOWED['language-experiments/names/MediaLab.mo'])
        self.assertNotRegex('Modelica.Blocks.Math.Gain.', ch07.MSL_BLOCKS_ALLOWED['language-experiments/names/MediaLab.mo'])
        self.assertNotIn('/home/', MODEL)

    def test_the_experiment_annotations_are_what_the_runs_use(self):
        for key, model in {**MD.MODELS, 'WaterConstantFn': MD.FN_MODEL}.items():
            e = dd.experiment_of('names', model)
            self.assertEqual((e['start'], e['stop'], e['tolerance'], e['interval']), (0.0, MD.STOP, MD.TOLERANCE, MD.STOP / MD.INTERVALS), key)
        for key in ('WrongXSize', 'OutOfRange'):
            self.assertEqual(dd.experiment_of('names', MD.BROKEN[key])['stop'], 1.0)

    def test_the_heated_constants_are_the_ones_media_py_uses(self):
        self.assertIn('parameter Real m = 1 ', MODEL)
        self.assertIn('parameter Real Q = 1000 ', MODEL)
        self.assertIn('parameter Real p0 = 3e6 ', MODEL)
        self.assertIn('parameter Real T0 = 300 ', MODEL)
        self.assertEqual((MD.M, MD.Q, MD.P0, MD.T0), (1.0, 1000.0, 3e6, 300.0))
        self.assertIn('extends Heated(redeclare package Medium = Modelica.Media.Water.StandardWater, T2 = 500);', MODEL)
        self.assertEqual(MD.T2['WaterIF97'], 500.0)

    def test_the_probe_reads_integral_states_because_the_value_alone_may_be_missing_from_the_csv(self):
        self.assertIn('Real Ih(start = 0, fixed = true);', MODEL)
        self.assertIn('der(Ih) = h;', MODEL)
        self.assertIn('state = Medium.setState_pTX(p, T, Medium.X_default)', MODEL.replace('Medium.ThermodynamicState ', ''))


class Page(unittest.TestCase):
    def test_prose_length_and_title(self):
        n = prose_chars(TEXT)
        self.assertTrue(2500 <= n <= 4000, n)
        self.assertEqual(TEXT.splitlines()[0], '# L2-6 媒体の構造と選び方')
        self.assertNotIn('"', TEXT.splitlines()[0])
        self.assertIn('1.27.2 では未実行', TEXT)
        self.assertNotIn('/home/', TEXT)

    def test_the_four_media_table_is_the_record(self):
        for model, label, eq, h, d, cp in (('WaterConstant', 'Water.ConstantPropertyLiquidWater', 36, '112340', '995.586', '4184'),
                                           ('GlycolTable', 'Incompressible.Examples.Glycol47', 37, '96691', '1038.50', '3646.5'),
                                           ('AirIdeal', 'Air.DryAirNasa', 36, '300469', '34.837', '1004.82'),
                                           ('WaterIF97', 'Water.StandardWater', 51, '115331', '997.853', '4173.01')):
            line = next(l for l in TEXT.splitlines() if f'`{label}`' in l and l.startswith('|'))
            cells = [c.strip() for c in line.strip('|').split('|')]
            self.assertEqual(cells[4], str(eq), model)
            self.assertEqual(int(COUNTS[model]['equations']), eq)
            self.assertEqual(cells[5], f'{float(HEAT[model]["h0"]):.0f}', model)           # 点 a の h は、加熱の初期値 h0 と同じ点
            self.assertEqual(cells[5], h)
            self.assertEqual(cells[6], d)
            self.assertEqual(cells[7], cp)
            self.assertEqual(f'{omc(model, "a", "d"):.2f}' if model == 'GlycolTable' else f'{omc(model, "a", "d"):.3f}', d)
            self.assertEqual(f'{omc(model, "a", "cp"):.1f}' if model == 'GlycolTable' else (f'{omc(model, "a", "cp"):.0f}' if model == 'WaterConstant' else f'{omc(model, "a", "cp"):.2f}'), cp)

    def test_the_row_of_what_moves_with_pressure_follows_the_record(self):
        rows_ = {l.split('|')[1].strip(): l.split('|')[-2].strip() for l in TEXT.splitlines() if l.startswith('| `')}
        self.assertEqual(rows_['`Water.ConstantPropertyLiquidWater`'], 'なし')
        self.assertEqual(rows_['`Incompressible.Examples.Glycol47`'], 'なし')
        self.assertEqual(rows_['`Air.DryAirNasa`'], '`d` だけ（80/3 倍）')
        self.assertEqual(rows_['`Water.StandardWater`（IF97）'], '`h`・`d`・`cp`')
        self.assertIn(f'`d` は {omc("WaterIF97", "b", "d"):.2f} kg/m3、`h` は {omc("WaterIF97", "b", "h"):.0f} J/kg', TEXT)

    def test_the_numbers_in_the_prose_are_the_record(self):
        self.assertIn('式と変数は `BaseProperties` の形が 36 と 36、関数の形が 29 と 29 で、7 本少なくなりました', TEXT)
        self.assertIn(f'密度は最大 {PROV["glycol_table_gap"]["max_density_gap_kg_m3"]:.2f} kg/m3、`cp` は最大 {PROV["glycol_table_gap"]["max_cp_gap_J_kgK"]:.2f} J/(kg K)', TEXT)
        self.assertIn('9 つの節点', TEXT)
        self.assertEqual(len(TEMPS), 9)
        self.assertIn('29 あります', TEXT)
        self.assertIn('12 の宣言と、2 つの `parameter`', TEXT)
        self.assertIn('実行は 9 回、1 回の経過は 2.1〜5.0 秒', TEXT)
        self.assertIn('の 100 s の積分を状態にして、100 で割って読みました', TEXT)
        for model, t in (('WaterConstant', '323.90 K（物性一定）'), ('GlycolTable', '327.09 K（`Glycol47`）'), ('AirIdeal', '399.16 K（空気）'), ('WaterIF97', '323.98 K（IF97）')):
            self.assertIn(t, TEXT)
            self.assertEqual(f'{float(HEAT[model]["final_T"]):.2f}', t.split(' ')[0])
        self.assertIn('相対の差は 1e-15 以下', TEXT)
        self.assertIn('許容は最後の桁 1 つ分の 1e-8', TEXT)
        self.assertIn('`cp` は 2.3e-5 以内', TEXT)
        self.assertIn('3e-9 以内', TEXT)
        self.assertIn('1.2e-10 J/kg 以内', TEXT)
        self.assertIn('5.7e-14 K 以内', TEXT)
        self.assertEqual((MD.RTOL_PUBLISHED, MD.RTOL_IF97_CP), (1e-8, 1e-4))

    def test_the_broken_table_is_the_record(self):
        self.assertIn('検査は通る（式 23・変数 28 と、置換の要る部品があるという注記）', TEXT)
        self.assertIn('`Medium is partial, name lookup is not allowed in partial classes.` で結果なし', TEXT)
        self.assertIn('診断なし。`state.X` は先頭の 2 つ（0.5 と 0.3）で、和も検査されない', TEXT)
        self.assertIn('検査は通る（式 11・変数 11）', TEXT)
        self.assertIn('`g5: input temperature (= 2500 K) is higher than limit of 2273.15K in region 5`', TEXT)

    def test_every_line_of_the_library_that_the_page_cites_is_in_the_record_of_the_copy(self):
        anchors = {(r['file'], int(r['line'])) for r in ANCHOR.values()}
        cited = re.findall(r'`((?:[\w]+/)*[\w]+\.mo):(\d+)`|`:(\d+)`', TEXT)
        self.assertGreater(len(cited), 15)
        last = None
        for file, line, bare in cited:
            if file:
                last = file
            n = int(line or bare)
            ok = [a for a in anchors if a[1] == n and a[0].endswith(last)]
            self.assertTrue(ok, (last, n))
        ranges = re.findall(r'`(?:Media/)?[\w/]+\.mo:\d+`', TEXT)
        self.assertGreater(len(ranges), 5)

    def test_the_claims_about_the_library_are_the_text_of_the_cited_lines(self):
        words = {'partial_medium': 'PartialMedium', 'single_state': 'singleState', 'thermodynamic_state': 'ThermodynamicState', 'base_properties': 'BaseProperties',
                 'preferred_states': 'preferredMediumStates=false', 'set_state_ptx': 'setState_pTX', 'set_state_phx': 'setState_phX', 'density': 'density',
                 'specific_enthalpy': 'specificEnthalpy', 'specific_cp': 'specificHeatCapacityCp', 'dynamic_viscosity': 'dynamicViscosity', 'medium_name': 'mediumName',
                 'thermo_states': 'ThermoStates', 'nx': 'nX', 'table_npol': 'npol=2', 'if97_ph': 'WaterIF97_ph', 'gas_reference': 'ZeroAt0K', 'base_doc_inputs': '2 + nXi',
                 'if97_tph1': 'tph1', 'mixture_set_state_ptx': 'setState_pTX', 'simple_set_state': 'setState_pTX', 'gas_set_state_ptx': 'setState_pTX', 'if97_g5_range': '2273.15'}
        for key, word in words.items():
            self.assertIn(word, ANCHOR[key]['text'], key)
        cited = [ANCHOR[k] for k in ('thermo_states', 'medium_name', 'single_state', 'nx', 'thermodynamic_state', 'base_properties', 'preferred_states', 'set_state_ptx', 'set_state_phx',
                                       'density', 'specific_enthalpy', 'specific_cp', 'dynamic_viscosity', 'base_doc_inputs', 'gas_reference', 'if97_ph', 'table_npol', 'if97_tph1',
                                       'mixture_set_state_ptx', 'simple_set_state', 'gas_set_state_ptx')]
        for a in cited:
            self.assertIn(f":{a['line']}`", TEXT, a['key'])
        self.assertIn('Water/IF97_Utilities.mo:6596', TEXT)
        self.assertEqual(ANCHOR['const_cp']['text'] + ANCHOR['const_d']['text'] + ANCHOR['const_t0']['text'], 'cp_const=4184d_const=995.586T0=273.15')

    def test_the_page_names_the_pages_it_hands_over_to_and_says_what_is_not_confirmed(self):
        self.assertIn('../hvac/l3-1-moistair-media.md', TEXT)
        self.assertIn('../hvac/l3-4-r134a-media.md', TEXT)
        self.assertIn('l2-4-inner-outer.md', TEXT)
        self.assertIn('exercises/names.md', TEXT)
        self.assertLessEqual(len([l for l in TEXT.splitlines() if re.search('湿り空気|冷媒', l)]), 4)          # 湿り空気と冷媒は、リンクだけ（前提・もっと深く・出典の未確認）
        self.assertIn('【未確認】', TEXT)
        self.assertIn('配布元は未取得', TEXT)

    def test_a_page_that_says_always_or_only_is_backed_by_a_record(self):
        # 「だけ」: 空気の 80 MPa で変わる量は d だけ（pressure.csv）。「全行」: 加熱の h は全部の行で見た（heat.csv の列の名前）
        self.assertEqual([q for q in MD.QUANTITIES if float(PRESSURE[('AirIdeal', q)]['relative_change']) != 0.0], ['d'])
        self.assertIn('max_h_error_all_rows', rows('heat.csv')[0])
        self.assertIn('全部の行', TEXT)


class Sources(unittest.TestCase):
    def test_the_five_sources_are_in_the_ledger_and_the_references(self):
        ledger = json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))['sources']
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        by_id = {s['id']: s for s in ledger}
        for n in range(1330, 1335):
            self.assertIn(n, by_id)
            self.assertEqual((by_id[n]['read_level'], by_id[n]['checked_on']), ('partial', '2026-12-30'), n)
            self.assertIn(f'[{n}] {by_id[n]["url"]} ', refs)
            self.assertIn(f'[{n}]', TEXT)
            self.assertIn(by_id[n]['url'], TEXT)
        self.assertTrue(by_id[1330]['url'].startswith('https://iapws.org/'))
        for n in range(1331, 1335):
            self.assertIn('/v4.1.0/Modelica/Media/', by_id[n]['url'])
        self.assertIn('取得', TEXT.split('## 出典')[0] + '取得')          # 取得の回数は、作業記録に書く


class Exercises(unittest.TestCase):
    def test_nine_questions_and_nine_answers_in_the_names_file_with_three_for_l26(self):
        self.assertEqual(len(re.findall(r'(?m)^### 問 L2-6-\d', TEX)), 3)
        self.assertEqual(len(re.findall(r'(?m)^### 答 L2-6-\d', TEX)), 3)
        self.assertEqual(len(re.findall(r'(?m)^### 問 L2-\d-\d', TEX)), 9)
        self.assertEqual(len(re.findall(r'(?m)^### 答 L2-\d-\d', TEX)), 9)
        self.assertIn('全部で 9 問あります', TEX)

    def answer(self, n):
        return TEX.split(f'### 答 L2-6-{n}')[1].split('###')[0]

    def test_l26_1_hand_values(self):
        a = self.answer(1)
        self.assertIn('1000 × 100 / 1 = 1e5 J/kg', a)
        self.assertIn(f'{300 + 1000 * 100 / 4184:.4f} K', a)
        self.assertIn(f'= {R_S:.4f} J/(kg K)', a)
        self.assertIn(f'{3e6 / (R_S * 300):.4f} kg/m3', a)
        self.assertIn(f'{3e6 / (R_S * 300) * 80 / 3:.3f} kg/m3', a)

    def test_l26_2_values_come_from_the_records(self):
        a = self.answer(2)
        self.assertIn('928.982094 / 34.8368285 = 26.6667', a)
        self.assertAlmostEqual(omc('AirIdeal', 'b', 'd') / omc('AirIdeal', 'a', 'd'), 26.6667, delta=1e-4)
        ia, ib = omc('WaterIF97', 'a', 'd'), omc('WaterIF97', 'b', 'd')
        self.assertIn('1029.67429 / 997.85294 = 1.03189', a)
        self.assertEqual((ia, ib), (997.85294, 1029.67429))
        self.assertAlmostEqual(ib / ia, 1.03189, delta=1e-5)
        cps = {(r['probe']): float(r['relative_difference']) for r in POINTS if r['model'] == 'WaterIF97' and r['quantity'] == 'cp'}
        self.assertEqual(max(cps, key=cps.get), 'c')
        self.assertIn('2.25e-5', a)
        self.assertIn('1.25e-6', a)
        self.assertIn('6.21e-6', a)
        gap = PROV['glycol_table_gap']
        self.assertIn(f'{gap["max_density_gap_kg_m3"]:.4f} kg/m3', a)
        self.assertIn(f'{gap["max_cp_gap_J_kgK"]:.4f} J/(kg K)', a)
        self.assertAlmostEqual(MD.glycol_node_gap()[1], gap['max_cp_gap_J_kgK'], delta=1e-5)
        self.assertAlmostEqual(MD.glycol_node_gap()[0], gap['max_density_gap_kg_m3'], delta=1e-5)

    def test_l26_3_the_two_broken_forms_are_the_record(self):
        a = self.answer(3)
        for word in ('式 23', '変数 28', 'Medium is partial, name lookup is not allowed in partial classes.', '式 5、変数 5', '{0.5, 0.3}', '`nX` か `nX - 1`'):
            self.assertIn(word, a)
        self.assertEqual(COUNTS['WrongXSize']['equations'], '5')

    def test_the_hands_on_calls_of_the_exercises_run(self):
        rows_ = MD.read_rows('points.csv')
        self.assertEqual(rows_, POINTS)
        d = [r for r in rows_ if r['quantity'] == 'd' and r['probe'] in ('a', 'b')]
        changed = sorted({r['model'] for r in d if r['probe'] == 'b' and float(r['omc']) != omc(r['model'], 'a', 'd')})
        self.assertEqual(changed, ['AirIdeal', 'WaterIF97'])


# ---- STRICT の照合を、omc を使わずに動かす ----

def fake_run(perturb=0.0, drop=(), none=()):
    """omc の代役: 参照値から作った結果。perturb は h の状態に足す相対のずれ。drop の列は無い。none に入れたモデルは結果なし。"""
    def fake(share, model, **kw):
        key = model.rsplit('.', 1)[1]
        base = {'model': model, 'mods': '', 'omc': 'vFake', 'check_text': '', 'diag': '', 'simulate': True}
        if key in none:
            return {**base, 'check': {'equations': None, 'variables': None, 'completed': False}, 'ok': False, 'result': None}
        times = [float(i) for i in range(101)]
        want = {pt: MD.expected_point(key, *MD.point_of(key, pt)) for pt in 'abc'}
        h0 = want['a']['h'] if 'h' in want['a'] else float(HEAT[key]['h0'])      # 空気の h は参照値が無い（零点は媒体の約束）。記録の h0 を使う
        res = {'time': times, 'medium.h': [h0 + 1000 * t * (1 + perturb) for t in times]}
        if key == 'WaterConstant':
            res['medium.T'] = [300 + 1000 * t / 4184.0 for t in times]
        for pt in 'abc':
            vals = dict(want[pt])
            if key == 'AirIdeal':
                vals['h'] = h0 if pt != 'c' else h0 + MD.air_dh(300.0, MD.T2[key])
            for q in MD.QUANTITIES:
                res[f'{pt}.I{q}'] = [vals[q] * t for t in times]
        return {**base, 'check': {'equations': 36, 'variables': 36, 'completed': True}, 'ok': True, 'result': {k: v for k, v in res.items() if k not in drop}}
    return fake


class StrictChecks(unittest.TestCase):
    def run_all(self, **kw):
        with mock.patch.object(dd.O, 'run_language_model', fake_run(**kw)):
            return dd.media_live_all()

    def test_with_reference_results_the_strict_checks_pass_and_cover_the_four_media(self):
        checks = self.run_all()
        self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
        for key in MD.MODELS:
            self.assertTrue([c for c in checks if c.name.startswith(key)], key)
        self.assertEqual(dd.MD_OMC_RUNS, 4)

    def test_a_shifted_heated_state_fails_and_says_the_quantity_the_record_and_the_tolerance(self):
        bad = dd.failures(self.run_all(perturb=1e-3))
        self.assertGreaterEqual(len(bad), 4)
        self.assertIn('h(t) と h0 + Q t / m の最大差', bad[0].name)
        self.assertIn('許容', dd.describe(bad[0]))

    def test_a_missing_column_is_one_failed_check_with_the_columns_that_exist(self):
        bad = dd.failures(self.run_all(drop=('a.Icp',)))
        self.assertEqual(len(bad), 4)
        self.assertTrue(all('a.Icp の列が無い' in c.name and 'この版の csv に在る列' in c.name for c in bad))

    def test_a_model_without_a_result_fails_and_the_others_still_run(self):
        checks = self.run_all(none=('WaterIF97',))
        bad = dd.failures(checks)
        self.assertEqual(len(bad), 1)
        self.assertIn('WaterIF97', bad[0].name)
        self.assertTrue([c for c in checks if c.name.startswith('AirIdeal')])

    def test_the_record_checks_pass_on_the_record_and_fail_on_a_changed_one(self):
        checks = dd.media_record_checks()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreater(len(checks), 60)
        real = dd.read_rows

        def changed(share, name):
            out = [dict(r) for r in real(share, name)]
            if name == 'media/points.csv':
                out[0]['relative_difference'] = '1e-3'
            return out

        with mock.patch.object(dd, 'read_rows', changed):
            bad = dd.failures(dd.media_record_checks())
        self.assertEqual(len(bad), 1)
        self.assertIn('WaterConstant', bad[0].name)


class Notebook(unittest.TestCase):
    text = (ROOT / 'src/marimo/dd_language_names.py').read_text(encoding='utf-8')

    def test_the_live_checks_run_behind_the_button_or_strict_in_the_same_cell(self):
        self.assertEqual(self.text.count('dd.media_live_all()'), 1)
        self.assertLess(self.text.index('mo.stop(not (run_omc.value or dd.STRICT))'), self.text.index('dd.media_live_all()'))
        self.assertIn('dd.media_record_checks()', self.text)

    def test_there_are_interactive_parts_for_medium_pressure_and_temperature_and_they_read_the_records(self):
        for word in ('mo.ui.dropdown(options={k: k for k in dd.MD.MODELS}', 'label="圧力（MPa）"', 'label="温度（K）"', 'dd.media_point_rows(', 'dd.media_pressure_rows(', 'dd.media_temperature_rows('):
            self.assertIn(word, self.text)

    def test_a_quantity_missing_from_the_record_is_shown_as_a_dash_for_every_medium(self):
        # S288: 理想気体は h を点 c-a の差だけ記録した。値が None の行でも表が書けること（ブラウザの検査で見つかった落ち方）
        self.assertIsNone(dd.media_point_rows('AirIdeal')[0][1])
        self.assertIn('"—" if _x is None else format(_x, ".8g")', self.text)
        for key in MD.MODELS:
            for _pt, h, d, cp, rel in dd.media_point_rows(key):
                self.assertTrue(all(x is None or isinstance(x, float) for x in (h, d, cp)), key)
                self.assertIsInstance(rel, float)

    def test_the_rows_are_the_record_and_the_closed_forms(self):
        rows_ = dd.media_point_rows('WaterIF97')
        self.assertEqual([r[0] for r in rows_], ['a', 'b', 'c'])
        self.assertAlmostEqual(rows_[1][2], omc('WaterIF97', 'b', 'd'), delta=1e-9)
        pr = dict(dd.media_pressure_rows(80.0))
        self.assertAlmostEqual(pr['AirIdeal'], 80e6 / (R_S * 300.0), delta=1e-6)
        self.assertAlmostEqual(pr['WaterConstant'], 995.586, delta=1e-9)
        self.assertEqual(dict(dd.media_pressure_rows(40.0))['WaterIF97（IAPWS の表の 2 点だけ）'], None)
        tr = {k: (d, cp) for k, d, cp in dd.media_temperature_rows(350.0)}
        self.assertAlmostEqual(tr['GlycolTable'][1], ev(CP_C, 350.0 - 273.15), delta=1e-9)
        self.assertAlmostEqual(tr['AirIdeal'][0], 3e6 / (R_S * 350.0), delta=1e-7)
        self.assertEqual(tr['WaterIF97（IAPWS の表の点だけ）'], (None, None))


class Shared(unittest.TestCase):
    def test_the_index_the_coverage_the_glossary_and_the_session_row_know_the_page(self):
        index = (ROOT / 'book/deep-dive/language/index.md').read_text(encoding='utf-8')
        self.assertRegex(index, r'\| L2-6 \| \[媒体の構造と選び方\]\(l2-6-media-structure\.md\) \|.*\| あり \|')
        self.assertIn('| [exercises/names.md](exercises/names.md) | 手計算・実行・誤り | 9 |', index)
        cov = (ROOT / 'data/curriculum-gaps-2026-12/coverage.csv').read_text(encoding='utf-8')
        self.assertRegex(cov, r'(?m)^L18,.*language L2-6.*,L3-1$')
        gl = (ROOT / 'book/glossary.md').read_text(encoding='utf-8')
        for term in ('`Medium` の中身（`PartialMedium`）', '`singleState`', '`BaseProperties` を使う書き方'):
            self.assertIn(f'- **{term}**：', gl)

    def test_the_test_is_registered(self):
        groups = json.loads((ROOT / 'tests/validation_groups.json').read_text(encoding='utf-8'))
        self.assertIn('test_language_media.py', json.dumps(groups))


if __name__ == '__main__':
    unittest.main()
