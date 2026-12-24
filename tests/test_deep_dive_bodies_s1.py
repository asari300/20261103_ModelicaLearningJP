"""ソルバーの掘り下げ資料 L1（l1-1〜l1-11）の本文の説明を、書き手と別に確かめた監査（S201）が再現した誤りの直し。
標準ライブラリだけ、通信しない、omc を呼ばない。どの項目も、先に再計算・記録・コードの挙動で事実を決め、ページの文がそれに合うことを見る
（直す前はここが落ちた）。対照の実験は src/Python/solvers/bodies_s1.py、omc の記録（手元の 1.28.0-dev.beta.2）は
data/deep-dive-bodies-2026-12-s1/omc_over.csv（refresh_bodies_s1.py）。

- 1: L1-1 剛性比は「固有値の実部の絶対値の比」（L1-5 と同じ定義）
- 2: L1-4 「決まった精度なら次数の高い方法が得」は目標の誤差による（0.1 V では RK4 が最も多い）
- 3: L1-5 0.002 → 0.00201 は 1 % でなく 0.5 %
- 4: L1-6 atol の効き方（atol/rtol と atol と y の大小）。atol を y_end 未満にしても rtol の程度に戻らない
- 5: L1-6 減衰する解でも相対誤差は走る長さに比例して積み上がる。rtol だけ（atol 0）でも歩数は 87 で止まる
- 6: L1-7 z^3+z=c は式で解ける。不連続を跨いだ歩が採用され、最大誤差はその歩の終わりで出る
- 7: L1-8 5 モデルの gbode は既定の esdirk4（radauIIA2・dopri45 は dassl より最大差が大きいモデルがある）
- 8: L1-9 初期条件が多くても食い違わなければ実行される（omc の記録）。1 歩の誤差は z0 のずれに h の 1 次
- 9: L1-10 Ts = 1 s の試行が少ない理由は、発散ではなく、ティックの間の系の固有値が小さいこと
- 10: L1-11 強収束 0.5 次は乗法雑音。加法雑音は 1 次。遅延ありの解は符号を変えながら大きくなる。delayMax は刻みの上限を決めない
- 字数: 直したページは 4000 字を超えず、直す前に 3990 字以上のページは直す前を超えない
"""
import csv
import math
import random
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/solvers', 'tests'):
    sys.path.insert(0, str(ROOT / sub))
import adaptive as ad  # noqa: E402
import beyond_ode as bo  # noqa: E402
import clocked as ck  # noqa: E402
import control as ct  # noqa: E402
import events as ev  # noqa: E402
import experiments as ex  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

DEEP = ROOT / 'book/deep-dive/solvers'
DATA = ROOT / 'data/deep-dive-bodies-2026-12-s1'
# 直す前の字数（prose_chars）
BEFORE = {'l1-1-glossary-map': 2816, 'l1-2-model-to-solver': 3999, 'l1-3-explicit-implicit': 3650, 'l1-4-order-accuracy': 3472,
          'l1-5-stiffness': 3648, 'l1-6-step-control': 3994, 'l1-7-dae-events': 3993, 'l1-8-choosing': 3965,
          'l1-9-initialization': 3999, 'l1-10-clocks': 3607, 'l1-11-beyond-ode': 3270}


def page(name):
    return (DEEP / f'{name}.md').read_text(encoding='utf-8')


