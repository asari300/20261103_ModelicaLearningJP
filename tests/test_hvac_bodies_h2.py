"""hvac 掘り下げ資料の第 2 バッチ 6 ページ（壁体と熱伝達 3、冷凍サイクル 3）の本文の独立の監査（S224、記号 h2）。

標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。
監査で再現した誤りを再計算で固定し、直したページの文が再計算の値と合うことを見る。
足した記録は data/hvac-bodies-audit-2026-12-h2/（手元の omc 1.28.0-dev.beta.2 で作った CSV。この試験は読むだけ）。
持ち越しの L2-3「全速 2 台 3468 W」は、pumpfan.py を使わず自分で書いた並列 2 台の曲線と抵抗曲線の交点から出す。
"""
import csv
import cmath
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import envelope as E    # noqa: E402
import refcycle as RC   # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
REC = ROOT / 'data/hvac-bodies-audit-2026-12-h2'


def page(name):
    return (DEEP / name).read_text(encoding='utf-8')


def section(text, start, end=None):
    i = text.index(start)
    j = text.index(end, i + len(start)) if end else len(text)
    return text[i:j]


def table_after(text, marker):
    """marker の後の最初の Markdown の表の、見出しと区切りを除いた行をセルの配列にして返す。"""
    rows, started = [], False
    for line in text[text.index(marker):].splitlines():
        if line.startswith('|'):
            started = True
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            if cells[0] in ('---',) or set(cells[0]) <= {'-', ' '} and cells[0]:
                continue
            rows.append(cells)
        elif started:
            break
    return rows[1:]


def number(cell):
    return float(cell.replace('−', '-').replace('%', '').strip())


def close(a, b, rel=3e-3):
    return abs(a - b) <= rel * max(abs(a), abs(b), 1e-12)


# ---- L2-12: 遅れ時間の位相を周期の中に畳むと、1 h の表の遅れの誤差が枝の取り違えになる ----------------------------------------

def continued_lag_h(response, period_s, longest_s=2000 * 3600.0, ratio=1.02):
    """-arg(q)/ω（h）。2000 h の周期から周期を縮めながら位相を 2π の整数倍で前の値に寄せてつなぐ（自分で書いた版）。"""
    periods = [period_s]
    while periods[-1] < longest_s:
        periods.append(periods[-1] * ratio)
    prev = None
    for p in reversed(periods):
        om = 2 * math.pi / p
        ph = -cmath.phase(response(om))
        ph = ph % (2 * math.pi) if prev is None else ph + 2 * math.pi * round((prev - ph) / (2 * math.pi))
        prev = ph
    return prev / (2 * math.pi / period_s) / 3600.0


