#!/usr/bin/env python3
"""Explicit Euler: error against step size, and the stability limit on a stiff equation (chapter 5).

The RC response comes from src/Python/examples/basics.py (read only): simulate(dt) is the explicit
Euler loop v_next = v + dt*(1 - v) with R = C = V = 1, and its second column is the exact 1 - exp(-t).
Everything else here is stdlib arithmetic on top of it.  Each figure has its own function
(euler_figure, stiff_figure, spring_heat_figure) so that another chapter can add one in the same way.
Chapter 8 (spring and heat capacity) reads compare_spring_and_heat and energy_balance_errors from the same file.
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
from basics import compare_spring_and_heat, energy_balance_errors, simulate  # noqa: E402

TOPIC = 'numerics'
CHAPTERS = ('book/chapters/05-numerics.md', 'book/exercises/05.md',
            'book/chapters/08-basic-models.md', 'book/exercises/08.md')
# OpenModelica 1.27.2, ModelicaLearningJP.RC, stopTime 5: max |v - (1 - exp(-t))| in volts (S012, CI run 42459071712)
RECORDED = (('2.72e-6', 'doc/sessions/S012-openmodelica-ci/解説書.md', '42459071712'),
            # chapter 8: SpringMass.x and HeatCapacity.T against the analytic solutions, then component against equation versions (spring, heat)
            ('1.19e-5', 'doc/sessions/S012-openmodelica-ci/解説書.md', '42459071712'),
            ('3.58e-4', 'doc/sessions/S012-openmodelica-ci/解説書.md', '42459071712'),
            ('6.11e-16', 'doc/sessions/S012-openmodelica-ci/解説書.md', '42459071712'),
            ('3.99e-4', 'doc/sessions/S012-openmodelica-ci/解説書.md', '42459071712'))

STOP = 5.0                                       # RC run length [s]
DTS = (0.1, 0.05, 0.02, 0.01, 0.005, 0.002)      # step sizes of the table [s]
DTS_CSV = DTS + (0.001,)
FIGURE_DTS = tuple(0.005 * k for k in range(1, 21))   # 0.005 ... 0.1 s
LAMBDA = 1000.0                                  # der(x) = -LAMBDA*x [1/s]
STIFF_DTS = (0.0005, 0.001, 0.0015, 0.002, 0.0025, 0.003)   # [s]
STIFF_HORIZON = 0.03                             # compare after this time [s]
OMC_RC_ERROR = 2.72e-6                           # recorded above [V]

# chapter 8: damped spring (m = k = 1, d = 0.1, x(0) = 1, v(0) = 0, 20 s) and heat capacity (C = 1000, G = 10, 283.15 -> 293.15 K, 600 s)
SH_DTS = (0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001)   # step sizes of the energy-balance table [s]
SH_ERR_DTS = (0.01, 0.002)                              # step sizes of the response-error table [s]
SPRING_STOP, HEAT_STOP = 20.0, 600.0                    # [s]
SPRING_D = 0.1                                          # damping [N s/m]
ENERGY_DTS = (0.05, 0.1, 0.2)                           # dt below, at and above the damping d = 0.1 [s]
SPRING_PLOT_DTS = (0.1, 0.02)                           # coarse steps whose trajectories are drawn [s]
HEAT_PLOT_DTS = (50.0, 10.0)
OMC_SPRING_ERROR, OMC_HEAT_ERROR = 1.19e-5, 3.58e-4     # recorded above [m], [K]
ENVELOPE = 5.0 * (1.0 - math.exp(-2.0))                 # residual ~ ENVELOPE*dt, see spring_residual_estimate


def euler_error(dt, stop=STOP):
    """Largest |Euler - exact| of the RC step response over [0, stop], in volts."""
    return max(abs(a - b) for _, a, b in simulate(dt=dt, stop=stop))


def local_error(dt):
    """One step from the exact state at t = 0: Euler gives dt, the exact solution 1 - exp(-dt)."""
    return dt - (1.0 - math.exp(-dt))


def euler_peak(dt):
    """Leading term of the global error, max over t of t*exp(-t)*dt/2 = dt/(2e), at t = 1 s."""
    return dt / (2.0 * math.e)


def gain(dt, lam=LAMBDA):
    """Explicit Euler on der(x) = -lam*x multiplies x by 1 - lam*dt at every step."""
    return 1.0 - lam * dt


def implicit_gain(dt, lam=LAMBDA):
    """Implicit Euler solves x_next = x + dt*(-lam*x_next), so the factor is 1/(1 + lam*dt)."""
    return 1.0 / (1.0 + lam * dt)


def stiff_run(dt, horizon=STIFF_HORIZON, lam=LAMBDA):
    """Run explicit Euler on der(x) = -lam*x from x(0) = 1; return (steps, |x| at the horizon)."""
    steps = round(horizon / dt)
    x = 1.0
    for _ in range(steps):
        x += dt * (-lam * x)
    return steps, abs(x)


def fmt(x, digits=3):
    """Significant digits, without the leading zero of the exponent (2e-06 -> 2e-6)."""
    return f'{x:.{digits}g}'.replace('e-0', 'e-').replace('e+0', 'e+')


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def euler_figure(out):
    """Table and figure 1: error of explicit Euler on the RC response against the step size."""
    out = Path(out)
    # the numerical solution of the loop is v_n = 1 - (1 - dt)^n: the derivation of the chapter relies on it
    for dt in DTS_CSV:
        rows = simulate(dt=dt)
        n = round(STOP / dt)
        if len(rows) != n + 1 or any(abs(v - (1.0 - (1.0 - dt) ** i)) > 1e-12 for i, (_, v, _) in enumerate(rows)):
            raise AssertionError(f'Euler loop differs from 1 - (1 - dt)^n at dt = {dt}')
    table, previous = [], None
    for dt in DTS_CSV:
        err = euler_error(dt)
        order = '' if previous is None else math.log(previous[1] / err) / math.log(previous[0] / dt)
        table.append((dt, round(STOP / dt) + 1, err, euler_peak(dt), local_error(dt), order))
        previous = (dt, err)
    write_csv(out / 'euler_error_vs_dt.csv', ('dt_s', 'rows', 'max_error_v', 'dt_over_2e_v', 'local_error_v', 'observed_order'),
              [(f'{dt:g}', n, f'{e:.6g}', f'{p:.6g}', f'{loc:.6g}', o if o == '' else f'{o:.3f}') for dt, n, e, p, loc, o in table])
    grid = [euler_error(dt) for dt in FIGURE_DTS]
    svgplot.line_chart(
        out / 'euler_error_vs_dt.svg',
        [{'name': 'Euler max error', 'x': list(FIGURE_DTS), 'y': grid, 'color': '#1f6fb2'},
         {'name': 'dt/(2e) (first order)', 'x': list(FIGURE_DTS), 'y': [euler_peak(dt) for dt in FIGURE_DTS],
          'color': '#c1121f', 'dash': '7 4'},
         {'name': 'scaled dt^2 (second order)', 'x': list(FIGURE_DTS),
          'y': [grid[-1] * (dt / FIGURE_DTS[-1]) ** 2 for dt in FIGURE_DTS], 'color': '#2a9d8f', 'dash': '2 3'}],
        title='Explicit Euler on the RC response: largest error against the step size',
        desc='Largest absolute error of explicit Euler against 1 - exp(-t) over 5 s for step sizes from 0.005 to 0.1 s. The error is a straight line through the origin that follows dt/(2e); a second order curve would bend.',
        x_label='step size dt (s)', y_label='largest error (V)', x_min=0.0, y_min=0.0)
    errors = {dt: euler_error(dt) for dt in DTS}
    shown = {}
    for dt, n, e, p, loc, o in table:
        if dt in DTS:
            shown[f'{dt:g}'] = {'rows': str(n), 'err': fmt(e), 'peak': fmt(p), 'local': fmt(loc),
                               'order': '' if o == '' else f'{o:.2f}'}
    half = errors[0.02] / errors[0.01]
    return {
        'euler': shown,
        'rows_002': str(round(STOP / 0.02) + 1),
        'max_error_002': f'{errors[0.02]:.6g}',   # what basics.py prints
        'ratio_002_001': f'{half:.2f}',
        'omc_ratio': f'{round(errors[0.02] / OMC_RC_ERROR, -2):.0f}',
        'local_half_dt2': f'{0.02 ** 2 / 2:g}',
    }


def stiff_figure(out):
    """Table and figure 2: the stability limit of explicit Euler on der(x) = -1000*x."""
    out = Path(out)
    rows = []
    for dt in STIFF_DTS:
        steps, magnitude = stiff_run(dt)
        g = gain(dt)
        if g != 0.0 and abs(magnitude - abs(g) ** steps) > 1e-9 * abs(g) ** steps:
            raise AssertionError(f'run differs from |1 - lam*dt|^n at dt = {dt}')
        rows.append((dt, g, steps, magnitude, abs(g) < 1.0))
    exact = math.exp(-LAMBDA * STIFF_HORIZON)
    write_csv(out / 'stiff_stability.csv', ('dt_s', 'factor_explicit', 'steps_to_0.03_s', 'abs_x_at_0.03_s', 'stable_explicit', 'factor_implicit'),
              [(f'{dt:g}', f'{g:g}', n, f'{m:.3g}', 'yes' if ok else 'no', f'{implicit_gain(dt):.4f}') for dt, g, n, m, ok in rows])
    grid = [0.0001 * k for k in range(0, 41)]
    svgplot.line_chart(
        out / 'stiff_stability.svg',
        [{'name': 'explicit Euler |1 - 1000 dt|', 'x': grid, 'y': [abs(gain(dt)) for dt in grid], 'color': '#c1121f'},
         {'name': 'implicit Euler 1/(1 + 1000 dt)', 'x': grid, 'y': [implicit_gain(dt) for dt in grid], 'color': '#1f6fb2', 'dash': '7 4'}],
        title='Amplification factor per step for der(x) = -1000 x',
        desc='Factor by which one step multiplies the state. Explicit Euler is below 1 only for step sizes under 0.002 s and grows above it; implicit Euler stays below 1 for every step size.',
        x_label='step size dt (s)', y_label='factor per step (-)', x_min=0.0, x_max=0.004, y_min=0.0, y_max=3.0,
        hlines=((1.0, 'limit 1', '4 3', 0),))
    # the largest stable step of the explicit method, and the steps it forces on a 5 s run
    limit = 2.0 / LAMBDA
    slow_dt = 0.02
    return {
        'stiff': {f'{dt:g}': {'g': f'{g:g}', 'steps': str(n), 'mag': fmt(m, 4 if m >= 1 else 3), 'stable': 'yes' if ok else 'no'}
                  for dt, g, n, m, ok in rows},
        'exact_003': fmt(exact, 2),
        'limit_dt': f'{limit:g}',
        'steps_limit': f'{round(STOP / limit)}',
        'steps_slow': f'{round(STOP / slow_dt)}',
        'implicit_002': f'{implicit_gain(slow_dt):.4f}',
        'explicit_002': f'{gain(slow_dt):g}',
        'ratio_scales': f'{LAMBDA / 1.0:g}',
    }


def spring_exact(t):
    """x(t) of m x'' + d x' + k x = 0, m = k = 1, d = 0.1, x(0) = 1, v(0) = 0 (underdamped)."""
    omega = math.sqrt(1.0 - 0.05 ** 2)
    return math.exp(-0.05 * t) * (math.cos(omega * t) + 0.05 / omega * math.sin(omega * t))


