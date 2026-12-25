"""付録 A（Notebook）の静的な検査（S162）。標準ライブラリだけ。Julia・omc・nbclient・通信は使わない。

実際にカーネルを起動して全セルを実行する検査は scripts/notebook_check.py（手元だけ。CI では未実行。doc/adr/0010-notebook-appendix.md）。
ここで見るもの: ページの形と出典、.ipynb の形（出力が空・kernelspec・絶対パスなし）と metadata の照合値が記録と一致すること、
Julia の環境（Project・Manifest・mise の版）、Python の依存の固定、.onb の形とモデルの文が package.mo と同じこと。
"""
import csv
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
LEAK = re.compile(r'/home/|/Users/|/root/|/var/tmp|\.git-worktree|[A-Z]:\\+Users')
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
            self.assertTrue(2500 <= n <= 4000, f'{name}: {n} 字（2500〜4000 の外）')
            sources = text.split('\n## 出典\n')[1]
            self.assertRegex(sources, r'(?m)^- 確認日: \d{4}-\d{2}-\d{2}', name)
            self.assertIn('【未確認】', sources, name)
            self.assertIsNone(LEAK.search(text), f'{name}: 実パスらしい文字')

    def test_cited_numbers_are_in_the_range_and_in_references_with_the_same_url(self):
        refs = dict(re.findall(r'(?m)^\[(\d+)\] (https?://\S+)', (ROOT / 'book/references.md').read_text(encoding='utf-8')))
        used = set()
        for name in PAGES:
            text = (APPX / name).read_text(encoding='utf-8')
            sources = text.split('\n## 出典\n')[1]
            for num, url in REF_LINE.findall(sources):
                self.assertTrue(870 <= int(num) <= 899 or int(num) in (924, 925), f'{name}: [{num}] は割り当ての外')   # 924・925 は S172（OMNotebook のソースの読み）
                self.assertEqual(refs[num], url, f'{name}: [{num}] の URL が references.md と違う')
                used.add(num)
            cited = {n for n, _ in REF_LINE.findall(sources)}
            for num in re.findall(r'\[(8[7-9]\d)\]', text.split('\n## 出典\n')[0]):
                self.assertIn(num, cited, f'{name}: 本文の [{num}] が出典の節に無い')
        self.assertEqual(used, {str(n) for n in range(870, 886)} | {'924', '925'})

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
            self.assertIsNone(LEAK.search(raw), f'{path.name}: 実パスらしい文字')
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
        self.assertIsNone(LEAK.search(raw))
        root = ET.parse(self.PATH).getroot()
        self.assertEqual(root.tag, 'Notebook')
        self.assertEqual(len(list(root.iter('GraphCell'))), 10)
        self.assertEqual(list(root.iter('InputCell')), [], '入力セルは、いまの OMNotebook が保存する GraphCell にする')
        for cell in root.iter('GraphCell'):
            self.assertEqual(cell.get('style'), 'Graph')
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


# --- S168 の監査で足した検査 ---

PARSER_TAGS = {'Notebook', 'GroupCell', 'TextCell', 'GraphCell', 'InputCell', 'LatexCell', 'Text', 'Input', 'Output', 'Rule', 'Image'}


def page(name):
    return (APPX / name).read_text(encoding='utf-8')


def record_values():
    """ページに数字を書いてよい記録の値（ノートの照合値と、.onb の照合値）。"""
    vals = set()
    for path in NOTEBOOKS:
        for item in json.loads(path.read_text(encoding='utf-8'))['metadata']['mljp']['expect']:
            try:
                vals.add(float(item['value']))
            except ValueError:
                pass
    vals.update(want() for want, _ in nc.ONB_EXPECT.values())
    return vals


class OmNotebookShape(unittest.TestCase):
    """OMNotebook のパーサ（xmlparser.cpp、v1.27.2。出典 [884]）が読める形か。GUI では確かめていないので、規則を試験にした。"""
    PATH = nc.ONB_DIR / 'rc_heat.onb'

    def test_one_top_group_only_because_the_parser_drops_the_first_and_reads_only_its_children(self):
        root = ET.parse(self.PATH).getroot()
        self.assertEqual([c.tag for c in root], ['GroupCell'], 'Notebook の直下は GroupCell 1 つ（2 つ目以降は読まれない）')
        self.assertEqual({e.tag for e in root.iter()} - PARSER_TAGS, set())

    def test_the_page_count_of_input_cells_is_the_real_one(self):
        n = len(list(ET.parse(self.PATH).getroot().iter('GraphCell')))
        self.assertIn(f'入力セルが {n} 個', page('omnotebook.md'))


