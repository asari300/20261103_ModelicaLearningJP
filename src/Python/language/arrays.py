#!/usr/bin/env python3
"""Arrays and for equations (language L1-1, S249): the exact solutions that the omc models of src/Modelica/language-experiments/arrays/ are checked against.

Standard library only.  The models cut a slab of thickness L (concrete) into N cells; the cell temperatures T[i] are measured from the right
surface; the left surface is held at Tleft, the right surface at Tright; the slab starts at T = 0.  Three exact things are used:

  * the steady state is the straight line from Tleft to Tright; the cell-centred scheme (half-cell conductance 2 G at the two ends) reproduces it exactly
  * the continuum solution is the Fourier series of the heat equation: its difference from the scheme is the *space* error of the model, O(1/N^2)
  * the scheme itself (the ODE the model states) has an exact solution: its eigenvectors are sin(n pi x_i / L) and the eigenvalues
    -(4 alpha / dx^2) sin^2(n pi / (2 N)).  The difference between omc and this one is the *solver* error, which the Tolerance of the experiment controls

The counts of equations and variables that checkModel prints are predicted from N by `predicted_counts`.
"""
import math

L = 0.2
K = 1.4
RHO = 2240.0
CP = 840.0
T_LEFT = 1.0
T_RIGHT = 0.0
ALPHA = K / (RHO * CP)
STOP = 7200.0                 # the experiment annotation of the models
TOLERANCE = 1e-10
INTERVAL = 60.0
T_FROM = 3600.0               # errors are measured on every row from here to STOP (the rows before are dominated by the jump at the surface)
SIZES = (2, 4, 8, 16, 32)     # N of the runs
SERIES_TERMS = 400


def x_cell(n, i):
    """Center of cell i (1 based) of n cells."""
    return (i - 0.5) * L / n


def steady(n, t_left=T_LEFT, t_right=T_RIGHT):
    return [t_left + (t_right - t_left) * x_cell(n, i) / L for i in range(1, n + 1)]


def continuum(x, t, t_left=T_LEFT, t_right=T_RIGHT):
    """Temperature of the slab at x and time t (exact solution of the heat equation with the same boundary and initial values)."""
    value = t_left + (t_right - t_left) * x / L
    for m in range(1, SERIES_TERMS + 1):
        b = -2.0 / (m * math.pi) * (t_left - (-1) ** m * t_right)
        value += b * math.sin(m * math.pi * x / L) * math.exp(-ALPHA * (m * math.pi / L) ** 2 * t)
    return value


def semi_discrete(n, t, t_left=T_LEFT, t_right=T_RIGHT):
    """Exact solution of the N-cell ODE of the models (cell temperatures at time t)."""
    s = steady(n, t_left, t_right)
    out = list(s)
    dx = L / n
    for m in range(1, n + 1):
        v = [math.sin(m * math.pi * (i - 0.5) / n) for i in range(1, n + 1)]
        coeff = sum(-si * vi for si, vi in zip(s, v)) / sum(vi * vi for vi in v)
        lam = -4.0 * ALPHA / dx ** 2 * math.sin(m * math.pi / (2 * n)) ** 2
        decay = math.exp(lam * t)
        for i in range(n):
            out[i] += coeff * v[i] * decay
    return out


def predicted_counts(style, n):
    """(equations, variables) that checkModel prints for the model of this style with n cells (initial equations and parameters are not counted)."""
    return {'direct': (n, n), 'faceflux': (2 * n + 1, 2 * n + 1), 'steady': (n, n)}[style]


def rows_of(result):
    """{'time': [...], 'T[1]': [...], ...} -> [(t, [T1..Tn])]."""
    n = sum(1 for c in result if c.startswith('T['))
    return [(t, [result[f'T[{i}]'][r] for i in range(1, n + 1)]) for r, t in enumerate(result['time'])]


def errors(result, t_from=T_FROM):
    """Largest differences over every cell and every row with t >= t_from.

    'space': omc against the continuum solution (the space error of the model; the solver adds to it).
    'solver': omc against the exact solution of the N-cell ODE (what the Tolerance of the experiment controls).
    """
    space = solver = 0.0
    used = 0
    for t, cells in rows_of(result):
        if t < t_from - 1e-9:
            continue
        n = len(cells)
        exact = semi_discrete(n, t)
        space = max([space] + [abs(cells[i - 1] - continuum(x_cell(n, i), t)) for i in range(1, n + 1)])
        solver = max([solver] + [abs(c - e) for c, e in zip(cells, exact)])
        used += 1
    return {'space': space, 'solver': solver, 'rows': used}


