"""25〜36 章の本文の独立の監査（S199、記号 c）が再現できた誤りの直し。標準ライブラリだけ、通信しない、omc・cargo を呼ばない。

どの項目も、先に再計算・コードの挙動・記録のファイルで事実を決め、章の文がそれに合うことを見る（直す前はここが落ちた）。

- 25-1: 25 章「部分が厳密な Jacobi 型は -0.13 より下がらない」。係数は H とともに単調に下がり、24000 s で -0.36（-1 には届かない）
- 25-2: 25 章「部分が陽 Euler なら d は 1 - lam H 倍、H < 2/lam」は Jacobi 型だけ。Gauss-Seidel 型の陽 Euler は 16000 s で -0.36
- 26-1: 26 章「ずれは 9.7e-6」は、最終の蓄熱と入熱の差ではなく、途中の累積のずれの最大（132.3 J）を入熱で割った値
- 28-1: 28 章「切替が多すぎる: …標本間隔が長い」は逆。標本間隔を長くすると切替は減る（同じ章の数値例 3）
- 28-2: 28 章「MPC の実効の半幅は dt*Qmax/(2C) = 0.015 K」は上限で、外気 5 °C の実測は 0.0075 K（同じ章の表の 0.008 K）
- 28-3: 28 章「MPC は 1 刻みごとに切り替える」は外気 5 °C（必要な出力がちょうど半分）の話。外気 0 °C では 65 %
- 29-1: 29 章の「本物のサーバ・クライアント」は、このリポジトリの自作の実装（実機ではない）
- 32-1: 32 章「平らになるのは上限の定常 293.15 K に近づくため」は、293.15 K の 0.098 K 手前で条件つき積分が止まる
- 33-1: 33 章「窓を選んでも 10 % 前後が限界」は雑音 ±0.2 K の条件つき。±0.1 K なら約 7 %
- 33-2: 33 章「最悪の和 ±0.1 より狭い」。最悪の和は 12 %（0.88〜1.12）。0.900〜1.099 は ±0.1 より狭くない
- 36-1: 36 章「R が 3 以上では MPC の逸脱が最小」。R = 2.5 でもう最小
- 36-2: 36 章「R を大きくすると電力量も逸脱も下がる」は 2〜6 K/kW の範囲。ヒステリシスの逸脱は R = 12 で R = 8 より大きい
- 字数: 12 章の字（doc/sessions/S047-book-plan/inventory.py と同じ数え方）は、直す前の値を超えない
"""
import csv
import importlib.util
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/figures', 'src/Python/controls', 'src/Python/examples'):
    sys.path.insert(0, str(ROOT / sub))
import extended  # noqa: E402
import fig_cosim_step as cosim  # noqa: E402
import fig_identification as ident  # noqa: E402
import hvac_capstone as hvac  # noqa: E402

CH = ROOT / 'book/chapters'


def text(path):
    return Path(path).read_text(encoding='utf-8')


def chapter(n):
    return text(next(CH.glob(f'{n:02d}-*.md')))


def line_with(t, needle):
    found = [l for l in t.splitlines() if needle in l]
    assert found, f'無い: {needle}'
    return found[0]


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:70]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:70]}')


class Cosim25(T):
    def test_25_1_exact_part_jacobi_factor_keeps_falling(self):
        f = [cosim.factors(h)['jacobi'] for h in range(500, 24001, 500)]
        self.assertTrue(all(b < a for a, b in zip(f, f[1:])), '単調に下がる')
        self.assertTrue(-0.13 < f[31] < -0.12 and f[-1] < -0.35 and f[-1] > -1.0)   # 16000 s と 24000 s
        t = chapter(25)
        self.assertIn('24000 s で -0.36', t)
        self.assertNotIn('-0.13 より下がらない', t)

    def test_25_2_euler_limit_is_for_jacobi(self):
        a1, a2 = cosim.G * 16000.0 / cosim.C1, cosim.G * 16000.0 / cosim.C2
        # Gauss-Seidel の陽 Euler: A を Euler で進め、新しい T1 で B を Euler で進める
        t1, t2 = 17.0, 5.0
        n1 = t1 + a1 * (t2 - t1)
        n2 = t2 + a2 * (n1 - t2)
        gs = (n1 - n2) / (t1 - t2)
        jac = cosim.euler_ratio(16000.0)
        self.assertAlmostEqual(jac, -1.0, places=9)
        self.assertAlmostEqual(gs, -0.36, places=2)            # Gauss-Seidel 型は 2/lam で限界に達しない
        t = chapter(25)
        self.assertIn('Jacobi 型で部分が陽 Euler なら、d は', t)
        self.assertIn('Jacobi 型で部分が陽 Euler なら H < 2/lam', t)
        self.assertIn('Jacobi 型の陽 Euler の部分は H = 20000 s', t)


