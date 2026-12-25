"""熱流体・設備の物理の掘り下げ資料（hvac）の熱的快適のページ L2-18 の実験の性質と、ページの数字の一致、L3-12（国内の規準の読み方）の条文の言い換えの照合（S231）。
標準ライブラリだけ、通信しない。

実験は src/Python/hvac/comfort.py、図と表は src/Python/figures/fig_hvac_comfort.py。omc は呼ばない（Buildings の Fanger も動かさない）。PMV・PPD の式は有料の規格の内容で、
このリポジトリは実装しない（試験がそれを見張る）。部屋・窓・人・温度はすべて仮定か合成。L3-12 が引く法令の文は data/hvac-comfort-ref/law_excerpt.txt の抜粋（e-Gov の応答から写したもの）と照合する。
確かめる問い（book/deep-dive/hvac/exercises/comfort.md）の解答の数字も、ここで計算し直して照合する。`python3 tests/test_hvac_comfort.py --dump` は各問いの値を表示する。
"""
import ast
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

import comfort as K  # noqa: E402
import fig_hvac_comfort as fig  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
PAGE = DEEP / 'l2-18-thermal-comfort.md'
CODES = DEEP / 'l3-12-domestic-codes.md'
EXCERPT = ROOT / 'data/hvac-comfort-ref/law_excerpt.txt'


def read(path):
    return Path(path).read_text(encoding='utf-8')


class Record(unittest.TestCase):
    def test_the_module_imports_only_the_standard_library_and_the_hvac_modules(self):
        text = read(ROOT / 'src/Python/hvac/comfort.py')
        self.assertEqual(re.findall(r'^(?:import|from) .*$', text, re.M),
                         ['import math', 'import sys', 'from pathlib import Path', 'import envelope as ev  # noqa: E402', 'import vent as V  # noqa: E402'])

    def test_there_is_no_pmv_or_ppd_in_the_code(self):
        # 有料の規格（ISO 7730・ASHRAE 55）の式は実装しない。関数・変数・引数の名前に PMV・PPD・着衣・代謝を持ち込まない
        for path in (ROOT / 'src/Python/hvac/comfort.py', ROOT / 'src/Python/figures/fig_hvac_comfort.py'):
            names = set()
            for node in ast.walk(ast.parse(read(path))):
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    names.add(node.name)
                elif isinstance(node, ast.Name):
                    names.add(node.id)
                elif isinstance(node, ast.arg):
                    names.add(node.arg)
                elif isinstance(node, ast.Attribute):
                    names.add(node.attr)
            for name in names:
                for word in ('pmv', 'ppd', 'clo', 'metabolic', 'met_', 'fanger', 'skin'):
                    self.assertNotIn(word, name.lower(), f'{path.name}: {name}')

    def test_the_page_says_what_is_assumed_and_what_is_not_reproduced(self):
        text = read(PAGE)
        for word in ('仮定', '合成', '再現しない', '有料の規格', '動かして'):
            self.assertIn(word, text, word)
        self.assertIn('式は書かず、実装もしません', text)
        self.assertIn('実験なし', read(CODES))

    def test_the_data_folders_hold_no_absolute_path_of_a_machine(self):
        for folder in ('data/hvac-comfort', 'data/hvac-comfort-ref'):
            for p in (ROOT / folder).iterdir():
                self.assertNotIn('/home/', p.read_text(encoding='utf-8'), p.name)


