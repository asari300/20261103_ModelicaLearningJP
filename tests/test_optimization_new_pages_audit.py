"""最適化の掘り下げ資料の新しい 13 ページ + 書き直し 1 ページ（S157・S160・S163）の監査 S165 の試験。標準ライブラリだけ、通信しない。

監査で「読んで論証しただけ」だった指摘を、小さな再計算で再現して固定する（S149 の試験と同じ作り）。
- L1-15: 切り替えの時刻を厳密に解くシミュレータの差分と、omc の差分、IDA の感度（切り替えのたびに 0 に戻す）との照合
- そのほか、ページの文が言う数字を src/Python/optimization/ の関数か CSV から読み直す
"""
import csv
import math
import random
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPT = ROOT / 'book/deep-dive/optimization'
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
sys.path.insert(0, str(ROOT / 'tests'))


def read(rel):
    with (ROOT / 'data' / rel).open(newline='') as f:
        return list(csv.DictReader(f))


def page(name):
    return (OPT / name).read_text(encoding='utf-8')


def thermostat(C=1e6, G=100.0, Tout=5.0, Qmax=3000.0, Tlow=20.0, Thigh=21.0, T0=20.5):
    """L1-15 の omc のサーモスタット。切り替えの時刻を厳密に解く。"""
    lam = G / C

    def segments(t_end):
        t, T, on, out = 0.0, T0, True, []
        while True:
            Tinf = Tout + (Qmax / G if on else 0.0)
            target = Thigh if on else Tlow
            dt = -math.log((target - Tinf) / (T - Tinf)) / lam
            if t + dt >= t_end:
                out.append((t, t_end, T, Tinf))
                return out
            out.append((t, t + dt, T, Tinf))
            t, T, on = t + dt, target, not on

    def temperature(t_end):
        t0, t1, T, Tinf = segments(t_end)[-1]
        return Tinf + (T - Tinf) * math.exp(-lam * (t1 - t0))

    return segments, temperature


def central(name, val, t, h):
    def T(v):
        kw = {'C': 1e6, 'G': 100.0, 'Qmax': 3000.0, 'Tlow': 20.0, 'Thigh': 21.0}
        kw[name] = v
        return thermostat(**kw)[1](t)
    return (T(val * (1 + h)) - T(val * (1 - h))) / (2 * val * h)


def sens_g(t_end, reset, dt=1.0):
    """C ds/dt = (Tout - T) - G s を、切り替えの時刻を固定して RK4 で積分する。reset なら切り替えのたびに s を 0 にする。"""
    C, G, Tout = 1e6, 100.0, 5.0
    segments, _ = thermostat()
    s = 0.0
    for t0, t1, T, Tinf in segments(t_end):
        if reset:
            s = 0.0
        lam = G / C

        def f(t, s):
            Tt = Tinf + (T - Tinf) * math.exp(-lam * (t - t0))
            return ((Tout - Tt) - G * s) / C
        n = max(1, int(math.ceil((t1 - t0) / dt)))
        h = (t1 - t0) / n
        t = t0
        for _ in range(n):
            k1 = f(t, s)
            k2 = f(t + h / 2, s + h / 2 * k1)
            k3 = f(t + h / 2, s + h / 2 * k2)
            k4 = f(t + h, s + h * k3)
            s += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            t += h
    return s


