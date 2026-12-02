#!/usr/bin/env python3
"""FluidCircuit: pressure-driven water flow in a straight pipe, stdlib only."""
import csv
import math
from pathlib import Path

import svgplot

TOPIC = 'pipe-flow'
CHAPTERS = ('book/chapters/09-fluid-media.md', 'book/exercises/09.md')
RECORDED = (
    ('14.6', 'doc/reports/STATUS.md', 'S012'),
    ('200000', 'src/Modelica/ModelicaLearningJP/package.mo', 'FluidCircuit'),
    ('100000', 'src/Modelica/ModelicaLearningJP/package.mo', 'FluidCircuit'),
    ('0.05', 'src/Modelica/ModelicaLearningJP/package.mo', 'FluidCircuit'),
    ('10', 'src/Modelica/ModelicaLearningJP/package.mo', 'FluidCircuit'),
)

D = 0.05
L = 10.0
RHO = 995.586
MU = 1.0e-3
EPS = 2.5e-5
DP = 100000.0
AREA = math.pi * D * D / 4.0
RE_LAMINAR = 2300.0


def friction(Re):
    if Re < RE_LAMINAR:
        return 64.0 / Re
    f = 0.02
    for _ in range(60):
        f = (-2.0 * math.log10(EPS / (3.7 * D) + 2.51 / (Re * math.sqrt(f)))) ** -2
    return f


def pressure_drop(mdot):
    v = mdot / (RHO * AREA)
    Re = max(RHO * v * D / MU, 1e-9)
    return friction(Re) * L / D * RHO * v * v / 2.0, Re, v


def solve(target=DP):
    lo, hi = 1e-6, 50.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if pressure_drop(mid)[0] < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def build(out):
    out = Path(out)
    mdot = solve()
    dp, re, v = pressure_drop(mdot)
    flow = ([0.01 * i for i in range(1, 10)]
            + [0.1 * i for i in range(1, 201)])
    rows = []
    for m in flow:
        p, r, _ = pressure_drop(m)
        rows.append((f'{m:.2f}', f'{p:.1f}', f'{r:.0f}', f'{friction(r):.6f}'))
    with (out / 'pressure_flow.csv').open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(('flow_kg_s', 'pressure_drop_pa', 'reynolds', 'friction_factor'))
        writer.writerows(rows)

    y = [pressure_drop(m)[0] for m in flow]
    svgplot.line_chart(
        out / 'pressure_flow.svg',
        [
            {'name': 'Darcy-Weisbach', 'x': flow, 'y': y},
            {'name': 'CI 14.6', 'x': [14.6], 'y': [DP], 'kind': 'scatter', 'color': '#2a9d8f'},
            {'name': 'operating point', 'x': [mdot, mdot], 'y': [0.0, DP]},
        ],
        title='FluidCircuit: pressure drop vs mass flow',
        desc='Water in a 10 m, 50 mm pipe; the vertical line meets the 100 kPa boundary difference at 14.62 kg/s; the point is the CI value 14.6 kg/s.',
        x_label='mass flow (kg/s)', y_label='pressure drop (Pa)',
        y_min=0.0, y_max=200000.0,
        hlines=((DP, 'boundary dP', '7 4'),))
    return {
        'mdot_kg_s': f'{mdot:.2f}',
        'reynolds': f'{re:.0f}',
        'friction': f'{friction(re):.4f}',
        'velocity_m_s': f'{v:.2f}',
        'dp_pa': f'{dp:.0f}',
    }


def CLAIMS(values):
    return ['14.6', '14.62', '14.6235', values['mdot_kg_s'], '200000', '100000',
            '0.05', '10', '2.5e-5', '372354', '372385', values['reynolds'],
            values['friction'], values['velocity_m_s'], '957', '3.87', '8.12', '8.37', '0.342']


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
