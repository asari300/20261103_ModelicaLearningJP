#!/usr/bin/env python3
"""Explicit Euler: error against step size, and the stability limit on a stiff equation (chapter 5).

The RC response comes from src/Python/examples/basics.py (read only): simulate(dt) is the explicit
Euler loop v_next = v + dt*(1 - v) with R = C = V = 1, and its second column is the exact 1 - exp(-t).
Everything else here is stdlib arithmetic on top of it.  Each figure has its own function
(euler_figure, stiff_figure) so that another chapter can add one in the same way.
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
from basics import simulate  # noqa: E402

TOPIC = 'numerics'
CHAPTERS = ('book/chapters/05-numerics.md', 'book/exercises/05.md')
# OpenModelica 1.27.2, ModelicaLearningJP.RC, stopTime 5: max |v - (1 - exp(-t))| in volts (S012, CI run 42459071712)
RECORDED = (('2.72e-6', 'doc/sessions/S012-openmodelica-ci/解説書.md', '42459071712'),)

STOP = 5.0                                       # RC run length [s]
DTS = (0.1, 0.05, 0.02, 0.01, 0.005, 0.002)      # step sizes of the table [s]
DTS_CSV = DTS + (0.001,)
FIGURE_DTS = tuple(0.005 * k for k in range(1, 21))   # 0.005 ... 0.1 s
LAMBDA = 1000.0                                  # der(x) = -LAMBDA*x [1/s]
STIFF_DTS = (0.0005, 0.001, 0.0015, 0.002, 0.0025, 0.003)   # [s]
STIFF_HORIZON = 0.03                             # compare after this time [s]
OMC_RC_ERROR = 2.72e-6                           # recorded above [V]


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


def build(out):
    out = Path(out)
    values = {}
    values.update(euler_figure(out))
    values.update(stiff_figure(out))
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
    return claims


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
