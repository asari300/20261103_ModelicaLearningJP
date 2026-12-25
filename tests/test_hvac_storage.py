"""熱流体・設備の物理の掘り下げ資料（hvac）の蓄熱槽のページ L2-11・L3-5 の実験の性質と、ページの数字の一致（S230）。標準ライブラリだけ、通信しない。

実験は src/Python/hvac/storage.py、図と表は src/Python/figures/fig_hvac_storage.py。omc は呼ばない:
omc の結果は data/hvac-storage-omc/ の CSV（src/Modelica/hvac-experiments/storage/refresh_hvac_storage.py が手元の omc 1.28.0-dev.beta.2、Buildings 12.1.2 で書いた）を読み、
Python の計算と突き合わせる。確かめる問い（book/deep-dive/hvac/exercises/storage.md）の解答の数字も、ここで計算し直して照合する。
`python3 tests/test_hvac_storage.py --dump` は、各問いの値を表示する。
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

import fig_hvac_storage as fig  # noqa: E402
import storage as S  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
OMC = ROOT / 'data/hvac-storage-omc'
PAGES = ('l2-11-stratified-storage.md', 'l3-5-storage-components.md')
K = S.c2k


def read(path):
    return Path(path).read_text(encoding='utf-8')


def omc(tag):
    with (OMC / f'{tag}.csv').open(newline='') as f:
        return list(csv.DictReader(f))


class Chain(unittest.TestCase):
    def test_one_layer_is_an_exponential(self):
        for th in (0.1, 0.5, 2.0):
            self.assertAlmostEqual(S.chain_outlet(1, th), math.exp(-th), places=12)
        self.assertAlmostEqual(S.usable_theta(1, 0.75), math.log(4.0 / 3.0), places=9)
        self.assertAlmostEqual(S.usable_theta(1, 0.75), 0.2877, places=4)

    def test_the_residence_time_has_mean_one_and_variance_one_over_n(self):
        for n in (1, 5, 20):
            h, top = 0.002, 12.0
            xs = [h * k for k in range(int(top / h) + 1)]
            out = [S.chain_outlet(n, x) for x in xs]
            mean = sum(0.5 * (a + b) * h for a, b in zip(out, out[1:]))
            second = 2.0 * sum(0.5 * (x0 * a + x1 * b) * h for x0, a, x1, b in zip(xs, out, xs[1:], out[1:]))
            self.assertAlmostEqual(mean, 1.0, places=3)
            self.assertAlmostEqual(second - mean * mean, 1.0 / n, places=3)

    def test_the_time_integrated_chain_matches_the_closed_form(self):
        for n in (1, 5, 10):
            times, rows = S.simulate(n, [K(60.0)] * n, -0.25, K(20.0), 4000.0, out_dt=10.0, loss=False, cond=0.0)
            vol, q = S.usable_from_run(times, [r[0] for r in rows], -0.25, K(50.0))
            self.assertAlmostEqual(vol, S.usable_theta(n, 0.75), delta=2e-5)
            piston = S.RHO * S.CP * S.VOL * 10.0
            self.assertAlmostEqual(q / piston, S.usable_heat_ratio(n, 0.75, steps=4000), delta=2e-4)

    def test_the_shortfall_falls_with_the_inverse_square_root_of_n(self):
        prev = None
        for n in (10, 20, 40, 80, 160, 320):
            err = 1.0 - S.usable_theta(n, 0.75)
            if prev:
                self.assertTrue(0.50 < math.log2(prev / err) < 0.54)
            prev = err
            self.assertAlmostEqual(err * math.sqrt(n), 0.7, delta=0.03)           # tends to the 75 % point of the normal distribution, 0.6745
        self.assertLess(prev * math.sqrt(320), 0.69)

    def test_more_layers_always_use_more_of_the_tank_in_this_case(self):
        values = [S.usable_theta(n, 0.75) for n in (1, 2, 3, 5, 10, 20, 100)]
        self.assertEqual(values, sorted(values))
        self.assertLess(values[-1], 1.0)
        heat = [S.usable_heat_ratio(n, 0.75, steps=1000) for n in (1, 5, 20)]
        self.assertEqual(heat, sorted(heat))

    def test_upwind_adds_a_diffusion_of_u_dx_over_two(self):
        # a pulse of tracer in a long chain (no loss, no conduction): the variance of its position grows at u dx (1 - C) with the explicit Euler method,
        # that is, at 2 D_num = u dx in the limit of a small Courant number C (the time step adds the factor 1 - C)
        n, mdot = 400, 0.25
        c = S.conductances(n)
        d_x = S.HEIGHT / n
        u = mdot / (S.RHO * S.AREA)

        def variance(T):
            tot = sum(T)
            mean = sum(i * x for i, x in enumerate(T)) / tot
            return sum((i - mean) ** 2 * x for i, x in enumerate(T)) / tot * d_x * d_x

        for courant in (0.2, 0.05):
            T = [0.0] * n
            T[100] = 1.0
            t_step = courant * S.advection_limit(n, mdot)
            v = []
            for step in range(1, int(160 / courant) + 1):
                d = S.derivs(T, n, mdot, 0.0, loss=False, cond=0.0, geom=c)
                T = [x + t_step * y for x, y in zip(T, d)]
                if step in (int(40 / courant), int(160 / courant)):
                    v.append((step * t_step, variance(T)))
            rate = (v[1][1] - v[0][1]) / (v[1][0] - v[0][0])
            self.assertAlmostEqual(rate / (u * d_x), 1.0 - courant, delta=0.005)
        self.assertAlmostEqual(S.numerical_diffusivity(mdot, n), 0.5 * u * d_x, delta=1e-15)

    def test_the_numerical_diffusion_is_much_larger_than_the_physical_one_at_ten_layers(self):
        self.assertAlmostEqual(S.numerical_diffusivity(0.25, 10) / S.ALPHA_W, 196.8, delta=0.1)
        self.assertAlmostEqual(S.numerical_diffusivity(0.25, 1000) / S.ALPHA_W, 2.0, delta=0.05)
        self.assertAlmostEqual(S.ALPHA_W, 1.44e-7, delta=5e-10)


class Physics(unittest.TestCase):
    def test_conduction_only_conserves_the_heat_and_loses_nothing(self):
        n = 12
        start = [K(60.0)] * 4 + [K(20.0)] * 8
        times, rows = S.simulate(n, start, 0.0, K(20.0), 7200.0, out_dt=600.0, loss=False)
        for r in rows:
            self.assertAlmostEqual(sum(r) / n, sum(start) / n, places=9)
        self.assertLess(rows[-1][0], rows[0][0])
        self.assertGreater(rows[-1][4], rows[0][4])

    def test_buoyancy_and_the_averaging_conserve_the_heat(self):
        n = 10
        start = [K(20.0)] * 5 + [K(60.0)] * 5
        for opt in ({'tau': 1.0}, {'tau': 60.0}, {'keff': 1000.0}, {'visk': True}, {'mix_average': True}):
            times, rows = S.simulate(n, start, 0.0, K(20.0), 3600.0, out_dt=600.0, loss=False, **opt)
            self.assertAlmostEqual(sum(rows[-1]) / n, sum(start) / n, places=7, msg=opt)
            self.assertLess(S.max_inversion(rows[-1]), S.max_inversion(start), msg=opt)
        self.assertEqual(S.sort_profile(start), [K(60.0)] * 5 + [K(20.0)] * 5)
        self.assertAlmostEqual(sum(S.convective_adjustment(start)), sum(start), places=9)
        self.assertLess(S.max_inversion(S.convective_adjustment(start)), 1e-9)

    def test_the_inversion_models_differ_by_orders_of_magnitude_in_conductance(self):
        g_b = [S.equivalent_conductance(20, d, 'buildings') for d in (0.1, 1.0, 10.0, 40.0)]
        g_a = [S.equivalent_conductance(20, d, 'aixlib') for d in (0.1, 1.0, 10.0, 40.0)]
        self.assertAlmostEqual(g_b[1] / g_b[0], 10.0, places=9)                       # Buildings: proportional to dT
        self.assertAlmostEqual((g_a[3] - 0.64 * S.AREA / S.conductances(20)['h']) / (g_a[1] - 0.64 * S.AREA / S.conductances(20)['h']), math.sqrt(40.0), places=6)
        self.assertGreater(g_b[1], g_a[1])
        self.assertGreater(g_b[3] / g_a[3], 100.0)
        self.assertAlmostEqual(S.lam_eff_viskanta(2.0, 0.075), 1944.66, delta=0.01)
        self.assertEqual(S.lam_eff_viskanta(-1.0, 0.075), 0.0)

    def test_the_time_to_remove_an_inversion_depends_on_the_model(self):
        n = 20
        start = [K(20.0)] * 10 + [K(60.0)] * 10
        t1 = {}
        for name, opt in (('b1', {'tau': 1.0}), ('b60', {'tau': 60.0}), ('aix', {'visk': True}), ('keff', {'keff': 1000.0})):
            times, rows = S.simulate(n, start, 0.0, K(20.0), 3600.0, out_dt=10.0, **opt)
            t1[name] = next((t for t, r in zip(times, rows) if S.max_inversion(r) < 1.0), None)
        self.assertEqual((t1['b1'], t1['aix'], t1['b60']), (40.0, 700.0, 1880.0))
        self.assertEqual(t1['keff'], 2210.0)
        times, rows = S.simulate(n, start, 0.0, K(20.0), 3600.0, out_dt=600.0)             # conduction only: the inversion stays
        self.assertGreater(S.max_inversion(rows[-1]), 20.0)

    def test_the_enhanced_scheme_adds_no_net_heat_and_uses_more_of_the_tank(self):
        n = 10
        T = [K(60.0)] * 4 + [K(45.0), K(30.0)] + [K(20.0)] * 4
        base = S.derivs(T, n, -0.25, K(20.0), loss=False, cond=0.0)
        enh = S.derivs(T, n, -0.25, K(20.0), loss=False, cond=0.0, enhanced=True)
        self.assertAlmostEqual(sum(base), sum(enh), places=12)
        self.assertGreater(max(abs(a - b) for a, b in zip(base, enh)), 1e-6)
        plain = S.usable_theta(10, 0.75)
        times, rows = S.simulate(10, [K(60.0)] * 10, -0.25, K(20.0), 5400.0, out_dt=10.0, tau=1.0, enhanced=True)
        vol, _ = S.usable_from_run(times, [r[0] for r in rows], -0.25, K(50.0))
        self.assertGreater(vol, plain + 0.03)
        self.assertLess(min(min(r) for r in rows), K(20.0))                                  # it leaves the range [20, 60] a little
        self.assertLess(max(max(r) for r in rows) - K(60.0), 0.02)

    def test_the_standby_loss(self):
        self.assertAlmostEqual(S.total_loss_conductance(10), 2.4523, places=4)
        self.assertAlmostEqual(S.total_loss_conductance(5), S.total_loss_conductance(40), places=9)
        n = 10
        times, rows = S.simulate(n, [K(60.0)] * n, 0.0, K(20.0), 86400.0, out_dt=3600.0, tau=1.0)
        mean = sum(rows[-1]) / n
        self.assertAlmostEqual(mean, S.standby_lumped(K(60.0), 86400.0), delta=0.005)
        self.assertLess(rows[-1][-1], rows[-1][0] - 1.0)                                      # with buoyancy the bottom is colder than the top
        _, rows0 = S.simulate(n, [K(60.0)] * n, 0.0, K(20.0), 86400.0, out_dt=3600.0)
        self.assertAlmostEqual(rows0[-1][0], rows0[-1][-1], places=9)                          # without buoyancy the profile is symmetric
        self.assertAlmostEqual(S.total_loss_conductance(10) * 40.0, 98.09, delta=0.01)

    def test_the_step_limits(self):
        self.assertAlmostEqual(S.advection_limit(100, 0.25), 39.82, delta=0.01)
        self.assertAlmostEqual(S.conduction_limit(100), 783.65, delta=0.05)
        self.assertAlmostEqual(S.crossover_n(0.25), 1968.0, delta=1.0)
        self.assertAlmostEqual(S.advection_limit(1968, 0.25), S.conduction_limit(1968), delta=0.01)
        self.assertEqual(S.euler_overshoot(10, 0.25, 0.5), (0.0, 0.0))
        self.assertEqual(S.euler_overshoot(10, 0.25, 1.0), (0.0, 0.0))
        lo, hi = S.euler_overshoot(10, 0.25, 1.1)
        self.assertLess(lo, -50.0)
        lo100, _ = S.euler_overshoot(100, 0.25, 1.1)
        self.assertLess(lo100, lo)
        self.assertLess(S.euler_growth(10, 0.0, 0.95 * S.conduction_limit(10)), 1e-6)       # conduction alone: stable just below the limit (end layers are adiabatic)
        self.assertEqual(S.euler_growth(10, 0.0, 1.1 * S.conduction_limit(10)), float('inf'))
        for n, hi_ratio in ((10, 1.03), (100, 1.003)):
            self.assertTrue(1.0 <= S.euler_limit(n, 0.0, cond=1.0) / S.conduction_limit(n) <= hi_ratio)


class OmcRecords(unittest.TestCase):
    def test_provenance(self):
        prov = json.loads(read(OMC / 'provenance.json'))
        self.assertIn('1.28.0-dev', prov['omc'])
        self.assertEqual(prov['buildings'], '12.1.2')
        self.assertIn('1.27.2', prov['not_run_with'])
        self.assertIn('v12.1.0', prov['not_run_with'])
        self.assertEqual(len(prov['cases']), 8)
        for line in prov['cases']:
            self.assertTrue(line.endswith('finished True'), line)
        self.assertNotIn('/home', json.dumps(prov))

    def test_the_records_have_the_expected_shape(self):
        shapes = {'discharge_10': (10, 55), 'discharge_20': (20, 55), 'discharge_40': (40, 55), 'enhanced_10': (10, 55), 'enhanced_20': (20, 55),
                  'standby_10': (10, 25), 'inversion_tau1': (20, 13), 'inversion_tau60': (20, 13)}
        for tag, (n, rows) in shapes.items():
            data = omc(tag)
            self.assertEqual(len(data), rows, tag)
            self.assertEqual(len([k for k in data[0] if k.startswith('T')]), n, tag)
            self.assertEqual(float(data[0]['time_s']), 0.0)
        for r in omc('discharge_10'):
            self.assertLessEqual(float(r['T10_K']), K(60.0) + 1e-6)

    def test_python_matches_omc_in_every_case(self):
        for tag, n, mdot, t_end, opt, start in fig.CASES:
            worst, _ = fig.compare(tag, n, mdot, t_end, opt, start)
            self.assertLess(worst[0], 2e-5, tag)

    def test_the_python_step_is_converged(self):
        orig = S.rate_bound
        try:
            runs = []
            for fac, dm in ((1.0, 2.0), (4.0, 0.5)):
                S.rate_bound = lambda *a, _f=fac, **k: orig(*a, **k) * _f
                runs.append(S.simulate(10, [K(60.0)] * 10, -0.25, K(20.0), 5400.0, out_dt=100.0, tau=1.0, dt_max=dm)[1])
        finally:
            S.rate_bound = orig
        self.assertLess(max(abs(a - b) for r1, r2 in zip(*runs) for a, b in zip(r1, r2)), 1e-7)

    def test_each_part_of_the_python_model_is_needed_to_match_omc(self):
        worst = []
        for name, opt in (('adv', {'loss': False, 'cond': 0.0}), ('cond', {'loss': False}), ('loss', {}), ('buoy', {'tau': 1.0})):
            w, _ = fig.compare('discharge_10', 10, -0.25, 5400.0, opt, [K(60.0)] * 10)
            worst.append(w[0])
        self.assertEqual(worst, sorted(worst, reverse=True))
        self.assertGreater(worst[0], 0.05)
        self.assertGreater(worst[2], 1e-3)
        self.assertLess(worst[3], 2e-5)

    def test_the_loss_and_the_standby_record(self):
        rows = omc('standby_10')
        self.assertAlmostEqual(float(rows[0]['Ql_flow_W']), 40.0 * S.total_loss_conductance(10), delta=1e-4)
        self.assertLess(float(rows[-1]['Ql_flow_W']), float(rows[0]['Ql_flow_W']))
        last = [float(rows[-1][f'T{i + 1}_K']) for i in range(10)]
        self.assertLess(last[-1], last[0] - 1.0)

    def test_enhanced_uses_more_of_the_tank_and_leaves_the_range_a_little(self):
        usable = {}
        for r in omc_usable():
            usable[r['case']] = r
        self.assertGreater(float(usable['enhanced_10']['usable_volume']), float(usable['discharge_10']['usable_volume']) + 0.04)
        self.assertGreater(float(usable['enhanced_20']['usable_volume']), float(usable['discharge_20']['usable_volume']) + 0.03)
        self.assertLess(float(usable['enhanced_10']['lowest_minus_20C_K']), -0.005)
        self.assertGreater(float(usable['enhanced_10']['highest_minus_60C_K']), 0.002)
        for tag in ('discharge_10', 'discharge_20', 'discharge_40'):
            self.assertGreater(float(usable[tag]['lowest_minus_20C_K']), -1e-3)
            self.assertLess(float(usable[tag]['highest_minus_60C_K']), 1e-3)


def omc_usable():
    with (ROOT / 'data/hvac-storage/omc_usable.csv').open(newline='') as f:
        return list(csv.DictReader(f))


class Pages(unittest.TestCase):
    def test_the_pages_state_the_run_class_and_the_versions(self):
        l3 = read(DEEP / PAGES[1])
        for word in ('1.28.0-dev.beta.2', 'Buildings 12.1.2', '1.27.2', 'v12.1.0', '未実行', 'omc で動かしていません'):
            self.assertIn(word, l3)
        l2 = read(DEEP / PAGES[0])
        self.assertIn('氷蓄熱', l2)
        self.assertIn('扱いません', l2)

    def test_no_machine_or_user_name_in_the_records(self):
        for path in list(OMC.iterdir()) + list((ROOT / 'data/hvac-storage').iterdir()):
            text = path.read_text(encoding='utf-8')
            self.assertNotIn('/home/', text, path.name)
            self.assertNotIn('/tmp/', text, path.name)


_BUILT = {}


def built():
    """One build of the figure module per test run: (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_storage_test_')
        atexit.register(shutil.rmtree, folder, True)
        _BUILT['folder'], _BUILT['values'] = Path(folder), fig.build(folder)
    return _BUILT['folder'], _BUILT['values']


class Figures(unittest.TestCase):
    def test_build_matches_the_committed_data(self):
        a, values = built()
        names = sorted(p.name for p in a.iterdir())
        for name in names:
            self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-storage' / name).read_bytes(), f'{name}: data/hvac-storage が最新でない')
            if name.endswith('.svg'):
                self.assertLess(len((a / name).read_bytes()), 40000)
        self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-storage').iterdir()), names)
        self.assertLess(float(values['cmp_max']), 2e-5)

    def test_every_claim_is_in_the_pages(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 100)


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/storage.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L2-11-1')
def _():
    return [math.log(4.0 / 3.0), math.log(8.0 / 3.0), 0.75, 0.375, math.log(4.0 / 3.0) * 100]


@check('L2-11-2')
def _():
    a, b = S.usable_theta(25, 0.75), S.usable_theta(100, 0.75)
    r = (1.0 - a) / (1.0 - b)
    return [a, b, 1.0 - a, 1.0 - b, r, math.log(r, 4), -math.log(r, 4)]


@check('L2-11-3')
def _():
    lo, hi = S.euler_overshoot(10, 0.25, 1.5)
    return [lo, hi, 1.0 - 1.5]


@check('L3-5-1')
def _():
    c = S.conductances(20)['C']
    qb = S.equivalent_conductance(20, 2.0, 'buildings', tau=60.0) * 2.0
    lam = S.lam_eff_viskanta(2.0, 0.075)
    ga = S.equivalent_conductance(20, 2.0, 'aixlib')
    return [c / 60.0, qb, lam, ga, ga * 2.0, ga * 2.0 / qb]


@check('L3-5-2')
def _():
    return [S.usable_theta(15, 0.75), S.usable_theta(16, 0.75), 0.011, 20.0, 60.0]


@check('L3-5-3')
def _():
    rows = {r['case']: r for r in omc_usable()}
    return [float(rows['enhanced_10']['lowest_minus_20C_K']), float(rows['enhanced_10']['highest_minus_60C_K']),
            float(rows['enhanced_20']['lowest_minus_20C_K']), float(rows['enhanced_20']['highest_minus_60C_K'])]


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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）storage'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 6)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in ('L2-11', 'L3-5'):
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
        row = re.search(r'\[exercises/storage\.md\]\(exercises/storage\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に storage.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
