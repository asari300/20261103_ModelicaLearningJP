#!/usr/bin/env python3
"""Chapters 26 and 27: CI records drawn as figures (OpenFOAM solid-slab convergence, Rumoca against the analytic solution).

OpenFOAM is not run here (it is not installed on this machine; ADR-0002, ADR-0004).  The error values of the
mesh and time-step refinement are copied from the record of the `openfoam` job (run 42460522590) into RECORDED
and are only read back.  What is computed here is read-only and does not need OpenFOAM:

- the analytic series and the independent 1-D finite-volume model of src/OpenFOAM/solid-slab/check.py
  (imported, not rewritten) give the temperature profile and a cross-check of the recorded errors;
- the exchange of src/Python/openfoam/field_adapter.py runs on the synthetic fixture
  src/OpenFOAM/fixtures/synthetic-field (a hand-written field, not solver output).

Chapter 27 (fig_rumoca) reads the record of the `rumoca` job (run 42466555449) the same way.  Rumoca is not installed
here and is not run; the analytic solution exp(-k t) and an explicit Euler loop are stdlib arithmetic, and k is read
from src/Modelica/rumoca/Decay.mo by the function verify_decay.py uses (imported, not rewritten).

One function per figure (fig_space, fig_time, fig_profile, fig_rumoca) so that another chapter can add its own.
"""
import csv
import importlib.util
import math
import shutil
import sys
import tempfile
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/openfoam'))
import field_adapter  # noqa: E402

TOPIC = 'recorded-convergence'
CHAPTERS = ('book/chapters/26-openfoam.md', 'book/exercises/26-openfoam.md',
            'book/chapters/27-rumoca.md', 'book/exercises/27-rumoca.md')

README = 'src/OpenFOAM/solid-slab/README.md'
STATUS = 'doc/reports/STATUS.md'
RUMOCA_README = 'src/Modelica/rumoca/README.md'
RECORDED = (
    # run 42460522590 (S015, 2026-11-08): mesh refinement, dt = 0.0125 s, error against the analytic series at 100 s
    ('0.098342', README, 'run 42460522590'),
    ('0.024771', README, 'run 42460522590'),
    ('0.0063351', README, 'run 42460522590'),
    ('3.970', STATUS, 'run 42460522590'),
    ('3.910', STATUS, 'run 42460522590'),
    # same run: time-step refinement on 40 cells, max difference between neighbouring dt
    ('0.0069695', README, 'run 42460522590'),
    ('0.0034818', README, 'run 42460522590'),
    ('0.0017403', README, 'run 42460522590'),
    ('2.002', STATUS, 'run 42460522590'),
    ('2.001', STATUS, 'run 42460522590'),
    # same run: CFD and 0D coupled for 3000 s (10 s windows, 0D heat capacity 1e5 J/K)
    ('302.793333', README, 'run 42460522590'),
    ('1.35799e7', README, 'run 42460522590'),
    ('1.35798e7', README, 'run 42460522590'),
    ('9.7e-6', README, 'run 42460522590'),
    ('7.5e-5', README, 'run 42460522590'),
    ('1.9e-5', README, 'run 42460522590'),
    # run 42458286935 (S011): the case as it is, 100 s, and a steady copy
    ('0.1124', STATUS, 'run 42458286935'),
    ('0.001', STATUS, 'run 42458286935'),
    # run 42466555449 (S025, 2026-11-08): Rumoca v0.10.4 on Decay.mo, t_end 10 s, --dt 0.1, default tolerance
    ('v0.10.4', RUMOCA_README, 'run 42466555449'),
    ('101', RUMOCA_README, 'run 42466555449'),
    ('0.36787963', RUMOCA_README, 'run 42466555449'),
    ('0.36787944', RUMOCA_README, 'run 42466555449'),
    ('1.94e-7', RUMOCA_README, 'run 42466555449'),
    ('1.9e-7', STATUS, 'run 42466555449'),
)

