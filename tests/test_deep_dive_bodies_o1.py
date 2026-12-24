"""最適化の掘り下げ資料 L1（15 ページ）の本文の説明を、書き手と別に確かめた監査（S202、記号 o1）が再現した誤りの直し。

標準ライブラリだけ、通信しない、omc・SciPy を呼ばない。どの項目も、先に再計算・記録（data/deep-dive-bodies-2026-12-o1/）・コードの挙動で
事実を決め、ページの文がそれに合うことを見る（直す前はここが落ちた）。記録は src/Python/optimization/bodies_o1.py が作る。

- L1-1: 乱数の保証は random() だけ（ラテン超方格は shuffle を使う）。関数が格子の間隔で周期的に振れると、格子は負ける
- L1-2: 熱容量がいちばん効かないのは電力量（逸脱では COP が 0.00）。σ が μ* に近いのは暖房の上限と熱容量（逸脱の R は 0.69）
- L1-3: Levenberg–Marquardt の歩は、ガウス・ニュートンの歩を縮めたものではない（向きが変わる）
- L1-4: 区間に -1.30 を含めても黄金分割は別の谷に着く。差分の勾配が拡大するのは、誤差の最大（最右列）ではなく細かな不揃い
- L1-5: 最急降下（G と C のまま）の G は 60 から 50.2 へ逆向きに動き、C は動かない。h = 1e-8 は 12 反復とは限らない
- L1-7: 二乗の罰則の超過が 0 になるのは、設計が 14 通りしかないため
- L1-9: 16 刻みで戻る原因は S178 が解いた（出典の【未確認】が古い）
- L1-10: 次数を上げても検証の誤差が下がり続けるのは種 127 の結果で、ほかの種では 4 次が 3 次より悪い
- L1-11: 4 並列の壁時計を、前の結果で次の点が決まる方法に当てはめない。差分進化の 1000 回は同定の数ではない。dict の順は PYTHONHASHSEED で変わらない
- L1-12: BFGS の失敗の角は、素のガウス・ニュートン法の角とは別
- L1-13: d と r1 の警告の率は、境界をそろえて比べる
- L1-14: 動的計画法に届かない理由は、1 ステップ先しか見ないためとは言えない（先読みを伸ばしても J は下がらない）
- 字数: 15 ページとも 4000 字以内（prose_chars）。4000 字以上だったページは無く、直す前の字数は BEFORE に残す
"""
import csv
import math
import os
import random
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/optimization', 'tests'):
    sys.path.insert(0, str(ROOT / sub))

import doe  # noqa: E402
import horizon as hz  # noqa: E402
import identify as idf  # noqa: E402
import pareto as pa  # noqa: E402
import search as sr  # noqa: E402
import surrogate as sg  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

DATA = ROOT / 'data/deep-dive-bodies-2026-12-o1'
BOOK = ROOT / 'book/deep-dive/optimization'

# 直す前の prose_chars（main 7144609）。参考（報告の前→後の比較用）
BEFORE = {'l1-1-sweep-and-doe': 3978, 'l1-2-sensitivity': 3991, 'l1-3-identification': 3984, 'l1-4-search-methods': 3995,
          'l1-5-gradient-methods': 3994, 'l1-6-global-methods': 3463, 'l1-7-pareto-front': 3982, 'l1-8-monte-carlo': 3482,
          'l1-9-multistep-mpc': 3965, 'l1-10-surrogate': 3184, 'l1-11-cost-reproducibility': 3929, 'l1-12-stop-scale-start': 3786,
          'l1-13-validate-fit': 3481, 'l1-14-multifidelity-rl': 3365, 'l1-15-noise-events': 3892}


def text(path):
    return Path(path).read_text(encoding='utf-8')


def page(name):
    return text(BOOK / f'{name}.md')


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def data_rows(name):
    with (ROOT / 'data/optimization' / name).open(newline='', encoding='utf-8') as f:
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


class L1_1(T):
    def test_the_guarantee_is_random_only_and_the_design_uses_shuffle(self):
        import inspect
        self.assertIn('shuffle', inspect.getsource(doe.latin_hypercube))
        body = page('l1-1-sweep-and-doe')
        self.assertNotIn('の系列は Python の版が変わっても同じと', body)
        para = line_with(body, '先頭 12 桁は')
        for word in ('random()', 'shuffle', '版'):
            self.assertIn(word, para)

    def test_a_periodic_function_beats_the_grid(self):
        r = {x['design']: float(x['abs_error_or_rmse_of_the_mean']) for x in rows('l1_1_periodic_grid.csv')}
        self.assertAlmostEqual(r['midpoint grid 4x4'], 1.0, places=9)     # cos(2 pi 4 u): every grid point sits at the same phase
        self.assertLess(r['latin hypercube'], 0.1)
        self.assertLess(r['random'], 0.25)
        self.assertIn('周期', line_with(page('l1-1-sweep-and-doe'), '格子が負けるのは'))


