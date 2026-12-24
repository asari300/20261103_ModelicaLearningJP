"""ソルバーの掘り下げ資料（book/deep-dive/solvers/、35 ページ）の通し監査 S147 の試験。標準ライブラリだけ、通信しない、数秒。

監査で見つけた誤りと、既存の CLAIMS・試験が守っていなかった数字を、CSV と実験のコードに当てて固定する。
- 切替時刻の誤差 137.6 s の原因（刻みの終わりでしか切替を見つけない遅れの積み上がり）。FMU も omc も使わず、同じ現象を解析解で再現する
- L1-8 の地の文の数字、ほか結論を支える数字を、CSV から読み直して照合する
- 用語の揺れ（硬い・刻み幅・求根・指数低減など）が戻らないこと、地の文の Jacobian が「ヤコビアン」であること（S158）、dassl の元のコードの書き方がそろうこと
- 出典の URL のホスト（公式のドメインでないものは、公式でないと書いてあること）、字数が 4000 以下、図・表・コードの前後の空行、mermaid の構文
"""
import csv
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SOLVERS = ROOT / 'book/deep-dive/solvers'
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'src/Python/solvers'))
import fig_room_control as room  # noqa: E402
import events as evt  # noqa: E402
import implicit  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402


def read(rel):
    with (ROOT / 'data' / rel).open(newline='') as f:
        return list(csv.DictReader(f))


def page(name):
    return (SOLVERS / name).read_text(encoding='utf-8')


def all_pages():
    return sorted(SOLVERS.glob('l[123]-*.md'))


def g(x):
    return f'{float(x):.4g}'


class SwitchTimeDrift(unittest.TestCase):
    """RoomControl の切替時刻の誤差の最大 137.6 s は、計算の誤りではなく、遅れの積み上がり（S147）。"""

    @staticmethod
    def detect(h):
        """刻み h の格子の終わりで条件を見て、遅れて切り替える。1 歩の中は厳密解。FMPy の Euler と自作の RK4 の見つけ方と同じ（S151 から events.py の関数）。"""
        return evt.thermostat_switch_times(h)

    def test_one_second_grid_reproduces_137_6_and_the_error_grows_linearly(self):
        exact = [seg[2] for seg in room.segments()[:-1]]
        found = self.detect(1.0)
        self.assertEqual((len(found), len(exact)), (127, 127))
        err = [a - b for a, b in zip(found, exact)]
        self.assertEqual(f'{max(err):.4g}', '137.6')
        steps = [b - a for a, b in zip(err, err[1:])]
        self.assertTrue(all(1.0 < s < 1.2 for s in steps), (min(steps), max(steps)))   # 1 回の切替ごとに約 1.09 s ずつ遅れが増える
        self.assertEqual(f'{(err[-1] - err[0]) / 126:.2f}', '1.09')
        self.assertEqual(len(self.detect(10.0)), 124)

    def test_both_csv_files_hold_the_same_value_for_that_reason(self):
        me = [r for r in read('solver-fmu-types/me_events.csv') if r['model'] == 'RoomControl' and r['solver'] == 'Euler']
        self.assertEqual({r['output_interval_s']: (r['switches'], r['max_switch_time_error_s']) for r in me}, {'10': ('124', ''), '1': ('127', '137.6')})
        borrow = {(r['step_s'], r['variant']): r for r in read('solver-borrow/events_borrow.csv')}
        self.assertEqual(borrow[('1', 'RK4, event indicators checked at the end of each step')]['max_switch_time_error_s'], '137.6')
        self.assertEqual(borrow[('10', 'RK4, event indicators checked at the end of each step')]['switches'], '124')

    def test_the_pages_say_it_and_do_not_blame_the_reinitialisation(self):
        l36, l39 = page('l3-6-other-fmu-types.md'), page('l3-9-borrowing-solvers.md')
        self.assertIn('以後は切替 1 回ごとに約 1.09 s ずつ増え（126 回）、127 回目で 137.6 s', l36)   # S178: 言い方を直した（test_page_fixes_2026_12）
        self.assertNotIn('137.6 s でした。原因は FMPy', l36)
        self.assertIn('68 回は、FMPy 0.3.26 の再初期化の欠如が原因です', l36)
        self.assertIn('切替の遅れが積み上がり、最大の誤差は 137.6 s', l39)


