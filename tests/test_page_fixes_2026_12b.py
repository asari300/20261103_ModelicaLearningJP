"""S182 までの確かめる問いの監査が見つけた、ページ本文の食い違いの 2 回目のまとめ直し（S184）。標準ライブラリだけ、通信しない。

- 1: L2-13 の「252 W」。窓 6 点・24 点目・30 通りの最大は 253.5 W、窓 12 点は 24 点目で 222.8 W・36 点目で 107.6 W（252 W は再現できない）
- 2: σ = 0.115 は丸め。コードの σ = 0.2/√3 = 0.11547 から 187.78 % と 88.05 %。0.115 だと 187.0 % と 88.0 %（L1-3・L2-1・L2-5）
- 3: L2-5 の有効標本数の表は種 142 の 1 本。種 142〜151 の 10 本は data/page-fixes-2026-12b/mh_ess_seeds.csv
- 4: L3-10 の「L2-12 の混合整数は LPSolve が受ける範囲」。L2-12 の緩和は 0.002 q² の項を持つ凸な二次計画
- 5: L3-9 の「世代ごとの置き換えは少し性能を落とす」は 1 問・1 予算。評価 60 回では種の数で順が入れ替わる。4 並列の倍率は範囲の出し方を書く
- 6: L3-4 の「連続の値に近いのは np=3」。連続の真の値は解析で求めていない（収束の向きの判断）
- 7: L1-5 の丸め誤差の見積もり 5e-7 K²。実測の最後の勾配は 1.86e-5 K²（約 37 倍）。目的関数の丸めの揺れ 3e-15 K² を 2h で割ると 1.6e-5 K²
- 8: ソルバーの問い L3 の「バージョン」3 か所を「版」に戻す（試験は test_solver_exercises_l3.py）
"""
import csv
import math
import random
import statistics
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
import bayes  # noqa: E402
import estimate  # noqa: E402
import gradient  # noqa: E402
import identify as idf  # noqa: E402
import lsq  # noqa: E402
import parallel  # noqa: E402
import search  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

OPT = ROOT / 'book/deep-dive/optimization'
SOLVERS = ROOT / 'book/deep-dive/solvers'
DATA = ROOT / 'data/page-fixes-2026-12b'


class T(unittest.TestCase):
    """ページ全体を失敗の表示に出さない（assertIn の既定は、長い文字列をそのまま出す）。"""

    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:70]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:70]}')


def text(path):
    return path.read_text(encoding='utf-8')


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


class StateEstimationMismatch(T):
    """1: 窓だけ sd_d = 75、フィルタ 15 の d の差。窓 6 点の 24 点目の最大が 253.5 W で、252 W にはならない。"""

    @classmethod
    def setUpClass(cls):
        data = [estimate.truth(estimate.SEED0 + k) for k in range(30)]
        cls.worst = {}
        for (n, k) in ((6, 24), (12, 24), (12, 36)):
            vals = []
            for ys, _, _ in data:
                kf = estimate.kalman(ys, 15.0)
                vals.append(abs(estimate.mhe(ys, k, n, kf, True, 75.0)[1] - kf[0][k][0][1]))
            cls.worst[(n, k)] = max(vals)

    def test_numbers(self):
        w = self.worst
        self.assertEqual((f'{w[(6, 24)]:.1f}', f'{w[(12, 24)]:.1f}', f'{w[(12, 36)]:.1f}'), ('253.5', '222.8', '107.6'))
        self.assertNotEqual(f'{w[(6, 24)]:.0f}', '252')                      # 252 W は、この条件では再現できない

    def test_page_says_the_condition(self):
        p = text(OPT / 'l2-13-state-estimation.md')
        self.assertNotIn('`d` の差は 252 W でした', p)
        self.assertIn('`d` の差は、30 通りの最大で、窓 6 点の 24 点目が 254 W でした。窓 12 点では 24 点目が 223 W、36 点目が 108 W と、窓と点で 2 倍以上動きます', p)


