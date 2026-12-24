"""最適化の掘り下げ資料 L2（13 ページ）の本文の説明を、書き手と別に確かめた監査（S204、記号 o2）が再現した誤りの直し。

標準ライブラリだけ、通信しない、omc・SciPy を呼ばない。どの項目も、先に再計算・記録（data/deep-dive-bodies-2026-12-o2/）・コードの挙動で
事実を決め、ページの文がそれに合うことを見る（直す前はここが落ちた）。記録は src/Python/optimization/bodies_o2.py が作る。

- L2-1: 4 次で λ = 0 が最良なのは種 127 の結果で、別の 30 種では 29 種で λ > 0 が最良（3 次は 21 種）
- L2-2・L2-9: 乗数は変化の割合で、制約を 1 単位・上限を 1 kW 動かした実際の変化は小さい（P で 0.99、部屋で 8.09）。拡大ラグランジュ法の違反は 8〜9 分の 1 ずつ
- L2-9: 有効集合の手順の部屋の表（12 回）は、境界を全部まとめて足す版。1 つずつなら 33 回
- L2-3: 連続の随伴は、節点の取り方によっては離散の随伴と同じ式になる（差 0）
- L2-4: 電力量の ST は 10 回とも R が COP より上。順位の違いは Morris の推定のゆれ（30 種中 21 種で R が上）
- L2-5: ln C の誤差の中央値は事後平均のほうが小さい（ln G は最尤のほうが小さい）
- L2-6: 8 変数の Rosenbrock で EI が乱択に並ぶのは 16 種の見え方で、64 種では 0.57。奇数の格子は必ず中心を含む
- L2-7: 最大差 9.6e-07 は自由な区間にあり、上限の緩みの約 17 倍。8 区間の多重射撃も λT = 80 から精度を失う
- L2-8: 個体数を変えると頭打ちが動く。NSGA-II も個体数・世代数は決めている
- L2-10: パルスの最良の長さは刻みで変わる（1 時間刻み 4、0.25 時間刻み 4.25）
- L2-11: 谷が平らなのは中央値の話で、端（4.5 kW）では 4 % 高く、守る率は 43 %
- L2-12: 細かくするほど下がるのは、切れ目が入れ子になる組だけ
- L2-13: 窓が短いと最悪が増えるのは、フィルタと窓の sd_d を合わせたとき
- 字数: 13 ページとも 4000 字以内（prose_chars）。直す前の字数は BEFORE に残す
"""
import csv
import math
import statistics
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/optimization', 'tests'):
    sys.path.insert(0, str(ROOT / sub))

import doe  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

DATA = ROOT / 'data/deep-dive-bodies-2026-12-o2'
BOOK = ROOT / 'book/deep-dive/optimization'

# 直す前の prose_chars（main 478af6e）。参考（報告の前→後の比較用）
BEFORE = {'l2-1-least-squares-qr-svd': 3999, 'l2-2-kkt-sqp-interior-point': 4000, 'l2-3-adjoint': 3830, 'l2-4-sobol': 3836,
          'l2-5-bayes': 3998, 'l2-6-gp-bo': 4000, 'l2-7-shooting': 3552, 'l2-8-nsga2': 3832, 'l2-9-constraints': 3264,
          'l2-10-experiment-design': 3697, 'l2-11-uncertain-opt': 3245, 'l2-12-mixed-integer': 2689, 'l2-13-state-estimation': 3249}


def text(path):
    return Path(path).read_text(encoding='utf-8')


def page(name):
    return text(BOOK / f'{name}.md')


def rows(name, base=DATA):
    with (base / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def line_with(body, needle):
    found = [ln for ln in body.splitlines() if needle in ln]
    assert found, f'行が無い: {needle}'
    return found[0]


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:70]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:70]}')


