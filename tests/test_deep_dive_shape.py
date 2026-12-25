"""book/deep-dive/ のページの形の検査（S123）。標準ライブラリだけ、通信しない。

章の型の検査（tests/test_book_shape.py）とは別に、掘り下げ資料のページ（book/deep-dive/<話題>/l<段>-<番号>-<名前>.md）を見る。
README.md に書いたページの型: 冒頭の欄、節の並び、出典の URL と確認日、字数、出典の番号が book/references.md にあること、入口の一覧とファイルの一致。
リンク切れは scripts/validate_repository.py が book/ 全体で見るので、ここでは入口の「準備中」にリンクが無いことだけ見る。
"""
import csv
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEEP = ROOT / 'book/deep-dive'
PAGE = re.compile(r'^l([123])-(\d+)-[a-z0-9]+(?:-[a-z0-9]+)*\.md$')
TITLE = re.compile(r'^# L([123])-(\d+) \S')
FIELDS = ('段', '前提', '読む時間', 'ここで分かること')
REQUIRED = ('数値例', 'よくある誤り', 'もっと深く')
MIN_CHARS, MAX_CHARS = 2000, 4500            # 目安は 2500〜4000。試験が落とすのはこの外
FENCE = re.compile(r'^```.*?^```\n?', re.M | re.S)
REF_LINE = re.compile(r'^- \[(\d+)\] \[[^\]]+\]\((https?://[^)\s]+)\)')


def pages(root=DEEP, topic='*'):
    return sorted(p for p in root.glob(f'{topic}/l*.md') if PAGE.match(p.name))


def prose_chars(text):
    """inventory.py と同じ数え方: コードブロック・表・見出し・出典の節を除いた、空白なしの文字数。"""
    body = text.split('\n## 出典')[0]
    body = FENCE.sub('', body)
    lines = [l for l in body.splitlines() if l.strip() and not l.startswith(('#', '|'))]
    return sum(len(re.sub(r'\s', '', l)) for l in lines)


def reference_urls(root=ROOT):
    """book/references.md の番号 -> URL。"""
    out = {}
    for line in (root / 'book/references.md').read_text(encoding='utf-8').splitlines():
        m = re.match(r'^\[(\d+)\] (https?://\S+)', line)
        if m:
            out[int(m.group(1))] = m.group(2)
    return out


def check_page(path, refs):
    text = Path(path).read_text(encoding='utf-8')
    name = Path(path).name
    errors = []
    m = PAGE.match(name)
    if not m:
        return [f'{name}: file name must be l<level>-<n>-<name>.md']
    lines = text.splitlines()
    t = TITLE.match(lines[0]) if lines else None
    if not t or (t.group(1), t.group(2)) != m.groups():
        errors.append(f'{name}: first line must be "# L{m.group(1)}-{m.group(2)} <title>"')
    head = '\n'.join(lines[1:16])
    for field in FIELDS:
        if not re.search(rf'^- {field}:', head, re.M):
            errors.append(f'{name}: missing field "- {field}:" near the top')
    if not re.search(rf'^- 段: L{m.group(1)}（', head, re.M):
        errors.append(f'{name}: "- 段:" must say L{m.group(1)}')
    if len(re.findall(r'^  - \S', head, re.M)) < 2:
        errors.append(f'{name}: ここで分かること needs at least 2 items')
    heads = re.findall(r'^## (.+)$', text, re.M)
    for prefix in REQUIRED:
        if not any(h.startswith(prefix) for h in heads):
            errors.append(f'{name}: missing H2 starting with {prefix}')
    if not heads or heads[-1] != '出典':
        errors.append(f'{name}: last H2 must be 出典')
        return errors
    n = prose_chars(text)
    if not MIN_CHARS <= n <= MAX_CHARS:
        errors.append(f'{name}: {n} chars of prose, expected {MIN_CHARS}-{MAX_CHARS} (target 2500-4000)')
    body, sources = text.split('\n## 出典\n')[0], text.split('\n## 出典\n')[1]
    if not re.search(r'^- 確認日: \d{4}-\d{2}-\d{2}', sources, re.M):
        errors.append(f'{name}: 出典 needs a line "- 確認日: YYYY-MM-DD"')
    if '未確認' not in sources:
        errors.append(f'{name}: 出典 needs a 【未確認】 line (even if it says what was not read)')
    defined = {}
    for line in sources.splitlines():
        r = REF_LINE.match(line)
        if r:
            if not re.search(r'確認日 \d{4}-\d{2}-\d{2}', line):
                errors.append(f'{name}: reference [{r.group(1)}] needs 確認日 YYYY-MM-DD on its line')
            defined[int(r.group(1))] = r.group(2)
        elif 'http' in line:
            errors.append(f'{name}: reference line must start with "- [N] [title](url)": {line[:50]}')
    if not defined:
        errors.append(f'{name}: 出典 has no numbered reference')
    for number, url in defined.items():
        if number not in refs:
            errors.append(f'{name}: [{number}] is not in book/references.md')
        elif refs[number] != url:
            errors.append(f'{name}: [{number}] url differs from book/references.md')
    used = {int(x) for x in re.findall(r'(?<![\]\w])\[(\d+)\](?!\()', body)}
    for number in sorted(used - set(defined)):
        errors.append(f'{name}: [{number}] is used in the text but not listed in 出典')
    for number in sorted(set(defined) - used):
        errors.append(f'{name}: [{number}] is listed in 出典 but not cited in the text')
    return errors


