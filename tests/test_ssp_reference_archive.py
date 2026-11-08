import subprocess
import sys
import unittest
import zipfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class SSPArchiveTest(unittest.TestCase):
    @unittest.skipUnless((ROOT / "data/cache/fmi-ssp/Feedthrough.fmu").is_file(), "fetch the optional reference FMU first")
    def test_rejects_wrong_connector_type(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / 'modified.ssp'
            subprocess.run([sys.executable, 'src/Python/ssp/build_ssp.py', str(archive)], cwd=ROOT, check=True)
            with zipfile.ZipFile(archive) as z:
                items = {n: z.read(n) for n in z.namelist()}
            items['SystemStructure.ssd'] = items['SystemStructure.ssd'].replace(b'<ssc:Real/>', b'<ssc:Integer/>', 1)
            with zipfile.ZipFile(archive, 'w') as z:
                for name, data in items.items():
                    z.writestr(name, data)
            result = subprocess.run([sys.executable, 'src/Python/ssp/build_ssp.py', '--validate', str(archive)], cwd=ROOT, capture_output=True)
            self.assertNotEqual(result.returncode, 0, result.stdout)

    @unittest.skipUnless((ROOT / "data/cache/fmi-ssp/Feedthrough.fmu").is_file(), "fetch the optional reference FMU first")
    def test_build_and_validate_reference_archive(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / 'test-two-feedthrough.ssp'
            subprocess.run([sys.executable, 'src/Python/ssp/build_ssp.py', str(archive)], cwd=ROOT, check=True)
            with zipfile.ZipFile(archive) as z:
                self.assertEqual(set(z.namelist()), {'SystemStructure.ssd', 'resources/Feedthrough.fmu', 'resources/parameters.ssv', 'resources/mapping.ssm'})
            subprocess.run([sys.executable, 'src/Python/ssp/build_ssp.py', '--validate', str(archive)], cwd=ROOT, check=True)

if __name__ == '__main__':
    unittest.main()
