"""18 章の表と出典が、図のモジュール fig_fossee_map.py の表と一致することを守る（S091）。

読むのは本文とモジュールだけで、通信しない。FOSSEE のページの内容が今も同じかは、この試験では分からない（確認日つきの記録）。
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/figures'))

import fig_fossee_map as fm

CHAPTER = (ROOT / 'book/chapters/18-fossee.md').read_text(encoding='utf-8')


class Fossee(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            cls.values = fm.build(Path(tmp))

    def test_keyword_table_matches_the_module(self):
        rows = re.findall(r'(?m)^\| ([a-z ]+) \| (\d+) \| ([0-9・]+) \|$', CHAPTER)
        want = [(k, self.values[f'kw_{lab}'], ch) for k, ch, lab in fm.KEYWORDS]
        self.assertEqual(rows, want)

    def test_counts_are_derived_from_the_listed_titles(self):
        self.assertEqual(len(fm.BOOKS), 68)
        self.assertEqual(sum(int(self.values[f'y{y}']) for y in fm.YEARS), 68)
        self.assertEqual(int(self.values['sum3']) - int(self.values['heat_fluid']), int(self.values['union3']))

    def test_every_cited_number_is_listed_under_the_constraints_section(self):
        body, _, listing = CHAPTER.partition('## 制約と出典')
        listed = set(re.findall(r'(?m)^- \[(\d+)\] https://', listing))
        cited = set(re.findall(r'\[(\d+)\]', body)) - {'02', '17', '19'}
        cited = {n for n in cited if not re.search(r'\[%s\]\(' % n, body)}
        self.assertLessEqual(cited, listed)
        for row in fm.RESOURCES:
            self.assertIn(row[2], listed)

    def test_dates_and_sources_are_stated(self):
        self.assertIn(fm.CHECKED, CHAPTER)
        for text in ('【未確認】', '要旨のみ', '取得も実行もしていない'):
            self.assertIn(text, CHAPTER)


if __name__ == '__main__':
    unittest.main()
