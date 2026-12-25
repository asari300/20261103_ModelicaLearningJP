"""教材全体の「欠けている主題」の監査（S213）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

読むのは doc/audit/2026-12-25-curriculum-gaps.md、doc/research/sources-curriculum-gaps-2026-12-25.json、
data/curriculum-gaps-2026-12/{coverage,candidates,feasibility}.csv と book/ の Markdown。見るのは次の 6 つ。

- 報告の候補の表（39 件）の ID・優先度・ページ数が candidates.csv と合い、冒頭の数（件数・優先度の内訳・ページ・系列ごとの件数）が表から数えた値と合う
- 候補の ID と coverage.csv の「候補」の列が、互いに引ける（候補の行が地図に無い、地図が無い候補を指す、が無い）
- coverage.csv で状態が「無」「浅」の行の「本文に無い語」が、いまも book/（references.md を除く）に 0 件。
  あとで主題が足されたらここが落ちるので、報告と CSV を更新する（足したページが埋めた主題の行を「有」に直す）
- 状態が「有」「浅」の行の場所（ファイル）が在り、錨の語がそのファイルに在る（行番号は他のセッションの編集でずれるので、ファイル内の有無で見る）
- 台帳（G01〜G09）の形と、報告が引く G の番号が台帳に在ること
- 実行の記録（feasibility.csv の 13 行）と報告の表が合う

この試験は、主題が本当に「無い」かを新しく調べない。調べた結果（語と件数）を固定して、後からのずれを見張る。

S215 で、熱流体・設備の物理の系列（book/deep-dive/hvac/）の計画を入れた。coverage.csv は、監査のときの状態を「監査時の状態」に残し、
「状態」を今の状態にする。「計画」の列は、その主題を扱う予定のページ（hvac/index.md の L1-1 など。;区切り）。
- 「本文に無い」の検査は、book/deep-dive/hvac/ を除いた本文で見る（入口の一覧に語を書くため）。用語集は、hvac のページを引く行（「hvac L」を含む）を除く。
- 計画のページが全部「あり」になった行は、状態を「有」に変えて場所と錨の語を書く（変えないと落ちる）。1 つでも「あり」なら、その行の「本文に無い」の検査は外す。

S248 で、第 4 の系列（book/deep-dive/language/、Modelica 言語と道具）の計画を足した。「計画」の列の `lang:L1-1` は、language/index.md の L1-1（hvac の L1-1 と区別する接頭辞）。
「本文に無い」の検査は language/ も除く。用語集は、language のページを引く行（「language L」を含む）も除く。
"""
import csv
import json
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'doc/audit/2026-12-25-curriculum-gaps.md'
LEDGER = ROOT / 'doc/research/sources-curriculum-gaps-2026-12-25.json'
DATA = ROOT / 'data/curriculum-gaps-2026-12'
STATES = {'有', '浅', '無'}
FIELDS = {'分野': {'言語', '物理', '制御', '検証', '連携', '実務', '数値'}}


