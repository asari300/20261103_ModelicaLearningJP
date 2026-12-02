#!/usr/bin/env python3
"""Chapter 19: a timeline of Modelica, the MSL, FMI, SSP, OpenModelica and a few tools (stdlib only).

ROWS is the one table: series, version, year-month (or year only), reference numbers, and whether this teaching material
ran that version in CI.  Every year-month was copied on 2026-12-03 from a primary page or a release list of the owner
(the pages are the ones in the chapter's source list: [280]-[285], [34], [260]).  A row that could not be confirmed
there is not in ROWS (FMI 1.0, the first release of OpenModelica, the first release of Dymola ...: see the chapter).

The module writes data/timeline/timeline.csv (ROWS as is) and timeline.svg (one lane per series, time on the x axis).
It reads nothing from the network and runs nothing; the two numbered examples are counted from ROWS.  CLAIMS includes
each row as the Markdown table row the chapter must contain, so the chapter's tables cannot drift from this table.
"""
import csv
from pathlib import Path
from xml.sax.saxutils import escape

import svgplot

TOPIC = 'timeline'
CHAPTERS = ('book/chapters/19-ide-history.md', 'book/exercises/19-ide-history.md')

CHECKED = '2026-12-03'
# series, version, year-month or year, reference numbers, ran (ci = this repository ran it in CI; read = read only)
ROWS = (
    ('Modelica', '1.0', '1997', (280,), 'read'),
    ('Modelica', '2.0', '2002', (280,), 'read'),
    ('Modelica', '3.0', '2007', (280,), 'read'),
    ('Modelica', '3.3', '2012', (280,), 'read'),
    ('Modelica', '3.4', '2017', (280,), 'read'),
    ('Modelica', '3.5', '2021-02', (280, 281), 'read'),
    ('Modelica', '3.6', '2023-03', (280, 281), 'read'),
    ('Modelica', '3.7', '2026-05', (280, 281), 'read'),
    ('MSL', '1.3.1', '1999-12', (282,), 'read'),
    ('MSL', '3.0', '2008-03', (282,), 'read'),
    ('MSL', '3.2.3', '2019-01', (282,), 'read'),
    ('MSL', '4.0.0', '2020-06', (282,), 'read'),
    ('MSL', '4.1.0', '2025-05', (282,), 'ci'),
    ('FMI', '2.0', '2014-07', (283,), 'ci'),
    ('FMI', '1.0.1', '2017-07', (283,), 'read'),
    ('FMI', '2.0.1', '2019-10', (283,), 'read'),
    ('FMI', '2.0.2', '2020-12', (283,), 'read'),
    ('FMI', '2.0.3', '2021-11', (283,), 'read'),
    ('FMI', '3.0', '2022-05', (283,), 'read'),
    ('FMI', '2.0.4', '2022-12', (283,), 'read'),
    ('FMI', '3.0.1', '2023-07', (283,), 'read'),
    ('FMI', '2.0.5', '2024-11', (283,), 'read'),
    ('FMI', '3.0.2', '2024-11', (283,), 'read'),
    ('SSP', '1.0', '2019-03', (284,), 'read'),
    ('SSP', '1.0.1', '2022-08', (284,), 'read'),
    ('SSP', '2.0', '2024-12', (284,), 'ci'),
    ('SSP', '2.0.1', '2026-05', (284,), 'read'),
    ('OpenModelica', '1.16.0', '2020-10', (285,), 'read'),
    ('OpenModelica', '1.20.0', '2023-02', (285,), 'read'),
    ('OpenModelica', '1.25.0', '2025-03', (285,), 'read'),
    ('OpenModelica', '1.26.0', '2025-12', (285,), 'read'),
    ('OpenModelica', '1.27.0', '2026-07', (285,), 'read'),
    ('OpenModelica', '1.27.1', '2026-09', (285,), 'read'),
    ('OpenModelica', '1.27.2', '2026-10', (285,), 'ci'),
    ('Tool', 'Modelon Impact', '2020-07', (34,), 'read'),
    ('Tool', 'Rumoca v0.10.4', '2026-11', (260,), 'ci'),
    ('Tool', 'Rumoca v0.11.0', '2026-11', (260,), 'read'),
)
MARK = {'ci': 'CI で実行', 'read': '読んだだけ'}

# lane label (ASCII only: the SVG must not depend on a Japanese font), how to pick the rows
LANES = (
    ('Language', lambda r: r[0] == 'Modelica'),
    ('MSL', lambda r: r[0] == 'MSL'),
    ('FMI 1-2', lambda r: r[0] == 'FMI' and r[1][0] in '12'),
    ('FMI 3', lambda r: r[0] == 'FMI' and r[1][0] == '3'),
    ('SSP', lambda r: r[0] == 'SSP'),
    ('OpenModelica', lambda r: r[0] == 'OpenModelica'),
    ('Tools', lambda r: r[0] == 'Tool'),
)

