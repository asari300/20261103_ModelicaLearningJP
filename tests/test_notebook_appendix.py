"""付録 A（Notebook）の静的な検査（S162）。標準ライブラリだけ。Julia・omc・nbclient・通信は使わない。

実際にカーネルを起動して全セルを実行する検査は scripts/notebook_check.py（手元だけ。CI では未実行。doc/adr/0010-notebook-appendix.md）。
ここで見るもの: ページの形と出典、.ipynb の形（出力が空・kernelspec・絶対パスなし）と metadata の照合値が記録と一致すること、
Julia の環境（Project・Manifest・mise の版）、Python の依存の固定、.onb の形とモデルの文が package.mo と同じこと。
"""
import importlib.util
import json
import re
import tomllib
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('notebook_check', ROOT / 'scripts/notebook_check.py')
nc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nc)

APPX = ROOT / 'book/appendix/notebooks'
PAGES = ('index.md', 'omnotebook.md', 'jupyter.md', 'marimo.md')
NOTEBOOKS = sorted(nc.JUPYTER_DIR.glob('*.ipynb'))
FENCE = re.compile(r'^```.*?^```\n?', re.M | re.S)
REF_LINE = re.compile(r'^- \[(\d+)\] \[[^\]]+\]\((https?://[^)\s]+)\)', re.M)


def prose_chars(text):
    """tests/test_deep_dive_shape.py（inventory.py）と同じ数え方。"""
    body = FENCE.sub('', text.split('\n## 出典')[0])
    lines = [l for l in body.splitlines() if l.strip() and not l.startswith(('#', '|'))]
    return sum(len(re.sub(r'\s', '', l)) for l in lines)


class Pages(unittest.TestCase):
    def test_four_pages_with_the_deep_dive_shape(self):
        self.assertEqual(sorted(p.name for p in APPX.glob('*.md')), sorted(PAGES))
        for name in PAGES:
            text = (APPX / name).read_text(encoding='utf-8')
            head = '\n'.join(text.splitlines()[1:12])
            for field in ('前提', '読む時間', 'ここで分かること'):
                self.assertRegex(head, rf'(?m)^- {field}:', f'{name}: {field}')
            heads = re.findall(r'^## (.+)$', text, re.M)
            for prefix in ('数値例', 'よくある誤り', 'もっと深く'):
                self.assertTrue(any(h.startswith(prefix) for h in heads), f'{name}: {prefix}')
            self.assertEqual(heads[-1], '出典', name)
            n = prose_chars(text)
            self.assertTrue(2000 <= n <= 4500, f'{name}: {n} 字（2000〜4500 の外。目安は 2500〜4000）')
            sources = text.split('\n## 出典\n')[1]
            self.assertRegex(sources, r'(?m)^- 確認日: \d{4}-\d{2}-\d{2}', name)
            self.assertIn('【未確認】', sources, name)
            self.assertNotIn('/home/', text, name)

    def test_cited_numbers_are_in_the_range_and_in_references_with_the_same_url(self):
        refs = dict(re.findall(r'(?m)^\[(\d+)\] (https?://\S+)', (ROOT / 'book/references.md').read_text(encoding='utf-8')))
        used = set()
        for name in PAGES:
            text = (APPX / name).read_text(encoding='utf-8')
            sources = text.split('\n## 出典\n')[1]
            for num, url in REF_LINE.findall(sources):
                self.assertTrue(870 <= int(num) <= 899, f'{name}: [{num}] は割り当ての外')
                self.assertEqual(refs[num], url, f'{name}: [{num}] の URL が references.md と違う')
                used.add(num)
            cited = {n for n, _ in REF_LINE.findall(sources)}
            for num in re.findall(r'\[(8[7-9]\d)\]', text.split('\n## 出典\n')[0]):
                self.assertIn(num, cited, f'{name}: 本文の [{num}] が出典の節に無い')
        self.assertEqual(used, {str(n) for n in range(870, 884)})

    def test_every_relative_link_exists(self):
        for name in PAGES:
            for target in re.findall(r'\]\(((?!https?:|#)[^)\s#]+)', (APPX / name).read_text(encoding='utf-8')):
                self.assertTrue((APPX / target).resolve().exists(), f'{name}: {target}')


