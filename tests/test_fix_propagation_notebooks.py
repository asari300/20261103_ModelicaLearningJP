"""2026-12-23・24 の本文の直し（章 36・掘り下げ 77 ページ）が、marimo のノート（src/marimo/）と章の図解（book/figures/explainers/）に
古い言い方のまま残っていないかの監査（S211）の試験。標準ライブラリだけ、通信しない、omc・marimo を呼ばない。
ノートと図解のソースを文字列として読み、「古い言い方が無い」「直した条件の語がある」を確かめる。
再計算の記録は data/fix-propagation-notebooks-2026-12/（src/Python/figures/fix_propagation_notebooks_records.py が書く）で、ここでは読むだけ。

直した写し（どれも、ノート・図解の側が古く、ページの側が合っていた）:

- ch05 ノート: 局所誤差を 5/dt 回足した「最大誤差は dt/(2e)」は、単純な和の約 1/14（減衰するので）。ページ L1-4 は上限の見積もりと書く
- ch10 ノート: 「オンもオフも同じ長さ」「半周期」は、暖房と停止の定常点が帯の中心から等距離のときだけ（出力 2000 W ではオン 2006.7 s、停止 666.9 s）
- ch13 ノート: 壁の蓄熱だけで状態 3 つは、空気の容量を足すと 4 つ（壁 3 つと空気の RC 鎖の固有値は 4 つ）
- ch15 ノート・図解: VCLib は OpenModelica 1.27.2 で読み込みに失敗した記録がある（S111）。「実行した記録は無い」「配布元を読んだだけ」だけでは足りない
- ch36 ノート・図解: 「方式の差が消える」「差は見えない」は「ほぼ」（R = 2 で PID 46.57、ヒステリシス 48.00、MPC 47.86 kWh）
- ch22 図解: 初期化の前に決めるのは fixed のパラメータ（tunable は通信点で変えられる）
- ch09 図解: StaticPipe は貯めを持たないので、流量は過渡を経て落ち着くのでなく 0 秒から運転点
- ch28 図解: 実効の半幅 dt*Qmax/(2C) は上限で、実測は半分（0.015 に対して 0.0076 K）
- ch25 図解（Excalidraw）: H < 2/lam は Jacobi 型で部分が陽 Euler のときの限界（Gauss-Seidel 型は比で動く）
- dd_solver_cosim: 部品が Euler の連成の限界 2 は Jacobi 型（Gauss-Seidel 型は比 1 で 4、比 4 で 6.25、比 10 で約 2.5）
- dd_solver_init: 整合でない z0 の誤差は h·(z0 - z) で、刻みには 1 次でしか縮まない（ずれが「そのまま残る」のではない）
- dd_solver_order: 高次が総費用で得なのは目標が厳しいとき（0.1 V・刻みの上限 0.5 s では RK4 は Euler の 2 倍（40 回対 20 回））
- dd_solver_clock: ティックを積分器が着く点とする仕様は、連続時間の方程式をクロックの領域で解くとき
- src/marimo/README.md: 「ノートにしていないページ」が 4 ページだけを挙げていた（表の「対応ページ」に無い実在のページは 17。入口 book/deep-dive/optimization/index.md が先に直った）。
  ch29 の「Python の本物のサーバ処理」は「自作」（章 29 の直し）
"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / 'src/marimo'
EX = ROOT / 'book/figures/explainers'
DATA = ROOT / 'data/fix-propagation-notebooks-2026-12'

# ファイル: (消えているはずの古い言い方, 入っているはずの新しい言い方)
CASES = {
    NB / 'ch05_euler_stability.py': (
        ('5/dt 回積み上がり、最大誤差は約 **dt/(2e)**（t = 1 s）。',),
        ('上限の見積もり', '約 1/14')),
    NB / 'ch10_room_control.py': (
        ('（オンもオフも同じ長さ）', '| | 半周期 s |'),
        ('帯の中心から等距離なので、オンもオフも同じ長さ', '停止の長さ s（対称なら半周期）')),
    NB / 'ch13_aixlib_order_and_uses.py': (
        ('壁の蓄熱だけで状態は {_n} 個、時定数は最大 {_n} 個。',),
        ('空気の容量を足すと {_n + 1} 個', '容量は効いていた')),
    NB / 'ch15_heat_pump_cop.py': (
        ('VCLib や VCLibPy を実行した記録は、手元にも CI にも無い。', '版・対応ツールも未確認。'),
        ('S111', '`package.mo` が無く失敗した')),
    NB / 'ch36_capstone_sweep.py': (
        ('差が消える条件',),
        ('差がほぼ消える条件',)),
    NB / 'README.md': (
        ('ノートにしていないページ: L3-9', 'Python の本物のサーバ処理'),
        ('L1-8・L1-10・L1-11・L2-4・L2-6・L3-1〜L3-8', 'Python の自作のサーバ処理')),
    NB / 'dd_solver_clock.py': (
        ('ティックを積分器が着く点として扱う仕様',),
        ('クロックの領域で解くとき',)),
    NB / 'dd_solver_cosim.py': (
        ('`λ·H` が 2 前後で発散し', '05 章の陽 Euler の限界 `λ·H < 2` が連成にも現れる'),
        ('Jacobi 型なら比によらず', 'Gauss–Seidel 型の限界は比で動く')),
    NB / 'dd_solver_init.py': (
        ('`z0` のずれがそのまま残り', '刻みを縮めても、`z0` のずれに比例して残る'),
        ('刻みには 1 次でしか縮ま',)),
    NB / 'dd_solver_order.py': (
        ('1 歩が重くても、次数が高い方法のほうが総費用は小さい。',),
        ('目標がこれだけ厳しいと', '目標が厳しいほど高次が得')),
    EX / 'ch15-heat-pump-cop.src.html': (
        ('<td>無し。配布元の記述を読んだだけ</td>',),
        ('S111', 'VCLibPy は実行していない')),
    EX / 'ch22-fmu-call-flow.src.html': (
        ('出力は読み、パラメータは初期化の前に決める',),
        ('fixed のパラメータは初期化の前に決める',)),
    EX / 'ch09-pipe-flow.src.html': (
        ('<b>落ち着く</b>',),
        ('<b>決まる</b>',)),
    EX / 'ch28-controls-step.src.html': (
        ('（実効の半幅 0.015 K）', '（実効の半幅 0.090 K）'),
        ('実効の半幅の上限 0.015 K', '実効の半幅の上限 0.090 K')),
    EX / 'ch36-capstone-sweep.src.html': (
        ('近づき、差は見えない。',),
        ('差はほぼ見えない',)),
    EX / 'ch25-cosim-master.excalidraw': (
        ('"text": "陽 Euler の部分は\\nH が 2/lam',),
        ('"text": "Jacobi 型で\\n陽 Euler の部分は\\nH が 2/lam = 16000 s 未満"',)),
    EX / 'ch25-cosim-master-diagram.svg': (
        (),
        ('Jacobi 型で',)),
}


def rows(name):
    with (DATA / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


class StaleCopies(unittest.TestCase):
    def test_old_wording_gone_and_new_condition_present(self):
        for path, (old, new) in CASES.items():
            text = path.read_text(encoding='utf-8')
            for phrase in old:
                self.assertFalse(phrase in text, f'{path.name}: 古い言い方が残っている: {phrase}')
            for phrase in new:
                self.assertTrue(phrase in text, f'{path.name}: 直した条件の語が無い: {phrase}')

    def test_built_explainer_html_matches_source(self):
        # .src.html から作る .html（生成物）にも、直した語が入っている
        for name, phrase in (('ch15-heat-pump-cop', 'S111'), ('ch22-fmu-call-flow', 'fixed のパラメータ'), ('ch09-pipe-flow', '<b>決まる</b>'),
                             ('ch28-controls-step', '実効の半幅の上限'), ('ch36-capstone-sweep', '差はほぼ見えない')):
            built = (EX / f'{name}.html').read_text(encoding='utf-8')
            self.assertTrue(phrase in built, f'{name}.html は explainers:build で作り直していない')

    def test_excalidraw_box_fits_three_lines(self):
        scene = json.loads((EX / 'ch25-cosim-master.excalidraw').read_text(encoding='utf-8'))
        box = next(e for e in scene['elements'] if e['id'] == 'S')
        text = next(e for e in scene['elements'] if e['id'] == 'S_t')
        self.assertEqual(text['text'].count('\n'), 2)
        self.assertGreaterEqual(text['y'], box['y'])
        self.assertLessEqual(text['y'] + text['height'], box['y'] + box['height'])


class MarimoReadmeList(unittest.TestCase):
    """src/marimo/README.md が「ノートにしていないページ」として挙げる最適化のページが、表の「対応ページ」に無い実在のページと過不足なく一致する。"""

    def test_pages_without_a_notebook_are_all_listed(self):
        readme = (NB / 'README.md').read_text(encoding='utf-8')
        pages = {m.group(1).upper() for p in (ROOT / 'book/deep-dive/optimization').glob('l[123]-*.md')
                 for m in [re.match(r'(l[123]-\d+)-', p.name)] if m}
        rows = [line for line in readme.splitlines() if line.startswith('| [dd_optimization_')]
        linked = {m.upper() for line in rows for m in re.findall(r'/(l[123]-\d+)-', line)}
        paragraph = next(line for line in readme.splitlines() if line.startswith('ノートにしていないページ'))
        listed = set(re.findall(r'L[123]-\d+', paragraph.split('欠番')[0]))
        for lo, hi in re.findall(r'(L3-\d+)〜(L3-\d+)', paragraph):
            listed |= {f'L3-{n}' for n in range(int(lo[3:]), int(hi[3:]) + 1)}
        listed &= pages
        self.assertEqual(pages - linked, listed, '表に無い実在のページと、README が「ノートにしていない」と挙げたページが合わない')

    def test_notebook_counts_in_readme(self):
        readme = (NB / 'README.md').read_text(encoding='utf-8')
        names = [p.name for p in NB.glob('*.py')]
        notebooks = [n for n in names if not n.startswith('_')]
        self.assertEqual(len(notebooks), 69)
        self.assertIn('ノートブックは 69 本ある', readme)


class RecordedReproductions(unittest.TestCase):
    """ノート・図解の側が古いと決めた根拠の計算（再計算の記録を読む）。"""

    def test_ch05_euler_sum_is_an_upper_bound(self):
        for r in rows('euler_error_sum.csv'):
            self.assertAlmostEqual(float(r['sum_over_max']), 13.5, delta=0.2)
            self.assertAlmostEqual(float(r['max_error_v']) / float(r['dt_over_2e']), 1.0, delta=0.01)

    def test_ch10_on_off_symmetric_only_for_default(self):
        by = {(r['qmax_w'], r['tout_k']): r for r in rows('room_on_off.csv')}
        self.assertAlmostEqual(float(by[('3000', '278.15')]['on_minus_off_s']), 0.0, delta=0.01)
        self.assertGreater(float(by[('2000', '278.15')]['on_minus_off_s']), 1000.0)
        self.assertLess(float(by[('4000', '278.15')]['on_minus_off_s']), -100.0)

    def test_ch13_air_capacity_adds_a_fourth_time_constant(self):
        by = {r['model']: r for r in rows('aixlib_states.csv')}
        self.assertEqual(by['walls only']['states'], '3')
        self.assertEqual(by['walls plus air capacity']['states'], '4')
        self.assertEqual(len(by['walls plus air capacity']['time_constants_s'].split()), 4)

    def test_cosim_jacobi_euler_limit_is_two_for_every_ratio(self):
        table = rows('cosim_euler_limits.csv')
        self.assertTrue(all(abs(float(r['jacobi_euler_limit']) - 2.0) < 1e-6 for r in table))
        self.assertGreater(len({r['gs_euler_limit'] for r in table}), 2)

    def test_init_error_shrinks_only_first_order_for_inconsistent_z0(self):
        by = {r['z0']: r for r in rows('init_first_step.csv')}
        self.assertAlmostEqual(float(by['1']['ratio_0.02_to_0.01']), 2.0, delta=0.1)
        self.assertAlmostEqual(float(by['0']['ratio_0.02_to_0.01']), 4.0, delta=0.1)

    def test_order_rk4_not_cheapest_at_loose_target(self):
        by = {r['target_V']: r for r in rows('order_work_by_target.csv')}
        self.assertEqual(by['0.1']['rk4_cheapest'], 'no')
        self.assertEqual(by['0.001']['rk4_cheapest'], 'yes')

    def test_mpc_measured_half_width_is_half_of_the_bound(self):
        for r in rows('mpc_halfwidth.csv'):
            self.assertAlmostEqual(float(r['measured_late_deviation_k']) / float(r['bound_dt_qmax_over_2c_k']), 0.5, delta=0.02)

    def test_capstone_energies_differ_at_r2(self):
        by = {r['controller']: float(r['energy_kwh']) for r in rows('capstone_energy_r2.csv')}
        self.assertLess(by['pid'], 47.0)
        self.assertAlmostEqual(by['hysteresis'], 48.0, places=6)


if __name__ == '__main__':
    unittest.main()