class SigmaIsNotRounded(T):
    """2: 0.115 で計算すると 187.0 % と 88.0 %。ページの 187.78 % と 88.05 % は σ = 0.2/√3 から出る。"""

    def sds(self, sigma):
        ts, _ = bayes.subset(1800)
        j = idf.jacobian(ts, idf.ident.G, idf.ident.C)
        flat = bayes.linear_posterior(j, [0.0] * len(ts), sigma=sigma, tau=math.inf)[1]
        post = bayes.linear_posterior(j, [0.0] * len(ts), sigma=sigma, tau=1.0)[1]
        return f'{100 * math.sqrt(flat[0][0]):.2f}', f'{100 * math.sqrt(post[0][0]):.2f}'

    def test_the_pages_values_need_the_exact_sigma(self):
        self.assertAlmostEqual(bayes.SIGMA, 0.2 / math.sqrt(3), places=12)
        self.assertEqual(self.sds(bayes.SIGMA), ('187.78', '88.05'))
        self.assertEqual(self.sds(0.115), ('187.01', '87.97'))
        w = lsq.window_study(windows=(1800,))[0]
        self.assertEqual(f'{0.1155 / w["s2"]:.2f}', '1.88')
        self.assertEqual(f'{0.115 / 0.06:.2f}', '1.92')                       # 旧本文の「0.115 K を特異値 0.06 で割ると 1.88」は合わない
        self.assertEqual(f'{w["s2"]:.4f}', '0.0613')

    def test_pages(self):
        a, b, c = text(OPT / 'l1-3-identification.md'), text(OPT / 'l2-1-least-squares-qr-svd.md'), text(OPT / 'l2-5-bayes.md')
        self.assertNotIn('`σ = 0.115` K', a)
        self.assertIn('`σ = 0.2/√3 ≈ 0.1155` K', a)
        self.assertNotIn('雑音の標準偏差 0.115 K を特異値 0.06 で割ると', b)
        self.assertIn('雑音の標準偏差 0.1155 K を特異値 0.0613 で割ると 1.88', b)
        self.assertNotIn('`σ` = 0.115 K', c)
        self.assertIn('`σ` = 0.1155 K（0.2/√3）', c)


class MetropolisEssAcrossSeeds(T):
    """3: l2-5 の表は種 142 の 1 本。10000 歩・捨て 1000 歩・4 つの等方と線形近似の形で、種 142〜151 の 10 本を記録した。"""

    rows = read(DATA / 'mh_ess_seeds.csv')

    def by_seed(self):
        out = {}
        for r in self.rows:
            out.setdefault(int(r['seed']), {})[r['proposal']] = r
        return out

    def test_two_seeds_are_recomputed(self):
        saved = bayes.SEED
        try:
            for seed in (142, 146):                                           # 比の最小の種（146）と、表の種
                bayes.SEED = seed
                for r in bayes.proposal_study():
                    rec = self.by_seed()[seed][r['proposal']]
                    self.assertEqual((round(r['acceptance'], 4), round(r['ess_g'], 1), round(r['ess_c'], 1), round(r['tau_g'], 1)),
                                     tuple(float(rec[k]) for k in ('acceptance', 'ess_lnG', 'ess_lnC', 'autocorr_time_lnG')), (seed, r['proposal']))
        finally:
            bayes.SEED = saved

    def test_summary(self):
        by = self.by_seed()
        self.assertEqual(sorted(by), list(range(142, 152)))
        tuned_g = [float(d['tuned']['ess_lnG']) for d in by.values()]
        iso = lambda d, col: max(float(v[col]) for k, v in d.items() if k != 'tuned')
        ratio_g = [float(d['tuned']['ess_lnG']) / iso(d, 'ess_lnG') for d in by.values()]
        ratio_c = [float(d['tuned']['ess_lnC']) / iso(d, 'ess_lnC') for d in by.values()]
        self.assertEqual((f'{int(min(tuned_g) + 0.5)}', f'{int(max(tuned_g) + 0.5)}'), ('82', '397'))
        self.assertEqual((f'{min(ratio_g):.1f}', f'{max(ratio_g):.0f}', f'{min(ratio_c):.1f}', f'{max(ratio_c):.0f}'), ('1.4', '10', '4.3', '17'))
        self.assertEqual((f'{ratio_g[0]:.0f}', f'{ratio_c[0]:.0f}'), ('6', '10'))      # 種 142 は、本文の「6〜10 倍」
        for d in by.values():                                                  # どの種でも、線形近似の形が最大
            self.assertEqual(max(d, key=lambda k: float(d[k]['ess_lnG'])), 'tuned')
        best_iso = {max((k for k in d if k != 'tuned'), key=lambda k: float(d[k]['ess_lnG'])) for d in by.values()}
        self.assertEqual(best_iso, {'iso0.4', 'iso1.5'})                      # 等方どうしの最大は、種で入れ替わる

    def test_page(self):
        p = text(OPT / 'l2-5-bayes.md')
        self.assertNotIn('は、有効標本数が 6〜10 倍になります', p)
        self.assertIn('は、表の種 142 では有効標本数が 6〜10 倍です。種 142〜151 の 10 本では、`ln G` は線形近似の形が 82〜397 で、等方の最大の 1.4〜10 倍でした。', p)