def space_error(n, t_from=T_FROM, stop=STOP, interval=INTERVAL):
    """The same 'space' number from the exact ODE solution alone (no omc): the largest |scheme - continuum| over the rows from t_from to stop."""
    worst = 0.0
    t = t_from
    while t <= stop + 1e-9:
        exact = semi_discrete(n, t)
        worst = max([worst] + [abs(exact[i - 1] - continuum(x_cell(n, i), t)) for i in range(1, n + 1)])
        t += interval
    return worst


def steady_error(result):
    """Largest |T[i] - line| over every row of a run that starts from the steady state."""
    worst = 0.0
    for _, cells in rows_of(result):
        line = steady(len(cells))
        worst = max([worst] + [abs(c - s) for c, s in zip(cells, line)])
    return worst


def order(coarse, fine):
    """Observed order when N is doubled: log2 of the error ratio."""
    return math.log2(coarse / fine)


# --- L1-2 record・enumeration・型の別名（S255）: 3 つの層の集中定数モデルの厳密解 ---------------------------------------------------------------
# 各層は 1 つの節点: rho c d dT/dt = k/d (Tout - T)、T(0) = 0。厳密解は T = Tout (1 - exp(-t / tau))、tau = rho c d^2 / k。

LAYERS = {'Concrete': (1.4, 2240.0, 840.0, 0.1), 'Brick': (0.8, 1800.0, 840.0, 0.1), 'Wood': (0.12, 500.0, 1600.0, 0.1)}   # k, rho, c, d（LayerTable.mo の表）
LAYER_TOUT = 1.0
LAYER_STOP = 36000.0
LAYER_INTERVAL = 600.0


def layer_tau(name):
    k, rho, c, d = LAYERS[name]
    return rho * c * d * d / k


def layer_exact(name, t, tout=LAYER_TOUT):
    return tout * (1.0 - math.exp(-t / layer_tau(name)))


def layer_errors(result):
    """LayerTable の結果と厳密解の最大誤差（全部の行・全部の層）。{材料: 最大誤差}。"""
    return {m: max(abs(v - layer_exact(m, t)) for t, v in zip(result['time'], result[f'T[Material.{m}]'])) for m in LAYERS}


def layer_flat_diff(table, flat):
    """record と列挙型で書いた LayerTable と、スカラーだけの LayerFlat の最大差（全部の行・全部の層）。"""
    pairs = {'Concrete': 'TC', 'Brick': 'TB', 'Wood': 'TW'}
    return max(abs(a - b) for m, f in pairs.items() for a, b in zip(table[f'T[Material.{m}]'], flat[f]))


def midpoint(k, d, t_in, t_out):
    """NodeRecord の関数 midpoint（定常の層の平均温度と熱流束）。"""
    return {'T': (t_in + t_out) / 2.0, 'q': k / d * (t_in - t_out)}


# --- L2-1 配列の規則と条件付き宣言（S255） ---------------------------------------------------------------------------------------------------

def single_cell_exact(t, n=1):
    """WallIfN の N = 1: 1 つのセルが両面に 2G で結ばれる。C dT/dt = 2G (Tleft - T) + 2G (Tright - T)、T(0) = 0。T = (Tleft + Tright)/2 (1 - exp(-4 G t / C))。"""
    dx = L / n
    return (T_LEFT + T_RIGHT) / 2.0 * (1.0 - math.exp(-4.0 * (K / dx) / (RHO * CP * dx) * t))


COND_C = 1e5
COND_G = 50.0
COND_TS = 10.0
COND_QS = 500.0


def cond_steady(with_gain):
    """CondLoad の定常の室温（熱源があれば Ts + Qs/G）。"""
    return COND_TS + (COND_QS / COND_G if with_gain else 0.0)


def cond_exact(t, with_gain):
    """CondLoad の室温。T(0) = 0 から定常へ、時定数 C/G。"""
    return cond_steady(with_gain) * (1.0 - math.exp(-t * COND_G / COND_C))


def cond_max_error(result, with_gain):
    return max(abs(v - cond_exact(t, with_gain)) for t, v in zip(result['time'], result['room.T']))


