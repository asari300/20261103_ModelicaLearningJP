#!/usr/bin/env python3
"""Chapters 03, 08, 09, 10: results of the course's own Modelica models, run with a local omc (S112).

The inputs are the CSVs in data/modelica-results/ written by src/Modelica/refresh_modelica_results.py
(OpenModelica 1.27.2, MSL 4.1.0, same conditions as src/Modelica/verify.mos).  This module never calls omc:
it copies the committed CSVs, compares them with the values the CI openmodelica job recorded (STATUS.md,
chapter 08 quoting run 42459071712, chapter 04 quoting run 46891730483, FluidCircuit from the log of run 48304977822) and draws the figures.
build() raises when a local value does not agree with the CI record, so a figure is only made for values that agree.
"""
import csv
import json
import math
import re
import shutil
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Modelica'))
import fig_pipe_flow  # noqa: E402
import fig_room_control as room  # noqa: E402
from verify_results import ANALYTIC, PAIRS, TOL  # noqa: E402

TOPIC = 'modelica-results'
SOURCE = ROOT / 'data' / TOPIC
CHAPTERS = ('book/chapters/03-language.md', 'book/chapters/08-basic-models.md',
            'book/chapters/09-fluid-media.md', 'book/chapters/10-building-thermal.md')
# CI records, copied (run ID or session): STATUS.md prints 2 significant digits, chapter 08 quotes the 3-digit values of the log
RECORDED = (
    ('2.7e-6', 'doc/reports/STATUS.md', 'S012'),
    ('1.2e-5', 'doc/reports/STATUS.md', 'S012'),
    ('3.6e-4', 'doc/reports/STATUS.md', 'S012'),
    ('6e-16', 'doc/reports/STATUS.md', 'S012'),
    ('4e-4', 'doc/reports/STATUS.md', 'S012'),
    ('1.19e-5', 'book/chapters/08-basic-models.md', 'run 42459071712'),
    ('3.58e-4', 'book/chapters/08-basic-models.md', 'run 42459071712'),
    ('6.11e-16', 'book/chapters/08-basic-models.md', 'run 42459071712'),
    ('3.99e-4', 'book/chapters/08-basic-models.md', 'run 42459071712'),
    ('127', 'doc/reports/STATUS.md', 'S012'),
    ('292.650', 'doc/reports/STATUS.md', 'S012'),
    ('293.650', 'doc/reports/STATUS.md', 'S012'),
    ('14.6', 'doc/reports/STATUS.md', 'S012'),
    ('23', 'book/chapters/04-acausal.md', 'run 46891730483'),
    ('72', 'doc/research/omc-behaviour-2026-12-10.md', 'run 48304977822'),
    ('14.62', 'doc/research/omc-behaviour-2026-12-10.md', 'run 48304977822'),
)

# the CI record: (value as the record prints it, number of significant digits of the print)
CI_ANALYTIC = {('RC', 'v'): ('2.7e-6', 2), ('SpringMass', 'x'): ('1.19e-5', 3), ('HeatCapacity', 'T'): ('3.58e-4', 3)}
CI_PAIRS = {'RCComponents': ('0', 1), 'SpringMassComponents': ('6.11e-16', 3), 'HeatCapacityComponents': ('3.99e-4', 3)}
CI_COUNTS = {'RC': 1, 'SpringMass': 2, 'HeatCapacity': 1, 'RoomControl': 2, 'FluidCircuit': 72,
             'RCComponents': 23, 'SpringMassComponents': 23, 'HeatCapacityComponents': 12}
CI_FLOW = 14.62       # kg/s, the log of run 48304977822 prints 4 significant digits (STATUS.md rounds to 14.6)
CI_SWITCHES = 127
BAND = (292.650, 293.650)


def read(name):
    with (SOURCE / name).open(newline='') as f:
        rows = list(csv.DictReader(f))
    return {k: [float(r[k]) for r in rows] for k in rows[0]}


def same_print(value, shown, digits):
    """True when value printed with `digits` significant digits equals the CI print."""
    if float(shown) == 0.0:
        return value == 0.0
    return float(f'{value:.{digits}g}') == float(shown)


def fraction(value):
    """3 significant digits, written as in the chapters (2.72e-6, not 2.72e-06)."""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', f'{value:.3g}')


