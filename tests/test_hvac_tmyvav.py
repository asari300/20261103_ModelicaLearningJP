"""熱流体・設備の物理の掘り下げ資料（hvac）の気象ファイルと空調機のページ L3-6・L3-7 の実験の性質と、ページの数字の一致（S235）。標準ライブラリだけ、通信しない。

実験は src/Python/hvac/tmyvav.py、図と表は src/Python/figures/fig_hvac_tmyvav.py。omc は呼ばない:
omc の結果は data/hvac-tmyvav-omc/ の CSV と messages.txt（src/Modelica/hvac-experiments/tmyvav/refresh_hvac_tmyvav.py が手元の omc 1.28.0-dev.beta.2 で書いた）を読み、
Python の計算と突き合わせる（Buildings の式を写したものの照合で、独立の検証ではない）。確かめる問い（book/deep-dive/hvac/exercises/tmyvav.md）の解答の数字も、ここで計算し直して照合する。
第三者の気象ファイル（Buildings 同梱）はリポジトリに無い。合成の年は tmyvav.py が作り、記録の SHA-256 と照合する。
`python3 tests/test_hvac_tmyvav.py --dump` は、各問いの値を表示する。
"""
import atexit
import csv
import hashlib
import importlib.util
import json
import math
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))

import fig_hvac_tmyvav as fig  # noqa: E402
import nominal as nm  # noqa: E402
import tmyvav as tv  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
OMC = ROOT / 'data/hvac-tmyvav-omc'
PAGES = ('l3-6-weather-reader.md', 'l3-7-ahu-vav-assembly.md')


def omc_rows(name):
    with (OMC / name).open(newline='') as f:
        return list(csv.DictReader(f))


def read(path):
    return Path(path).read_text(encoding='utf-8')


def value(rows, key, field='value', name='key'):
    return float(next(r[field] for r in rows if r[name] == key))


_YEAR = {}


def year():
    if not _YEAR:
        _YEAR['rows'] = tv.synthetic_rows()
        _YEAR['table'] = tv.table_rows(_YEAR['rows'])
    return _YEAR['rows'], _YEAR['table']


