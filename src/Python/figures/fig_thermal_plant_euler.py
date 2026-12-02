#!/usr/bin/env python3
"""Chapter 21: ThermalPlant solved by explicit Euler against its analytic solution, and the CI record of the FMU.

OpenModelica 1.27.2 builds the Co-Simulation FMU of src/Modelica/ThermalPlant/ThermalPlant.mo with an explicit
Euler step of the communication step size inside fmi2DoStep (CI run 42459071712).  The loop here is the same
recurrence, written once: basics.simulate (chapter 5, v' = 1 - v with R = C = V = 1) is rescaled with
u = (T - T0)/(T_eq - T0) and time / tau, so the Euler step dt/tau of basics is the Euler step dt of the plant.
The FMU is not run here.  The case (C, G, TEnv, Q, T0) is verify_results.FMU_CASE, the one the CI uses.
"""
import csv
import math
import re
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/examples'))
sys.path.insert(0, str(ROOT / 'src/Modelica'))
from basics import simulate  # noqa: E402
from verify_results import FMU_CASE  # noqa: E402

TOPIC = 'thermal-plant-euler'
CHAPTERS = ('book/chapters/21-fmu-export.md', 'book/exercises/21-fmu-export.md')
# CI records, copied (run ID or date): the FMU against the analytic solution, and the C thermal FMU of chapter 36
RECORDED = (
    ('0.96', 'doc/reports/STATUS.md', 'run 42459071712'),
    ('0.0924', 'doc/reports/STATUS.md', 'run 42459071712'),
    ('5.68e-14', 'doc/reports/STATUS.md', 'run 42459071712'),
    ('5.79e-4', 'doc/reports/STATUS.md', 'run 42459651986'),
    ('300.6406286221184', 'doc/reports/thermal-closed-loop-validation.md', '2026-11-06'),
)

C, G, T_ENV, Q, T0, T_EQ = FMU_CASE      # J/K, W/K, K, W, K, K
TAU = C / G                              # s
STOP = 600.0                             # s, as in verify_results.check_fmu
DTS = (10.0, 5.0, 2.0, 1.0, 0.5)         # step sizes of the table [s]
FIGURE_DTS = tuple(0.5 * k for k in range(1, 21))   # 0.5 ... 10 s
CI_DTS = (10.0, 1.0)                     # the two steps of the CI record
CI_ERRORS = (0.96, 0.0924)               # K, printed by verify_results with .3g (STATUS.md)
TOLERANCE = 0.1                          # K, the CI limit for the 1 s step
SAMPLE = 10.0                            # s, spacing of trajectory.csv


def analytic(t):
    """T(t) of C dT/dt = G (TEnv - T) + Q with constant inputs."""
    return T_EQ + (T0 - T_EQ) * math.exp(-t / TAU)


def euler(dt, stop=STOP):
    """Rows (t, T) of the explicit Euler loop T_next = T + dt (G (TEnv - T) + Q) / C, from basics.simulate."""
    return [(i * dt, T0 + (T_EQ - T0) * v) for i, (_, v, _) in enumerate(simulate(dt=dt / TAU, stop=stop / TAU))]


def euler_error(dt, stop=STOP):
    """(largest |Euler - analytic| in K, time of the largest value in s)."""
    return max(((abs(T - analytic(t)), t) for t, T in euler(dt, stop)), key=lambda p: p[0])


def first_order(dt):
    """Leading term of the global error, (T_eq - T0) dt / (2 e tau), the chapter 5 estimate in plant units."""
    return abs(T_EQ - T0) * dt / (2.0 * math.e * TAU)


def tolerance_step(limit=TOLERANCE):
    """Largest step whose Euler error stays within limit (bisection; the error grows with dt)."""
    lo, hi = 0.1, 10.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if euler_error(mid)[0] <= limit else (lo, mid)
    return lo


