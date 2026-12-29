"""熱流体・設備の物理の掘り下げ資料の熱交換器（S217、L1-3・L2-2）の試験。標準ライブラリだけ、omc も通信も呼ばない。

見るもの:
- src/Python/hvac/hx.py の性質（熱収支、UA×LMTD と ε-NTU の一致、Cr=0 で向流=並流、1 セルで向流=並流、セル数の次数、Cr→1 の極限）
- ページが書いた数字が実験の出力と一致すること（表の行は scripts/build_figures.py の CLAIMS が見る。ここは本文の数字）
- data/hvac-hx-omc/ の omc の記録（Buildings 12.1.2 の DryCoilEffectivenessNTU）が、Python の値と合うこと。Z が 0.97 を超える 1 行だけ差が出ること
- 確かめる問い（book/deep-dive/hvac/exercises/hx.md）の形と、解答の数字が計算と一致すること（後半）
"""
import csv
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import hx  # noqa: E402
import fig_hvac_hx as fig  # noqa: E402
from test_ch07_msl_usage import MSL_BY_DESIGN  # noqa: E402  07 章の見張りが名前で許すファイル（MSL を引くことが主題の実験のモデル。S272）

PAGE13 = (ROOT / 'book/deep-dive/hvac/l1-3-heat-exchanger.md').read_text(encoding='utf-8')
PAGE22_PATH = ROOT / 'book/deep-dive/hvac/l2-2-effectiveness-ntu.md'
OMC = ROOT / 'data/hvac-hx-omc'


def omc_rows():
    with (OMC / 'part_load.csv').open(newline='') as f:
        return list(csv.DictReader(f))


