"""最適化 L2 の確かめる問い（book/deep-dive/optimization/exercises/l2.md）の、解答の数字の計算（S174）。

(a) data/optimization* の CSV の値、(b) src/Python/optimization/ の関数を既定以外の引数で呼んだ結果、(c) 手計算の式の値、のどれか。
問題文に書いて与えた数字は、ここに書かなくてよい（試験が除く）。
"""
import inspect
import math
import random
import statistics

from opt_ex_common import csv_value, log2, registry  # noqa: F401

import adjoint
import bayes
import constraints
import estimate
import gpbo
import identify as idf
import kkt
import lsq
import mixedint
import nsga2
import oed
import open_causes_opt
import robust
import shooting
import sobol

CHECKS, FACTS, check, fact = registry()
ident = idf.ident
EPS = 2.2e-16                                   # 本文が使う倍精度の機械イプシロン


# --- L2-1 -----------------------------------------------------------------------------------------------------------

@check('L2-1-1')
def _():
    k = 4.9e7
    return [k * k, EPS * k * k, EPS * k, 3.2e-3 / (EPS * k * k), (EPS * k * k) / 3.2e-3, 3.3e-10 / (EPS * k)]


@check('L2-1-2')
def _():
    r = lsq.window_study(windows=(1800,))[0]
    return [r['s2'], r['cond'], r['weak_g'], r['weak_c'], r['normal_vs_qr'], 0.115 / r['s2'], 100 * 0.115 / r['s2']]


# --- L2-2 -----------------------------------------------------------------------------------------------------------

@check('L2-2-1')
def _():
    lam = 1.4533
    x, y = 2 / (1 + lam), 2 / (2 + lam)
    g = x * x + y * y - 1
    f = (x - 2) ** 2 + 2 * (y - 1) ** 2
    f0, f1 = kkt.reference(1.0)[2], kkt.reference(1.01)[2]
    lam0 = kkt.reference(1.0)[1]
    err = lambda eps: abs(kkt.reference(1.0 + eps)[2] - f0 + lam0 * eps)
    return [x, y, g, f, 0.01 * lam, -0.01 * lam, f - 0.01 * lam, f1, f0, f1 - f0, (f1 - f0) + 0.01 * lam0, 10.0, err(0.01) / err(0.001)]


@fact('L2-2-1')
def _():
    """予測の誤差（ε で動かした f* の変化と -λε の差）は ε の 2 乗で縮む（ε を 10 分の 1 にすると 100 分の 1）。"""
    lam = kkt.reference(1.0)[1]
    err = lambda eps: abs(kkt.reference(1.0 + eps)[2] - kkt.reference(1.0)[2] + lam * eps)
    return 90 < err(0.01) / err(0.001) < 110


@check('L2-2-2')
def _():
    p = kkt.penalty_path((1000.0, 10000.0))
    b = kkt.barrier_path((0.1, 0.001))
    xr = kkt.reference(1.0)[0]
    gap = lambda r: max(abs(a - b) for a, b in zip(r['x'], xr))                  # 解 x の厳密解との差（大きい方の成分）
    return [p[0]['violation'], p[1]['violation'], p[0]['cond'], p[1]['cond'], p[0]['lam_est'], p[1]['lam_est'],
            b[0]['g'], b[0]['lam_est'], b[1]['g'], b[1]['lam_est'], p[1]['cond'] / p[0]['cond'], kkt.reference(1.0)[1], gap(p[0]), gap(p[1])]


@fact('L2-2-2')
def _():
    """罰則法の解は円の外（違反 > 0）、障壁法の解は円の内（g < 0）。どちらも μ を動かしても同じ向きから乗数 1.4533 に近づく。"""
    p = kkt.penalty_path((1000.0, 10000.0))
    b = kkt.barrier_path((0.1, 0.001))
    lam = kkt.reference(1.0)[1]
    xr = kkt.reference(1.0)[0]
    gap = [max(abs(a - c) for a, c in zip(r['x'], xr)) for r in p]
    return (all(r['violation'] > 0 for r in p) and all(r['g'] < 0 for r in b)
            and p[0]['lam_est'] < p[1]['lam_est'] < lam < b[1]['lam_est'] < b[0]['lam_est']
            and abs(gap[0] / gap[1] - 10) < 0.5 and abs(p[0]['violation'] / p[1]['violation'] - 10) < 0.5)   # μ を 10 倍にすると解も 10 倍正確


