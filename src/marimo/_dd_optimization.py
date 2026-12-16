"""最適化の掘り下げ資料のノートブック（dd_optimization_*.py）が共有する部品（S151）。marimo を import しない。

- 計算は src/Python/optimization/ の関数を呼ぶだけ。ここにあるのは、呼び出しの束ね・表の行・SVG の組み立て・CSV の読み出し。算法は書き写さない。
- 既定の値で計算した結果が data/optimization*/ の CSV と一致することは、core の tests/test_marimo_dd_optimization.py が確かめる。
- 乱数: random() だけを使う計算（無作為・差分進化以外の多スタート）は CSV と一致を試験で見る。shuffle・choice・sample・randrange を使う計算
  （ラテン超方格・Morris・差分進化）は Python の版で列が変わりうる（data/optimization-l2b/README.md、l2c/README.md）ので、
  `csv_match` で「CSV と一致した行数」を数えて表示するだけにして、試験は性質（各軸の区間に 1 点ずつ、など）だけを見る。
"""
import csv
import functools
import math
import random
import sys
import tempfile
from pathlib import Path

import _common as common  # src/Python/figures を sys.path に入れる

ROOT = common.ROOT
if str(ROOT / 'src/Python/optimization') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src/Python/optimization'))

import adjoint  # noqa: E402
import bayes  # noqa: E402
import doe  # noqa: E402
import fig_optimization as fo  # noqa: E402  (ページの CSV を作るモジュール。刻みの一覧と定数)
import fig_optimization_l2 as fo2  # noqa: E402
import globalopt as go  # noqa: E402
import gradient as gd  # noqa: E402
import horizon as hz  # noqa: E402
import identify as idf  # noqa: E402
import kkt  # noqa: E402
import lsq  # noqa: E402
import pareto as pa  # noqa: E402
import search as sr  # noqa: E402
import sensitivity as sens  # noqa: E402
import shooting  # noqa: E402
import svgplot  # noqa: E402

ident = idf.ident
GREEN, RED, BLUE, AMBER, GREY = '#2a9d8f', '#c1121f', '#1f6fb2', '#e9a100', '#8a8a8a'
COLORS = (RED, AMBER, GREEN, BLUE, '#6a4c93')
DASHES = ('', '7 4', '2 3', '9 3 2 3', '4 2')


def sci(x, digits=2):
    """1.72e-05 を 1.7e-5 の書き方で（地の文の書き方）。digits は有効数字。"""
    m, e = f'{float(x):.{digits - 1}e}'.split('e')
    return f'{m}e{int(e)}'


def csv_rows(rel):
    """data/ の下の CSV を {列名: 文字列} の並びで読む（rel は data/ からの相対パス）。"""
    with (ROOT / 'data' / rel).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def pick(rows, **want):
    """列の値が文字列で一致する最初の行（無ければ None）。"""
    return next((r for r in rows if all(r[k] == str(v) for k, v in want.items())), None)


def csv_match(pairs):
    """(計算の文字列, CSV の文字列) の並びの、一致した数と全体の数。版に依存する計算は、試験が assert にせず、ノートがこの数を表示する。"""
    pairs = list(pairs)
    return sum(a == b for a, b in pairs), len(pairs)


