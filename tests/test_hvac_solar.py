"""熱流体・設備の物理の掘り下げ資料の日射と気象（S222、L1-7・L1-8・L2-14）の試験。標準ライブラリだけ、omc も通信も呼ばない。

見るもの:
- src/Python/hvac/solar.py の性質（基準の式と USNO の公開値の一致、ベクトルと展開形の入射角、日積算と閉じた式、昼の長さの恒等式、
  EPW の書き出しと読み戻し、時刻の約束ごとの偏りの向き、ガラスの透過・反射・吸収の和と無吸収の極限、日射熱取得率、ひさしの影、一室の式）
- ページが書いた数字が実験の出力と一致すること（表の行と本文の数字。scripts/build_figures.py の CLAIMS と同じ検査）
- 確かめる問い（book/deep-dive/hvac/exercises/solar.md）の形と、解答の数字が計算と一致すること（後半）
- 気象は合成。USNO の値は data/hvac-solar-ref/usno_celnav.csv（2026-12-25 に 1 回取得）を読むだけで、通信しない。
"""
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'scripts'))
import solar as S  # noqa: E402
import fig_hvac_solar as fig  # noqa: E402
import build_figures  # noqa: E402

PAGES = [ROOT / p for p in fig.CHAPTERS]
DATA = fig.data()


def south_wall_beam(lat, dec):
    """Closed form of the daily integral of cos(theta) on a vertical south wall for a constant beam of 1000 W/m2 (Wh/m2)."""
    p, d = lat * S.D2R, dec * S.D2R
    a, b = math.cos(d) * math.sin(p), math.sin(d) * math.cos(p)
    ws = S.sunset_hour_angle(lat, dec) * S.D2R
    if b >= a:
        return 0.0
    w0 = ws if b <= -a else min(ws, math.acos(b / a))
    return 1000.0 * (12.0 / math.pi) * 2.0 * (a * math.sin(w0) - b * w0)


