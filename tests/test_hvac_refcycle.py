"""熱流体・設備の物理の掘り下げ資料（hvac）の冷凍サイクルのページ L1-5・L2-8・L3-4 の実験の性質と、ページの数字の一致（S221）。標準ライブラリだけ、通信しない。

実験は src/Python/hvac/refcycle.py、図と表は src/Python/figures/fig_hvac_refcycle.py。omc は呼ばない:
R134a の値は data/hvac-refcycle-omc/ の CSV（src/Modelica/hvac-experiments/refcycle/refresh_hvac_refcycle.py が手元の omc 1.28.0-dev.beta.2 で
Modelica.Media.R134a.R134a_ph を呼んで書いた）を読み、Python は収支の計算だけをする。確かめる問い（book/deep-dive/hvac/exercises/refcycle.md）の
解答の数字も、ここで計算し直して照合する。`python3 tests/test_hvac_refcycle.py --dump` は、各問いの値を表示する。
"""
import atexit
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))

import fig_hvac_refcycle as fig  # noqa: E402
import refcycle as rc  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
OMC = ROOT / 'data/hvac-refcycle-omc'
TE, TC = 273.15, 313.15


def read(path):
    return Path(path).read_text(encoding='utf-8')


ROWS = rc.cases()


class Record(unittest.TestCase):
    def test_the_omc_record_has_the_expected_shape(self):
        self.assertEqual(len(ROWS), 476)
        self.assertEqual(len(rc.saturation()), 61)
        self.assertEqual(len(rc.read('edges.csv')), 25)
        self.assertEqual(len(rc.nist_comparison()), 8)
        self.assertEqual(sorted({int(r['g']) for r in ROWS}), [0, 1, 2, 3, 4, 5, 6])

    def test_provenance_names_the_versions_and_the_pages_say_them(self):
        prov = json.loads(read(OMC / 'provenance.json'))
        self.assertIn('1.28.0-dev.beta.2', prov['omc'])
        self.assertEqual(prov['msl'], '4.1.0')
        self.assertIn('1.27.2', prov['ci_version_not_run'])
        for name in ('l1-5-refrigeration-cycle', 'l2-8-cycle-losses', 'l3-4-r134a-media'):
            page = read(DEEP / f'{name}.md')
            self.assertIn('omc v1.28.0-dev.beta.2', page)
            self.assertIn('1.27.2 では未実行', page)
        self.assertIn('MSL は 4.1.0', read(DEEP / 'l1-5-refrigeration-cycle.md'))

    def test_the_record_holds_no_absolute_path_of_a_machine(self):
        for p in OMC.iterdir():
            self.assertNotIn('/home/', p.read_text(encoding='utf-8'), p.name)

    def test_the_python_module_imports_only_csv_and_pathlib_and_has_no_property_library(self):
        text = read(ROOT / 'src/Python/hvac/refcycle.py')
        self.assertEqual(re.findall(r'^(?:import|from) .*$', text, re.M), ['import csv', 'from pathlib import Path'])


