"""src/Modelica/verify_msl_examples.py の読み取りと合否（S108）。OpenModelica は使わず、解析解から作った合成 CSV で確かめる。

実際の Examples の実行は CI の openmodelica ジョブ（と手元の omc）で、ここでは回さない。
"""
import csv
import importlib.util
import math
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('verify_msl_examples', ROOT / 'src/Modelica/verify_msl_examples.py')
vm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vm)
LOG = ''.join(f'Check of {n} completed successfully.\nClass {n} has {c} equation(s) and {c} variable(s).\n' for n, c in vm.COUNTS.items())
W, SIGMA = 100.0, 5.0
WD = math.sqrt(W * W - SIGMA * SIGMA)


def write(folder, model, columns, stop, n=500):
    with (Path(folder) / f'{model}_res.csv').open('w', newline='') as f:
        w = csv.writer(f, quoting=csv.QUOTE_NONNUMERIC)
        w.writerow(['time', *columns])
        for i in range(n + 1):
            t = stop * i / n
            w.writerow([t, *(fn(t) for fn in columns.values())])


def synthetic(folder, heat_offset=0.0):
    tau = 0.75
    write(folder, 'TwoMasses', {'mass1.T': lambda t: 323.15 + 50 * math.exp(-t / tau) + heat_offset,
                                'mass2.T': lambda t: 323.15 - 50 * math.exp(-t / tau)}, 1.0)
    free = lambda t: -t * math.cos(W * t) / (2 * W) + math.sin(W * t) / (2 * W * W)
    forced = lambda t: -math.cos(W * t) / 1000 + math.exp(-SIGMA * t) * (math.cos(WD * t) + SIGMA / WD * math.sin(WD * t)) / 1000
    write(folder, 'Oscillator', {'mass1.s': lambda t: free(t) - 0.5, 'mass2.s': lambda t: forced(t) - 0.5,
                                 'damper1.lossPower': lambda t: 0.0}, 1.0)
    k = 1e-3 / 50
    peak = (-1 + math.sqrt(1 + 4 * k * 484)) / (2 * k)
    power = lambda t: peak * math.sin(2 * math.pi * t) ** 2
    write(folder, 'Resistor', {'resistor.LossPower': power, 'resistor.v': lambda t: 1.0, 'resistor.i': power,
                               'thermalConductor.Q_flow': power, 'fixedTemperature.port.Q_flow': power,
                               'resistor.T_heatPort': lambda t: 293.15 + power(t) / 50,
                               'resistor.R_actual': lambda t: 100 * (1 + 1e-3 * power(t) / 50)}, 5.0)


class VerifyMslExamples(unittest.TestCase):
    def test_synthetic_analytic_results_pass(self):
        with tempfile.TemporaryDirectory() as d:
            synthetic(d)
            self.assertEqual(vm.check(LOG, d), [])

    def test_an_offset_and_a_wrong_count_fail(self):
        with tempfile.TemporaryDirectory() as d:
            synthetic(d, heat_offset=0.1)
            problems = vm.check(LOG.replace('has 50 equation', 'has 51 equation', 1), d)
            self.assertTrue(any('TwoMasses' in p and 'off by' in p for p in problems), problems)
            self.assertTrue(any('expected (50, 50)' in p for p in problems), problems)

    def test_the_chapter_quotes_the_counts(self):
        chapter = (ROOT / 'book/chapters/07-msl.md').read_text(encoding='utf-8')
        for name, n in vm.COUNTS.items():
            self.assertIn(name.removeprefix('Modelica.'), chapter)
            self.assertIn(f'{n} と {n}', chapter)


if __name__ == '__main__':
    unittest.main()