class UnguardedNumbers(unittest.TestCase):
    """既存の CLAIMS・試験が見ていなかった、結論を支える数字（S147）。"""

    def test_l18_prose_numbers(self):
        text = page('l1-8-choosing.md')
        fixed = {r['dt_s']: r for r in read('solvers/heater_fixed.csv')}
        for dt, col in (('0.0625', 'max_error_jump_inside_step'), ('0.03125', 'max_error_jump_inside_step'), ('0.015625', 'max_error_jump_inside_step')):
            self.assertIn(g(fixed[dt][col]), text, (dt, col))
        self.assertIn('0.004465、0.0004408、0.003012', text)
        self.assertEqual(g(fixed['0.0625']['max_error_event_located']), '4.811e-08')
        self.assertIn('4.811e-08', text)
        ratio = [int(r['fixed_f_evaluations']) / int(r['adaptive_f_evaluations']) for r in read('solvers/fixed_vs_adaptive.csv')]
        self.assertIn(f'1/{min(ratio):.2f} から 1/{max(ratio):.2f}', text)
        work = {r['method']: r for r in read('solvers/work_for_error.csv')}
        self.assertIn(f"Euler が {work['Euler']['evaluations']} 回、RK4 が {work['RK4']['evaluations']} 回", text)
        glob = [r for r in read('solvers/global_error.csv') if r['rtol'] == '1e-06' and r['run_length_s'] == '80'][0]
        self.assertEqual(f"{float(glob['error_over_rtol']):.1f}", '14.6')
        self.assertIn('`rtol` の 14.6 倍', text)
        om = {(r['model'], r['method']): r for r in read('solver-om/methods.csv') if r['build'] == 'default'}
        self.assertIn(f"RoomControl で {om[('RoomControl', 'euler')]['steps']} 歩", text)
        self.assertIn(f"最大誤差は {om[('RoomControl', 'euler')]['max_error']} K", text)
        two = {r['dt_s']: r for r in read('solvers/two_mode.csv')}
        self.assertIn(f"最大誤差 {g(two['0.02']['implicit_error_after_0.1_s_v'])}", text)
        cond = [float(r['condition_number_1_norm']) for r in read('solvers/index3_backward_euler.csv')][:4]
        self.assertTrue(all(3.7 < b / a < 4.1 for a, b in zip(cond, cond[1:])), cond)   # 「半分にするごとに約 4 倍」
        self.assertIn('約 4 倍に悪化', text)

    def test_other_numbers_behind_conclusions(self):
        late = {r['lambda_per_s']: r for r in read('solvers/adaptive_late_step.csv')}
        self.assertEqual((f"{float(late['500']['lambda_times_step']):.2f}", late['500']['accepted_steps_counted']), ('3.26', '604'))
        l28 = page('l2-8-comparison.md')
        self.assertIn('λ×刻みが 3.26 に張りつく（λ = 500、604 歩）', l28)
        room_dassl = [r for r in read('solver-om/methods.csv') if r['model'] == 'RoomControl' and r['method'] == 'dassl' and r['build'] == 'default'][0]
        self.assertEqual((room_dassl['steps'], room_dassl['max_error']), ('2021', '0.0122'))
        # L2-5: 熱伝導の鎖の速い成分と遅い成分の比
        for n, lo, hi, ratio in ((20, '0.985', '175.4', '178'), (100, '0.987', '4079', '4134')):
            a, b = implicit.eigenvalue_range(n)
            a, b = sorted((abs(a), abs(b)))
            self.assertEqual((f'{a:.3f}', f'{b:.4g}', f'{b / a:.0f}'), (lo, hi, ratio), n)
        l25 = page('l2-5-implicit-newton.md')
        for s in ('-0.985 から -175.4、比 178', '-0.987 から -4079、比 4134'):
            self.assertIn(s, l25)
        # L3-1: 許容誤差を 100 分の 1 にしたときの歩数比 1.7〜2 倍、最大誤差 35〜130 分の 1（RC・Stiff2。1e-4→1e-6→1e-8→1e-10）
        tol = {(r['model'], r['method'], r['tolerance']): r for r in read('solver-om/tolerance.csv')}
        steps, errs = [], []
        for model in ('RC', 'Stiff2'):
            for a, b in (('1e-4', '1e-6'), ('1e-6', '1e-8'), ('1e-8', '1e-10')):
                steps.append(int(tol[(model, 'dassl', b)]['steps']) / int(tol[(model, 'dassl', a)]['steps']))
                errs.append(float(tol[(model, 'dassl', a)]['max_error']) / float(tol[(model, 'dassl', b)]['max_error']))
        self.assertEqual((f'{min(steps):.1f}', f'{max(steps):.0f}'), ('1.7', '2'))
        self.assertEqual((f'{min(errs):.0f}', f'{max(errs):.2g}'), ('35', '1.3e+02'))
        self.assertIn('歩数が 1.7〜2 倍、最大誤差が 35〜130 分の 1', page('l3-1-openmodelica-solvers.md'))

    def test_cvode_steps_follow_the_output_intervals_but_dassl_does_not(self):
        rows = {(r['model'], r['method'], r['intervals']): int(r['steps']) for r in read('solver-om/intervals.csv')}
        for n in (50, 500, 5000):
            self.assertTrue(n <= rows[('RC', 'cvode', str(n))] <= n * 1.8, n)
        self.assertEqual({rows[('RC', 'dassl', str(n))] for n in (50, 500, 5000)}, {72})
        text = page('l3-1-openmodelica-solvers.md')
        self.assertIn('`CVodeSetStopTime` で終点を決めて呼ぶ', text)
        self.assertNotIn('理由は未確認です', text.split('出力の区間数を替えたとき')[0].split('読み取れることは次のとおりです')[1].split('Stiff2 の `euler`')[0])