# --- L2-3 -----------------------------------------------------------------------------------------------------------

@check('L2-3-1')
def _():
    r = adjoint.count_study(groups=(48,))[0]
    big = adjoint.count_study(groups=(96,))[0]
    return [r['fd_central'], r['forward'], r['adjoint'], big['forward'], big['forward'] / big['adjoint']]


@fact('L2-3-1')
def _():
    """式 192 N・96 (N + 1)・192 が、表の N の全部で成り立つ。"""
    rows = adjoint.count_study(groups=(1, 2, 4, 8, 16, 32, 96))
    return all(r['fd_central'] == 192 * r['n'] and r['forward'] == 96 * (r['n'] + 1) and r['adjoint'] == 192 for r in rows)


@check('L2-3-2')
def _():
    a, b = adjoint.adjoint_study(step_counts=(24, 48))
    return [a['diff'], b['diff'], a['diff'] / b['diff'], a['err_discrete'], b['err_discrete'], a['err_continuous'], b['err_continuous']]


# --- L2-4 -----------------------------------------------------------------------------------------------------------

@check('L2-4-1')
def _():
    a, b, p4, p8 = 7.0, 0.1, 97.409, 9488.5
    t = [0.5, a * a / 8, b * p4 / 5, b * b * p8 / 18]
    return t + [0.01, sum(t), 0.3139 + 0.4424, 0.5576 + 0.4424 + 0.2437, 1000 * 5, 1024 * 7]


@fact('L2-4-1')
def _():
    ex = sobol.ishigami_exact()
    return (abs(ex['var'] - 13.8446) < 1e-4 and abs(sum(ex['s1']) - 0.7563) < 1e-4 and abs(sum(ex['st']) - 1.2437) < 1e-4
            and abs(ex['st'][2] - (1 - sum(ex['s1']))) < 1e-12)


@check('L2-4-2')
def _():
    out = []
    for seed in (140, 141):
        (s, st), n = sobol.estimate(sobol.ishigami, 3, 200, seed)[0][0], sobol.estimate(sobol.ishigami, 3, 200, seed)[1]
        out += [s[0], s[2], st[2]]
    return out + [n, out[0] - 0.3139, out[3] - 0.3139]


# --- L2-5 -----------------------------------------------------------------------------------------------------------

@check('L2-5-1')
def _():
    s2 = lsq.window_study(windows=(1800,))[0]['s2']
    sigma = 0.115
    row = bayes.linear_study(windows=(1800,))[0]
    post = 1 / math.sqrt((s2 / sigma) ** 2 + 1.0)
    w = lsq.window_study(windows=(1800,))[0]
    return [w['weak_g'], w['weak_c'], s2, sigma / s2, 100 * sigma / s2, post, 100 * post, row['flat_sd_g'], row['post_sd_g'],
            bayes.SIGMA, 0.2, 100 * (bayes.SIGMA / sigma - 1), 100 * (1 - w['weak_g']), bayes.SIGMA * w['weak_g'] / s2]


@fact('L2-5-1')
def _():
    """コードの σ は ±0.2 K の一様雑音の標準偏差 0.2/√3（0.115 でない）。flat_sd_g は σ·(弱い向きの ln G 成分)/s2 に一致する。"""
    w = lsq.window_study(windows=(1800,))[0]
    row = bayes.linear_study(windows=(1800,))[0]
    return abs(bayes.SIGMA - 0.2 / math.sqrt(3)) < 1e-12 and abs(bayes.SIGMA * w['weak_g'] / w['s2'] - row['flat_sd_g']) < 1e-4


def _seed_sweep(first=142, n=10):
    """proposal_study を種 first から n 通りで回す（bayes.SEED を一時的に替える）。(種, 受理率の dict, ln G の有効標本数の dict) の列。"""
    saved, out = bayes.SEED, []
    try:
        for seed in range(first, first + n):
            bayes.SEED = seed
            rows = {r['proposal']: r for r in bayes.proposal_study(steps=2000, burn=200, isotropic=(0.02, 0.4))}
            out.append((seed, {k: v['acceptance'] for k, v in rows.items()}, {k: v['ess_g'] for k, v in rows.items()}))
    finally:
        bayes.SEED = saved
    return out