class L115EventSensitivity(unittest.TestCase):
    rows = {(r['parameter'], float(r['time_s'])): r for r in read('optimization-extra-b/omc_event_sens.csv')}

    def test_exact_simulator_matches_the_omc_finite_difference_of_g(self):
        # 差分は経路の傾き。omc の差分（h = 1e-4）と 6 桁近く合う
        for t, want in ((3024.0, 0.0091507), (21600.0, -0.0247724)):
            got = central('G', 100.0, t, 1e-6)
            self.assertAlmostEqual(got, want, delta=abs(want) * 1e-4, msg=t)
            self.assertAlmostEqual(float(self.rows[('G', t)]['fd_h1e-4']), want, delta=abs(want) * 1e-4)

    def test_ida_sensitivity_is_the_one_reset_to_zero_at_every_switch(self):
        for t in (3024.0, 21600.0):
            ida = float(self.rows[('G', t)]['ida'])
            self.assertAlmostEqual(sens_g(t, True), ida, delta=abs(ida) * 0.01, msg=t)
        # 戻さなければ別の値（ページの -0.0405 と -0.137）
        self.assertAlmostEqual(sens_g(3024.0, False), -0.0405, places=3)
        self.assertAlmostEqual(sens_g(21600.0, False), -0.137, places=3)
        # どちらも、経路の傾きとは符号か大きさが違う
        self.assertGreater(central('G', 100.0, 3024.0, 1e-6), 0)
        self.assertLess(sens_g(3024.0, True), 0)

    def test_tlow_difference_converges_as_h_shrinks(self):
        # 「h を縮めると増える」ではなく、h = 1e-4 以下で収束する
        for t, want in ((3024.0, -4.2656), (21600.0, 30.2149)):
            a, b = central('Tlow', 20.0, t, 1e-5), central('Tlow', 20.0, t, 1e-6)
            self.assertAlmostEqual(a, want, delta=abs(want) * 1e-3)
            self.assertAlmostEqual(b, want, delta=abs(want) * 1e-3)
        self.assertAlmostEqual(central('Tlow', 20.0, 21600.0, 1e-4), 30.215, delta=0.01)
        # 3024 s は h = 1e-4 でもまだ収束していない
        self.assertAlmostEqual(float(self.rows[('Tlow', 3024.0)]['fd_h1e-4']), -2.11, places=2)
        self.assertGreater(abs(central('Tlow', 20.0, 3024.0, 1e-6)), 1.9 * abs(float(self.rows[('Tlow', 3024.0)]['fd_h1e-4'])))

    def test_page_does_not_say_the_difference_grows_without_bound(self):
        text = page('l1-15-noise-events.md')
        self.assertNotIn('1/h', text)
        self.assertNotIn('7.3 から 30.2 へ増えます', text)
        self.assertIn('0 に戻', text)


class L213StateEstimation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import estimate as E
        cls.E = E
        cls.data = [E.truth(E.SEED0 + k) for k in range(30)]

    def test_arrival_cost_equals_the_kalman_filter_only_with_the_same_noise(self):
        E = self.E
        ys = self.data[0][0]
        kf = E.kalman(ys)
        same = E.mhe(ys, 24, 6, kf, True)
        self.assertAlmostEqual(same[1], kf[0][24][0][1], delta=1e-6)
        # 窓の中の sd_d だけ 75 にすると、窓 6 点の 24 点目の 30 通りの最大で 254 W ずれる（ページの文。S184 で 252 W から条件つきの 254 W に直した）
        worst = 0.0
        for ys, _, _ in self.data:
            kf = E.kalman(ys, 15.0)
            worst = max(worst, abs(E.mhe(ys, 24, 6, kf, True, 75.0)[1] - kf[0][24][0][1]))
        self.assertGreater(worst, 100.0)
        self.assertIn('窓 6 点の 24 点目が 254 W', page('l2-13-state-estimation.md'))

    def test_the_short_window_advantage_is_a_tuning_artefact(self):
        import statistics
        E = self.E

        def med(sd, n):
            v = []
            for ys, _, ds in self.data:
                kf = E.kalman(ys, sd)
                for k in (24, 36):
                    v.append(abs((kf[0][k][0][1] if n is None else E.mhe(ys, k, n, kf, False, sd)[1]) - ds[k]))
            return statistics.median(v)
        self.assertAlmostEqual(med(15.0, None), 82, delta=1)
        self.assertAlmostEqual(med(75.0, None), 45.5, delta=0.1)
        for n, want in ((3, 60.8), (6, 48.0), (12, 45.8), (36, 45.5)):
            self.assertAlmostEqual(med(75.0, n), want, delta=0.1, msg=n)
        # 6 点の窓は、sd_d = 75 の KF より良くない（15 では 25 W で良く見えた）
        self.assertGreater(med(75.0, 6), med(75.0, None))

    def test_reported_sd_of_ln_g_is_the_cramer_rao_bound_without_process_noise(self):
        import statistics
        E = self.E
        ident = E.ident
        sets = []
        for s in range(30):
            rng = E.random.Random(E.SEED0 + s)
            sets.append([ident.response(t) + ident.noise(rng) for t in ident.sample_times()])
        old = E.SIGMA_T
        try:
            E.SIGMA_T = 0.02
            rep = statistics.median(E.ekf_g(ys, 60.0)[1] for ys in sets)
            self.assertAlmostEqual(rep, 0.0073, delta=0.0002)
            E.SIGMA_T = 1e-6
            rep0 = statistics.median(E.ekf_g(ys, 60.0)[1] for ys in sets)
            act0 = statistics.stdev(math.log(E.ekf_g(ys, 60.0)[0]) for ys in sets)
        finally:
            E.SIGMA_T = old
        h = 1e-6
        jac = [(ident.response(t, ident.C, ident.G * math.exp(h)) - ident.response(t, ident.C, ident.G * math.exp(-h))) / (2 * h) for t in ident.sample_times()]
        crlb = E.SIGMA_V / math.sqrt(sum(a * a for a in jac))
        self.assertAlmostEqual(rep0, crlb, delta=crlb * 0.02)
        self.assertAlmostEqual(crlb, 0.0035, delta=0.00005)
        self.assertAlmostEqual(act0, 0.0043, delta=0.0002)


