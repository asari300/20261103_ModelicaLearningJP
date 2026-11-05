import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'build_catalog.py'
DATA = ROOT / 'catalog' / 'libraries.json'


class CatalogTests(unittest.TestCase):
    def test_search_finds_library_without_writing(self):
        run = subprocess.run([sys.executable, str(SCRIPT), 'search', 'VCLibPy'], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('VCLibPy', run.stdout)

    def test_required_fields_and_unique_ids(self):
        records = json.loads(DATA.read_text(encoding='utf-8'))
        fields = 'id name category implementation_language purpose official_url repository_url documentation_url license version_checked checked_at maintenance_status msl_version supported_tools dependencies fmi_support_evidence strengths limitations first_example sources verification_status'.split()
        self.assertTrue(records)
        self.assertEqual(len(records), len({r['id'] for r in records}))
        for record in records:
            self.assertEqual(set(fields) - record.keys(), set())
            self.assertTrue(record['sources'])

    def test_research_map_includes_specific_cross_domain_candidates(self):
        records = json.loads(DATA.read_text(encoding='utf-8'))
        ids = {r['id'] for r in records}
        self.assertTrue({'powersystems', 'virtualfcs', 'aircraftdynamics', 'vdcworkbench', 'modelicagym'} <= ids)

    def test_build_and_missing_search(self):
        run = subprocess.run([sys.executable, str(SCRIPT), 'build', '--check'], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        run = subprocess.run([sys.executable, str(SCRIPT), 'search', 'not-a-real-library-xyz'], cwd=ROOT, text=True, capture_output=True)
        self.assertNotEqual(run.returncode, 0)


if __name__ == '__main__':
    unittest.main()
