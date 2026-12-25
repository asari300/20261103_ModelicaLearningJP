"""熱流体・設備の物理の掘り下げ資料（hvac）のヒートポンプのページ L2-9・L2-10 の実験の性質と、ページの数字の一致（S225）。標準ライブラリだけ、通信しない。

実験は src/Python/hvac/heatpump.py、図と表は src/Python/figures/fig_hvac_heatpump.py。omc は呼ばない: R134a の値は data/hvac-refcycle-omc/ の CSV
（手元の omc 1.28.0-dev.beta.2 で Modelica.Media.R134a.R134a_ph を呼んで書かれた）を読み、Python は収支・補間・仮定した挙動の計算だけをする。
確かめる問い（book/deep-dive/hvac/exercises/heatpump.md）の解答の数字も、ここで計算し直して照合する。`python3 tests/test_hvac_heatpump.py --dump` は各問いの値を表示する。
気候は合成（正弦波）で、圧縮機・熱交換器の温度差・部分負荷・霜取りの損失は仮定。実機のデータではない。
"""
import atexit
import importlib.util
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

import fig_hvac_heatpump as fig  # noqa: E402
import heatpump as hp  # noqa: E402
import refcycle as rc  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
PAGES = [DEEP / 'l2-9-heat-pump-part-load.md', DEEP / 'l2-10-seasonal-performance.md']
c2k, T0 = hp.c2k, hp.T0
TW = c2k(35.0)


def read(path):
    return Path(path).read_text(encoding='utf-8')


class Record(unittest.TestCase):
    def test_the_module_imports_only_the_standard_library_and_the_two_hvac_modules(self):
        text = read(ROOT / 'src/Python/hvac/heatpump.py')
        self.assertEqual(re.findall(r'^(?:import|from) .*$', text, re.M),
                         ['import bisect', 'import math', 'import sys', 'from pathlib import Path', 'import psychro as P  # noqa: E402', 'import refcycle as R  # noqa: E402'])
        self.assertNotIn('import random', text)

    def test_the_pages_say_the_versions_and_that_the_climate_is_synthetic(self):
        for page in PAGES:
            text = read(page)
            self.assertIn('omc v1.28.0-dev.beta.2', text)
            self.assertIn('1.27.2 では未実行', text)
        self.assertIn('合成', read(PAGES[1]))
        self.assertIn('実在の地域とは対応しません', read(PAGES[1]))

    def test_the_data_folder_holds_no_absolute_path_of_a_machine(self):
        for p in (ROOT / 'data/hvac-heatpump').iterdir():
            self.assertNotIn('/home/', p.read_text(encoding='utf-8'), p.name)


class Interpolation(unittest.TestCase):
    def test_the_grid_nodes_and_the_cycle_agree_with_the_omc_rows(self):
        n = 0
        for r in rc.cases():
            if r['g'] != 4 or r['dTsh'] != 0.0 or r['dTsc'] != 0.0:
                continue
            c = hp.cycle(r['Te'], r['Tc'], r['eta'])
            b = rc.balance(r)
            self.assertAlmostEqual(c['cop_c'] / b['cop_c'], 1.0, places=6)
            self.assertAlmostEqual(c['cop_h'] / b['cop_h'], 1.0, places=6)
            n += 1
        self.assertEqual(n, 50)

    def test_the_interpolation_errors_are_small_and_the_range_is_enforced(self):
        err, sat = hp.ws_error(), hp.sat_interp_error()
        self.assertLess(err['te_slice'], 1e-5)
        self.assertLess(err['tc_slice'], 1e-5)
        self.assertLess(err['leave_line_out'], 2e-4)
        self.assertEqual((err['n_te'], err['n_tc'], sat['n']), (13, 8, 19))
        self.assertLess(sat['p'], 2e-3)
        self.assertLess(sat['d_v'], 2e-3)
        self.assertLess(sat['h_v'], 60.0)
        for te, tc in ((c2k(-21.0), c2k(40.0)), (c2k(11.0), c2k(40.0)), (c2k(0.0), c2k(34.0)), (c2k(0.0), c2k(71.0))):
            with self.assertRaises(ValueError):
                hp.cycle(te, tc)

    def test_the_saturation_interpolation_is_exact_at_the_table_rows(self):
        for r in rc.saturation()[10:40:5]:
            s = hp.sat(r['T'])
            self.assertAlmostEqual(s['p'] / r['p_sat'], 1.0, places=9)
            self.assertAlmostEqual(s['d_v'] / r['d_v'], 1.0, places=9)
            self.assertAlmostEqual(s['h_v'], r['h_v'], places=3)