L = 1.0                      # m, slab length (blockMeshDict)
DT_SPACE = 0.0125            # s, step of the mesh refinement
SPACE = ((20, 0.098342), (40, 0.024771), (80, 0.0063351))               # cells, max error K (recorded)
SPACE_RATIO = ('3.970', '3.910')                                         # recorded
N_TIME = 40                  # cells of the time-step refinement
TIME = ((1.0, 0.0069695), (0.5, 0.0034818), (0.25, 0.0017403))          # dt s, max |T_dt - T_dt/2| K (recorded)
TIME_RATIO = ('2.002', '2.001')                                          # recorded
T_END = 100.0                # s
PROFILE_TIMES = (100.0, 1000.0, 20000.0)
T0D_END, CAP, T0D_START = 302.793333, 1e5, 300.0                       # recorded: K, J/K, K
HOT_WALL_J = 1.35799e7                                                   # recorded
# Rumoca v0.10.4, run 42466555449, job rumoca: the rows the step "simulation" printed with head -n 4 / tail -n 2 of Decay.csv
# (read with `gh run view 42466555449 --job 128688529812 --log`, 2026-12-03).  The other 97 rows were not kept.
RUMOCA_LOG_ROWS = ((0.0, 1.0), (0.1, 0.9900498356586674), (0.2, 0.98019867522383),
                   (9.9, 0.3715768791695538), (10.0, 0.36787962728322426))
RUMOCA_MAX_ERROR = 1.9403256468208951e-07   # recorded: verify_decay.py "max_error" in the same job (README: 1.94e-7)
RUMOCA_DT, RUMOCA_T_END = 0.1, 10.0         # --dt (101 points in the CI log; its meaning is not documented) and --t-end of the CI command
EX = dict(areas=[2, 3], dt_s=5, temperature_k=300, capacity_j_k=100)     # exercise: fixture exchange


