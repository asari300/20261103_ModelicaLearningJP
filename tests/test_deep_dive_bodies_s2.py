"""ソルバーの掘り下げ資料 L2（12 ページ）の本文の説明を、書き手と別に確かめた監査（S203、記号 s2）が再現した誤りの直し。
標準ライブラリと既存の src/Python/solvers の関数だけ、通信しない、omc を呼ばない。

どの項目も、先に再計算・記録のファイルで事実を決め、ページの文がそれに合うことを見る（直す前のページに当てると落ちた）。
記録は data/deep-dive-bodies-2026-12-s2/（src/Python/figures/deep_dive_bodies_s2_records.py が書く）。

- L2-1: 「上の表では最大 1.9 倍」は表の 0.5 s で 7.0 倍。「順位が入れ替わる」を示す問題が無い。「係数を 1 つでも…次数が落ちる」は第 7 段の行 a_7j で偽
- L2-2: 試行 10 の棄却は、刻みを伸ばした 1.53 倍（h^5 で 0.59 の見込み）だけでなく、点が進んだだけで誤差ノルムが 4.0 倍になったため。刻みの頭打ちは rtol 1e-3 のとき
- L2-3: 上の頭打ちの写し
- L2-4: 多段法の f の評価は 1 歩に 1 回とは限らない。起動の次数が約 2 次なのは y''(0) ≠ 0 の問題
- L2-5: n = 20 の RK4 の刻みは精度でなく安定性で決まる。順位は目標 1e-3 のとき。近似ヤコビアンは十分近くなければ発散。約 93 分の 1
- L2-6: index の 3 つの例の微分の回数の数え方が、定義と食い違う
- L2-7: 全体の誤差が許容誤差より大きいのは増加する解（L2-2 の減衰する解では rtol 以下）
- L2-8: 評価回数は 90 から 511（cvode）。「次数を上げても…としか伸びません…多項式だから」の因果。RK4 の安定の限界は 2.785/1000
- L2-9: 止める側の費用は出力点の数に単調でない。「同じ桁」は 3 分の 1 以下。4 次の多項式と 5 次の縮み方
- L2-10: 反復の回数は格子に単調でなく、s = 0.1 では格子に依らない
- L2-11: ROS2 の誤差は |λ| が 1e4 以上で一定。IMEX の演算比は 4.5 倍。radauIIA3 の「速い」は f の回数だけ
- L2-12: 判定に感度を入れる効果は許容誤差で変わり、rtol 1e-2 では効かない
- 字数: 12 ページとも 4000 字以内（直す前に 4000 字ちょうどだった L2-11 は増やさない）
"""
import csv
import math
import re
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/solvers'))
sys.path.insert(0, str(ROOT / 'tests'))
import adaptive as ad  # noqa: E402
import dense_out as do  # noqa: E402
import implicit as im  # noqa: E402
import multistep as ms  # noqa: E402
import rk  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

SOLV = ROOT / 'book/deep-dive/solvers'
DATA = ROOT / 'data/deep-dive-bodies-2026-12-s2'


def page(n):
    return next(SOLV.glob(f'l2-{n}-*.md')).read_text(encoding='utf-8')


def rows(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:70]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:70]}')


class L21(T):
    def test_the_ratio_of_midpoint_to_heun_is_not_one_number_and_the_ranking_flips(self):
        r = rows(DATA / 'l21_family2_other_problems.csv')
        cubic = {x['dt']: float(x['midpoint_over_heun']) for x in r if x['problem'] == "x'=-x^3"}
        self.assertAlmostEqual(cubic['0.5'], 7.04, delta=0.01)
        self.assertAlmostEqual(cubic['0.0625'], 1.90, delta=0.01)
        quad = [float(x['midpoint_over_heun']) for x in r if x['problem'] == "x'=cos t"]
        self.assertTrue(all(abs(v - 0.5) < 0.01 for v in quad))
        p = page(1)
        self.assertNotIn('上の表では最大 1.9 倍', p)
        self.assertIn('0.5 s で 7.0 倍', p)
        self.assertIn('順位が逆', p)

    def test_only_the_last_row_of_dormand_prince_can_move_without_lowering_the_order(self):
        d = rk.DOPRI5
        a = [list(x) for x in d.a]
        a[6][1] += F(1, 1000)
        self.assertEqual(rk.order_of(rk.Table('x', d.c, a, d.b, d.b_hat), max_order=6), 5)
        a = [list(x) for x in d.a]
        a[3][2] += F(1, 1000)
        self.assertLess(rk.order_of(rk.Table('x', d.c, a, d.b, d.b_hat), max_order=6), 5)
        rec = {x['coefficient_plus_1_over_1000']: int(x['order_of_5th_order_answer']) for x in rows(DATA / 'l21_dp_single_perturbation.csv')}
        self.assertEqual({k for k, v in rec.items() if v >= 5}, {f'a7{j}' for j in range(1, 7)})
        p = page(1)
        self.assertNotIn('係数を 1 つでも', p)
        self.assertIn('a_7j', p)


