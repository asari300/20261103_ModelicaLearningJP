"""S201・S202 が掘り下げ資料 L1（solvers・optimization）に入れた「直した後の文」38 件を、別の実装・別の条件で確かめた監査（S207）が再現した問題の直し。
標準ライブラリだけ、通信しない、omc を呼ばない。記録は data/deep-dive-l1-fix-audit-2026-12/（S201・S202 の記録は上書きしない）。
omc の記録（omc_over_variants.csv）は手元の 1.28.0-dev.beta.2 の結果で、教材と CI の 1.27.2 の結果ではない。

solvers
- 1: L1-10 Ts = 1 s の試行が連続より少ないのは 20 s・rtol 1e-6 の条件。40 s や rtol 1e-8 では逆転する
- 2: L1-4 評価回数の逆転は 0.3 V から。0.1 V は歩数を自由に選ぶと 3 つとも 12（ページの 20・20・40 は刻み 0.5 s の上限の影響）。5/dt は上限の見積もり
- 3: L1-6 atol は rtol × 終わりの y 以下で効く（終わりの y より小さいだけでは足りない）。演習の写し
- 4: L1-9 「多くても食い違わなければ実行される」は 1.28.0-dev の結果（1.27.2 の記録には食い違う場合の失敗だけ）
- 5: L1-11 delayMax と刻みの上限の関係は仕様の原文を読んでいないので【未確認】
- 6: 演習 L1-1-2 の剛性比の定義は実部
optimization
- 7: L1-1 格子が周期的な関数に負けるのは、周期が格子の間隔の整数分の 1 のとき
- 8: L1-2 熱容量・暖房の上限の記述はこの表の範囲
- 9: L1-4 揺れは列より約 2 桁小さい（1e-9 は 87 倍）
- 10: L1-5 fd-BFGS の 12 反復は h = 1e-4 と 1e-6 の 2 点だけ。間の値と許容誤差 1e-3 では 60 反復で止まらない
- 11: L1-7 罰則の超過は w を連続に取ると 0 にならず μ に反比例する（0 は格子の産物）
- 12: L1-11 黄金分割・Nelder–Mead 法も初めの数点は並列にできる（ほぼ並列にできない）
- 13: L1-13 d < 1.5 に当たる r1 の境界は 0.25 でなく 0.21（37 点では d が 2(1 − r1) より約 0.07 小さい）
- 14: L1-4 の演習の答の「含めたときだけ」は、ページが直した主張の写し
- 字数
"""
import csv
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/solvers', 'src/Python/optimization', 'tests'):
    sys.path.insert(0, str(ROOT / sub))
import clocked as ck  # noqa: E402
import l1_fix_audit_s as fa_solvers  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

SOLV = ROOT / 'book/deep-dive/solvers'
OPT = ROOT / 'book/deep-dive/optimization'
DATA = ROOT / 'data/deep-dive-l1-fix-audit-2026-12'
# 直す前（S207 の前）の字数。4000 を超えず、3990 字以上のページは直す前を超えない
BEFORE = {('solvers', 'l1-4-order-accuracy'): 3544, ('solvers', 'l1-6-step-control'): 3979, ('solvers', 'l1-9-initialization'): 3998,
          ('solvers', 'l1-10-clocks'): 3747, ('solvers', 'l1-11-beyond-ode'): 3523,
          ('optimization', 'l1-1-sweep-and-doe'): 3977, ('optimization', 'l1-2-sensitivity'): 3991, ('optimization', 'l1-4-search-methods'): 3993,
          ('optimization', 'l1-5-gradient-methods'): 3991, ('optimization', 'l1-7-pareto-front'): 3995, ('optimization', 'l1-11-cost-reproducibility'): 3974,
          ('optimization', 'l1-13-validate-fit'): 3518}


def text(path):
    return Path(path).read_text(encoding='utf-8')


def solv(name):
    return text(SOLV / f'{name}.md')


def opt(name):
    return text(OPT / f'{name}.md')


