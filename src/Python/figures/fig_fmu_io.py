#!/usr/bin/env python3
"""Chapter 22: what a Python caller reads from an FMU, writes into it, and gets back.

No FMU is run here and FMPy is not imported (the module uses the standard library only).  It reads

  * src/C/thermal-fmu/modelDescription.xml           the roles (causality) and start values of the thermal FMU
  * data/fmi/feedthrough_{input,result}.csv           the record of the official Feedthrough FMU run by FMPy (read only)
  * src/Python/controls/{fmu_bridge,thermal_closed_loop}.py   the order of the FMI 2 calls (text only)

and checks that the numbers the chapter quotes follow from them: the output of a direct feedthrough FMU lags the
input by one communication step, a missing input keeps its start value, and the call order in the code is the one the
chapter lists.  The record of a missing input (a preCICE run in CI, S018) is compared with the steady state that the
same formula gives for TEnv = 0 K and TEnv = 293.15 K.
"""
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]

TOPIC = 'fmu-io'
CHAPTERS = ('book/chapters/22-python-fmu.md', 'book/exercises/22-python-fmu.md')
RECORDED = (
    ('0.004000000000000059', 'doc/reports/integration-validation.md', '2026-11-05'),
    ('248.458333', 'doc/sessions/S018-precice-modelica/解説書.md', 'run 42461476413'),
    ('297.316666667', 'doc/reports/STATUS.md', 'run 42457940336'),
    ('5.68e-14', 'doc/reports/STATUS.md', 'run 42461793763'),
    ('FMI: PASS=9', 'log/work/2026-12-02-s077-book-p9-ch22.md', 'run 46887221268'),
    ('Warning: missing input for variable "Int32_input"', 'log/work/2026-12-02-s077-book-p9-ch22.md', 'run 46887221268'),
    ('0.96', 'doc/reports/STATUS.md', 'run 42459071712'),
)

XML = ROOT / 'src/C/thermal-fmu/modelDescription.xml'
INPUT_CSV = ROOT / 'data/fmi/feedthrough_input.csv'
RESULT_CSV = ROOT / 'data/fmi/feedthrough_result.csv'
BRIDGE = ROOT / 'src/Python/controls/fmu_bridge.py'
LOOP = ROOT / 'src/Python/controls/thermal_closed_loop.py'
ORDER = ('instantiate', 'setupExperiment', 'enterInitializationMode', 'exitInitializationMode', 'doStep', 'terminate', 'freeInstance')

# the preCICE example (src/Python/precice/README.md): C 10 W/K to the environment, heater K 50 W/K towards Tset
G, K_HEATER, T_SET, T_ENV = 10.0, 50.0, 298.15, 293.15
SHOWN = 11            # rows 0 to 10 of the record (0 to 0.04 s) go into the figure
TOL = 1e-12           # the tolerance of tests/test_integration_fmu_runner.py


def read_description():
    """Name -> (valueReference, causality, variability, unit, start) of the C thermal FMU, in file order."""
    rows = {}
    for var in ET.parse(XML).getroot().iter('ScalarVariable'):
        real = var.find('Real')
        rows[var.get('name')] = (var.get('valueReference'), var.get('causality'), var.get('variability'), real.get('unit'), real.get('start'))
    return rows


def call_order(path):
    """Position of each call in the source text (the first one that is a real call of the FMU object)."""
    text = path.read_text(encoding='utf-8')
    pos = {name: m.start() for name in ORDER if (m := re.search(rf'fmu\.{name}\(', text))}
    if set(pos) != set(ORDER) or [pos[n] for n in ORDER] != sorted(pos.values()):
        raise AssertionError(f'{path.name}: the FMI 2 calls are not in the order {ORDER}')
    return text, pos


def steady(t_env):
    """Steady room temperature with the proportional heater: (G TEnv + K Tset) / (G + K)."""
    return (G * t_env + K_HEATER * T_SET) / (G + K_HEATER)


