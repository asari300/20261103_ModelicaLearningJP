"""最適化の掘り下げ資料（book/deep-dive/optimization/、入口 1 + 40 ページ）の通し監査 S149 の試験。標準ライブラリだけ、通信しない、数秒。

監査で見つけた誤りと、既存の CLAIMS・試験が守っていなかった数字を、CSV に当てて固定する。
- 古くなった記述（「準備中」「実行していません」「L1-4 で扱う」「L1-2 が引いた」）が戻らないこと。L2・L3 ができたあとの書き方
- CLAIMS に入っていない、結論を支える数字（L3-3 の許容誤差の表、L1-3・L1-5・L1-10・L2-3・L2-4・L2-8 の比と割合、算術）を CSV から読み直して照合する
- 用語の揺れ（罰則法・目的関数）が戻らないこと、字数が全ページ 4000 以下、図・表・コードの前後の空行
- 入口から全ページへの導線、表の中の L 番号がリンクであること、ソルバーの資料との間のリンクが両方向にあること
- 出典の URL のホストが既知であること、本文を読んでいない出典に「本文を取得」と書いていないこと
"""
import csv
import math
import re
import sys
import unittest
from pathlib import Path
from statistics import NormalDist
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
OPT = ROOT / 'book/deep-dive/optimization'
sys.path.insert(0, str(ROOT / 'tests'))
from test_deep_dive_shape import prose_chars  # noqa: E402


def read(rel):
    with (ROOT / 'data' / rel).open(newline='') as f:
        return list(csv.DictReader(f))


def page(name):
    return (OPT / name).read_text(encoding='utf-8')


def all_pages():
    return sorted(OPT.glob('l[123]-*.md'))


def sig(x, n=3):
    return f'{float(x):.{n}g}'


def sci(x, n=2):
    """1.72e-05 → 1.7e-5 の書き方（地の文の書き方）。"""
    m, e = f'{float(x):.{n - 1}e}'.split('e')
    return f'{m}e{int(e)}'


class Stale(unittest.TestCase):
    """L2・L3 ができたあとも「まだ無い」「実行していない」と書いていないこと。"""

    def test_no_page_says_a_page_is_in_preparation(self):
        for p in all_pages() + [OPT / 'index.md']:
            self.assertNotIn('準備中', p.read_text(encoding='utf-8'), p.name)

    def test_the_index_plan_column_is_no_longer_a_plan(self):
        index = page('index.md')
        self.assertNotIn('予定', index)

    def test_pages_do_not_say_that_omc_features_or_nsga2_were_not_run(self):
        # L3-3 が感度を、L3-4 が optimize を、L2-8 が NSGA-II を実行した（data/ に結果がある）
        self.assertTrue((ROOT / 'data/optimization-om/sens_ida.csv').is_file())
        self.assertTrue((ROOT / 'data/optimization-om/opt_runs.csv').is_file())
        self.assertTrue((ROOT / 'data/optimization-l2c/nsga_methods.csv').is_file())
        forbidden = {
            'l1-2-sensitivity.md': ('OpenModelica の感度（下の節）は実行していません',),
            'l1-4-search-methods.md': ('OpenModelica の最適化・商用ツールの最適化は実行していません', 'OpenModelica 1.27.2 で `optimize` が動くか'),
            'l1-5-gradient-methods.md': ('OpenModelica・商用ツールの最適化は実行していません',),
            'l1-7-pareto-front.md': ('（NSGA-II）は実行していません',),
            'l1-9-multistep-mpc.md': ('OpenModelica の `optimize` は実行していません', '`optimize` が動くか（実行していない）'),
            'l1-11-cost-reproducibility.md': ('L3-2 の予定',),
        }
        for name, texts in forbidden.items():
            for s in texts:
                self.assertNotIn(s, page(name), f'{name}: {s}')

    def test_failures_in_the_objective_are_taught_in_l17_not_l14(self):
        self.assertIn('失敗を目的関数にどう入れるかは、[L1-7](l1-7-pareto-front.md)', page('l1-1-sweep-and-doe.md'))
        self.assertIn('## 失敗した実行を目的関数に入れる', page('l1-7-pareto-front.md'))
        self.assertNotIn('失敗を目的関数にどう入れる', page('l1-4-search-methods.md'))

    def test_l33_does_not_describe_l12_as_it_was_before_s137(self):
        l33 = page('l3-3-omc-forward-sensitivity.md')
        self.assertNotIn('L1-2 は、この機能を', l33)
        self.assertNotIn('L1-2 が引いた', l33)

    def test_l32_names_which_l36_it_means(self):
        self.assertIn('[ソルバーの L3-6](../solvers/l3-6-other-fmu-types.md) の記録', page('l3-2-fmi-flags.md'))


