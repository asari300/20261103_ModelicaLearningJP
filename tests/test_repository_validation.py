import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class RepositoryValidationTest(unittest.TestCase):
    def test_existing_directory_links_do_not_require_index_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'book/chapters').mkdir(parents=True)
            (root / 'slides/chapters').mkdir(parents=True)
            (root / 'catalog').mkdir()
            (root / 'catalog/libraries.json').write_text('[]')
            (root / 'directory').mkdir()
            (root / 'indexed').mkdir()
            (root / 'indexed/index.html').write_text('<h1 id="present">Title</h1>')
            (root / 'links.md').write_text('[dir](directory/) [no slash](directory) [missing](absent/) [ok](indexed/#present) [bad](indexed/#absent)')
            proc = subprocess.run([sys.executable, str(ROOT / 'scripts/validate_repository.py'), '--root', str(root)], capture_output=True, text=True)
            self.assertNotIn('missing directory', proc.stdout)
            self.assertIn('missing absent/', proc.stdout)
            self.assertNotIn('missing fragment indexed/#present', proc.stdout)
            self.assertIn('missing fragment indexed/#absent', proc.stdout)

    def test_broken_local_links_and_catalog_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'book/chapters').mkdir(parents=True)
            (root / 'slides/chapters').mkdir(parents=True)
            (root / 'catalog').mkdir()
            evidence = root / 'doc/research/research-evidence'; evidence.mkdir(parents=True)
            (evidence / 'external.html').write_text('<a href="/original-site">source</a>')
            (root / 'book/chapters/01-test.md').write_text('# Example\n\n[bad](missing.md#x)\n[fragment](#missing-anchor)\n', encoding='utf-8')
            (root / 'slides/chapters/01-test.html').write_text('<section class="slide"><a href="missing.html">bad</a></section>', encoding='utf-8')
            (root / 'catalog/libraries.json').write_text(json.dumps([{'id':'x'}]))
            proc = subprocess.run([sys.executable, str(ROOT / 'scripts/validate_repository.py'), '--root', str(root)], capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('missing.md', proc.stdout)
            self.assertIn('missing.html', proc.stdout)
            self.assertIn('#missing-anchor', proc.stdout)
            self.assertNotIn('original-site', proc.stdout)
            self.assertIn('category', proc.stdout)
            self.assertIn('36', proc.stdout)

    def test_deck_without_chapter_and_chapter_without_deck_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'book/chapters').mkdir(parents=True)
            (root / 'slides/chapters').mkdir(parents=True)
            (root / 'catalog').mkdir()
            (root / 'catalog/libraries.json').write_text('[]')
            (root / 'book/chapters/01-a.md').write_text('# A\n', encoding='utf-8')
            (root / 'book/chapters/03-new.md').write_text('# New\n', encoding='utf-8')
            (root / 'slides/chapters/01-a.html').write_text('<section class="slide"></section>', encoding='utf-8')
            (root / 'slides/chapters/02-old.html').write_text('<section class="slide"></section>', encoding='utf-8')
            proc = subprocess.run([sys.executable, str(ROOT / 'scripts/validate_repository.py'), '--root', str(root)], capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('02-old', proc.stdout)
            self.assertIn('03-new', proc.stdout)

    def test_links_inside_log_sessions_are_not_checked_but_other_places_are(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'book/chapters').mkdir(parents=True)
            (root / 'slides/chapters').mkdir(parents=True)
            (root / 'catalog').mkdir()
            (root / 'catalog/libraries.json').write_text('[]')
            (root / 'log/sessions').mkdir(parents=True)
            (root / 'log/sessions/rec.md').write_text('[gone](in-transcript-only.md)\n', encoding='utf-8')
            (root / 'log/other.md').write_text('[gone](elsewhere-only.md)\n', encoding='utf-8')
            proc = subprocess.run([sys.executable, str(ROOT / 'scripts/validate_repository.py'), '--root', str(root)], capture_output=True, text=True)
            self.assertNotIn('in-transcript-only.md', proc.stdout)
            self.assertIn('elsewhere-only.md', proc.stdout)

    def test_log_local_links_are_not_checked_but_other_places_are(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'book/chapters').mkdir(parents=True)
            (root / 'slides/chapters').mkdir(parents=True)
            (root / 'catalog').mkdir()
            (root / 'catalog/libraries.json').write_text('[]')
            (root / 'log/local').mkdir(parents=True)
            (root / 'log/local/rec.md').write_text('[gone](local-only.md)\n', encoding='utf-8')
            (root / 'log/other.md').write_text('[gone](elsewhere-only.md)\n', encoding='utf-8')
            proc = subprocess.run([sys.executable, str(ROOT / 'scripts/validate_repository.py'), '--root', str(root)], capture_output=True, text=True)
            self.assertNotIn('local-only.md', proc.stdout)
            self.assertIn('elsewhere-only.md', proc.stdout)

    def test_session_directories_need_slides_explanation_and_index_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'book/chapters').mkdir(parents=True)
            (root / 'slides/chapters').mkdir(parents=True)
            (root / 'catalog').mkdir()
            (root / 'catalog/libraries.json').write_text('[]')
            (root / 'doc/sessions/S001-good').mkdir(parents=True)
            (root / 'doc/sessions/S001-good/slides.html').write_text('<section class="slide"></section>', encoding='utf-8')
            (root / 'doc/sessions/S001-good/解説書.md').write_text('# S001\n', encoding='utf-8')
            (root / 'doc/sessions/S002-gap').mkdir(parents=True)
            (root / 'doc/sessions/README.md').write_text('| S001 | x |\n\nS002 は次回\n', encoding='utf-8')
            proc = subprocess.run([sys.executable, str(ROOT / 'scripts/validate_repository.py'), '--root', str(root)], capture_output=True, text=True)
            self.assertNotIn('S001-good', proc.stdout)
            self.assertIn('S002-gap: missing slides.html', proc.stdout)
            self.assertIn('S002-gap: missing 解説書.md', proc.stdout)
            self.assertIn('S002-gap: no row in doc/sessions/README.md', proc.stdout)

if __name__ == '__main__':
    unittest.main()
