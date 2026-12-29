#!/usr/bin/env python3
"""S271 audit of L2-2: the numbers of the page recomputed without src/Python/language/arrays.py.

omc (local, 1.28.0-dev.beta.2) runs the models of src/Modelica/language-experiments/arrays/ (through the shared runner, only to get the result CSV);
every exact solution below is written here from its own derivation (closed forms of the first order ODE, the piecewise solution for a piecewise linear input).
The error of a quantity is the maximum over ALL rows of the result CSV (rows at a corner of a piecewise linear function accept either one-sided value of Q).
Output: indep_fn.csv (quantity, value, note) and rows.json (row counts and the duplicated times).  Run with TMPDIR inside the worktree, CPU idle, no other omc.
"""
import csv
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
from omc_run import run_language_model  # noqa: E402  (only the runner; no number of the writer is used)

EXP = ROOT / 'src/Modelica/language-experiments/arrays'
OUT = []


def annotation(model):
    text = (EXP / f'{model}.mo').read_text(encoding='utf-8')
    g = lambda k: float(re.search(rf'{k} = ([0-9.e+-]+)', text).group(1))
    return g('StopTime'), g('Tolerance'), int(round(g('StopTime') / g('Interval')))


def run(model):
    stop, tol, n = annotation(model)
    r = run_language_model('arrays', model, stop_time=stop, tolerance=tol, intervals=n)
    assert r['result'] is not None, (model, r['diag'])
    return r['result']


def put(q, v, note=''):
    OUT.append((q, v, note))


def first_order(tout, g, c, t):
    return tout * (1.0 - math.exp(-g * t / c))


# ---- wall G, time constants ----
def wall_g(d, k):
    return 1.0 / sum(di / ki for di, ki in zip(d, k))


D3, K3 = [0.1, 0.1, 0.05], [1.4, 0.8, 0.12]
G3, G2 = wall_g(D3, K3), wall_g(D3[:2], K3[:2])
put('wall_G3', G3)
put('wall_G2', G2)
put('wall_tau3', 2e4 / G3)
put('wall_tau2', 2e4 / G2)
res = run('FnWallG')
put('wall_err_T3', max(abs(v - first_order(1, G3, 2e4, t)) for t, v in zip(res['time'], res['T3'])), 'all rows')
put('wall_err_T2', max(abs(v - first_order(1, G2, 2e4, t)) for t, v in zip(res['time'], res['T2'])), 'all rows')

# ---- array output ----
R = [d / k for d, k in zip(D3, K3)]
for i, r in enumerate(R):
    put(f'arrayout_R{i + 1}', r)
res = run('FnArrayOut')
put('arrayout_err_T', max(abs(v - first_order(1, 1 / sum(R), 2e4, t)) for t, v in zip(res['time'], res['T'])), 'all rows')


# ---- record function ----
def layer(d):
    return 1.4 / d, 2240 * 840 * d


G, C = layer(0.1)
Gt, Ct = layer(0.05)
put('record_G', G)
put('record_C', C)
put('record_Gt', Gt)
put('record_Ct', Ct)
put('record_tau', C / G)
put('record_tau_thin', Ct / Gt)
res = run('FnRecord')
put('record_err_T', max(abs(v - first_order(1, G, C, t)) for t, v in zip(res['time'], res['T'])), 'all rows')
put('record_err_Tt', max(abs(v - first_order(1, Gt, Ct, t)) for t, v in zip(res['time'], res['Tt'])), 'all rows')
res = run('FnRecordOut')
put('recordout_err_T', max(abs(v - first_order(1, G, C, t)) for t, v in zip(res['time'], res['T'])), 'all rows')
put('recordout_err_Tt', max(abs(v - first_order(1, Gt, Ct, t)) for t, v in zip(res['time'], res['Tt'])), 'all rows')
res = run('FnRecordCopy')
put('recordcopy_err_T', max(abs(v - first_order(1, G, C, t)) for t, v in zip(res['time'], res['T'])), 'all rows')
put('recordcopy_err_Tt_vs_half', max(abs(v - first_order(1, Gt, Ct, t)) for t, v in zip(res['time'], res['Tt'])), 'all rows; the copy-then-change should have given the half layer')
put('recordcopy_err_Tt_vs_unchanged', max(abs(v - first_order(1, G, C, t)) for t, v in zip(res['time'], res['Tt'])), 'all rows; 0 means the thin layer is the unchanged concrete')


# ---- defaults and named arguments ----
def psat(tc, a=17.62, b=243.12, p0=611.2):
    return p0 * math.exp(a * tc / (b + tc))


P = {'default': psat(20), 'named': psat(20, b=237.7, a=17.27), 'full': psat(20, 17.62, 243.12, 600.0)}
for k, v in P.items():
    put(f'psat_{k}', v)
for model in ('FnDefaults', 'FnInline'):
    res = run(model)
    for col, key in (('pDefault', 'default'), ('pNamed', 'named'), ('pFull', 'full')):
        # the pressure relaxes to the function value with tau = 600 s: p = ps (1 - exp(-t/600)); the page's relative error divides by ps
        put(f'{model}_err_{col}_rel', max(abs(v - P[key] * (1 - math.exp(-t / 600.0))) / P[key] for t, v in zip(res['time'], res[col])), 'all rows, divided by ps')
