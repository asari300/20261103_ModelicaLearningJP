"""S208 の再計算の記録を data/deep-dive-l2-fix-audit-2026-12/ に書く。標準ライブラリと既存の src/Python/solvers・optimization の関数だけ（omc・ネットワークは呼ばない）。

実行: .venv/bin/python src/Python/figures/deep_dive_l2_fix_audit_records.py [節 ...]   （全部で 3 分ほど）
節: cosim rk4 rk4near gmres sens ramp output trial10 ridge mhe nsga sobol rosen

掘り下げ資料 L2 の本文の直し 48 件（S203・S204）を、直した人と別の書き方（別の種・別の右辺・1 歩ずつの細かい刻み・別の許容誤差）で確かめ直した計算。
"""
import csv
import math
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for sub in ('solvers', 'optimization'):
    sys.path.insert(0, str(ROOT / 'src/Python' / sub))
import adaptive as ad  # noqa: E402
import bodies_o2 as bo  # noqa: E402
import cosim  # noqa: E402
import dense_out as do  # noqa: E402
import estimate as es  # noqa: E402
import gpbo as gp  # noqa: E402
import implicit as im  # noqa: E402
import multistep as ms  # noqa: E402
import nsga2 as ns  # noqa: E402
import sens_solver as ss  # noqa: E402
import sensitivity as sens  # noqa: E402
import sobol  # noqa: E402
import sparse_krylov as sk  # noqa: E402

OUT = ROOT / 'data/deep-dive-l2-fix-audit-2026-12'
GS_CLOSED_FORM_MIN_RATIO = 3 + 2 * math.sqrt(2)      # Gauss-Seidel with Euler parts: a window of instability opens above this ratio


