"""Causes of open items of the optimization deep dive, settled by recomputation (S194, round 2 of S178's open_causes_opt.py), stdlib only.

Every study here puts at least two explanations against each other and changes one thing between the runs that tell them apart.
No omc, no network.  The existing functions are imported and not changed.
"""
import math
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bayes as by  # noqa: E402
import identify as idf  # noqa: E402
import pareto as pa  # noqa: E402
import validate as va  # noqa: E402

ident = idf.ident


# --- L1-13: why the interval misses when the model is wrong (bias or narrowness) -----------------------------------

def interval_decomposition(lag, n=300, seed0=va.SEED0):
    """The page's interval  ln G_hat +- 1.96 sd  misses the plant's G for a model with a lag.  H1: the estimates are off centre (bias).
    H2: the interval is too narrow (sd underestimated by the residual autocorrelation).  Separate them with three coverages of the same n fits:
    (a) of the plant's value with the formula's width (the page's column), (b) of the centre of the estimates (their mean of ln G) with the formula's width
    (off-centre removed: what is left is the width), (c) of the plant's value with the width of the spread of the estimates (narrowness removed: what is left is the bias).
    Returns means over fits for G and C."""
    study = va.study(lag, n=n, seed0=seed0)
    out = {'lag': lag, 'n': n}
    for name, truth, key_hat, key_sd in (('g', ident.G, 'g', 'sd_g'), ('c', ident.C, 'c', 'sd_c')):
        est = [math.log(r[key_hat]) for r in study['rows']]
        sds = [r[key_sd] for r in study['rows']]
        centre = statistics.fmean(est)
        spread = statistics.pstdev(est)
        t = math.log(truth)
        out[f'bias_{name}'] = centre - t
        out[f'spread_{name}'] = spread
        out[f'formula_sd_{name}'] = statistics.median(sds)
        out[f'sd_ratio_{name}'] = statistics.median(sds) / spread
        out[f'cover_plant_formula_{name}'] = sum(abs(e - t) <= 1.96 * s for e, s in zip(est, sds)) / n
        out[f'cover_centre_formula_{name}'] = sum(abs(e - centre) <= 1.96 * s for e, s in zip(est, sds)) / n
        out[f'cover_plant_spread_{name}'] = sum(abs(e - t) <= 1.96 * spread for e in est) / n
        out[f'bias_in_spreads_{name}'] = (centre - t) / spread
    return out


# --- L1-7: why squaring the second objective makes the front convex ------------------------------------------------

def power_scan(powers=(0.5, 0.75, 1.0, 1.5, 2.0, 3.0), column='dev'):
    """17 designs of pareto.designs(), objective 2 replaced by its p-th power: the numbers of non dominated designs and of designs some weight selects.
    Dominance is unchanged by a monotone transform; only which front points lie on the lower convex hull changes."""
    des = pa.designs()
    rows = []
    for p in powers:
        pts = [(d['cost'], d[column] ** p) for d in des]
        rows.append({'column': column, 'power': p, 'front': len(pa.pareto_front(pts)), 'supported': len(pa.supported(pts))})
    return rows


def power_scan_cost(powers=(0.5, 1.0, 2.0), column='dev'):
    """Control: the power on the first objective (cost) instead of the second.  If the squaring of the penalty and of the cost help alike, the cause is the transform, not the penalty."""
    des = pa.designs()
    rows = []
    for p in powers:
        pts = [(d['cost'] ** p, d[column]) for d in des]
        rows.append({'column': column, 'power': p, 'front': len(pa.pareto_front(pts)), 'supported': len(pa.supported(pts))})
    return rows


def front_slopes(column):
    """Slope of the front between neighbouring designs (the lower convex hull criterion is that the slopes -dy/dx do not increase with x): sorted front, the list of dx/(-dy) increments of its chords."""
    des = pa.designs()
    pts = [(d['cost'], d[column]) for d in des]
    order = sorted(pa.pareto_front(pts), key=lambda i: pts[i])
    return [(pts[b][0] - pts[a][0]) / (pts[a][1] - pts[b][1]) for a, b in zip(order, order[1:]) if pts[a][1] > pts[b][1]]


# --- L2-5: why the Metropolis 90 % intervals hold 51 and 50 of 60 -------------------------------------------------

