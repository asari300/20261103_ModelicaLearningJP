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
