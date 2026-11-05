import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('learning', Path(__file__).resolve().parents[1]/'examples/controls/learning.py')

class LearningTests(unittest.TestCase):
    def test_priority_and_write_safety(self):
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        p=m.MockPriority();p.write(8,0.4);p.write(4,0.8)
        self.assertEqual(p.value(),0.8);p.write(4,None);self.assertEqual(p.value(),0.4)
        with self.assertRaises(ValueError):p.write(2,2)
    def test_estimation_and_wallclock(self):
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        self.assertEqual(m.estimate_gain(20,22,2,1),1)
        sleeps=[];self.assertEqual(m.wait_until(10,12,lambda:11,sleeps.append),0);self.assertEqual(sleeps,[1])
        self.assertEqual(m.wait_until(10,12,lambda:13,sleeps.append),1)

if __name__=='__main__':unittest.main()
