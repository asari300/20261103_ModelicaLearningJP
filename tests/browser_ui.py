"""Real Chromium UI regression tests; run with .venv-browser/bin/python."""
import html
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

    def test_arrow_keys_work_after_clicking_next_or_using_the_toc(self):
        page = self.browser.new_page(viewport={'width': 1280, 'height': 800})
        self.addCleanup(page.close)
        page.goto((ROOT / 'slides/chapters/01-learning-path.html').as_uri())
        page.wait_for_function('window.mermaid !== undefined')
        at = lambda n: page.wait_for_function(f"location.hash === '#slide-{n}' && document.querySelector('#position').textContent.startsWith('{n} /')")
        page.locator('#next').click()
        at(2)
        page.keyboard.press('ArrowRight')
        at(3)
        # Choosing a TOC entry returns focus to the TOC button; arrows must still work there.
        page.locator('#toc-button').click()
        page.locator('#toc a[href="#slide-5"]').click()
        at(5)
        self.assertEqual(page.evaluate('document.activeElement.id'), 'toc-button')
        page.keyboard.press('ArrowLeft')
        at(4)

    def test_next_diagram_has_real_dimensions(self):
        page = self.browser.new_page(viewport={'width': 1280, 'height': 800})
        self.addCleanup(page.close)
        page.goto((ROOT / 'slides/chapters/01-learning-path.html').as_uri())
        page.wait_for_timeout(1000)
        page.locator('#next').click()
        svg = page.locator('.slide:visible .mermaid svg').first
        svg.wait_for()
        size = svg.evaluate("el => ({view: el.viewBox.baseVal.width, width: el.getBoundingClientRect().width, height: el.getBoundingClientRect().height, labels: [...el.querySelectorAll('.nodeLabel, text')].map(n => n.getBoundingClientRect()).filter(r => r.width > 5 && r.height > 5).length})")
        self.assertGreater(size['view'], 100, size)
        self.assertGreater(size['width'], 100, size)
        self.assertGreater(size['height'], 30, size)
        self.assertGreater(size['labels'], 0, size)
        artifacts = ROOT / 'doc/reports/browser-artifacts'
        artifacts.mkdir(parents=True, exist_ok=True)
        svg.scroll_into_view_if_needed()
        page.screenshot(path=str(artifacts / 'diagram-desktop.png'))
        page.set_viewport_size({'width': 390, 'height': 844})
        self.assert_diagram_dimensions(page.locator('.slide:visible .mermaid'))
        label_height = svg.evaluate("el => Math.min(...[...el.querySelectorAll('.nodeLabel')].map(n => n.getBoundingClientRect().height))")
        self.assertGreaterEqual(label_height, 14, f'mobile label height: {label_height}px')
        diagram = page.locator('.slide:visible .mermaid')
        self.assertEqual(diagram.get_attribute('tabindex'), '0')
        self.assertIn('スクロール', diagram.evaluate("el => getComputedStyle(el, '::before').content"))
        self.assertTrue(diagram.evaluate('el => { el.scrollLeft = el.scrollWidth; return el.scrollLeft > 0; }'))
        diagram.evaluate('el => el.scrollLeft = 0')
        diagram.focus()
        page.keyboard.press('ArrowRight')
        page.wait_for_function("document.querySelector('.slide:not([hidden]) .mermaid').scrollLeft > 0")
        self.assertEqual(page.evaluate('location.hash'), '#slide-2')
        page.wait_for_timeout(400)
        diagram.evaluate('el => el.scrollLeft = 0')
        page.locator('#position').click()
        page.screenshot(path=str(artifacts / 'diagram-mobile.png'))
        diagram.evaluate('el => el.scrollLeft = el.scrollWidth')
        page.screenshot(path=str(artifacts / 'diagram-mobile-right.png'))

    def assert_diagram_dimensions(self, diagram):
        metrics = diagram.evaluate('''el => {
          const svg = el.querySelector('svg');
          if (!svg) return null;
          const r = svg.getBoundingClientRect(), v = svg.viewBox.baseVal;
          const labels = [...svg.querySelectorAll('.nodeLabel, .label, text, foreignObject')]
            .filter(e => e.textContent.trim()).map(e => e.getBoundingClientRect())
            .filter(r => r.width > 5 && r.height > 5);
          return {width:r.width,height:r.height,viewWidth:v.width,viewHeight:v.height,labels:labels.length};
        }''')
        self.assertIsNotNone(metrics)
        self.assertGreater(metrics['width'], 30, metrics)
        self.assertGreater(metrics['height'], 20, metrics)
        self.assertGreater(metrics['viewWidth'], 30, metrics)
        self.assertGreater(metrics['viewHeight'], 20, metrics)
        self.assertGreater(metrics['labels'], 0, metrics)

    def test_all_chapter_mermaid_syntax(self):
        page = self.browser.new_page(viewport={'width':1280, 'height':800})
        self.addCleanup(page.close)
        files = sorted((ROOT / 'slides/chapters').glob('*.html'))
        self.assertGreaterEqual(len(files), 36)
        total = 0
        for path in files:
            with self.subTest(chapter=path.name):
                page.goto(path.as_uri())
                page.wait_for_function("window.mermaid && !document.querySelector('.mermaid-rendering')", timeout=30000)
                diagrams = page.locator('.mermaid')
                self.assertGreater(diagrams.count(), 0)
                for index in range(diagrams.count()):
                    slide_id = diagrams.nth(index).evaluate("el => el.closest('.slide').id")
                    page.evaluate("id => location.hash = id", slide_id)
                    page.wait_for_function("id => !document.getElementById(id).hidden", arg=slide_id)
                    self.assert_diagram_dimensions(diagrams.nth(index))
                    total += 1
                page.emulate_media(media='print')
                for index in range(diagrams.count()):
                    self.assert_diagram_dimensions(diagrams.nth(index))
                page.emulate_media(media='screen')
                self.assertNotIn('図の描画に失敗', page.locator('#notice').inner_text())
        print(f'\nMeasured {total} diagrams in {len(files)} chapters on screen and print', flush=True)

    def test_deep_dive_mermaid_syntax(self):
        """掘り下げ資料（book/deep-dive/*/*.md）の mermaid が、スライドと同じ mermaid.min.js で構文を通り、描ける（S147）。"""
        import re
        sources = [(md.name, src) for md in sorted((ROOT / 'book/deep-dive').glob('*/*.md'))
                   for src in re.findall(r'^```mermaid\n(.*?)^```', md.read_text(encoding='utf-8'), re.M | re.S)]
        self.assertGreaterEqual(len(sources), 1)
        page = self.browser.new_page()
        self.addCleanup(page.close)
        page.set_content('<div id="out"></div>')
        page.add_script_tag(path=str(ROOT / 'slides/assets/mermaid.min.js'))
        page.evaluate("mermaid.initialize({startOnLoad: false, securityLevel: 'strict'})")
        for index, (name, src) in enumerate(sources):
            with self.subTest(page=name, diagram=index):
                result = page.evaluate("""async ([id, src]) => { try { await mermaid.parse(src); const r = await mermaid.render(id, src); return {ok: r.svg.includes('<svg')}; }
                    catch (e) { return {ok: false, error: String(e).slice(0, 300)}; } }""", [f'dd{index}', src])
                self.assertTrue(result['ok'], result)

    def test_four_mermaid_types_navigate_and_print(self):
        page = self.browser.new_page(viewport={'width':1280, 'height':800})
        self.addCleanup(page.close)
        page.goto((ROOT / 'slides/chapters/01-learning-path.html').as_uri())
        definitions = ['flowchart LR\n A[Start]-->B[Finish]', 'sequenceDiagram\n Alice->>Bob: Hello', 'stateDiagram-v2\n [*] --> Active', 'classDiagram\n class Vehicle']
        page.set_content('<span id="position"></span><div id="notice"></div><aside id="toc" hidden></aside><button id="toc-button"></button><button id="previous"></button><button id="next"></button>' + ''.join(f'<section class="slide" id="slide-{i}"><pre><code class="language-mermaid">{html.escape(d)}</code></pre></section>' for i,d in enumerate(definitions,1)))
        page.add_style_tag(path=str(ROOT / 'slides/assets/slides.css'))
        page.add_script_tag(path=str(ROOT / 'slides/assets/mermaid.min.js'))
        page.add_script_tag(path=str(ROOT / 'slides/assets/slides.js'))
        page.wait_for_function("!document.querySelector('.mermaid-rendering')", timeout=30000)
        for i in range(4):
            if i: page.locator('#next').click()
            slide = page.locator(f'#slide-{i + 1}')
            slide.wait_for(state='visible')
            self.assert_diagram_dimensions(slide.locator('.mermaid'))
        page.locator('#previous').click()
        slide = page.locator('#slide-3')
        slide.wait_for(state='visible')
        self.assert_diagram_dimensions(slide.locator('.mermaid'))
        page.evaluate("location.hash = 'slide-1'")
        slide = page.locator('#slide-1')
        slide.wait_for(state='visible')
        self.assert_diagram_dimensions(slide.locator('.mermaid'))
        page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        page.emulate_media(media='print')
        for diagram in page.locator('.mermaid').all(): self.assert_diagram_dimensions(diagram)
        artifacts = ROOT / 'doc/reports/browser-artifacts'
        artifacts.mkdir(parents=True, exist_ok=True)
        page.pdf(path=str(artifacts / 'four-diagrams-print.pdf'), print_background=True)
        page.screenshot(path=str(artifacts / 'four-diagrams-print.png'), full_page=True)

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
        artifacts = ROOT / 'doc/reports/browser-artifacts'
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
