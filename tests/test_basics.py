import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class BasicsTest(unittest.TestCase):
    def test_energy_balances_and_euler_convergence(self):
        sys.path.insert(0, str(ROOT / 'src/Python/examples'))
        from basics import energy_balance_errors
        coarse = energy_balance_errors(dt=0.01)
        fine = energy_balance_errors(dt=0.002)
        self.assertLess(fine['spring'], coarse['spring'])
        self.assertLess(fine['spring'], 0.02)
        self.assertLess(fine['heat'], 1e-8)

    def test_other_physics_against_exact_solutions(self):
        sys.path.insert(0, str(ROOT / 'src/Python/examples'))
        from basics import compare_spring_and_heat
        errors = compare_spring_and_heat()
        self.assertLess(errors['spring'], 0.01)
        self.assertLess(errors['heat'], 0.01)

    def test_cli_numerical_comparison_and_svg(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, str(ROOT / 'src/Python/examples/basics.py'), '--output', tmp], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            with open(Path(tmp) / 'basics.csv', newline='') as f:
                rows = list(csv.DictReader(f))
            self.assertGreater(len(rows), 10)
            self.assertLess(max(abs(float(r['rc_numeric']) - float(r['rc_exact'])) for r in rows), 0.01)
            self.assertIn('<svg', (Path(tmp) / 'basics.svg').read_text())

if __name__ == '__main__':
    unittest.main()