def bayes_coverage(runs, truth_from, tau=by.PRIOR_SD, window=by.SHORT, steps=by.COVERAGE_STEPS, burn=by.COVERAGE_BURN, seed0=5000):
    """90 % credible interval coverage of the true (ln G, ln C).  truth_from: 'plant' (the page: the plant's G and C) or 'prior' (the truth drawn from the prior, which makes the
    credible interval calibrated by theory).  tau: the prior standard deviation of ln G and ln C (the page: 1.0).  Returns the hits of G, C and the runs."""
    per_run = []
    ts_all = ident.sample_times()
    ts = [t for t in ts_all if t <= window]
    for k in range(runs):
        rng = random.Random(seed0 + k)
        if truth_from == 'prior':
            tg, tc = by.PRIOR_MEAN[0] + tau * by.Normals(rng)(), by.PRIOR_MEAN[1] + tau * by.Normals(rng)()
        else:
            tg, tc = by.TRUTH
        y = [ident.response(t, math.exp(tc), math.exp(tg)) + ident.noise(rng) for t in ts]
        mean = by.PRIOR_MEAN
        th = by.map_estimate(ts, y, mean=mean, tau=tau)
        g, c = math.exp(th[0]), math.exp(th[1])
        j = idf.jacobian(ts, g, c)
        cov = by.linear_posterior(j, [0.0] * len(ts), tau=tau)[1]
        logp = lambda t: by.log_posterior(t, ts, y, mean=mean, tau=tau)
        chain, _ = by.metropolis(logp, th, by.tuned(cov), steps, random.Random(seed0 + k))
        post = chain[burn:]
        lg, lc = sorted(by.column(post, 0)), sorted(by.column(post, 1))
        per_run.append((int(by.quantile(lg, 0.05) <= tg <= by.quantile(lg, 0.95)), int(by.quantile(lc, 0.05) <= tc <= by.quantile(lc, 0.95)),
                        int(abs(th[0] - tg) <= by.Z90 * math.sqrt(cov[0][0])), int(abs(th[1] - tc) <= by.Z90 * math.sqrt(cov[1][1]))))
    sums = [sum(r[i] for r in per_run) for i in range(4)]
    return {'truth_from': truth_from, 'tau': tau, 'steps': steps, 'runs': runs, 'hits_g': sums[0], 'hits_c': sums[1], 'hits_lin_g': sums[2], 'hits_lin_c': sums[3], 'per_run': per_run}