class OpenFoam26(T):
    def test_26_1_drift_is_max_cumulative_over_hot_wall_energy(self):
        rows = list(csv.reader((ROOT / 'data/ci-run-numbers-2026-12/ci_log_lines.csv').open(encoding='utf-8')))
        row = next(r for r in rows if r[0] == 'coupling_drift_rel')
        self.assertIn('max cumulative drift 132.3 J (9.74e-06 of the hot-wall energy)', ','.join(row))
        t = chapter(26)
        self.assertIn('累積ずれは最大 9.7e-6', t)
        self.assertNotIn('1.35798e7 J、ずれは 9.7e-6', t)


class Controls28(T):
    @staticmethod
    def mpc_run(dt, tout, stop=86400.0):
        temp, rows = 17.0, []
        for k in range(int(round(stop / dt))):
            u = float(extended.mpc(temp, 20.0, 3000.0 / 1e6, 100.0 * (temp - tout) / 1e6, dt))
            rows.append((k * dt, temp, u))
            temp += dt * (100.0 * (tout - temp) + 3000.0 * u) / 1e6
        return rows

    @staticmethod
    def switches(rows):
        on = [u > 0 for _, _, u in rows]
        return sum(1 for i in range(1, len(on)) if on[i] != on[i - 1])

    def test_28_1_longer_sampling_means_fewer_switches(self):
        thermo = {int(r['sampling_s']): int(r['switches_24h']) for r in csv.DictReader((ROOT / 'data/controls-step/thermostat_dt.csv').open())}
        mpc = {int(r['step_s']): int(r['switches_24h']) for r in csv.DictReader((ROOT / 'data/controls-step/mpc_dt.csv').open())}
        self.assertTrue(thermo[1] > thermo[10] > thermo[60] and mpc[10] > mpc[60])
        t = chapter(28)
        err = line_with(t, '切替が多すぎる')
        self.assertIn('標本間隔が短い', err)
        self.assertNotIn('標本間隔が長い', err)

    def test_28_2_effective_half_width_is_an_upper_bound(self):
        bound = {10.0: 10.0 * 3000.0 / (2 * 1e6), 60.0: 60.0 * 3000.0 / (2 * 1e6)}
        half = {}
        for dt in (10.0, 60.0):
            for tout in (5.0, 0.0, 10.0, 15.0):
                late = [T for t, T, u in self.mpc_run(dt, tout) if t >= 43200.0]
                half[(dt, tout)] = (max(late) - min(late)) / 2
                self.assertLessEqual(half[(dt, tout)], bound[dt] + 1e-9)
        self.assertAlmostEqual(half[(10.0, 5.0)], 0.0075, places=4)    # 上限 0.015 K の半分
        self.assertAlmostEqual(half[(60.0, 5.0)], 0.045, places=3)
        t = chapter(28)
        self.assertIn('実測は半分の 0.0075 K（表の 0.008）', t)
        self.assertIn('実測は 0.045 K', t)
        g = text(ROOT / 'book/glossary.md')
        self.assertIn('上限', line_with(g, '**実効の半幅**'))

    def test_28_3_every_step_switching_is_for_half_duty(self):
        r5 = self.mpc_run(10.0, 5.0)
        r0 = self.mpc_run(10.0, 0.0)
        self.assertGreater(self.switches(r5) / len(r5), 0.97)
        self.assertLess(self.switches(r0) / len(r0), 0.70)
        t = chapter(28)
        self.assertIn('罰則が無いと、外気 5 °C ではほぼ毎刻み切り替える', t)    # S200: 「この外気温」の指す先が離れていたので 5 °C と書いた
        self.assertNotIn('罰則が無いと、1 刻みごとに切り替える', t)

    def test_28_dropped_duplicates_are_still_stated_elsewhere(self):
        t = chapter(28)
        self.assertNotIn('一室は 10 章の RoomControl と同じ式の Python 版', t)
        self.assertIn('制御対象は 10 章と同じ一室', t)                        # 残っている言い方
        self.assertIn('この章の制御則は Python で、室モデルの Modelica 版（RoomControl）', t)
        self.assertNotIn('P は 17.86 °C で水平になり、PI は 20.63 °C で山をつくって', t)
        self.assertIn('P は 17.86 °C で止まり、PI は 20.63 °C まで行き過ぎ', t)  # 図の説明に残っている


