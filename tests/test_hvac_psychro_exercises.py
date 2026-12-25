"""熱流体・設備の物理の掘り下げ資料 psychro（L1-1・L1-2・L2-1・L3-1）の「確かめる問い」（book/deep-dive/hvac/exercises/psychro.md、S216）の形と、解答の数字の検査。

標準ライブラリだけ、通信しない。解答の数字は、src/Python/hvac/psychro.py の関数を呼び直した値、data/hvac-psychro*/ の記録、手計算の式の値のどれか。
解答に書いた数字と、有効数字の桁まで合わせる（CHECKS）。逆向きも見る。解答に新しい数字（小数点・指数を含むもの、10 以上の整数）を足したら、
問題の文に無い限り CHECKS に足さないと落ちる。`python3 tests/test_hvac_psychro_exercises.py --dump` は各問いの値を表示する。
"""
import csv
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
FILE = ROOT / 'book/deep-dive/hvac/exercises/psychro.md'

import psychro as P  # noqa: E402

KINDS = {'手計算', '実行', '解釈', '誤り', '段'}
PAGES = ['L1-1', 'L1-2', 'L2-1', 'L3-1']
T0 = P.T0
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


def csv_rows(rel):
    with (ROOT / 'data' / rel).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


@check('L1-1-1')
def _():
    pv = 0.6 * 4246.9
    x = 0.62196 * pv / (101325 - pv)
    return [0.6, pv, x, x * 1000]


@check('L1-1-2')
def _():
    x = P.x_from_phi(303.15, 0.4)
    td = P.t_dew(x) - T0
    return [x * 1000, td, P.t_wet_bulb(303.15, x)[0] - T0, 15 - td]


@check('L1-1-3')
def _():
    x = P.x_from_phi(299.15, 0.5)
    h_right = P.enthalpy(299.15, x) / 1000
    h_wrong = 1.006 * 26 + 0.010389 * (2501 + 1.86 * 26)
    x40 = P.x_from_phi(313.15, 0.8)
    return [h_wrong, h_right - h_wrong, (P.X_from_x(x40) / x40 - 1) * 100, 40, 80]


@check('L1-2-1')
def _():
    x = 0.00323
    q = 0.1 * (1.006 + 1.86 * x) * 17
    xs = P.x_from_phi(278.15, 0.6)
    return [q, (1.006 + 1.86 * x) * 17, P.phi_from_x(295.15, xs) * 100, x]


@check('L1-2-2')
def _():
    x1 = P.x_from_phi(303.15, 0.6)
    r = P.cool_dehumidify(303.15, x1, 285.15, 0.8)
    return [x1 * 1000, P.t_dew(x1) - T0, r['T2'] - T0, r['x2'] * 1000, r['phi2'] * 100, r['q_s'] / 1000, r['q_l'] / 1000, r['shr']]


@check('L1-2-3')
def _():
    rows = {r['adp_degc']: r for r in csv_rows('hvac-psychro/coil.csv')}
    return [22, 10, float(rows['22']['shr']), float(rows['22']['outlet_x_g_per_kg']), float(rows['10']['shr']), float(rows['10']['outlet_x_g_per_kg']), 23.26]


@check('L2-1-1')
def _():
    a = 100 * 6.112 * math.exp(17.62 * 20 / (243.12 + 20))
    return [a / 100, a, 263.12, (a / P.p_ws(293.15) - 1) * 100]


@check('L2-1-2')
def _():
    b35 = P.max_rel_error(P.APPROX['Bolton'], 0, 35)[0]
    b60 = P.max_rel_error(P.APPROX['Bolton'], 0, 60)[0]
    s60 = P.max_rel_error(P.APPROX['Sonntag'], 0, 60)[0]
    k60 = P.max_rel_error(P.APPROX['Buck'], 0, 60)[0]
    return [b35 * 100, b60 * 100, b60 / b35, s60 * 100, k60 * 100]


@check('L2-1-3')
def _():
    p = P.pressure_at_altitude(1500)
    x0 = P.x_from_phi(299.15, 0.5)
    x1 = P.x_from_phi(299.15, 0.5, p)
    return [p / 1000, x0 * 1000, x1 * 1000, (1 - x0 / x1) * 100]


@check('L3-1-1')
def _():
    X = 0.030 / 1.030
    return [X, X * 1000, (X / 0.030 - 1) * 100]


@check('L3-1-2')
def _():
    rows = csv_rows('hvac-psychro-omc/WrongX.csv')
    x40 = P.x_from_phi(313.15, 0.8)
    wrong, right = float(rows[0]['phi_wrong']) * 100, float(rows[0]['phi_right']) * 100
    return [wrong, right, wrong - right, (P.X_from_x(x40) / x40 - 1) * 100, 40, 80]


@check('L3-1-3')
def _():
    r30 = next(r for r in csv_rows('hvac-psychro/h_attribution.csv') if r['t_degc'] == '30')
    x = P.x_from_phi(303.15, 0.5)
    h2 = 1004.3 * 30 + x * (2501000 + 1860 * 30)
    # S219: 解答の 32.2（50 ℃で定数 1004.3 に替えても残る差）と MSL の比熱 1003.7・1006.1 は、係数から再計算した値（test_hvac_bodies_h1）。
    import test_hvac_bodies_h1 as B
    cps = {t: cp for t, cp, *_ in B.msl_terms()}
    return [float(r30['difference']), float(r30['h_omc_j_per_kg_da']) - h2, float(r30['steam_part']), 7.6,
            dict(B.msl_with_cp(1004.3))[50], cps[0], cps[50]]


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
    if value is None or not math.isfinite(value):
        return False
    if not token.startswith('-'):
        value = abs(value)
    low = len(digits.rstrip('0')) or 1
    for sig in range(low, max(low, len(digits)) + 1):
        if float(f'{value:.{sig}g}') == want:
            return True
    return float(f'{value:.1g}') == want and len(digits) <= 1


def parse():
    text = FILE.read_text(encoding='utf-8')
    body, _, answers = text.partition('\n## 解答\n')
    problems = {m.group(1): (m.group(2), m.group(3)) for m in
                re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S)}
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S)}
    return text, problems, ans


class PsychroExercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.ans = parse()

    def test_shape_and_counts(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）psychro'))
        self.assertEqual(set(self.problems), set(self.ans), '問いと答えの ID が合わない')
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, f'{pid}: 種類 {kinds}')
            self.assertGreater(len(body.strip()), 40, pid)
        for page in PAGES:
            n = sum(1 for p in self.problems if p.startswith(page + '-'))
            self.assertTrue(2 <= n <= 3, f'{page}: 問いが {n} 個')
        self.assertEqual(len(self.problems), 12)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in PAGES:
            self.assertIn(f'## {page} ', self.text)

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

    def test_every_problem_has_a_check(self):
        self.assertEqual(set(CHECKS), set(self.problems))

    def test_practice_problems_name_the_call(self):
        self.assertIn('数値の出どころ', self.text)
        for pid, (kinds, body) in self.problems.items():
            if '実行' in kinds.split('・'):
                self.assertRegex(body, r'[a-z_]+\.[a-z_]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')

    def test_entry_lists_the_file_with_count(self):
        index = (ROOT / 'book/deep-dive/hvac/index.md').read_text(encoding='utf-8')
        row = re.search(r'\[[^\]]*\]\(exercises/psychro\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口に psychro.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid in CHECKS:
            print(pid, [float(f'{v:.5g}') for v in CHECKS[pid]()])
    else:
        unittest.main()
