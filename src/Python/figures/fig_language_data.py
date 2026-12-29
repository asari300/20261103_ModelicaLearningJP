#!/usr/bin/env python3
"""Language deep dive, data (S280): the two figures of L1-7 and L2-11, drawn from the omc record data/language-data/.

Standard library only; omc is not run here (src/Modelica/language-experiments/data/refresh_language_data.py makes the record).

    python3 src/Python/figures/fig_language_data.py        # rewrite the SVGs (data/language-data-fig/)
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgplot  # noqa: E402

DATA = ROOT / 'data/language-data'            # the omc record (input)
TOPIC = 'language-data-fig'                   # the SVGs (output), checked by scripts/build_figures.py
CHAPTERS = ('book/deep-dive/language/l1-7-result-files.md', 'book/deep-dive/language/l2-11-time-tables.md')
RED, BLUE, GREEN, BROWN = '#c1121f', '#1f6fb2', '#2a9d8f', '#8a5a44'


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def build(out):
    out = Path(out)
    th = rows('thermo_rows.csv')
    pairs = rows('thermo_pairs.csv')
    first = {int(p['row_first']) for p in pairs}
    second = {int(p['row_second']) for p in pairs}
    both = sorted(first | second)
    t = [float(r['time_s']) for r in th]
    T = [float(r['T']) for r in th]
    svgplot.line_chart(out / 'l17_thermo.svg', [
        {'name': 'T, every row of the mat file', 'x': t, 'y': T, 'color': BLUE},
        {'name': 'rows that share their time with another row', 'x': [t[i] for i in both], 'y': [T[i] for i in both], 'color': RED, 'kind': 'scatter'}],
        title='Thermostat room read from the MATv4 result file',
        desc='Room temperature of the thermostat model for 20000 s, all 232 rows of the result file; the red points are the rows written at the time of an event (the same time appears twice).',
        x_label='time (s)', y_label='room temperature (degC)')
    tb = rows('tables_rows.csv')
    x = [float(r['time_s']) / 3600 for r in tb]
    svgplot.line_chart(out / 'l211_tables.svg', [
        {'name': 'T, linear segments', 'x': x, 'y': [float(r['T_linear']) for r in tb], 'color': BLUE},
        {'name': 'T, constant segments', 'x': x, 'y': [float(r['T_constant']) for r in tb], 'color': RED},
        {'name': 'T, smooth (ContinuousDerivative)', 'x': x, 'y': [float(r['T_smooth']) for r in tb], 'color': GREEN},
        {'name': 'Tout, linear segments', 'x': x, 'y': [float(r['Tout_linear']) for r in tb], 'color': BROWN, 'dash': '7 4'}],
        title='Room that reads the same table in three ways',
        desc='Room temperature for 5 hours when the outside temperature and the heater power come from one six-row table read by linear segments, constant segments and a smooth interpolation; the dashed line is the outside temperature of the linear reading.',
        x_label='time (h)', y_label='temperature (degC)')
    tab = {r['key']: r for r in rows('tables.csv')}
    return {'rows': len(th), 'linear_error': float(tab['linear']['max_T_error_all_rows']), 'constant_error': float(tab['constant']['max_T_error_all_rows'])}


def sci(x):
    """The page's way of writing: 4.4e-9."""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{x:.1e}')


def CLAIMS(values):
    return [sci(values['linear_error']), sci(values['constant_error'])]


if __name__ == '__main__':
    out = ROOT / 'data' / TOPIC
    out.mkdir(parents=True, exist_ok=True)
    build(out)
    print('written', out)