res_d, res_i = run('FnDefaults'), run('FnInline')
put('inline_vs_defaults_max_diff', max(abs(a - b) for c in ('pDefault', 'pNamed', 'pFull') for a, b in zip(res_d[c], res_i[c])), 'all rows')

# ---- vectorized ----
res = run('FnVector')
for i, tc in enumerate((5, 15, 25)):
    ps = psat(tc)
    put(f'vector_ps{i + 1}', ps)
    put(f'vector_err_p{i + 1}_rel', max(abs(v - ps * (1 - math.exp(-t / 600.0))) / ps for t, v in zip(res['time'], res[f'p[{i + 1}]'])), 'all rows, divided by ps')

# ---- table interpolation: the piecewise exact solution ----
TT = [0, 3600, 7200, 10800, 14400]
TO = [0, 1, 1, 0.5, 0.5]
TAU = 1800.0


def interp_exact(t):
    """T' = (To(t) - T)/tau, T(0) = 0, To piecewise linear: on a segment To(t) = a + b (t - t0), T = To - b tau + (T0 - To(t0) + b tau) exp(-(t - t0)/tau)."""
    T0 = 0.0
    for i in range(len(TT) - 1):
        t0, t1 = TT[i], TT[i + 1]
        b = (TO[i + 1] - TO[i]) / (t1 - t0)
        te = min(t, t1)
        T1 = TO[i] + b * (te - t0) - b * TAU + (T0 - TO[i] + b * TAU) * math.exp(-(te - t0) / TAU)
        if t <= t1:
            return T1
        T0 = T1
    return T0


res = run('FnInterp')
put('interp_err_T', max(abs(v - interp_exact(t)) for t, v in zip(res['time'], res['T'])), 'all rows')

# ---- the hold models: T = f(time), Q = C der(T) ----
CH = 1e5
W = 2 * math.pi / 86400


def q_one_of(corners, qfun):
    """exact Q on a row: at a corner time either one-sided value is accepted (returns the pair)."""
    return lambda t: (qfun(t - 1e-6), qfun(t + 1e-6)) if any(abs(t - c) < 1e-9 for c in corners) else (qfun(t),) * 2


def ramp_t(t):
    return 18.0 if t <= 3600 else 22.0 if t >= 7200 else 18 + 4 * (t - 3600) / 3600


def ramp_q(t):
    return CH * 4 / 3600 if 3600 < t < 7200 else 0.0


def table_t(t):
    ts = [18, 18, 22, 22, 20]
    for i in range(4):
        if t <= TT[i + 1]:
            return ts[i] + (ts[i + 1] - ts[i]) * (t - TT[i]) / (TT[i + 1] - TT[i])
    return ts[-1]


def table_q(t):
    ts = [18, 18, 22, 22, 20]
    for i in range(4):
        if t < TT[i + 1]:
            return CH * (ts[i + 1] - ts[i]) / (TT[i + 1] - TT[i])
    return 0.0


def erf_t(t):
    return 20 + 2 * math.erf((t - 7200) / 3600)


def erf_q(t):
    return CH * 2 * 2 / math.sqrt(math.pi) * math.exp(-((t - 7200) / 3600) ** 2) / 3600


HOLD = {'FnHoldSmooth': (lambda t: 20 + 3 * math.sin(W * t), lambda t: CH * 3 * W * math.cos(W * t), []),
        'FnHoldRamp': (ramp_t, ramp_q, [3600, 7200]), 'FnHoldNoDer': (ramp_t, ramp_q, [3600, 7200]),
        'FnHoldInterp': (table_t, table_q, TT), 'FnHoldExtDer': (erf_t, erf_q, [])}
for model, (ft, fq, corners) in HOLD.items():
    res = run(model)
    et = max(abs(v - ft(t)) for t, v in zip(res['time'], res['T']))
    eq, n_corner = 0.0, 0
    for t, q in zip(res['time'], res['Q']):
        lo, hi = q_one_of(corners, fq)(t)
        if lo != hi:
            n_corner += 1
        eq = max(eq, min(abs(q - lo), abs(q - hi)))
    put(f'{model}_err_T', et, 'all rows')
    put(f'{model}_err_Q', eq, f'all rows; {n_corner} corner rows accept either one-sided value')
    put(f'{model}_rows', len(res['time']), f'duplicated times: {len(res["time"]) - len(set(res["time"]))}')
    put(f'{model}_Q_max', max(res['Q']))
    put(f'{model}_Q_min', min(res['Q']))

# FnHoldExt: the exact Q range the log of the CI is compared with
ts = [i * 60.0 for i in range(241)]
put('FnHoldExt_exact_Q_min', min(erf_q(t) for t in ts))
put('FnHoldExt_exact_Q_max', max(erf_q(t) for t in ts))
put('FnHoldExt_C_times_4K_over_3600s', CH * 4 / 3600, 'the value that the 1.27.2 Q takes with the sign +-')

with (HERE / 'indep_fn.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['quantity', 'value', 'note'])
    for q, v, n in OUT:
        w.writerow([q, repr(float(v)), n])
print(f'wrote {len(OUT)} rows')