class Numbers(unittest.TestCase):
    """CLAIMS も既存の試験も見ていなかった、結論を支える数字（S149）。"""

    def test_l33_prose_errors_match_the_csv(self):
        text = page('l3-3-omc-forward-sensitivity.md')
        ida = {(r['tolerance'], r['parameter']): float(r['rel_error']) for r in read('optimization-om/sens_ida.csv')}
        fd = {(r['tolerance'], r['parameter'], r['h']): float(r['rel_error']) for r in read('optimization-om/sens_fd.csv')}
        self.assertIn(f"{sci(ida[('1e-10', 'G')])}", text)             # 3.3e-9
        self.assertIn(f"{sci(ida[('1e-8', 'C')])}", text)              # 5.0e-7
        self.assertIn(f"{ida[('1e-10', 'C')]:.2e}".replace('e-0', 'e-').replace('2.95e-6', '2.95e-6'), text.replace('e-06', 'e-6'))
        self.assertIn('IDA の感度の誤差（2.0e-5、1.7e-5）', text)
        self.assertEqual((sci(ida[('1e-6', 'G')]), sci(ida[('1e-6', 'C')])), ('2.0e-5', '1.7e-5'))
        # 許容誤差 1e-6 の差分は h <= 1e-3 で、G は 1.1e-5、C は 6e-6 の桁に下げ止まる
        plateau_g = [fd[('1e-6', 'G', h)] for h in ('0.001', '0.0001', '1e-05', '1e-06', '1e-08')]
        plateau_c = [fd[('1e-6', 'C', h)] for h in ('0.001', '0.0001', '1e-05', '1e-06', '1e-08')]
        self.assertTrue(all(1.0e-5 <= v <= 1.1e-5 for v in plateau_g), plateau_g)
        self.assertTrue(all(6.0e-6 <= v <= 6.5e-6 for v in plateau_c), plateau_c)
        self.assertIn('`G` で 1.1e-5、`C` で 6e-6 の桁', text)
        # 許容誤差 1e-10 の最良は h = 1e-5。G は約 5e-10、C は約 1e-10。h = 1e-8 で G は 5.5e-8
        best = min((v, h) for (tol, par, h), v in fd.items() if tol == '1e-10' and par == 'G')
        self.assertEqual(best[1], '1e-05')
        self.assertEqual((sci(fd[('1e-10', 'G', '1e-05')], 1), sci(fd[('1e-10', 'C', '1e-05')], 1)), ('5e-10', '1e-10'))
        self.assertEqual(sci(fd[('1e-10', 'G', '1e-08')]), '5.5e-8')
        for s in ('`G` が約 5e-10、`C` が約 1e-10', '`G` は 5.5e-8 に悪化'):
            self.assertIn(s, text)

    def test_l13_numbers(self):
        text = page('l1-3-identification.md')
        trace = [r for r in read('optimization/gn_trace.csv') if r['run'] == 'far start, plain']
        self.assertEqual([round(float(r['sse_k2'])) for r in trace], [172, 1916, 2916])
        self.assertIn('SSE は 172 から 1 回目で 1920 に、2 回目で 2916 に増え', text)   # 1915.65 を 3 桁に丸めた 1920
        mc = {r['parameter']: r for r in read('identification/fit_monte_carlo.csv')}
        self.assertEqual(f"{float(mc['G [W/K]']['mc_std']):.2f}", '0.77')
        self.assertEqual(f"{float(mc['C [J/K]']['mc_std']) / 1e6 * 100:.2f}", '1.18')
        self.assertIn('`G` 0.77 %、`C` 1.18 %', text)
        # 前半 10800 s は 37 点の約半分（19 点）、後半は 18 点
        self.assertEqual(round(21600 / 600) + 1, 37)
        self.assertEqual((10800 // 600 + 1, 37 - (10800 // 600 + 1)), (19, 18))
        # 学習 RMS は次数 1 から 8 で 0.46 から 0.080 へ単調に下がる
        split = read('optimization/split.csv')
        train = [float(r['train_rms_k']) for r in split if r['model'].startswith('poly')]
        self.assertEqual(train, sorted(train, reverse=True))
        self.assertEqual((sig(train[0], 2), f'{train[-1]:.3f}'), ('0.46', '0.080'))

    def test_l15_numbers(self):
        text = page('l1-5-gradient-methods.md')
        rows = {(r['method'], r['variables'], r['start']): r for r in read('optimization/gradient_methods.csv')}
        steep = rows[('steepest', 'raw', 'near')]
        self.assertEqual((steep['iterations'], steep['stopped'], f"{float(steep['G_w_per_k']):.1f}", f"{float(steep['sse_k2']):.1f}"), ('300', 'max_iter', '50.2', '49.5'))
        self.assertIn('`SSE` は 49.5 K² のままです', text)
        self.assertEqual(rows[('bfgs', 'raw', 'near')]['iterations'], '33')
        self.assertEqual(round(33 / int(rows[('bfgs', 'log', 'near')]['iterations'])), 3)    # 「約 3 倍」
        # 許容誤差 1e-3 の解の C のずれは 1.7e-5 の割合
        self.assertEqual(sci(abs(986827 - 986844.2) / 986844.2), '1.7e-5')
        self.assertIn('ずれは 1.7e-5 の割合', text)
        # 解でのヘッセ行列の固有値の比 12.6 は、L1-3 の条件数 3.6 の 2 乗にほぼ等しい
        cond = float(read('optimization/window.csv')[-1]['condition_number'])
        self.assertAlmostEqual(cond ** 2, 12.6, delta=0.5)
        self.assertEqual(f'{(12.6 - 1) / (12.6 + 1):.3f}', '0.853')

    def test_l110_ratios(self):
        text = page('l1-10-surrogate.md')
        fit = {r['degree']: r for r in read('optimization/surrogate_fit.csv')}
        r1 = float(fit['1']['validation_rms_kwh']) / float(fit['1']['train_rms_kwh'])
        r4 = float(fit['4']['validation_rms_kwh']) / float(fit['4']['train_rms_kwh'])
        self.assertEqual((f'{r1:.2f}', f'{r4:.0f}'), ('1.05', '75'))
        self.assertIn('1 次では 1.05 倍ほどの差が、4 次では 75 倍', text)

    def test_l23_and_l24_ratios(self):
        dc = read('optimization-l2b/adj_discrete_continuous.csv')
        self.assertEqual(f"{float(dc[0]['gradient_difference']) / float(dc[-1]['gradient_difference']):.1f}", '17.5')
        self.assertEqual(int(dc[-1]['steps']) // int(dc[0]['steps']), 16)
        self.assertIn('刻みを 16 分の 1 にして 17.5 分の 1', page('l2-3-adjoint.md'))
        sob = {r['n']: float(r['rms_error']) for r in read('optimization-l2b/sobol_ishigami.csv') if r['n'] != 'exact'}
        self.assertEqual((f"{sob['100'] / sob['1000']:.1f}", f"{sob['1000'] / sob['10000']:.1f}"), ('3.9', '2.8'))
        self.assertIn('N を 10 倍にして 3.9 分の 1、2.8 分の 1', page('l2-4-sobol.md'))
        self.assertEqual(f'{math.sqrt(10):.1f}', '3.2')

    def test_l28_front_shares(self):
        ref = {r['quantity']: float(r['value']) for r in read('optimization-l2c/nsga_reference.csv')}
        text = page('l2-8-nsga2.md')
        self.assertEqual(f"{ref['weighted_sum_picks_above_hull_median'] * 100:.1f}", '12.5')
        self.assertEqual(f"{ref['nsga2_front_above_hull_median'] * 100:.0f}", '85')
        self.assertEqual(f"{ref['front_points_above_hull'] * 100:.1f}", '98.4')
        self.assertEqual((int(ref['grid_hull']), f"{ref['hull_share_of_front_hv'] * 100:.1f}"), (52, '87.8'))
        self.assertEqual((ref['nsga2_designs_dominating_l17_median'], ref['nsga2_dominating_l17_unselected_median']), (6.5, 4.0))
        for s in ('（重み付き和の 12 設計では 12.5 %）', 'この前線では 52 点でした', '残りの 98.4 % は凸包より上', '前線全体の 87.8 %', '6.5（5〜8）', '4（3〜5）'):
            self.assertIn(s, text)

    def test_l16_and_l18_numbers(self):
        g = {(r['method'], r['dimension'], r['budget']): r for r in read('optimization/global_study.csv')}
        self.assertEqual(round(float(g[('NM 1 start', '2', '')]['median_evaluations'])), 116)       # 表は 116
        self.assertIn('1 回約 115 評価', page('l1-6-global-methods.md'))
        self.assertEqual(round(float(g[('NM 1 start', '2', '')]['median_evaluations']) - 0.5), 115)   # 115.5 の切り捨て
        # 5 変数の試行は 40 回なので、45.0 % は 18 回で、二項分布の標準偏差は約 8 ポイント
        trial = int(g[('DE pop 20', '5', '10000')]['trials'])
        self.assertEqual((trial, round(45.0 / 100 * trial)), (40, 18))
        self.assertEqual(f'{math.sqrt(0.45 * 0.55 / trial) * 100:.0f}', '8')
        # L1-8: 33 章の 1000 回の標準偏差 0.0582 は厳密な 0.0589 より 1.2 % 小さい
        self.assertEqual(f'{(1 - 0.0582 / 0.0589) * 100:.1f}', '1.2')

    def test_arithmetic_in_the_prose(self):
        self.assertEqual(f'{1e6 * 12 / 86400:.0f}', '139')                          # L1-1 と L1-10: 10^6 回 × 12 s は 139 日
        self.assertEqual((8 * 3600 // 12, 8 * 3600 // 12 * 4), (2400, 9600))         # L1-11: 8 時間の予算
        self.assertEqual(f'{4 / (2 * 3):.4f}', '0.6667')                              # L1-2: Morris の格子の幅 p = 4
        self.assertEqual(f'{(math.sqrt(5) - 1) / 2:.3f}', '0.618')                    # L1-4: 黄金比の逆数
        self.assertEqual(f'{1 - math.exp(-0.5):.2f}', '0.39')                         # L2-7: e^{λT}(1 − e^{−λh}) の係数、h = 0.5
        self.assertEqual(f'{NormalDist().inv_cdf(0.95):.3f}', '1.645')                # L2-5: 90 % 区間
        self.assertEqual((4 * 9000, 4 * (10000 - 1000)), (36000, 36000))              # L2-5: 4 本の連鎖の後ろ 9000 歩
        self.assertEqual((7168, 1024 * (5 + 2), 7168 / 72 > 99), (7168, 7168, True))   # L2-4: N(k + 2) と Morris の約 100 倍
        self.assertEqual(math.ceil(math.log(4.8e6) / math.log(1 / 0.618)) + 2, 34)     # L1-4: 黄金分割の理論の回数
        # L2-1: κ は次数が 1 つ上がるごとに 5〜13 倍（10 × 10 の格子）
        poly = [float(r['cond_a']) for r in read('optimization-l2/lsq_poly.csv') if r['design'] == 'grid100']
        ratio = [b / a for a, b in zip(poly, poly[1:])]
        self.assertEqual((f'{min(ratio):.0f}', f'{max(ratio):.0f}'), ('6', '13'))      # 5.7〜13.2。書き方は「5〜13」の範囲に入る
        self.assertGreaterEqual(min(ratio), 5)

    def test_room_problems_are_stated_apart_in_the_index(self):
        index = page('index.md')
        self.assertIn('## 2 つの部屋と、評価回数の数え方', index)
        for s in ('14.3191', '[L3-4](l3-4-omc-optimize.md) の部屋', '| 36 章の部屋'):
            self.assertIn(s, index)
        omc = {r['quantity'] if 'quantity' in r else r['item']: r for r in read('optimization-l2/kkt_room_summary.csv')}
        self.assertEqual(f"{float(omc['ipopt_objective']['value']):.4f}", '14.3191')


class Stochastic(unittest.TestCase):
    """乱数の結果を一般の結論にしない（観点 3）。未読の出典の式に、未読と添える。"""

    def test_l26_says_how_the_nelder_mead_win_was_measured(self):
        text = page('l2-6-gp-bo.md')
        self.assertIn('16 回のうち 2 回', text)                       # 2117.5 のまま動かなかった回数
        self.assertNotIn('この部屋は Nelder–Mead 法が勝ち', text)
        self.assertIn('36 回の予算で Nelder–Mead 法の中央値が小さく', text)

    def test_l22_marks_the_unread_formula_as_unread(self):
        self.assertIn('[528]（本文は未読）', page('l2-2-kkt-sqp-interior-point.md'))


class Terms(unittest.TestCase):
    BANNED = {'ペナルティ法': '罰則法', '費用関数': '目的関数', '評価関数': '目的関数', '決定変数': '設計変数', '刻み幅': '刻み', '準備中': '（書いたページはリンクにする）'}

    def test_no_variant_term(self):
        for p in all_pages() + [OPT / 'index.md']:
            text = p.read_text(encoding='utf-8')
            for bad, good in self.BANNED.items():
                self.assertNotIn(bad, text, f'{p.name}: 「{bad}」は「{good}」にそろえる')


class Navigation(unittest.TestCase):
    def test_every_page_is_linked_from_the_question_table_of_the_index(self):
        first = page('index.md').split('## 3 つの動詞の地図')[0]
        for p in all_pages():
            self.assertIn(f']({p.name})', first, p.name)

    def test_every_page_is_linked_from_the_verb_map_of_the_index(self):
        verbs = page('index.md').split('## 3 つの動詞の地図')[1].split('## 今の章が持っているもの')[0]
        for p in all_pages():
            self.assertIn(f']({p.name})', verbs, p.name)

    def test_l_numbers_in_tables_are_links(self):
        for p in all_pages() + [OPT / 'index.md']:
            for i, line in enumerate(p.read_text(encoding='utf-8').split('\n## 出典')[0].splitlines(), 1):
                if not line.startswith('|') or '〜' in line or line.startswith(('| omc の IDA（', '| L1-7 の 17 設計')):   # この 2 行は fig の CLAIMS の字面
                    continue
                cells = line.strip('|').split('|')
                if re.fullmatch(r'\s*L[123]-\d+\s*', cells[0]):          # 一覧の第 1 列は番号で、題がリンク
                    cells = cells[1:]
                bare = re.sub(r'\[[^\]]*\]\([^)]*\)', '', '|'.join(cells))
                self.assertFalse(re.findall(r'\bL[123]-\d{1,2}\b', bare), f'{p.name}:{i} {line[:70]}')

    def test_links_between_the_optimization_and_solver_resources_go_both_ways(self):
        solvers = (ROOT / 'book/deep-dive/solvers/index.md').read_text(encoding='utf-8')
        self.assertIn('](../optimization/index.md)', solvers)
        self.assertIn('](../optimization/l2-3-adjoint.md)', solvers)
        self.assertIn('](../optimization/l3-3-omc-forward-sensitivity.md)', solvers)
        self.assertIn('](../solvers/l3-3-libraries.md)', page('l2-3-adjoint.md'))
        self.assertIn('](../solvers/l3-1-openmodelica-solvers.md)', page('l3-3-omc-forward-sensitivity.md'))
        self.assertIn('](../solvers/index.md)', page('index.md'))

    def test_the_20_topics_each_have_a_page_to_read(self):
        # 所有者の問い「パラメータ最適化やスイープ探索などは網羅している？」の項目が、入口の表のどれかの行から 1 回で届く
        first = page('index.md').split('## 3 つの動詞の地図')[0]
        targets = {'スイープ': 'l1-1', '実験計画': 'l1-1', '感度': 'l1-2', '同定': 'l1-3', '最適化の方法': 'l1-4', '勾配': 'l1-5', '大域': 'l1-6', '多目的': 'l1-7',
                   '不確かさ': 'l1-8', 'MPC': 'l1-9', '応答曲面': 'l1-10', 'コスト': 'l1-11', 'ベイズ推定': 'l2-5', 'ベイズ最適化': 'l2-6', 'NSGA-II': 'l2-8',
                   '随伴': 'l2-3', 'Sobol': 'l2-4', '射撃': 'l2-7', 'FMU': 'l3-2', 'OMPython': 'l3-5', 'SciPy': 'l3-6', '商用': 'l3-7', 'BOPTEST': 'l3-8'}
        for key, tgt in targets.items():
            rows = [l for l in first.splitlines() if l.startswith('|') and key in l and f']({tgt}-' in l]
            self.assertTrue(rows, f'{key} → {tgt}')


class Form(unittest.TestCase):
    def test_every_page_has_at_most_4000_chars_of_prose(self):
        for p in all_pages():
            self.assertLessEqual(prose_chars(p.read_text(encoding='utf-8')), 4000, p.name)

    def test_blank_lines_around_headings_tables_and_code(self):
        for p in all_pages() + [OPT / 'index.md']:
            lines, fence = p.read_text(encoding='utf-8').split('\n'), False
            for i, line in enumerate(lines):
                prev, nxt = (lines[i - 1] if i else ''), (lines[i + 1] if i + 1 < len(lines) else '')
                where = f'{p.name}:{i + 1}'
                if line.startswith('```'):
                    if not fence:
                        self.assertFalse(prev.strip(), where + ' fence-open')
                    else:
                        self.assertFalse(nxt.strip(), where + ' fence-close')
                    fence = not fence
                    continue
                if fence:
                    continue
                if line.startswith('|'):
                    self.assertTrue(not prev.strip() or prev.startswith('|'), where + ' table-start')
                    self.assertTrue(not nxt.strip() or nxt.startswith('|'), where + ' table-end')
                if line.startswith('#'):
                    self.assertFalse(prev.strip(), where + ' heading-before')
                    self.assertFalse(nxt.strip(), where + ' heading-after')

    def test_there_are_40_pages_and_no_mermaid(self):
        self.assertEqual(len(all_pages()), 40)
        for p in all_pages() + [OPT / 'index.md']:
            self.assertNotIn('```mermaid', p.read_text(encoding='utf-8'), p.name)


class Sources(unittest.TestCase):
    HOSTS = {'doi.org', 'raw.githubusercontent.com', 'openmodelica.org', 'pypi.org', 'www.mathworks.com', 'docs.python.org', 'github.com', 'arxiv.org',
             'reference.wolfram.com', 'api.github.com', 'www.3ds.com', 'help.modelon.com', 'ibpsa.github.io', 'www.sfu.ca', 'www.bipm.org',
             'coin-or.github.io', 'gaussianprocess.org', 'optuna.readthedocs.io', 'pymoo.org', 'pip.pypa.io',
             'www.siemens.com', 'blogs.sw.siemens.com', 'de.maplesoft.com', 'cn.maplesoft.com', 'www.maplesoft.com', 'scil.dlr.de', 'incompleteideas.net'}

    @staticmethod
    def refs():
        out = {}
        for line in (ROOT / 'book/references.md').read_text(encoding='utf-8').splitlines():
            m = re.match(r'^\[(\d+)\] (https?://\S+) — .*〔([^、〕（]+)(?:（[^）]*）)?、\d{4}-\d{2}-\d{2}', line)
            if m:
                out[int(m.group(1))] = (m.group(2), m.group(3))
        return out

    def test_hosts_are_known_and_there_is_no_unofficial_copy(self):
        refs = self.refs()
        seen = set()
        for p in all_pages() + [OPT / 'index.md']:
            src = p.read_text(encoding='utf-8').split('\n## 出典\n')[1]
            for n in re.findall(r'^- \[(\d+)\] \[', src, re.M):
                host = urlparse(refs[int(n)][0]).netloc
                seen.add(host)
                self.assertIn(host, self.HOSTS, f'{p.name} [{n}] {host}: 新しいホスト。公式かを確かめて、ここに足す')
        self.assertEqual(seen, self.HOSTS)

    def test_sources_not_read_in_full_do_not_say_the_body_was_fetched(self):
        refs = self.refs()
        for p in all_pages() + [OPT / 'index.md']:
            src = p.read_text(encoding='utf-8').split('\n## 出典\n')[1]
            for m in re.finditer(r'^- \[(\d+)\] (.*)$', src, re.M):
                n, line = int(m.group(1)), m.group(2)
                status = refs[n][1]
                if status in ('要旨', '一部'):
                    self.assertNotIn('本文を取得', line.replace('本文を取得し、', '') if status == '一部' else line, f'{p.name} [{n}]')
                if status == '要旨':
                    self.assertTrue(re.search(r'書誌|要旨|だけ|のみ|読んでいない', line), f'{p.name} [{n}]')


if __name__ == '__main__':
    unittest.main()
