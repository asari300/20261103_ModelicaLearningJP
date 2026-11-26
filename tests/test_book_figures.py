import os
import subprocess
import sys
import tempfile
import types
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))

import build_figures as bf
import svgplot

SVG = '{http://www.w3.org/2000/svg}'


def root_of(path):
    return ET.parse(path).getroot()


class SvgPlotTest(unittest.TestCase):
    def test_line_step_bar_and_scatter_are_valid_and_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            calls = {
                'line': lambda p: svgplot.line_chart(
                    p, [{'name': 'T', 'x': [0, 1, 2], 'y': [1, 2, 3]},
                        {'name': 'set', 'x': [0, 2], 'y': [3, 3]}],
                    title='Line', desc='Two series', x_label='time (s)', y_label='temperature (K)'),
                'step': lambda p: svgplot.step_chart(
                    p, [{'name': 'on', 'x': [0, 1, 2, 3], 'y': [0, 1, 0, 1]}],
                    title='Step', desc='Heater state', x_label='time (s)', y_label='state (-)'),
                'bar': lambda p: svgplot.bar_chart(
                    p, ['a', 'b', 'c'], [3, 5, 2], title='Bar', desc='Three bars', y_label='power (W)'),
                'scatter': lambda p: svgplot.scatter_chart(
                    p, [{'name': 'p', 'x': [1, 2, 3], 'y': [2, 4, 3]}],
                    title='Scatter', desc='Three points', x_label='x (m)', y_label='y (m)'),
            }
            for kind, draw in calls.items():
                first, second = out / f'{kind}-a.svg', out / f'{kind}-b.svg'
                draw(first)
                draw(second)
                self.assertEqual(first.read_bytes(), second.read_bytes(), kind)
                data = first.read_bytes()
                self.assertLessEqual(len(data), bf.MAX_BYTES, kind)
                self.assertNotIn(b'<script', data.lower(), kind)
                root = root_of(first)
                self.assertEqual(root.tag, SVG + 'svg', kind)
                self.assertTrue(root.get('viewBox'), kind)
                self.assertEqual(root.get('role'), 'img', kind)
                self.assertTrue((root.find(SVG + 'title').text or '').strip(), kind)
                self.assertTrue((root.find(SVG + 'desc').text or '').strip(), kind)

    def test_long_series_are_downsampled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'long.svg'
            svgplot.line_chart(
                path, [{'name': 'y', 'x': list(range(5000)), 'y': [i * 0.001 for i in range(5000)]}],
                title='Long', desc='Five thousand points', x_label='index (-)', y_label='value (-)')
            self.assertLessEqual(path.stat().st_size, bf.MAX_BYTES)
            points = root_of(path).find(SVG + 'polyline').get('points')
            self.assertLessEqual(len(points.split()), svgplot.MAX_POINTS + 2)

    def test_non_ascii_svg_text_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                svgplot.line_chart(
                    Path(tmp) / 'jp.svg', [{'name': 'T', 'x': [0, 1], 'y': [0, 1]}],
                    title='温度', desc='Japanese title is not allowed', x_label='time (s)', y_label='T (K)')


class HelperTest(unittest.TestCase):
    def test_missing_claims_are_reported(self):
        self.assertEqual(bf.missing_claims(['a', 'b'], 'a and c'), ['b'])
        self.assertEqual(bf.missing_claims(['a'], 'a'), [])

    def test_svg_with_script_or_missing_elements_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / 'good.svg'
            good.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" role="img"><title>x</title><desc>y</desc></svg>', encoding='utf-8')
            self.assertEqual(bf.svg_errors(good), [])
            bad = Path(tmp) / 'bad.svg'
            bad.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><script>alert(1)</script></svg>', encoding='utf-8')
            errors = bf.svg_errors(bad)
            self.assertTrue(any('script' in e for e in errors), errors)
            self.assertTrue(any('role' in e for e in errors), errors)

    def test_contract_errors_reject_incomplete_modules(self):
        module = types.SimpleNamespace(TOPIC='Demo', CHAPTERS=[], build=None, CLAIMS=None, RECORDED=[('x',)])
        errors = bf.contract_errors(module)
        self.assertTrue(any('TOPIC' in e for e in errors), errors)
        self.assertTrue(any('CHAPTERS' in e for e in errors), errors)
        self.assertTrue(any('build' in e for e in errors), errors)
        self.assertTrue(any('CLAIMS' in e for e in errors), errors)
        self.assertTrue(any('RECORDED' in e for e in errors), errors)


class FigureRepositoryTest(unittest.TestCase):
    def test_every_figure_module_follows_the_contract(self):
        modules = bf.discover()
        for path in modules:
            module = bf.load_module(path)
            self.assertEqual(bf.contract_errors(module), [], path.name)
            for rel in module.CHAPTERS:
                self.assertTrue((ROOT / rel).is_file(), f'{path.name}: {rel}')
            with tempfile.TemporaryDirectory() as tmp:
                first = Path(tmp) / 'first'
                second = Path(tmp) / 'second'
                values = bf.build_module(module, first)
                bf.build_module(module, second)
                produced = sorted(p for p in first.rglob('*') if p.is_file())
                self.assertTrue(produced, path.name)
                for source in produced:
                    rel = source.relative_to(first)
                    target = ROOT / 'data' / module.TOPIC / rel
                    self.assertTrue(target.is_file(), f'{path.name}: missing {target}')
                    self.assertEqual(source.read_bytes(), target.read_bytes(), f'{path.name}: {rel}')
                    self.assertEqual(source.read_bytes(), (second / rel).read_bytes(), f'{path.name}: {rel} is not deterministic')
                    if source.suffix.lower() == '.svg':
                        self.assertEqual(bf.svg_errors(source), [], f'{path.name}: {rel}')
                self.assertEqual(bf.claim_errors(module, values), [], path.name)
                self.assertEqual(bf.recorded_errors(module), [], path.name)

    def test_a_figure_module_runs_standalone(self):
        module = (
            'from pathlib import Path\n'
            'from svgplot import line_chart, main\n'
            'TOPIC = "demo"\n'
            'def build(out):\n'
            '    line_chart(Path(out) / "demo.svg", [{"name": "y", "x": [0, 1], "y": [0, 1]}],\n'
            '               title="Demo", desc="Demo line", x_label="x (-)", y_label="y (-)")\n'
            '    return {"points": 2}\n'
            'if __name__ == "__main__":\n'
            '    main(build, TOPIC)\n'
        )
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            script = base / 'fig_demo.py'
            script.write_text(module, encoding='utf-8')
            env = {**os.environ, 'PYTHONPATH': str(ROOT / 'src/Python/figures')}
            run = subprocess.run([sys.executable, str(script), '--output', str(base / 'out')],
                                 capture_output=True, text=True, env=env)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn('"points": 2', run.stdout)
            self.assertTrue((base / 'out/demo.svg').is_file())


if __name__ == '__main__':
    unittest.main()