class Modbus29(T):
    def test_29_1_server_and_client_are_this_repository_s_own(self):
        src = text(ROOT / 'src/Python/controls/modbus_loopback.py')
        self.assertIn('class Handler(socketserver.BaseRequestHandler)', src)
        self.assertIn('def read_temperature(', src)
        t = chapter(29)
        self.assertNotIn('本物', t)
        self.assertIn('自作のクライアントと自作のサーバの処理', t)


class Integration32(T):
    def test_32_1_plateau_is_below_the_saturated_steady_state(self):
        rows = list(csv.DictReader((ROOT / 'data/thermal-native/thermal_closed_loop.csv').open()))
        t_end, power = float(rows[-1]['next_temperature_K']), float(rows[-1]['power_W'])
        self.assertAlmostEqual(293.15 - t_end, 0.098, places=3)
        e = 295.15 - t_end
        self.assertLess(power / 100.0, 1.0)
        self.assertGreater(power / 100.0 + 0.0005 * e * 10.0, 1.0)      # 次の刻みで足すと 100 W を超える: 積分が止まる
        t = chapter(32)
        self.assertIn('の 0.098 K 手前で条件つき積分が止まるためで', t)
        self.assertNotIn('293.15 K）に近づくためで', t)


class Validation33(T):
    def test_33_1_window_limit_depends_on_noise(self):
        tau = ident.C / ident.G

        def best(half):
            def total(w):
                s = w / tau
                bias = ((1 - math.exp(-s)) / s - 1) * 100
                noise = math.sqrt(2) * (half / math.sqrt(3)) / (ident.Q * w / ident.C) * 100
                return math.hypot(bias, noise)
            return min((total(w), w) for w in range(100, 9001, 50))
        b02, b01 = best(0.2), best(0.1)
        self.assertAlmostEqual(b02[0], 10.2, delta=0.1)
        self.assertAlmostEqual(b02[1], 1500, delta=100)
        self.assertLess(b01[0], 7.5)                                     # 雑音を半分にすると限界は約 7 %
        self.assertLess(b01[1], b02[1])                                  # 最小の窓も短くなる
        self.assertIn('この雑音では、損失を無視する方式は窓を選んでも 10 % 前後が限界', chapter(33))

    def test_33_2_worst_sum_is_twelve_percent(self):
        rows = {r['case']: r for r in csv.DictReader((ROOT / 'data/identification/gain_propagation.csv').open())}
        mc, corner, temp = rows['Monte Carlo 2.5 / 97.5 %'], rows['dT +-0.2 K, P +-2 %'], rows['dT +-0.2 K']
        self.assertAlmostEqual(float(corner['g_high']) - 1, 0.122, places=3)
        self.assertAlmostEqual(1 - float(corner['g_low']), 0.118, places=3)
        # 0.900〜1.099 は温度差だけの最悪（0.9〜1.1）より狭くなく、両方の最悪の和（0.882〜1.122）より狭い
        self.assertLessEqual(float(mc['g_high']) - float(mc['g_low']), float(temp['g_high']) - float(temp['g_low']))
        self.assertAlmostEqual(float(mc['g_low']), float(temp['g_low']), delta=0.002)
        self.assertGreater(float(mc['g_low']), float(corner['g_low']))
        line = line_with(chapter(33), '最悪の和 ±')
        self.assertIn('最悪の和 ±0.12 より狭いのは', line)
        t = chapter(33)
        self.assertNotIn('当てはめの曲線は真の応答にほぼ重なる', t)
        self.assertIn('青の真の応答はその下にほぼ隠れる', t)


