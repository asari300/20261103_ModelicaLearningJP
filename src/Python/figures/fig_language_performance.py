#!/usr/bin/env python3
"""Language deep dive, performance (S291): the figure of L2-13, drawn from the record data/language-performance/runs.csv (medians of the 3 repeats of the size group).

Standard library only; omc is not run here (src/Modelica/language-experiments/tools/refresh_performance.py makes the record).

    python3 src/Python/figures/fig_language_performance.py        # rewrite the SVG (data/language-performance-fig/)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import performance as P  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'language-performance-fig'            # the SVG (output), checked by scripts/build_figures.py
CHAPTERS = ('book/deep-dive/language/l2-13-performance.md',)
COLORS = {'timeCompile': '#c1121f', 'timeSimulation': '#1f6fb2', 'timeBackend': '#2a9d8f', 'timeFrontend': '#8a5a44'}
NAMES = {'timeCompile': 'C compile', 'timeSimulation': 'run', 'timeBackend': 'backend', 'timeFrontend': 'frontend'}


def build(out):
    rows = P.read_runs()
    sizes = sorted({int(r['N']) for r in P.runs_of(rows, group='size')})
    med = {n: P.repeats(rows, group='size', N=str(n)) for n in sizes}
    series = [{'name': NAMES[k], 'x': sizes, 'y': [med[n][k][0] for n in sizes], 'color': c} for k, c in COLORS.items()]
    svgplot.line_chart(Path(out) / 'l213_stages.svg', series, title='Time of each stage of one simulate against the number of wall layers',
                       desc='Median of 3 repeats of the time of the C compile, the run, the backend and the frontend of omc for a wall of 10, 50, 200 and 800 layers (WallDirect, dassl, tolerance 1e-10).',
                       x_label='number of layers N', y_label='time (s)')
    return {'total_10': med[10]['timeTotal'][0], 'total_800': med[800]['timeTotal'][0]}


def CLAIMS(values):
    """The totals as the page writes them (3 significant digits)."""
    return [f"{values['total_10']:.3g}", f"{values['total_800']:.3g}"]


if __name__ == '__main__':
    out = ROOT / 'data' / TOPIC
    out.mkdir(parents=True, exist_ok=True)
    build(out)
    print('written', out)
