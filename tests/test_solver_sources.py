"""S119 のソルバー調査の台帳（doc/research/sources-solvers-2026-12-16-*.json）の形を守る。

読むのは 3 つの JSON だけで、通信しない。見るのは、構文、id の重複が無いこと、各出典に URL（http か repo:）
があること、`recheck_s119` が指す id が台帳に在ること、追跡ファイルに利用者の絶対パスが無いこと。
出典の中身が今も同じかは、この試験では分からない。
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGERS = sorted((ROOT / 'doc/research').glob('sources-solvers-2026-12-16-*.json'))


class SolverSources(unittest.TestCase):
    def test_three_ledgers(self):
        self.assertEqual(len(LEDGERS), 3)

    def test_shape(self):
        for path in LEDGERS:
            text = path.read_text(encoding='utf-8')
            data = json.loads(text)
            ids = [str(s['id']) for s in data['sources']]
            self.assertEqual(len(ids), len(set(ids)), f'{path.name}: id の重複')
            for s in data['sources']:
                self.assertRegex(s['url'], r'^(https?://\S+|repo:\S+|doc/research/\S+)$', f'{path.name}: {s["id"]}')
            self.assertNotRegex(text, r'/hom' 'e/|/Users/', f'{path.name}: 絶対パス')
            for item in data['recheck_s119']['items']:
                self.assertRegex(item['n'], r'^V\d{2}$')
                for i in item['ids']:
                    self.assertIn(str(i), ids, f'{path.name}: {item["n"]} の id {i} が台帳に無い')


if __name__ == '__main__':
    unittest.main()
