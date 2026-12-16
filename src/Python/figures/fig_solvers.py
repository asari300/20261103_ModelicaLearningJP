#!/usr/bin/env python3
"""Solver deep dive, level 1 (S123): order measured by halving the step, the amplification factor, stiffness, Butcher checks.

The computations are in src/Python/solvers/ (rk.py: tables and order conditions, experiments.py: X01 and X04).
This module only writes data/solvers/ (CSV and SVG) and says which numbers the pages of book/deep-dive/solvers/ must contain.
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'solvers'))
import experiments as ex  # noqa: E402
import rk  # noqa: E402

TOPIC = 'solvers'
CHAPTERS = ('book/deep-dive/solvers/l1-3-explicit-implicit.md',
            'book/deep-dive/solvers/l1-4-order-accuracy.md',
            'book/deep-dive/solvers/l1-5-stiffness.md')

Z_GRID = tuple(-0.1 * k for k in range(0, 51))                    # z = lambda*dt from 0 to -5
LIMIT_DTS = (0.0018, 0.0019, 0.00199, 0.002, 0.00201, 0.0021, 0.0022)   # [s]
TWO_MODE_DTS = (0.02, 0.01, 0.005, 0.0025, 0.002, 0.0016, 0.001)        # [s], 5/dt is an integer for each
FACTOR_DTS = tuple(0.0002 * k for k in range(0, 51))                     # [s], 0 ... 0.01
NEWTON_DT, NEWTON_STEPS = 0.5, 10
TWO_MODE_LATE = 0.1                                                       # errors are taken for t >= this [s]


def fmt(x, digits=3):
    """Significant digits, without the leading zero of the exponent (2e-06 -> 2e-6)."""
    return f'{x:.{digits}g}'.replace('e-0', 'e-').replace('e+0', 'e+')


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def order_part(out):
    table = ex.order_table()
    write_csv(out / 'order_slopes.csv',
              ('dt_s', 'steps', 'max_error_euler_v', 'max_error_heun_v', 'max_error_rk4_v', 'order_euler', 'order_heun', 'order_rk4'),
              [(f'{dt:.10g}', n, *(f'{errs[m.name]:.6g}' for m in ex.METHODS),
                *('' if ords[m.name] is None else f'{ords[m.name]:.3f}' for m in ex.METHODS)) for dt, n, errs, ords in table])
    series = []
    for m, color, dash in zip(ex.METHODS, ('#c1121f', '#2a9d8f', '#1f6fb2'), ('', '7 4', '2 3')):
        pts = [(math.log10(dt), math.log10(errs[m.name])) for dt, _, errs, _ in table]
        series.append({'name': m.name, 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': color, 'dash': dash})
    svgplot.line_chart(
        out / 'order_slopes.svg', series,
        title='Largest error of Euler, Heun and RK4 against the step size (log10 scale)',
        desc='RC step response over 5 s. log10 of the largest error against log10 of the step size for step sizes from 0.5 to 0.00049 s. The lines have slopes 1 (Euler), 2 (Heun) and 4 (RK4). The RK4 line flattens near 1e-15 where floating point round-off dominates.',
        x_label='log10 of step size dt (s)', y_label='log10 of largest error (V)')
    work = {m.name: ex.evaluations_for(m) for m in ex.METHODS}
    write_csv(out / 'work_for_error.csv', ('method', 'stages', 'largest_dt_s', 'steps', 'evaluations', 'target_v'),
              [(m.name, m.stages, f'{work[m.name][0]:.10g}', round(ex.STOP / work[m.name][0]), work[m.name][1], f'{ex.TARGET:g}') for m in ex.METHODS])
    shown = {f'{dt:.10g}': {'steps': str(n), 'err': {k: fmt(v) for k, v in errs.items()},
                         'order': {k: ('' if v is None else f'{v:.2f}') for k, v in ords.items()}} for dt, n, errs, ords in table}
    # last row before the round-off floor of RK4, and the first rows where the slope falls
    return {'eval_ratio': str(work['Euler'][1] // work['RK4'][1]), 'order': shown, 'work': {k: {'dt': f'{v[0]:.10g}', 'steps': str(round(ex.STOP / v[0])), 'evals': str(v[1])} for k, v in work.items()}}


def amplification_part(out):
    rows = [(z, *ex.amplification(z)) for z in Z_GRID]
    write_csv(out / 'amplification.csv', ('z_lambda_dt', 'exact_exp_z', 'explicit_1_plus_z', 'implicit_1_over_1_minus_z'),
              [(f'{z:.1f}', f'{a:.6g}', f'{b:.6g}', f'{c:.6g}') for z, a, b, c in rows])
    svgplot.line_chart(
        out / 'amplification.svg',
        [{'name': 'exact exp(z)', 'x': list(Z_GRID), 'y': [r[1] for r in rows], 'color': '#1f6fb2'},
         {'name': 'explicit Euler |1 + z|', 'x': list(Z_GRID), 'y': [abs(r[2]) for r in rows], 'color': '#c1121f', 'dash': '7 4'},
         {'name': 'implicit Euler 1/(1 - z)', 'x': list(Z_GRID), 'y': [r[3] for r in rows], 'color': '#2a9d8f', 'dash': '2 3'}],
        title='Factor per step of the test equation against z = lambda times dt',
        desc='For der(x) = lambda x with lambda < 0, one step multiplies x by a factor that depends only on z = lambda times dt. The exact factor exp(z) falls toward 0. Explicit Euler follows |1 + z|, which is below 1 only for z between -2 and 0 and then grows. Implicit Euler follows 1/(1 - z), which is below 1 for every negative z.',
        x_label='z = lambda * dt (-)', y_label='factor per step (-)', x_min=-5.0, x_max=0.0, y_min=0.0, y_max=4.0,
        hlines=((1.0, 'limit 1', '4 3', 0),))
    at = {z: ex.amplification(z) for z in (-0.5, -1.0, -2.0, -3.0, -10.0)}
    return {'amp': {f'{z:g}': {'exact': fmt(a), 'explicit': f'{b:g}', 'implicit': fmt(c)} for z, (a, b, c) in at.items()}}


def stiff_part(out):
    limit = ex.stable_limit(ex.LAMBDA_FAST)
    scan = ex.scan_limit(LIMIT_DTS)
    write_csv(out / 'limit_scan.csv', ('dt_s', 'steps', 'abs_x_after_steps', 'factor_explicit'),
              [(f'{dt:.10g}', n, f'{m:.4g}', f'{ex.explicit_gain(ex.LAMBDA_FAST, dt):.3g}') for dt, n, m in scan])
    two = []
    for dt in TWO_MODE_DTS:
        ex_div, ex_err = ex.two_mode_run(dt, 'explicit', late=TWO_MODE_LATE)
        _, im_err = ex.two_mode_run(dt, 'implicit', late=TWO_MODE_LATE)
        two.append((dt, round(ex.STOP / dt), ex_div, ex_err, im_err))
    write_csv(out / 'two_mode.csv', ('dt_s', 'steps_to_5_s', 'explicit_diverged_at_step', 'explicit_error_after_0.1_s_v', 'implicit_error_after_0.1_s_v'),
              [(f'{dt:.10g}', n, '' if d is None else d, '' if e is None else f'{e:.4g}', f'{i:.4g}') for dt, n, d, e, i in two])
    svgplot.line_chart(
        out / 'stiff_factors.svg',
        [{'name': 'explicit, lambda = -1000', 'x': list(FACTOR_DTS), 'y': [abs(ex.explicit_gain(ex.LAMBDA_FAST, dt)) for dt in FACTOR_DTS], 'color': '#c1121f'},
         {'name': 'explicit, lambda = -1', 'x': list(FACTOR_DTS), 'y': [abs(ex.explicit_gain(ex.LAMBDA_SLOW, dt)) for dt in FACTOR_DTS], 'color': '#1f6fb2', 'dash': '2 3'},
         {'name': 'implicit, lambda = -1000', 'x': list(FACTOR_DTS), 'y': [ex.implicit_gain(ex.LAMBDA_FAST, dt) for dt in FACTOR_DTS], 'color': '#2a9d8f', 'dash': '7 4'}],
        title='Factor per step for the fast and the slow eigenvalue against the step size',
        desc='A system with eigenvalues -1 and -1000 per second. The slow eigenvalue gives a factor just below 1 for every step size shown. For the fast eigenvalue, explicit Euler has a factor below 1 only for step sizes under 0.002 s and a factor of 9 at 0.01 s; implicit Euler stays below 1.',
        x_label='step size dt (s)', y_label='factor per step (-)', x_min=0.0, x_max=0.01, y_min=0.0, y_max=10.0,
        hlines=((1.0, 'limit 1', '4 3', 0),))
    cubic = ex.newton_implicit_euler(NEWTON_DT, NEWTON_STEPS)
    write_csv(out / 'implicit_newton.csv', ('t_s', 'x_implicit_euler', 'newton_iterations', 'x_exact'),
              [(f'{t:g}', f'{x:.6g}', n, f'{ex.cubic_exact(t):.6g}') for t, x, n in cubic])
    shown_two = {f'{dt:.10g}': {'steps': str(n), 'div': '' if d is None else str(d), 'explicit': '' if e is None else fmt(e), 'implicit': fmt(i)}
                 for dt, n, d, e, i in two}
    return {
        'limit': f'{limit:g}',
        'scan': {f'{dt:.10g}': {'steps': str(n), 'mag': fmt(m)} for dt, n, m in scan},
        'two': shown_two,
        'newton_iters': [str(n) for _, _, n in cubic],
        'newton_last': fmt(cubic[-1][1]),
        'cubic_exact_5': fmt(ex.cubic_exact(5.0)),
        'cubic_explicit_5': fmt(ex.explicit_euler_cubic(NEWTON_DT, NEWTON_STEPS)),
        'factor_slow_001': f'{ex.explicit_gain(ex.LAMBDA_SLOW, 0.01):g}',
        'factor_fast_001': f'{ex.explicit_gain(ex.LAMBDA_FAST, 0.01):g}',
        'steps_limit_two': str(round(ex.STOP / limit)),
    }


def butcher_part(out):
    rows = []
    for t in rk.TABLES:
        c = ex.check_table(t)
        rows.append((t.name, c['stages'], c['row_sum_max'], c['sum_b'], c['order'], c['order_conditions'], c['first_failing_order'] or '',
                     'yes' if c['fsal'] else 'no', c.get('order_b_hat', '')))
    write_csv(out / 'butcher_checks.csv',
              ('method', 'stages', 'max_row_sum_minus_c', 'sum_b', 'order_by_tree_conditions', 'conditions_checked', 'first_failing_order', 'fsal', 'order_of_b_hat'),
              [(a, b, str(c), str(d), e, f, g, h, i) for a, b, c, d, e, f, g, h, i in rows])
    return {'orders': {r[0]: str(r[4]) for r in rows}, 'eps': fmt(sys.float_info.epsilon)}


# --- table rows of the pages: the pages contain these lines verbatim, CLAIMS asks for each of them -----------------

def order_row(v, dt):
    r = v['order'][dt]
    o = [r['order'][k] or '-' for k in ('Euler', 'Heun', 'RK4')]
    return f"| {dt} | {r['steps']} | {r['err']['Euler']} | {r['err']['Heun']} | {r['err']['RK4']} | {o[0]} | {o[1]} | {o[2]} |"


def work_row(v, name, stages):
    w = v['work'][name]
    return f"| {name} | {stages} | {w['dt']} | {w['steps']} | {w['evals']} |"


def amp_row(v, z):
    a = v['amp'][z]
    return f"| {z} | {a['exact']} | {a['explicit']} | {a['implicit']} |"


def scan_row(v, dt, factor):
    r = v['scan'][dt]
    return f"| {dt} | {r['steps']} | {r['mag']} | {factor} |"


def two_row(v, dt):
    r = v['two'][dt]
    explicit = f"発散（{r['div']} 歩目で 1e6 超）" if r['div'] else r['explicit']
    return f"| {dt} | {r['steps']} | {explicit} | {r['implicit']} |"


ORDER_DTS = ('0.5', '0.25', '0.125', '0.0625', '0.03125', '0.015625', '0.0078125')
FLOOR_DTS = ('0.00390625', '0.001953125', '0.0009765625', '0.00048828125')
AMP_ZS = ('-0.5', '-1', '-2', '-3', '-10')
AMP_FACTORS = {'-0.5': 0.5, '-1': 0, '-2': -1, '-3': -2, '-10': -9}
SCAN_FACTORS = {'0.0018': '-0.8', '0.0019': '-0.9', '0.00199': '-0.99', '0.002': '-1', '0.00201': '-1.01', '0.0021': '-1.1', '0.0022': '-1.2'}


def build(out):
    out = Path(out)
    values = {}
    for part in (order_part, amplification_part, stiff_part, butcher_part):
        values.update(part(out))
    return values


def CLAIMS(values):
    v = values
    claims = [order_row(v, dt) for dt in ORDER_DTS + FLOOR_DTS]
    claims += [work_row(v, name, stages) for name, stages in (('Euler', 1), ('Heun', 2), ('RK4', 4))]
    claims += [amp_row(v, z) for z in AMP_ZS]
    claims += [scan_row(v, dt, SCAN_FACTORS[dt]) for dt in SCAN_FACTORS]
    claims += [two_row(v, dt) for dt in v['two']]
    claims += [', '.join(v['newton_iters']), v['newton_last'], v['cubic_explicit_5'], v['cubic_exact_5'],
               v['factor_slow_001'], v['factor_fast_001'], v['eps'], f"約 1/{v['eval_ratio']}", v['limit']]
    return claims


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