class Geometry(unittest.TestCase):
    def test_the_six_walls_see_all_of_the_sphere_and_the_closed_form_matches_the_integral(self):
        for px, py in ((4.0, 0.5), (4.0, 2.0), (1.0, 4.0), (6.5, 1.2), (0.3, 0.3)):
            f, n = K.view_factors(px, py), K.view_factors(px, py, numeric=True)
            self.assertAlmostEqual(sum(f.values()), 1.0, places=12)
            for k in f:
                self.assertAlmostEqual(f[k], n[k], delta=3e-5, msg=k)

    def test_a_sphere_in_front_of_an_infinite_plane_sees_half_of_it_and_a_window_in_a_wall_sees_part_of_it(self):
        self.assertAlmostEqual(K.solid_angle(1.0, -1e7, 1e7, -1e7, 1e7) / (4 * math.pi), 0.5, places=6)
        f = K.view_factors(4.0, 1.0)
        self.assertAlmostEqual(f['window'] + f['wall_rest'], K.solid_angle(1.0, -4.0, 4.0, -1.1, 1.9) / (4 * math.pi), places=12)
        self.assertAlmostEqual(f['wall_left'], f['wall_right'], places=12)      # the person stands at mid-width

    def test_the_window_looks_smaller_than_its_area_share_beyond_the_crossing_and_larger_nearer(self):
        cross = K.crossing_distance(4.0)
        self.assertAlmostEqual(cross, 3.086, delta=0.001)
        share = K.areas(4.0)['window'] / K.A_BOX
        self.assertAlmostEqual(share, 8.0 / 158.0, places=12)
        for d in (0.5, 1.0, 2.0, 3.0):
            self.assertGreater(K.view_factors(4.0, d)['window'], share, d)
        for d in (3.2, 4.0, 4.7):
            self.assertLess(K.view_factors(4.0, d)['window'], share, d)

    def test_the_window_factor_falls_with_the_distance_and_rises_with_the_width(self):
        vals = [K.view_factors(4.0, d)['window'] for d in (0.3, 0.5, 1.0, 2.0, 3.0, 4.0)]
        self.assertEqual(sorted(vals, reverse=True), vals)
        for d in (0.5, 2.0):
            w = [K.view_factors(4.0, d, width)['window'] for width in (2.0, 4.0, 8.0)]
            self.assertEqual(sorted(w), w)
        # four times the area does not give four times the factor
        self.assertLess(K.view_factors(4.0, 1.0, 8.0)['window'] / K.view_factors(4.0, 1.0, 2.0)['window'], 2.0)

    def test_the_surface_temperatures_are_the_ones_of_l2_13_and_the_assumed_window_is_warmer(self):
        t = K.surface_temps(22.0 + K.T0, K.T0)
        self.assertAlmostEqual(t['window'] - K.T0, 5.979, delta=0.001)
        self.assertAlmostEqual(K.surface_temps(22.0 + K.T0, K.T0, 'u2')['window'] - K.T0, 16.137, delta=0.001)
        self.assertAlmostEqual(t['wall_rest'] - K.T0, 20.397, delta=0.001)
        self.assertEqual({t[k] for k in ('wall_far', 'wall_left', 'wall_right', 'floor', 'ceiling')}, {22.0 + K.T0})

    def test_the_mean_radiant_temperature_by_view_factors_is_cooler_near_the_window_and_the_linear_mean_is_close_to_the_fourth_power_mean(self):
        near, far = K.person_case(0.5), K.person_case(4.0)
        self.assertLess(near['top_view'], near['top_area'])
        self.assertGreater(far['top_view'], far['top_area'])
        self.assertAlmostEqual(near['top_area'], 21.39, delta=0.01)
        for d in fig.DISTANCES:
            for w in ('single', 'u2'):
                r = K.person_case(d, w)
                self.assertTrue(0 < r['mrt_view4'] - r['mrt_view'] < 0.26, (d, w))
                self.assertLess(r['mrt_view'], 22.0)


class Operative(unittest.TestCase):
    def test_the_operative_temperature_is_between_the_two_and_the_weight_is_hc_over_hc_plus_hr(self):
        hr = K.h_r()
        self.assertAlmostEqual(hr, 5.1426, places=4)
        for hc in (1.5, 3.0, 5.0, 10.0):
            w = K.air_weight(hc)
            self.assertAlmostEqual(w, hc / (hc + hr), places=12)
            to = K.operative(22.0 + K.T0, 18.0 + K.T0, hc) - K.T0
            self.assertAlmostEqual(to, 18.0 + 4.0 * w, places=9)
            self.assertTrue(18.0 < to < 22.0)
        self.assertAlmostEqual(K.air_weight(hr), 0.5, places=12)

    def test_the_air_speed_form_of_the_secondary_source_is_a_half_at_0_1_m_per_s_and_implies_hc_equal_to_hr(self):
        self.assertAlmostEqual(K.air_weight_velocity(0.1), 0.5, places=12)
        self.assertAlmostEqual(K.h_c_from_velocity(0.1), K.h_r(), places=12)
        for v in (0.05, 0.1, 0.2, 0.5, 1.0):
            self.assertAlmostEqual(K.air_weight(K.h_c_from_velocity(v)), K.air_weight_velocity(v), places=12)
        vs = [K.air_weight_velocity(v) for v in (0.05, 0.1, 0.2, 0.5)]
        self.assertEqual(sorted(vs), vs)
        # the h_c = 3 of L2-13 is 0.034 m/s in that form
        self.assertAlmostEqual((3.0 / K.h_r()) ** 2 / 10.0, 0.034, delta=0.0005)

    def test_the_air_temperature_that_holds_the_operative_temperature(self):
        for d in (0.5, 1.0, 4.0):
            for w in ('single', 'u2'):
                ta = K.air_for_operative(d, 20.0, w)
                self.assertAlmostEqual(K.person_case(d, w, t_air_c=ta)['top_view'], 20.0, places=6)
        self.assertGreater(K.air_for_operative(0.5, 20.0, 'single'), K.air_for_operative(0.5, 20.0, 'u2'))
        self.assertGreater(K.air_for_operative(0.5, 20.0, 'u2'), 20.0)
        self.assertAlmostEqual(K.air_temperature_for(18.0, 20.0, 3.0), (20.0 - (1 - K.air_weight(3.0)) * 18.0) / K.air_weight(3.0), places=12)