class PagesMatchRecords(unittest.TestCase):
    def test_every_long_number_on_the_pages_is_a_recorded_value(self):
        known = record_values()
        for name in PAGES:
            body = page(name).split('\n## 出典\n')[0]
            for tok in re.findall(r'(?<![\w.])\d\.\d{8,}(?![\w.])', body):
                self.assertTrue(any(abs(float(tok) - v) <= 1e-12 for v in known), f'{name}: {tok} は記録の値にない')

    def test_stated_short_numbers_equal_the_records(self):
        by = {i['name']: float(i['value']) for p in NOTEBOOKS for i in json.loads(p.read_text(encoding='utf-8'))['metadata']['mljp']['expect'] if i['value'].replace('.', '', 1).replace('e-', '', 1).isdigit()}
        facts = [('index.md', '3.67883e-05', by['euler_max_error_dt_0.002']), ('index.md', '3.58e-4', 3.58e-4),
                 ('jupyter.md', '0.00370976', by['max_error_dt_0.02']), ('jupyter.md', '1.83947e-4', by['euler_max_error_dt_0.01']), ('jupyter.md', '3.67883e-5', by['euler_max_error_dt_0.002']),
                 ('jupyter.md', '2.72e-6', 2.72e-6), ('jupyter.md', '1.031', by['order_dt_0.05']), ('jupyter.md', '1.001', by['order_dt_0.001'])]
        for name, lit, want in facts:
            self.assertIn(lit, page(name), f'{name}: {lit}')
            self.assertAlmostEqual(float(lit), want, delta=abs(want) * 1e-3, msg=f'{name}: {lit}')
        self.assertIn('0.0037 V', page('index.md'))
        self.assertAlmostEqual(0.0037, by['max_error_dt_0.02'], delta=by['max_error_dt_0.02'] * 0.01)     # 丸めた表記は 1% 以内
        # 05 章・08 章の本文にある数字と同じ
        self.assertIn('2.72e-6 V', (ROOT / 'book/chapters/05-numerics.md').read_text(encoding='utf-8'))
        self.assertIn('3.58e-4 K', (ROOT / 'book/chapters/08-basic-models.md').read_text(encoding='utf-8'))
        # Euler と omc の比（index の約 1400 分の 1、jupyter の 9.7 倍）
        self.assertAlmostEqual(by['max_error_dt_0.02'] / by['omc_max_error'], 1400, delta=100)
        self.assertAlmostEqual(3.58e-4 / by['euler_max_error_dt_0.002'], 9.7, delta=0.05)

    def test_marimo_counts_are_the_real_ones(self):
        files = sorted((ROOT / 'src/marimo').glob('*.py'))
        n_ch = len([f for f in files if re.match(r'ch\d\d_', f.name)])
        n_sol = len([f for f in files if f.name.startswith('dd_solver_')])
        n_opt = len([f for f in files if f.name.startswith('dd_optimization_')])
        n_hvac = len([f for f in files if f.name.startswith('dd_hvac_')])
        marimo, index = page('marimo.md'), page('index.md')
        self.assertIn(f'| 章のノート | {n_ch} 本', marimo)
        self.assertIn(f'| ソルバーの掘り下げ資料のノート | {n_sol} 本', marimo)
        self.assertIn(f'| 最適化の掘り下げ資料のノート | {n_opt} 本', marimo)
        self.assertIn(f'| 空調・熱の掘り下げ資料のノート | {n_hvac} 本', marimo)
        self.assertIn(f'合わせて {n_ch + n_sol + n_opt + n_hvac} 本です', marimo)
        self.assertIn(f'| 掘り下げ資料のノート | {n_sol + n_opt + n_hvac} 本', marimo)
        self.assertIn(f'合わせて {n_ch + n_sol + n_opt + n_hvac} 本）', index)
        self.assertIn(f'掘り下げ資料のノート {n_sol + n_opt + n_hvac} 本', index)
        self.assertIn(f'掘り下げ資料にも {n_sol + n_opt + n_hvac} 本あります', index)

    def test_versions_on_the_pages_are_the_pinned_ones(self):
        mise = tomllib.loads((ROOT / 'mise.toml').read_text(encoding='utf-8'))['tools']['julia']
        manifest = tomllib.loads((nc.JUPYTER_DIR / 'Manifest.toml').read_text(encoding='utf-8'))
        marimo_pin = re.search(r'(?m)^marimo==([\d.]+)', (ROOT / 'requirements-marimo.txt').read_text(encoding='utf-8')).group(1)
        n_marimo = len(re.findall(r'(?m)^[\w.-]+==', (ROOT / 'requirements-marimo.txt').read_text(encoding='utf-8')))
        n_jupyter = len(re.findall(r'(?m)^[\w.-]+==', (ROOT / 'requirements-jupyter.txt').read_text(encoding='utf-8')))
        text = {n: page(n) for n in PAGES}
        for n, t in text.items():
            for v in re.findall(r'(?<!I)Julia (\d+\.\d+\.\d+)', t):
                self.assertEqual(v, mise, f'{n}: Julia {v}')
            for v in re.findall(r'IJulia (\d+\.\d+\.\d+)', t):
                self.assertEqual(v, manifest['deps']['IJulia'][0]['version'], f'{n}: IJulia {v}')
            for v in re.findall(r'marimo (\d+\.\d+\.\d+)', t):
                self.assertEqual(v, marimo_pin, f'{n}: marimo {v}')
        self.assertIn(f'{len(manifest["deps"])} 項', text['jupyter.md'])
        self.assertIn(f'nbclient ほか {n_jupyter} パッケージ', text['jupyter.md'])
        self.assertIn(f'marimo {marimo_pin} と {n_marimo} パッケージ', text['marimo.md'])

    def test_the_gui_was_not_run_is_kept_on_the_pages(self):
        omn, index = page('omnotebook.md'), page('index.md')
        self.assertIn('GUI の OMNotebook でセルを評価することは、していません', omn)
        self.assertIn('OMNotebook は ZeroMQ を使わず', omn)   # S172: 【未確認】だった経路を、ソースの読みで確かめた
        self.assertIn('GUI のセルの評価は未実行', index)
        for name in PAGES:
            self.assertIsNone(re.search(r'GUI[^。]{0,20}(評価|実行|動か)(し|でき)ました', page(name)), name)

    def test_paths_in_code_blocks_exist(self):
        for name in PAGES:
            for block in FENCE.findall(page(name)):
                for rel in re.findall(r'(?<![\w./-])((?:scripts|src|data|book|doc)/[\w./-]+\.(?:py|txt|toml|md|ipynb|onb|csv))', block):
                    self.assertTrue((ROOT / rel).exists(), f'{name}: {rel}')
                for rel in re.findall(r'(?<![\w./-])(requirements-[\w-]+\.txt|mise\.toml)', block):
                    self.assertTrue((ROOT / rel).exists(), f'{name}: {rel}')


