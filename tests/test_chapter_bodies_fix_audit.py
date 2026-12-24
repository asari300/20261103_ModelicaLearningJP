"""S197・S198・S199 が直した 36 件の独立の監査（S200）。標準ライブラリと既存の src/Python の関数だけ、通信しない、omc・cargo を呼ばない。

どの項目も、先に再計算・記録のファイルで事実を決め、章の文がそれに合うことを見る。直す前の章に当てると落ちるもの（誤りの再現）と、
3 体の試験が文字列の一致だけを見ていた主張に再計算を結び付けるもの（守りの追加）がある。

誤りの再現（直す前は落ちる）:
- 36-A: 36 章「R を大きくすると電力量も逸脱も下がる」は、ヒステリシスの逸脱が R = 5 の 9.04 から R = 6 の 9.13 K h へ増える（data/capstone-sweep/r_sweep.csv）
- 33-A: 33 章「C = 9861 * 100.67 = 992718」は、書いた式の答えが 992707
- 04-A: 04 章「stream 変数は…（omc で確認）」に版が無い。04 章の「（03 章）」の参照先は 17 章
- 28-A: 28 章「この外気温」の指す先が無い。外気 5 ℃は必要な出力がちょうど半分の 1 点で、5.5 ℃では半幅が上限にほぼ届く
- 13-A: 演習 13 の前提「README に IBPSA の記述が無い」は、章が「見つからなかった」に直した後も残っていた。図解は時定数を最大 3 のままにしていた
- 18-A: 図のモジュールの Spoken Tutorial の行の「03・04・19」（19 章は今は版の年表）

守りの追加（再計算に結び付ける）:
- 03: 初期条件の不足は警告で start を使い、過剰で食い違うと失敗する（1.27.2 の記録 data/solver-extra-a/omc_init.csv が支え、1.28.0-dev でも全桁同じ）
- 23: 順序の入れ替えでモックの試験が落ちる（S198 の記録と、S200 が回し直した記録が同じ集合）
- 25: Jacobi 型で部分が厳密なら、1 刻みの係数は -1 に届かない（閉じた式）。陽 Euler の限界 2/lam は Jacobi 型だけ
- 32・36: 0.098 K 手前で止まる原因は条件つき積分（Kp = 0.2・Ki = 0.0005 の条件で。Kp = 0.5 なら届く）
- 33: 窓の限界と感度の幅を、乱数で引き直した値と合わせる
- 字数: 変えた章は直す前の字数を超えない
"""
import csv
import importlib.util
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/figures', 'src/Python/controls', 'src/Python/examples'):
    sys.path.insert(0, str(ROOT / sub))
import fig_fossee_map as fossee  # noqa: E402
import hvac_capstone as hvac  # noqa: E402

CH = ROOT / 'book/chapters'
DATA = ROOT / 'data/chapter-bodies-2026-12-fix-audit'


def text(path):
    return Path(path).read_text(encoding='utf-8')


def chapter(n):
    return text(next(CH.glob(f'{n:02d}-*.md')))


def rows(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:70]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:70]}')


def sweep(path):
    return {(float(r['resistance_k_per_kw']), r['controller']): (float(r['electric_kwh']), float(r['deviation_kh'])) for r in rows(path)}


