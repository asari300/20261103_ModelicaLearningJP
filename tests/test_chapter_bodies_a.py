"""章 01〜12 の本文の説明を、書き手と別に確かめた監査（S197）が再現した誤りの直し。標準ライブラリだけ、通信しない、omc・cargo を呼ばない。

どの項目も、先に再計算・記録のファイル・コードの挙動で事実を決め、章の文がそれに合うことを見る（直す前はここが落ちた）。
omc の実行は一度だけ手元で行い、その出力を data/chapter-bodies-2026-12-a/principles.txt に残した（この試験はそれを読むだけ）。

- 1: 03 章「条件が足りないと初期値が決まらず、多いと矛盾します」。足りなくても警告つきで start が使われ、多くても食い違わなければ動く
- 2: 03 章「手元の omc でも 7 つの model で同じ」。counts.csv も CI の検査（verify_results.py）も 8 つ
- 3: 04 章「potential 変数（flow の無い変数）はつなぐと等しい」。stream 変数は flow が無くても等号の式を足さない
- 4: 06 章「redeclare が効かない」。replaceable の無い要素への redeclare は黙って効かないのでなく、エラー
- 5: 09 章「流量は過渡を経て運転点に近づく」。StaticPipe は貯めを持たず、記録の流量は 0 秒から一定。同じ章の 93 行と食い違う
- 6: 09 章「05 章の反復解法」。05 章に反復解法は無い。「f は層流か乱流かで決まる」は、乱流の中でも f は Re で変わる
- 7: 10 章「次は 11 章で壁の層や複数室」。11 章にその説明は無い。「帯から等距離」は帯の中心から
- 8: 11 章「室温 19.84〜22.00 ℃はヒステリシス 20〜22 ℃の範囲」は下端を 0.16 K 下回る。「流量が大きいほど運ぶ熱は増え」は dT 一定のとき。Re 2546 は遷移域の中
- 9: 12 章「この章の数値はすべて 11 章のモジュールの出力」。IBPSA の例の数値は omc の実行。許容差の向き、「派生は完結」の範囲
- 10: 01 章「どの順に解くか」は [51] の記録（手で解くか）より広い
- 11: 08 章の機械と電気の類推は 2 通り。表の「流れ」の行（力 = 電流）と、質量をインダクタンスとする類推（力 = 電圧）は別
- 12: 05 章「符号を変えながら増える: 増幅率の絶対値が 1 以上」。1 ちょうどでは増えない
- 字数: 章ごとに、上限を超えているか上限ぎりぎりの章は、直す前の値を超えない（B 4000・A 5000・C 3500）
"""
import csv
import importlib.util
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/examples', 'src/Python/figures'):
    sys.path.insert(0, str(ROOT / sub))
import fig_numerics as fn  # noqa: E402
import fig_pipe_flow as pf  # noqa: E402

DATA = ROOT / 'data/chapter-bodies-2026-12-a'


def text(path):
    return Path(path).read_text(encoding='utf-8')


def chapter(n):
    return text(next((ROOT / 'book/chapters').glob(f'{n:02d}-*.md')))


def line_with(body, needle):
    """needle を含む行をすべて返す（見つからなければ落とす）。"""
    found = [ln for ln in body.splitlines() if needle in ln]
    assert found, f'行が無い: {needle}'
    return found


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:70]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:70]}')


class OmcRecord(T):
    """記録（principles.txt）自体が、章の直しの根拠になる事実を含んでいる。"""

    @classmethod
    def setUpClass(cls):
        cls.log = text(DATA / 'principles.txt')

    def test_omc_version_is_recorded(self):
        self.assertIn('v1.28.0-dev.beta.2', self.log)

    def test_state_without_fixed_runs_with_a_warning_and_uses_start(self):
        self.assertIn("fileNamePrefix = 'NoFixed'", self.log)
        self.assertIn('The initial conditions are not fully specified', self.log)
        self.assertIn('\n1.0\n', self.log)  # val(x, 0.0) = start

    def test_over_specified_but_consistent_runs_and_contradicting_fails(self):
        self.assertIn('The initial conditions are over specified', self.log)
        self.assertEqual(self.log.count('The simulation finished successfully'), 2)  # NoFixed と OverConsistent
        self.assertIn('0.36788056', self.log)  # x(1) = exp(-1) after OverConsistent
        self.assertIn('Simulation execution failed for model: OverInconsistent', self.log)
        self.assertIn('The initialization problem is inconsistent', self.log)

    def test_redeclare_of_a_non_replaceable_element_is_an_error(self):
        self.assertIn("Redeclaration with a new type requires 'Heat' to be replaceable", self.log)
        self.assertIn('Check of RedeclareNotReplaceable failed', self.log)

    def test_a_stream_variable_adds_no_equation_to_connect(self):
        counts = {m: int(n) for m, n in re.findall(r'Check of (\w+) completed successfully\.\nThe model is globally balanced with (\d+) equation', self.log)}
        # 自分の式: 端子 p と m に 1 本ずつ（両側で 2 本）+ connect の 2 本 = 4。stream の h は自分の式が 2 本増えただけ
        self.assertEqual(counts, {'NetWithoutStream': 4, 'NetWithStream': 6})
        own_h_equations = 2  # c.h = 5 と c.h = 6
        self.assertEqual(counts['NetWithStream'] - counts['NetWithoutStream'], own_h_equations)


