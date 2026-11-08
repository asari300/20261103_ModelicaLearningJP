import importlib.util
import math
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('coupling', Path(__file__).resolve().parents[1] / 'src/Python/openfoam/coupling.py')
class CouplingTests(unittest.TestCase):
    def test_file_exchange_conservation_and_dt_sweep(self):
        coupling = importlib.util.module_from_spec(spec); spec.loader.exec_module(coupling)
        errors = []
        for dt in (1, .5, .25):
            with tempfile.TemporaryDirectory() as d:
                a, b = 320., 280.
                for step in range(round(10 / dt)):
                    a, b, q = coupling.exchange(Path(d), step, a, b, 100., 200., 2., 3., dt)
                    self.assertAlmostEqual(100*a + 200*b, 88000., places=7)
                exact = 88000/300 + (320 - 88000/300)*math.exp(-2*3*(1/100+1/200)*10)
                errors.append(abs(a-exact))
        self.assertGreater(errors[0], errors[1]); self.assertGreater(errors[1], errors[2])

    def test_reject_invalid_physics(self):
        coupling = importlib.util.module_from_spec(spec); spec.loader.exec_module(coupling)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): coupling.exchange(Path(d), 0, 300, 290, 1, 1, 1, -1, 1)
            with self.assertRaises(ValueError): coupling.exchange(Path(d), 0, 300, 290, 1, 1, 1, 1, 0)

if __name__ == '__main__': unittest.main()
