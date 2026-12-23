"""最適化 L1 の確かめる問い（book/deep-dive/optimization/exercises/l1.md）の、解答の数字の計算（S174）。

解答の数字は、(a) data/optimization*/ の CSV の値、(b) src/Python/optimization/ の関数を既定以外の引数で呼んだ結果、(c) 手計算の式の値。
問題文に書いて与えた数字（本文の値）は、解答で繰り返してよいので、ここには足さない。
"""
import math
import random
import statistics

import cost as cs
import doe
import eventnoise as ev
import gradient as gr
import globalopt as go
import horizon as hz
import identify as idf
import montecarlo as mc
import multifid as mf
import open_causes_opt as oc
import pareto as pa
import search as sr
import sensitivity as se
import startstop as ss
import surrogate as su
import validate as va
from opt_ex_common import ROOT, csv_value, log2, registry  # noqa: F401

CHECKS, FACTS, check, fact = registry()
EPS = 2.22e-16                                    # 問題に書いた機械イプシロン（倍精度）
_DATA = []


def data():
    if not _DATA:
        _DATA.append(sr.data())
    return _DATA[0]


# --- L1-1 -------------------------------------------------------------------------------------------------------------

@check('L1-1-1')
def _():
    n, t = 8 ** 5, 12.0
    return [n, n * t, n * t / 86400, math.ceil(n / 4), cs.wall_time(n, t, 4), cs.wall_time(n, t, 4) / 86400, cs.cpu_time(n, t), 4 ** 5, 4 ** 5 * t, 4 ** 5 * t / 3600, n / 4 ** 5]


@check('L1-1-2')
def _():
    r = doe.random_design(16, 2, random.Random(127))
    q = doe.latin_hypercube(16, 2, random.Random(127))
    hits = []
    for k in range(200):
        p = doe.random_design(16, 2, random.Random(127 + k))
        hits.append((doe.strata_hit(p, 0, 16) + doe.strata_hit(p, 1, 16)) / 2)
    ra, rb = doe.strata_hit(r, 0, 16), doe.strata_hit(r, 1, 16)
    return [ra, rb, (ra + rb) / 2, doe.strata_hit(q, 0, 16), doe.strata_hit(q, 1, 16), (1 - 1 / 16) ** 16, 16 * (1 - (1 - 1 / 16) ** 16), statistics.fmean(hits)]


@check('L1-1-3')
def _():
    rows = {(r['r'], r['cap']): r['energy'] for r in doe.grid_sweep(rs=(1.0, 3.0, 5.0), caps=(2.0, 3.0))}
    return [rows[(1.0, 2.0)], rows[(3.0, 2.0)], rows[(5.0, 2.0)], rows[(1.0, 3.0)], rows[(3.0, 3.0)], rows[(5.0, 3.0)], 2 * 24 / 3, 3 * 24 / 3]


# --- L1-2 -------------------------------------------------------------------------------------------------------------

@check('L1-2-1')
def _():
    rows = {int(e): (fwd, cen) for e, h, fwd, cen in se.fd_errors([3, 5, 8, 11])}
    best_f, best_c = se.best_step(se.fd_errors(), 2), se.best_step(se.fd_errors(), 3)
    return [rows[3][0], rows[3][1], rows[5][0], rows[5][1], rows[8][0], rows[8][1], rows[11][0], rows[11][1], rows[3][1] * 1e-4,
            rows[5][1] / (rows[3][1] * 1e-4), math.sqrt(EPS), EPS ** (1 / 3), best_f[0], best_c[0]]