@check('L2-5-2')
def _():
    rows = {r['proposal']: r for r in bayes.proposal_study(steps=2000, burn=200, isotropic=(0.02, 0.4))}
    out = []
    for key in ('iso0.02', 'iso0.4', 'tuned'):
        out += [rows[key]['acceptance'], rows[key]['ess_g'], rows[key]['ess_c']]
    sweep = _seed_sweep()
    tuned = [e['tuned'] for _, _, e in sweep]
    odd = [s for s, _, e in sweep if max(e, key=e.get) != 'tuned']
    return out + [rows['tuned']['ess_g'] / 1800, 222 / 9000, 1800, 9000, len(sweep), odd[0], min(tuned), max(tuned), min(tuned) / 1800, max(tuned) / 1800]


@fact('L2-5-2')
def _():
    """この種（142）では、受理率は等方 0.02 が最大、有効標本数は線形近似の形の提案が最大で等方 0.02 が最小。
    種 142 から 10 通りでは、受理率の最大は 10 通りとも等方 0.02、有効標本数が最大の等方 0.02 は 0 通り、線形近似の形が最大は 9 通り（残る 1 通りは種 145 の等方 0.4）。"""
    rows = {r['proposal']: r for r in bayes.proposal_study(steps=2000, burn=200, isotropic=(0.02, 0.4))}
    acc = {k: v['acceptance'] for k, v in rows.items()}
    ess = {k: v['ess_g'] for k, v in rows.items()}
    here = max(acc, key=acc.get) == 'iso0.02' and max(ess, key=ess.get) == 'tuned' and min(ess, key=ess.get) == 'iso0.02'
    sweep = _seed_sweep()
    best = {s: max(e, key=e.get) for s, _, e in sweep}
    return (here and all(max(a, key=a.get) == 'iso0.02' for _, a, _ in sweep) and list(best.values()).count('iso0.02') == 0
            and [s for s, b in best.items() if b != 'tuned'] == [145] and best[145] == 'iso0.4')


@check('L2-5-3')
def _():
    return [2.38 / math.sqrt(2), 2.38 / math.sqrt(20), 2.38 / math.sqrt(1)]


# --- L2-6 -----------------------------------------------------------------------------------------------------------

@check('L2-6-1')
def _():
    phi1, phi0 = 0.24197, 0.3989
    ei = gpbo.expected_improvement
    return [0.5 * 0.84134 + 0.5 * phi1, 1.0 * phi0, 0.8, ei(0.5, 0.5, 1.0), ei(1.0, 1.0, 1.0), ei(0.2, 0.01, 1.0)]


@check('L2-6-2')
def _():
    rows = gpbo.kernel_study(n=20, ells=(0.05, 2.0))
    return [(20 + 1e-6) / 1e-6, rows[0]['cond'], rows[1]['cond'], rows[0]['chol_vs_qr'], rows[1]['chol_vs_qr'], EPS * rows[1]['cond']]


@fact('L2-6-2')
def _():
    """条件数は上限 (n + ν)/ν を超えず、Cholesky の解と QR の解の差は ε κ より小さい。"""
    rows = gpbo.kernel_study(n=20, ells=(0.05, 2.0))
    return all(r['cond'] <= (20 + 1e-6) / 1e-6 and r['chol_vs_qr'] < EPS * r['cond'] * 1e3 for r in rows) and rows[1]['chol_vs_qr'] < EPS * rows[1]['cond']


@check('L2-6-3')
def _():
    v = lambda m, k: csv_value('optimization-l2c/bo_dim.csv', {'variables': m, 'method': k}, 'median')
    r = lambda m: v(m, 'ei') / v(m, 'random')
    room = lambda m: csv_value('optimization-l2c/bo_room.csv', {'method': m, 'evals': 36}, 'median')
    return [room('random'), room('nelder-mead'), room('ei'), r(2), r(4), r(8), v(8, 'ei'), v(8, 'random'),
            csv_value('optimization-l2c/bo_dim.csv', {'variables': 8, 'method': 'ei'}, 'min'),
            csv_value('optimization-l2c/bo_dim.csv', {'variables': 8, 'method': 'random'}, 'max'),
            csv_value('optimization-l2c/bo_dim.csv', {'variables': 8, 'method': 'ei'}, 'max')]


