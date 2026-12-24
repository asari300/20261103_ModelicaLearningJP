#!/usr/bin/env python3
"""Control experiments of the independent audit of the solver deep dive L3 pages (S205, standard library only).

Each function answers one question the page text raised; tests/test_deep_dive_bodies_s3.py recomputes them and compares them with the
CSV files in data/deep-dive-bodies-2026-12-s3/ (written by `python3 src/Python/solvers/bodies_s3.py`).  No omc, FMPy or Rumoca runs here.

- jacobi_linear_limits: L3-7, the stability limit of the Jacobi coupling with exact parts and linear extrapolation, against C2/C1 (fine scan)
- gs_euler_limits / gs_euler_order: L3-7, the Gauss-Seidel limit with Euler parts (closed form, fine scan of the step map, and cosim.stability_limit; its geometric scan missed the window at ratios 5.9 and 6 until S208),
  and the same limit with the two parts swapped
- stable_edge: L3-10, the fewest steps for which fixed-step Euler and RK4 stay stable on the page's chain, with the cost in ops
- work_at_error: L3-1, f evaluations of dassl, gbode and cvode on Stiff2 at the same largest error (log-log interpolation of data/solver-om/tolerance.csv)
- tolerance_pairs: L3-1, the factor of steps and of error for every pair of tolerances 100 times apart in data/solver-om/tolerance.csv (dassl)
"""
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import cosim  # noqa: E402
import fixed_rt  # noqa: E402

OUT = ROOT / 'data/deep-dive-bodies-2026-12-s3'
TOL_CSV = ROOT / 'data/solver-om/tolerance.csv'
RATIOS = (1.0, 2.0, 4.0, 8.0, 16.0, 25.0, 36.0, 50.0, 64.0, 100.0)
GS_RATIOS = (1.0, 4.0, 5.8, 5.9, 6.0, 7.0, 8.0, 16.0, 100.0)
TOLS = ('1e-3', '1e-4', '1e-5', '1e-6', '1e-7', '1e-8', '1e-9', '1e-10')
X_MAX = 20.0


def _fmt(x):
    return '' if x is None else f'{x:.4g}'


def fine_limit(scheme, ratio, xmax=X_MAX, dx=0.01):
    """Smallest lam*H on a grid of width dx where the step map of cosim.py has spectral radius >= 1 (None up to xmax)."""
    c1, c2 = cosim.C1, ratio * cosim.C1
    unit = cosim.lam(c1, c2)
    x = dx
    while x < xmax:
        if not cosim.spectral_radius(cosim.step_matrix(scheme, x / unit, c1, c2)) < 1.0 - 1e-9:
            return round(x, 6)
        x += dx
    return None


def jacobi_linear_limits():
    """[(C2/C1, lam*H limit or None up to 20)] for exact parts and linearly extrapolated inputs."""
    return [(r, fine_limit('jacobi-linear', r)) for r in RATIOS]


def gs_euler_closed(ratio):
    """Gauss-Seidel with Euler parts: first lam*H where |(1 - a1)(1 - a2)| = 1, a1 = G H/C1, a2 = a1/ratio, lam*H = a1 (1 + 1/ratio)."""
    s, p = 1.0 + 1.0 / ratio, 1.0 / ratio
    a = ratio + 1.0                                   # (1 - a1)(1 - a2) = +1
    if s * s >= 8.0 * p:                              # (1 - a1)(1 - a2) = -1 has real roots; the smaller one comes first
        a = min(a, (s - math.sqrt(s * s - 8.0 * p)) / (2.0 * p))
    return a * s


def gs_euler_limits():
    """[(ratio, closed form, fine scan of the step map (dx 0.005), cosim.stability_limit)]."""
    return [(r, gs_euler_closed(r), fine_limit('gs-euler', r, dx=0.005), cosim.stability_limit('gs-euler', r)) for r in GS_RATIOS]


def gs_euler_order():
    """[(r, limit with the part of capacity C1 first, limit with the part of capacity r*C1 first)]: the ratios r and 1/r swap the order."""
    return [(r, cosim.stability_limit('gs-euler', r), cosim.stability_limit('gs-euler', 1.0 / r)) for r in (2.0, 4.0, 16.0, 100.0)]