def index_errors(root=DEEP, topic='solvers', expected=25):
    """話題の入口 <topic>/index.md の一覧: 書いたページはリンクつき、準備中はリンクなし、ページは expected 個。"""
    errors = []
    text = (root / topic / 'index.md').read_text(encoding='utf-8')
    rows = re.findall(r'^\| (L[123]-\d+) \|(.*)\|\s*(あり|準備中)\s*\|$', text, re.M)
    if len(rows) != expected:
        errors.append(f'index: expected {expected} page rows, found {len(rows)}')
    existing = {f'L{PAGE.match(p.name).group(1)}-{PAGE.match(p.name).group(2)}': p.name for p in pages(root, topic)}
    for label, middle, state in rows:
        link = re.search(r'\]\(([^)]+\.md)\)', middle)
        if state == 'あり':
            if not link:
                errors.append(f'index: {label} is あり but has no link')
            elif not (root / topic / link.group(1)).is_file():
                errors.append(f'index: {label} links to a missing file {link.group(1)}')
            elif existing.get(label) != link.group(1):
                errors.append(f'index: {label} links to {link.group(1)}, the file is {existing.get(label)}')
        else:
            if link:
                errors.append(f'index: {label} is 準備中 but has a link')
            if label in existing:
                errors.append(f'index: {label} exists as a file but is listed 準備中')
    listed = {r[0] for r in rows}
    for label in existing:
        if label not in listed:
            errors.append(f'index: {label} is not in the list')
    for p in pages(root, topic):
        if p.name not in text:
            errors.append(f'index: no link to {p.name}')
    return errors


