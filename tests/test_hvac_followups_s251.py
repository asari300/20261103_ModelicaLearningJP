"""hvac の 3 点の直しの試験（S251）。S247 のノートを書く間に見つかった点を、再現してから直した。

標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。

1. tmyvav.Vav.solve_held_pressure: 速度の探索を 0.2〜1.5 に固定し、要る速度が範囲の外だと上限（または下限）を黙って返した。
   今は 'held'（節点の圧力を保てたか）と 'p_node_actual'（その速度で実際に立つ節点の圧力）を返す。既存の鍵と、保てた点の値は変わらない。
2. vent.one_zone_stack: 室内外の温度差が 0 だと ZeroDivisionError、室内が冷たいと複素数の比較で TypeError だった。
   温度差 0 は流れ 0（中性帯は温度差 → 0 の極限）、室内が冷たい向きは流れが逆（上の漏れから入り、下の漏れから出る）で返す。
3. book/deep-dive/hvac/l3-9-chiller-cooling-tower.md: 「冷却水が冷たいほど良い」の逆転の範囲（流量 0.15〜0.65）は蒸発器出口 8.89 ℃の掃引の結果。
   出口温度で範囲が変わるので、条件を足した。記録は data/marimo-hvac-claims-2026-12/l39_tcon_reversal.csv。
"""
import csv
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import plant as pl      # noqa: E402
import psychro          # noqa: E402
import tmyvav as tv     # noqa: E402
import vent             # noqa: E402

PAGE = ROOT / 'book/deep-dive/hvac/l3-9-chiller-cooling-tower.md'
REC = ROOT / 'data/marimo-hvac-claims-2026-12/l39_tcon_reversal.csv'
Y2 = tuple(1.0 + (0.1 - 1.0) * (i / 20) for i in range(21))      # ノートの枝 2 の開度（21 点）


def prose_chars(text):
    body = text.split('\n## 出典')[0]
    body = re.sub(r'^```.*?^```\n?', '', body, flags=re.M | re.S)
    lines = [ln for ln in body.splitlines() if ln.strip() and not ln.startswith(('#', '|'))]
    return sum(len(re.sub(r'\s', '', ln)) for ln in lines)


class HeldPressure(unittest.TestCase):
    v = tv.Vav()

    def reach(self, y2):
        """The highest node pressure the fan reaches at speed 1.5: the root of fan - main - p, bisected here up to 2000 Pa."""
        v = self.v

        def g(p):
            m = v.branch_flow(p, 1.0) + v.branch_flow(p, y2)
            return v.fan_dp_at(m, 1.5) - v.main_dp(m) - p
        lo, hi = 0.0, 2000.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if g(mid) > 0 else (lo, mid)
        return 0.5 * (lo + hi)

    def test_the_result_says_whether_the_pressure_was_held(self):
        for y2 in Y2:
            for p in range(60, 301, 20):
                s = self.v.solve_held_pressure(1.0, y2, float(p))
                self.assertIn('held', s, (y2, p))
                self.assertIn('p_node_actual', s, (y2, p))

    def test_held_means_the_target_is_reachable_at_the_top_speed_and_the_fixed_speed_run_agrees(self):
        # 独立の物差し: 速度 1.5 の速度一定の計算の節点の圧力が、そのダンパーの開度で届く最大の圧力
        n_held = n_short = 0
        for y2 in Y2:
            reach = self.reach(y2)
            for p in range(60, 301, 20):
                s = self.v.solve_held_pressure(1.0, y2, float(p))
                with self.subTest(y2=y2, p=p):
                    if p < reach - 1e-6:
                        n_held += 1
                        self.assertTrue(s['held'])
                        self.assertAlmostEqual(s['p_node_actual'], p, places=9)
                        if p <= 260:     # solve_fixed_speed の探索の上限は 1.2 倍の公称圧力（276 Pa）なので、それより上は突き合わせない
                            f = self.v.solve_fixed_speed(1.0, y2, s['speed'])
                            self.assertAlmostEqual(f['p_node'], p, delta=1e-6)
                            self.assertAlmostEqual(f['m1'], s['m1'], delta=1e-8)
                            self.assertAlmostEqual(f['m2'], s['m2'], delta=1e-8)
                    elif p > reach + 1e-6:
                        n_short += 1
                        self.assertFalse(s['held'])
                        self.assertAlmostEqual(s['speed'], 1.5, places=9)
                        self.assertAlmostEqual(s['p_node_actual'], reach, delta=1e-6)
                        self.assertLess(s['p_node_actual'], p)
        self.assertGreater(n_held, 100)
        self.assertGreater(n_short, 5)       # 保つ圧力が高いと、枝 2 が開いた側から届かなくなる（300 Pa・枝 2 全開など）

    def test_the_page_calls_keep_their_values_and_are_held(self):
        s = self.v.solve_held_pressure(1.0, 0.1, 100.0)
        self.assertTrue(s['held'])
        self.assertAlmostEqual(s['m1'], 0.3, places=6)
        self.assertAlmostEqual(self.v.solve_held_pressure(1.0, 1.0, 100.0)['speed'], 1.0, places=6)
        self.assertEqual(set(s), {'m1', 'm2', 'm_fan', 'p_node', 'dp_fan', 'speed', 'held', 'p_node_actual'})
        for y2 in Y2:
            self.assertTrue(self.v.solve_held_pressure(1.0, y2, 100.0)['held'], y2)
        # 300 Pa で枝 2 を 0.1 まで閉じた点は、速度が 1 を超えても 1.5 の内側で保てる（既存の試験が見ている値）
        s300 = self.v.solve_held_pressure(1.0, 0.1, 300.0)
        self.assertTrue(s300['held'])
        self.assertGreater(s300['speed'], 1.0)
        self.assertLess(s300['speed'], 1.5)

    def test_a_set_point_below_the_slowest_fan_is_not_silently_the_top_speed(self):
        # 圧力の目標が小さすぎて、最も遅い速度（0.2）でもファンが強すぎるとき: 速度は下限に取り、保てていない（以前は上限 1.5 を返した）
        s = self.v.solve_held_pressure(1.0, 1.0, 1.0)
        self.assertFalse(s['held'])
        self.assertAlmostEqual(s['speed'], 0.2, places=9)
        self.assertGreater(s['p_node_actual'], 1.0)