class L22(T):
    def test_trial_10_is_rejected_because_the_error_estimate_moved_with_the_point(self):
        f, _ = ad.problem(5.0)
        att, _ = ad.integrate(f, 0.0, 5.0, 1e-3, 1e-6, 0.5)
        a9, a10 = att[8], att[9]
        self.assertAlmostEqual(a10['h'] / a9['h'], 1.535, delta=0.001)
        self.assertAlmostEqual(a9['norm'] * (a10['h'] / a9['h']) ** 5, 0.59, delta=0.01)
        y5, y4, _ = ad.dopri_step(f, a10['t'], a10['y'], a9['h'], f(a10['t'], a10['y']))
        same_h = abs(y5 - y4) / (1e-6 + max(abs(a10['y']), abs(y5)) * 1e-3)
        self.assertLess(same_h, 1.0)                                  # 刻みを伸ばさなければ採用された
        self.assertAlmostEqual(same_h / a9['norm'], 3.97, delta=0.02)  # 点が進んだだけの 4.0 倍
        rec = {x['quantity']: float(x['value']) for x in rows(DATA / 'l22_trial10.csv')}
        self.assertAlmostEqual(rec['norm_trial10'], 2.71, delta=0.01)
        p = page(2)
        for s in ('0.275', '0.59', '4.0 倍'):
            self.assertIn(s, p)

    def test_the_plateau_of_lambda_times_step_belongs_to_rtol_1e_3(self):
        rec = {(float(x['rtol']), int(x['lambda'])): float(x['lambda_times_step']) for x in rows(DATA / 'l22_plateau_rtol.csv')}
        self.assertGreater(rec[(1e-3, 2000)], 3.2)
        self.assertLess(rec[(1e-6, 2000)], 3.2)
        self.assertLess(rec[(1e-9, 2000)], 1.2)
        for tol in (1e-3, 1e-6, 1e-9):
            self.assertLess(max(v for (t, _), v in rec.items() if t == tol), 3.3066)
        p = page(2)
        self.assertIn('`rtol = 1e-3` では誤差の見積もりだけで刻みを決めている', p)
        self.assertIn('3.12', p)

    def test_l2_3_copy_names_the_tolerance(self):
        self.assertIn('rtol 1e-3', page(3))


class L24(T):
    def test_the_start_up_order_is_about_2_only_when_y_second_derivative_at_0_is_not_zero(self):
        rec = {(x['problem'], int(x['k'])): float(x['observed_order']) for x in rows(DATA / 'l24_ramp_start.csv')}
        self.assertAlmostEqual(rec[("y'=1-y", 4)], 1.93, delta=0.02)
        self.assertAlmostEqual(rec[("y'=cos t", 4)], 3.0, delta=0.02)
        # 生で回す: y' = cos t（y''(0) = 0）で、起動の次数を上げながら進めると k = 4 でも約 3 次
        def run(dt):
            ys = [0.0]
            for n in range(round(5.0 / dt)):
                a, b = ms.bdf(min(n + 1, 4))
                order = min(n + 1, 4)
                rest = sum(float(a[i]) * ys[n + 1 - i] for i in range(1, order + 1))
                ys.append((float(b) * dt * math.cos((n + 1) * dt) - rest) / float(a[0]))
            return max(abs(y - math.sin(i * dt)) for i, y in enumerate(ys))
        self.assertAlmostEqual(math.log2(run(1 / 32) / run(1 / 64)), 3.0, delta=0.05)
        p = page(4)
        self.assertIn('陽的なら', p)
        self.assertIn("y''(0)", p)

    def test_an_implicit_multistep_step_evaluates_f_more_than_once(self):
        r = rows(ROOT / 'data/solvers/explicit_vs_implicit.csv')
        bdf2 = next(x for x in r if x['method'] == 'BDF2' and x['n'] == '100')
        self.assertGreater(int(bdf2['f_evaluations']), int(bdf2['steps']))          # 24 回 > 12 歩
        self.assertNotIn('`f` の評価を 1 歩に 1 回に抑え、', page(4))


