import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class SweepTest(unittest.TestCase):
    def test_records_success_and_invalid_parameter(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'sweep.csv'
            subprocess.run([sys.executable, str(ROOT / 'src/Python/examples/parameter_sweep.py'), str(output)], check=True)
            with output.open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 4)
            self.assertEqual([row['status'] for row in rows], ['ok', 'ok', 'ok', 'error'])
            self.assertTrue(rows[-1]['error'])
            self.assertEqual(rows[-1]['energy_kwh'], '')
