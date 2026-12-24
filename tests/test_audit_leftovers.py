"""2026-12-23〜25 の監査が「担当の外・字数・判断待ち」で直さずに残した食い違いの片付け（S214）の試験。
標準ライブラリと既存の src/Python の関数だけ、通信しない、omc・marimo を呼ばない。
ページ・演習・ノート・図解のソースを文字列として読み、「古い言い方が無い」「条件の語がある」「字数が上限を超えない」を確かめる。
記録は data/audit-leftovers-2026-12/（src/Python/figures/audit_leftovers_records.py が書く）で、ここでは再計算と照らす。

直した食い違い（どれも、確かめたうえで、古い側を直した）:

- 05 章と演習 05: 局所誤差が 5/dt 回積み上がるという単純な和（約 5dt/2）は上限の見積もりで、減衰するので実際の最大は dt/(2e)（約 1/14）。L1-4 とノートは直っていた
- 16 章とノート: 表の VCLib の CI 欄「未実行」は、CI に足していないという意味で、手元の読み込みは失敗した（S111。15・17 章）
- 最適化 L2-11 と演習: 「（この表では測っていません）」は、N ごとの中央値の守る率と最悪の費用が表に無い、の意味
- 最適化の演習 L1-13-1: d ≈ 2(1 - r1) は近似式で、37 点の実際の d は本文のとおり少し小さい
- ch11 ノート・図解、ch33 図解、L2-9 のノート: 「同じ dT なら」「この雑音では」「区間をまとめて足し・外す回数」の条件
- 最適化 L3-1: 従属の言い方に版。L3-3: 1.28.0-dev の感度は a より後のパラメータで 0 か別の変数
- ソルバー L3-5: 巻き戻す陰的な連成や可変刻みは、どちらも巻き戻しを要する場合。L2-2: 試行 10 の係数の変化に許容誤差の尺度が混じる
- 最適化 L1-14: J を合わせた MPC の実験の記録（data/audit-leftovers-2026-12/）
"""
import csv
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/figures', 'tests'):
    sys.path.insert(0, str(ROOT / sub))

import audit_leftovers_records as rec  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

DATA = ROOT / 'data/audit-leftovers-2026-12'
BOOK = ROOT / 'book'
DD = BOOK / 'deep-dive'
NB = ROOT / 'src/marimo'
EX = BOOK / 'figures/explainers'


def read(path):
    return Path(path).read_text(encoding='utf-8')


def chapter_chars(n):
    spec = importlib.util.spec_from_file_location('inventory', ROOT / 'doc/sessions/S047-book-plan/inventory.py')
    inv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inv)
    return {r['n']: r['字'] for r in inv.inventory()}[n]


def line_with(text, needle):
    lines = [l for l in text.splitlines() if needle in l]
    assert lines, needle
    return lines[0]


class T(unittest.TestCase):
    def gone(self, text, *olds):
        for old in olds:
            self.assertNotIn(old, text, f'残っている: {old}')

    def need(self, text, *news):
        for new in news:
            self.assertIn(new, text, f'無い: {new}')


class Item1Euler(T):
    def test_chapter_05_says_the_plain_sum_is_an_upper_estimate(self):
        line = line_with(read(BOOK / 'chapters/05-numerics.md'), '大域誤差**）は')
        self.gone(line, '5 s の間に 5/dt 回積み上がるため、全体では dt^1 になります')
        self.need(line, '単純な和の約 5dt/2 は上限の見積もり', '約 1/14', '大域誤差が dt^1 になる点は同じです')

    def test_chapter_05_does_not_grow(self):
        self.assertLessEqual(chapter_chars(5), 5932)    # 上限 4000 を超えている章。直す前の値

    def test_exercise_05_answer_follows(self):
        line = line_with(read(BOOK / 'exercises/05.md'), '評価基準: 局所誤差')
        self.gone(line, '5/dt 回積み上がって dt^1 になると述べている')
        self.need(line, '上限の見積もり', 'dt/(2e)')

    def test_the_ratio_is_about_one_over_fourteen(self):
        import math
        self.assertAlmostEqual(1 / (5 * math.e), 1 / 13.59, places=3)