class L25(T):
    def test_rk4_at_n_20_is_set_by_stability_not_by_accuracy(self):
        lam = abs(im.eigenvalue_range(20)[1])
        err31, _ = im.rk4_run(20, 31, 0.5)          # lam*dt = 2.83 > 2.7853: 限界の外
        err38, _ = im.rk4_run(20, 38, 0.5)          # 限界の内側（0.83 倍）。誤差は目標 1e-3 より 5 桁近く小さい
        self.assertTrue(err31 is None or err31 > 1e-3)
        self.assertLess(err38, 1e-7)
        self.assertAlmostEqual(lam * 0.5 / 38 / 2.7853, 0.83, delta=0.01)
        p = page(5)
        self.assertNotIn('安定ではなく精度で決まっている', p)
        self.assertIn('安定性で決まって', p)

    def test_the_cost_order_depends_on_the_target(self):
        r = {(x['n'], float(x['target_error']), x['method']): x for x in rows(DATA / 'l25_tolerance_cost.csv')}
        self.assertLess(int(r[('100', 1e-3, 'BDF2')]['ops_dense']), int(r[('100', 1e-3, 'RK4')]['ops_dense']))
        self.assertGreater(int(r[('100', 1e-5, 'BDF2')]['ops_dense']), int(r[('100', 1e-5, 'RK4')]['ops_dense']))
        self.assertEqual(r[('100', 1e-5, 'BDF2')]['ops_dense'], '1896200')
        self.assertEqual(r[('100', 1e-5, 'BDF2')]['ops_tridiagonal'], '104564')
        self.assertEqual(r[('100', 1e-5, 'RK4')]['steps'], r[('100', 1e-3, 'RK4')]['steps'])
        e = rows(ROOT / 'data/solvers/explicit_vs_implicit.csv')
        rk4 = next(x for x in e if x['method'] == 'RK4' and x['n'] == '100')
        bdf2 = next(x for x in e if x['method'] == 'BDF2' and x['n'] == '100')
        self.assertAlmostEqual(int(rk4['ops_tridiagonal']) / int(bdf2['ops_tridiagonal']), 93.1, delta=0.1)
        p = page(5)
        self.assertNotIn('約 100 分の 1', p)
        self.assertIn('約 93 分の 1', p)
        for s in ('1896200', '104564'):
            self.assertIn(s, p)

    def test_a_jacobian_without_the_cubic_term_makes_the_simplified_newton_step_diverge(self):
        r = {(x['jacobian'], x['h']): x for x in rows(DATA / 'l25_simplified_newton.csv')}
        self.assertEqual(r[('J at the start (page)', '0.05')]['status'], 'converged')
        self.assertEqual(r[('J without the cubic term', '0.05')]['status'], 'diverged')
        self.assertEqual(r[('J without the cubic term', '0.2')]['status'], 'diverged')
        p = page(5)
        self.assertNotIn('近似でも収束しますが、収束は遅くなります', p)
        self.assertIn('立方の項を落としたヤコビアン', p)