class Sun(unittest.TestCase):
    def test_reference_agrees_with_the_public_values(self):
        u = DATA['usno']
        self.assertEqual(u['n'], 20)
        self.assertLess(u['max_dec'], 0.01)
        self.assertLess(u['max_alt'], 0.01)
        self.assertLess(u['max_az'], 0.02)
        self.assertGreater(u['min_alt'], -50.0)

    def test_the_simple_formulas_and_their_stated_limits(self):
        s = DATA['simple']
        self.assertAlmostEqual(s['dec']['cos'], 1.12, delta=0.01)
        self.assertAlmostEqual(s['dec']['ecc'], 0.33, delta=0.01)
        self.assertLess(s['shift'][1], 0.03)
        self.assertAlmostEqual(s['shift'][0], 0.8, delta=0.06)
        self.assertLess(s['eot']['two'], 0.8)
        self.assertLess(s['eot']['alt'], 0.5)
        self.assertLess(s['ang']['ecc+two']['alt'], s['ang']['cos+alt']['alt'])

    def test_hour_angle_and_solar_time_agree(self):
        for hr in (8.0, 12.0, 15.5):
            om = S.hour_angle(hr, 139.77, 9.0, 3.0)
            self.assertAlmostEqual(om, 15.0 * (S.solar_time(hr, 139.77, 9.0, 3.0) - 12.0), places=9)
        self.assertAlmostEqual(S.hour_angle(12.0 + (135.0 - 139.77) / 15.0, 139.77, 9.0, 0.0), 0.0, places=9)

    def test_sun_vector_is_a_unit_vector_and_noon_is_the_highest(self):
        for lat, dec, om in ((35.68, 23.44, 40.0), (-20.0, -10.0, -75.0), (80.0, 5.0, 170.0)):
            self.assertAlmostEqual(sum(c * c for c in S.sun_vector(lat, dec, om)), 1.0, places=12)
        alt_noon = S.altitude_azimuth(35.68, 23.44, 0.0)[0]
        self.assertAlmostEqual(alt_noon, 90.0 - abs(35.68 - 23.44), places=9)
        for om in (-30.0, -1.0, 1.0, 30.0):
            self.assertLess(S.altitude_azimuth(35.68, 23.44, om)[0], alt_noon)

    def test_vector_and_expanded_incidence_agree(self):
        for lat in (-40.0, 0.0, 35.68, 70.0):
            for dec in (-23.44, 0.0, 12.0):
                for om in (-120.0, -45.0, 0.0, 60.0, 150.0):
                    for tilt, az in ((90, 0), (90, -90), (90, 90), (90, 180), (0, 0), (35, 20), (60, -135)):
                        v = S.cos_incidence(S.sun_vector(lat, dec, om), tilt, az)
                        self.assertAlmostEqual(v, S.cos_incidence_expanded(lat, dec, om, tilt, az), places=12)

    def test_day_length_identities(self):
        for lat in (-60.0, 0.0, 35.68, 60.0):
            self.assertAlmostEqual(S.day_length(lat, 0.0), 12.0, places=9)
            for dec in (5.0, 23.44):
                self.assertAlmostEqual(S.day_length(lat, dec) + S.day_length(lat, -dec), 24.0, places=9)
        self.assertEqual(S.day_length(80.0, 23.0), 24.0)
        self.assertEqual(S.day_length(80.0, -23.0), 0.0)
        self.assertAlmostEqual(S.day_length(40.0, 23.44), 14.8446, places=3)

    def test_sunlit_hours_of_the_horizontal_plane_is_the_day_length(self):
        for lat, dec in ((35.68, 23.44), (35.68, -23.44), (43.06, 10.0)):
            self.assertAlmostEqual(S.sunlit_hours(lat, dec, 0, 0), S.day_length(lat, dec), delta=0.02)
        self.assertAlmostEqual(S.sunlit_hours(35.68, 0.0, 90, 0), 12.0, delta=0.02)
        self.assertAlmostEqual(S.sunlit_hours(35.68, 0.0, 90, -90), 6.0, delta=0.02)
        self.assertEqual(S.sunlit_hours(35.68, -23.44, 90, 180), 0.0)

    def test_daily_integral_matches_the_closed_form_on_the_south_wall(self):
        const = lambda a: 1000.0  # noqa: E731
        for lat in (10.0, 26.2, 35.68, 45.0, 55.0):
            for dec in (23.44, -23.44, 0.0):
                closed = south_wall_beam(lat, dec)
                numeric = S.daily_integral(lat, dec, 90, 0, const, 0.5)
                self.assertLess(abs(numeric - closed), 2e-3 * max(closed, 500.0), (lat, dec, numeric, closed))

    def test_horizontal_integral_is_the_textbook_form(self):
        const = lambda a: 1000.0  # noqa: E731
        lat, dec = 35.68, 23.44
        p, d = lat * S.D2R, dec * S.D2R
        ws = S.sunset_hour_angle(lat, dec) * S.D2R
        h0 = 1000.0 * (24.0 / (2 * math.pi)) * 2.0 * (math.cos(p) * math.cos(d) * math.sin(ws) + ws * math.sin(p) * math.sin(d))
        self.assertAlmostEqual(S.daily_integral(lat, dec, 0, 0, const, 0.5) / h0, 1.0, delta=2e-3)

    def test_latitude_crossings_and_other_surfaces(self):
        sc = DATA['scan']
        self.assertAlmostEqual(sc['cross_geo'], 62.7, delta=0.1)
        self.assertAlmostEqual(sc['cross_syn'], 50.7, delta=0.1)
        self.assertLess(sc['cross_syn'], sc['cross_geo'])
        self.assertTrue(all(sc['others_summer_larger'].values()), sc['others_summer_larger'])
        dec_s, dec_w = S.day_dec_eot(fig.YEAR, 6, 21, fig.LON)[0], S.day_dec_eot(fig.YEAR, 12, 21, fig.LON)[0]
        lat = sc['cross_geo']
        self.assertAlmostEqual(south_wall_beam(lat, dec_s) / south_wall_beam(lat, dec_w), 1.0, delta=2e-3)

    def test_time_convention_error_has_opposite_signs_east_and_west_of_the_meridian(self):
        rows = {(r['place'], r['date']): r for r in DATA['time']}
        for date in ('summer', 'winter'):
            self.assertLess(rows[('Nemuro', date)]['cw_wrong'], rows[('Nemuro', date)]['cw_right'])
            self.assertGreater(rows[('Nagasaki', date)]['cw_wrong'], rows[('Nagasaki', date)]['cw_right'])
            self.assertLess(abs(rows[('Tokyo', date)]['cw_wrong'] / rows[('Tokyo', date)]['cw_right'] - 1), 0.09)