class Outdoor(unittest.TestCase):
    def test_heating_cop_and_capacity_rise_and_cooling_cop_falls_with_the_outdoor_temperature(self):
        vsw = hp.sized_vsw()
        tois = [-15.0, -10.0, -5.0, 0.0, 5.0, 7.0, 10.0, 15.0]
        pts = [hp.heating_point(c2k(t), TW) for t in tois]
        caps = [hp.duty(p, vsw)['Q_h'] for p in pts]
        self.assertEqual(sorted(p['cop_h'] for p in pts), [p['cop_h'] for p in pts])
        self.assertEqual(sorted(caps), caps)
        self.assertAlmostEqual(caps[5], 6000.0, places=6)
        cool = [hp.cooling_point(c2k(t))['cop_c'] for t in (25.0, 30.0, 35.0, 40.0)]
        self.assertEqual(sorted(cool, reverse=True), cool)
        for p in pts:
            self.assertAlmostEqual(p['cop_h'], p['cop_c'] + 1.0, places=12)
            self.assertTrue(0.0 < p['lam'] < 1.0)

    def test_the_capacity_falls_faster_than_the_cop_and_the_density_is_the_main_factor(self):
        vsw = hp.sized_vsw()
        ref, low = hp.heating_point(c2k(7.0), TW), hp.heating_point(c2k(-15.0), TW)
        q_ratio = hp.duty(low, vsw)['Q_h'] / hp.duty(ref, vsw)['Q_h']
        no_lam = low['d1'] * low['q_c'] / (ref['d1'] * ref['q_c'])
        self.assertLess(q_ratio, low['cop_h'] / ref['cop_h'])
        self.assertAlmostEqual(q_ratio / no_lam, low['lam'] / ref['lam'], places=12)
        self.assertLess(no_lam, 0.5)
        self.assertGreater(no_lam, q_ratio)
        self.assertGreater(low['q_c'], ref['q_c'])

    def test_the_carnot_ratio_is_nearly_constant_along_one_condensing_temperature_and_not_over_the_grid(self):
        ratios = [hp.heating_point(c2k(t), TW) for t in (-15.0, 0.0, 15.0)]
        vals = [p['cop_h'] / p['carnot_h'] for p in ratios]
        self.assertLess(max(vals) - min(vals), 0.03)
        lo, hi, _, _ = hp.eta2_range()
        self.assertGreater(hi - lo, 0.10)

    def test_the_heating_cop_is_convex_in_the_outdoor_temperature_along_the_heating_curve(self):
        vals = [hp.heating_point(c2k(2.5 * k), c2k(min(60.0, max(30.0, 45.0 - 2.5 * k))))['cop_h'] for k in range(-6, 7)]
        self.assertGreater(min(vals[i - 1] - 2 * vals[i] + vals[i + 1] for i in range(1, len(vals) - 1)), 0.0)

    def test_volumetric_efficiency_is_one_without_a_pressure_ratio_and_falls_with_it(self):
        self.assertAlmostEqual(hp.lambda_v(1.0), 1.0, places=15)
        prs = [1.5, 2.0, 4.0, 8.0]
        lams = [hp.lambda_v(p) for p in prs]
        self.assertEqual(sorted(lams, reverse=True), lams)
        self.assertEqual(hp.lambda_v(5.0, clearance=0.0), 1.0)

    def test_a_larger_evaporator_temperature_difference_lowers_the_cop(self):
        for t in (-10.0, 0.0, 5.0):
            a, b = hp.heating_point(c2k(t), TW, hp.ETA, 5.0)['cop_h'], hp.heating_point(c2k(t), TW, hp.ETA, 10.0)['cop_h']
            self.assertLess(b, a)


class FixedCop(unittest.TestCase):
    def test_the_day_of_chapter_36_and_the_fixed_cop(self):
        temps = hp.capstone_day()
        self.assertEqual(len(temps), 96)
        self.assertAlmostEqual(min(temps) - T0, 1.0, places=9)
        self.assertAlmostEqual(max(temps) - T0, 9.0, places=9)
        self.assertAlmostEqual(sum(t - T0 for t in temps) / 96, 5.0, places=9)
        r = hp.fixed_vs_variable(temps, 6.0, TW, 3.0, 0.35)
        self.assertAlmostEqual(r['fixed'], 48.0, places=12)
        self.assertAlmostEqual(r['heat'], 144.0, places=12)
        self.assertAlmostEqual(r['variable'], sum(1.5 / hp.heating_point(t, TW, 0.35)['cop_h'] for t in temps), places=9)

    def test_a_fixed_cop_at_the_rating_point_is_short_at_low_outdoor_temperatures_and_exact_at_the_rating_point(self):
        rated = hp.heating_point(c2k(7.0), TW, 0.35)['cop_h']
        extra = [rated / hp.heating_point(c2k(t), TW, 0.35)['cop_h'] - 1 for t in (-15.0, -10.0, -5.0, 0.0, 7.0)]
        self.assertEqual(sorted(extra, reverse=True), extra)
        self.assertAlmostEqual(extra[-1], 0.0, places=12)
        self.assertGreater(extra[0], 0.47)