def binomial_tail(n, p, k):
    """P(X <= k) for X ~ Binomial(n, p), exactly."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


# --- L2-5: is 2.38 / sqrt(d) (and the acceptance of the Gaussian table) right on the ridge posterior? -------------

def ridge_scale_scan(seeds=range(10), ls=(0.5, 1.0, 1.5, 2.0, 2.38, 3.0, 3.5, 4.5), steps=20000, window=by.SHORT):
    """Random walk Metropolis with the proposal l / sqrt(2) times the Cholesky factor of the linear posterior covariance, on (a) the page's ridge posterior (the 7 point window)
    and (b) the Gaussian with the same mean and covariance (control: only the shape differs).  The efficiency is the mean squared jump in coordinates whitened by the
    linear covariance.  Returns rows (target, seed, l, acceptance, esjd)."""
    rows = []
    for seed in seeds:
        ts, y, th, cov = by.posterior_setup(window, seed=by.SEED + seed)
        low = by.cholesky(cov)
        inv = by.inverse(cov)
        targets = {'ridge': lambda t: by.log_posterior(t, ts, y),
                   'gauss': lambda t: -0.5 * sum((t[i] - th[i]) * inv[i][j] * (t[j] - th[j]) for i in range(2) for j in range(2))}
        for name, logp in targets.items():
            for l in ls:
                prop = [[l / math.sqrt(2) * v for v in row] for row in low]
                chain, acc = by.metropolis(logp, th, prop, steps, random.Random(7000 + seed))
                jump = 0.0
                for a, b in zip(chain, chain[1:]):
                    d0, d1 = b[0] - a[0], b[1] - a[1]
                    z0 = d0 / low[0][0]
                    z1 = (d1 - low[1][0] * z0) / low[1][1]
                    jump += z0 * z0 + z1 * z1
                rows.append({'target': name, 'seed': seed, 'l': l, 'acceptance': acc, 'esjd': jump / (len(chain) - 1)})
    return rows


# --- L1-4: does a switch inside the model make the numerical objective, and so the finite difference gradient, worse? ------------

import search as sr  # noqa: E402

T_SWITCH_OFF_GRID = 5130.0         # s; the sample times are multiples of 600 s
T_SWITCH_ON_GRID = 5400.0


def _response_switched(ts, c, g, tol, t_switch):
    """C dT/dt = G (Tout - T) + Q on for t < t_switch, then off: Heun with an Euler error estimate and the step controller of search.adaptive_response (no event location)."""
    def f(t, temp):
        return (g * (ident.TOUT - temp) + (ident.Q if t < t_switch else 0.0)) / c
    out, t, temp, h = [], 0.0, ident.TOUT, 100.0
    for target in ts:
        while t < target - 1e-9:
            h = min(h, target - t)
            k1 = f(t, temp)
            k2 = f(t + h, temp + h * k1)
            err = abs(h * (k2 - k1) / 2.0)
            if err <= tol:
                temp += h * (k1 + k2) / 2.0
                t += h
            h *= min(5.0, max(0.2, 0.9 * math.sqrt(tol / max(err, 1e-300))))
        out.append(temp)
    return out


def _exact_switched(ts, c, g, t_switch):
    tau = c / g
    t_on = ident.TOUT + ident.Q / g * (1.0 - math.exp(-t_switch / tau))
    return [ident.TOUT + ident.Q / g * (1.0 - math.exp(-t / tau)) if t <= t_switch else ident.TOUT + (t_on - ident.TOUT) * math.exp(-(t - t_switch) / tau) for t in ts]


def switch_noise_rows(tols=(1e-3, 1e-5, 1e-7, 1e-9), steps=(1e-4, 1e-6, 1e-8), c0=0.8e6):
    """For no switch, a switch at a sample time and a switch between sample times: the largest |SSE_numerical - SSE_exact| over 41 values of C within +-1 % of c0, and the
    relative error of the central difference of d SSE / d ln C at c0 (against the central difference of the exact SSE at the relative step 1e-5)."""
    ts, y = sr.data()
    rows = []
    cases = (('smooth', None), ('switch on a sample time', T_SWITCH_ON_GRID), ('switch between sample times', T_SWITCH_OFF_GRID))
    for label, tsw in cases:
        if tsw is None:
            exact = lambda c: sum((v - u) ** 2 for v, u in zip(y, _exact_switched(ts, c, ident.G, 1e9)))
            num = lambda c, tol: sum((v - u) ** 2 for v, u in zip(y, sr.adaptive_response(ts, c, ident.G, tol)))
        else:
            exact = lambda c, tsw=tsw: sum((v - u) ** 2 for v, u in zip(y, _exact_switched(ts, c, ident.G, tsw)))
            num = lambda c, tol, tsw=tsw: sum((v - u) ** 2 for v, u in zip(y, _response_switched(ts, c, ident.G, tol, tsw)))
        ref = (exact(c0 * (1 + 1e-5)) - exact(c0 * (1 - 1e-5))) / 2e-5
        cs = [c0 * (1 + 0.01 * (2.0 * i / 40 - 1.0)) for i in range(41)]
        for tol in tols:
            row = {'case': label, 'tol': tol, 'objective_error_max': max(abs(num(c, tol) - exact(c)) for c in cs)}
            for h in steps:
                row[f'grad_rel_error_h{h:g}'] = abs((num(c0 * (1 + h), tol) - num(c0 * (1 - h), tol)) / (2 * h) - ref) / abs(ref)
            rows.append(row)
    return rows


# --- L2-10: does the best design depend on the nominal values for families other than the square wave and the pulse? --------------

import oed  # noqa: E402

NOMINAL_SCALES = (0.25, 0.5, 1.0, 2.0, 4.0)


def _families():
    """family -> (candidates {label: input}); the pulse and square wave of the page, a square wave with a free duty, and 300 random 0 / 3000 W sequences."""
    fam = {'square wave, period': {p: oed.square(float(p)) for p in oed.PERIODS},
           'pulse, length (h)': {h / 2: oed.pulse(oed.QMAX, h / 2) for h in range(1, 13)},
           'square wave, duty (period 6 h)': {d: oed.square(21600.0, duty=d) for d in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)},
           'random 0 / 3000 W, seed': {s: oed.prbs(s) for s in range(300)}}
    return fam


def nominal_sensitivity_rows(scales=NOMINAL_SCALES):
    """For each family and a wrong nominal C (and, separately, G) by a factor: the candidate with the largest det F at the nominal, and its det F at the true plant divided by the
    largest det F at the true plant in the family (efficiency, 1 = as good as the best)."""
    rows = []
    for family, cands in _families().items():
        true_det = {k: oed.criteria(q)['det_f'] for k, q in cands.items()}
        best_true = max(true_det.values())
        for which in ('C', 'G'):
            for s in scales:
                kw = {'c': ident.C * s} if which == 'C' else {'g': ident.G * s}
                det = {k: oed.criteria(q, **kw)['det_f'] for k, q in cands.items()}
                pick = max(det, key=det.get)
                rows.append({'family': family, 'nominal': which, 'scale': s, 'chosen': pick, 'efficiency': true_det[pick] / best_true,
                             'best_at_true': max(true_det, key=true_det.get)})
    return rows


# --- CSV writers (python3 src/Python/optimization/open_causes2_opt.py [name ...]) -----------------------------------------------

import csv  # noqa: E402

OUT = Path(__file__).resolve().parents[3] / 'data/open-causes-2026-12b'
BAYES_SCENARIOS = (('plant', 1.0, 4000, 600), ('plant', 1.0, 20000, 200), ('plant', 3.0, 4000, 600), ('plant', 10.0, 4000, 600), ('prior', 1.0, 4000, 600))


def _g(x):
    return f'{x:.6g}'


def _write(name, columns, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([r[c] if isinstance(r[c], (str, int)) else _g(r[c]) for c in columns] for r in rows)


def write_interval():
    rows = []
    for lag in va.LAGS:
        d = interval_decomposition(lag)
        for p in ('g', 'c'):
            rows.append({'lag_s': int(lag), 'parameter': p.upper(), 'n': d['n'], 'bias_ln': d[f'bias_{p}'], 'spread_ln': d[f'spread_{p}'], 'formula_sd_ln_median': d[f'formula_sd_{p}'],
                         'formula_sd_over_spread': d[f'sd_ratio_{p}'], 'bias_in_spreads': d[f'bias_in_spreads_{p}'], 'cover_plant_formula': d[f'cover_plant_formula_{p}'],
                         'cover_centre_formula': d[f'cover_centre_formula_{p}'], 'cover_plant_spread': d[f'cover_plant_spread_{p}']})
    _write('interval_decomposition.csv', ('lag_s', 'parameter', 'n', 'bias_ln', 'spread_ln', 'formula_sd_ln_median', 'formula_sd_over_spread', 'bias_in_spreads', 'cover_plant_formula',
                                           'cover_centre_formula', 'cover_plant_spread'), rows)


def write_pareto():
    rows = [{**r, 'transformed': 'penalty'} for col in ('dev', 'sq') for r in power_scan(column=col)] + [{**r, 'transformed': 'cost'} for col in ('dev', 'sq') for r in power_scan_cost(column=col)]
    _write('pareto_power.csv', ('column', 'transformed', 'power', 'front', 'supported'), rows)
    slopes = [{'column': col, 'chord': i + 1, 'lambda_at_switch': s} for col in ('dev', 'sq') for i, s in enumerate(front_slopes(col))]
    _write('pareto_chords.csv', ('column', 'chord', 'lambda_at_switch'), slopes)


def write_bayes():
    runs = []
    for truth, tau, steps, n in BAYES_SCENARIOS:
        r = bayes_coverage(n, truth, tau=tau, steps=steps)
        for k, (hg, hc, lg, lc) in enumerate(r['per_run']):
            runs.append({'truth_from': truth, 'tau': tau, 'steps': steps, 'run': k, 'hit_g': hg, 'hit_c': hc, 'lin_hit_g': lg, 'lin_hit_c': lc})
    _write('bayes_coverage_runs.csv', ('truth_from', 'tau', 'steps', 'run', 'hit_g', 'hit_c', 'lin_hit_g', 'lin_hit_c'), runs)


def write_ridge():
    rows = ridge_scale_scan(steps=10000)
    _write('ridge_scale.csv', ('target', 'seed', 'l', 'acceptance', 'esjd'), rows)


def write_switch():
    _write('switch_noise.csv', ('case', 'tol', 'objective_error_max', 'grad_rel_error_h0.0001', 'grad_rel_error_h1e-06', 'grad_rel_error_h1e-08'), switch_noise_rows())


def write_nominal():
    _write('nominal_design.csv', ('family', 'nominal', 'scale', 'chosen', 'efficiency', 'best_at_true'), nominal_sensitivity_rows())


WRITERS = {'interval': write_interval, 'pareto': write_pareto, 'bayes': write_bayes, 'ridge': write_ridge, 'switch': write_switch, 'nominal': write_nominal}

if __name__ == '__main__':
    for name in sys.argv[1:] or WRITERS:
        WRITERS[name]()
        print('wrote', name)
