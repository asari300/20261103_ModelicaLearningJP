import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SSPOfflineTest(unittest.TestCase):
    def test_rejects_missing_resource_offline(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / 'broken.ssp'
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('SystemStructure.ssd', '<broken/>')
            p = subprocess.run([sys.executable, 'src/Python/ssp/build_ssp.py', '--validate', str(archive)], cwd=ROOT, capture_output=True)
            self.assertNotEqual(p.returncode, 0)
