#!/usr/bin/env python3
"""Run SciPy, SALib, Optuna, pyDOE, pymoo and scikit-optimize on the problems of the optimization deep dive and write data/optimization-libs-run/ (S163, L3-6 and L3-15).

Run it with the python of a THROW-AWAY venv outside the repository (the repository's .venv and CI never import these libraries):

    python3 -m venv <dir>
    <dir>/bin/pip install --only-binary=:all: --require-hashes -r requirements-optlibs.txt
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 <dir>/bin/python src/Modelica/optimization-experiments/refresh_optimization_libs.py [name ...]

- Names: ident, global, sens, budget, skopt, nsga, defaults (default: all, in this order). Every experiment is one process, one thread, workers=1, no database.
- Before each experiment it waits for idle CPU >= 40 % and MemAvailable >= 2000 MB (up to 15 x 60 s) and stops ("not run (CPU / memory)") when that never happens.
- The own implementations (src/Python/optimization/, standard library only) run in the same process with the same data and the same seeds.
- Wall times of a run change; provenance.json keeps the minimum available memory and the longest experiment of the last run, the CSVs keep values only.
- Needs numpy, scipy, SALib, optuna, pymoo, scikit-optimize and pydoe.  Reads data/optimization*/ for the own results of earlier sessions.
"""
import csv
import datetime
import importlib.metadata as md
import inspect
import json
import math
import random
import statistics
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/optimization-libs-run'
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))

TOP = ('scipy', 'SALib', 'optuna', 'pydoe', 'pymoo', 'scikit-optimize')
INSTALL = {'seconds': 46, 'venv_mb_before': 14, 'venv_mb_after': 559, 'wheels': 45, 'measured': '2026-12-17 by hand (pip install --only-binary=:all:, one process)'}
STATE = {'min_available_mb': None, 'max_seconds': 0.0, 'longest': '', 'seconds': {}}


# --- resources -------------------------------------------------------------------------------------------------

def cpu_idle(span=1.0):
    def read():
        f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
        return f[3] + f[4], sum(f)
    i0, t0 = read()
    time.sleep(span)
    i1, t1 = read()
    return 100.0 * (i1 - i0) / max(1, t1 - t0)


def available_mb():
    for line in Path('/proc/meminfo').read_text().splitlines():
        if line.startswith('MemAvailable:'):
            return int(line.split()[1]) // 1024
    return 0


def guard(name):
    for attempt in range(15):
        idle, avail = cpu_idle(), available_mb()
        if idle >= 40.0 and avail >= 2000:
            STATE['min_available_mb'] = avail if STATE['min_available_mb'] is None else min(STATE['min_available_mb'], avail)
            return
        print(f'{name}: waiting (idle {idle:.0f} %, available {avail} MB), attempt {attempt + 1}/15', flush=True)
        time.sleep(60)
    raise SystemExit(f'{name}: not run (CPU / memory)')


def timed(name, fn):
    guard(name)
    t = time.perf_counter()
    fn()
    dt = time.perf_counter() - t
    avail = available_mb()
    STATE['min_available_mb'] = min(STATE['min_available_mb'], avail)
    STATE['seconds'][name] = round(dt)
    if dt > STATE['max_seconds']:
        STATE['max_seconds'], STATE['longest'] = dt, name
    print(f'{name}: {dt:.1f} s, available {avail} MB', flush=True)


# --- helpers ---------------------------------------------------------------------------------------------------

