"""src/marimo/ch*.py の静的な検査と、_common.py の部品の試験（S053）。marimo を import しない。

- 各ノートブックが Python として構文解析できる、`marimo.App(` と `app.run()` を持つ
- 参照する本文・図・.mo・図のモジュールのパスが実在する
- 外部 URL を読み込まない（<script>・<link>・src=・@import）、/home/ を含まない
- omc のセルは run_button で囲まれ、omc が無いときの「未実行」の分岐がある（`# no-mo: 理由` の行がある章は、ボタンも omc も置かず「実行できるモデルは無い」と書く。S055）
- 組み直した章（chapter-type: v2）ごとに、章の番号で始まるノートブックと図解 HTML がある
- 図解の .html（レンダラ生成）にはソース .src.html が、.excalidraw には JSON として読める元と、外部を読まない SVG があり、図解とノートブックがその SVG を参照する（S054）
- _common.patched / rebuild は、図のモジュールを元に戻し、リポジトリに何も書かない
実際の marimo の実行は CI の marimo ジョブ（scripts/marimo_check.sh）。
"""
import ast
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = sorted((ROOT / 'src/marimo').glob('ch*.py'))
MARKER = '[//]: # (chapter-type: v2)'
PATH_REF = re.compile(r'(?:\.\./\.\./)?((?:book|data|src|doc)/[A-Za-z0-9_./-]+\.(?:md|svg|csv|mo|html|py|json))')
EXTERNAL = re.compile(r'(?:<(?:script|link|iframe|img)\b[^>]*\b(?:src|href)\s*=\s*["\']?(?:https?:)?//|@import|fonts\.(?:googleapis|gstatic)\.com)', re.I)


def read(path):
    return path.read_text(encoding='utf-8')


class NotebookFiles(unittest.TestCase):
    def test_there_are_notebooks(self):
        self.assertGreaterEqual(len(NOTEBOOKS), 2)

    def test_each_notebook_is_a_marimo_script(self):
        for path in NOTEBOOKS:
            with self.subTest(path.name):
                text = read(path)
                ast.parse(text)
                self.assertRegex(text, r'(?m)^app = marimo\.App\(', msg='app = marimo.App( が無い')
                self.assertRegex(text, r'if __name__ == "__main__":\n    app\.run\(\)\n$')

    def test_referenced_paths_exist(self):
        for path in NOTEBOOKS:
            refs = set(PATH_REF.findall(read(path)))
            self.assertTrue(refs, path.name)
            for ref in sorted(refs):
                with self.subTest(f'{path.name}: {ref}'):
                    self.assertTrue((ROOT / ref).is_file(), ref)

    def test_each_notebook_links_its_chapter_exercise_and_explainer(self):
        for path in NOTEBOOKS:
            refs = set(PATH_REF.findall(read(path)))
            with self.subTest(path.name):
                self.assertTrue(any(r.startswith('book/chapters/') for r in refs), '本文へのリンクが無い')
                self.assertTrue(any(r.startswith('book/exercises/') for r in refs), '演習へのリンクが無い')
                self.assertTrue(any(r.startswith('book/figures/explainers/') for r in refs), '図解 HTML への参照が無い')
                self.assertTrue(any(r.startswith('src/Python/figures/fig_') for r in refs), '図のモジュールへの参照が無い')

    def test_no_external_resources_and_no_absolute_home_path(self):
        for path in NOTEBOOKS + [ROOT / 'src/marimo/_common.py']:
            text = read(path)
            with self.subTest(path.name):
                self.assertIsNone(EXTERNAL.search(text))
                self.assertNotIn('/home/', text)

    def test_omc_runs_only_behind_a_button_and_can_say_not_run(self):
        for path in NOTEBOOKS:
            text = read(path)
            with self.subTest(path.name):
                if re.search(r'(?m)^# no-mo: ', text):
                    # 実行できるモデルが無い章（S055、14 章の ClaRa）。ボタンも omc も置かず、その理由を書く
                    self.assertNotIn('run_modelica(', text)
                    self.assertNotIn('run_button(', text)
                    self.assertIn('実行できるモデルは無い', text)
                    continue
                self.assertIn('mo.ui.run_button(', text)
                self.assertIn('mo.stop(not (run_omc.value or common.STRICT))', text)
                self.assertIn('common.omc_path() is None', text)
                self.assertIn('未実行', text)
                self.assertIn('common.run_modelica(', text)
                self.assertEqual(text.count('common.run_modelica('), 1)

    def test_each_rebuilt_chapter_has_a_notebook_and_an_explainer(self):
        chapters = [p for p in sorted((ROOT / 'book/chapters').glob('[0-9][0-9]-*.md')) if MARKER in read(p)]
        self.assertTrue(chapters)
        for chapter in chapters:
            number = chapter.name[:2]
            with self.subTest(chapter.name):
                self.assertTrue(list((ROOT / 'src/marimo').glob(f'ch{number}_*.py')), f'src/marimo/ch{number}_*.py が無い')
                self.assertTrue(list((ROOT / 'book/figures/explainers').glob(f'ch{number}-*.html')), f'ch{number}-*.html が無い')
                self.assertIn(f'src/marimo/ch{number}_', read(chapter), '章から notebook へのリンクが無い')
                self.assertIn(f'explainers/ch{number}-', read(chapter), '章から図解へのリンクが無い')

    def test_notebook_and_chapter_numbers_match(self):
        for path in NOTEBOOKS:
            number = re.match(r'ch(\d\d)_', path.name).group(1)
            with self.subTest(path.name):
                self.assertTrue(list((ROOT / 'book/chapters').glob(f'{number}-*.md')))
                self.assertIn(f'book/chapters/{number}-', read(path))


