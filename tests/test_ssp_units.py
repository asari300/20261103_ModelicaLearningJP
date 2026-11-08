import io
import xml.etree.ElementTree as ET
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class SSPUnitsTest(unittest.TestCase):
    @unittest.skipUnless((ROOT / 'data/cache/fmi-ssp/Feedthrough.fmu').is_file(), 'reference FMU unavailable')
    def test_explicit_dimensionless_unit_is_accepted_when_matching(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'dimensionless.ssp'
            cmd = [sys.executable, 'src/Python/ssp/build_ssp.py']
            subprocess.run(cmd + [str(path)], cwd=ROOT, check=True, capture_output=True)
            with zipfile.ZipFile(path) as z:
                contents = {n: z.read(n) for n in z.namelist()}
            with zipfile.ZipFile(io.BytesIO(contents['resources/Feedthrough.fmu'])) as z:
                fmu = {n: z.read(n) for n in z.namelist()}
            model = ET.fromstring(fmu['modelDescription.xml'])
            for v in model.find('ModelVariables'):
                if v.get('name') in ('Float64_continuous_output', 'Float64_continuous_input'):
                    v.find('Real').set('unit', '1')
            fmu['modelDescription.xml'] = ET.tostring(model)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w') as z:
                for n, data in fmu.items(): z.writestr(n, data)
            contents['resources/Feedthrough.fmu'] = buf.getvalue()
            contents['SystemStructure.ssd'] = contents['SystemStructure.ssd'].replace(b'<ssc:Real/>', b'<ssc:Real unit="1"/>')
            with zipfile.ZipFile(path, 'w') as z:
                for n, data in contents.items(): z.writestr(n, data)
            result = subprocess.run(cmd + ['--validate', str(path)], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless((ROOT / 'data/cache/fmi-ssp/Feedthrough.fmu').is_file(), 'reference FMU unavailable')
    def test_rejects_connection_between_different_units(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'test.ssp'
            cmd = [sys.executable, 'src/Python/ssp/build_ssp.py']
            subprocess.run(cmd + [str(path)], cwd=ROOT, check=True, capture_output=True)
            with zipfile.ZipFile(path) as z:
                contents = {n: z.read(n) for n in z.namelist()}
            with zipfile.ZipFile(io.BytesIO(contents['resources/Feedthrough.fmu'])) as z:
                fmu = {n: z.read(n) for n in z.namelist()}
            model = ET.fromstring(fmu['modelDescription.xml'])
            for v in model.find('ModelVariables'):
                if v.get('name') == 'Float64_continuous_output': v.find('Real').set('unit', 'K')
                if v.get('name') == 'Float64_continuous_input': v.find('Real').set('unit', 's')
            fmu['modelDescription.xml'] = ET.tostring(model)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w') as z:
                for n, data in fmu.items(): z.writestr(n, data)
            contents['resources/Feedthrough.fmu'] = buf.getvalue()
            contents['SystemStructure.ssd'] = contents['SystemStructure.ssd'].replace(b'<ssc:Real/>', b'<ssc:Real unit="K"/>', 1).replace(b'<ssc:Real/>', b'<ssc:Real unit="s"/>', 1)
            with zipfile.ZipFile(path, 'w') as z:
                for n, data in contents.items(): z.writestr(n, data)
            result = subprocess.run(cmd + ['--validate', str(path)], cwd=ROOT, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn('unit', result.stderr)

    @unittest.skipUnless((ROOT / 'data/cache/fmi-ssp/Feedthrough.fmu').is_file(), 'reference FMU unavailable')
    def test_rejects_unit_claim_on_unit_unspecified_fmu_connector(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'test.ssp'
            cmd = [sys.executable, 'src/Python/ssp/build_ssp.py']
            subprocess.run(cmd + [str(path)], cwd=ROOT, check=True, capture_output=True)
            with zipfile.ZipFile(path) as z:
                contents = {n: z.read(n) for n in z.namelist()}
            contents['SystemStructure.ssd'] = contents['SystemStructure.ssd'].replace(b'<ssc:Real/>', b'<ssc:Real unit="K"/>', 1)
            with zipfile.ZipFile(path, 'w') as z:
                for name, content in contents.items(): z.writestr(name, content)
            result = subprocess.run(cmd + ['--validate', str(path)], cwd=ROOT, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn('unit', result.stderr)