class SyntheticYear(unittest.TestCase):
    def test_the_table_has_the_buildings_shape(self):
        _, table = year()
        self.assertEqual(len(table), 8760)
        self.assertTrue(all(len(r) == tv.NCOL for r in table))
        self.assertEqual([table[0][0], table[1][0], table[2][0]], [0.0, 3600.0, 7200.0])
        self.assertEqual(table[0][1:], table[1][1:])                              # the row at 0 s repeats the row of 1:00
        self.assertEqual(table[-1][0], 8759 * 3600.0)

    def test_the_file_is_labelled_synthetic_and_small(self):
        _, table = year()
        text = tv.mos_text(table)
        self.assertLess(len(text.encode()), 1_000_000)
        self.assertIn('SYNTHETIC', text)
        self.assertIn('double tab1(8760,30)', text)
        self.assertEqual(len(tv.parse_mos(text)), 8760)
        record = {r['quantity']: r['value'] for r in omc_rows('syn_file.csv')}
        self.assertEqual(record['rows'], '8760')
        self.assertEqual(int(record['bytes']), len(text.encode()))
        self.assertEqual(record['sha256'], hashlib.sha256(text.encode()).hexdigest())

    def test_reading_shifts_the_irradiance_only(self):
        _, table = year()
        t = 171 * 86400 + 9 * 3600
        self.assertAlmostEqual(tv.read_at(table, 9, t, 1800.0), 0.5 * (table[171 * 24 + 9][8] + table[171 * 24 + 10][8]), places=9)
        self.assertEqual(tv.read_at(table, 2, t, 0.0), table[171 * 24 + 9][1])
        truth = tv.Truth()
        self.assertLess(abs(tv.read_at(table, 9, t, 1800.0) - truth.ghi(float(t))), 5.0)
        self.assertGreater(abs(tv.read_at(table, 9, t, 0.0) - truth.ghi(float(t))), 30.0)
        t = 171 * 86400 + 12 * 3600                                                # near the peak the shifted reading is the worse one
        self.assertLess(abs(tv.read_at(table, 9, t, 0.0) - truth.ghi(float(t))), abs(tv.read_at(table, 9, t, 1800.0) - truth.ghi(float(t))))

    def test_the_sun_formulas_are_the_buildings_ones(self):
        self.assertAlmostEqual(tv.bld_declination(0.0), math.asin(-math.sin(math.radians(23.45)) * math.cos(10 * 2 * math.pi / 365.25)), places=14)
        self.assertAlmostEqual(math.degrees(tv.bld_declination(171 * 86400.0)), 23.4, delta=0.1)       # around the June solstice
        self.assertAlmostEqual(math.degrees(tv.bld_declination(354 * 86400.0)), -23.4, delta=0.1)
        self.assertLess(abs(tv.bld_equation_of_time(45 * 86400.0)), 15 * 60)
        noon = [tv.bld_altitude(171 * 86400 + h * 600.0) for h in range(0, 144)]
        self.assertAlmostEqual(math.degrees(max(noon)), 90 - 35.68 + 23.4, delta=0.5)
        self.assertGreater(math.degrees(max(tv.bld_altitude(t * 600.0) for t in range(0, 52560))), 77)

    def test_the_sky_temperature_option_is_the_black_body_formula(self):
        self.assertAlmostEqual(tv.sky_from_ir(300.0), (300.0 / 5.670374419e-8) ** 0.25, places=9)
        clear, cloudy = tv.bld_sky_temperature(280.0, 270.0, 0.0), tv.bld_sky_temperature(280.0, 270.0, 1.0)
        self.assertLess(clear, cloudy)
        self.assertLess(cloudy, 280.0 + 1e-9)


class Vav(unittest.TestCase):
    def test_the_fan_curve_comes_from_the_nominal_pair(self):
        xs, ys = tv.fan_curve_points(0.6, 230.0)
        self.assertEqual([round(x, 6) for x in xs], [0.0, 0.5, 1.0])
        self.assertEqual([round(y, 6) for y in ys], [257.6, 230.0, 0.0])
        self.assertAlmostEqual(tv.fan_dp(0.5, 0.6, 230.0), 230.0, places=9)
        for speed in (0.5, 0.8):
            self.assertAlmostEqual(tv.fan_dp(0.5 * speed, 0.6, 230.0, speed), 230.0 * speed ** 2, places=7)        # the affinity law at the nominal point

    def test_the_damper_coefficient_is_nominal_over_root_dp(self):
        self.assertAlmostEqual(tv.damper_k(1.0, 0.3, 40.0), 0.3 / math.sqrt(40.0), places=12)
        self.assertAlmostEqual(tv.damper_k(1.0, 0.6, 40.0), 2 * tv.damper_k(1.0, 0.3, 40.0), places=12)
        ks = [tv.damper_k(y / 10.0, 0.3, 40.0) for y in range(1, 11)]
        self.assertEqual(ks, sorted(ks))                                              # the opening raises k monotonically

    def test_the_operating_point_at_the_nominal_values(self):
        s = tv.Vav().solve_fixed_speed(1.0, 1.0)
        self.assertAlmostEqual(s['m_fan'], 0.6, places=6)
        self.assertAlmostEqual(s['dp_fan'], 230.0, places=3)
        self.assertAlmostEqual(s['p_node'], 100.0, places=3)

    def test_closing_a_damper_raises_the_other_branch_at_a_fixed_speed(self):
        v = tv.Vav()
        a, b = v.solve_fixed_speed(1.0, 1.0), v.solve_fixed_speed(1.0, 0.1)
        self.assertGreater(b['m1'], a['m1'])
        self.assertLess(b['m_fan'], a['m_fan'])
        self.assertGreater(b['p_node'], a['p_node'])
        self.assertAlmostEqual(b['m1'] + b['m2'], b['m_fan'], places=12)
        self.assertAlmostEqual(100 * (b['m1'] / a['m1'] - 1), 36.5, delta=0.1)
        for speed in (0.6, 0.8):                                                      # the relative rise does not depend on the speed
            r = v.solve_fixed_speed(1.0, 0.1, speed)['m1'] / v.solve_fixed_speed(1.0, 1.0, speed)['m1']
            self.assertAlmostEqual(r, b['m1'] / a['m1'], delta=2e-3)

    def test_holding_the_pressure_keeps_the_open_branch_and_lowers_the_speed(self):
        v = tv.Vav()
        s = v.solve_held_pressure(1.0, 0.1, 100.0)
        self.assertAlmostEqual(s['m1'], 0.3, places=6)
        self.assertLess(s['speed'], 0.75)
        self.assertGreater(v.solve_held_pressure(1.0, 0.1, 300.0)['speed'], 1.0)              # out of reach of the fan (speed signal limit 1)
        self.assertAlmostEqual(v.solve_held_pressure(1.0, 1.0, 100.0)['speed'], 1.0, places=6)

    def test_the_main_duct_changes_the_rise(self):
        rises = []
        for dpm in (20.0, 80.0, 400.0):
            v = tv.Vav()
            v.dp_main = dpm
            rises.append(v.solve_fixed_speed(1.0, 0.1)['m1'] / v.solve_fixed_speed(1.0, 1.0)['m1'])
        self.assertEqual(rises, sorted(rises))


