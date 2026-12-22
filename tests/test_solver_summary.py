"""ソルバーの掘り下げ資料 L1-8（選び方の早見）と L2-8（比較表）の試験（S145）。標準ライブラリだけ、通信しない、数秒。

2 ページは、ほかのページの数字をまとめたものなので、数字は既存の CSV から読み直して照合する。
照合するもの: まとめの CSV（data/solver-summary/summary.csv）と図のモジュール、2 ページの表の行、特性表の数字、
「読むページ」のページ名が実在すること、出典の番号が book/references.md にあること、入口 index.md の 2 行、残る「準備中」が 0 であること。
"""
import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOLVERS = ROOT / 'book/deep-dive/solvers'
FIG = ROOT / 'src/Python/figures'
sys.path.insert(0, str(FIG))
import fig_solver_summary as fs  # noqa: E402

L18 = (SOLVERS / 'l1-8-choosing.md').read_text(encoding='utf-8')
L28 = (SOLVERS / 'l2-8-comparison.md').read_text(encoding='utf-8')
INDEX = (SOLVERS / 'index.md').read_text(encoding='utf-8')


def read(rel):
    with (ROOT / 'data' / rel).open(newline='') as f:
        return list(csv.DictReader(f))


def pages():
    return {f"L{m.group(1)}-{m.group(2)}" for p in SOLVERS.glob('l*.md') for m in [re.match(r'l([123])-(\d+)-', p.name)] if m}


def g(x):
    return f'{float(x):.4g}'