class L114MultiFidelityRl(unittest.TestCase):
    def test_q_learning_reaches_the_dp_cost_but_not_the_dp_policy(self):
        import multifid as M
        p = M.table(3.0)
        dp = M.dynamic_programming(p)

        def act(q, h, b):
            return min(range(4), key=lambda i: q[h][b][i])
        t, path = 19.0, []
        for h in range(24):
            b = M.bin_of(t)
            path.append((h, b))
            t, _ = M.step_model(h, t, M.ACTIONS[act(dp, h, b)], 3.0)
        j_dp = M.run_policy(dp, 3.0)
        for seed in (160000, 160001, 160002):
            q = M.q_learning(p, 10000, seed, {10000})[10000]
            same = sum(act(q, h, b) == act(dp, h, b) for h in range(24) for b in range(41))
            self.assertAlmostEqual(M.run_policy(q, 3.0), j_dp, places=2)
            self.assertTrue(all(act(q, h, b) == act(dp, h, b) for h, b in path))
            self.assertTrue(760 <= same <= 790, same)
            self.assertLess(same, 984 * 0.85)
        self.assertIn('768〜780', page('l1-14-multifidelity-rl.md'))

    def test_the_best_single_weight_mpc_on_the_one_hour_plant_is_still_above_dp(self):
        import multifid as M
        best = min((M.run_mpc(3.0, 10 ** (x / 20)), x / 20) for x in range(-120, 20))
        self.assertAlmostEqual(best[0], 1173, delta=1)
        self.assertAlmostEqual(best[1], -1.1, places=6)
        self.assertAlmostEqual(M.run_mpc(3.0), 1215, delta=1)
        self.assertGreater(best[0], M.run_policy(M.dynamic_programming(M.table(3.0)), 3.0) + 50)

    def test_the_two_level_search_stays_expensive_with_a_small_second_simplex(self):
        import statistics
        import multifid as M
        import mpcday
        import estimate
        old = M.COARSE
        M.COARSE = 0.5
        try:
            rng = random.Random(estimate.SEED0)
            lo, hi = mpcday.LOG_W
            starts = [(lo + (hi - lo) * rng.random(), lo + (hi - lo) * rng.random()) for _ in range(10)]
            base = [M.two_level_search(s) for s in starts]
            saving = [r['fine_only'] - r['fine_after_coarse'] for r in base]
            self.assertEqual((min(saving), max(saving), statistics.median(saving)), (-9, 86, 9.5))
            fine_steps = M.steps(M.FINE)
            for step2, lo_n, hi_n in ((0.05, 136, 136), (0.2, 121, 122)):
                nf2 = statistics.median(M.nm(lambda a, b: M.cost(a, b, M.FINE), list(M.nm(lambda a, b: M.cost(a, b, 0.5), s)[0]), (step2, step2))[2] for s in starts)
                self.assertTrue(lo_n <= nf2 <= hi_n, (step2, nf2))
                self.assertGreater(150.5 * M.steps(0.5) + nf2 * fine_steps, 13104)
        finally:
            M.COARSE = old


