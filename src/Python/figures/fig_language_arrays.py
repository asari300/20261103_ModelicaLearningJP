#!/usr/bin/env python3
"""Language deep dive, arrays (S249): the two figures of L1-1 are drawn from the omc record data/language-arrays/ (errors.csv, profile.csv).

Standard library only; omc is not run here (src/Modelica/language-experiments/arrays/refresh_language_arrays.py makes the record).

    python3 src/Python/figures/fig_language_arrays.py        # rewrite the SVGs (data/language-arrays-fig/)

The omc record stays in data/language-arrays/ (written by refresh_language_arrays.py); scripts/build_figures.py owns data/language-arrays-fig/ only.
"""
import csv
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgplot  # noqa: E402

DATA = ROOT / 'data/language-arrays'          # the omc record (input)
TOPIC = 'language-arrays-fig'                # the SVGs (output), checked by scripts/build_figures.py
CHAPTERS = ('book/deep-dive/language/l1-1-arrays-for.md',)
RED, BLUE, GREEN = '#c1121f', '#1f6fb2', '#2a9d8f'


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def build(out):
    out = Path(out)
    errs = rows('errors.csv')
    ns = [math.log2(int(r['N'])) for r in errs]
    ys = [math.log10(float(r['max_error_vs_continuum'])) for r in errs]
    ref = [ys[1] - 2.0 * (n - ns[1]) for n in ns]       # slope -2 through the N = 4 point
    svgplot.line_chart(out / 'l11_error.svg', [
        {'name': 'omc, N cells', 'x': ns, 'y': ys, 'color': RED},
        {'name': 'slope -2 (second order)', 'x': ns, 'y': ref, 'color': BLUE, 'dash': '7 4'}],
        title='Error of the N-cell wall against N',
        desc='log10 of the largest difference between the omc result and the continuum solution of the heat equation, over every cell and every row from 3600 s to 7200 s, against log2 of the number of cells; the dashed line has slope -2.',
        x_label='log2 of the number of cells N', y_label='log10 of the largest error (K)')
    prof = rows('profile.csv')
    series = [{'name': 'continuum', 'x': [float(r['x_m']) * 1000 for r in prof if r['N'] == '32'], 'y': [float(r['T_continuum']) for r in prof if r['N'] == '32'], 'color': BLUE}]
    for n, color, dash in ((4, RED, ''), (8, GREEN, '')):
        series.append({'name': f'N = {n}', 'x': [float(r['x_m']) * 1000 for r in prof if r['N'] == str(n)], 'y': [float(r['T_omc']) for r in prof if r['N'] == str(n)], 'color': color, 'kind': 'scatter'})
    svgplot.line_chart(out / 'l11_profile.svg', series,
        title='Cell temperatures at 7200 s',
        desc='Temperature of the cell centers of the omc runs with 4 and 8 cells at 7200 s, against the continuum solution of the heat equation, along the 0.2 m slab.',
        x_label='position (mm)', y_label='temperature from the right surface (K)', y_min=0, y_max=1)
    return {'errors': [(int(r['N']), float(r['max_error_vs_continuum'])) for r in errs]}


def sci(x):
    """The page's way of writing: 1.23e-1."""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{x:.2e}')


def CLAIMS(values):
    return [sci(e) for _, e in values['errors']]


if __name__ == '__main__':
    out = ROOT / 'data' / TOPIC
    out.mkdir(parents=True, exist_ok=True)
    build(out)
    print('written', out)
