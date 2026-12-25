"""熱流体・設備の物理の掘り下げ資料（hvac）の L3-10（地中熱・太陽熱）と L3-11（放熱器・太陽光発電・蓄電池）の実験の性質と、ページの数字の一致（S237）。標準ライブラリだけ、通信しない。

実験は src/Python/hvac/renewables.py、図と表は src/Python/figures/fig_hvac_renewables.py。omc は呼ばない:
omc の結果は data/hvac-renewables-omc/ の CSV（src/Modelica/hvac-experiments/renewables/refresh_hvac_renewables.py が手元の omc 1.28.0-dev.beta.2、
Buildings 12.1.2、Modelica 4.1.0 で書いた。omc 1.27.2 と Buildings v12.1.0 では未実行）を読み、Python の計算と突き合わせる。
確かめる問い（book/deep-dive/hvac/exercises/renewables.md）の解答の数字も、ここで計算し直して照合する。
`python3 tests/test_hvac_renewables.py --dump` は、各問いの値を表示する。
"""
import atexit
import csv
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
sys.path.insert(0, str(ROOT / 'tests'))

import fig_hvac_renewables as fig  # noqa: E402
import renewables as RN  # noqa: E402
import test_deep_dive_shape as shape  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
OMC = ROOT / 'data/hvac-renewables-omc'
PAGES = ('l3-10-ground-solar-thermal.md', 'l3-11-terminals-pv-battery.md')
DAY = 86400.0


def read(path):
    return Path(path).read_text(encoding='utf-8')


def omc(name):
    with (OMC / f'{name}.csv').open(newline='') as f:
        return list(csv.DictReader(f))


def column(name, col):
    return [(float(r['time_s']), float(r[col])) for r in omc(name)]


def at(rows, t):
    return next(y for tt, y in rows if abs(tt - t) < 1e-6)