def chart(series, kind='line', **kw):
    """svgplot の SVG を文字列で返す（ファイルは一時フォルダに作って消す）。文字は ASCII だけなので、日本語は図のまわりに書く。"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'c.svg'
        (svgplot.scatter_chart if kind == 'scatter' else svgplot.line_chart)(path, series, **kw)
        return path.read_text(encoding='utf-8')


def bars(labels, values, **kw):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'c.svg'
        svgplot.bar_chart(path, labels, values, **kw)
        return path.read_text(encoding='utf-8')


# --- 1. 掃引と実験計画（L1-1） ---------------------------------------------------------------------------------------

DESIGN_KINDS = {'格子（中点）': 'grid', '無作為': 'random', 'ラテン超方格': 'lhs'}
DEFAULT_SEED = doe.SEED          # 127。ページの種


def sweep_rows(rs=doe.GRID_R, caps=doe.GRID_CAP):
    """R と暖房の上限の格子。失敗した点（R = 0）も status = 'error' の行に残る。"""
    return doe.grid_sweep(rs, caps)


def sweep_chart(rows):
    """上限ごとの、R と 24 時間の電力量（成功した行だけ）。"""
    caps = sorted({r['cap'] for r in rows})
    series = [{'name': f'cap {c:g} kW', 'x': [r['r'] for r in rows if r['cap'] == c and r['status'] == 'ok'],
               'y': [r['energy'] for r in rows if r['cap'] == c and r['status'] == 'ok'], 'color': COLORS[i % 5], 'dash': DASHES[i % 5]}
              for i, c in enumerate(caps)]
    return chart(series, title='24 h electricity of the MPC room against R', desc='Electricity in kWh for 24 hours of the chapter 36 MPC room against the thermal resistance R, one line per heater limit. Failed runs (R = 0) are not drawn.',
                 x_label='thermal resistance R (K/kW)', y_label='electricity (kWh)', y_min=0.0)


def energy_column(rows):
    """電力量の列を、失敗した行は nan にして並べた表（R = 0 の行が先頭に来る）。"""
    return [math.nan if r['energy'] is None else r['energy'] for r in rows]


def design_points(kind, n, seed):
    """配置の点（単位正方形）。格子は n の整数の平方根を 1 辺にする。"""
    if kind == 'grid':
        return doe.midpoint_grid(math.isqrt(n))
    rng = random.Random(seed)
    return doe.random_design(n, 2, rng) if kind == 'random' else doe.latin_hypercube(n, 2, rng)


@functools.lru_cache(maxsize=None)
def reference_mean(m=30):
    """基準の平均: m × m の中点の格子（900 回）での電力量の平均。0.2 秒ほどで、1 度だけ計算する。"""
    return sum(doe.energy_at(u) for u in doe.midpoint_grid(m)) / m ** 2


def design_row(kind, n, seed):
    """点の数・各軸の区間のうち点がある区間の数（2 軸の平均）・平均の誤差・座標のハッシュ。"""
    pts = design_points(kind, n, seed)
    k = len(pts)
    return {'points': pts, 'n': k, 'hit': (doe.strata_hit(pts, 0, k) + doe.strata_hit(pts, 1, k)) / 2,
            'error': sum(doe.energy_at(u) for u in pts) / k - reference_mean(), 'hash': doe.design_hash(pts)}


def design_chart(pts, n):
    return chart([{'name': 'points', 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': BLUE}], kind='scatter',
                 title=f'{n} points in the unit square', desc='Design points: thermal resistance (x) and heater limit (y), both scaled to 0-1.',
                 x_label='resistance (0-1)', y_label='heater limit (0-1)', x_min=0.0, x_max=1.0, y_min=0.0, y_max=1.0, width=480, height=420)


def error_study(n=16, reps=200, seed=DEFAULT_SEED):
    """格子 1 つ・無作為・ラテン超方格の、n 点の平均の誤差（reps 個の種の二乗平均平方根）。1.4 秒ほど（ボタンの後ろ）。"""
    return doe.mean_estimates(n, reps, seed=seed)


def csv_design_points(kind):
    """data/optimization/designs.csv の点（method = random か lhs）。"""
    return [[float(r['u_resistance']), float(r['u_heater_limit'])] for r in csv_rows('optimization/designs.csv') if r['method'] == kind]


# --- 2. 感度（L1-2、L2-3） -------------------------------------------------------------------------------------------

EXPONENTS = [k / 2 for k in range(2, 29)]       # 1 ... 14（半桁刻み）


@functools.lru_cache(maxsize=None)
def fd_scan():
    return tuple(sens.fd_errors())


def fd_chart(e):
    rows = fd_scan()
    pick_row = sens.fd_errors([e])[0]
    series = [{'name': 'forward', 'x': [-r[0] for r in rows], 'y': [math.log10(r[2]) for r in rows], 'color': RED, 'dash': '7 4'},
              {'name': 'central', 'x': [-r[0] for r in rows], 'y': [math.log10(r[3]) for r in rows], 'color': BLUE},
              {'name': 'chosen h (central)', 'x': [-e], 'y': [math.log10(pick_row[3])], 'kind': 'scatter', 'color': '#000000'}]
    return chart(series, title='Finite difference error of S_G against the relative step', desc='log10 of the relative error of the forward and central difference against log10 of the relative step h; the chosen step is marked.',
                 x_label='log10 of relative step h (-)', y_label='log10 of relative error (-)')


def morris_rows(r, seed):
    """Morris の r 本の軌跡。[{名, 単位, 範囲, mu*（電力量）, sigma（電力量）, mu*（逸脱）, sigma（逸脱）}] と実行回数。"""
    summary, runs = sens.room_morris(r, seed)
    return [{'name': n, 'unit': u, 'range': rg, 'mu_e': s[0][0], 'sd_e': s[0][1], 'mu_d': s[1][0], 'sd_d': s[1][1]} for (n, u, rg), s in zip(sens.PARAMS, summary)], runs


def morris_rank(r, seed):
    """mu*（電力量）が大きい順の名前。種を変えると順位が入れ替わるかを見る。"""
    rows, _ = morris_rows(r, seed)
    return [x['name'] for x in sorted(rows, key=lambda x: -x['mu_e'])]


ADJOINT_GROUPS = (1, 2, 4, 8, 16, 32, 96)


def count_row(n):
    return adjoint.count_study((n,))[0]


def count_chart(rows, n=None):
    series = [{'name': name, 'x': [math.log10(r['n']) for r in rows], 'y': [math.log10(r[key]) for r in rows], 'color': c, 'dash': d}
              for name, key, c, d in (('central difference', 'fd_central', RED, '7 4'), ('forward sensitivity', 'forward', AMBER, '2 3'), ('adjoint', 'adjoint', BLUE, ''))]
    if n is not None:
        row = next(r for r in rows if r['n'] == n)
        series.append({'name': 'chosen N (adjoint)', 'x': [math.log10(n)], 'y': [math.log10(row['adjoint'])], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title='Passes through the model equations against the number of parameters', desc='log10 of the passes through the model equations needed for one gradient, against log10 of the number of parameters N, for the central difference, the forward sensitivity and the adjoint.',
                 x_label='log10 of the number of parameters N (-)', y_label='log10 of passes (-)')


def rk4_row(steps):
    """前進感度（RK4）の S_G・S_C と閉形式との相対誤差（t = tau）。"""
    return adjoint.step_study(steps=(steps,))[0]


# --- 3. 同定（L1-3、L2-1、L2-5） -------------------------------------------------------------------------------------

WINDOWS = fo.WINDOWS                    # (1800, 3600, 7200, 14400, 21600)
SEED33 = ident.SEED                     # 33。ページのデータの種
Z95 = 1.959964                          # 正規分布の両側 95 %


def noisy_window(window, scale, seed=SEED33):
    """窓の長さ window s までのデータ。雑音は 33 章の ±0.2 K の一様雑音を scale 倍する（scale = 1 はページと同じデータ）。"""
    ts, y = bayes.subset(window, seed)
    if scale != 1.0:
        y = [ident.response(t) + scale * (v - ident.response(t)) for t, v in zip(ts, y)]
    return ts, y


def window_fit(window, scale=1.0, seed=SEED33):
    """窓の長さ・雑音の倍率・種のときの、減衰つきガウス・ニュートン法の推定値と、予測した相対標準偏差・条件数・95 % 区間（真の値の周りの線形近似）。"""
    ts, y = noisy_window(window, scale, seed)
    try:
        fit = idf.gauss_newton(ts, y, damped=True)
    except (ZeroDivisionError, OverflowError):       # 4 点の窓では、G が 0 に落ちて目的関数を計算できない種がある（S153 の確認で見つけた）
        fit = {'g': math.nan, 'c': math.nan, 'sse': math.nan, 'iterations': None, 'failed': True}
    j = idf.jacobian(ts, ident.G, ident.C)
    sg, sc, rho = idf.predicted_spread(j, sigma=idf.SIGMA * scale)
    return {'n': len(ts), 'failed': fit.get('failed', False), 'g': fit['g'], 'c': fit['c'], 'sse': fit['sse'], 'iterations': fit['iterations'], 'cond': idf.condition_number(j),
            'sd_g': sg, 'sd_c': sc, 'rho': rho,
            'g_lo': fit['g'] * (1 - Z95 * sg), 'g_hi': fit['g'] * (1 + Z95 * sg), 'c_lo': fit['c'] * (1 - Z95 * sc), 'c_hi': fit['c'] * (1 + Z95 * sc)}


def seed_fits(window, scale, seeds):
    """種を変えた推定値。1 回の結果がどれだけ動くかを見る。"""
    return [(s, *(lambda f: (f['g'], f['c']))(window_fit(window, scale, s))) for s in seeds]


def window_table():
    """L1-3 の表（5 つの窓。条件数・予測した相対標準偏差 %・相関）。"""
    return idf.window_table(ident.sample_times(), WINDOWS)


def lsq_window_rows():
    """L2-1: 窓ごとの特異値・条件数・弱い向き・正規方程式と QR の解の差。"""
    return lsq.window_study()


@functools.lru_cache(maxsize=None)
def lsq_poly_live():
    """L2-1: 多項式の次数と、正規方程式・QR・SVD の誤差（90 桁の基準との比）。3.8 秒ほど（ボタンの後ろ）。"""
    return tuple(lsq.polynomial_study())


def posterior_row(window, tau=bayes.PRIOR_SD):
    """L2-5: 窓の長さでの、平坦な事前分布と、広いガウス事前分布の相対標準偏差、最尤と MAP の推定（種 33）。"""
    return bayes.linear_study((window,), tau)[0]


def window_chart(rows, window):
    series = [{'name': 'sd of G (percent)', 'x': [r['window'] for r in rows], 'y': [math.log10(r['sd_g'] * 100) for r in rows], 'color': RED, 'dash': '7 4'},
              {'name': 'sd of C (percent)', 'x': [r['window'] for r in rows], 'y': [math.log10(r['sd_c'] * 100) for r in rows], 'color': BLUE},
              {'name': 'chosen window', 'x': [window], 'y': [math.log10(next(r for r in rows if r['window'] == window)['sd_g'] * 100)], 'kind': 'scatter', 'color': '#000000'}]
    return chart(series, title='Predicted relative standard deviation of G and C against the data window', desc='log10 of the predicted standard deviation in percent for G and C, against the length of the data window in seconds.',
                 x_label='window (s)', y_label='log10 of sd (percent)')


# --- 4. 探索法（L1-4、L1-5、L1-6） -----------------------------------------------------------------------------------

STARTS = {'近い（G = 60, C = 1.6e6）': idf.START, '遠い（G = 50, C = 2e6）': idf.FAR_START}


@functools.lru_cache(maxsize=None)
def room_data():
    return sr.data()


def fit_methods(start):
    """33 章の一室の (G, C) の当てはめを、ページの方法で。start は (G, C)。評価回数の数え方は方法ごとに違う（表の注）。
    返り値: [{'key'（ASCII の短い名前）, 'name', 'count'（ページの棒グラフの値）, 'f_evals', 'g_evals', 'g', 'c', 'sse', 'status', 'trace'}]"""
    ts, y = room_data()
    sse = lambda g, c: idf.sse_gc(ts, y, g, c)
    scaled = lambda u, v: idf.sse_gc(ts, y, 100.0 * u, 1e6 * v)
    logged = lambda a, b: idf.sse_gc(ts, y, math.exp(a), math.exp(b))
    sl = (math.log(start[0]), math.log(start[1]))
    rows = []
    gx, gf, gn = sr.golden_section(sr.sse_of_c(ts, y), 2e5, 5e6, 1.0)
    rows.append({'key': 'golden', 'name': '黄金分割（C だけ、G = 100 で固定）', 'count': gn, 'f_evals': gn, 'g_evals': 0, 'g': 100.0, 'c': gx, 'sse': gf, 'status': 'converged', 'trace': None})
    for key, name, f, x0, step, back in (
            ('NM raw 1', 'Nelder–Mead（G と C のまま、辺 1）', sse, list(start), [1.0, 1.0], lambda x: (x[0], x[1])),
            ('NM raw 10pct', 'Nelder–Mead（辺は始点の 10 %）', sse, list(start), [0.1 * start[0], 0.1 * start[1]], lambda x: (x[0], x[1])),
            ('NM scaled', 'Nelder–Mead（尺度をそろえる）', scaled, [start[0] / 100.0, start[1] / 1e6], [0.1, 0.1], lambda x: (100 * x[0], 1e6 * x[1])),
            ('NM log', 'Nelder–Mead（対数）', logged, list(sl), [0.1, 0.1], lambda x: (math.exp(x[0]), math.exp(x[1])))):
        x, fx, n, why = sr.nelder_mead(f, x0, step)
        g, c = back(x)
        rows.append({'key': key, 'name': name, 'count': n, 'f_evals': n, 'g_evals': 0, 'g': g, 'c': c, 'sse': fx, 'status': why, 'trace': None})
    f, grad = gd.sse_log(ts, y), gd.grad_exact(ts, y)
    for key, name in (('steepest', '最急降下（対数、閉形式の勾配）'), ('Newton', 'ニュートン法（対数）'), ('BFGS', 'BFGS（対数）')):
        r = gd.minimize(f, grad, sl, key.lower())
        rows.append({'key': key, 'name': name, 'count': r['iterations'], 'f_evals': r['f_evals'], 'g_evals': r['g_evals'], 'g': math.exp(r['x'][0]), 'c': math.exp(r['x'][1]),
                     'sse': r['f'], 'status': r['stopped'], 'trace': r['trace']})
    r = gd.levenberg_marquardt(ts, y, sl)
    rows.append({'key': 'LM', 'name': 'Levenberg–Marquardt 法（対数）', 'count': r['iterations'], 'f_evals': r['f_evals'], 'g_evals': r['g_evals'], 'g': math.exp(r['x'][0]), 'c': math.exp(r['x'][1]),
                 'sse': r['f'], 'status': r['stopped'], 'trace': None})
    r = idf.gauss_newton(ts, y, start=start)
    rows.append({'key': 'GN', 'name': 'ガウス・ニュートン法（減衰なし）', 'count': r['iterations'], 'f_evals': r['iterations'] + 1, 'g_evals': r['iterations'], 'g': r['g'], 'c': r['c'], 'sse': r['sse'],
                 'status': 'diverged' if r['diverged'] or not math.isfinite(r['sse']) or r['sse'] > 1.0 else 'converged', 'trace': [t[3] for t in r['trace']]})
    return rows


def count_bar(rows):
    return bars([r['key'] for r in rows], [r['count'] for r in rows], title='Evaluations or iterations to fit G and C',
                desc='Evaluations of the sum of squares (golden section, Nelder-Mead), iterations (gradient methods, Levenberg-Marquardt, Gauss-Newton) for the chosen start.',
                y_label='count (-)', width=900, height=420)


def trace_chart(rows):
    series = [{'name': r['key'], 'x': list(range(len(r['trace']))), 'y': [math.log10(max(v, 1e-12)) for v in r['trace']], 'color': COLORS[i % 5], 'dash': DASHES[i % 5]}
              for i, r in enumerate(x for x in rows if x['trace'] is not None)]
    return chart(series, title='Largest gradient component (steepest, Newton, BFGS) or SSE (Gauss-Newton) against the iteration', desc='log10 of the largest absolute gradient component, or of the sum of squares for plain Gauss-Newton, against the iteration.',
                 x_label='iteration (-)', y_label='log10 (-)')


def recorded(f):
    """f を包んで、評価ごとの「ここまでの最良値」を残す。返り値は (包んだ関数, 履歴のリスト)。"""
    best = [math.inf]
    hist = []

    def wrapper(*x):
        v = f(*x)
        best[0] = min(best[0], v)
        hist.append(best[0])
        return v
    return wrapper, hist


GLOBAL_METHODS = ('NM 1 start', 'multistart', 'DE pop 20')


def rastrigin_trial(method, seed, budget=1000):
    """Rastrigin（2 変数）で 1 回の探索。method は 'NM 1 start'（1 回の局所探索）、'multistart'、'DE pop 20'。種 seed で、同じ種は同じ試行になる。
    返り値: {'best', 'evals', 'history'（評価ごとのここまでの最良値）, 'ok'（大域解に着いたか）}"""
    f, hist = recorded(go.rastrigin)
    rng = random.Random(seed)
    if method == 'NM 1 start':
        _, fx, ev = go.local_search(f, go.random_point(rng, 2))
    elif method == 'multistart':
        (_, fx), ev, _ = go.multistart(f, 2, budget, rng)
    else:
        (_, fx), ev, _ = go.differential_evolution(f, 2, 20, budget, rng)
    return {'best': fx, 'evals': ev, 'history': hist, 'ok': fx < go.SUCCESS}


def success_rate(method, budget, reps, seed0=go.SEED):
    """reps 個の種（seed0 + k）の成功率（%）と評価回数の中央値。ページ（200 個）の再計算は reps = 200。"""
    make = {'NM 1 start': lambda: go._one_start(2), 'multistart': lambda: go._multistart(2, budget), 'DE pop 20': lambda: go._de(2, 20, budget)}[method]
    r = go.trials(make(), reps, seed0)
    return 100.0 * r['success'], go._median(r['evals_all'])


def history_chart(runs):
    """runs: [(名前, 履歴)]。評価回数ごとの、ここまでの最良値（log10。0 に近いほど良い）。"""
    series = [{'name': name, 'x': list(range(1, len(h) + 1)), 'y': [math.log10(max(v, 1e-9)) for v in h], 'color': COLORS[i % 5], 'dash': DASHES[i % 5]} for i, (name, h) in enumerate(runs)]
    return chart(series, title='Best value so far against the evaluations (2 variable Rastrigin)', desc='log10 of the best value found so far against the number of evaluations. A line that stops above 0 is a run caught in a local minimum.',
                 x_label='evaluations (-)', y_label='log10 of best value (-)')


def bimodal_run(a, b):
    """x^4 - 3x^2 + x を区間 [a, b] で黄金分割する。2 つの谷のどちらに着くかは区間で決まる。"""
    return sr.golden_section(sr.bimodal, a, b, 1e-8)


# --- 5. パレート前線（L1-7、L2-8） -----------------------------------------------------------------------------------

PENALTY_KINDS = {'二乗逸脱 S2（K²h）': 'sq', '逸脱 |e|（K h）': 'dev'}
LAMBDAS = (0.0, 1.0, 3.0, 10.0, 100.0, 1000.0)       # ページの表の λ（二乗逸脱）


@functools.lru_cache(maxsize=None)
def designs():
    return tuple(pa.designs())


def points(kind):
    return [(d['cost'], d[kind]) for d in designs()]


def pareto_sets(kind):
    """(前線の添字, 重み付き和が選ぶ頂点の添字)。"""
    pts = points(kind)
    return pa.pareto_front(pts), pa.supported(pts)


def pareto_chart(kind, marks=(), nsga=None):
    """17 設計の図。marks は [(添字, 名前)]、nsga は [(費用, 逸脱)]（CSV から読んだ NSGA-II の前線）。"""
    pts = points(kind)
    front, hull = pareto_sets(kind)
    groups = (('dominated', [i for i in range(len(pts)) if i not in front], GREY), ('front, no weight selects it', [i for i in front if i not in hull], RED), ('selected by some weight', hull, BLUE))
    series = [{'name': name, 'x': [pts[i][0] for i in idx], 'y': [pts[i][1] for i in idx], 'color': c} for name, idx, c in groups if idx]
    if nsga:
        series.append({'name': 'NSGA-II front (CSV)', 'x': [p[0] for p in nsga], 'y': [p[1] for p in nsga], 'color': GREEN})
    for k, (i, name) in enumerate(marks):
        series.append({'name': name, 'x': [pts[i][0]], 'y': [pts[i][1]], 'color': ('#000000', AMBER, '#6a4c93')[k % 3]})
    return chart(series, kind='scatter', title='Cost and penalty of 17 designs of the room at R = 3 K/kW', desc='Electricity cost in yen against the deviation penalty for 17 designs; grey are dominated, red are on the front but no weight selects them, blue are selected by some weight.',
                 x_label='cost for 24 h (yen)', y_label='penalty (K^2 h or K h)')


def nsga_front():
    """data/optimization-l2c/nsga_front_seed0.csv の (費用, 逸脱)。NSGA-II は動かさず、読むだけ。"""
    return [(float(r['cost_yen']), float(r['deviation_kh'])) for r in csv_rows('optimization-l2c/nsga_front_seed0.csv')]


def toy_choices(lams):
    """玩具の 3 点 A・B・C（B は A と C を結ぶ線の上）から、λ ごとに重み付き和が選ぶ点。"""
    pts = [(x, y) for _, x, y in pa.TOY]
    return [pa.TOY[pa.weighted_choice(pts, lam)][0] for lam in lams]


def failure_rows():
    return {s: pa.search_with_failures(s) for s in pa.STRATEGIES}


# --- 6. MPC と射撃法（L1-9、L2-7） -----------------------------------------------------------------------------------

HORIZONS = fo.HORIZONS             # (1, 2, 4, 8, 16)
RESISTANCES = (3.0, 2.0)


@functools.lru_cache(maxsize=None)
def gradient_run(n, resistance):
    return hz.run_gradient(n, resistance)


@functools.lru_cache(maxsize=None)
def binary_run(n, resistance):
    return hz.run_binary(n, resistance)


def evals_chart(n, resistance=3.0):
    per = [gradient_run(m, resistance)['per_solve'] for m in HORIZONS]
    series = [{'name': 'projected gradient (evaluations per solve)', 'x': list(HORIZONS), 'y': [math.log10(p) for p in per], 'color': BLUE},
              {'name': 'all on/off sequences (2^N)', 'x': list(HORIZONS), 'y': [math.log10(2 ** m) for m in HORIZONS], 'color': RED, 'dash': '7 4'}]
    if n in HORIZONS:
        series.append({'name': 'chosen N', 'x': [n], 'y': [math.log10(per[HORIZONS.index(n)])], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title='Evaluations per solve against the prediction horizon N', desc='log10 of the evaluations of one solve against the number of steps N; the enumeration of all on/off sequences needs 2^N.',
                 x_label='prediction horizon N (steps of 0.25 h)', y_label='log10 of evaluations per solve (-)')


def unstable_row(steps, lam=1.0, h=0.5):
    """x' = λx + u（λ > 0 で不安定）を、単一射撃・多重射撃（8 区間）・直接選点法で解いたときの差。λT = λ·steps·h。"""
    return shooting.unstable_study((steps,), lam, h)[0]