class Exchanger(unittest.TestCase):
    def test_energy_balance_and_ua_lmtd(self):
        for flow in ('counter', 'parallel'):
            r = hx.exchanger(flow, fig.UA, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)
            self.assertAlmostEqual(r['q'], fig.C_H * (fig.T_HI - r['t_hot_out']), places=6)
            self.assertAlmostEqual(r['q'], fig.C_C * (r['t_cold_out'] - fig.T_CI), places=6)
            d1, d2 = hx.end_differences(flow, fig.T_HI, fig.T_CI, r['t_hot_out'], r['t_cold_out'])
            self.assertLess(abs(fig.UA * hx.lmtd(d1, d2) / r['q'] - 1.0), 1e-12)

    def test_counter_beats_parallel_except_when_one_side_is_isothermal(self):
        for ua in fig.UA_SWEEP:
            qc = hx.exchanger('counter', ua, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)['q']
            qp = hx.exchanger('parallel', ua, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)['q']
            self.assertGreater(qc, qp)
            self.assertEqual(hx.exchanger('counter', ua, math.inf, fig.C_C, fig.T_HI, fig.T_CI)['q'],
                             hx.exchanger('parallel', ua, math.inf, fig.C_C, fig.T_HI, fig.T_CI)['q'])

    def test_limits_of_large_ua(self):
        qmax = min(fig.C_H, fig.C_C) * (fig.T_HI - fig.T_CI)
        qp = hx.exchanger('parallel', 1e7, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)['q']
        qc = hx.exchanger('counter', 1e7, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)['q']
        self.assertAlmostEqual(qp / qmax, 1 / 1.8, places=9)
        self.assertAlmostEqual(qc / qmax, 1.0, places=9)
        self.assertAlmostEqual(qmax / 1000, 100.32, places=2)

    def test_prose_numbers_of_l13(self):
        c = hx.exchanger('counter', fig.UA, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)
        p = hx.exchanger('parallel', fig.UA, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)
        self.assertAlmostEqual(100 * (c['q'] / p['q'] - 1), 22.7, places=1)
        self.assertTrue('22.7 %' in PAGE13)
        self.assertAlmostEqual(fig.UA * (fig.T_HI - fig.T_CI) / 1000, 150.0)
        self.assertAlmostEqual(fig.UA * (fig.T_HI - fig.T_CI) / c['q'], 2.35, places=2)
        d1, d2 = hx.end_differences('parallel', fig.T_HI, fig.T_CI, c['t_hot_out'], c['t_cold_out'])
        self.assertAlmostEqual(d2, -8.62, places=2)        # a counter-flow case with the parallel pairing of the ends
        with self.assertRaises(ValueError):
            hx.lmtd(d1, d2)
        for text in ('2.35 倍', '-8.62 K', '55.7 kW', '100.3 kW', '1.005'):
            self.assertTrue(text in PAGE13, text)

    def test_lmtd_solvers(self):
        for ua in (500.0, 1000.0, 2500.0, 10000.0):
            for flow in ('counter', 'parallel'):
                q, steps = hx.q_from_lmtd(flow, ua, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)
                self.assertEqual(steps, 40)
                self.assertLess(abs(q / hx.exchanger(flow, ua, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)['q'] - 1), 1e-11)
        ok = hx.q_fixed_point('counter', 1000.0, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)
        self.assertEqual(ok[2], 'converged')
        bad = hx.q_fixed_point('counter', 2500.0, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)
        self.assertIsNone(bad[0])
        slopes = {r['ua']: r['slope'] for r in fig.lmtd_solve_rows() if r['flow'] == 'counter'}
        self.assertTrue(slopes[1000.0] < 1.0 < slopes[2500.0])

    def test_equal_end_differences(self):
        self.assertEqual(hx.lmtd(10.0, 10.0), 10.0)
        with self.assertRaises(ZeroDivisionError):
            hx.lmtd_naive(10.0, 10.0)
        for row in fig.equal_rows():
            self.assertLess(row['stable_err'], 1e-15)
        self.assertGreater([r for r in fig.equal_rows() if r['delta'] == 1e-15][0]['naive_err'], 0.01)

    def test_amtd_error_grows_with_the_ratio(self):
        errors = [r['amtd_over_lmtd'] for r in fig.amtd_rows()]
        self.assertEqual(errors, sorted(errors))
        self.assertLess(errors[1], 0.0137 + 1e-4)        # ratio 1.5

    def test_eps_forms(self):
        for ntu in (0.1, 1.0, 5.0):
            self.assertAlmostEqual(hx.eps_counter(ntu, 1.0), ntu / (1 + ntu), places=14)
            self.assertAlmostEqual(hx.eps_counter(ntu, 0.0), hx.eps_parallel(ntu, 0.0), places=14)
            self.assertAlmostEqual(hx.eps_counter(ntu, 1 - 1e-12), ntu / (1 + ntu), places=10)
        self.assertLess(abs(hx.eps_counter_naive(1.5, 1 - 1e-12) - 0.6), 1e-4)
        self.assertGreater(abs(hx.eps_counter_naive(1.5, 1 - 1e-15) - 0.6), 0.005)
        self.assertEqual(hx.ntu_counter(hx.eps_counter(1.3, 0.7), 0.7) > 1.29999, True)

    def test_cells(self):
        rows = fig.cell_rows()
        self.assertAlmostEqual(rows[0]['counter'], rows[0]['parallel'], places=6)        # one mixed cell cannot know the arrangement
        for r in rows:
            self.assertLess(r['counter_err'], 0)
            self.assertLess(r['parallel_err'], 0)
        for r in rows[4:]:
            self.assertTrue(0.9 < r['counter_order'] < 1.1 and 0.9 < r['parallel_order'] < 1.1)
        for r in fig.cr_cells_rows():
            self.assertTrue(0.95 < r['order_32_64'] < 1.05 and 0.95 < r['order_64_128'] < 1.05, r)


