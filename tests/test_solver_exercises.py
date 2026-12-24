"""ソルバーの掘り下げ資料 L1・L2 の「確かめる問い」（book/deep-dive/solvers/exercises/l1.md・l2.md、S173）の形と、解答の数字の検査。標準ライブラリだけ、通信しない。

解答の数字は、(a) 既存の CSV の値、(b) src/Python/solvers/ の関数を既定以外の引数で呼んだ結果、(c) 手計算の式の値、のどれか。ここで同じ計算をやり直し、
解答に書いた数字と、有効数字の桁まで合わせる（CHECKS）。逆向きも見る。解答に新しい数字（小数点・指数を含むもの、10 以上の整数）を足したら、
問題の文に無い限り CHECKS に足さないと落ちる。問題に書いて与えた数字は、解答で繰り返してよい。
`python3 tests/test_solver_exercises.py --dump` は、各問いの値を表示する（解答を書くときに使う）。
"""
import csv
import math
import re
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/solvers'))
EXDIR = ROOT / 'book/deep-dive/solvers/exercises'

import adaptive as ad  # noqa: E402
import beyond_ode as bd  # noqa: E402
import clocked as ck  # noqa: E402
import control as ct  # noqa: E402
import dae  # noqa: E402
import dense_out as do  # noqa: E402
import events as ev  # noqa: E402
import experiments as ex  # noqa: E402
import implicit as ip  # noqa: E402
import init_cons as ic  # noqa: E402
import multistep as ms  # noqa: E402
import rk  # noqa: E402
import sens_solver as ss  # noqa: E402
import sparse_krylov as sk  # noqa: E402
import stability as st  # noqa: E402
import stiff_rri as sr  # noqa: E402