class L113Validate(unittest.TestCase):
    @staticmethod
    def jb(e):
        n = len(e)
        m = sum(e) / n
        v = sum((x - m) ** 2 for x in e) / n
        sk = sum((x - m) ** 3 for x in e) / n / v ** 1.5
        ku = sum((x - m) ** 4 for x in e) / n / v ** 2 - 3.0
        return n / 6 * (sk ** 2 + ku ** 2 / 4)

    def test_normality_test_does_not_reject_37_points_of_uniform_noise_but_rejects_200(self):
        import validate as V
        rejected = 0
        for k in range(300):
            ts, y = V.measure(0.0, 157000 + k)
            g, c, _ = V.fit(ts, y)
            rejected += self.jb(V.residuals(ts, y, g, c)) > 5.991
        self.assertEqual(rejected, 0)
        for n, lo, hi in ((37, 0.0, 0.01), (100, 0.45, 0.7), (200, 0.99, 1.0)):
            r = 0
            for k in range(300):
                rng = random.Random(k)
                r += self.jb([0.4 * (rng.random() - 0.5) for _ in range(n)]) > 5.991
            self.assertTrue(lo <= r / 300 <= hi, (n, r / 300))
        text = page('l1-13-validate-fit.md')
        self.assertNotIn('雑音が一様でも棄却される', text)


class L112StopRules(unittest.TestCase):
    def test_function_change_rule_error_scales_with_the_square_root_of_the_tolerance(self):
        rows = read('optimization-extra-a/stop_rules.csv')
        ratios = [float(r['tolerance']) / float(r['fchange_error']) ** 2 for r in rows]
        self.assertTrue(all(85 <= x <= 165 for x in ratios), ratios)
        # 「許容を誤差より 2 桁小さく」では、誤差 1e-6 を得るのに許容 1e-8 では足りない（e^2 の 100 倍 = 1e-10 が要る）
        self.assertGreater(1e-8 / (1e-6) ** 2, 1e3)
        text = page('l1-12-stop-scale-start.md')
        self.assertNotIn('2 桁ほど小さくしておく必要', text)
        self.assertIn('90〜160 倍', text)


class L29Constraints(unittest.TestCase):
    def test_penalty_violation_formula_fails_at_the_smallest_scale(self):
        rows = {float(r['scale']): float(r['violation_original_units']) for r in read('optimization-extra-a/cons_scale.csv')}
        k = rows[1000.0] * 1000.0 ** 2          # = lambda / mu
        for s in (1.0, 10.0, 1000.0):
            self.assertAlmostEqual(rows[s] * s * s, k, delta=k * 0.02)
        self.assertAlmostEqual(k / 0.1 ** 2, 1.45, places=2)
        self.assertLess(rows[0.1], 0.6 * k / 0.1 ** 2)
        self.assertIn('式の 1.45 に対し実測は 0.78', page('l2-9-constraints.md'))