class DeepDiveShape(unittest.TestCase):
    def test_pages_exist_for_the_written_topics(self):
        self.assertTrue({'l1-1-glossary-map.md', 'l1-2-model-to-solver.md', 'l1-3-explicit-implicit.md', 'l1-4-order-accuracy.md', 'l1-5-stiffness.md',
                         'l2-1-runge-kutta-butcher.md', 'l2-2-dormand-prince.md', 'l2-3-stability-regions.md',
                         'l1-6-step-control.md', 'l1-7-dae-events.md', 'l2-4-multistep.md', 'l2-5-implicit-newton.md'} <= {p.name for p in pages()})

    def test_every_page_follows_the_form(self):
        refs = reference_urls()
        found = pages()
        self.assertGreaterEqual(len(found), 3)
        for path in found:
            self.assertEqual(check_page(path, refs), [], path.name)

    def test_index_matches_the_files(self):
        self.assertEqual(index_errors(expected=35), [])

    def test_optimization_index_matches_the_files(self):
        self.assertEqual(index_errors(topic='optimization', expected=40), [])
        self.assertEqual({p.name for p in pages(topic='optimization')},
                         {'l1-1-sweep-and-doe.md', 'l1-2-sensitivity.md', 'l1-3-identification.md', 'l1-4-search-methods.md',
                          'l1-5-gradient-methods.md', 'l1-6-global-methods.md', 'l1-7-pareto-front.md', 'l1-8-monte-carlo.md',
                          'l1-9-multistep-mpc.md', 'l1-10-surrogate.md', 'l1-11-cost-reproducibility.md', 'l1-12-stop-scale-start.md', 'l1-13-validate-fit.md', 'l1-14-multifidelity-rl.md', 'l1-15-noise-events.md',
                          'l2-1-least-squares-qr-svd.md', 'l2-2-kkt-sqp-interior-point.md', 'l2-3-adjoint.md', 'l2-4-sobol.md', 'l2-5-bayes.md', 'l2-6-gp-bo.md', 'l2-7-shooting.md', 'l2-8-nsga2.md', 'l2-9-constraints.md', 'l2-10-experiment-design.md', 'l2-11-uncertain-opt.md', 'l2-12-mixed-integer.md', 'l2-13-state-estimation.md',
                      'l3-1-omc-override-sweep.md', 'l3-2-fmi-flags.md', 'l3-3-omc-forward-sensitivity.md', 'l3-4-omc-optimize.md',
                      'l3-5-om-tools.md', 'l3-6-py-libs.md', 'l3-7-commercial.md',
                      'l3-8-boptest-genopt.md', 'l3-9-parallel.md', 'l3-10-commercial-more.md', 'l3-11-ad-fmi3.md', 'l3-15-libs-run.md'})

    def test_readme_and_template_exist(self):
        self.assertTrue((DEEP / 'README.md').is_file())
        self.assertTrue((DEEP / '_TEMPLATE.md').is_file())
        readme = (DEEP / 'README.md').read_text(encoding='utf-8')
        for word in ('L0', 'L1', 'L2', 'L3', 'ページの型', '2500〜4000'):
            self.assertTrue(word in readme, word)

    def test_the_toc_lists_the_entry_and_chapter_five_is_not_changed_for_it(self):
        # 05 章は字数の上限を超えているので、導線は目次（book/index.md）だけに置く（S123 の差し戻し）。章の本文は変えない
        chapter = (ROOT / 'book/chapters/05-numerics.md').read_text(encoding='utf-8')
        self.assertFalse('deep-dive' in chapter, '05 章に導線を足していない（字数を増やさない）')
        toc = (ROOT / 'book/index.md').read_text(encoding='utf-8')
        self.assertTrue('deep-dive/solvers/index.md' in toc, '目次に入口が無い')
        self.assertTrue('deep-dive/optimization/index.md' in toc, '目次に最適化の入口が無い')
        self.assertTrue('deep-dive/hvac/index.md' in toc, '目次に熱流体・設備の物理の入口が無い')


PLAN = ROOT / 'doc/plan/hvac-deep-dive.csv'
HOW = {'Python', 'omc', '読むだけ'}


def plan_rows():
    with PLAN.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


