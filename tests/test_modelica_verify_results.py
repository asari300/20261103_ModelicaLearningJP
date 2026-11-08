"""src/Modelica/verify_results.py の読み取りと合否（S012）。OpenModelica は使わず、解析解から作った CSV で確かめる。"""
import csv
import importlib.util
import math
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('verify_results', ROOT / 'src/Modelica/verify_results.py')
vr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vr)
LOG = 'Check of M completed successfully.\n' * 8


def write(folder, model, columns, stop, n=500):
    times = [stop * i / n for i in range(n + 1)]
    with (folder / f'{model}_res.csv').open('w', newline='') as f:
        w = csv.writer(f, quoting=csv.QUOTE_NONNUMERIC)
        w.writerow(['time', *columns])
        for t in times:
            w.writerow([t, *(fn(t) for fn in columns.values())])


def synthetic(folder, rc_offset=0.0):
    rc = lambda t: vr.ANALYTIC[('RC', 'v')](t) + rc_offset
    spring, heat = vr.ANALYTIC[('SpringMass', 'x')], vr.ANALYTIC[('HeatCapacity', 'T')]
    write(folder, 'RC', {'v': rc}, 5)
    write(folder, 'RCComponents', {'capacitor.v': rc}, 5)
    write(folder, 'SpringMass', {'x': spring}, 20)
    write(folder, 'SpringMassComponents', {'mass.s': spring}, 20)
    write(folder, 'HeatCapacity', {'T': heat}, 600)
    write(folder, 'HeatCapacityComponents', {'capacity.T': heat}, 600)
    write(folder, 'RoomControl', {'T': lambda t: 293.15 + 0.5 * math.sin(t / 3000),
                                  'heater': lambda t: float(math.sin(t / 3000) < 0)}, 86400)
    write(folder, 'FluidCircuit', {'pipe.port_a.m_flow': lambda t: 3.2}, 10)


class VerifyResults(unittest.TestCase):
    def test_synthetic_analytic_results_pass(self):
        with tempfile.TemporaryDirectory() as d:
            synthetic(Path(d))
            self.assertEqual(vr.check(LOG, d), [])

    def test_offset_and_missing_checks_fail(self):
        with tempfile.TemporaryDirectory() as d:
            synthetic(Path(d), rc_offset=1e-3)
            problems = vr.check(LOG.replace('successfully', 'with errors', 1), d)
            self.assertTrue(any('checkModel succeeded 7/8' in p for p in problems), problems)
            self.assertTrue(any(p.startswith('RC.v off') for p in problems), problems)


if __name__ == '__main__':
    unittest.main()