class JupyterNotebooks(unittest.TestCase):
    def test_two_notebooks(self):
        self.assertEqual([p.name for p in NOTEBOOKS], ['heat_capacity.ipynb', 'rc_euler.ipynb'])

    def test_each_notebook_is_clean_and_its_expectations_match_the_records(self):
        for path in NOTEBOOKS:
            raw = path.read_text(encoding='utf-8')
            nb = json.loads(raw)
            self.assertEqual((nb['nbformat'], nb['nbformat_minor'] >= 5), (4, True), path.name)
            self.assertEqual(nb['metadata']['kernelspec']['name'], nc.KERNEL, path.name)
            self.assertEqual(nb['metadata']['language_info']['version'], tomllib.loads((ROOT / 'mise.toml').read_text(encoding='utf-8'))['tools']['julia'])
            self.assertNotIn('/home/', raw, path.name)
            ids = [c['id'] for c in nb['cells']]
            self.assertEqual(len(ids), len(set(ids)), path.name)
            for c in nb['cells']:
                if c['cell_type'] == 'code':
                    self.assertEqual((c['outputs'], c['execution_count']), ([], None), f'{path.name}: {c["id"]} の出力が残っている')
            meta = nb['metadata']['mljp']
            self.assertIn(f'  model {meta["model"]}', (ROOT / meta['model_file']).read_text(encoding='utf-8'))
            code = '\n'.join(''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code')
            names = [i['name'] for i in meta['expect']]
            self.assertEqual(len(names), len(set(names)), path.name)
            for item in meta['expect']:
                self.assertTrue(nc.source_matches(item), f'{path.name}: {item["name"]} が記録と違う')
                stem = item['name'].rsplit('_', 1)[0] + '_' if re.search(r'_[\d.]+$', item['name']) else item['name']
                self.assertIn(stem, code, f'{path.name}: {item["name"]} を出すセルが無い')
            for rel in re.findall(r'(?:readcsv|isfile)\(joinpath\(((?:"[^"]+",? ?)+)\)', code):
                parts = re.findall(r'"([^"]+)"', rel)
                self.assertTrue((ROOT.joinpath(*parts)).is_file(), f'{path.name}: {parts}')

    def test_the_compare_rule(self):
        self.assertTrue(nc.compare('2.72e-06', {'value': '2.72e-6'}))
        self.assertFalse(nc.compare('2.73e-06', {'value': '2.72e-6'}))
        self.assertTrue(nc.compare('1.0000000000000002', {'value': '1.0', 'tol': 1e-15}))
        self.assertTrue(nc.compare('true', {'value': 'true'}))
        self.assertFalse(nc.compare('false', {'value': 'true'}))

    def test_source_matches_catches_a_wrong_value(self):
        good = {'value': '0.00370976', 'source': {'csv': 'data/numerics/euler_error_vs_dt.csv', 'column': 'max_error_v', 'where': {'dt_s': '0.02'}}}
        self.assertTrue(nc.source_matches(good))
        self.assertFalse(nc.source_matches({**good, 'value': '0.0037098'}))
        self.assertFalse(nc.source_matches({'value': 'x', 'source': {'text': 'book/chapters/05-numerics.md', 'contains': '9.99e-9 V'}}))


class JuliaEnvironmentAndPins(unittest.TestCase):
    def test_project_has_only_ijulia_and_the_manifest_is_for_the_mise_julia(self):
        project = tomllib.loads((nc.JUPYTER_DIR / 'Project.toml').read_text(encoding='utf-8'))
        self.assertEqual(sorted(project['deps']), ['IJulia'])
        manifest = tomllib.loads((nc.JUPYTER_DIR / 'Manifest.toml').read_text(encoding='utf-8'))
        mise = tomllib.loads((ROOT / 'mise.toml').read_text(encoding='utf-8'))
        self.assertEqual(manifest['julia_version'], mise['tools']['julia'])
        self.assertEqual(manifest['deps']['IJulia'][0]['version'], '1.34.5')
        self.assertEqual(len(manifest['deps']), 48)

    def test_python_requirements_are_all_pinned(self):
        lines = [l for l in (ROOT / 'requirements-jupyter.txt').read_text(encoding='utf-8').splitlines() if l and not l.startswith('#')]
        self.assertEqual(len(lines), 17)
        for l in lines:
            self.assertRegex(l, r'^[A-Za-z0-9_.-]+==\d[\w.]*$', l)
        self.assertIn('nbclient==0.11.0', lines)
        self.assertIn('pyzmq==27.3.0', lines)


class OmNotebook(unittest.TestCase):
    PATH = nc.ONB_DIR / 'rc_heat.onb'

    def test_form(self):
        raw = self.PATH.read_text(encoding='utf-8')
        self.assertTrue(raw.startswith('<!DOCTYPE OMNotebook>\n<Notebook>'))
        self.assertNotIn('/home/', raw)
        root = ET.parse(self.PATH).getroot()
        self.assertEqual(root.tag, 'Notebook')
        self.assertEqual(len(list(root.iter('InputCell'))), 10)
        for cell in root.iter('InputCell'):
            self.assertEqual((cell.findtext('Output') or ''), '', '出力は空でコミットする')
        for cell in root.iter('TextCell'):
            self.assertIn(cell.get('style'), {'Title', 'Author', 'Section', 'Text'})

    def test_the_model_cells_equal_package_mo(self):
        cells = nc.onb_cells(self.PATH)
        for name in ('RC', 'HeatCapacity'):
            self.assertIn(nc.model_text(name), cells, name)

    def test_the_cells_the_check_compares_exist_and_the_expected_values_come_from_the_records(self):
        cells = nc.onb_cells(self.PATH)
        for cell, (want, tol) in nc.ONB_EXPECT.items():
            self.assertIn(cell, cells)
            self.assertGreater(want(), 0)
        self.assertAlmostEqual(nc.ONB_EXPECT['val(v, 5.0)'][0](), 0.9932620931645695, places=15)
        self.assertAlmostEqual(nc.ONB_EXPECT['293.15 - 10*exp(-6.0)'][0](), 293.1252124782333, places=9)
        for c in cells:
            if c.startswith(('simulate(', 'plot(', 'model ')):
                continue
            self.assertIn(c, nc.ONB_EXPECT, f'照合の無い入力セル: {c}')


if __name__ == '__main__':
    unittest.main()