class Weather(unittest.TestCase):
    def test_epw_layout_and_round_trip(self):
        e = DATA['epw']
        self.assertEqual((e['lines'], e['header_lines'], e['data_lines'], e['fields']), (8768, 8, 8760, 35))
        self.assertLessEqual(e['max_ghi'], 0.5 + 1e-9)
        self.assertLess(e['max_t'], 0.0501)
        self.assertEqual(len(e['sample']), 80)
        self.assertTrue(e['sample'][0].startswith('LOCATION,Synthetic'))
        self.assertTrue(all(row.split(',')[5] == 'SYNTH' for row in e['sample'][8:]))
        with self.assertRaises(ValueError):
            S.epw_read('\n'.join(['H'] * 8 + ['1,2,3']))

    def test_hours_run_from_one_to_twenty_four(self):
        year = DATA['year']
        self.assertEqual([r['hour'] for r in year[:24]], list(range(1, 25)))
        self.assertEqual(len(year), 8760)
        self.assertTrue(all(r['ghi'] >= 0 for r in year))
        self.assertEqual(max(r['hour'] for r in year), 24)

    def test_hour_conventions_bias_east_and_west_in_opposite_directions(self):
        s = DATA['weather']['sums']
        east, west = s['east wall'], s['west wall']
        self.assertLess(east['stamp'], east['truth'])
        self.assertLess(east['truth'], east['start'])
        self.assertGreater(west['stamp'], west['truth'])
        self.assertGreater(west['truth'], west['start'])
        self.assertAlmostEqual(east['stamp'] / east['truth'] - 1, -0.092, delta=0.002)
        self.assertAlmostEqual(west['start'] / west['truth'] - 1, -0.091, delta=0.002)
        for k in ('south wall', 'horizontal'):
            self.assertLess(abs(s[k]['mid'] / s[k]['truth'] - 1), 0.005)
            self.assertLess(abs(s[k]['stamp'] / s[k]['truth'] - 1), 0.01)
        for k, v in s.items():
            self.assertLess(abs(v['mid'] / v['truth'] - 1), 0.005, k)

    def test_the_hour_of_sunrise_has_light_while_the_midpoint_sun_is_below_the_horizon(self):
        r = [x for x in DATA['hours'] if x['hour'] == 7][0]
        self.assertGreater(r['ghi'], 0.0)
        self.assertLess(r['alt_mid'], 0.0)
        self.assertGreater(r['alt_stamp'], 0.0)

    def test_room_step(self):
        self.assertAlmostEqual(S.room_step(21.0, 5.0, 8000.0), 21.0, places=12)
        t = S.room_step(10.0, 10.0, 5000.0, dt_s=6 * 3600.0)
        self.assertAlmostEqual((t - 20.0) / (10.0 - 20.0), math.exp(-1.0), places=12)
        a = S.room_step(S.room_step(0.0, 0.0, 1000.0), 0.0, 1000.0)
        self.assertAlmostEqual(a, S.room_step(0.0, 0.0, 1000.0, dt_s=7200.0), places=12)

    def test_the_heating_total_hardly_depends_on_the_hour_convention(self):
        h = DATA['weather']['heat']
        self.assertLess(h['sun_mid'], h['no_sun'])
        self.assertAlmostEqual(100 * (h['sun_mid'] / h['no_sun'] - 1), -9.18, delta=0.01)
        self.assertLess(abs(h['sun_stamp'] / h['sun_mid'] - 1), 0.002)

    def test_free_floating_sun_warms_the_room(self):
        f = DATA['free']
        self.assertGreater(f['mean_diff'], 0.5)
        self.assertGreater(f['max_diff'], f['mean_diff'])


