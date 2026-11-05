"""Real Chromium UI regression tests; run with .venv-browser/bin/python."""
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class BrowserUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def test_copy_success_and_unavailable_fallback(self):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        page.set_content('''<span id="position"></span><div id="notice"></div><aside id="toc" hidden></aside><button id="toc-button"></button><button id="previous"></button><button id="next"></button><section class="slide"><pre><code>print(42)</code></pre></section>''')
        page.evaluate("Object.defineProperty(navigator, 'clipboard', {configurable:true, value:{writeText: async text => {window.copied = text}}})")
        page.add_script_tag(path=str(ROOT / 'slides/assets/slides.js'))
        page.locator('.copy-code').click()
        self.assertEqual(page.evaluate('window.copied'), 'print(42)')
        self.assertIn('コピーしました', page.locator('#notice').inner_text())
        page.evaluate("Object.defineProperty(navigator, 'clipboard', {configurable:true, value:undefined})")
        page.locator('.copy-code').click()
        self.assertIn('コピー不可', page.locator('#notice').inner_text())
        self.assertEqual(page.evaluate('getSelection().toString()'), 'print(42)')

    def test_all_chapter_mermaid_syntax(self):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        files = sorted((ROOT / 'slides/chapters').glob('*.html'))
        self.assertGreaterEqual(len(files), 36)
        for path in files:
            with self.subTest(chapter=path.name):
                page.goto(path.as_uri())
                page.wait_for_function('window.mermaid !== undefined')
                diagrams = page.locator('.mermaid')
                self.assertGreater(diagrams.count(), 0)
                page.wait_for_function("[...document.querySelectorAll('.mermaid')].every(e => e.querySelector('svg'))", timeout=15000)
                self.assertNotIn('図の描画に失敗', page.locator('#notice').inner_text())

    def test_navigation_copy_print_and_diagrams(self):
        page = self.browser.new_page(viewport={'width': 1280, 'height': 800})
        self.addCleanup(page.close)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto((ROOT / 'slides/chapters/01-learning-path.html').as_uri())
        page.wait_for_function('window.mermaid !== undefined')
        page.locator('#toc-button').click()
        self.assertEqual(page.locator('#toc [aria-current="location"]').count(), 1)
        page.keyboard.press('Escape')
        self.assertFalse(page.locator('#toc').is_visible())
        self.assertEqual(page.evaluate('document.activeElement.id'), 'toc-button')
        page.locator('#toc-button').click()
        page.locator('#toc a[href="#slide-2"]').click()
        self.assertFalse(page.locator('#toc').is_visible())
        self.assertEqual(page.evaluate('document.activeElement.id'), 'toc-button')
        self.assertEqual(page.evaluate('location.hash'), '#slide-2')
        page.wait_for_function("document.querySelector('#toc [aria-current=page]')?.getAttribute('href') === '#slide-2'")
        self.assertEqual(page.locator('#toc [aria-current="page"]').get_attribute('href'), '#slide-2')
        page.go_back()
        page.locator('body').click(position={'x': 1, 'y': 1})
        page.keyboard.press('ArrowRight')
        self.assertEqual(page.evaluate('location.hash'), '#slide-2')
        page.go_back()
        self.assertEqual(page.locator('#position').inner_text().split(' / ')[0], '1')
        page.go_forward()
        self.assertEqual(page.evaluate('location.hash'), '#slide-2')
        page.emulate_media(media='print')
        self.assertGreaterEqual(float(page.locator('body').evaluate('(el) => parseFloat(getComputedStyle(el).fontSize)')), 16)
        self.assertEqual(page.locator('.slide:visible').count(), page.locator('.slide').count())
        for definition in ['flowchart LR\n A-->B', 'sequenceDiagram\n A->>B: Hi', 'stateDiagram-v2\n [*] --> A', 'classDiagram\n class A']:
            self.assertTrue(page.evaluate('(s) => mermaid.parse(s).then(() => true)', definition))
        self.assertEqual(errors, [])
        artifacts = ROOT / 'reports/browser-artifacts'
        artifacts.mkdir(parents=True, exist_ok=True)
        page.emulate_media(media='screen')
        page.screenshot(path=str(artifacts / 'desktop.png'), full_page=True)
        page.set_viewport_size({'width': 390, 'height': 844})
        page.locator('#toc-button').click()
        page.screenshot(path=str(artifacts / 'mobile-toc.png'))

    def test_mobile_toc_can_close_and_tracks_current_page(self):
        page = self.browser.new_page(viewport={'width': 390, 'height': 844})
        self.addCleanup(page.close)
        page.goto((ROOT / 'slides/chapters/01-learning-path.html').as_uri())
        page.locator('#toc-button').click()
        page.locator('#toc-button').click(timeout=2000)
        page.locator('#toc-button').click()
        self.assertEqual(page.locator('#toc [aria-current="page"]').count(), 1)
        page.locator('#toc-button').click()
        self.assertFalse(page.locator('#toc').is_visible())
        self.assertEqual(page.evaluate('document.activeElement.id'), 'toc-button')

if __name__ == '__main__':
    unittest.main()
