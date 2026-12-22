"""ブラウザで動かす入口（book/start/browser.md、S126）の Markdown の検査。標準ライブラリだけ、通信しない。

Astro の島（site/）の検査は tests/test_site_build.py（群 site）。ここでは、Markdown 単体で成り立つことを見る:
外部 URL は版を固定し、本文のモデルは package.mo と同じで、本編の根拠との区分を書き、目次から行ける。
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'book/start/browser.md'
PINNED = 'https://playground.openmodelica.org/v1.28.0-dev.beta.1/'


def package_model(name):
    text = (ROOT / 'src/Modelica/ModelicaLearningJP/package.mo').read_text(encoding='utf-8')
    block = re.search(rf'(?ms)^  model {name}\b.*?^  end {name};$', text).group(0)
    return re.sub(r'(?m)^  ', '', block) + '\n'


class BrowserEntry(unittest.TestCase):
    text = PAGE.read_text(encoding='utf-8')

    def test_marker_names_a_model_in_package_mo_and_the_page_shows_the_same_source(self):
        markers = re.findall(r'(?m)^<!--\s*modelica-try-it:\s*(\w+)\s*-->$', self.text)
        self.assertEqual(markers, ['RC'])
        blocks = re.findall(r'(?ms)^```modelica\n(.*?)^```', self.text)
        self.assertEqual(blocks, [package_model('RC')], '本文のモデルが package.mo と違う')

    def test_every_playground_url_is_pinned_to_the_version(self):
        urls = re.findall(r'https://playground\.openmodelica\.org/[^\s)\]>`]*', self.text)
        self.assertGreaterEqual(len(urls), 3)
        sources = self.text.split('\n## 制約と出典')[1]
        for u in urls:
            # ルートは版の一覧（出典 [354]）、README は出典 [929]、latest の Simulator は出典 [930]（S172。確認の根拠で、リンク先にはしない）
            self.assertTrue(u.startswith(PINNED) or u in ('https://playground.openmodelica.org/', 'https://playground.openmodelica.org/README.html')
                            or (u == 'https://playground.openmodelica.org/latest/simulator/index.html' and u in sources), u)
        self.assertNotRegex(self.text.replace('https://playground.openmodelica.org/latest/simulator/index.html', ''), r'playground\.openmodelica\.org/(?:1\.28|latest)/')

    def test_markdown_links_to_the_playground_are_only_the_root_or_the_pinned_version(self):
        # README・latest は確認の根拠で、押せるリンクにしない（サイトは固定した版にだけ送る。S177、ADR-0009）
        for u in re.findall(r'\]\((https://playground\.openmodelica\.org/[^)\s]*)\)', self.text):
            self.assertTrue(u.startswith(PINNED) or u == 'https://playground.openmodelica.org/', u)

    def test_it_separates_this_run_from_the_evidence_of_the_book(self):
        for needle in ('別の実装', 'OpenModelica 1.27.2', '1.28', 'ブラウザ版で実行した', '押すまで', '【未確認】', '02 実行環境'):
            self.assertIn(needle, self.text, needle)
        self.assertRegex(self.text, r'0\.993262093')

    def test_the_toc_links_the_page_and_the_chapters_it_links_exist(self):
        self.assertIn('(start/browser.md)', (ROOT / 'book/index.md').read_text(encoding='utf-8'))
        for rel in re.findall(r'\]\((\.\./[^)#]+)', self.text):
            self.assertTrue((PAGE.parent / rel).resolve().exists(), rel)


if __name__ == '__main__':
    unittest.main()