KINDS = {'手計算', '実行', '解釈', '誤り', '段'}
PAGES = {'l1': [f'L1-{n}' for n in range(1, 12)], 'l2': [f'L2-{n}' for n in range(1, 13)]}
CHECKS, FACTS = {}, {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


def fact(pid):
    def reg(fn):
        FACTS[pid] = fn
        return fn
    return reg


def csv_value(rel, where, column):
    """data/ の CSV から、列の値が文字列で一致する最初の行の column（float）。"""
    with (ROOT / 'data' / rel).open(newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if all(row[k] == str(v) for k, v in where.items()):
                return float(row[column])
    raise KeyError((rel, where, column))


def log2(a, b):
    return math.log2(a / b)


# --- L1 --------------------------------------------------------------------------------------------------------------

@check('L1-2-1')
def _():
    z, count = ev.algebraic_z(0.0)                          # z^3 + z = 1 - x を x = 0 で
    z1 = 0.0 + 1.0 / 1.0                                     # g = z^3 + z - 1、g(0) = -1、g'(0) = 1
    z2 = z1 - (z1 ** 3 + z1 - 1) / (3 * z1 ** 2 + 1)
    z3 = z2 - (z2 ** 3 + z2 - 1) / (3 * z2 ** 2 + 1)
    return [z2, z3, z, count]


@check('L1-2-2')
def _():
    dv = 12 / (2 + 3)
    return [dv, 2 * dv, 3 * dv]


@check('L1-3-1')
def _():
    z, dt = -5 * 0.5, 0.5
    return [z, 1 + z, 1 / (1 - z), math.exp(z), (1 + z) ** 3, (1 / (1 - z)) ** 3, math.exp(-5 * 3 * dt)]


@check('L1-3-2')
def _():
    imp = ex.newton_implicit_euler(0.25, 20)
    exp_, exact = ex.explicit_euler_cubic(0.25, 20), ex.cubic_exact(5.0)
    imp5 = ex.newton_implicit_euler(0.5, 10)[-1][1] - ex.cubic_exact(5.0)
    exp5 = ex.explicit_euler_cubic(0.5, 10) - ex.cubic_exact(5.0)
    return [imp[-1][1], exp_, exact, imp[-1][1] - exact, exp_ - exact, imp5, exp5, imp5 / (imp[-1][1] - exact), exp5 / (exp_ - exact), imp[0][2], imp[-1][2]]


@check('L1-3-3')
def _():
    r = lambda t, z: st.amplification(t, z)
    return [r(rk.BACKWARD_EULER, -10), r(rk.TRAPEZOID, -10), math.exp(-10), r(rk.BACKWARD_EULER, -100), r(rk.TRAPEZOID, -100), math.exp(-100)]


@check('L1-4-1')
def _():
    e1, e2 = 0.0192, 0.00939                                # 問題に書いた値（3 桁）
    return [log2(e1, e2), e2 / 2, ex.max_error(rk.EULER, 0.025)]


@check('L1-4-2')
def _():
    out = []
    for t in (rk.HEUN, rk.RK4):
        e1, e2 = ex.max_error(t, 0.1), ex.max_error(t, 0.05)
        out += [e1, e2, log2(e1, e2)]
    return out


@check('L1-4-3')
def _():
    e = 2.91e-4                                             # 問題に書いた RK4 の dt = 0.5 s の最大誤差（3 桁）
    factor = (e / 1e-6) ** 0.25
    dt = 0.5 / factor
    dt_list, evals = ex.evaluations_for(rk.RK4, 1e-6)
    return [factor, dt, 4 * 5 / dt, evals, 40 * 1000 ** 0.25, e / 1e-6, dt_list]


@check('L1-5-1')
def _():
    r = ex.scan_limit([0.019, 0.02, 0.021], 100.0)
    return [r[0][2], r[2][2]]


@check('L1-5-2')
def _():
    lim = st.real_limit(rk.DOPRI5)
    dt = lim / 1000
    return [lim, dt, 5 / dt, 6 * (5 / dt), lim / 2, 6 * (5 / dt) / 2500]


@check('L1-5-3')
def _():
    return [1 - 1000 * 0.0019, 0.9 ** 100, math.log(1e-10) / math.log(0.9), 0.9 ** 219]


@check('L1-6-1')
def _():
    out = []
    for rtol, run in ((1e-4, 20.0), (1e-4, 80.0)):
        n, rel, ratio = ct.growth(rtol, run)
        out += [n, rel, ratio]
    out.append(out[5] / out[2])
    n, rel, ratio = ct.growth(1e-8, 20.0)
    return out + [n, ratio]


@check('L1-6-2')
def _():
    n, y, exact, rel = ct.decay(1e-6)
    n2, y2, exact2, rel2 = ct.decay(1e-8)
    return [rel, y - exact, n, n2, rel2, y2 - exact2]


@check('L1-6-3')
def _():
    om = [0.02466, 0.0122, 0.0007213, 5.205e-06]            # 問題に書いた OpenModelica の最大誤差
    return [om[0] / om[1], om[1] / om[2], om[2] / om[3]]


@check('L1-7-1')
def _():
    z0, c0 = ev.algebraic_z(0.5)
    z1 = 0.0 + 0.5
    z2 = z1 - (z1 ** 3 + z1 - 0.5) / (3 * z1 ** 2 + 1)
    return [z2, z0, c0]


@check('L1-7-2')
def _():
    out = []
    for steps in (36, 72, 144):
        out += [ev.heater_fixed(steps, False), ev.heater_fixed(steps, True)]
    out += [out[0] / out[2], out[2] / out[4], out[1] / out[3], out[3] / out[5]]
    for dt in (0.07, 0.035):
        for located in (False, True):
            err, count = ev.ball_fixed(dt, located)
            out += [err, count]
    return out


@check('L1-7-3')
def _():
    return [1.12 - 1.03, 0.07]                               # 0.07: 格子点が零点 1.03 に載る刻み（FACT で 1 個しか数えないことを確かめる）


@check('L1-8-2')
def _():
    return [5107 / 2329, 198 / 90, 414 / 202, 2.719e-6 / 2.074e-7, 0.0122 / 1.555e-5]


@fact('L1-7-3')
def _():
    seen = {h: ev.crossings_seen(h) for h in (0.1, 0.125, 0.15, 0.2, 0.25, 0.3)}
    on_zero = abs(0.75 + 4 * 0.07 - 1.03) < 1e-12 and ev.crossings_seen(0.07) == 1       # S175: 0.09 より小さくても、格子点が零点に載ると 1 個
    return seen == {0.1: 2, 0.125: 0, 0.15: 2, 0.2: 0, 0.25: 0, 0.3: 2} and ev.crossings_seen(0.0625) == 2 and on_zero


@check('L1-9-1')
def _():
    return [*ic.counts(4, 3)[:2], *ic.counts(5, 2)]


@check('L1-9-2')
def _():
    exp0, imp = ic.first_step(0.05, 0.0)
    exp3, _ = ic.first_step(0.05, 0.3)
    ex_ = ic.exact_x(0.05)
    return [exp0, exp3, imp, ex_, 0.05 * 0.3, abs(exp0 - ex_), abs(exp3 - ex_), abs(imp - ex_)]


@fact('L1-9-3')
def _():
    plain = {s: ic.newton(s)[0] for s in (4.0, 4.95, 4.99, 5.0, 5.01, 5.05, 6.0)}
    d = ic.newton(100.0, damped=True)
    return plain == {4.0: False, 4.95: False, 4.99: True, 5.0: True, 5.01: True, 5.05: False, 6.0: False} and d[0] and d[1] <= 15


@check('L1-9-3')
def _():
    d = ic.newton(100.0, damped=True)
    return [d[1], d[2], ic.newton(4.99)[1], ic.newton(5.0)[1], ic.newton(5.01)[1]]


@check('L1-10-1')
def _():
    return [ck.critical_ts(kp=2.0), ck.radius(1.0, kp=2.0), ck.radius(1.0), ck.continuous_overshoot(kp=2.0), ck.continuous_overshoot()]


@check('L1-10-2')
def _():
    # S207: 答に、20 s・rtol 1e-6 の条件と、40 s で逆転する数（連続 232、Ts = 1 s は 284）を足した
    return [ck.adaptive_run(None, kp=1.0)['steps'], ck.adaptive_run(1.0, kp=1.0)['steps'], ck.radius(1.0, kp=1.0),
            ck.E3_END, ck.E3_RTOL, 40.0, ck.adaptive_run(None, t_end=40.0)['steps'], ck.adaptive_run(1.0, t_end=40.0)['steps']]


_REF = []


def _align(h):
    if not _REF:
        _REF.append(ck.hybrid_run(ck.REF_STEP, ck.ALIGN_TS, 10.0))
    ref = _REF[0]
    run = ck.hybrid_run(h, ck.ALIGN_TS, 10.0)
    scale = round(h / ck.REF_STEP)
    return max(abs(v - ref[j * scale]) for j, v in run.items())


@check('L1-10-3')
def _():
    a, b = _align(0.025), _align(0.03)
    return [a, b, b / a]


@check('L1-11-1')
def _():
    lam = {m: abs(bd.heat_lambda_max(m)) for m in (80, 160)}
    limit = 2 / lam[160]
    err, steps = bd.explicit_euler_heat(160, 0.9 * limit, 0.1)
    return [lam[160], lam[80], lam[160] / lam[80], limit, steps, err]


@check('L1-11-2')
def _():
    e320, e160 = bd.dde_euler(320)[0], bd.dde_euler(160)[0]
    ig, exact = bd.dde_ignored(1, 6)
    return [e320, e160, e160 / e320, ig, exact]


@check('L1-11-3')
def _():
    out = []
    for seed in (1, 2):
        e = bd.strong_errors(paths=500, seed=seed)
        out += [e[16], e[256], bd.slope(e[16], e[256]) / 4]
    return out


# --- L2 --------------------------------------------------------------------------------------------------------------

def _two_stage(alpha):
    a = F(alpha)
    return rk.Table('two', [F(0), a], [[F(0), F(0)], [a, F(0)]], [1 - 1 / (2 * a), 1 / (2 * a)])


@check('L2-1-1')
def _():
    t = _two_stage(F(3, 4))
    u = _two_stage(F(1, 4))
    bumped = rk.Table('b', t.c, t.a, [t.b[0] + F(1, 1000), t.b[1] - F(1, 1000)])
    return [float(t.b[0]), float(t.b[1]), float(u.b[0]), float(u.b[1]), rk.order_of(t), rk.order_of(u), rk.order_of(bumped)]


@check('L2-1-2')
def _():
    trees = [len(list(rk.trees(n))) for n in range(1, 7)]
    bump = rk.Table('r', rk.RK4.c, rk.RK4.a, [rk.RK4.b[0], rk.RK4.b[1] + F(1, 1000), rk.RK4.b[2] - F(1, 1000), rk.RK4.b[3]])
    return [rk.order_of(rk.RK4), rk.order_of(rk.DOPRI5), trees[4], sum(trees[:5]), sum(trees), rk.order_of(bump)]


@check('L2-1-3')
def _():
    f = lambda t, x: -x ** 3
    out = []
    for tb in (rk.MIDPOINT, rk.HEUN, rk.RALSTON):
        out.append(max(abs(y - ex.cubic_exact(t)) for t, y in rk.integrate(tb, f, 1.0, 5.0, 0.25)))
    rc = [max(abs(y - ex.RC_EXACT(t)) for t, y in rk.integrate(tb, ex.RC, 0.0, 5.0, 0.25)) for tb in (rk.MIDPOINT, rk.HEUN, rk.RALSTON)]
    z = -0.25
    return out + [rc[0], max(rc) - min(rc), 1 + z + z * z / 2, out[0] / out[1]]


@check('L2-2-1')
def _():
    norm = 2e-4 / (1e-6 + 1.0 * 1e-3)
    f1 = min(10, 0.9 * norm ** -0.2)
    norm2 = 3e-3 / (1e-6 + 1.0 * 1e-3)
    f2 = max(0.2, 0.9 * norm2 ** -0.2)
    return [norm, f1, 0.1 * f1, norm2, f2, 0.1 * f2]


@check('L2-2-2')
def _():
    out = []
    for rtol, atol in ((1e-4, 1e-7), (1e-5, 1e-8)):
        s = ad.summary(rtol, atol)
        out += [s['accepted'], s['rejected'], s['evaluations'], s['max_error']]
    return out + [(out[4] + out[5]) / (out[0] + out[1]), 10 ** 0.2]


@check('L2-2-3')
def _():
    loc = ad.local_errors()
    ratios = [e5 / est for a, est, e4, e5 in loc if a['accepted']]
    h, n = ad.late_step(200.0)
    r4 = [e4 / est for a, est, e4, e5 in loc if a['accepted']]
    tight = [(e4 / est, e5 / est) for a, est, e4, e5 in ad.local_errors(rtol=1e-9, atol=1e-12) if a['accepted']]
    return [max(ratios), 200 * h, h, min(r4), max(r4), min(t[0] for t in tight), max(t[0] for t in tight), max(t[1] for t in tight)]


@check('L2-3-1')
def _():
    r = lambda t, z: st.amplification(t, z)
    return [r(rk.HEUN, -1.5), r(rk.HEUN, -2.5), r(rk.EULER, -1.5), st.real_limit(rk.HEUN) / 1000, st.real_limit(rk.RK4) / 1000, st.real_limit(rk.DOPRI5) / 1000]


@check('L2-3-2')
def _():
    g1, g2 = st.fixed_step_growth(rk.DOPRI5, -1000.0, 0.0033, 100), st.fixed_step_growth(rk.DOPRI5, -1000.0, 0.0034, 100)
    return [g1, g2, -1000 * 0.0033, -1000 * 0.0034, st.real_limit(rk.RK4), st.imaginary_limit(rk.RK4), st.imaginary_limit(rk.DOPRI5), st.imaginary_limit(rk.RK4) / 2, st.imaginary_limit(rk.DOPRI5) / 2, st.imaginary_limit(rk.RK4) / st.imaginary_limit(rk.DOPRI5)]


@check('L2-3-3')
def _():
    t, b = st.amplification(rk.TRAPEZOID, -1000), st.amplification(rk.BACKWARD_EULER, -1000)
    return [t, b, abs(t), math.log(1e-6) / math.log(abs(t)), math.log(1e-6) / math.log(abs(b)), st.amplification(rk.TRAPEZOID, -1e6)]


@check('L2-4-1')
def _():
    h, yn1, yn = 0.1, 1.0, math.exp(-0.5)
    bdf2 = (4 / 3 * yn - 1 / 3 * yn1) / (1 + 2 / 3 * 5 * h)
    be = yn / (1 + 5 * h)
    exact = math.exp(-1.0)
    return [yn, bdf2, be, exact, abs(bdf2 - exact), abs(be - exact)]


@check('L2-4-2')
def _():
    out = []
    for k in (4, 5):
        a, b = ms.bdf_run(k, 1 / 16), ms.bdf_run(k, 1 / 32)
        out += [a, b, log2(a, b)]
    out += [ms.bdf_run(k, 1 / 32, ramp=True) for k in (3, 6)]
    return out


@check('L2-4-3')
def _():
    zs = lambda deg: complex(-2 * math.cos(math.radians(deg)), 2 * math.sin(math.radians(deg)))
    lim = abs(float(ms.adams_real_limit('AB', 4)))
    return [ms.wedge_angle(4), ms.max_root_modulus(4, zs(60)), ms.max_root_modulus(4, zs(75)), lim, lim / 1000, 5 / (lim / 1000)]


@check('L2-5-1')
def _():
    h, x = 0.5, 1.0
    w = x
    out, gs = [], []
    for _ in range(2):
        g = w + h * w ** 3 - x
        gs.append(g)
        w = w - g / (1 + 3 * h * w * w)
        out += [g, w]
    g3 = w + h * w ** 3 - x                                  # S175: 次の 1 歩の残差と、残差 / 前の残差の 2 乗（2 次収束なら一定に近い）
    out += [1 + 3 * h, 0.8 ** 3, 1 + 3 * h * 0.8 ** 2, g3, gs[1] / gs[0] ** 2, g3 / gs[1] ** 2]
    root = w
    for _ in range(30):
        root -= (root + h * root ** 3 - x) / (1 + 3 * h * root * root)
    return out + [root]


@check('L2-5-2')
def _():
    hist = ip.newton_step_histories(n=20, h=0.05, kappa=500.0)
    nit, sit = hist['newton']['iterations'], hist['simplified']['iterations']
    dense = lambda lu, solves: lu * ip.dense_factor_ops(20) + solves * ip.dense_solve_ops(20)
    tri = lambda lu, solves: lu * ip.tri_factor_ops(20) + solves * ip.tri_solve_ops(20)
    return [nit, sit, hist['newton']['factorizations'], hist['simplified']['factorizations'], ip.dense_factor_ops(500), ip.tri_factor_ops(500),
            ip.dense_factor_ops(500) / ip.tri_factor_ops(500), dense(nit, nit), dense(1, sit), tri(nit, nit), tri(1, sit)]


@check('L2-6-1')
def _():
    out = []
    for h in (0.075, 0.0375):
        plain, _ = dae.drift_run(h)
        stab, _ = dae.drift_run(h, 5.0, 5.0)
        out += plain + stab[:1]
    return out + [out[0] / out[4], out[2] / out[6], out[2] / out[0]]


@check('L2-6-2')
def _():
    out = []
    for h in (0.01, 0.005):
        s = dae.inconsistent_starts()
        out += [dae.first_step(h, s['consistent']), dae.first_step(h, s['velocity']), dae.first_step(h, s['position'])]
    return out + [out[4] / out[1], out[5] / out[2]]


@check('L2-7-2')
def _():
    c = [6.46e3, 2.47e4, 9.68e4, 3.83e5, 1.52e6]            # 問題に書いた条件数
    r = [c[i + 1] / c[i] for i in range(4)]
    return r + [c[4] * 4]


@check('L2-8-1')
def _():
    lims = [(st.real_limit(t), st.imaginary_limit(t)) for t in (rk.MIDPOINT, rk.HEUN, rk.RALSTON)]
    return [lims[0][0], lims[0][1]]


@fact('L2-8-1')
def _():
    polys = [st.polynomial(t) for t in (rk.MIDPOINT, rk.HEUN, rk.RALSTON)]
    return polys[0] == polys[1] == polys[2] and [float(c) for c in polys[0]] == [1.0, 1.0, 0.5]


@check('L2-8-2')
def _():
    dense = [1040400, 1880900, 793800]                      # 問題に書いた演算（密）
    tri = [1040400, 131306, 11172]
    return [dense[0] / dense[1], tri[0] / tri[1], tri[0] / tri[2], dense[0] / tri[0]]


@check('L2-9-1')
def _():
    mid = lambda h: abs(math.cos(h / 2) - (1 + math.cos(h)) / 2)
    return [mid(0.2), 0.2 ** 2 / 8, mid(0.1), mid(0.2) / mid(0.1)]


@check('L2-9-2')
def _():
    a, b = do.fixed_errors(0.04), do.fixed_errors(0.02)
    out = []
    for key in ('linear', 'hermite', 'dense'):
        out += [a[key], b[key], log2(a[key], b[key])]
    return out


@check('L2-9-3')
def _():
    outs = [20.0 * i / 400 for i in range(1, 401)]
    s, d = do.integrate_outputs(outs, 'stop'), do.integrate_outputs(outs, 'dense')
    return [s['attempts'], s['evaluations'], s['max_error'], d['attempts'], d['evaluations'], d['max_error'], s['evaluations'] / d['evaluations']]


@check('L2-10-1')
def _():
    n = 6
    arrow = [{i: 1.0, **({0: -1.0} if i else {j: -1.0 for j in range(1, n)})} for i in range(n)]
    nat, rev = sk.fill(arrow, list(range(n))), sk.fill(arrow, list(range(n - 1, -1, -1)))
    return [sum(len(r) for r in arrow), *nat, *rev]


@check('L2-10-2')
def _():
    rows = sk.grid(15, 1.0)
    f = [sk.fill(rows, o(rows)) for o in (sk.natural, sk.rcm, sk.min_degree)]
    sc = sk.scale_table(m=15, scales=(1.0, 30.0))
    sz = sk.size_table(sizes=(10, 20, 40), s=1.0)
    return [f[0][0], f[2][0], f[0][0] / f[2][0], f[0][1], f[2][1], f[0][1] / f[2][1], sc[0][1], sc[0][3], sc[1][1], sc[1][3], sz[0][2], sz[0][3], sz[2][2], sz[2][3],
            sc[0][1] / sc[0][3], sc[1][1] / sc[1][3]]


@check('L2-11-1')
def _():
    out = []
    for lam in (-1e4, -1e6):
        for m in (sr.METHODS[0], sr.METHODS[2], sr.METHODS[3]):
            a, b = sr.pr_error(m, lam, 10), sr.pr_error(m, lam, 20)
            out += [a, log2(a, b)]
    return out


_COARSE = []


def coarse_cheapest():
    """粗い候補（2 倍ずつ）の最安。遅いので 1 回だけ回す。"""
    if not _COARSE:
        _COARSE.append(sr.cheapest(search=[3, 5, 10, 20, 40, 80, 160, 320, 640, 1280, 2560]))
    return _COARSE[0]


@check('L2-11-2')
def _():
    refined = {m: csv_value('solver-extra-b/rri_cheapest.csv', {'target': '1e-8', 'method': m}, 'ops') for m in ('Radau IIA 2 段', 'Radau IIA 3 段')}
    coarse = coarse_cheapest()
    return [refined['Radau IIA 2 段'], refined['Radau IIA 3 段'], coarse[('Radau IIA 2', 1e-8)][1], coarse[('Radau IIA 3', 1e-8)][1],
            *(csv_value('solver-extra-b/rri_cheapest.csv', {'target': '1e-10', 'method': m}, 'ops') for m in ('Radau IIA 2 段', 'Radau IIA 3 段')),
            coarse[('Radau IIA 2', 1e-10)][1], coarse[('Radau IIA 3', 1e-10)][1]]


@fact('L2-11-2')
def _():
    """S175: 3 段が安いかは、目標と候補の両方で決まる。1e-8 は候補しだいで入れ替わり、1e-10 は両方の候補で 3 段が安い。"""
    coarse = coarse_cheapest()
    ops = lambda target, m: csv_value('solver-extra-b/rri_cheapest.csv', {'target': target, 'method': m}, 'ops')       # 7 % ずつの候補（本文の表）
    flips = ops('1e-8', 'Radau IIA 2 段') < ops('1e-8', 'Radau IIA 3 段') and coarse[('Radau IIA 2', 1e-8)][1] > coarse[('Radau IIA 3', 1e-8)][1]
    return flips and ops('1e-10', 'Radau IIA 3 段') < ops('1e-10', 'Radau IIA 2 段') and coarse[('Radau IIA 3', 1e-10)][1] < coarse[('Radau IIA 2', 1e-10)][1]


@fact('L2-2-3')
def _():
    """S175: 見積もりが y4 の真の誤差に近いのは許容誤差が厳しいときだけ。rtol = 1e-3 では y4 の誤差も見積もりの 0.8 倍以下。"""
    def ratios(rtol, atol):
        loc = [x for x in ad.local_errors(rtol=rtol, atol=atol) if x[0]['accepted']]
        return [e4 / est for _, est, e4, _ in loc], [e5 / est for _, est, _, e5 in loc], [e4 / est + e5 / est for _, est, e4, e5 in loc]
    r4, r5, total = ratios(1e-3, 1e-6)
    t4, t5, _ = ratios(1e-9, 1e-12)
    return max(r4) < 0.8 and max(r5) > 0.6 and all(abs(s - 1) < 1e-6 for s in total) and min(t4) > 0.93 and max(t5) < 0.07


@fact('L1-2-2')
def _():
    """S175: 並列コンデンサの index。拘束を 1 回微分した 4 本の式は、i1・i2 を代数的に決めるだけで、i1'・i2' を含まない（もう 1 回微分が要る）。"""
    c1, c2 = F(2), F(3)
    # 未知数 (v1', v2', i1, i2)。式: c1 v1' - i1 = 0、c2 v2' - i2 = 0、v1' - v2' = 0、i1 + i2 = 12
    m = [[c1, F(0), F(-1), F(0), F(0)], [F(0), c2, F(0), F(-1), F(0)], [F(1), F(-1), F(0), F(0), F(0)], [F(0), F(0), F(1), F(1), F(12)]]
    for k in range(4):                                       # 掃き出し（ピボットは非零）
        p = next(r for r in range(k, 4) if m[r][k] != 0)
        m[k], m[p] = m[p], m[k]
        m[k] = [v / m[k][k] for v in m[k]]
        for r in range(4):
            if r != k:
                m[r] = [a - m[r][k] * b for a, b in zip(m[r], m[k])]
    sol = [row[4] for row in m]
    return sol == [F(12, 5), F(12, 5), F(24, 5), F(36, 5)]


@check('L2-12-1')
def _():
    y_only, both = ss.adaptive([0], 1e-4, 1e-7), ss.adaptive([0, 1], 1e-4, 1e-7)
    return [y_only['steps'], y_only['rejected'], y_only['evaluations'], y_only['max_y'], y_only['max_s'], y_only['max_s'] / y_only['max_y'],
            both['steps'], both['rejected'], both['evaluations'], both['max_y'], both['max_s'], both['evaluations'] / y_only['evaluations'], y_only['max_s'] / both['max_s']]


@check('L2-12-2')
def _():
    _, base, extra = ss.sensitivities(8)
    central = ss.fd_sensitivities(8)[1]
    return [base, extra, base + extra, base * 9, central, (base + extra) / base, central / (base + extra)]


# --- 検査 ------------------------------------------------------------------------------------------------------------

NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')


def tokens(text):
    """数字のトークン（文字列）。ID（L1-3-1）・リンクの行き先・コードブロック・ファイル名の中の数字は除く。"""
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'`[^`]*\.(?:py|md|csv)`', '', text)
    text = re.sub(r'\bL[123]-\d+(?:-\d+)?', '', text)
    return [t.replace('−', '-') for t in NUM.findall(text)]


def significant(token):
    body = token.lstrip('-')
    return '.' in body or 'e' in body or int(body) >= 10


def matches(token, value):
    body = token.lstrip('-')
    mantissa = re.split('e', body)[0]
    digits = mantissa.replace('.', '').lstrip('0')
    want = float(token)
    if value is None or not math.isfinite(value):
        return False
    if not token.startswith('-'):
        value = abs(value)
    low = len(digits.rstrip('0')) or 1
    for sig in range(low, max(low, len(digits)) + 1):
        if float(f'{value:.{sig}g}') == want:
            return True
    return float(f'{value:.1g}') == want and len(digits) <= 1


def parse(path):
    text = path.read_text(encoding='utf-8')
    body, _, answers = text.partition('\n## 解答\n')
    problems = {}
    for m in re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S):
        problems[m.group(1)] = (m.group(2), m.group(3))
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S)}
    return text, problems, ans