def read_csv(name):
    with open(DATA / name, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def book_text():
    """book/ の Markdown（references.md と book/deep-dive/{hvac,language}/ を除く）。用語集は、hvac・language のページを引く行を除く。"""
    parts = []
    for p in sorted((ROOT / 'book').rglob('*.md')):
        if p.name == 'references.md' or any((ROOT / f'book/deep-dive/{s}') in p.parents for s in ('hvac', 'language')):
            continue
        text = p.read_text(encoding='utf-8')
        if p.name == 'glossary.md':
            text = '\n'.join(l for l in text.splitlines() if 'hvac L' not in l and 'language L' not in l)
        parts.append(text)
    return '\n'.join(parts)


def hvac_states():
    """hvac と language の入口の一覧: {'L1-1': 'あり' or '準備中'（hvac）, 'lang:L1-1': ...（language）}。"""
    out = {}
    for series, prefix in (('hvac', ''), ('language', 'lang:')):
        text = (ROOT / f'book/deep-dive/{series}/index.md').read_text(encoding='utf-8')
        out.update({prefix + m[0]: m[1] for m in re.findall(r'^\| (L[123]-\d+) \|.*\|\s*(あり|準備中)\s*\|$', text, re.M)})
    return out


def planned(row):
    return [x for x in row['計画'].split(';') if x]


def written(row, states):
    """計画のページが、1 つでも書かれているか（全部書かれているか）。"""
    marks = [states[x] == 'あり' for x in planned(row)]
    return any(marks), bool(marks) and all(marks)


def doc_candidate_rows():
    """報告の候補の表の行: {id: (優先, ページ数)}。"""
    out = {}
    for line in DOC.read_text(encoding='utf-8').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 7 and re.fullmatch(r'[A-E]\d\d', cells[0]):
            m = re.search(r'（(\d+) ページ）\s*$', cells[5])
            out[cells[0]] = (cells[2], int(m.group(1)) if m else None)
    return out


class Candidates(unittest.TestCase):
    def test_doc_table_matches_csv(self):
        csv_rows = read_csv('candidates.csv')
        doc = doc_candidate_rows()
        self.assertEqual(sorted(doc), sorted(r['id'] for r in csv_rows))
        for r in csv_rows:
            self.assertEqual(doc[r['id']], (r['優先度'], int(r['ページ数'])), r['id'])

    def test_counts_in_the_text(self):
        rows = read_csv('candidates.csv')
        text = DOC.read_text(encoding='utf-8')
        pri = Counter(r['優先度'] for r in rows)
        pages = sum(int(r['ページ数']) for r in rows)
        self.assertEqual(len(rows), 39)
        self.assertIn(f'候補は **{len(rows)} 件**（高 {pri["高"]}・中 {pri["中"]}・低 {pri["低"]}）', text)
        self.assertIn(f'**{pages} ページ**の見積もり', text)
        for s in 'ABCDE':
            rs = [r for r in rows if r['系列'] == s]
            self.assertTrue(rs, s)
            want = f'{len(rs)} 件・{sum(int(r["ページ数"]) for r in rs)} ページ'
            self.assertIn(want, text, s)

    def test_priorities_and_series_are_valid(self):
        for r in read_csv('candidates.csv'):
            self.assertIn(r['優先度'], {'高', '中', '低'}, r['id'])
            self.assertIn(r['系列'], set('ABCDE'), r['id'])
            self.assertTrue(r['id'].startswith(r['系列']), r['id'])
            self.assertGreaterEqual(int(r['ページ数']), 1, r['id'])

    def test_candidates_and_coverage_refer_to_each_other(self):
        cands = {r['id'] for r in read_csv('candidates.csv')}
        used = set()
        for r in read_csv('coverage.csv'):
            for c in r['候補'].split(';'):
                if c != '-':
                    used.add(c)
        self.assertEqual(used - cands, set(), '地図が無い候補を指している')
        self.assertEqual(cands - used, set(), '地図に行が無い候補がある')


class Coverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_csv('coverage.csv')
        cls.text = book_text()

    def test_shape(self):
        self.assertEqual(len(self.rows), 111)
        ids = [r['id'] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        for r in self.rows:
            self.assertIn(r['状態'], STATES, r['id'])
            self.assertIn(r['監査時の状態'], STATES, r['id'])
            self.assertIn(r['分野'], FIELDS['分野'], r['id'])
            self.assertTrue(r['主題'], r['id'])
            self.assertTrue(r['候補'], r['id'])

    def test_counts_in_the_doc(self):
        c = Counter(r['監査時の状態'] for r in self.rows)
        self.assertEqual((c['有'], c['浅'], c['無']), (28, 42, 41))
        doc = DOC.read_text(encoding='utf-8')
        self.assertIn(f'地図の 111 行（主題）のうち、説明と例がある（有）は {c["有"]}、名前・1 行・文脈違いだけ（浅）は {c["浅"]}、本文のどこにも無い（無）は {c["無"]}', doc)

    def test_none_rows_were_searched_with_three_or_more_terms(self):
        for r in self.rows:
            if r['監査時の状態'] != '無':
                continue
            terms = [t for t in r['探した語'].split(';') if t]
            self.assertGreaterEqual(len(terms), 3, f'{r["id"]}: 「無」は 3 語以上で探す')
            absent = [t for t in r['本文に無い語'].split(';') if t]
            if r['状態'] == '無':
                self.assertEqual(r['場所'], '', r['id'])
                self.assertTrue(absent, r['id'])
                self.assertTrue(set(absent) <= set(terms), r['id'])

    def test_an_upgraded_row_comes_from_a_written_plan_page(self):
        # 状態が監査のときと違う行は、計画のページが全部書かれて「有」になった行だけ。場所は hvac のページ
        states = hvac_states()
        for r in self.rows:
            if r['状態'] != r['監査時の状態']:
                self.assertEqual(r['状態'], '有', r['id'])
                self.assertTrue(planned(r), f'{r["id"]}: 計画が無い行は、状態を変えない')
                self.assertTrue(written(r, states)[1], f'{r["id"]}: 計画のページが全部「あり」になるまで「有」にしない')
                self.assertTrue(r['場所'].startswith(('book/deep-dive/hvac/', 'book/deep-dive/language/')), r['id'])
            elif written(r, states)[1] and planned(r):
                self.assertEqual(r['状態'], '有', f'{r["id"]}: 計画のページが全部書かれた。状態を「有」に、場所・錨の語を書く（coverage.csv）')

    def test_absent_terms_are_still_absent_from_the_book(self):
        """本文に足された語があれば落ちる。足したページが主題を埋めたなら、報告・coverage.csv・candidates.csv を更新する。"""
        found = []
        states = hvac_states()
        for r in self.rows:
            if r['状態'] not in ('無', '浅') or written(r, states)[0]:
                continue
            for t in r['本文に無い語'].split(';'):
                if t and t in self.text:
                    found.append(f'{r["id"]}（{r["主題"]}）: {t!r}')
        self.assertEqual(found, [], '「本文に無い」とした語が book/ に現れた。報告の更新が要る')

    def test_none_rows_have_all_terms_absent(self):
        # 「無」は、探した語の全部が 0 件でなければならない（1 語でも当たれば「浅」の候補）
        states = hvac_states()
        for r in self.rows:
            if r['状態'] != '無' or written(r, states)[0]:
                continue
            for t in r['探した語'].split(';'):
                if t:
                    self.assertNotIn(t, self.text, f'{r["id"]}: {t!r} が当たった')

    def test_places_exist_and_anchor_is_in_the_file(self):
        for r in self.rows:
            if r['状態'] not in ('有', '浅'):
                continue
            path, _, line = r['場所'].rpartition(':')
            f = ROOT / path
            self.assertTrue(f.is_file(), f'{r["id"]}: {path}')
            body = f.read_text(encoding='utf-8')
            self.assertGreaterEqual(int(line), 1, r['id'])
            self.assertLessEqual(int(line), len(body.splitlines()) + 5, r['id'])
            self.assertTrue(r['錨の語'], r['id'])
            self.assertIn(r['錨の語'], body, f'{r["id"]}: {r["錨の語"]!r} が {path} に無い')

    def test_places_cited_in_the_doc_exist(self):
        doc = DOC.read_text(encoding='utf-8')
        pat = re.compile(r'(?<![\w/])((?:solvers|optimization)/[\w-]+\.md|\d\d-[\w-]+\.md|references\.md):(\d+)')
        checked = 0
        for name, line in pat.findall(doc):
            if re.match(r'\d\d-', name):
                path = ROOT / 'book/chapters' / name
            elif name == 'references.md':
                path = ROOT / 'book/references.md'
            else:
                path = ROOT / 'book/deep-dive' / name
            self.assertTrue(path.is_file(), f'{name}: ファイルが無い')
            n = len(path.read_text(encoding='utf-8').splitlines())
            self.assertLessEqual(int(line), n + 5, f'{name}:{line} は {n} 行のファイルの外')
            checked += 1
        self.assertGreaterEqual(checked, 20)


class HvacPlan(unittest.TestCase):
    """coverage.csv の「計画」の列と、hvac/index.md の一覧（S215）。"""

    def test_every_hvac_candidate_row_has_a_plan_that_exists(self):
        rows = read_csv('coverage.csv')
        states = {k: v for k, v in hvac_states().items() if not k.startswith('lang:')}      # language の計画（lang:）は tests/test_deep_dive_shape.py が見る（S248）
        self.assertEqual(len(states), 39)
        used = set()
        for r in rows:
            cands = r['候補'].split(';')
            hvac = any(c.startswith('A') for c in cands) or r['id'] == 'L18'      # L18 は B04（湿り空気に要る部分だけ A01 の L3 へ）
            plan = [x for x in planned(r) if not x.startswith('lang:')]
            if hvac:
                self.assertTrue(plan, f'{r["id"]}: 熱流体・設備の候補の行に計画が無い')
            for label in plan:
                self.assertIn(label, states, f'{r["id"]}: 計画の {label} が hvac/index.md に無い')
                used.add(label)
            if not hvac:
                self.assertEqual(plan, [], r['id'])
        self.assertEqual(used, set(states), '一覧のどのページも、どの行にも引かれていない')

    def test_written_helper_tells_partly_and_fully_written_rows(self):
        states = {'L1-1': 'あり', 'L2-1': '準備中'}
        self.assertEqual(written({'計画': 'L1-1;L2-1'}, states), (True, False))
        self.assertEqual(written({'計画': 'L1-1'}, states), (True, True))
        self.assertEqual(written({'計画': 'L2-1'}, states), (False, False))
        self.assertEqual(written({'計画': ''}, states), (False, False))


class Ledger(unittest.TestCase):
    def test_shape(self):
        data = json.loads(LEDGER.read_text(encoding='utf-8'))
        ids = [s['id'] for s in data['sources']]
        self.assertEqual(ids, [f'G0{i}' for i in range(1, 10)])
        for s in data['sources']:
            for k in ('id', 'title', 'url', 'accessed', 'read_level', 'how', 'evidence'):
                self.assertTrue(s.get(k), (s['id'], k))
            self.assertEqual(s['accessed'], '2026-12-25')
            self.assertIn(s['read_level'], {'body', 'partial', 'summary', 'not_fetched'})
            self.assertTrue(s['url'].startswith(('https://', 'local:')), s['id'])
        c = Counter(s['read_level'] for s in data['sources'])
        self.assertEqual((c['body'], c['partial'], c['not_fetched']), (1, 6, 2))

    def test_doc_cites_only_ledger_ids(self):
        ids = {s['id'] for s in json.loads(LEDGER.read_text(encoding='utf-8'))['sources']}
        doc = DOC.read_text(encoding='utf-8')
        cited = set(re.findall(r'\bG0\d\b', doc))
        self.assertTrue(cited)
        self.assertLessEqual(cited, ids)
        self.assertIn('G07', cited)   # 取れなかった資料も報告に書く
        self.assertIn('G08', cited)

    def test_unfetched_sources_are_not_used_as_facts(self):
        data = json.loads(LEDGER.read_text(encoding='utf-8'))
        for s in data['sources']:
            if s['read_level'] == 'not_fetched':
                self.assertIn('【未確認】', s['evidence'], s['id'])


class Feasibility(unittest.TestCase):
    def test_rows_match_the_doc(self):
        rows = read_csv('feasibility.csv')
        self.assertEqual([r['id'] for r in rows], [f'F{i:02d}' for i in range(1, 14)])
        doc = DOC.read_text(encoding='utf-8')
        cands = {r['id'] for r in read_csv('candidates.csv')}
        for r in rows:
            self.assertIn(r['区分'], {'実行した', '試し方の誤り'})
            self.assertIn(f'| {r["id"]} |', doc)
            for c in re.split(r'[・;]', r['対象の候補']):
                self.assertIn(c, cands, r['id'])
        done = [r for r in rows if r['区分'] == '実行した']
        self.assertEqual(len(done), 12)
        self.assertIn('12 件を実行した。F01〜F12', doc)

    def test_the_run_versions_are_written(self):
        for r in read_csv('feasibility.csv'):
            self.assertEqual(r['omc の版'], '1.28.0-dev.beta.2', r['id'])   # 教材と CI の 1.27.2 ではない
        doc = DOC.read_text(encoding='utf-8')
        self.assertIn('CI の 1.27.2 では未実行', doc)

    def test_the_refrigeration_cycle_numbers_are_consistent(self):
        """F07 の数字を、書いた h から計算し直す（R134a の値そのものは omc の結果で、ここでは再計算しない）。"""
        h1, h2s, h3 = 398.60, 422.55, 256.41
        heat = (h2s - h3) / (h2s - h1)
        cool = (h1 - h3) / (h2s - h1)
        carnot = 313.15 / (313.15 - 273.15)
        self.assertAlmostEqual(heat, 6.94, places=2)
        self.assertAlmostEqual(cool, 5.94, places=2)
        self.assertAlmostEqual(carnot, 7.83, places=2)
        self.assertLess(heat, carnot)
        row = next(r for r in read_csv('feasibility.csv') if r['id'] == 'F07')
        for s in ('398.60', '422.55', '256.41', '6.94', '5.94', '7.83'):
            self.assertIn(s, row['結果と備考'])


class ChapterBudget(unittest.TestCase):
    def test_the_doc_states_the_budget_split(self):
        doc = DOC.read_text(encoding='utf-8')
        self.assertIn('16 章が上限を超え', doc)
        self.assertIn('10 章（1494 字）と 34 章（467 字）', doc)


if __name__ == '__main__':
    unittest.main()