class Window(unittest.TestCase):
    def test_tau_rho_alpha_sum_to_one_and_stay_in_range(self):
        for th in range(0, 90, 5):
            tau, rho, alpha = S.pane(float(th))
            self.assertAlmostEqual(tau + rho + alpha, 1.0, places=12)
            self.assertTrue(tau > 0 and rho > 0 and alpha > 0, th)
        self.assertEqual(S.pane(90.0), (0.0, 1.0, 0.0))

    def test_no_absorption_limit_and_normal_incidence(self):
        n = S.N_GLASS
        r = ((n - 1) / (n + 1)) ** 2
        tau, rho, alpha = S.pane(0.0, k_ext=0.0)
        self.assertAlmostEqual(tau, (1 - r) / (1 + r), places=12)
        self.assertAlmostEqual(alpha, 0.0, places=12)
        self.assertAlmostEqual(rho, 2 * r / (1 + r), places=12)
        rs, rp, tt = S.fresnel_unpolarized(0.0)
        self.assertAlmostEqual(rs, r, places=12)
        self.assertAlmostEqual(rp, r, places=12)
        self.assertAlmostEqual(tt, 0.0, places=12)
        self.assertAlmostEqual(S.pane(0.0, k_ext=30.0)[0], 0.765, places=3)

    def test_transmission_falls_with_angle_and_the_pane_follows_snell(self):
        taus = [S.pane(float(t))[0] for t in range(0, 90, 5)]
        self.assertEqual(taus, sorted(taus, reverse=True))
        rs, rp, tt = S.fresnel_unpolarized(60.0)
        self.assertAlmostEqual(math.sin(60 * S.D2R), S.N_GLASS * math.sin(tt * S.D2R), places=12)
        self.assertLess(rp, rs)

    def test_shgc_is_tau_plus_n_alpha(self):
        self.assertAlmostEqual(S.inward_fraction(), 0.04 / 0.17, places=12)
        for th in (0.0, 45.0, 70.0):
            tau, _, alpha = S.pane(th)
            self.assertAlmostEqual(S.shgc_angle(th), tau + 0.04 / 0.17 * alpha, places=12)
        self.assertAlmostEqual(S.shgc_angle(0.0), 0.804, places=3)
        self.assertGreater(S.shgc_angle(0.0), S.pane(0.0)[0])
        d = S.shgc_diffuse()
        self.assertLess(d, S.shgc_angle(0.0))
        self.assertAlmostEqual(d, 0.729, places=3)
        self.assertAlmostEqual(S.shgc_diffuse(k_ext=0.0, n=1.0), 1.0, places=9)

    def test_the_ashrae_form_and_its_fit(self):
        self.assertEqual(S.iam_ashrae(0.0), 1.0)
        self.assertAlmostEqual(S.iam_ashrae(60.0), 0.95, places=12)
        self.assertEqual(S.iam_ashrae(90.0), 0.0)
        self.assertGreaterEqual(S.iam_ashrae(89.9), 0.0)
        f = DATA['fit']
        self.assertAlmostEqual(f['b_fit'], 0.114, delta=0.002)
        self.assertLess(f['err_fit'], f['err_005_60'])
        self.assertLess(f['err_005_60'], f['err_005_85'])

    def test_glass_sensitivity_orders(self):
        g = {int(r['k']): r for r in DATA['glass']}
        self.assertGreater(g[4]['tau0'], g[30]['tau0'])
        self.assertGreater(g[30]['tau0'], g[60]['tau0'])
        self.assertGreater(g[60]['alpha0'], g[4]['alpha0'])
        self.assertLess(g[60]['diffuse'], g[4]['diffuse'])

    def test_overhang_shadow_limits(self):
        self.assertEqual(S.sunlit_fraction(0.0, 0.6, 0.1, 1.5), 1.0)
        self.assertEqual(S.sunlit_fraction(89.99, 0.6, 0.1, 1.5), 0.0)
        self.assertEqual(S.sunlit_fraction(70.0, 0.0, 0.1, 1.5), 1.0)
        values = [S.sunlit_fraction(float(p), 0.6, 0.1, 1.5) for p in range(0, 90, 5)]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertAlmostEqual(S.sunlit_fraction(math.atan((0.1 + 1.5) / 0.6) / S.D2R, 0.6, 0.1, 1.5), 0.0, places=12)
        self.assertAlmostEqual(S.profile_angle(45.0, 0.0, 0.0), 45.0, places=9)
        self.assertGreater(S.profile_angle(45.0, 60.0, 0.0), 45.0)
        self.assertEqual(S.profile_angle(45.0, 120.0, 0.0), 90.0)

    def test_overhang_works_in_summer_at_tokyo_and_the_opposite_at_other_latitudes(self):
        rows = {round(r['lat'], 1): r for r in DATA['ohlat']}
        self.assertEqual(rows[35.7]['summer'][2], 0.0)
        self.assertGreater(rows[35.7]['winter'][2], 0.8)
        self.assertGreater(rows[55.0]['summer'][2], 0.3)
        self.assertLess(rows[10.0]['winter'][2], 0.6)
        self.assertEqual(rows[10.0]['summer'][0], 0.0)

    def test_window_gain_by_orientation(self):
        o = {r['date']: r for r in DATA['orient']}
        self.assertGreater(o['summer']['E'][2], o['summer']['S'][2])
        self.assertGreater(o['winter']['S'][2], o['winter']['E'][2])
        for k, r in o.items():
            self.assertLessEqual(r['S_oh'][2], r['S'][2], k)
            self.assertAlmostEqual(r['E'][2] / r['W'][2], 1.0, delta=0.01)

    def test_winter_balance(self):
        w = DATA['winter']
        for c in w['cases']:
            self.assertAlmostEqual(c['net'], c['gain'] - c['loss'], places=9)
        cs = {(c['glazing'], c['orient'], c['sky']): c for c in w['cases']}
        self.assertGreater(cs[('single', 'south', 'clear')]['net'], 0.0)
        self.assertLess(cs[('single', 'south', 'overcast')]['net'], 0.0)
        self.assertLess(cs[('single', 'north', 'clear')]['net'], 0.0)
        self.assertGreater(cs[('assumed better', 'north', 'clear')]['hours_gain'], 0)
        self.assertLess(cs[('assumed better', 'north', 'clear')]['net'], 0.0)
        self.assertAlmostEqual(w['u1'], 5.682, places=3)