class InitialConditions03(T):
    """1: 03 章の初期条件の文は、足りないとき・多いときの実際のふるまいに合う。"""

    def test_the_sentence_matches_the_record(self):
        para = line_with(chapter(3), '初期条件が要り')[0]
        self.assertNotIn('初期値が決まらず', para)
        self.assertNotIn('多いと矛盾します', para)
        for word in ('警告', 'start', '食い違', '失敗'):
            self.assertIn(word, para)

    def test_the_notebook_does_not_keep_the_old_sentence(self):
        self.assertNotIn('足りないと初期値が決まらず', text(ROOT / 'src/marimo/ch03_declaration_equation_count.py'))

    def test_it_agrees_with_the_exercise_and_the_deep_dive(self):
        self.assertIn('start` を fixed とみなして進む', text(ROOT / 'book/exercises/03.md'))
        self.assertIn('警告のうえで `start` の 3 が採用', text(ROOT / 'book/deep-dive/solvers/l1-9-initialization.md'))


class ModelCount03(T):
    """2: 手元の omc の checkModel と CI の記録は 8 つの model で同じ。"""

    def test_eight_models_agree(self):
        with (ROOT / 'data/modelica-results/counts.csv').open(newline='') as f:
            counts = list(csv.DictReader(f))
        with (ROOT / 'data/modelica-results/comparison.csv').open(newline='') as f:
            check_rows = [r for r in csv.DictReader(f) if r['item'].startswith('checkModel')]
        self.assertEqual(len(counts), 8)
        self.assertEqual(len(check_rows), 8)
        self.assertEqual({r['result'] for r in check_rows}, {'agree'})
        self.assertIn('ok < 8', text(ROOT / 'src/Modelica/verify_results.py'))  # CI も 8 件を見る

    def test_the_chapter_says_eight(self):
        ch = chapter(3)
        self.assertIn('8 つの model で同じ', ch)
        self.assertNotIn('7 つの model', ch)


class Potential04(T):
    """3: potential の定義は flow だけでなく stream も除く。"""

    def test_chapter_and_glossary_name_stream(self):
        self.assertIn('stream', line_with(chapter(4), '- potential 変数（')[0])
        self.assertIn('stream', line_with(text(ROOT / 'book/glossary.md'), '**potential 変数**')[0])

    def test_the_chapter_tells_that_stream_adds_no_connect_equation(self):
        ch = chapter(4)
        para = line_with(ch, '流れが逆向きになると')[0]
        self.assertIn('足しません', para)


class Redeclare06(T):
    def test_the_symptom_is_an_error(self):
        first = line_with(chapter(6), '- 症状: `redeclare`')[0]
        self.assertNotIn('効かない', first)
        self.assertIn('エラー', first)


class FluidCircuit09(T):
    @classmethod
    def setUpClass(cls):
        with (ROOT / 'data/modelica-results/FluidCircuit.csv').open(newline='') as f:
            rows = list(csv.reader(f))
        cls.flows = [float(r[1]) for r in rows[1:]]
        cls.ch = chapter(9)

    def test_the_recorded_flow_is_constant_from_time_zero(self):
        self.assertGreater(len(self.flows), 400)
        self.assertLess(max(self.flows) - min(self.flows), 1e-12)

    def test_the_chapter_has_no_transient_for_the_static_pipe(self):
        self.assertNotIn('過渡を経て', self.ch)
        self.assertNotIn('起動直後の流量はこれとは別の量。', self.ch)
        for line in line_with(self.ch, '配管は 1 本の StaticPipe'):
            self.assertIn('貯め', line)
            self.assertIn('0 秒から', line)

    def test_the_chapter_agrees_with_its_own_figure_note(self):
        self.assertIn('10 s の間 14.6235 kg/s のままです', self.ch)

    def test_the_prerequisite_is_not_an_iteration_the_05_chapter_lacks(self):
        self.assertNotIn('反復', chapter(5))
        self.assertNotIn('反復解法', line_with(self.ch, '前提は')[0])

    def test_f_changes_inside_the_turbulent_range_so_it_is_not_fixed_by_the_regime(self):
        f_low, f_high = pf.friction(1e4), pf.friction(3.72e5)
        self.assertGreater(f_low / f_high, 1.5)  # 0.0316 と 0.0179
        self.assertNotIn('層流か乱流かで決まります', self.ch)


