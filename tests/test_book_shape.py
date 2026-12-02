import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

MARKER = '[//]: # (chapter-type: v2)'
REQUIRED = ('学習目標', '数値例', '実行', '期待結果', '演習', '制約と出典')
BOILERPLATE = (
    '矢印は情報・エネルギーまたは作業の関係を示す',
    '期待結果は境界条件と版を記した',
    '入力と出力の対応を保つため',
    '根拠と単位を説明できたかを評価する',
    'ヒント：上の境界と式に戻り',
)


def headings(text):
    return re.findall(r'^## (.+)$', text, re.M)


def exercise_count(path):
    text = path.read_text(encoding='utf-8')
    heads = re.findall(r'^## (問題|発展問題|追加課題|追加演習|\d+\.|熱FMU追試)', text, re.M)
    body = 0 if re.search(r'^## (問題|\d+\.)', text, re.M) else 1
    return len(heads) + body


def check_chapter(path, root=ROOT):
    path = Path(path)
    text = path.read_text(encoding='utf-8')
    errors = []
    lines = [line.rstrip() for line in text.rstrip().splitlines() if line.strip()]
    if not lines or lines[-1] != MARKER:
        errors.append('last non-empty line must be the chapter-type marker')
    hs = headings(text)
    if len(hs) < 11:
        errors.append(f'H2 count is {len(hs)}, need >= 11')
    for prefix in REQUIRED:
        if not any(h.startswith(prefix) for h in hs):
            errors.append(f'missing H2 starting with {prefix}')
    if hs and not hs[-1].startswith('制約と出典'):
        errors.append('last H2 must be 制約と出典')
    if text.count('```mermaid') < 1:
        errors.append('missing mermaid diagram')
    for target in re.findall(r'!\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)', text):
        if target.startswith(('http://', 'https://')):
            continue
        if not (path.parent / target).resolve().is_file():
            errors.append(f'image target is missing: {target}')
    for phrase in BOILERPLATE:
        if phrase in text:
            errors.append(f'boilerplate sentence: {phrase}')
    match = re.match(r'(\d{2})-', path.name)
    if not match:
        errors.append('chapter file name must start with NN-')
    else:
        exercises = sorted((root / 'book/exercises').glob(f'{match.group(1)}*.md'))
        if len(exercises) != 1:
            errors.append(f'expected one exercise file for chapter {match.group(1)}, found {len(exercises)}')
        elif exercise_count(exercises[0]) < 4:
            errors.append(f'exercise {exercises[0].name} has fewer than 4 questions')
    return errors


GOOD = '''# 10 デモ

## 学習目標・前提・時間

目標。

## 原理

原理。

## 式の導出と単位の確認

式。

## 数値例

数値。

## 構成図

```mermaid
flowchart LR
  A --> B
```

## 実行

```bash
python3 demo.py
```

## 期待結果と図の読み方

![温度の例](../../data/demo/example.svg)

## よくある誤りと切り分け

症状。

## 演習

[演習](10-demo.md)

## まとめと次の章

まとめ。

## 制約と出典

確認日。
'''