class Navigation(unittest.TestCase):
    def test_l18_table_page_ids_are_links_and_every_page_is_reachable_from_the_index(self):
        # L1-8 の表の「読むページ」が文字だけで、選び方の早見から先へ降りられなかった（S147）
        for line in page('l1-8-choosing.md').split('## 出典')[0].splitlines():
            if line.startswith('|'):
                bare = re.sub(r'\[[^\]]*\]\([^)]*\)', '', line)
                self.assertFalse(re.findall(r'\bL[123]-\d\b', bare), line[:60])
        index = page('index.md')
        for p in all_pages():
            self.assertIn(f']({p.name})', index, p.name)
        # 12 の要件は、入口の「知りたいこと」の表から 1 回で届く
        for key, target in (('ODE・DAE の式', 'l1-2'), ('推奨されないソルバー', 'l2-7'), ('FMU（Co-Simulation）に同梱できる積分法', 'l3-5'), ('Rumoca', 'l3-4'),
                            ('ルンゲ＝クッタ法', 'l2-1'), ('Dormand–Prince', 'l2-2'), ('CFD・構造・回路', 'l3-8'), ('自分のモデルの式を、ほかの道具の積分器', 'l3-9'),
                            ('Dymola・Wolfram', 'l3-2'), ('ME の FMU', 'l3-6'), ('方法ごとの特性', 'l2-8'), ('剛性（stiff）', 'l1-5')):
            row = [l for l in index.splitlines() if l.startswith('|') and key in l]
            self.assertTrue(row and f']({target}-' in row[0], key)