class L1_2(T):
    def test_capacity_is_least_effective_only_for_energy(self):
        m = {x['parameter']: x for x in data_rows('morris.csv')}
        energy = {k: float(v['mu_star_energy_kwh']) for k, v in m.items()}
        dev = {k: float(v['mu_star_deviation_kh']) for k, v in m.items()}
        self.assertEqual(min(energy, key=energy.get), 'capacity')
        self.assertEqual(min(dev, key=dev.get), 'cop')                      # 0.00 < capacity's 6.90
        body = page('l1-2-sensitivity')
        self.assertNotIn('熱容量は 5 つの中でいちばん効きません', body)
        self.assertIn('COP', line_with(body, '熱容量は'))

    def test_other_seeds_keep_capacity_least_for_energy_and_cop_zero_for_deviation(self):
        r = rows('l1_2_morris_seeds.csv')
        self.assertEqual(len(r), 30)
        for x in r:
            e = [float(x[f'mu_energy_{n}']) for n in ('R', 'cap', 'setpoint', 'cop', 'capacity')]
            d = [float(x[f'mu_deviation_{n}']) for n in ('R', 'cap', 'setpoint', 'cop', 'capacity')]
            self.assertEqual(e.index(min(e)), 4)
            self.assertEqual(d.index(min(d)), 3)
            self.assertEqual(sorted(sorted(range(5), key=lambda i: -e[i])[:2]), [0, 3])    # R and COP are the two that matter

    def test_sigma_close_to_mu_star_names_the_variables_that_are_close(self):
        m = {x['parameter']: x for x in data_rows('morris.csv')}
        ratio = lambda k, o: float(m[k][f'sigma_{o}']) / float(m[k][f'mu_star_{o}'])
        self.assertAlmostEqual(ratio('R', 'deviation_kh'), 0.687, places=2)          # the page's old pick: far from 1
        self.assertAlmostEqual(ratio('capacity', 'energy_kwh'), 1.0, places=2)
        self.assertGreater(ratio('capacity', 'deviation_kh'), 1.2)
        self.assertGreater(ratio('cap', 'energy_kwh'), 1.1)
        para = line_with(page('l1-2-sensitivity'), '効き方が点によって大きく違います')
        self.assertNotIn('逸脱の R', para)
        self.assertIn('熱容量', para)


class L1_3(T):
    def test_lm_step_changes_direction(self):
        r = {(x['start_G_C'], x['lambda']): float(x['cos_angle_to_gauss_newton']) for x in rows('l1_3_lm_direction.csv')}
        self.assertGreater(r[('60/1.6e+06', '0.001')], 0.9999)
        self.assertLess(r[('60/1.6e+06', '1')], 0.3)                                  # not a shortened Gauss-Newton step
        self.assertLess(r[('50/2e+06', '1')], 0)
        self.assertNotIn('洗練', page('l1-3-identification'))

    def test_the_direction_is_recomputed(self):
        ts = idf.ident.sample_times()
        y = idf.ident.measure(random.Random(idf.ident.SEED))
        g, c = 60.0, 1.6e6
        j = idf.jacobian(ts, g, c)
        res = [v - idf.ident.response(t, c, g) for t, v in zip(ts, y)]
        a = idf.normal_matrix(j)
        b = [sum(row[i] * r for row, r in zip(j, res)) for i in range(2)]
        gn = idf.solve(a, b)
        lm = idf.solve([[a[0][0] * 2.0, a[0][1]], [a[1][0], a[1][1] * 2.0]], b)         # lambda = 1
        cos = (gn[0] * lm[0] + gn[1] * lm[1]) / math.hypot(*gn) / math.hypot(*lm)
        self.assertLess(cos, 0.3)