class Sweep36(T):
    """36-A: R を大きくしても、ヒステリシスの逸脱は R = 5 から 6 で増える。"""

    def test_hysteresis_deviation_rises_from_5_to_6_in_the_recorded_sweep(self):
        s = sweep(ROOT / 'data/capstone-sweep/r_sweep.csv')
        grid = (2.0, 2.5, 3.0, 4.0, 5.0, 6.0)
        for c in ('pid', 'hysteresis', 'mpc'):
            e = [s[(r, c)][0] for r in grid]
            self.assertTrue(all(b < a for a, b in zip(e, e[1:])), f'{c} の電力量は下がり続ける')
        for c in ('pid', 'mpc'):
            d = [s[(r, c)][1] for r in grid]
            self.assertTrue(all(b < a for a, b in zip(d, d[1:])), f'{c} の逸脱は下がり続ける')
        d = [s[(r, 'hysteresis')][1] for r in grid]
        self.assertTrue(all(b < a for a, b in zip(d[:5], d[1:5])))
        self.assertGreater(d[5], d[4])                           # 9.04 -> 9.13

    def test_the_module_gives_the_same_two_numbers(self):
        d5 = sum(r['deviation_kh'] for r in hvac.simulate('hysteresis', 5.0))
        d6 = sum(r['deviation_kh'] for r in hvac.simulate('hysteresis', 6.0))
        self.assertEqual((f'{d5:.2f}', f'{d6:.2f}'), ('9.04', '9.13'))

    def test_an_independent_room_gives_them_too(self):
        f = sweep(DATA / 'r_sweep_fine.csv')
        ref = sweep(ROOT / 'data/capstone-sweep/r_sweep.csv')
        self.assertGreater(f[(6.0, 'hysteresis')][1], f[(5.0, 'hysteresis')][1])
        for c in ('pid', 'hysteresis', 'mpc'):
            for r in (3.0, 4.0, 6.0):                            # 自作の部屋が章の関数と一致する
                self.assertAlmostEqual(f[(r, c)][1], ref[(r, c)][1], places=2)

    def test_mpc_deviation_is_the_smallest_from_r_2_1_up(self):
        f = sweep(DATA / 'r_sweep_fine.csv')
        for r in (2.1, 2.2, 2.3, 2.4, 2.5, 3.0, 4.0, 5.0, 5.5, 6.0, 8.0, 10.0, 12.0):
            self.assertLess(f[(r, 'mpc')][1], min(f[(r, 'pid')][1], f[(r, 'hysteresis')][1]), r)
        self.assertGreater(f[(2.0, 'mpc')][1], f[(2.0, 'hysteresis')][1])        # R = 2 では最小でない

    def test_the_chapter_says_where_the_deviation_does_not_fall(self):
        ch = chapter(36)
        line = next(l for l in ch.splitlines() if l.startswith('横軸は 24 h の電力量'))
        self.assertIn('9.04 → 9.13', line)
        self.assertNotIn('電力量も逸脱も下がり', line)
        self.assertNotIn('左下へ動き', ch)
        summary = next(l for l in ch.splitlines() if l.startswith('- R を 2〜6 K/kW'))
        self.assertNotIn('電力量も逸脱も下がる', summary)
        self.assertIn('ヒステリシス', summary)
        self.assertNotIn('電力量も逸脱も下がる', text(ROOT / 'book/figures/explainers/ch36-capstone-sweep.src.html'))