class L210ExperimentDesign(unittest.TestCase):
    def test_best_period_and_pulse_length_do_not_move_with_the_nominal_c_and_g(self):
        import oed
        ident = oed.ident
        hours = [h / 2 for h in range(1, 13)]
        for sc in (0.25, 0.5, 1, 2, 4):
            self.assertEqual(oed.period_scan(c=ident.C * sc)[1], 21600, sc)
            self.assertEqual(oed.period_scan(g=ident.G * sc)[1], 21600, sc)
            for kw in ({'c': ident.C * sc}, {'g': ident.G * sc}):
                best = max(hours, key=lambda h: oed.criteria(oed.pulse(oed.QMAX, h), **kw)['det_f'])
                self.assertEqual(best, 4.5, (sc, kw))
        # 21600 s は 6 時間の窓の長さで、探した周期の最後（端）
        self.assertEqual(oed.PERIODS[-1], 21600)
        text = page('l2-10-experiment-design.md')
        self.assertNotIn('公称値が外れていると、最適な計画も外れます', text)
        self.assertIn('4.5 時間', text)


class L211UncertainOpt(unittest.TestCase):
    def test_the_share_within_the_limit_varies_with_the_design_sample(self):
        import statistics
        import robust as R
        test = R.scenarios(2000, R.SEED + 1)
        share = {r: [] for r in ('mean', 'worst', 'chance')}
        for k in range(30):
            s = R.scenarios(20, R.SEED + 7000 + k)
            for rule in share:
                share[rule].append(R.evaluate(R.choose(s, rule), test)['within'])
        med = {r: statistics.median(v) for r, v in share.items()}
        self.assertAlmostEqual(med['mean'], 0.693, places=3)
        self.assertEqual((round(min(share['mean']) * 100), round(max(share['mean']) * 100)), (63, 79))
        self.assertAlmostEqual(med['worst'], 0.950, places=3)
        self.assertAlmostEqual(med['chance'], 0.869, places=3)
        self.assertEqual(sum(w >= 0.90 for w in share['chance']), 14)
        self.assertIn('30 組中 14 組', page('l2-11-uncertain-opt.md'))


class L39Parallel(unittest.TestCase):
    @staticmethod
    def sign_p(w, n):
        k = max(w, n - w)
        return min(1.0, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n)

    def test_top4_batch_is_not_significantly_worse_than_the_believer_batch(self):
        import gpbo
        import parallel as P
        for prob in ('rastrigin', 'room'):
            best = {}
            for bel in (True, False):
                best[bel] = []
                for k in range(16):
                    rng = random.Random(157000 + k)
                    cands = gpbo.grid_candidates(2) if prob == 'room' else gpbo.random_candidates(2, 900, rng)
                    raw, _ = P.bayes_opt_batch(P.PROBLEMS[prob], 36, rng, cands, 4, believer=bel)
                    best[bel].append(min(raw))
            worse = sum(a > b + 1e-9 for a, b in zip(best[False], best[True]))
            better = sum(a < b - 1e-9 for a, b in zip(best[False], best[True]))
            p = self.sign_p(worse, worse + better)
            self.assertGreater(p, 0.05, (prob, worse, better, p))
            self.assertAlmostEqual(p, 0.146, places=3)
        self.assertNotIn('どちらの問題でも悪くなりました', page('l3-9-parallel.md'))