class L1_4(T):
    def test_containing_the_deeper_valley_is_not_enough(self):
        for a, b in ((-2, 3), (-1.5, 3), (-1.31, 2)):
            x, _, _ = sr.golden_section(sr.bimodal, a, b, 1e-6)
            self.assertAlmostEqual(x, 1.1309, places=3)                               # the shallow valley although -1.30 is inside
        x, _, _ = sr.golden_section(sr.bimodal, -2, 2, 1e-6)
        self.assertAlmostEqual(x, -1.3008, places=3)
        self.assertNotIn('含めたときだけでした', page('l1-4-search-methods'))
        self.assertIn('[-2, 3]', page('l1-4-search-methods'))

    def test_the_jitter_is_far_below_the_error_column(self):
        r = {x['tol']: x for x in rows('l1_4_jitter.csv')}
        for tol in ('1e-07', '1e-09'):
            jitter, column, grad = float(r[tol]['wiggle_max_k2']), float(r[tol]['sse_error_column_k2']), float(r[tol]['gradient_rel_error_h1e-10'])
            self.assertLess(jitter, column / 50.0)                                   # 2 orders or more
            implied = column / (2e-10) / 307.1                                       # what amplifying the column by 1/(2h) would give
            self.assertGreater(implied, 100 * grad)
        para = line_with(page('l1-4-search-methods'), '拡大するため')
        self.assertNotIn('（表の最右列）', para)
        self.assertIn('約 2 桁小さい', para)                                         # S207: tol 1e-9 の行では 87 倍で、「2 桁以上」は言い過ぎ

    def test_switch_is_named(self):
        self.assertIn('暖房の切り替え', page('l1-4-search-methods'))

    def test_the_duplicate_sentence_is_gone_but_the_rule_stays(self):
        body = page('l1-4-search-methods')
        self.assertNotIn('これより小さな `h` は役に立ちません。', body)
        self.assertIn('釣り合うように選ぶ必要があります', body)


class L1_5(T):
    def test_raw_steepest_descent_goes_the_wrong_way_to_the_conditional_minimum(self):
        r = rows('l1_5_raw_steepest.csv')
        end, cond = r[0], r[1]
        self.assertAlmostEqual(float(end['G']), float(cond['G']), places=3)          # 50.2443: the minimum over G at C = 1.6e6
        self.assertLess(float(end['G']), 60.0)                                      # moved away from 100.96
        self.assertAlmostEqual(float(end['C']) / 1.6e6, 1.0, places=6)
        body = page('l1-5-gradient-methods')
        self.assertNotIn('までしか動かず', body)
        self.assertIn('逆', line_with(body, '最急降下は 300 反復で'))

    def test_the_conditional_minimum_is_recomputed(self):
        import gradient as gr
        ts, y = gr.data()
        f = lambda g: idf.sse_gc(ts, y, g, 1.6e6)
        lo, hi = 10.0, 500.0
        for _ in range(120):
            a, b = lo + (hi - lo) * 0.382, lo + (hi - lo) * 0.618
            lo, hi = (lo, b) if f(a) < f(b) else (a, hi)
        self.assertAlmostEqual((lo + hi) / 2, 50.2443, places=3)

    def test_h_1e8_does_not_always_give_12_iterations(self):
        r = {(x['tolerance'], x['h']): x for x in rows('l1_5_fd_stop.csv')}
        for tol in ('closed form', '0.001', '1e-05', '1e-07', '1e-09'):
            for h in ('0.0001', '1e-06'):
                self.assertEqual(r[(tol, h)]['iterations'], '12')
        self.assertEqual(r[('1e-05', '1e-08')]['iterations'], '14')                  # the page's own table
        self.assertEqual(r[('1e-09', '1e-08')]['stopped'], 'max_iter')
        self.assertNotIn('`h` が 1e-4〜1e-8 なら', page('l1-5-gradient-methods'))


class L1_7(T):
    def test_zero_excess_is_an_artifact_of_the_14_designs(self):
        r = {x['mu']: x for x in rows('l1_7_penalty_fine.csv')}
        self.assertGreater(float(r['10']['excess_kh']), 0.5)                         # w on a fine grid: still over the limit at mu = 10
        self.assertGreater(float(r['0.3']['excess_kh']), 5.0)
        designs = pa.designs()
        pts = [(d['cost'], d['dev']) for d in designs]
        for mu in (0.3, 10.0):
            i = pa.penalty_choice(pts, pa.LIMIT, mu)
            self.assertAlmostEqual(max(0.0, pts[i][1] - pa.LIMIT), 0.0)              # the page's table: 0.00 with the 14 designs
        body = page('l1-7-pareto-front')
        self.assertIn('14 通り', line_with(body, '超過が 0 になったのは'))

    def test_a_finer_w_grid_gives_a_cheaper_design_under_the_limit(self):
        w = 0.1072
        run = hz.run_gradient(1, pa.R_ROOM, w)
        self.assertLessEqual(run['dev'], pa.LIMIT)
        self.assertLess(pa.cap.PRICE * run['energy'], 758.0)                         # the page's w = 0.1 (758.03 yen) is the best of 14 only