def write_csv(name, header, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def read_csv(rel):
    with (ROOT / rel).open(newline='') as f:
        return list(csv.DictReader(f))


def med(v):
    return statistics.median(v)


# --- ident: the room of chapter 33, same data as L1-3 / L1-4 / L1-5 ------------------------------------------------

def exp_ident():
    import numpy as np
    from scipy.optimize import least_squares, minimize
    import gradient as gr
    import identify as idf
    import search as sr
    ident = idf.ident
    ts, y = sr.data()
    ya = np.array(y)
    own_ev = {r['method']: r for r in read_csv('data/optimization/search_evals.csv')}
    own_gr = {(r['method'], r['variables'], r['start']): r for r in read_csv('data/optimization/gradient_methods.csv')}
    L = math.log
    near, far = (60.0, 1.6e6), (50.0, 2.0e6)
    rows = []

    def sse_raw(x):
        return idf.sse_gc(ts, y, x[0], x[1])

    def sse_log(x):
        return idf.sse_gc(ts, y, math.exp(x[0]), math.exp(x[1]))

    def add(solver, call, coords, start, r, own, own_n, jac_evals=''):
        g, c = (r.x[0], r.x[1]) if coords == 'raw' else (math.exp(r.x[0]), math.exp(r.x[1]))
        sse = idf.sse_gc(ts, y, g, c)
        rows.append((solver, call, coords, start, r.nfev, jac_evals, f'{g:.4f}', f'{c:.1f}', f'{sse:.6f}', r.status if hasattr(r, 'status') else '', own, own_n))

    def simplex(x0, step):
        return [list(x0)] + [[x0[j] + (step[j] if j == i else 0.0) for j in range(len(x0))] for i in range(len(x0))]

    strict = {'xatol': 1e-8, 'fatol': 1e-12}
    for start, tag in ((near, 'near'), (far, 'far')):
        lx = [L(start[0]), L(start[1])]
        if tag == 'near':
            r = minimize(sse_raw, list(start), method='Nelder-Mead')
            add('minimize', 'Nelder-Mead (defaults)', 'raw', tag, r, 'Nelder-Mead, raw 10', own_ev['Nelder-Mead, raw 10']['evaluations'])
            r = minimize(sse_raw, list(start), method='Nelder-Mead', options={**strict, 'initial_simplex': simplex(start, [6.0, 1.6e5])})
            add('minimize', 'Nelder-Mead (own simplex, xatol 1e-8, fatol 1e-12)', 'raw', tag, r, 'Nelder-Mead, raw 10', own_ev['Nelder-Mead, raw 10']['evaluations'])
            r = minimize(sse_log, lx, method='Nelder-Mead', options={**strict, 'initial_simplex': simplex(lx, [0.1, 0.1])})
            add('minimize', 'Nelder-Mead (own simplex, xatol 1e-8, fatol 1e-12)', 'log', tag, r, 'Nelder-Mead, log', own_ev['Nelder-Mead, log']['evaluations'])
            r = minimize(sse_raw, list(start), method='BFGS')
            add('minimize', 'BFGS (jac=None)', 'raw', tag, r, 'bfgs raw near', own_gr[('bfgs', 'raw', 'near')]['f_evals'], r.njev)
        r = minimize(sse_log, lx, method='Nelder-Mead')
        add('minimize', 'Nelder-Mead (defaults)', 'log', tag, r, '', '')
        r = minimize(sse_log, lx, method='BFGS')
        add('minimize', 'BFGS (jac=None)', 'log', tag, r, f'bfgs log {tag}', own_gr[('bfgs', 'log', tag)]['f_evals'], r.njev)
        grad = gr.grad_exact(ts, y)
        r = minimize(sse_log, lx, method='BFGS', jac=lambda p: np.array(grad(p[0], p[1])))
        add('minimize', 'BFGS (closed-form gradient)', 'log', tag, r, f'bfgs log {tag}', own_gr[('bfgs', 'log', tag)]['f_evals'], r.njev)

        def res(p):
            return ya - np.array([ident.response(t, math.exp(p[1]), math.exp(p[0])) for t in ts])

        def jac(p):
            return -np.array(idf.jacobian(ts, math.exp(p[0]), math.exp(p[1])))
        lx2 = [L(start[0]), L(start[1])]
        for method in ('lm', 'trf'):
            for label, j in (('jac=2-point', '2-point'), ('closed-form Jacobian', jac)):
                if method == 'lm' and j == '2-point':
                    r = least_squares(res, lx2, method=method)
                else:
                    r = least_squares(res, lx2, method=method, jac=j)
                own = f'levenberg-marquardt log {tag}' if method == 'lm' else f'Gauss-Newton ({tag})'
                own_n = own_gr[('levenberg-marquardt', 'log', tag)]['f_evals'] if method == 'lm' else (7 if tag == 'near' else 8)
                add('least_squares', f'{method}, {label}', 'log', tag, r, own, own_n, r.njev if r.njev is not None else '')
    write_csv('ident_runs.csv', ('solver', 'call', 'coordinates', 'start', 'evaluations', 'jacobian_evaluations', 'G_w_per_k', 'C_j_per_k', 'sse_k2', 'scipy_status',
                                 'own_counterpart', 'own_evaluations'), rows)

    # the same Nelder-Mead path?  Record every point both implementations evaluate and find the first difference.
    paths = []
    for tag, coords, x0, step in (('log', 'log', [L(60.0), L(1.6e6)], [0.1, 0.1]), ('raw 10', 'raw', [60.0, 1.6e6], [6.0, 1.6e5])):
        own_pts, sp_pts = [], []

        def fo(a, b, own_pts=own_pts, coords=coords):
            own_pts.append((a, b))
            return idf.sse_gc(ts, y, *( (math.exp(a), math.exp(b)) if coords == 'log' else (a, b)))

        def fs(x, sp_pts=sp_pts, coords=coords):
            sp_pts.append((float(x[0]), float(x[1])))
            return idf.sse_gc(ts, y, *((math.exp(x[0]), math.exp(x[1])) if coords == 'log' else (x[0], x[1])))
        ro = sr.nelder_mead(fo, x0, step)
        rs = minimize(fs, x0, method='Nelder-Mead', options={**strict, 'initial_simplex': simplex(x0, step)})
        n = min(len(own_pts), len(sp_pts))
        first = next((i for i in range(n) if max(abs(own_pts[i][0] - sp_pts[i][0]) / (abs(own_pts[i][0]) + 1e-30), abs(own_pts[i][1] - sp_pts[i][1]) / (abs(own_pts[i][1]) + 1e-30)) > 1e-9), None)
        paths.append((tag, ro[2], rs.nfev, n if first is None else first, 'none' if first is None else first, ro[3]))
    write_csv('nm_path.csv', ('case', 'own_evaluations', 'scipy_evaluations', 'identical_evaluations', 'first_difference', 'own_stop'), paths)

    # 20 noise seeds: the same optimum from Gauss-Newton and from least_squares?
    noise = []
    for k in range(20):
        seed = ident.SEED + k
        yk = ident.measure(random.Random(seed))
        yka = np.array(yk)
        gn = idf.gauss_newton(ts, yk)

        def res(p, yka=yka):
            return yka - np.array([ident.response(t, math.exp(p[1]), math.exp(p[0])) for t in ts])
        out = []
        for method in ('lm', 'trf'):
            r = least_squares(res, [L(60.0), L(1.6e6)], method=method)
            out += [r.nfev, f'{abs(math.exp(r.x[0]) - gn["g"]) / gn["g"]:.1e}', f'{abs(math.exp(r.x[1]) - gn["c"]) / gn["c"]:.1e}']
        noise.append((seed, gn['iterations'], f'{gn["g"]:.4f}', f'{gn["c"]:.1f}', *out))
    write_csv('ident_noise.csv', ('seed', 'own_gauss_newton_iterations', 'own_G', 'own_C', 'lm_nfev', 'lm_rel_diff_G', 'lm_rel_diff_C', 'trf_nfev', 'trf_rel_diff_G', 'trf_rel_diff_C'), noise)


# --- global: Rastrigin, differential evolution and others --------------------------------------------------------------

def exp_global():
    import numpy as np
    from scipy.optimize import differential_evolution, dual_annealing, shgo
    own = {(r['method'], int(r['dimension']), r['budget']): r for r in read_csv('data/optimization/global_study.csv')}
    seed0 = 129      # own trial k uses seed 129 + k (L1-6)

    def ras(x):
        return 10.0 * len(x) + float(np.sum(x * x - 10.0 * np.cos(2.0 * np.pi * x)))

    def study(label, dim, reps, run, own_key=None):
        res = [run(seed0 + k) for k in range(reps)]
        ok = [f < 0.5 for f, _ in res]
        p = sum(ok) / reps
        q = reps // 4
        blocks = [sum(ok[i * q:(i + 1) * q]) / q for i in range(4)]
        evals = [e for _, e in res]
        o = own.get(own_key) if own_key else None
        return (label, dim, reps, f'{100 * p:.1f}', f'{100 * math.sqrt(p * (1 - p) / reps):.1f}', f'{100 * min(blocks):.1f}', f'{100 * max(blocks):.1f}', f'{med(evals):.1f}', min(evals), max(evals),
                o['success_percent'] if o else '', o['median_evaluations'] if o else '')

    def de(dim, budget, pop, **kw):
        def run(seed):
            r = differential_evolution(ras, [(-5.12, 5.12)] * dim, seed=seed, workers=1, **kw)
            return r.fun, r.nfev
        return run
    matched = dict(strategy='rand1bin', mutation=0.5, recombination=0.9, init='random', polish=False, updating='immediate', tol=0, atol=0)
    rows = []
    for budget in (200, 500, 1000):
        rows.append(study(f'differential_evolution rand1bin F 0.5 CR 0.9 pop 20, budget {budget}', 2, 200,
                          de(2, budget, 20, popsize=10, maxiter=budget // 20 - 1, **matched), ('DE pop 20', 2, str(budget))))
    rows.append(study('differential_evolution defaults', 2, 200, de(2, 0, 0)))
    write_csv('global_2d.csv', ('solver', 'dimension', 'trials', 'success_percent', 'se_percent', 'block_min_percent', 'block_max_percent', 'median_evaluations', 'min_evaluations', 'max_evaluations',
                                'own_success_percent', 'own_median_evaluations'), rows)

    rows = []
    rows.append(study('differential_evolution rand1bin F 0.5 CR 0.9 pop 20, budget 10000', 5, 40, de(5, 10000, 20, popsize=4, maxiter=10000 // 20 - 1, **matched), ('DE pop 20', 5, '10000')))
    rows.append(study('differential_evolution defaults', 5, 20, de(5, 0, 0)))
    write_csv('global_5d.csv', ('solver', 'dimension', 'trials', 'success_percent', 'se_percent', 'block_min_percent', 'block_max_percent', 'median_evaluations', 'min_evaluations', 'max_evaluations',
                                'own_success_percent', 'own_median_evaluations'), rows)

    def da(seed):
        r = dual_annealing(ras, [(-5.12, 5.12)] * 2, seed=seed)
        return r.fun, r.nfev
    rows = [study('dual_annealing defaults', 2, 40, da)]
    shift = np.array([1.234, -0.777])
    for label, f in (('shgo defaults, minimum at the centre of the box', ras), ('shgo defaults, minimum moved to (1.234, -0.777)', lambda x: ras(x - shift))):
        r = shgo(f, [(-5.12, 5.12)] * 2)
        rows.append((label, 2, 1, '100.0' if r.fun < 0.5 else '0.0', '', '', '', f'{r.nfev}', r.nfev, r.nfev, '', ''))
    write_csv('global_other.csv', ('solver', 'dimension', 'trials', 'success_percent', 'se_percent', 'block_min_percent', 'block_max_percent', 'median_evaluations', 'min_evaluations', 'max_evaluations',
                                   'own_success_percent', 'own_median_evaluations'), rows)


# --- sens: Sobol and Morris -----------------------------------------------------------------------------------------

def exp_sens():
    import numpy as np
    from SALib.analyze import morris as ma, sobol as sa
    from SALib.sample import morris as ms, sobol as ss
    import sensitivity as sens
    import sobol as sob
    exact = sob.ishigami_exact()
    truth = exact['s1'] + exact['st']
    prob = {'num_vars': 3, 'names': ['x1', 'x2', 'x3'], 'bounds': [[-math.pi, math.pi]] * 3}

    def ish(x):
        return np.sin(x[:, 0]) + 7.0 * np.sin(x[:, 1]) ** 2 + 0.1 * x[:, 2] ** 4 * np.sin(x[:, 0])
    own = {r['n']: r for r in read_csv('data/optimization-l2b/sobol_ishigami.csv') if r['n'] != 'exact'}
    rows = []
    for n, second, own_n in ((128, False, '100'), (1024, False, '1000'), (8192, False, '10000'), (128, True, '')):
        est = []
        for r in range(10):
            x = ss.sample(prob, n, calc_second_order=second, seed=140 + r)
            si = sa.analyze(prob, ish(x), calc_second_order=second, seed=140 + r)
            est.append(list(si['S1']) + list(si['ST']))
        runs = len(x)
        rms = math.sqrt(statistics.fmean((e[j] - truth[j]) ** 2 for e in est for j in range(6)))
        sd1 = statistics.stdev(e[0] for e in est)
        o = own.get(own_n)
        rows.append((n, 'with second order' if second else 'without', runs, f'{rms:.4f}', f'{sd1:.4f}', own_n, o['model_runs'] if o else '', o['rms_error'] if o else '', o['sd_S1_x1'] if o else ''))
    write_csv('sobol_ishigami.csv', ('N', 'second_order', 'model_runs', 'salib_rms_error', 'salib_sd_S1_x1', 'own_n', 'own_model_runs', 'own_rms_error', 'own_sd_S1_x1'), rows)

    # does the own estimator formula give SALib's numbers on SALib's own sample?  (raw Y, and Y standardised as analyze does)
    rows = []
    for n in (128, 1024, 8192):
        x = ss.sample(prob, n, calc_second_order=False, seed=1)
        y = ish(x)
        si = sa.analyze(prob, y, calc_second_order=False, seed=1)

        def own_formula(yy):
            a, b, ab, _ = sa.separate_output_values(yy, 3, n, False)
            var = statistics.pvariance(list(a) + list(b))
            return ([float(np.mean(b * (ab[:, i] - a))) / var for i in range(3)], [0.5 * float(np.mean((a - ab[:, i]) ** 2)) / var for i in range(3)])
        raw = own_formula(y)
        std = own_formula((y - y.mean()) / y.std())
        rows.append((n, f'{max(abs(raw[0][i] - si["S1"][i]) for i in range(3)):.4f}', f'{max(abs(raw[1][i] - si["ST"][i]) for i in range(3)):.1e}',
                     f'{max(abs(std[0][i] - si["S1"][i]) for i in range(3)):.1e}', f'{max(abs(std[1][i] - si["ST"][i]) for i in range(3)):.1e}',
                     f'{si["S1"][0]:.4f}', f'{raw[0][0]:.4f}'))
    write_csv('sobol_formula.csv', ('N', 'max_abs_diff_S1_raw_Y', 'max_abs_diff_ST_raw_Y', 'max_abs_diff_S1_standardised_Y', 'max_abs_diff_ST_standardised_Y', 'salib_S1_x1', 'own_formula_S1_x1_raw_Y'), rows)

    # Morris on the room of L1-2: 12 trajectories, 20 seeds each
    names = [n for n, _, _ in sens.PARAMS]
    mprob = {'num_vars': 5, 'names': names, 'bounds': [[0.0, 1.0]] * 5}
    lib = [[[], []] for _ in names]
    mine = [[[], []] for _ in names]
    lib_sigma = [[[], []] for _ in names]
    for k in range(20):
        x = ms.sample(mprob, 12, num_levels=4, seed=127 + k)
        yy = np.array([sens.room_outputs(row) for row in x])
        for o in range(2):
            si = ma.analyze(mprob, x, yy[:, o], num_levels=4, seed=127 + k)
            for i in range(5):
                lib[i][o].append(si['mu_star'][i])
                lib_sigma[i][o].append(si['sigma'][i])
        summary, _ = sens.room_morris(12, 127 + k)
        for i in range(5):
            for o in range(2):
                mine[i][o].append(summary[i][o][0])
    rows = []
    for i, name in enumerate(names):
        for o, out in enumerate(('energy', 'deviation')):
            a, b = lib[i][o], mine[i][o]
            rows.append((name, out, f'{med(b):.2f}', f'{min(b):.2f}', f'{max(b):.2f}', f'{med(a):.2f}', f'{min(a):.2f}', f'{max(a):.2f}'))
    write_csv('morris_room.csv', ('parameter', 'output', 'own_median_mu_star', 'own_min', 'own_max', 'salib_median_mu_star', 'salib_min', 'salib_max'), rows)
    ranks = []
    for o, out in enumerate(('energy', 'deviation')):
        for who, store in (('own', mine), ('salib', lib)):
            top = [names[max(range(5), key=lambda i: store[i][o][k])] for k in range(20)]
            ranks.append((out, who, max(set(top), key=top.count), top.count(max(set(top), key=top.count))))
    write_csv('morris_rank.csv', ('output', 'implementation', 'most_frequent_largest_mu_star', 'seeds_of_20'), ranks)


# --- budget: Bayesian optimization against TPE and the others ------------------------------------------------------------

def exp_budget():
    import numpy as np
    import optuna
    import gpbo
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    fmin, _ = gpbo.room_minimum()
    problems = (('room', gpbo.room_unit, fmin), ('rastrigin', gpbo.rastrigin_unit, 0.0))
    reps = gpbo.REPS
    cp = gpbo.CHECKPOINTS

    def optuna_run(f, seed, make):
        vals = []

        def obj(tr):
            v = f((tr.suggest_float('x0', 0.0, 1.0), tr.suggest_float('x1', 0.0, 1.0)))
            vals.append(v)
            return v
        study = optuna.create_study(sampler=make(seed))
        study.optimize(obj, n_trials=gpbo.BUDGET)
        return gpbo.running_best(vals)
    S = optuna.samplers
    makers = (('Optuna TPESampler (defaults)', lambda s: S.TPESampler(seed=s)), ('Optuna RandomSampler', lambda s: S.RandomSampler(seed=s)),
              ('Optuna QMCSampler (defaults: scramble=False)', lambda s: S.QMCSampler(seed=s)), ('Optuna QMCSampler (scramble=True)', lambda s: S.QMCSampler(seed=s, scramble=True)))
    rows = []
    own_csv = {p: {(r['method'], r['evals']): r for r in read_csv(f'data/optimization-l2c/bo_{p}.csv') if r['evals']} for p in ('room', 'rastrigin')}
    for pname, f, floor in problems:
        for m in ('random', 'ei'):
            for c in cp:
                r = own_csv[pname][(m, str(c))]
                rows.append((pname, f'own {m} (stored, L2-6)', reps, c, r['median'], r['min'], r['max']))
        for label, make in makers:
            runs = [optuna_run(f, gpbo.SEED + k, make) for k in range(reps)]
            for c, s in zip(cp, gpbo.spread(runs, cp, floor)):
                rows.append((pname, label, reps, c, f'{s[0]:.2f}', f'{s[1]:.2f}', f'{s[2]:.2f}'))
    write_csv('budget_optuna.csv', ('problem', 'method', 'seeds', 'evaluations', 'median_gap', 'min_gap', 'max_gap'), rows)


def exp_skopt():
    import gpbo
    from skopt import gp_minimize
    fmin, _ = gpbo.room_minimum()
    problems = (('room', gpbo.room_unit, fmin), ('rastrigin', gpbo.rastrigin_unit, 0.0))
    cp = gpbo.CHECKPOINTS
    # gp_minimize is slow (a Gaussian process fit per call), so 4 seeds; the own EI is run again on the same 4 seeds
    rows = []
    seeds = 4
    for pname, f, floor in problems:
        own_runs = [gpbo.run_method('ei', f, 2, gpbo.BUDGET, gpbo.SEED + k, kind=gpbo.PROBLEMS[pname]['cands']) for k in range(seeds)]
        sk_runs = []
        for k in range(seeds):
            vals = []

            def obj(x, vals=vals, f=f):
                v = float(f(tuple(float(t) for t in x)))
                vals.append(v)
                return v
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                gp_minimize(obj, [(0.0, 1.0)] * 2, n_calls=gpbo.BUDGET, random_state=gpbo.SEED + k)
            sk_runs.append(gpbo.running_best(vals))
        for label, runs in (('own EI (L2-6), same 4 seeds', own_runs), ('scikit-optimize gp_minimize (defaults)', sk_runs)):
            for c, s in zip(cp, gpbo.spread(runs, cp, floor)):
                rows.append((pname, label, seeds, c, f'{s[0]:.2f}', f'{s[1]:.2f}', f'{s[2]:.2f}'))
    write_csv('budget_skopt.csv', ('problem', 'method', 'seeds', 'evaluations', 'median_gap', 'min_gap', 'max_gap'), rows)


# --- nsga: NSGA-II against pymoo and Optuna -------------------------------------------------------------------------------

def exp_nsga():
    import numpy as np
    import optuna
    import nsga2 as ns
    from pymoo.algorithms.moo.nsga2 import NSGA2
    from pymoo.core.problem import ElementwiseProblem
    from pymoo.optimize import minimize
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    _, front, _ = ns.reference_grid(121)
    ref_hv = ns.hypervolume(front)
    reps = ns.REPS
    stored = {r['method']: r for r in read_csv('data/optimization-l2c/nsga_methods.csv')}

    def stats(values):
        return f'{med(values):.4f}', f'{min(values):.4f}', f'{max(values):.4f}'
    rows = []
    fin, arc, size = [], [], []
    for k in range(reps):
        _, objs, _, _, archive = ns.nsga2(ns.objective, 2, ns.POP, ns.GENS, random.Random(ns.SEED + k))
        fr = ns.first_front(objs)
        fin.append(ns.hypervolume(fr) / ref_hv)
        arc.append(ns.hypervolume(archive) / ref_hv)
        size.append(len(fr))
    rows.append(('own nsga2.py', ns.POP, 1200, reps, *stats(fin), *stats(arc), f'{med(size):.0f}'))

    class Room(ElementwiseProblem):
        def __init__(self):
            super().__init__(n_var=2, n_obj=2, xl=np.zeros(2), xu=np.ones(2))
            self.seen = []

        def _evaluate(self, x, out, *a, **k):
            p = ns.objective((float(x[0]), float(x[1])))
            self.seen.append(p)
            out['F'] = list(p)
    fin, arc, size, evals = [], [], [], set()
    for k in range(reps):
        prob = Room()
        res = minimize(prob, NSGA2(pop_size=ns.POP), ('n_gen', ns.GENS + 1), seed=ns.SEED + k, verbose=False)
        fr = [tuple(float(v) for v in f) for f in res.F]
        fin.append(ns.hypervolume(fr) / ref_hv)
        arc.append(ns.hypervolume(prob.seen) / ref_hv)
        size.append(len(fr))
        evals.add(res.algorithm.evaluator.n_eval)
    assert evals == {1200}, evals
    rows.append(('pymoo NSGA2(pop_size=40), 30 generations', ns.POP, 1200, reps, *stats(fin), *stats(arc), f'{med(size):.0f}'))
    for pop in (50, 40):
        fin, arc, size = [], [], []
        for k in range(reps):
            pts = []

            def obj(tr, pts=pts):
                p = ns.objective((tr.suggest_float('a', 0.0, 1.0), tr.suggest_float('b', 0.0, 1.0)))
                pts.append(p)
                return p
            study = optuna.create_study(directions=['minimize', 'minimize'], sampler=optuna.samplers.NSGAIISampler(population_size=pop, seed=ns.SEED + k))
            study.optimize(obj, n_trials=1200)
            fr = [tuple(t.values) for t in study.best_trials]
            fin.append(ns.hypervolume(fr) / ref_hv)       # best_trials = non-dominated set of every trial, not of the last population
            arc.append(ns.hypervolume(pts) / ref_hv)
            size.append(len(fr))
        rows.append((f'Optuna NSGAIISampler(population_size={pop}), 1200 trials' + (' (default)' if pop == 50 else ''), pop, 1200, reps, *stats(fin), *stats(arc), f'{med(size):.0f}'))
    rows.append(('stored in L2-8 (own)', ns.POP, 1200, reps, stored['nsga2']['hv_share_final_median'], stored['nsga2']['hv_share_final_min'], stored['nsga2']['hv_share_final_max'],
                 stored['nsga2']['hv_share_all_designs_median'], '', '', ''))
    write_csv('nsga_hv.csv', ('implementation', 'population', 'evaluations', 'seeds', 'final_hv_share_median', 'final_hv_share_min', 'final_hv_share_max', 'archive_hv_share_median', 'archive_hv_share_min', 'archive_hv_share_max',
                              'final_front_size_median'), rows)


# --- defaults: what the pages say against what the installed versions do ------------------------------------------------------------

def exp_defaults():
    import numpy as np
    import scipy.optimize as so
    from scipy.optimize import _optimize as op
    from scipy.stats import qmc
    from SALib.analyze import morris as ma, sobol as sa
    from SALib.sample import latin, morris as ms, saltelli, sobol as ss
    import optuna
    import pydoe
    from pymoo.algorithms.moo.nsga2 import NSGA2
    from optuna import samplers as S

    def d(f):
        return {k: v.default for k, v in inspect.signature(f).parameters.items() if v.default is not inspect._empty}
    nm, bfgs, ls, de, da, sh = d(op._minimize_neldermead), d(op._minimize_bfgs), d(so.least_squares), d(so.differential_evolution), d(so.dual_annealing), d(so.shgo)
    lhs, sob = d(qmc.LatinHypercube.__init__), d(qmc.Sobol.__init__)
    tpe, gp, qm, ng = d(S.TPESampler.__init__), d(S.GPSampler.__init__), d(S.QMCSampler.__init__), d(S.NSGAIISampler.__init__)
    a = NSGA2()
    cx, mu = a.mating.crossover, a.mating.mutation
    prob = {'num_vars': 3, 'names': ['a', 'b', 'c'], 'bounds': [[0, 1]] * 3}
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        ss.sample(prob, 1000, calc_second_order=False, seed=1)
        non_pow2 = [str(x.message) for x in w]
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        saltelli.sample(prob, 8)
        saltelli_w = [x.category.__name__ for x in w]
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        qmc.Sobol(d=2, scramble=False).random(3)
        sob_w = [str(x.message) for x in w]
    try:
        S.GPSampler(seed=1)
        optuna.create_study(sampler=S.GPSampler(seed=1)).optimize(lambda t: t.suggest_float('x', 0, 1), n_trials=11)
        gp_run = 'runs'
    except Exception as e:     # noqa: BLE001  the point is to record what happens
        gp_run = f'{type(e).__name__}: {str(e)[:40]}'
    default_sampler = type(optuna.create_study().sampler).__name__
    first_sobol = qmc.Sobol(d=2, scramble=False).random(1)[0].tolist()
    rows = [
        ('SciPy', 'minimize Nelder-Mead xatol, fatol', '1e-4, 1e-4', f'{nm["xatol"]:g}, {nm["fatol"]:g}'),
        ('SciPy', 'minimize Nelder-Mead adaptive', 'False', str(nm['adaptive'])),
        ('SciPy', 'minimize BFGS gtol', '1e-5', f'{bfgs["gtol"]:g}'),
        ('SciPy', 'least_squares method, jac', 'trf, 2-point', f'{ls["method"]}, {ls["jac"]}'),
        ('SciPy', 'least_squares ftol, xtol, gtol', '1e-8, 1e-8, 1e-8', f'{ls["ftol"]:g}, {ls["xtol"]:g}, {ls["gtol"]:g}'),
        ('SciPy', 'differential_evolution strategy, popsize, tol', 'best1bin, 15, 0.01', f'{de["strategy"]}, {de["popsize"]}, {de["tol"]:g}'),
        ('SciPy', 'differential_evolution mutation, recombination', '(0.5, 1), 0.7', f'{de["mutation"]}, {de["recombination"]}'.replace('(0.5, 1)', '(0.5, 1)')),
        ('SciPy', 'differential_evolution init, polish', 'latinhypercube, True', f'{de["init"]}, {de["polish"]}'),
        ('SciPy', 'dual_annealing maxiter, initial_temp, visit, accept', '1000, 5230, 2.62, -5.0', f'{da["maxiter"]}, {da["initial_temp"]:g}, {da["visit"]}, {da["accept"]}'),
        ('SciPy', 'shgo n, iters, sampling_method', '100, 1, simplicial', f'{sh["n"]}, {sh["iters"]}, {sh["sampling_method"]}'),
        ('SciPy', 'qmc.LatinHypercube scramble, strength, optimization', 'True, 1, None', f'{lhs["scramble"]}, {lhs["strength"]}, {lhs["optimization"]}'),
        ('SciPy', 'qmc.Sobol scramble', 'True', str(sob['scramble'])),
        ('SciPy', 'qmc.Sobol(scramble=False) first point', 'not stated', f'{first_sobol[0]:g}, {first_sobol[1]:g}'),
        ('SciPy', 'qmc.Sobol with a count that is not a power of 2', 'warns', 'warns' if sob_w else 'no warning'),
        ('SciPy', 'random-number keyword of the solvers', 'not stated', 'rng and seed' if 'rng' in de and 'seed' in de else 'seed'),
        ('SALib', 'sobol.sample calc_second_order, scramble', 'True, True', f'{d(ss.sample)["calc_second_order"]}, {d(ss.sample)["scramble"]}'),
        ('SALib', 'sobol.sample rows for D=3, N=128 (second order on, off)', '1024, 640', f'{len(ss.sample(prob, 128, seed=1))}, {len(ss.sample(prob, 128, calc_second_order=False, seed=1))}'),
        ('SALib', 'sobol.sample with N=1000', 'not stated', 'UserWarning (power of 2)' if non_pow2 else 'no warning'),
        ('SALib', 'sobol.analyze num_resamples', '100', str(d(sa.analyze)['num_resamples'])),
        ('SALib', 'sample.saltelli', 'deprecated (warns)', 'deprecated (warns)' if 'DeprecationWarning' in saltelli_w else 'no warning'),
        ('SALib', 'morris.sample num_levels, optimal_trajectories', '4, None', f'{d(ms.sample)["num_levels"]}, {d(ms.sample)["optimal_trajectories"]}'),
        ('SALib', 'morris.sample rows for D=3, N=10', '40', str(len(ms.sample(prob, 10, seed=1)))),
        ('SALib', 'morris.analyze keywords', 'not stated', ', '.join(k for k in d(ma.analyze) if k in ('scaled', 'seed'))),
        ('pydoe', 'import name of pyDOE 1.8.0', 'pyDOE', 'pydoe'),
        ('pydoe', 'lhs(10, 5) shape', '(5, 10)', str(pydoe.lhs(10, 5).shape)),
        ('pydoe', 'lhs keywords', 'criterion, iterations, seed', ', '.join(k for k in d(pydoe.lhs) if k in ('criterion', 'iterations', 'seed', 'random_state', 'correlation_matrix'))),
        ('pydoe', 'fullfact([2, 3])', '6 rows, coded 0..2', f'{len(pydoe.fullfact([2, 3]))} rows, coded 0..{int(pydoe.fullfact([2, 3]).max())}'),
        ('Optuna', 'default sampler', 'TPESampler', default_sampler),
        ('Optuna', 'TPESampler n_startup_trials, n_ei_candidates, seed', '10, 24, None', f'{tpe["n_startup_trials"]}, {tpe["n_ei_candidates"]}, {tpe["seed"]}'),
        ('Optuna', 'GPSampler n_startup_trials', '10', str(gp['n_startup_trials'])),
        ('Optuna', 'GPSampler runs after pip install optuna', 'not stated', gp_run),
        ('Optuna', 'QMCSampler qmc_type, scramble', 'sobol, False', f'{qm["qmc_type"]}, {qm["scramble"]}'),
        ('Optuna', 'NSGAIISampler population_size, crossover_prob, swapping_prob', '50, 0.9, 0.5', f'{ng["population_size"]}, {ng["crossover_prob"]}, {ng["swapping_prob"]}'),
        ('pymoo', 'NSGA2 pop_size', '100', str(a.pop_size)),
        ('pymoo', 'NSGA2 SBX eta, prob', '15, 0.9', f'{cx.eta.value:g}, {cx.prob.value:g}'),
        ('pymoo', 'NSGA2 PM eta', '20', f'{mu.eta.value:g}'),
        ('pymoo', 'NSGA2 PM prob (per individual), prob_var', 'not stated', f'{mu.prob.value:g}, {mu.prob_var}'),
        ('pymoo', 'NSGA2 eliminate_duplicates', 'not stated', str(a.eliminate_duplicates.__class__.__name__)),
    ]
    out = []
    for lib, item, doc, obs in rows:
        def norm(t):
            try:
                return float(t)
            except ValueError:
                return t.strip()
        a, b = [norm(t) for t in doc.split(', ')], [norm(t) for t in obs.split(', ')]
        status = 'same' if a == b else ('extra' if set(a) < set(b) else 'differs')
        if doc == 'not stated':
            status = 'new'
        out.append((lib, item, doc, obs, status))
    write_csv('defaults_check.csv', ('library', 'item', 'page_said', 'observed', 'status'), out)

    # the shapes and stratification of Latin hypercube designs of 16 points in 2 variables, 100 designs each
    import doe
    import fig_identification  # noqa: F401  (puts the figures folder on the path for doe)
    prob2 = {'num_vars': 2, 'names': ['a', 'b'], 'bounds': [[0, 1], [0, 1]]}

    def hit(pts):
        return statistics.fmean(len({min(int(p[a] * 16), 15) for p in pts}) for a in (0, 1))
    designs = (('own latin_hypercube(16, 2, rng)', lambda k: doe.latin_hypercube(16, 2, random.Random(127 + k))),
               ('own random_design (plain random numbers)', lambda k: doe.random_design(16, 2, random.Random(127 + k))),
               ('scipy qmc.LatinHypercube(d=2)', lambda k: qmc.LatinHypercube(d=2, seed=127 + k).random(16).tolist()),
               ('scipy qmc.LatinHypercube(d=2, optimization="random-cd")', lambda k: qmc.LatinHypercube(d=2, seed=127 + k, optimization='random-cd').random(16).tolist()),
               ('pydoe lhs(2, samples=16)', lambda k: pydoe.lhs(2, samples=16, seed=127 + k).tolist()),
               ('pydoe lhs(2, samples=16, criterion="maximin")', lambda k: pydoe.lhs(2, samples=16, criterion='maximin', seed=127 + k).tolist()),
               ('SALib sample.latin(problem, 16)', lambda k: latin.sample(prob2, 16, seed=127 + k).tolist()))
    rows = []
    for label, make in designs:
        pts = [make(k) for k in range(100)]
        disc = statistics.fmean(qmc.discrepancy(np.array(p)) for p in pts)
        rows.append((label, 100, f'{statistics.fmean(hit(p) for p in pts):.2f}', f'{min(hit(p) for p in pts):.0f}', f'{disc:.4f}'))
    write_csv('lhs_designs.csv', ('design', 'designs', 'strata_hit_of_16_mean', 'strata_hit_min', 'centered_discrepancy_mean'), rows)


# --- main ------------------------------------------------------------------------------------------------------------------------

STEPS = {'ident': exp_ident, 'global': exp_global, 'sens': exp_sens, 'budget': exp_budget, 'skopt': exp_skopt, 'nsga': exp_nsga, 'defaults': exp_defaults}


def write_provenance():
    packages = []
    for dist in sorted(md.distributions(), key=lambda x: x.metadata['Name'].lower()):
        files = dist.files or []
        kb = sum((Path(dist.locate_file(f)).stat().st_size for f in files if Path(dist.locate_file(f)).is_file()), 0) // 1024
        packages.append((dist.metadata['Name'], dist.version, kb))
    write_csv('install.csv', ('package', 'version', 'installed_kb', 'top_level'),
              [(n, v, kb, 'yes' if n.lower().replace('_', '-') in {t.lower() for t in TOP} else 'no') for n, v, kb in packages if n.lower() != 'pip'])
    versions = {n: md.version(n) for n in TOP}
    prov = {'date': datetime.date.today().isoformat(), 'python': sys.version.split()[0], 'numpy': md.version('numpy'), 'versions': versions,
            'wheels_total': len(packages) - 1, 'install': INSTALL,
            'command': 'OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 <venv>/bin/python src/Modelica/optimization-experiments/refresh_optimization_libs.py',
            'requirements': 'requirements-optlibs.txt (pip install --only-binary=:all: --require-hashes, in a throw-away venv outside the repository)',
            'threads': 'one (OMP/OpenBLAS/MKL = 1, workers=1, no n_jobs, no database: Optuna studies live in memory)',
            'limits': 'idle CPU >= 40 % and MemAvailable >= 2000 MB before each experiment; one experiment of tens of seconds',
            'resources': {'min_available_mb': STATE['min_available_mb'], 'longest_experiment': STATE['longest'], 'longest_seconds': round(STATE['max_seconds']), 'seconds': STATE['seconds']},
            'own_code': 'src/Python/optimization/ (standard library only), unchanged'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def main(argv):
    names = argv or list(STEPS)
    for n in names:
        if n not in STEPS:
            raise SystemExit(f'unknown experiment {n}; choose from {", ".join(STEPS)}')
    OUT.mkdir(parents=True, exist_ok=True)
    for n in names:
        timed(n, STEPS[n])
    write_provenance()


if __name__ == '__main__':
    main(sys.argv[1:])
