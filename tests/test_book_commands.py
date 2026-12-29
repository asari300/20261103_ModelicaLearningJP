import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = re.compile(r'```.*?```|`[^`\n]+`', re.S)  # fenced blocks and inline code
STDLIB = sys.stdlib_module_names


# omc の診断の文（コードとして引いたもの）。英語の文中の "import" は Python の import 文ではない（S257）
DIAGNOSTIC_TEXT = ('several unqualified import statements', 'Qualified import name')


def commands():
    for md in sorted((ROOT / 'book').rglob('*.md')):
        for m in CODE.finditer(md.read_text(encoding='utf-8')):
            yield md.relative_to(ROOT), m.group(0)


class BookCommandsTest(unittest.TestCase):
    """The commands in book/ must point at modules and files that exist in the repository."""

    def test_imports_resolve(self):
        bad = []
        for md, code in commands():
            # `cd dir && python3 -c 'import m'` runs in dir, otherwise at the repository root
            roots = [ROOT] + [ROOT / d for d in re.findall(r'\bcd (\S+)', code)]
            scan = code
            for text in DIAGNOSTIC_TEXT:
                scan = scan.replace(text, '')
            for mod in re.findall(r'\bfrom ([\w.]+) import\b|(?:^|[;\'"\s])import ([\w.]+)', scan):
                top = (mod[0] or mod[1]).split('.')[0]
                if top not in STDLIB and not any((r / top).is_dir() or (r / f'{top}.py').is_file() for r in roots):
                    bad.append(f'{md}: import {top}')
        self.assertEqual(bad, [])

    def test_python_scripts_and_unittest_modules_exist(self):
        bad = []
        for md, code in commands():
            paths = re.findall(r'\bpython3?\s+(?:-I\s+)?([\w./-]+\.py)\b', code) + re.findall(r'bin/python\s+([\w./-]+\.py)\b', code)
            paths += [f'tests/{p}' for p in re.findall(r'-p (test_\w+\.py)', code)]
            paths += [p.replace('.', '/') + '.py' for p in re.findall(r'unittest (tests\.\w+)', code)]
            bad += [f'{md}: {p}' for p in paths if not (ROOT / p).is_file()]
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()
