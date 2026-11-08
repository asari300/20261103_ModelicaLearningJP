import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ToolingTest(unittest.TestCase):
    def test_environment_output_contains_detected_versions(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            output = Path(temp) / 'environment.json'
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/environment.py'), str(output)], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(output.read_text())
            for key in ('time_utc', 'os', 'cpu', 'python', 'rustc', 'cargo', 'omc', 'openfoam'):
                self.assertIn(key, data)
            self.assertTrue(data['python'])

    def test_core_skip_is_not_reported_as_pass(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            tests = Path(temp)
            (tests / 'test_example.py').write_text('import unittest\nclass Sample(unittest.TestCase):\n @unittest.skip("not installed")\n def test_one(self): pass\n')
            (tests / 'validation_groups.json').write_text('{"core": ["test_example.py"], "fmi": [], "ssp": [], "protocols": []}')
            import os
            result = subprocess.run(['sh', str(ROOT / 'scripts/validate_all.sh')], cwd=ROOT, env={**os.environ, 'TESTS_DIR': str(tests), 'PYTHON': sys.executable}, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('SKIP', result.stdout + result.stderr)

    def test_setup_reports_missing_ensurepip(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            fake = Path(temp) / 'python'
            fake.write_text('#!/bin/sh\nexit 1\n')
            fake.chmod(0o755)
            import os
            result = subprocess.run(['sh', str(ROOT / 'scripts/setup.sh')], cwd=ROOT, env={**os.environ, 'PYTHON': str(fake), 'VENV_DIR': str(Path(temp) / 'venv')}, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('ensurepip', result.stderr)
            self.assertIn('administrator', result.stderr)


if __name__ == '__main__':
    unittest.main()