def _slab():
    """src/OpenFOAM/solid-slab/check.py, loaded under its own name (precice-slab has a check.py too)."""
    spec = importlib.util.spec_from_file_location('solid_slab_check', ROOT / 'src/OpenFOAM/solid-slab/check.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write(path, header, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def _ratios(values):
    return [values[i] / values[i + 1] for i in range(len(values) - 1)]


def _reference(x0, y0, slope, xs):
    return [y0 + slope * (x - x0) for x in xs]


def fig_space(out, slab):
    """Error against the analytic series versus cell width, log-log, with a slope-2 line."""
    ns, errs = [n for n, _ in SPACE], [e for _, e in SPACE]
    hs = [L / n for n in ns]
    ratios = _ratios(errs)
    if [f'{r:.3f}' for r in ratios] != list(SPACE_RATIO):
        raise AssertionError('the recorded errors do not give the recorded ratios')
    orders = [math.log2(r) for r in ratios]
    # the independent 1-D model of check.py, same scheme and the same dt, against the recorded errors
    py = [max(abs(v - slab.exact((i + 0.5) / n, T_END)) for i, v in enumerate(slab.fv_1d(T_END, DT_SPACE, n))) for n in ns]
    diff = [abs(p - e) for p, e in zip(py, errs)]
    _write(out / 'convergence_space.csv', ('n_cells', 'h_m', 'dt_s', 'ci_error_K', 'python_1d_error_K', 'abs_difference_K'),
           [(n, f'{h:.4f}', f'{DT_SPACE:g}', f'{e:.7g}', f'{p:.7g}', f'{d:.1e}') for n, h, e, p, d in zip(ns, hs, errs, py, diff)])
    xs = [math.log10(h) for h in hs]
    ys = [math.log10(e) for e in errs]
    svgplot.line_chart(
        out / 'convergence_space.svg',
        [{'name': 'CI record (OpenFOAM 12)', 'x': xs, 'y': ys, 'kind': 'scatter'},
         {'name': 'slope 2 (second order)', 'x': xs, 'y': _reference(xs[0], ys[0], 2.0, xs), 'kind': 'line'}],
        title='Mesh refinement of the solid slab (CI record)',
        desc='Common logarithm of the maximum error against the analytic series at 100 s versus the common logarithm of the cell width, for 20, 40 and 80 cells and a time step of 0.0125 s. The three recorded points lie close to a line of slope 2, the second order of the scheme. Values copied from the record of CI run 42460522590; OpenFOAM is not run here.',
        x_label='log10 of cell width (m)', y_label='log10 of max error (K)')
    return {
        'h': [f'{h:g}' for h in hs], 'err': [f'{e:g}' for _, e in SPACE], 'ratio': list(SPACE_RATIO),
        'order': [f'{o:.2f}' for o in orders], 'py_err': [f'{p:.6f}' for p in py],
        'py_max_diff': max(diff),
    }


def fig_time(out, slab):
    """Difference between neighbouring time steps versus dt, log-log, with a slope-1 line."""
    dts, ds = [d for d, _ in TIME], [v for _, v in TIME]
    ratios = _ratios(ds)
    if [f'{r:.3f}' for r in ratios] != list(TIME_RATIO):
        raise AssertionError('the recorded differences do not give the recorded ratios')
    orders = [math.log2(r) for r in ratios]
    runs = [slab.fv_1d(T_END, dt, N_TIME) for dt in (1.0, 0.5, 0.25, 0.125)]
    py = [max(abs(a - b) for a, b in zip(runs[i], runs[i + 1])) for i in range(3)]
    diff = [abs(p - v) for p, v in zip(py, ds)]
    _write(out / 'convergence_time.csv', ('dt_s', 'n_cells', 'ci_difference_K', 'python_1d_difference_K', 'abs_difference_K'),
           [(f'{dt:g}', N_TIME, f'{v:.7g}', f'{p:.7g}', f'{d:.1e}') for dt, v, p, d in zip(dts, ds, py, diff)])
    xs = [math.log10(d) for d in dts]
    ys = [math.log10(v) for v in ds]
    svgplot.line_chart(
        out / 'convergence_time.svg',
        [{'name': 'CI record (OpenFOAM 12)', 'x': xs, 'y': ys, 'kind': 'scatter'},
         {'name': 'slope 1 (first order)', 'x': xs, 'y': _reference(xs[0], ys[0], 1.0, xs), 'kind': 'line'}],
        title='Time step refinement of the solid slab (CI record)',
        desc='Common logarithm of the maximum difference between solutions with time steps dt and dt/2 at 100 s on 40 cells, versus the common logarithm of dt, for dt of 1, 0.5 and 0.25 s. The three recorded points lie on a line of slope 1, the first order of the implicit Euler scheme. Values copied from the record of CI run 42460522590; OpenFOAM is not run here.',
        x_label='log10 of time step (s)', y_label='log10 of max difference (K)')
    return {
        'dt': [f'{d:g}' for d in dts], 'diff': [f'{v:g}' for _, v in TIME], 'ratio': list(TIME_RATIO),
        'order': [f'{o:.2f}' for o in orders], 'py_first': f'{py[0]:.7f}'.rstrip('0'), 'py_max_diff': max(diff),
    }


def fig_profile(out, slab):
    """Analytic temperature of the slab at 100, 1000 and 20000 s (check.exact), and the diffusion length."""
    xs = [i / 40 for i in range(41)]
    cols = [[slab.exact(x, t) for x in xs] for t in PROFILE_TIMES]
    steady = [slab.T_HOT - 10 * x for x in xs]
    if max(abs(a - b) for a, b in zip(cols[-1], steady)) > 1e-6:
        raise AssertionError('the series at 20000 s is not the steady line')
    _write(out / 'profile.csv', ('x_m',) + tuple(f'T_{t:g}s_K' for t in PROFILE_TIMES),
           [(f'{x:.3f}',) + tuple(f'{c[i]:.4f}' for c in cols) for i, x in enumerate(xs)])
    svgplot.line_chart(
        out / 'profile.svg',
        [{'name': f't = {t:g} s', 'x': xs, 'y': c} for t, c in zip(PROFILE_TIMES, cols)],
        title='Analytic temperature of the slab',
        desc='Analytic series solution of the one-dimensional heat conduction in the slab at 100, 1000 and 20000 s. The hot wall at x = 0 is 310 K, the cold wall at x = 1 m is 300 K and the initial temperature is 300 K. At 100 s only the part near the hot wall has warmed up; at 20000 s the profile is the straight steady line 310 - 10 x.',
        x_label='x (m)', y_label='temperature (K)', y_min=299.0, y_max=311.0)
    alpha = slab.ALPHA
    length = math.sqrt(alpha * T_END)
    return {'alpha': f'{alpha * 1e5:.2f}e-5', 'length': f'{length:.3f}', 'cells_in_length': f'{length / (L / SPACE[0][0]):.1f}',
            'q_steady': f'{slab.K * 1.0 * (slab.T_HOT - slab.T_COLD) / L:.0f}'}


def _verify_decay():
    """src/Modelica/rumoca/verify_decay.py, for k_from_model (it reads Decay.mo)."""
    spec = importlib.util.spec_from_file_location('verify_decay', ROOT / 'src/Modelica/rumoca/verify_decay.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sci(value, digits=3):
    """Always scientific, without the leading zero of the exponent: 2.5e-07 -> 2.5e-7."""
    return f'{value:.{digits - 1}e}'.replace('e-0', 'e-').replace('e+0', 'e+')


def fig_rumoca(out):
    """Chapter 27: Rumoca's recorded rows against exp(-k t), and explicit Euler with the same 0.1 s as a yardstick."""
    k = _verify_decay().k_from_model()
    steps = round(RUMOCA_T_END / RUMOCA_DT)
    gain = 1.0 - k * RUMOCA_DT                       # chapter 5: explicit Euler multiplies x by 1 + lambda dt
    times = [round(n * RUMOCA_DT, 1) for n in range(steps + 1)]
    exact = [math.exp(-k * t) for t in times]
    euler = [gain ** n for n in range(steps + 1)]
    euler_err = [abs(e - a) for e, a in zip(euler, exact)]
    if euler_err.index(max(euler_err)) != steps:
        raise AssertionError('the explicit Euler error is expected to peak at t_end')
    recorded = {t: x for t, x in RUMOCA_LOG_ROWS}
    rumoca_err = {t: abs(x - math.exp(-k * t)) for t, x in RUMOCA_LOG_ROWS}
    if f'{recorded[10.0]:.8f}' != '0.36787963' or f'{math.exp(-k * 10.0):.8f}' != '0.36787944':
        raise AssertionError('the rows of the CI log differ from the values in src/Modelica/rumoca/README.md')
    if max(rumoca_err.values()) > RUMOCA_MAX_ERROR:
        raise AssertionError('a recorded row is further from exp(-k t) than the recorded maximum error')
    _write(out / 'rumoca_decay.csv', ('t_s', 'rumoca_ci_x', 'analytic_x', 'rumoca_error', 'euler_dt0p1_x', 'euler_error'),
           [(f'{t:g}', f'{recorded[t]:.10g}' if t in recorded else '', f'{a:.10g}',
             f'{rumoca_err[t]:.3e}' if t in recorded else '', f'{e:.10g}', f'{d:.3e}')
            for t, a, e, d in zip(times, exact, euler, euler_err)])
    shown = [t for t, _ in RUMOCA_LOG_ROWS if t > 0]      # t = 0 is exact, and has no logarithm
    svgplot.line_chart(
        out / 'rumoca_decay.svg',
        [{'name': 'explicit Euler, step 0.1 s (Python)', 'x': times[1:], 'y': [math.log10(d) for d in euler_err[1:]], 'kind': 'line'},
         {'name': 'Rumoca v0.10.4, 4 rows of the CI log', 'x': shown, 'y': [math.log10(rumoca_err[t]) for t in shown], 'kind': 'scatter'}],
        title='Rumoca against the analytic solution (CI record)',
        desc='Common logarithm of the absolute error against exp(-0.1 t) for the decay model, over 0 to 10 s. The explicit Euler line with a step of 0.1 s, computed in Python, rises from about 5e-5 to 1.8e-3. The four recorded rows of the Rumoca CI log lie at 1.9e-9 at 0.1 and 0.2 s and 1.9e-7 at 9.9 and 10 s, about four orders of magnitude below Euler at 10 s. A horizontal line marks the recorded maximum error 1.94e-7 over 101 points. Values from CI run 42466555449; Rumoca is not run here.',
        x_label='time (s)', y_label='log10 of error (-)', hlines=((math.log10(RUMOCA_MAX_ERROR), 'CI max error 1.94e-7', '7 4'),))
    return {
        'k': f'{k:g}', 'points': f'{steps + 1}', 'x10': f'{recorded[10.0]:.8f}', 'exact10': f'{math.exp(-k * 10.0):.8f}',
        'diff10': _sci(rumoca_err[10.0]), 'diff99': _sci(rumoca_err[9.9]), 'diff01': _sci(rumoca_err[0.1]),
        'rel10': _sci(rumoca_err[10.0] / math.exp(-k * 10.0), 2),
        # S099: the difference of the two printed 8-digit numbers is not the difference of the full-precision values
        'diff10_8digit': _sci(float(f'{recorded[10.0]:.8f}') - float(f'{math.exp(-k * 10.0):.8f}'), 2),
        'x10_full': f'{recorded[10.0]:.9f}',
        'n_log_rows': f'{sum(1 for t, _ in RUMOCA_LOG_ROWS if t > 0)}',
        'gain': f'{gain:g}', 'euler10': f'{euler[steps]:.5f}', 'euler_err': _sci(euler_err[steps], 3),
        'euler_ratio': f'{round(euler_err[steps] / RUMOCA_MAX_ERROR, -2):.0f}',
    }


def exchange_example():
    """The exercise: wallHeatFlux [10, 20] W/m2 on areas [2, 3] m2, 5 s, 100 J/K, 300 K (synthetic fixture, not solver output)."""
    with tempfile.TemporaryDirectory() as tmp:
        case = Path(tmp) / 'case'
        shutil.copytree(ROOT / 'src/OpenFOAM/fixtures/synthetic-field', case)
        r = field_adapter.exchange(case, '5/wallHeatFlux', '5/T', patch='cold', area_unit='m2', step=0, time_s=5, **EX)
    if (r['power_w'], r['external_energy_j'], r['temperature_k']) != (-80.0, -400.0, 296.0):
        raise AssertionError('the fixture exchange changed')
    return {'q_in': f'{-r["power_w"]:.0f}', 'power_0d': f'{r["power_w"]:.0f}', 'energy_0d': f'{r["external_energy_j"]:.0f}',
            't_after': f'{r["temperature_k"]:.0f}'}


def coupling():
    """Numbers derived from the recorded coupling run: the energy that reached the 0D heat capacity."""
    gained = (T0D_END - T0D_START) * CAP
    return {'gained_j': f'{gained:.0f}', 'share': f'{100.0 * gained / HOT_WALL_J:.1f}'}


def build(out):
    out = Path(out)
    slab = _slab()
    v = {}
    v['space'] = fig_space(out, slab)
    v['time'] = fig_time(out, slab)
    v['profile'] = fig_profile(out, slab)
    v['rumoca'] = fig_rumoca(out)
    v['exchange'] = exchange_example()
    v['coupling'] = coupling()
    # the independent model reproduces the CI record to the digits written in the record
    if max(v['space']['py_max_diff'], v['time']['py_max_diff']) > 2e-6:
        raise AssertionError('the independent 1-D model differs from the CI record by more than 2e-6 K')
    v['py_max_diff'] = f'{max(v["space"]["py_max_diff"], v["time"]["py_max_diff"]) * 1e6:.1f}e-6'
    return v


def CLAIMS(values):
    s, t, p, e, c, r = (values[k] for k in ('space', 'time', 'profile', 'exchange', 'coupling', 'rumoca'))
    return (s['h'] + s['err'] + s['ratio'] + s['order'] + t['dt'] + t['diff'] + t['ratio'] + t['order']
            + [values['py_max_diff'],
               p['alpha'], p['length'], p['cells_in_length'], p['q_steady'],
               e['q_in'], e['power_0d'], e['energy_0d'], e['t_after'], c['gained_j'], c['share'],
               r['x10'], r['exact10'], r['diff10'], r['diff99'], r['diff01'], r['gain'], r['euler10'], r['euler_err'], r['euler_ratio'],
               # S099: 8 桁の引き算（1.9e-7）と全桁の差（1.86e-7）を文ごとに守る
               f"x(10) は {r['x10']}（全桁 {r['x10_full']}…）、exp(-1) は {r['exact10']} で、全桁の差は {r['diff10']}（8 桁の引き算は {r['diff10_8digit']}）",
               f"ログの {r['n_log_rows']} 行（t = 0 を除く）の差は",
               f"差は {r['diff10']}（ログの全桁 {r['x10_full']}… との差。8 桁の {r['x10']} - {r['exact10']} の引き算は {r['diff10_8digit']}）"])


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