class Heating(unittest.TestCase):
    def test_the_two_node_balances_close_and_the_operative_temperature_is_the_target(self):
        for n in (0.2, 1.0, 2.0):
            for f in (0.0, 0.3, 1.0):
                r = K.two_node(20.0, 0.0, f, n)
                self.assertAlmostEqual(r['residual_air'], 0.0, places=8)
                self.assertAlmostEqual(r['residual_surface'], 0.0, places=8)
                self.assertAlmostEqual(r['q'], r['q_vent'] + r['q_env'], places=8)
                self.assertAlmostEqual(K.air_weight(3.0) * r['t_air'] + (1 - K.air_weight(3.0)) * r['t_surface'], 20.0, places=9)

    def test_with_the_heat_in_the_air_the_air_temperature_does_not_depend_on_the_ventilation(self):
        temps = [K.two_node(20.0, 0.0, 0.0, n)['t_air'] for n in (0.2, 0.5, 1.0, 2.0)]
        self.assertAlmostEqual(max(temps) - min(temps), 0.0, places=9)
        self.assertAlmostEqual(temps[0], 22.73, delta=0.005)

    def test_the_surface_heating_needs_more_heat_below_the_break_even_and_less_above_and_the_break_even_is_the_ratio_of_the_conductances(self):
        nstar = K.breakeven_ach(1.0)
        self.assertAlmostEqual(nstar, 1.609, delta=0.001)
        self.assertAlmostEqual(K.g_vent(nstar), K.g_so() * 3.0 / K.h_r(), places=6)
        self.assertAlmostEqual(K.g_so() * 3.0 / K.h_r(), 65.0, delta=0.05)
        for n in (0.2, 1.0, 1.6):
            self.assertGreater(K.two_node(20.0, 0.0, 1.0, n)['q'], K.two_node(20.0, 0.0, 0.0, n)['q'])
        for n in (1.7, 2.0, 4.0):
            self.assertLess(K.two_node(20.0, 0.0, 1.0, n)['q'], K.two_node(20.0, 0.0, 0.0, n)['q'])

    def test_the_break_even_does_not_depend_on_the_share_the_outdoor_temperature_or_the_surface_convection_but_on_the_body_coefficient(self):
        base = K.breakeven_ach(1.0)
        self.assertAlmostEqual(K.breakeven_ach(0.5), base, places=6)
        self.assertAlmostEqual(K.breakeven_ach(1.0, t_out_c=-10.0), base, places=6)
        old = K.HC_SURFACE
        try:
            K.HC_SURFACE = 6.0
            self.assertAlmostEqual(K.breakeven_ach(1.0), base, places=6)
        finally:
            K.HC_SURFACE = old
        vals = [K.breakeven_ach(1.0, hc_body=hc) for hc in (1.5, 3.0, 5.0, 10.0)]
        self.assertEqual(sorted(vals), vals)
        self.assertAlmostEqual(vals[0], 0.80, delta=0.005)
        self.assertAlmostEqual(vals[2], 2.68, delta=0.005)
        self.assertAlmostEqual(vals[3], 5.36, delta=0.005)

    def test_the_lumped_envelope_conductance_is_the_g_of_l1_6_without_the_inner_film(self):
        self.assertAlmostEqual(K.G_ENV, 100.81, places=2)
        self.assertAlmostEqual(1.0 / K.g_so(), 1.0 / K.G_ENV - 0.13 / 138.0, places=12)
        self.assertAlmostEqual(K.g_so(), 111.39, places=2)
        self.assertAlmostEqual(K.g_vent(1.0), 40.38, places=2)


_BUILT = {}


