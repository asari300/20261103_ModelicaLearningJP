"""最適化の掘り下げ資料 L2-5 の、ランダムウォーク・メトロポリス法の提案の幅 2.38/√d と受理率 0.234 の数値実験の性質（S158）。標準ライブラリだけ、通信しない。

対象: src/Python/figures/fig_optimization_mh.py（約 30 秒かかる build は回さない。data が新しいことは scripts/build_figures.py --check が見る）。
ここでは、自作の 1 歩が bayes.metropolis と同じ連鎖を作ること、効率の推定量と補間の性質、data/optimization-mh-scaling/ の CSV の性質、
ページに claims.json の文字列が入っていることを見る。試験は 15 秒以内。
"""
import csv
import json
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))

import bayes  # noqa: E402
import fig_optimization_mh as mh  # noqa: E402

DATA = ROOT / 'data/optimization-mh-scaling'
PAGE = ROOT / 'book/deep-dive/optimization/l2-5-bayes.md'


def read(name):
    with (DATA / name).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


class Walk(unittest.TestCase):
    def test_the_realised_acceptance_equals_that_of_bayes_metropolis_for_the_same_numbers(self):
        for d, l in ((2, 2.0), (4, 3.0)):
            s = l / math.sqrt(d)
            rng = random.Random(7)
            draw = bayes.Normals(rng)
            start = [draw() for _ in range(d)]
            _, rate = bayes.metropolis(lambda x: -0.5 * math.sumprod(x, x), start, bayes.iso(s, d), 3000, rng)
            self.assertEqual(mh.walk(d, l, 3000, 7)[2], rate)

    def test_the_mean_acceptance_probability_estimates_the_acceptance_rate_and_a_stationary_start_stays_stationary(self):
        alpha, esjd, rate = mh.walk(2, 2.38, 20000, 3, 500)
        self.assertAlmostEqual(alpha, rate, delta=0.02)
        self.assertGreater(esjd, 0.0)
        self.assertLess(esjd, 2.38 ** 2 * alpha * 1.2)          # |s z|^2 is chi-square around l^2 (d = 2: l^2 on average)

    def test_the_one_dimensional_chain_has_the_known_acceptance_near_44_percent_at_the_rule(self):
        alpha, _, _ = mh.walk(1, 2.38, 40000, 5, 500)
        self.assertAlmostEqual(alpha, 0.44, delta=0.03)

    def test_vertex_and_interpolation(self):
        ls = [1.0, 1.5, 2.0, 2.5, 3.0]
        ys = [-(l - 2.2) ** 2 for l in ls]
        self.assertAlmostEqual(mh.vertex(ls, ys), 2.2, places=12)
        self.assertEqual(mh.vertex(ls, [5.0, 4.0, 3.0, 2.0, 1.0]), 1.0)     # a maximum at the end is returned as it is
        self.assertAlmostEqual(mh.at(ls, [2 * l for l in ls], 2.3), 4.6, places=12)
        self.assertAlmostEqual(mh.at(ls, [2 * l for l in ls], 3.0), 6.0, places=12)


class Data(unittest.TestCase):
    def test_every_dimension_peaks_near_the_rule_and_the_acceptance_at_the_peak_falls_toward_0_234(self):
        rows = read('optimum.csv')
        self.assertEqual([int(r['d']) for r in rows], list(mh.DIMS))
        for r in rows:
            self.assertTrue(2.0 < float(r['l_best_parabola']) < 3.0, r)
            self.assertTrue(2.0 <= float(r['l_seed_min']) <= float(r['l_best_parabola']) <= float(r['l_seed_max']) <= 3.0, r)
            self.assertTrue(0.98 < float(r['esjd_rule_over_best']) < 1.02, r)       # 2.38 loses nothing visible against the best grid point
        acc = [float(r['alpha_at_parabola_max']) for r in rows]
        self.assertEqual(acc, sorted(acc, reverse=True))
        self.assertGreater(acc[0], 0.40)                  # d = 1 is far from 0.234
        self.assertTrue(0.234 < acc[-1] < 0.27)           # d = 20 is near it, still above

    def test_the_acceptance_falls_with_l_for_every_dimension_and_the_efficiency_is_flat_near_its_peak(self):
        grid = read('efficiency_grid.csv')
        for d in mh.DIMS:
            cells = sorted(((float(r['l']), float(r['mean_alpha']), float(r['esjd'])) for r in grid if int(r['d']) == d and r['l'] != '2.38'))
            self.assertEqual(len(cells), len(mh.GRID))
            alphas = [c[1] for c in cells]
            self.assertEqual(alphas, sorted(alphas, reverse=True))
            best = max(c[2] for c in cells)
            near = [c[2] for c in cells if 2.0 <= c[0] <= 3.0]
            self.assertGreater(min(near), 0.9 * best)     # 2 <= l <= 3 loses less than 10 %
            self.assertLess(cells[0][2], 0.5 * best)      # the smallest width is clearly worse

    def test_the_page_contains_the_claims_and_the_data_have_their_files(self):
        for n in ('README.md', 'claims.json', 'efficiency.svg', 'efficiency_grid.csv', 'optimum.csv'):
            self.assertTrue((DATA / n).exists(), n)
        text = PAGE.read_text(encoding='utf-8')
        claims = json.loads((DATA / 'claims.json').read_text(encoding='utf-8'))
        self.assertEqual(len(claims), len(mh.DIMS))
        for c in claims:
            self.assertIn(c, text)
        for word in ('0.234', '2.38', 'optimization-mh-scaling'):
            self.assertIn(word, text)


if __name__ == '__main__':
    unittest.main()
