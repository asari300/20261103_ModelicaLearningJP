"""Records behind the independent audit of the bodies of optimization/l2-*.md (S204), stdlib only, no omc.

Every section recomputes one claim of a page with a different setup (other seeds, a control, a finer grid) and writes a CSV under
data/deep-dive-bodies-2026-12-o2/.  Usage: python3 bodies_o2.py <section> [<section> ...]
Sections: ridge marginal nodes sobol rosen shoot nsgapop activeset pulse robust mhe
"""
import csv
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adjoint as ad  # noqa: E402
import constraints as cn  # noqa: E402
import estimate as es  # noqa: E402
import gpbo as gp  # noqa: E402
import kkt  # noqa: E402
import lsq  # noqa: E402
import nsga2 as ns  # noqa: E402
import oed  # noqa: E402
import robust as rb  # noqa: E402
import sensitivity as sens  # noqa: E402
import shooting as sh  # noqa: E402
import sobol  # noqa: E402
import surrogate as sg  # noqa: E402

OUT = Path(__file__).resolve().parents[3] / 'data' / 'deep-dive-bodies-2026-12-o2'


def write(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def g(x):
    return f'{x:.6g}'


# --- L2-1: the ridge study of the page is one Latin hypercube seed (127); other seeds ----------------------------------

def ridge_rows(seeds=range(300, 330), degrees=(3, 4)):
    vpts, vys = sg.validation()
    rows = []
    for seed in seeds:
        pts, ys = sg.samples(16, seed)
        for d in degrees:
            a = [sg.row(u, d) for u in pts]
            valid = {}
            for lam in lsq.RIDGE_LAMBDAS:
                x = lsq.tikhonov(a, ys, lam) if lam > 0.0 else lsq.householder_qr(a, ys)[0]
                valid[lam] = sg.rms([sum(c * v for c, v in zip(x, sg.row(u, d))) - y for u, y in zip(vpts, vys)])
            best = min(valid, key=valid.get)
            rows.append((seed, d, g(best), g(valid[0.0]), g(valid[best])))
    return rows


# --- L2-2 and L2-9: a multiplier is a rate; the change over a finite relaxation is smaller -----------------------------

def marginal_rows():
    rows = []
    _, lam0, f0 = kkt.reference(1.0)
    for eps in (0.01, 0.1, 0.5, 1.0, 2.0):
        _, _, f1 = kkt.reference(1.0 + eps)
        rows.append(('P: g <= eps', g(eps), g(f0 - f1), g(lam0 * eps), g((f0 - f1) / eps)))
    room = kkt.Room()
    base = None
    for cap in (6.0, 6.01, 6.1, 6.25, 6.5, 7.0, 8.0, 10.0):
        _, q, ok, up, low, nu = cn.room_active_set(room, cap)
        cost, nu_sum = room.cost(q), sum(nu.values())
        base = base if base is not None else (cost, nu_sum)
        d = cap - 6.0
        if d > 0:
            rows.append(('room: upper limit kW', g(d), g(base[0] - cost), g(base[1] * d), g((base[0] - cost) / d)))
    return rows


# --- L2-3: the continuous adjoint differs from the discrete one only through the nodes it evaluates ----------------------

def nodes_rows(step_counts=(24, 48, 96, 192, 384)):
    rows = []
    for steps in step_counts:
        p = [2.0 + 0.5 * math.sin(0.25 * (k + 1)) for k in range(steps)]
        room = ad.Room(steps)
        h = room.h
        disc = [v / h for v in room.gradient_adjoint(p)]
        scale = max(abs(v) for v in disc)
        temps, _ = room.simulate(p)
        for tnode in ('right', 'left'):
            lam = [0.0] * (steps + 1)
            for k in reversed(range(steps)):
                t = temps[k + 1] if tnode == 'right' else temps[k]
                lam[k] = lam[k + 1] - h * (lam[k + 1] / (ad.R * ad.C) - 2.0 * (t - ad.SET))
            for gnode in ('left', 'right'):
                cont = [2.0 * ad.W * p[k] + (lam[k] if gnode == 'left' else lam[k + 1]) / ad.C for k in range(steps)]
                rows.append((steps, tnode, gnode, g(max(abs(a - b) for a, b in zip(disc, cont)) / scale)))
    return rows


# --- L2-4: Sobol indices of the room's energy: one large estimate and ten estimates at N = 1024 --------------------------

def sobol_rows(n_big=8192, n=1024, seeds=range(200, 210)):
    rows = []
    big, _ = sobol.estimate(sens.room_outputs, 5, n_big, 9001)
    rows.append(('big', n_big, 9001, *[g(big[0][0][i]) for i in (0, 3)], *[g(big[0][1][i]) for i in (0, 3)]))
    for s in seeds:
        e, _ = sobol.estimate(sens.room_outputs, 5, n, s)
        rows.append(('repeat', n, s, *[g(e[0][0][i]) for i in (0, 3)], *[g(e[0][1][i]) for i in (0, 3)]))
    return rows


# --- L2-6: Rosenbrock in 2, 4 and 8 variables with 64 seeds (the page: 16) ----------------------------------------------

def rosen_rows(reps=64):
    rows = []
    for d in (2, 4, 8):
        for m in ('random', 'de', 'ei'):
            for k in range(reps):
                rows.append((d, m, k, g(gp.run_method(m, gp.rosenbrock_unit, d, gp.BUDGET, gp.SEED + k, ell=0.3)[-1])))
    return rows


# --- L2-7: multiple shooting with 8 segments on the unstable system, beyond the page's lambda T = 40 ---------------------

def shoot_rows(step_counts=(80, 160, 240, 320)):
    rows = []
    for n in step_counts:
        prob = sh.unstable_problem(n)
        sols = {m: prob.solve(m)[0] for m in ('multiple', 'collocation')}
        ref = sols['collocation']
        scale = max(abs(v) for v in ref)
        rows.append((n, g(n * 0.5), g(math.exp(n * 0.5 / sh.SEGMENTS)), g(max(abs(a - b) for a, b in zip(sols['multiple'], ref)) / scale)))
    return rows


# --- L2-8: NSGA-II with other population sizes at about 1200 evaluations -----------------------------------------------

def nsgapop_rows(seeds=range(142, 150)):
    pts, front, hull = ns.reference_grid(121)
    ref = ns.hypervolume(front)
    rows = []
    for pop, gens in ((20, 59), (40, 29), (80, 14), (160, 6), (40, 99), (80, 49)):
        for s in seeds:
            _, _, hist, evals, _ = ns.nsga2(ns.objective, 2, pop, gens, random.Random(s))
            rows.append(('nsga2', pop, gens, s, g(hist[-1] / ref)))
    return rows


# --- L2-9: guess, check and fix: all at once (the page's room table) and one bound at a time (the page's procedure) ------

def one_at_a_time(room, cap, tol=1e-9, max_rounds=400):
    up, low = set(), set()
    for r in range(max_rounds):
        q, nu_up, nu_low, cost = kkt.room_kkt(room, cap, sorted(up), sorted(low))
        viol = [(v - cap, k, 'u') for k, v in enumerate(q) if v > cap + tol and k not in up] + [(-v, k, 'l') for k, v in enumerate(q) if v < -tol and k not in low]
        neg = [(v, k, 'u') for k, v in nu_up.items() if v < -tol] + [(v, k, 'l') for k, v in nu_low.items() if v < -tol]
        if viol:
            _, k, t = max(viol)
            (up if t == 'u' else low).add(k)
        elif neg:
            _, k, t = min(neg)
            (up if t == 'u' else low).discard(k)
        else:
            return r + 1, len(up), cost
    return None


def activeset_rows(caps=(4.0, 5.0, 6.0, 7.0, 8.0, 10.0)):
    room = kkt.Room()
    rows = []
    for cap in caps:
        rounds, q, ok, up, low, nu = cn.room_active_set(room, cap)
        r, n_up, cost = one_at_a_time(room, cap)
        rows.append((g(cap), len(rounds), r, len(up), n_up, g(room.cost(q)), g(cost)))
    return rows


# --- L2-10: the pulse length on a 0.25 h grid ---------------------------------------------------------------------------

def pulse_rows():
    rows = []
    for k in range(4, 25):
        h = k * 0.25
        c = oed.criteria(oed.pulse(oed.QMAX, h))
        rows.append((g(h), g(c['sd_g'] * 100), g(c['sd_c'] * 100), g(c['det_f']), g(c['corr'])))
    return rows


# --- L2-11: the test cost of caps that the sample average picks (4.5 to 6.25 kW) -----------------------------------------

def robust_rows(caps=(4.5, 4.75, 5.0, 5.5, 6.0, 6.25, 6.75, 7.25)):
    test = rb.scenarios(2000, rb.SEED + 1)
    rows = []
    for cap in caps:
        e = rb.evaluate(cap, test)
        rows.append((g(cap), g(e['mean']), g(e['p95']), g(e['worst']), g(e['within'] * 100)))
    return rows


# --- L2-13: moving horizon estimation, the window with the filter's own sd_d (matched) and with another one -------------

def mhe_rows(ks=(24, 36)):
    data = [es.truth(es.SEED0 + k) for k in range(30)]
    rows = []
    for sd in (15.0, 75.0):
        for n in (3, 6, 12, 36):
            for arrival in (True, False):
                vals = []
                for ys, _, ds in data:
                    kf = es.kalman(ys, sd)
                    for k in ks:
                        vals.append(abs(es.mhe(ys, k, n, kf, arrival, sd_d=sd)[1] - ds[k]))
                rows.append((g(sd), n, int(arrival), g(statistics.median(vals)), g(max(vals))))
    return rows


SECTIONS = {
    'ridge': ('l2_1_ridge_seeds.csv', ('seed', 'degree', 'best_lambda', 'valid_rms_lambda0', 'valid_rms_best'), ridge_rows),
    'marginal': ('l2_2_finite_relaxation.csv', ('problem', 'relaxation', 'actual_drop', 'rate_times_relaxation', 'actual_drop_per_unit'), marginal_rows),
    'nodes': ('l2_3_adjoint_nodes.csv', ('steps', 'T_node_in_recursion', 'lambda_node_in_gradient', 'max_relative_difference_to_discrete'), nodes_rows),
    'sobol': ('l2_4_sobol_energy.csv', ('kind', 'N', 'seed', 'S_R', 'S_cop', 'ST_R', 'ST_cop'), sobol_rows),
    'rosen': ('l2_6_rosenbrock_seeds.csv', ('d', 'method', 'seed_index', 'best_at_36'), rosen_rows),
    'shoot': ('l2_7_multiple_limit.csv', ('steps', 'lambda_T', 'segment_gain_exp', 'multiple_vs_collocation'), shoot_rows),
    'nsgapop': ('l2_8_nsga_population.csv', ('kind', 'population', 'generations', 'seed', 'hv_share'), nsgapop_rows),
    'activeset': ('l2_9_active_set.csv', ('cap_kw', 'rounds_all_at_once', 'rounds_one_at_a_time', 'upper_all_at_once', 'upper_one_at_a_time', 'J_all_at_once', 'J_one_at_a_time'), activeset_rows),
    'pulse': ('l2_10_pulse_grid.csv', ('hours', 'sd_G_pct', 'sd_C_pct', 'det_F', 'corr'), pulse_rows),
    'robust': ('l2_11_cap_loss.csv', ('cap_kw', 'mean_yen', 'p95_yen', 'worst_yen', 'within_pct'), robust_rows),
    'mhe': ('l2_13_mhe_matched.csv', ('sd_d_w', 'window', 'arrival_cost', 'median_abs_error_d_w', 'worst_abs_error_d_w'), mhe_rows),
}


if __name__ == '__main__':
    for name in sys.argv[1:] or SECTIONS:
        file, header, fn = SECTIONS[name]
        write(file, header, fn())
        print('wrote', file, flush=True)