class PartLoad(unittest.TestCase):
    def test_the_start_up_loss_and_the_part_load_factor(self):
        self.assertAlmostEqual(hp.startup_loss(10.0, 1.0), 0.1, places=4)
        self.assertLess(hp.startup_loss(1000.0, 1.0), 2e-3)
        plfs = [hp.plf_onoff(x) for x in (0.1, 0.3, 0.5, 0.7, 0.9)]
        self.assertEqual(sorted(plfs), plfs)
        self.assertTrue(all(0.0 < v < 1.0 for v in plfs))
        self.assertAlmostEqual(hp.plf_linear(0.5, 0.25), 0.875, places=12)
        cd = hp.fit_cd((0.1, 0.3, 0.5, 0.7, 0.9))
        self.assertTrue(0.3 < cd < 0.4)
        self.assertGreater(hp.fit_cd((0.1, 0.3, 0.5, 0.7, 0.9), 20.0, 2.0), cd)
        self.assertGreater(hp.plf_linear(0.1, 0.25), hp.plf_onoff(0.1))     # the straight line is not the curve at a small load factor

    def test_the_inverter_at_full_speed_is_the_rating_point_and_the_temperature_differences_shrink(self):
        vsw = hp.sized_vsw()
        full = hp.inverter(1.0, c2k(7.0), TW, vsw)
        self.assertAlmostEqual(full['plr'], 1.0, places=9)
        self.assertAlmostEqual(full['Te'] - T0, 2.0, places=8)
        self.assertAlmostEqual(full['Tc'] - T0, 40.0, places=8)
        self.assertAlmostEqual(full['cop'], hp.heating_point(c2k(7.0), TW)['cop_h'], places=9)
        prev = None
        for r in (0.8, 0.6, 0.4, 0.2, 0.1):
            x = hp.inverter(r, c2k(7.0), TW, vsw)
            self.assertGreater(x['Te'], full['Te'])
            self.assertLess(x['Tc'], full['Tc'])
            if prev:
                self.assertGreater(x['cop'], prev['cop'])
                self.assertGreater(x['Te'], prev['Te'])
            prev = x

    def test_the_inverter_fixed_point_satisfies_its_own_equations(self):
        vsw = hp.sized_vsw()
        pt0 = hp.heating_point(c2k(7.0), TW)
        d0 = hp.duty(pt0, vsw)
        ua_e, ua_c = d0['Q_e'] / hp.DT_E, d0['Q_h'] / hp.DT_C
        for r in (0.3, 0.7):
            x = hp.inverter(r, c2k(7.0), TW, vsw)
            d = hp.duty(hp.cycle(x['Te'], x['Tc']), vsw, r)
            self.assertAlmostEqual(c2k(7.0) - d['Q_e'] / ua_e, x['Te'], places=8)
            self.assertAlmostEqual(TW + d['Q_h'] / ua_c, x['Tc'], places=8)

    def test_a_constant_auxiliary_power_turns_the_cop_down_at_a_small_load(self):
        vsw = hp.sized_vsw()
        full = hp.inverter(1.0, c2k(7.0), TW, vsw, aux=0.05)['cop']
        mid = hp.inverter(0.4, c2k(7.0), TW, vsw, aux=0.05)['cop']
        low = hp.inverter(0.1, c2k(7.0), TW, vsw, aux=0.05)['cop']
        self.assertGreater(mid, full)
        self.assertLess(low, full)
        a = hp.aux_breakeven(0.1)
        self.assertTrue(0.030 < a < 0.035)
        self.assertAlmostEqual(hp.inverter(0.1, c2k(7.0), TW, vsw, aux=a)['cop'], hp.inverter(1.0, c2k(7.0), TW, vsw, aux=a)['cop'], places=8)
        no_aux = [hp.inverter(r, c2k(7.0), TW, vsw)['cop'] for r in (1.0, 0.5, 0.3, 0.1)]
        self.assertEqual(no_aux, sorted(no_aux))      # r = 1, 0.5, 0.3, 0.1: the COP rises as the speed falls
        self.assertGreater(no_aux[-1], no_aux[0])