class WallLag(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = E.wall('inside')
        cls.exact = continued_lag_h(lambda om: E.exact_response(cls.w, om)[0], 3600.0)
        cls.err = {m: (continued_lag_h(lambda om, m=m: E.rc_response(cls.w, m, om)[0], 3600.0) - cls.exact) * 60
                   for m in (1, 2, 4, 8)}

    def test_one_hour_lag_folded_into_one_period_hides_the_branch(self):
        # 畳んだ遅れは 0.3136 h だが、周期を縮めてつないだ遅れは 1.3136 h。RC の遅れは粗いほど短く、誤差は負のまま単調に小さくなる
        om = 2 * math.pi / 3600.0
        self.assertAlmostEqual(E.lag_hours(E.exact_response(self.w, om)[0], om), 0.3136, places=3)
        self.assertAlmostEqual(self.exact, 1.3136, places=3)
        e = [self.err[m] for m in (1, 2, 4, 8)]
        self.assertTrue(all(x < 0 for x in e), e)
        self.assertTrue(all(abs(b) < abs(a) for a, b in zip(e, e[1:])), e)
        # 畳んだ値どうしの差（本文の旧い表）は m = 1 で +17.9、m = 2 で +33.5 分と符号が逆で、m = 1 → 2 で増える
        folded = [(E.lag_hours(E.rc_response(self.w, m, om)[0], om) - E.lag_hours(E.exact_response(self.w, om)[0], om)) * 60 for m in (1, 2)]
        self.assertTrue(folded[0] > 0 and folded[1] > folded[0], folded)

    def test_page_table_uses_the_continued_lag(self):
        text = page('l2-12-wall-finite-difference.md')
        rows = table_after(text, '周期 1 h では事情が変わります。')
        by_m = {int(r[0]): r for r in rows if r[0].isdigit()}
        for m in (1, 2, 4, 8):
            self.assertTrue(close(number(by_m[m][6]), self.err[m], 5e-3), (m, by_m[m][6], self.err[m]))
        self.assertTrue(close(number(by_m[4][3]), 1.1422, 1e-3), by_m[4][3])
        orders = {2: math.log2(abs(self.err[1] / self.err[2])), 4: math.log2(abs(self.err[2] / self.err[4]))}
        for m in (2, 4):
            self.assertTrue(close(number(by_m[m][7]), orders[m], 1e-2), (m, by_m[m][7], orders[m]))
        exact_row = [r for r in rows if r[0] == '解析解'][0]
        self.assertTrue(close(number(exact_row[3]), self.exact, 1e-3), exact_row)

    def test_page_defines_the_continued_lag(self):
        text = page('l2-12-wall-finite-difference.md')
        self.assertIn('位相は周期の整数倍だけ', text)
        self.assertIn('つなげた', text)

    def test_position_table_lag_at_one_hour_is_continued(self):
        text = page('l2-12-wall-finite-difference.md')
        rows = table_after(text, '| 周期 (h) | 内断熱: 減衰率')
        one = [r for r in rows if r[0] == '1'][0]
        out = E.wall('outside')
        lag_in = self.exact
        lag_out = continued_lag_h(lambda o: E.exact_response(out, o)[0], 3600.0)
        self.assertTrue(close(number(one[2]), lag_in, 1e-3), one)
        self.assertTrue(close(number(one[4]), lag_out, 1e-3), one)
        self.assertLess(lag_out, lag_in)       # 外断熱は 1 h で遅れが短い、は連続な枝でも変わらない
        self.assertGreater(E.lag_hours(E.exact_response(out, 2 * math.pi / 86400.0)[0], 2 * math.pi / 86400.0), 6.0)


class PositionFigure(unittest.TestCase):
    def test_svg_is_finite_and_covers_the_periods_of_the_table(self):
        svg = (ROOT / 'data/hvac-envelope/l212_position.svg').read_text(encoding='utf-8')
        pts = [tuple(map(float, p.split(','))) for m in re.finditer(r'points="([^"]*)"', svg) for p in m.group(1).split()]
        self.assertTrue(pts)
        bad = [p for p in pts if not (0 <= p[0] <= 720 and 0 <= p[1] <= 420)]
        self.assertEqual(bad, [], 'polyline points outside the canvas (overflow of the exact solution at short periods)')
        ticks = [float(t) for t in re.findall(r'text-anchor="middle"[^>]*>([0-9.]+)</text>', svg)]
        # the axis runs over 3.4 to 5.9 (0.7 h to 220 h) with ticks every 0.5, so the 1 h (3.56) and 168 h (5.78) of the table are inside
        self.assertTrue(min(ticks) <= 3.5 and max(ticks) >= 5.5, ticks)

    def test_outside_insulation_is_smaller_only_in_the_plotted_range(self):
        w_in, w_out = E.wall('inside'), E.wall('outside')
        u = E.u_value(w_in)

        def dec(w, p):
            return E.decrement(E.exact_response(w, 2 * math.pi / p)[0], u)
        for p in (3600.0, 86400.0, 604800.0, 3600.0 * 0.7, 3600.0 * 300):
            self.assertLess(dec(w_out, p), dec(w_in, p), p)
        # 20 分前後の周期では逆（減衰率は 1e-6 ほどで実用上の意味はない）
        self.assertGreater(dec(w_out, 1200.0), dec(w_in, 1200.0))
        self.assertLess(dec(w_in, 1200.0), 1e-5)

    def test_caption_names_the_periods(self):
        text = page('l2-12-wall-finite-difference.md')
        cap = [l for l in text.splitlines() if 'l212_position.svg' in l][0]
        self.assertNotIn('すべての周期', cap)


class ExerciseExplicit(unittest.TestCase):
    def test_surface_film_barely_lowers_the_real_limit_for_bi_0_11(self):
        alpha = 1.4 / (2240 * 840)
        dx = 0.02
        bi = 7.69 * dx / 1.4
        crit = E.critical_fo(20, bi)
        dt_real = crit * dx * dx / alpha
        dt_safe = dx * dx / alpha / (2 * (1 + bi))
        dt_nofilm = 0.5 * dx * dx / alpha
        self.assertAlmostEqual(dt_safe, 242.2, places=1)
        self.assertTrue(267.5 < dt_real < 268.5 and dt_real < dt_nofilm and (dt_nofilm - dt_real) / dt_nofilm < 0.005, dt_real)
        ans = section(page('exercises/envelope.md'), '### 答 L2-12-1')
        ans = ans[:ans.index('### 答 L2-12-2')]
        self.assertIn('約 268 s', ans)
        self.assertIn('安全側', ans)
        self.assertNotIn('から 242.2 s に下がる', ans)


class LowEmissivity(unittest.TestCase):
    def test_same_model_comparison_is_44_percent(self):
        r_rest = 0.04 + 0.006 / 1.0
        u9 = E.inner_surface(r_rest, 293.15, 273.15, 0.9, 'natural')[2]
        u1 = E.inner_surface(r_rest, 293.15, 273.15, 0.1, 'natural')[2]
        us = E.inner_surface(r_rest, 293.15, 273.15, 0.9, 'standard')[2]
        self.assertAlmostEqual(u9, 5.821, places=3)
        self.assertAlmostEqual(u1, 3.282, places=3)
        self.assertAlmostEqual(1 - u1 / u9, 0.436, places=3)
        self.assertAlmostEqual(1 - u1 / us, 0.422, places=3)           # 旧い本文は標準の U を分母にしていた（扱いの違いが混ざる）
        text = page('l2-13-convection-radiation.md')
        self.assertIn('5.821 から 3.282 へ 44 %', text)
        self.assertNotIn('42 %', text)
        self.assertIn('低放射の被膜で `U` は 44 % 下がり', text)


# ---- L3-4・L1-5・L2-8 ---------------------------------------------------------------------------------------------

def read_csv(name):
    with (REC / name).open(newline='') as f:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]


