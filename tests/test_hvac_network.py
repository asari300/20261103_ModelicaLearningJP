"""熱流体・設備の物理の掘り下げ資料（hvac）の配管網と弁のページ L2-4・L2-5・L3-3 の実験の性質と、ページの数字の一致（S226）。標準ライブラリだけ、通信しない。

実験は src/Python/hvac/network.py、図と表は src/Python/figures/fig_hvac_network.py。omc は呼ばない:
omc の結果は data/hvac-network-omc/ の CSV と messages.txt（src/Modelica/hvac-experiments/network/refresh_hvac_network.py が手元の omc 1.28.0-dev.beta.2 で書いた）を読み、
Python の計算と突き合わせる。確かめる問い（book/deep-dive/hvac/exercises/network.md）の解答の数字も、ここで計算し直して照合する。
`python3 tests/test_hvac_network.py --dump` は、各問いの値を表示する。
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

import fig_hvac_network as fig  # noqa: E402
import network as nw  # noqa: E402
import pumpfan as pf  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
OMC = ROOT / 'data/hvac-network-omc'
PAGES = ('l2-4-pipe-network.md', 'l2-5-control-valve.md', 'l3-3-network-pressure.md')


def omc_rows(name):
    with (OMC / name).open(newline='') as f:
        return list(csv.DictReader(f))


def read(path):
    return Path(path).read_text(encoding='utf-8')


class Branches(unittest.TestCase):
    def test_parallel_flows_follow_the_square_root_of_the_resistance(self):
        r = nw.design_resistances('pump')
        flows, dp = nw.solve_source('pump', 1.0, None)
        for m, rr in zip(flows, r):
            self.assertAlmostEqual(rr * m * m, dp, delta=1e-6 * dp)             # the same dp on every branch
        self.assertAlmostEqual(sum(nw.ideal_split([1.0, 4.0, 9.0])), 1.0, places=12)
        self.assertAlmostEqual(nw.ideal_split([1.0, 4.0, 9.0])[0] / nw.ideal_split([1.0, 4.0, 9.0])[1], 2.0, places=12)
        ideal = nw.ideal_split(r)
        for m, w in zip(flows, ideal):
            self.assertAlmostEqual(m / sum(flows), w, places=3)                 # R built from the operating point: the split is the ideal one

    def test_pipe_matches_chapter_09_with_the_textbook_roughness_term(self):
        self.assertAlmostEqual(nw.pipe_dp(10.0, 10.0, rough_coeff=nw.ROUGH_37) / pf.pipe_dp(10.0), 1.0, places=9)
        self.assertGreater(abs(nw.pipe_dp(10.0, 10.0) / pf.pipe_dp(10.0) - 1.0), 1e-4)       # the MSL 0.27 differs

    def test_throttling_branch_1_with_three_sources(self):
        full_p, _ = nw.solve_source('pressure', 1.0, dp_set=42400.0)
        full_q, dp_full = nw.solve_source('pump', 1.0)
        main_full, _ = nw.main_pipe_source(1.0)
        for x in (0.5, 0.25, 0.1):
            p, _ = nw.solve_source('pressure', x, dp_set=42400.0)
            q, dp = nw.solve_source('pump', x)
            m, _ = nw.main_pipe_source(x)
            self.assertAlmostEqual(p[1], full_p[1], places=9)                   # constant pressure: the other branches do not change
            self.assertAlmostEqual(p[2], full_p[2], places=9)
            self.assertLess(p[0], full_p[0])
            self.assertGreater(q[1], full_q[1])                                 # a pump curve or a main pipe: they increase
            self.assertGreater(q[2], full_q[2])
            self.assertGreater(m[1], main_full[1])
            self.assertLess(q[0], full_q[0])
            self.assertLess(sum(q), sum(full_q))                                # the total decreases less than for the constant pressure
            self.assertGreater(sum(q) / sum(full_q), sum(p) / sum(full_p))
            self.assertGreater(dp, dp_full)
        a, b = nw.solve_source('pump', 1.0)[0][1], nw.solve_source('pump', 0.25)[0][1]
        self.assertAlmostEqual(b / a - 1.0, 0.2225, places=3)

    def test_the_pump_speed_that_holds_the_header_dp(self):
        for x in (0.5, 0.25, 0.1):
            n = nw.speed_to_hold(42400.0, x)
            flows, dp = nw.solve_source('pump', x, speed=n)
            self.assertAlmostEqual(dp, 42400.0, delta=1.0)
            self.assertLess(n, 1.0)
        self.assertAlmostEqual(nw.speed_to_hold(42400.0, 0.25), 0.821, places=3)

    def test_constant_r_is_not_the_colebrook_resistance(self):
        r_const = nw.design_resistances('pump')
        a = nw.solve_source('pump', 0.25)[0]
        b = nw.solve_source('pump', 0.25, r_const=r_const)[0]
        diffs = [(y / x - 1.0) * 100 for x, y in zip(a, b)]
        self.assertGreater(max(abs(d) for d in diffs), 0.5)
        self.assertLess(max(abs(d) for d in diffs), 3.0)


class HardyCross(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = nw.reference_solution()
        cls.q0 = nw.initial_flows((0.0, 0.0))

    def test_the_initial_flows_satisfy_continuity_and_the_solution_too(self):
        self.assertLess(nw.continuity_error(self.q0), 1e-12)
        self.assertLess(nw.continuity_error(self.ref), 1e-9)
        for loop in nw.BASES['two small loops']:
            self.assertLess(abs(nw.loop_head(self.ref, loop)), 1e-9)
        self.assertGreater(abs(nw.loop_head(self.q0, nw.LOOP_I)), 1.0)

    def test_methods_agree_on_the_solution_and_on_the_pressures(self):
        for name, loops in nw.BASES.items():
            for mode in ('sequential', 'simultaneous'):
                q, n = nw.hardy_cross(self.q0, loops, mode, tol=1e-12)
                self.assertTrue(n)
                for a, b in zip(q, self.ref):
                    self.assertAlmostEqual(a, b, places=9, msg=(name, mode))
            q, n = nw.newton_loops(self.q0, loops, tol=1e-13)
            for a, b in zip(q, self.ref):
                self.assertAlmostEqual(a, b, places=9)
        p = nw.pressure_from(self.ref)
        via = sum(nw.PIPES[i][2] * self.ref[i] * abs(self.ref[i]) for i in (3, 4, 5))       # A-D-E-F
        self.assertAlmostEqual(-p['F'], via, places=8)                           # both paths give the same drop: pressures exist up to a constant

    def test_sweeps_depend_on_the_loops_and_the_method(self):
        two, big = nw.BASES['two small loops'], nw.BASES['small loop and outer loop']
        count = {}
        for key, loops in (('two', two), ('big', big)):
            for mode in ('sequential', 'simultaneous'):
                count[key, mode] = nw.hardy_cross(self.q0, loops, mode)[1]
            count[key, 'newton'] = nw.newton_loops(self.q0, loops)[1]
        self.assertEqual((count['two', 'sequential'], count['two', 'simultaneous'], count['two', 'newton']), (13, 23, 5))
        self.assertEqual((count['big', 'sequential'], count['big', 'simultaneous'], count['big', 'newton']), (28, 53, 5))
        self.assertLess(count['two', 'newton'], count['two', 'sequential'])
        self.assertLess(count['two', 'sequential'], count['two', 'simultaneous'])
        self.assertLess(count['two', 'sequential'], count['big', 'sequential'])

    def test_the_tail_ratio_is_the_jacobian_ratio(self):
        for loops, mode in ((nw.BASES['two small loops'], 'sequential'), (nw.BASES['small loop and outer loop'], 'sequential')):
            rec = []
            nw.hardy_cross(self.q0, loops, mode, tol=1e-12, record=rec)
            g = nw.gauss_seidel_factor(self.ref, loops)
            self.assertAlmostEqual(rec[-1] / rec[-2], g, delta=0.01 * g)
        rec = []
        nw.hardy_cross(self.q0, nw.BASES['two small loops'], 'simultaneous', tol=1e-12, record=rec)
        g = nw.gauss_seidel_factor(self.ref, nw.BASES['two small loops'])
        self.assertAlmostEqual(math.sqrt(rec[-1] / rec[-3]), math.sqrt(g), delta=0.01)       # two sweeps shrink by the Jacobi factor squared
        rec = []
        nw.newton_loops(self.q0, nw.BASES['two small loops'], tol=1e-13, record=rec)
        self.assertLess(rec[2], rec[1] ** 2)                                      # quadratic: the error drops faster than its square

    def test_the_factor_two_in_the_denominator_is_the_slope(self):
        two = nw.BASES['two small loops']
        counts = {g: nw.hardy_cross(self.q0, two, 'sequential', limit=200, gain=g)[1] for g in (0.5, 1.0, 1.5, 2.0)}
        self.assertEqual(counts, {0.5: 50, 1.0: 13, 1.5: 34, 2.0: None})

    def test_thirty_initial_guesses_all_converge(self):
        for seed in range(1, 31):
            q0 = nw.sample_initial(seed)
            for loops in nw.BASES.values():
                self.assertTrue(nw.hardy_cross(q0, loops, 'sequential')[1], seed)
                self.assertTrue(nw.newton_loops(q0, loops)[1], seed)


class Valves(unittest.TestCase):
    def test_flow_coefficients(self):
        self.assertAlmostEqual(nw.kv_to_cv_ratio(), 1.156, places=3)
        self.assertAlmostEqual(nw.av_from_kv() / 27.7e-6 - 1.0, 0.0028, places=4)         # MSL Kv2Av is 0.28 % smaller
        self.assertAlmostEqual(nw.av_from_cv() / 24.0e-6 - 1.0, 0.0011, places=4)

    def test_equal_percentage_and_the_installed_characteristic(self):
        self.assertAlmostEqual(nw.rc_equal(1.0, 50.0), 1.0, places=12)
        self.assertAlmostEqual(nw.rc_equal(0.5, 50.0), 50.0 ** -0.5, places=12)
        self.assertAlmostEqual(nw.rc_equal(0.0, 50.0), 0.0, places=12)
        for f in (0.1, 0.3, 0.7):
            self.assertAlmostEqual(nw.installed_fraction(f, 1.0), f, places=12)            # authority 1: the inherent characteristic
            self.assertAlmostEqual(nw.installed_fraction(1.0, 0.3), 1.0, places=12)
            prev = 0.0
            for beta in (1.0, 0.5, 0.3, 0.1):
                q = nw.installed_fraction(f, beta)
                self.assertGreater(q, prev)                                          # a smaller authority lifts the curve
                prev = q
        for beta, want in ((1.0, 50.0), (0.5, 35.4), (0.3, 27.4), (0.1, 15.8)):
            self.assertAlmostEqual(nw.installed_rangeability(50.0, beta), want, places=1)

    def test_the_folklore_has_a_range(self):
        eq = lambda x: nw.rc_equal(x, 50.0)    # noqa: E731
        gap = lambda beta, z, rc=eq: nw.linearity_gap(beta, rc, z)[0]    # noqa: E731
        for z in (0.2, 0.5, 0.8):
            self.assertGreater(gap(0.05, z), 0.2)                                   # a small authority breaks it
        self.assertLess(gap(0.5, 0.2), 0.11)
        self.assertLess(gap(0.3, 0.8), 0.09)
        self.assertGreater(gap(1.0, 0.8), gap(1.0, 0.8, nw.rc_linear))               # the counter-example: a linear valve is better
        for z in (0.2, 0.5):
            self.assertLess(gap(1.0, z), gap(1.0, z, nw.rc_linear))
        for beta in (0.5, 0.3, 0.1, 0.05):
            for z in (0.2, 0.5, 0.8):
                self.assertLess(gap(beta, z), gap(beta, z, nw.rc_linear))             # at these authorities the equal percentage is still closer
        best = {z: min((gap(b / 100.0, z), b / 100.0) for b in range(5, 101, 5))[1] for z in (0.2, 0.5, 0.8)}
        self.assertEqual(best, {0.2: 0.90, 0.5: 0.45, 0.8: 0.25})
        self.assertGreater(nw.linearity_gap(0.3, eq, 0.5, flow_dependent=False)[0], 2 * gap(0.3, 0.5))      # the coil model matters

    def test_the_coil_at_half_the_water_flow(self):
        for z, want in ((0.2, 0.81), (0.8, 0.71)):
            self.assertAlmostEqual(nw.coil_curve(0.5, 1.0, nw.rc_linear, z)[0], want, places=2)


class Expansion(unittest.TestCase):
    def test_water_and_natural_circulation(self):
        self.assertAlmostEqual(nw.expansion_percent(998.3, 971.9), 2.716, places=3)
        self.assertAlmostEqual(nw.volume_ratio(998.3, 971.9), 1.02716, places=5)
        self.assertAlmostEqual(nw.natural_drive(983.3, 971.9, 3.0), 335.387, places=2)
        self.assertAlmostEqual(nw.natural_drive(983.3, 971.9, 6.0), 2 * nw.natural_drive(983.3, 971.9, 3.0), places=9)
        self.assertAlmostEqual(nw.npsh_available(100000.0, 19900.0, 983.3), 8.3066, places=3)
        self.assertLess(nw.npsh_available(8700.0, 47400.0, 971.9), 0.0)


class OmcRecord(unittest.TestCase):
    """手元の omc 1.28.0-dev.beta.2 の結果（記録）と、同じ条件の Python の計算の最大差。omc は呼ばない。"""

    def test_provenance_names_the_versions(self):
        prov = json.loads(read(OMC / 'provenance.json'))
        self.assertIn('1.28.0-dev.beta.2', prov['omc'])
        self.assertEqual((prov['msl'], prov['date']), ('4.1.0', '2026-12-25'))
        self.assertIn('1.27.2', prov['not_run_with'])
        for name in PAGES:
            page = read(DEEP / name)
            for text in ('1.28.0-dev.beta.2', '1.27.2 では未実行', 'MSL 4.1.0'):
                self.assertIn(text, page, name)

    def test_branches_match_python(self):
        rows = omc_rows('branches.csv')
        self.assertEqual(len(rows), 8)
        worst = 0.0
        for r in rows:
            src = 'pressure' if r['model'] == 'BranchesPressure' else 'pump'
            py = nw.solve_source(src, float(r['x']), nw.VALVE, 42400.0)[0]
            om = [float(r[f'm_flow_{i}']) for i in (1, 2, 3)]
            worst = max(worst, max(abs(p / o - 1.0) for p, o in zip(py, om)))
        self.assertLess(worst, 1e-7)               # observed 2.7e-9; the MSL roughness term 0.27 Delta is used in network.pipe_dp

    def test_branches_omc_shows_the_two_kinds_of_source(self):
        rows = omc_rows('branches.csv')
        pressure = {float(r['x']): r for r in rows if r['model'] == 'BranchesPressure'}
        pump = {float(r['x']): r for r in rows if r['model'] == 'BranchesPump'}
        for x in (0.5, 0.25, 0.1):
            self.assertAlmostEqual(float(pressure[x]['m_flow_2']), float(pressure[1.0]['m_flow_2']), places=6)
            self.assertGreater(float(pump[x]['m_flow_2']), float(pump[1.0]['m_flow_2']))

    def test_closed_loop_pressure_reference(self):
        rows = {(r['model'], r['override']): r for r in omc_rows('loops.csv')}
        one = rows['LoopOneReference', 'pRef=100000']
        three = rows['LoopOneReference', 'pRef=300000']
        outlet = rows['LoopOneReferenceOutlet', 'pRef=100000']
        for r in (one, three, outlet):
            self.assertAlmostEqual(float(r['V_flow']), 0.014010444, places=9)            # the flow does not depend on the reference
            self.assertAlmostEqual(float(r['dp_pump']), 91250.4407, places=3)
        self.assertAlmostEqual(float(three['p_pump_in']) - float(one['p_pump_in']), 200000.0, places=3)
        self.assertAlmostEqual(float(outlet['p_pump_out']), 100000.0, places=3)
        py = nw.bisect(lambda v: pf.pump_dp(v, 1.0) - nw.pipe_dp(v * pf.RHO, 10.0), 0.0, 0.03)
        self.assertAlmostEqual(py, float(one['V_flow']), delta=1e-9)                       # the Python loop: pump curve against the 10 m pipe
        two = rows['LoopTwoReferences', 'p1=100000 p2=100000']
        self.assertAlmostEqual(float(two['dp_pump']), 0.0, places=6)
        self.assertAlmostEqual(float(two['V_flow']), 0.02, places=9)
        self.assertAlmostEqual(abs(float(two['m_flow_ref1'])), 0.02 * pf.RHO, delta=1e-3)
        near = rows['LoopTwoReferences', 'p1=100000 p2=191300']
        self.assertAlmostEqual(pf.pump_dp(float(near['V_flow']), 1.0), 91300.0, delta=0.1)
        self.assertLess(abs(float(near['m_flow_ref1'])), 0.01)

    def test_failing_builds_are_recorded(self):
        text = read(OMC / 'messages.txt')
        self.assertIn('LoopNoReference: Error', text)
        self.assertIn('Pantelides failed', text)
        self.assertIn('LoopTwoReferencesSameNode: Error', text)
        self.assertIn('structurally singular', text)

    def test_water_and_the_msl_heating_system(self):
        water = {int(r['T_C']): (float(r['density']), float(r['p_sat'])) for r in omc_rows('water.csv')}
        self.assertEqual(sorted(water), list(range(5, 100, 5)))
        self.assertGreater(water[5][0], water[20][0])                                         # the maximum is near 4 degC
        for lo, hi in zip(range(20, 95, 5), range(25, 100, 5)):
            self.assertGreater(water[lo][0], water[hi][0])
            self.assertLess(water[lo][1], water[hi][1])
        hs = omc_rows('heating_system.csv')
        self.assertEqual(float(hs[0]['level_m']), 1.0)
        self.assertGreater(float(hs[-1]['level_m']), 1.004)
        self.assertEqual({float(r['tank_p']) for r in hs}, {101325.0})
        fn = omc_rows('fluid_network.csv')
        self.assertEqual([float(r['time_s']) for r in fn], [40.0, 90.0, 140.0, 190.0])
        self.assertGreater(float(fn[0]['pipe8']), 0.0)
        self.assertLess(float(fn[1]['pipe8']), 0.0)                                           # the flow reverses after valve 1 closes


_BUILT = {}


def built():
    """One build of the figure module per test run: (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_network_test_')
        atexit.register(shutil.rmtree, folder, True)
        _BUILT['folder'], _BUILT['values'] = Path(folder), fig.build(folder)
    return _BUILT['folder'], _BUILT['values']


class Figures(unittest.TestCase):
    def test_build_matches_the_committed_data(self):
        a, values = built()
        names = sorted(p.name for p in a.iterdir())
        for name in names:
            self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-network' / name).read_bytes(), f'{name}: data/hvac-network が最新でない')
            if name.endswith('.svg'):
                self.assertLess(len((a / name).read_bytes()), 40000)
        self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-network').iterdir()), names)
        self.assertLess(float(values['vs_worst']), 1e-7)                   # omc valve series against the Python formula
        self.assertLess(float(values['loop_rel']), 1e-7)

    def test_every_claim_is_in_the_pages(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 100)


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/network.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L2-4-1')
def _():
    s = nw.ideal_split([1.0, 4.0, 9.0])
    return [s[0] * 100, s[1] * 100, s[2] * 100, 0.5, 1 + 0.5 + 1 / 3]


@check('L2-4-2')
def _():
    a, _ = nw.solve_source('pump', 1.0)
    b, dp = nw.solve_source('pump', 0.25)
    c, _ = nw.solve_source('pressure', 0.25, dp_set=42400.0)
    return [a[1], b[1], (b[1] / a[1] - 1) * 100, dp / 1000, c[1]]


@check('L2-4-3')
def _():
    q0 = nw.initial_flows((0.0, 0.0))
    two = nw.BASES['two small loops']
    return [nw.hardy_cross(q0, two, 'sequential', limit=200, gain=g)[1] for g in (1.0, 0.5, 1.5)]


@check('L2-5-1')
def _():
    return [25 * nw.kv_to_cv_ratio(), 25 * math.sqrt(0.5), 25 * 27.7e-6]


@check('L2-5-2')
def _():
    f = nw.rc_equal(0.5, 50.0)
    return [f, nw.installed_fraction(f, 0.3), nw.installed_fraction(f, 0.1)]


@check('L2-5-3')
def _():
    gap, at = nw.linearity_gap(0.05, lambda x: nw.rc_equal(x, 50.0), 0.5)
    lgap, lat = nw.linearity_gap(0.05, nw.rc_linear, 0.5)
    return [gap, at, lgap, lat]


@check('L3-3-1')
def _():
    e = 998.3 / 971.9 - 1
    return [e * 100, e, 400 * e]


@check('L3-3-2')
def _():
    return [nw.natural_drive(983.3, 971.9, 3.0), nw.npsh_available(100000.0, 19900.0, 983.3)]


@check('L3-3-3')
def _():
    zero = nw.bisect(lambda v: pf.pump_dp(v, 1.0), 0.0, 0.03)
    return [pf.pump_dp(0.014007, 1.0) / 1000, zero * 1000, zero * pf.RHO]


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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）network'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 9)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in ('L2-4', 'L2-5', 'L3-3'):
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
        self.assertGreater(verified, 25)

    def test_the_entry_lists_the_file_with_the_count(self):
        index = read(DEEP / 'index.md')
        row = re.search(r'\[exercises/network\.md\]\(exercises/network\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に network.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
