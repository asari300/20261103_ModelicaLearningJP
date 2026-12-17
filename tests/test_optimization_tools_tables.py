"""最適化の掘り下げ L3-6（Python ライブラリの対応表）と L3-7（商用ツールの対応表）の、表と台帳と CSV の対応を見る（S146）。通信しない。

見るもの:
- 出典の列を持つ表のすべての行が、`[番号]（取得状態）` を 1 つ以上持ち、番号が references.md と台帳（sources-book.json）に在り、
  括弧の取得状態が台帳の read_level と一致し、番号がページの出典の節に定義されていること。
- 冒頭の近くに「未実行」と書いてあること。L3-6 のコードブロックは、S163 から、この版で実行した呼び出しで、「未実行」の語が無いこと（S146 では公式の例の引用で、各ブロックに「未実行」があった）。
- このセッションが足した [710]〜[759] が台帳に 50 件あり、すべて本文で、2 つのページがすべて引いていること（[759] は S146 では 404 で外し、S151 で [748] のリンクをそのまま取って足した）。
- data/optimization-tools-libs/py_packages.csv と commercial.csv が、ページの表・台帳の URL と取得状態に合うこと。
- 「同じ点」に書いた自作の値が、src/Python/optimization/ のソースの文字列と合うこと。
"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPT = ROOT / 'book/deep-dive/optimization'
PAGES = {'L3-6': OPT / 'l3-6-py-libs.md', 'L3-7': OPT / 'l3-7-commercial.md'}
LEDGER = {s['id']: s for s in json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))['sources']}
LEGEND = {'body': '本文', 'partial': '一部', 'summary': '要旨', 'not_fetched': '未取得', 'unknown': '不明'}
REFS = (ROOT / 'book/references.md').read_text(encoding='utf-8')
CITE = re.compile(r'\[(\d+)\]（([^）]+)）')
MINE = range(710, 760)
REUSED = {470, 477, 478, 577, 578, 640, 643}
RUN = {900, 901, 902}          # S163 が L3-6 に足した出典（pip の文書と PyPI の JSON）
SRC = ROOT / 'src/Python/optimization'


def read(name):
    return PAGES[name].read_text(encoding='utf-8')


def csv_rows(path):
    return list(csv.DictReader((ROOT / path).read_text(encoding='utf-8').splitlines()))


def tables(text, last_header='出典'):
    """最後の見出しセルが last_header の表の、データ行（セルの一覧）。"""
    rows, header = [], None
    for line in text.split('\n## 出典')[0].splitlines():
        if not line.startswith('|'):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if header is None:
            header = cells
        elif not set(''.join(cells)) <= set('- :'):
            if header[-1] == last_header:
                rows.append(cells)
    return rows


def body_numbers(text):
    body = re.sub(r'^```.*?^```\n?', '', text.split('\n## 出典')[0], flags=re.M | re.S)
    return {int(n) for n in re.findall(r'(?<![\]\w])\[(\d+)\](?!\()', body)}


class RowsMatchSources(unittest.TestCase):
    def test_every_table_row_has_a_source_with_the_ledger_status(self):
        for name in PAGES:
            text = read(name)
            rows = tables(text)
            self.assertGreaterEqual(len(rows), 15, name)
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

    def test_not_run_is_stated_near_the_top_and_in_every_code_block(self):
        for name in PAGES:
            text = read(name)
            self.assertIn('未実行', '\n'.join(text.splitlines()[:18]), name)
            for block in re.findall(r'^```(\w*)\n(.*?)^```', text, re.M | re.S):
                if block[0] == 'python':
                    self.assertEqual(block[1].count('未実行'), 0, name)
            if name == 'L3-6':
                self.assertIn('この版で実行したもの', text, name)

    def test_no_price_or_ranking_words_are_used_as_claims(self):
        for name in PAGES:
            text = read(name)
            for word in ('最も優れ', '最良のツール', 'おすすめ', '円/月', 'ドル'):
                self.assertNotIn(word, text, name)


class LedgerForThisSession(unittest.TestCase):
    def test_numbers_710_to_759(self):
        mine = {n: s for n, s in LEDGER.items() if n in MINE}
        self.assertEqual(sorted(mine), list(MINE))
        self.assertEqual({s['read_level'] for s in mine.values()}, {'body'})
        self.assertIn(759, LEDGER)
        self.assertNotIn(760, LEDGER)
        for s in mine.values():
            self.assertEqual(s['chapters'], ['deep-dive'])
            self.assertEqual(s['checked_on'], '2026-12-17')

    def test_the_pages_cite_exactly_these_numbers_and_the_reused_ones(self):
        used = body_numbers(read('L3-6')) | body_numbers(read('L3-7'))
        self.assertEqual(used & set(MINE), set(MINE))
        self.assertTrue(used - set(MINE) <= REUSED | RUN, used - set(MINE) - REUSED - RUN)
        self.assertEqual(body_numbers(read('L3-6')) & RUN, RUN)

    def test_official_domains_for_the_commercial_page(self):
        allowed = ('https://www.3ds.com/', 'https://help.modelon.com/', 'https://www.mathworks.com/', 'https://reference.wolfram.com/')
        for n in range(744, 760):
            self.assertTrue(LEDGER[n]['url'].startswith(allowed), n)


class Csv(unittest.TestCase):
    def test_py_packages_match_the_page_and_the_ledger(self):
        text = read('L3-6')
        rows = csv_rows('data/optimization-tools-libs/py_packages.csv')
        self.assertEqual(len(rows), 9)
        for r in rows:
            cells = f"| {r['package']} | {r['pypi_version']} | {r['pypi_released']} | {r['github_repo']} | {r['github_archived']} | {r['github_pushed']} |"
            self.assertIn(cells, text, r['package'])
            self.assertIn(f"[{r['source']}]（本文）", text.split(cells)[1].split('\n')[0], r['package'])
            self.assertIn(int(r['source']), LEDGER)
            self.assertEqual(r['checked_on'], '2026-12-17')

    def test_commercial_csv_matches_the_ledger(self):
        rows = csv_rows('data/optimization-tools-libs/commercial.csv')
        self.assertEqual(len(rows), 17)
        page = read('L3-7')
        for r in rows:
            n = int(r['source'])
            self.assertEqual(r['url'], LEDGER[n]['url'], n)
            self.assertEqual(r['read_level'], LEDGER[n]['read_level'], n)
            self.assertIn(f'[{n}]', page.split('\n## 出典')[0], n)
            self.assertIn(r['tool'], page)


class OwnValuesMatchTheSource(unittest.TestCase):
    """L3-6 の「同じ点・違う点」に書いた自作の値が、実装の文字列と合う。"""

    def src(self, name):
        return (SRC / name).read_text(encoding='utf-8')

    def test_values(self):
        page = read('L3-6')
        self.assertIn('LEVELS = 4', self.src('sensitivity.py'))
        self.assertIn('DELTA = LEVELS / (2.0 * (LEVELS - 1))', self.src('sensitivity.py'))
        self.assertIn('水準 4、Δ = 2/3', page)
        self.assertIn('F=0.5, CR=0.9', self.src('globalopt.py'))
        self.assertIn('F 0.5、CR 0.9', page)
        self.assertIn('ETA_C, ETA_M, P_CROSS = 15.0, 20.0, 0.9', self.src('nsga2.py'))
        self.assertIn('SBX の η 15・確率 0.9・突然変異の η 20', page)
        self.assertIn('ftol=1e-12, xtol=1e-8', self.src('search.py'))
        self.assertIn('`ftol` 1e-12・`xtol` 1e-8', page)
        self.assertIn('c1=1e-4', self.src('gradient.py'))
        self.assertIn('NOISE = 1e-6', self.src('gpbo.py'))
        self.assertIn('nugget 1e-6', page)
        self.assertIn('statistics.stdev', self.src('sensitivity.py'))
        self.assertIn('ddof=1', page)
        self.assertIn('def latin_hypercube(n, k, rng)', self.src('doe.py'))
        self.assertIn('latin_hypercube(n, k, rng)', page)
        self.assertIn('def estimate(f, k, n, seed)', self.src('sobol.py'))
        self.assertIn('return out, n * (k + 2)', self.src('sobol.py'))
        self.assertIn('N(k+2)', page)


if __name__ == '__main__':
    unittest.main()
