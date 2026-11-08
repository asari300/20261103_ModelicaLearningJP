import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class SlidesTest(unittest.TestCase):
    def test_links_to_chapter_heading_become_slide_hash_and_images_rebase(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / 'book/chapters'; source.mkdir(parents=True)
            (source / '01-example.md').write_text('# First\n\n## First section\n\n[link](02-other.md#second-section) ![pic](../pic.png)\n', encoding='utf-8')
            (source / '02-other.md').write_text('# Other\n\n## Second section\n\nText\n', encoding='utf-8')
            out = base / 'slides'
            run = subprocess.run([sys.executable, str(ROOT / 'scripts/build_slides.py'), '--source', str(source), '--output', str(out)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            result = (out / 'chapters/01-example.html').read_text(encoding='utf-8')
            self.assertIn('href="02-other.html#slide-1"', result)
            self.assertIn('src="../../book/pic.png"', result)

    def test_build_discovers_chapters_and_preserves_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / 'chapters'; source.mkdir()
            (source / '01-example.md').write_text('# 題名\n\n導入文\n\n## 基礎\n\n本文\n\n```python\nprint(1)\n```\n', encoding='utf-8')
            (source / '02-added.md').write_text('# 追加\n\n## 新章\n\n内容\n', encoding='utf-8')
            (source / 'appendix.md').write_text('# 付録\n\n## 参考\n\n内容\n', encoding='utf-8')
            out = base / 'out'
            run = subprocess.run([sys.executable, str(ROOT / 'scripts/build_slides.py'), '--source', str(source), '--output', str(out)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            result = (out / 'chapters/01-example.html').read_text(encoding='utf-8')
            self.assertIn('print(1)', result)
            self.assertIn('導入文', result)
            self.assertIn('02-added.html', result)
            self.assertIn('id="slide-1"', result)
            self.assertTrue((out / 'chapters/02-added.html').exists())
            self.assertTrue((out / 'chapters/appendix.html').exists())

if __name__ == '__main__':
    unittest.main()