class Terms(unittest.TestCase):
    BANNED = {'硬い': '剛い', '指数低減': 'index の低減', '次数低減': 'index の低減', '刻み幅': '刻み', '求根': '根探索', '適応刻み': '可変刻み', 'ステップ': '歩・刻み'}

    def test_no_variant_term_in_the_35_pages(self):
        self.assertEqual(len(all_pages()), 35)
        for p in all_pages() + [SOLVERS / 'index.md']:
            text = p.read_text(encoding='utf-8')
            for bad, good in self.BANNED.items():
                self.assertNotIn(bad, text, f'{p.name}: 「{bad}」は「{good}」にそろえる')

    def test_jacobian_is_written_in_katakana_in_prose(self):
        # S158（所有者の判断）: 地の文は「ヤコビアン」。コード・フラグ名・リンクの文字・英語の引用・見出し・「もっと深く」は対象外
        protected = re.compile(r'(`[^`]*`|\[[^\]]*\]\([^)]*\)|https?://\S+|「[^」ぁ-んァ-ヶ一-龥]*」|"[^"ぁ-んァ-ヶ一-龥]*")')
        for p in all_pages():     # index.md は並行のセッションが触るので、ここでは見ない
            fence, section = False, ''
            for line in p.read_text(encoding='utf-8').split('\n'):
                if line.startswith('```'):
                    fence = not fence
                if line.startswith('## '):
                    section = line
                if fence or line.startswith(('#', '| ヤコビアン | Jacobian |')) or section.startswith('## もっと深く'):   # 見出し、用語の対応表の行
                    continue
                self.assertNotIn('Jacobian', protected.sub('', line), f'{p.name}: 地の文の Jacobian は「ヤコビアン」にそろえる')

    def test_dassl_origin_is_written_the_same_way(self):
        # 手引きは DASPK2.0 を f2c で C にしたもの、1.27.2 のソースは DDASKR を呼ぶ。片方だけを書くページを作らない
        for name in ('l1-7-dae-events.md', 'l3-1-openmodelica-solvers.md', 'l3-3-libraries.md', 'l2-8-comparison.md'):
            text = page(name)
            self.assertIn('DASPK2.0', text, name)
            self.assertIn('DDASKR', text, name)
        self.assertIn('[362]', page('l3-3-libraries.md').split('## 出典')[1])
        self.assertIn('[474]', page('l1-7-dae-events.md').split('## 出典')[1])


class Sources(unittest.TestCase):
    OFFICIAL = {'raw.githubusercontent.com', 'api.github.com', 'doi.org', 'en.wikipedia.org', 'openmodelica.org', 'www.mathworks.com', 'precice.org',
                'specification.modelica.org', 'reference.wolfram.com', 'doc.cfd.direct', 'www.netlib.org', 'docs.sciml.ai', 'www.3ds.com',
                'opensees.github.io', 'fmi-standard.org', 'help.modelon.com', 'www.maplesoft.com', 'pypi.org', 'computing.llnl.gov', 'www.unige.ch',
                'arxiv.org', 'ngspice.sourceforge.io', 'docs.scipy.org', 'help.scilab.org', 'doc.simulationx.com', 'cache.industry.siemens.com', 'www.modelon.com'}
    NOT_OFFICIAL = {'catiahelp.azurewebsites.net', 'bigladdersoftware.com'}

    def test_hosts_are_known_and_unofficial_copies_are_labelled(self):
        refs = {int(m.group(1)): (m.group(2), line) for line in (ROOT / 'book/references.md').read_text(encoding='utf-8').splitlines()
                for m in [re.match(r'^\[(\d+)\] (https?://\S+)', line)] if m}
        seen = set()
        for p in all_pages():
            sources = p.read_text(encoding='utf-8').split('\n## 出典\n')[1]
            for n in re.findall(r'^- \[(\d+)\] \[', sources, re.M):
                url, line = refs[int(n)]
                host = urlparse(url).netloc
                seen.add(host)
                self.assertIn(host, self.OFFICIAL | self.NOT_OFFICIAL, f'{p.name} [{n}] {host}: 新しいホスト。公式かを確かめて、ここに足す')
                if host in self.NOT_OFFICIAL:
                    self.assertIn('公式のドメインではない', line, f'{p.name} [{n}]')
                    self.assertIn('公式のドメインではない', sources.split(f'- [{n}]')[1].split('\n')[0], f'{p.name} [{n}] の出典の行')
        self.assertTrue(self.NOT_OFFICIAL <= seen)