def rows(name):
    with (DATA / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def need(self, phrase, body):
        self.assertTrue(phrase in body, f'無い: {phrase[:80]}')

    def gone(self, phrase, body):
        self.assertTrue(phrase not in body, f'残っている: {phrase[:80]}')


class StiffnessRatio(T):
    def test_ratio_uses_the_real_parts_like_l1_5(self):
        self.need('固有値の実部の絶対値の最大と最小の比', page('l1-5-stiffness'))
        body = page('l1-1-glossary-map')
        self.need('固有値の実部の絶対値の比（剛性比）', body)
        self.gone('固有値の絶対値の比（剛性比）', body)
        # 絶対値（大きさ）の比では目安にならない例: 固有値 -1 と ±1000i は大きさの比 1000 だが、実部の最大は 1 で減衰の時間尺度は 1 つだけ
        self.assertEqual(abs(complex(0, 1000)) / abs(-1), 1000.0)
        self.assertEqual(max(abs(complex(-1, 0).real), abs(complex(0, 1000).real)), 1.0)


class WorkByTarget(T):
    def test_loose_target_reverses_the_work_order(self):
        by = {(float(r['target_V']), r['method']): int(r['f_evaluations']) for r in rows('work_by_target.csv')}
        for target, method in ((0.1, 'Euler'), (0.1, 'Heun'), (0.1, 'RK4'), (1e-3, 'Euler'), (1e-3, 'RK4')):
            m = next(m for m in ex.METHODS if m.name == method)
            self.assertEqual(ex.evaluations_for(m, target)[1], by[(target, method)])
        self.assertEqual((by[(0.1, 'Euler')], by[(0.1, 'Heun')], by[(0.1, 'RK4')]), (20, 20, 40))
        self.assertTrue(by[(1e-3, 'RK4')] < by[(1e-3, 'Heun')] < by[(1e-3, 'Euler')])
        self.assertTrue(by[(0.1, 'RK4')] > by[(0.1, 'Euler')])

    def test_page_states_the_condition(self):
        body = page('l1-4-order-accuracy')
        # S207: 20・20・40 は刻みの上限 0.5 s の影響。歩数を自由に選ぶと 0.1 V は 12・12・12、逆転は 0.3 V（6・8・12）から
        self.need('評価回数は Euler 6・Heun 8・RK4 12', body)
        self.need('表の 0.1 V の 20・20・40 は、刻みの上限が 0.5 s のためです', body)
        self.gone('滑らかな解を、決まった精度で求める問題では、段数が増えても', body)


class LimitScan(T):
    def test_0_00201_is_half_a_percent_wider(self):
        self.assertAlmostEqual(0.00201 / 0.002 - 1, 0.005, places=9)
        self.assertAlmostEqual(0.0021 / 0.002 - 1, 0.05, places=9)
        self.assertAlmostEqual(abs(1 - 1000 * 0.00201) ** 100, 2.7, places=1)
        body = page('l1-5-stiffness')
        self.need('0.5 % 刻みを広げた 0.00201 s で 2.7 倍に', body)
        self.gone('1 % 刻みを広げた 0.00201', body)


class Tolerance(T):
    def test_atol_dominates_below_atol_over_rtol_and_exceeds_y_only_below_atol(self):
        atol, rtol = 1e-6, 1e-6
        self.assertEqual(atol / rtol, 1.0)
        t_atol_dominates = math.log(1.0)          # y = exp(-t) < 1 から
        t_atol_above_y = math.log(1 / atol)        # y < atol から
        self.assertEqual(t_atol_dominates, 0.0)
        self.assertAlmostEqual(t_atol_above_y, 13.8155, places=3)
        n, y, exact, rel = ct.decay(1e-6)
        self.assertTrue(y < atol)                  # 終わりの値は atol より小さい（検査を通る）
        body = page('l1-6-step-control')
        self.need('`atol` の許す絶対誤差が `y` 自身より大きくなる', body)
        self.need('`y` が 1e-6 を下回ると', body)
        self.gone('`y` が 1 を下回ったあとは、`atol` が許す絶対誤差のほうが `y` 自身より大きい', body)

    def test_smaller_atol_than_y_end_does_not_bring_the_error_back_to_rtol(self):
        scan = {float(r['atol']): r for r in rows('atol_scan.csv')}
        for atol in (1e-9, 1e-12, 1e-15, 0.0):
            n, y, exact, rel = ct.decay(atol)
            self.assertEqual(int(scan[atol]['steps']), n)
            self.assertAlmostEqual(float(scan[atol]['rel_over_rtol']) / (rel / 1e-6), 1.0, places=3)
        self.assertTrue(1e-9 < math.exp(-20.0))                     # 1e-9 は終わりの y（2e-9）より小さい
        self.assertTrue(float(scan[1e-9]['rel_over_rtol']) > 1e4)   # それでも rtol の 2.8 万倍
        self.assertTrue(float(scan[1e-12]['rel_over_rtol']) > 50)
        self.assertTrue(4 < float(scan[1e-15]['rel_over_rtol']) < 7)
        body = page('l1-6-step-control')
        # S207: 「終わりの y より小さければ rtol に近づく」は不十分（1e-12 は 89 倍）。ページは rtol × 終わりの y 以下と直した
        self.need('1e-9 は 0.0278、1e-12 は 89 倍、1e-15 は 5.4 倍', body)
        self.gone('`atol` を `y` の大きさより小さくすると誤差は `rtol` の程度に戻り', body)

    def test_rtol_only_does_not_ask_for_unboundedly_small_steps_for_a_decaying_exponential(self):
        n0 = ct.decay(0.0)[0]
        n15 = ct.decay(1e-15)[0]
        self.assertEqual((n0, n15), (87, 87))
        body = page('l1-6-step-control')
        self.need('`atol` を 0 にしても 87 歩です', body)
        self.gone('いくらでも細かい刻みを要求してしまいます', body)
        self.gone('小さくなり続け', body)

    def test_decaying_solution_accumulates_relative_error_like_the_growing_one(self):
        recs = {float(r['run_s']): r for r in rows('decay_growth.csv')}
        for run in (5.0, 80.0):
            steps, y, exact, rel = ct.decay(0.0, 1e-6, run)
            self.assertAlmostEqual(float(recs[run]['decay_rel_over_rtol']) / (rel / 1e-6), 1.0, places=3)
        r5, r80 = float(recs[5.0]['decay_rel_over_rtol']), float(recs[80.0]['decay_rel_over_rtol'])
        self.assertTrue(14 < r80 / r5 < 18)                  # 走る長さ 16 倍に比例
        self.assertTrue(r80 > float(recs[80.0]['growth_rel_over_rtol']))   # 増加解より小さくなるどころか、大きい
        body = page('l1-6-step-control')
        self.need('80 s で `rtol` の 21.6 倍でした', body)
        self.gone('前の誤差も一緒に減るので積み上がりにくくなります', body)


class AlgebraicLoopAndJump(T):
    def test_the_cubic_has_a_closed_form_root(self):
        for x in (0.0, 0.3, -2.0, 5.0):
            c = 1.0 - x
            s = math.sqrt(c * c / 4 + 1 / 27)
            z = math.copysign(abs(c / 2 + s) ** (1 / 3), c / 2 + s) + math.copysign(abs(c / 2 - s) ** (1 / 3), c / 2 - s)
            self.assertAlmostEqual(z ** 3 + z, c, places=12)
            self.assertAlmostEqual(z, ev.algebraic_z(x)[0], places=10)
        self.gone('について解けない形では', page('l1-7-dae-events'))
        self.need('`z` を簡単な式で書けない形では', page('l1-7-dae-events'))
        self.need('簡単に解けない形で代数方程式が混ざると', page('l1-8-choosing'))

    def test_the_step_across_the_jump_is_accepted_and_holds_the_largest_error(self):
        attempts, _ = ad.integrate(ev.heater_jump, 0.0, ev.T_END, 1e-3, 1e-6, 0.1)
        ln2 = math.log(2)
        crossing = [a for a in attempts if a['t'] < ln2 < a['t'] + a['h'] and a['accepted']]
        self.assertEqual(len(crossing), 1)
        c = crossing[0]
        self.assertAlmostEqual(c['t'], 0.683, places=3)
        self.assertAlmostEqual(c['h'], 0.327, places=3)
        self.assertTrue(0.6 < c['norm'] < 0.7)
        points = [(a['t'] + a['h'], abs(a['y5'] - ev.heater_exact(a['t'] + a['h']))) for a in attempts if a['accepted']]
        worst = max(points, key=lambda p: p[1])
        self.assertAlmostEqual(worst[0], c['t'] + c['h'], places=9)
        self.assertAlmostEqual(worst[1], 0.0143, places=4)
        body = page('l1-7-dae-events')
        self.need('刻み 0.327 s', body)
        self.gone('気づかなかったと考えられます', body)


class Gbode(T):
    def test_only_the_default_esdirk4_is_below_dassl_everywhere(self):
        data = {}
        with (ROOT / 'data/open-causes-2026-12b/gbode_other_models.csv').open(encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f):
                if r['solver'] in ('dassl', 'gbode') and r['tolerance'] in ('1e-06', '1e-08'):
                    data.setdefault((r['model'], r['tolerance']), {})[r['gbm'] or 'dassl'] = r
        self.assertEqual(len(data), 10)
        ratios = []
        for key, v in data.items():
            d = float(v['dassl']['max_diff_from_reference'])
            self.assertTrue(float(v['esdirk4']['max_diff_from_reference']) < d, key)
            ratios.append(int(v['esdirk4']['f_calls']) / int(v['dassl']['f_calls']))
        self.assertEqual((round(min(ratios), 1), round(max(ratios), 1)), (2.2, 4.3))
        worse = [k for k, v in data.items() for gbm in ('radauIIA2', 'dopri45')
                 if float(v[gbm]['max_diff_from_reference']) > float(v['dassl']['max_diff_from_reference'])]
        self.assertTrue(len(worse) >= 3)
        self.need('`gbode`（既定の `esdirk4`）の最大差は', page('l1-8-choosing'))


class Initialization(T):
    def test_over_specified_but_consistent_runs_and_contradicting_fails(self):
        by = {r['model']: r for r in rows('omc_over.csv')}
        self.assertTrue(by['Over']['omc'].startswith('v1.28.0-dev.beta.2'))
        self.assertEqual((by['Over']['initialized'], by['Over']['inconsistent_message']), ('no', 'yes'))
        for m in ('OverConsistent', 'OverTwice'):
            self.assertEqual((by[m]['over_specified_warning'], by[m]['initialized'], by[m]['y_at_0']), ('yes', 'yes', '0.5'))
        # 03 章の監査の記録（S197）も同じふるまい
        log = (ROOT / 'data/chapter-bodies-2026-12-a/principles.txt').read_text(encoding='utf-8')
        self.need('The initial conditions are over specified', log)

    def test_page_does_not_say_more_conditions_always_fail(self):
        body = page('l1-9-initialization')
        self.need('多くても食い違わなければ実行されます', body)
        self.gone('多すぎると矛盾して初期化が失敗します（`Over`）', body)
        self.need('`OverConsistent`', body)
        self.need('1.28.0-dev.beta.2', body)
        ex = (DEEP / 'exercises/l1.md').read_text(encoding='utf-8').split('### 答 L1-9-1')[1].split('### 答 L1-9-2')[0]
        self.gone('多すぎて矛盾し', ex)
        self.need('食い違わなければ警告のうえで実行できる', ex)

    def test_inconsistent_z0_costs_first_order_while_the_consistent_step_costs_second_order(self):
        def err(h, z0):                                   # 陽的 Euler の 1 歩（L1-9 の例: x(0) = 1、厳密 x = 0.5 + 0.5 exp(-2t)）
            return abs(1 + h * (-1 + z0) - (0.5 + 0.5 * math.exp(-2 * h)))
        self.assertAlmostEqual(err(0.1, 0.5), 0.0406, places=4)
        self.assertAlmostEqual(err(0.01, 1.0), 0.0099, places=4)
        slope_bad = math.log10(err(0.1, 0.5) / err(0.01, 0.5))
        slope_ok = math.log10(err(0.1, 0.0) / err(0.01, 0.0))
        self.assertTrue(0.9 < slope_bad < 1.1)
        self.assertTrue(1.9 < slope_ok < 2.1)
        body = page('l1-9-initialization')
        self.need('刻みには 1 次でしか縮みません（整合な場合の誤差は 2 次で縮みます）', body)
        self.gone('刻みを縮めても `z0` のずれに比例して残ります', body)


class Clocks(T):
    def test_fewer_attempts_at_ts_1_are_not_caused_by_divergence(self):
        by = {(float(r['kp']), r['Ts_s']): r for r in rows('clock_steps.csv')}
        cont = int(by[(4.0, 'continuous')]['attempts'])
        self.assertEqual((cont, int(by[(4.0, '1')]['attempts'])), (ck.adaptive_run(None)['steps'], ck.adaptive_run(1.0)['steps']))
        self.assertTrue(ck.radius(0.5) < 1.0 < ck.radius(1.0))
        self.assertTrue(int(by[(4.0, '0.5')]['attempts']) < cont)          # 安定な Ts = 0.5 s でも少ない
        self.assertEqual(int(by[(4.0, '0.5')]['attempts']), ck.adaptive_run(0.5)['steps'])
        blocks = [int(v) for v in by[(4.0, '1')]['attempts_per_5s'].split()]
        self.assertTrue(max(blocks) <= 1.15 * min(blocks))                 # 応答が 34 倍に育っても 5 s ごとの試行は変わらない
        self.assertTrue(30 < ck.radius(1.0) ** 20 < 40)
        self.assertTrue(int(by[(1.0, '1')]['attempts']) > int(by[(1.0, 'continuous')]['attempts']))   # 連続の固有値が小さいと逆転

    def test_held_loop_has_eigenvalues_0_and_minus_1_while_the_continuous_loop_has_modulus_2(self):
        kp = 4.0
        # 連続: s^2 + s + kp = 0。保持: x1' = x2, x2' = -x2 + u（u 一定）で s(s + 1) = 0
        self.assertAlmostEqual(abs(complex(-0.5, math.sqrt(kp - 0.25))), math.sqrt(kp), places=12)
        self.assertEqual(math.sqrt(kp), 2.0)
        self.assertEqual(math.sqrt(1.0), 1.0)

    def test_the_step_count_does_not_depend_on_the_scale_of_the_response(self):
        original = ck.R
        try:
            ck.R = 1e6
            big = ck.adaptive_run(1.0)['steps']
        finally:
            ck.R = original
        self.assertEqual(big, ck.adaptive_run(1.0)['steps'])

    def test_page_exercise_and_notebook_give_the_eigenvalue_reason(self):
        body = page('l1-10-clocks')
        self.need('ティックの間は入力が一定で、系の固有値は 0 と -1', body)
        self.need('応答が 34 倍に育っても変わりません', body)
        self.gone('相対許容誤差 `rtol` の分だけ刻みが広がるためです', body)
        self.need('連続時間の方程式をクロックの領域で解くとき、仕様がティックを', body)
        ex_l1 = (DEEP / 'exercises/l1.md').read_text(encoding='utf-8')
        self.gone('応答が発散して `|y|` が大きくなり', ex_l1)
        self.need('固有値', ex_l1.split('### 答 L1-10-2')[1].split('### 答 L1-10-3')[0])
        nb = (ROOT / 'src/marimo/dd_solver_clock.py').read_text(encoding='utf-8')
        self.gone('`rtol` の分だけ刻みが広が', nb)


class BeyondOde(T):
    @staticmethod
    def slopes(additive, seed, paths=150, fine=512, levels=(4, 8, 16, 32)):
        rng = random.Random(seed)
        T_, mu, sig, dt = 1.0, -1.0, 0.5, 1.0 / fine
        err = {n: 0.0 for n in levels}
        for _ in range(paths):
            dw = [math.sqrt(dt) * z for z in bo.normals(rng, fine)]
            if additive:
                exact = math.exp(mu * T_) + sig * sum(math.exp(mu * (T_ - (j + 0.5) * dt)) * dw[j] for j in range(fine))
            else:
                exact = math.exp((mu - sig ** 2 / 2) * T_ + sig * sum(dw))
            for n in levels:
                k, h, x = fine // n, T_ / n, 1.0
                for i in range(n):
                    s = sum(dw[i * k:(i + 1) * k])
                    x += mu * x * h + (sig * s if additive else sig * x * s)
                err[n] += abs(exact - x)
        return [math.log2(err[a] / err[b]) for a, b in zip(levels, levels[1:])]

    def test_additive_noise_gives_strong_order_one(self):
        add = [self.slopes(True, 7000 + s) for s in range(3)]
        mul = [self.slopes(False, 7000 + s) for s in range(3)]
        add_mean = [sum(v[i] for v in add) / 3 for i in range(3)]
        mul_mean = [sum(v[i] for v in mul) / 3 for i in range(3)]
        for a in add_mean:
            self.assertTrue(0.85 < a < 1.25, add_mean)
        self.assertTrue(mul_mean[-1] < 0.85, mul_mean)
        self.assertTrue(add_mean[-1] - mul_mean[-1] > 0.2)

    def test_recorded_slopes_agree(self):
        rec = rows('em_additive.csv')
        add = [float(r['slope_mean']) for r in rec if r['noise'] == 'additive']
        mul = [float(r['slope_mean']) for r in rec if r['noise'] == 'multiplicative']
        self.assertTrue(all(0.95 < a < 1.15 for a in add))
        self.assertTrue(mul[-1] < 0.7 and mul[-1] > 0.45)
        self.assertTrue(all(int(r['seeds']) == 10 for r in rec))

    def test_page_names_the_noise_type(self):
        body = page('l1-11-beyond-ode')
        self.need('加法雑音', body)
        self.need('乗法雑音', body)
        self.gone('どれも、ODE の積分器の上に作られているので', body)
        self.gone('Euler–Maruyama の強収束は 0.5 次です。', body)
        self.need('強収束は、雑音が状態に比例する例では 0.5 次です', body)
        glossary = (ROOT / 'book/glossary.md').read_text(encoding='utf-8')
        entry = glossary.split('**Euler–Maruyama 法・強収束・弱収束**')[1].split('\n')[0]
        self.need('雑音が状態に比例するとき', entry)
        self.need('雑音が一定なら 1 次', entry)

    def test_delayed_solution_oscillates_and_grows_while_the_undelayed_one_decays(self):
        from fractions import Fraction as F
        pieces = bo.dde_pieces(2.0, 12)
        v = {t: bo.dde_exact(F(t), pieces) for t in range(1, 13)}
        self.assertAlmostEqual(v[11], 7.492, places=3)
        odd = [v[t] for t in (5, 7, 9, 11)]
        self.assertTrue(all(abs(b) > abs(a) for a, b in zip(odd, odd[1:])))
        self.assertTrue(all(a * b < 0 for a, b in zip(odd, odd[1:])))
        self.assertAlmostEqual(math.exp(-12), 6.14e-6, places=8)
        body = page('l1-11-beyond-ode')
        self.need('遅延ありの解は符号を変えながら大きくなります', body)

    def test_delay_max_does_not_set_the_step_limit(self):
        body = page('l1-11-beyond-ode')
        # S207: 仕様の原文を読んでいない主張だったので、【未確認】に弱めた（本文 77 行の [782] の記述は残る）
        self.need('刻みの上限と `delayMax` の関係は【未確認】', body)
        self.gone('履歴の保存量と刻みの上限に効きます', body)

    def test_backward_euler_error_is_set_by_the_ten_time_steps(self):
        for r in rows('be_time_steps.csv'):
            e10, _ = bo.backward_euler_heat(int(r['m']), 10, bo.T_HEAT)
            e100, _ = bo.backward_euler_heat(int(r['m']), 100, bo.T_HEAT)
            self.assertAlmostEqual(float(r['ratio']), e10 / e100, places=3)
            self.assertTrue(e10 / e100 > 4)


class Budget(T):
    def test_no_page_grows_past_its_limit(self):
        for name, before in BEFORE.items():
            n = prose_chars(page(name))
            self.assertTrue(n <= 4000, f'{name}: {n}')
            if before >= 3990:
                self.assertTrue(n <= before, f'{name}: {n} > {before}')


if __name__ == '__main__':
    unittest.main()
