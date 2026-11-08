import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]

class FeedthroughControlTest(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('REFERENCE_FMU'), 'set REFERENCE_FMU to official Feedthrough FMU')
    def test_fmu_signal_drives_controller_and_mock_plant(self):
        p=subprocess.run([sys.executable, str(ROOT / 'src/Python/controls/fmu_bridge.py'), os.environ['REFERENCE_FMU']], capture_output=True, text=True, check=True)
        self.assertIn('FMU=18.0 C output=1.0 mock_plant=19.0 C',p.stdout)

if __name__=='__main__': unittest.main()