def unstable_chart(lam, h=0.5, step_counts=(10, 20, 40)):
    rows = [unstable_row(n, lam, h) for n in step_counts]
    floor = lambda v: math.log10(max(v, 1e-16))
    return chart([{'name': 'single shooting', 'x': [r['lam_t'] for r in rows], 'y': [floor(r['err_single']) for r in rows], 'color': RED, 'dash': '7 4'},
                  {'name': 'multiple shooting (8 segments)', 'x': [r['lam_t'] for r in rows], 'y': [floor(r['err_multiple']) for r in rows], 'color': BLUE}],
                 title='Error of shooting solutions of an unstable system against lambda T', desc='log10 of the relative difference from the direct collocation solution against lambda T (floored at 1e-16).',
                 x_label='lambda T (growth exponent over the horizon)', y_label='log10 of relative error (floored)')


@functools.lru_cache(maxsize=None)
def room_shooting():
    """L3-4 の部屋を 3 つの方法で解いた表（0.1 秒ほど）。"""
    return shooting.room_study()


# --- 7. 制約つき最適化（L2-2） ---------------------------------------------------------------------------------------

MUS_PENALTY = fo2.MUS_PENALTY            # 1, 10, ..., 1e4
MUS_BARRIER = fo2.MUS_BARRIER            # 1, 0.1, ..., 1e-6
EPS_SENS = fo2.EPS_SENS


