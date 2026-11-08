"""src/Modelica/rumoca/verify_decay.py の判定（S025）。Rumoca は使わず、解析解から作った合成の CSV と IR で確かめる。"""
import importlib.util
import json
import math
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('verify_decay', ROOT / 'src/Modelica/rumoca/verify_decay.py')
vd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vd)


def write(root, scale=1.0, header='time,x', states=1, parameters=1):
    root = Path(root)
    k = vd.k_from_model()
    rows = [(0.1 * i, math.exp(-k * 0.1 * i) * (scale if i else 1.0)) for i in range(101)]
    (root / 'd.csv').write_text(header + '\n' + '\n'.join(f'{t!r},{x!r}' for t, x in rows) + '\n')
    (root / 'ir.json').write_text(json.dumps({'solve_layout': {'state_scalar_count': states, 'parameter_count': parameters}}))
    return root / 'd.csv', root / 'ir.json'


class RumocaDecayCheck(unittest.TestCase):
    def problems(self, **kwargs):
        with tempfile.TemporaryDirectory() as d:
            return vd.check(*write(d, **kwargs))[0]

    def test_the_analytic_solution_passes(self):
        self.assertEqual(self.problems(), [])

    def test_the_model_constant_is_read_from_decay_mo(self):
        self.assertEqual(vd.k_from_model(), 0.1)

    def test_a_result_that_is_off_by_one_percent_is_reported(self):
        self.assertIn('max |x - exp(-k t)|', ' '.join(self.problems(scale=1.01)))

    def test_missing_columns_are_reported(self):
        self.assertIn('no time/x columns', ' '.join(self.problems(header='t,y')))

    def test_a_wrong_structure_in_the_solve_ir_is_reported(self):
        self.assertIn('expected 1 and 1', ' '.join(self.problems(states=2)))


if __name__ == '__main__':
    unittest.main()