def rows(name):
    with (DATA / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def line_with(body, key):
    return next(ln for ln in body.splitlines() if key in ln)


class T(unittest.TestCase):
    def need(self, phrase, body):
        self.assertTrue(phrase in body, f'無い: {phrase[:80]}')

    def gone(self, phrase, body):
        self.assertTrue(phrase not in body, f'残っている: {phrase[:80]}')


class Solvers(T):
    def test_1_clock_comparison_reverses_with_the_run_length_and_the_tolerance(self):
        # 書き手の clocked.adaptive_run を別の条件で。20 s・rtol 1e-6 だけ Ts = 1 s が少ない
        self.assertLess(ck.adaptive_run(1.0, t_end=20.0)['steps'], ck.adaptive_run(None, t_end=20.0)['steps'])
        self.assertEqual((ck.adaptive_run(None, t_end=40.0)['steps'], ck.adaptive_run(1.0, t_end=40.0)['steps']), (232, 284))
        self.assertEqual((ck.adaptive_run(None, rtol=1e-8)['steps'], ck.adaptive_run(1.0, rtol=1e-8)['steps']), (280, 327))
        by = {(r['controller'], r['rtol']): [int(v) for v in r['counts_per_5s'].split()] for r in rows('clock_per_block.csv')}
        cont, held = by[('continuous', '1e-06')], by[('held', '1e-06')]
        self.assertTrue(cont[0] > 5 * cont[-1] and max(held) <= 1.3 * min(held))       # 連続は収まると減り、保持は変わらない
        body = solv('l1-10-clocks')
        self.need('40 s では連続 232 に対し `Ts = 1` s は 284', body)
        self.need('`rtol = 1e-8`（20 s）では 280 に対し 327', body)
        self.need('応答が 34 倍に育っても変わりません', body)

    def test_2_work_order_reverses_from_0_3_v_when_the_step_count_is_free(self):
        w = {r['target_V']: r for r in rows('work_free_n.csv')}
        self.assertEqual([int(w['0.3'][k]) for k in ('Euler_evals', 'Heun_evals', 'RK4_evals')], [6, 8, 12])
        self.assertEqual([int(w['0.1'][k]) for k in ('Euler_evals', 'Heun_evals', 'RK4_evals')], [12, 12, 12])
        for m in fa_solvers.METHODS:                                                      # 再計算
            self.assertEqual(fa_solvers.min_evaluations(m[1], m[2], 0.1)[0], 12)
        self.assertEqual(fa_solvers.min_evaluations(fa_solvers.METHODS[0][1], 1, 0.3)[0], 6)
        body = solv('l1-4-order-accuracy')
        self.need('Euler 6・Heun 8・RK4 12', body)
        self.need('0.1 V では 3 つとも 12', body)
        self.gone('目標を 0.1 V に緩めると、評価回数は Euler 20・Heun 20・RK4 40 で、RK4 が最も多くなります', body)

    def test_2b_euler_global_error_peaks_at_dt_over_2e_not_at_five_over_dt_times_the_local_error(self):
        dt = 0.001
        n = int(5 / dt)
        y, worst, t = 0.0, 0.0, 0.0
        for _ in range(n):
            y += dt * (1.0 - y)
            t += dt
            worst = max(worst, abs(y - (1.0 - math.exp(-t))))
        self.assertAlmostEqual(worst / dt, 1 / (2 * math.e), delta=0.003)                # 0.184 dt（5/dt × dt^2/2 = 2.5 dt の約 1/14）
        self.assertLess(worst, 0.1 * (5 / dt) * dt * dt / 2)
        self.need('dt/(2e)', solv('l1-4-order-accuracy'))

    def test_3_atol_works_below_rtol_times_y_end(self):
        a = {float(r['atol_over_rtol_y_end']): float(r['err_over_rtol']) for r in rows('atol_criterion.csv')}
        self.assertGreater(a[1000.0], 100.0)                                              # atol = y_end / 1000 でも rtol の 160 倍
        self.assertLess(a[1.0], 6.0)
        for r in fa_solvers.atol_rows():                                                  # 再計算
            if r['atol_over_rtol_y_end'] in (1000.0, 1.0):
                self.assertAlmostEqual(r['err_over_rtol'], a[r['atol_over_rtol_y_end']], delta=0.01 * a[r['atol_over_rtol_y_end']])
        body = solv('l1-6-step-control')
        self.need('`rtol` × 終わりの `y`（2e-15）以下', body)
        self.gone('終わりの `y`（2e-9）よりずっと小さくすると、誤差は `rtol` に近づきます', body)
        ex = text(SOLV / 'exercises/l1.md')
        answer = ex.split('### 答 L1-6-2')[1].split('### 答 L1-6-3')[0]
        self.gone('`atol` を `y` よりずっと小さくする', answer)
        self.gone('刻みが小さくなり続け', ex.split('### 答 L1-6-3')[1].split('### 答 L1-7-1')[0])

    def test_3b_error_grows_in_proportion_to_the_run_length(self):
        g = {(float(r['lambda']), float(r['t_end_s'])): float(r['err_over_rtol']) for r in rows('growth_with_length.csv')}
        for lam in (-1.0, -3.0, 1.0):
            self.assertTrue(15.0 < g[(lam, 80.0)] / g[(lam, 5.0)] < 18.0)       # 長さ 16 倍で誤差も約 16 倍

    def test_4_consistent_over_specification_is_a_1_28_result(self):
        o = {r['model']: r for r in rows('omc_over_variants.csv')}
        self.assertTrue(all(r['omc'].startswith('v1.28.0-dev.beta.2') for r in o.values()))
        self.assertEqual((o['O0']['initialized'], o['O9']['initialized'], o['O6']['initialized'], o['O4']['initialized'], o['O2']['initialized']),
                         ('yes', 'yes', 'yes', 'no', 'no'))                               # 食い違いが約 1e-6 以下なら実行され、1e-4 で失敗
        self.assertEqual((o['T2']['initialized'], o['T2bad']['initialized']), ('yes', 'no'))
        line = line_with(solv('l1-9-initialization'), '多くても食い違わなければ実行されます')
        self.need('1.28.0-dev', line)

    def test_5_delay_max_step_limit_is_not_asserted(self):
        body = solv('l1-11-beyond-ode')
        self.gone('刻みの上限を決めるのは最小の遅延で、`delayMax` ではありません', body)
        self.need('【未確認】', line_with(body, '`delay` の `delayMax` は、あとで足せばよい'))

    def test_6_exercise_defines_the_stiffness_ratio_by_real_parts(self):
        self.need('実部の絶対値の比が 1000', text(SOLV / 'exercises/l1.md'))

    def test_the_old_reason_is_not_kept_in_the_s164_docstring(self):
        body = text(ROOT / 'tests/test_solver_audit.py')
        self.gone('不安定な応答が大きくなり rtol が刻みを広げる', body)


class Optimization(T):
    def test_7_the_grid_loses_only_when_the_period_matches_the_spacing(self):
        p = {float(r['m']): r for r in rows('periodic_grid.csv')}
        for m in (4.0, 8.0):
            self.assertGreater(float(p[m]['grid_abs_error']), 0.99)
            self.assertLess(float(p[m]['lhs_rmse']), 0.3)
        for m in (1.0, 2.0, 3.0, 6.0):
            self.assertLess(float(p[m]['grid_abs_error']), 1e-9)                          # 周期が合わない関数では格子は厳密で、負けない
        self.need('周期が格子の間隔の整数分の 1 の関数のとき', line_with(opt('l1-1-sweep-and-doe'), '格子が負けるのは'))

    def test_8_sensitivity_statements_are_about_this_table(self):
        self.need('この表では暖房の上限', line_with(opt('l1-2-sensitivity'), '`σ` が `μ*` に近い変数'))

    def test_9_jitter_is_about_two_orders_below_the_column(self):
        self.need('約 2 桁', line_with(opt('l1-4-search-methods'), '拡大するため'))
        self.gone('2 桁以上小さい', opt('l1-4-search-methods'))

    def test_10_twelve_iterations_hold_only_at_the_two_h_of_the_table(self):
        s = {(r['tolerance'], float(r['h'])): int(r['iterations']) for r in rows('fd_bfgs_h_sweep.csv')}
        self.assertEqual((s[('0.001', 1e-4)], s[('0.001', 1e-6)]), (12, 12))
        self.assertEqual((s[('0.001', 3e-5)], s[('0.001', 1e-5)]), (60, 60))               # 間の値は止まらない
        import gradient as gr
        ts, y = gr.data()
        self.assertEqual(gr.fd_bfgs(ts, y, 1e-3, 1e-5)['iterations'], 60)                 # 再計算
        body = opt('l1-5-gradient-methods')
        self.gone('`h` が 1e-4〜1e-6 なら', body)
        self.need('60 反復', line_with(body, '閉形式の勾配（13 回）'))

    def test_11_penalty_excess_never_reaches_zero_with_a_continuous_weight(self):
        p = {float(r['mu']): r for r in rows('penalty_continuous.csv')}
        self.assertAlmostEqual(float(p[10.0]['continuous_excess']), 0.24, delta=0.02)
        self.assertAlmostEqual(float(p[100.0]['continuous_excess']), 0.024, delta=0.003)
        self.assertAlmostEqual(float(p[10.0]['continuous_excess']) / float(p[100.0]['continuous_excess']), 10.0, delta=1.0)   # 1/μ に比例
        self.assertEqual(float(p[100.0]['grid61_0.05_0.2_excess']), 0.0)                  # 0 は格子の産物
        self.assertGreater(float(p[1000.0]['continuous_excess']), 0.0)
        body = opt('l1-7-pareto-front')
        self.gone('61 点に細かくすると `μ = 10` で超過 0.65 K h、`μ = 100` で 0 です', body)
        self.need('`w` を連続に取ると', body)
        self.need('0.024', body)

    def test_12_the_first_points_of_golden_section_and_nelder_mead_are_parallel(self):
        body = opt('l1-11-cost-reproducibility')
        self.need('ほぼ並列にできない', line_with(body, '| 黄金分割'))
        self.need('ほぼ並列にできない', line_with(body, '| Nelder–Mead 法'))
        self.need("'、ほぼ並列にできない'", text(ROOT / 'src/Python/figures/fig_optimization.py'))

    def test_13_dw_below_1_5_is_r1_above_0_21(self):
        r = {x['lag_s']: x for x in rows('dw_vs_r1.csv')}['300']
        self.assertAlmostEqual(float(r['dw_minus_2_1_minus_r1_mean']), -0.068, delta=0.02)
        self.assertGreater(float(r['agree_r1_0.21']), 0.95)
        self.assertLess(float(r['agree_r1_0.25']), 0.93)
        self.assertAlmostEqual(float(r['r1_above_0.21']), float(r['dw_below_1.5']), delta=0.02)
        para = line_with(opt('l1-13-validate-fit'), '85 %')
        self.need('0.21', para)
        self.gone('同じ境界の `r1 > 0.25` なら 74 %', para)

    def test_12b_bfgs_fails_exactly_at_the_three_points_of_l1_12(self):
        f = {r['method']: r['failed_starts_G_C'] for r in rows('start_failures.csv')}
        self.assertEqual(f['bfgs'], '(250,5e+06) (500,2.5e+06) (500,5e+06)')
        for point in ('(250,5e+06)', '(500,2.5e+06)', '(500,5e+06)'):
            self.assertNotIn(point, f['gn'])
        self.assertEqual(f['gn-damped'], '')

    def test_14_exercise_answer_does_not_say_only_when_the_minimum_is_included(self):
        body = text(OPT / 'exercises/l1.md').split('### 答 L1-4-2')[1].split('### 答 L1-5-1')[0]
        self.gone('区間に -1.30 を含めたときだけである', body)


class Budget(T):
    def test_no_page_grows_past_its_limit(self):
        for (sub, name), before in BEFORE.items():
            n = prose_chars(text(ROOT / 'book/deep-dive' / sub / f'{name}.md'))
            self.assertTrue(n <= 4000, f'{name}: {n}')
            if before >= 3990:
                self.assertTrue(n <= before, f'{name}: {n} > {before}')


if __name__ == '__main__':
    unittest.main()