class Basics(unittest.TestCase):
    def test_the_exponential_integral(self):
        self.assertAlmostEqual(RN.e1(1.0), 0.219383934395519, places=12)
        self.assertAlmostEqual(RN.e1(0.1), 1.822923958419390, places=11)
        self.assertAlmostEqual(RN.e1(5.0), 0.001148295591275, places=13)
        small = 1e-6
        self.assertAlmostEqual(RN.e1(small), -RN.EULER_GAMMA - math.log(small), places=5)

    def test_the_line_source_grows_with_the_logarithm_of_time(self):
        a, b = RN.rise_constant(1e8, 30.0), RN.rise_constant(1e9, 30.0)
        self.assertAlmostEqual(b - a, 30.0 / (4.0 * math.pi * 2.5) * math.log(10.0), places=3)
        self.assertAlmostEqual(RN.g_ils(1e8), 0.5 * RN.e1(RN.R_BOR ** 2 / (4.0 * RN.alpha() * 1e8)), places=12)
        self.assertAlmostEqual(RN.t_b() / RN.YEAR, 30.44, places=1)

    def test_two_boreholes_add_the_neighbour(self):
        one, two = RN.rise_constant(3600 * DAY, 30.0), RN.rise_constant(3600 * DAY, 30.0, spacing=6.0, n_bor=2)
        self.assertGreater(two, one + 2.0)
        self.assertGreater(RN.rise_constant(3600 * DAY, 30.0, spacing=3.0, n_bor=2), two)

    def test_the_incidence_angle_modifier_passes_through_the_table(self):
        for ang, val in zip(range(0, 90, 10), (1.0, 0.9967, 0.9862, 0.9671, 0.9360, 0.8868, 0.8065, 0.6686, 0.4906)):
            self.assertAlmostEqual(RN.iam_library(float(ang)), val, places=9)
        self.assertGreaterEqual(RN.iam_library(89.0), 0.0)
        self.assertLess(RN.iam_library(89.0), 0.2)

    def test_the_collector_loses_more_when_it_is_hotter(self):
        gain = RN.col_absorbed(666.6, 122.4, 17.8) * RN.COL['A']
        self.assertAlmostEqual(gain, 2093.05, delta=0.5)
        eta = [RN.col_use(gain / RN.COL['A'], t, 293.15, 0.1) for t in (293.15, 313.15, 333.15, 353.15)]
        self.assertTrue(all(a > b for a, b in zip(eta, eta[1:])))
        self.assertGreater(RN.col_stagnation(622.4, 293.15) - 273.15, 130.0)

    def test_the_radiator_is_calibrated_at_nominal_and_is_not_proportional_to_flow(self):
        m0 = 1000.0 / (RN.CP_W * 10.0)
        ua = RN.rad_ua_ele()
        t_out, q = RN.rad_chain(348.15, m0, ua)
        self.assertAlmostEqual(q, 1000.0, places=6)
        self.assertAlmostEqual(t_out, 338.15, places=6)
        half = RN.rad_chain(348.15, 0.5 * m0, ua)[1]
        self.assertGreater(half, 800.0)
        self.assertLess(half, 900.0)
        ua20 = RN.rad_ua_ele(n_ele=20)
        q20 = RN.rad_chain(348.15, 0.5 * m0, ua20, n_ele=20)[1]
        self.assertGreater(q20, half)
        total = ua * 5
        self.assertGreater(RN.rad_continuous(348.15, 0.5 * m0, total)[1], half - 40.0)

    def test_lower_supply_needs_a_bigger_radiator(self):
        m0 = 1000.0 / (RN.CP_W * 10.0)
        ua = RN.rad_ua_ele()
        sizes = [RN.rad_size_for(1000.0, t, m0, ua) for t in (328.15, 318.15, 308.15)]
        self.assertTrue(sizes[0] > 1.0 and sizes[0] < sizes[1] < sizes[2])

    def test_the_battery_round_trip_is_the_product_of_the_efficiencies(self):
        e_in, e_out, t_dis, soc = RN.round_trip(2000.0, 10800.0)
        self.assertAlmostEqual(e_out / e_in, 0.81, places=9)
        self.assertAlmostEqual(soc, 0.64, places=9)
        self.assertAlmostEqual(t_dis, 8748.0, places=6)

    def test_the_control_keeps_the_state_of_charge_in_range_and_the_energy_balances(self):
        g_list, load, pv = RN.day_profile()
        pb, socs = RN.control(pv, load)
        self.assertGreaterEqual(min(socs), -1e-9)
        self.assertLessEqual(max(socs), 1.0 + 1e-9)
        self.assertLessEqual(max(abs(p) for p in pb), RN.BAT['Pmax'] + 1e-9)
        bal = RN.energy_balance(g_list, load, pv, pb)
        self.assertAlmostEqual(bal['pv'] + bal['import'] + bal['discharge'], bal['load'] + bal['export'] + bal['charge'], places=9)
        no_bat = RN.energy_balance(g_list, load, pv, RN.control(pv, load, use_battery=False)[0])
        self.assertGreater(bal['self_use_share'], no_bat['self_use_share'])
        self.assertGreater(bal['self_sufficiency'], no_bat['self_sufficiency'])

    def test_the_best_tilt_depends_on_the_season(self):
        best = {}
        for lab, (mo, dy) in (('w', (12, 21)), ('s', (6, 21))):
            best[lab] = max((RN.day_energy(mo, dy, t, 0.0), t) for t in range(0, 91, 5))[1]
        self.assertGreaterEqual(best['w'], 55)
        self.assertLessEqual(best['s'], 10)
        self.assertAlmostEqual(RN.day_energy(12, 21, 30.0, 90.0), RN.day_energy(12, 21, 30.0, -90.0), delta=1e-3)