def penalty_rows(top):
    """罰則法。μ = 1, 10, ... の top 桁まで（前の μ の解から始める）。"""
    return kkt.penalty_path([10.0 ** k for k in range(top + 1)])


def barrier_rows(bottom):
    """対数障壁法。μ = 1, 0.1, ... の bottom 桁まで。"""
    return kkt.barrier_path([10.0 ** -k for k in range(bottom + 1)])


def constrained_reference():
    return kkt.reference()


def path_chart(pen, bar):
    """(x, y) 平面で、制約の円・無制約の最小点 (2, 1)・罰則法の経路（外から）・障壁法の経路（内から）・解。"""
    angles = [math.pi / 2 * i / 60 for i in range(61)]
    x, lam, fv = kkt.reference()
    series = [{'name': 'constraint g = 0', 'x': [math.cos(a) for a in angles], 'y': [math.sin(a) for a in angles], 'color': GREY},
              {'name': 'penalty path (from outside)', 'x': [r['x'][0] for r in pen], 'y': [r['x'][1] for r in pen], 'color': RED, 'dash': '7 4'},
              {'name': 'barrier path (from inside)', 'x': [r['x'][0] for r in bar], 'y': [r['x'][1] for r in bar], 'color': BLUE},
              {'name': 'solution', 'x': [x[0]], 'y': [x[1]], 'kind': 'scatter', 'color': '#000000'},
              {'name': 'unconstrained minimum', 'x': [2.0], 'y': [1.0], 'kind': 'scatter', 'color': GREEN}]
    return chart(series, title='Paths of the penalty and the barrier method to the constrained solution', desc='Quadratic penalty path (outside the disc), log barrier path (inside), the unit circle, the solution and the unconstrained minimum (2, 1).',
                 x_label='x (-)', y_label='y (-)', x_min=0.0, x_max=2.2, y_min=0.0, y_max=1.2, width=640, height=480)