class L1_9(T):
    def test_the_cause_of_the_rise_at_n16_is_not_listed_as_unconfirmed(self):
        body = page('l1-9-multistep-mpc')
        self.assertIn('予報を 24 時間の周期で繰り返すので', body)                   # the page states the cause
        last = [ln for ln in body.splitlines() if ln.startswith('- 【未確認】')][-1]
        self.assertNotIn('16 刻みで結果が戻る原因', last)
        self.assertTrue((ROOT / 'data/open-causes-2026-12/horizon_cut.csv').exists())


class L1_10(T):
    def test_other_seeds_do_not_keep_improving_with_degree(self):
        r = rows('l1_10_degree_seeds.csv')
        v = [[float(x[f'valid_rms_{d}']) for d in (1, 2, 3, 4)] for x in r]
        self.assertEqual(len(v), 30)
        self.assertEqual(sum(all(a[i] > a[i + 1] for i in range(3)) for a in v), 7)
        self.assertEqual(sum(a[3] > a[2] for a in v), 23)
        med = lambda xs: sorted(xs)[len(xs) // 2 - 1] / 2 + sorted(xs)[len(xs) // 2] / 2
        self.assertAlmostEqual(med([a[2] for a in v]), 0.73, places=2)
        self.assertAlmostEqual(med([a[3] for a in v]), 1.19, places=2)
        body = page('l1-10-surrogate')
        self.assertNotIn('訓練の誤差だけが下がる', body)
        self.assertIn('7 通り', line_with(body, '23 通り'))

    def test_one_other_seed_is_recomputed(self):
        r = {x['seed']: x for x in rows('l1_10_degree_seeds.csv')}['302']
        pts = doe.latin_hypercube(16, 2, random.Random(302))
        ys = [doe.energy_at(u) for u in pts]
        vpts, vys = sg.validation(30)
        got = [sg.rms([sg.predict(sg.fit(pts, ys, d), u, d) - y for u, y in zip(vpts, vys)]) for d in (3, 4)]
        self.assertAlmostEqual(got[0], float(r['valid_rms_3']), places=3)
        self.assertAlmostEqual(got[1], float(r['valid_rms_4']), places=3)
        self.assertGreater(got[1], got[0])                                          # degree 4 is worse than degree 3 for this seed


class L1_11(T):
    def test_the_next_point_of_golden_section_depends_on_the_previous_result(self):
        seen = {}
        for name, f in (('bimodal', sr.bimodal), ('shifted', lambda x: (x - 1.5) ** 2)):
            points = []
            sr.golden_section(lambda x, f=f, points=points: (points.append(x), f(x))[1], -2.0, 2.0, 1e-3)
            seen[name] = points
        a, b = seen['bimodal'], seen['shifted']
        self.assertEqual(a[:2], b[:2])                                                # only the first two points are fixed in advance
        self.assertNotEqual(a[2:6], b[2:6])

    def test_the_four_worker_column_only_shortens_what_can_be_split(self):
        r = {x['method']: x for x in data_rows('cost_counts.csv')}
        for m in ('黄金分割（1 変数）', 'Nelder–Mead 法'):
            self.assertEqual(r[m]['wall_seconds_4_workers'], r[m]['total_seconds_at_12_s'])
        self.assertEqual(r['BFGS と中心差分の勾配']['wall_seconds_4_workers'], '348')   # 68 - 3 * 13 = 29 rounds of 12 s
        self.assertEqual(r['差分進化']['wall_seconds_4_workers'], '3000')
        body = page('l1-11-cost-reproducibility')
        self.assertIn('並列にできない', line_with(body, '| 黄金分割'))
        self.assertIn('並列にできない', line_with(body, '| Nelder–Mead 法'))
        self.assertNotIn('108 s', body)

    def test_the_bfgs_rounds_are_recomputed(self):
        import gradient as gr
        ts, y = gr.data()
        r = gr.fd_bfgs(ts, y, None, 1e-6)
        self.assertEqual((r['evals'], r['g_evals'], r['evals'] - 3 * r['g_evals']), (68, 13, 29))

    def test_differential_evolution_count_is_not_an_identification_count(self):
        body = page('l1-11-cost-reproducibility')
        self.assertNotIn('同じ 2 変数の同定でも', body)
        self.assertIn('Rastrigin', line_with(body, '差分進化の 1000 回'))

    def test_dict_order_does_not_depend_on_the_hash_seed_but_set_order_does(self):
        code = "d={s:1 for s in ['alpha','beta','gamma','delta','eps','zeta']}; print(list(d)); print(list(set(d)))"
        out = []
        for seed in ('0', '1'):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            out.append(subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, env=env, timeout=10).stdout.splitlines())
        self.assertEqual(out[0][0], out[1][0])                                        # dict: insertion order
        self.assertNotEqual(out[0][1], out[1][1])                                     # set of str: changes with the hash seed
        body = page('l1-11-cost-reproducibility')
        self.assertNotIn('辞書・集合の順', body)
        self.assertIn('挿入', line_with(body, '**集合の順**'))


