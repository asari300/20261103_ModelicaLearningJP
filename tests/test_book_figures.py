import os
import subprocess
import sys
import tempfile
import types
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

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

    def test_axis_ticks_stay_inside_the_data_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'ticks.svg'
            svgplot.line_chart(
                path, [{'name': 'T', 'x': [0, 14400], 'y': [288, 295]}],
                title='Ticks', desc='Ticks stay inside', x_label='time (s)', y_label='T (K)',
                y_min=288, y_max=295)
            texts = [(node.text or '') for node in root_of(path).iter(SVG + 'text')]
            self.assertIn('14000', texts)
            self.assertNotIn('16000', texts)

    def test_automatic_y_range_keeps_points_inside_the_plot(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'auto.svg'
            svgplot.line_chart(
                path, [{'name': 'y', 'x': [0, 1, 2], 'y': [1, 2, 3]}],
                title='Auto', desc='Automatic range', x_label='x (-)', y_label='y (-)')
            points = root_of(path).find(SVG + 'polyline').get('points')
            ys = [float(pair.split(',')[1]) for pair in points.split()]
            self.assertGreater(min(ys), 58)
            self.assertLess(max(ys), 354)

    def test_explicit_axis_ranges_reject_outside_reference_lines_and_reversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = dict(title='Bounds', desc='Explicit bounds', x_label='x (-)', y_label='y (-)')
            with self.assertRaises(ValueError):
                svgplot.line_chart(
                    Path(tmp) / 'outside.svg',
                    [{'name': 'y', 'x': [0, 1], 'y': [1, 2]}],
                    y_min=1, y_max=2, hlines=((3, 'outside', ''),), **base)
            with self.assertRaises(ValueError):
                svgplot.line_chart(
                    Path(tmp) / 'reversed_y.svg',
                    [{'name': 'y', 'x': [0, 1], 'y': [1, 2]}],
                    y_min=2, y_max=1, **base)
            with self.assertRaises(ValueError):
                svgplot.line_chart(
                    Path(tmp) / 'reversed_x.svg',
                    [{'name': 'y', 'x': [0, 1], 'y': [1, 2]}],
                    x_min=1, x_max=0, **base)

    def test_first_legend_item_must_fit(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                svgplot.line_chart(
                    Path(tmp) / 'long_legend.svg',
                    [{'name': 'x' * 80, 'x': [0, 1], 'y': [0, 1]}],
                    title='Long', desc='One long legend item', x_label='x (-)', y_label='y (-)',
                    width=320)

    def test_reference_line_labels_are_stacked_without_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'labels.svg'
            svgplot.line_chart(
                path, [{'name': 'y', 'x': [0, 1], 'y': [0, 1]}],
                title='Labels', desc='Three close reference labels',
                x_label='x (-)', y_label='y (-)',
                hlines=((0.5, 'a', ''), (0.501, 'b', ''), (0.502, 'c', '')))
            ys = sorted(float(node.get('y')) for node in root_of(path).iter(SVG + 'text')
                        if node.get('fill') == '#4a5563')
            self.assertEqual(len(ys), 3)
            for lower, upper in zip(ys, ys[1:]):
                self.assertGreaterEqual(upper - lower, 12.9)

    def test_legend_wraps_without_overlapping_and_reports_overflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'legend.svg'
            series = [{'name': f'series_{i}', 'x': [0, 1], 'y': [i, i]} for i in range(6)]
            svgplot.line_chart(path, series, title='Legend', desc='Six series',
                               x_label='x (-)', y_label='y (-)', width=420)
            rows = [float(node.get('y1')) for node in root_of(path).iter(SVG + 'line')
                    if node.get('stroke-width') == '3']
            self.assertGreaterEqual(len(set(rows)), 2)
            with self.assertRaises(ValueError):
                svgplot.line_chart(
                    Path(tmp) / 'overflow.svg',
                    [{'name': 'long_name_' + str(i) * 8, 'x': [0, 1], 'y': [0, 1]} for i in range(12)],
                    title='Overflow', desc='Too many legend rows', x_label='x (-)', y_label='y (-)',
                    width=320)

    def test_scatter_markers_are_drawn_above_reference_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'scatter.svg'
            svgplot.line_chart(
                path,
                [{'name': 'line', 'x': [0, 1], 'y': [0, 1]},
                 {'name': 'point', 'x': [0.5], 'y': [0.5], 'kind': 'scatter'}],
                title='Scatter', desc='Marker above a reference line',
                x_label='x (-)', y_label='y (-)', hlines=((0.5, 'limit', '7 4'),))
            svg = path.read_text(encoding='utf-8')
            self.assertGreater(svg.index('<circle'), svg.index('stroke="#6b7785"'))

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

    def test_claims_and_records_do_not_match_longer_numbers(self):
        self.assertEqual(bf.missing_claims(['127'], '1.27.2 and 127.0.0.1'), ['127'])
        self.assertEqual(bf.missing_claims(['14.6'], '14.64'), ['14.6'])
        self.assertEqual(bf.missing_claims(['14.6'], '-14.6'), ['14.6'])
        self.assertEqual(bf.missing_claims(['10'], '1e-10'), ['10'])
        self.assertEqual(bf.missing_claims(['127'], '切替127回'), [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'doc').mkdir()
            (root / 'doc/STATUS.md').write_text('OpenModelica 1.27.2 on 127.0.0.1\n', encoding='utf-8')
            module = types.SimpleNamespace(RECORDED=[('127', 'doc/STATUS.md', 'S012')])
            with mock.patch.object(bf, 'ROOT', root):
                self.assertTrue(bf.recorded_errors(module))

    def test_stale_data_files_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            produced = base / 'fresh'
            target = base / 'data'
            produced.mkdir()
            target.mkdir()
            (produced / 'a.svg').write_text('<svg/>', encoding='utf-8')
            (target / 'a.svg').write_text('<svg/>', encoding='utf-8')
            (target / 'old.csv').write_text('x\n', encoding='utf-8')
            self.assertEqual(bf.stale_files(produced, target), ['old.csv'])

    def test_check_fails_without_figure_modules(self):
        with mock.patch.object(bf, 'discover', lambda: []), mock.patch('builtins.print'):
            self.assertEqual(bf.check(), 1)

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
        self.assertGreaterEqual(len(modules), 1)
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

    def test_ch10_unit_mix_error_is_the_computed_ratio(self):
        # S095: C=1e6 J/K を kJ/K の数字 1000 のまま J/K に使うと tau=C/G は 1000 分の 1（10000 s -> 10 s）。「10 倍」は誤り
        import fig_room_control as room
        ratio = round(room.TAU / ((room.C / 1000) / room.G))
        self.assertEqual(ratio, 1000)
        text = (ROOT / 'book/chapters/10-building-thermal.md').read_text(encoding='utf-8')
        text += (ROOT / 'book/exercises/10.md').read_text(encoding='utf-8')
        self.assertIn(f'{ratio} 分の 1', text)
        self.assertNotIn('10 倍ずれる', text)
        self.assertNotIn('C=1000 J/K', text)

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