class HvacSeries(unittest.TestCase):
    """第 3 の系列 hvac/（S215）。ページの計画（doc/plan/hvac-deep-dive.csv）が正本で、入口の一覧・書いたページのファイルと照合する。
    書いたページが 0 のうちも、増えていく途中も、同じ試験が通る（「あり」の数と実ファイルが合えばよい）。"""

    def test_the_plan_is_well_formed(self):
        rows = plan_rows()
        labels = [r['ページ'] for r in rows]
        self.assertEqual(len(rows), 39)
        self.assertEqual(len(labels), len(set(labels)))
        for level, count in ((1, 9), (2, 18), (3, 12)):
            self.assertEqual([l for l in labels if l.startswith(f'L{level}-')], [f'L{level}-{n}' for n in range(1, count + 1)])
        for r in rows:
            self.assertTrue(r['題'] and r['内容'] and r['前提'], r['ページ'])
            self.assertTrue(set(r['確かめ方'].split('・')) <= HOW, r['ページ'])
            if r['ファイル']:
                m = PAGE.match(r['ファイル'])
                self.assertTrue(m, r['ページ'])
                self.assertEqual(f'L{m.group(1)}-{m.group(2)}', r['ページ'])
                self.assertTrue(r['持ち分'], f'{r["ページ"]}: ファイル名を固定したページは持ち分がある')
            else:
                self.assertEqual(r['持ち分'], '', r['ページ'])

    def test_the_plan_pages_add_up_to_the_audit_candidates(self):
        # 監査の候補 A01〜A17 のページ数と合う。A01 だけ +1（B04 の、湿り空気に要る部分を L3 の 1 ページにした。ADR-0011）
        want = {}
        with (ROOT / 'data/curriculum-gaps-2026-12/candidates.csv').open(encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f):
                if r['系列'] == 'A':
                    want[r['id']] = int(r['ページ数'])
        want['A01'] += 1
        got = {}
        for r in plan_rows():
            got[r['候補']] = got.get(r['候補'], 0) + 1
        self.assertEqual(got, want)

    def test_the_first_batch_has_three_disjoint_shares(self):
        shares = {}
        for r in plan_rows():
            if r['持ち分']:
                shares.setdefault(r['持ち分'], []).append(r['ページ'])
        self.assertEqual(shares, {'psychro': ['L1-1', 'L1-2', 'L2-1', 'L3-1'], 'hx': ['L1-3', 'L2-2'], 'pumpfan': ['L1-4', 'L2-3', 'L3-2'], 'envelope': ['L1-6', 'L2-12', 'L2-13'], 'refcycle': ['L1-5', 'L2-8', 'L3-4'], 'vent': ['L2-15', 'L2-16'], 'solar': ['L1-7', 'L1-8', 'L2-14'], 'heatpump': ['L2-9', 'L2-10'], 'network': ['L2-4', 'L2-5', 'L3-3'], 'nominal': ['L2-6', 'L2-7'], 'loads': ['L1-9', 'L2-17'], 'comfort': ['L2-18', 'L3-12'], 'storage': ['L2-11', 'L3-5'], 'tmyvav': ['L3-6', 'L3-7'], 'plant': ['L3-8', 'L3-9'], 'renewables': ['L3-10', 'L3-11']})

    def test_index_matches_the_plan_and_the_files(self):
        self.assertEqual(index_errors(topic='hvac', expected=39), [])
        text = (DEEP / 'hvac/index.md').read_text(encoding='utf-8')
        rows = re.findall(r'^\| (L[123]-\d+) \| (.*?) \|.*\|\s*(あり|準備中)\s*\|$', text, re.M)
        self.assertEqual([r[0] for r in rows], [r['ページ'] for r in plan_rows()], '入口の一覧の順序が計画と違う')
        for (label, cell, _), plan in zip(rows, plan_rows()):
            self.assertEqual(re.sub(r'^\[(.*)\]\(.*\)$', r'\1', cell), plan['題'], label)
        written = {p.name for p in pages(topic='hvac')}
        self.assertEqual(sum(r[2] == 'あり' for r in rows), len(written))

    def test_written_pages_are_named_in_the_plan_and_have_their_experiment_test(self):
        by_name = {r['ファイル']: r for r in plan_rows() if r['ファイル']}
        groups = json.loads((ROOT / 'tests/validation_groups.json').read_text(encoding='utf-8'))['core']
        for path in pages(topic='hvac'):
            self.assertIn(path.name, by_name, f'{path.name}: doc/plan/hvac-deep-dive.csv の「ファイル」の列に名前を書く')
            share = by_name[path.name]['持ち分']
            self.assertTrue((ROOT / f'src/Python/hvac/{share}.py').is_file(), f'{path.name}: src/Python/hvac/{share}.py が無い')
            self.assertTrue((ROOT / f'tests/test_hvac_{share}.py').is_file(), f'{path.name}: tests/test_hvac_{share}.py が無い')
            self.assertIn(f'test_hvac_{share}.py', groups, f'{path.name}: tests/validation_groups.json に登録する')