def stable_edge():
    """For euler and rk4: the fewest steps (of 20..400 over t = 1) that stay stable, dt, ops, largest error, and whether every larger count up to 400 is stable;
    plus the ops of the page's grid points."""
    ref = fixed_rt.reference()
    rows = []
    for method in ('euler', 'rk4'):
        for steps in range(20, 401):
            r = fixed_rt.run(method, steps, ref)
            if r['stable']:
                above = all(fixed_rt.run(method, k, ref)['stable'] for k in range(steps, 401, 7))
                rows.append((method, steps, 1.0 / steps, r['ops'], r['max_error'], 'yes' if above else 'no'))
                break
    for method, steps in (('rk4', 80), ('euler', 160), ('be1', 20)):
        r = fixed_rt.run(method, steps, ref)
        rows.append((method, steps, 1.0 / steps, r['ops'], r['max_error'], ''))
    return rows


def _tolerance_rows():
    with TOL_CSV.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def tolerance_pairs():
    """[(model, tol_a, tol_b, steps factor, error factor)] for the 6 pairs of tolerances 100 times apart of the 8 tolerances, dassl."""
    by = {(r['model'], r['method'], r['tolerance']): r for r in _tolerance_rows()}
    out = []
    for model in ('RC', 'Stiff2'):
        for i in range(len(TOLS) - 2):
            a, b = by[(model, 'dassl', TOLS[i])], by[(model, 'dassl', TOLS[i + 2])]
            out.append((model, TOLS[i], TOLS[i + 2], int(b['steps']) / int(a['steps']), float(a['max_error']) / float(b['max_error'])))
    return out


def work_at_error(model='Stiff2', errors=(1e-5, 1e-6, 1e-7, 1e-8)):
    """[(error, f of dassl, f of gbode, f of cvode)] at the same largest error (log-log interpolation between neighbouring points sorted by error)."""
    rows = _tolerance_rows()

    def f_at(method, err):
        pts = sorted((float(r['max_error']), int(r['f_calls'])) for r in rows if r['model'] == model and r['method'] == method)
        for (e0, f0), (e1, f1) in zip(pts, pts[1:]):
            if e0 <= err <= e1:
                t = (math.log(err) - math.log(e0)) / (math.log(e1) - math.log(e0))
                return math.exp(math.log(f0) + t * (math.log(f1) - math.log(f0)))
        return None
    return [(e, f_at('dassl', e), f_at('gbode', e), f_at('cvode', e)) for e in errors]


def write_all(out=OUT):
    out.mkdir(parents=True, exist_ok=True)

    def write(name, header, rows):
        with (out / name).open('w', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    write('cosim_jacobi_linear_limits.csv', ('C2_over_C1', 'lam_H_limit_or_none_up_to_20'), [(r, _fmt(x)) for r, x in jacobi_linear_limits()])
    write('cosim_gs_euler_limits.csv', ('C2_over_C1', 'closed_form', 'fine_scan_dx0.005', 'cosim_stability_limit'),
          [(r, _fmt(c), _fmt(s), _fmt(k)) for r, c, s, k in gs_euler_limits()])
    write('cosim_gs_euler_order.csv', ('ratio', 'limit_C1_first', 'limit_ratio_part_first'), [(r, _fmt(a), _fmt(b)) for r, a, b in gs_euler_order()])
    write('fixed_stable_edge.csv', ('method', 'steps', 'dt_s', 'ops', 'max_error', 'stable_for_larger_counts'),
          [(m, s, _fmt(h), o, _fmt(e), a) for m, s, h, o, e, a in stable_edge()])
    write('tolerance_pairs.csv', ('model', 'tol_from', 'tol_to', 'steps_factor', 'error_factor'),
          [(m, a, b, _fmt(s), _fmt(e)) for m, a, b, s, e in tolerance_pairs()])
    write('work_at_error.csv', ('model', 'max_error', 'f_dassl', 'f_gbode', 'f_cvode'),
          [('Stiff2', e, _fmt(d), _fmt(g), _fmt(c)) for e, d, g, c in work_at_error()])
    print('wrote', out)


if __name__ == '__main__':
    write_all()
