#!/usr/bin/env python3
"""Deterministic SVG charts with the standard library only.

A figure module (src/Python/figures/fig_<topic>.py) imports this file, calls one
of line_chart / step_chart / bar_chart / scatter_chart, and returns the values
that the chapter must contain.  Text in the SVG is ASCII; Japanese belongs in
the chapter around the figure.

    from svgplot import line_chart, main
    TOPIC = 'room-control'
    def build(out_dir):
        line_chart(out_dir / 'room_control.svg', [{'name': 'T', 'x': ts, 'y': temps}],
                   title='Room temperature', desc='...', x_label='time (s)',
                   y_label='temperature (K)')
        return {'max_temperature': f'{max(temps):.2f}'}
    if __name__ == '__main__':
        main(build, TOPIC)
"""
import argparse
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[3]
COLORS = ('#1f6fb2', '#c1121f', '#2a9d8f', '#8a5a44')
DASHES = ('', '7 4', '2 3', '9 3 2 3')
MAX_BYTES = 40000
MAX_POINTS = 400
FONT = 'font-family="system-ui,sans-serif"'


def _check_text(value, what):
    if not isinstance(value, str) or not value:
        raise ValueError(f'{what} must be a non-empty string')
    if any(ord(c) < 32 or ord(c) > 126 for c in value):
        raise ValueError(f'{what} must be printable ASCII: {value!r}')
    return value


def _ticks(lo, hi, target=5):
    """Return (ticks, step) with steps of 1, 2 or 5 times a power of ten."""
    if not math.isfinite(lo) or not math.isfinite(hi):
        raise ValueError('axis limits must be finite')
    if hi <= lo:
        hi = lo + 1.0
    raw = (hi - lo) / target
    mag = 10.0 ** math.floor(math.log10(raw))
    norm = raw / mag
    mult = 1 if norm <= 1.5 else 2 if norm <= 3 else 5 if norm <= 7 else 10
    step = mult * mag
    start = math.floor(lo / step) * step
    end = math.ceil(hi / step) * step
    while (end - start) / step > 10:
        step *= 2
        start = math.floor(lo / step) * step
        end = math.ceil(hi / step) * step
    count = int(round((end - start) / step)) + 1
    return [start + i * step for i in range(count)], step


def _decimals(step):
    for d in range(7):
        if abs(step * 10 ** d - round(step * 10 ** d)) < 1e-9:
            return d
    return 6


def _label(value, decimals):
    text = f'{value:.{decimals}f}'
    if text.startswith('-0') and float(text) == 0:
        text = text[1:]
    return text


def _downsample(xs, ys, limit):
    n = len(xs)
    if n <= limit:
        return xs, ys
    idx = sorted({int(round(i * (n - 1) / (limit - 1))) for i in range(limit)})
    return [xs[i] for i in idx], [ys[i] for i in idx]


def _series(series, default_kind):
    if not isinstance(series, (list, tuple)) or not series:
        raise ValueError('series must be a non-empty list')
    prepared = []
    for i, item in enumerate(series):
        try:
            xs = [float(v) for v in item['x']]
            ys = [float(v) for v in item['y']]
            name = _check_text(item['name'], 'series name')
        except KeyError as exc:
            raise ValueError(f'series {i}: missing {exc.args[0]}') from exc
        if len(xs) != len(ys) or not xs:
            raise ValueError(f'series {i}: x and y must have the same non-zero length')
        kind = item.get('kind', default_kind)
        if kind not in ('line', 'step', 'scatter'):
            raise ValueError(f'series {i}: unknown kind {kind!r}')
        prepared.append({
            'name': name, 'x': xs, 'y': ys, 'kind': kind,
            'color': item.get('color', COLORS[i % len(COLORS)]),
            'dash': item.get('dash', DASHES[i % len(DASHES)]),
        })
    return prepared