def write_csv(path, header, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def check_model():
    """The constants must still be those of ThermalPlant.mo, and basics.simulate must be the same recurrence."""
    text = (ROOT / 'src/Modelica/ThermalPlant/ThermalPlant.mo').read_text(encoding='utf-8')
    for name, value in (('C', C), ('G', G), ('T0', T0), ('TEnv', T_ENV)):
        m = re.search(rf'(?:parameter|input) Real {name}\([^)]*\)\s*=\s*([0-9.]+)', text)
        if m is None or abs(float(m.group(1)) - value) > 1e-12:
            raise AssertionError(f'{name} differs from ThermalPlant.mo')
    if 'C*der(T) = G*(TEnv - T) + Q;' not in text:
        raise AssertionError('the equation of ThermalPlant.mo changed')
    for dt in DTS:
        temp, worst = T0, 0.0
        for t, value in euler(dt):
            worst = max(worst, abs(value - temp))
            temp += dt * (G * (T_ENV - temp) + Q) / C
        if worst > 1e-9:
            raise AssertionError(f'basics.simulate differs from the plant recurrence at dt = {dt} ({worst})')


def build(out):
    out = Path(out)
    check_model()
    table, previous = [], None
    for dt in DTS:
        err, at = euler_error(dt)
        order = '' if previous is None else math.log(previous[1] / err) / math.log(previous[0] / dt)
        table.append((dt, round(STOP / dt) + 1, err, at, first_order(dt), order))
        previous = (dt, err)
    errors = {dt: e for dt, _, e, _, _, _ in table}
    times = {dt: at for dt, _, _, at, _, _ in table}
    # Euler runs ahead of the exact solution at every sample (0.9^n < exp(-0.1 n))
    for dt in CI_DTS:
        if any(T < analytic(t) - 1e-12 for t, T in euler(dt)):
            raise AssertionError('Euler is expected to stay above the analytic solution')
    # the CI prints verify_results' .3g of the same maximum
    for dt, shown in zip(CI_DTS, CI_ERRORS):
        if f'{errors[dt]:.3g}' != f'{shown:g}':
            raise AssertionError(f'dt = {dt}: {errors[dt]:.3g} differs from the CI print {shown:g}')
    write_csv(out / 'euler_error_vs_dt.csv', ('dt_s', 'rows', 'max_error_K', 'time_of_max_s', 'first_order_estimate_K', 'observed_order'),
              [(f'{dt:g}', n, f'{e:.6g}', f'{at:g}', f'{est:.6g}', o if o == '' else f'{o:.3f}') for dt, n, e, at, est, o in table])

    rows10, rows1 = euler(10.0), euler(1.0)
    step = round(SAMPLE)
    samples = [(t, analytic(t), T10, rows1[i * step][1]) for i, (t, T10) in enumerate(rows10)]
    write_csv(out / 'trajectory.csv', ('time_s', 'analytic_K', 'euler_dt10_K', 'euler_dt1_K', 'error_dt10_K', 'error_dt1_K'),
              [(f'{t:g}', f'{a:.6f}', f'{e10:.6f}', f'{e1:.6f}', f'{e10 - a:.6f}', f'{e1 - a:.6f}') for t, a, e10, e1 in samples])
    ts = [s[0] for s in samples]
    svgplot.line_chart(
        out / 'error_vs_time.svg',
        [{'name': 'Euler dt = 10 s', 'x': ts, 'y': [s[2] - s[1] for s in samples]},
         {'name': 'Euler dt = 1 s', 'x': ts, 'y': [s[3] - s[1] for s in samples]}],
        title='ThermalPlant: explicit Euler minus analytic solution',
        desc='Difference between the explicit Euler solution and the analytic solution of ThermalPlant (C 1000 J/K, G 10 W/K, Q 500 W, start 293.15 K) over 600 s. For a 10 s step the difference peaks at 0.96 K at t = 100 s, the time constant, then decays; for a 1 s step the peak is 0.0924 K. The dashed lines are the CI record of the FMU for the two steps.',
        x_label='time (s)', y_label='Euler - analytic (K)', y_min=0.0, y_max=1.1,
        hlines=((CI_ERRORS[0], 'CI record, dt 10 s: 0.96 K', '4 3'), (CI_ERRORS[1], 'CI record, dt 1 s: 0.0924 K', '2 3')))

    grid = [euler_error(dt)[0] for dt in FIGURE_DTS]
    svgplot.line_chart(
        out / 'error_vs_dt.svg',
        [{'name': 'Euler largest error', 'x': list(FIGURE_DTS), 'y': grid},
         {'name': 'dT dt/(2 e tau) (first order)', 'x': list(FIGURE_DTS), 'y': [first_order(dt) for dt in FIGURE_DTS]},
         {'name': 'CI record of the FMU', 'x': list(CI_DTS), 'y': list(CI_ERRORS), 'kind': 'scatter'}],
        title='ThermalPlant: largest Euler error against the step size',
        desc='Largest absolute difference between explicit Euler and the analytic solution of ThermalPlant over 600 s, for step sizes from 0.5 to 10 s. The curve is close to a straight line through the origin that follows dT dt/(2 e tau); the two markers are the CI record of the FMU at 10 s and 1 s.',
        x_label='step size dt (s)', y_label='largest error (K)', x_min=0.0, y_min=0.0)

    # the first step by hand, and the C thermal FMU case of the exercise (TEnv 300 K, Q 50 W, T0 293.15 K, 100 s)
    t1 = T0 + 10.0 * (G * (T_ENV - T0) + Q) / C
    t_exact = analytic(10.0)
    c_fmu = 305.0 + (293.15 - 305.0) * math.exp(-1.0)
    return {
        'c': f'{C:g}', 'g': f'{G:g}', 'tau': f'{TAU:g}', 't_eq': f'{T_EQ:.2f}', 'delta': f'{T_EQ - T0:g}',
        'q': f'{Q:g}', 't_env': f'{T_ENV:.2f}', 'stop': f'{STOP:g}',
        'step1_euler': f'{t1:.2f}', 'step1_exact': f'{t_exact:.4f}', 'step1_diff': f'{t1 - t_exact:.4f}',
        'err10': f'{errors[10.0]:.5f}', 'err5': f'{errors[5.0]:.5f}', 'err2': f'{errors[2.0]:.4f}', 'err1': f'{errors[1.0]:.6f}',
        'err05': f'{errors[0.5]:.5f}',
        'at10': f'{times[10.0]:g}', 'ratio_10_1': f'{errors[10.0] / errors[1.0]:.1f}', 'ratio_5_1': f'{errors[5.0] / errors[1.0]:.1f}',
        'est10': f'{first_order(10.0):.4f}', 'est1': f'{first_order(1.0):.5f}',
        'order_10_5': f'{table[1][5]:.2f}',
        'step_tol': f'{tolerance_step():.2f}',
        'c_fmu_100s': f'{c_fmu:.2f}', 'rows10': str(len(rows10)),
        'ci_gap10': f'{abs(errors[10.0] - CI_ERRORS[0]):.5f}', 'ci_gap1': f'{abs(errors[1.0] - CI_ERRORS[1]):.6f}',
    }


def CLAIMS(values):
    v = values
    return [v[k] for k in (
        'tau', 't_eq', 'delta', 'step1_euler', 'step1_exact', 'step1_diff', 'err10', 'err5', 'err2', 'err1', 'at10',
        'ratio_10_1', 'est10', 'est1', 'order_10_5', 'step_tol', 'c_fmu_100s', 'ci_gap10', 'ci_gap1')]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