class OneZoneStack(unittest.TestCase):
    ARGS = dict(c_low=2e-4, c_up=2e-4, h=5.0, n_exp=0.65)

    def test_zero_temperature_difference_gives_no_flow_and_no_exception(self):
        for t in (268.15, 283.15, 293.15, 303.15):
            for c_up in (1e-4, 2e-4, 6e-4):
                q, z, dp0 = vent.one_zone_stack(2e-4, c_up, 5.0, t, t, 0.65)
                with self.subTest(t=t, c_up=c_up):
                    self.assertEqual(q, 0.0)
                    self.assertEqual(dp0, 0.0)
                    self.assertTrue(0.0 < z < 5.0)

    def test_the_neutral_plane_at_zero_difference_is_the_limit_of_a_vanishing_difference(self):
        for c_up in (1e-4, 2e-4, 6e-4):
            for n in (0.5, 0.65, 1.0):
                z0 = vent.one_zone_stack(2e-4, c_up, 5.0, 293.15, 293.15, n)[1]
                for eps in (1e-3, -1e-3):
                    z = vent.one_zone_stack(2e-4, c_up, 5.0, 293.15 + eps, 293.15, n)[1]
                    with self.subTest(c_up=c_up, n=n, eps=eps):
                        self.assertAlmostEqual(z, z0, delta=2e-3 * 5.0)

    def test_a_colder_inside_reverses_the_flow(self):
        # 室内が冷たい: 中性帯の上の漏れから入り、下の漏れから出る。質量の収支（入る量 = 出る量）が閉じる
        n = 0.65
        for t_in in (292.0, 288.0, 283.15, 275.0):
            for c_up in (1e-4, 2e-4, 6e-4):
                t_out = 298.15
                q, z, dp0 = vent.one_zone_stack(2e-4, c_up, 5.0, t_in, t_out, n)
                rho_o, rho_i = 101325.0 / (psychro.R_A * t_out), 101325.0 / (psychro.R_A * t_in)
                top = (rho_o - rho_i) * vent.G0 * 5.0
                with self.subTest(t_in=t_in, c_up=c_up):
                    self.assertTrue(math.isfinite(q) and q > 0.0)
                    self.assertGreater(dp0, 0.0)               # 下の漏れで室内が高く、空気は出る
                    self.assertLess(dp0 + top, 0.0)            # 上の漏れで室内が低く、空気は入る
                    self.assertTrue(0.0 < z < 5.0)
                    out_mass = rho_i * 2e-4 * dp0 ** n
                    in_mass = rho_o * c_up * (-(dp0 + top)) ** n
                    self.assertAlmostEqual(out_mass / in_mass, 1.0, places=9)
                    self.assertAlmostEqual(q, c_up * (-(dp0 + top)) ** n, places=12)

    def test_a_colder_inside_is_the_mirror_image_of_a_warmer_inside(self):
        # 上下を反転し、下と上の漏れ係数と室内外の温度を入れ替えると、流れの質量と中性帯の位置（h から測り直す）が小さな温度差で一致する
        h, n = 5.0, 0.65
        for c_a, c_b in ((2e-4, 2e-4), (1e-4, 6e-4), (6e-4, 1e-4)):
            for d in (1.0, 2.0, 4.0):
                t = 288.15
                qw, zw, _ = vent.one_zone_stack(c_a, c_b, h, t + d, t, n)
                qc, zc, _ = vent.one_zone_stack(c_b, c_a, h, t, t + d, n)
                mw = qw * 101325.0 / (psychro.R_A * t)
                mc = qc * 101325.0 / (psychro.R_A * (t + d))
                with self.subTest(c_a=c_a, c_b=c_b, d=d):
                    self.assertAlmostEqual(mc / mw, 1.0, delta=0.02 * d)
                    self.assertAlmostEqual(zc, h - zw, delta=0.02 * d * h)

    def test_the_warm_inside_values_are_unchanged(self):
        # 暖かい室内（ページ L2-15 の向き）: 質量の収支が閉じ、流れは従来どおり下の漏れから入る
        n = 0.65
        q, z, dp0 = vent.one_zone_stack(2e-4, 2e-4, 5.0, 293.15, 273.15, n)
        rho_o, rho_i = 101325.0 / (psychro.R_A * 273.15), 101325.0 / (psychro.R_A * 293.15)
        top = (rho_o - rho_i) * vent.G0 * 5.0
        self.assertLess(dp0, 0.0)
        self.assertAlmostEqual(rho_o * 2e-4 * (-dp0) ** n / (rho_i * 2e-4 * (dp0 + top) ** n), 1.0, places=9)
        self.assertAlmostEqual(q, 2e-4 * (-dp0) ** n, places=12)
        self.assertAlmostEqual(z, -dp0 / ((rho_o - rho_i) * vent.G0), places=12)