class Arithmetic33(T):
    """33-A: 手計算の式の答えが式と合う。窓の限界と感度の幅は乱数で引き直した値と合う。"""

    def test_the_written_product_is_the_product(self):
        g = 1500 / (19.90 - 5)
        for path in (CH / '33-validation.md', ROOT / 'book/exercises/33-validation.md'):
            m = re.search(r'C = 9861 \* (\d+(?:\.\d+)?|G) = (\d+)', text(path))
            self.assertTrue(m, path.name)
            factor = g if m.group(1) == 'G' else float(m.group(1))
            self.assertEqual(int(m.group(2)), round(9861 * factor), path.name)    # 書いた式の答えが式と合う（丸めた 100.67 では 992707）
        self.assertEqual(round(9861 * 100.67), 992707)
        self.assertEqual(round(9861 * g), 992718)

    def test_window_limit_by_random_noise_agrees_with_the_closed_form(self):
        mc = {float(r['noise_half_width_k']): (int(r['best_window_s']), float(r['min_rms_error_percent'])) for r in rows(DATA / 'window_limit_mc.csv')}
        closed = {float(r['noise_half_width_k']): (int(r['best_window_s']), float(r['min_total_error_percent']))
                  for r in rows(ROOT / 'data/chapter-bodies-2026-12-c/window_limit_by_noise.csv')}
        for half, (w, pct) in mc.items():
            self.assertLessEqual(abs(w - closed[half][0]), 150, half)
            self.assertLess(abs(pct - closed[half][1]), 0.2, half)
        self.assertTrue(10.0 < mc[0.2][1] < 10.5 and mc[0.2][0] == 1500)

    def test_the_95_percent_range_is_inside_the_worst_sum(self):
        for r in rows(DATA / 'gain_interval_seeds.csv'):
            self.assertTrue(0.899 < float(r['low_both']) < 0.902 and 1.099 < float(r['high_both']) < 1.103, r['seed'])
            self.assertTrue(0.8820 < float(r['min_both']) and float(r['max_both']) < 1.1225, r['seed'])   # 両端 0.8824〜1.1224
            self.assertTrue(0.904 < float(r['low_temp_only']) < 0.906, r['seed'])    # 温度差だけなら 0.905〜1.095
        self.assertIn('0.900〜1.099', chapter(33))
        self.assertIn('最悪の和 ±0.12', chapter(33))


class Stream04(T):
    """04-A: stream 変数は 3 端子の接続集合でも式を足さない。版を書く。参照先は 17 章。"""

    def test_three_connectors_record(self):
        r = {x['model']: {k: int(v) for k, v in x.items() if k != 'model'} for x in rows(DATA / 'stream_three.csv')}
        self.assertEqual(r['Three1']['equations_total'], 6)
        self.assertEqual(r['Three2']['equations_total'] - r['Three1']['equations_total'], 3)   # 部品の自分の c.h の式 3 本だけ
        self.assertEqual(r['Three2']['connect_equations'], r['Three1']['connect_equations'])
        self.assertEqual(r['Three2In']['equations_total'], r['Three2']['equations_total'] + 1)  # inStream は式でなく式の中の値
        out = text(DATA / 'stream_three.txt')
        self.assertIn('globally balanced with 9 equation(s) and variable(s)', out)
        self.assertIn('globally balanced with 6 equation(s) and variable(s)', out)
        self.assertIn('v1.28.0-dev', text(DATA / 'provenance.md'))

    def test_the_chapter_names_the_version_it_ran(self):
        line = next(l for l in chapter(4).splitlines() if '足しません' in l)
        self.assertIn('omc 1.28.0-dev で確認', line)
        self.assertNotIn('（omc で確認）', line)

    def test_the_cross_reference_points_to_the_chapter_that_has_the_difference(self):
        line = next(l for l in chapter(4).splitlines() if 'Fluid/Interfaces.mo' in l)
        self.assertIn('（17 章）', line)
        self.assertIn('Fluid/Interfaces.mo', chapter(17))


class Outdoor28(T):
    """28-A: 0.0075 K は外気 5 ℃の 1 点の値。"""

    def test_half_spread_is_half_the_bound_only_where_up_and_down_steps_are_equal(self):
        r = {(int(x['step_s']), float(x['outdoor_c'])): float(x['observed_half_spread_k']) for x in rows(DATA / 'mpc_swing_other_outdoor.csv')}
        self.assertAlmostEqual(r[(10, 5.0)], 0.0075, places=4)
        self.assertAlmostEqual(r[(60, 5.0)], 0.0453, places=4)
        for tout in (5.5, 6.0, 7.0, 19.0):
            self.assertGreater(r[(10, tout)], 0.0138)                      # 上限 0.015 K にほぼ届く
            self.assertLessEqual(r[(10, tout)], 0.015 + 1e-9)
            self.assertLessEqual(r[(60, tout)], 0.090 + 1e-9)

        def up(tout):
            return 10 / 1e6 * (3000 - 100 * (20 - tout))

        def down(tout):
            return 10 / 1e6 * 100 * (20 - tout)
        self.assertAlmostEqual(up(5.0), down(5.0))                         # 昇温と降温の 1 刻みの大きさがどちらも 0.015 K
        self.assertNotAlmostEqual(up(5.5), down(5.5), places=4)

    def test_the_chapter_names_the_outdoor_temperature(self):
        ch = chapter(28)
        self.assertIn('外気 5 °C の実測は半分の 0.0075 K', ch)
        self.assertIn('外気 5 °C ではほぼ毎刻み切り替える', ch)
        self.assertNotIn('この外気温の実測', ch)


