"""ソルバーの掘り下げ資料の新しい 10 ページのうち、ノートにした 8 ページが共有する部品（S166）。marimo を import しない。

- 計算は src/Python/solvers/ の関数を呼ぶだけ（init_cons・clocked・beyond_ode・dense_out・stiff_rri・sparse_krylov・parallel_cost）。ここにあるのは、呼び出しの束ね・表の行・SVG の組み立て・CSV の読み出し。
- 既定の値で計算した結果が data/solver-extra-a/・data/solver-extra-b/ の CSV と一致することは、core の tests/test_marimo_dd_solver_extra.py が確かめる。
- 元の 6 本が使う部品は _dd_solver.py（S150）。ここはそれを import して、表示の道具（fmt・chart・色・CSV の読み出し）を共有する。
"""
import functools
import math
from fractions import Fraction

import _dd_solver as base  # src/Python/solvers を sys.path に入れる
from _dd_solver import BLUE, GREEN, AMBER, RED, chart, csv_rows, fmt, pick  # noqa: F401

import beyond_ode  # noqa: E402
import clocked  # noqa: E402
import dense_out  # noqa: E402
import init_cons  # noqa: E402
import parallel_cost  # noqa: E402
import sparse_krylov  # noqa: E402
import stiff_rri  # noqa: E402

DASHES = ('', '7 4', '2 3', '9 3 2 3')
COLORS = (RED, AMBER, GREEN, BLUE)


def log10(x):
    return math.log10(max(x, 1e-300))


