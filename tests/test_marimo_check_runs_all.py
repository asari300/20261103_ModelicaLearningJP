"""S274: scripts/marimo_check.sh runs every notebook even when one fails, then exits non-zero and names the failures.

The script runs with stand-in `marimo` and `python` (shell scripts picked up through MARIMO_VENV) over a throw-away tree
of fake notebooks in the system temp folder. No real marimo or omc runs here.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTES = ['ch01_a.py', 'ch02_b.py', 'dd_c.py', 'dd_d.py', 'dd_e.py']

FAKE_MARIMO = '#!/bin/sh\necho "marimo $*" >> "$LOG"\n[ -e "$TREE/fail-check" ] && exit 2\nexit 0\n'
# `python -m unittest tests.marimo_strict` is the strict step; `python <note>` runs one notebook.
FAKE_PYTHON = (
    '#!/bin/sh\necho "python $*" >> "$LOG"\n'
    'if [ "$1" = -m ]; then [ -e "$TREE/fail-strict" ] && exit 3; exit 0; fi\n'
    'grep -qx "$(basename "$1")" "$TREE/fail-notes" 2>/dev/null && exit 1\nexit 0\n'
)


class MarimoCheckRunsAllTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tree = Path(self.tmp.name)
        (self.tree / 'scripts').mkdir()
        shutil.copy(ROOT / 'scripts/marimo_check.sh', self.tree / 'scripts/marimo_check.sh')
        (self.tree / 'src/marimo').mkdir(parents=True)
        for name in NOTES:
            (self.tree / 'src/marimo' / name).write_text('')
        bin_dir = self.tree / 'venv/bin'
        bin_dir.mkdir(parents=True)
        for name, body in (('marimo', FAKE_MARIMO), ('python', FAKE_PYTHON)):
            (bin_dir / name).write_text(body)
            (bin_dir / name).chmod(0o755)
        self.log = self.tree / 'calls.txt'

    def run_script(self, fail_notes=(), fail_check=False, fail_strict=False):
        (self.tree / 'fail-notes').write_text(''.join(n + '\n' for n in fail_notes))
        if fail_check:
            (self.tree / 'fail-check').write_text('')
        if fail_strict:
            (self.tree / 'fail-strict').write_text('')
        env = dict(os.environ, MARIMO_VENV=str(self.tree / 'venv'), LOG=str(self.log), TREE=str(self.tree))
        result = subprocess.run(['sh', str(self.tree / 'scripts/marimo_check.sh')], env=env, capture_output=True, text=True)
        calls = self.log.read_text().splitlines() if self.log.exists() else []
        return result, calls

    def ran_notes(self, calls):
        return [c.split('/')[-1] for c in calls if c.startswith('python src/marimo/')]

    def test_all_pass_exits_zero(self):
        result, calls = self.run_script()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.ran_notes(calls), NOTES)
        for name in NOTES:
            self.assertIn(f'ran src/marimo/{name}', result.stdout)
        self.assertNotIn('FAILED', result.stdout + result.stderr)
        self.assertIn('python -m unittest tests.marimo_strict', calls)

    def test_a_failing_middle_notebook_does_not_stop_the_rest(self):
        result, calls = self.run_script(fail_notes=['ch02_b.py'])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.ran_notes(calls), NOTES)
        self.assertIn('python -m unittest tests.marimo_strict', calls)
        self.assertIn('failed src/marimo/ch02_b.py', result.stdout)
        self.assertIn('ran src/marimo/dd_e.py', result.stdout)
        self.assertNotIn('ran src/marimo/ch02_b.py', result.stdout)
        self.assertIn('FAILED: src/marimo/ch02_b.py', result.stdout)

    def test_every_failing_notebook_is_listed_at_the_end(self):
        result, calls = self.run_script(fail_notes=['ch01_a.py', 'dd_d.py'])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.ran_notes(calls), NOTES)
        tail = result.stdout[result.stdout.index('FAILED'):]
        self.assertIn('FAILED: src/marimo/ch01_a.py', tail)
        self.assertIn('FAILED: src/marimo/dd_d.py', tail)
        self.assertNotIn('ch02_b', tail)
        # the FAILED lines come after the last "ran" line, so a reader of the CI log sees them together at the end
        self.assertGreater(result.stdout.index('FAILED'), result.stdout.rindex('ran src/marimo/'))

    def test_failing_marimo_check_still_runs_the_notebooks(self):
        result, calls = self.run_script(fail_check=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.ran_notes(calls), NOTES)
        self.assertIn('python -m unittest tests.marimo_strict', calls)
        self.assertIn('FAILED: marimo check', result.stdout)

    def test_failing_strict_unittest_exits_nonzero_after_the_notebooks(self):
        result, calls = self.run_script(fail_strict=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.ran_notes(calls), NOTES)
        self.assertIn('FAILED: tests.marimo_strict', result.stdout)


if __name__ == '__main__':
    unittest.main()