@check('L1-2-2')
def _():
    names = ('R', 'cap', 'setpoint', 'cop', 'capacity')
    mu = {n: csv_value('optimization/morris.csv', {'parameter': n}, 'mu_star_energy_kwh') for n in names}
    sg = {n: csv_value('optimization/morris.csv', {'parameter': n}, 'sigma_energy_kwh') for n in names}
    return [csv_value('optimization/morris.csv', {'parameter': 'cop'}, 'mu_star_deviation_kh'), mu['cop'], 12 * 6, 4 ** 5, 4 ** 5 / 72, 12 * 11, 4 ** 10,
            sg['cap'] / mu['cap'], sg['R'] / mu['R'], sg['cop'] / mu['cop'], 11, sg['capacity'] / mu['capacity'], sg['setpoint'] / mu['setpoint'], mu['capacity']]


@fact('L1-2-2')
def _():
    """問いが言う 5 つの変数のうち、電力量の σ/μ* が最大なのは上限（容量は 1.00 で次点、設定温度・R・COP の順）。"""
    names = ('R', 'cap', 'setpoint', 'cop', 'capacity')
    ratio = {n: csv_value('optimization/morris.csv', {'parameter': n}, 'sigma_energy_kwh') / csv_value('optimization/morris.csv', {'parameter': n}, 'mu_star_energy_kwh')
             for n in names}
    return sorted(ratio, key=ratio.get, reverse=True) == ['cap', 'capacity', 'setpoint', 'R', 'cop']


# --- L1-3 -------------------------------------------------------------------------------------------------------------

@check('L1-3-1')
def _():
    k = 47.3                                             # 問題に書いた窓 1800 s の条件数
    return [k * k, EPS * k * k, EPS * k, 3.6 ** 2, EPS * k * k / 2e-15, 1e8, 1e8 ** 2]


@check('L1-3-2')
def _():
    ts, y = data()
    a = idf.gauss_newton(ts, y, start=idf.FAR_START, max_iter=5)
    b = idf.gauss_newton(ts, y, start=idf.FAR_START, damped=True)
    return [a['trace'][0][3], a['trace'][1][3], a['trace'][2][3], b['trace'][1][3], b['iterations'], b['g'], b['c'], b['sse']]


@fact('L1-3-2')
def _():
    ts, y = data()
    a = idf.gauss_newton(ts, y, start=idf.FAR_START, max_iter=5)
    return a['diverged'] and a['iterations'] == 2


@check('L1-3-3')
def _():
    rows = {r['model']: r for r in idf.split_experiment()['rows']}
    return [rows['poly8']['train'], rows['1R1C']['train'], rows['poly8']['valid'], rows['1R1C']['valid'], rows['poly8']['valid'] / rows['1R1C']['valid'],
            rows['poly3']['valid']]


# --- L1-4 -------------------------------------------------------------------------------------------------------------

@check('L1-4-1')
def _():
    f = lambda x: (x - 3.0) ** 2
    phi = 0.618
    count = lambda width, tol: math.ceil(math.log(width / tol) / math.log(1 / phi)) + 2
    x, fx, n = sr.golden_section(f, 0.0, 100.0, 0.01)
    x2, fx2, n2 = sr.golden_section(f, 0.0, 1000.0, 0.01)
    return [math.log(100 / 0.01) / math.log(1 / phi), count(100, 0.01), n, x, count(1000, 0.01), n2, math.log(10) / math.log(1 / phi)]


@check('L1-4-2')
def _():
    out = []
    for a, b in ((-2.0, 0.0), (0.0, 2.0), (-1.0, 1.0)):
        x, fx, n = sr.golden_section(sr.bimodal, a, b, 1e-4)
        out += [x, fx]
    return out + [4 * (-1) ** 3 - 6 * (-1) + 1, 4 - 6 + 1, sr.bimodal(-1.0), sr.bimodal(1.0)]


@fact('L1-4-2')
def _():
    """[-1, 1] の結果は区間の中では最小（端の x = -1）だが、f'(-1) = 3 ≠ 0 で、関数の谷の底ではない（区間の外 -1.30 の方が低い）。"""
    x, fx, _ = sr.golden_section(sr.bimodal, -1.0, 1.0, 1e-4)
    grid = [-1.0 + 2.0 * i / 2000 for i in range(2001)]
    return fx <= min(sr.bimodal(g) for g in grid) + 1e-3 and abs(x + 1.0) < 1e-3 and 4 * x ** 3 - 6 * x + 1 > 2.9 and sr.bimodal(-1.30) < fx - 0.5