def build(out):
    out = Path(out)
    source = SOURCE
    prov = json.loads((source / 'provenance.json').read_text(encoding='utf-8'))
    for path in sorted(source.glob('*.csv')) + [source / 'provenance.json']:
        if path.parent != out:
            shutil.copyfile(path, out / path.name)
    data = {m: read(f'{m}.csv') for m in prov['models']}
    problems, rows = [], []

    # 1. checkModel counts against the CI print
    counts = {r['model']: (int(r['equations']), int(r['variables'])) for r in csv.DictReader((source / 'counts.csv').read_text().splitlines())}
    for model, n in CI_COUNTS.items():
        rows.append((f'checkModel {model}', f'{n}/{n}', f'{counts[model][0]}/{counts[model][1]}', 'equal', 'agree' if counts[model] == (n, n) else 'DIFFER'))
        if counts[model] != (n, n):
            problems.append(f'checkModel {model}')

    # 2. analytic solutions and equation/component pairs
    errors = {}
    for (model, var), f in ANALYTIC.items():
        d = data[model]
        err = max(abs(v - f(t)) for t, v in zip(d['time'], d[var]))
        errors[model] = err
        shown, digits = CI_ANALYTIC[(model, var)]
        ok = same_print(err, shown, digits) and err <= TOL[model]
        rows.append((f'{model}.{var} vs analytic', shown, f'{err:.3g}', f'<= {TOL[model]:g}', 'agree' if ok else 'DIFFER'))
        if not ok:
            problems.append(f'{model}.{var}')
    for comp, cvar, eq, evar, tol in PAIRS:
        a, b = data[comp], data[eq]
        err = max(abs(x - y) for x, y in zip(a[cvar], b[evar]))
        errors[comp] = err
        shown, digits = CI_PAIRS[comp]
        ok = same_print(err, shown, digits) and err <= tol
        rows.append((f'{comp}.{cvar} vs {eq}.{evar}', shown, f'{err:.3g}', f'<= {tol:g}', 'agree' if ok else 'DIFFER'))
        if not ok:
            problems.append(comp)

    # 3. RoomControl: band after 10000 s and the number of heater switches
    rc = data['RoomControl']
    late = [T for t, T in zip(rc['time'], rc['T']) if t >= 10000]
    switches = sum(1 for a, b in zip(rc['heater'], rc['heater'][1:]) if a != b)
    in_band = f'{min(late):.3f}' == f'{BAND[0]:.3f}' and f'{max(late):.3f}' == f'{BAND[1]:.3f}'
    rows.append(('RoomControl switches', str(CI_SWITCHES), str(switches), 'equal', 'agree' if switches == CI_SWITCHES else 'DIFFER'))
    rows.append(('RoomControl T after 10000 s', f'{BAND[0]:.3f} to {BAND[1]:.3f} K', f'{min(late):.3f} to {max(late):.3f} K', '3 decimals', 'agree' if in_band else 'DIFFER'))
    if switches != CI_SWITCHES or not in_band:
        problems.append('RoomControl')

    # 4. FluidCircuit: the CI log prints 14.62
    fl = data['FluidCircuit']['pipe.port_a.m_flow']
    flow = fl[-1]
    py = fig_pipe_flow.solve()
    steady = max(fl) - min(fl) < 1e-9
    ok = round(flow, 2) == CI_FLOW and steady
    rows.append(('FluidCircuit m_flow', f'{CI_FLOW}', f'{flow:.4f}', 'same at 0.01 kg/s', 'agree' if ok else 'DIFFER'))
    if not ok:
        problems.append('FluidCircuit')
    if problems:
        raise AssertionError('local omc results differ from the CI record: ' + ', '.join(problems))

    with (out / 'comparison.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('item', 'ci_record', 'local', 'tolerance', 'result'))
        w.writerows(rows)

    # figures
    t3 = data['RC']['time']
    svgplot.line_chart(
        out / 'rc_omc.svg',
        [{'name': 'RC (omc)', 'x': t3, 'y': data['RC']['v']},
         {'name': 'RCComponents (omc)', 'x': t3, 'y': data['RCComponents']['capacitor.v'], 'dash': '7 4'},
         {'name': '1 - exp(-t)', 'x': t3, 'y': [1 - math.exp(-t) for t in t3], 'dash': '2 3'}],
        title='RC and RCComponents run with OpenModelica',
        desc=f'Capacitor voltage of ModelicaLearningJP.RC (equations) and RCComponents (MSL parts) for 5 s, run with OpenModelica 1.27.2 and MSL 4.1.0 on the local machine, and the analytic solution 1 - exp(-t). The three curves coincide: the largest difference from the analytic solution is {errors["RC"]:.3g} V and RCComponents equals RC.',
        x_label='time (s)', y_label='capacitor voltage (V)', y_min=0.0, y_max=1.0)

    ts, th = data['SpringMass']['time'], data['HeatCapacity']['time']
    limit = 1e-3
    svgplot.line_chart(
        out / 'error_vs_limit.svg',
        [{'name': 'SpringMass x (m)', 'x': [t / 20.0 for t in ts], 'y': [abs(v - ANALYTIC[('SpringMass', 'x')](t)) / limit for t, v in zip(ts, data['SpringMass']['x'])]},
         {'name': 'HeatCapacity T (K)', 'x': [t / 600.0 for t in th], 'y': [abs(v - ANALYTIC[('HeatCapacity', 'T')](t)) / limit for t, v in zip(th, data['HeatCapacity']['T'])]}],
        title='OpenModelica error against the analytic solution, as a fraction of the CI limit',
        desc=f'Absolute difference between the OpenModelica result and the analytic solution divided by the CI limit of 1e-3 (m for SpringMass, stop time 20 s; K for HeatCapacity, stop time 600 s; the horizontal axis is time divided by the stop time). The largest values are {errors["SpringMass"]:.3g} m and {errors["HeatCapacity"]:.3g} K, the same as the CI record, far below the limit 1.',
        x_label='time / stop time (-)', y_label='error / 1e-3 (-)', y_min=0.0, y_max=1.0,
        hlines=((1.0, 'CI limit 1e-3', '4 3', 12),))

    py_flow = py
    svgplot.line_chart(
        out / 'flow_omc.svg',
        [{'name': 'FluidCircuit (omc)', 'x': data['FluidCircuit']['time'], 'y': fl}],
        title='FluidCircuit mass flow run with OpenModelica',
        desc=f'Mass flow through the pipe of ModelicaLearningJP.FluidCircuit for 10 s, run with OpenModelica 1.27.2 and MSL 4.1.0 on the local machine: {flow:.4f} kg/s from the first sample on, against the Python value {py_flow:.4f} kg/s (chapter 09) and the CI record {CI_FLOW} kg/s.',
        x_label='time (s)', y_label='mass flow (kg/s)', y_min=14.55, y_max=14.65,
        hlines=((py_flow, f'Python {py_flow:.4f}', '4 3', 12), (CI_FLOW, 'CI 14.62', '2 3', -6)))

    segs = room.segments()
    diff = [T - room.at(segs, t)[0] for t, T in zip(rc['time'], rc['T'])]
    big = max(abs(d) for d in diff)
    svgplot.line_chart(
        out / 'room_omc_minus_exact.svg',
        [{'name': 'omc - exact (K)', 'x': rc['time'], 'y': diff}],
        title='RoomControl: OpenModelica minus the exact solution over 24 h',
        desc=f'Difference between the room temperature of OpenModelica (ModelicaLearningJP.RoomControl, 86400 s, output every 172.8 s) and the exact solution between events used in chapter 10. The largest absolute difference is {big:.3g} K, and the thermostat switches {switches} times as in the CI record.',
        x_label='time (s)', y_label='omc - exact (K)')
    exact_switches = len(segs) - 1

    readme = [
        '# data/modelica-results',
        '',
        'Results of the course\'s own Modelica models (src/Modelica/ModelicaLearningJP/package.mo), run on the local machine.',
        '',
        f'- OpenModelica: {prov["omc"]}; Modelica Standard Library {prov["msl"]}; run on {prov["date"]} (local, not CI).',
        '- How the CSVs are made: `python3 src/Modelica/refresh_modelica_results.py` from the repository root. It runs `checkModel` and `simulate` (500 intervals, csv) for the 8 models with the same stop times as src/Modelica/verify.mos, applies the CI check src/Modelica/verify_results.check, and writes one CSV per model (time and the plotted columns, strings as omc wrote them), counts.csv and provenance.json.',
        '- The figures are drawn from these committed CSVs by src/Python/figures/fig_modelica_results.py, which does not call omc and so runs in CI core. `python3 scripts/build_figures.py --check` compares them byte for byte.',
        '- comparison.csv lists every value that is compared with the CI openmodelica job record. build() stops with an error when one of them differs, so a value that disagrees is not published.',
        '- Not run here: the FMU exports of verify.mos (ThermalPlant, CVODE).',
        '',
    ]
    (out / 'README.md').write_text('\n'.join(readme), encoding='utf-8')

    return {
        'rc_err': fraction(errors['RC']), 'spring_err': fraction(errors['SpringMass']), 'heat_err': fraction(errors['HeatCapacity'] * 1e4) + 'e-4',
        'pair_spring': fraction(errors['SpringMassComponents']), 'pair_heat': fraction(errors['HeatCapacityComponents'] * 1e4) + 'e-4',
        'switches': str(switches), 'exact_switches': str(exact_switches),
        'room_max_diff': f'{big:.3g}', 'flow': f'{flow:.4f}', 'py_flow': f'{py_flow:.4f}',
        'flow_gap': f'{abs(flow - py_flow):.4f}', 'flow_gap_pct': f'{abs(flow - py_flow) / py_flow * 100:.3f}',
        'rows': str(len(rows)), 'agree': str(sum(1 for r in rows if r[-1] == 'agree')),
        'fluid_counts': f'{counts["FluidCircuit"][0]}',
        'omc': prov['omc'], 'msl': prov['msl'], 'date': prov['date'],
        'spring_frac': f'{errors["SpringMass"] / limit:.3g}', 'heat_frac': f'{errors["HeatCapacity"] / limit:.3g}',
    }


def CLAIMS(values):
    v = values
    return [v[k] for k in ('rc_err', 'spring_err', 'heat_err', 'spring_frac', 'heat_frac', 'switches', 'flow',
                           'py_flow', 'room_max_diff', 'date')]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
