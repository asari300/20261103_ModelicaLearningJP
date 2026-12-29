#!/usr/bin/env python3
"""Language deep dive, names (S257): the figure of L2-4 (the rooms of Nested and Redeclared, from the omc record).

Standard library only; omc is not run here (src/Modelica/language-experiments/names/refresh_names.py makes the record data/language-names/inner_profile.csv).

    python3 src/Python/figures/fig_language_names.py        # rewrite the SVG (data/language-names-fig/)
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgplot  # noqa: E402

DATA = ROOT / 'data/language-names'
TOPIC = 'language-names-fig'
CHAPTERS = ('book/deep-dive/language/l2-4-inner-outer.md',)
RED, BLUE, GREEN = '#c1121f', '#1f6fb2', '#2a9d8f'


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def build(out):
    out = Path(out)
    prof = rows('inner_profile.csv')
    t = [float(r['time_s']) / 3600 for r in prof]
    series = []
    for col, exact, name, color in (('roomA', 'exact_10', 'roomA', BLUE), ('annex_room', 'exact_20', 'annex.room', RED),
                                    ('roomB_insulated', 'exact_10_insulated', 'roomB', GREEN)):
        series.append({'name': f'{name} exact', 'x': t, 'y': [float(r[exact]) for r in prof], 'color': color})
        series.append({'name': f'{name} omc', 'x': t[::5], 'y': [float(r[col]) for r in prof][::5], 'color': color, 'kind': 'scatter'})
    svgplot.line_chart(out / 'l24_rooms.svg', series, title='Rooms that read the nearest inner site, and a replaced wall',
                       desc='Room temperature from 0 K for three rooms: one reads the inner site of the building (10 K), one reads the nearer inner site of an annex (20 K), one has a replaced insulated wall; omc (points) and the exact exponential (lines).',
                       x_label='time (h)', y_label='room temperature (K)', y_min=0, y_max=22)
    return {'rooms': [(r['model'], r['column'], float(r['max_error_all_rows'])) for r in rows('inner.csv')]}


def sci(x):
    """The page's way of writing: 2.0e-9."""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{x:.1e}')


def CLAIMS(values):
    want = {('InnerLab.Nested', 'roomA.T'), ('InnerLab.Nested', 'annex.room.T')}
    return [sci(e) for m, c, e in values['rooms'] if (m, c) in want]


if __name__ == '__main__':
    out = ROOT / 'data' / TOPIC
    out.mkdir(parents=True, exist_ok=True)
    build(out)
    print('written', out)