class RoomControl10(T):
    def test_next_chapter_is_described_as_it_is(self):
        nxt = line_with(chapter(10), '次は [11 建物のモデル](11-buildings.md) で')[0]
        body11 = chapter(11).split('## 対象と位置づけ')[1].split('## 制約と出典')[0]
        for word in ('壁の層', '複数室'):
            self.assertTrue(word not in nxt or word in body11, word)  # 11 章の本文に無い話を、次の章の紹介にしない
        self.assertIn('熱輸送', nxt)

    def test_the_period_is_symmetric_exactly_when_both_steady_states_are_equally_far_from_the_band_centre(self):
        def durations(q, tout=278.15, c=1e6, g=100.0, lo=292.65, hi=293.65):
            tss_on = tout + q / g
            return c / g * math.log((tss_on - lo) / (tss_on - hi)), c / g * math.log((hi - tout) / (lo - tout))
        on, off = durations(3000.0)  # 308.15 K と 278.15 K は、中心 293.15 K から 15 K ずつ
        self.assertAlmostEqual(on, off, places=9)
        on, off = durations(2000.0)  # 298.15 K と 278.15 K は、中心から 5 K と 15 K。帯の幅は同じでも非対称
        self.assertGreater(on / off, 2.9)
        self.assertIn('帯の中心から等距離', chapter(10))


class Buildings11(T):
    def test_the_minimum_room_temperature_is_below_the_hysteresis_band(self):
        readme = text(ROOT / 'src/Modelica/external/README.md')
        self.assertIn('室温 19.84〜22.00 ℃', readme)
        self.assertIn('20〜22 ℃のヒステリシス', readme)
        self.assertLess(19.84, 20.0)
        row = line_with(chapter(11), '| 室温 | 19.84〜22.00 ℃ |')[0]
        self.assertIn('下回', row)
        self.assertNotIn('ヒステリシスの範囲', row)

    def test_carried_heat_grows_with_flow_only_at_a_fixed_dT(self):
        cp, load = 4184.0, 700.0
        carried = [m * cp * (load / (m * cp)) for m in (0.0167, 0.0334, 0.0668)]  # 同じ熱需要なら dT が縮み、運ぶ熱は同じ
        self.assertLess(max(carried) - min(carried), 1e-9)
        sentence = line_with(chapter(11), '運ぶ熱は増え')[0]
        self.assertTrue('同じ dT' in sentence or 'dT が同じ' in sentence or 'dT 一定' in sentence, sentence[:60])

    def test_re_2546_is_inside_the_transition_range_not_near_it(self):
        re_01 = 4 * 0.1 / (math.pi * pf.D * pf.MU)
        self.assertTrue(2300.0 < re_01 < 4000.0, re_01)
        self.assertIn('2300〜4000 の遷移域', chapter(9))
        row = line_with(chapter(11), '2546 は 09 章の遷移域')[0]
        self.assertNotIn('遷移域に近い', row)
        self.assertIn('遷移域の中', row)


class Ibpsa12(T):
    def test_the_example_numbers_come_from_an_omc_run_not_from_the_figure_module(self):
        for csv_file in (ROOT / 'data/pipe-heat-transport').glob('*.csv'):
            self.assertNotIn('360.64', text(csv_file))
        self.assertIn('360.6438', text(ROOT / 'src/Modelica/external/README.md'))
        self.assertNotIn('この章の数値はすべて', chapter(12))

    def test_a_smaller_tolerance_detects_more_differences(self):
        differences = (0.0038, 0.072, 0.285)  # 0.38 %（熱流）、t = tau の差、全時刻の最大差
        counts = [sum(d > eps for d in differences) for eps in (0.5, 0.1, 0.05, 0.01, 0.001)]
        self.assertEqual(counts, sorted(counts))  # 許容差を下げるほど、検出できる違いは増える（単調）
        ch = chapter(12)
        self.assertNotIn('許容差を動かしたとき', ch)
        self.assertIn('許容差を下げたとき', ch)

    def test_the_self_contained_claim_is_scoped_to_what_was_read(self):
        ch = chapter(12)
        self.assertIn('全文は読んでいない', ch)  # 要旨のみ、PlugFlowPipe 1 つ
        item = line_with(ch, '下の表ではどの派生にも無かった')[0]
        self.assertIn('表の範囲では', item)