class Form(unittest.TestCase):
    def test_every_page_has_at_most_4000_chars_of_prose(self):
        for p in all_pages():
            self.assertLessEqual(prose_chars(p.read_text(encoding='utf-8')), 4000, p.name)

    def test_blank_lines_around_headings_tables_and_code(self):
        for p in all_pages() + [SOLVERS / 'index.md']:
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

    def test_mermaid_blocks_are_flowcharts_with_defined_nodes(self):
        # 描画そのものは tests/browser_ui.py（CI の browser ジョブ）。ここでは構文の骨格だけ
        found = 0
        for md in sorted((ROOT / 'book/deep-dive').glob('*/*.md')):
            for src in re.findall(r'^```mermaid\n(.*?)^```', md.read_text(encoding='utf-8'), re.M | re.S):
                found += 1
                lines = [l for l in src.splitlines() if l.strip()]
                self.assertRegex(lines[0], r'^(flowchart|graph) (TD|TB|LR|RL|BT)$', md.name)
                defined, used = set(), set()
                for l in lines[1:]:
                    defined |= set(re.findall(r'\b([A-Za-z][A-Za-z0-9_]*)(?=[\[\{\(])', l))
                    # 辺の端: `A -->|ラベル| B` の A と B
                    l2 = re.sub(r'\[[^\]]*\]|\{[^}]*\}|\([^)]*\)', '', l)
                    l2 = re.sub(r'\|[^|]*\|', '', l2)
                    used |= set(re.findall(r'\b[A-Za-z][A-Za-z0-9_]*\b', l2.replace('-->', ' ')))
                    for pair in ('[]', '{}', '()'):
                        self.assertEqual(l.count(pair[0]), l.count(pair[1]), f'{md.name}: {l}')
                    self.assertEqual(l.count('|') % 2, 0, f'{md.name}: {l}')
                self.assertFalse(used - defined, f'{md.name}: 定義のない節点 {used - defined}')
        self.assertGreaterEqual(found, 1)



# ---------------------------------------------------------------------------------------------------------------------
# S164: 新しい 10 ページ（S156・S159 の L1-9〜L3-12）の監査。読んで論証した指摘は、ここで再現してから直した
# ---------------------------------------------------------------------------------------------------------------------
import clocked  # noqa: E402
import stiff_rri as sr  # noqa: E402