class IsentropicProbe(unittest.TestCase):
    """手元の omc（1.28.0-dev.beta.2）で、isentropicEnthalpy と dtofpsOnePhase を直接呼んだ記録（S224 の追試。1.27.2 では未実行）。"""

    def test_record_is_versioned(self):
        prov = json.loads((REC / 'provenance.json').read_text(encoding='utf-8'))
        self.assertIn('1.28.0-dev', prov['omc'])
        self.assertEqual(prov['msl'], '4.1.0')
        self.assertIn('not run', prov['ci_version_not_run'])

    def test_band_at_half_kelvin_steps(self):
        rows = read_csv('isentropic_te.csv')
        bad = [r['Te_C'] for r in rows if abs(r['ds_state']) > 0.5]
        self.assertEqual((min(bad), max(bad)), (-11.0, 6.0))
        self.assertEqual(len(bad), 35)                                   # 帯は 1 つ（-11.0〜6.0 が 0.5 K 刻みで途切れない）
        self.assertTrue(all(abs(r['ds_state']) > 3.3 for r in rows if -11.0 <= r['Te_C'] <= 6.0))
        # 二分法・ほかの書き方の値との差: 帯の中で h2s が 1.93 kJ/kg 低い
        self.assertTrue(all(-1.94 < r['dh_msl_minus_tight_kJ_per_kg'] < -1.92 for r in rows if -10.0 <= r['Te_C'] <= 5.0))
        tc = read_csv('isentropic_tc.csv')
        bad_tc = [r['Tc_C'] for r in tc if abs(r['ds_state']) > 0.5]
        self.assertEqual((min(bad_tc), max(bad_tc)), (38.0, 44.0))      # 蒸発 0 ℃では凝縮 38〜44 ℃

    def test_either_tolerance_tightened_removes_the_offset(self):
        for name in ('isentropic_te.csv', 'isentropic_tc.csv'):
            for r in read_csv(name):
                for col in ('ds_delp_1e-9', 'ds_dels_1e-9', 'ds_both_1e-9', 'ds_abs_equiv', 'ds_both_1e-4', 'ds_both_1e-6'):
                    self.assertLess(abs(r[col]), 1e-6, (name, col, r))
                self.assertEqual(round(r['ds_default'], 6), round(r['ds_state'], 6))      # 既定の許容 (1e-2, 1e-1) の直接呼び出しが setState_psX の状態と同じ
        # 返る状態は圧力も合っていない（要求した圧力より約 4 % 低い）
        row = [r for r in read_csv('isentropic_te.csv') if r['Te_C'] == 0.0][0]
        self.assertTrue(-4.1e4 < row['dp_state_Pa'] < -3.9e4, row)

    def test_page_scope_and_band(self):
        text = page('l3-4-r134a-media.md')
        self.assertIn('表は凝縮 40 ℃', text)
        self.assertIn('0.5 K 刻み', text)
        self.assertIn('-11〜6 ℃', text)
        self.assertIn('`pc`, `h2s`', text)

    def test_numbers_of_the_scope_sentence(self):
        rows = RC.cases()
        st = RC.isentropic_stats(rows)
        self.assertEqual((st['n'], st['n_bad']), (476, 74))
        worst = max(rows, key=lambda r: RC.balance(r, 'h2s_msl')['cop_c'] / RC.balance(r)['cop_c'])
        self.assertAlmostEqual(RC.balance(worst, 'h2s_msl')['cop_c'] / RC.balance(worst)['cop_c'] - 1, 0.1244, places=3)
        self.assertEqual((worst['Te'] - 273.15, worst['Tc'] - 273.15, worst['dTsh'], worst['eta']), (10.0, 35.0, 5.0, 0.7))
        sweep = [r for r in rows if r['g'] == 1]
        self.assertLess(max(RC.balance(r, 'h2s_msl')['cop_c'] / RC.balance(r)['cop_c'] - 1 for r in sweep), 0.096)    # 表の掃引の最大は 9.5 %
        text = page('l3-4-r134a-media.md')
        self.assertIn('`η` = 0.7', section(text, '## isentropicEnthalpy のずれ', '## 基準状態'))


