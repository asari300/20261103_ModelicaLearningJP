"""熱流体・設備の物理の掘り下げ資料（hvac）のポンプ・ファンのページ L1-4・L2-3・L3-2 の実験の性質と、ページの数字の一致（S218）。標準ライブラリだけ、通信しない。

実験は src/Python/hvac/pumpfan.py、図と表は src/Python/figures/fig_hvac_pumpfan.py。omc は呼ばない:
omc の結果は data/hvac-pumpfan-omc/ の CSV（src/Modelica/hvac-experiments/pumpfan/refresh_hvac_pumpfan.py が手元の omc 1.28.0-dev.beta.2 で書いた）を読み、
Python の計算と突き合わせる。確かめる問い（book/deep-dive/hvac/exercises/pumpfan.md）の解答の数字も、ここで計算し直して照合する。
`python3 tests/test_hvac_pumpfan.py --dump` は、各問いの値を表示する。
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

import fig_hvac_pumpfan as fig  # noqa: E402
import fig_pipe_flow  # noqa: E402
import pumpfan as pf  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
OMC = ROOT / 'data/hvac-pumpfan-omc'
V_DESIGN = 0.012


def omc_rows(name):
    with (OMC / name).open(newline='') as f:
        return list(csv.DictReader(f))


def read(path):
    return Path(path).read_text(encoding='utf-8')


class Curves(unittest.TestCase):
    def test_pump_curve_passes_through_its_three_points_and_extends_linearly(self):
        for v, h in pf.PUMP:
            self.assertAlmostEqual(pf.H0(v), h, places=9)
        self.assertEqual([round(c, 6) for c in pf.H0.coefficients], [20.0, -200.0, -40000.0])
        self.assertAlmostEqual(pf.H0(-0.001), 20.0 + 0.001 * 200.0, places=9)       # slope at V=0 is -200 m/(m3/s)
        self.assertAlmostEqual(pf.H0(0.025), 0.0 - 0.005 * (200.0 + 2 * 40000.0 * 0.02), places=9)

    def test_the_pipe_is_the_pipe_of_chapter_09(self):
        for m in (0.5, 5.0, 14.62):
            want = fig_pipe_flow.pressure_drop(m)[0]
            self.assertAlmostEqual(pf.pipe_dp(m) / want, 1.0, places=9)
        self.assertAlmostEqual(pf.pipe_dp(14.623) / 100000.0, 1.0, places=3)           # chapter 09: 14.62 kg/s at 100 kPa

    def test_head_and_pressure_conversion(self):
        self.assertAlmostEqual(pf.RHO * pf.G, 9763.3634, places=3)
        self.assertAlmostEqual(pf.RHO_AIR * pf.G, 11.76798, places=5)
        self.assertAlmostEqual(12 * pf.RHO * pf.G, 117160.36, places=2)


class OperatingPoint(unittest.TestCase):
    def test_the_operating_point_is_the_intersection(self):
        for hs in (0.0, 5.0, 10.0):
            system = pf.sys_pipe(hs)
            for r, n_par, n_ser in ((1.0, 1, 1), (0.8, 1, 1), (1.0, 2, 1), (1.0, 1, 2)):
                o = pf.op_point(system, r, n_par, n_ser)
                self.assertGreater(o['V'], 0.0)
                self.assertLess(abs(pf.pump_dp(o['V'], r, n_par, n_ser) - system(o['V'])) / system(o['V']), 1e-9)

    def test_static_head_lowers_the_flow(self):
        flows = [pf.op_point(pf.sys_pipe(hs))['V'] for hs in (0.0, 5.0, 10.0)]
        self.assertTrue(flows[0] > flows[1] > flows[2])
        self.assertAlmostEqual(flows[0] * 1000, 14.0099, places=3)
        self.assertAlmostEqual(flows[1] / flows[0], 1 - 0.146, places=3)

    def test_parallel_and_series_do_not_double_the_flow_and_their_order_reverses(self):
        ratio = {}
        for hs in (0.0, 5.0, 10.0):
            base = pf.op_point(pf.sys_pipe(hs))['V']
            ratio[hs] = (pf.op_point(pf.sys_pipe(hs), 1.0, 2, 1)['V'] / base, pf.op_point(pf.sys_pipe(hs), 1.0, 1, 2)['V'] / base)
            self.assertTrue(1.0 < min(ratio[hs]) and max(ratio[hs]) < 2.0)
        self.assertGreater(ratio[0.0][0], ratio[0.0][1])        # parallel gains more without static head
        self.assertLess(ratio[10.0][0], ratio[10.0][1])         # series gains more with 10 m of static head
        o = pf.op_point(pf.sys_pipe(0.0), 1.0, 2, 1)
        self.assertAlmostEqual(o['V'] / 2 * 1000, 8.94, places=2)   # one pump of the pair carries less than a single pump

    def test_three_pumps_in_parallel(self):
        base = pf.op_point(pf.sys_pipe(0.0))['V']
        self.assertAlmostEqual(pf.op_point(pf.sys_pipe(0.0), 1.0, 3)['V'] / base, 1.3646, places=3)


class Affinity(unittest.TestCase):
    def test_the_laws_are_exact_for_a_system_through_the_origin(self):
        system, hs = pf.design_system(0.0, V_DESIGN)
        base = pf.op_point(system)
        self.assertAlmostEqual(base['V'], V_DESIGN, places=9)
        for r in (0.9, 0.7, 0.5, 0.3):
            o = pf.op_point(system, r)
            self.assertAlmostEqual(o['V'] / base['V'], r, places=9)
            self.assertAlmostEqual(o['dp'] / base['dp'], r * r, places=9)
            self.assertAlmostEqual(o['P'] / base['P'], r ** 3, places=9)
        o = pf.op_point(system, 0.75)
        self.assertAlmostEqual(o['P'] / base['P'], 0.421875, places=9)

    def test_static_head_breaks_the_flow_law_and_the_cutoff_speed_is_where_the_head_equals_the_static_head(self):
        for s, cut in ((0.3, 0.421), (0.6, 0.596)):
            system, hs = pf.design_system(s, V_DESIGN)
            base = pf.op_point(system)
            self.assertAlmostEqual(base['V'], V_DESIGN, places=9)
            self.assertAlmostEqual(pf.cutoff_speed(system), cut, places=3)
            self.assertAlmostEqual(pf.cutoff_speed(system) ** 2 * pf.H0(0.0), hs, places=9)
            self.assertEqual(pf.op_point(system, pf.cutoff_speed(system) * 0.99)['V'], 0.0)
            self.assertGreater(pf.op_point(system, pf.cutoff_speed(system) * 1.01)['V'], 0.0)
            for r in (0.9, 0.8, 0.7):
                self.assertLess(pf.op_point(system, r)['V'] / base['V'], r)

    def test_power_against_speed_is_the_cube_only_where_v0_h0_is_flat(self):
        # P / r^3 = rho g V0 H0(V0) / eta at the equivalent flow V0 = V / r (constant efficiency)
        system, _ = pf.design_system(0.6, V_DESIGN)
        base = pf.op_point(system)
        for r in (0.9, 0.8, 0.7):
            o = pf.op_point(system, r)
            v0 = o['V'] / r
            want = pf.RHO * pf.G * v0 * pf.H0(v0) / pf.ETA_CONST / base['P']
            self.assertAlmostEqual(o['P'] / base['P'] / r ** 3, want, places=9)
        self.assertLess(pf.op_point(system, 0.7)['P'] / base['P'] / 0.7 ** 3, 0.86)
        peak = max(range(1, 20000), key=lambda i: pf.H0(i * 1e-6) * i * 1e-6) * 1e-6        # maximum of V * H0(V), 1 uL/s steps
        self.assertAlmostEqual(peak * 1000, 11.35, places=2)

    def test_a_pipe_whose_loss_is_not_quadratic_misses_the_laws_a_little(self):
        base = pf.op_point(pf.sys_pipe(0.0))
        o = pf.op_point(pf.sys_pipe(0.0), 0.5)
        self.assertAlmostEqual(o['V'] / base['V'], 0.4928, places=3)
        self.assertAlmostEqual(o['P'] / base['P'], 0.1267, places=3)
        self.assertGreater(o['P'] / base['P'], 0.125)


class PartLoad(unittest.TestCase):
    def test_speed_control_follows_the_cube_of_the_flow_only_without_static_head(self):
        for ff in (0.8, 0.6, 0.4):
            pl = pf.part_load(0.0, V_DESIGN, ff)
            self.assertAlmostEqual(pl['speed']['P'] / pl['full']['P'], ff ** 3, places=9)
            for s in (0.3, 0.6, 0.9):
                pl = pf.part_load(s, V_DESIGN, ff)
                self.assertGreater(pl['speed']['P'] / pl['full']['P'], ff ** 3 * 1.1)

    def test_throttled_power_does_not_depend_on_the_static_fraction(self):
        for kind in ('const', 'curve'):
            values = [pf.part_load(s, V_DESIGN, 0.6, kind)['throttle']['P'] for s in (0.0, 0.3, 0.6, 0.9)]
            self.assertLess(max(values) / min(values) - 1, 1e-9)
        pl = pf.part_load(0.0, V_DESIGN, 0.9)
        self.assertGreater(pl['throttle']['P'] / pl['full']['P'], 1.0)      # at 90 % flow the throttled pump draws slightly more

    def test_no_case_where_speed_control_draws_more_than_throttling_in_the_scan(self):
        worst = {}
        for kind in ('const', 'curve'):
            ratios = [pf.part_load(si * 0.05, V_DESIGN, fi * 0.05, kind) for si in range(0, 20) for fi in range(2, 20)]
            self.assertEqual(len(ratios), 360)
            worst[kind] = max(pl['speed']['P'] / pl['throttle']['P'] for pl in ratios)
            self.assertLess(worst[kind], 1.0)
        self.assertAlmostEqual(worst['curve'], 0.9395, places=3)      # the page quotes the efficiency-curve scan


def staging_case(s):
    """A system built for 2 pumps in parallel at full speed (24 L/s); half of that flow by 1 pump (speed ra) or 2 pumps (speed rb)."""
    vd2 = 2 * V_DESIGN
    hd = pf.H0(vd2 / 2)
    system = pf.sys_quad(s * hd, (1 - s) * hd / vd2 ** 2)
    full = pf.op_point(system, 1.0, 2, 1, 'curve')
    vt = 0.5 * full['V']
    ra = pf.bisect(lambda r: pf.op_point(system, r, 1, 1, 'curve')['V'] - vt, 1e-3, 1.0)
    rb = pf.bisect(lambda r: pf.op_point(system, r, 2, 1, 'curve')['V'] - vt, 1e-3, 1.0)
    return vt, pf.op_point(system, ra, 1, 1, 'curve'), pf.op_point(system, rb, 2, 1, 'curve'), ra, rb


class Staging(unittest.TestCase):
    def test_the_power_ratio_is_the_inverse_ratio_of_the_efficiencies_and_it_reverses(self):
        ratios = []
        for s in (0.0, 0.5):
            vt, a, b, ra, rb = staging_case(s)
            self.assertAlmostEqual(a['dp'] / b['dp'], 1.0, places=9)               # same system, same flow, same pressure rise
            ea, eb = pf.eta_at(vt / ra, 'curve'), pf.eta_at(vt / (2 * rb), 'curve')
            self.assertAlmostEqual(b['P'] / a['P'], ea / eb, places=9)
            ratios.append(b['P'] / a['P'])
        self.assertAlmostEqual(staging_case(0.0)[1]['P'], 508.05, places=1)
        self.assertLess(ratios[0], 1.0)
        self.assertGreater(ratios[1], 1.0)
        self.assertAlmostEqual(pf.eta_at(0.012, 'curve'), 0.8, places=12)


class Fans(unittest.TestCase):
    def test_a_duct_with_loss_proportional_to_density_keeps_the_volume_flow(self):
        k = 300.0 / pf.RHO_AIR
        a, b = pf.fan_op(k, 0.0, 1.2), pf.fan_op(k, 0.0, 1.0)
        self.assertAlmostEqual(a['V'], b['V'], places=9)
        self.assertAlmostEqual(b['dp'] / a['dp'], 1.0 / 1.2, places=9)
        self.assertAlmostEqual(a['V'], 1.1111, places=3)
        self.assertAlmostEqual(a['dp'], 370.37, places=2)

    def test_a_fixed_pressure_loss_makes_the_flow_depend_on_density(self):
        k = 300.0 / pf.RHO_AIR
        a, b = pf.fan_op(k, 50.0, 1.2), pf.fan_op(k, 50.0, 1.0)
        self.assertLess(b['V'], a['V'])
        self.assertAlmostEqual(b['V'] / a['V'] - 1, -0.011, places=3)

    def test_dynamic_pressure(self):
        self.assertAlmostEqual(pf.dynamic_pressure(1.0, 0.2), 15.0, places=9)             # 5 m/s at 1.2 kg/m3
        self.assertAlmostEqual(pf.dynamic_pressure(1.1111, 0.2), 18.52, places=1)


class OmcRecord(unittest.TestCase):
    """手元の omc 1.28.0-dev.beta.2 の結果（記録）と、同じ条件の Python の計算の最大差。omc は呼ばない。"""

    def test_provenance_names_the_versions(self):
        prov = json.loads(read(OMC / 'provenance.json'))
        self.assertIn('1.28.0-dev.beta.2', prov['omc'])
        self.assertEqual((prov['msl'], prov['buildings']), ('4.1.0', '12.1.2'))
        self.assertIn('1.27.2', prov['not_run_with'])
        page = read(DEEP / 'l3-2-fluid-movers.md')
        for text in ('1.28.0-dev.beta.2', '1.27.2 では未実行', 'MSL 4.1.0', 'Buildings 12.1.2'):
            self.assertIn(text, page)

    def test_pump_pipe_matches_python(self):
        rows = omc_rows('pump_pipe.csv')
        self.assertEqual(len(rows), 14)
        # 観測した最大差は流量 0.007 %、揚程 0.008 %、動力 0.004 %。許容は 0.05 %（0.0005）
        for r in rows:
            n_par, n, h = int(r['nPar']), float(r['N_rpm']), float(r['height_m'])
            o = pf.op_point(pf.sys_pipe(h), n / 1200.0, n_par)
            v = float(r['V_flow'])
            if v > 1e-4:
                self.assertLess(abs(o['V'] - v) / v, 5e-4, r)
                self.assertLess(abs(o['head'] - float(r['head'])) / float(r['head']), 5e-4, r)
                self.assertLess(abs(o['P'] - float(r['W_total'])) / float(r['W_total']), 5e-4, r)
            else:
                self.assertEqual(o['V'], 0.0)
                self.assertAlmostEqual(float(r['dp_pump']) / (pf.RHO * pf.G), h, places=3)   # the pump holds the static head at zero flow
            self.assertAlmostEqual(float(r['rho']), pf.RHO, places=9)
            self.assertAlmostEqual(float(r['eta']), pf.ETA_CONST, places=12)
            self.assertAlmostEqual(float(r['W_total']), float(r['dp_pump']) * v / pf.ETA_CONST, delta=1e-6 * max(1.0, float(r['W_total'])))

    def test_pumps_parallel_matches_the_resistance_solution(self):
        rows = omc_rows('pumps_parallel.csv')
        for r, on in zip(rows, (True, False)):
            rho = float(r['m_flow_1']) / float(r['V_flow_1'])
            self.assertAlmostEqual(rho, 995.586, places=2)
            m1, m2, total = pf.buildings_parallel(rho, on)
            self.assertLess(abs(total - float(r['m_flow_total'])) / float(r['m_flow_total']), 1e-3)
            self.assertAlmostEqual(m1, float(r['m_flow_1']), delta=2e-4)
            self.assertAlmostEqual(m2, float(r['m_flow_2']), delta=2e-4)
        self.assertLess(float(rows[1]['m_flow_1']), 0.0)                    # reverse flow through the stopped pump
        self.assertLess(float(rows[1]['dp_1']), 1.0)                        # which adds almost no pressure
        self.assertAlmostEqual(float(rows[0]['dp_1']), 8000.0 * (1 - float(rows[0]['V_flow_1']) / 0.001), places=1)

    def test_pumping_system_follows_the_similarity_law(self):
        curve = pf.head_curve(((0.0, 100.0), (0.25, 60.0), (0.5, 0.0)))
        rows = omc_rows('pumping_system.csv')
        self.assertEqual(len(rows), 100)
        self.assertLess(min(float(r['N_rpm']) for r in rows), 900.0)
        for r in rows:
            v, n, h = float(r['V_flow']), float(r['N_rpm']), float(r['head_m'])
            self.assertAlmostEqual(h, (n / 1200.0) ** 2 * curve(v * 1200.0 / n), delta=1e-5)
            self.assertAlmostEqual(float(r['W_total']), float(r['rho']) * pf.G * h * v / 0.8, delta=1e-6 * float(r['W_total']))

    def test_messages_are_recorded(self):
        text = read(OMC / 'messages.txt')
        self.assertIn('pipe.flowModel.m_flows[1]', text)
        self.assertIn('floMac1.heaDis.etaHyd', text)


_BUILT = {}


def built():
    """One build of the figure module per test run (it takes a few seconds): (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_pumpfan_test_')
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
                self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-pumpfan' / name).read_bytes(), f'{name}: data/hvac-pumpfan が最新でない')
                if name.endswith('.svg'):
                    self.assertLess(len((a / name).read_bytes()), 40000)
            self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-pumpfan').iterdir()), names)

    def test_every_claim_is_in_the_pages(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 100)


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/pumpfan.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L1-4-1')
def _():
    return [12 * pf.RHO * pf.G, 12 * pf.RHO_AIR * pf.G, pf.RHO / pf.RHO_AIR]


@check('L1-4-2')
def _():
    o, base = pf.op_point(pf.sys_pipe(8.0)), pf.op_point(pf.sys_pipe(0.0))
    return [o['V'] * 1000, o['head'], (1 - o['V'] / base['V']) * 100]


@check('L1-4-3')
def _():
    o, base = pf.op_point(pf.sys_pipe(0.0), 1.0, 3), pf.op_point(pf.sys_pipe(0.0))
    return [o['V'] * 1000, o['V'] / base['V'], o['V'] / 3 * 1000, base['V'] * 1000]


@check('L2-3-1')
def _():
    r = 900 / 1200
    return [r, r * r, r ** 3, 1000 * r ** 3]


@check('L2-3-2')
def _():
    pl = pf.part_load(0.6, V_DESIGN, 0.5)
    return [pl['r'], pl['speed']['P'] / pl['full']['P'], pl['speed']['P'] / pl['full']['P'] / 0.125, pl['throttle']['P'] / pl['full']['P']]


@check('L2-3-3')
def _():
    case = staging_case(0.5)
    vt, a, b, ra, rb = case
    return [a['dp'] / 1000, pf.eta_at(vt / ra, 'curve'), pf.eta_at(vt / (2 * rb), 'curve'), vt / ra * 1000, vt / (2 * rb) * 1000,
            pf.eta_at(vt / ra, 'curve') / pf.eta_at(vt / (2 * rb), 'curve'), b['P'] / a['P']]


@check('L3-2-1')
def _():
    rho = 995.586
    a, b, c = 16000.0, 8000.0 / (rho * 0.001), -8000.0
    m = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)
    return [a, b, m, 2 * m]


@check('L3-2-2')
def _():
    total = pf.buildings_parallel(998.2, True)[2]
    base = pf.buildings_parallel(995.586, True)[2]
    m1, m2, tot = pf.buildings_parallel(995.586, False)
    return [total, (total / base - 1) * 100, m1, tot]


@check('L3-2-3')
def _():
    bad = pf.head_curve(((0.0, 20.0), (10.0, 14.0), (20.0, 0.0)))
    o, base = pf.op_point(pf.sys_pipe(0.0), pump=bad), pf.op_point(pf.sys_pipe(0.0))
    return [bad(base['V']), o['V'] * 1000, o['V'] / base['V'], base['V']]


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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）pumpfan'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 9)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in ('L1-4', 'L2-3', 'L3-2'):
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
        self.assertGreater(verified, 30)

    def test_the_entry_lists_the_file_with_the_count(self):
        index = read(DEEP / 'index.md')
        row = re.search(r'\[exercises/pumpfan\.md\]\(exercises/pumpfan\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に pumpfan.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