class L2_1(T):
    def test_ridge_helps_in_most_other_seeds(self):
        r = rows('l2_1_ridge_seeds.csv')
        self.assertEqual(len(r), 60)
        count = {d: sum(1 for x in r if int(x['degree']) == d and float(x['best_lambda']) > 0.0) for d in (3, 4)}
        self.assertEqual(count, {3: 21, 4: 29})
        for x in r:
            self.assertLessEqual(float(x['valid_rms_best']), float(x['valid_rms_lambda0']) + 1e-12)
        body = page('l2-1-least-squares-qr-svd')
        para = line_with(body, '4 次では、')
        for tok in ('この種（127）', '21 種', '29 種'):
            self.assertIn(tok, para)
        self.assertNotIn('正則化はいつも効くのではありません', body)


class L2_2(T):
    def test_the_multiplier_is_a_rate_and_a_unit_change_is_smaller(self):
        r = {(x['problem'][:4], float(x['relaxation'])): x for x in rows('l2_2_finite_relaxation.csv')}
        p1 = r[('P: g', 1.0)]
        self.assertAlmostEqual(float(p1['actual_drop']), 0.9913, places=3)       # not 1.4533
        self.assertAlmostEqual(float(p1['rate_times_relaxation']), 1.4533, places=3)
        room1 = r[('room', 1.0)]
        self.assertAlmostEqual(float(room1['actual_drop']), 8.0941, places=3)    # not 15.2266 (the active set shrinks from 32 to 17)
        self.assertAlmostEqual(float(room1['rate_times_relaxation']), 15.2266, places=3)
        body = page('l2-2-kkt-sqp-interior-point')
        self.assertNotIn('制約を 1 単位ゆるめたときの目的関数の変化', body)
        self.assertNotIn('「円を 1 単位だけ広げると', body)
        self.assertNotIn('「上限を 1 kW 上げると `J` が約 15.2 下がる」', body)
        self.assertIn('わずかにゆるめたとき', line_with(body, 'ラグランジュ乗数が'))
        self.assertIn('`ε = 1` まで広げた実際の下がりは 0.99', line_with(body, '値段です'))
        para = line_with(body, '感度が、乗数の和から出ます')
        self.assertIn('1 kW あたり約 15.2', para)
        self.assertIn('1 kW 上げた実際の下がりは 8.09', para)

    def test_the_augmented_lagrangian_violation_falls_by_8_to_9_each_round(self):
        v = [float(x['violation']) for x in rows('kkt_auglag.csv', ROOT / 'data/optimization-l2')][:6]
        ratios = [a / b for a, b in zip(v, v[1:])]
        self.assertTrue(all(8.0 < q < 9.5 for q in ratios), ratios)                # not 10
        body = page('l2-2-kkt-sqp-interior-point')
        self.assertNotIn('違反は 1 回ごとに 1 桁ずつ減ります', body)
        self.assertIn('8〜9 分の 1', body)


class L2_3(T):
    def test_the_continuous_adjoint_with_matching_nodes_is_the_discrete_one(self):
        r = rows('l2_3_adjoint_nodes.csv')
        for x in r:
            if x['T_node_in_recursion'] == 'left' and x['lambda_node_in_gradient'] == 'right':
                self.assertLess(float(x['max_relative_difference_to_discrete']), 1e-9)
        right = {int(x['steps']): float(x['max_relative_difference_to_discrete']) for x in r
                 if x['T_node_in_recursion'] == 'right' and x['lambda_node_in_gradient'] == 'right'}
        for n in (24, 48, 96, 192):
            self.assertGreater(right[n] / right[2 * n], 1.8)                         # still first order
        body = page('l2-3-adjoint')
        self.assertIn('差は 0', line_with(body, '離散の随伴と同じ式'))
        self.assertNotIn('連続の随伴は 1 桁以下の誤差が残ります', body)