# --- L1-5 -------------------------------------------------------------------------------------------------------------

@check('L1-5-1')
def _():
    k = 12.6                                             # 問題に書いた、解でのヘッセ行列の固有値の比
    rho = (k - 1) / (k + 1)
    big = 1e8
    return [3.6 ** 2, rho, math.log(1e-6) / math.log(rho), (big - 1) / (big + 1), math.log(0.1) / math.log((big - 1) / (big + 1))]


@check('L1-5-2')
def _():
    ts, y = gr.data()
    f, g = gr.sse_log(ts, y), gr.grad_exact(ts, y)
    out = []
    for m in ('newton', 'bfgs'):
        r = gr.minimize(f, g, gr.START_LOG, m)
        out += [r['iterations'], r['f_evals'], r['g_evals'], r['f_evals'] + r['g_evals']]
    return out + [1 + 6 * 5]


@check('L1-5-3')
def _():
    ts, y = gr.data()
    out = []
    for h in (1e-8, 1e-10):
        r = gr.fd_bfgs(ts, y, None, h)
        out += [r['iterations'], r['evals'], r['trace'][-1]]
    r = gr.fd_bfgs(ts, y, None, 1e-10)
    return out + [math.exp(r['x'][0]), math.exp(r['x'][1]), r['trace'][-1] / 1e-6, 1e-4]


@fact('L1-5-3')
def _():
    ts, y = gr.data()
    base = gr.fd_bfgs(ts, y, None, 1e-10)['stopped'] == 'max_iter' and gr.fd_bfgs(ts, y, None, 1e-8)['stopped'] == 'converged'
    same = all(gr.fd_bfgs(ts, y, None, h)['iterations'] == 12 for h in (1e-4, 1e-6, 1e-8))   # 刻みを 1e-4 から 1e-8 に小さくしても反復は同じ
    return base and same


# --- L1-6 -------------------------------------------------------------------------------------------------------------