class PartLoad(unittest.TestCase):
    def test_nominal_point_reproduces_the_design_duty(self):
        for m_a in (0.8, 1.2):
            nom = hx.coil_nominal(0.6, 353.15, 283.15, 0.25, m_a)
            for dep in (True, False):
                q, e, ua, _ = hx.coil_duty(nom, 1.0, 353.15, 283.15, dep)
                self.assertAlmostEqual(q, nom['q_nom'], places=6)
                self.assertAlmostEqual(e, 0.6, places=12)
                self.assertAlmostEqual(ua, nom['ua'], places=9)

    def test_flow_dependent_ua_lowers_the_duty_and_the_share_decides_by_how_much(self):
        shares = fig.share_rows()
        const = [r['frac_const'] for r in shares]
        var = [r['frac_var'] for r in shares]
        self.assertAlmostEqual(const[0], const[2], places=3)        # the constant-UA fraction hardly depends on r (the nominal UA is fixed)
        self.assertEqual(var, sorted(var, reverse=True))
        for v, c_ in zip(var, const):
            self.assertLess(v, c_)

    def test_cmin_switches_and_epsilon_rises_as_the_flow_falls(self):
        nom = hx.coil_nominal(0.6, 353.15, 283.15, 0.25, 0.8)
        eps = [hx.coil_duty(nom, f, 353.15, 283.15, True)[1] for f in (0.5, 0.25, 0.1)]
        self.assertEqual(eps, sorted(eps))
        f_switch = nom['c_a'] / nom['c_w']
        self.assertAlmostEqual(f_switch, 0.769, places=3)

    def test_prose_numbers_of_l22(self):
        text = PAGE22_PATH.read_text(encoding='utf-8') if PAGE22_PATH.is_file() else ''
        rows = {(r['air'], r['f']): r for r in fig.part_load_rows()}
        self.assertAlmostEqual(100 * rows[('a', 0.5)]['frac_const'], 80.3, places=1)
        self.assertAlmostEqual(100 * rows[('a', 0.5)]['frac_var'], 71.9, places=1)
        nom = hx.coil_nominal(0.6, 353.15, 283.15, 0.25, 0.8)
        self.assertAlmostEqual(hx.coil_duty(nom, 0.1, 353.15, 283.15, False)[1], 0.9998, places=4)      # eps at 10 % water, UA constant
        self.assertAlmostEqual(nom['c_a'] / nom['c_w'], 0.769, places=3)                                  # water flow where C_w = C_a
        wrong = hx.eps_counter(fig.UA / fig.C_H, 0.8)                                                     # NTU built with C_max
        q_ok = hx.exchanger('counter', fig.UA, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI)['q']
        q_wrong = wrong * fig.C_C * (fig.T_HI - fig.T_CI)
        self.assertAlmostEqual(wrong, 0.5747, places=4)
        self.assertAlmostEqual(q_wrong / 1000, 57.66, places=2)
        self.assertAlmostEqual(100 * (1 - q_wrong / q_ok), 9.6, places=1)
        self.assertAlmostEqual(hx.eps_counter(1.0, 0.8) - hx.eps_parallel(1.0, 0.8), 0.062, places=3)
        self.assertAlmostEqual(hx.discretized_q('counter', 1, fig.UA, fig.C_H, fig.C_C, fig.T_HI, fig.T_CI) / 1000, 40.64, places=2)
        self.assertAlmostEqual(100 * rows[('a', 0.5)]['frac_const'] - 100 * rows[('a', 0.5)]['frac_var'], 8.4, places=1)
        omc = fig.omc_compare()
        self.assertEqual(sum(1 for r in omc if r['z'] < 0.97), 74)
        if text:
            for s in ('80.3', '71.9', '0.9998', '76.9 %', '57.66 kW', '9.6 %', '40.64 kW', '全 74 行', 
                      '66.5〜80.3 %', '1.5 %'):
                self.assertTrue(s in text, s)


class OmcRecord(unittest.TestCase):
    def test_provenance(self):
        prov = json.loads((OMC / 'provenance.json').read_text(encoding='utf-8'))
        self.assertTrue(prov['omc'].startswith('v1.28.0-dev'))
        self.assertEqual(prov['buildings'], '12.1.2')
        self.assertEqual(prov['modelica'], '4.1.0')
        self.assertIn('1.27.2', prov['not_run_in'])
        self.assertEqual((OMC / 'omc_messages.txt').read_text(encoding='utf-8').strip(), '')

    def test_python_agrees_with_omc_except_in_the_regularized_band(self):
        rows = fig.omc_compare()
        self.assertEqual(len(rows), 4 * 19)
        for r in rows:
            self.assertLess(abs(r['rel_ua']), 1e-12, r)                 # UA from the Buildings relations: the same numbers
            if r['z'] < 0.97:
                self.assertLess(abs(r['rel_q']), 1e-8, r)               # exact epsilon-NTU against Buildings' epsilon_C
        band = [r for r in rows if r['z'] >= 0.97]
        self.assertEqual([(r['case'], round(r['f'], 2)) for r in band], [('a_dep', 0.75), ('a_const', 0.75)])
        for r in band:
            self.assertTrue(1e-4 < abs(r['rel_q']) < 3e-4, r)

    def test_omc_file_has_the_four_cases_and_the_design_duty(self):
        rows = omc_rows()
        self.assertEqual({r['case'] for r in rows}, {'a_dep', 'a_const', 'b_dep', 'b_const'})
        first = {r['case']: float(r['q_w']) for r in rows if r['t_s'] == '0'}
        self.assertAlmostEqual(first['a_dep'], 0.6 * 0.8 * 1005.45 * 70.0, delta=1e-3)
        self.assertAlmostEqual(first['b_dep'], 0.6 * 0.25 * 4184.0 * 70.0, delta=1e-3)