class L2_4(T):
    def test_the_total_index_of_r_beats_cop_in_every_repeat(self):
        r = rows('l2_4_sobol_energy.csv')
        rep = [x for x in r if x['kind'] == 'repeat']
        self.assertEqual(len(rep), 10)
        self.assertTrue(all(float(x['ST_R']) > float(x['ST_cop']) for x in rep))
        self.assertEqual(sum(1 for x in rep if float(x['S_R']) > float(x['S_cop'])), 6)
        gap_r = [float(x['ST_R']) - float(x['S_R']) for x in rep]
        self.assertAlmostEqual(statistics.stdev(gap_r), 0.11, delta=0.02)            # one estimate of the gap is as noisy as the gap
        big = [x for x in r if x['kind'] == 'big'][0]
        self.assertGreater(float(big['ST_R']), float(big['ST_cop']) + 0.05)
        morris = rows('l1_2_morris_seeds.csv', ROOT / 'data/deep-dive-bodies-2026-12-o1')
        self.assertEqual(sum(1 for x in morris if float(x['mu_energy_R']) > float(x['mu_energy_cop'])), 21)
        body = page('l2-4-sobol')
        self.assertNotIn('差は推定の誤差に埋まる範囲です', body)
        para = line_with(body, '順位は Morris と近い')
        self.assertIn('10 回とも', para)
        self.assertIn('21 種', para)
        self.assertIn('相手までは決めません', body)


class L2_5(T):
    def test_ln_c_is_better_with_the_posterior_mean(self):
        q = {x['quantity']: float(x['value']) for x in rows('bayes_coverage.csv', ROOT / 'data/optimization-l2c')}
        self.assertLess(q['median_err_mean_c'], q['median_err_mle_c'])               # 0.0454 < 0.0551
        self.assertGreater(q['median_err_mean_g'], q['median_err_mle_g'])            # 0.4537 > 0.2603
        body = page('l2-5-bayes')
        self.assertTrue(line_with(body, '最尤のほうが小さく').startswith('`ln G` の中央値では'))
        self.assertIn('`ln C` は逆', body)


class L2_6(T):
    def test_the_advantage_of_ei_at_8_variables_remains_with_64_seeds(self):
        by = {}
        for x in rows('l2_6_rosenbrock_seeds.csv'):
            by.setdefault((int(x['d']), x['method']), []).append(float(x['best_at_36']))
        for d in (2, 4, 8):
            self.assertEqual(len(by[(d, 'ei')]), 64)
        ratio = {d: statistics.median(by[(d, 'ei')]) / statistics.median(by[(d, 'random')]) for d in (2, 4, 8)}
        self.assertAlmostEqual(ratio[2], 0.083, places=2)
        self.assertAlmostEqual(ratio[4], 0.37, places=2)
        self.assertAlmostEqual(ratio[8], 0.57, places=2)                             # the page's 16 seeds gave 1.08
        self.assertEqual(sum(1 for a, b in zip(by[(8, 'ei')], by[(8, 'random')]) if a < b), 44)
        first16 = statistics.median(by[(8, 'ei')][:16]) / statistics.median(by[(8, 'random')][:16])
        self.assertAlmostEqual(first16, 1.08, places=2)                              # the page's 16 seeds are the first 16 of these 64
        body = page('l2-6-gp-bo')
        self.assertNotIn('8 変数では消えます', body)
        para = line_with(body, '乱択に対する EI の優位')
        for tok in ('64 種', '0.57', '44 種'):
            self.assertIn(tok, para)

    def test_odd_midpoint_grids_always_contain_the_centre(self):
        has_centre = lambda side: any(abs(u[0] - 0.5) < 1e-12 and abs(u[1] - 0.5) < 1e-12 for u in doe.midpoint_grid(side))
        self.assertEqual([has_centre(s) for s in (3, 4, 5, 6)], [True, False, True, False])
        body = page('l2-6-gp-bo')
        self.assertNotIn('当たる偶然で', body)
        self.assertIn('奇数の格子', body)