# --- L2-7 -----------------------------------------------------------------------------------------------------------

@check('L2-7-1')
def _():
    k = 1 - math.exp(-0.5)
    return [k, math.exp(20) * k, math.exp(40) * k, 1e-16 * math.exp(40) * k, math.exp(5) * k]


@check('L2-7-2')
def _():
    out = []
    for r in shooting.unstable_study(step_counts=(10, 20)):
        out += [r['sens'], r['cond'], EPS * r['cond'], r['err_single'], r['err_multiple']]
    return out


@fact('L2-7-2')
def _():
    """単一射撃の誤差は ε κ の目安より小さく、多重射撃の誤差は 1e-14 未満。"""
    rows = shooting.unstable_study(step_counts=(10, 20))
    return all(r['err_single'] < EPS * r['cond'] and r['err_multiple'] < 1e-14 for r in rows)


# --- L2-8 -----------------------------------------------------------------------------------------------------------

@check('L2-8-1')
def _():
    pts = [(100.0, 200.0), (400.0, 100.0), (800.0, 50.0), (1000.0, 20.0)]
    ref = (1200.0, 250.0)
    d = nsga2.crowding_distance(pts, [0, 1, 2, 3])
    return [900, 180, 1100 * 50, 800 * 100, 400 * 50, 200 * 30, nsga2.hypervolume(pts, ref), nsga2.hypervolume(pts + [(500.0, 150.0)], ref),
            700 / 900, 150 / 180, d[1], 600 / 900, 80 / 180, d[2]]


@check('L2-8-2')
def _():
    pts = [(1, 9), (5, 6), (9, 1)]
    hull = nsga2.lower_hull(nsga2.front_2d(pts))
    return [9 + (1 - 9) * (5 - 1) / (9 - 1), 4 / 3, 4 / 5, 100 - 100 * 52 / 3300, 100 * 52 / 3300]


@fact('L2-8-2')
def _():
    pts = [(1, 9), (5, 6), (9, 1)]
    hull = nsga2.lower_hull(nsga2.front_2d(pts))
    lam_ok = [lam / 100 for lam in range(1, 1000) if min(pts, key=lambda p: p[0] + lam / 100 * p[1]) == (5, 6)]
    return hull == [(1, 9), (9, 1)] and nsga2.above_hull((5, 6), hull) and not lam_ok


# --- L2-9 -----------------------------------------------------------------------------------------------------------

@check('L2-9-1')
def _():
    room = kkt.Room()
    _, v, _ = constraints.penalty_solution(['circle', 'line'], 1000.0)
    return [constraints.minimum_cap(room, 19.0), constraints.minimum_cap(room, 21.0), v['line'], 1000.0 * v['line'], v['circle']]


@fact('L2-9-1')
def _():
    """μ を 10 倍にしても最大の違反は 0.4 付近のまま（実行可能なら 1/μ で縮む）。"""
    a = max(constraints.penalty_solution(['circle', 'line'], 100.0)[1].values())
    b = max(constraints.penalty_solution(['circle', 'line'], 1000.0)[1].values())
    return 0.9 < b / a < 1.1


@check('L2-9-2')
def _():
    lam = 1.4533
    out = [lam / (100.0 * s * s) for s in (0.1, 1.0, 10.0, 1000.0)]
    v01 = constraints.penalty_solution(['circle'], 100.0, scale=0.1)[1]['circle']
    v10 = constraints.penalty_solution(['circle'], 100.0, scale=10.0)[1]['circle']
    scales = (0.1, 0.2, 0.5, 1.0)                                   # 答が実測 / 予測を並べる s
    return out + [v01, v10, math.sqrt(lam / (100.0 * 1e-4))] + _scale_ratios(scales) + list(scales[1:3])


def _scale_ratios(scales):
    """実測の違反 / 予測 λ/(μ s²)。"""
    return [constraints.penalty_solution(['circle'], 100.0, scale=s)[1]['circle'] / (1.4533 / (100.0 * s * s)) for s in scales]


