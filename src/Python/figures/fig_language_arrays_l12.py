#!/usr/bin/env python3
"""Language deep dive, arrays (S255): the figures of L1-2 (three lumped layers) and L2-1 (a room with an optional heat source), drawn from the omc record.

Standard library only; omc is not run here (src/Modelica/language-experiments/arrays/refresh_arrays_l12_l21.py makes the record data/language-arrays/l12_profile.csv and l21_cond_profile.csv).

    python3 src/Python/figures/fig_language_arrays_l12.py        # rewrite the SVGs (data/language-arrays-records-fig/)
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgplot  # noqa: E402

DATA = ROOT / 'data/language-arrays'
TOPIC = 'language-arrays-records-fig'
CHAPTERS = ('book/deep-dive/language/l1-2-record-enum.md', 'book/deep-dive/language/l2-1-array-rules.md')
RED, BLUE, GREEN, GRAY = '#c1121f', '#1f6fb2', '#2a9d8f', '#6c757d'


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def build(out):
    out = Path(out)
    prof = rows('l12_profile.csv')
    t = [float(r['time_s']) / 3600 for r in prof]
    series = []
    for m, color in (('Concrete', RED), ('Brick', GREEN), ('Wood', BLUE)):
        series.append({'name': f'{m} (exact)', 'x': t, 'y': [float(r[f'exact_{m}']) for r in prof], 'color': color})
        series.append({'name': f'{m} (omc)', 'x': t[::3], 'y': [float(r[f'T_{m}']) for r in prof][::3], 'color': color, 'kind': 'scatter'})
    svgplot.line_chart(out / 'l12_layers.svg', series, title='Three lumped layers read from a table of records',
                       desc='Temperature of the three lumped layers (concrete, brick, wood), each 0.1 m thick, after the outside temperature steps from 0 to 1 K, from omc (points) and the exact exponential (lines).',
                       x_label='time (h)', y_label='layer temperature (K)', y_min=0, y_max=1)
    cond = rows('l21_cond_profile.csv')
    t = [float(r['time_s']) / 3600 for r in cond]
    series = [{'name': 'with heat source (exact)', 'x': t, 'y': [float(r['exact_gain']) for r in cond], 'color': RED},
              {'name': 'with heat source (omc)', 'x': t[::5], 'y': [float(r['T_gain']) for r in cond][::5], 'color': RED, 'kind': 'scatter'},
              {'name': 'without (exact)', 'x': t, 'y': [float(r['exact_nogain']) for r in cond], 'color': BLUE},
              {'name': 'without (omc)', 'x': t[::5], 'y': [float(r['T_nogain']) for r in cond][::5], 'color': BLUE, 'kind': 'scatter'}]
    svgplot.line_chart(out / 'l21_cond.svg', series, title='Room temperature with and without the conditional heat source',
                       desc='Room temperature from 0 K toward the outside temperature of 10 K plus, when the conditional heat source exists, 500 W / 50 W/K: omc (points) and the exact exponential (lines).',
                       x_label='time (h)', y_label='room temperature (K)', y_min=0, y_max=22)
    return {'layers': [(r['material'], float(r['max_error_vs_exact'])) for r in rows('l12_layers.csv')],
            'cond': [(r['withGain'], float(r['max_error_vs_exact'])) for r in rows('l21_cond.csv')]}


def sci(x):
    """The page's way of writing: 5.7e-10."""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{x:.1e}')


def CLAIMS(values):
    return [sci(e) for _, e in values['layers']] + [sci(e) for _, e in values['cond']]


if __name__ == '__main__':
    out = ROOT / 'data' / TOPIC
    out.mkdir(parents=True, exist_ok=True)
    build(out)
    print('written', out)