class RefcycleBodies(unittest.TestCase):
    def test_expander_gap_is_the_desuperheating_entropy_generation(self):
        rows = RC.cases()
        for te, tc in ((0, 40), (-20, 40), (10, 40), (0, 70)):
            Te, Tc = te + 273.15, tc + 273.15
            c = [r for r in rows if r['g'] in (0, 1, 2) and abs(r['Te'] - Te) < 1e-6 and abs(r['Tc'] - Tc) < 1e-6 and r['eta'] == 1.0 and r['dTsh'] == 0 and r['dTsc'] == 0][0]
            cop_exp, _, h4s = RC.expander_cop(c, Te, Tc)
            lc = RC.sat_at(Tc)
            sgen = (c['h2s'] - c['h3']) / Tc - (c['s1'] - lc['s_l'])       # 吐出の過熱蒸気を凝縮温度の熱源へ冷やすときのエントロピー生成
            q_e = c['h1'] - h4s
            rebuilt = 1.0 / (1.0 / RC.carnot_cool(Te, Tc) + Tc * sgen / q_e)
            self.assertAlmostEqual(cop_exp, rebuilt, places=5)
        text = page('l1-5-refrigeration-cycle.md')
        self.assertIn('エントロピー生成', text)
        self.assertNotIn('内訳は切り分けていません', text)
        self.assertIn('R134a の 4 条件で', text)

    def test_ratio_to_carnot_is_not_a_function_of_the_lift(self):
        rows = RC.cases()
        pts = {}
        for r in rows:
            if r['g'] in (1, 2):
                pts[(round(r['Te'] - 273.15, 1), round(r['Tc'] - 273.15, 1))] = RC.balance(r)['cop_c'] / RC.carnot_cool(r['Te'], r['Tc'])
        self.assertAlmostEqual(pts[(0.0, 50.0)], 0.7427, places=3)          # 差 50 K、凝縮を上げた側
        self.assertAlmostEqual(pts[(-10.0, 40.0)], 0.7656, places=3)        # 差 50 K、蒸発を下げた側
        self.assertAlmostEqual(pts[(0.0, 30.0)], 0.8591, places=3)          # 差 30 K
        self.assertAlmostEqual(pts[(10.0, 40.0)], 0.8430, places=3)
        text = page('l1-5-refrigeration-cycle.md')
        self.assertIn('同じ差', text)
        self.assertIn('0.743', text)
        self.assertIn('0.766', text)

    def test_losses_page_names_its_search_and_drops_group_numbers(self):
        text = page('l2-8-cycle-losses.md')
        table = section(text, '| 比べたもの', '蒸発器の中の過熱は探した')
        self.assertNotIn('群', table)
        self.assertIn('5・10・20 K', text)
        rows = RC.cases()
        self.assertEqual(sorted({r['dTsh'] for r in rows if r['g'] == 4}), [0.0, 5.0, 10.0, 20.0])
        self.assertEqual(sorted({r['dTsh'] for r in rows if r['g'] == 6}), [0.0, 10.0])
        self.assertEqual(sorted({r['dTsc'] for r in rows if r['g'] == 5}), [0.0, 5.0, 10.0, 20.0])

    def test_entry_and_glossary(self):
        index = page('index.md')
        row = [l for l in index.splitlines() if l.startswith('| L2-8 |')][0]
        self.assertNotIn('どう下げるか', row)
        self.assertIn('どう動かすか', row)
        glossary = (ROOT / 'book/glossary.md').read_text(encoding='utf-8')
        line = [l for l in glossary.splitlines() if l.startswith('- **等エントロピー効率・過熱度・過冷却')][0]
        self.assertIn('圧力を固定した', line)
        self.assertIn('R134a', line)

    def test_source_status_lines_match_what_was_read(self):
        text = page('l1-5-refrigeration-cycle.md')
        src = text[text.index('\n## 出典'):]
        self.assertNotIn('読めなかった', src)
        self.assertIn('式 4.3', src)
        self.assertIn('式 4.6', src)