@fact('L2-9-2')
def _():
    """違反が小さくなる（s が大きい）ほど、実測 / 予測は 1 に近づく（0.1 で 0.5 台、10 で 1.00）。"""
    r = _scale_ratios((0.05, 0.1, 0.2, 0.5, 1.0, 3.0, 10.0))
    return all(a < b for a, b in zip(r, r[1:])) and r[1] < 0.6 and abs(r[-1] - 1) < 1e-3


# --- L2-10 ----------------------------------------------------------------------------------------------------------

@check('L2-10-1')
def _():
    rows = [oed.criteria(q) for q in (oed.constant(1500.0), oed.constant(3000.0), oed.square(21600))]
    ph = open_causes_opt.phase_rows(hours=(3,))[0]
    return ([100 * r['sd_g'] for r in rows] + [r['cond'] for r in rows] + [r['corr'] for r in rows]
            + [100 * (1 - ph['cool_share_cc']), 100 * ph['cool_share_gg'], ph['cool_share_cc'], ph['cool_share_gg']])


def _phase_ok():
    ph = open_causes_opt.phase_rows(hours=(3,))[0]
    sq = oed.criteria(oed.square(21600))
    return (abs(sq['cond'] - oed.criteria(oed.pulse(oed.QMAX, 3))['cond']) < 1e-9
            and 0.82 < 1 - ph['cool_share_cc'] < 0.84 and 0.83 < ph['cool_share_gg'] < 0.85)


@fact('L2-10-1')
def _():
    a, b = oed.criteria(oed.constant(1500.0)), oed.criteria(oed.constant(3000.0))
    return abs(a['sd_g'] / b['sd_g'] - 2) < 1e-4 and abs(a['cond'] - b['cond']) < 1e-6 and abs(a['corr'] - b['corr']) < 1e-6 and _phase_ok()


@check('L2-10-2')
def _():
    scan = {r['period']: 100 * r['sd_g'] for r in oed.period_scan()[0]}
    return [scan[p] for p in (7200, 8400, 9600, 10800, 12000, 21600, 1200, 6000)] + [1200, 6000]


@fact('L2-10-2')
def _():
    scan = [100 * r['sd_g'] for r in oed.period_scan()[0]]
    rises = sum(b > a for a, b in zip(scan, scan[1:]))
    return rises >= 3 and scan.index(min(scan)) == len(scan) - 1


# --- L2-11 ----------------------------------------------------------------------------------------------------------

@check('L2-11-1')
def _():
    rows, _ = robust.compare(n=20, n_test=200)
    within = [100 * r['within'] for r in rows]
    return within + [100 * math.sqrt(rows[3]['within'] * (1 - rows[3]['within']) / 200)]


@check('L2-11-2')
def _():
    test = robust.scenarios(2000, robust.SEED + 1)                       # 本文の試験の標本 2000 通り
    edge, best = robust.evaluate(4.5, test)['mean'], robust.evaluate(5.5, test)['mean']
    cap55 = min((5.25, 5.5, 5.75), key=lambda c: statistics.fmean(robust.day(c, r)[0] for r in test))     # 谷の底（本文の N = 100 の中央値の上限）
    return [1970 - 1887, 100 * (1970 - 1887) / 1887, 2534 - 2486, 100 * (2534 - 2486) / 2534, 2721 - 2619, 100 * (2721 - 2619) / 2721,
            1887 - 1829, 1881 - 1877, edge, edge - best, 100 * (edge - best) / best, cap55,
            inspect.signature(robust.sample_size_study).parameters['reps'].default]


# --- L2-12 ----------------------------------------------------------------------------------------------------------

@check('L2-12-1')
def _():
    return [2 ** 12, 2 ** 12 / 41, 2 ** 24, 2 ** 24 / 729, 100 * (23.69 - 14.33) / 23.69, 100 * (18.37 - 14.32) / 18.37, 208.8 / 23.69]


@check('L2-12-2')
def _():
    d = mixedint.Design(nb=6)
    r = mixedint.branch_and_bound(d)
    bf = mixedint.brute_force(d)
    return [r['cost'], r['nodes'], r['root_bound'], r['rounded_cost'], bf[0], 2 ** 6, r['rounded_cost'] / r['cost'], 100 * (r['cost'] - r['root_bound']) / r['cost']]