class PageNumbers(unittest.TestCase):
    def test_every_table_row_and_number_of_the_pages_is_in_the_pages(self):
        for page in PAGES:
            self.assertTrue(page.is_file(), page)
        texts = ''.join(p.read_text(encoding='utf-8') for p in PAGES)
        claims = fig.CLAIMS({'rows': fig.all_rows(DATA)})
        self.assertGreater(len(claims), 80)
        self.assertEqual(build_figures.missing_claims(claims, texts), [])

    def test_the_window_u_is_the_one_of_l1_6(self):
        import envelope as ev
        self.assertAlmostEqual(DATA['winter']['u1'], ev.u_value([ev.layer('glass', 0.006)]), places=12)


# --- 確かめる問い（book/deep-dive/hvac/exercises/solar.md） ---------------------------------------------------------

EXERCISES = ROOT / 'book/deep-dive/hvac/exercises/solar.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L1-7-1')
def _():
    phi, dec = 40.0, 23.44
    t = math.tan(phi * S.D2R) * math.tan(dec * S.D2R)
    ws = math.degrees(math.acos(-t))
    return [90 - abs(phi - dec), t, ws, 2 * ws / 15]


@check('L1-7-2')
def _():
    return [S.sunlit_hours(43.06, 23.44, 90, 0), S.sunlit_hours(43.06, -23.44, 90, 0), S.sunlit_hours(43.06, 23.44, 0, 0), S.sunlit_hours(43.06, -23.44, 0, 0)]


@check('L1-7-3')
def _():
    dec, e = S.almanac(S.julian_day(2026, 11, 3, 12 - 127.68 / 15))
    noon = 12 - (127.68 - 135) / 15 - e / 60
    # S227: 解答は経度による遅れ（分）と、南中の 12 時からの分も書く
    return [e, noon, S.hour_angle(12.0, 127.68, 9.0, e), (135 - 127.68) / 15 * 60, (noon - 12) * 60]


@check('L1-8-1')
def _():
    return [2.5e6 / 3600, 1e6 / 3600]


