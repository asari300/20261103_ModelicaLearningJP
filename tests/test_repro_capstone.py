import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReproducibilityTest(unittest.TestCase):
    def test_core_excludes_optional_and_runs_offline_ssp(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests = Path(tmp)
            (tests / 'test_integration_fmu_runner.py').write_text('raise RuntimeError("optional FMI imported")\n')
            (tests / 'test_controls_fmu_bridge.py').write_text('raise RuntimeError("optional bridge imported")\n')
            (tests / 'test_ssp_offline.py').write_text('import unittest\nclass SSPArchiveTest(unittest.TestCase):\n def test_rejects_missing_resource_offline(self): pass\n')
            (tests / 'test_ssp_reference_archive.py').write_text('raise RuntimeError("optional SSP imported")\n')
            (tests / 'test_new_optional.py').write_text('raise RuntimeError("new optional imported")\n')
            (tests / 'validation_groups.json').write_text('{"core": ["test_ssp_offline.py"], "fmi": ["test_integration_fmu_runner.py", "test_controls_fmu_bridge.py", "test_new_optional.py"], "ssp": ["test_ssp_reference_archive.py"], "protocols": []}')
            env = {**os.environ, 'TESTS_DIR': str(tests)}
            env.pop('REFERENCE_FMU', None)
            p = subprocess.run([sys.executable, str(ROOT / 'scripts/validate_all.py')], env=env, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn('CORE: PASS=1 FAIL=0 SKIP=0', p.stdout)
            self.assertIn('SSP: NOT RUN', p.stdout)

    def test_unclassified_new_test_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests = Path(tmp)
            (tests / 'validation_groups.json').write_text('{"core": [], "fmi": [], "ssp": [], "protocols": []}')
            (tests / 'test_surprise.py').write_text('raise RuntimeError("must not import")\n')
            p = subprocess.run([sys.executable, str(ROOT / 'scripts/validate_all.py')], env={**os.environ, 'TESTS_DIR': str(tests)}, capture_output=True, text=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn('unclassified', p.stdout + p.stderr)
            self.assertNotIn('must not import', p.stdout + p.stderr)

    def test_optional_group_runs_when_requested(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests = Path(tmp)
            (tests / 'validation_groups.json').write_text('{"core": ["test_core.py"], "fmi": ["test_extra.py"], "ssp": [], "protocols": []}')
            (tests / 'test_core.py').write_text('import unittest\nclass Core(unittest.TestCase):\n def test_core(self): pass\n')
            (tests / 'test_extra.py').write_text('import unittest\nclass Optional(unittest.TestCase):\n def test_optional(self): pass\n')
            p = subprocess.run([sys.executable, str(ROOT / 'scripts/validate_all.py'), '--fmi'], env={**os.environ, 'TESTS_DIR': str(tests)}, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn('FMI: PASS=1 FAIL=0 SKIP=0', p.stdout)

    def test_no_core_runs_only_the_requested_group_and_alone_is_rejected(self):
        # S148: CI の fmi・protocols・browser ジョブは core を回し直さない（core は core ジョブ）
        with tempfile.TemporaryDirectory() as tmp:
            tests = Path(tmp)
            (tests / 'validation_groups.json').write_text('{"core": ["test_core.py"], "fmi": ["test_extra.py"], "ssp": [], "protocols": []}')
            (tests / 'test_core.py').write_text('raise RuntimeError("core must not be imported")\n')
            (tests / 'test_extra.py').write_text('import unittest\nclass Optional(unittest.TestCase):\n def test_optional(self): pass\n')
            run = lambda *a: subprocess.run([sys.executable, str(ROOT / 'scripts/validate_all.py'), *a], env={**os.environ, 'TESTS_DIR': str(tests)}, capture_output=True, text=True)
            p = run('--no-core', '--fmi')
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn('CORE: NOT RUN (--no-core', p.stdout)
            self.assertIn('FMI: PASS=1 FAIL=0 SKIP=0', p.stdout)
            self.assertNotIn('core must not be imported', p.stdout + p.stderr)
            p = run('--no-core')
            self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
            self.assertNotIn('CORE:', p.stdout)

    def test_capstone_cli_writes_deterministic_physical_results(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            cmd = [sys.executable, str(ROOT / 'src/Python/examples/hvac_capstone.py'), str(out)]
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            with (out / 'hvac_timeseries.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 3 * 96)
            self.assertEqual({r['controller'] for r in rows}, {'pid', 'hysteresis', 'mpc'})
            self.assertLess(max(abs(float(r['residual_kwh'])) for r in rows), 1e-9)
            self.assertTrue((out / 'hvac_summary.csv').is_file())
            self.assertIn('<svg', (out / 'hvac_temperature.svg').read_text())
            original = (out / 'hvac_timeseries.csv').read_bytes()
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            self.assertEqual(original, (out / 'hvac_timeseries.csv').read_bytes())