class Cycle(unittest.TestCase):
    def test_the_energy_balance_closes_in_every_row(self):
        for r in ROWS:
            b = rc.balance(r)
            self.assertLess(abs(b['closure']), 1e-6, r)
            self.assertAlmostEqual(b['cop_h'], b['cop_c'] + 1.0, places=9)

    def test_the_balance_agrees_with_the_cop_the_omc_model_wrote(self):
        worst = 0.0
        for r in ROWS:
            b = rc.balance(r)
            worst = max(worst, abs(b['cop_c'] / r['cop_cool'] - 1), abs(b['cop_h'] / r['cop_heat'] - 1))
        self.assertLess(worst, 1e-9)

    def test_the_base_cycle_of_l1_5(self):
        c = rc.one(ROWS, 0)
        b = rc.balance(c)
        self.assertAlmostEqual(c['pe'] / 1000, 292.8, places=1)
        self.assertAlmostEqual(c['pc'] / 1000, 1016.6, places=1)
        self.assertAlmostEqual(b['q_e'] / 1000, 142.19, places=2)
        self.assertAlmostEqual(b['w'] / 1000, 25.88, places=2)
        self.assertAlmostEqual(b['cop_c'], 5.494, places=3)
        self.assertAlmostEqual(c['T2'] - 273.15, 44.5, places=1)
        self.assertAlmostEqual(rc.carnot_cool(TE, TC), 6.829, places=3)
        self.assertAlmostEqual(rc.carnot_heat(TE, TC), 7.829, places=3)
        self.assertLess(b['cop_c'], rc.carnot_cool(TE, TC))

    def test_the_cop_rises_with_the_evaporating_and_falls_with_the_condensing_temperature(self):
        te = [rc.balance(r)['cop_c'] for r in sorted(rc.group(ROWS, 1), key=lambda r: r['Te'])]
        tc = [rc.balance(r)['cop_c'] for r in sorted(rc.group(ROWS, 2), key=lambda r: r['Tc'])]
        self.assertTrue(all(a < b for a, b in zip(te, te[1:])))
        self.assertTrue(all(a > b for a, b in zip(tc, tc[1:])))
        for r in rc.group(ROWS, 1) + rc.group(ROWS, 2):
            self.assertLess(rc.balance(r)['cop_c'], rc.carnot_cool(r['Te'], r['Tc']))

    def test_the_expander_closes_most_of_the_gap_to_carnot(self):
        for te, tc in ((0.0, 40.0), (-20.0, 40.0), (10.0, 40.0), (0.0, 70.0)):
            c = next(r for r in ROWS if r['g'] in (0, 1, 2) and abs(r['Te'] - (te + 273.15)) < 1e-6 and abs(r['Tc'] - (tc + 273.15)) < 1e-6)
            cx = rc.expander_cop(c, c['Te'], c['Tc'])[0]
            cop, car = rc.balance(c)['cop_c'], rc.carnot_cool(c['Te'], c['Tc'])
            self.assertTrue(cop < cx < car)
            self.assertTrue(0.98 < (cx - cop) / (car - cop) < 0.995, (te, tc))

    def test_cop_is_proportional_to_the_efficiency_and_the_heating_cop_is_not(self):
        base = rc.balance(rc.one(ROWS, 3, eta=1.0))
        for eta in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
            c = rc.one(ROWS, 3, eta=eta)
            b = rc.balance(c)
            self.assertAlmostEqual(b['cop_c'] / eta, base['cop_c'], places=9)
            self.assertAlmostEqual(b['q_e'], base['q_e'], places=6)
            self.assertAlmostEqual(b['cop_h'], b['cop_c'] + 1, places=9)
        low = rc.balance(rc.one(ROWS, 3, eta=0.5))
        self.assertAlmostEqual(low['cop_c'] / base['cop_c'], 0.5, places=9)
        self.assertGreater(low['cop_h'] / base['cop_h'], 0.5)
        self.assertAlmostEqual(rc.one(ROWS, 3, eta=0.5)['T2'] - 273.15, 68.7, places=1)

    def test_superheat_inside_the_evaporator_raises_the_cop_in_every_searched_case(self):
        n = 0
        for g in (4, 6):
            pool = rc.group(ROWS, g)
            for r in pool:
                if r['dTsh'] == 0.0:
                    continue
                ref = next(x for x in pool if x['Te'] == r['Te'] and x['Tc'] == r['Tc'] and x['eta'] == r['eta'] and x['dTsh'] == 0.0)
                b, b0 = rc.balance(r), rc.balance(ref)
                self.assertGreater(b['cop_c'], b0['cop_c'], r)
                self.assertLess(r['d1'], ref['d1'])                                       # the suction density falls
                self.assertLess(rc.useless_superheat_cop(ref, r), b0['cop_c'], r)         # ... and a superheat not counted as cooling lowers it
                n += 1
        self.assertEqual(n, 168)

    def test_subcooling_raises_the_cooling_cop_by_about_five_percent_per_five_kelvin_at_the_base(self):
        base = rc.balance(rc.one(ROWS, 5, Te=TE, Tc=TC, dTsc=0.0, eta=1.0))
        for d, want in ((5.0, 5.2), (10.0, 10.3), (20.0, 20.3)):
            c = rc.one(ROWS, 5, Te=TE, Tc=TC, dTsc=d, eta=1.0)
            b = rc.balance(c)
            self.assertAlmostEqual((b['cop_c'] / base['cop_c'] - 1) * 100, want, places=1)
            self.assertAlmostEqual(b['w'], base['w'], places=6)                          # the compressor work does not change at a fixed pc
        for r in rc.group(ROWS, 5):
            if r['dTsc'] > 0.0:
                ref = next(x for x in rc.group(ROWS, 5) if x['Te'] == r['Te'] and x['Tc'] == r['Tc'] and x['eta'] == r['eta'] and x['dTsc'] == 0.0)
                self.assertGreater(rc.balance(r)['cop_c'], rc.balance(ref)['cop_c'])