class L315LibsRun(unittest.TestCase):
    def test_de_budget_200_difference_is_2_2_combined_standard_errors_and_not_consistent(self):
        rows = {r['solver']: r for r in read('optimization-libs-run/global_2d.csv')}
        key = 'differential_evolution rand1bin F 0.5 CR 0.9 pop 20, budget %d'
        diffs = {}
        for b in (200, 500, 1000):
            r = rows[key % b]
            n = int(r['trials'])
            p, q = float(r['success_percent']) / 100, float(r['own_success_percent']) / 100
            se = math.hypot(math.sqrt(p * (1 - p) / n), math.sqrt(q * (1 - q) / n))
            diffs[b] = ((p - q) * 100, (p - q) / se)
        self.assertAlmostEqual(diffs[200][1], 2.16, places=2)
        self.assertAlmostEqual(math.hypot(2.3, 1.6), 2.8, places=1)
        self.assertEqual((round(diffs[500][0], 1), round(diffs[1000][0], 1)), (5.5, -2.5))
        self.assertLess(diffs[1000][0], 0)

    def test_the_default_de_is_not_better_in_2d_but_better_in_5d(self):
        r2 = {r['solver']: r for r in read('optimization-libs-run/global_2d.csv')}
        r5 = {r['solver']: r for r in read('optimization-libs-run/global_5d.csv')}
        d2, f2 = r2['differential_evolution defaults'], r2['differential_evolution rand1bin F 0.5 CR 0.9 pop 20, budget 1000']
        self.assertGreater(float(d2['median_evaluations']) / float(f2['median_evaluations']), 1.9)
        self.assertLess(float(d2['success_percent']), float(f2['success_percent']))
        self.assertLess(float(d2['success_percent']), float(f2['own_success_percent']))
        d5, f5 = r5['differential_evolution defaults'], r5['differential_evolution rand1bin F 0.5 CR 0.9 pop 20, budget 10000']
        self.assertGreater(float(d5['success_percent']), float(f5['success_percent']) + 40)
        self.assertAlmostEqual(float(d5['median_evaluations']) / float(f5['median_evaluations']), 1.7, places=1)
        for n in ('l3-15-libs-run.md', 'l3-6-py-libs.md'):
            self.assertNotIn('成功率が高い代わりに評価が', page(n))
            self.assertNotIn('評価が約 2 倍かかります [713]', page(n))

    def test_dual_annealing_zero_standard_error_is_not_certainty(self):
        row = [r for r in read('optimization-libs-run/global_other.csv') if r['solver'].startswith('dual_annealing')][0]
        self.assertEqual((row['trials'], row['success_percent'], row['se_percent']), ('40', '100.0', '0.0'))
        self.assertAlmostEqual(0.025 ** (1 / 40), 0.912, places=3)      # Clopper-Pearson（両側 95%）の下限


class Navigation(unittest.TestCase):
    def test_the_index_explains_the_missing_l3_12_to_l3_14(self):
        index = page('index.md')
        self.assertIn('L3-12〜L3-14 は欠番', index)
        self.assertIn('L1-1〜L1-15', index)
        self.assertIn('L2-1〜L2-13', index)
        self.assertNotIn('L3-1〜L3-8 |', index)

    def test_pages_do_not_say_a_run_library_was_not_run(self):
        # L3-15 が SciPy の dual_annealing・SALib の Sobol'・scikit-optimize を実行した
        self.assertIn("準乱数の Sobol' 列は、L3-15 が SALib で実行しました", page('l2-4-sobol.md'))
        self.assertIn('scikit-optimize だけ', page('index.md'))
        self.assertIn('SciPy の `dual_annealing` の実行は', page('index.md'))
        l37 = page('l3-7-commercial.md')
        self.assertNotIn('このセッションでも探し直していません', l37)
        self.assertIn('l3-10-commercial-more.md', l37)

    def test_new_terms_for_the_beginner_pages_are_in_the_glossary(self):
        glossary = (ROOT / 'book/glossary.md').read_text(encoding='utf-8')
        for term in ('順位相関', '動的計画法', '被覆', '尖度', 'クラメール・ラオの下限', '符号検定'):
            self.assertIn(term, glossary)
        self.assertIn('順位相関（', page('l1-14-multifidelity-rl.md'))
        self.assertIn('方策（各状態', page('l1-14-multifidelity-rl.md'))
        self.assertIn('尖度（裾の重さの目安）', page('l1-13-validate-fit.md'))

    def test_l1_15_source_857_is_the_ida_solver_and_it_is_in_the_ledger(self):
        import json
        ledger = {s['id']: s for s in json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))['sources']}
        self.assertIn('ida_solver.c', ledger[857]['url'])
        self.assertEqual(ledger[857]['read_level'], 'partial')
        self.assertIn('ida_solver.c', (ROOT / 'book/references.md').read_text(encoding='utf-8').split('\n[857] ')[1].split('\n')[0])
        self.assertIn('[857]', page('l1-15-noise-events.md'))


if __name__ == '__main__':
    unittest.main()
