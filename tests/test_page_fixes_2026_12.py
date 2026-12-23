"""S172〜S176 の問いの作成中に見つかった、ページ本文の食い違い 5 件を、CSV と関数から計算した値に当てる（S178）。標準ライブラリだけ、通信しない、数秒。

- A: L3-6 の「切替ごとに約 1.09 s」。切替は 127 回、増える回数は 126 回。1.09 は増える幅で、137.6 / 127 の平均ではない
- B: L3-6 の CVode 106 回は出力間隔 60 s・許容誤差 1e-8 の行（me_events.csv）。L3-9 の 106 回は最大刻み 100 s の行（cvode_events.csv）で、別の条件
- C: L2-7 の「lam が刻みに反比例」。速度の破れは 1/h、位置の破れは 1/h^2（整合な値 8.496 との差）
- D: L1-12 の「誤差はそろいます」。反復は 11〜12 でそろうが、相対許容の誤差は s = 0.0001 と、ほかの s で 2 桁違う
- F: L3-11 の「S = W」。全体は W = 7996、S = 4999。S = W は分解と解の部品だけ
- G: L3-5 の「通信刻みに依らず」。C 製の誤差は刻みを小さくすると 0 から 6.821e-13 K へ増える
- E: L2-2 の罰則法 μ = 10 の κ 9。ヘッセ行列の条件数 8.528 を整数に丸めた値で、誤りではない（見張りの試験）
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
for sub in ('src/Python/figures', 'src/Python/solvers', 'src/Python/optimization'):
    sys.path.insert(0, str(ROOT / sub))
import dae  # noqa: E402
import events as evt  # noqa: E402
import parallel_cost as pc  # noqa: E402
import fig_room_control as room  # noqa: E402
import kkt  # noqa: E402
import search  # noqa: E402
import startstop  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

SOLVERS = ROOT / 'book/deep-dive/solvers'
OPT = ROOT / 'book/deep-dive/optimization'


def read(rel):
    with (ROOT / 'data' / rel).open(newline='') as f:
        return list(csv.DictReader(f))


def text(path):
    return path.read_text(encoding='utf-8')


class SwitchDelayIncrement(unittest.TestCase):
    """A: 切替は 127 回、遅れの増えは 126 回。1 回目 0.77 s、そのあと 1 回ごとに 1.086 s。"""

    def delays(self):
        exact = [seg[2] for seg in room.segments()[:-1]]
        found = evt.thermostat_switch_times(1.0)
        return [a - b for a, b in zip(found, exact)]

    def test_numbers(self):
        err = self.delays()
        gaps = [b - a for a, b in zip(err, err[1:])]
        self.assertEqual((len(err), len(gaps)), (127, 126))
        self.assertAlmostEqual(min(gaps), max(gaps), places=6)                # 増える幅は一定
        self.assertEqual((f'{err[0]:.2f}', f'{gaps[0]:.2f}', f'{err[-1]:.1f}'), ('0.77', '1.09', '137.6'))
        self.assertEqual(f'{err[-1] / 127:.2f}', '1.08')                      # 平均は増える幅ではない

    def test_page_says_first_delay_and_increment(self):
        p = text(SOLVERS / 'l3-6-other-fmu-types.md')
        self.assertIn('最初の切替で約 0.77 s、以後は切替 1 回ごとに約 1.09 s ずつ増え（126 回）、127 回目で 137.6 s', p)
        self.assertNotIn('遅れが切替ごとに約 1.09 s 積み上がり', p)


class CvodeSwitchCounts(unittest.TestCase):
    """B: 106 回は 2 か所にあり、条件が違う。1e-8 の行は me_events.csv にだけある。"""

    def test_two_different_conditions_give_106(self):
        me = {(r['solver'], r['output_interval_s'], r['relative_tolerance']): r['switches'] for r in read('solver-fmu-types/me_events.csv') if r['model'] == 'RoomControl'}
        self.assertEqual((me[('CVode', '60', '')], me[('CVode', '60', '1e-08')], me[('Euler', '10', '')]), ('68', '106', '124'))
        borrow = read('solver-borrow/cvode_events.csv')
        self.assertNotIn('relative_tolerance', borrow[0])                     # L3-9 の CSV に許容誤差の列は無い
        by = {(r['fmpy'], r['variant']): r['switches'] for r in borrow}
        self.assertEqual((by[('0.3.26', 'stock')], by[('0.3.26', 'maximum step 100 s')], by[('0.3.26', 'CVode re-initialised after every state event')]), ('68', '106', '127'))

    def test_euler_10_s_and_rk4_10_s_share_124_because_they_detect_the_same_way(self):
        self.assertEqual(len(evt.thermostat_switch_times(10.0)), 124)
        rk4 = {(r['step_s'], r['variant']): r['switches'] for r in read('solver-borrow/events_borrow.csv')}
        self.assertEqual(rk4[('10', 'RK4, event indicators checked at the end of each step')], '124')

    def test_page_separates_the_two_106_and_the_checked_cause(self):
        p = text(SOLVERS / 'l3-6-other-fmu-types.md')
        self.assertIn('出力間隔 60 s の CVode は 68 回で、許容誤差を 1e-8 にすると 106 回でした', p)
        self.assertIn('L3-9 の最大刻み 100 s の 106 回とは別の行です', p)
        self.assertIn('68 回は、FMPy 0.3.26 の再初期化の欠如が原因です', p)
        self.assertIn('1e-8 の 106 回は、再初期化を足して解き直しておらず、原因は未確認です', p)
        self.assertNotIn('CVode の 68 回と 106 回は、FMPy 0.3.26 の再初期化の欠如が原因です', p)

    def test_marimo_note_says_the_same(self):
        n = text(ROOT / 'src/marimo/dd_solver_events.py')
        self.assertNotIn('再初期化の欠如で 68 回と 106 回だった', n)
        self.assertIn('68 回は FMPy 0.3.26 の再初期化の欠如が原因で、許容誤差 1e-8 の 106 回は原因を確かめていない', n)


class MultiplierGrowth(unittest.TestCase):
    """C: 拘束を破る開始値で、第 1 歩の lam から整合な値を引いた差は、速度の破れで 1/h、位置の破れで 1/h^2。"""
    HS = (0.01, 0.005, 0.0025, 0.00125)

    def ratios(self, key):
        base = dae.lam_consistent(dae.START)
        d = [dae.first_step(h, dae.inconsistent_starts()[key]) - base for h in self.HS]
        return [f'{b / a:.1f}' for a, b in zip(d, d[1:])]

    def test_velocity_is_one_over_h_and_position_is_one_over_h_squared(self):
        self.assertEqual(self.ratios('velocity'), ['2.0', '2.0', '2.0'])
        self.assertEqual(self.ratios('position'), ['4.0', '4.0', '4.0'])

    def test_page(self):
        p = text(SOLVERS / 'l2-7-not-recommended.md')
        self.assertNotIn('`lam` が刻みに反比例して大きくなりました', p)
        self.assertIn('整合な値 8.496 との差は、速度の破れで刻みに反比例（刻みを半分にすると約 2.0 倍）、位置の破れで刻みの 2 乗に反比例（約 4.0 倍）', p)


class UnitStudyErrors(unittest.TestCase):
    """D: 相対許容の反復は 11〜12 でそろうが、誤差は s = 0.0001 の 5.2e-9 と、ほかの 6.5e-7 で 2 桁違う。"""

    def test_numbers(self):
        ts, y = search.data()
        rows = startstop.unit_study(ts, y)
        self.assertEqual({r['rel_iter'] for r in rows}, {11, 12})
        err = {r['scale']: f'{r["rel_err"]:.1e}' for r in rows}
        self.assertEqual((err[1e-4], err[1e-2], err[1.0], err[1e2], err[1e4]), ('5.2e-09', '6.5e-07', '6.5e-07', '6.5e-07', '6.5e-07'))

    def test_page(self):
        p = text(OPT / 'l1-12-stop-scale-start.md')
        self.assertNotIn('誤差はそろいます', p)
        self.assertIn('反復は 11〜12 でそろいますが、誤差は `s = 0.0001` の 5.2e-9 と、ほかの 6.5e-7 で 2 桁違います', p)


class PenaltyConditionNumber(unittest.TestCase):
    """E: 表の κ は、ヘッセ行列の条件数を整数に丸めた値（μ = 10 は 8.528 で 9）。誤りではない。"""

    def test_table_is_the_rounded_condition_number(self):
        rows = kkt.penalty_path((1.0, 10.0, 100.0, 1000.0, 10000.0))
        self.assertEqual([round(r['cond']) for r in rows], [2, 9, 66, 644, 6417])
        self.assertEqual(f'{rows[1]["cond"]:.2f}', '8.53')
        page = text(OPT / 'l2-2-kkt-sqp-interior-point.md')
        for mu, k in ((10, 9), (100, 66), (1000, 644), (10000, 6417)):
            self.assertRegex(page, rf'\| {mu} \| [^|]+\| [^|]+\| [^|]+\| {k} \| ')


class SpanEqualsWorkOnlyForTheChain(unittest.TestCase):
    """F: L3-11 の「`S = W`」。全体は W = 7996、S = 4999 で等しくない。S = W が成り立つのは分解と解の部品だけ。"""

    def test_the_total_span_is_smaller_than_the_total_work(self):
        w, s = pc.total(pc.parts(1000)['implicit'])
        self.assertEqual((w, s), (7996, 4999))
        f, fac, sol = pc.parts(1000)['implicit']
        self.assertNotEqual(f[0], f[1])
        self.assertEqual(fac[0], fac[1])
        self.assertEqual(sol[0], sol[1])

    def test_the_page_says_the_parts_not_the_whole(self):
        t = text(SOLVERS / 'l3-11-parallel-gpu.md')
        self.assertNotIn('分解と解は鎖で、`S = W`', t)
        self.assertIn('分解と解の部品は鎖で、その `S` は `W` に等しい', t)


class NativeFmuErrorGrowsWithSmallerStep(unittest.TestCase):
    """G: L3-5 の「通信刻みに依らず最大 6.821e-13 K」。記録では刻みを小さくすると 0 から 6.821e-13 へ増える。"""

    def test_the_recorded_errors_grow_as_the_step_shrinks(self):
        rows = [r for r in read('solver-om/fmu_error.csv') if r['fmu'] == 'ThermalNative']
        errs = [float(r['max_error_K']) for r in rows]
        self.assertEqual(errs, sorted(errs))
        self.assertEqual((errs[0], errs[-1]), (0.0, 6.821e-13))

    def test_the_page_does_not_say_independent(self):
        t = text(SOLVERS / 'l3-5-fmu-embedded-solvers.md')
        self.assertNotIn('通信刻みに依らず', t)
        self.assertIn('この表のどの通信刻みでも最大 6.821e-13 K 以下で、刻みを小さくすると増えます', t)


class PageLength(unittest.TestCase):
    def test_pages_stay_within_4000_characters(self):
        for p in (SOLVERS / 'l3-6-other-fmu-types.md', SOLVERS / 'l2-7-not-recommended.md', OPT / 'l1-12-stop-scale-start.md', SOLVERS / 'l3-11-parallel-gpu.md', SOLVERS / 'l3-5-fmu-embedded-solvers.md'):
            self.assertLessEqual(prose_chars(text(p)), 4000, p.name)


if __name__ == '__main__':
    unittest.main()