def build(out):
    out = Path(out)

    # 1. the roles and start values the caller reads from modelDescription.xml
    desc = read_description()
    expected = {'TEnv': ('input', 'K', '293.15'), 'Q': ('input', 'W', '0'), 'T': ('output', 'K', '293.15'),
                'C': ('parameter', 'J/K', '1000'), 'G': ('parameter', 'W/K', '10')}
    for name, (causality, unit, start) in expected.items():
        got = desc[name]
        if (got[1], got[3], got[4]) != (causality, unit, start):
            raise AssertionError(f'{name}: {got} is not {expected[name]}')
    if desc['C'][2] != 'fixed' or desc['G'][2] != 'fixed':
        raise AssertionError('C and G must be fixed parameters')

    # 2. the order of the calls in the two callers of the repository
    text_bridge, pos_bridge = call_order(BRIDGE)
    text_loop, pos_loop = call_order(LOOP)
    first_set_loop = text_loop.index('fmu.setReal(')
    if not pos_loop['instantiate'] < first_set_loop < pos_loop['setupExperiment']:
        raise AssertionError('thermal_closed_loop: C, G and the initial value are set between instantiate and setupExperiment')
    if not pos_bridge['exitInitializationMode'] < text_bridge.index('fmu.setReal(') < pos_bridge['doStep'] < text_bridge.index('fmu.getReal('):
        raise AssertionError('fmu_bridge: set the input after initialization, then doStep, then get the output')

    # 3. the Feedthrough record: u(t) = t, y recorded after each step
    with INPUT_CSV.open(newline='') as f:
        knots = [(float(r['time']), float(r['Float64_continuous_input'])) for r in csv.DictReader(f)]
    if knots != [(0.0, 0.0), (1.0, 1.0), (2.0, 2.0)]:
        raise AssertionError('the input is not u(t) = t at 0, 1 and 2 s')
    with RESULT_CSV.open(newline='') as f:
        rec = [(float(r['time']), float(r['Float64_continuous_output'])) for r in csv.DictReader(f)]
    n = len(rec)
    h = rec[1][0] - rec[0][0]
    if n != 501 or abs(h - 0.004) > TOL or abs(rec[-1][0] - 2.0) > TOL or any(abs(b[0] - a[0] - h) > TOL for a, b in zip(rec, rec[1:])):
        raise AssertionError('the record is not 501 rows of 0.004 s up to 2 s')
    # FMPy sets u(t_n) at the start of the step and records y after reaching t_(n+1): y(t_(n+1)) = u(t_n) = t_n
    if abs(rec[0][1]) > TOL or any(abs(cur[1] - prev[0]) > TOL for prev, cur in zip(rec, rec[1:])):
        raise AssertionError('the output is not the input of the previous communication point')
    lag = max(abs(y - t) for t, y in rec)
    if abs(lag - h) > TOL:
        raise AssertionError('the largest difference to the input is not one step')

    with (out / 'fmu_io_delay.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('time_s', 'input_u', 'output_y', 'input_at_previous_point'))
        for k, (t, y) in enumerate(rec[:SHOWN]):
            w.writerow((f'{t:.3f}', f'{t:.3f}', f'{y:.3f}', f'{rec[k - 1][0]:.3f}' if k else '0.000'))
    ts = [t for t, _ in rec[:SHOWN]]
    svgplot.line_chart(
        out / 'fmu_io_delay.svg',
        [{'name': 'input u(t) = t', 'x': ts, 'y': ts},
         {'name': 'output y recorded by FMPy', 'x': ts, 'y': [y for _, y in rec[:SHOWN]], 'kind': 'scatter'}],
        title='Feedthrough FMU: the output lags the input by one step',
        desc='Official Feedthrough FMU run by FMPy, first 0.04 s of a 2 s record with 0.004 s steps. The input is u(t) = t. Each recorded output is the input of the previous communication point, so the points lie one step (0.004) below the line.',
        x_label='time (s)', y_label='value (dimensionless)', y_min=0.0)

    # 4. a missing input keeps its start value: the steady state of the preCICE example
    right, wrong = steady(T_ENV), steady(0.0)
    if f'{right:.6f}' != '297.316667' or f'{wrong:.6f}' != '248.458333':
        raise AssertionError('the steady states do not match the record of S010 and S018')

    # 5. the same slip with the thermal FMU alone: Q is not written, so its start value 0 W is used
    q_written, c_g = 100.0, float(desc['G'][4])
    t_written = T_ENV + q_written / c_g
    t_unwritten = T_ENV + 0.0 / c_g
    return {
        'rows': str(n), 'steps': str(n - 1), 'h': f'{h:.3f}', 'y_0012': f'{rec[3][1]:.3f}', 'y_0008': f'{rec[2][1]:.3f}',
        't_last': f'{rec[-1][0]:.0f}', 'y_last': f'{rec[-1][1]:.3f}', 'lag': f'{lag:.3f}',
        'start_tenv': desc['TEnv'][4], 'start_q': desc['Q'][4], 'start_c': desc['C'][4], 'start_g': desc['G'][4],
        'right': f'{right:.6f}', 'wrong': f'{wrong:.6f}', 'gap': f'{right - wrong:.1f}', 'gap_6': f'{right - wrong:.6f}',
        't_written': f'{t_written:.2f}', 't_unwritten': f'{t_unwritten:.2f}', 'q_gap': f'{t_written - t_unwritten:.0f}',
        'order': ' > '.join(ORDER),
    }


def CLAIMS(values):
    v = values
    return [v[k] for k in (
        'rows', 'steps', 'h', 'y_0012', 'y_0008', 'y_last', 'lag', 'start_tenv', 'start_q', 'start_c', 'start_g',
        'right', 'wrong', 'gap', 't_written', 't_unwritten', 'q_gap')]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
