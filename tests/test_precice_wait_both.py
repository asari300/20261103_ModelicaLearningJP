"""src/Python/precice/run.py の wait_both（S022）。preCICE は使わず、普通のプロセスで確かめる。"""
import importlib.util
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('precice_run', ROOT / 'src/Python/precice/run.py')
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)


def proc(code):
    return subprocess.Popen([sys.executable, '-c', code])


class WaitBoth(unittest.TestCase):
    def test_both_succeed(self):
        self.assertEqual(run.wait_both(proc('pass'), proc('import time; time.sleep(0.2)'), poll=0.05), [0, 0])

    def test_one_fails_the_other_is_stopped_quickly(self):
        start = time.monotonic()
        codes = run.wait_both(proc('raise SystemExit(3)'), proc('import time; time.sleep(60)'), poll=0.05)
        self.assertEqual(codes, [3, 'killed'])
        self.assertLess(time.monotonic() - start, 10)

    def test_timeout_stops_both(self):
        codes = run.wait_both(proc('import time; time.sleep(60)'), proc('import time; time.sleep(60)'), timeout=0.3, poll=0.05)
        self.assertEqual(codes, ['killed', 'killed'])


if __name__ == '__main__':
    unittest.main()
