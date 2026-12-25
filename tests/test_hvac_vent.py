"""熱流体・設備の物理の掘り下げ資料の換気と多室（S223、L2-15・L2-16）の試験。標準ライブラリだけ、omc も通信も呼ばない。

見るもの:
- src/Python/hvac/vent.py の性質（顕熱と潜熱の和がエンタルピー差、CO2 の収支の解と RK4、減衰法の推定量の性質、煙突効果の式、
  すき間の質量収支、2 室の固有値と限界、流れの向きを逆にしたときの不変量、ネットワークの収支）
- ページが書いた数字が実験の出力と一致すること（表の行と本文の数字。scripts/build_figures.py の CLAIMS と同じ検査）
- 確かめる問い（book/deep-dive/hvac/exercises/vent.md）の形と、解答の数字が計算と一致すること（後半）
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
import fig_hvac_vent as fig  # noqa: E402
import psychro  # noqa: E402
import vent  # noqa: E402
import build_figures  # noqa: E402

PAGES = [ROOT / p for p in fig.CHAPTERS]
DATA = fig.data()


class Loads(unittest.TestCase):
    def test_sensible_plus_latent_is_the_enthalpy_difference(self):
        for t, phi in ((32.0, 0.6), (22.0, 0.9), (10.0, 0.7), (26.0, 0.5)):
            l = vent.vent_loads(0.0333, t, phi, 26.0, 0.5)
            self.assertAlmostEqual(l['total'], l['dh'], delta=1e-9 * max(1.0, abs(l['dh'])))
        self.assertAlmostEqual(vent.vent_loads(0.0333, 26.0, 0.5, 26.0, 0.5)['total'], 0.0, places=9)

    def test_rho_cp_rule_of_thumb(self):
        self.assertAlmostEqual(vent.vol_heat_capacity(293.15, 0.0) / 3600.0, 0.336, places=3)
        self.assertAlmostEqual(vent.vol_heat_capacity(273.15, 0.0) / 3600.0, 0.361, places=3)

    def test_g_vent_table(self):
        self.assertAlmostEqual(DATA['g_env'], 100.8, places=1)
        shares = [r['share'] for r in DATA['loads']]
        self.assertEqual(shares, sorted(shares))
        r = DATA['loads'][1]
        self.assertAlmostEqual(r['gv'] / r['q_h'], vent.vol_heat_capacity(273.15, 0.0) / 3600.0, places=9)
        self.assertAlmostEqual(r['winter'], 20 * r['gv'], places=9)

    def test_summer_latent_is_three_times_the_sensible_load(self):
        s = DATA['summer'][0]
        self.assertAlmostEqual(s['latent'] / s['sensible'], 3.08, places=2)
        self.assertAlmostEqual(100 * s['latent'] / s['total'], 75.5, places=1)
        self.assertAlmostEqual(DATA['summer'][1]['total'] / s['total'], 4.0, places=9)

    def test_cool_humid_outdoor_air_is_a_load_in_total_enthalpy(self):
        r = {x['t']: x for x in DATA['reversal']}
        self.assertLess(r[22.0]['sensible'], 0.0)
        self.assertGreater(r[22.0]['total'], 0.0)
        self.assertAlmostEqual(r[26.0]['sensible'], 0.0, places=9)
        self.assertAlmostEqual(DATA['cross90'], 19.78, places=2)
        self.assertAlmostEqual(DATA['cross70'], 22.47, places=2)
        self.assertAlmostEqual(vent.vent_loads(1.0, DATA['cross90'], 0.9, 26.0, 0.5)['total'], 0.0, delta=1e-6)
        self.assertIsNone(vent.total_load_crossing(0.9, lo=22.0, hi=26.0))


class Co2(unittest.TestCase):
    def test_closed_form_against_rk4_and_the_steady_value(self):
        q, v, gen = vent.flow_from_ach(0.5, 120.0), 120.0, 2 * vent.G_PERSON

        def f(x):
            return [(gen * 1e6 + q * (vent.C_OUT - x[0])) / v]
        x = vent.rk4(f, [vent.C_OUT], 10.0, 1080)
        self.assertAlmostEqual(x[0], vent.co2_at(3 * 3600.0, vent.C_OUT, q, v, gen), places=6)
        self.assertAlmostEqual(vent.co2_at(1e7, vent.C_OUT, q, v, gen), vent.co2_steady(q, gen), places=6)
        self.assertAlmostEqual(vent.co2_steady(q, gen), 1020.0, places=9)

    def test_time_to_a_target(self):
        q, v, gen = vent.flow_from_ach(0.5, 120.0), 120.0, 2 * vent.G_PERSON
        t = vent.co2_time_to(1000.0, vent.C_OUT, q, v, gen)
        self.assertAlmostEqual(vent.co2_at(t, vent.C_OUT, q, v, gen), 1000.0, places=6)
        self.assertAlmostEqual(t / 3600.0, 6.8, places=1)
        self.assertIsNone(vent.co2_time_to(1000.0, vent.C_OUT, vent.flow_from_ach(1.0, 120.0), v, gen))

    def test_first_hour_is_below_the_straight_line(self):
        row = {r['n']: r for r in DATA['co2']}[0.5]
        slope = 2 * vent.G_PERSON / 120.0 * 3600.0 * 1e6
        self.assertAlmostEqual(slope, 300.0, places=9)
        self.assertLess(row['c1'] - 420.0, slope)
        self.assertAlmostEqual(row['c1'], 656.1, places=1)

    def test_per_person_flow_and_the_source_of_the_assumption(self):
        pp = DATA['per_person']
        self.assertAlmostEqual(pp['q_ls'], 8.62, places=2)
        self.assertAlmostEqual(pp['q_m3h'], 31.03, places=2)
        self.assertAlmostEqual(pp['kg_day_lps'], 0.0063, places=4)       # 1.0 kg/day of the source, at 20 degC
        self.assertAlmostEqual(vent.co2_steady(vent.flow_from_ach(0.5, 120.0), 4 * vent.G_PERSON), 1620.0, places=9)


class Decay(unittest.TestCase):
    def test_noise_free_record_returns_the_rate(self):
        ts, cs = vent.synth_decay(1.3, 1200.0, 420.0, 3.0, 5.0, 0.0, 1)
        self.assertAlmostEqual(vent.fit_log(ts, cs, 420.0), 1.3, places=9)
        self.assertAlmostEqual(vent.fit_3param(ts, cs)[0], 1.3, places=6)
        self.assertAlmostEqual(vent.fit_3param(ts, cs)[1], 420.0, places=3)

    def test_records_are_reproducible_and_seeded(self):
        a = vent.synth_decay(1.0, 1200.0, 420.0, 2.0, 5.0, 20.0, 5)
        b = vent.synth_decay(1.0, 1200.0, 420.0, 2.0, 5.0, 20.0, 5)
        c = vent.synth_decay(1.0, 1200.0, 420.0, 2.0, 5.0, 20.0, 6)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(len(a[0]), 25)

    def test_a_longer_record_does_not_help_the_log_fit(self):
        rows = {(r['n'], r['w']): r for r in DATA['decay']}
        self.assertLess(abs(rows[(2.0, 2.0)]['log'][0]), 0.05)
        self.assertLess(rows[(2.0, 4.0)]['log'][0], -0.3)
        self.assertLess(rows[(2.0, 4.0)]['log'][2], -0.2)                  # even the 95th percentile is far below zero
        self.assertGreater(rows[(2.0, 4.0)]['floor'][0], rows[(2.0, 4.0)]['log'][0])
        self.assertLess(abs(rows[(2.0, 4.0)]['free'][0]), 0.02)
        sweep = DATA['sweep']
        self.assertLess(sweep['log'][-1], sweep['log'][3])                 # 6 h is worse than 2 h

    def test_the_noise_floor_rule_is_not_a_cure_everywhere(self):
        r = {(x['n'], x['w']): x for x in DATA['decay']}[(0.5, 8.0)]
        self.assertGreater(r['log'][0], -0.02)
        self.assertLess(r['floor'][0], -0.05)

    def test_a_wrong_outdoor_value_biases_the_rate_upwards(self):
        for r in DATA['decay']:
            self.assertGreater(r['wrong'][0], r['log'][0] + 0.05, r)
            self.assertEqual(r['wrong'][3], 0)

    def test_the_three_parameter_fit_scatters_on_a_short_record(self):
        r = {(x['n'], x['w']): x for x in DATA['decay']}
        short, long_ = r[(0.5, 1.0)]['free'], r[(0.5, 4.0)]['free']
        self.assertGreater(short[2] - short[1], 5 * (long_[2] - long_[1]))
        self.assertGreater(short[2], 1.0)
        self.assertLess(short[1], -0.9)

    def test_steady_inverse_error_formula(self):
        for r in DATA['inverse']:
            self.assertAlmostEqual(r['plus'], 50.0 / (r['dc'] - 50.0), places=12)
            self.assertAlmostEqual(r['minus'], -50.0 / (r['dc'] + 50.0), places=12)
        self.assertAlmostEqual(DATA['inverse'][-1]['plus'], 2.0, places=9)


class Infiltration(unittest.TestCase):
    def test_stack_pressure_against_the_formula_of_the_source(self):
        i = DATA['infil']
        self.assertAlmostEqual(i['dp'] / i['wiki'], 1.0, delta=2e-3)
        self.assertAlmostEqual(vent.G0 / psychro.R_A, 0.03416, places=5)

    def test_mass_balance_and_neutral_plane(self):
        t_in, t_out, h, n = 293.15, 273.15, 3.0, 0.65
        c = vent.leak_coefficient(5.0, 120.0, n)
        q, zn, dp0 = vent.one_zone_stack(c, c, h, t_in, t_out, n)
        rho_o, rho_i = 101325.0 / (psychro.R_A * t_out), 101325.0 / (psychro.R_A * t_in)
        q_out = c * (dp0 + (rho_o - rho_i) * vent.G0 * h) ** n
        self.assertAlmostEqual(rho_o * q, rho_i * q_out, places=12)
        self.assertAlmostEqual(zn, 1.42, places=2)
        self.assertLess(vent.one_zone_stack(3 * c, c, h, t_in, t_out, n)[1], zn)
        self.assertGreater(vent.one_zone_stack(c, 3 * c, h, t_in, t_out, n)[1], zn)

    def test_same_ach50_gives_very_different_natural_rates(self):
        exp = {r['n']: r for r in DATA['infil']['exp']}
        self.assertGreater(exp[0.5]['ach'], exp[0.65]['ach'])
        self.assertGreater(exp[0.65]['ach'], exp[1.0]['ach'])
        self.assertAlmostEqual(exp[0.5]['ach'] / exp[1.0]['ach'], 6.2, places=1)
        c = vent.leak_coefficient(5.0, 120.0, 0.65)
        self.assertAlmostEqual(2 * c * 50.0 ** 0.65 * 3600 / 120.0, 5.0, places=9)

    def test_natural_rate_grows_with_the_temperature_difference(self):
        a = [r['ach'] for r in DATA['infil']['dt']]
        self.assertEqual(a, sorted(a))
        self.assertAlmostEqual(a[3] / a[2], 1.25, delta=0.01)


class TwoRooms(unittest.TestCase):
    def test_wall_partition_conductance(self):
        self.assertAlmostEqual(DATA['u_part'], 1.677, places=3)
        self.assertAlmostEqual(DATA['g12'], 25.16, places=2)

    def test_eigenvalues_are_real_negative_and_limits_hold(self):
        eig = DATA['eig']
        lim = DATA['limits']
        self.assertAlmostEqual(eig[0]['tau_long'], lim['t2'], places=9)
        self.assertAlmostEqual(eig[0]['tau_short'], lim['t1'], places=9)
        self.assertAlmostEqual(eig[-1]['tau_long'] / lim['lumped'], 1.0, delta=1e-3)
        self.assertAlmostEqual(eig[-1]['tau_short'] / lim['fast'], 1.0, delta=1e-2)
        for r in eig:
            self.assertGreater(r['tau_long'], r['tau_short'])
        longs = [r['tau_long'] for r in eig]
        self.assertEqual(longs, sorted(longs, reverse=True))

    def test_random_search_finds_no_counterexample(self):
        self.assertEqual(DATA['scan'], {'long_below_lumped': 0, 'long_above_max': 0, 'short_above_min': 0, 'not_monotone': 0})
        small = vent.scan_two_room_bounds(300, 11, 100)
        self.assertEqual(sum(small.values()), 0)

    def test_exact_response_against_rk4_and_initial_and_final_states(self):
        self.assertLess(DATA['rk4'], 1e-9)
        a = vent.two_room_matrix(fig.C1, fig.C2, fig.G1O, fig.G2O, DATA['g12'])
        b = [fig.HEATER / fig.C1, 0.0]
        x0, xss = vent.affine_response(a, b, [3.0, 1.0], 0.0)
        self.assertAlmostEqual(x0[0], 3.0, places=9)
        self.assertAlmostEqual(x0[1], 1.0, places=9)
        x, _ = vent.affine_response(a, b, [0.0, 0.0], 1e7)
        self.assertAlmostEqual(x[0], xss[0], places=6)
        residual = [sum(a[i][j] * xss[j] for j in range(2)) + b[i] for i in range(2)]
        self.assertLess(max(abs(r) for r in residual), 1e-12)

    def test_one_room_model_misses_the_heated_room_and_the_other(self):
        rows = {r['t']: r for r in DATA['steps']}
        self.assertAlmostEqual(rows[1.0]['t1'] / rows[1.0]['lumped'], 2.3, places=1)
        self.assertAlmostEqual(rows[1.0]['lumped'] / rows[1.0]['t2'], 14.0, delta=0.5)
        self.assertAlmostEqual(DATA['lumped_ss'], 11.11, places=2)
        self.assertGreater(DATA['xss'][0], DATA['lumped_ss'])
        self.assertLess(DATA['xss'][1], DATA['lumped_ss'])

    def test_reversing_the_air_flow_keeps_the_heated_room_and_the_time_constants(self):
        rows = {(r['heater'], r['dir']): r for r in DATA['flow']}
        for heater, other in (('室 1', 't2'), ('室 2', 't1')):
            f, r = rows[(heater, 1)], rows[(heater, -1)]
            own = 't1' if heater == '室 1' else 't2'
            self.assertAlmostEqual(f[own], r[own], places=12)
            self.assertNotAlmostEqual(f[other], r[other], places=1)
            self.assertAlmostEqual(f['tau_long'], r['tau_long'], places=12)
            self.assertAlmostEqual(f['tau_short'], r['tau_short'], places=12)
        a, b = (vent.two_room_matrix(fig.C1, fig.C2, fig.G1O, fig.G2O, DATA['g12'], DATA['rcq'], d) for d in (1, -1))
        self.assertEqual((a[0][0], a[1][1]), (b[0][0], b[1][1]))
        self.assertAlmostEqual(a[0][1] * a[1][0], b[0][1] * b[1][0], places=20)
        self.assertNotAlmostEqual(a[0][1], b[0][1], places=12)
        self.assertAlmostEqual(a[0][1], DATA['g12'] / fig.C1, places=15)           # forward: no air from room 2 to room 1, so A_12 = G_12/C_1
        self.assertAlmostEqual(b[1][0], DATA['g12'] / fig.C2, places=15)           # reverse: no air from room 1 to room 2
        self.assertAlmostEqual(DATA['rcq'], 26.0, places=1)

    def test_series_flow_and_exchange(self):
        s = {r['src']: r for r in DATA['series']}
        self.assertAlmostEqual(s[1]['c1'], s[1]['c2'], places=9)
        self.assertAlmostEqual(s[2]['c1'], 0.0, places=9)
        self.assertAlmostEqual(s[2]['c2'], s[2]['lumped'], places=9)
        ex = DATA['exchange']
        self.assertAlmostEqual(ex[0]['c1'], 1200.0, places=6)
        self.assertAlmostEqual(ex[-1]['c1'], 605.0, delta=0.5)
        self.assertAlmostEqual(ex[-1]['c2'], 595.0, delta=0.5)
        for r in ex:
            self.assertAlmostEqual(r['tau_long'], 2.0, places=9)
            self.assertAlmostEqual(r['c1'] + r['c2'], 1200.0, places=6)          # the sum is fixed in this symmetric layout
        self.assertEqual([r['c1'] for r in ex], sorted((r['c1'] for r in ex), reverse=True))


class Network(unittest.TestCase):
    def test_every_room_balances_and_the_cases_mirror_each_other(self):
        for r in DATA['network']:
            self.assertLessEqual(r['it'], 8)
        n = {r['name']: r for r in DATA['network']}
        a, b = n['排気 100 m³/h を室 2 に'], n['排気 100 m³/h を室 1 に']
        self.assertAlmostEqual(a['door'], -b['door'], places=6)
        self.assertAlmostEqual(a['p1'], b['p2'], places=9)
        self.assertGreater(a['door'], 0.0)
        self.assertLess(b['door'], 0.0)
        cl =vent.leak_coefficient(5.0, 60.0, 0.65, 1)
        for name, s, e in fig.NET_CASES:
            s_, e_ = tuple(v / 3600 for v in s), tuple(v / 3600 for v in e)
            net = vent.two_room_network(s_, e_, cl, cl, 0.05)
            self.assertAlmostEqual(s_[0] - e_[0] - net['q_leak1'] - net['q_door'], 0.0, places=11)
            self.assertAlmostEqual(s_[1] - e_[1] + net['q_door'] - net['q_leak2'], 0.0, places=11)

    def test_co2_of_the_network_and_the_one_room_value(self):
        n = {r['name']: r for r in DATA['network']}
        self.assertAlmostEqual(n['排気 100 m³/h を室 1 に']['c2'], 420.0, places=6)
        self.assertAlmostEqual(n['排気 100 m³/h を室 1 に']['c1'], 780.0, places=6)
        self.assertGreater(n['排気 100 m³/h を室 2 に']['c1'], 1100.0)
        for r in DATA['network']:
            self.assertAlmostEqual(r['lumped'], 780.0, places=6)
        # CO2 mass balance of the whole system: generation = flow out of the system x (C - C_out)
        net = vent.two_room_network((0.0, 0.0), (0.0, 100 / 3600.0), vent.leak_coefficient(5.0, 60.0, 0.65, 1), vent.leak_coefficient(5.0, 60.0, 0.65, 1), 0.05)
        c = vent.co2_network_steady(net, (0.0, 0.0), (0.0, 100 / 3600.0), fig.GEN, 0.0)
        out = (c[1] - vent.C_OUT) * 100 / 3600.0 + max(net['q_leak1'], 0) * (c[0] - vent.C_OUT) + max(net['q_leak2'], 0) * (c[1] - vent.C_OUT)
        self.assertAlmostEqual(out * 1e-6, fig.GEN, places=12)

    def test_the_power_law_regularisation_is_continuous(self):
        for n in (0.5, 0.65):
            lo, hi = vent.power_flow(1.0, 1e-3 * (1 - 1e-9), n), vent.power_flow(1.0, 1e-3, n)
            self.assertAlmostEqual(lo, hi, places=9)
            self.assertAlmostEqual(vent.power_flow(2.0, -4.0, 0.5), -4.0)


class PageNumbers(unittest.TestCase):
    def test_every_table_row_and_number_of_the_pages_is_in_the_pages(self):
        for page in PAGES:
            self.assertTrue(page.is_file(), page)
        texts = ''.join(p.read_text(encoding='utf-8') for p in PAGES)
        claims = fig.CLAIMS({'rows': fig.all_rows(DATA)})
        self.assertGreater(len(claims), 80)
        self.assertEqual(build_figures.missing_claims(claims, texts), [])


# --- 確かめる問い（book/deep-dive/hvac/exercises/vent.md） -----------------------------------------------------

EXERCISES = ROOT / 'book/deep-dive/hvac/exercises/vent.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L2-15-1')
def _():
    q = vent.flow_from_ach(0.8, 90.0)
    gen = 3 * 0.005e-3
    css = vent.co2_steady(q, gen)
    qn = gen / 580e-6
    c3 = vent.co2_at(3 * 3600.0, 420.0, q, 90.0, gen)
    must = [q * 3600, q, css, 1.0 / 0.8, c3, qn * 3600, qn * 3600 / 90.0]
    return must + [gen, 7.5e-4, css - 420.0, -2.4, math.exp(-2.4), 580e-6, 580.0, qn, 93.10, 1.5e-5], must


@check('L2-15-2')
def _():
    ts, cs = vent.synth_decay(1.0, 1200.0, 420.0, 2.0, 5.0, 20.0, 1)
    a = vent.fit_log(ts, cs, 420.0)
    b = vent.fit_log(ts, cs, 480.0)
    n3, base = vent.fit_3param(ts, cs)
    must = [a, 100 * (a - 1.0), b, 100 * (b / a - 1.0), 100 * (b - 1.0), n3, base, 100 * (n3 - 1.0)]
    return must, must


@check('L2-15-3')
def _():
    out = []
    for phi in (0.5, 0.9):
        l = vent.vent_loads(vent.flow_from_ach(1.0, 120.0), 22.0, phi, 26.0, 0.5)
        out += [l['sensible'], l['latent'], l['total']]
    return out, out


@check('L2-16-1')
def _():
    a = vent.two_room_matrix(2e6, 2e6, 50.0, 50.0, 50.0)
    l1, l2 = vent.eig2(a)
    th = vent.solve_linear(a, [-1000.0 / 2e6, 0.0])
    must = [-1 / l1 / 3600, -1 / l2 / 3600, th[0], th[1]]
    return must + [5e-5, 2.5e-5, 7.5e-5, -5e-5, l1, l2, -l1, -l2, 4e6, 100.0, 4e6 / 100.0 / 3600, 4e6 / 100.0], must


@check('L2-16-2')
def _():
    q, gen = 0.01, 2 * 0.005e-3
    a = vent.co2_series_matrix(60.0, 90.0, q)
    out = []
    for g1, g2 in ((gen, 0.0), (0.0, gen)):
        out += vent.solve_linear(a, [-g1 / 60.0 * 1e6, -g2 / 90.0 * 1e6])
    l1, l2 = vent.eig2(a)
    must = [out[0], out[2], out[3], -1 / l1 / 3600, -1 / l2 / 3600, 1e-5 / q * 1e6]
    return out + must + [90 / 0.01, 60 / 0.01, 1e-5], must


@check('L2-16-3')
def _():
    out = []
    for d in (1, -1):
        out += vent.solve_linear(vent.two_room_matrix(1e6, 1e6, 50.0, 50.0, 20.0, 30.0, d), [-1000.0 / 1e6, 0.0])
    out += vent.solve_linear(vent.two_room_matrix(1e6, 1e6, 50.0, 50.0, 20.0), [-1000.0 / 1e6, 0.0])
    return out, out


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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）vent'))
        self.assertEqual(set(self.problems), set(self.ans))
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
            if '実行' in ks:
                self.assertRegex(body, r'vent\.[a-z_0-9]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')
        for page in ('L2-15', 'L2-16'):
            n = sum(1 for p in self.problems if p.startswith(page + '-'))
            self.assertTrue(2 <= n <= 3, f'{page}: {n}')
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        self.assertIn('数値の出どころ', self.text)

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for pid, (kinds, body) in self.problems.items():
            given = {t.lstrip('-') for t in tokens(body)}
            got = [t for t in tokens(self.ans[pid]) if significant(t) and t.lstrip('-') not in given]
            values, _ = CHECKS[pid]()
            for t in got:
                self.assertTrue(any(matches(t, v) for v in values), f'{pid}: 解答の数字 {t} に対応する計算が無い')
            verified += len(set(got))
        self.assertGreater(verified, 40)
        self.assertEqual(set(CHECKS), set(self.problems))

    def test_every_headline_value_is_written_in_the_answer(self):
        for pid in self.problems:
            _, must = CHECKS[pid]()
            toks = tokens(self.ans[pid])
            for v in must:
                self.assertTrue(any(matches(t, v) for t in toks), f'{pid}: 計算した値 {v!r} が解答に書かれていない')

    def test_entry_row(self):
        index = (ROOT / 'book/deep-dive/hvac/index.md').read_text(encoding='utf-8')
        row = re.search(r'\[exercises/vent\.md\]\(exercises/vent\.md\) \| [^|]+\| (\d+) \|', index)
        self.assertTrue(row)
        self.assertEqual(int(row.group(1)), len(self.problems))

    def test_links_exist(self):
        for target in re.findall(r'\]\((\.\./[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    unittest.main()