def load():
    return {name: parse(EXDIR / f'{name}.md') for name in ('l1', 'l2')}


class SolverExercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()

    def test_shape_and_counts(self):
        total, per_kind = 0, {k: 0 for k in KINDS}
        for name, (text, problems, ans) in self.data.items():
            self.assertTrue(text.startswith(f'# 確かめる問い {name.upper()}'), name)
            self.assertEqual(set(problems), set(ans), f'{name}: 問いと答えの ID が合わない')
            for pid, (kinds, body) in problems.items():
                ks = set(kinds.split('・'))
                self.assertTrue(ks <= KINDS and ks, f'{pid}: 種類 {kinds}')
                per_kind.update({k: per_kind[k] + 1 for k in ks})
                self.assertGreater(len(body.strip()), 40, pid)
                total += 1
            for page in PAGES[name]:
                n = sum(1 for p in problems if p.startswith(page + '-'))
                self.assertTrue(2 <= n <= 3, f'{page}: 問いが {n} 個')
            self.assertEqual(list(problems), sorted(problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]), '問いが ID の順でない')
        self.assertTrue(50 <= total <= 65, total)
        self.assertTrue(all(per_kind[k] >= 8 for k in KINDS), per_kind)

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for name, (text, problems, ans) in self.data.items():
            for pid, (kinds, body) in problems.items():
                given = {t.lstrip('-') for t in tokens(body)}
                got = [t for t in tokens(ans[pid]) if significant(t) and t.lstrip('-') not in given]
                values = CHECKS[pid]() if pid in CHECKS else []
                for t in got:
                    self.assertTrue(any(matches(t, v) for v in values), f'{pid}: 解答の数字 {t} に対応する計算が無い（CHECKS に足すか、問題文に書いて与える）')
                for v in values:
                    self.assertTrue(any(matches(t, v) for t in tokens(ans[pid])), f'{pid}: 計算した値 {v!r} が解答に書かれていない')
                verified += len(set(got))
                if pid in FACTS:
                    self.assertTrue(FACTS[pid](), pid)
        self.assertGreater(verified, 150)

    def test_every_check_has_a_problem(self):
        ids = {p for _, (_, problems, _) in self.data.items() for p in problems}
        self.assertTrue(set(CHECKS) <= ids and set(FACTS) <= ids, sorted((set(CHECKS) | set(FACTS)) - ids))

    def test_answers_name_where_the_numbers_come_from(self):
        for _, (text, problems, ans) in self.data.items():
            self.assertIn('数値の出どころ', text)
            for pid, (kinds, body) in problems.items():
                if '実行' in kinds.split('・'):
                    self.assertRegex(body, r'[a-z_]+\.[a-z_]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')

    def test_listed_page_links_exist(self):
        for _, (text, _, _) in self.data.items():
            for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', text):
                self.assertTrue((EXDIR / target).resolve().is_file(), target)

    def test_entry_lists_both_files_with_counts(self):
        index = (ROOT / 'book/deep-dive/solvers/index.md').read_text(encoding='utf-8')
        self.assertIn('確かめる問い', index)
        for name, (text, problems, ans) in self.data.items():
            row = re.search(rf'\[(?:[^\]]*)\]\(exercises/{name}\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
            self.assertTrue(row, f'入口に {name}.md の行が無い')
            self.assertEqual(int(row.group(1)), len(problems), name)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid in sorted(CHECKS, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]):
            try:
                print(pid, [float(f'{v:.5g}') for v in CHECKS[pid]()])
            except Exception as e:  # noqa: BLE001
                print(pid, 'ERROR', repr(e))
    else:
        unittest.main()
