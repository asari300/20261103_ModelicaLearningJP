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

    def test_rebuilt_chapters_keep_the_marker(self):
        # 第 1b 波（S050〜S064）で組み直した 11 章と、第 2 波（S065〜S083）で組み直した 16 章。マーカーを失うと上の検査から外れるので、名前で固定する。第 3 波の章（23・26 など）は足す。
        rebuilt = ('01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '16', '17',
                   '20', '21', '22', '25', '28', '29', '30', '31', '32', '33', '36')
        for number in rebuilt:
            [path] = sorted((ROOT / 'book/chapters').glob(f'{number}-*.md'))
            self.assertIn(MARKER, path.read_text(encoding='utf-8'), path.name)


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