def built():
    """One build of the figure module per test run: (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_comfort_test_')
        atexit.register(shutil.rmtree, folder, True)
        _BUILT['folder'], _BUILT['values'] = Path(folder), fig.build(folder)
    return _BUILT['folder'], _BUILT['values']


class Figures(unittest.TestCase):
    def test_build_is_deterministic_and_matches_the_committed_data(self):
        a, va = built()
        with tempfile.TemporaryDirectory() as b:
            vb = fig.build(b)
            self.assertEqual(va['v']['dist'], vb['v']['dist'])
            names = sorted(p.name for p in a.iterdir())
            self.assertEqual(names, sorted(p.name for p in Path(b).iterdir()))
            for name in names:
                self.assertEqual((a / name).read_bytes(), (Path(b) / name).read_bytes(), name)
                self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-comfort' / name).read_bytes(), f'{name}: data/hvac-comfort が最新でない')
                if name.endswith('.svg'):
                    self.assertLess(len((a / name).read_bytes()), 40000)
            self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-comfort').iterdir()), names)

    def test_every_claim_is_in_the_page(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 30)


class Sources(unittest.TestCase):
    """L2-18 と L3-12 が条文を言い換えた文は、抜粋（e-Gov の応答から写したもの）にある。言い換えの数字はページにある。"""

    PHRASES = ('建築物の一定の条件での使用に際し消費されるエネルギー', '経済産業省令・国土交通省令で定める基準', '建築物エネルギー消費性能基準に適合させなければならない',
               '実際の設計仕様の条件を基に算定した', '床面積、設備等の条件により定まる', '総熱損失量（換気による熱損失量を除く。）', '一日の最高気温が二十三度以上となる全ての期間',
               '日射量に対する室内に侵入する日射量の割合を外皮の面積により加重平均した数値', '十八度以上二十八度以下', '四十パーセント以上七十パーセント以下', '〇・五メートル毎秒以下',
               '国土交通大臣が定める方法により算出する', '国土交通大臣がエネルギー消費性能を適切に評価できる方法と認める方法')

    def test_the_excerpt_holds_the_sentences_the_pages_paraphrase(self):
        text = read(EXCERPT)
        self.assertEqual([p for p in self.PHRASES if p not in text], [])
        self.assertIn('第二条  前条第一項第一号イ', text)

    def test_the_pages_carry_the_numbers_of_those_sentences(self):
        codes, comfort = read(CODES), read(PAGE)
        self.assertIn('23 度以上', codes)
        self.assertIn('温度 18〜28 ℃、相対湿度 40〜70 %、気流 0.5 m/s 以下', comfort)
        for word in ('第二条第一項第二号', '同第三号', '第十条第一項'):
            self.assertIn(word, codes)

    def test_the_ministerial_ordinance_has_no_value_table_copied(self):
        # 表の数値（地域の区分ごとの上限）を写さない
        self.assertNotIn('〇・四六', read(EXCERPT))
        self.assertNotIn('0.46', read(CODES))


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/comfort.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L2-18-1')
def _():
    w = 10.0 / (10.0 + 5.14)
    to = w * 24.0 + (1 - w) * 17.0
    return [w, 1 - w, to, to - 20.5]


@check('L2-18-2')
def _():
    r = K.person_case(1.5, 'single')
    return [r['mrt_view'], r['mrt_area'], r['top_view'], r['top_area'], r['top_area'] - r['top_view'], r['a_window'] * 100.0, K.crossing_distance(4.0)]


@check('L2-18-3')
def _():
    gv_star = 111.4 * 3.0 / 5.14
    a, b = K.two_node(20.0, 0.0, 0.0, 0.2), K.two_node(20.0, 0.0, 1.0, 0.2)
    return [gv_star, gv_star / 40.4, (b['q'] / a['q'] - 1.0) * 100.0]


@check('L3-12-1')
def _():
    return []


@check('L3-12-2')
def _():
    return []


@check('L3-12-3')
def _():
    return [100.8 / 138.0]


NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')


def tokens(text):
    """数字のトークン。ID・リンクの行き先・コードブロック・ファイル名の中の数字は除く。"""
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'`[^`]*\.(?:py|md|csv|txt)`', '', text)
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
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）comfort'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 6)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in ('L2-18', 'L3-12'):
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
        self.assertGreater(verified, 10)

    def test_the_reading_questions_cite_phrases_that_are_in_the_excerpt(self):
        excerpt = read(EXCERPT)
        self.assertIn('日射量に対する室内に侵入する日射量の割合を外皮の面積により加重平均した数値', self.answers['L3-12-2'])
        self.assertIn('一日の最高気温が二十三度以上となる全ての期間', excerpt)
        self.assertIn('23 度以上', self.problems['L3-12-2'][1])

    def test_the_entry_lists_the_file_with_the_count(self):
        index = read(DEEP / 'index.md')
        row = re.search(r'\[exercises/comfort\.md\]\(exercises/comfort\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に comfort.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