class L2_7(T):
    def test_the_largest_difference_sits_in_the_free_intervals(self):
        r = {x['case']: x for x in rows('ipopt_relax.csv', ROOT / 'data/unknowns-2026-12')}
        d, z = r['default'], r['bound_relax_factor 0']
        self.assertAlmostEqual(float(d['q_active_max_abs_diff_python']), 5.9991e-08, delta=1e-11)
        self.assertAlmostEqual(float(d['q_free_max_abs_diff_python']), 1.0073e-06, delta=1e-10)
        self.assertAlmostEqual(float(d['q_free_max_abs_diff_python']) / float(d['q_active_max_abs_diff_python']), 17, delta=0.5)
        self.assertAlmostEqual(float(z['q_free_max_abs_diff_python']), 8.2248e-08, delta=1e-11)
        body = page('l2-7-shooting')
        para = line_with(body, '9.6e-07 kW')
        for tok in ('自由な区間', '17 倍', '8.2e-08'):
            self.assertIn(tok, para)

    def test_multiple_shooting_with_8_segments_also_loses_digits(self):
        r = {int(x['steps']): x for x in rows('l2_7_multiple_limit.csv')}
        self.assertLess(float(r[80]['multiple_vs_collocation']), 1e-10)
        self.assertGreater(float(r[160]['multiple_vs_collocation']), 1e-8)
        self.assertGreater(float(r[240]['multiple_vs_collocation']), 1e-3)
        self.assertGreater(float(r[320]['multiple_vs_collocation']), 1.0)
        for n in (160, 240, 320):                                                    # the error follows 1.1e-16 x (segment gain)^2
            model = 1.1e-16 * float(r[n]['segment_gain_exp']) ** 2
            self.assertTrue(0.3 < float(r[n]['multiple_vs_collocation']) / model < 3.0, n)
        body = page('l2-7-shooting')
        self.assertIn('区間が足りていれば', line_with(body, '多重射撃は'))
        self.assertIn('`λT = 80`', body)


class L2_8(T):
    def test_the_plateau_moves_with_the_population(self):
        by = {}
        for x in rows('l2_8_nsga_population.csv'):
            if x['kind'] == 'nsga2':
                by.setdefault((int(x['population']), int(x['generations'])), []).append(float(x['hv_share']))
        med = {k: statistics.median(v) for k, v in by.items()}
        self.assertLess(med[(20, 59)], med[(40, 29)])
        self.assertLess(med[(40, 29)], med[(80, 14)])
        self.assertLess(med[(80, 14)], med[(160, 6)])
        self.assertLess(med[(40, 99)] - med[(40, 29)], 0.005)                        # 3.4 times the evaluations: no gain
        body = page('l2-8-nsga2')
        self.assertNotIn('個体数を変える実験はしていません', body)
        self.assertIn('個体数を 20・80・160', body)
        self.assertNotIn('NSGA-II は何も決めていません', body)


class L2_9(T):
    def test_the_sum_of_multipliers_is_not_the_change_for_one_kw(self):
        j = {float(x['cap_kw']): float(x['J_all_at_once']) for x in rows('l2_9_active_set.csv')}
        self.assertAlmostEqual(j[6.0] - j[7.0], 8.094, places=2)                     # the page's own table: 14.3191 -> 6.2250
        body = page('l2-9-constraints')
        self.assertNotIn('（上限を 1 kW 上げたときの `J` の減り）', body)
        self.assertIn('上限を少し上げたときの', line_with(body, '乗数の和'))
        self.assertIn('およそ `λ ε`', body)

    def test_the_room_table_adds_all_violated_bounds_at_once(self):
        r = {float(x['cap_kw']): x for x in rows('l2_9_active_set.csv')}
        self.assertEqual((int(r[6.0]['rounds_all_at_once']), int(r[6.0]['rounds_one_at_a_time'])), (12, 33))
        self.assertEqual(int(r[4.0]['rounds_one_at_a_time']), 97)
        for x in r.values():                                                         # the same solution either way
            self.assertAlmostEqual(float(x['J_all_at_once']), float(x['J_one_at_a_time']), places=3)
        para = line_with(page('l2-9-constraints'), '回で終わりました')
        self.assertIn('まとめて', para)
        self.assertIn('33 回', para)