class OmcRecords(unittest.TestCase):
    """Python が同じ式を写したものと omc の記録の一致（実装の照合）と、記録の性質。"""

    def test_the_collector_matches_in_all_cases(self):
        rows = omc('collector')
        self.assertEqual(len(rows), 17)
        for r in rows:
            gain = RN.col_absorbed(float(r['HDirTil_W_m2']), float(r['HDifTil_W_m2']), float(r['inc_deg']))
            area = RN.COL['A']
            self.assertAlmostEqual(gain * area, float(r['QGain_W']), delta=1e-5, msg=r['case'])
            t_out = RN.col_outlet(gain, float(r['TIn_K']), 293.15, float(r['m_flow_kg_s']), int(r['nSeg'])) - 273.15
            self.assertAlmostEqual(t_out, float(r['TOut_C']), delta=1e-6, msg=r['case'])

    def test_the_sky_only_diffuse_input_would_not_match(self):
        r = next(r for r in omc('collector') if r['case'] == 'tin_313')
        sky_only = RN.col_absorbed(float(r['HDirTil_W_m2']), float(r['HSkyDifTil_W_m2']), float(r['inc_deg'])) * RN.COL['A']
        self.assertGreater(float(r['QGain_W']) - sky_only, 3.0)
        self.assertLess(float(r['QGain_W']) - sky_only, 4.5)
        self.assertLess(float(r['HSkyDifTil_W_m2']), float(r['HDifTil_W_m2']))

    def test_the_stagnation_temperature_hits_the_cap_of_the_medium(self):
        stag = {}
        for r in omc('stagnation'):
            stag.setdefault(r['case'], []).append(r)
        last300, last900 = stag['stag_300'][-1], stag['stag_900'][-1]
        gain = float(last300['QGain_W']) / RN.COL['A']
        self.assertAlmostEqual(RN.col_stagnation(gain, 293.15) - 273.15, float(last300['TLastVolume_C']), delta=0.1)
        self.assertLess(float(last300['TOutSensor_C']), float(last300['TLastVolume_C']) - 30.0)
        self.assertGreater(float(last900['TLastVolume_C']), 128.5)
        self.assertLess(float(last900['TLastVolume_C']), 129.0)
        gain0 = float(stag['stag_900'][0]['QGain_W']) / RN.COL['A']
        self.assertGreater(RN.col_stagnation(gain0, 293.15) - 273.15, 200.0)
        self.assertLess(float(last900['QGain_W']), 0.6 * float(stag['stag_900'][0]['QGain_W']))

    def test_the_radiator_matches_in_all_cases(self):
        m0 = 1000.0 / (RN.CP_W * 10.0)
        ua = {5: RN.rad_ua_ele(n_ele=5), 20: RN.rad_ua_ele(n_ele=20)}
        rows = omc('radiator')
        self.assertEqual(len(rows), 14)
        for r in rows:
            n = int(r['nEle'])
            t_out, q = RN.rad_chain(float(r['TIn_K']), float(r['flow_over_nominal']) * m0, ua[n], n_ele=n)
            self.assertAlmostEqual(q, float(r['QRoom_W']), delta=1e-6, msg=r['case'])
            self.assertAlmostEqual(t_out - 273.15, float(r['TOut_C']), delta=1e-6, msg=r['case'])
            self.assertAlmostEqual(float(r['QCon_W']) / float(r['QRoom_W']), 0.65, places=6, msg=r['case'])

    def test_ground_response_against_the_infinite_line_source(self):
        short, long_ = column('g1_short', 'dT_wall_K'), column('g1_k25', 'dT_wall_K')
        for t, d in short:
            ils = RN.rise_constant(t, 30.0)
            if 2.0 * DAY <= t <= 30.0 * DAY:
                self.assertAlmostEqual(d / ils, 1.0, delta=0.01, msg=str(t))
        self.assertGreater(at(short, 3600.0) / RN.rise_constant(3600.0, 30.0), 1.5)
        self.assertGreater(at(short, 300.0), 100.0 * RN.rise_constant(300.0, 30.0))
        self.assertAlmostEqual(at(short, 432000.0) / RN.rise_constant(432000.0, 30.0), 1.0, delta=0.002)
        for d_, lo, hi in ((360, -0.025, -0.015), (1080, -0.04, -0.025), (3600, -0.065, -0.05)):
            ratio = at(long_, d_ * DAY) / RN.rise_constant(d_ * DAY, 30.0) - 1.0
            self.assertTrue(lo < ratio < hi, (d_, ratio))
        first = [t for t, d in short if t > 0 and abs(d / RN.rise_constant(t, 30.0) - 1.0) <= 0.01]
        last = [t for t, d in long_ if t > 0 and abs(d / RN.rise_constant(t, 30.0) - 1.0) <= 0.01]
        self.assertAlmostEqual(min(first) / DAY, 2.0, delta=0.5)
        self.assertAlmostEqual(max(last) / DAY, 70.0, delta=10.0)

    def test_doubling_the_conductivity_and_two_boreholes(self):
        t10 = 3600 * DAY
        one, k5 = at(column('g1_k25', 'dT_wall_K'), t10), at(column('g1_k50', 'dT_wall_K'), t10)
        self.assertAlmostEqual(k5 / one, 0.518, places=3)
        self.assertAlmostEqual(RN.rise_constant(t10, 30.0, k=5.0) / RN.rise_constant(t10, 30.0), 0.529, places=3)
        self.assertLess(k5 / RN.rise_constant(t10, 30.0, k=5.0) - 1.0, -0.07)
        for tag, sp, extra in (('b6', 6.0, 2.46), ('b3', 3.0, 3.68)):
            two = at(column(f'g2_{tag}', 'dT_wall_K'), t10)
            self.assertAlmostEqual(two - one, extra, places=2)
            self.assertLess(two, RN.rise_constant(t10, 30.0, spacing=sp, n_bor=2))

    def test_the_yearly_load_agrees_with_the_superposition(self):
        rows = column('g1_year', 'dT_wall_K')
        for t, d in rows[::36]:
            if t > 0:
                ils = RN.rise_series(t, lambda tau: (500.0 + 3000.0 * math.sin(2 * math.pi * tau / RN.YEAR)) / 100.0, step=5 * DAY)
                self.assertLess(abs(d - ils), 0.25)
        mean10 = [d for t, d in rows if 9 * 365 * DAY < t <= 10 * 365 * DAY]
        self.assertAlmostEqual(sum(mean10) / len(mean10), 1.78, places=2)

    def test_the_override_of_evaluated_parameters_changed_nothing(self):
        self.assertEqual(omc('g1_override'), omc('g1_k25'))
        self.assertNotEqual(omc('g1_k50'), omc('g1_k25'))
        prov = json.loads(read(OMC / 'provenance.json'))
        self.assertTrue(any('It is not possible to override the following quantity: tLoaAgg' in k for k in prov['messages']))

    def test_the_g_function_tables(self):
        for tag in ('g1_k25', 'g1_k50', 'g2_b6', 'g2_b3'):
            rows = [(float(r['time_s']), float(r['g'])) for r in omc(f'gfun_{tag}')]
            self.assertEqual(len(rows), 76)
            self.assertTrue(all(b[1] >= a[1] for a, b in zip(rows, rows[1:])), tag)
        rows = [(float(r['time_s']), float(r['g'])) for r in omc('gfun_g1_k25')]
        self.assertAlmostEqual(rows[-1][0] / RN.YEAR, 4518.0, delta=2.0)

    def test_the_borehole_loop(self):
        rows = {float(r['time_s']): r for r in omc('borehole')}
        self.assertAlmostEqual(-float(rows[3600.0]['QWall_W']), 2056.0, delta=1.0)
        self.assertAlmostEqual(-float(rows[72000.0]['QWall_W']) / 3000.0, 0.988, places=3)
        self.assertAlmostEqual(-float(rows[720 * 3600.0]['QWall_W']), 3000.0, delta=2.0)
        last = rows[720 * 3600.0]
        self.assertAlmostEqual(float(last['TWall_C']) - 10.0, at(column('g1_short', 'dT_wall_K'), 2592000.0), delta=0.05)
        rb = (0.5 * (float(last['TIn_C']) + float(last['TOut_C'])) - float(last['TWall_C'])) / 30.0
        self.assertAlmostEqual(rb, 0.090, places=3)

    def test_the_battery_cases(self):
        bi = column('bat_in', 'SOC')
        self.assertAlmostEqual(at(bi, 10800.0), 0.64, places=3)
        back = next(t1 for (t0, s0), (t1, s1) in zip(bi, bi[1:]) if t0 >= 14400.0 and s0 > 0.1 >= s1)
        self.assertTrue(14400.0 + 8748.0 - 300.0 < back < 14400.0 + 8748.0 + 300.0)
        over, under = column('bat_over', 'SOC'), column('bat_under', 'SOC')
        self.assertAlmostEqual(max(s for _, s in over), 1.54, places=2)
        self.assertAlmostEqual(at(column('bat_over', 'PSen_W'), 28800.0), -2000.0, delta=1.0)
        self.assertAlmostEqual(min(s for _, s in under), -1.94, places=2)
        self.assertAlmostEqual(at(column('bat_under', 'PSen_W'), 43200.0), 2000.0, delta=1.0)
        self.assertAlmostEqual(column('bat_full_start', 'SOC')[0][1], 1.2, places=9)
        log = read(OMC / 'log_bat_over.txt')
        self.assertEqual(log.count('Warning: Battery is above maximum charge.'), 1)
        self.assertIn('time 18000.000000', log)
        self.assertIn('Variable violating min/max constraint', log)
        start = read(OMC / 'log_bat_full_start.txt')
        self.assertEqual(start.count('has value: 1.2'), 3)

    def test_the_pv_day_matches_the_python_day(self):
        g_list, load, pv = RN.day_profile()
        pb, socs = RN.control(pv, load)
        rows = omc('pv_day')
        self.assertEqual(len(rows), 97)
        self.assertLess(max(abs(float(r['PPv_W']) - p) for r, p in zip(rows, pv)), 1e-4)
        self.assertLess(max(abs(float(r['SOC']) - s) for r, s in zip(rows, socs)), 1e-8)
        ts = [float(r['time_s']) for r in rows]
        sen = [float(r['PSen_W']) for r in rows]

        def trapezoid(vals):
            return sum(0.5 * (vals[k] + vals[k + 1]) * (ts[k + 1] - ts[k]) for k in range(len(ts) - 1)) / 3.6e6
        imp, exp = trapezoid([max(0.0, -x) for x in sen]), trapezoid([max(0.0, x) for x in sen])
        s_imp, s_exp = RN.energy_sampled(load, pv, pb)
        self.assertAlmostEqual(imp, s_imp, delta=0.01)
        self.assertAlmostEqual(exp, s_exp, delta=0.01)
        bal = RN.energy_balance(g_list, load, pv, pb)
        self.assertAlmostEqual(trapezoid([float(r['PPv_W']) for r in rows]), bal['pv'], delta=0.02)
        self.assertAlmostEqual(max(float(r['SOC']) for r in rows), 0.59, places=2)
        empty = [float(r['time_s']) / 3600.0 for r in rows if float(r['SOC']) < 1e-6]
        self.assertEqual((empty[0], max(t for t in empty if t < 12.0), min(t for t in empty if t > 12.0)), (4.75, 8.25, 21.75))

    def test_the_provenance_states_the_versions_and_what_was_not_run(self):
        prov = json.loads(read(OMC / 'provenance.json'))
        self.assertTrue(prov['omc'].startswith('v1.28.0-dev.beta.2'))
        self.assertEqual(prov['buildings'], '12.1.2')
        self.assertTrue(prov['modelica'].startswith('4.1.0'))
        self.assertIn('1.27.2', prov['not_run_with'])
        self.assertIn('v12.1.0', prov['not_run_with'])
        self.assertIn('cvode', prov['solver'])
        self.assertNotIn('dassl', prov['solver'])
        self.assertGreaterEqual(len(prov['cases']), 50)

    def test_no_machine_or_user_name_in_the_records(self):
        for path in list(OMC.iterdir()) + list((ROOT / 'data/hvac-renewables').iterdir()):
            text = path.read_text(encoding='utf-8')
            for word in ('/home/', '/tmp/', '/mnt/'):
                self.assertNotIn(word, text, path.name)