class LpSolveRange(T):
    """4: L2-12 の緩和は凸な二次計画（0.002 q²）。LPSolve が整数計画を受け付けることまでしか、手引きは書かない。"""

    def test_page(self):
        self.assertIn('凸な二次計画', text(OPT / 'l2-12-mixed-integer.md'))
        self.assertIn('0.002 q', text(OPT / 'l2-12-mixed-integer.md'))
        p = text(OPT / 'l3-10-commercial-more.md')
        self.assertNotIn('この `LPSolve` が受ける範囲です', p)
        self.assertIn('L2-12 の混合整数は整数の変数を持つ最適化という点では `LPSolve` の整数計画に当たります。ただし L2-12 の緩和は `0.002 q²` の項を持つ凸な二次計画で、手引きが `LPSolve` について書くのは整数計画を受け付けることまでです（二次の目的で受けるかは書いていません）', p)


class SynchronousReplacementIsNotGeneral(T):
    """5: Rastrigin・評価 60 回（4 世代）では、種 10 通りで世代ごとが悪く、50 通りで逆になる。4 並列の倍率は範囲の出し方を書く。"""

    def test_the_order_flips_with_the_number_of_seeds(self):
        a = parallel.synchronous_study('rastrigin', pop=12, generations=4, seeds=10, seed0=180000)
        b = parallel.synchronous_study('rastrigin', pop=12, generations=4, seeds=50, seed0=180000)
        self.assertEqual((a['deferred']['evals'], b['deferred']['evals']), (60, 60))
        self.assertEqual((f'{a["deferred"]["median"]:.2f}', f'{a["immediate"]["median"]:.2f}'), ('5.77', '5.21'))
        self.assertEqual((f'{b["deferred"]["median"]:.2f}', f'{b["immediate"]["median"]:.2f}'), ('4.90', '5.14'))

    def test_page_numbers_of_the_table_are_unchanged(self):
        r = parallel.synchronous_study('rastrigin')
        self.assertEqual((f'{r["immediate"]["median"]:.2f}', f'{r["deferred"]["median"]:.2f}', r['deferred']['evals']), ('0.94', '1.28', 252))

    def test_page_says_the_condition(self):
        p = text(OPT / 'l3-9-parallel.md')
        self.assertNotIn('世代ごとの置き換えは、即時の置き換えより、少し性能を落とします。', p)
        self.assertIn('次の条件では、世代ごとの置き換えは、即時の置き換えより少し性能が落ちました。', p)
        self.assertIn('1 問・1 つの予算の結果で、一般則ではありません。評価 60 回（4 世代）の Rastrigin では、種 10 通りの中央値が世代ごと 5.77、即時 5.21 で、50 通りでは 4.90 と 5.14 と、順が入れ替わります', p)

    def test_the_ratio_range_is_not_the_ratio_of_the_ends(self):
        ends = []
        for serial, pool in (((0.04, 0.05), (0.09, 0.11)), ((0.24, 0.28), (0.16, 0.17)), ((2.5, 2.8), (0.94, 1.07))):
            ends.append((serial[0] / pool[1], serial[1] / pool[0]))
        self.assertEqual([(f'{a:.2f}', f'{b:.2f}') for a, b in ends], [('0.36', '0.56'), ('1.41', '1.75'), ('2.34', '2.98')])
        p = text(OPT / 'l3-9-parallel.md')
        for row in ('| 約 0.3 ms | 0.04〜0.05 s | 0.21〜0.24 s | 0.09〜0.11 s | 0.4〜0.5 倍（遅い） |', '| 約 1.9 ms | 0.24〜0.28 s | 0.21〜0.22 s | 0.16〜0.17 s | 1.5〜1.7 倍 |',
                    '| 約 19 ms | 2.5〜2.8 s | 1.4〜1.6 s | 0.94〜1.07 s | 2.5〜2.7 倍 |'):
            self.assertIn(row, p)
        self.assertIn('倍率は 3 回それぞれの直列 ÷ 4 並列の比の範囲で、3 回の個別の値は残していません。表の範囲の端どうしを割ると 0.36〜0.56、1.41〜1.75、2.34〜2.98 と広くなります', p)