def write(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def g(x):
    return f'{x:.6g}'


# ---- cosim.stability_limit: the unstable windows of the step map, found with a fine linear scan (not with the geometric scan under test)
def windows(scheme, ratio, dx=0.01, xmax=20.0):
    c1, c2 = cosim.C1, ratio * cosim.C1
    unit = cosim.lam(c1, c2)
    out, prev, start, x = [], True, None, dx
    while x < xmax:
        stable = cosim.spectral_radius(cosim.step_matrix(scheme, x / unit, c1, c2)) < 1.0 - 1e-9
        if prev and not stable:
            start = x
        if (not prev) and stable:
            out.append((start, x))
        prev, x = stable, x + dx
    if not prev:
        out.append((start, None))
    return out


def cosim_rows():
    rows = []
    for scheme, ratio in (('gs-euler', 5.9), ('gs-euler', 6.0), ('jacobi-linear', 50.0), ('gs-euler', 100.0)):
        ws = windows(scheme, ratio)
        lim = cosim.stability_limit(scheme, ratio)
        rows.append((scheme, ratio, g(lim) if lim is not None else '', ';'.join(f'{a:g}-{"" if b is None else format(b, "g")}' for a, b in ws)))
    return rows


# ---- L2-5: RK4 and BDF2 on a grid of every integer step count (the page: 1.25-times candidates)
def rk4_rows():
    rows = []
    for n in (20, 100):
        lam = abs(im.eigenvalue_range(n)[1])
        for target in (1e-3, 1e-5):
            first = None
            for s in range(int(lam * 0.5 / 2.7853) - 2, 3000):
                e, ev = im.rk4_run(n, s, 0.5)
                if e is not None and e <= target:
                    first = (s, e, 3 * n * ev)
                    break
            rows.append((n, target, 'RK4', first[0], g(first[1]), first[2], first[2], g(lam * 0.5 / first[0])))
            outs = {}
            for sparse in (False, True):
                for b in range(3, 400):
                    r = im.implicit_run(n, b, 0.5, 'bdf2', sparse)
                    if r['error'] <= target:
                        outs[sparse] = (b, r['error'], r['ops'] + 3 * n * r['f_evals'])
                        break
            rows.append((n, target, 'BDF2', outs[False][0], g(outs[False][1]), outs[False][2], outs[True][2], ''))
    return rows


def rk4_near_limit_rows():
    lam = abs(im.eigenvalue_range(20)[1])
    rows = []
    for s in range(26, 42):
        e, _ = im.rk4_run(20, s, 0.5)
        rows.append((s, g(lam * 0.5 / s), '' if e is None else g(e)))
    return rows


# ---- L2-10: GMRES iteration counts for other right-hand sides
def rhs_of(kind, n):
    if kind == 'page':
        return sk.rhs(n)
    if kind == 'ones':
        return [1.0] * n
    rng = random.Random(int(kind[1:]))
    return [rng.uniform(0.5, 1.5) for _ in range(n)]


def gmres_rows():
    rows = []
    for kind in ('page', 'ones', 'r1'):
        for s, ms_ in ((10.0, range(10, 41, 3)), (0.1, (10, 20, 30, 40))):
            for m in ms_:
                a = sk.grid(m, s)
                b = rhs_of(kind, m * m)
                fac = sk.ilu0(a)
                rows.append((kind, s, m, sk.gmres(a, b)[0], sk.gmres(a, b, lambda v: sk.ilu_apply(fac, v))[0]))
    return rows


# ---- L2-12: the effect of putting the sensitivity into the error test, for other atol
def sens_rows():
    rows = []
    for factor in (0.1, 1e-3, 1e-6):
        for rtol in (1e-2, 1e-3, 1e-4, 1e-6, 1e-8):
            a = ss.adaptive((0,), rtol, rtol * factor)
            b = ss.adaptive((0, 1), rtol, rtol * factor)
            rows.append((factor, rtol, g(a['max_s'] / a['max_y']), g(a['max_s'] / b['max_s']), g(b['evaluations'] / a['evaluations'])))
    return rows


# ---- L2-4: the start-up order for problems with y''(0) = 0
def ramp_rows():
    def run(k, dt, lam, gf, exact):
        steps = round(5.0 / dt)
        ys = [exact(0.0)]
        for n in range(steps):
            order = min(n + 1, k)
            a, b = ms.bdf(order)
            a, b = [float(x) for x in a], float(b)
            rest = sum(a[i] * ys[n + 1 - i] for i in range(1, order + 1))
            ys.append((b * dt * gf((n + 1) * dt) - rest) / (a[0] + b * dt * lam))
        return max(abs(y - exact(i * dt)) for i, y in enumerate(ys))
    probs = {
        "y'=-y+t^2 (y''0=0, y'''0=2)": (1.0, lambda t: t * t, lambda t: t * t - 2 * t + 2 - 2 * math.exp(-t)),
        "y'=-5y+cos t (y''0=-5)": (5.0, math.cos, lambda t: (5 * math.cos(t) + math.sin(t)) / 26 - 5 / 26 * math.exp(-5 * t)),
        "y'=-y+t^3 (y''0=0, y'''0=0)": (1.0, lambda t: t ** 3, lambda t: t ** 3 - 3 * t ** 2 + 6 * t - 6 + 6 * math.exp(-t)),
    }
    rows = []
    for name, (lm, gf, ex) in probs.items():
        for k in (3, 4, 6):
            e = [run(k, dt, lm, gf, ex) for dt in (1 / 32, 1 / 64, 1 / 128)]
            rows.append((name, k, g(math.log2(e[0] / e[1])), g(math.log2(e[1] / e[2]))))
    return rows


# ---- L2-9: why the cost of stopping at every output is not monotone (attempts per output interval against the natural step)
def output_rows():
    rows = []
    e = do.OUT_END
    for rtol, atol in ((1e-6, 1e-9), (1e-4, 1e-7), (1e-8, 1e-11)):
        nat = do.integrate_outputs([e / 10 * (i + 1) for i in range(10)], 'dense', rtol, atol)['attempts']
        for frac in (0.3, 0.5, 0.7, 0.85, 0.95, 1.0, 1.3, 2.0):
            n = max(5, int(nat * frac))
            r = do.integrate_outputs([e * (i + 1) / n for i in range(n)], 'stop', rtol, atol)
            rows.append((rtol, nat, g(e / nat), n, g(e / n / (e / nat)), r['attempts'], g(r['attempts'] / n), r['evaluations']))
    return rows


# ---- L2-2: the error estimate of trial 10 at a fixed step, split into the estimate and the tolerance scale
def trial10_rows():
    f, ex = ad.problem(ad.LAMBDA)
    att, _ = ad.integrate(f, 0.0, 5.0, 1e-3, 1e-6, 0.5)
    a9, a10 = att[8], att[9]
    rows = []
    for label, a in (('trial 9 start', a9), ('trial 10 start', a10)):
        y5, y4, _ = ad.dopri_step(f, a['t'], a['y'], a9['h'], f(a['t'], a['y']))
        num, den = abs(y5 - y4), 1e-6 + max(abs(a['y']), abs(y5)) * 1e-3
        rows.append((label, g(a['t']), g(a9['h']), g(num), g(den), g(num / den)))
    return rows


# ---- optimization: other seeds
def ridge_rows():
    rows = bo.ridge_rows(seeds=range(500, 530))
    return [(d, sum(1 for r in rows if r[1] == d and float(r[2]) != 0.0), sum(1 for r in rows if r[1] == d)) for d in (3, 4)]


def mhe_rows():
    rows = []
    for off in range(0, 2000, 200):
        data = [es.truth(es.SEED0 + off + k) for k in range(30)]
        for n in (3, 6, 12, 36):
            vals = []
            for ys, _, ds in data:
                kf = es.kalman(ys, 75.0)
                for k in (24, 36):
                    vals.append(abs(es.mhe(ys, k, n, kf, False, sd_d=75.0)[1] - ds[k]))
            rows.append((off, n, g(statistics.median(vals)), g(max(vals))))
    return rows


def nsga_rows():
    pts, front, hull = ns.reference_grid(121)
    ref = ns.hypervolume(front)
    rows = []
    for pop, gens in ((20, 59), (40, 29), (80, 14), (160, 6)):
        v = []
        for s in range(300, 308):
            _, _, hist, evals, _ = ns.nsga2(ns.objective, 2, pop, gens, random.Random(s))
            v.append(hist[-1] / ref)
        rows.append((pop, gens, g(100 * statistics.median(v)), g(100 * min(v))))
    return rows


def sobol_rows():
    st = s1 = 0
    for s in range(300, 310):
        e, _ = sobol.estimate(sens.room_outputs, 5, 1024, s)
        st += e[0][1][0] > e[0][1][3]
        s1 += e[0][0][0] > e[0][0][3]
    return [('ST_R_over_COP', st, 10), ('S1_R_over_COP', s1, 10)]


def rosen_rows(reps=64, off=7000):
    rows = []
    for d in (2, 4, 8):
        res = {m: [gp.run_method(m, gp.rosenbrock_unit, d, gp.BUDGET, gp.SEED + off + k, ell=0.3)[-1] for k in range(reps)] for m in ('random', 'de', 'ei')}
        med = {m: statistics.median(v) for m, v in res.items()}
        rows.append((d, reps, g(med['random']), g(med['de']), g(med['ei']), g(med['ei'] / med['random']), sum(1 for a, b in zip(res['ei'], res['random']) if a < b)))
    return rows


SECTIONS = {
    'cosim': ('cosim_windows.csv', ('scheme', 'C2_over_C1', 'stability_limit_now', 'unstable_windows_fine_scan_dx0.01'), cosim_rows),
    'rk4': ('l25_every_step.csv', ('n', 'target_error', 'method', 'steps', 'max_error', 'ops_dense', 'ops_tridiagonal', 'lambda_times_dt'), rk4_rows),
    'rk4near': ('l25_rk4_near_limit.csv', ('steps_n20', 'lambda_times_dt', 'max_error_blank_if_blown_up'), rk4_near_limit_rows),
    'gmres': ('l210_gmres_rhs.csv', ('rhs', 's', 'm', 'iterations_none', 'iterations_ilu0'), gmres_rows),
    'sens': ('l212_atol_scan.csv', ('atol_over_rtol', 'rtol', 's_error_over_y_error_y_only', 'effect_of_s_in_test', 'cost_ratio'), sens_rows),
    'ramp': ('l24_ramp_y2zero.csv', ('problem', 'k', 'order_dt_1_32_to_1_64', 'order_dt_1_64_to_1_128'), ramp_rows),
    'output': ('l29_cost_hump.csv', ('rtol', 'natural_attempts', 'natural_step', 'outputs', 'spacing_over_natural_step', 'attempts_stop', 'attempts_per_interval', 'evaluations_stop'), output_rows),
    'trial10': ('l22_trial10_split.csv', ('start', 't', 'h', 'estimate', 'tolerance_scale', 'norm'), trial10_rows),
    'ridge': ('o2_ridge_other_seeds.csv', ('degree', 'seeds_with_best_lambda_not_zero', 'seeds'), ridge_rows),
    'mhe': ('o2_mhe_seed_sets.csv', ('seed_offset', 'window', 'median_abs_error_w', 'worst_abs_error_w'), mhe_rows),
    'nsga': ('o2_nsga_other_seeds.csv', ('population', 'generations', 'median_area_share_pct', 'min_area_share_pct'), nsga_rows),
    'sobol': ('o2_sobol_other_seeds.csv', ('quantity', 'count', 'of'), sobol_rows),
    'rosen': ('o2_rosenbrock_other_seeds.csv', ('d', 'seeds', 'median_random', 'median_de', 'median_ei', 'ei_over_random', 'ei_better_seeds'), rosen_rows),
}


if __name__ == '__main__':
    for name in sys.argv[1:] or SECTIONS:
        file, header, fn = SECTIONS[name]
        write(file, header, fn())
        print('wrote', file, flush=True)