class Item2Vclib(T):
    def test_chapter_16_note_says_vclib_was_not_added_and_failed_to_load(self):
        text = read(BOOK / 'chapters/16-library-comparison.md')
        line = line_with(text, '表の「未実行」の IBPSA と AixLib')
        self.need(line, 'VCLib', 'S111', '15-vclib.md')
        self.need(line, '手元の読み込みは失敗')
        self.need(line_with(text, '| VCLib（X-HD） |'), '未実行')

    def test_chapter_16_does_not_grow(self):
        self.assertLessEqual(chapter_chars(16), 4518)    # 直す前の値

    def test_notebook_16_slide_4(self):
        self.need(read(NB / 'ch16_library_selection_matrix.py'), 'VCLib も CI に足しておらず、手元の読み込みは失敗した（S111）')


class Item3L211(T):
    PAGE = DD / 'optimization/l2-11-uncertain-opt.md'

    def test_parenthesis_points_to_what_is_not_measured(self):
        line = line_with(read(self.PAGE), '基準を守る率や最悪の費用は')
        self.gone(line, '（この表では測っていません）')
        self.need(line, 'N ごとの中央値は、この表の列に無く測っていません', '43 % は上限 4.5 kW の 1 点の値')

    def test_exercise_answer_follows(self):
        text = read(DD / 'optimization/exercises/l2.md')
        self.gone(text, '（本文は測っていないと書く）')
        self.need(text, 'N ごとの中央値は本文の表に無く、測っていない')

    def test_the_43_percent_is_one_point_of_the_cap_curve(self):
        rows = {float(r['cap_kw']): r for r in csv.DictReader((ROOT / 'data/deep-dive-bodies-2026-12-o2/l2_11_cap_loss.csv').open(encoding='utf-8'))}
        self.assertAlmostEqual(float(rows[4.5]['within_pct']), 42.55, places=2)

    def test_page_within_limit(self):
        self.assertLessEqual(prose_chars(read(self.PAGE)), 4000)


class Item4L113(T):
    def test_question_names_the_approximation_and_answer_says_the_actual_d_is_smaller(self):
        text = read(DD / 'optimization/exercises/l1.md')
        q = text.split('### 問 L1-13-1（手計算）')[1].split('### 問 L1-13-2')[0]
        a = text.split('### 答 L1-13-1')[1].split('### 答 L1-13-2')[0]
        self.need(q, '近似式 `d ≈ 2(1 - r1)` で')
        self.need(a, '近似式では', '37 点の実際の `d` は、本文のとおり近似式の値より小さく')


class Item5S211(T):
    def test_ch11_notebook_conditions_q_on_dt(self):
        text = read(NB / 'ch11_pipe_heat_transport.py')
        self.gone(text, '    Q は m_dot に比例し、tau は反比例する。')
        self.need(text, 'dT が同じなら Q は m_dot に比例し、tau は反比例する', '熱は dT が同じなら質量流量 m_dot で')

    def test_ch11_explainer_conditions_q_on_dt(self):
        for name in ('ch11-pipe-heat-transport.src.html', 'ch11-pipe-heat-transport.html'):
            text = read(EX / name)
            self.gone(text, '<figcaption><span class="fig-n"></span>Q は m_dot に比例し')
            self.need(text, 'dT が同じなら Q は m_dot に比例し')

    def test_l29_notebook_round_count_has_its_condition(self):
        text = read(NB / 'dd_optimization_feasible_integer.py')
        self.need(text, '超過した区間をまとめて足し、負の乗数の区間をまとめて外した場合で、1 区間ずつにすると増える')

    def test_ch33_explainer_names_the_noise(self):
        for name in ('ch33-identification.src.html', 'ch33-identification.html'):
            text = read(EX / name)
            self.gone(text, '<figcaption><span class="fig-n"></span>窓が短いと雑音が、長いと損失の無視による偏りが効く。合計が最小なのは 1500 s の 10.2 %。')
            self.need(text, 'この雑音（±0.2 K）では、合計が最小なのは 1500 s の 10.2 %')


