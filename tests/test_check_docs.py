import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('check_docs', ROOT / '.claude/skills/session-docs/check_docs.py')
check_docs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_docs)

DECK = '''<!doctype html><html><head>
<link rel="stylesheet" href="../../assets/slides.css"><script src="../../assets/slides.js"></script>
</head><body>%s</body></html>'''


def tree(root, slides='<section class="slide" id="S01"></section>', md=''):
    session = root / 'doc/sessions/S001-x'
    session.mkdir(parents=True)
    (session / 'slides.html').write_text(DECK % slides)
    (root / 'doc/assets').mkdir()
    for name in ('slides.css', 'slides.js'):
        (root / 'doc/assets' / name).write_text('')
    (root / 'README.md').write_text('# 見出し\n' + md)


def run(root):
    out = io.StringIO()
    with redirect_stdout(out):
        code = check_docs.main([str(root)])
    return code, out.getvalue()


class CheckDocsTest(unittest.TestCase):
    def check(self, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            tree(Path(tmp), **kw)
            return run(Path(tmp))

    def test_clean_tree_passes(self):
        code, out = self.check(md='[ok](#見出し) [rel](doc/sessions/S001-x/slides.html)\n')
        self.assertEqual(code, 0, out)

    def test_broken_link_and_missing_heading_fail(self):
        code, out = self.check(md='[a](nope.md) [b](README.md#ない)\n')
        self.assertEqual(code, 1)
        self.assertIn('nope.md（ファイルが無い）', out)
        self.assertIn('README.md#ない（見出しが無い）', out)

    def test_link_target_with_space_is_reported_not_skipped(self):
        code, out = self.check(md='[x](a (1).md)\n')
        self.assertEqual(code, 1, out)
        self.assertIn('空白', out)

    def test_html_href_with_space_is_a_link_when_the_file_exists(self):
        # HTML の href は空白入りでもブラウザで開ける（Markdown だけがリンクにならない）。S040 の指摘 6
        with tempfile.TemporaryDirectory() as tmp:
            tree(Path(tmp), slides='<section class="slide" id="S01"><a href="../a b.md">x</a></section>')
            (Path(tmp) / 'doc/sessions/a b.md').write_text('')
            code, out = run(Path(tmp))
        self.assertEqual(code, 0, out)

    def test_deck_rules_fail(self):
        code, out = self.check(slides='<style></style><section class="slide" id="S02"></section>')
        self.assertEqual(code, 1)
        self.assertIn('<style>', out)
        self.assertIn('連番でない', out)

    def explainer(self, body):
        with tempfile.TemporaryDirectory() as tmp:
            tree(Path(tmp))
            d = Path(tmp) / 'book/figures/explainers'
            d.mkdir(parents=True)
            (d / 'ch01-x.html').write_text('<!doctype html><html><head>%s</head><body></body></html>' % body)
            return run(Path(tmp))

    def test_explainer_without_external_urls_passes(self):
        code, out = self.explainer('<style>a{}</style><svg xmlns="http://www.w3.org/2000/svg"></svg>')
        self.assertEqual(code, 0, out)

    def test_explainer_external_urls_fail(self):
        for bad in ('<link rel="stylesheet" href="https://example.com/a.css">',
                    '<script src="http://example.com/a.js"></script>',
                    '<style>@import url("https://example.com/a.css");</style>',
                    '<style>@import "https://example.com/a.css";</style>',
                    '<p>fonts.googleapis.com</p>',
                    '<a href="vscode://file/x">x</a>',
                    '<p>/home/someone/repo</p>'):
            with self.subTest(bad=bad):
                code, out = self.explainer(bad)
                self.assertEqual(code, 1, out)
                self.assertIn('[explainers] book/figures/explainers/ch01-x.html: NG', out)

    def test_explainer_svg_with_an_external_font_fails(self):
        # Excalidraw の SVG は外部のフォントを埋め込みやすい（S054）。HTML と同じ検査にかける
        with tempfile.TemporaryDirectory() as tmp:
            tree(Path(tmp))
            d = Path(tmp) / 'book/figures/explainers'
            d.mkdir(parents=True)
            (d / 'ch01-x-diagram.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"><style>@import url("https://fonts.googleapis.com/a.css");</style></svg>')
            code, out = run(Path(tmp))
        self.assertEqual(code, 1, out)
        self.assertIn('[explainers] book/figures/explainers/ch01-x-diagram.svg: NG', out)


if __name__ == '__main__':
    unittest.main()