def max_diff_cells(a, b, n, pa='T', pb='T'):
    """2 つの壁モデルの結果の最大差（全部の行・全部のセル）。"""
    return max(abs(x - y) for i in range(1, n + 1) for x, y in zip(a[f'{pa}[{i}]'], b[f'{pb}[{i}]']))


# --- L2-2 関数の規則（S263） ---------------------------------------------------------------------------------------------------------------
# モデル FnWallG・FnRecord・FnDefaults・FnInterp・FnHold* の関数と同じ式を、Python で書き直したもの（厳密解は、関数の値を通した状態の応答）

FN_D3, FN_K3 = (0.1, 0.1, 0.05), (1.4, 0.8, 0.12)
FN_D2, FN_K2 = FN_D3[:2], FN_K3[:2]
FN_C = 2e4
FN_TOUT = 1.0
FN_WALL_STOP = 36000.0


def wall_g(d, k):
    """FnWallG の関数 wallG: 直列の層の熱コンダクタンス 1 / sum(d/k)（W/(m2.K)）。"""
    return 1.0 / sum(di / ki for di, ki in zip(d, k))


def fn_first_order(g, c, t, tout=FN_TOUT):
    """C dT/dt = G (Tout - T)、T(0) = 0 の厳密解。"""
    return tout * (1.0 - math.exp(-g * t / c))


def fn_wall_errors(result):
    """FnWallG の 2 つの部屋の、厳密解との最大誤差（全部の行）。{'T3': , 'T2': }。"""
    g3, g2 = wall_g(FN_D3, FN_K3), wall_g(FN_D2, FN_K2)
    return {'T3': max(abs(v - fn_first_order(g3, FN_C, t)) for t, v in zip(result['time'], result['T3'])),
            'T2': max(abs(v - fn_first_order(g2, FN_C, t)) for t, v in zip(result['time'], result['T2']))}


def layer_gc(name='Concrete', d_scale=1.0):
    """FnRecord の関数 layerGC（G = k/d、C = rho c d）。d_scale は層の厚さの倍率（halved は 0.5）。"""
    k, rho, c, d = LAYERS[name]
    d = d * d_scale
    return k / d, rho * c * d


def fn_record_errors(result):
    """FnRecord の T（コンクリートの層）と Tt（半分の厚さ）の、厳密解との最大誤差（全部の行）。"""
    out = {}
    for col, scale in (('T', 1.0), ('Tt', 0.5)):
        g, c = layer_gc('Concrete', scale)
        out[col] = max(abs(v - fn_first_order(g, c, t)) for t, v in zip(result['time'], result[col]))
    return out


def psat(tc, a=17.62, b=243.12, p0=611.2):
    """FnDefaults の関数 psat（Magnus 型。Pa、tc は degC）。"""
    return p0 * math.exp(a * tc / (b + tc))


FN_PSAT_TC = 20.0
FN_PSAT_TAU = 600.0
FN_PSAT = {'pDefault': psat(FN_PSAT_TC), 'pNamed': psat(FN_PSAT_TC, b=237.7, a=17.27), 'pFull': psat(FN_PSAT_TC, 17.62, 243.12, 600.0)}   # 呼び方ごとの飽和圧（Pa）


def fn_defaults_errors(result, tau=FN_PSAT_TAU):
    """FnDefaults・FnInline の 3 つの圧力の、厳密解 ps (1 - exp(-t/tau)) との最大誤差（全部の行）。圧力は 2000 Pa 台なので、ps で割った相対誤差で返す。"""
    return {col: max(abs(result[col][i] - ps * (1.0 - math.exp(-t / tau))) for i, t in enumerate(result['time'])) / ps for col, ps in FN_PSAT.items()}


def fn_vector_errors(result, tau=FN_PSAT_TAU):
    """FnVector の p[1..3]（Tc = 5・15・25）の、厳密解との最大誤差（全部の行）を、psat(Tc) で割った相対誤差で返す。"""
    return {i + 1: max(abs(result[f'p[{i + 1}]'][r] - psat(tc) * (1.0 - math.exp(-t / tau))) for r, t in enumerate(result['time'])) / psat(tc) for i, tc in enumerate((5.0, 15.0, 25.0))}