# --- 確かめる問い（book/deep-dive/hvac/exercises/hx.md） -------------------------------------------------------------

EXERCISES = ROOT / 'book/deep-dive/hvac/exercises/hx.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L1-3-1')
def _():
    q = 2000.0 * 30
    d1, d2 = 90 - 45, 60 - 20
    return [q / 1000, q, 30, 45 - 20, q / 25, d2, hx.lmtd(d1, d2), q / hx.lmtd(d1, d2), hx.amtd(d1, d2), 100 * (hx.amtd(d1, d2) / hx.lmtd(d1, d2) - 1), d1 / d2,
            100 * (hx.amtd(1.1, 1.0) / hx.lmtd(1.1, 1.0) - 1), 1.1]


@check('L1-3-2')
def _():
    args = (3000.0, 3000.0, 2000.0, 363.15, 293.15)
    c, p = hx.exchanger('counter', *args), hx.exchanger('parallel', *args)
    return [c['q'] / 1000, p['q'] / 1000, c['q'] / p['q'], c['ntu'], c['cr'], c['t_hot_out'] - 273.15, c['t_cold_out'] - 273.15, p['t_hot_out'] - 273.15, p['t_cold_out'] - 273.15]


@check('L1-3-3')
def _():
    a = hx.exchanger('counter', 1000.0, math.inf, 1672.0, 353.15, 293.15)['q'] / 1000
    b = hx.exchanger('parallel', 1000.0, math.inf, 1672.0, 353.15, 293.15)['q'] / 1000
    return [a, b]


@check('L2-2-1')
def _():
    e = hx.eps_counter(2.0, 0.5)
    q = e * 1000 * 50
    return [e, q / 1000, 30 + q / 1000, 80 - q / 2000, 50, q]


@check('L2-2-2')
def _():
    out = []
    errs = {}
    for n in (10, 20, 40, 49, 50):
        q = hx.discretized_q('counter', n, 1000.0, 1000.0, 1000.0, 353.15, 293.15)
        errs[n] = q / 30000.0 - 1
        if n < 49:
            out += [q / 1000, 100 * errs[n]]
    out += [math.log2(errs[10] / errs[20]), math.log2(errs[20] / errs[40])]
    out += [10 * 100 * abs(errs[10]), 20 * 100 * abs(errs[20]), 40 * 100 * abs(errs[40]), 100 * abs(errs[49]), 100 * abs(errs[50]), 49, 50]
    return out


@check('L2-2-3')
def _():
    nom = hx.coil_nominal(0.6, 353.15, 283.15, 0.25, 0.8)
    q1 = hx.coil_duty(nom, 1.0, 353.15, 283.15, True)[0]
    out = []
    for dep in (True, False):
        q, e, ua, _ = hx.coil_duty(nom, 0.4, 353.15, 283.15, dep)
        out += [q / 1000, 100 * q / q1, e]
    return out + [nom['c_a'] / nom['c_w'], 0.72, 0.83]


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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）hx'))
        self.assertEqual(set(self.problems), set(self.ans))
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
            if '実行' in ks:
                self.assertRegex(body, r'hx\.[a-z_]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')
        for page in ('L1-3', 'L2-2'):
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
        row = re.search(r'\[exercises/hx\.md\]\(exercises/hx\.md\) \| [^|]+\| (\d+) \|', index)
        self.assertTrue(row)
        self.assertEqual(int(row.group(1)), len(self.problems))

    def test_links_exist(self):
        for target in re.findall(r'\]\((\.\./[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


class Chapter07Watch(unittest.TestCase):
    def test_the_msl_watch_of_chapter_7_is_still_alive_outside_hvac_experiments(self):
        watch = (ROOT / 'tests/test_ch07_msl_usage.py').read_text(encoding='utf-8')
        self.assertIn('def test_only_package_mo_names_msl_classes', watch)
        self.assertIn("'hvac-experiments' not in path.parts", watch)
        outside = [p for p in (ROOT / 'src/Modelica').rglob('*.mo') if p.name != 'package.mo' and 'hvac-experiments' not in p.parts and p.relative_to(ROOT / 'src/Modelica').as_posix() not in MSL_BY_DESIGN]
        self.assertTrue(outside)
        for path in outside:
            self.assertIsNone(re.search(r'\bModelica\.\w', path.read_text(encoding='utf-8')), path.name)
        self.assertIn('Modelica.', (ROOT / 'src/Modelica/hvac-experiments/hx/HxPartLoad.mo').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