class StagingCarriedOver(unittest.TestCase):
    """L2-3 の台数制御の表の「全速 2 台 3468 W」を、pumpfan.py を使わずに出す。"""

    @staticmethod
    def staging():
        rho, g = 995.586, 9.80665

        def head(v):
            return 20.0 - 200.0 * v - 40000.0 * v * v        # 3 点 (0, 20)・(0.01, 14)・(0.02, 0) を通る 2 次式（L1-4 の曲線）

        def eta(v0):
            x = v0 / 0.012
            return 0.8 * x * (2.0 - x)

        def root(fn, lo, hi):
            for _ in range(200):
                mid = 0.5 * (lo + hi)
                lo, hi = (mid, hi) if (fn(mid) > 0) == (fn(lo) > 0) else (lo, mid)
            return 0.5 * (lo + hi)
        out = {}
        for f in (0.0, 0.5):
            hs = f * head(0.012)
            k = (1 - f) * head(0.012) / 0.024 ** 2
            sys_h = lambda v: hs + k * v * v            # noqa: E731
            v_full = root(lambda v: head(v / 2) - sys_h(v), 0.0, 0.05)
            dp = rho * g * sys_h(v_full)
            r1 = root(lambda r: r * r * head(0.012 / r) - sys_h(0.012), 0.2, 1.0)
            r2 = root(lambda r: r * r * head(0.012 / (2 * r)) - sys_h(0.012), 0.2, 1.0)
            dp12 = rho * g * sys_h(0.012)
            out[f] = {'v_full': v_full, 'p_full': dp * v_full / eta(v_full / 2), 'r1': r1, 'r2': r2,
                      'p1': dp12 * 0.012 / eta(0.012 / r1), 'p2': dp12 * 0.012 / eta(0.012 / (2 * r2)), 'dp12': dp12}
        return out

    def test_3468_w_is_the_power_of_two_full_speed_pumps_at_the_design_flow(self):
        s = self.staging()
        for f in (0.0, 0.5):
            self.assertAlmostEqual(s[f]['v_full'], 0.024, places=6)
            self.assertAlmostEqual(s[f]['p_full'], 3468.0, delta=0.6)
        self.assertAlmostEqual(s[0.0]['p1'], 508.0, delta=0.6)
        self.assertAlmostEqual(s[0.0]['p2'], 433.0, delta=0.6)
        self.assertAlmostEqual(s[0.5]['p1'], 1107.0, delta=0.6)
        self.assertAlmostEqual(s[0.5]['p2'], 1177.0, delta=0.6)
        self.assertAlmostEqual(s[0.0]['dp12'] / 1e3, 28.9, places=1)
        self.assertAlmostEqual(s[0.5]['dp12'] / 1e3, 72.2, places=1)

    def test_table_header_says_the_flow_of_the_first_power_column(self):
        text = page('l2-3-affinity-power.md')
        head = [l for l in text.splitlines() if l.startswith('| 静圧の割合 |') and '1 台の回転数比' in l][0]
        self.assertIn('設計流量 24 L/s での全速 2 台の動力', head)


if __name__ == '__main__':
    unittest.main()