class Pages(unittest.TestCase):
    def test_the_pages_follow_the_form_and_the_length(self):
        refs = shape.reference_urls()
        for name in PAGES:
            self.assertEqual(shape.check_page(DEEP / name, refs), [], name)
            n = shape.prose_chars(read(DEEP / name))
            self.assertTrue(2500 <= n <= 4000, (name, n))

    def test_the_pages_state_the_run_class_and_the_versions(self):
        for name in PAGES:
            text = read(DEEP / name)
            for word in ('1.28.0-dev.beta.2', 'Buildings 12.1.2', '4.1.0', '1.27.2', 'v12.1.0', '未実行', '実装の照合'):
                self.assertIn(word, text, f'{name}: {word}')
        l10, l11 = read(DEEP / PAGES[0]), read(DEEP / PAGES[1])
        self.assertIn('独立の検証', l10)
        self.assertIn('同梱のデータ', l10)
        self.assertIn('動かしていません', l11)
        self.assertIn('扱いません', l11)
        self.assertIn('温度の項はありません', l11)

    def test_the_pages_have_two_or_three_common_mistakes_and_figures(self):
        for name in PAGES:
            text = read(DEEP / name)
            mistakes = text.split('## よくある誤り')[1].split('\n## ')[0]
            self.assertTrue(2 <= len(re.findall(r'^- ', mistakes, re.M)) <= 5, name)
            self.assertEqual(len(re.findall(r'^!\[', text, re.M)), 2, name)