class OmcRecord(unittest.TestCase):
    """手元の omc 1.28.0-dev.beta.2 の結果（記録）と、同じ条件の Python の計算の最大差。omc は呼ばない。"""

    def test_provenance_names_the_versions(self):
        prov = json.loads(read(OMC / 'provenance.json'))
        self.assertIn('1.28.0-dev.beta.2', prov['omc'])
        self.assertEqual((prov['msl'], prov['buildings'], prov['date']), ('4.1.0', '12.1.2', '2026-12-25'))
        self.assertIn('1.27.2', prov['not_run_with'])
        for name in PAGES:
            page = read(DEEP / name)
            for text in ('1.28.0-dev.beta.2', '1.27.2 では未実行', 'MSL 4.1.0', 'Buildings 12.1.2', '実装の照合'):
                self.assertIn(text, page, name)
        for name in ('l3-6-weather-reader.md', 'l3-7-ahu-vav-assembly.md'):
            self.assertNotIn('1.28.0 で確かめた', read(DEEP / name))

    def test_denver_summary_follows_the_table(self):
        rows = {r['quantity']: r for r in omc_rows('den_year.csv')}
        self.assertEqual(len(rows), 6)
        for key, rel in (('global horizontal irradiation of a year', 2e-4), ('direct normal irradiation of a year', 1e-3), ('diffuse horizontal irradiation of a year', 1e-3)):
            self.assertLess(abs(float(rows[key]['omc']) / float(rows[key]['file']) - 1.0), rel, key)
        self.assertAlmostEqual(float(rows['dry-bulb temperature mean']['omc']), float(rows['dry-bulb temperature mean']['file']), delta=2e-3)
        self.assertEqual(float(rows['dry-bulb temperature maximum (hourly grid)']['omc']), float(rows['dry-bulb temperature maximum (hourly grid)']['file']))
        self.assertEqual(float(rows['dry-bulb temperature minimum (hourly grid)']['omc']), float(rows['dry-bulb temperature minimum (hourly grid)']['file']))
        for r in rows.values():
            self.assertNotIn('/', r['omc'])
        self.assertFalse((OMC / 'den_series.csv').exists())                              # no time series of the third-party file

    def test_the_sky_options_and_the_python_copy(self):
        rows = {r['option']: r for r in omc_rows('den_sky.csv')}
        self.assertLess(float(rows['TemperaturesAndSkyCover']['python_copy_max_diff_K']), 1e-9)
        self.assertLess(float(rows['HorizontalRadiation']['python_ir_no_shift_max_diff_K']), 1e-7)
        self.assertGreater(float(rows['HorizontalRadiation']['python_ir_shift_1800_max_diff_K']), 1.0)
        self.assertLess(abs(float(rows['TemperaturesAndSkyCover']['mean_degC']) - float(rows['HorizontalRadiation']['mean_degC'])), 0.05)

    def test_the_year_repeats_and_a_short_file_stops(self):
        wrap = {r['quantity']: float(r['value']) for r in omc_rows('den_wrap.csv')}
        self.assertTrue(all(v < 1e-9 for v in wrap.values()))
        short = omc_rows('syn_short.csv')[0]
        self.assertEqual((short['rc'], short['last_time']), ('255', '262800'))
        self.assertIn('t=266400', short['first_message'])
        self.assertIn('Insufficient weather data provided for the desired simulation period', short['first_message'])
        self.assertIn('weaDatEndTim=262800', short['first_message'])
        _, table = year()
        part = tv.short_table(table, 3)
        self.assertEqual((len(part), part[-1][0]), (73, 259200.0))
        self.assertEqual(part[-1][0] + (part[-1][0] - part[0][0]) / (len(part) - 1), 262800.0)

    def test_the_sun_matches_the_python_copy_and_differs_from_the_reference(self):
        st = omc_rows('syn_stats.csv')
        self.assertLess(value(st, 'py_alt_py'), 1e-11)
        self.assertLess(value(st, 'py_dec_py'), 1e-14)
        self.assertLess(value(st, 'py_solTim_py'), 1e-6)
        self.assertLess(value(st, 'py_lin_T'), 1e-9)
        self.assertLess(value(st, 'py_lin_G'), 1e-9)
        self.assertEqual(value(st, 'py_reader_vs_max0'), 0.0)
        self.assertLess(value(st, 'py_T_vs_akiNo'), 1e-9)
        self.assertAlmostEqual(value(st, 'ref_alt_bld_max_deg'), 0.93, delta=0.01)
        self.assertLess(value(st, 'ref_alt_ref_dec_max_deg'), value(st, 'ref_alt_bld_max_deg'))
        self.assertAlmostEqual(value(st, 'ref_alt_ref_eot_max_deg'), value(st, 'ref_alt_bld_max_deg'), delta=0.01)   # the declination dominates
        self.assertLess(value(st, 'ref_alt_both_max_deg'), 1e-8)

    def test_reading_errors_against_the_underlying_model(self):
        st = omc_rows('syn_stats.csv')
        reader, aki, lin_sh, lin_no = (value(st, f'{k}_vs_truth_rms') for k in ('reader', 'akiNo', 'linSh', 'linNo'))
        self.assertLess(reader, lin_sh)
        self.assertLess(lin_sh, aki)
        self.assertAlmostEqual(aki / reader, 20.5, delta=0.1)
        self.assertAlmostEqual(lin_sh / reader, 2.83, delta=0.02)
        self.assertAlmostEqual(lin_no / aki, 1.0, delta=0.01)                             # without the shift the interpolation hardly matters
        self.assertEqual(int(value(st, 'akiSh_negative_points')), 221)
        self.assertLess(value(st, 'akiSh_minimum'), 0.0)
        self.assertEqual({r['n'] for r in st if r['key'].endswith('_vs_truth_rms')}, {'52555'})

    def test_the_samples_match_the_python_readings(self):
        _, table = year()
        rows = omc_rows('syn_samples.csv')
        self.assertEqual(len(rows), 3 * 144)
        worst = 0.0
        for r in rows:
            t = float(r['time'])
            if t <= table[-1][0]:
                worst = max(worst, abs(float(r['linSh_G']) - tv.read_at(table, 9, t, 1800.0)), abs(float(r['linNo_G']) - tv.read_at(table, 9, t, 0.0)))
            self.assertGreaterEqual(float(r['HGloHor']), 0.0)
            self.assertAlmostEqual(math.radians(float(r['solAlt_deg'])), tv.bld_altitude(t), delta=1e-6)
        self.assertLess(worst, 1e-6)

    def test_the_damper_matches_python(self):
        rows = omc_rows('damper.csv')
        self.assertEqual(len(rows), 21)
        worst = 0.0
        for r in rows:
            y = float(r['y'])
            k = tv.damper_k(y, 0.3, 40.0)
            self.assertAlmostEqual(float(r['kDam']), k, delta=1e-9)
            worst = max(worst, abs(nm.bld_flow_dp(100.0, k, 0.3 * tv.DELTA_M) - float(r['m_flow'])))
        self.assertLess(worst, 1e-8)
        self.assertAlmostEqual(float(rows[0]['m_flow']), 0.3 / math.sqrt(40.0) * 10.0, places=6)

    def test_the_fixed_speed_sweep_matches_python(self):
        rows = omc_rows('sweep.csv')
        self.assertEqual(len(rows), 21)
        v = tv.Vav()
        for r in rows:
            y2 = 1.0 - 0.9 * float(r['time'])
            s = v.solve_fixed_speed(1.0, y2)
            for a, b in (('m1', 'm1'), ('m2', 'm2'), ('mFan', 'm_fan')):
                self.assertAlmostEqual(float(r[a]), s[b], delta=2e-5)
            self.assertAlmostEqual(float(r['pNode']), s['p_node'], delta=0.02)
            self.assertAlmostEqual(-float(r['dpFan']), s['dp_fan'], delta=0.02)
            self.assertAlmostEqual(float(r['mFan']) / float(r['VFan']), 1.2, places=6)

    def test_the_held_pressure_run_matches_python(self):
        rows = omc_rows('pi.csv')
        last = rows[-1]
        s = tv.Vav().solve_held_pressure(1.0, 0.1, 100.0)
        self.assertAlmostEqual(float(last['m1']), s['m1'], delta=1e-6)
        self.assertAlmostEqual(float(last['m2']), s['m2'], delta=1e-6)
        self.assertAlmostEqual(float(last['ySpeed']), s['speed'], delta=1e-4)
        self.assertLess(max(abs(float(r['pNode']) - 100.0) for r in rows), 3.0)
        self.assertLess(float(last['PFan']), 0.5 * float(omc_rows('sweep.csv')[-1]['PFan']))

    def test_the_heat_balance(self):
        rows = omc_rows('heat.csv')
        self.assertEqual(len(rows), 3)
        gains = ((0.0, 0.0), (2000.0, 1000.0), (2000.0, 1000.0))
        for r, (q1, q2) in zip(rows, gains):
            cp = float(r['cpRoom'])
            self.assertAlmostEqual(float(r['T1']), 286.15 + q1 / (float(r['m1']) * cp), delta=1e-4)
            self.assertAlmostEqual(float(r['T2']), 286.15 + q2 / (float(r['m2']) * cp), delta=1e-4)
        r = rows[0]
        m, cp, p_fan = float(r['m1']) + float(r['m2']), float(r['cpSup']), float(r['PFan'])
        self.assertAlmostEqual(-float(r['QCoil']), m * cp * (303.15 + p_fan / (m * cp) - 286.15), delta=1e-3)
        self.assertAlmostEqual(-float(r['QCoil']) - m * cp * (303.15 - 286.15), p_fan, delta=0.01)       # the fan heat is the whole difference
        self.assertAlmostEqual(float(r['cpRoom']), 1014.54, places=2)

    def test_the_damper_nominal_flow_moves_the_operating_point(self):
        rows = omc_rows('fdam.csv')
        for r in rows:
            s = tv.Vav(f_dam=float(r['fDam'])).solve_fixed_speed(1.0, 1.0)
            self.assertAlmostEqual(float(r['mFan']), s['m_fan'], delta=1e-4)
            self.assertAlmostEqual(float(r['pNode']), s['p_node'], delta=0.01)
        self.assertEqual([float(r['fDam']) for r in rows], [0.5, 1.0, 2.0])
        flows = [float(r['mFan']) for r in rows]
        self.assertEqual(flows, sorted(flows))

    def test_the_closed_loop_needs_a_pressure_reference(self):
        rows = {r['case']: r for r in omc_rows('loops.csv')}
        self.assertEqual((rows['one pressure boundary']['built'], rows['no pressure boundary']['built']), ('1', '0'))
        self.assertAlmostEqual(float(rows['one pressure boundary']['m_flow']), 0.6, delta=1e-3)
        self.assertIn('structurally singular', rows['no pressure boundary']['message'])

    def test_vavreheat_was_only_checked(self):
        rows = {r['quantity']: r['value'] for r in omc_rows('vavreheat.csv')}
        self.assertEqual(rows['class'], 'Buildings.Examples.VAVReheat.ASHRAE2006')
        self.assertEqual(rows['result'], 'completed successfully')
        self.assertEqual((rows['warnings'], rows['equations (variables)'], rows['trivial equations']), ('40', '11290', '8060'))
        self.assertLess(int(rows['peak resident memory (MB)']), 6 * 1024)
        page = read(DEEP / 'l3-7-ahu-vav-assembly.md')
        self.assertIn('シミュレーションは未実行', page)

    def test_messages_and_files_are_clean(self):
        text = read(OMC / 'messages.txt')
        self.assertIn('initialization finished successfully', text)
        self.assertIn('Insufficient weather data provided for the desired simulation period', text)
        for path in list(OMC.iterdir()) + list(DEEP.glob('l3-[67]-*.md')):
            body = read(path)
            for word in ('/home/', '/tmp/', 'mermaid'):
                self.assertNotIn(word, body, f'{path.name}: {word}')
        self.assertLess(sum(p.stat().st_size for p in OMC.iterdir()), 200_000)
        self.assertFalse(any(p.suffix in ('.mos', '.log', '.epw') for p in OMC.iterdir()))


