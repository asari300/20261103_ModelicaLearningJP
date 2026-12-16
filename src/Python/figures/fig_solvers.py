#!/usr/bin/env python3
"""Solver deep dive (S123 level 1, S125 level 2, S128): order by halving the step, amplification factor, stiffness, Butcher checks,
the 2-stage family, the stability functions (X03), an adaptive Dormand-Prince run (X08), and in S128 step control and tolerance (X07),
events and an algebraic loop (X08), BDF and Adams methods, and the cost of an implicit step (X05).

The computations are in src/Python/solvers/ (rk.py: tables and order conditions, experiments.py: X01 and X04,
stability.py: X03, adaptive.py: X08, control.py: L1-6, events.py: L1-7, multistep.py: L2-4, implicit.py: L2-5).
This module only writes data/solvers/ (CSV and SVG) and says which numbers the pages of book/deep-dive/solvers/ must contain.
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'solvers'))
import adaptive as ad  # noqa: E402
import control as ct  # noqa: E402
import dae as dx  # noqa: E402
import events as evt  # noqa: E402
import experiments as ex  # noqa: E402
import implicit as imp  # noqa: E402
import multistep as ms  # noqa: E402
import rk  # noqa: E402
import stability as st  # noqa: E402

TOPIC = 'solvers'
# numbers copied from the hand run of S112 (RoomControl in OpenModelica 1.27.2, doc/research/omc-behaviour-2026-12-10.md, section 5), quoted by L1-6
RECORDED = [('0.02466', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'), ('0.0122', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'),
            ('0.0007213', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'), ('5.205e-06', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'),
            ('1.707e-05', 'doc/research/omc-behaviour-2026-12-10.md', 'S112'), ('86912', 'doc/research/omc-behaviour-2026-12-10.md', 'S112')]
RECORDED_TEXT = [r[0] for r in RECORDED]

CHAPTERS = ('book/deep-dive/solvers/l1-3-explicit-implicit.md',
            'book/deep-dive/solvers/l1-4-order-accuracy.md',
            'book/deep-dive/solvers/l1-5-stiffness.md',
            'book/deep-dive/solvers/l2-1-runge-kutta-butcher.md',
            'book/deep-dive/solvers/l2-2-dormand-prince.md',
            'book/deep-dive/solvers/l2-3-stability-regions.md',
            'book/deep-dive/solvers/l1-6-step-control.md',
            'book/deep-dive/solvers/l1-7-dae-events.md',
            'book/deep-dive/solvers/l2-4-multistep.md',
            'book/deep-dive/solvers/l2-5-implicit-newton.md',
            'book/deep-dive/solvers/l2-6-dae-math.md',
            'book/deep-dive/solvers/l2-7-not-recommended.md')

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

# --- S128: level 1 (L1-6, L1-7) and level 2 (L2-4, L2-5) ----------------------------------------------------------------

def tol_text(x):
    """1e-06 -> 1e-6 (the way the pages write a tolerance)."""
    return f'{x:.0e}'.replace('e-0', 'e-').replace('e+0', 'e+')


def log10(x):
    return math.log10(x)


def control_part(out):
    cmp, rows = {}, []
    for lam in ct.FIXED_LAMBDAS:
        for rtol in ct.RTOLS:
            r = ct.compare(lam, rtol)
            cmp[f'{lam:g}|{tol_text(rtol)}'] = {'acc': str(r['accepted']), 'rej': str(r['rejected']), 'evals': str(r['evaluations']), 'err': fmt(r['max_error']),
                                              'fsteps': str(r['fixed_steps']), 'fevals': str(r['fixed_evaluations']), 'ferr': fmt(r['fixed_error']), 'ratio': f"{r['ratio']:.2f}"}
            rows.append((f'{lam:g}', f'{rtol:g}', r['accepted'], r['rejected'], r['evaluations'], f"{r['max_error']:.4g}", r['fixed_steps'], r['fixed_evaluations'],
                         f"{r['fixed_error']:.4g}", f"{r['ratio']:.3f}"))
    write_csv(out / 'fixed_vs_adaptive.csv', ('lambda_per_s', 'rtol', 'adaptive_accepted', 'adaptive_rejected', 'adaptive_f_evaluations', 'adaptive_max_error',
                                              'fixed_steps', 'fixed_f_evaluations', 'fixed_max_error', 'fixed_over_adaptive_evaluations'), rows)
    fixed, adaptive = ct.work_precision()
    write_csv(out / 'work_precision.csv', ('method', 'f_evaluations', 'max_error'),
              [('fixed', e, f'{err:.4g}') for e, err in fixed] + [('adaptive', e, f'{err:.4g}') for e, err in adaptive])
    svgplot.line_chart(
        out / 'work_precision.svg',
        [{'name': 'fixed step', 'x': [log10(e) for e, _ in fixed], 'y': [log10(err) for _, err in fixed], 'color': '#c1121f', 'dash': '7 4'},
         {'name': 'adaptive, rtol 1e-3 to 1e-9', 'x': [log10(e) for e, _ in adaptive], 'y': [log10(err) for _, err in adaptive], 'color': '#1f6fb2'}],
        title='Largest error against the number of right-hand-side evaluations, fixed and adaptive Dormand-Prince 5(4)',
        desc='Test problem y prime = -50 (y - cos t) - sin t over 5 s. log10 of the largest error against log10 of the evaluations of the right-hand side. For the same number of evaluations the adaptive runs (rtol 1e-3 to 1e-9) have a smaller error than the fixed-step runs; for 1537 evaluations the adaptive error is 3.8e-7 and a fixed step with 1921 evaluations has 9.5e-5.',
        x_label='log10 of f evaluations', y_label='log10 of largest error (-)')
    growth = []
    for rtol, run in ct.GROWTH_RUNS:
        n, rel, ratio = ct.growth(rtol, run)
        growth.append((rtol, run, n, rel, ratio))
    write_csv(out / 'global_error.csv', ('rtol', 'run_length_s', 'accepted_steps', 'relative_error_at_end', 'error_over_rtol'),
              [(f'{r:g}', f'{t:g}', n, f'{rel:.4g}', f'{q:.4g}') for r, t, n, rel, q in growth])
    atol = [(a, *ct.decay(a)) for a in ct.ATOLS]
    write_csv(out / 'atol_effect.csv', ('atol', 'accepted_steps', 'y_at_20_s', 'exact', 'relative_error'),
              [(f'{a:g}', n, f'{y:.4g}', f'{e:.4g}', f'{r:.4g}') for a, n, y, e, r in atol])
    omc = [0.02466, 0.0122, 0.0007213, 5.205e-06]            # the recorded values of RECORDED (hand run of S112)
    return {'cmp': cmp,
            'omc_ratios': [f'{a / b:.1f}' for a, b in zip(omc, omc[1:])],
            'atol_factor': f"{atol[0][2] / atol[0][3]:.0f}",
            'growth': {f'{r:g}|{t:g}': {'n': str(n), 'rel': fmt(rel), 'ratio': fmt(q)} for r, t, n, rel, q in growth},
            'atol': {f'{a:g}': {'n': str(n), 'y': fmt(y), 'exact': fmt(e), 'rel': fmt(r)} for a, n, y, e, r in atol}}


def events_part(out):
    fixed = [(n, evt.T_END / n, evt.heater_fixed(n, False), evt.heater_fixed(n, True)) for n in evt.SWITCH_STEPS]
    write_csv(out / 'heater_fixed.csv', ('steps', 'dt_s', 'max_error_jump_inside_step', 'max_error_event_located'),
              [(n, f'{dt:.6g}', f'{a:.4g}', f'{b:.4g}') for n, dt, a, b in fixed])
    svgplot.line_chart(
        out / 'event_errors.svg',
        [{'name': 'jump inside a step', 'x': [log10(dt) for _, dt, _, _ in fixed], 'y': [log10(a) for _, _, a, _ in fixed], 'color': '#c1121f', 'dash': '7 4'},
         {'name': 'event located by bisection', 'x': [log10(dt) for _, dt, _, _ in fixed], 'y': [log10(max(b, 1e-16)) for _, _, _, b in fixed], 'color': '#1f6fb2'}],
        title='Largest error of fixed-step RK4 across a switching event, with and without locating the event',
        desc='Heater switched off when y reaches 0.5, over 3 s. log10 of the largest error against log10 of the step size. When the jump falls inside a step, the error does not fall steadily: it depends on where the jump falls in the step and is of the size 0.01 to 0.3 times the step. With the event located by bisection, the error falls with the 4th power of the step and reaches round-off level.',
        x_label='log10 of step size dt (s)', y_label='log10 of largest error (V)')
    ratios = [a / dt for _, dt, a, _ in fixed]
    adaptive = {}
    rows = []
    for rtol, atol in evt.TOLERANCES:
        a, b = evt.heater_adaptive(rtol, atol, False), evt.heater_adaptive(rtol, atol, True)
        adaptive[tol_text(rtol)] = {'ig': f"{a['accepted']} + {a['rejected']}", 'ig_evals': str(a['evaluations']), 'ig_h': fmt(a['h_min'], 2), 'ig_err': fmt(a['max_error']),
                                    'sp': f"{b['accepted']} + {b['rejected']}", 'sp_evals': str(b['evaluations']), 'sp_err': fmt(b['max_error'])}
        rows += [(f'{rtol:g}', 'jump ignored', a['accepted'], a['rejected'], a['evaluations'], f"{a['h_min']:.4g}", f"{a['max_error']:.4g}"),
                 (f'{rtol:g}', 'stopped at the event', b['accepted'], b['rejected'], b['evaluations'], f"{b['h_min']:.4g}", f"{b['max_error']:.4g}")]
    write_csv(out / 'heater_adaptive.csv', ('rtol', 'treatment', 'accepted_steps', 'rejected_steps', 'f_evaluations', 'smallest_step_s', 'max_error_v'), rows)
    ball = []
    for dt in evt.BALL_DTS:
        (ea, na), (eb, nb) = evt.ball_fixed(dt, False), evt.ball_fixed(dt, True)
        ball.append((dt, ea, na, eb, nb))
    write_csv(out / 'ball_bounce.csv', ('dt_s', 'error_step_end_check_m', 'impacts_step_end_check', 'error_located_m', 'impacts_located'),
              [(f'{dt:g}', f'{ea:.4g}', na, f'{eb:.4g}', nb) for dt, ea, na, eb, nb in ball])
    seen = [(h, evt.crossings_seen(h)) for h in (0.5, 0.25, 0.125, 0.0625)]
    write_csv(out / 'missed_crossings.csv', ('step_s', 'zero_crossings_found_of_2'), [(f'{h:g}', n) for h, n in seen])
    dae = []
    for steps in (10, 20, 40, 80):
        e, it, x = evt.dae_run(steps)
        dae.append((steps, e, it, x))
    write_csv(out / 'algebraic_loop.csv', ('steps', 'f_evaluations', 'newton_iterations', 'newton_iterations_per_evaluation', 'x_at_5_s'),
              [(s, e, it, f'{it / e:.3f}', f'{x:.8g}') for s, e, it, x in dae])
    impacts, t_inf = evt.ball_impacts()
    return {
        'heater': {str(n): {'dt': f'{dt:g}', 'jump': fmt(a), 'located': fmt(b)} for n, dt, a, b in fixed},
        'ratio_min': fmt(min(ratios), 2), 'ratio_max': fmt(max(ratios), 2),
        'heater_adaptive': adaptive,
        'ball': {f'{dt:g}': {'naive': fmt(ea), 'n_naive': str(na), 'located': fmt(eb), 'n_located': str(nb)} for dt, ea, na, eb, nb in ball},
        'ball_impacts': str(impacts), 'ball_t_inf': f'{t_inf:.2f}', 'ball_exact': fmt(evt.ball_exact()),
        'seen': {f'{h:g}': str(n) for h, n in seen},
        'dae': {str(s): {'evals': str(e), 'iters': str(it), 'per': f'{it / e:.2f}', 'x': f'{x:.6f}'} for s, e, it, x in dae},
    }


BDF_ORDERS = (1, 2, 3, 4, 5, 6)
BDF_DTS = (0.5, 0.25, 0.125, 0.0625, 0.03125)
PROBE_ANGLES = (45, 70, 80)                    # degrees from the negative real axis
PROBE_RADIUS = 2.0


def frac_list(xs):
    return ', '.join(str(x) for x in xs)


def multistep_part(out):
    coeffs, stab = [], []
    for k in range(1, 8):
        a, b = ms.bdf(k)
        coeffs.append((k, a, b, ms.order_of(a, b), ms.order_residuals(a, b, k + 1)[k + 1], ms.zero_stability(k)))
    write_csv(out / 'bdf_coefficients.csv', ('k', 'alpha_0_to_alpha_k', 'beta', 'order_by_polynomial_check', 'residual_for_degree_k_plus_1', 'largest_other_root_modulus'),
              [(k, frac_list(a), str(b), p, str(res), f'{zs:.4f}') for k, a, b, p, res, zs in coeffs])
    for k in BDF_ORDERS:
        locus = ms.locus(k, 720)
        wedge = ms.wedge_angle(k)
        stab.append((k, wedge, min(z.real for z in locus), max(z.real for z in locus),
                     [ms.max_root_modulus(k, -x) for x in (0.1, 1.0, 10.0, 1e3, 1e6)]))
    write_csv(out / 'bdf_stability.csv', ('k', 'wedge_angle_degrees', 'leftmost_re_of_locus', 'rightmost_re_of_locus', 'max_root_modulus_at_z_-0.1_-1_-10_-1e3_-1e6'),
              [(k, '' if w is None else f'{w:.3f}', f'{lo:.4f}', f'{hi:.4f}', ' '.join(f'{m:.4f}' for m in mods)) for k, w, lo, hi, mods in stab])
    probe = {}
    for k in BDF_ORDERS:
        probe[k] = [ms.max_root_modulus(k, PROBE_RADIUS * complex(-math.cos(math.radians(a)), math.sin(math.radians(a)))) for a in PROBE_ANGLES]
    write_csv(out / 'bdf_probe.csv', ('k', *[f'max_root_modulus_at_angle_{a}_degrees_radius_2' for a in PROBE_ANGLES]),
              [(k, *[f'{m:.4f}' for m in probe[k]]) for k in BDF_ORDERS])
    runs = {k: [(dt, ms.bdf_run(k, dt), ms.bdf_run(k, dt, ramp=True)) for dt in BDF_DTS] for k in BDF_ORDERS}
    write_csv(out / 'bdf_orders.csv', ('k', 'dt_s', 'max_error_exact_start', 'max_error_order_ramp_start'),
              [(k, f'{dt:g}', f'{a:.4g}', f'{b:.4g}') for k in BDF_ORDERS for dt, a, b in runs[k]])
    adams = []
    for kind in ('AB', 'AM'):
        for p in range(1, 5):
            w = ms.adams(kind, p)
            lim = ms.adams_real_limit(kind, p)
            adams.append((kind, p, w, lim))
    write_csv(out / 'adams.csv', ('kind', 'order', 'weights_b_j_for_f_n+1-j', 'sum_of_weights', 'real_axis_limit'),
              [(kind, p, '; '.join(f'j={j}: {b}' for j, b in sorted(w.items())), str(sum(w.values())), '' if lim is None else f'{float(lim):.4f}') for kind, p, w, lim in adams])
    for name, ks, color_dash in (('bdf_regions.svg', BDF_ORDERS, None), ('bdf_regions_left.svg', (3, 4, 5, 6), None)):
        series = []
        for k, color, dash in zip(ks, ('#c1121f', '#e9a100', '#2a9d8f', '#1f6fb2', '#7b2d8e', '#555555'), ('', '7 4', '2 3', '9 3 2 3', '4 2', '1 3')):
            pts = ms.locus(k, 360)
            series.append({'name': f'BDF{k}', 'x': [z.real for z in pts], 'y': [z.imag for z in pts], 'color': color, 'dash': dash})
        if name == 'bdf_regions.svg':
            svgplot.line_chart(
                out / name, series,
                title='Boundary of the region of absolute stability of BDF1 to BDF6 in the complex z plane',
                desc='Boundary locus z(theta) of BDF1 to BDF6. The region of absolute stability is outside each closed curve. BDF1 is the circle of radius 1 centred at 1, so its region contains the whole left half plane; the curves of BDF3 to BDF6 are larger, with the right-hand extent growing from 6.7 for BDF3 to 27.7 for BDF6. The part that reaches into the left half plane is shown separately.',
                x_label='Re z (-)', y_label='Im z (-)', x_min=-4.0, x_max=30.0, y_min=-22.0, y_max=22.0, width=720, height=560)
        else:
            svgplot.line_chart(
                out / name, series,
                title='The part of the BDF3 to BDF6 boundary in the left half plane, enlarged',
                desc='Boundary locus of BDF3 to BDF6 near the imaginary axis. Each curve dips into the left half plane (Re z below 0); the region of absolute stability is outside the curve, so the points inside the dip are unstable although Re z is negative. The dip reaches Re z of -0.083 for BDF3, -0.667 for BDF4, -2.33 for BDF5 and -6.08 for BDF6.',
                x_label='Re z (-)', y_label='Im z (-)', x_min=-7.0, x_max=2.0, y_min=-6.0, y_max=6.0, width=640, height=480)
    return {
        'bdf': {str(k): {'alpha': frac_list(a), 'beta': str(b), 'order': str(p), 'res': str(res), 'zs': f'{zs:.4f}'} for k, a, b, p, res, zs in coeffs},
        'wedge': {str(k): ('-' if w is None else f'{w:.2f}') for k, w, _, _, _ in stab},
        'locus_left': {str(k): ('0' if lo > -1e-9 else f'{lo:.3f}') for k, _, lo, _, _ in stab},
        'locus_right': {str(k): f'{hi:.1f}' for k, _, _, hi, _ in stab},
        'real_axis_max': fmt(max(max(mods) for _, _, _, _, mods in stab), 3),
        'probe': {str(k): [f'{m:.3f}' for m in probe[k]] for k in BDF_ORDERS},
        'bdf_runs': {str(k): {'exact': fmt(runs[k][-1][1]), 'ramp': fmt(runs[k][-1][2]),
                              'o_exact': f'{math.log2(runs[k][-2][1] / runs[k][-1][1]):.2f}', 'o_ramp': f'{math.log2(runs[k][-2][2] / runs[k][-1][2]):.2f}'} for k in BDF_ORDERS},
        'adams': {f'{kind}{p}': {'weights': ', '.join(str(w[j]) for j in sorted(w)), 'limit': '-' if lim is None else f'{float(lim):.4f}'} for kind, p, w, lim in adams},
    }


def implicit_part(out):
    checks = []
    for n in (8, 16, 32, 64):
        bands = imp.chain_jac_bands([0.0] * n, imp.coupling(n))
        lu, f_ops = imp.dense_factor(imp.dense_from_bands(*bands))
        _, s_ops = imp.dense_solve(lu, [1.0] * n)
        m, d, tf_ops = imp.tri_factor(*bands)
        _, ts_ops = imp.tri_solve(m, d, bands[2], [1.0] * n)
        checks.append((n, f_ops, imp.dense_factor_ops(n), s_ops, imp.dense_solve_ops(n), tf_ops, imp.tri_factor_ops(n), ts_ops, imp.tri_solve_ops(n)))
    write_csv(out / 'ops_check.csv', ('n', 'dense_factor_measured', 'dense_factor_formula', 'dense_solve_measured', 'dense_solve_formula',
                                      'tridiagonal_factor_measured', 'tridiagonal_factor_formula', 'tridiagonal_solve_measured', 'tridiagonal_solve_formula'), checks)
    sizes = {}
    for n in (20, 100, 1000):
        sizes[n] = (imp.dense_factor_ops(n), imp.dense_solve_ops(n), imp.tri_factor_ops(n), imp.tri_solve_ops(n))
    runs, rows = {}, []
    for n in (20, 100):
        c3 = 3 * n                                          # ops of one f evaluation: three per node
        steps, err, evals = imp.cheapest_explicit(n, EXP_T_END, EXP_TARGET)
        runs[f'{n}|RK4'] = {'steps': str(steps), 'err': fmt(err), 'f': str(evals), 'lu': '-', 'solves': '-', 'dense': str(evals * c3), 'tri': str(evals * c3)}
        rows.append((n, 'RK4', steps, f'{err:.4g}', evals, '', '', evals * c3, evals * c3))
        for method, label in (('be', 'backward Euler'), ('bdf2', 'BDF2')):
            steps, rd = imp.cheapest_implicit(n, EXP_T_END, EXP_TARGET, method, False)
            _, rt = imp.cheapest_implicit(n, EXP_T_END, EXP_TARGET, method, True)
            dense_total, tri_total = rd['ops'] + rd['f_evals'] * c3, rt['ops'] + rt['f_evals'] * c3
            runs[f'{n}|{label}'] = {'steps': str(steps), 'err': fmt(rd['error']), 'f': str(rd['f_evals']), 'lu': str(rd['factorizations']), 'solves': str(rd['solves']),
                                    'dense': str(dense_total), 'tri': str(tri_total)}
            rows.append((n, label, steps, f"{rd['error']:.4g}", rd['f_evals'], rd['factorizations'], rd['solves'], dense_total, tri_total))
    write_csv(out / 'explicit_vs_implicit.csv', ('n', 'method', 'steps', 'max_error', 'f_evaluations', 'factorizations', 'solves', 'ops_dense', 'ops_tridiagonal'), rows)
    hist = imp.newton_step_histories()
    longest = max(len(hist[k]['residuals']) for k in ('newton', 'simplified', 'newton_fd'))
    write_csv(out / 'newton_residuals.csv', ('iteration', 'newton', 'simplified_newton', 'newton_fd_jacobian'),
              [(i, *[f"{hist[k]['residuals'][i]:.3g}" if i < len(hist[k]['residuals']) else '' for k in ('newton', 'simplified', 'newton_fd')]) for i in range(longest)])
    jd, mf = imp.jacobian_difference(), imp.matrix_free_product()
    write_csv(out / 'jacobian_checks.csv', ('quantity', 'value'),
              [('dense_fd_relative_difference', f"{jd['dense_error']:.4g}"), ('colored_fd_relative_difference', f"{jd['colored_error']:.4g}"),
               ('dense_fd_f_evaluations', jd['dense_evals']), ('colored_fd_f_evaluations', jd['colored_evals']), ('matrix_free_product_relative_difference', f'{mf:.4g}')])
    lo, hi = imp.eigenvalue_range(20)
    lo100, hi100 = imp.eigenvalue_range(100)
    return {
        'ops_check': {str(c[0]): c[1:] for c in checks},
        'sizes': {str(n): [f'{x:,}'.replace(',', '') for x in v] for n, v in sizes.items()},
        'ratio_1000': f'{sizes[1000][0] / sizes[1000][2]:.0f}',
        'runs': runs,
        'newton': {k: {'iters': str(hist[k]['iterations']), 'f': str(hist[k]['f_evals']), 'jac': str(hist[k]['jacobian_builds']), 'lu': str(hist[k]['factorizations'])}
                   for k in ('newton', 'simplified', 'newton_fd')},
        'resid': [[(f"{hist[k]['residuals'][i]:.2e}".replace('e-0', 'e-').replace('e+0', 'e+') if i < len(hist[k]['residuals']) else '') for k in ('newton', 'simplified', 'newton_fd')]
                  for i in range(6)],
        'jac': {'dense': f"{jd['dense_error']:.2e}", 'colored': f"{jd['colored_error']:.2e}", 'e_dense': str(jd['dense_evals']), 'e_colored': str(jd['colored_evals']), 'mf': f'{mf:.2e}'},
        'eig': {'20': (f'{lo:.3f}', f'{hi:.1f}', f'{hi / lo:.0f}'), '100': (f'{lo100:.3f}', f'{hi100:.0f}', f'{hi100 / lo100:.0f}')},
    }


EXP_T_END, EXP_TARGET = 0.5, 1e-3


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


# S128 rows (L1-6, L1-7, L2-4, L2-5)

def untext(key):
    """'1e-06' -> '1e-6' (a tolerance as the pages write it)."""
    return key.replace('e-0', 'e-').replace('e+0', 'e+')


def ctl_row(v, lam, rtol):
    r = v['cmp'][f'{lam}|{rtol}']
    return f"| {lam} | {rtol} | {r['acc']} + {r['rej']} | {r['evals']} | {r['err']} | {r['fsteps']} | {r['fevals']} | {r['ferr']} | {r['ratio']} |"


def growth_row(v, rtol, run):
    r = v['growth'][f'{rtol}|{run}']
    return f"| {untext(rtol)} | {run} | {r['n']} | {r['rel']} | {r['ratio']} |"


def atol_row(v, key):
    r = v['atol'][key]
    return f"| {untext(key)} | {r['n']} | {r['y']} | {r['exact']} | {r['rel']} |"


def heater_row(v, steps):
    r = v['heater'][steps]
    return f"| {steps} | {r['dt']} | {r['jump']} | {r['located']} |"


def heater_adaptive_row(v, rtol):
    r = v['heater_adaptive'][rtol]
    return f"| {rtol} | {r['ig']} | {r['ig_evals']} | {r['ig_h']} | {r['ig_err']} | {r['sp']} | {r['sp_evals']} | {r['sp_err']} |"


def ball_row(v, dt):
    r = v['ball'][dt]
    return f"| {dt} | {r['naive']} | {r['n_naive']} | {r['located']} | {r['n_located']} |"


def seen_row(v, h):
    return f"| {h} | {v['seen'][h]} |"


def dae_row(v, steps):
    r = v['dae'][steps]
    return f"| {steps} | {r['evals']} | {r['iters']} | {r['per']} | {r['x']} |"


def bdf_row(v, k):
    r = v['bdf'][k]
    return f"| {k} | {r['alpha']} | {r['beta']} | {r['order']} | {r['zs']} |"


def bdf_stab_row(v, k):
    w = v['wedge'][k]
    return f"| {k} | {'A 安定' if w == '-' else w} | {v['locus_left'][k]} | {v['locus_right'][k]} |"


def probe_row(v, k):
    p = v['probe'][k]
    return f'| {k} | {p[0]} | {p[1]} | {p[2]} |'


def bdf_run_row(v, k):
    r = v['bdf_runs'][k]
    return f"| {k} | {r['exact']} | {r['o_exact']} | {r['ramp']} | {r['o_ramp']} |"


def adams_row(v, key, name):
    r = v['adams'][key]
    return f"| {name} | {r['weights']} | {r['limit']} |"


def ops_row(v, n):
    if n == '1000':
        d = v['sizes']['1000']
        return f'| 1000 | - | {d[0]} | - | {d[1]} | - | {d[2]} | - | {d[3]} |'
    c = v['ops_check'][n]
    return f'| {n} | {c[0]} | {c[1]} | {c[2]} | {c[3]} | {c[4]} | {c[5]} | {c[6]} | {c[7]} |'


def run_row(v, n, name, label):
    r = v['runs'][f'{n}|{name}']
    return f"| {n} | {label} | {r['steps']} | {r['err']} | {r['f']} | {r['lu']} | {r['solves']} | {r['dense']} | {r['tri']} |"


def resid_row(v, i):
    a, b, c = v['resid'][i]
    return f"| {i} | {a} | {b or '-'} | {c or '-'} |"


def newton_row(v, key, label):
    r = v['newton'][key]
    return f"| {label} | {r['iters']} | {r['f']} | {r['jac']} | {r['lu']} |"


def exact_far_row():
    return '| 厳密 exp(z) | ' + ' | '.join(fmt(math.exp(z)) for z in (-10.0, -100.0, -1000.0)) + ' |'


def build(out):
    out = Path(out)
    values = {}
    for part in (order_part, amplification_part, stiff_part, butcher_part, family_part, adaptive_part, stability_part,
                 control_part, events_part, multistep_part, implicit_part, dae_part):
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

    # S128
    claims += [ctl_row(v, lam, rtol) for lam in ('5', '50') for rtol in ('1e-3', '1e-6')]
    claims += [growth_row(v, k.split('|')[0], k.split('|')[1]) for k in v['growth']]
    claims += [atol_row(v, k) for k in v['atol']]
    claims += [heater_row(v, n) for n in ('12', '24', '48', '96', '192', '384')]
    claims += [heater_adaptive_row(v, r) for r in ('1e-3', '1e-6', '1e-9')]
    claims += [ball_row(v, dt) for dt in v['ball']]
    claims += [seen_row(v, h) for h in v['seen']]
    claims += [dae_row(v, s) for s in v['dae']]
    claims += [bdf_row(v, str(k)) for k in range(1, 8)] + [bdf_stab_row(v, str(k)) for k in range(1, 7)]
    claims += [probe_row(v, str(k)) for k in range(1, 7)] + [bdf_run_row(v, str(k)) for k in range(1, 7)]
    claims += [adams_row(v, key, name) for key, name in (('AB1', 'AB1（陽 Euler）'), ('AB2', 'AB2'), ('AB3', 'AB3'), ('AB4', 'AB4'),
                                                         ('AM1', 'AM1（後退 Euler）'), ('AM2', 'AM2（台形則）'), ('AM3', 'AM3'), ('AM4', 'AM4'))]
    claims += [ops_row(v, n) for n in ('8', '16', '32', '64', '1000')]
    claims += [run_row(v, n, name, label) for n in (20, 100) for name, label in (('RK4', 'RK4（陽）'), ('backward Euler', '後退 Euler'), ('BDF2', 'BDF2'))]
    claims += [resid_row(v, i) for i in range(6)]
    claims += [newton_row(v, k, label) for k, label in (('newton', 'Newton'), ('simplified', '簡易 Newton（Jacobian は最初の 1 回）'), ('newton_fd', 'Newton（差分の Jacobian、3 色）'))]
    claims += [v['ratio_min'], v['ratio_max'], v['ball_impacts'], v['ball_t_inf'], v['ball_exact'], v['jac']['dense'], v['jac']['mf'], v['ratio_1000'], v['real_axis_max']]
    claims += [f"{v['wedge'][k]} 度" for k in ('3', '4', '5', '6')]
    claims += RECORDED_TEXT + v['omc_ratios'] + [v['atol_factor']]
    claims += dae_claims(v) + quote_claims(v)
    return claims


# --- S132 (L2-6, L2-7): index, Pantelides-style matching, drift of the constraint, an index-3 system as it stands ---------------------

EXAMPLE_LABELS = (('chapter05', '05 章の例'), ('capacitors', '並列コンデンサ'), ('pendulum', '直交座標の振り子'))
START_LABELS = (('consistent', '整合な開始値'), ('velocity', '速度が x vx + y vy = 0 を破る'), ('position', '位置が x^2 + y^2 = L^2 を破る'))
START_STEPS = (0.01, 0.005, 0.0025, 0.00125)


def dae_part(out):
    structure, summary, shown_struct, pend = [], [], {}, []
    for key, _ in EXAMPLE_LABELS:
        r = dx.analyse(dx.EXAMPLES[key])
        for label, diff, _, matched in r['equations']:
            structure.append((key, label, diff, '' if matched is None else dx.var_text(matched)))
        summary.append((key, len(r['equations']), len(r['variables']), r['unmatched'], r['dof'], r['max_diff'], r['index']))
        shown_struct[key] = {'eqs': str(len(r['equations'])), 'vars': str(len(r['variables'])), 'unmatched': str(r['unmatched']), 'dof': str(r['dof']),
                             'max_diff': str(r['max_diff']), 'index': str(r['index'])}
        if key == 'pendulum':
            pend = [(label, str(diff), '-' if matched is None else dx.var_text(matched)) for label, diff, _, matched in r['equations']]
    write_csv(out / 'pantelides_structure.csv', ('example', 'equation', 'differentiations', 'matched_variable'), structure)
    write_csv(out / 'pantelides_summary.csv', ('example', 'equations', 'variables', 'equations_without_match', 'degrees_of_freedom', 'max_differentiations', 'index'), summary)
    drift, rows, traces = {}, [], {}
    for h in dx.DRIFT_STEPS:
        plain, trace_plain = dx.drift_run(h)
        stab, trace_stab = dx.drift_run(h, dx.ALPHA, dx.BETA)
        drift[h] = (plain, stab)
        rows.append((f'{h:g}', round(dx.DRIFT_T_END / h), *[f'{x:.4g}' for x in plain], *[f'{x:.4g}' for x in stab]))
        if h == dx.TRACE_STEP:
            traces = {'plain': trace_plain, 'stab': trace_stab}
    write_csv(out / 'constraint_drift.csv', ('dt_s', 'steps', 'max_abs_g_0_10_s', 'max_abs_g_10_20_s', 'max_abs_g_20_40_s',
                                             'stabilized_max_abs_g_0_10_s', 'stabilized_max_abs_g_10_20_s', 'stabilized_max_abs_g_20_40_s'), rows)
    floor = 1e-16
    svgplot.line_chart(
        out / 'constraint_drift.svg',
        [{'name': 'index 1, no stabilization', 'x': [t for t, _ in traces['plain']], 'y': [math.log10(max(abs(g), floor)) for _, g in traces['plain']], 'color': '#c1121f'},
         {'name': 'Baumgarte a = b = 5', 'x': [t for t, _ in traces['stab']], 'y': [math.log10(max(abs(g), floor)) for _, g in traces['stab']], 'color': '#1f6fb2', 'dash': '7 4'}],
        title='Constraint residual of the Cartesian pendulum in index-1 form, with and without Baumgarte stabilization',
        desc='Pendulum of length 1 m released at 30 degrees, fixed-step RK4 with step 0.05 s over 40 s. log10 of the absolute residual x^2 + y^2 - L^2 against time. Without stabilization the residual keeps growing (it is about four times larger each time the time doubles, up to about 0.017 at 40 s). With Baumgarte stabilization it stays near 2e-5.',
        x_label='time (s)', y_label='log10 of |x^2 + y^2 - L^2|')
    ref = dx.reference()
    be = [(h, dx.be_run(h, ref)) for h in dx.IDX3_STEPS]
    write_csv(out / 'index3_backward_euler.csv', ('dt_s', 'condition_number_1_norm', 'newton_iterations_total', 'error_x_at_1_s', 'error_vx_at_1_s', 'error_lambda_at_1_s'),
              [(f'{h:g}', f"{r['cond']:.4g}", r['iters'], f"{r['x']:.4g}", f"{r['vx']:.4g}", f"{r['lam']:.4g}") for h, r in be])
    starts = {name: [dx.first_step(h, s) for h in START_STEPS] for name, s in dx.inconsistent_starts().items()}
    write_csv(out / 'index3_inconsistent_start.csv', ('start', *[f'lambda_after_first_step_dt_{h:g}' for h in START_STEPS]),
              [(name, *[f'{x:.5g}' for x in xs]) for name, xs in starts.items()])
    ratio = lambda a, b: f'{a / b:.1f}'
    plain, stab = zip(*[drift[h] for h in dx.DRIFT_STEPS])
    return {
        'dae_struct': shown_struct, 'dae_pend': pend,
        'dae_drift': {f'{h:g}': {'steps': str(round(dx.DRIFT_T_END / h)), 'plain': [fmt(x) for x in drift[h][0]], 'stab': [fmt(x) for x in drift[h][1]]} for h in dx.DRIFT_STEPS},
        'dae_h_ratios': [ratio(plain[i][2], plain[i + 1][2]) for i in range(3)],
        'dae_t_ratios': [ratio(plain[1][1], plain[1][0]), ratio(plain[1][2], plain[1][1])],
        'dae_gain': [ratio(plain[i][2], stab[i][2]) for i in range(4)],
        'dae_be': {f'{h:g}': {'cond': fmt(r['cond']), 'iters': str(r['iters']), 'x': fmt(r['x']), 'vx': fmt(r['vx']), 'lam': fmt(r['lam'])} for h, r in be},
        'dae_cond_ratios': [ratio(be[i + 1][1]['cond'], be[i][1]['cond']) for i in range(4)],
        'dae_lam_ratios': [ratio(be[i][1]['lam'], be[i + 1][1]['lam']) for i in range(4)],
        'dae_starts': {name: [fmt(x, 4) for x in xs] for name, xs in starts.items()},
        'dae_start_ratios': {name: ratio(xs[-1], xs[-2]) for name, xs in starts.items() if name != 'consistent'},
        'dae_lam0': fmt(dx.lam_consistent(dx.START), 4),
    }


def dae_struct_row(v, key, label):
    r = v['dae_struct'][key]
    return f"| {label} | {r['eqs']} | {r['vars']} | {r['unmatched']} | {r['dof']} | {r['max_diff']} | {r['index']} |"


def dae_pend_row(v, i):
    label, diff, matched = v['dae_pend'][i]
    return f'| {label} | {diff} | {matched} |'


def dae_drift_row(v, h):
    r = v['dae_drift'][h]
    return f"| {h} | {r['steps']} | " + ' | '.join(r['plain']) + ' | ' + ' | '.join(r['stab']) + ' |'


def dae_be_row(v, h):
    r = v['dae_be'][h]
    return f"| {h} | {r['cond']} | {r['iters']} | {r['x']} | {r['vx']} | {r['lam']} |"


def dae_start_row(v, name, label):
    return f"| {label} | " + ' | '.join(v['dae_starts'][name]) + ' |'


def dae_claims(v):
    claims = [dae_struct_row(v, k, label) for k, label in EXAMPLE_LABELS]
    claims += [dae_pend_row(v, i) for i in range(len(v['dae_pend']))]
    claims += [dae_drift_row(v, f'{h:g}') for h in dx.DRIFT_STEPS]
    claims += [dae_be_row(v, f'{h:g}') for h in dx.IDX3_STEPS]
    claims += [dae_start_row(v, k, label) for k, label in START_LABELS]
    times = lambda xs: '、'.join(f'{x} 倍' for x in xs)
    claims += [times(v['dae_h_ratios']), times(v['dae_t_ratios']), f"{v['dae_gain'][0]} 倍から {v['dae_gain'][3]} 倍", times(v['dae_cond_ratios']),
               f"速度の破れで {v['dae_start_ratios']['velocity']} 倍、位置の破れで {v['dae_start_ratios']['position']} 倍", v['dae_lam0'],
               f"`lam` の誤差は {times(v['dae_lam_ratios'])}"]
    return claims


def quote_claims(v):
    """L2-7 quotes the experiments of the earlier pages: each phrase below is written in l2-7-not-recommended.md (needs the values of all parts)."""
    ratios = [float(r['ratio']) for k, r in v['cmp'].items()]
    h = v['heater_adaptive']['1e-6']
    return [f"刻み {v['limit']} s 未満", f"0.0025 s では {v['two']['0.0025']['div']} 歩目", f"最大誤差 {v['heater_adaptive']['1e-3']['ig_err']}",
            f"評価 {h['ig_evals']} 回（止めて再開は {h['sp_evals']} 回）", f"可変刻みの {min(ratios):g} 倍から {max(ratios):g} 倍",
            f"`rtol` の {v['growth']['1e-06|80']['ratio']} 倍", f"{v['wedge']['3']} 度から {v['wedge']['6']} 度", f"約 {v['ratio_1000']} 倍の演算"]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