class NewPagesClocks(unittest.TestCase):
    """L1-10: Ts = 1 の歩数が連続より少ない理由は、入力が滑らかだからではない（理由はティックの間の系の固有値。S207: これが成り立つのは 20 s・rtol 1e-6 の条件で、40 s や rtol 1e-8 では逆転する）。
    以前の説明（応答の発散で刻みが広がる）は S201 で誤りと分かった。この試験の主張は事実の数（試行の数）で、直した理由とは食い違わない。"""

    def test_with_a_stable_gain_the_clocked_run_needs_more_steps_than_the_continuous_one(self):
        self.assertGreater(clocked.radius(1.0, kp=4.0), 1)          # 元の例は Ts = 1 で不安定
        self.assertLess(clocked.radius(1.0, kp=1.0), 1)             # ゲイン 1 なら安定
        cont = clocked.adaptive_run(None, kp=1.0)['steps']
        held = clocked.adaptive_run(1.0, kp=1.0)['steps']
        self.assertEqual((cont, held), (98, 113))
        self.assertIn('連続 98 に対し `Ts = 1` s は 113', page('l1-10-clocks.md'))

    def test_without_the_relative_tolerance_the_unstable_case_also_needs_more_steps(self):
        cont = clocked.adaptive_run(None, rtol=0.0, atol=1e-6)['steps']
        held = clocked.adaptive_run(1.0, rtol=0.0, atol=1e-6)['steps']
        self.assertGreater(held, cont)
        self.assertLess(clocked.adaptive_run(1.0)['steps'], clocked.adaptive_run(None)['steps'])     # 元の条件（rtol あり）では少なく見える

    def test_the_page_no_longer_says_it_is_fewer_because_the_input_is_smooth(self):
        text = page('l1-10-clocks.md')
        self.assertNotIn('入力が区分定数で滑らかなので、歩数は連続より少なくなります', text)
        self.assertIn('入力が滑らかだからではありません', text)

    def test_the_60000_times_comparison_states_its_conditions_and_the_numbers_match_the_csv(self):
        rows = {float(r['step_s']): float(r['max_error']) for r in read('solver-extra-a/clock_align.csv')}
        self.assertGreater(rows[0.07] / rows[0.05], 6e4)
        text = page('l1-10-clocks.md')
        self.assertIn('割り切る刻み（0.05 s の 1.5e-7）の 6 万倍以上（0.07 s の 0.00924）', text)
        self.assertIn('種類が違うので、倍率は目安です', text)

    def test_ticks_are_not_events_only_in_the_continuous_partition_of_16_8(self):
        text = page('l1-10-clocks.md')
        self.assertEqual(text.count('仕様 16.8'), 2)
        self.assertIn('ふつうのクロックの領域では、ティックはイベントの時刻です', text)


class NewPagesStiff(unittest.TestCase):
    """L2-11: 最安の方法は探索の粗さで入れ替わる。次数低下の傾きは |hλ| が大きいときだけで、段次数の規則は Radau 型にだけ当てはまる。"""

    def test_cheapest_table_rows_come_from_the_fine_grid_not_the_doubling_grid(self):
        text = page('l2-11-radau-ros-imex.md')
        self.assertIn('候補は 3 から 3000 の 91 通り', text)
        self.assertEqual(len(sr.SEARCH_STEPS), 91)
        self.assertIn('| 1e-8 | 1986 歩 / 1092350 | 261 歩 / 153990 | 21 歩 / 93460 | 8 歩 / 123130 |', text)
        self.assertIn('1e-8 では Radau IIA 2 段、1e-10 では 3 段が最安', text)

    def test_the_stiff_error_scales_with_one_over_lambda_for_radau_and_euler_but_not_for_ros2(self):
        for m in (sr.BE1, sr.RADAU2, sr.RADAU3):
            e5, e6 = sr.pr_error(m, -1e5, 5), sr.pr_error(m, -1e6, 5)
            self.assertAlmostEqual(e5 / e6, 10.0, delta=0.2, msg=sr.name(m))
        r5, r6 = sr.pr_error('ros2', -1e5, 5), sr.pr_error('ros2', -1e6, 5)
        self.assertAlmostEqual(r5 / r6, 1.0, delta=0.01)
        self.assertIn('λ を 10 倍にすると誤差が約 10 分の 1', page('l2-11-radau-ros-imex.md'))

    def test_the_slope_goes_back_to_the_classical_order_when_the_stiffness_is_moderate(self):
        table = {sr.name(m): slope for m, errs, slope in sr.order_table(-100.0, (10, 20, 40, 80, 160))}
        self.assertGreater(table['Radau IIA 3 段'], 4.5)          # 剛いとき 2.97、λ = -100 では 4.89
        self.assertGreater(table['Radau IIA 2 段'], 2.7)          # 剛いとき 1.96
        stiff = {sr.name(m): slope for m, errs, slope in sr.order_table(-1e6, (5, 10, 20, 40))}
        self.assertAlmostEqual(stiff['ROS2'], 1.90, delta=0.02)    # 段次数 1 の規則には従わない
        self.assertIn('ROS2 には当てはめません（段次数 1 に対し 1.90）', page('l2-11-radau-ros-imex.md'))