FN_INTERP_T = (0.0, 3600.0, 7200.0, 10800.0, 14400.0)
FN_INTERP_U = (0.0, 1.0, 1.0, 0.5, 0.5)
FN_INTERP_TAU = 1800.0


def interp(x, xs, ys):
    """FnInterp の関数 interp（端は一定、内側は線形補間）。"""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x < xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])


def fn_interp_exact(t, xs=FN_INTERP_T, us=FN_INTERP_U, tau=FN_INTERP_TAU):
    """tau dT/dt = u(t) - T、T(0) = 0、u は折れ線。区間ごとに u = u0 + s (t - t0) の厳密解をつないだ値（時刻 t の温度）。"""
    temp = 0.0
    for i in range(len(xs) - 1):
        t0, t1 = xs[i], xs[i + 1]
        s = (us[i + 1] - us[i]) / (t1 - t0)
        u0 = us[i]
        end = min(t, t1)
        dt = end - t0
        temp = u0 + s * (dt - tau) + (temp - u0 + s * tau) * math.exp(-dt / tau)
        if t <= t1:
            return temp
    return temp   # 最後の区間のあとは一定の u


def fn_interp_error(result):
    """FnInterp の T の、折れ線の厳密解との最大誤差（全部の行）。"""
    return max(abs(v - fn_interp_exact(t)) for t, v in zip(result['time'], result['T']))


# 関数を微分させるモデル（T = 関数(time)、C der(T) = Q）。Q の厳密な値は C × 関数の導関数
HOLD_C = 1e5
HOLD_W = 2.0 * math.pi / 86400.0


def hold_smooth(t):
    """FnHoldSmooth: (T, Q)。T = 20 + 3 sin(w t)、Q = C 3 w cos(w t)。"""
    return 20.0 + 3.0 * math.sin(HOLD_W * t), HOLD_C * 3.0 * HOLD_W * math.cos(HOLD_W * t)


def hold_ramp(t):
    """FnHoldRamp・FnHoldNoDer: 18 K（3600 s まで）、3600〜7200 s で 22 K への傾き 4/3600 K/s、そのあと 22 K。(T, Q)。"""
    if t <= 3600.0:
        return 18.0, 0.0
    if t >= 7200.0:
        return 22.0, 0.0
    return 18.0 + 4.0 * (t - 3600.0) / 3600.0, HOLD_C * 4.0 / 3600.0


HOLD_TABLE_T = (0.0, 3600.0, 7200.0, 10800.0, 14400.0)
HOLD_TABLE_TS = (18.0, 18.0, 22.0, 22.0, 20.0)


def hold_table(t):
    """FnHoldInterp: 折れ線の設定温度 (T, Q)。区間の境界の時刻は Q が不連続なので、(T, None) を返す。"""
    if t in HOLD_TABLE_T:
        return interp(t, HOLD_TABLE_T, HOLD_TABLE_TS), None
    for i in range(len(HOLD_TABLE_T) - 1):
        if HOLD_TABLE_T[i] < t < HOLD_TABLE_T[i + 1]:
            return interp(t, HOLD_TABLE_T, HOLD_TABLE_TS), HOLD_C * (HOLD_TABLE_TS[i + 1] - HOLD_TABLE_TS[i]) / (HOLD_TABLE_T[i + 1] - HOLD_TABLE_T[i])
    return interp(t, HOLD_TABLE_T, HOLD_TABLE_TS), 0.0


def hold_erf(t):
    """FnHoldExt・FnHoldExtDer: T = 20 + 2 erf((t - 7200)/3600)、Q = C 2 (2/sqrt(pi)) exp(-u^2) / 3600。"""
    u = (t - 7200.0) / 3600.0
    return 20.0 + 2.0 * math.erf(u), HOLD_C * 2.0 * 2.0 / math.sqrt(math.pi) * math.exp(-u * u) / 3600.0


def hold_errors(result, f):
    """T と Q の厳密値との最大誤差（全部の行。f が Q を None と返す行（不連続な境界の時刻）は、Q だけ除く）。{'T': , 'Q': , 'rows_Q': Q を測った行数}。"""
    et = eq = 0.0
    rows = 0
    for i, t in enumerate(result['time']):
        tv, qv = f(t)
        et = max(et, abs(result['T'][i] - tv))
        if qv is not None:
            eq = max(eq, abs(result['Q'][i] - qv))
            rows += 1
    return {'T': et, 'Q': eq, 'rows_Q': rows}
