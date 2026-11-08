import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('boundary', Path(__file__).resolve().parents[1] / 'src/Python/openfoam/boundary.py')

class BoundaryTests(unittest.TestCase):
    def test_integral_and_opposite_side(self):
        m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        self.assertEqual(m.exchange_flux([10.,20.],[2.,3.],1,1),(-80.,80.))
    def test_mismatch_and_stale_rejected(self):
        m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        with self.assertRaises(ValueError): m.exchange_flux([10.],[2.,3.],1,1)
        with self.assertRaises(ValueError): m.exchange_flux([10.],[2.],0,1)

if __name__=='__main__': unittest.main()