class L1_12(T):
    def test_bfgs_failures_are_in_another_corner(self):
        body = page('l1-12-stop-scale-start')
        self.assertIn('別の', line_with(body, 'BFGS の失敗 3 通り'))
        row_500 = [ln for ln in body.splitlines() if ln.startswith('| 500 |')][0]
        self.assertEqual(row_500.split('|')[-2].strip(), '○')                        # plain Gauss-Newton succeeds at (500, 5e6)


class L1_13(T):
    def test_the_two_rules_with_the_same_boundary(self):
        r = {x['lag_s']: x for x in rows('l1_13_flag_boundaries.csv')}['300']
        self.assertAlmostEqual(float(r['r1_gt_0.33']), 0.533, places=2)
        self.assertAlmostEqual(float(r['dw_lt_1.5']), 0.847, places=2)
        self.assertAlmostEqual(float(r['r1_gt_0.25']), 0.743, places=2)             # 0.743 は r1 > 0.25 の割合（事実）。S207: ただし d < 1.5 に当たる境界は r1 > 0.21（d は 2(1 - r1) より約 0.07 小さい）で、0.25 ではない
        self.assertAlmostEqual(float(r['dw_lt_1.34']), 0.637, places=2)
        para = line_with(page('l1-13-validate-fit'), '85 %')
        self.assertIn('境界', para)
        self.assertIn('0.21', para)                                                  # S207: d < 1.5 にあたる r1 の境界は 0.25 でなく 0.21（d は 2(1 - r1) より約 0.07 小さい）。74 % は境界が合っていない値


class L1_14(T):
    def test_a_longer_look_ahead_closes_part_of_the_gap_but_not_all(self):
        best = {}
        for x in rows('l1_14_mpc_horizon_j.csv'):
            n = int(x['hours_ahead'])
            best[n] = min(best.get(n, 1e9), float(x['J_yen']))
        self.assertAlmostEqual(best[1], 1174.7, delta=0.1)                           # the page's 1173 is on a finer w grid
        self.assertLess(best[24], 1131.0)                                           # 24 h ahead, w chosen again
        self.assertGreater(best[24], 1090.0 + 30.0)                                 # still far from dynamic programming (1090)
        self.assertTrue(all(best[a] >= best[b] - 1e-9 for a, b in ((1, 2), (2, 4), (4, 8), (8, 24))))
        body = page('l1-14-multifidelity-rl')
        self.assertNotIn('1 ステップ先しか見ないからで', body)
        para = line_with(body, '動的計画法に届かない')
        for word in ('1130', '1090', '切り分けていません'):
            self.assertIn(word, para)

    def test_cells_are_recomputed(self):
        import bodies_o1
        self.assertAlmostEqual(bodies_o1.mpc_day(1, 0.002), 1214.74, places=2)      # = multifid.run_mpc, the page's 1215
        self.assertAlmostEqual(bodies_o1.mpc_day(1, 10 ** -1.1), 1173.0, delta=0.5)      # the page's 1173 (log10 w = -1.1)
        self.assertAlmostEqual(bodies_o1.mpc_day(24, 10 ** -0.2), 1129.7, delta=0.1)


class Chars(T):
    def test_prose_chars_do_not_grow_past_the_limits(self):
        for name in BEFORE:
            n = prose_chars(page(name))
            self.assertLessEqual(n, 4000, f'{name}: {n}')


if __name__ == '__main__':
    unittest.main()