class Item6L3Pages(T):
    L31 = DD / 'optimization/l3-1-omc-override-sweep.md'
    L33 = DD / 'optimization/l3-3-omc-forward-sensitivity.md'

    def test_l3_1_dependent_parameter_line_has_the_versions(self):
        line = line_with(read(self.L31), '- 従属するパラメータを直接指定する')
        self.need(line, '1.27.2', '1.28.0-dev.beta.2 の 17 通り')

    def test_l3_1_does_not_grow(self):
        self.assertLessEqual(prose_chars(read(self.L31)), 4000)

    def test_l3_3_sensitivity_zero_is_not_only_g(self):
        text = read(self.L33)
        line = line_with(text, '感度が付くパラメータは、`a` と `g` だけでした')
        self.gone(line, '`g` の感度の値はすべて 0 で、1.27.2 は【未確認】です')
        self.need(line, '最初のパラメータ `a` より後のパラメータの感度は、0 になるか別の変数に出ました', '`g` の値はすべて 0', '1.27.2 は【未確認】')

    def test_l3_3_record_shows_it(self):
        rows = list(csv.DictReader((ROOT / 'data/deep-dive-l3-fix-audit-2026-12/sens_variants_omc128.csv').open(encoding='utf-8')))
        v = {(r['variant'], r['parameter'], r['output']): float(r['last_value']) for r in rows}
        self.assertEqual(v[('with_g_p15', 'g', 'y_g')], 0.0)
        self.assertEqual(v[('with_g_p15', 'p', 'y_p')], 0.0)
        self.assertEqual(v[('with_g_p15', 'p', 'y_g')], 1.0)

    def test_l3_3_does_not_grow(self):
        self.assertLessEqual(prose_chars(read(self.L33)), 3998)


class Item7and8Solvers(T):
    L35 = DD / 'solvers/l3-5-fmu-embedded-solvers.md'
    L22 = DD / 'solvers/l2-2-dormand-prince.md'

    def test_l3_5_rollback_reads_one_way(self):
        line = line_with(read(self.L35), '`canGetAndSetFMUstate="false"` なので')
        self.need(line, '巻き戻す陰的な連成や可変刻みは使えません（どちらも巻き戻しを要する場合）')

    def test_l3_5_does_not_grow(self):
        self.assertLessEqual(prose_chars(read(self.L35)), 3999)

    def test_l2_2_trial_10_has_two_causes(self):
        text = read(self.L22)
        self.gone(text, '誤差の係数が変わっていました。')
        self.need(text, '誤差の見積もりが 8.1 倍に、許容誤差の尺度が 2.0 倍になったためです')

    def test_l2_2_trial_10_record(self):
        rows = list(csv.DictReader((ROOT / 'data/deep-dive-l2-fix-audit-2026-12/l22_trial10_split.csv').open(encoding='utf-8')))
        a, b = rows
        self.assertAlmostEqual(float(b['estimate']) / float(a['estimate']), 8.1, places=1)
        self.assertAlmostEqual(float(b['tolerance_scale']) / float(a['tolerance_scale']), 2.0, places=1)
        self.assertAlmostEqual(float(b['norm']) / float(a['norm']), 4.0, places=1)

    def test_l2_2_does_not_grow(self):
        self.assertLessEqual(prose_chars(read(self.L22)), 3998)


class Item9MatchedMpc(T):
    def rows(self):
        return {r['policy']: r for r in csv.DictReader((DATA / 'mpc_j_matched.csv').open(encoding='utf-8'))}

    def test_record_matches_a_recomputation(self):
        r = self.rows()
        for n in (2, 4, 8):
            self.assertAlmostEqual(float(r[f'matched_mpc_n{n}']['J_yen']), rec.mpc_j_day(n), places=3)
        self.assertAlmostEqual(float(r['dp_table_policy']['J_yen']), rec.dp_policy_j(), places=3)

    def test_the_page_numbers(self):
        r = self.rows()
        self.assertEqual(round(float(r['dp_table_policy']['J_yen'])), 1090)
        self.assertEqual(round(float(r['one_step_mpc_w0.002']['J_yen'])), 1215)
        j = {n: float(r[f'matched_mpc_n{n}']['J_yen']) for n in (1, 2, 4, 8, 24)}
        self.assertAlmostEqual(j[8], 1080.84, places=2)
        self.assertEqual(j[8], j[24])
        self.assertGreater(j[1], j[2])
        self.assertGreater(j[2], j[4])
        self.assertGreater(j[4], j[8])

    def test_matched_objective_removes_the_gap(self):
        r = self.rows()
        self.assertLess(float(r['matched_mpc_n8']['J_yen']), float(r['dp_table_policy']['J_yen']))


if __name__ == '__main__':
    unittest.main()