def tbl(header, rows):
    """Markdown の表を字下げなしの文字列で返す（mo.md に単独で渡す。複数行の値を f-string に埋めると cleandoc の後に字下げが残るため、S101・S153）。"""
    return "\n".join(["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


# --- 1. 初期化（L1-9） --------------------------------------------------------------------------------------------

INIT_STARTS = init_cons.START_VALUES                  # -30 から 30 まで 5 刻み
HOMOTOPY_STEPS = (1, 2, 3, 5, 10, 20, 30, 50)
INIT_H = (0.1, 0.01)
INIT_Z0 = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0)


def init_counts(n, m):
    """(未知数 2n+m, 動的な式 n+m, 要る初期条件 n)。"""
    return init_cons.counts(n, m)


def init_rows(start, steps):
    """素の Newton・減衰つき Newton・ホモトピー（steps 歩）を同じ開始値から。[(名前, 収束したか, 反復回数, 最後の T)]。"""
    s = float(start)
    return [('素の Newton', *init_cons.newton(s)), ('減衰つき Newton', *init_cons.newton(s, damped=True)),
            (f'ホモトピー {steps} 歩', *init_cons.homotopy(s, steps))]


@functools.lru_cache(maxsize=None)
def init_converged(steps):
    """13 個の開始値のうち、収束した数: (素, 減衰つき, ホモトピー steps 歩)。"""
    ok = lambda f: sum(1 for s in INIT_STARTS if f(float(s))[0])
    return (ok(init_cons.newton), ok(lambda s: init_cons.newton(s, damped=True)), ok(lambda s: init_cons.homotopy(s, steps)))


def init_chart(start):
    """暖房のある部屋の定常状態の方程式 f(T) = 0 の左辺と、選んだ開始値と根。"""
    ts = sorted({-30.0 + 0.5 * k for k in range(121)} | {4.5 + 0.01 * k for k in range(101)})
    s = float(start)
    return chart(
        [{'name': 'f(T)', 'x': ts, 'y': [init_cons.f(t) for t in ts], 'color': BLUE},
         {'name': 'start value', 'x': [s], 'y': [init_cons.f(s)], 'kind': 'scatter', 'color': RED},
         {'name': 'root', 'x': [init_cons.root()], 'y': [0.0], 'kind': 'scatter', 'color': GREEN}],
        title='Residual of the steady-state equation', desc='Residual f(T) of the room with a saturating heater, the chosen start value and the root.',
        x_label='temperature T (K)', y_label='residual f(T) (K/s)', hlines=((0.0, 'zero', '4 3', 0),))


def init_first_step(h, z0):
    """DAE の最初の 1 歩（x(0) = 1）。{'explicit', 'implicit', 'exact', 'explicit_error', 'implicit_error'}。"""
    explicit, implicit = init_cons.first_step(h, z0)
    exact = init_cons.exact_x(h)
    return {'explicit': explicit, 'implicit': implicit, 'exact': exact, 'explicit_error': abs(explicit - exact), 'implicit_error': abs(implicit - exact)}


# --- 2. クロック（L1-10） ------------------------------------------------------------------------------------------

GAINS = (0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0)          # 比例ゲイン Kp。ページは 4
TS_GRID = tuple(round(0.05 * k, 2) for k in range(1, 31))
ALIGN_GRID = tuple(round(0.005 * k, 3) for k in range(1, 41))
ADAPTIVE_TICKS = (None,) + clocked.E3_TICKS          # None は連続の制御器


def loop_row(ts, kp):
    """厳密に離散化したループ。{'radius', 'stable', 'overshoot'(安定でないとき None), 'run', 'continuous', 'critical'}。"""
    radius = clocked.radius(ts, kp)
    run = clocked.sampled_response(ts, kp=kp)[0]           # 不安定でも、発散するまでの最大値から出した値（ページの CSV はこれ）
    return {'radius': radius, 'stable': radius < 1.0, 'overshoot': run if radius < 1.0 else None, 'run': run, 'continuous': clocked.continuous_overshoot(kp), 'critical': clocked.critical_ts(kp)}


def radius_chart(ts, kp):
    xs = [0.02 * k for k in range(1, 76)]
    return chart(
        [{'name': 'spectral radius', 'x': xs, 'y': [min(clocked.radius(t, kp), 3.0) for t in xs], 'color': BLUE},
         {'name': 'chosen Ts', 'x': [ts], 'y': [min(clocked.radius(ts, kp), 3.0)], 'kind': 'scatter', 'color': RED}],
        title='Spectral radius of the sampled loop against Ts', desc='Spectral radius of the exactly discretized loop for the chosen gain; above 1 the loop is unstable.',
        x_label='sample period Ts (s)', y_label='spectral radius (-)', x_min=0.0, x_max=1.5, y_min=0.0, y_max=3.0, hlines=((1.0, 'limit 1', '4 3', 0),))


@functools.lru_cache(maxsize=None)
def _align_reference():
    return clocked.hybrid_run(clocked.REF_STEP, clocked.ALIGN_TS, 10.0)


@functools.lru_cache(maxsize=None)
def align_row(h):
    """固定刻み RK4（Ts = 0.25 s）。{'divides', 'error'}。基準は刻み 0.001 s（どのティックにも着く）。h は 0.001 の倍数。"""
    run = clocked.hybrid_run(h, clocked.ALIGN_TS, 10.0)
    ref, scale = _align_reference(), round(h / clocked.REF_STEP)
    return {'divides': abs(clocked.ALIGN_TS / h - round(clocked.ALIGN_TS / h)) < 1e-9, 'error': max(abs(v - ref[j * scale]) for j, v in run.items())}


def align_chart(h):
    rows = [(g, align_row(g)) for g in ALIGN_GRID]
    series = [{'name': 'step divides Ts', 'x': [g for g, r in rows if r['divides']], 'y': [log10(r['error']) for g, r in rows if r['divides']], 'kind': 'scatter', 'color': GREEN},
              {'name': 'does not divide', 'x': [g for g, r in rows if not r['divides']], 'y': [log10(r['error']) for g, r in rows if not r['divides']], 'kind': 'scatter', 'color': RED},
              {'name': 'chosen step', 'x': [h], 'y': [log10(align_row(h)['error'])], 'kind': 'scatter', 'color': '#000000'}]
    return chart(series, title='Largest error against the step size (log10 scale)', desc='Fixed-step RK4 with a controller that updates at the first step boundary at or after each tick (Ts = 0.25 s).',
                 x_label='step size h (s)', y_label='log10 of largest error (-)')


def clock_rows(kp):
    """連続と、Ts = 1・0.1・0.01 s の可変刻み（Dormand-Prince 5(4)、t = 20 まで）。[(Ts or None, 試行, f 評価, ティック, 安定か or None)]。"""
    out = []
    for ts in ADAPTIVE_TICKS:
        r = clocked.adaptive_run(ts, kp=kp)
        out.append((ts, r['steps'], r['evaluations'], r['ticks'], None if ts is None else clocked.radius(ts, kp) < 1.0))
    return out


# --- 3. ODE の外（L1-11） -----------------------------------------------------------------------------------------

HEAT_FACTORS = (0.25, 0.5, 0.9, 1.0, 1.05, 1.1, 1.5, 2.0)      # 陽的 Euler の刻みを限界 2/|λ| の何倍にするか
HEAT_BE_STEPS = (5, 10, 20, 40)
SDE_SEEDS = (beyond_ode.SEED, 1, 2, 3, 4, 5)
SDE_PATHS = (100, 200, 500, 1000, 2000)


def heat_row(m, factor, rough, be_steps):
    """線の方法の熱方程式（t = 0.1 まで）。陽的 Euler を限界の factor 倍で、後退 Euler を be_steps 歩で。rough は交互の ±1e-3 を初期値に足す。"""
    lam = beyond_ode.heat_lambda_max(m)
    limit = 2 / abs(lam)
    err, steps = beyond_ode.explicit_euler_heat(m, factor * limit, beyond_ode.T_HEAT, rough=1e-3 if rough else 0.0)
    be_err, be_ops = beyond_ode.backward_euler_heat(m, be_steps, beyond_ode.T_HEAT)
    return {'m': m, 'lam': lam, 'limit': limit, 'steps': steps, 'ops': steps * 3 * m, 'error': err, 'blows_up': err is None, 'be_error': be_err, 'be_ops': be_ops}


@functools.lru_cache(maxsize=None)
def heat_table():
    return beyond_ode.heat_table()


def heat_chart(m):
    rows = heat_table()
    chosen = [r for r in rows if r['m'] == m]
    series = [{'name': 'explicit Euler (0.9 of limit)', 'x': [log10(r['m']) for r in rows], 'y': [log10(r['ops']) for r in rows], 'color': RED, 'dash': '7 4'},
              {'name': 'backward Euler (10 steps)', 'x': [log10(r['m']) for r in rows], 'y': [log10(r['be_ops']) for r in rows], 'color': GREEN}]
    if chosen:
        series.append({'name': 'chosen m (explicit)', 'x': [log10(m)], 'y': [log10(chosen[0]['ops'])], 'kind': 'scatter', 'color': BLUE})
    return chart(series, title='Operations to reach t = 0.1 against the grid points (log10 scale)',
                 desc='Method of lines for the heat equation: explicit Euler at 0.9 of its stability limit against backward Euler with 10 steps.',
                 x_label='log10 of the grid points m (-)', y_label='log10 of operations (-)')


@functools.lru_cache(maxsize=None)
def sde_strong(paths, seed):
    return beyond_ode.strong_errors(paths, seed)


def sde_rows(paths, seed):
    """[(N, 強収束の誤差, 傾き or None, 弱収束の誤差, 傾き or None)]。強収束は paths 本・種 seed の 1 回の値。弱収束は式から（標本なし）。"""
    s, w = sde_strong(paths, seed), beyond_ode.weak_errors()
    out = []
    for i, n in enumerate(beyond_ode.LEVELS):
        prev = beyond_ode.LEVELS[i - 1] if i else None
        out.append((n, s[n], None if prev is None else beyond_ode.slope(s[prev], s[n]), w[n], None if prev is None else beyond_ode.slope(w[prev], w[n])))
    return out


def sde_chart(paths, seed):
    rows = sde_rows(paths, seed)
    xs = [log10(r[0]) for r in rows]
    return chart([{'name': 'strong error', 'x': xs, 'y': [log10(r[1]) for r in rows], 'color': RED},
                  {'name': 'weak error', 'x': xs, 'y': [log10(r[3]) for r in rows], 'color': GREEN, 'dash': '7 4'},
                  {'name': 'strong, default seed', 'x': xs, 'y': [log10(sde_strong(beyond_ode.PATHS, beyond_ode.SEED)[r[0]]) for r in rows], 'color': '#000000', 'dash': '2 3'}],
                 title='Euler-Maruyama error against the number of steps (log10 scale)',
                 desc='Strong error (mean absolute error at the end) for the chosen number of paths and seed, the weak error of the mean, and the strong error of the default run.',
                 x_label='log10 of the number of steps N (-)', y_label='log10 of the error (-)')


def dde_row(n):
    """遅延の 1 区間を n 歩にした Euler の t = 6 の誤差と、1 つ前の n（半分）からの傾き。"""
    err, _ = beyond_ode.dde_euler(n)
    i = beyond_ode.DDE_STEPS.index(n)
    slope = None if i == 0 else beyond_ode.slope(beyond_ode.dde_euler(beyond_ode.DDE_STEPS[i - 1])[0], err)
    return {'n': n, 'error': err, 'slope': slope}


def dde_chart():
    pieces = beyond_ode.dde_pieces()
    ts = [0.05 * k for k in range(121)]
    return chart([{'name': 'with the delay (exact)', 'x': ts, 'y': [beyond_ode.dde_exact(Fraction(k, 20), pieces) for k in range(121)], 'color': RED},
                  {'name': 'delay ignored exp(-2t)', 'x': ts, 'y': [math.exp(-2.0 * t) for t in ts], 'color': GREEN, 'dash': '7 4'}],
                 title='y(t) with the delay and with the delay ignored', desc='Exact solution of y\' = -2 y(t - 1), y = 1 for t <= 0, and of y\' = -2 y.',
                 x_label='time t (-)', y_label='y (-)', hlines=((0.0, 'zero', '4 3', 0),))


# --- 4. 密出力（L2-9） --------------------------------------------------------------------------------------------

DENSE_STEPS = (0.4, 0.2, 0.1, 0.05, 0.025, 0.0125)
DENSE_COUNTS = (10, 30, 100, 300, 1000)
DENSE_RTOLS = (1e-3, 1e-6, 1e-9)


@functools.lru_cache(maxsize=None)
def interp_errors(h):
    """{'node', 'linear', 'hermite', 'dense'}: 固定刻み h の歩の内側の最大誤差と、節点の誤差。"""
    return dense_out.fixed_errors(h)


def interp_chart(h):
    rows = [(g, interp_errors(g)) for g in DENSE_STEPS]
    series = [{'name': k, 'x': [log10(g) for g, _ in rows], 'y': [log10(e[k]) for _, e in rows], 'color': COLORS[i], 'dash': DASHES[i]} for i, k in enumerate(('linear', 'hermite', 'dense', 'node'))]
    series.append({'name': 'chosen step', 'x': [log10(h)], 'y': [log10(interp_errors(h)['dense'])], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title='Largest error between the nodes against the step size (log10 scale)',
                 desc='Fixed steps of Dormand-Prince 5(4): linear, cubic Hermite and the quartic continuous extension between nodes, and the error at the nodes.',
                 x_label='log10 of step size h (s)', y_label='log10 of largest error (-)')


def atol_of(rtol):
    return float(f'{rtol * 1e-3:.6g}')


@functools.lru_cache(maxsize=None)
def outputs_row(n, rtol):
    """出力点 n 個（t = 20 まで等間隔）。{'stop': 出力点で刻みを切る, 'dense': 刻みは自由で密出力}。"""
    outs = [dense_out.OUT_END * (i + 1) / n for i in range(n)]
    atol = dense_out.OUT_ATOL if rtol == dense_out.OUT_RTOL else atol_of(rtol)
    return {'stop': dense_out.integrate_outputs(outs, 'stop', rtol, atol), 'dense': dense_out.integrate_outputs(outs, 'dense', rtol, atol)}


def outputs_chart(n, rtol):
    rows = [(c, outputs_row(c, rtol)) for c in DENSE_COUNTS]
    series = [{'name': 'stop at every output', 'x': [log10(c) for c, _ in rows], 'y': [log10(r['stop']['evaluations']) for _, r in rows], 'color': RED},
              {'name': 'dense output', 'x': [log10(c) for c, _ in rows], 'y': [log10(r['dense']['evaluations']) for _, r in rows], 'color': GREEN, 'dash': '7 4'},
              {'name': 'chosen count (stop)', 'x': [log10(n)], 'y': [log10(outputs_row(n, rtol)['stop']['evaluations'])], 'kind': 'scatter', 'color': BLUE}]
    return chart(series, title='Evaluations of f against the number of output points (log10 scale)',
                 desc='Adaptive Dormand-Prince 5(4) over 20 s: cutting the step at every output point against free steps with dense output.',
                 x_label='log10 of the number of output points (-)', y_label='log10 of f evaluations (-)')


def event_row(rtol):
    """レベルの交差の時刻。{'secant': (誤差 s, f 評価, 刻み s), 'dense': (…)}。"""
    atol = atol_of(rtol) if rtol != 1e-6 else 1e-9
    return {kind: dense_out.level_event(rtol, atol, kind) for kind in ('secant', 'dense')}


# --- 5. 剛い系の方法（L2-11） -------------------------------------------------------------------------------------

PR_LAMBDAS = (-1.0, -1e1, -1e2, -1e3, -1e4, -1e5, -1e6)
ASCII_NAMES = {'後退 Euler': 'Backward Euler', 'ROS2': 'ROS2', 'Radau IIA 2 段': 'Radau IIA 2-stage', 'Radau IIA 3 段': 'Radau IIA 3-stage'}      # svgplot の系列名は ASCII
PR_STEPS = {'剛い側（5・10・20・40 歩）': stiff_rri.STIFF[1], '剛くない側（8・16・32 歩）': stiff_rri.NONSTIFF[1]}
IMEX_STEP_CHOICES = stiff_rri.IMEX_STEPS
CHEAPEST_KINDS = {'倍々（11 通り。約 1.5 秒）': 'doubling', '約 1.41 倍刻み（20 通り。約 2 秒）': 'sqrt2', '7 % 刻み（91 通り。ページの CSV を読む）': 'fine'}
CHEAPEST_NAMES = ('Backward Euler', 'ros2', 'Radau IIA 2', 'Radau IIA 3')


def pr_slope(errors):
    return math.log2(errors[-2] / errors[-1]) if errors[-1] > 0 and errors[-2] > 0 else None


def pr_rows(lam, steps):
    """Prothero-Robinson の最大誤差。[(名前, [誤差], 最後の 2 点の傾き or None)]（4 つの方法）。"""
    out = []
    for m in stiff_rri.METHODS:
        e = [stiff_rri.pr_error(m, lam, n) for n in steps]
        out.append((stiff_rri.name(m), e, pr_slope(e)))
    return out


@functools.lru_cache(maxsize=None)
def pr_slopes(steps):
    """λ の格子ごとの傾き: {名前: [傾き]}。"""
    cols = {stiff_rri.name(m): [] for m in stiff_rri.METHODS}
    for lam in PR_LAMBDAS:
        for name, _, slope in pr_rows(lam, steps):
            cols[name].append(slope)
    return cols


def pr_chart(lam, steps):
    cols = pr_slopes(steps)
    xs = [log10(abs(v)) for v in PR_LAMBDAS]
    series = []
    for i, (name, slopes) in enumerate(cols.items()):
        pts = [(x, s) for x, s in zip(xs, slopes) if s is not None]
        series.append({'name': ASCII_NAMES[name], 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': COLORS[i], 'dash': DASHES[i]})
    k = PR_LAMBDAS.index(lam)
    series.append({'name': 'chosen lambda', 'x': [xs[k]] * len(cols), 'y': [s[k] for s in cols.values() if s[k] is not None], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title='Observed order against the stiffness', desc='Slope of the error between the last two step counts on the Prothero-Robinson problem for four methods.',
                 x_label='log10 of |lambda| (-)', y_label='slope of the error (-)', y_min=0.0)


def steps_grid(ratio):
    """3 から 3000 までを ratio 倍ずつ（ratio = 1.07 がページの 91 通り）。"""
    return tuple(sorted({n for n in (round(3 * ratio ** k) for k in range(400)) if n <= 3000}))


@functools.lru_cache(maxsize=None)
def cheapest_table(kind):
    """{(方法, 目標): (歩数, 演算) or None}。方法は 'Backward Euler'・'ros2'・'Radau IIA 2'・'Radau IIA 3'。'fine' は CSV（試験が再計算と一致を確かめる）。"""
    if kind == 'fine':
        name_of = {stiff_rri.NAMES[k]: k for k in stiff_rri.NAMES}
        out = {}
        for r in csv_rows('solver-extra-b/rri_cheapest.csv'):
            out[(name_of[r['method']], float(r['target']))] = (int(r['steps']), int(r['ops'])) if r['steps'] else None
        return out
    search = stiff_rri.DOUBLING_STEPS if kind == 'doubling' else steps_grid(2 ** 0.5)
    return stiff_rri.cheapest(search)


def cheapest_best(table, target):
    """目標を満たす中で演算が最少の方法の名前（どれも届かなければ None）。"""
    hit = [(table[(m, target)][1], m) for m in CHEAPEST_NAMES if table[(m, target)]]
    return min(hit)[1] if hit else None


@functools.lru_cache(maxsize=None)
def _imex_reference():
    return stiff_rri.imex_reference()


def imex_rows(steps):
    """[(方法, {'stable', 'max_error', 'ops'})] と、陽的 Euler の限界を満たす歩数。"""
    return [(m, stiff_rri.imex_run(m, steps, _imex_reference())) for m in ('explicit', 'imex', 'be')], stiff_rri.T_IMEX / stiff_rri.imex_limit()


# --- 6. 疎行列・前処理・並列（L2-10、L3-11） ----------------------------------------------------------------------

SPARSE_GRIDS = (5, 10, 15, 20, 25, 30, 40)
GMRES_GRIDS = (10, 20, 30)
GMRES_SCALES = (0.1, 1.0, 10.0, 100.0)
PAR_N = (100, 1000, 10000)
PAR_P = (1, 2, 4, 8, 16, 32, 64, 128, 1024)
PAR_M = (10, 16, 20, 32, 100)


@functools.lru_cache(maxsize=None)
def fill_row(m):
    """{'m', 'n', 'nnz_a', 'dense_ops', 'natural', 'rcm', 'mindeg'}（並べ替えは (nnz(L+U), 掛け足しの数)）。"""
    return sparse_krylov.fill_table((m,))[0]


def fill_chart(m):
    rows = [fill_row(g) for g in SPARSE_GRIDS]
    names = (('natural', 'natural order'), ('rcm', 'reverse Cuthill-McKee'), ('mindeg', 'minimum degree'))
    series = [{'name': label, 'x': [log10(r['n']) for r in rows], 'y': [log10(r[k][0]) for r in rows], 'color': COLORS[i], 'dash': DASHES[i]} for i, (k, label) in enumerate(names)]
    series.append({'name': 'nonzeros of A', 'x': [log10(r['n']) for r in rows], 'y': [log10(r['nnz_a']) for r in rows], 'color': '#888888', 'dash': '2 3'})
    now = fill_row(m)
    series.append({'name': 'chosen grid (natural)', 'x': [log10(now['n'])], 'y': [log10(now['natural'][0])], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title='Nonzeros of L + U against the unknowns (log10 scale)', desc='Fill-in of the 2D heat-grid Newton matrix for three elimination orders, with the nonzeros of A.',
                 x_label='log10 of unknowns n (-)', y_label='log10 of nonzeros (-)')


@functools.lru_cache(maxsize=None)
def gmres_rows(m):
    """[(スケール s, 前処理なし, Jacobi, ILU(0)) の反復回数]（s は 0.1・1・10・100）。"""
    return sparse_krylov.scale_table(m, GMRES_SCALES)


def gmres_chart(m, s):
    rows = gmres_rows(m)
    xs = [log10(r[0]) for r in rows]
    series = [{'name': name, 'x': xs, 'y': [r[i + 1] for r in rows], 'color': COLORS[i], 'dash': DASHES[i]} for i, name in enumerate(('no preconditioner', 'Jacobi', 'ILU(0)'))]
    now = [r for r in rows if r[0] == s][0]
    series.append({'name': 'chosen scale (none)', 'x': [log10(s)], 'y': [now[1]], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title='GMRES iterations against the scale s (log10 scale of s)', desc='Iterations to a relative residual 1e-8 for A = I + s L on the chosen grid.',
                 x_label='log10 of the scale s (-)', y_label='iterations (-)', y_min=0.0)


def par_rows(n):
    return parallel_cost.table(n)


def par_chart(n, p):
    ps = [2 ** k for k in range(0, 11)]
    series = []
    for i, r in enumerate(par_rows(n)):
        series.append({'name': f'{r["method"]} step', 'x': [log10(q) for q in ps], 'y': [log10(parallel_cost.speedup(r['work'], r['span'], q)) for q in ps], 'color': COLORS[i], 'dash': DASHES[i]})
    series.append({'name': 'ideal', 'x': [log10(q) for q in ps], 'y': [log10(q) for q in ps], 'color': '#888888', 'dash': '2 3'})
    rows = par_rows(n)
    series.append({'name': 'chosen P (explicit)', 'x': [log10(p)], 'y': [log10(parallel_cost.speedup(rows[0]['work'], rows[0]['span'], p))], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title='Speedup against the number of workers (log10 scale)', desc='Work-span bound of one integrator step: explicit Euler and linear implicit Euler on a tridiagonal chain.',
                 x_label='log10 of workers P (-)', y_label='log10 of speedup (-)')


def ensemble_speedup(m, p):
    return m / math.ceil(m / p)


def ensemble_chart(m, p):
    ps = list(range(1, 65))
    return chart([{'name': 'M / ceil(M/P)', 'x': ps, 'y': [ensemble_speedup(m, q) for q in ps], 'kind': 'step', 'color': RED},
                  {'name': 'ideal P (up to M)', 'x': ps, 'y': [float(min(q, m)) for q in ps], 'color': GREEN, 'dash': '7 4'},
                  {'name': 'chosen P', 'x': [min(p, 64)], 'y': [ensemble_speedup(m, p)], 'kind': 'scatter', 'color': '#000000'}],
                 title='Speedup of M independent runs against the workers', desc='M independent equal-length runs on P workers take ceil(M/P) rounds.',
                 x_label='workers P (-)', y_label='speedup (-)', x_min=0.0, y_min=0.0)


def rl(x):
    """許容誤差の表記（1e-06 を 1e-6 と書く。CSV の rtol 列と同じ）。"""
    return f'{x:g}'.replace('e-0', 'e-')


def g6(x, digits=6):
    """有効数字 digits 桁（1e-07 を 1e-7 と書く）。ページの CSV の書き方と同じ。"""
    return f'{x:.{digits}g}'.replace('e-0', 'e-').replace('e+0', 'e+')
