"""掘り下げ資料 L2 の本文の直し 48 件（S203・S204）の独立の監査（S208）が再現した誤りの直し。
標準ライブラリと既存の src/Python の関数だけ、通信しない、omc を呼ばない。記録は data/deep-dive-l2-fix-audit-2026-12/
（src/Python/figures/deep_dive_l2_fix_audit_records.py が書く）。どの項目も、先に再計算・記録で事実を決め、ページの文がそれに合うことを見る。

- cosim.stability_limit の粗い走査（S205 が報告）: 比 5.9・6 の幅の狭い不安定域と、比 50 の Jacobi 型の 1 次外挿の限界を飛ばした
- L2-5: 歩数の候補が 1.25 倍刻みなので「誤差は目標より 5 桁小さい」「76 %」「93 分の 1」は候補の粗さの分だけ動く（1 歩ずつ探すと 4.5e-4・89 %・85.5 分の 1）
- L2-10: 反復の回数が一直線でないのは右辺 1 + 0.5 sin i の性質（右辺を 1 にすると単調）。J*v の差商を L2-5 から戻す
- L2-12: 感度を判定に入れる効果の範囲は atol = rtol × 1e-3 での値（atol を緩めると rtol 1e-2 で 158 倍）
- L2-4: 起動の次数は y''(0) = 0 なら約 3 次だが、y'''(0) も 0 なら約 4 次
- L2-9: 止める側の費用が単調でない原因は、出力間隔が自然な刻みの 1.1 倍ほどを境に 1 区間 2 歩近くから 1 歩になること
- 最適化 L2-13: 3 点の最悪は 12 点の 1.4〜1.8 倍だが、6 点は 12 点とほぼ同じ（0.9〜1.1 倍）
- 最適化 L2-7: 9.6e-07 は L3-4 の出力との差、17 倍は同じ設定の再実行（1.0e-06 と 6e-08）の比
- 字数: 直したページは 4000 字以内
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/solvers', 'src/Python/optimization', 'tests'):
    sys.path.insert(0, str(ROOT / sub))
import bodies_s3 as bd  # noqa: E402
import cosim  # noqa: E402
import implicit as im  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

DATA = ROOT / 'data/deep-dive-l2-fix-audit-2026-12'
SOLV = ROOT / 'book/deep-dive/solvers'
OPT = ROOT / 'book/deep-dive/optimization'


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def page(kind, n):
    return next((SOLV if kind == 's' else OPT).glob(f'l2-{n}-*.md')).read_text(encoding='utf-8')


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:70]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:70]}')


class CosimStabilityLimit(T):
    def test_narrow_unstable_window_is_not_skipped(self):
        # 閉じた式（bodies_s3.gs_euler_closed）が正本。比 5.828 を超えると 8 近くから 4 近くへ落ちる
        for r in (5.9, 6.0, 7.0):
            self.assertAlmostEqual(cosim.stability_limit('gs-euler', r), bd.gs_euler_closed(r), delta=0.01, msg=r)
        self.assertLess(cosim.stability_limit('gs-euler', 5.9), 3.7)
        self.assertLess(cosim.stability_limit('gs-euler', 6.0), 3.6)

    def test_limit_between_the_last_coarse_point_and_the_cap_is_found(self):
        # 比 50 の Jacobi 型（部品は厳密、入力は 1 次外挿）は 17.37 で不安定になる。旧い走査は 14.8 の次の 22.2 が上限 20 を超え、検査せずに「限界なし」を返した
        self.assertAlmostEqual(cosim.stability_limit('jacobi-linear', 50.0), 17.38, delta=0.02)

    def test_agrees_with_the_closed_form_over_many_ratios(self):
        for r in (1.0, 2.0, 3.0, 5.0, 5.8, 5.9, 6.0, 8.0, 16.0, 100.0):
            self.assertAlmostEqual(cosim.stability_limit('gs-euler', r), bd.gs_euler_closed(r), delta=0.01, msg=r)

    def test_values_used_by_the_pages_do_not_change(self):
        with (ROOT / 'data/solver-cosim/stability_limits.csv').open(encoding='utf-8', newline='') as f:
            for c in csv.DictReader(f):
                limit = cosim.stability_limit(c['scheme'], float(c['C2_over_C1']))
                if c['lam_H_max']:
                    self.assertAlmostEqual(limit, float(c['lam_H_max']), delta=6e-5, msg=c)
                else:
                    self.assertIsNone(limit, c)

    def test_a_scheme_without_a_limit_still_reports_none(self):
        for scheme in ('jacobi-hold', 'gs-hold', 'gs-linear'):
            for r in (1.0, 5.9, 6.0, 50.0, 100.0):
                self.assertIsNone(cosim.stability_limit(scheme, r), (scheme, r))

    def test_the_record_lists_the_windows_the_old_scan_skipped(self):
        r = {(x['scheme'], float(x['C2_over_C1'])): x for x in rows('cosim_windows.csv')}
        self.assertTrue(r[('gs-euler', 5.9)]['unstable_windows_fine_scan_dx0.01'].startswith('3.67-4.41;'))
        self.assertAlmostEqual(float(r[('gs-euler', 5.9)]['stability_limit_now']), 3.66, delta=0.01)
        self.assertAlmostEqual(float(r[('jacobi-linear', 50.0)]['stability_limit_now']), 17.37, delta=0.01)


class L25(T):
    def test_the_rk4_step_count_is_set_by_stability_and_the_five_digits_come_from_the_coarse_candidates(self):
        lam = abs(im.eigenvalue_range(20)[1])
        self.assertAlmostEqual(lam * 0.5 / 2.7853, 31.49, places=2)
        e31, _ = im.rk4_run(20, 31, 0.5)
        e32, _ = im.rk4_run(20, 32, 0.5)
        self.assertGreater(e31, 1e-3)                            # 限界の外（2.83）
        self.assertAlmostEqual(e32, 4.47e-4, delta=1e-5)         # 限界の内側すぐ。目標 1e-3 の 2 倍ほどしか小さくない
        self.assertAlmostEqual(im.rk4_run(20, 38, 0.5)[0], 3.2e-8, delta=1e-9)       # 候補が 1.25 倍刻みなので 38 歩になり、5 桁小さい
        r = {(x['n'], x['target_error'], x['method']): x for x in rows('l25_every_step.csv')}
        rk, bdf = r[('100', '0.001', 'RK4')], r[('100', '0.001', 'BDF2')]
        self.assertEqual(int(rk['steps']), 732)
        self.assertAlmostEqual(int(bdf['ops_dense']) / int(rk['ops_dense']), 0.89, delta=0.005)
        self.assertAlmostEqual(int(rk['ops_tridiagonal']) / int(bdf['ops_tridiagonal']), 85.5, delta=0.1)
        # 1e-5 でも向きは同じ: 密の BDF2 は RK4 に負け、三重対角は勝つ
        rk5, bdf5 = r[('100', '1e-05', 'RK4')], r[('100', '1e-05', 'BDF2')]
        self.assertGreater(int(bdf5['ops_dense']), int(rk5['ops_dense']))
        self.assertLess(int(bdf5['ops_tridiagonal']), int(rk5['ops_tridiagonal']))
        p = page('s', 5)
        self.assertIn('候補が 1.25 倍刻みのため。1 歩ずつなら 32 歩で 4.5e-4', p)
        self.assertIn('1 歩ずつなら 89 % と 85.5 分の 1', p)


class L210(T):
    def test_the_iteration_count_is_monotone_for_a_constant_right_hand_side_and_zigzags_for_the_pages(self):
        r = rows('l210_gmres_rhs.csv')

        def col(kind, s):
            return [int(x['iterations_none']) for x in r if x['rhs'] == kind and float(x['s']) == s]
        self.assertEqual(col('ones', 10.0), sorted(col('ones', 10.0)))
        self.assertEqual((col('ones', 10.0)[0], col('ones', 10.0)[-1]), (15, 57))
        page_rhs = col('page', 10.0)
        self.assertNotEqual(page_rhs, sorted(page_rhs))
        self.assertGreater(page_rhs[5], page_rhs[6])               # 56 → 49 のような下がり
        self.assertEqual(set(col('ones', 0.1)[1:]), {9})            # s = 0.1 は格子に依らない
        p = page('s', 10)
        self.assertIn('この右辺（`1 + 0.5 sin i`）では一直線ではありません', p)
        self.assertIn('右辺を全部 1 にすると', p)

    def test_the_matrix_free_product_is_back_on_the_krylov_page(self):
        self.assertIn('`f` の差商で `J*v` を作れば要りません（L2-5）', page('s', 10))


class L212(T):
    def test_the_effect_of_the_sensitivity_in_the_error_test_depends_on_atol(self):
        r = {(float(x['atol_over_rtol']), float(x['rtol'])): x for x in rows('l212_atol_scan.csv')}
        self.assertAlmostEqual(float(r[(1e-3, 1e-2)]['effect_of_s_in_test']), 0.85, delta=0.01)       # ページの atol
        self.assertGreater(float(r[(0.1, 1e-2)]['effect_of_s_in_test']), 100)                          # atol を緩めると効果が桁違い
        self.assertGreater(float(r[(0.1, 1e-2)]['s_error_over_y_error_y_only']), 90)
        p = page('s', 12)
        self.assertIn('`atol = rtol × 1e-3` で `rtol` を 1e-2〜1e-8 に振ると', p)
        self.assertIn('`atol` を `rtol × 0.1` にすると、1e-2 では `y` の 95 倍、効果は 158 倍でした', p)
        faq = next(ln for ln in p.splitlines() if ln.startswith('- 「感度は、状態の誤差を守れば'))
        self.assertIn('`atol = rtol × 1e-3`', faq)


class L24(T):
    def test_the_start_up_order_follows_the_first_non_zero_derivative(self):
        r = {(x['problem'].split(' (')[0], x['k']): x for x in rows('l24_ramp_y2zero.csv')}
        for k in ('3', '4', '6'):
            self.assertAlmostEqual(float(r[("y'=-y+t^2", k)]['order_dt_1_64_to_1_128']), 3.0, delta=0.1)
            self.assertLess(float(r[("y'=-5y+cos t", k)]['order_dt_1_64_to_1_128']), 2.0)
        self.assertAlmostEqual(float(r[("y'=-y+t^3", '3')]['order_dt_1_64_to_1_128']), 3.0, delta=0.1)
        self.assertAlmostEqual(float(r[("y'=-y+t^3", '6')]['order_dt_1_64_to_1_128']), 4.0, delta=0.1)   # y'''(0) = 0 なら 3 次では止まらない
        p = page('s', 4)
        self.assertIn("`y''(0) = 0` なら、第 1 歩の誤差は `y'''(0)` に移り", p)
        self.assertIn("`y'''(0)` も 0 の `y' = -y + t^3` は約 4 次", p)
        ex = (SOLV / 'exercises/l2.md').read_text(encoding='utf-8')
        self.assertNotIn("`y' = cos t` のように `y''(0) = 0` なら、次数 3 まで戻る", ex)
        self.assertIn("`y' = -y + t^3` で約 4", ex)


class L29(T):
    def test_the_cost_hump_is_where_the_output_spacing_crosses_the_natural_step(self):
        r = rows('l29_cost_hump.csv')
        for tol in {x['rtol'] for x in r}:
            t = [x for x in r if x['rtol'] == tol]
            long_ = [float(x['attempts_per_interval']) for x in t if float(x['spacing_over_natural_step']) >= 1.18]
            short = [float(x['attempts_per_interval']) for x in t if float(x['spacing_over_natural_step']) <= 1.06]
            self.assertGreater(min(long_), 1.7, tol)               # 間隔が自然な刻みより長いと 1 区間に 2 歩近く
            self.assertLess(max(short), 1.12, tol)                 # 短いと 1 歩ずつ
        p = page('s', 9)
        self.assertNotIn('（原因は切り分けていません）', p)
        self.assertIn('出力間隔が自然な刻み（平均 0.085 s）の 1.1 倍ほどより長いと', p)


class O13(T):
    def test_three_points_are_much_worse_than_twelve_but_six_are_about_the_same(self):
        r = rows('o2_mhe_seed_sets.csv')
        worst = {(x['seed_offset'], x['window']): float(x['worst_abs_error_w']) for x in r}
        offs = sorted({x['seed_offset'] for x in r})
        self.assertEqual(len(offs), 10)
        r3 = [worst[(o, '3')] / worst[(o, '12')] for o in offs]
        r6 = [worst[(o, '6')] / worst[(o, '12')] for o in offs]
        self.assertTrue(1.4 <= min(r3) and max(r3) <= 1.85, (min(r3), max(r3)))
        self.assertTrue(0.88 <= min(r6) and max(r6) <= 1.1, (min(r6), max(r6)))
        self.assertLess(sum(r6) / len(r6), 1.0)                    # 6 点は 12 点と同じか、少し小さい
        self.assertAlmostEqual(worst[('0', '3')], 179.0, delta=0.5)  # ページの組と同じ
        p = page('o', 13)
        self.assertIn('標本を 10 組に替えても、3 点は 12 点の 1.4〜1.8 倍で、6 点は 12 点の 0.9〜1.1 倍', p)


class O7(T):
    def test_the_two_differences_come_from_two_different_runs(self):
        with (ROOT / 'data/optimization-l2b/shoot_solutions.csv').open(newline='', encoding='utf-8') as f:
            single = next(x for x in csv.DictReader(f) if x['method'] == 'single')
        self.assertAlmostEqual(float(single['max_dq_vs_omc']), 9.59e-7, delta=1e-9)       # 表の 9.6e-07: L3-4 の omc の出力（opt_room_q.csv）との差
        with (ROOT / 'data/unknowns-2026-12/ipopt_relax.csv').open(newline='', encoding='utf-8') as f:
            d = next(x for x in csv.DictReader(f) if x['case'] == 'default')
        self.assertAlmostEqual(float(d['q_max_abs_diff_python']), 1.0073e-6, delta=1e-9)  # 17 倍はこちら（同じ設定の再実行）
        self.assertAlmostEqual(float(d['q_max_abs_diff_python']) / float(d['q_max_minus_6']), 16.8, delta=0.1)
        p = page('o', 7)
        self.assertIn('再実行の値どうしで 1.0e-06 と 6e-08', p)
        self.assertIn('9.6e-07 は L3-4 の出力との差で、再実行との差（1.0e-06）とは別の実行の値', p)


class L28(T):
    def test_maplesim_default_tolerance_is_tied_to_its_variable_step_solvers(self):
        l3 = (SOLV / 'l3-2-other-tools.md').read_text(encoding='utf-8')
        self.assertIn('絶対・相対の許容誤差はどちらも 1e-5 で、可変刻みだけに効きます', l3)      # L3-2 の基準
        p = page('s', 8)
        self.assertIn('MapleSim の 1e-5 は相対と絶対の両方で、可変刻みの CK45・RKF45・Rosenbrock だけに効き', p)


class OtherSeeds(T):
    """S203・S204 の主張を、別の種で見た記録（ページは変えない）。"""

    def test_records_support_the_pages(self):
        ridge = {int(x['degree']): int(x['seeds_with_best_lambda_not_zero']) for x in rows('o2_ridge_other_seeds.csv')}
        self.assertGreaterEqual(ridge[4], 27)
        self.assertGreaterEqual(ridge[3], 20)
        ro = {int(x['d']): x for x in rows('o2_rosenbrock_other_seeds.csv')}
        self.assertLess(float(ro[8]['ei_over_random']), 0.7)                          # 64 種では 8 変数でも EI が良い
        self.assertGreaterEqual(int(ro[8]['ei_better_seeds']), 44)
        self.assertEqual([float(ro[d]['ei_over_random']) < 0.6 for d in (2, 4, 8)], [True] * 3)
        so = {x['quantity']: int(x['count']) for x in rows('o2_sobol_other_seeds.csv')}
        self.assertEqual(so['ST_R_over_COP'], 10)
        self.assertLess(so['S1_R_over_COP'], 10)
        share = [float(x['median_area_share_pct']) for x in rows('o2_nsga_other_seeds.csv')]
        self.assertEqual(share, sorted(share))
        self.assertAlmostEqual(share[0], 93.2, delta=1.0)


class Shape(T):
    def test_edited_pages_stay_within_4000_characters(self):
        for kind, n in (('s', 4), ('s', 5), ('s', 8), ('s', 9), ('s', 10), ('s', 12), ('o', 7), ('o', 13)):
            self.assertLessEqual(prose_chars(page(kind, n)), 4000, (kind, n))


if __name__ == '__main__':
    unittest.main()