@fact('L2-12-2')
def _():
    d = mixedint.Design(nb=6)
    r, bf = mixedint.branch_and_bound(d), mixedint.brute_force(d)
    z0, _ = mixedint.relax(d, {})
    return abs(r['cost'] - bf[0]) < 1e-9 and r['root_bound'] < r['cost'] < r['rounded_cost'] and all(v >= 0.5 for v in z0)


# --- L2-13 ----------------------------------------------------------------------------------------------------------

@check('L2-13-1')
def _():
    a, b = math.exp(-100 * 600 / 1e6), (1 - math.exp(-100 * 600 / 1e6)) / 100
    return [-100 * 600 / 1e6, a, b, estimate.A, estimate.B, 400 * b, 400 / 100, 1e6 / 100, 1e6 / 100 / 600, 10800 / 600]


@check('L2-13-2')
def _():
    ys, temps, _ = estimate.truth(160000)
    out = []
    for sd in (0.001, 15.0, 75.0, 300.0):
        f, _ = estimate.kalman(ys, sd)
        out.append(estimate.rms([x[0] - t for (x, _), t in zip(f, temps)]))
    out.append(estimate.rms([y - t for y, t in zip(ys, temps)]))
    better = 0
    for seed in range(160000, 160030):
        ys, temps, _ = estimate.truth(seed)
        f, _ = estimate.kalman(ys, 75.0)
        better += estimate.rms([x[0] - t for (x, _), t in zip(f, temps)]) < estimate.rms([y - t for y, t in zip(ys, temps)])
    return out + [better, 161000, 162000, 163000]                  # 後ろの 3 つは、FACT が 9・10・10 通りを数える種の先頭


@check('L2-13-3')
def _():
    ys, _, _ = estimate.truth(160000)
    kf = estimate.kalman(ys, 15.0)
    ref = kf[0][36][0]
    same = estimate.mhe(ys, 36, 12, kf=kf, arrival=True, sd_d=15.0)
    other = estimate.mhe(ys, 36, 12, kf=kf, arrival=True, sd_d=75.0)
    k24 = abs(estimate.mhe(ys, 24, 12, kf=kf, arrival=True, sd_d=75.0)[1] - kf[0][24][0][1])        # 同じ種の 24 点目
    return [ref[1], abs(same[1] - ref[1]), abs(other[0] - ref[0]), abs(other[1] - ref[1]), k24]


@fact('L2-13-3')
def _():
    ys, _, _ = estimate.truth(160000)
    kf = estimate.kalman(ys, 15.0)
    ref = kf[0][36][0]
    same = estimate.mhe(ys, 36, 12, kf=kf, arrival=True, sd_d=15.0)
    other = estimate.mhe(ys, 36, 12, kf=kf, arrival=True, sd_d=75.0)
    return abs(same[1] - ref[1]) < 1e-6 and abs(same[0] - ref[0]) < 1e-9 and abs(other[1] - ref[1]) > 1.0


def _best_sd(first, n=10):
    """試した 5 つの `sd_d` のうち、n 通りの種（first から）で温度の誤差が最小になる値の列。"""
    best = []
    for seed in range(first, first + n):
        ys, temps, _ = estimate.truth(seed)
        err = {}
        for sd in (0.001, 3.0, 15.0, 75.0, 300.0):
            f, _ = estimate.kalman(ys, sd)
            err[sd] = estimate.rms([x[0] - t for (x, _), t in zip(f, temps)])
        best.append(min(err, key=err.get))
    return best


@fact('L2-13-2')
def _():
    """試した 5 つの `sd_d` のうち、10 通りの種（160000 から）で温度の誤差が最小になるのは、75 が 9 通り、300 が 1 通り。
    種 161000・162000・163000 からの 10 通りずつでは、75 が 9・10・10 通り（数も種で動く）。"""
    best = _best_sd(160000)
    return (best.count(75.0) == 9 and best.count(300.0) == 1
            and [_best_sd(s).count(75.0) for s in (161000, 162000, 163000)] == [9, 10, 10])