class Spec01(T):
    def test_the_sentence_does_not_go_beyond_the_note_on_51(self):
        ch = chapter(1)
        self.assertIn('どの変数を手で解くか', line_with(ch, '- [51]')[0])
        self.assertNotIn('どの順に', ch)


class Analogy08(T):
    """表の「流れ」の行は力を電流に当てた対応（質量は静電容量）。質量をインダクタンスとする類推は、力を電圧に当てた別の対応。"""

    def test_both_mappings_reproduce_the_spring_mass_solution(self):
        m, k, d, dt, steps = 1.0, 1.0, 0.1, 1e-3, 20000

        def spring():  # 変位 x と速度 v
            x, v, out = 1.0, 0.0, []
            for _ in range(steps):
                v += dt * (-k * x - d * v) / m
                x += dt * v
                out.append((x, v))
            return out

        def parallel_rlc():  # 力 = 電流: 並列 RLC。節点電圧 u、インダクタ電流 iL。C = m、R = 1/d、L = 1/k（質量は静電容量）
            c, r, l = m, 1.0 / d, 1.0 / k
            u, il, out = 0.0, k * 1.0, []
            for _ in range(steps):
                u += dt * (-u / r - il) / c
                il += dt * u / l
                out.append((il / k, u))
            return out

        def series_rlc():  # 力 = 電圧: 直列 RLC。電荷 q、電流 i。L = m、R = d、C = 1/k（質量はインダクタンス）
            l, r, c = m, d, 1.0 / k
            q, i, out = 1.0, 0.0, []
            for _ in range(steps):
                i += dt * (-r * i - q / c) / l
                q += dt * i
                out.append((q, i))
            return out
        ref = spring()
        for other in (parallel_rlc(), series_rlc()):
            self.assertLess(max(abs(a - b) + abs(c - e) for (a, c), (b, e) in zip(ref, other)), 1e-9)
        ch = chapter(8)
        self.assertIn('力を電圧', ch)
        self.assertIn('力を電流', ch)


class Stability05(T):
    def test_an_amplification_of_exactly_one_does_not_grow(self):
        steps, magnitude = fn.stiff_run(0.002)
        self.assertEqual(steps, 15)
        self.assertAlmostEqual(magnitude, 1.0, places=9)  # 限界。増えるのは 1 を超えたとき
        bullet = line_with(chapter(5), '- 刻みを大きくすると値が符号を変え')[0]
        self.assertNotIn('1 以上です', bullet)
        self.assertIn('1 を超え', bullet)


class CharacterCeiling(T):
    """字数: 上限（B 4000・A 5000・C 3500）を超えている章・上限ちょうどの章は、直す前の値を超えない。上限の内側の章は上限を超えない。"""

    BEFORE = {1: 4264, 2: 3482, 3: 3995, 4: 3997, 5: 5933, 6: 3500, 7: 3499, 8: 6511, 9: 4948, 10: 3490, 11: 6102, 12: 6656}
    LIMIT = {1: 3500, 2: 3500, 3: 4000, 4: 4000, 5: 4000, 6: 3500, 7: 3500, 8: 4000, 9: 5000, 10: 5000, 11: 5000, 12: 5000}

    def test_no_chapter_grows_past_its_ceiling(self):
        spec = importlib.util.spec_from_file_location('inventory', ROOT / 'doc/sessions/S047-book-plan/inventory.py')
        inv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(inv)
        now = {r['n']: r['字'] for r in inv.inventory()}
        ceiling = {n: self.BEFORE[n] if self.BEFORE[n] >= self.LIMIT[n] else self.LIMIT[n] for n in self.BEFORE}
        grown = {n: (ceiling[n], now[n]) for n in ceiling if now[n] > ceiling[n]}
        self.assertEqual(grown, {})


if __name__ == '__main__':
    unittest.main()
