"""Records behind the independent audit of the bodies of optimization/l1-*.md (S202), stdlib only, no omc.

Every section recomputes one claim of a page with a different setup (another seed, another interval, a finer grid, a control)
and writes a CSV under data/deep-dive-bodies-2026-12-o1/.  Usage: python3 bodies_o1.py <section> [<section> ...]
Sections: periodic morris lm golden jitter steepest fdstop penalty degrees flags horizon
"""
import csv
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe  # noqa: E402
import gradient as gr  # noqa: E402
import horizon as hz  # noqa: E402
import identify as idf  # noqa: E402
import multifid  # noqa: E402
import pareto as pa  # noqa: E402
import search as sr  # noqa: E402
import sensitivity as sens  # noqa: E402
import surrogate as sg  # noqa: E402
import validate as va  # noqa: E402

OUT = Path(__file__).resolve().parents[3] / 'data' / 'deep-dive-bodies-2026-12-o1'
ident = idf.ident


def write(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def g(x):
    return f'{x:.6g}'


# --- L1-1: a smooth function on which the 4 x 4 midpoint grid loses (aliasing) ------------------------------------------

def periodic_rows(reps=200, seed=doe.SEED):
    """f(u) = cos(2 pi 4 u0): true mean 0.  The midpoint grid of 4 per axis sits at the same phase of every period."""
    f = lambda u: math.cos(2.0 * math.pi * 4.0 * u[0])
    grid = sum(f(u) for u in doe.midpoint_grid(4)) / 16.0
    rows = [('midpoint grid 4x4', 16, g(abs(grid)))]
    for name, maker in (('random', doe.random_design), ('latin hypercube', doe.latin_hypercube)):
        errs = [sum(f(u) for u in maker(16, 2, random.Random(seed + k))) / 16.0 for k in range(reps)]
        rows.append((name, 16, g(math.sqrt(sum(e * e for e in errs) / reps))))
    return rows


# --- L1-2: Morris with other seeds ------------------------------------------------------------------------------------

def morris_rows(seeds=range(1000, 1030)):
    rows = []
    for seed in seeds:
        summary, _ = sens.room_morris(seed=seed)
        row = [seed]
        for out in (0, 1):
            row += [g(summary[i][out][0]) for i in range(5)]
        row += [g(summary[i][1][1] / summary[i][1][0]) if summary[i][1][0] else 'nan' for i in range(5)]
        rows.append(row)
    return rows


MORRIS_HEADER = (['seed'] + [f'mu_energy_{n}' for n in ('R', 'cap', 'setpoint', 'cop', 'capacity')]
                 + [f'mu_deviation_{n}' for n in ('R', 'cap', 'setpoint', 'cop', 'capacity')]
                 + [f'sigma_over_mu_deviation_{n}' for n in ('R', 'cap', 'setpoint', 'cop', 'capacity')])


# --- L1-3: Levenberg-Marquardt is not a shortened Gauss-Newton step -----------------------------------------------------

def lm_rows():
    ts = ident.sample_times()
    y = ident.measure(random.Random(ident.SEED))
    rows = []
    for start in ((60.0, 1.6e6), (50.0, 2.0e6)):
        gg, cc = start
        j = idf.jacobian(ts, gg, cc)
        res = [v - ident.response(t, cc, gg) for t, v in zip(ts, y)]
        a = idf.normal_matrix(j)
        b = [sum(row[i] * r for row, r in zip(j, res)) for i in range(2)]
        gn = idf.solve(a, b)
        for lam in (1e-3, 0.1, 1.0, 10.0):
            lm = idf.solve([[a[0][0] * (1 + lam), a[0][1]], [a[1][0], a[1][1] * (1 + lam)]], b)
            cos = (gn[0] * lm[0] + gn[1] * lm[1]) / math.hypot(*gn) / math.hypot(*lm)
            rows.append((f'{start[0]:g}/{start[1]:g}', g(lam), f'{cos:.6f}', f'{math.hypot(*lm) / math.hypot(*gn):.4f}'))
    return rows


# --- L1-4: golden section on the two-valley function, and the size of the integrator's jitter -------------------------------

INTERVALS = ((-2, 2), (-2, 3), (-1.5, 3), (-1.4, 2.5), (-1.31, 2), (-3, 1.2), (-1.35, 1.5), (-2, 1.4))


def golden_rows():
    rows = []
    for a, b in INTERVALS:
        x, fx, n = sr.golden_section(sr.bimodal, a, b, 1e-6)
        rows.append((a, b, f'{x:.4f}', f'{fx:.4f}', n))
    return rows


def jitter_rows():
    """Wiggle of SSE_numerical - SSE_closed_form for C changing by 1e-10 relative per step (a line removed), against the column
    'largest SSE error' of the L1-4 table and the gradient error at h = 1e-10."""
    ts, y = sr.data()
    exact = sr.sse_of_c(ts, y)
    errs, _ = sr.gradient_errors(ts, y)
    rows = []
    for tol in sr.GRAD_TOLS:
        num = sr.noisy_objective(ts, y, tol)
        cs = [sr.GRAD_C * (1 + 1e-10 * (i - 20)) for i in range(41)]
        d = [num(c) - exact(c) for c in cs]
        xs = list(range(41))
        mx, md = sum(xs) / 41, sum(d) / 41
        slope = sum((x - mx) * (v - md) for x, v in zip(xs, d)) / sum((x - mx) ** 2 for x in xs)
        jitter = max(abs(v - md - slope * (x - mx)) for x, v in zip(xs, d))
        column = sr.objective_noise(ts, y, tol)
        rows.append((g(tol), g(jitter), g(column), g(errs[tol][3])))
    return rows


# --- L1-5: raw steepest descent, and the stop of BFGS with a finite-difference gradient ----------------------------------

def steepest_rows():
    ts, y = gr.data()
    raw = [r for r in gr.compare_methods(ts, y) if r['variables'] == 'raw' and r['method'] == 'steepest'][0]
    lo, hi = 10.0, 500.0
    f = lambda gg: idf.sse_gc(ts, y, gg, 1.6e6)
    for _ in range(200):
        a, b = lo + (hi - lo) * 0.382, lo + (hi - lo) * 0.618
        if f(a) < f(b):
            hi = b
        else:
            lo = a
    gm = (lo + hi) / 2.0
    return [('steepest descent, raw variables, 300 iterations', g(raw['x'][0]), g(raw['x'][1]), g(raw['f'])),
            ('minimum over G at C = 1.6e6', g(gm), '1.6e+06', g(f(gm)))]


def fdstop_rows():
    ts, y = gr.data()
    rows = []
    for tol in (None, 1e-3, 1e-5, 1e-7, 1e-9):
        for h in (1e-4, 1e-6, 1e-8):
            r = gr.fd_bfgs(ts, y, tol, h)
            rows.append(('closed form' if tol is None else g(tol), g(h), r['iterations'], r['evals'], r['stopped']))
    return rows


# --- L1-7: quadratic penalty with a continuous weight w ------------------------------------------------------------------

def penalty_rows():
    pts = []
    for i in range(61):
        w = 0.05 * (4.0 ** (i / 60.0))
        r = hz.run_gradient(1, pa.R_ROOM, w)
        pts.append((pa.cap.PRICE * r['energy'], r['dev'], w))
    rows = []
    for mu in (0.1, 0.3, 1.0, 10.0, 100.0):
        c, d, w = min(pts, key=lambda p: p[0] + mu * max(0.0, p[1] - pa.LIMIT) ** 2)
        rows.append((g(mu), f'{w:.4f}', f'{c:.2f}', f'{d:.3f}', f'{max(0.0, d - pa.LIMIT):.3f}'))
    return rows


# --- L1-10: second order response surface with other Latin hypercube seeds -------------------------------------------------

def degree_rows(seeds=range(300, 330)):
    vpts, vys = sg.validation(30)
    rows = []
    for seed in seeds:
        pts = doe.latin_hypercube(16, 2, random.Random(seed))
        ys = [doe.energy_at(u) for u in pts]
        row = [seed]
        for d in (1, 2, 3, 4):
            coef = sg.fit(pts, ys, d)
            row.append(f'{sg.rms([sg.predict(coef, u, d) - y for u, y in zip(vpts, vys)]):.4f}')
        rows.append(row)
    return rows


# --- L1-13: the two warning rules with the same boundary ----------------------------------------------------------------------

def flag_rows():
    rows = []
    for lag in va.LAGS:
        r = va.study(lag)['rows']
        n = len(r)
        rows.append((f'{lag:g}', g(sum(abs(x['r1']) > 0.33 for x in r) / n), g(sum(x['dw'] < 1.5 for x in r) / n),
                     g(sum(abs(x['r1']) > 0.25 for x in r) / n), g(sum(x['dw'] < 2 * (1 - 0.33) for x in r) / n)))
    return rows


# --- L1-14: does a longer look ahead close the gap between the MPC and dynamic programming (the page's 1 h room)? --------------------

def mpc_plan(temperature, hour, n, weight, resistance):
    """First heat of the N hour look ahead: minimise sum (setpoint - T_k)^2 + w sum q_k^2 over 0 .. MAX_HEAT by exact coordinate descent
    (the objective is quadratic in each q_k); N = 1 is the closed form of the chapter's MPC (run_mpc gives the same J)."""
    mf = multifid
    cap = mf.hv.CAPACITY
    m = min(n, mf.HOURS - hour)
    free = []
    for k in range(m):
        h = hour + k
        outdoor = 5 + 4 * math.sin(2 * math.pi * (h - 8) / 24)
        internal = 0.3 + (0.7 if 8 <= h < 18 else 0.0)
        free.append((outdoor / resistance + internal) / cap)
    a = 1.0 - 1.0 / (resistance * cap)

    def obj(q):
        x, s = temperature, 0.0
        for k in range(m):
            x = a * x + free[k] + q[k] / cap
            s += (mf.hv.SETPOINT - x) ** 2 + weight * q[k] * q[k]
        return s

    q = [0.0] * m
    for _ in range(400):
        old = obj(q)
        for k in range(m):
            lo, hi = list(q), list(q)
            lo[k] -= 1.0
            hi[k] += 1.0
            f0, f1, f2 = obj(q), obj(hi), obj(lo)
            curvature = (f1 + f2 - 2 * f0) / 2.0
            if curvature > 0:
                q[k] = max(0.0, min(mf.hv.MAX_HEAT, q[k] - (f1 - f2) / 2.0 / (2 * curvature)))
        if old - obj(q) < 1e-9 * max(1.0, old):
            break
    return q[0]


def mpc_day(n, weight, resistance=3.0, start=19.0):
    t, total = start, 0.0
    for h in range(multifid.HOURS):
        t, c = multifid.step_model(h, t, mpc_plan(t, h, n, weight, resistance), resistance)
        total += c
    return total


HORIZON_W = tuple(10 ** (-3 + 0.2 * i) for i in range(21))


def horizon_rows(horizons=(1, 2, 4, 8, 24)):
    rows = []
    for n in horizons:
        for w in HORIZON_W:
            rows.append((n, f'{math.log10(w):.1f}', f'{mpc_day(n, w):.2f}'))
    return rows


SECTIONS = {
    'periodic': ('l1_1_periodic_grid.csv', ('design', 'points', 'abs_error_or_rmse_of_the_mean'), periodic_rows),
    'morris': ('l1_2_morris_seeds.csv', MORRIS_HEADER, morris_rows),
    'lm': ('l1_3_lm_direction.csv', ('start_G_C', 'lambda', 'cos_angle_to_gauss_newton', 'length_over_gauss_newton'), lm_rows),
    'golden': ('l1_4_golden_intervals.csv', ('a', 'b', 'x_found', 'f_found', 'evaluations'), golden_rows),
    'jitter': ('l1_4_jitter.csv', ('tol', 'wiggle_max_k2', 'sse_error_column_k2', 'gradient_rel_error_h1e-10'), jitter_rows),
    'steepest': ('l1_5_raw_steepest.csv', ('case', 'G', 'C', 'sse_k2'), steepest_rows),
    'fdstop': ('l1_5_fd_stop.csv', ('tolerance', 'h', 'iterations', 'objective_evals', 'stopped'), fdstop_rows),
    'penalty': ('l1_7_penalty_fine.csv', ('mu', 'w', 'cost_yen', 'deviation_kh', 'excess_kh'), penalty_rows),
    'degrees': ('l1_10_degree_seeds.csv', ('seed', 'valid_rms_1', 'valid_rms_2', 'valid_rms_3', 'valid_rms_4'), degree_rows),
    'flags': ('l1_13_flag_boundaries.csv', ('lag_s', 'r1_gt_0.33', 'dw_lt_1.5', 'r1_gt_0.25', 'dw_lt_1.34'), flag_rows),
    'horizon': ('l1_14_mpc_horizon_j.csv', ('hours_ahead', 'log10_w', 'J_yen'), horizon_rows),
}

if __name__ == '__main__':
    for name in sys.argv[1:]:
        file, header, fn = SECTIONS[name]
        write(file, header, fn())
        print('wrote', file, flush=True)
