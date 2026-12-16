"""L3-2（ほかのツールのソルバー）と L3-3（ライブラリのソルバー）の、表の行と出典の対応を見る（S136）。通信しない。

見るもの:
- 出典の列を持つ表のすべての行が、`[番号]（取得状態）` を 1 つ以上持ち、番号が references.md と台帳（sources-book.json）に在り、
  括弧の取得状態が台帳の read_level と一致し、番号がページの出典の節に定義されていること。
- 冒頭の近くに「未実行」と書いてあること（商用ツールとライブラリを動かしていない、という約束）。
- このセッションが足した [460]〜[478] が台帳に 19 件あり、取得できなかった [476] が未取得、PDF の文字抽出の [477]・[478] が一部であること。
- 公式のドメインでない写し（[460]）が、公式の表と同列に置かれていないこと（専用の節か、行に「公式と未確認」の語）。
- ページが引いた既存の実行結果の数字が、data/ の CSV と合うこと。
"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOLVERS = ROOT / 'book/deep-dive/solvers'
PAGES = {'L3-2': SOLVERS / 'l3-2-other-tools.md', 'L3-3': SOLVERS / 'l3-3-libraries.md'}
LEDGER = {s['id']: s for s in json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))['sources']}
LEGEND = {'body': '本文', 'partial': '一部', 'summary': '要旨', 'not_fetched': '未取得', 'unknown': '不明'}
REFS = (ROOT / 'book/references.md').read_text(encoding='utf-8')
CITE = re.compile(r'\[(\d+)\]（([^）]+)）')


def read(name):
    return PAGES[name].read_text(encoding='utf-8')


def source_tables(text):
    """最後の見出しセルが「出典」の表の、データ行（セルの一覧）。自作の実装の表（出典の列なし）は含まない。"""
    rows, header = [], None
    for line in text.split('\n## 出典')[0].splitlines():
        if not line.startswith('|'):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if header is None:
            header = cells
        elif not set(''.join(cells)) <= set('- :'):
            if header[-1] == '出典':
                rows.append(cells)
    return rows



def csv_rows(path):
    return list(csv.DictReader((ROOT / path).read_text(encoding='utf-8').splitlines()))


class RowsMatchSources(unittest.TestCase):
    def test_every_table_row_has_a_source_with_the_ledger_status(self):
        for name in PAGES:
            text = read(name)
            rows = source_tables(text)
            self.assertGreaterEqual(len(rows), 20, name)
            listed = {int(m) for m in re.findall(r'^- \[(\d+)\] ', text.split('\n## 出典')[1], re.M)}
            for cells in rows:
                cites = CITE.findall(cells[-1])
                self.assertTrue(cites, f'{name}: 出典の無い行 {cells[0]}')
                self.assertEqual(re.sub(CITE, '', cells[-1]).replace('・', '').strip(), '', f'{name}: {cells[0]} の出典の欄に余分な字')
                for number, label in cites:
                    n = int(number)
                    self.assertIn(n, LEDGER, f'{name}: [{n}] が台帳に無い')
                    self.assertEqual(label, LEGEND[LEDGER[n]['read_level']], f'{name}: [{n}] の取得状態')
                    self.assertIn(f'[{n}] https', REFS, f'{name}: [{n}] が references.md に無い')
                    self.assertIn(n, listed, f'{name}: [{n}] が出典の節に無い')

    def test_not_run_is_stated_near_the_top(self):
        for name in PAGES:
            self.assertIn('未実行', '\n'.join(read(name).splitlines()[:16]), name)

    def test_l3_2_names_the_tools_and_their_unreached_ones(self):
        text = read('L3-2')
        for word in ('Dymosim', 'Wolfram', 'Modelon', 'MapleSim', 'Simulink', 'Simscape', 'SimulationX', 'Amesim'):
            self.assertIn(word, text)
        self.assertIn('優劣', text)


class LedgerForThisSession(unittest.TestCase):
    def test_numbers_460_to_478(self):
        mine = {n: s for n, s in LEDGER.items() if 460 <= n <= 478}
        self.assertEqual(sorted(mine), list(range(460, 479)))
        self.assertEqual({n: s['read_level'] for n, s in mine.items() if s['read_level'] != 'body'},
                         {476: 'not_fetched', 477: 'partial', 478: 'partial'})
        for s in mine.values():
            self.assertEqual(s['chapters'], ['deep-dive'])
            self.assertIn('S136', s['read_level_note'])

    def test_every_number_the_pages_use_in_the_range_is_defined_there(self):
        for name in PAGES:
            text = read(name)
            used = {int(n) for n in re.findall(r'(?<![\]\w])\[(4[67]\d)\](?!\()', text.split('\n## 出典')[0])}
            self.assertTrue(used <= set(range(460, 479)), name)


class UnofficialCopy(unittest.TestCase):
    def test_460_is_marked_as_not_official(self):
        self.assertIn('公式のドメインではない写し', LEDGER[460]['title'])
        self.assertRegex(REFS, r'\[460\] \S+ — [^\n]*公式のドメインではない写し')
        text = read('L3-2')
        self.assertNotIn('Dymola の文書（Dymosim）', text)
        heading = None
        for line in text.split('\n## 出典')[0].splitlines():
            if line.startswith('## '):
                heading = line
            if line.startswith('|') and '[460]' in line:
                self.assertTrue('公式と確かめられなかった' in (heading or '') or '公式と未確認' in line, line[:60])

    def test_official_dymola_documents_are_on_the_vendor_domain(self):
        for n in (477, 478):
            self.assertRegex(LEDGER[n]['url'], r'^https://www\.3ds\.com/')


class QuotedResults(unittest.TestCase):
    def test_numbers_from_existing_runs_match_the_csv(self):
        text = read('L3-3')
        om = {(r['model'], r['method']): r for r in csv_rows('data/solver-om/methods.csv') if r['build'] == 'default'}
        for method in ('dassl', 'ida', 'cvode'):
            r = om[('Stiff2', method)]
            self.assertIn(f"| {method} | {r['steps']} | {r['f_calls']} | {r['max_error']} |", text)
        steps = {r['intervals']: r['steps'] for r in csv_rows('data/solver-om/intervals.csv') if (r['model'], r['method']) == ('RC', 'cvode')}
        self.assertIn(f"{steps['50']}・{steps['500']}・{steps['5000']} 歩", text)
        evals = [r['f_evaluations'] for r in csv_rows('data/solvers/adaptive_tolerance.csv')]
        self.assertIn('・'.join(evals) + ' 回', text)
        angles = {r['k']: r['wedge_angle_degrees'] for r in csv_rows('data/solvers/bdf_stability.csv')}
        self.assertIn(f"BDF3 で {float(angles['3']):.2f} 度、BDF6 で {float(angles['6']):.2f} 度", text)


if __name__ == '__main__':
    unittest.main()