@check('L1-8-2')
def _():
    rows = S.synthetic_year()[:48]
    text = S.epw_text(rows)
    _, back = S.epw_read(text)
    return [len(text.splitlines()), text.splitlines()[8].count(',') + 1, rows[11]['ghi'], back[11]['ghi'], rows[11]['ghi'] - back[11]['ghi'],
            max(abs(a['ghi'] - b['ghi']) for a, b in zip(rows, back))]


@check('L1-8-3')
def _():
    dec, e = S.day_dec_eot(2026, 6, 21, 139.77)
    out, cs = [], []
    for t in (15.0, 14.5):
        sun = S.sun_vector(35.68, dec, S.hour_angle(t, 139.77, 9.0, e))
        out.append(math.degrees(math.asin(sun[2])))
        cs.append(S.cos_incidence(sun, 90, 90))
    return [out[0], cs[0], out[1], cs[1], 100 * (cs[0] / cs[1] - 1), 100 * (cs[1] / cs[0] - 1)]


@check('L2-14-1')
def _():
    n, k, d = 1.5, 20.0, 0.005
    r = ((n - 1) / (n + 1)) ** 2
    a = math.exp(-k * d)
    den = 1 - (r * a) ** 2
    tau = (1 - r) ** 2 * a / den
    rho = r + (1 - r) ** 2 * r * a * a / den
    alpha = 1 - tau - rho
    nn = 0.04 / 0.17
    return [r, a, tau, rho, alpha, nn, tau + nn * alpha, tau + rho + alpha]


@check('L2-14-2')
def _():
    tau60, tau0 = S.pane(60.0)[0], S.pane(0.0)[0]
    return [tau60, tau60 / tau0, S.iam_ashrae(60.0), S.iam_ashrae(60.0) - tau60 / tau0, S.shgc_angle(60.0)]


@check('L2-14-3')
def _():
    u, sh, dt, i = 5.682, 0.804, 15.0, 100.0
    return [sh * i, u * dt, sh * i - u * dt, u * dt / sh, 2.0 * dt / 0.6]


NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')


def tokens(text):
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
    digits = body.split('e')[0].replace('.', '').lstrip('0')
    want = float(token)
    if value is None or not math.isfinite(value):
        return False
    if not token.startswith('-'):
        value = abs(value)
    low = len(digits.rstrip('0')) or 1
    for sig in range(low, max(low, len(digits)) + 1):
        if float(f'{value:.{sig}g}') == want:
            return True
    return float(f'{value:.1g}') == want and len(digits) <= 1


def parse(path):
    text = Path(path).read_text(encoding='utf-8')
    body, _, answers = text.partition('\n## 解答\n')
    problems = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S)}
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S)}
    return text, problems, ans


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.ans = parse(EXERCISES)

    def test_shape(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）solar'))
        self.assertEqual(set(self.problems), set(self.ans))
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
            if '実行' in ks:
                self.assertRegex(body, r'solar\.[a-z_]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')
        for page in ('L1-7', 'L1-8', 'L2-14'):
            n = sum(1 for p in self.problems if p.startswith(page + '-'))
            self.assertTrue(2 <= n <= 3, f'{page}: {n}')
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        self.assertIn('数値の出どころ', self.text)

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for pid, (kinds, body) in self.problems.items():
            given = {t.lstrip('-') for t in tokens(body)}
            got = [t for t in tokens(self.ans[pid]) if significant(t) and t.lstrip('-') not in given]
            values = CHECKS[pid]()
            for t in got:
                self.assertTrue(any(matches(t, v) for v in values), f'{pid}: 解答の数字 {t} に対応する計算が無い')
            for v in values:
                self.assertTrue(any(matches(t, v) for t in tokens(self.ans[pid])), f'{pid}: 計算した値 {v!r} が解答に書かれていない')
            verified += len(set(got))
        self.assertGreater(verified, 30)
        self.assertEqual(set(CHECKS), set(self.problems))

    def test_entry_row(self):
        index = (ROOT / 'book/deep-dive/hvac/index.md').read_text(encoding='utf-8')
        row = re.search(r'\[exercises/solar\.md\]\(exercises/solar\.md\) \| [^|]+\| (\d+) \|', index)
        self.assertTrue(row)
        self.assertEqual(int(row.group(1)), len(self.problems))

    def test_links_exist(self):
        for target in re.findall(r'\]\((\.\./[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    unittest.main()