def heat_exact(t):
    """T(t) of C dT/dt = G (TOut - T): 293.15 - 10 exp(-t/100) K."""
    return 293.15 - 10.0 * math.exp(-t / 100.0)


def spring_euler(dt, stop=SPRING_STOP):
    """Trajectory (time, x, v, residual increment) of the explicit Euler loop of basics.compare_spring_and_heat.

    The increment is the energy-balance residual each step adds: E_next + loss_next - E - loss, where the loss
    uses the old velocity as basics.energy_balance_errors does.  Written out, it equals (dt^2/2)*(v^2 + (x + d v)^2).
    """
    x, v, rows = 1.0, 0.0, []
    for i in range(round(stop / dt) + 1):
        rows.append((i * dt, x, v, 0.5 * dt * dt * (v * v + (x + SPRING_D * v) ** 2)))
        x, v = x + dt * v, v + dt * (-x - SPRING_D * v)
    return rows


def heat_euler(dt, stop=HEAT_STOP):
    """Trajectory (time, T) of the explicit Euler loop of basics.compare_spring_and_heat."""
    temperature, rows = 283.15, []
    for i in range(round(stop / dt) + 1):
        rows.append((i * dt, temperature))
        temperature += dt * (293.15 - temperature) / 100.0
    return rows


def spring_energy_end(dt):
    """Energy (x^2 + v^2)/2 of the Euler run at 20 s, in joules (initial 0.5 J)."""
    _, x, v, _ = spring_euler(dt)[-1]
    return 0.5 * (x * x + v * v)


