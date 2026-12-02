#!/usr/bin/env python3
"""Chapter 26: convergence of the OpenFOAM solid-slab, drawn from the CI record.

OpenFOAM is not run here (it is not installed on this machine; ADR-0002, ADR-0004).  The error values of the
mesh and time-step refinement are copied from the record of the `openfoam` job (run 42460522590) into RECORDED
and are only read back.  What is computed here is read-only and does not need OpenFOAM:

- the analytic series and the independent 1-D finite-volume model of src/OpenFOAM/solid-slab/check.py
  (imported, not rewritten) give the temperature profile and a cross-check of the recorded errors;
- the exchange of src/Python/openfoam/field_adapter.py runs on the synthetic fixture
  src/OpenFOAM/fixtures/synthetic-field (a hand-written field, not solver output).

One function per figure (fig_space, fig_time, fig_profile) so that another chapter can add its own.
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
CHAPTERS = ('book/chapters/26-openfoam.md', 'book/exercises/26-openfoam.md')

README = 'src/OpenFOAM/solid-slab/README.md'
STATUS = 'doc/reports/STATUS.md'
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
    v['exchange'] = exchange_example()
    v['coupling'] = coupling()
    # the independent model reproduces the CI record to the digits written in the record
    if max(v['space']['py_max_diff'], v['time']['py_max_diff']) > 2e-6:
        raise AssertionError('the independent 1-D model differs from the CI record by more than 2e-6 K')
    v['py_max_diff'] = f'{max(v["space"]["py_max_diff"], v["time"]["py_max_diff"]) * 1e6:.1f}e-6'
    return v


def CLAIMS(values):
    s, t, p, e, c = (values[k] for k in ('space', 'time', 'profile', 'exchange', 'coupling'))
    return (s['h'] + s['err'] + s['ratio'] + s['order'] + t['dt'] + t['diff'] + t['ratio'] + t['order']
            + [values['py_max_diff'],
               p['alpha'], p['length'], p['cells_in_length'], p['q_steady'],
               e['q_in'], e['power_0d'], e['energy_0d'], e['t_after'], c['gained_j'], c['share']])


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