class NewPagesInit(unittest.TestCase):
    """L1-9: omc が素の Newton の失敗する開始値を解く理由は、ログで確かめた（減衰つき Newton と Hybrd への切替）。CSV を読むだけで omc は呼ばない。"""

    def test_default_mixed_solver_falls_back_to_hybrd_only_at_start_zero(self):
        rows = {(r['flags'], r['override']): r for r in read('solver-extra-a/omc_init_nls.csv')}
        for t0, back in (('T0=-30', 'no'), ('T0=0', 'yes'), ('T0=30', 'no')):
            r = rows[('', t0)]
            self.assertEqual((r['first_solver'], r['fell_back_to_hybrd'], r['initialized']), ('Mixed (Newton/Homotopy)', back, 'yes'))
        self.assertEqual([rows[('', t)]['iterations'] for t in ('T0=-30', 'T0=0', 'T0=30')], ['11', '101', '33'])
        self.assertTrue(all(r['initialized'] == 'yes' for r in rows.values()))
        self.assertEqual(len(rows), 12)

    def test_the_page_states_the_reason_and_keeps_no_unverified_reason_line(self):
        text = page('l1-9-initialization.md')
        self.assertNotIn('理由は調べていません【未確認】', text)
        self.assertIn('omc の Newton は減衰つき', text)
        self.assertIn('開始値 0 で Newton が 101 回で収束せず、Hybrd に切り替えて解きました', text)
        self.assertIn('omc_init_nls.csv', text)


class NewPagesSensitivity(unittest.TestCase):
    """L2-12: 実験 2 は分解を別に数える数え方で、CVODES の共有とは違う。表の数字の内訳と、書き方を固定する。"""

    def test_extra_cost_is_20_factorizations_of_18_plus_560_per_parameter(self):
        rows = {int(r['parameters']): r for r in read('solver-extra-b/sens_cost.csv')}
        base = int(rows[1]['run_ops'])
        per = int(rows[2]['sensitivity_ops']) - int(rows[1]['sensitivity_ops'])
        self.assertEqual(per, 560)
        self.assertEqual(int(rows[1]['sensitivity_ops']) - base - per, 360)
        self.assertEqual(int(rows[10]['sensitivity_ops']), base + 360 + 10 * 560)
        self.assertAlmostEqual(per / base, 0.121, places=3)

    def test_the_page_does_not_call_the_per_step_factorization_shared_and_names_the_difference_from_cvodes(self):
        text = page('l2-12-sensitivity.md')
        self.assertNotIn('本体の分解と共用', text)
        self.assertIn('本体の分解とは別に数える', text)
        self.assertIn('CVODES の実装とは違います', text)
        self.assertIn('費用がパラメータの数に比例することは同じです', text)


class NewPagesLinks(unittest.TestCase):
    def test_l32_no_longer_says_simulationx_and_amesim_documents_do_not_exist(self):
        text = page('l3-2-other-tools.md')
        self.assertNotIn('公式の公開文書を見つけられませんでした', text)
        self.assertIn('l3-12-more-tools.md', text)

    def test_l18_symptom_row_for_initialization_links_l19(self):
        row = [l for l in page('l1-8-choosing.md').splitlines() if l.startswith('| 拘束がずれる、初期化に失敗する')]
        self.assertEqual(len(row), 1)
        self.assertIn('l1-9-initialization.md', row[0])


if __name__ == '__main__':
    unittest.main()