class Season(unittest.TestCase):
    def test_the_climates_are_deterministic_synthetic_and_inside_the_table(self):
        for name in hp.CLIMATES:
            a, b = hp.climate(name), hp.climate(name)
            self.assertEqual(a, b)
            self.assertEqual(len(a), 8760)
            ts = [t - T0 for t, _ in a]
            self.assertGreater(min(ts), -15.0)
            self.assertLess(max(ts), 40.0)
            self.assertTrue(all(0.30 <= rh <= 0.99 for _, rh in a))
        self.assertLess(sum(t for t, _ in hp.climate('cold-dry')), sum(t for t, _ in hp.climate('mild-humid')))

    def test_the_ideal_season_is_the_heat_weighted_harmonic_mean_and_the_three_numbers_are_ordered(self):
        for name in hp.CLIMATES:
            cl = hp.climate(name)
            s = hp.season(cl, q_cap_design=100.0)
            q = e = 0.0
            hours = 0
            for T, rh in cl:
                load = 0.3 * (c2k(15.0) - T)
                if load <= 0:
                    continue
                cop = hp.heating_point(T, c2k(min(60.0, max(30.0, 45.0 - (T - T0)))))['cop_h']
                q += load
                e += load / cop
                hours += 1
            self.assertEqual(s['hours'], hours)
            self.assertAlmostEqual(s['scop'], q / e, places=9)
            self.assertAlmostEqual(s['scop'], s['scop_hp'], places=9)
            self.assertEqual(s['q_bk'], 0.0)
            self.assertLess(s['scop'], s['cop_at_mean'])
            self.assertLess(s['cop_at_mean'], s['mean_cop'])
            self.assertLess(s['scop'], s['q_weighted_cop'])

    def test_the_ordering_scan_finds_no_counterexample(self):
        self.assertEqual(hp.ordering_scan(), (22, 22, 2))

    def test_the_balance_point_and_the_backup(self):
        bal = hp.balance_point()
        self.assertAlmostEqual(bal - T0, 0.7, delta=0.05)
        vsw = hp.sized_vsw()

        def margin(T):
            return hp.duty(hp.heating_point(T, c2k(min(60.0, max(30.0, 45.0 - (T - T0))))), vsw)['Q_h'] / 1000 - 0.3 * (c2k(15.0) - T)
        self.assertAlmostEqual(margin(bal), 0.0, places=6)
        self.assertLess(margin(bal - 3.0), 0.0)
        self.assertGreater(margin(bal + 3.0), 0.0)
        s = hp.season(hp.climate('cold-dry'))
        self.assertGreater(s['q_bk'], 0.2 * s['q'])
        self.assertLess(s['scop'], s['scop_hp'])
        self.assertGreater(hp.season(hp.climate('cold-dry'), q_cap_design=8.0)['scop'], s['scop'])

    def test_the_part_load_factor_and_the_defrost_loss_lower_the_season(self):
        for name in hp.CLIMATES:
            cl = hp.climate(name)
            base = hp.season(cl)['scop']
            cd = hp.season(cl, cd=0.25)['scop']
            self.assertLess(cd, base)
            prev = cd
            for d in (0.05, 0.10, 0.15):
                s = hp.season(cl, cd=0.25, defrost='const', d_const=d)['scop']
                self.assertLess(s, prev)
                prev = s
            self.assertEqual(hp.season(cl, cd=0.25, defrost='const', d_const=0.0)['scop'], cd)
            self.assertLess(hp.season(cl, cd=0.25, defrost='ep')['scop'], cd)

    def test_the_defrost_loss_is_larger_in_the_mild_humid_climate_than_in_the_cold_dry_one(self):
        drops = {}
        for name in hp.CLIMATES:
            cl = hp.climate(name)
            drops[name] = hp.season(cl, cd=0.25, defrost='const', d_const=0.05)['scop'] / hp.season(cl, cd=0.25)['scop'] - 1
        self.assertLess(drops['mild-humid'], drops['cold-dry'])
        # both drops are negative: the mild humid one is between 1.8 and 2.5 times the cold dry one
        self.assertLess(drops['mild-humid'], 1.8 * drops['cold-dry'])
        self.assertGreater(drops['mild-humid'], 2.5 * drops['cold-dry'])

    def test_frost_needs_a_cold_surface_and_humid_air_and_dry_air_never_frosts(self):
        for t in range(-10, 11, 5):
            self.assertFalse(hp.frost(c2k(float(t)), 0.40))
        for t in (-10.0, -5.0, 0.0):
            self.assertTrue(hp.frost(c2k(t), 0.80))
        self.assertFalse(hp.frost(c2k(5.0), 0.95))
        for t in (-10.0, -5.0, 0.0):
            flags = [hp.frost(c2k(t), rh) for rh in (0.40, 0.60, 0.80, 0.95)]
            self.assertEqual(flags, sorted(flags))
        self.assertEqual(hp.defrost_ep(c2k(5.0), 0.95)[0], 0.0)
        share, dx = hp.defrost_ep(c2k(-5.0), 0.80)
        self.assertTrue(0.0 < share < 1.0 and dx > 0.0)
        self.assertAlmostEqual(share, 1.0 / (1.0 + 0.01446 / dx), places=12)
        self.assertAlmostEqual(hp.coil_temp_energyplus(T0) - T0, -8.589, places=9)