class Hvac36(T):
    @staticmethod
    def totals(resistance):
        out = {}
        for c in ('pid', 'hysteresis', 'mpc'):
            rows = hvac.simulate(c, resistance)
            out[c] = (sum(r['electric_kwh'] for r in rows), sum(r['deviation_kh'] for r in rows))
        return out

    def test_36_1_mpc_has_the_smallest_deviation_from_r_2_5(self):
        sweep = list(csv.DictReader((ROOT / 'data/capstone-sweep/r_sweep.csv').open()))
        best = {}
        for r in sweep:
            k = float(r['resistance_k_per_kw'])
            if k not in best or float(r['deviation_kh']) < best[k][0]:
                best[k] = (float(r['deviation_kh']), r['controller'])
        self.assertEqual(best[2.0][1], 'hysteresis')
        self.assertTrue(all(best[k][1] == 'mpc' for k in (2.5, 3.0, 4.0, 5.0, 6.0)))
        t = chapter(36)
        self.assertIn('R が 2.5 以上では MPC の逸脱が最小になる', t)
        self.assertNotIn('R が 3 以上では MPC', t)

    def test_36_2_more_insulation_does_not_always_lower_the_deviation(self):
        d8, d12 = self.totals(8.0)['hysteresis'][1], self.totals(12.0)['hysteresis'][1]
        self.assertGreater(d12, d8)                                      # ヒステリシスの逸脱は R = 12 で増える
        # S200: 5 を足した。ヒステリシスの逸脱は R = 5 から 6 で増える（9.04 -> 9.13）。3 体の確認は 4 から 6 へ飛んでいて見落とした
        for a, b in ((2.0, 3.0), (3.0, 4.0), (4.0, 5.0), (5.0, 6.0)):
            ta, tb = self.totals(a), self.totals(b)
            for c in ta:
                self.assertLess(tb[c][0], ta[c][0], (a, b, c))
                if (c, a) != ('hysteresis', 5.0):
                    self.assertLess(tb[c][1], ta[c][1], (a, b, c))
        self.assertGreater(self.totals(6.0)['hysteresis'][1], self.totals(5.0)['hysteresis'][1])
        t = chapter(36)
        self.assertIn('R を 2〜6 K/kW で大きくすると電力量は下がり、逸脱もヒステリシスの 5〜6 を除いて下がる', t)

    def test_36_3_saturated_r_values_are_nearly_not_exactly_equal(self):
        sweep = [r for r in csv.DictReader((ROOT / 'data/capstone-sweep/r_sweep.csv').open()) if r['resistance_k_per_kw'] in ('1.0', '1.5')]
        pid = [r for r in sweep if r['controller'] == 'pid']
        self.assertTrue(all(int(r['saturated_steps']) < 96 for r in pid))
        self.assertIn('方式の差はほぼ消える', chapter(36))
        t = chapter(36)
        self.assertNotIn('初期 19 °C から 6.5 時に 16 °C 近くまで下がり、17〜18 時に 21 °C 近くまで上がって', t)
        self.assertIn('3 本とも 19 °C から 6.5 h まで下がる', t)            # 本文に残っている


class Records(T):
    """data/chapter-bodies-2026-12-c/ の記録が、章の文の根拠として値を保っている。"""

    D = ROOT / 'data/chapter-bodies-2026-12-c'

    def rows(self, name):
        return list(csv.DictReader((self.D / name).open(encoding='utf-8')))

    def test_records(self):
        tail = {int(r['H_s']): r for r in self.rows('cosim_factor_tail.csv')}
        self.assertAlmostEqual(float(tail[24000]['jacobi_exact_parts']), -0.36, places=2)
        self.assertAlmostEqual(float(tail[16000]['jacobi_explicit_euler_parts']), -1.0)
        self.assertAlmostEqual(float(tail[16000]['gauss_seidel_explicit_euler_parts']), -0.36, places=2)
        swing = self.rows('mpc_swing_by_outdoor.csv')
        self.assertTrue(all(float(r['observed_half_spread_k']) <= float(r['bound_k']) for r in swing))
        half = {(r['step_s'], r['outdoor_c']): r for r in swing}
        self.assertAlmostEqual(float(half[('10', '5.0')]['observed_half_spread_k']), 0.0075, places=4)
        self.assertEqual(half[('10', '5.0')]['switches_24h'], '8457')
        self.assertLess(float(half[('10', '0.0')]['switch_ratio']), 0.7)
        win = {float(r['noise_half_width_k']): r for r in self.rows('window_limit_by_noise.csv')}
        self.assertEqual((win[0.2]['best_window_s'], win[0.2]['min_total_error_percent']), ('1550', '10.18'))
        self.assertLess(float(win[0.1]['min_total_error_percent']), 7.5)
        wide = {(float(r['resistance_k_per_kw']), r['controller']): float(r['deviation_kh']) for r in self.rows('r_sweep_wide.csv')}
        self.assertGreater(wide[(12.0, 'hysteresis')], wide[(8.0, 'hysteresis')])
        self.assertTrue(wide[(12.0, 'mpc')] < wide[(8.0, 'mpc')] < wide[(6.0, 'mpc')])