class L2_10(T):
    def test_the_best_pulse_length_depends_on_the_grid(self):
        r = rows('l2_10_pulse_grid.csv')
        best_det = max(r, key=lambda x: float(x['det_F']))
        best_sd = min(r, key=lambda x: float(x['sd_G_pct']))
        self.assertEqual(float(best_det['hours']), 4.25)                             # 1 h grid: 4, 0.5 h grid: 4.5
        self.assertEqual(float(best_sd['hours']), 4.0)
        body = page('l2-10-experiment-design')
        self.assertIn('4.25 時間', line_with(body, '4 時間が最良'))


class L2_11(T):
    def test_the_flat_valley_is_a_statement_about_the_median(self):
        r = {float(x['cap_kw']): x for x in rows('l2_11_cap_loss.csv')}
        self.assertGreater(float(r[4.5]['mean_yen']) / float(r[5.5]['mean_yen']), 1.035)
        self.assertLess(float(r[4.5]['within_pct']), 44)
        body = page('l2-11-uncertain-opt')
        self.assertIn('1952 円', line_with(body, '損は小さい。ただし'))


class L2_12(T):
    def test_only_nested_partitions_are_guaranteed_to_improve(self):
        edges = lambda nb: {k * (96 // nb) for k in range(nb + 1)}
        nested = lambda coarse, fine: edges(coarse) <= edges(fine)
        self.assertTrue(nested(6, 12) and nested(12, 24) and nested(8, 16))
        self.assertFalse(nested(6, 8) or nested(12, 16) or nested(8, 12) or nested(16, 24))
        opt = {int(x['blocks']): float(x['optimum']) for x in rows('mi_scale.csv', ROOT / 'data/optimization-extra-b')}
        self.assertGreater(opt[8], opt[6])                                           # finer but not nested: worse
        self.assertTrue(opt[24] <= opt[12] <= opt[6] and opt[16] <= opt[8])
        self.assertIn('入れ子', line_with(page('l2-12-mixed-integer'), '整数の最適は'))


class L2_13(T):
    def test_a_short_window_raises_the_worst_case_when_the_filter_matches(self):
        r = {(float(x['sd_d_w']), int(x['window']), int(x['arrival_cost'])): float(x['worst_abs_error_d_w']) for x in rows('l2_13_mhe_matched.csv')}
        w = [r[(75.0, n, 0)] for n in (3, 6, 12, 36)]
        self.assertTrue(w[0] > w[1] > w[2] >= w[3], w)
        self.assertLess(r[(15.0, 3, 0)], r[(15.0, 12, 0)])                           # the page's table: 3 points is NOT the worst
        body = page('l2-13-state-estimation')
        self.assertIn('179 W', line_with(body, '短すぎると'))


class Wave(T):
    """直した文の写し（用語集・ノート・演習）。"""

    def test_glossary_and_notebooks_and_exercises(self):
        self.assertNotIn('制約を 1 単位ゆるめたときの目的関数の変化', text(ROOT / 'book/glossary.md'))
        self.assertNotIn('上限を 1 kW 上げたときの費用の下がりに等しい', text(ROOT / 'src/marimo/dd_optimization_constrained.py'))
        self.assertNotIn('（上限を 1 kW 上げたときの J の減り）', text(ROOT / 'src/marimo/dd_optimization_feasible_integer.py'))
        self.assertNotIn('変数が増えると優位が縮み、消える', text(BOOK / 'exercises/l2.md'))


class Size(T):
    def test_pages_stay_within_4000(self):
        for name, before in BEFORE.items():
            n = prose_chars(page(name))
            self.assertLessEqual(n, 4000, f'{name}: {n}')
            if before >= 4000:
                self.assertLessEqual(n, before, f'{name}: {n} > {before}')
            self.assertGreaterEqual(n, 2500, f'{name}: {n}')


if __name__ == '__main__':
    unittest.main()