def write_repo(base, text=GOOD, questions=4, marker=True):
    (base / 'book/chapters').mkdir(parents=True, exist_ok=True)
    (base / 'book/exercises').mkdir(parents=True, exist_ok=True)
    (base / 'data/demo').mkdir(parents=True, exist_ok=True)
    (base / 'data/demo/example.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding='utf-8')
    chapter = base / 'book/chapters/10-demo.md'
    chapter.write_text(text.rstrip() + '\n' + (MARKER + '\n' if marker else ''), encoding='utf-8')
    exercise = '# 演習\n\n' + ''.join(f'## 問題{i}\n\n問い。\n\n' for i in range(1, questions + 1))
    (base / 'book/exercises/10.md').write_text(exercise, encoding='utf-8')
    return chapter


class ShapeTest(unittest.TestCase):
    def test_a_marked_chapter_that_follows_the_template_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self.assertEqual(check_chapter(write_repo(base), base), [])

    def test_errors_are_reported_for_each_rule(self):
        cases = {
            'marker': GOOD.rstrip() + '\n',
            'H2 count': GOOD.replace('## まとめと次の章\n\nまとめ。\n\n', ''),
            '数値例': GOOD.replace('## 数値例', '## 例'),
            'last': GOOD.replace('## 制約と出典', '## 出典'),
            'mermaid': GOOD.replace('```mermaid\nflowchart LR\n  A --> B\n```', '図'),
            'image': GOOD.replace('../../data/demo/example.svg', '../../data/demo/missing.svg'),
            'boilerplate': GOOD.replace('症状。', '矢印は情報・エネルギーまたは作業の関係を示す。'),
            'exercise': GOOD,
        }
        for name, text in cases.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                questions = 3 if name == 'exercise' else 4
                chapter = write_repo(base, text, questions, marker=(name != 'marker'))
                errors = check_chapter(chapter, base)
                self.assertTrue(errors, name)
                if name == 'marker':
                    self.assertTrue(any('marker' in e for e in errors))
                elif name == 'H2 count':
                    self.assertTrue(any('H2 count' in e for e in errors))
                elif name == 'boilerplate':
                    self.assertTrue(any('boilerplate' in e for e in errors))
                elif name == 'exercise':
                    self.assertTrue(any('fewer than 4' in e for e in errors))

    def test_repository_chapters_with_the_marker_pass(self):
        checked = 0
        for path in sorted((ROOT / 'book/chapters').glob('*.md')):
            if MARKER in path.read_text(encoding='utf-8'):
                checked += 1
                self.assertEqual(check_chapter(path), [], path.name)
        self.assertGreaterEqual(checked, 1)

    def test_all_36_chapters_keep_the_marker(self):
        # 本編の 36 章すべてが章の型（第 1b 波 S050〜S064、第 2 波 S065〜S083、第 3 波 S084〜S092 で組み直した）。マーカーを失うと上の検査から外れるので、章が 01〜36 の 36 本あることと、全部にマーカーがあることを固定する。
        paths = sorted((ROOT / 'book/chapters').glob('*.md'))
        self.assertEqual([p.name[:2] for p in paths], [f'{n:02d}' for n in range(1, 37)])
        for path in paths:
            self.assertIn(MARKER, path.read_text(encoding='utf-8'), path.name)

    def test_index_lists_each_chapter_once_with_its_h1(self):
        # book/index.md の行が、章のファイルを 1 回ずつ（重複も欠けも無く）、今の H1（先頭の番号を除く）で指す。S090 のマージで 18・19 章の行が 2 回ずつ出た事故の再発を防ぐ。
        rows = re.findall(r'^(\d+)\. \[(.+)\]\(chapters/([^)]+\.md)\)$', (ROOT / 'book/index.md').read_text(encoding='utf-8'), re.M)
        files = sorted(p.name for p in (ROOT / 'book/chapters').glob('*.md'))
        self.assertEqual(sorted(name for _, _, name in rows), files)
        for number, title, name in rows:
            self.assertEqual(name[:2], f'{int(number):02d}', name)
            h1 = re.match(r'# (.+)', (ROOT / 'book/chapters' / name).read_text(encoding='utf-8')).group(1)
            self.assertEqual(title, re.sub(r'^\d+ ', '', h1), name)

    def test_exercises_carry_no_chapter_type_marker(self):
        # マーカーは章の本文の末尾だけに置く（doc/plan/book-chapter-template.md 5 節）。22・23・24 の演習の 1 行目に入っていたのを外した（S099、S098 の B9）。
        for path in sorted((ROOT / 'book/exercises').glob('*.md')):
            self.assertNotIn('chapter-type', path.read_text(encoding='utf-8'), path.name)

    def test_map_in_chapter_01_points_at_files_that_exist(self):
        # 01 章の地図の「ノート」列はバッククォートのパスで、リンクの検査に掛からない。章ごとの行の図解とノートの名前が、実在のファイルで、同じ章番号であることを見る（S099、S097 の L5）。
        rows = re.findall(r'^\| \[(\d\d)\]\(\1-[^)]+\.md\) \|.*\| \[図解\]\(\.\./figures/explainers/([^)]+\.html)\) \| `(src/marimo/[^`]+\.py)` \|$',
                          (ROOT / 'book/chapters/01-learning-path.md').read_text(encoding='utf-8'), re.M)
        self.assertEqual(len(rows), 35)
        self.assertEqual([n for n, _, _ in rows], [f'{k:02d}' for k in range(2, 37)])
        for number, html, notebook in rows:
            self.assertTrue((ROOT / 'book/figures/explainers' / html).is_file(), html)
            self.assertTrue((ROOT / notebook).is_file(), notebook)
            self.assertTrue(html.startswith(f'ch{number}-'), html)
            self.assertTrue(Path(notebook).name.startswith(f'ch{number}_'), notebook)


class MarkerCompatibilityTest(unittest.TestCase):
    def test_marker_changes_neither_slides_nor_repository_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            content = ''.join(f'## 見出し{i}\n\n本文。\n\n' for i in range(1, 12))
            outputs = []
            for name, text in (('with', content + MARKER + '\n'), ('without', content)):
                source = base / name / 'chapters'
                source.mkdir(parents=True)
                (source / '01-demo.md').write_text('# デモ\n\n' + text, encoding='utf-8')
                out = base / name / 'slides'
                run = subprocess.run(
                    [sys.executable, str(ROOT / 'scripts/build_slides.py'), '--source', str(source), '--output', str(out)],
                    capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stderr)
                outputs.append((out / 'chapters/01-demo.html').read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            self.assertNotIn(b'chapter-type', outputs[0])

    def test_marker_is_not_a_link_or_heading_for_the_validator(self):
        from validate_repository import parse_file
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / '01-demo.md'
            path.write_text('## A\n\n[//]: # (chapter-type: v2)\n', encoding='utf-8')
            parsed = parse_file(path)
            self.assertEqual(parsed.links, [])
            self.assertEqual(parsed.ids, {'a'})


if __name__ == '__main__':
    unittest.main()
