"""Code blocks in the chapters that say they come from a real .mo file must match that file.

A ```modelica block is an excerpt unless the paragraph just before it says it is a
teaching snippet ("説明用"). Each excerpt must be made of runs of consecutive lines of
src/Modelica/ModelicaLearningJP/package.mo or src/Modelica/ThermalPlant/ThermalPlant.mo,
character for character. A line that is only `// ...` marks omitted lines and splits
the block into runs. (S099, review S097 M2)
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('src/Modelica/ModelicaLearningJP/package.mo', 'src/Modelica/ThermalPlant/ThermalPlant.mo')
OMIT = '// ...'


def blocks(path):
    """(first line number, previous paragraph, block lines) for each ```modelica block."""
    lines = path.read_text(encoding='utf-8').split('\n')
    found = []
    i = 0
    while i < len(lines):
        if lines[i].strip() == '```modelica':
            end = lines.index('```', i + 1)
            j = i - 1
            while j >= 0 and not lines[j].strip():
                j -= 1
            found.append((i + 1, lines[j], [line.rstrip() for line in lines[i + 1:end]]))
            i = end
        i += 1
    return found


def runs(block):
    out, cur = [], []
    for line in block:
        if line.strip() == OMIT:
            out.append(cur)
            cur = []
        else:
            cur.append(line)
    out.append(cur)
    return [r for r in out if r]


def in_file(run, file_lines):
    n = len(run)
    return any(file_lines[k:k + n] == run for k in range(len(file_lines) - n + 1))


class BookExcerptTest(unittest.TestCase):
    def test_excerpts_are_consecutive_lines_of_the_real_files(self):
        files = [[line.rstrip() for line in (ROOT / s).read_text(encoding='utf-8').split('\n')] for s in SOURCES]
        checked = 0
        for chapter in sorted((ROOT / 'book/chapters').glob('*.md')):
            for number, previous, block in blocks(chapter):
                if '説明用' in previous:
                    continue
                checked += 1
                for run in runs(block):
                    where = f'{chapter.name}:{number}'
                    self.assertTrue(any(in_file(run, f) for f in files),
                                    f'{where}: not consecutive lines of {SOURCES}: {run[0].strip()!r} ...')
        self.assertGreaterEqual(checked, 7)

    def test_teaching_snippets_are_marked(self):
        marked = 0
        for chapter in sorted((ROOT / 'book/chapters').glob('*.md')):
            for _, previous, _ in blocks(chapter):
                marked += '説明用' in previous
        self.assertGreaterEqual(marked, 2, 'the paragraph before a teaching snippet says 説明用')

    def test_omission_marker_is_used_only_between_runs(self):
        for chapter in sorted((ROOT / 'book/chapters').glob('*.md')):
            for number, _, block in blocks(chapter):
                self.assertTrue(block and block[0].strip() != OMIT and block[-1].strip() != OMIT,
                                f'{chapter.name}:{number}: {OMIT} at the edge of a block')


if __name__ == '__main__':
    unittest.main()