class L26(T):
    def test_the_three_index_examples_count_the_differentiations_the_same_way(self):
        r = {x['example']: x for x in rows(ROOT / 'data/solvers/pantelides_summary.csv')}
        self.assertEqual([int(r[k]['max_differentiations']) + 1 for k in ('chapter05', 'capacitors', 'pendulum')], [1, 2, 3])
        p = page(6)
        self.assertNotIn('を 1 回微分すれば ODE に直せます', p)
        self.assertIn('もう 1 回微分する', p)
        self.assertIn('der(v1) = i/(C1+C2)', p)
        self.assertIn('1 回微分すれば `z\'` が出て ODE', p)


class L27(T):
    def test_the_global_error_above_the_tolerance_is_for_an_increasing_solution(self):
        g = rows(ROOT / 'data/solvers/global_error.csv')
        self.assertAlmostEqual(float(next(x for x in g if x['rtol'] == '1e-06' and x['run_length_s'] == '80')['error_over_rtol']), 14.6, delta=0.05)
        for x in rows(ROOT / 'data/solvers/adaptive_tolerance.csv'):       # L2-2 の減衰する解は rtol 以下
            self.assertLessEqual(float(x['max_error_v']), float(x['rtol']))
        p = page(7)
        self.assertNotIn('公式は理由を書かない。全体の誤差は許容誤差より大きく積み上がる', p)
        self.assertIn('増加する解', p)


class L28(T):
    def test_the_evaluation_range_of_the_four_adaptive_omc_solvers_on_rc_ends_at_511(self):
        r = [x for x in rows(ROOT / 'data/solver-om/methods.csv') if x['model'] == 'RC' and x['build'] == 'default' and x['method'] in ('dassl', 'ida', 'cvode', 'gbode')]
        calls = {x['method']: int(x['f_calls']) for x in r}
        self.assertEqual((min(calls.values()), max(calls.values())), (90, 511))
        self.assertEqual(calls['gbode'], 198)
        p = page(8)
        self.assertNotIn('評価回数が 90 から 198 まで', p)
        self.assertIn('評価回数が 90（dassl）から 511（cvode）まで', p)

    def test_the_real_axis_limit_sentence_does_not_blame_the_polynomial_for_the_slow_growth(self):
        p = page(8)
        self.assertNotIn('としか伸びません。陽的 RK の安定関数は多項式で、A 安定にはなれないからです', p)
        self.assertIn('この 3 つでは', p)
        self.assertNotIn('刻みが安定の限界 2/1000 s を超えるためです', p)
        self.assertIn('2.785/1000', p)
        self.assertIn('rtol 1e-3', next(ln for ln in p.splitlines() if 'λ×刻みが 3.26 に張りつく' in ln))


class L29(T):
    def test_the_cost_of_stopping_at_the_outputs_is_not_monotone_in_the_number_of_outputs(self):
        def evals(n):
            return do.integrate_outputs([do.OUT_END * (i + 1) / n for i in range(n)], 'stop')['evaluations']
        e200, e250 = evals(200), evals(250)
        self.assertEqual((e200, e250), (2215, 1591))
        rec = {int(x['outputs']): int(x['stop_f_evals']) for x in rows(DATA / 'l29_output_scan.csv')}
        self.assertEqual((rec[200], rec[250], rec[300]), (2215, 1591, 1861))
        p = page(9)
        self.assertIn('2215', p)
        self.assertIn('1591', p)
        self.assertNotIn('許容誤差と同じ桁（2.96e-7）', p)
        self.assertIn('3 分の 1 以下（2.96e-7）', p)
        self.assertIn('補間誤差', p)


class L210(T):
    def test_the_gmres_iterations_do_not_grow_with_every_step_of_the_grid(self):
        rec = {(x['case'], int(x['m'])): (int(x['iterations_none']), int(x['iterations_ilu0'])) for x in rows(DATA / 'l210_gmres_scan.csv')}
        self.assertEqual((rec[('grid_s10', 25)][0], rec[('grid_s10', 30)][0]), (56, 49))   # 前処理なしは m = 25 → 30 で下がる
        ilu = [rec[('grid_s10', m)][1] for m in (10, 20, 25, 30, 40)]
        self.assertEqual(ilu, sorted(ilu))
        self.assertEqual({rec[('grid_s0.1', m)] for m in (10, 20, 30)}, {(9, 4)})
        old = {x['case']: x for x in rows(ROOT / 'data/solver-extra-a/sparse_gmres.csv') if x['case'] == 'grid'}
        self.assertTrue(old)
        p = page(10)
        self.assertIn('`s = 0.1`', p)
        self.assertIn('56 回', p)


