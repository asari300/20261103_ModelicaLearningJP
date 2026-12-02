"""STRICT（MODELICALEARNING_STRICT_OMC=1）のノートが、途中で止まった omc で失敗することの試験（S095、S094 の M1）。

marimo が要るので core の群には置かない（core は skip を失敗にする）。名前を test_ で始めないのは browser_ui.py と同じ流儀。
scripts/marimo_check.sh が .venv-marimo の Python で動かす（CI の marimo ジョブと openmodelica ジョブの最後の step）。
代役の omc は tests/test_marimo_common.py のもの。実 omc は使わない。
"""
import os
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


if __name__ == '__main__':
    unittest.main()