class Ripple(T):
    """直した文の写し（ノート・図解・演習・用語集）も同じ文になっている。"""

    def test_copies_follow_the_chapters(self):
        marimo = {n: text(next((ROOT / 'src/marimo').glob(f'ch{n}_*.py'))) for n in (25, 28, 29, 36)}
        self.assertIn('Jacobi 型で部分が刻みごとに陽 Euler を 1 回だけ使うと', marimo[25])
        self.assertIn('実効の半幅の上限', marimo[28])
        self.assertNotIn('本物', marimo[29])
        self.assertIn('R が 2.5 以上では MPC', marimo[36])
        ex = ROOT / 'book/figures/explainers'
        for name, old, new in (
                ('ch25-cosim-master', '部分が刻みごとに陽 Euler を 1 回だけ使うなら', 'Jacobi 型で部分が刻みごとに陽 Euler を 1 回だけ使うなら'),
                ('ch28-controls-step', 'MPC は 1 刻みごとに切り替える', 'ほぼ毎刻み切り替える'),
                ('ch29-register-encoding', '本物の Handler', '自作の Handler'),
                ('ch36-capstone-sweep', 'R が 3 以上では MPC', 'R が 2.5 以上では MPC')):
            for suffix in ('.src.html', '.html'):                     # 生成した HTML も作り直してある
                body = text(ex / f'{name}{suffix}')
                self.assertIn(new, body)
                self.assertNotIn(old, body.replace(new, ''))                 # 新しい文の一部として以外には残っていない
        self.assertIn('この外気温ではほぼ毎刻み切り替える', text(ROOT / 'book/exercises/28-controls.md'))
        self.assertIn('累積のずれは 9.7e-6', text(ROOT / 'book/exercises/26-openfoam.md'))     # 26 章の言い方と合っている


class Chars(T):
    """字数: 上限を超えている章・上限ちょうどの章は直す前の値を超えない。上限の内側の章は上限（B 4000・C 3500・A 5000）を超えない。"""

    BEFORE = {25: 4000, 26: 3497, 27: 3419, 28: 5679, 29: 5448, 30: 5434, 31: 3932, 32: 5651, 33: 5747, 34: 3033, 35: 3434, 36: 7778}
    LIMIT = {25: 4000, 26: 3500, 27: 3500, 28: 5000, 29: 4000, 30: 4000, 31: 4000, 32: 5000, 33: 5000, 34: 3500, 35: 3500, 36: 5000}

    def test_chars_not_grown(self):
        spec = importlib.util.spec_from_file_location('inventory', ROOT / 'doc/sessions/S047-book-plan/inventory.py')
        inv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(inv)
        now = {r['n']: r['字'] for r in inv.inventory()}
        over = {n: (b, now[n]) for n, b in self.BEFORE.items() if now[n] > max(b, self.LIMIT[n])}
        self.assertEqual(over, {}, f'字数が増えた（または上限を超えた）章: {over}')
        # 上限ちょうど以上の章は 1 字も増やさない
        grown = {n: (b, now[n]) for n, b in self.BEFORE.items() if b >= self.LIMIT[n] and now[n] > b}
        self.assertEqual(grown, {}, f'上限の章が増えた: {grown}')


if __name__ == '__main__':
    unittest.main()
