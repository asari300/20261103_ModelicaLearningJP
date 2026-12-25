"""熱流体・設備の物理の掘り下げ資料（hvac）の熱負荷のページ L1-9・L2-17 の実験の性質と、ページの数字の一致（S228）。標準ライブラリだけ、通信しない。

実験は src/Python/hvac/loads.py、図と表は src/Python/figures/fig_hvac_loads.py。omc は呼ばない: ヒートポンプの冷媒の値は heatpump.py が
data/hvac-refcycle-omc/ の CSV（手元の omc 1.28.0-dev.beta.2 の記録）から読む。外気・日射・内部発熱・質量・気候・機器の容量はすべて合成または仮定で、実在の建物の値ではない。
確かめる問い（book/deep-dive/hvac/exercises/loads.md）の解答の数字も、ここで計算し直して照合する。`python3 tests/test_hvac_loads.py --dump` は各問いの値を表示する。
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

import fig_hvac_loads as fig  # noqa: E402
import heatpump as hp  # noqa: E402
import loads as L  # noqa: E402
import vent as V  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
PAGES = [DEEP / 'l1-9-heat-load.md', DEEP / 'l2-17-peak-load-sizing.md']


def read(path):
    return Path(path).read_text(encoding='utf-8')


class Record(unittest.TestCase):
    def test_the_module_imports_only_the_standard_library_and_the_hvac_modules(self):
        text = read(ROOT / 'src/Python/hvac/loads.py')
        self.assertEqual(re.findall(r'^(?:import|from) .*$', text, re.M),
                         ['import bisect', 'import math', 'import random', 'import sys', 'from pathlib import Path', 'import envelope as ev  # noqa: E402', 'import heatpump as hp  # noqa: E402',
                          'import psychro as P  # noqa: E402', 'import solar as S  # noqa: E402', 'import vent as V  # noqa: E402'])

    def test_the_pages_say_what_is_synthetic_and_the_omc_version(self):
        for page in PAGES:
            text = read(page)
            self.assertIn('合成', text)
            self.assertIn('仮定', text)
        self.assertIn('omc v1.28.0-dev.beta.2', read(PAGES[1]))
        self.assertIn('1.27.2 では未実行', read(PAGES[1]))

    def test_the_data_folder_holds_no_absolute_path_of_a_machine(self):
        for p in (ROOT / 'data/hvac-loads').iterdir():
            self.assertNotIn('/home/', p.read_text(encoding='utf-8'), p.name)


class Room(unittest.TestCase):
    def test_the_envelope_is_the_one_of_l1_6_and_l2_15(self):
        parts = L.envelope_parts()
        self.assertAlmostEqual(sum(parts.values()), V.envelope_g(), places=9)
        self.assertAlmostEqual(L.g_envelope(), 100.81, places=2)
        self.assertAlmostEqual(L.g_vent(1.0, 0.0), 43.33, places=2)

    def test_without_heat_capacity_the_load_is_the_gain_and_with_it_the_daily_sums_agree(self):
        t = L.summer_outdoor()
        r0 = L.room_day(t, L.T_COOL, c_mass=0.0)
        for h in range(24):
            self.assertAlmostEqual(r0['load_s'][h], r0['gain_s'][h], places=9)
        for az in (90.0, -90.0, 0.0, 180.0):
            for f in (0.0, 0.7, 1.0):
                r = L.room_day(t, L.T_COOL, azimuth=az, f_sol=f)
                self.assertAlmostEqual(sum(r['load_s']), sum(r['gain_s']), places=6)

    def test_the_mass_response_keeps_a_constant_input_and_the_sum_of_a_peak(self):
        self.assertTrue(all(abs(x - 500.0) < 1e-9 for x in L.mass_response([500.0] * 24)))
        rad = [0.0] * 24
        rad[10] = 2400.0
        out = L.mass_response(rad)
        self.assertAlmostEqual(sum(out), 2400.0, places=6)
        self.assertLess(max(out), 2400.0)
        self.assertGreater(out[12], out[10] * 0.5)

    def test_the_window_response_depends_only_on_the_time_constant(self):
        a = L.window_lag(90.0, 6.0e6, 240.0)[1]
        b = L.window_lag(90.0, 12.0e6, 480.0)[1]
        for x, y in zip(a, b):
            self.assertAlmostEqual(x, y, places=6)
        peaks = [max(L.window_lag(90.0, 6.0e6, ua)[1]) for ua in (960.0, 480.0, 240.0)]
        self.assertEqual(sorted(peaks, reverse=True), peaks)
        g, ld = L.window_lag(90.0, 6.0e6, 480.0)
        self.assertEqual((g.index(max(g)), ld.index(max(ld))), (15, 16))
        self.assertAlmostEqual(max(ld) / max(g), 0.7335, delta=0.001)

    def test_the_sun_and_the_orientation_of_the_peak(self):
        w, e = L.window_gain(7, 23, 90.0), L.window_gain(7, 23, -90.0)
        self.assertEqual((w.index(max(w)), e.index(max(e))), (15, 7))
        self.assertEqual((w[0], w[23]), (0.0, 0.0))
        t = L.summer_outdoor()
        peaks = {n: L.peak(L.room_day(t, L.T_COOL, azimuth=az)['load']) for n, az in fig.AZ}
        self.assertEqual({n: h for n, (_, h) in peaks.items()}, {'西': 16, '東': 9, '南': 13, '北': 14})
        vals = [peaks[n][0] for n in ('西', '東', '南', '北')]
        self.assertEqual(sorted(vals, reverse=True), vals)

    def test_the_latent_load_is_a_sixth_of_the_total_at_the_peak(self):
        r = L.room_day(L.summer_outdoor(), L.T_COOL)
        h = r['load'].index(max(r['load']))
        self.assertTrue(0.14 < r['load_l'][h] / r['load'][h] < 0.16)
        self.assertTrue(all(x > 0 for x in r['load_l']))

    def test_the_steady_heating_design_is_above_every_hour_of_the_winter_day_and_the_difference_is_the_ventilation(self):
        tw = L.winter_outdoor()
        r = L.room_day(tw, L.T_HEAT, month=1, day=15, x_out=None)
        td = min(tw)
        design = L.heating_design(td)
        self.assertGreater(design, -min(r['load_s']))
        self.assertTrue(1.3 < design / -min(r['load_s']) < 1.4)
        night = (L.g_envelope() + L.g_vent(L.N_INF, td)) * (L.T_HEAT - td)
        self.assertAlmostEqual(design - night, (L.g_vent(1.0, td) - L.g_vent(L.N_INF, td)) * (L.T_HEAT - td), places=9)
        self.assertEqual(r['load_s'].index(min(r['load_s'])), 3)
        self.assertEqual((r['solar'][3], r['internal'][3]), (0.0, 0.0))
        self.assertGreater(max(r['load_s']), 0.0)      # the afternoon of the winter day needs cooling

    def test_the_mass_does_not_always_lower_the_peak(self):
        t = L.summer_outdoor()
        a = max(L.room_day(t, L.T_COOL, azimuth=-150.0, c_mass=0.0, f_sol=1.0)['load_s'])
        b = max(L.room_day(t, L.T_COOL, azimuth=-150.0, c_mass=1.0e6, ua_mass=480.0, f_sol=1.0)['load_s'])
        self.assertGreater(b, a)
        self.assertAlmostEqual(b / a, 1.029, delta=0.001)
        a = max(L.room_day(t, L.T_COOL)['load_s'])
        b = max(L.room_day(t, L.T_COOL, c_mass=0.0)['load_s'])
        self.assertLess(a, b)


class Design(unittest.TestCase):
    def test_the_exceedance_temperature_counts_hours_and_falls_with_the_share(self):
        temps, _ = L.year_temps(1)
        self.assertEqual(len(temps), 8760)
        for p in (0.004, 0.01, 0.025, 0.05):
            td = L.exceed_temp(temps, p)
            self.assertLessEqual(sum(1 for x in temps if x > td), math.ceil(p * 8760) - 1)
            self.assertGreaterEqual(sum(1 for x in temps if x >= td), math.ceil(p * 8760))
        vals = [L.exceed_temp(temps, p) for p in (0.004, 0.01, 0.025, 0.05)]
        self.assertEqual(sorted(vals, reverse=True), vals)
        self.assertEqual(L.year_temps(1)[0], temps)
        self.assertNotEqual(L.year_temps(2)[0], temps)

    def test_the_one_percent_temperature_moves_by_more_than_two_kelvin_over_twenty_years(self):
        vals = [L.exceed_temp(L.year_temps(s)[0], 0.01) for s in range(1, 21)]
        self.assertGreater(max(vals) - min(vals), 2.0)

    def test_the_design_day_peak_rises_with_the_temperature_and_fewer_hours_fall_short_with_a_margin(self):
        caps = [L.design_day_peak(t) for t in (29.0, 31.0, 33.0)]
        self.assertEqual(sorted(caps), caps)
        self.assertAlmostEqual(L.design_day_peak(33.0), max(L.room_day(L.summer_outdoor(33.0, 29.0), L.T_COOL, x_out=None)['load_s']), places=9)
        loads, temps = L.annual_cooling(1)
        self.assertEqual(len(loads), 8760)
        cap = L.design_day_peak(L.exceed_temp(temps, 0.01))
        shorts = [L.shortage_hours(loads, cap * m)[0] for m in (1.0, 1.1, 1.25)]
        self.assertEqual(shorts, sorted(shorts, reverse=True))
        self.assertEqual(shorts[1], 0)
        n, occ = L.shortage_hours(loads, cap)
        self.assertEqual(occ, 3650)
        self.assertTrue(0 < n < 0.005 * occ)
        self.assertLess(n, 0.01 * 8760 * 0.5)       # far fewer than the 88 hours of the temperature


class Simultaneity(unittest.TestCase):
    def test_the_ratio_is_at_most_one_and_one_for_equal_rooms(self):
        t = L.summer_outdoor()
        r = {n: L.room_day(t, L.T_COOL, azimuth=az) for n, az in fig.AZ}
        for a, b in (('東', '西'), ('南', '北'), ('東', '南')):
            pk, sp, ratio = L.simultaneity([r[a]['load'], r[b]['load']])
            self.assertLessEqual(pk, sp + 1e-9)
            self.assertAlmostEqual(ratio, pk / sp, places=12)
        self.assertAlmostEqual(L.simultaneity([r['西']['load']] * 2)[2], 1.0, places=12)
        self.assertLess(L.simultaneity([r['東']['load'], r['西']['load']])[2], L.simultaneity([r['南']['load'], r['北']['load']])[2])

    def test_without_heat_capacity_and_with_more_internal_gain_the_ratio_moves_the_way_the_page_says(self):
        t = L.summer_outdoor()
        def ratio(**kw):
            return L.simultaneity([L.room_day(t, L.T_COOL, azimuth=az, **kw)['load'] for az in (-90.0, 90.0)])[2]
        self.assertLess(ratio(c_mass=0.0), ratio())
        self.assertGreater(ratio(light_equip=3.0), ratio())
        self.assertAlmostEqual(ratio(), 0.878, delta=0.001)


class Oversize(unittest.TestCase):
    def test_the_rated_capacity_gives_k_times_the_design_load_at_the_design_temperature(self):
        for td in (-9.59, -0.92):
            for k in (1.0, 2.0):
                rated, qd = L.rated_for_design(td, k)
                vsw = hp.sized_vsw(hp.ETA, rated)
                tw = hp.c2k(min(60.0, max(30.0, 45.0 - td)))
                cap = hp.duty(hp.heating_point(hp.c2k(td), tw), vsw)['Q_h'] / 1000.0
                self.assertAlmostEqual(cap, k * qd, places=6)
                self.assertGreater(rated, 1.4 * qd * k)

    def test_the_histogram_sums_to_one_and_moves_to_small_load_factors_with_k(self):
        cl = hp.climate('mild-humid')
        td = L.below_temp([T - hp.T0 for T, _ in cl], 0.01)
        shares = []
        for k in (1.0, 1.5, 2.0):
            rated, _ = L.rated_for_design(td, k)
            h = L.plr_histogram(cl, rated)
            self.assertAlmostEqual(sum(h), 1.0, places=12)
            shares.append(h[0])
        self.assertEqual(sorted(shares), shares)

    def test_the_electricity_rises_with_k_for_cd_025_and_not_for_cd_0(self):
        for name in hp.CLIMATES:
            cl = hp.climate(name)
            td = L.below_temp([T - hp.T0 for T, _ in cl], 0.01)
            e0, e1 = [], []
            for k in (1.0, 1.25, 1.5, 2.0):
                rated, _ = L.rated_for_design(td, k)
                s0, s1 = hp.season(cl, q_cap_design=rated, cd=0.0), hp.season(cl, q_cap_design=rated, cd=0.25)
                e0.append(s0['q'] / s0['scop'])
                e1.append(s1['q'] / s1['scop'])
                if k == 1.0:
                    self.assertEqual(s1['bal_hours'], 88)
                    self.assertGreater(s1['q_bk'], 0.0)
                else:
                    self.assertEqual(s1['q_bk'], 0.0)
            self.assertEqual(sorted(e1), e1)
            self.assertEqual(sorted(e0, reverse=True), e0)
            self.assertTrue(-0.01 < e0[-1] / e0[0] - 1 < 0.0)
            self.assertGreater(e1[-1] / e1[0] - 1, 0.05)


class Warmup(unittest.TestCase):
    def test_the_warm_up_power_reaches_the_set_temperature_in_a_step_by_step_integration(self):
        gn = L.g_envelope() + L.g_vent(L.N_INF)
        q, t_start = L.warmup_power(0.0, 20.0, 12.0, 2.0, gn, L.C_BUILDING)
        dt = 5.0
        t = 20.0
        for _ in range(int(12 * 3600 / dt)):
            t += dt * (gn * (0.0 - t)) / L.C_BUILDING
        self.assertAlmostEqual(t, t_start, delta=0.01)
        for _ in range(int(2 * 3600 / dt)):
            t += dt * (gn * (0.0 - t) + q) / L.C_BUILDING
        self.assertAlmostEqual(t, 20.0, delta=0.01)

    def test_the_power_falls_with_the_warm_up_time_and_rises_with_the_capacity(self):
        gn = L.g_envelope() + L.g_vent(L.N_INF)
        for c in (6.0e6, 12.0e6, 24.0e6):
            qs = [L.warmup_power(0.0, 20.0, 14 - h, h, gn, c)[0] for h in (1, 2, 4, 8)]
            self.assertEqual(sorted(qs, reverse=True), qs)
        for h in (1, 2, 4, 8):
            qs = [L.warmup_power(0.0, 20.0, 14 - h, h, gn, c)[0] for c in (6.0e6, 12.0e6, 24.0e6)]
            self.assertEqual(sorted(qs), qs)

    def test_stopping_at_night_saves_heat_and_saves_less_in_a_heavier_building(self):
        gn = L.g_envelope() + L.g_vent(L.N_INF)
        gd = L.g_envelope() + L.g_vent(L.N_OCC)
        saves = []
        for c in (6.0e6, 12.0e6, 24.0e6):
            e = L.intermittent_energy(0.0, 20.0, 2.0, gn, gd, c)
            self.assertLess(e['e_int'], e['e_cont'])
            saves.append(1 - e['e_int'] / e['e_cont'])
        self.assertEqual(sorted(saves, reverse=True), saves)
        self.assertAlmostEqual(gd * 20.0, 2882.9, delta=0.1)


_BUILT = {}


def built():
    """One build of the figure module per test run: (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_loads_test_')
        atexit.register(shutil.rmtree, folder, True)
        _BUILT['folder'], _BUILT['values'] = Path(folder), fig.build(folder)
    return _BUILT['folder'], _BUILT['values']


class Figures(unittest.TestCase):
    def test_build_is_deterministic_and_matches_the_committed_data(self):
        a, va = built()
        with tempfile.TemporaryDirectory() as b:
            vb = fig.build(b)
            self.assertEqual(va['l19']['summer'], vb['l19']['summer'])
            self.assertEqual(va['l217']['over'], vb['l217']['over'])
            names = sorted(p.name for p in a.iterdir())
            self.assertEqual(names, sorted(p.name for p in Path(b).iterdir()))
            for name in names:
                self.assertEqual((a / name).read_bytes(), (Path(b) / name).read_bytes(), name)
                self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-loads' / name).read_bytes(), f'{name}: data/hvac-loads が最新でない')
                if name.endswith('.svg'):
                    self.assertLess(len((a / name).read_bytes()), 40000)
            self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-loads').iterdir()), names)

    def test_the_scan_of_the_mass_finds_the_cases_that_go_up(self):
        n_up, n_all, worst = built()[1]['l19']['scan']
        self.assertEqual((n_up, n_all), (49, 1440))
        self.assertAlmostEqual(worst[0], 1.029, delta=0.001)

    def test_every_claim_is_in_the_pages(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 60)


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/loads.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L1-9-1')
def _():
    gv = 120.0 * 0.361
    g = 100.8 + gv
    return [gv, g, g * 20.0, gv / g * 100.0]


@check('L1-9-2')
def _():
    g, ld = L.window_lag(90.0, 12.0e6, 480.0)
    return [max(ld), ld.index(max(ld)), max(g), g.index(max(g)), max(ld) / max(g), 12.0e6 / 480.0 / 3600.0, 240.0]


@check('L1-9-3')
def _():
    g, ld = L.window_lag(90.0, 6.0e6, 480.0)
    return [max(ld), max(ld) / max(g), (1 - 5193.0 / 6455.0) * 100.0]


@check('L2-17-1')
def _():
    a, b = [3000.0, 2200.0, 1200.0], [1500.0, 3600.0, 4000.0]
    tot = [x + y for x, y in zip(a, b)]
    sp, pk = max(a) + max(b), max(tot)
    return [sp, tot[0], tot[1], tot[2], pk, pk / sp, sp / pk, sp - pk, (sp - pk) / sp * 100.0]


@check('L2-17-2')
def _():
    t, _ = L.year_temps(4)
    td = L.exceed_temp(t, 0.01)
    cap = L.design_day_peak(td)
    loads, _ = L.annual_cooling(4)
    n, occ = L.shortage_hours(loads, cap)
    return [td, cap, n, occ]


@check('L2-17-3')
def _():
    # S234: the design point is -9.6 degC outdoors and the supply water of the heating curve (54.6 degC); the capacity falls to 0.37 of the rating point,
    # 0.50 of it by the outdoor temperature alone and 0.83 by the water temperature alone
    td = L.below_temp([T - L.T0 for T, _ in hp.climate('cold-dry')], 0.01)
    tw = min(60.0, max(30.0, 45.0 - td))
    vsw = hp.sized_vsw(hp.ETA, 1.0)

    def cap(toa, w):
        return hp.duty(hp.heating_point(hp.c2k(toa), hp.c2k(w)), vsw)['Q_h']
    rated = cap(7.0, 35.0)
    # 35.0 is the supply water of the rating point (heatpump.sized_vsw)
    return [19.7 / 7.38, 7.38 / 19.7, tw, cap(td, 35.0) / rated, cap(7.0, tw) / rated, 35.0]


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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）loads'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 6)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in ('L1-9', 'L2-17'):
            n = sum(1 for p in self.problems if p.startswith(page + '-'))
            self.assertTrue(2 <= n <= 3, page)
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
            if '実行' in ks:
                self.assertRegex(body, r'[A-Za-z_]+\.[a-z_]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')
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
        self.assertGreater(verified, 15)

    def test_the_entry_lists_the_file_with_the_count(self):
        index = read(DEEP / 'index.md')
        row = re.search(r'\[exercises/loads\.md\]\(exercises/loads\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に loads.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