_BUILT = {}


def built():
    """One build of the figure module per test run: (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_heatpump_test_')
        atexit.register(shutil.rmtree, folder, True)
        _BUILT['folder'], _BUILT['values'] = Path(folder), fig.build(folder)
    return _BUILT['folder'], _BUILT['values']


class Figures(unittest.TestCase):
    def test_build_is_deterministic_and_matches_the_committed_data(self):
        a, va = built()
        with tempfile.TemporaryDirectory() as b:
            vb = fig.build(b)
            self.assertEqual(va, vb)
            names = sorted(p.name for p in a.iterdir())
            self.assertEqual(names, sorted(p.name for p in Path(b).iterdir()))
            for name in names:
                self.assertEqual((a / name).read_bytes(), (Path(b) / name).read_bytes(), name)
                self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-heatpump' / name).read_bytes(), f'{name}: data/hvac-heatpump が最新でない')
                if name.endswith('.svg'):
                    self.assertLess(len((a / name).read_bytes()), 40000)
            self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-heatpump').iterdir()), names)

    def test_every_claim_is_in_the_pages(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 80)


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/heatpump.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L2-9-1')
def _():
    p_ref, p_low = 6.00 / 5.12, 2.28 / 3.14
    return [(1 - 3.14 / 5.12) * 100, (1 - 2.28 / 6.00) * 100, p_ref, p_low, p_low / p_ref, (1 - p_low / p_ref) * 100]


@check('L2-9-2')
def _():
    a = hp.heating_point(c2k(-10.0), c2k(35.0), 0.7, 5.0)['cop_h']
    b = hp.heating_point(c2k(-10.0), c2k(35.0), 0.7, 10.0)['cop_h']
    return [a, b, (b / a - 1) * 100]


@check('L2-9-3')
def _():
    vsw = hp.sized_vsw()
    f0, l0 = hp.inverter(1.0, c2k(7.0), TW, vsw), hp.inverter(0.1, c2k(7.0), TW, vsw)
    f5, l5 = hp.inverter(1.0, c2k(7.0), TW, vsw, aux=0.05), hp.inverter(0.1, c2k(7.0), TW, vsw, aux=0.05)
    return [l0['cop'] / f0['cop'], (l0['cop'] / f0['cop'] - 1) * 100, l5['cop'] / f5['cop'], (l5['cop'] / f5['cop'] - 1) * 100, hp.aux_breakeven(0.1) * 100]


@check('L2-10-1')
def _():
    e1, e2 = 5.00 / 3.82, 1.00 / 5.58
    return [e1, e2, e1 + e2, 6.00, 6.00 / (e1 + e2), (3.82 + 5.58) / 2, (5.00 * 3.82 + 1.00 * 5.58) / 6.00]


@check('L2-10-2')
def _():
    cl = hp.climate('cold-dry')
    a = hp.season(cl, cd=0.25)
    b = hp.season(cl, cd=0.25, defrost='const', d_const=0.10)
    return [a['scop'], b['scop'], (b['scop'] / a['scop'] - 1) * 100, b['frost_hours']]


@check('L2-10-3')
def _():
    out = []
    for name in ('cold-dry', 'mild-humid'):
        cl = hp.climate(name)
        base = hp.season(cl, cd=0.25)
        d5 = hp.season(cl, cd=0.25, defrost='const', d_const=0.05)
        out.append((d5['scop'] / base['scop'] - 1) * 100)
        out.append(d5['q_frost'] / d5['q'] * 100)
    return out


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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）heatpump'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 6)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in ('L2-9', 'L2-10'):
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
        self.assertGreater(verified, 20)

    def test_the_entry_lists_the_file_with_the_count(self):
        index = read(DEEP / 'index.md')
        row = re.search(r'\[exercises/heatpump\.md\]\(exercises/heatpump\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に heatpump.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
