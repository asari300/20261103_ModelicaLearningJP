"""熱流体・設備の物理の掘り下げ資料の壁体と熱伝達（S220、L1-6・L2-12・L2-13）の試験。標準ライブラリだけ、omc も通信も呼ばない。

見るもの:
- src/Python/hvac/envelope.py の性質（U が層の順序によらないこと、[Wikipedia の例] の再現、陽解法の安定の限界、RC の次数、周波数領域と時間領域の一致、
  半無限体の式、放射の線形化の恒等式、有効放射率と放射の連立方程式の一致、表面温度の反復）
- ページが書いた数字が実験の出力と一致すること（表の行と本文の数字。scripts/build_figures.py の CLAIMS と同じ検査）
- 確かめる問い（book/deep-dive/hvac/exercises/envelope.md）の形と、解答の数字が計算と一致すること（後半）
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
import envelope as ev  # noqa: E402
import fig_hvac_envelope as fig  # noqa: E402
import build_figures  # noqa: E402

PAGES = [ROOT / p for p in fig.CHAPTERS]
DATA = fig.data()


class Wall(unittest.TestCase):
    def test_u_does_not_depend_on_the_order_and_adds_resistances(self):
        a, b = ev.wall('inside'), ev.wall('outside')
        self.assertLess(abs(ev.u_value(a) - ev.u_value(b)), 1e-15)
        self.assertAlmostEqual(ev.r_total(a), 0.04 + 0.15 / 1.4 + 0.05 / 0.03 + 0.0125 / 0.16 + 0.13, places=12)
        self.assertAlmostEqual(ev.u_value(a), 0.4946, places=4)

    def test_wikipedia_example_is_reproduced(self):
        layers = [{'d': 0.10, 'k': 0.77}, {'d': 0.05, 'k': 0.04}, {'d': 0.10, 'k': 1.13}]
        self.assertAlmostEqual(ev.r_total(layers), 1.64, delta=0.005)
        self.assertAlmostEqual(ev.u_value(layers), 0.61, delta=0.005)

    def test_profile_is_monotone_and_ends_at_the_air_temperatures(self):
        for order in ('inside', 'outside'):
            p = ev.profile(ev.wall(order), 273.15, 293.15)
            self.assertAlmostEqual(p[0], 273.15)
            self.assertAlmostEqual(p[-1], 293.15, places=9)
            self.assertEqual(p, sorted(p))
        dew = DATA['l16']['dew']
        self.assertAlmostEqual(dew - 273.15, 9.27, places=2)
        self.assertLess(ev.profile(ev.wall('inside'), 273.15, 293.15)[2], dew)
        self.assertGreater(ev.profile(ev.wall('outside'), 273.15, 293.15)[2], dew)
        self.assertLess(DATA['l16']['window_surface'], dew)

    def test_envelope_g_is_of_the_order_of_chapter_10(self):
        s = DATA['l16']
        self.assertAlmostEqual(s['g'], 100.8, places=1)
        window = [p for p in s['parts'] if p[0] == 'window'][0]
        self.assertAlmostEqual(window[1] * window[2] / s['g'], 0.45, places=2)
        self.assertAlmostEqual(s['capacity'] * 90 / 1e6, 26.6, places=1)

    def test_thickness_follows_one_over_r0_plus_d_over_k(self):
        r0 = ev.r_total(ev.wall('inside')) - 0.05 / 0.03
        self.assertAlmostEqual(r0, 0.355, places=3)
        for r in DATA['l16']['thickness']:
            self.assertAlmostEqual(r['u'], 1.0 / (r0 + r['d'] / 0.03), places=12)
        ratio = [r['ratio'] for r in DATA['l16']['thickness']]
        self.assertEqual(ratio, sorted(ratio, reverse=True))
        self.assertGreater(DATA['l16']['thickness'][3]['u'] / DATA['l16']['thickness'][2]['u'], 0.5)


class Explicit(unittest.TestCase):
    def test_stability_limit_without_a_film(self):
        self.assertAlmostEqual(ev.critical_fo(20, 0.0), 0.5, places=9)
        self.assertLess(abs(ev.explicit_run(20, 0.4, 0.0, 300) - 1.0), 1e-6)
        self.assertGreater(ev.explicit_run(20, 0.52, 0.0, 300), 10.0)
        self.assertAlmostEqual(ev.explicit_run(20, 0.52, 0.0, 300), 1e-8 * 1.08 ** 300, delta=1e-8 * 1.08 ** 300 * 0.01)

    def test_a_film_lowers_the_limit_below_one_half(self):
        for bi in (0.5, 1.0, 2.0, 5.0):
            crit = ev.critical_fo(20, bi)
            self.assertLess(crit, 0.5)
            self.assertGreaterEqual(crit, 1 / (2 * (1 + bi)))
            self.assertLessEqual(crit, 1 / (1 + bi))
        self.assertLess(ev.explicit_run(20, 0.3, 2.0, 3000), 1.0)
        self.assertGreater(ev.explicit_run(20, 0.4, 2.0, 300), 1e10)
        crit = ev.critical_fo(20, 2.0)
        self.assertLess(ev.explicit_run(20, 0.98 * crit, 2.0, 3000), 1.0)
        self.assertGreater(ev.explicit_run(20, 1.02 * crit, 2.0, 3000), 1e10)

    def test_dt_limits(self):
        for r in DATA['dt']:
            self.assertAlmostEqual(r['dt'], r['fo'] * r['dx'] ** 2 / r['alpha'], places=9)
            self.assertLess(r['dt'], 100.0)


class Rc(unittest.TestCase):
    def test_resistances_sum_to_r_total_for_every_m(self):
        for m in (1, 2, 5, 16):
            caps, rs, r_out, r_in = ev.cells(ev.wall('inside'), m)
            self.assertAlmostEqual(r_out + sum(rs) + r_in, ev.r_total(ev.wall('inside')), places=12)
            self.assertAlmostEqual(sum(caps), ev.areal_capacity(ev.wall('inside')), places=6)

    def test_steady_limit_is_u(self):
        w = ev.wall('inside')
        for m in (1, 3):
            q_rc, _ = ev.rc_response(w, m, 1e-12)
            self.assertAlmostEqual(q_rc.real, ev.u_value(w), places=9)
        q_ex, q_ex_out = ev.exact_response(w, 0)
        self.assertAlmostEqual(q_ex.real, ev.u_value(w), places=12)
        self.assertAlmostEqual(q_ex_out.real, ev.u_value(w), places=12)

    def test_second_order_convergence_at_24_h_and_at_1_h_for_fine_cells(self):
        for key in ('conv24', 'conv1'):
            for r in DATA[key]['rows'][-2:]:
                self.assertTrue(1.9 < r['o_dec'] < 2.1 and 1.9 < r['o_lag'] < 2.1, (key, r))
        for r in DATA['conv24']['rows'][3:]:
            self.assertTrue(1.9 < r['o_dec'] < 2.1, r)
        self.assertAlmostEqual(DATA['conv1']['rows'][0]['dec'] / DATA['conv1']['exact_dec'], 3.79, places=2)

    def test_one_hour_errors_change_sign_and_do_not_decrease_monotonically(self):
        e = [r['e_dec'] for r in DATA['conv1']['rows']]
        self.assertGreater(e[1], 0)
        self.assertLess(e[2], 0)
        self.assertGreater(abs(e[2]), abs(e[1]))

    def test_time_domain_agrees_with_the_frequency_domain(self):
        for r in DATA['td']:
            self.assertLess(r['rel'], 2e-4, r)

    def test_thick_slab_matches_the_semi_infinite_attenuation(self):
        t = DATA['thick']
        self.assertAlmostEqual(t['q'] / t['approx'], 1.0, places=3)
        self.assertAlmostEqual(t['delta'], 0.143, places=3)
        amp, lag = ev.semi_infinite_amplitude(1.4 / (2240 * 840), 2 * math.pi / 86400, 0.15)
        self.assertAlmostEqual(amp, 0.3504, places=4)
        self.assertAlmostEqual(lag / (2 * math.pi / 86400) / 3600, 4.005, places=3)

    def test_insulation_position_changes_the_dynamics_but_not_u(self):
        rows = {r['period']: r for r in DATA['position']}
        for period, r in rows.items():
            self.assertLess(r['outside'][0], r['inside'][0], period)
        self.assertGreater(rows[86400.0]['outside'][1], rows[86400.0]['inside'][1])
        self.assertLess(rows[3600.0]['outside'][1], rows[3600.0]['inside'][1])
        self.assertAlmostEqual(rows[86400.0]['inside'][0], 0.5327, places=4)


class Radiation(unittest.TestCase):
    def test_sigma_from_defining_constants(self):
        self.assertAlmostEqual(ev.SIGMA / 5.670374419e-8, 1.0, places=9)

    def test_linearization_identity(self):
        for dt in (1.0, 10.0, 100.0, 200.0):
            tr = 293.15
            ts = tr + dt
            exact = ev.h_rad_exact(0.9, ts, tr)
            lin = ev.h_rad_lin(0.9, 0.5 * (ts + tr))
            self.assertAlmostEqual(exact / lin, 1.0 + (dt / (ts + tr)) ** 2, places=12)
            self.assertAlmostEqual(0.9 * ev.SIGMA * (ts ** 4 - tr ** 4) / dt, exact, places=9)

    def test_error_orders(self):
        rows = {r['dt']: r for r in DATA['rad']}
        self.assertAlmostEqual(rows[10.0]['err_m'] / rows[5.0]['err_m'], 4.0, delta=0.1)      # mean temperature: second order
        self.assertAlmostEqual(rows[10.0]['err_r'] / rows[5.0]['err_r'], 2.0, delta=0.06)       # room temperature: first order

    def test_effective_emissivity(self):
        for r in DATA['emis']:
            self.assertAlmostEqual(r['eff'], r['solve'], places=12)
        self.assertAlmostEqual(ev.eff_emissivity_two_surfaces(0.7, 0.4, 1.0), 1 / (1 / 0.7 + 1 / 0.4 - 1), places=12)
        self.assertAlmostEqual(ev.eff_emissivity_two_surfaces(0.9, 0.5, 1e-9), 0.9, places=6)
        self.assertLess(ev.eff_emissivity_two_surfaces(0.9, 0.2, 0.01), 0.9 * 0.97)


class Convection(unittest.TestCase):
    def test_buildings_formulas(self):
        self.assertAlmostEqual(ev.h_nat_wall(1.0), 1.3)
        self.assertAlmostEqual(ev.h_nat_wall((3 / 1.3) ** 3), 3.0, places=12)
        self.assertAlmostEqual(ev.h_forced_ext(3.0, 10.0), 2.537 * 1.52 * math.sqrt(4 * 3.0 / math.sqrt(10.0)), places=9)

    def test_inner_surface_iteration_is_consistent(self):
        rr = ev.r_total(ev.wall('inside')) - ev.RSI
        ts, h, u = ev.inner_surface(rr, 293.15, 273.15, 0.9, 'natural')
        hc = ev.h_nat_wall(293.15 - ts)
        self.assertAlmostEqual(h, hc + ev.h_rad_exact(0.9, ts, 293.15), places=9)
        self.assertAlmostEqual(293.15 - ts, u * 20.0 / h, places=9)
        std = ev.inner_surface(rr, 293.15, 273.15, 0.9, 'standard')
        self.assertAlmostEqual(std[2], ev.u_value(ev.wall('inside')), places=12)

    def test_prose_numbers_of_l213(self):
        rows = {r['label']: r for r in DATA['surface']}
        self.assertAlmostEqual(rows['wall']['natural'][2] / rows['wall']['standard'][2] - 1, -0.011, places=3)
        self.assertAlmostEqual(rows['wall']['fixed'][2] / rows['wall']['standard'][2] - 1, 0.003, places=3)
        self.assertAlmostEqual(rows['window_lowe']['natural'][2] / rows['window_lowe']['standard'][2] - 1, -0.422, places=3)
        self.assertLess(rows['window_lowe']['natural'][0], rows['window']['natural'][0])        # a lower U with a colder inner surface
        self.assertAlmostEqual(1.0 / (0.006 + 0.04 + 1 / 3.0), 2.64, places=2)
        outer = DATA['outer'][0]
        self.assertLess(max(r['ho'] for r in outer), 25.0)
        self.assertAlmostEqual(outer[0]['wall'] / DATA['outer'][1]['wall'] - 1, -0.037, places=3)
        self.assertAlmostEqual(outer[0]['window'] / DATA['outer'][1]['window'] - 1, -0.305, places=3)
        ops = DATA['operative'][0]
        self.assertAlmostEqual(293.15 - ops[1]['to'], 1.16, places=2)
        hc = ev.h_nat_wall(293.15 - (rows['wall']['natural'][0] + 273.15))
        self.assertAlmostEqual(hc, 1.483, places=3)
        self.assertAlmostEqual(4 * 0.9 * ev.SIGMA * 20 ** 3, 1.63e-3, places=5)


class PageNumbers(unittest.TestCase):
    def test_every_table_row_and_number_of_the_pages_is_in_the_pages(self):
        for page in PAGES:
            self.assertTrue(page.is_file(), page)
        texts = ''.join(p.read_text(encoding='utf-8') for p in PAGES)
        claims = fig.CLAIMS({'rows': fig.all_rows(DATA)})
        self.assertGreater(len(claims), 80)
        self.assertEqual(build_figures.missing_claims(claims, texts), [])


# --- 確かめる問い（book/deep-dive/hvac/exercises/envelope.md） -----------------------------------------------------

EXERCISES = ROOT / 'book/deep-dive/hvac/exercises/envelope.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L1-6-1')
def _():
    r = [0.1 / 0.8, 0.04 / 0.04, 0.012 / 0.2]
    rt = 0.04 + sum(r) + 0.13
    u = 1 / rt
    q = u * 20
    return [*r, sum(r), 0.17, rt, u, q, q * 25, q * 0.13, 20 - q * 0.13]


@check('L1-6-2')
def _():
    out = []
    for order in ('inside', 'outside'):
        w = ev.wall(order, d_ins=0.08)
        out += [ev.u_value(w), ev.profile(w, 273.15, 293.15)[2] - 273.15]
    return out + [9.27]


@check('L1-6-3')
def _():
    a, b = (ev.u_value(ev.wall('inside', d_ins=d)) for d in (0.02, 0.04))
    return [a, b, b / a, 0.355, 0.548]


@check('L2-12-1')
def _():
    alpha = 1.4 / (2240 * 840)
    bi = 7.69 * 0.02 / 1.4
    fo = 1 / (2 * (1 + bi))
    # S224: the real limit of the 20-cell grid at this Bi (the safe-side value above is lower)
    fo_real = ev.critical_fo(20, bi)
    return [alpha, 0.02, 0.5 * 0.02 ** 2 / alpha, bi, fo, fo * 0.02 ** 2 / alpha, fo_real, fo_real * 0.02 ** 2 / alpha]


@check('L2-12-2')
def _():
    om = 2 * math.pi / 43200
    w = ev.wall('inside')
    u = ev.u_value(w)
    qx, _ = ev.exact_response(w, om)
    out = [abs(qx) / u, ev.lag_hours(qx, om)]
    errs = {}
    for m in (4, 8):
        q, _ = ev.rc_response(w, m, om)
        errs[m] = abs(q) / abs(qx) - 1
        out += [abs(q) / u, 100 * errs[m]]
    return out + [abs(100 * errs[4]), abs(100 * errs[8]), math.log2(errs[4] / errs[8])]


@check('L2-12-3')
def _():
    om = 2 * math.pi / 3600
    w = ev.wall('inside')
    qx, _ = ev.exact_response(w, om)
    k, rho, cp = ev.MATERIALS['concrete']
    out = [100 * math.sqrt(2 * (k / (rho * cp)) / om)]
    for m in (2, 4):
        q, _ = ev.rc_response(w, m, om)
        out.append(100 * (abs(q) / abs(qx) - 1))
    return out


@check('L2-13-1')
def _():
    eps, ts, tr, s = 0.85, 303.15, 293.15, 5.670374e-8
    ex = eps * s * (ts + tr) * (ts ** 2 + tr ** 2)
    lin = 4 * eps * s * 298.15 ** 3
    x = (10 / (ts + tr)) ** 2
    return [ex, lin, 100 * (lin / ex - 1), 10, ts + tr, x, ex / lin - 1]


@check('L2-13-2')
def _():
    out = []
    for ar in (1.0, 0.1, 0.01):
        out.append(ev.eff_emissivity_two_surfaces(0.9, 0.1, ar))
    ar = 0.1
    out.append(ev.radiosity_net_flux(0.9, 0.1, ar, 1.0, 303.15, 293.15) / (ar * ev.SIGMA * (303.15 ** 4 - 293.15 ** 4)))
    out.append(100 * (1 - out[2] / 0.9))
    return out


@check('L2-13-3')
def _():
    out = []
    for d in (1, 5):
        out += [ev.h_nat_wall(d), ev.h_nat_wall(d) / 3]
    return out + [(3 / 1.3) ** 3, ev.h_nat_wall(1.49)]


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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）envelope'))
        self.assertEqual(set(self.problems), set(self.ans))
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
            if '実行' in ks:
                self.assertRegex(body, r'envelope\.[a-z_]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')
        for page in ('L1-6', 'L2-12', 'L2-13'):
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
        self.assertGreater(verified, 40)
        self.assertEqual(set(CHECKS), set(self.problems))

    def test_entry_row(self):
        index = (ROOT / 'book/deep-dive/hvac/index.md').read_text(encoding='utf-8')
        row = re.search(r'\[exercises/envelope\.md\]\(exercises/envelope\.md\) \| [^|]+\| (\d+) \|', index)
        self.assertTrue(row)
        self.assertEqual(int(row.group(1)), len(self.problems))

    def test_links_exist(self):
        for target in re.findall(r'\]\((\.\./[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    unittest.main()