def multiplier_chart(pen, bar):
    """罰則法の μ·g と障壁法の μ/(-g) が、乗数 λ = 1.4533 へ寄る様子。横軸は締める強さ（log10 μ または log10 1/μ）。"""
    _, lam, _ = kkt.reference()
    series = [{'name': 'penalty: mu * g', 'x': [math.log10(r['mu']) for r in pen], 'y': [r['lam_est'] for r in pen], 'color': RED, 'dash': '7 4'},
              {'name': 'barrier: mu / (-g)', 'x': [-math.log10(r['mu']) for r in bar], 'y': [r['lam_est'] for r in bar], 'color': BLUE}]
    return chart(series, title='Multiplier estimates against the tightening', desc='Multiplier estimates of the quadratic penalty and the log barrier method against log10 of mu (penalty) or log10 of 1/mu (barrier); both approach the multiplier of the KKT conditions.',
                 x_label='tightening: log10 of mu (penalty) or of 1/mu (barrier)', y_label='multiplier estimate (-)', hlines=((lam, 'lambda of KKT', '4 3', 0),))


def sensitivity_rows():
    """乗数と感度: eps だけ制約をゆるめたときの最適値の変化 df*/d eps（差分）と、-λ。"""
    _, lam, _ = kkt.reference()
    return [(e, kkt.sensitivity(e), -lam) for e in EPS_SENS]


@functools.lru_cache(maxsize=None)
def room_barrier_live():
    """L3-4 の部屋（96 区間）の対数障壁法。2 秒ほど（ボタンの後ろ）。"""
    return kkt.room_barrier(kkt.Room(), fo2.CAP, fo2.MUS_ROOM)[1]


def room_multiplier_check(delta, cap=fo2.CAP):
    """L3-4 の部屋で、上限 6 kW に張り付く区間（data/optimization-l2 の乗数が正の区間）を固定した KKT の 1 回の解。
    乗数の和 と、上限を ±delta kW 動かしたときの費用の変化 -dJ/dcap（中心差分）。返り値は (乗数の和, -dJ/dcap, 乗数の最小, 区間の数)。"""
    room, up = kkt.Room(), shooting.active_set()
    _, nu, _, _ = kkt.room_kkt(room, cap, up)
    up_cost = kkt.room_kkt(room, cap + delta, up)[3]
    down_cost = kkt.room_kkt(room, cap - delta, up)[3]
    return sum(nu.values()), -(up_cost - down_cost) / (2.0 * delta), min(nu.values()), len(up)