X0, X1 = 1997.0, 2030.0
LEFT, RIGHT, TOP, PITCH = 104, 24, 52, 64
WIDTH = 760


def parse(ym):
    """(year, month or None)"""
    parts = ym.split('-')
    return int(parts[0]), (int(parts[1]) if len(parts) > 1 else None)


def position(ym):
    """x value in years; a year-only row sits at mid-year"""
    year, month = parse(ym)
    return year + 0.5 if month is None else year + (month - 0.5) / 12


def months_between(a, b):
    """whole months from year-month a to year-month b; both must have a month"""
    (ya, ma), (yb, mb) = parse(a), parse(b)
    if ma is None or mb is None:
        raise ValueError('a year-only row has no month')
    return (yb * 12 + mb) - (ya * 12 + ma)


def years_between(a, b):
    return parse(b)[0] - parse(a)[0]


def month_range(a, b):
    """(fewest, most) whole months between two rows; a year-only row may be any month of its year"""
    def span(ym):
        year, month = parse(ym)
        return (year * 12 + month,) * 2 if month else (year * 12 + 1, year * 12 + 12)
    (a_lo, a_hi), (b_lo, b_hi) = span(a), span(b)
    return b_lo - a_hi, b_hi - a_lo


def row(series, version):
    for r in ROWS:
        if r[0] == series and r[1] == version:
            return r
    raise KeyError((series, version))


def refs_text(r):
    return ''.join(f'[{n}]' for n in r[3])


def table_row(r):
    """the Markdown row of the chapter's timeline tables"""
    return f'| {r[1]} | {r[2]} | {refs_text(r)} | {MARK[r[4]]} |'


def table_md(series):
    return '\n'.join(table_row(r) for r in ROWS if r[0] == series)


def check_rows():
    seen = set()
    for series, version, ym, refs, ran in ROWS:
        assert (series, version) not in seen, (series, version)
        seen.add((series, version))
        year, month = parse(ym)
        assert 1990 < year <= 2026 and (month is None or 1 <= month <= 12), ym
        assert refs and all(isinstance(n, int) for n in refs)
        assert ran in MARK
        assert (year, month or 0) <= (2026, 12), ym
    # each series is in date order inside the table, so a reader can scan it
    for lane, pick in LANES:
        xs = [position(r[2]) for r in ROWS if pick(r)]
        assert xs == sorted(xs), lane


def write_csv(path):
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['series', 'version', 'year_month', 'precision', 'refs', 'ran', 'checked'])
        for series, version, ym, refs, ran in ROWS:
            w.writerow([series, version, ym, 'year' if parse(ym)[1] is None else 'month',
                        ' '.join(f'[{n}]' for n in refs), ran, CHECKED])


def _sx(x):
    return LEFT + (x - X0) / (X1 - X0) * (WIDTH - LEFT - RIGHT)


def _marker(x, y, ran, color):
    if ran == 'ci':
        return f'<rect x="{x - 4.5:.1f}" y="{y - 4.5:.1f}" width="9" height="9" fill="{color}" stroke="#14202b" stroke-width="1"/>'
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#ffffff" stroke="{color}" stroke-width="2"/>'


def _labels(rows):
    """pick a label slot per row; a label may move right (never left) so that two labels in one slot do not overlap"""
    slots = (-11, 18, -23, 30)
    right_edge = [-1e9] * len(slots)
    placed = []
    for r in rows:
        x = _sx(position(r[2]))
        half = (5.0 * len(r[1]) + 4) / 2
        i = min(range(len(slots)), key=lambda k: (max(x, right_edge[k] + half) - x, k))
        cx = max(x, right_edge[i] + half)
        right_edge[i] = cx + half
        placed.append((r, x, cx, slots[i]))
    return placed