class ExplainerSources(unittest.TestCase):
    """レンダラの出力（.html）にはソース（.src.html）が、Excalidraw の .excalidraw には SVG がある。Node も Chromium も要らない。"""
    folder = ROOT / 'book/figures/explainers'

    def test_each_page_has_a_source_and_each_source_a_page(self):
        pages = {p.name[:-5] for p in self.folder.glob('*.html') if not p.name.endswith('.src.html')}
        sources = {p.name[:-9] for p in self.folder.glob('*.src.html')}
        self.assertTrue(pages)
        self.assertEqual(pages, sources)

    def test_each_excalidraw_is_json_and_has_an_svg_used_by_the_page_and_a_notebook(self):
        scenes = sorted(self.folder.glob('*.excalidraw'))
        self.assertTrue(scenes)
        notebooks = ''.join(read(p) for p in NOTEBOOKS)
        for scene in scenes:
            with self.subTest(scene.name):
                data = json.loads(read(scene))
                self.assertEqual(data['type'], 'excalidraw')
                self.assertTrue(data['elements'])
                svg_name = f'{scene.stem}-diagram.svg'
                svg = read(self.folder / svg_name)
                self.assertIn('<svg', svg)
                self.assertNotIn('@font-face', svg)
                self.assertNotRegex(svg.replace('http://www.w3.org/2000/svg', ''), r'https?://')
                self.assertIn(svg_name, read(self.folder / f'{scene.stem}.src.html'))
                self.assertIn(svg_name, notebooks)


class CommonHelpers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / 'src/marimo'))
        import _common
        import fig_pipe_flow
        cls.common, cls.fig = _common, fig_pipe_flow

    def test_explainer_html_inlines_the_relative_svg(self):
        html = self.common.explainer_html('ch09-pipe-flow')
        self.assertIn('src="data:image/svg+xml;base64,', html)
        self.assertNotIn('-diagram.svg"', html)

    def test_patched_restores_even_when_the_body_raises(self):
        before = self.fig.D
        with self.assertRaises(RuntimeError):
            with self.common.patched(self.fig, D=0.01):
                self.assertEqual(self.fig.D, 0.01)
                raise RuntimeError
        self.assertEqual(self.fig.D, before)

    def test_rebuild_matches_the_module_and_writes_nothing_to_the_repository(self):
        def status():
            return subprocess.run(['git', 'status', '--porcelain', '--', 'data'], cwd=ROOT, capture_output=True, text=True).stdout
        before = status()
        values, files = self.common.rebuild(self.fig)
        self.assertEqual(status(), before)
        self.assertEqual(files['pressure_flow.svg'], read(ROOT / 'data/pipe-flow/pressure_flow.svg'))
        self.assertEqual(files['pressure_flow.csv'], read(ROOT / 'data/pipe-flow/pressure_flow.csv'))
        wide, _ = self.common.rebuild(self.fig, D=0.08, AREA=3.141592653589793 * 0.08 ** 2 / 4)
        self.assertGreater(float(wide['mdot_kg_s']), float(values['mdot_kg_s']))
        self.assertEqual(self.fig.D, 0.05)

    def test_run_modelica_without_omc_says_so(self):
        with mock.patch.object(self.common.shutil, 'which', return_value=None):
            self.assertIsNone(self.common.omc_path())
            with self.assertRaises(FileNotFoundError):
                self.common.run_modelica('FluidCircuit', 10)


if __name__ == '__main__':
    unittest.main()
