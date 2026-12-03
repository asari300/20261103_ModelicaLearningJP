#!/usr/bin/env python3
"""Heat transport Q = m_dot*cp*dT and the transport delay of a water pipe (chapter 11), stdlib only.

The pipe is the one of chapter 9 (src/Python/figures/fig_pipe_flow.py, read only): L = 10 m, D = 0.05 m, water with
rho = 995.586 kg/m3, and the operating point m_dot = 14.62 kg/s.  Everything here is plain arithmetic on top of it:
mass flow -> heat flow, mass flow -> delay tau = rho*A*L/m_dot, and the outlet temperature after an inlet step for a plug
flow and for n completely mixed volumes in series.  Each figure has its own function (outlet_step_figure, delay_figure) so
that chapters 12 and 13 can add one in the same way.
Buildings.Examples.SimpleHouse is not run here: its CI values are copied into RECORDED and only combined with arithmetic
(house_values).  This is a Python calculation of the same formulas, not a Modelica result.
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fig_pipe_flow as pipe  # noqa: E402

TOPIC = 'pipe-heat-transport'
CHAPTERS = ('book/chapters/11-buildings.md', 'book/exercises/11-buildings.md',
            'book/chapters/12-ibpsa.md', 'book/exercises/12-ibpsa.md')
# Buildings v12.1.0 Examples.SimpleHouse, OpenModelica 1.27.2, one day (S025, CI run 42466555449)
RUN = '42466555449'
RECORDED = (('1.403e7', 'doc/reports/STATUS.md', RUN),    # C*dT of the wall [J]
            ('1.405e7', 'doc/reports/STATUS.md', RUN),    # integral of the port heat flow [J]
            ('5.10e7', 'doc/reports/STATUS.md', RUN),     # heat given by the radiator [J]
            ('5.17e7', 'doc/reports/STATUS.md', RUN),     # heat put in by the heater [J]
            ('19.84', 'doc/reports/STATUS.md', RUN),      # lowest zone temperature [C]
            ('22.00', 'doc/reports/STATUS.md', RUN),      # highest zone temperature [C]
            ('1247', 'src/Modelica/external/README.md', RUN),   # equations (and variables) after checkModel
            ('85', 'src/Modelica/external/README.md', RUN))     # heater on-time [%]

CP = 4184.0               # J/(kg K): ConstantPropertyLiquidWater, MSL Media/Water/package.mo:50, same in v4.0.0 and v4.1.0 (Buildings.Media.Water extends it)
CP_SIZING = 4200.0        # J/(kg K): the constant in SimpleHouse mWat_flow_nominal = QHea_flow_nominal/10/4200
Q_HOUSE = 700.0           # W, SimpleHouse QHea_flow_nominal
DT_RADIATOR = 10.0        # K, SimpleHouse T_a_nominal 50 C - T_b_nominal 40 C
M_HOUSE = Q_HOUSE / DT_RADIATOR / CP_SIZING   # kg/s, the nominal water flow of SimpleHouse
C_WALL = 10 * 100 * 0.05 * 1000 * 1000        # J/K, SimpleHouse walCap.C (AWall = 100 m2); same constant as verify_buildings.py
E_WALL, E_RAD, E_HEAT = 1.403e7, 5.10e7, 5.17e7   # J, recorded above
DAY = 86400.0             # s
ON_FRACTION_RECORDED = 0.85
FLOWS_EXTRA = (1.0, 0.1)  # kg/s, table rows between the chapter 9 point and the SimpleHouse flow
T_IN = (20.0, 30.0)       # inlet temperature before and after the step [C]  (dT = 10 K)
MIXED_N = (1, 5)          # numbers of mixed volumes drawn in the figure
STEP_STOP = 6.0           # s, length of the step-response figure
DELAY_FLOWS = [0.5 + 0.1 * i for i in range(196)]   # kg/s, 0.5 ... 20.0


def heat_flow(m_dot, d_t, cp=CP):
    """Q = m_dot*cp*dT in W (kg/s * J/(kg K) * K)."""
    return m_dot * cp * d_t


def pipe_mass(length=None, diameter=None):
    """Water held by the pipe, rho*A*L in kg."""
    length = pipe.L if length is None else length
    diameter = pipe.D if diameter is None else diameter
    return pipe.RHO * math.pi * diameter ** 2 / 4.0 * length


def delay(m_dot, length=None, diameter=None):
    """Transport delay tau = rho*A*L/m_dot in s (the time one water mass takes to pass)."""
    return pipe_mass(length, diameter) / m_dot


def mixed_step(t, tau, n):
    """Outlet rise (0..1) after an inlet step, n completely mixed volumes in series with total delay tau.

    Each volume has time constant tau/n; the step response is the Erlang distribution function
    1 - exp(-x)*sum_{k<n} x^k/k! with x = n*t/tau.  n = 1 is 1 - exp(-t/tau).
    """
    if t <= 0.0:
        return 0.0
    x = n * t / tau
    return 1.0 - math.exp(-x) * sum(x ** k / math.factorial(k) for k in range(n))


def plug_step(t, tau):
    """Plug flow: the step arrives unchanged after tau."""
    return 1.0 if t >= tau else 0.0


def fmt(x, digits=4):
    """Significant digits, e.g. 1.337, 19.55, 195.5, 1173."""
    return f'{x:.{digits}g}'


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def check_constants():
    """The pipe, the water and the formulas must be the ones of chapter 9 and of the SimpleHouse source."""
    if (pipe.D, pipe.L, pipe.RHO) != (0.05, 10.0, 995.586):
        raise AssertionError('pipe constants differ from chapter 9')
    m = pipe.solve()
    _, _, v = pipe.pressure_drop(m)
    if abs(delay(m) - pipe.L / v) > 1e-9 * pipe.L / v:
        raise AssertionError('rho*A*L/m_dot differs from L/v')
    if abs(heat_flow(M_HOUSE, DT_RADIATOR, CP_SIZING) - Q_HOUSE) > 1e-9:
        raise AssertionError('SimpleHouse sizing does not give 700 W')
    # any number of mixed volumes has the mean residence time tau: the area above the step response is tau
    tau, dt = delay(m), 0.002
    for n in (1, 5, 20):
        area = sum(1.0 - mixed_step((i + 0.5) * dt, tau, n) for i in range(int(40 * tau / dt))) * dt
        if abs(area - tau) > 2e-3 * tau:
            raise AssertionError(f'mean residence time of {n} volumes is {area}, not {tau}')
    return m


def outlet_step_figure(out):
    """Figure 1: outlet temperature after a 10 K inlet step at the chapter 9 operating point."""
    out = Path(out)
    m = check_constants()
    tau = delay(m)
    grid = [0.05 * i for i in range(int(round(STEP_STOP / 0.05)) + 1)]
    lo, hi = T_IN
    rows = [(f'{t:.2f}', f'{lo + (hi - lo) * plug_step(t, tau):.3f}',
             *(f'{lo + (hi - lo) * mixed_step(t, tau, n):.3f}' for n in MIXED_N)) for t in grid]
    write_csv(out / 'outlet_step.csv', ('time_s', 'plug_flow_c') + tuple(f'mixed_{n}_c' for n in MIXED_N), rows)
    series = [{'name': 'plug flow (delay only)', 'x': [0.0, tau, STEP_STOP], 'y': [lo, hi, hi], 'kind': 'step', 'color': '#1f6fb2'},
              {'name': '1 mixed volume', 'x': grid, 'y': [lo + (hi - lo) * mixed_step(t, tau, 1) for t in grid],
               'color': '#c1121f', 'dash': '7 4'},
              {'name': '5 mixed volumes', 'x': grid, 'y': [lo + (hi - lo) * mixed_step(t, tau, 5) for t in grid],
               'color': '#2a9d8f', 'dash': '2 3'}]
    svgplot.line_chart(
        out / 'outlet_step.svg', series,
        title='Pipe outlet temperature after a 10 K inlet step',
        desc='Water at 14.62 kg/s in a 10 m, 50 mm pipe, inlet 20 C to 30 C at t = 0. Plug flow gives the same step delayed by 1.337 s; one mixed volume gives a first order curve with time constant 1.337 s; five volumes in series lie between them.',
        x_label='time (s)', y_label='outlet temperature (C)', x_min=0.0, x_max=STEP_STOP, y_min=lo, y_max=hi)
    at_tau = {n: mixed_step(tau, tau, n) for n in (1, 5, 20)}
    # S099: chapter 12 compares waveforms at t = tau only; the largest gap over all times is much bigger
    gap_max = max(abs(mixed_step(i * tau / 1000, tau, 1) - mixed_step(i * tau / 1000, tau, 5)) for i in range(1, 6000))
    gap_tau = round(at_tau[1], 3) - round(at_tau[5], 3)    # the difference of the two printed values, as the exercise computes it
    assert f'{gap_tau:.3f}' == '0.072' and f'{gap_max:.3f}' == '0.285', (gap_tau, gap_max)
    return {
        'gap_tau': f'{gap_tau:.3f}',
        'gap_max': f'{gap_max:.3f}',
        'mdot': f'{m:.2f}',
        'tau_pipe': fmt(tau),
        'mixed_1_at_tau': f'{at_tau[1]:.3f}',
        'mixed_5_at_tau': f'{at_tau[5]:.3f}',
        'mixed_20_at_tau': f'{at_tau[20]:.3f}',
        'rise90_1': f'{tau * math.log(10.0):.2f}',
    }


def delay_figure(out):
    """Figure 2 and the flow table: delay and heat flow against the mass flow in the chapter 9 pipe."""
    out = Path(out)
    m = pipe.solve()
    flows = (m, *FLOWS_EXTRA, M_HOUSE)
    rows, shown = [], {}
    for name, f in zip(('pipe', 'one', 'tenth', 'house'), flows):
        dp, re, v = pipe.pressure_drop(f)
        rows.append((f'{f:.5f}', f'{v:.5f}', f'{re:.0f}', f'{delay(f):.2f}', f'{heat_flow(f, DT_RADIATOR) / 1000:.3f}'))
        shown[name] = {'m': fmt(f, 4) if name != 'house' else f'{f:.5f}', 'v': fmt(v, 4), 're': f'{re:.0f}',
                       'tau': fmt(delay(f)), 'q10': fmt(heat_flow(f, DT_RADIATOR) / 1000, 4)}
    write_csv(out / 'flows.csv', ('flow_kg_s', 'velocity_m_s', 'reynolds', 'delay_s', 'heat_kw_at_10k'), rows)
    write_csv(out / 'delay_vs_flow.csv', ('flow_kg_s', 'delay_s', 'heat_kw_at_10k'),
              [(f'{f:.1f}', f'{delay(f):.3f}', f'{heat_flow(f, 10.0) / 1000:.3f}') for f in DELAY_FLOWS])
    svgplot.line_chart(
        out / 'delay_vs_flow.svg',
        [{'name': 'delay = rho*A*L/m_dot', 'x': DELAY_FLOWS, 'y': [delay(f) for f in DELAY_FLOWS], 'color': '#1f6fb2'},
         {'name': 'chapter 9 point 14.62 kg/s', 'x': [m], 'y': [delay(m)], 'kind': 'scatter', 'color': '#c1121f'},
         {'name': '1 kg/s', 'x': [1.0], 'y': [delay(1.0)], 'kind': 'scatter', 'color': '#2a9d8f'}],
        title='Transport delay of the 10 m pipe against the mass flow',
        desc='Delay of water in a 10 m, 50 mm pipe is the held water mass 19.55 kg divided by the mass flow, a hyperbola: 1.337 s at the chapter 9 flow of 14.62 kg/s and 19.55 s at 1 kg/s.',
        x_label='mass flow (kg/s)', y_label='delay (s)', x_min=0.0, x_max=20.0, y_min=0.0, y_max=40.0)
    mass = pipe_mass()
    return {
        'flow': shown,
        'qk_kw': fmt(m * CP / 1000, 3),
        'q10_kw': f'{heat_flow(m, 10.0) / 1000:.0f}',
        'volume_l': f'{pipe.AREA * pipe.L * 1000:.1f}',
        'mass': f'{mass:.2f}',
        'area': f'{pipe.AREA:.7f}',
    }


def house_values():
    """SimpleHouse: the sizing arithmetic and what the recorded CI energies imply (no Modelica is run)."""
    q_msl = heat_flow(M_HOUSE, DT_RADIATOR)
    on = E_HEAT / (Q_HOUSE * DAY)
    return {
        'house_flow': f'{M_HOUSE:.5f}',
        'house_q_msl': f'{q_msl:.1f}',
        'house_dt_msl': f'{Q_HOUSE / (M_HOUSE * CP):.2f}',
        'cp_gap': f'{(1.0 - CP / CP_SIZING) * 100:.2f}',
        'wall_dt': f'{E_WALL / C_WALL:.3f}',
        'wall_c': '5e7',
        'heater_w': f'{E_HEAT / DAY:.0f}',
        'radiator_w': f'{E_RAD / DAY:.0f}',
        'mean_on_w': f'{Q_HOUSE * ON_FRACTION_RECORDED:.0f}',
        'on_fraction': f'{on:.3f}',
        'on_gap': f'{abs(on - ON_FRACTION_RECORDED) * 100:.1f}',
    }


def build(out):
    out = Path(out)
    values = {}
    values.update(outlet_step_figure(out))
    values.update(delay_figure(out))
    values.update(house_values())
    return values


def CLAIMS(values):
    v = values
    claims = [v[k] for k in ('mdot', 'tau_pipe', 'mixed_1_at_tau', 'mixed_5_at_tau', 'mixed_20_at_tau', 'rise90_1',
                             'qk_kw', 'q10_kw', 'volume_l', 'mass', 'area', 'house_flow', 'house_q_msl',
                             'house_dt_msl', 'cp_gap', 'wall_dt', 'heater_w', 'radiator_w', 'mean_on_w', 'on_fraction', 'on_gap')]
    for row in v['flow'].values():
        claims += [row['m'], row['v'], row['re'], row['tau'], row['q10']]
    # S099: 12 章は t = tau の差で比べる。1 文ごとに守る（0.285 は全時刻の最大）
    claims += [f"この章では t = tau の差で比べる（全時刻の最大差は {v['gap_max']}）",
               't = tau では赤との差が小さく',
               f"t = tau の値で比べると、差は {v['mixed_1_at_tau']} − {v['mixed_5_at_tau']} = {v['gap_tau']}"]
    return claims


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