def draw(path):
    lanes = [(name, [r for r in ROWS if pick(r)]) for name, pick in LANES]
    assert sum(len(rs) for _, rs in lanes) == len(ROWS), 'every row belongs to one lane'
    height = TOP + PITCH * len(lanes) + 56
    colors = svgplot.COLORS
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" role="img">',
         '<title>Timeline of Modelica, MSL, FMI, SSP, OpenModelica and tools</title>',
         f'<desc>{escape(f"{len(ROWS)} releases in 7 lanes from 1997 to 2026. Squares were run in CI by this repository, circles were only read. Year-only rows sit at mid-year. Checked {CHECKED}.")}</desc>',
         f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>']
    # time axis: vertical grid every 5 years
    for year in range(2000, 2030, 5):
        x = _sx(year)
        o.append(f'<line x1="{x:.1f}" y1="{TOP - 14}" x2="{x:.1f}" y2="{TOP + PITCH * len(lanes) - 14}" stroke="#d7dde4" stroke-width="1"/>')
        o.append(f'<text x="{x:.1f}" y="{TOP - 20}" font-size="11" text-anchor="middle" fill="#4a5563" {svgplot.FONT}>{year}</text>')
    # the day of the check, drawn under the labels
    cx = _sx(position('2026-12'))
    o.append(f'<line x1="{cx:.1f}" y1="{TOP - 14}" x2="{cx:.1f}" y2="{TOP + PITCH * len(lanes) - 14}" stroke="#c1121f" stroke-width="1.2" stroke-dasharray="6 3"/>')
    for i, (name, rs) in enumerate(lanes):
        y = TOP + PITCH * i + 14
        color = colors[i % len(colors)]
        o.append(f'<text x="8" y="{y + 4}" font-size="12" font-weight="600" fill="#14202b" {svgplot.FONT}>{escape(name)}</text>')
        o.append(f'<line x1="{LEFT}" y1="{y}" x2="{WIDTH - RIGHT}" y2="{y}" stroke="{color}" stroke-width="1" stroke-dasharray="2 3"/>')
        marks = []
        for r, x, cx, dy in _labels(rs):
            o.append(f'<line x1="{x:.1f}" y1="{y}" x2="{cx:.1f}" y2="{y + dy * 0.35:.1f}" stroke="#8a95a1" stroke-width="0.6"/>')
            o.append(f'<text x="{cx:.1f}" y="{y + dy:.1f}" font-size="9" text-anchor="middle" fill="#14202b" stroke="#ffffff" stroke-width="3" paint-order="stroke" {svgplot.FONT}>{escape(r[1])}</text>')
            marks.append((r[4] == 'ci', _marker(x, y, r[4], color)))
        o.extend(m for _, m in sorted(marks, key=lambda t: t[0]))  # CI squares on top
    ly = height - 22
    o.append(_marker(110, ly, 'read', '#4a5563'))
    o.append(f'<text x="122" y="{ly + 4}" font-size="11" fill="#14202b" {svgplot.FONT}>read only</text>')
    o.append(_marker(210, ly, 'ci', '#4a5563'))
    o.append(f'<text x="222" y="{ly + 4}" font-size="11" fill="#14202b" {svgplot.FONT}>run in CI</text>')
    o.append(f'<line x1="304" y1="{ly}" x2="324" y2="{ly}" stroke="#c1121f" stroke-width="1.2" stroke-dasharray="6 3"/>')
    o.append(f'<text x="330" y="{ly + 4}" font-size="11" fill="#14202b" {svgplot.FONT}>checked {CHECKED}</text>')
    o.append(f'<text x="520" y="{ly + 4}" font-size="11" fill="#4a5563" {svgplot.FONT}>year-only rows: mid-year</text>')
    o.append('</svg>')
    svg = '\n'.join(o) + '\n'
    assert svg.isascii(), 'SVG text must be ASCII'
    assert len(svg.encode()) <= svgplot.MAX_BYTES
    path.write_text(svg, encoding='utf-8')


def build(out):
    out = Path(out)
    check_rows()
    write_csv(out / 'timeline.csv')
    draw(out / 'timeline.svg')
    series = {}
    for r in ROWS:
        series[r[0]] = series.get(r[0], 0) + 1
    msl = months_between(row('MSL', '4.0.0')[2], row('MSL', '4.1.0')[2])
    fmi = months_between(row('FMI', '2.0')[2], row('FMI', '3.0')[2])
    after3 = [r[1] for r in ROWS if r[0] == 'FMI' and r[1].startswith('2.')
              and months_between(row('FMI', '3.0')[2], r[2]) > 0]
    parallel = months_between(row('FMI', '2.0.5')[2], row('FMI', '3.0.2')[2])
    return {
        'rows': len(ROWS), 'series': series, 'ci_rows': sum(r[4] == 'ci' for r in ROWS),
        'msl_months': msl, 'msl_years': msl // 12, 'msl_rest': msl % 12,
        'fmi_months': fmi, 'fmi_years': fmi // 12, 'fmi_rest': fmi % 12,
        'fmi2_after_3': len(after3), 'fmi2_after_3_names': after3, 'fmi_parallel_months': parallel,
        'omc_months_to_check': months_between(row('OpenModelica', '1.27.2')[2], '2026-12'),
        'spec_months': months_between(row('Modelica', '3.6')[2], row('Modelica', '3.7')[2]),
        'ssp_months': months_between(row('SSP', '2.0')[2], row('SSP', '2.0.1')[2]),
        'year_only_years': years_between(row('Modelica', '3.3')[2], row('Modelica', '3.4')[2]),
        'year_only_range': month_range(row('Modelica', '3.3')[2], row('Modelica', '3.4')[2]),
    }


def CLAIMS(values):
    claims = [table_row(r) for r in ROWS]
    claims += [f"{values['msl_months']} か月", f"{values['fmi_months']} か月", f"{values['fmi2_after_3']} 件",
               f"{values['rows']} 行", f"{values['ci_rows']} 行",
               f"{values['spec_months']} か月", f"{values['ssp_months']} か月", f"{values['year_only_years']} 年",
               f"{values['year_only_range'][0]} か月以上", f"{values['year_only_range'][1]} か月以下"]
    return claims


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
