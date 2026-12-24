"""入口と参照のページ（用語集・目次・掘り下げの入口・付録）の監査（S210）。標準ライブラリだけ、通信も omc も使わない。

用語集は章と掘り下げ資料の定義の写しなので、章・資料が直った後も古い言い方や、条件の落ちた言い方が残りやすい。
ここでは、(1) 現在のページが条件を書いていること（根拠）、(2) 用語集と入口の写しに古い言い方が無く、条件の語があること、
(3) 数値で再現できるものは数値で、を確かめる。
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / 'book'
DD = BOOK / 'deep-dive'


def text(path):
    return Path(path).read_text(encoding='utf-8')


def entry(prefix, cite=''):
    """用語集の `- **<prefix>` で始まる 1 項目（1 行）。同じ見出しが 2 つあるときは cite（出どころの文字）で選ぶ。"""
    lines = [l for l in text(BOOK / 'glossary.md').splitlines() if l.startswith('- **' + prefix) and cite in l]
    assert len(lines) == 1, (prefix, cite, len(lines))
    return lines[0]


def page(rel):
    return text(DD / rel)


class PagesNowSayTheCondition(unittest.TestCase):
    """根拠: 写しの元のページが、条件を今は書いている。ページ側が変わったらここで気づく。"""

    def test_sources(self):
        self.assertIn('減衰する解 `y\' = -y`（`atol` は 0）でも相対誤差は走る長さに比例し', page('solvers/l1-6-step-control.md'))
        self.assertIn('版をまたぐ保証は `random()` の系列だけ', page('optimization/l1-1-sweep-and-doe.md'))
        self.assertIn('推定の共分散は `σ²(Jᵀ J)⁻¹`', page('optimization/l1-3-identification.md'))
        self.assertIn('漸化式に `T_k`、勾配に `λ_{k+1}` を使うと、離散の随伴と同じ式になり、差は 0', page('optimization/l2-3-adjoint.md'))
        self.assertIn('ソースでは `fmi2DoStep` が入力を 1 階微分で外挿します', page('solvers/l3-7-master-algorithm.md'))
        self.assertIn('窓の中のモデルの雑音を、フィルタと同じ大きさにしたときだけ', page('optimization/l2-13-state-estimation.md'))
        self.assertIn('近いヤコビアンなら近似でも収束しますが、遅くなります', page('solvers/l2-5-implicit-newton.md'))
        self.assertIn('ζ = 1` 以外の最大の絶対値', page('solvers/l2-4-multistep.md'))
        self.assertIn('| omc の CS（`-d=fmuExperimental`） | true | true |', page('optimization/l3-2-fmi-flags.md'))
        self.assertIn('| omc の CS | false | false |', page('optimization/l3-2-fmi-flags.md'))
        self.assertIn('振れの半幅の上限（実効の半幅）は `dt*Qmax/(2*C) = 0.015 K`', text(BOOK / 'chapters/28-controls.md'))


class GlossaryCopies(unittest.TestCase):
    def test_implicit_euler_amplification_is_below_one_only_for_negative_lambda(self):
        amp = lambda lam, dt: 1 / (1 - lam * dt)
        self.assertAlmostEqual(amp(1.0, 0.5), 2.0)          # λ>0 なら 1 を超える
        self.assertLess(amp(-1000.0, 0.02), 1.0)            # λ<0 なら刻みによらず 1 未満
        self.assertTrue(all(amp(-3.0, dt) < 1.0 for dt in (0.01, 0.5, 10.0, 1e6)))
        e = entry('陰 Euler')
        self.assertNotIn('で、刻みによらず 1 未満', e)
        self.assertIn('λ<0 なら刻みによらず 1 未満', e)

    def test_global_error_grows_for_decaying_solutions_too(self):
        e = entry('局所誤差・大域誤差', 'L1-6')
        self.assertNotIn('増加する解では後者が', e)
        self.assertIn('減衰する解', e)

    def test_seed_entry_keeps_the_version(self):
        e = entry('乱数の種')
        self.assertIn('使った版', e)
        self.assertIn('`random()`', e)

    def test_parameter_uncertainty_is_a_covariance_not_a_standard_deviation(self):
        sigma = 0.1
        var = sigma ** 2 * 1.0                               # J = 単位行列なら σ²(JᵀJ)⁻¹ の対角は σ²
        self.assertAlmostEqual(var, 0.01)
        self.assertAlmostEqual(var ** 0.5, 0.1)              # 標準偏差はその平方根
        e = entry('識別可能性・条件数')
        self.assertNotIn('推定の標準偏差 `σ²', e)
        self.assertIn('推定の共分散 `σ²(Jᵀ J)⁻¹`', e)

    def test_continuous_adjoint_gradient_error_depends_on_the_node_choice(self):
        def run(h, horizon=1.0, a=1.0, r=1.0, u=0.5):
            n = round(horizon / h)
            T = [0.0]
            for _ in range(n):
                T.append((1 - h * a) * T[-1] + h * u)
            lam = [0.0] * (n + 1)
            lam[n] = 2 * h * (T[n] - r)
            for k in range(n - 1, 0, -1):
                lam[k] = 2 * h * (T[k] - r) + (1 - h * a) * lam[k + 1]
            same = [lam[k + 1] for k in range(n)]            # 勾配 ∂J/∂u_k / h に λ_{k+1}: 離散の随伴
            shifted = [lam[max(k, 1)] for k in range(n)]    # 勾配に λ_k（節点をずらした形）
            return max(abs(x - y) for x, y in zip(same, shifted))
        d1, d2 = run(0.1), run(0.05)
        self.assertGreater(d1, 1e-3)                         # ずれは消えない
        self.assertAlmostEqual(d1 / d2, 2.0, delta=0.5)      # 刻みの 1 乗で減る
        e = entry('離散の随伴・連続の随伴')
        self.assertNotIn('刻み h の 1 乗だけ勾配がずれる（L2-3）', e)
        self.assertIn('節点', e)

    def test_communication_step_names_extrapolation(self):
        e = entry('通信刻み（')
        self.assertNotIn('保持した定数になる（21・25 章）', e)
        self.assertIn('外挿', e)

    def test_arrival_cost_match_needs_the_same_noise(self):
        e = entry('カルマンフィルタ・移動区間推定・到着コスト')
        self.assertNotIn('合わせると、両者の推定は一致する', e)
        self.assertIn('雑音', e)

    def test_zero_stability_allows_simple_roots_on_the_circle(self):
        # ρ(ζ)=ζ²-1（中点則）は根が ±1 で、円周上の単根。零安定だが「単位円の内側（ζ=1 を除く）」ではない
        self.assertEqual({1, -1}, {z for z in (1, -1) if z * z - 1 == 0})
        e = entry('零安定・A(α) 安定')
        self.assertNotIn('単位円の内側（`ζ=1` を除く）にあること', e)
        self.assertIn('単根', e)

    def test_simplified_newton_needs_a_close_jacobian(self):
        e = entry('簡易 Newton 法・色分けヤコビアン')
        self.assertNotIn('（収束は 1 次）', e)
        self.assertIn('ヤコビアンが近ければ', e)

    def test_directional_derivative_entry_names_when_the_flag_is_true(self):
        e = entry('方向微分・随伴微分（FMI）')
        self.assertNotIn('宣言が true でも `Function not implemented`', e)
        self.assertIn('既定で宣言が false', e)
        self.assertIn('fmuExperimental', e)

    def test_mpc_half_width_is_an_upper_bound(self):
        e = entry('1 ステップ MPC')
        self.assertNotIn('実効の幅が', e)
        self.assertIn('実効の半幅の上限', e)


class EntryPages(unittest.TestCase):
    def test_master_of_chapter_25_is_about_where_it_diverges_not_why(self):
        for rel in ('index.md', 'deep-dive/solvers/index.md'):
            t = text(BOOK / rel)
            self.assertNotIn('刻みを大きくすると発散する理由', t, rel)
            self.assertNotIn('なぜ発散するか', t, rel)
        self.assertIn('刻みを大きくすると発散する境目', text(BOOK / 'index.md'))
        self.assertIn('どんな条件で発散するか', text(BOOK / 'deep-dive/solvers/index.md'))

    def test_optimization_index_lists_every_page_without_a_notebook_row(self):
        d = DD / 'optimization'
        idx = text(d / 'index.md')
        pages = {re.match(r'(l\d-\d+)', p.name).group(1).upper() for p in d.glob('l*-*.md')}
        table = idx.split('| 主題 | 対応ページ | ノート |')[1].split('\n\n')[0]
        without = pages - set(re.findall(r'\[(L\d-\d+)\]', table))
        sentence = next(l for l in idx.splitlines() if l.startswith('ノートにしていないページ'))

        def expand(s):
            ids = set(re.findall(r'L\d-\d+', s))
            for m in re.finditer(r'(L\d)-(\d+)〜L\d-(\d+)', s):
                ids |= {f'{m.group(1)}-{i}' for i in range(int(m.group(2)), int(m.group(3)) + 1)}
            return ids
        self.assertEqual(len(pages), 40)
        self.assertLessEqual(without - {'L3-12', 'L3-13', 'L3-14'}, expand(sentence), '表に行が無いページが文に無い')

    def test_optimization_index_says_part_of_the_omc_runs_are_1_28(self):
        idx = text(DD / 'optimization/index.md')
        self.assertIn('1.28.0-dev', page('optimization/l3-3-omc-forward-sensitivity.md'))
        self.assertIn('1.28.0-dev', page('optimization/l3-4-omc-optimize.md'))
        self.assertNotIn('手元の omc 1.27.2 で実行 |', idx)
        self.assertEqual(idx.count('一部は 1.28.0-dev'), 2, '掘り下げの表と数値例の節の 2 か所')
        row = next(l for l in idx.splitlines() if l.startswith('| L3-4 |'))
        self.assertIn('1.27.2', row)
        self.assertIn('1.28.0-dev', row)

    def test_omnotebook_page_does_not_state_the_local_version_in_the_present_tense(self):
        t = text(BOOK / 'appendix/notebooks/omnotebook.md')
        self.assertNotIn('手元はどれも 1.27.2-1 で入っています', t)
        self.assertIn('2026-12-17', t.split('## 入れ方')[1].split('\n\n')[1])

    def test_appendix_pages_stay_within_the_limit(self):
        fence = re.compile(r'^```.*?^```\n?', re.M | re.S)
        for p in sorted((BOOK / 'appendix/notebooks').glob('*.md')):
            body = fence.sub('', text(p).split('\n## 出典')[0])
            n = sum(len(re.sub(r'\s', '', l)) for l in body.splitlines() if l.strip() and not l.startswith(('#', '|')))
            self.assertTrue(2500 <= n <= 4000, f'{p.name}: {n}')


if __name__ == '__main__':
    unittest.main()
