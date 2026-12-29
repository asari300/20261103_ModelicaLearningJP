#!/usr/bin/env python3
"""Language deep dive, comparing results (S283): the figure of L2-12, drawn from the omc record data/language-analysis/compare_rows.csv.

Standard library only; omc is not run here (src/Modelica/language-experiments/analysis/refresh_language_compare.py makes the record).

    python3 src/Python/figures/fig_language_compare.py        # rewrite the SVG (data/language-compare-fig/)
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import analysis as AN  # noqa: E402
import svgplot  # noqa: E402

DATA = ROOT / 'data/language-analysis'
TOPIC = 'language-compare-fig'
CHAPTERS = ('book/deep-dive/language/l2-12-compare-results.md',)
BLUE, RED = '#1f6fb2', '#c1121f'
SHOWN = 2000.0                                  # seconds drawn


def result(key):
    out = {'time': [], 'T': [], 'heater': []}
    with (DATA / 'compare_rows.csv').open(newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['key'] == key:
                out['time'].append(float(r['time']))
                out['T'].append(float(r['T']))
                out['heater'].append(float(r['heater']))
    return out


def build(out):
    ref, coarse = result('ref'), result('coarse')
    fine = [i for i, t in enumerate(ref['time']) if t <= SHOWN]
    sparse = [i for i, t in enumerate(coarse['time']) if t <= SHOWN + 700]
    svgplot.line_chart(Path(out) / 'l212_interp.svg', [
        {'name': 'ref (200 intervals, 232 rows)', 'x': [ref['time'][i] for i in fine], 'y': [ref['T'][i] for i in fine], 'color': BLUE},
        {'name': 'coarse (30 intervals, 62 rows), rows joined by straight lines', 'x': [coarse['time'][i] for i in sparse], 'y': [coarse['T'][i] for i in sparse], 'color': RED, 'dash': '7 4'}],
        title='Two correct results of one thermostat room, read as curves',
        desc='Room temperature of the thermostat for the first 2000 s from a 200-interval run and a 30-interval run; both are accurate to 2e-8 K at their own rows, but the straight lines through the coarse rows leave the curve by up to 3.2e-2 K.',
        x_label='time (s)', y_label='room temperature (degC)')
    c = AN.compare_results(ref, coarse, ['T'], at='both')
    return {'max_difference': c.diff['T'].max}


def CLAIMS(values):
    """The page writes the largest difference as 3.173e-2."""
    return [re.sub(r'e([+-])0*(\d)', r'e\1\2', f"{values['max_difference']:.3e}")]


if __name__ == '__main__':
    out = ROOT / 'data' / TOPIC
    out.mkdir(parents=True, exist_ok=True)
    build(out)
    print('written', out)