def spring_residual(dt):
    """Residual at 20 s as the sum of the per-step increments; equals basics.energy_balance_errors(dt)['spring']."""
    return sum(row[3] for row in spring_euler(dt)[:-1])


def spring_residual_estimate(dt):
    """(dt/2) * integral of (v^2 + (der v)^2) over 20 s; the sum is close to the envelope exp(-0.1 t), so 5*(1 - exp(-2))*dt."""
    return ENVELOPE * dt


def spring_heat_figure(out):
    """Tables and figures of chapter 8: spring and heat-capacity responses, and the energy-balance residual against dt."""
    out = Path(out)
    # the trajectories above must reproduce the maximum errors of basics.compare_spring_and_heat
    max_err = {}
    for dt in SH_ERR_DTS:
        shown = compare_spring_and_heat(dt)
        spring = max(abs(x - spring_exact(t)) for t, x, _, _ in spring_euler(dt) if t <= SPRING_STOP)
        heat = max(abs(T - heat_exact(t)) for t, T in heat_euler(dt))
        if abs(spring - shown['spring']) > 1e-12 or abs(heat - shown['heat']) > 1e-12:
            raise AssertionError(f'trajectory differs from basics.compare_spring_and_heat at dt = {dt}')
        max_err[dt] = shown
    # the residual that basics.energy_balance_errors reports is exactly the sum of the per-step increments
    table, previous = [], None
    for dt in SH_DTS:
        shown = energy_balance_errors(dt)
        total = spring_residual(dt)
        if abs(total - shown['spring']) > 1e-9 * max(1.0, shown['spring']):
            raise AssertionError(f'residual differs from the sum of per-step increments at dt = {dt}')
        order = '' if previous is None else math.log(previous[1] / shown['spring']) / math.log(previous[0] / dt)
        table.append((dt, round(SPRING_STOP / dt), shown['spring'], spring_residual_estimate(dt), order, shown['heat']))
        previous = (dt, shown['spring'])
    write_csv(out / 'spring_heat.csv', ('dt_s', 'steps_to_20_s', 'spring_residual_j', 'five_1_minus_exp_minus2_dt_j', 'observed_order', 'heat_residual_j'),
              [(f'{dt:g}', n, f'{r:.6g}', f'{e:.6g}', o if o == '' else f'{o:.3f}', f'{h:.3g}') for dt, n, r, e, o, h in table])
    write_csv(out / 'spring_heat_max_error.csv', ('dt_s', 'spring_max_error_m', 'heat_max_error_k'),
              [(f'{dt:g}', f'{e["spring"]:.6g}', f'{e["heat"]:.6g}') for dt, e in max_err.items()])
    # figure 1: spring displacement, the exact curve and two coarse Euler runs
    exact_t = [0.1 * k for k in range(201)]
    colors = ('#c1121f', '#2a9d8f')
    dashes = ('7 4', '2 3')
    series = [{'name': 'exact x(t)', 'x': exact_t, 'y': [spring_exact(t) for t in exact_t], 'color': '#1f6fb2'}]
    for dt, color, dash in zip(SPRING_PLOT_DTS, colors, dashes):
        rows = spring_euler(dt)
        series.append({'name': f'Euler dt = {dt:g} s', 'x': [r[0] for r in rows], 'y': [r[1] for r in rows], 'color': color, 'dash': dash})
    svgplot.line_chart(
        out / 'spring_response.svg', series,
        title='Damped spring: displacement, exact and explicit Euler',
        desc='Displacement x in metres over 20 s for the damped spring with m = 1 kg, k = 1 N/m, d = 0.1 N s/m. The exact curve decays inside an envelope of exp(-0.05 t). Euler with dt = 0.1 s drifts outward with a growing amplitude; dt = 0.02 s stays close.',
        x_label='time (s)', y_label='displacement x (m)', x_min=0.0, x_max=20.0)
    # figure 2: heat capacity temperature
    heat_t = [5.0 * k for k in range(121)]
    series = [{'name': 'exact T(t)', 'x': heat_t, 'y': [heat_exact(t) for t in heat_t], 'color': '#1f6fb2'}]
    for dt, color, dash in zip(HEAT_PLOT_DTS, colors, dashes):
        rows = heat_euler(dt)
        series.append({'name': f'Euler dt = {dt:g} s', 'x': [r[0] for r in rows], 'y': [r[1] for r in rows], 'color': color, 'dash': dash})
    svgplot.line_chart(
        out / 'heat_response.svg', series,
        title='Heat capacity: temperature, exact and explicit Euler',
        desc='Temperature in kelvin over 600 s for C = 1000 J/K and G = 10 W/K, from 283.15 K towards 293.15 K with a time constant of 100 s. Euler with dt = 50 s runs above the exact curve in the rise, dt = 10 s is close. Euler approaches 293.15 K from below and never overshoots it.',
        x_label='time (s)', y_label='temperature T (K)', x_min=0.0, x_max=600.0)
    # figure 3: energy-balance residual against the step size
    dts = [dt for dt, *_ in table]
    svgplot.line_chart(
        out / 'spring_heat.svg',
        [{'name': 'spring residual', 'x': dts, 'y': [r for _, _, r, *_ in table], 'color': '#1f6fb2'},
         {'name': '4.32*dt (first order)', 'x': dts, 'y': [e for _, _, _, e, *_ in table], 'color': '#c1121f', 'dash': '7 4'},
         {'name': 'heat residual (round-off)', 'x': dts, 'y': [h for *_, h in table], 'color': '#2a9d8f', 'dash': '2 3'}],
        title='Energy-balance residual at 20 s against the step size',
        desc='Residual of the spring energy balance for step sizes from 0.001 to 0.1 s. It follows a straight line through the origin, about 4.32 times dt, so it is first order. The heat-capacity residual stays at about 1e-9 J, the size of floating-point round-off.',
        x_label='step size dt (s)', y_label='residual (J)', x_min=0.0, y_min=0.0)
    shown = {f'{dt:g}': {'res': fmt(r), 'est': fmt(e), 'order': '' if o == '' else f'{o:.2f}', 'steps': str(n)}
             for dt, n, r, e, o, h in table}
    heats = [h for *_, h in table]
    small, big = max_err[0.002], max_err[0.01]
    return {
        'sh_residual': shown,
        'sh_heat_min': fmt(min(heats), 2),
        'sh_heat_max': fmt(max(heats), 2),
        'sh_heat_002': fmt(dict((dt, h) for dt, *_, h in table)[0.002]),
        'sh_envelope': f'{ENVELOPE:.2f}',
        'sh_ratio_residual': f'{table[3][2] / table[5][2]:.2f}',
        'sh_err': {'0.01': {'spring': fmt(big['spring']), 'heat': fmt(big['heat'])},
                   '0.002': {'spring': fmt(small['spring']), 'heat': fmt(small['heat'])}},
        'sh_ratio_spring': f'{big["spring"] / small["spring"]:.2f}',
        'sh_ratio_heat': f'{big["heat"] / small["heat"]:.2f}',
        'sh_omega': f'{math.sqrt(1.0 - 0.05 ** 2):.5f}',
        'sh_period': f'{2.0 * math.pi / math.sqrt(1.0 - 0.05 ** 2):.2f}',
        'sh_omc_spring_ratio': f'{round(small["spring"] / OMC_SPRING_ERROR, -1):.0f}',
        'sh_omc_heat_ratio': f'{OMC_HEAT_ERROR / small["heat"]:.1f}',
        'sh_energy': {f'{dt:g}': fmt(spring_energy_end(dt)) for dt in ENERGY_DTS},
        'sh_heat_600': f'{heat_exact(600.0):.4f}',
        # largest |x| after 6 s: the coarse Euler run does not decay, the exact solution does
        'sh_amp_coarse': f'{max(abs(r[1]) for r in spring_euler(SPRING_PLOT_DTS[0]) if r[0] > 6):.2f}',
        'sh_amp_exact': f'{max(abs(spring_exact(t)) for t in exact_t if t > 6):.2f}',
    }