class Media(unittest.TestCase):
    def test_the_isentropic_error_of_msl_is_a_band_in_the_evaporating_temperature(self):
        st = rc.isentropic_stats(ROWS)
        self.assertEqual((st['n'], st['n_bad']), (476, 74))
        self.assertAlmostEqual(st['max_ds_msl'], 6.11, places=2)
        self.assertAlmostEqual(st['max_dh'] / 1000, 1.94, places=2)
        self.assertAlmostEqual(st['max_cop_over'] * 100, 12.4, places=1)
        self.assertLess(st['max_ds_bis'], 1e-6)                    # the bisection is on the entropy to 1e-6 J/(kg K)
        self.assertLess(st['max_ds_tight'], 1e-6)                  # the same iteration with tolerance 1e-9 is accurate
        self.assertLess(st['max_tight_vs_bis'], 1e-6)
        sweep = {round(r['Te'] - 273.15, 1): r for r in rc.group(ROWS, 1)}
        self.assertLess(abs(sweep[-20.0]['ds_msl']), 1e-3)
        self.assertLess(sweep[0.0]['ds_msl'], -6.0)
        self.assertLess(abs(sweep[10.0]['ds_msl']), 1e-3)
        c = rc.one(ROWS, 0)
        self.assertAlmostEqual(rc.balance(c, 'h2s_msl')['cop_c'], 5.938, places=3)
        self.assertAlmostEqual(rc.balance(c)['cop_c'], 5.494, places=3)

    def test_the_reference_state_is_the_iir_zero(self):
        ref = rc.reference_state()
        self.assertAlmostEqual(ref['h_l_0'] / 1000, 200.0, places=2)
        self.assertAlmostEqual(ref['s_l_0'], 1000.0, places=1)
        self.assertAlmostEqual(ref['h_l_m40'] / 1000, 148.14, places=2)
        self.assertAlmostEqual(ref['s_l_m40'], 795.6, places=1)

    def test_msl_saturation_agrees_with_the_nist_rows(self):
        rows = rc.nist_comparison()
        self.assertEqual(len(rows), 8)
        self.assertLess(max(abs(r[1]) for r in rows), 0.005)
        self.assertLess(max(max(abs(r[2]), abs(r[3])) for r in rows), 0.02)
        self.assertLess(max(max(abs(r[4]), abs(r[5])) for r in rows), 1e-4)

    def test_calls_outside_the_range_return_values_without_an_error(self):
        edges = rc.read('edges.csv')
        sat_p = {e['a']: e['value'] for e in edges if int(e['kind']) == 1}
        self.assertLess(sat_p[150.0], 0.0)
        self.assertAlmostEqual(sat_p[169.85], 389.56, places=1)
        self.assertLess(sat_p[380.0], -1e10)
        self.assertGreater(sat_p[374.2], 4.0e6)
        msg = read(OMC / 'messages.txt')
        self.assertIn('too close to the two-phase region', msg)


_BUILT = {}


def built():
    """One build of the figure module per test run: (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_refcycle_test_')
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
                self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-refcycle' / name).read_bytes(), f'{name}: data/hvac-refcycle が最新でない')
                if name.endswith('.svg'):
                    self.assertLess(len((a / name).read_bytes()), 40000)
            self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-refcycle').iterdir()), names)

    def test_every_claim_is_in_the_pages(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 100)


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/refcycle.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L1-5-1')
def _():
    h1, h2, h3 = 398.60, 424.48, 256.41
    q_e, w, q_c = h1 - h3, h2 - h1, h2 - h3
    return [q_e, w, q_c, q_e / w, q_c / w]


@check('L1-5-2')
def _():
    c = rc.one(ROWS, 1, Te=253.15, Tc=313.15)
    cop, car = rc.balance(c)['cop_c'], rc.carnot_cool(253.15, 313.15)
    return [cop, car, cop / car]


@check('L1-5-3')
def _():
    return [rc.carnot_cool(TE, TC), rc.carnot_heat(TE, TC)]


@check('L2-8-1')
def _():
    q_e, w1, eta = 142.19, 25.88, 0.8
    w = w1 / eta
    return [w, q_e / w, q_e + w, (q_e + w) / w]


@check('L2-8-2')
def _():
    sh0 = rc.one(ROWS, 4, Te=TE, Tc=TC, dTsh=0.0, eta=1.0)
    c = rc.one(ROWS, 4, Te=TE, Tc=TC, dTsh=10.0, eta=1.0)
    a, b = rc.balance(c)['cop_c'], rc.useless_superheat_cop(sh0, c)
    base = rc.balance(sh0)['cop_c']
    return [a, (a / base - 1) * 100, b, (b / base - 1) * 100]


@check('L2-8-3')
def _():
    c0 = rc.balance(rc.one(ROWS, 5, Te=TE, Tc=TC, dTsc=0.0, eta=1.0))
    c = rc.balance(rc.one(ROWS, 5, Te=TE, Tc=TC, dTsc=10.0, eta=1.0))
    return [c['cop_c'] - c0['cop_c'], c0['cop_c'], c0['cop_h']]


@check('L3-4-1')
def _():
    c = rc.one(ROWS, 0)
    off = 148.14
    return [c['h1'] / 1000 - off, c['h3'] / 1000 - off, (c['h1'] - c['h4']) / 1000]


@check('L3-4-2')
def _():
    c = rc.one(ROWS, 0)
    msl, bis = rc.balance(c, 'h2s_msl')['cop_c'], rc.balance(c)['cop_c']
    return [msl, bis, (msl / bis - 1) * 100, c['ds_msl']]


@check('L3-4-3')
def _():
    sat_p = {e['a']: e['value'] for e in rc.read('edges.csv') if int(e['kind']) == 1}
    return [sat_p[380.0], sat_p[150.0]]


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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）refcycle'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 9)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in ('L1-5', 'L2-8', 'L3-4'):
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
        row = re.search(r'\[exercises/refcycle\.md\]\(exercises/refcycle\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に refcycle.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
