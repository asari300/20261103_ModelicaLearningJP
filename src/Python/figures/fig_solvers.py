#!/usr/bin/env python3
"""Solver deep dive (S123 level 1, S125 level 2): order by halving the step, amplification factor, stiffness, Butcher checks,
the 2-stage family, the stability functions (X03) and an adaptive Dormand-Prince run (X08).

The computations are in src/Python/solvers/ (rk.py: tables and order conditions, experiments.py: X01 and X04,
stability.py: X03, adaptive.py: X08).
This module only writes data/solvers/ (CSV and SVG) and says which numbers the pages of book/deep-dive/solvers/ must contain.
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'solvers'))
import adaptive as ad  # noqa: E402
import experiments as ex  # noqa: E402
import rk  # noqa: E402
import stability as st  # noqa: E402

TOPIC = 'solvers'
CHAPTERS = ('book/deep-dive/solvers/l1-3-explicit-implicit.md',
            'book/deep-dive/solvers/l1-4-order-accuracy.md',
            'book/deep-dive/solvers/l1-5-stiffness.md',
            'book/deep-dive/solvers/l2-1-runge-kutta-butcher.md',
            'book/deep-dive/solvers/l2-2-dormand-prince.md',
            'book/deep-dive/solvers/l2-3-stability-regions.md')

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



# --- S125: level 2 ------------------------------------------------------------------------------------------------

FAMILY_DTS = (0.5, 0.25, 0.125, 0.0625)
CUBIC = lambda t, x: -x ** 3                                  # der(x) = -x^3, x(0) = 1, exact 1/sqrt(1 + 2t) (the equation of L1-3)
STEPPER_RUNS = ((rk.EULER, (0.0019, 0.0021)), (rk.HEUN, (0.0019, 0.0021)), (rk.RK4, (0.0027, 0.0029)), (rk.DOPRI5, (0.0032, 0.0034)))
STEPPER_STEPS, STEPPER_LAMBDA = 200, -1000.0
STIFFNESS_LAMBDAS = (5.0, 20.0, 100.0, 500.0)
STABILITY_METHODS = rk.TABLES + rk.IMPLICIT[:2]               # Euler, Heun, RK4, DOPRI5, backward Euler, trapezoid
Z_REAL = tuple(-0.05 * k for k in range(0, 121))              # z = 0 ... -6


def family_part(out):
    rows, previous = [], None
    for dt in FAMILY_DTS:
        errs = [max(abs(y - ex.cubic_exact(t)) for t, y in rk.integrate(m, CUBIC, 1.0, ex.STOP, dt)) for m in rk.FAMILY2]
        orders = [None if previous is None else math.log2(previous[i] / e) for i, e in enumerate(errs)]
        rows.append((dt, round(ex.STOP / dt), errs, orders))
        previous = errs
    write_csv(out / 'family2_errors.csv', ('dt_s', 'steps', 'max_error_midpoint', 'max_error_heun', 'max_error_ralston', 'order_midpoint', 'order_heun', 'order_ralston'),
              [(f'{dt:g}', n, *(f'{e:.6g}' for e in errs), *('' if o is None else f'{o:.3f}' for o in ords)) for dt, n, errs, ords in rows])
    write_csv(out / 'order_tree_counts.csv', ('order', 'trees_of_this_order', 'conditions_up_to_this_order'),
              [(n, len(rk.trees(n)), sum(len(rk.trees(m)) for m in range(1, n + 1))) for n in range(1, 7)])
    tables = rk.TABLES + rk.FAMILY2[::2] + rk.IMPLICIT
    write_csv(out / 'tableau_orders.csv', ('method', 'stages', 'explicit', 'order_by_tree_conditions'),
              [(t.name, t.stages, 'yes' if all(t.a[i][j] == 0 for i in range(t.stages) for j in range(i, t.stages)) else 'no', rk.order_of(t, max_order=6)) for t in tables])
    shown = {f'{dt:g}': {'steps': str(n), 'err': [fmt(e) for e in errs], 'order': ['' if o is None else f'{o:.2f}' for o in ords]} for dt, n, errs, ords in rows}
    return {'family': shown, 'trees': {str(n): (str(len(rk.trees(n))), str(sum(len(rk.trees(m)) for m in range(1, n + 1)))) for n in range(1, 7)},
            'tableau_orders': {t.name: str(rk.order_of(t, max_order=6)) for t in tables}}


def adaptive_part(out):
    runs = [(rtol, atol, ad.summary(rtol, atol)) for rtol, atol in ad.TOLERANCES]
    write_csv(out / 'adaptive_tolerance.csv', ('rtol', 'atol', 'accepted_steps', 'rejected_steps', 'f_evaluations', 'max_error_v'),
              [(f'{r:g}', f'{a:g}', s['accepted'], s['rejected'], s['evaluations'], f"{s['max_error']:.4g}") for r, a, s in runs])
    local = ad.local_errors()
    write_csv(out / 'adaptive_trace.csv', ('attempt', 't_s', 'h_s', 'error_norm', 'accepted', 'estimate_y5_minus_y4', 'true_local_error_y4', 'true_local_error_y5'),
              [(i + 1, f"{a['t']:.6g}", f"{a['h']:.6g}", f"{a['norm']:.4g}", 'yes' if a['accepted'] else 'no', f'{e:.4g}', f'{e4:.4g}', f'{e5:.4g}')
               for i, (a, e, e4, e5) in enumerate(local)])
    probe = [(lam, *ad.late_step(lam)) for lam in STIFFNESS_LAMBDAS]
    limit = st.real_limit(rk.DOPRI5)
    write_csv(out / 'adaptive_late_step.csv', ('lambda_per_s', 'median_accepted_step_after_1_s', 'accepted_steps_counted', 'lambda_times_step', 'dopri5_real_limit'),
              [(f'{lam:g}', f'{h:.4g}', n, f'{lam * h:.3f}', f'{limit:.4f}') for lam, h, n in probe])
    series = [{'name': f'rtol {r:g}', 'x': [a['t'] for a in s['attempts'] if a['accepted']], 'y': [a['h'] for a in s['attempts'] if a['accepted']],
               'color': color, 'dash': dash} for (r, _, s), color, dash in zip(runs, ('#c1121f', '#2a9d8f', '#1f6fb2'), ('', '7 4', '2 3'))]
    svgplot.line_chart(
        out / 'adaptive_steps.svg', series,
        title='Accepted step sizes of adaptive Dormand-Prince 5(4) for three tolerances',
        desc='Test problem y prime = -5 (y - cos t) - sin t over 5 s. Accepted step size against the start time of the step. In the second half the accepted steps are about 0.3 s for rtol 1e-3, about 0.09 s for rtol 1e-6 and about 0.02 s for rtol 1e-9; the last step of each run is shortened to end at 5 s.',
        x_label='time t (s)', y_label='accepted step size h (s)', y_min=0.0)
    first = local[:10]
    last_norm = {k: fmt(v) for k, v in (('first', local[0][0]['norm']),)}
    return {
        'tol': {f'{r:g}': {'acc': str(s['accepted']), 'rej': str(s['rejected']), 'evals': str(s['evaluations']), 'err': fmt(s['max_error'])} for r, _, s in runs},
        'trace': [{'t': f"{a['t']:.4g}", 'h': f"{a['h']:.4g}", 'norm': fmt(a['norm']), 'ok': 'yes' if a['accepted'] else 'no', 'est': fmt(e), 'e4': fmt(e4), 'e5': fmt(e5)}
                  for a, e, e4, e5 in first],
        'e5_over_est_max': fmt(max(e5 / e for a, e, e4, e5 in local if a['accepted'] and e > 0)),
        'late': {f'{lam:g}': {'h': fmt(h), 'z': f'{lam * h:.2f}', 'n': str(n)} for lam, h, n in probe},
        'dopri_limit': f'{limit:.4f}',
        'first_norm': last_norm['first'],
    }


def stability_part(out):
    rows = []
    for t in STABILITY_METHODS:
        poly = st.polynomial(t) if t in rk.TABLES else None
        real, imag = st.real_limit(t, hi=10.0), st.imaginary_limit(t, hi=10.0)
        far = [st.amplification(t, complex(-x, 0.0)) for x in (10.0, 100.0, 1000.0)]
        rows.append((t, poly, real, imag, far, st.left_half_plane_maximum(t, extent=40.0, n=81)))
    write_csv(out / 'stability_limits.csv', ('method', 'order', 'stability_function', 'real_axis_limit', 'imag_axis_limit', 'abs_R_at_minus_10', 'abs_R_at_minus_100', 'abs_R_at_minus_1000', 'max_abs_R_left_half_plane_grid'),
              [(t.name, rk.order_of(t, max_order=6),
                ' + '.join(f'{c}*z^{k}' if k else str(c) for k, c in enumerate(poly)) if poly else ('1/(1-z)' if t is rk.BACKWARD_EULER else '(1+z/2)/(1-z/2)'),
                '' if real is None else f'{real:.4f}', '' if imag is None else f'{imag:.4f}', *(f'{v:.6g}' for v in far), f'{worst:.6g}')
               for t, poly, real, imag, far, worst in rows])
    series = [{'name': name, 'x': list(Z_REAL), 'y': [min(abs(v), 4.0) for v in values], 'color': color, 'dash': dash}
              for name, values, color, dash in (
                  ('Euler', [st.amplification(rk.EULER, complex(z, 0)) for z in Z_REAL], '#c1121f', ''),
                  ('Heun', [st.amplification(rk.HEUN, complex(z, 0)) for z in Z_REAL], '#e9a100', '7 4'),
                  ('RK4', [st.amplification(rk.RK4, complex(z, 0)) for z in Z_REAL], '#2a9d8f', '2 3'),
                  ('Dormand-Prince', [st.amplification(rk.DOPRI5, complex(z, 0)) for z in Z_REAL], '#1f6fb2', '9 3 2 3'))]
    svgplot.line_chart(
        out / 'stability_real_axis.svg', series,
        title='Absolute value of the stability function on the negative real axis (capped at 4)',
        desc='Absolute value of R(z) for z from 0 to -6 for explicit Euler, Heun, RK4 and Dormand-Prince 5(4). Each curve is at or below 1 on an interval ending at -2 (Euler and Heun), -2.785 (RK4) and -3.307 (Dormand-Prince), and then rises above 1. The values are capped at 4 in the figure.',
        x_label='z = lambda * dt (-)', y_label='|R(z)| (-)', x_min=-6.0, x_max=0.0, y_min=0.0, y_max=4.0, hlines=((1.0, 'limit 1', '4 3', 0),))
    regions = []
    for t, color, dash in ((rk.EULER, '#c1121f', ''), (rk.HEUN, '#e9a100', '7 4'), (rk.RK4, '#2a9d8f', '2 3'), (rk.DOPRI5, '#1f6fb2', '9 3 2 3')):
        pts = st.boundary(t, degrees=range(88, 273, 2))
        regions.append({'name': t.name.split(' ')[0], 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': color, 'dash': dash})
    svgplot.line_chart(
        out / 'stability_regions.svg', regions,
        title='Boundary of the stability region of four explicit methods in the complex z plane',
        desc='Each curve is the first place along a ray from the origin where the absolute value of R(z) exceeds 1, for rays pointing into the left half plane. Euler gives a circle of radius 1 centred at -1. Heun, RK4 and Dormand-Prince reach further left, to -2, -2.785 and -3.307 on the real axis. The region lies to the right of each curve and inside it.',
        x_label='Re z (-)', y_label='Im z (-)', x_min=-4.0, x_max=0.5, y_min=-4.0, y_max=4.0, width=640, height=560)
    steps = []
    for t, dts in STEPPER_RUNS:
        for dt in dts:
            z = STEPPER_LAMBDA * dt
            steps.append((t.name, dt, z, st.fixed_step_growth(t, STEPPER_LAMBDA, dt, STEPPER_STEPS), st.amplification(t, complex(z, 0)) ** STEPPER_STEPS))
    write_csv(out / 'stability_stepper.csv', ('method', 'dt_s', 'z', 'abs_x_after_200_steps', 'abs_R_to_the_200'),
              [(n, f'{dt:g}', f'{z:g}', f'{g:.4g}', f'{p:.4g}') for n, dt, z, g, p in steps])
    return {
        'limits': {t.name: {'real': '' if real is None else f'{real:.4f}', 'imag': '' if imag is None else f'{imag:.4f}', 'far': [fmt(v) for v in far],
                            'worst': fmt(worst)} for t, poly, real, imag, far, worst in rows},
        'poly': {t.name: [str(c) for c in poly] for t, poly, *_ in rows if poly},
        'stepper': [{'name': n, 'dt': f'{dt:g}', 'z': f'{z:g}', 'got': fmt(g), 'pred': fmt(p)} for n, dt, z, g, p in steps],
    }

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


# S125 rows (L2-1, L2-2, L2-3)

def tree_row(v, n):
    t, c = v['trees'][str(n)]
    return f'| {n} | {t} | {c} |'


def tableau_row(v, name, stages, explicit):
    return f"| {name} | {stages} | {'陽' if explicit else '陰'} | {v['tableau_orders'][name]} |"


def family_row(v, dt):
    r = v['family'][dt]
    o = [x or '-' for x in r['order']]
    return f"| {dt} | {r['steps']} | {r['err'][0]} | {r['err'][1]} | {r['err'][2]} | {o[0]} | {o[1]} | {o[2]} |"


def trace_row(v, i):
    r = v['trace'][i - 1]
    return f"| {i} | {r['t']} | {r['h']} | {r['norm']} | {'採用' if r['ok'] == 'yes' else '棄却'} | {r['est']} | {r['e4']} | {r['e5']} |"


def tolerance_row(v, key, rtol, atol):
    r = v['tol'][key]
    return f"| {rtol} | {atol} | {r['acc']} | {r['rej']} | {r['evals']} | {r['err']} |"


def late_row(v, lam):
    r = v['late'][lam]
    return f"| {lam} | {r['h']} | {r['z']} | {r['n']} |"


def poly_text(coeffs):
    parts = ['1']
    for k, c in enumerate(coeffs[1:], start=1):
        power = 'z' if k == 1 else f'z^{k}'
        parts.append(power if c == '1' else f"{power}/{c.split('/')[1]}")
    return '+'.join(parts)


def limit_row(v, name, order):
    r = v['limits'][name]
    return f"| {name} | {order} | {poly_text(v['poly'][name])} | {r['real'] if r['real'] else '-'} | {r['imag']} |"


def far_row(v, name):
    a = v['limits'][name]['far']
    return f'| {name} | {a[0]} | {a[1]} | {a[2]} |'


def stepper_row(v, i):
    r = v['stepper'][i]
    return f"| {r['name']} | {r['dt']} | {r['z']} | {r['got']} | {r['pred']} |"


def exact_far_row():
    return '| 厳密 exp(z) | ' + ' | '.join(fmt(math.exp(z)) for z in (-10.0, -100.0, -1000.0)) + ' |'


def build(out):
    out = Path(out)
    values = {}
    for part in (order_part, amplification_part, stiff_part, butcher_part, family_part, adaptive_part, stability_part):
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
    claims += [tree_row(v, n) for n in range(1, 7)]
    claims += [tableau_row(v, name, stages, explicit) for name, stages, explicit in (
        ('Euler', 1, True), ('Heun', 2, True), ('Midpoint', 2, True), ('Ralston', 2, True), ('RK4', 4, True), ('Dormand-Prince 5(4)', 7, True),
        ('Backward Euler', 1, False), ('Trapezoid', 2, False), ('Implicit midpoint', 1, False))]
    claims += [family_row(v, dt) for dt in ('0.5', '0.25', '0.125', '0.0625')]
    claims += [trace_row(v, i) for i in range(1, 11)]
    claims += [tolerance_row(v, k, r, a) for k, r, a in (('0.001', '1e-3', '1e-6'), ('1e-06', '1e-6', '1e-9'), ('1e-09', '1e-9', '1e-12'))]
    claims += [late_row(v, lam) for lam in ('5', '20', '100', '500')]
    claims += [f"見積もりの {float(v['e5_over_est_max']):.2f} 倍以下", v['dopri_limit']]
    claims += [limit_row(v, n, o) for n, o in (('Euler', 1), ('Heun', 2), ('RK4', 4), ('Dormand-Prince 5(4)', 5))]
    claims += [exact_far_row()] + [far_row(v, n) for n in ('Euler', 'Heun', 'RK4', 'Dormand-Prince 5(4)', 'Backward Euler', 'Trapezoid')]
    claims += [stepper_row(v, i) for i in range(len(v['stepper']))]
    return claims


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