def build(out):
    out = Path(out)
    values = {}
    values.update(euler_figure(out))
    values.update(stiff_figure(out))
    values.update(spring_heat_figure(out))
    return values


def CLAIMS(values):
    v = values
    claims = [v[k] for k in ('rows_002', 'max_error_002','ratio_002_001', 'omc_ratio', 'local_half_dt2',
                             'exact_003', 'limit_dt', 'steps_limit', 'steps_slow', 'implicit_002',
                             'explicit_002', 'ratio_scales')]
    for row in v['euler'].values():
        claims += [row['err'], row['peak'], row['local']] + ([row['order']] if row['order'] else [])
    for row in v['stiff'].values():
        claims += [row['g'], row['steps'], row['mag']]
    # S095: 05 章の 2 つの表を 1 行ずつ（行の見出しと数字を 1 つの文字列にする）。1 か所の取り違えを、別の場所の同じ数字で隠さない
    claims += [f"| {dt} | {r['rows']} | {r['err']} | {r['peak']} | {r['local']} |" + (f" {r['order']} |" if r['order'] else '')
               for dt, r in v['euler'].items()]
    claims += [f"| {dt} | {r['g']} | {r['steps']} | {r['mag']} |" for dt, r in v['stiff'].items()]
    claims += [v['sh_heat_min'], v['sh_heat_max'], v['sh_heat_002'], v['sh_envelope'], v['sh_ratio_residual'],
               v['sh_ratio_spring'], v['sh_ratio_heat'], v['sh_omega'], v['sh_period'], v['sh_omc_spring_ratio'],
               v['sh_omc_heat_ratio'], v['sh_heat_600'], v['sh_amp_coarse'], v['sh_amp_exact']]
    for dt, row in v['sh_residual'].items():
        claims += [row['res'], row['est']] + ([row['order']] if row['order'] else [])
    claims += list(v['sh_energy'].values())
    for row in v['sh_err'].values():
        claims += [row['spring'], row['heat']]
    return claims


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
