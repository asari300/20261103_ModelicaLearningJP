"""book/references.md の取得状態の併記を守る（S106、S109 で取得の記録を足した）。

各出典の末尾の〔区分、確認日〕が、sources-book.json の read_level・checked_on と一致すること、
頭の件数の表が実数と合うこと、記録に「要旨のみ」とある出典を `本文` と書いていないことを見る。
読むのは 2 つのファイルだけで、通信しない。出典の中身が今も同じかは、この試験では分からない。
"""
import collections
import json
import re
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFS = (ROOT / 'book/references.md').read_text(encoding='utf-8')
BOOK = json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))

MAIN = {'05', '08', '09', '10', '28', '33', '36'}
TAG = re.compile(r'〔([^（、〕]+)(?:（([^）]*)）)?、(\d{4}-\d{2}-\d{2})(?:；([^〕]*))?〕$')
LEGEND = {k: v['label'] for k, v in BOOK['read_level_legend'].items()}
BY_LABEL = {v: k for k, v in LEGEND.items()}


def json_items():
    """番号つきの項。references.md が載せない [28] は除く（本文の注に「載せていない」とある）。"""
    items = {}
    for key in ('sources', 'existing_numbers_rechecked', 'existing_numbers_unrecorded'):
        for it in BOOK[key]:
            items[it['id']] = it
    items.pop(28)
    return items


def ref_lines():
    """references.md の出典の行。(番号 or URL, 行) の一覧。"""
    out = []
    for line in REFS.split('\n'):
        m = re.match(r'^\[(\d+)\] https?://', line)
        if m:
            out.append((int(m.group(1)), line))
        elif line.startswith('- https://') and '〔' in line:
            out.append((line[2:].split(' ')[0], line))
    return out


class ReferencesStatus(unittest.TestCase):
    def test_legend_has_five_labels(self):
        self.assertEqual(sorted(LEGEND.values()), sorted(['本文', '一部', '要旨', '未取得', '不明']))

    def test_every_reference_has_one_valid_tag(self):
        items = json_items()
        numbered = [k for k, _ in ref_lines() if isinstance(k, int)]
        self.assertEqual(sorted(numbered), sorted(items), '一覧の番号と台帳の番号が合わない')
        for key, line in ref_lines():
            self.assertEqual(line.count('〔'), 1, f'{key}: 〔〕が 1 組でない')
            m = TAG.search(line)
            self.assertIsNotNone(m, f'{key}: 末尾に〔区分、確認日〕が無い')
            self.assertIn(m.group(1), BY_LABEL, f'{key}: 区分 {m.group(1)} は凡例に無い')
            date.fromisoformat(m.group(3))

    def test_tag_matches_the_ledger(self):
        items = json_items()
        un = {u['url']: u for u in BOOK['unnumbered']}
        for key, line in ref_lines():
            m = TAG.search(line)
            it = items[key] if isinstance(key, int) else un[key]
            self.assertEqual(BY_LABEL[m.group(1)], it['read_level'], f'{key}: 区分が台帳と違う')
            self.assertEqual(m.group(3), it['checked_on'], f'{key}: 確認日が台帳と違う')
            self.assertEqual(m.group(4), it.get('read_level_note'), f'{key}: 「；」のあとの注が台帳と違う')
            if m.group(4) and 'S106 で取得' in m.group(4):
                self.assertIn('s106_fetch', it, f'{key}: S106 で取得と書くなら s106_fetch が要る')
            self.assertEqual('s106_fetch' in it, bool(m.group(4)) and 'S106 で取得' in m.group(4))
            if m.group(4) and 'S109 で取得' in m.group(4):
                self.assertIn('s109_fetch', it, f'{key}: S109 で取得と書くなら s109_fetch が要る')
                self.assertTrue(all(it['s109_fetch'].get(k) for k in ('date', 'how', 'checked')), f'{key}: s109_fetch の欄が足りない')
            self.assertEqual('s109_fetch' in it, bool(m.group(4)) and 'S109 で取得' in m.group(4))
            if m.group(4) and 'S113 で取得' in m.group(4):
                self.assertIn('s113_fetch', it, f'{key}: S113 で取得と書くなら s113_fetch が要る')
                self.assertTrue(all(it['s113_fetch'].get(k) for k in ('date', 'how', 'checked')), f'{key}: s113_fetch の欄が足りない')

    def test_every_ledger_item_has_a_level(self):
        for it in json_items().values():
            self.assertIn(it['read_level'], LEGEND, it['id'])
            date.fromisoformat(it['checked_on'])
        for u in BOOK['unnumbered']:
            self.assertIn(u['read_level'], LEGEND, u['url'])
            date.fromisoformat(u['checked_on'])

    def test_count_table_matches_the_tags(self):
        total = collections.Counter()
        main = collections.Counter()
        items = json_items()
        un = {u['url']: u for u in BOOK['unnumbered']}
        for key, line in ref_lines():
            level = BY_LABEL[TAG.search(line).group(1)]
            total[level] += 1
            chapters = (items[key] if isinstance(key, int) else un[key])['chapters']
            if set(chapters) & MAIN:
                main[level] += 1
        rows = {}
        for line in REFS.split('\n'):
            m = re.match(r'^\| (`(\S+)`|合計) \|.*\| (\d+) \| (\d+) \|$', line)
            if m:
                rows[m.group(2) or '合計'] = (int(m.group(3)), int(m.group(4)))
        self.assertEqual(sorted(rows), sorted(list(LEGEND.values()) + ['合計']))
        for level, label in LEGEND.items():
            self.assertEqual(rows[label], (total[level], main[level]), f'件数の表の {label} の行が実数と違う')
        self.assertEqual(rows['合計'], (sum(total.values()), sum(main.values())))

    def test_summary_is_never_written_as_body(self):
        """記録に「要旨のみ」「取得できず」とある出典を、S106 の取得なしに `本文` へ上げない。"""
        weak = re.compile(r'要旨のみ|要約モデル経由(?!ではない)|取得できず|URL の本文は(取得していない|未取得)')
        for it in json_items().values():
            if it['read_level'] == 'body' and 's106_fetch' not in it and 's109_fetch' not in it and 's113_fetch' not in it:
                for c in it['checks']:
                    self.assertIsNone(weak.search(c['how']), f"{it['id']}: 記録は弱いのに区分が本文: {c['how']}")

    def test_header_tells_readers_to_check(self):
        head = REFS.split('## 分野と調査の空白')[0]
        self.assertIn('読者が自分で一次情報に当たって確かめること', head)


if __name__ == '__main__':
    unittest.main()