class L39Condition(unittest.TestCase):
    def rows(self):
        with REC.open(encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f))

    def test_the_reversal_range_depends_on_the_evaporator_outlet(self):
        rev = {}
        for r in self.rows():
            if r['grid'] == 'fine_0.01':
                rev.setdefault(float(r['t_set_c']), []).append(float(r['flow_fraction'])) if r['reversal'] == 'True' else None
        self.assertEqual(set(rev), {7.22, 8.89, 12.78})
        lo, hi = {s: (min(v), max(v)) for s, v in rev.items()}[8.89]
        self.assertAlmostEqual(hi, 0.65, places=9)           # ページの上端（0.66 は単調）
        self.assertLessEqual(lo, 0.15)
        # 出口を変えると範囲が動くので、ページの「流量 0.15〜0.65」は 8.89 ℃の条件つき
        self.assertNotEqual((min(rev[7.22]), max(rev[7.22])), (lo, hi))
        self.assertNotEqual((min(rev[12.78]), max(rev[12.78])), (lo, hi))
        self.assertLess(max(rev[12.78]), 0.65)

    def test_the_record_matches_the_function(self):
        for r in self.rows():
            if r['grid'] != 'coarse_0.05':
                continue
            f, s = float(r['flow_fraction']), float(r['t_set_c'])
            prev, rises = None, False
            for i in range(1401):
                t = 12.78 + i * (26.67 - 12.78) / 1400
                c = pl.eir_point(t, s, f * pl.EIR['m_eva_nom'])['COP']
                if prev is not None and c > prev + 1e-12:
                    rises = True
                prev = c
            self.assertEqual(r['reversal'] == 'True', rises, (s, f))

    def test_both_sentences_of_the_page_name_the_evaporator_outlet(self):
        text = PAGE.read_text(encoding='utf-8')
        body = text.split('\n## 出典')[0]
        lines = [ln for ln in body.splitlines() if '0.15〜0.65' in ln]
        self.assertEqual(len(lines), 2)
        for ln in lines:
            sent = [s for s in ln.split('。') if '0.15〜0.65' in s][0]
            self.assertIn('蒸発器出口 8.89 ℃', sent, sent)
        self.assertLessEqual(prose_chars(text), 4000)


if __name__ == '__main__':
    unittest.main()