class NotebookText(unittest.TestCase):
    def test_links_in_markdown_cells_resolve_from_the_notebook_directory(self):
        for path in NOTEBOOKS:
            for c in json.loads(path.read_text(encoding='utf-8'))['cells']:
                if c['cell_type'] != 'markdown':
                    continue
                for target in re.findall(r'\]\(((?!https?:|#)[^)\s#]+)', ''.join(c['source'])):
                    self.assertTrue((path.parent / target).resolve().exists(), f'{path.name}: {c["id"]}: {target}')

    def test_numbers_in_markdown_cells_match_the_records(self):
        md = {p.name: '\n'.join(''.join(c['source']) for c in json.loads(p.read_text(encoding='utf-8'))['cells'] if c['cell_type'] == 'markdown') for p in NOTEBOOKS}
        with (ROOT / 'data/modelica-results/RC.csv').open(newline='', encoding='utf-8') as f:
            n_rc = len(list(csv.DictReader(f)))
        with (ROOT / 'data/numerics/euler_error_vs_dt.csv').open(newline='', encoding='utf-8') as f:
            n_dt = len(list(csv.DictReader(f)))
        self.assertIn(f'{n_rc} 点', md['rc_euler.ipynb'])
        self.assertIn(f'{n_dt} つの刻み', md['rc_euler.ipynb'])
        self.assertIn('251 点', md['rc_euler.ipynb'])
        self.assertIn('2.72e-6 V', md['rc_euler.ipynb'])
        self.assertIn('0.0037 V', md['rc_euler.ipynb'])
        self.assertIn('3.58e-4 K', md['heat_capacity.ipynb'])
        self.assertIn('約 9.7 倍', md['heat_capacity.ipynb'])
        self.assertIn('時定数は C/G = 100 s', md['heat_capacity.ipynb'])


if __name__ == '__main__':
    unittest.main()
