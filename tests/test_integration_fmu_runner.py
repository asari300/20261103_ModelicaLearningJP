import os, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
class FMUTest(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("REFERENCE_FMU"), "set REFERENCE_FMU to official FMI 2 Feedthrough")
    def test_reference_feedthrough(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"result.csv"
            subprocess.run([sys.executable,str(ROOT/"examples/python/fmu_run.py"),os.environ["REFERENCE_FMU"],str(ROOT/"examples/fmi/feedthrough_input.csv"),str(out),"Float64_continuous_output"],check=True)
            self.assertTrue(out.exists())
            self.assertTrue(out.with_suffix(".svg").exists())
            import csv
            with out.open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 501)
            # FMPy FMI2 applies the linearly interpolated u(t)=t at the start
            # of each step, holds it, and records after reaching the next point.
            self.assertAlmostEqual(float(rows[0]["Float64_continuous_output"]), 0.0, delta=1e-12)
            for previous, current in zip(rows, rows[1:]):
                self.assertAlmostEqual(float(current["Float64_continuous_output"]), float(previous["time"]), delta=1e-12)