def _render(series, *, title, desc, x_label, y_label, width, height,
            x_min, x_max, y_min, y_max, hlines, limit):
    title = _check_text(title, 'title')
    desc = _check_text(desc, 'desc')
    x_label = _check_text(x_label, 'x_label')
    y_label = _check_text(y_label, 'y_label')
    if width < 320 or height < 240:
        raise ValueError('width >= 320 and height >= 240')
    prepared = _series(series, 'line')
    for s in prepared:
        s['x'], s['y'] = _downsample(s['x'], s['y'], limit)
    values = [v for s in prepared for v in s['y']]
    xs = [v for s in prepared for v in s['x']]
    lo = min(values) if y_min is None else float(y_min)
    hi = max(values) if y_max is None else float(y_max)
    explicit_y = y_min is not None and y_max is not None
    if explicit_y and lo >= hi:
        raise ValueError('y_min must be less than y_max')
    if hlines:
        hline_values = [float(item[0]) for item in hlines]
        if any(not math.isfinite(v) for v in hline_values):
            raise ValueError('hlines values must be finite')
        if explicit_y:
            for value in hline_values:
                if value < lo - 1e-9 or value > hi + 1e-9:
                    raise ValueError('hlines value outside explicit y range')
        else:
            lo = min([lo] + hline_values)
            hi = max([hi] + hline_values)
    if lo == hi:
        lo -= 1.0
        hi += 1.0
    if y_min is None and y_max is None:
        pad = (hi - lo) * 0.04
        lo -= pad
        hi += pad
    all_yticks, ystep = _ticks(lo, hi)
    yticks = [v for v in all_yticks if lo - 1e-9 <= v <= hi + 1e-9]
    if len(yticks) < 2:
        yticks = [lo, hi]
    yd = _decimals(ystep)
    y0, y1 = lo, hi
    x0 = min(xs) if x_min is None else float(x_min)
    x1 = max(xs) if x_max is None else float(x_max)
    if x_min is not None and x_max is not None and x0 >= x1:
        raise ValueError('x_min must be less than x_max')
    if x0 == x1:
        x0 -= 1.0
        x1 += 1.0
    if x_min is None and x_max is None:
        pad = (x1 - x0) * 0.02
        x0 -= pad
        x1 += pad
    all_ticks, xstep = _ticks(x0, x1)
    xticks = [v for v in all_ticks if x0 - 1e-9 <= v <= x1 + 1e-9]
    if len(xticks) < 2:
        xticks = [x0, x1]
    xd = _decimals(xstep)

    left, right, top, bottom = 78, 22, 58, 66
    pw, ph = width - left - right, height - top - bottom
    if pw <= 0 or ph <= 0:
        raise ValueError('margins leave no plotting area')

    def sx(v):
        return left + (v - x0) / (x1 - x0) * pw

    def sy(v):
        return top + (y1 - v) / (y1 - y0) * ph

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img">',
        f'<title>{escape(title)}</title>',
        f'<desc>{escape(desc)}</desc>',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
    ]
    for tick in yticks:
        y = sy(tick)
        parts.append(f'<line x1="{left}" y1="{y:.2f}" x2="{left + pw}" y2="{y:.2f}" stroke="#e3e9f0" stroke-width="1"/>')
        parts.append(f'<text x="{left - 8}" y="{y + 4:.2f}" font-size="12" fill="#33475b" text-anchor="end" {FONT}>{_label(tick, yd)}</text>')
    for tick in xticks:
        x = sx(tick)
        parts.append(f'<line x1="{x:.2f}" y1="{top + ph}" x2="{x:.2f}" y2="{top + ph + 5}" stroke="#33475b" stroke-width="1"/>')
        parts.append(f'<text x="{x:.2f}" y="{top + ph + 20}" font-size="12" fill="#33475b" text-anchor="middle" {FONT}>{_label(tick, xd)}</text>')
    parts.append(f'<line x1="{left}" y1="{top + ph}" x2="{left + pw}" y2="{top + ph}" stroke="#33475b" stroke-width="1.5"/>')
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + ph}" stroke="#33475b" stroke-width="1.5"/>')
    for s in prepared:
        pts = list(zip(s['x'], s['y']))
        if s['kind'] == 'scatter':
            continue
        elif s['kind'] == 'step':
            d = [f'M {sx(pts[0][0]):.2f} {sy(pts[0][1]):.2f}']
            for (px, py), (nx, ny) in zip(pts, pts[1:]):
                d.append(f'H {sx(nx):.2f} V {sy(ny):.2f}')
            parts.append(f'<path d="{" ".join(d)}" fill="none" stroke="{s["color"]}" stroke-width="2" stroke-dasharray="{s["dash"]}"/>')
        else:
            coords = ' '.join(f'{sx(x):.2f},{sy(y):.2f}' for x, y in pts)
            parts.append(f'<polyline points="{coords}" fill="none" stroke="{s["color"]}" stroke-width="2" stroke-linejoin="round" stroke-dasharray="{s["dash"]}"/>')
    if hlines:
        labels = []
        for item in hlines:
            value, label, dash = item[:3]
            label_dy = float(item[3]) if len(item) > 3 else -4.0
            value = float(value)
            y = sy(value)
            parts.append(f'<line x1="{left}" y1="{y:.2f}" x2="{left + pw}" y2="{y:.2f}" stroke="#6b7785" stroke-width="1" stroke-dasharray="{dash}"/>')
            if label:
                labels.append((y + label_dy, _check_text(label, 'hlines label')))
        used = []
        for y, label in sorted(labels):
            ly = y
            for _ in range(20):
                if all(abs(ly - other) >= 13 for other in used) and ly >= top + 10:
                    break
                ly -= 13
            if ly < top + 10:
                ly = top + 10
                while any(abs(ly - other) < 13 for other in used):
                    ly += 13
            if ly > top + ph - 4:
                raise ValueError('hlines labels do not fit')
            used.append(ly)
            parts.append(f'<text x="{left + pw - 4}" y="{ly:.2f}" font-size="11" fill="#4a5563" text-anchor="end" {FONT}>{escape(label)}</text>')
    for s in prepared:
        if s['kind'] != 'scatter':
            continue
        for x, y in zip(s['x'], s['y']):
            parts.append(f'<circle cx="{sx(x):.2f}" cy="{sy(y):.2f}" r="4" fill="{s["color"]}"/>')
    cursor = left
    row = 0
    for s in prepared:
        item_width = 34 + 7 * len(s['name'])
        if item_width > width - 22 - left:
            raise ValueError('legend item does not fit above the plot')
        if cursor > left and cursor + item_width > width - 22:
            row += 1
            cursor = left
        y = 24 + row * 20
        if y + 4 > top:
            raise ValueError('legend does not fit above the plot')
        sample = f'<line x1="{cursor}" y1="{y}" x2="{cursor + 18}" y2="{y}" stroke="{s["color"]}" stroke-width="3" stroke-dasharray="{s["dash"]}"/>'
        text = f'<text x="{cursor + 24}" y="{y + 4}" font-size="12" fill="#33475b" {FONT}>{escape(s["name"])}</text>'
        parts.extend([sample, text])
        cursor += item_width
    parts.append(f'<text x="{left + pw / 2:.2f}" y="{height - 16}" font-size="13" fill="#162236" text-anchor="middle" {FONT}>{escape(x_label)}</text>')
    parts.append(f'<text x="18" y="{top + ph / 2:.2f}" font-size="13" fill="#162236" text-anchor="middle" transform="rotate(-90 18 {top + ph / 2:.2f})" {FONT}>{escape(y_label)}</text>')
    parts.append('</svg>')
    return '\n'.join(parts).replace(' stroke-dasharray=""', '') + '\n'