class L211(T):
    def test_ros2_error_is_constant_only_for_large_lambda(self):
        r = {float(x['lambda']): float(x['ros2']) for x in rows(DATA / 'l211_ros2_lambda.csv')}
        self.assertAlmostEqual(r[-100.0], 0.222, delta=0.001)
        for lam in (-1e4, -1e5, -1e6, -1e7):
            self.assertAlmostEqual(r[lam], 0.2437, delta=0.0005)
        p = page(11)
        self.assertNotIn('ROS2 は λ によらず 0.244 です', p)
        self.assertIn('1e4 以上', p)

    def test_imex_cost_ratio_ends_at_4_5(self):
        r = {int(x['steps']): int(x['ops']) for x in rows(ROOT / 'data/solver-extra-b/imex.csv') if x['method'] == 'imex'}
        b = {int(x['steps']): int(x['ops']) for x in rows(ROOT / 'data/solver-extra-b/imex.csv') if x['method'] == 'be'}
        ratios = [b[s] / r[s] for s in r]
        self.assertAlmostEqual(max(ratios), 4.55, delta=0.01)
        self.assertAlmostEqual(min(ratios), 3.23, delta=0.01)
        p = page(11)
        self.assertNotIn('3.2〜4.6 倍', p)
        self.assertIn('3.2〜4.5 倍', p)

    def test_fewer_f_calls_of_radauiia3_is_not_faster_in_every_other_count(self):
        r = rows(ROOT / 'data/open-causes-2026-12b/gbode_other_models.csv')
        by = {(x['model'], x['gbm'], x['tolerance']): x for x in r if x['solver'] == 'gbode' and x['gbm'] in ('esdirk4', 'radauIIA3')}
        models = sorted({k[0] for k in by})
        self.assertTrue(all(int(by[(m, 'radauIIA3', t)]['f_calls']) < int(by[(m, 'esdirk4', t)]['f_calls']) for m in models for t in ('1e-06', '1e-08')))
        self.assertGreater(int(by[('OpenCauses.Linear2', 'radauIIA3', '1e-06')]['steps']), int(by[('OpenCauses.Linear2', 'esdirk4', '1e-06')]['steps']))
        self.assertGreater(int(by[('OpenCauses.Robertson', 'radauIIA3', '1e-06')]['jac_calls']), int(by[('OpenCauses.Robertson', 'esdirk4', '1e-06')]['jac_calls']))
        p = page(11)
        self.assertNotIn('同じ向き。\n', p)
        self.assertIn('時間は測っていません', p)
        self.assertIn('Linear2', p)
        self.assertIn('Robertson', p)


class L212(T):
    def test_the_effect_of_putting_the_sensitivity_into_the_error_test_changes_with_the_tolerance(self):
        r = {float(x['rtol']): x for x in rows(DATA / 'l212_sensitivity_rtol_scan.csv')}
        eff = {t: float(x['max_error_s_y_only']) / float(x['max_error_s_y_and_s']) for t, x in r.items()}
        self.assertLess(eff[1e-2], 1.0)                                    # 緩い許容誤差では効かない
        for t in (1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8):
            self.assertTrue(2.6 < eff[t] < 3.8, (t, eff[t]))
        rel = [float(x['max_error_s_y_only']) / float(x['max_error_y_y_only']) for x in r.values()]
        self.assertTrue(3.5 < min(rel) and max(rel) < 7.5)
        p = page(12)
        self.assertIn('1e-2', p)
        self.assertIn('0.85', p)
        self.assertNotIn('感度の誤差は状態より 1 桁近く大きくなりました', p)


class Length(T):
    def test_pages_stay_within_4000_characters(self):
        for n in range(1, 13):
            c = prose_chars(page(n))
            self.assertTrue(2500 <= c <= 4000, f'L2-{n}: {c} 字')


if __name__ == '__main__':
    unittest.main()