_BUILT = {}


def built():
    """One build of the figure module per test run: (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_tmyvav_test_')
        atexit.register(shutil.rmtree, folder, True)
        _BUILT['folder'], _BUILT['values'] = Path(folder), fig.build(folder)
    return _BUILT['folder'], _BUILT['values']


class Figures(unittest.TestCase):
    def test_build_matches_the_committed_data(self):
        a, values = built()
        names = sorted(p.name for p in a.iterdir())
        for name in names:
            self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-tmyvav' / name).read_bytes(), f'{name}: data/hvac-tmyvav が最新でない')
            if name.endswith('.svg'):
                self.assertLess(len((a / name).read_bytes()), 40000)
        self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-tmyvav').iterdir()), names)
        self.assertEqual(sum(n.endswith('.svg') for n in names), 4)
        self.assertLess(float(values['sw_diff_m']), 1e-4)
        self.assertLess(float(values['dam_maxdiff']), 1e-8)

    def test_every_claim_is_in_the_pages(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 80)


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/tmyvav.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L3-6-1')
def _():
    part = tv.short_table(year()[1], 3)
    end = part[-1][0] + (part[-1][0] - part[0][0]) / (len(part) - 1)
    first = float(re.search(r't=(\d+)', omc_rows('syn_short.csv')[0]['first_message']).group(1))
    return [end, end + 1800.0, first]


@check('L3-6-2')
def _():
    table = year()[1]
    truth = tv.Truth()
    out = []
    for h in (9, 12):
        t = 171 * 86400 + h * 3600
        shifted, plain, exact = tv.read_at(table, 9, t, 1800.0), tv.read_at(table, 9, t, 0.0), truth.ghi(float(t))
        out += [shifted, plain, exact, abs(shifted - exact), abs(plain - exact)]
    return out


@check('L3-6-3')
def _():
    st = omc_rows('syn_stats.csv')
    reader, aki, lin = (value(st, f'{k}_vs_truth_rms') for k in ('reader', 'akiNo', 'linSh'))
    return [reader, aki, lin, aki / reader, lin / reader]


@check('L3-7-1')
def _():
    xs, ys = tv.fan_curve_points(0.8, 300.0)
    return [xs[1], ys[0], xs[2], tv.damper_k(1.0, 0.5, 25.0)]


@check('L3-7-2')
def _():
    v = tv.Vav()
    v.dp_main = 400.0
    a, b = v.solve_fixed_speed(1.0, 1.0)['m1'], v.solve_fixed_speed(1.0, 0.1)['m1']
    return [a, b, 100.0 * (b / a - 1.0)]


@check('L3-7-3')
def _():
    r = omc_rows('heat.csv')[0]
    m = float(r['m1']) + float(r['m2'])
    plain = m * float(r['cpSup']) * (303.15 - 286.15)
    return [m, float(r['cpSup']), 303.15 - 286.15, plain, -float(r['QCoil']), -float(r['QCoil']) - plain, float(r['PFan'])]


NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')


def tokens(text):
    """数字のトークン。ID・リンクの行き先・コードブロック・ファイル名の中の数字は除く。"""
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'`[^`]*\.(?:py|md|csv)`', '', text)
    text = re.sub(r'\bL[123]-\d+(?:-\d+)?', '', text)
    return [t.replace('−', '-') for t in NUM.findall(text)]


def significant(token):
    body = token.lstrip('-')
    return '.' in body or 'e' in body or int(body) >= 10


def matches(token, value):
    body = token.lstrip('-')
    digits = re.split('e', body)[0].replace('.', '').lstrip('0')
    want = float(token)
    if not token.startswith('-'):
        value = abs(value)
    low = len(digits.rstrip('0')) or 1
    for sig in range(low, max(low, len(digits)) + 1):
        if float(f'{value:.{sig}g}') == want:
            return True
    return float(f'{value:.1g}') == want and len(digits) <= 1


def parse():
    text = read(EXERCISES)
    body, _, answers = text.partition('\n## 解答\n')
    problems = {m.group(1): (m.group(2), m.group(3)) for m in
                re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S)}
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S)}
    return text, problems, ans


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.answers = parse()

    def test_shape(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）tmyvav'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 6)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in ('L3-6', 'L3-7'):
            n = sum(1 for p in self.problems if p.startswith(page + '-'))
            self.assertTrue(2 <= n <= 3, page)
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
            if '実行' in ks:
                self.assertRegex(body, r'[a-z_]+\.[a-z_]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')
        self.assertEqual(set(CHECKS), set(self.problems))

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for pid, (kinds, body) in self.problems.items():
            given = {t.lstrip('-') for t in tokens(body)}
            got = [t for t in tokens(self.answers[pid]) if significant(t) and t.lstrip('-') not in given]
            values = CHECKS[pid]()
            for t in got:
                self.assertTrue(any(matches(t, v) for v in values), f'{pid}: 解答の数字 {t} に対応する計算が無い（CHECKS に足すか、問題文に書いて与える）')
            for v in values:
                self.assertTrue(any(matches(t, v) for t in tokens(self.answers[pid])), f'{pid}: 計算した値 {v!r} が解答に書かれていない')
            verified += len(set(got))
        self.assertGreater(verified, 12)

    def test_the_entry_lists_the_file_with_the_count(self):
        index = read(DEEP / 'index.md')
        row = re.search(r'\[exercises/tmyvav\.md\]\(exercises/tmyvav\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に tmyvav.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