def _chart(path, series, *, title, desc, x_label, y_label, width, height,
           x_min, x_max, y_min, y_max, hlines, limit):
    svg = _render(series, title=title, desc=desc, x_label=x_label, y_label=y_label,
                  width=width, height=height, x_min=x_min, x_max=x_max,
                  y_min=y_min, y_max=y_max, hlines=hlines, limit=limit)
    data = svg.encode('utf-8')
    if len(data) > MAX_BYTES:
        raise ValueError(f'{path.name}: SVG is {len(data)} bytes (limit {MAX_BYTES})')
    Path(path).write_bytes(data)


def line_chart(path, series, *, title, desc, x_label, y_label, width=720, height=420,
               x_min=None, x_max=None, y_min=None, y_max=None, hlines=None):
    """Draw one or more lines.  series: [{'name','x','y'[, 'color','dash']}]."""
    _chart(path, series, title=title, desc=desc, x_label=x_label, y_label=y_label,
           width=width, height=height, x_min=x_min, x_max=x_max, y_min=y_min,
           y_max=y_max, hlines=hlines, limit=MAX_POINTS)


def step_chart(path, series, *, title, desc, x_label, y_label, width=720, height=420,
               x_min=None, x_max=None, y_min=None, y_max=None, hlines=None):
    """Draw step (post) curves, e.g. a thermostat's heating flag."""
    prepared = [dict(s, kind='step') for s in series]
    _chart(path, prepared, title=title, desc=desc, x_label=x_label, y_label=y_label,
           width=width, height=height, x_min=x_min, x_max=x_max, y_min=y_min,
           y_max=y_max, hlines=hlines, limit=MAX_POINTS)