_BUILT = {}


def built():
    """One build of the figure module per test run: (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_renewables_test_')
        atexit.register(shutil.rmtree, folder, True)
        _BUILT['folder'], _BUILT['values'] = Path(folder), fig.build(folder)
    return _BUILT['folder'], _BUILT['values']


class Figures(unittest.TestCase):
    def test_build_matches_the_committed_data(self):
        a, values = built()
        names = sorted(p.name for p in a.iterdir())
        for name in names:
            self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-renewables' / name).read_bytes(), f'{name}: data/hvac-renewables が最新でない')
            if name.endswith('.svg'):
                self.assertLess(len((a / name).read_bytes()), 40000)
        self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-renewables').iterdir()), names)
        self.assertLess(float(values['col_tout_maxdiff']), 1e-7)
        self.assertLess(float(values['rad_maxdiff']), 1e-7)

    def test_every_claim_is_in_the_pages(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 150)


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/renewables.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L3-10-1')
def _():
    t = 360 * DAY
    a = 2.5 / (1800.0 * 1200.0)
    x = RN.R_BOR ** 2 / (4.0 * a * t)
    e1 = -RN.EULER_GAMMA - math.log(x)
    coef = 30.0 / (4.0 * math.pi * 2.5)
    ils = RN.rise_constant(t, 30.0)
    omc_val = at(column('g1_k25', 'dT_wall_K'), t)
    return [a, x, e1, coef, coef * e1, ils, 100.0 * (omc_val / ils - 1.0), -RN.EULER_GAMMA, 9.14]


@check('L3-10-2')
def _():
    t = 3600 * DAY
    x = RN.R_BOR ** 2 / (4.0 * RN.alpha() * t)
    e_a, e_b = RN.e1(x), RN.e1(x / 2.0)
    ratio = RN.rise_constant(t, 30.0, k=5.0) / RN.rise_constant(t, 30.0)
    k5 = at(column('g1_k50', 'dT_wall_K'), t)
    return [x, e_a, e_b, 0.5 * e_b / e_a, ratio, 100.0 * (k5 / RN.rise_constant(t, 30.0, k=5.0) - 1.0)]


@check('L3-10-3')
def _():
    stag = [r for r in omc('stagnation') if r['case'] == 'stag_900']
    gain = float(stag[0]['QGain_W'])
    per_m2 = gain / RN.COL['A']
    return [per_m2, RN.col_stagnation(per_m2, 293.15) - 273.15, float(stag[-1]["TLastVolume_C"]), float(stag[-1]["QGain_W"]), gain, 128.0, 129.0, 130.0]


@check('L3-11-1')
def _():
    m0 = 1000.0 / (RN.CP_W * 10.0)
    ua = RN.rad_ua_ele()
    q1 = RN.rad_chain(308.15, m0, ua)[1]
    q3 = RN.rad_chain(308.15, 3.0 * m0, ua)[1]
    return [RN.rad_size_for(1000.0, 308.15, m0, ua), q1, q3, 100.0 * (q3 / q1 - 1.0)]


@check('L3-11-2')
def _():
    e_in, e_out, t_dis, soc = RN.round_trip(2000.0, 10800.0)
    return [soc, soc - 0.1, e_in / 3.6e6, 5.4, e_out / 3.6e6, t_dis / 3600.0, t_dis, e_out / e_in, 0.9 * 0.9]


@check('L3-11-3')
def _():
    return [at(column('bat_over', 'SOC'), 28800.0), at(column('bat_over', 'PSen_W'), 28800.0), 18000.0]


NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')


def tokens(text):
    """数字のトークン。ID・リンクの行き先・コードブロック・ファイル名の中の数字は除く。"""
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'`[^`]*\.(?:py|md|csv|txt)`', '', text)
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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）renewables'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 6)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in ('L3-10', 'L3-11'):
            n = sum(1 for p in self.problems if p.startswith(page + '-'))
            self.assertTrue(2 <= n <= 3, page)
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
            if '実行' in ks:
                self.assertRegex(body, r'[a-z_]+\.[a-z_0-9]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')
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
        self.assertGreater(verified, 20)

    def test_the_entry_lists_the_file_with_the_count(self):
        index = read(DEEP / 'index.md')
        row = re.search(r'\[exercises/renewables\.md\]\(exercises/renewables\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に renewables.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
