"""STRICT（MODELICALEARNING_STRICT_OMC=1）のノートが、途中で止まった omc で失敗することの試験（S095、S094 の M1）。

marimo が要るので core の群には置かない（core は skip を失敗にする）。名前を test_ で始めないのは browser_ui.py と同じ流儀。
scripts/marimo_check.sh が .venv-marimo の Python で動かす（CI の marimo ジョブと openmodelica ジョブの最後の step）。
代役の omc は tests/test_marimo_common.py のもの。実 omc は使わない。
"""
import inspect
import os
import re
import runpy
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.test_marimo_common import FAKE_OMC  # noqa: E402


class StrictNotebookTest(unittest.TestCase):
    def run_notebook(self, **env):
        with tempfile.TemporaryDirectory() as tmp:
            omc = Path(tmp) / 'omc'
            omc.write_text(FAKE_OMC, encoding='utf-8')
            omc.chmod(omc.stat().st_mode | stat.S_IXUSR)
            full = {**os.environ, 'PATH': f'{tmp}:{os.environ["PATH"]}', 'MODELICALEARNING_STRICT_OMC': '1', **env}
            return subprocess.run([sys.executable, str(ROOT / 'src/marimo/ch05_euler_stability.py')],
                                  env=full, capture_output=True, text=True, timeout=300)

    def test_strict_notebook_passes_when_the_fake_run_is_complete(self):
        # 失敗の試験が「どんな代役でも落ちる」ことで通らないように、正しい代役では通ることも見る
        done = self.run_notebook()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_strict_notebook_fails_when_omc_stops_early(self):
        done = self.run_notebook(FAKE_LAST='2.5', FAKE_FAILED_RECORD='1')
        self.assertNotEqual(done.returncode, 0, done.stdout + done.stderr)


class MarkdownIndentTest(unittest.TestCase):
    """mo.md に渡す文字列で、見出し・箇条書き・番号つきの行が 4 空白以上字下げされたまま残らないこと（S101）。

    f-string に複数行の値（箇条書きなど）を埋めると、marimo が行う cleandoc の後に字下げが残り、
    見出しが生の `###` で出る・箇条書きが入れ子になる。表の行（`|`）は、表の途中なら字下げされていても描画されるので見ない。
    ただし空行の直後の行（表の最初の行・地の文）が 4 空白以上残ると、コードブロックになって生の `|` や `` ` `` で出る（S153、ブラウザで開いて見つけた。
    `"\n".join(` の先頭が 0 字下げで、cleandoc が字下げを引ききれなかった）。
    """
    BAD = re.compile(r'^ {4,}(#{1,6} |[-*] |\d+\. )')
    TABLE_START = re.compile(r'^ {4,}\S')

    def test_no_notebook_leaves_indented_heading_or_list_lines(self):
        import marimo as mo
        seen = []
        real = mo.md
        mo.md = lambda text, *a, **k: (seen.append(text), real(text, *a, **k))[1]
        found = []
        try:
            for path in sorted((ROOT / 'src/marimo').glob('ch*.py')) + sorted((ROOT / 'src/marimo').glob('dd_*.py')):
                seen.clear()
                sys.path.insert(0, str(path.parent))
                try:
                    runpy.run_path(str(path), run_name='__main__')
                except SystemExit:
                    pass
                finally:
                    sys.path.remove(str(path.parent))
                for text in seen:
                    prev = ''
                    for line in inspect.cleandoc(text).split('\n'):
                        if self.BAD.match(line) or (self.TABLE_START.match(line) and not prev.strip()):
                            found.append(f'{path.name}: {line.strip()[:60]}')
                        prev = line
        finally:
            mo.md = real
        self.assertEqual(found, [])


if __name__ == '__main__':
    unittest.main()
