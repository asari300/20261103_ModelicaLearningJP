import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ToolingTest(unittest.TestCase):
    def test_no_test_makes_scratch_folders_inside_the_work_tree(self):
        # An interrupted run would leave tmpXXXX/ in the tree and finish-session's `git add -A` would commit it (S036).
        bad = [p.name for p in sorted((ROOT / 'tests').glob('*.py')) if re.search(r'dir\s*=\s*(str\()?ROOT\b', p.read_text())]
        self.assertEqual(bad, [])

    def test_environment_output_contains_detected_versions(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'environment.json'
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/environment.py'), str(output)], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(output.read_text())
            for key in ('time_utc', 'os', 'cpu', 'python', 'rustc', 'cargo', 'omc', 'openfoam'):
                self.assertIn(key, data)
            self.assertTrue(data['python'])

    def test_default_outputs_do_not_depend_on_the_current_folder(self):
        sys.path.insert(0, str(ROOT / 'scripts')); sys.path.insert(0, str(ROOT / 'src/Python/examples'))
        try:
            import environment, basics
        finally:
            del sys.path[:2]
        self.assertEqual(environment.DEFAULT_OUTPUT, ROOT / 'doc/reports/environment.json')
        self.assertEqual(basics.DEFAULT_OUTPUT, ROOT / 'data/basics')

    def test_fetch_replaces_a_corrupt_cached_download(self):
        import hashlib, importlib.util, io
        spec = importlib.util.spec_from_file_location('fetch_reference_fmu', ROOT / 'scripts/fetch_reference_fmu.py')
        fetch = importlib.util.module_from_spec(spec); spec.loader.exec_module(fetch)
        good = b'good archive'
        with tempfile.TemporaryDirectory() as temp:
            fetch.CACHE = Path(temp)
            (Path(temp) / 'a.zip').write_bytes(b'truncated')
            original = fetch.urllib.request.urlopen
            fetch.urllib.request.urlopen = lambda url, timeout: io.BytesIO(good)
            try:
                data = fetch.obtain('a.zip', 'https://example.invalid/a.zip', hashlib.sha256(good).hexdigest())
            finally:
                fetch.urllib.request.urlopen = original
            self.assertEqual(data, good)
            self.assertEqual((Path(temp) / 'a.zip').read_bytes(), good)

    def test_core_skip_is_not_reported_as_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            tests = Path(temp)
            (tests / 'test_example.py').write_text('import unittest\nclass Sample(unittest.TestCase):\n @unittest.skip("not installed")\n def test_one(self): pass\n')
            (tests / 'validation_groups.json').write_text('{"core": ["test_example.py"], "fmi": [], "ssp": [], "protocols": []}')
            import os
            result = subprocess.run(['sh', str(ROOT / 'scripts/validate_all.sh')], cwd=ROOT, env={**os.environ, 'TESTS_DIR': str(tests), 'PYTHON': sys.executable}, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('SKIP', result.stdout + result.stderr)

    def test_setup_reports_missing_ensurepip(self):
        with tempfile.TemporaryDirectory() as temp:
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