class Detection(unittest.TestCase):
    """検査そのものが、型を外れたページを落とすことの確認（合成したページで）。"""

    GOOD = '''# L1-9 試験用の題

- 段: L1（もう少し詳しく）
- 前提: なし
- 読む時間: 約 20 分
- ここで分かること:
  - 1 つ目
  - 2 つ目

## 本文

{body}

## 数値例（この教材で実行したもの）

実験なし。

## よくある誤り

- なし

## もっと深く

- 準備中

## 出典

- 確認日: 2026-12-16。
- [44] [Euler method](https://en.wikipedia.org/wiki/Euler_method)（確認日 2026-12-03。使った事実）。
- 【未確認】なし。
'''
    REFS = {44: 'https://en.wikipedia.org/wiki/Euler_method'}

    def page(self, text, name='l1-9-test-page.md'):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / name
        path.write_text(text, encoding='utf-8')
        return path

    def good(self, n=2600, extra=''):
        return self.GOOD.format(body='あ' * n + ' [44]' + extra)

    def test_a_good_page_passes(self):
        self.assertEqual(check_page(self.page(self.good()), self.REFS), [])

    def test_missing_pieces_are_reported(self):
        text = self.good()
        cases = {
            '- 前提: なし\n': 'missing field',
            '- 読む時間: 約 20 分\n': 'missing field',
            '## よくある誤り\n\n- なし\n\n': 'よくある誤り',
            '（確認日 2026-12-03。使った事実）': '確認日',
            '- 【未確認】なし。\n': '未確認',
        }
        for old, expect in cases.items():
            self.assertIn(old, text)
            errors = check_page(self.page(text.replace(old, '')), self.REFS)
            self.assertTrue(any(expect in e for e in errors), (old, errors))

    def test_length_reference_and_title_problems_are_reported(self):
        self.assertTrue(any('chars' in e for e in check_page(self.page(self.good(100)), self.REFS)))
        self.assertTrue(any('chars' in e for e in check_page(self.page(self.good(6000)), self.REFS)))
        self.assertTrue(any('not in book/references.md' in e for e in check_page(self.page(self.good()), {})))
        self.assertTrue(any('url differs' in e for e in check_page(self.page(self.good()), {44: 'https://example.invalid/'})))
        self.assertTrue(any('not listed' in e for e in check_page(self.page(self.good(extra=' [45]')), self.REFS)))
        self.assertTrue(any('not cited' in e for e in check_page(self.page(self.good().replace('あ [44]', 'あ')), self.REFS)))
        self.assertTrue(any('first line' in e for e in check_page(self.page(self.good().replace('# L1-9', '# L2-9', 1)), self.REFS)))
        self.assertTrue(any('file name' in e for e in check_page(self.page(self.good(), 'bad.md'), self.REFS)))

    def test_table_rows_and_code_do_not_count_as_prose(self):
        text = self.good(100).replace('## 数値例', '```text\n' + 'い' * 5000 + '\n```\n\n| a | ' + 'う' * 5000 + ' |\n\n## 数値例')
        self.assertLess(prose_chars(text), 500)

    def test_index_rows_must_match_the_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'solvers').mkdir()
            rows = '\n'.join(f'| L1-{n} | 題 | 内容 | 準備中 |' for n in range(1, 26))
            (root / 'solvers/index.md').write_text(rows + '\n', encoding='utf-8')
            self.assertEqual(index_errors(root), [])
            (root / 'solvers/l1-3-explicit-implicit.md').write_text('# L1-3 x\n', encoding='utf-8')
            self.assertTrue(any('exists as a file' in e for e in index_errors(root)))
            (root / 'solvers/index.md').write_text(rows.replace('| L1-3 | 題 | 内容 | 準備中 |', '| L1-3 | [題](l1-3-explicit-implicit.md) | 内容 | あり |') + '\n', encoding='utf-8')
            self.assertEqual(index_errors(root), [])
            (root / 'solvers/index.md').write_text(rows.replace('| L1-3 | 題 | 内容 | 準備中 |', '| L1-3 | [題](l1-3-x.md) | 内容 | あり |') + '\n', encoding='utf-8')
            self.assertTrue(index_errors(root))


if __name__ == '__main__':
    unittest.main()