@check('L1-6-1')
def _():
    return [1000 // 20, 1000 / 115, 10000 // 20, 10000 // 50, 10000 // 20 - 1, 10000 // 50 - 1, 1000 // 20 - 1, (10000 // 20) / (10000 // 50)]


@fact('L1-6-1')
def _():
    (_, fx), used, gen = go.differential_evolution(go.rastrigin, 5, 50, 10000, random.Random(129))
    return used == 10000 and gen == 199 and fx >= go.SUCCESS


@check('L1-6-2')
def _():
    de = ms = 0
    for k in range(20):
        de += go.differential_evolution(go.rastrigin, 2, 20, 1000, random.Random(129 + k))[0][1] < go.SUCCESS
        ms += go.multistart(go.rastrigin, 2, 1000, random.Random(129 + k))[0][1] < go.SUCCESS
    seed = go.failing_seed()
    se_ = math.sqrt(0.075 * 0.925 / 20)
    return [de, ms, se_, (0.25 - 0.075) * 100, (0.25 - 0.075) / se_, 100 * se_, seed['seed'], seed['f'], seed['again'], seed['next_seed_f']]


@check('L1-6-3')
def _():
    out = [1 ** 2, 2 ** 2 + 1 ** 2, 3 ** 2 + (-2) ** 2]
    for x0 in ([1.2, 0.1], [2.1, 0.1]):
        out.append(go.local_search(go.rastrigin, x0)[1])
    return out


@fact('L1-6-3')
def _():
    """局所探索の行き先は、答が比べる整数点 (1, 0) と (2, 0)（f = 1 と 4）。"""
    return ([round(v) for v in go.local_search(go.rastrigin, [1.2, 0.1])[0]] == [1, 0]
            and [round(v) for v in go.local_search(go.rastrigin, [2.1, 0.1])[0]] == [2, 0] and abs(go.rastrigin(2, 0) - 4) < 1e-9)


# --- L1-7 -------------------------------------------------------------------------------------------------------------

@check('L1-7-1')
def _():
    toy = [(a, b) for _, a, b in pa.TOY]
    j = lambda lam: [x + lam * y for x, y in toy]
    return j(1.2) + j(1.5) + [4 / 3, 0.8, 1 + (9 - 6.5) ** 2, 5.0]


@check('L1-7-2')
def _():
    d = pa.designs()
    p = [(x['cost'], x['dev']) for x in d]
    out = [len(pa.pareto_front(p)), len(pa.supported(p))]
    for lim in (60.0, 30.0):
        i = pa.epsilon_choice(p, lim)
        out += [p[i][0], p[i][1]]
    return out + [float(d[i]['name'][2:]) for i in pa.supported(p)] + [0.05]


@fact('L1-7-2')
def _():
    d = pa.designs()
    p = [(x['cost'], x['dev']) for x in d]
    names = [d[i]['name'] for i in pa.supported(p)]
    return names == ['w=5', 'w=0.02', 'w=0.01', 'w=0.0001'] and d[pa.epsilon_choice(p, 60.0)]['name'] == 'w=0.05' and d[pa.epsilon_choice(p, 30.0)]['name'] == 'w=0.02'


@check('L1-7-3')
def _():
    out = []
    for s in ('zero', 'nan', 'large'):
        r = pa.search_with_failures(s)
        out += [r['evals'], r['failed'], r['w'], r['j']]
    return out + [pa.min_with_nan([3.0, float('nan'), 2.0])]


@fact('L1-7-3')
def _():
    nan = float('nan')
    return pa.min_with_nan([nan, 3.0, 2.0]) is nan and pa.min_with_nan([3.0, nan, 2.0]) == 2.0


# --- L1-8 -------------------------------------------------------------------------------------------------------------

@check('L1-8-1')
def _():
    s = 0.0589                                           # 問題に書いた厳密な標準偏差
    n = math.ceil((s / 0.0005) ** 2)
    return [s / math.sqrt(10), s / math.sqrt(10000), s / 0.0005, n, n * 12, n * 12 / 86400]


@check('L1-8-2')
def _():
    out = []
    for seed in (129, 130, 131):
        g = mc.gain_samples(1000, random.Random(seed))
        out += [statistics.fmean(g), statistics.stdev(g), 100 * (statistics.stdev(g) / mc.exact_std() - 1), statistics.fmean(g) - mc.exact_mean_gain()]
    errs = [abs(out[3]), abs(out[7]), abs(out[11])]
    return out + [mc.exact_std()] + [e / 0.00186 for e in errs] + [out[2] / 1.5, out[6] / 1.5, out[10] / 1.5]


@check('L1-8-3')
def _():
    r = mc.linearisation_table(p_rels=(0.5,), n=20000)[0]
    return [r['linear'], r['mc'], r['exact'], r['shift'], 100 * (1 - r['linear'] / r['exact'])]


# --- L1-9 -------------------------------------------------------------------------------------------------------------

@check('L1-9-1')
def _():
    return [2 ** 8, 2 ** 8 * 96, 2 ** 16, 2 ** 16 * 96, 2 ** 24, 2 ** 24 * 96, 2 ** 24 * 96 * 2e-4, 2 ** 24 * 96 * 2e-4 / 86400, 3 ** 8, 3 ** 8 * 96]


@check('L1-9-2')
def _():
    a, b = hz.run_gradient(1, 3.0), hz.run_gradient(4, 3.0)
    c = hz.run_binary(2, 3.0)
    return [a['energy'], a['dev'], a['per_solve'], b['energy'], b['dev'], b['per_solve'], b['evals'], c['energy'], c['dev'], c['evals'],
            a['evals'], b['evals'] / a['evals'], 100 * (1 - b['dev'] / a['dev']), b['energy'] - a['energy'], hz.run_gradient(2, 3.0)['dev']]


@fact('L1-9-2')
def _():
    """同じ N = 2 で、連続（12.94）は 2 値の全探索（14.34）より逸脱が小さい。2 値の N = 2 は連続の N = 1（14.10）より悪い。"""
    c2, b2, c1 = hz.run_gradient(2, 3.0)['dev'], hz.run_binary(2, 3.0)['dev'], hz.run_gradient(1, 3.0)['dev']
    return c2 < c1 < b2 and abs(c2 - 12.94) < 5e-3 and abs(b2 - 14.34) < 5e-3


@check('L1-9-3')
def _():
    g = 246.3                                            # 問題に書いた、N = 16 の 1 回の解の勾配評価
    return [2 * g, 32 * g, 32 * g / (2 * g), 2 * 96 / 2, 2 * 16, 2 * 96]


# --- L1-10 ------------------------------------------------------------------------------------------------------------

@check('L1-10-1')
def _():
    return [(d + 1) * (d + 2) // 2 for d in (1, 2, 3, 4, 5)] + [900 / 16, 900 * 12, 16 * 12, 900 * 12 / 3600]


@check('L1-10-2')
def _():
    rows, _ = su.study(degrees=(1, 2, 3, 4), m=10)
    out = []
    for r in rows:
        out += [r['train'], r['valid'], r['valid'] / r['train'], r['loo']]
    return out + [len(su.samples(16)[0]) - 1, len(su.samples(16)[0])]


@check('L1-10-3')
def _():
    rows = {r['r']: r for r in su.extrapolation(resistances=(2.0, 6.0, 8.0))}
    return [rows[2.0]['true'], rows[2.0]['pred'] - rows[2.0]['true'], rows[6.0]['true'], rows[6.0]['pred'] - rows[6.0]['true'],
            rows[8.0]['true'], rows[8.0]['pred'], rows[8.0]['pred'] - rows[8.0]['true']]


# --- L1-11 ------------------------------------------------------------------------------------------------------------

@check('L1-11-1')
def _():
    w = lambda p: cs.wall_time(72, 12.0, p)
    return [w(8), w(10), w(16), 864 / w(8), 864 / w(10), 864 / w(16), cs.cpu_time(72, 12.0), 72 / 10, 72 / 16]


@check('L1-11-2')
def _():
    h = cs.results_hash
    rows = cs.sum_by_workers(workers=(1, 2, 4, 8), n=20000)[0]
    total = rows[0][1]
    return [rows[1][2], rows[2][2], rows[3][2], rows[1][2] / abs(float(total)), total]


@fact('L1-11-2')
def _():
    h = cs.results_hash
    text = (ROOT / 'book/deep-dive/optimization/exercises/l1.md').read_text(encoding='utf-8')
    answer = text.partition('### 答 L1-11-2')[2].partition('\n### ')[0]
    same = h(cs.run_records(16, 129)) == h(cs.run_records(16, 129))
    mine = [h(cs.run_records(16, 129)), h(cs.run_records(16, 130)), h(cs.run_records(16, 129, bad=3))]
    return same and len(set(mine)) == 3 and all(m in answer for m in mine)


# --- L1-12 ------------------------------------------------------------------------------------------------------------

@check('L1-12-1')
def _():
    e = [7.92e-3, 1.05e-3, 9.15e-5]                         # 問題に書いた、目的関数の変化の基準の誤差
    tol = [1e-2, 1e-4, 1e-6]
    return [e[0] / e[1], e[1] / e[2], math.log10(e[0] / e[2]) / 4, tol[0] / e[0] ** 2, tol[1] / e[1] ** 2, tol[2] / e[2] ** 2, 100 * (1e-6) ** 2, math.sqrt(1e-8 / 100)]


@check('L1-12-2')
def _():
    ts, y = data()
    out = []
    for r in ss.unit_study(ts, y, scales=(1e-4, 1.0)):
        out += [r['abs_iter'], r['abs_err'], r['rel_iter'], r['rel_err']]
    st = oc.stall_study()
    return out + [st['raw_gradient'], st['cutoff_scale']]


@fact('L1-12-2')
def _():
    r = oc.stall_study()
    runs = {x['scale']: x for x in r['runs']}
    return (runs[1e4]['stopped'] == 'max_iter' and runs[100.0]['stopped'] == 'converged' and 5e-9 < r['raw_gradient'] < 2e-8
            and r['armijo_x_unchanged'] and r['f_change_float'] > r['f_change_predicted'] and 50 < r['cutoff_scale'] < 200)


# --- L1-13 ------------------------------------------------------------------------------------------------------------

@check('L1-13-1')
def _():
    return [2 / math.sqrt(37), 2 / math.sqrt(100), 2 * (1 - 0.34), 2 * (1 - 0.63), 1 - 2.5 / 2]


@check('L1-13-2')
def _():
    out = []
    for lag in (0.0, 300.0):
        ts, y = va.measure(lag, 157000)
        g, c, sse = va.fit(ts, y)
        d = va.diagnostics(va.residuals(ts, y, g, c))
        s = va.study(lag, n=30)
        out += [d['rms'], d['r1'], d['dw'], g] + [100 * s[k] for k in ('flag_r1', 'flag_dw', 'cover_g', 'cover_c')]
    return out + [10.0, 15.0, 100 * math.sqrt(0.9 * 0.1 / 30)]


@check('L1-13-3')
def _():
    k = -1.2                                             # 問題に書いた、一様な雑音の超過尖度
    return [37 * k * k / 24, 100 * k * k / 24, 200 * k * k / 24, 0.154 / 0.115]


# --- L1-14 ------------------------------------------------------------------------------------------------------------

@check('L1-14-1')
def _():
    full = 200 * 96
    two = 150.5 * 48 + 128.5 * 96
    return [full, 200 * 48 + 10 * 96, 100 * (200 * 48 + 10 * 96) / full, 200 * 24 + 5 * 96, 150.5 * 48, 128.5 * 96, two, 136.5 * 96, two / (136.5 * 96), 150.5 / 8]


@check('L1-14-2')
def _():
    out = []
    for seed in (160000, 160001, 160002):
        p = mf.designs(50, seed)
        c = [mf.cost(a, b, 0.5) for a, b in p]
        f = [mf.cost(a, b, 0.25) for a, b in p]
        best = min(range(50), key=lambda i: f[i])
        out += [mf.spearman(c, f), sorted(range(50), key=lambda i: c[i]).index(best) + 1]
    return out


# --- L1-15 ------------------------------------------------------------------------------------------------------------

@check('L1-15-1')
def _():
    f = lambda p: ev.day(p)[0]
    g = lambda p: ev.day(p, 0.25, 'located')[0]
    out = []
    for h in (0.1, 0.01, 0.001):
        out += [ev.central_difference(f, 19.6, h), ev.central_difference(g, 19.6, h)]
    return out


@check('L1-15-2')
def _():
    out = []
    for dt, det in ((0.25, 'step end'), (0.05, 'step end'), (0.25, 'located')):
        ps, vals = ev.sweep(n=401, dt=dt, detect=det)
        s = ev.jump_stats(vals, tol=1.0)
        out += [s['changes'], s['largest_change']]
    ps, vals = ev.sweep(n=401, dt=0.25, detect='located')
    k = max(range(400), key=lambda i: abs(vals[i + 1] - vals[i]))
    return out + [ev.day(ps[k], 0.25, 'located')[1], ev.day(ps[k + 1], 0.25, 'located')[1]]