class OmcContinuousValue(T):
    """6: 区間を 4 倍にすると np=1 は 14.319 → 14.527 → 14.630、np=3 は 14.732 のまま。連続の真の値は解析で求めていない。"""

    def test_record(self):
        rows = [r for r in read(ROOT / 'data/unknowns-2026-12/np_refine.csv') if r['problem'] == 'room']
        one = [f'{float(r["ipopt_objective"]):.3f}' for r in rows if r['np'] == '1']
        three = [f'{float(r["ipopt_objective"]):.3f}' for r in rows if r['np'] == '3']
        self.assertEqual((one, three), (['14.319', '14.527', '14.630'], ['14.732', '14.732', '14.732']))

    def test_page(self):
        p = text(OPT / 'l3-4-omc-optimize.md')
        self.assertNotIn('連続の値に近いのは np=3 です', p)
        self.assertIn('np=3 は 14.732 のままです。np=1 は np=3 の値へ近づく向きで、連続の真の値は解析で求めていません。', p)
        self.assertIn('連続の真の値は解析で求めていない', p)                 # 【未確認】の行と矛盾しない


class FiniteDifferenceRoundingEstimate(T):
    """7: h = 1e-10 の最後の勾配は 1.86e-5 K²。旧見積もり ε f / h の約 5e-7 K² の約 37 倍で、停止の基準 1e-6 K² の約 19 倍。"""

    def test_numbers(self):
        ts, y = search.data()
        r = gradient.fd_bfgs(ts, y, None, 1e-10)
        last = r['trace'][-1]
        self.assertEqual((r['stopped'], f'{last:.3g}'), ('max_iter', '1.86e-05'))
        self.assertTrue(all(v == last for v in r['trace'][-5:]))              # x が動かず、勾配が変わらない
        old = 2.0 ** -53 * r['f'] / 1e-10
        self.assertEqual(f'{old:.1e}', '4.8e-07')
        self.assertEqual(round(last / old), 39)
        jitter = float(next(x for x in read(ROOT / 'data/open-causes-2026-12/stall_study.csv') if x['item'].startswith('f(x + Newton step)'))['value'])
        est = jitter / (2 * 1e-10)
        self.assertEqual(f'{est:.2g}', '1.6e-05')
        self.assertTrue(1.0 < last / est < 1.3, last / est)                      # 揺れ ÷ 2h は、実測と同じ桁（約 1.2 倍の差）

    def test_page(self):
        p = text(OPT / 'l1-5-gradient-methods.md')
        self.assertNotIn('見積もりで 5e-7 K²', p)
        self.assertIn('差分の丸め誤差は目的関数の丸めの揺れ（約 3e-15 K²、L1-12）を `2h` で割った約 1.6e-5 K² で、実測の最後の勾配 1.9e-5 K² と同じ桁です。基準 1e-6 K² を超えるので止まりません', p)
        self.assertIn('3e-15', text(OPT / 'l1-12-stop-scale-start.md'))       # L1-12 の説明（目的関数の丸め）と同じ原因


class ScipyToleranceIsRunInL315(T):
    """9: L1-12 は「SciPy など他の道具の許容の挙動は実行していません」と書いたが、L3-15 が SciPy の既定の許容で同じ当てはめを実行している。"""

    def test_l3_15_records_the_scipy_runs(self):
        p = text(OPT / 'l3-15-libs-run.md')
        self.assertIn('minimize の Nelder-Mead (defaults)', p)
        self.assertIn('minimize の BFGS (jac=None)', p)
        self.assertIn('既定の許容誤差（`xatol`・`fatol` が 1e-4 の絶対値）', p)

    def test_page(self):
        p = text(OPT / 'l1-12-stop-scale-start.md')
        self.assertNotIn('ほかの道具（SciPy など）の許容の挙動は実行していません', p)
        self.assertIn('SciPy の Nelder–Mead 法・BFGS 法の既定の許容での止まり方は、[L3-15](l3-15-libs-run.md) が同じ 33 章の当てはめで実行しています（このページの 3 つの基準の比較ではありません）。Ipopt など、ほかの道具の許容の挙動は実行していません（未実行）。', p)


class SolverExercisesWording(T):
    def test_no_katakana_version_in_the_exercises(self):
        for name in ('l1.md', 'l2.md', 'l3.md'):
            self.assertNotIn('バージョン', text(SOLVERS / 'exercises' / name), name)
            self.assertNotIn('バージョン', text(OPT / 'exercises' / name), name)


class PageLength(T):
    def test_pages_stay_within_4000_characters(self):
        for n in ('l2-13-state-estimation', 'l1-3-identification', 'l2-1-least-squares-qr-svd', 'l2-5-bayes', 'l3-10-commercial-more', 'l3-9-parallel', 'l3-4-omc-optimize', 'l1-5-gradient-methods', 'l1-12-stop-scale-start'):
            self.assertLessEqual(prose_chars(text(OPT / f'{n}.md')), 4000, n)


if __name__ == '__main__':
    unittest.main()