class Aixlib13(T):
    """13-A: 演習 13 の前提と図解が、章の「見つからなかった」「時定数は最大 4」に合う。"""

    def test_exercise_and_explainer_follow_the_chapter(self):
        self.assertIn('IBPSA の記述は見つからなかった', chapter(13))
        ex = text(ROOT / 'book/exercises/13-aixlib.md')
        self.assertNotIn('IBPSA の記述が無い', ex)
        self.assertIn('見つからなかった', ex)
        src = text(ROOT / 'book/figures/explainers/ch13-aixlib-order-and-uses.src.html')
        self.assertNotIn('時定数は最大 3</td>', src)
        self.assertIn('時定数は最大 4</td>', src)


class Fossee18(T):
    """18-A: Spoken Tutorial の最も近い章に、19 章（今は版の年表）を含めない。"""

    def test_resources_do_not_point_to_chapter_19(self):
        spoken = next(r for r in fossee.RESOURCES if r[0] == 'spoken')
        self.assertEqual(spoken[-1], '03・04')
        csv_text = text(ROOT / 'data/fossee-map/resources.csv')
        self.assertIn('要旨のみ,03・04,', csv_text)
        self.assertNotIn('03・04・19', csv_text)


class RecordedInference(T):
    """03・23・25・32: 3 体の試験が文字列だけを見ていた主張を、記録と再計算に結び付ける。"""

    def test_03_initial_conditions_in_the_1_27_2_record(self):
        init = {r['model']: r for r in rows(ROOT / 'data/solver-extra-a/omc_init.csv') if not r['flags'] and not r['override']}
        self.assertIn('not_fully_specified', init['NoInit']['build_warnings'])
        self.assertEqual((init['NoInit']['initialized'], init['NoInit']['time0']), ('yes', 'y=3;der(y)=-5'))    # start の 3 が使われる
        self.assertEqual(init['Over']['initialized'], 'no')
        self.assertIn('over_specified', init['Over']['build_warnings'])
        self.assertIn('OpenModelica 1.27.2', text(ROOT / 'data/solver-extra-a/provenance.json'))
        # 1.28.0-dev の再実行も全桁同じ
        self.assertEqual(text(ROOT / 'data/solver-extra-a/omc_init.csv'), text(ROOT / 'data/omc-version-drift-2026-12/solver-extra-a/omc_init.csv'))
        para = next(l for l in chapter(3).splitlines() if '初期条件が要り' in l)
        for w in ('足りないと OpenModelica は警告を出して', '食い違うと初期化が失敗します'):
            self.assertIn(w, para)

    def test_23_both_swaps_are_caught_and_the_two_records_agree(self):
        def load(p):
            return {r['id']: (set(filter(None, r['failed_tests'].split(';'))), set(filter(None, r['passed_tests'].split(';')))) for r in rows(p)}
        a = load(ROOT / 'data/chapter-bodies-2026-12-b/rust_order_mutation.csv')
        b = load(DATA / 'rust_order_mutation_rerun.csv')
        self.assertEqual(a, b)
        self.assertEqual(b['base'][0], set())
        self.assertEqual(len(b['base'][1]), 7)
        self.assertEqual(b['M1'][0], {'success_terminates_then_frees'})
        self.assertEqual(len(b['M2'][0]), 4)
        src = ''.join(text(p) for p in (ROOT / 'src/Rust/fmi-feedthrough/tests').glob('*.rs'))
        for name in b['M1'][0] | b['M2'][0]:
            self.assertIn(f'fn {name}()', src)
        self.assertIn('cargo 1.99.1', text(DATA / 'provenance.md'))
        self.assertIn('入れ替えるとモックの試験が落ちる（手元で実行）', chapter(23))

    def test_25_exact_jacobi_factor_never_reaches_minus_one(self):
        lam = 100.0 * (1 / 1e6 + 1 / 4e6)
        t = {int(r['H_s']): r for r in rows(DATA / 'cosim_closed_form.csv')}
        for h, r in t.items():
            self.assertAlmostEqual(float(r['jacobi_exact_simulated']), float(r['jacobi_exact_closed_form']), places=6)
            if h <= 200000:
                self.assertGreater(float(r['jacobi_exact_closed_form']), -1.0)
            self.assertAlmostEqual(float(r['jacobi_euler_1_minus_lam_H']), 1 - lam * h, places=5)
        self.assertAlmostEqual(float(t[16000]['jacobi_exact_closed_form']), -0.1278, places=4)
        self.assertAlmostEqual(float(t[24000]['jacobi_exact_closed_form']), -0.3605, places=4)
        self.assertAlmostEqual(float(t[16000]['jacobi_euler_1_minus_lam_H']), -1.0)             # 2/lam = 16000 s
        self.assertAlmostEqual(float(t[16000]['gauss_seidel_euler_closed_form']), -0.36, places=2)   # Gauss-Seidel 型では限界に達しない
        self.assertIn('-1 に届かず（16000 s で -0.128、24000 s で -0.36）', chapter(25))

    def test_32_the_stop_below_the_limit_is_the_conditional_integral(self):
        r = {(float(x['kp']), float(x['ki']), float(x['step_s'])): x for x in rows(DATA / 'closed_loop_stop.csv')}
        base = r[(0.2, 0.0005, 10.0)]
        self.assertEqual((base['final_k'], base['final_power_w']), ('293.051902', '99.0190'))   # 記録の 293.051902 K
        self.assertLessEqual(float(base['shortfall_to_293_15_k']), float(base['max_shortfall_10_ki_e_dt_k']))
        for k in ((0.2, 0.00025, 10.0), (0.2, 0.0005, 5.0)):                                    # Ki か刻みを半分にすると上限に近づく
            self.assertLess(float(r[k]['shortfall_to_293_15_k']), float(base['shortfall_to_293_15_k']) / 2 + 0.001)
        self.assertEqual(float(r[(0.5, 0.0005, 10.0)]['shortfall_to_293_15_k']), 0.0)            # Kp*e だけで 1 を超えると届く
        last = rows(ROOT / 'data/thermal-native/thermal_closed_loop.csv')[-1]
        self.assertEqual(f"{float(last['next_temperature_K']):.6f}", base['final_k'])
        self.assertIn('Kp = 0.2、Ki = 0.0005', chapter(32))
        self.assertIn('0.098 K 手前で条件つき積分が止まる', chapter(32))


class CharacterCeiling(T):
    """字数: 変えた章は直す前（S199 の後）の字数を超えない。"""

    BEFORE = {4: 4000, 28: 5663, 33: 5736, 36: 7741}    # 04 章は B の上限 4000（直す前は 3997）

    def test_no_changed_chapter_grows(self):
        spec = importlib.util.spec_from_file_location('inventory', ROOT / 'doc/sessions/S047-book-plan/inventory.py')
        inv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(inv)
        now = {r['n']: r['字'] for r in inv.inventory()}
        for n, before in self.BEFORE.items():
            self.assertLessEqual(now[n], before, f'{n} 章: {now[n]} > {before}')


if __name__ == '__main__':
    unittest.main()