def table_cells(text, header_start):
    """The body rows of the table whose header row starts with header_start, as lists of cells."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(header_start):
            out = []
            for row in lines[i + 2:]:
                if not row.startswith('|'):
                    break
                out.append([c.strip() for c in row.strip().strip('|').split('|')])
            return out
    raise AssertionError(f'table not found: {header_start}')


class SummaryCsv(unittest.TestCase):
    def test_csv_matches_the_module_and_the_inputs_exist(self):
        rows = read('solver-summary/summary.csv')
        self.assertEqual(len(rows), 51)
        self.assertEqual(rows, [{k: v for k, v in r.items()} for r in fs.rows_all()])
        for r in rows:
            for src in re.split(r'、', r['source']):
                name = src if '/' in src else 'solvers/' + src
                self.assertTrue((ROOT / 'data' / name).is_file(), name)

    def test_every_row_of_the_csv_is_in_the_l28_page(self):
        for lines in fs.table_rows().values():
            for line in lines:
                self.assertIn(line, L28)

    def test_numbers_are_read_not_typed(self):
        # 同じ RC の omc の数字が、L3-1 の CSV の値と一致する
        om = {r['method']: r for r in read('solver-om/methods.csv') if r['model'] == 'RC' and r['build'] == 'default'}
        summary = {r['method']: r for r in read('solver-summary/summary.csv') if r['problem'] == 'rc' and r['tool'] == fs.OM}
        for m, r in summary.items():
            self.assertEqual(r['max_error'], g(om[m]['max_error']), m)
            self.assertEqual(r['cost'], om[m]['f_calls'], m)


class L28Numbers(unittest.TestCase):
    def test_stability_limits(self):
        limits = {r['method']: r for r in read('solvers/stability_limits.csv')}
        row = {name: next(c for c in table_cells(L28, '| 方法 | 陽・陰') if c[0].startswith(name)) for name in ('前進 Euler', 'RK4', 'Dormand–Prince 5(4)')}
        self.assertTrue(row['前進 Euler'][5].startswith(limits['Euler']['real_axis_limit']))
        self.assertTrue(row['RK4'][5].startswith(limits['RK4']['real_axis_limit']))
        self.assertIn(limits['RK4']['imag_axis_limit'], row['RK4'][5])
        self.assertTrue(row['Dormand–Prince 5(4)'][5].startswith(limits['Dormand-Prince 5(4)']['real_axis_limit']))
        self.assertIn(limits['Dormand-Prince 5(4)']['imag_axis_limit'], row['Dormand–Prince 5(4)'][5])

    def test_bdf_adams_and_l_stability(self):
        bdf = {r['k']: r for r in read('solvers/bdf_stability.csv')}
        self.assertIn(f"{float(bdf['3']['wedge_angle_degrees']):.2f}", L28)
        self.assertIn(f"{float(bdf['6']['wedge_angle_degrees']):.2f}", L28)
        adams = {(r['kind'], r['order']): r for r in read('solvers/adams.csv')}
        ab = ', '.join(f"{float(adams[('AB', str(k))]['real_axis_limit']):.4f}" for k in (1, 2, 3, 4))
        self.assertEqual(ab, '-2.0000, -1.0000, -0.5455, -0.3000')
        for key, text in ((('AM', '3'), '-6.0000'), (('AM', '4'), '-3.0000')):
            self.assertEqual(f"{float(adams[key]['real_axis_limit']):.4f}", text)
            self.assertIn(text, L28)
        for text in ('-2.0000', '-1.0000', '-0.5455', '-0.3000'):
            self.assertIn(text, L28)
        # L 安定: |R(-1000)| of backward Euler and of the trapezoid rule
        lim = {r['method']: r for r in read('solvers/stability_limits.csv')}
        self.assertEqual(g(lim['Backward Euler']['abs_R_at_minus_1000']), '0.000999')
        self.assertEqual(g(lim['Trapezoid']['abs_R_at_minus_1000']), '0.996')
        self.assertIn('0.000999', L28)
        self.assertIn('0.996', L28)

    def test_cost_and_event_numbers_in_the_table(self):
        om = {(r['model'], r['method']): r for r in read('solver-om/methods.csv') if r['build'] == 'default'}
        for model, method in (('RC', 'dassl'), ('Stiff2', 'dassl'), ('RoomControl', 'dassl')):
            self.assertIn(om[(model, method)]['f_calls'], L28)
        flags = [r for r in read('solver-om/flags.csv') if r['model'] == 'RoomControl' and r['method'] == 'dassl' and r['flags'] == '-noRootFinding'][0]
        self.assertIn(g(flags['max_error']), L28)
        self.assertIn(flags['steps'], L28)
        fixed = [r for r in read('solvers/heater_fixed.csv') if r['dt_s'] == '0.0625'][0]
        self.assertIn(g(fixed['max_error_jump_inside_step']), L28)
        self.assertIn(g(fixed['max_error_event_located']), L28)
        chain = {r['method']: r for r in read('solvers/explicit_vs_implicit.csv') if r['n'] == '100'}
        for m in ('RK4', 'backward Euler'):
            self.assertIn(chain[m]['ops_dense'], L28)
        self.assertIn(chain['backward Euler']['ops_tridiagonal'], L28)
        self.assertIn(chain['BDF2']['f_evaluations'], L28)
        two = {r['dt_s']: r for r in read('solvers/two_mode.csv')}
        self.assertIn(two['0.0025']['explicit_diverged_at_step'], L28)
        self.assertIn(g(two['0.02']['implicit_error_after_0.1_s_v']), L28)


class L18Numbers(unittest.TestCase):
    def test_symptom_table_numbers(self):
        two = {r['dt_s']: r for r in read('solvers/two_mode.csv')}
        self.assertIn(f"{two['0.0025']['explicit_diverged_at_step']} 歩目に発散", L18)
        om = {(r['model'], r['method']): r for r in read('solver-om/methods.csv') if r['build'] == 'default'}
        self.assertEqual(om[('Stiff2', 'euler')]['max_error'], 'inf')
        tol = [r for r in read('solver-om/fmu_tolerance.csv') if r['fmu'] == 'ThermalPlantCVODE']
        self.assertEqual({r['max_error_K'] for r in tol}, {'0.0005793'})
        self.assertIn('0.0005793 K', L18)
        t = {(r['model'], r['method'], r['tolerance']): r for r in read('solver-om/tolerance.csv')}
        self.assertIn(t[('RoomControl', 'dassl', '1e-3')]['max_error'], L18)
        self.assertIn(t[('RoomControl', 'dassl', '1e-4')]['max_error'], L18)
        slopes = {r['dt_s']: r for r in read('solvers/order_slopes.csv')}
        self.assertEqual(g(slopes['0.0009765625']['max_error_rk4_v']), '3.442e-15')
        self.assertIn('3.44e-15', L18)
        self.assertIn('2.44e-15', L18)
        cv = {(r['fmpy'], r['variant']): r for r in read('solver-borrow/cvode_events.csv')}
        self.assertEqual(cv[('0.3.26', 'stock')]['switches'], '68')
        self.assertEqual(cv[('0.3.26', 'CVode re-initialised after every state event')]['switches'], '127')
        self.assertIn('68 / 127', L18)
        self.assertEqual(g(om[('RoomControl', 'dassl')]['max_error']), '0.0122')
        self.assertEqual(g(om[('RoomControl', 'gbode')]['max_error']), '1.555e-05')
        drift = read('solvers/constraint_drift.csv')[0]
        self.assertEqual((drift['dt_s'], g(drift['max_abs_g_0_10_s']), g(drift['max_abs_g_20_40_s'])), ('0.1', '0.01594', '0.2816'))
        self.assertIn('0.01594', L18)
        self.assertIn('0.2816', L18)
        self.assertEqual(333333000 // 1998, 166833)
        self.assertIn('166833', L18)
        cosim = [r for r in read('solver-cosim/stability_limits.csv') if r['scheme'] == 'jacobi-euler' and r['C2_over_C1'] == '1'][0]
        self.assertEqual(cosim['lam_H_max'], '2.0000')

    def test_flag_comparison_table_matches_the_csv(self):
        t = {(r['model'], r['method'], r['tolerance']): r for r in read('solver-om/tolerance.csv')}
        rows = table_cells(L18, '| 実行 | RC')
        want = {('dassl', '1e-6'): 0, ('dassl', '1e-8'): 1, ('gbode', '1e-6'): 2}
        for (method, tol), i in want.items():
            cells = rows[i][1:]
            for model, cell in zip(('RC', 'Stiff2', 'RoomControl'), cells):
                r = t[(model, method, tol)]
                self.assertEqual(cell, f"{r['f_calls']}、{r['max_error']}", (model, method, tol))
        self.assertEqual(t[('RoomControl', 'dassl', '1e-3')]['max_error'], '0.01092')
        self.assertEqual(t[('RoomControl', 'gbode', '1e-3')]['max_error'], '0.01541')
        # gbode は 1e-6 で dassl・ida・cvode・gbode のうち最大誤差が最小（3 モデル）
        om = {(r['model'], r['method']): float(r['max_error']) for r in read('solver-om/methods.csv') if r['build'] == 'default' and r['max_error'] not in ('', 'inf')}
        for model in ('RC', 'Stiff2', 'RoomControl'):
            self.assertEqual(min(('dassl', 'ida', 'cvode', 'gbode'), key=lambda m: om[(model, m)]), 'gbode', model)


class Links(unittest.TestCase):
    def test_every_page_label_in_the_tables_exists(self):
        have = pages()
        self.assertEqual(len(have), 35)
        for name, text in (('l1-8', L18), ('l2-8', L28)):
            for label in set(re.findall(r'\bL[123]-\d+\b', text)):
                self.assertIn(label, have, f'{name}: {label}')

    def test_mermaid_labels_exist_and_the_figure_is_there(self):
        block = re.search(r'```mermaid\n(.*?)```', L18, re.S)
        self.assertIsNotNone(block)
        self.assertTrue(block.group(1).startswith('flowchart TD'))
        have = pages()
        found = set(re.findall(r'\bL[123]-\d+\b', block.group(1)))
        self.assertGreaterEqual(len(found), 15)
        self.assertTrue(found <= have)
        for question in ('切替や不連続', '剛い', '代数方程式', '精度と速さ', '実時間', 'FMU', '連成'):
            self.assertIn(question, block.group(1))

    def test_every_link_target_exists(self):
        for text in (L18, L28):
            for target in re.findall(r'\]\(([^)#]+\.md)\)', text):
                if target.startswith('http'):
                    continue
                self.assertTrue((SOLVERS / target).resolve().is_file(), target)

    def test_reference_numbers_are_in_references_md(self):
        refs = {int(m.group(1)): m.group(2) for line in (ROOT / 'book/references.md').read_text(encoding='utf-8').splitlines() for m in [re.match(r'^\[(\d+)\] (https?://\S+)', line)] if m}
        for text in (L18, L28):
            body, sources = text.split('\n## 出典\n')
            used = {int(x) for x in re.findall(r'(?<![\]\w])\[(\d+)\](?!\()', body)}
            self.assertTrue(used <= set(refs), used - set(refs))
            for n, url in re.findall(r'^- \[(\d+)\] \[[^\]]+\]\((\S+?)\)（確認日', sources, re.M):
                self.assertEqual(refs[int(n)], url)
            self.assertEqual({int(n) for n in re.findall(r'^- \[(\d+)\]', sources, re.M)}, used)
            self.assertTrue(all(n < 700 or 920 <= n <= 949 for n in used), 'この 2 ページは、S172 の 920〜949 のほかは新しい出典を足さない')

    def test_index_lists_both_pages_and_no_page_is_left_in_preparation(self):
        self.assertIn('| L1-8 | [ソルバーの選び方（早見）](l1-8-choosing.md)', INDEX)
        self.assertIn('| L2-8 | [特性・アルゴリズム・実装の比較表](l2-8-comparison.md)', INDEX)
        self.assertIn('(l1-8-choosing.md)', INDEX.split('## 段とページの一覧')[0])
        self.assertIn('(l2-8-comparison.md)', INDEX.split('## 段とページの一覧')[0])
        for p in SOLVERS.glob('*.md'):
            self.assertNotIn('準備中', p.read_text(encoding='utf-8'), p.name)


if __name__ == '__main__':
    unittest.main()