def scatter_chart(path, series, *, title, desc, x_label, y_label, width=720, height=420,
                  x_min=None, x_max=None, y_min=None, y_max=None, hlines=None):
    """Draw points; series entries get kind='scatter'."""
    prepared = [dict(s, kind='scatter') for s in series]
    _chart(path, prepared, title=title, desc=desc, x_label=x_label, y_label=y_label,
           width=width, height=height, x_min=x_min, x_max=x_max, y_min=y_min,
           y_max=y_max, hlines=hlines, limit=MAX_POINTS)


def bar_chart(path, labels, values, *, title, desc, y_label, width=720, height=420,
              y_min=None, y_max=None):
    """Draw one bar per label.  labels and values must have the same length."""
    if width < 320 or height < 240:
        raise ValueError('width >= 320 and height >= 240')
    labels = [_check_text(str(v), 'bar label') for v in labels]
    values = [float(v) for v in values]
    if len(labels) != len(values) or not values:
        raise ValueError('labels and values must have the same non-zero length')
    if y_min is None:
        y_min = min(0.0, min(values))
    if y_max is None:
        y_max = max(0.0, max(values))
    if y_min == y_max:
        y_max = y_min + 1.0
    # Draw bars directly; there is one series and no legend.
    title = _check_text(title, 'title')
    desc = _check_text(desc, 'desc')
    y_label = _check_text(y_label, 'y_label')
    left, right, top, bottom = 78, 22, 58, 66
    pw, ph = width - left - right, height - top - bottom
    yticks, ystep = _ticks(min(y_min, 0.0), max(y_max, 0.0))
    yd = _decimals(ystep)
    ylo, yhi = yticks[0], yticks[-1]

    def sx(i):
        return left + (i + 0.5) * pw / len(values)

    def sy(v):
        return top + (yhi - v) / (yhi - ylo) * ph

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img">',
        f'<title>{escape(title)}</title>',
        f'<desc>{escape(desc)}</desc>',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
    ]
    for tick in yticks:
        y = sy(tick)
        parts.append(f'<line x1="{left}" y1="{y:.2f}" x2="{left + pw}" y2="{y:.2f}" stroke="#e3e9f0" stroke-width="1"/>')
        parts.append(f'<text x="{left - 8}" y="{y + 4:.2f}" font-size="12" fill="#33475b" text-anchor="end" {FONT}>{_label(tick, yd)}</text>')
    bar_w = min(48.0, 0.7 * pw / len(values))
    for i, value in enumerate(values):
        x = sx(i) - bar_w / 2
        y = sy(max(value, 0.0))
        h = abs(sy(value) - sy(0.0))
        parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{bar_w:.2f}" height="{h:.2f}" fill="{COLORS[0]}" opacity="0.85"/>')
        parts.append(f'<text x="{sx(i):.2f}" y="{top + ph + 20}" font-size="11" fill="#33475b" text-anchor="middle" {FONT}>{escape(labels[i])}</text>')
    parts.append(f'<line x1="{left}" y1="{sy(0.0):.2f}" x2="{left + pw}" y2="{sy(0.0):.2f}" stroke="#33475b" stroke-width="1.5"/>')
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + ph}" stroke="#33475b" stroke-width="1.5"/>')
    parts.append(f'<text x="18" y="{top + ph / 2:.2f}" font-size="13" fill="#162236" text-anchor="middle" transform="rotate(-90 18 {top + ph / 2:.2f})" {FONT}>{escape(y_label)}</text>')
    parts.append('</svg>')
    data = ('\n'.join(parts) + '\n').encode('utf-8')
    if len(data) > MAX_BYTES:
        raise ValueError(f'{Path(path).name}: SVG is {len(data)} bytes (limit {MAX_BYTES})')
    Path(path).write_bytes(data)


def main(build, topic):
    """Standalone entry point for fig_<topic>.py: --output DIR (default data/<topic>)."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=None)
    args = parser.parse_args()
    out = args.output or (ROOT / 'data' / topic)
    out.mkdir(parents=True, exist_ok=True)
    values = build(out)
    print(json.dumps(values, ensure_ascii=False, sort_keys=True))
