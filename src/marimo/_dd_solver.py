"""ソルバーの掘り下げ資料のノートブック（dd_solver_*.py）が共有する部品（S150）。marimo を import しない。

- 計算は src/Python/solvers/ の関数を呼ぶだけ。ここにあるのは、呼び出しの束ね・表の行・SVG の組み立て・CSV の読み出し。
- 既定の値で計算した結果が data/solvers/・data/solver-cosim/ の CSV と一致することは、core の tests/test_marimo_dd_solver.py が確かめる。
- 例外は thermostat_switches（切替を格子の終わりでしか見ない検出）。tests/test_solver_audit.py の detect と同じ手順で、その試験が 137.6 s と 124 回を見ている。
"""
import csv
import functools
import math
import sys
import tempfile
from pathlib import Path

import _common as common  # src/Python/figures を sys.path に入れる

ROOT = common.ROOT
if str(ROOT / 'src/Python/solvers') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src/Python/solvers'))

import adaptive as ad  # noqa: E402
import control as ct  # noqa: E402
import cosim  # noqa: E402
import events as evt  # noqa: E402
import experiments as ex  # noqa: E402
import fig_room_control as room  # noqa: E402
import fig_solvers  # noqa: E402  (刻みの一覧と定数。ページの CSV を作るモジュール)
import rk  # noqa: E402
import stability as st  # noqa: E402
import svgplot  # noqa: E402

GREEN, RED, BLUE, AMBER = '#2a9d8f', '#c1121f', '#1f6fb2', '#e9a100'


def fmt(x, digits=4):
    """有効数字 digits 桁（1e-06 は 1e-6 と書く）。表示用。"""
    return fig_solvers.fmt(x, digits)


def csv_rows(rel):
    """data/ の下の CSV を {列名: 文字列} の並びで読む（rel は data/ からの相対パス）。"""
    with (ROOT / 'data' / rel).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def pick(rows, **want):
    """列の値が文字列で一致する最初の行（無ければ None）。"""
    return next((r for r in rows if all(r[k] == str(v) for k, v in want.items())), None)


def chart(series, **kw):
    """svgplot.line_chart の SVG を文字列で返す（ファイルは一時フォルダに作って消す）。文字は ASCII だけなので、日本語は図のまわりに書く。"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'c.svg'
        svgplot.line_chart(path, series, **kw)
        return path.read_text(encoding='utf-8')


# --- 1. 陽解法と陰解法（L1-3、L1-5） --------------------------------------------------------------------------------

LIMIT_FACTORS = (0.1, 0.5, 0.9, 0.95, 0.995, 1.0, 1.005, 1.05, 1.1, 1.5, 2.0)    # dt を 2/lam の何倍にするか（lam = 1000 のとき、1.05 が 0.0021 s）
LAMBDAS = (1.0, 10.0, 100.0, 1000.0)


def snapped_dt(lam, factor):
    """dt = factor * 2 / lam を 10 桁で丸める（0.0019 が 0.0018999999999999998 にならないように）。"""
    return float(f'{factor * 2.0 / lam:.10g}')


def limit_row(lam, dt):
    """試験方程式 der(x) = -lam*x の陽 Euler・陰 Euler の 1 歩の倍率と、陽 Euler の 100 歩後の |x|（limit_scan.csv と同じ計算）。"""
    (_, steps, magnitude), = ex.scan_limit([dt], lam)
    return {'dt': dt, 'z': -lam * dt, 'explicit': ex.explicit_gain(lam, dt), 'implicit': ex.implicit_gain(lam, dt),
            'steps': steps, 'magnitude': magnitude, 'limit': ex.stable_limit(lam)}


def gain_chart(lam, dt):
    """1 歩の倍率の大きさと刻み。陽 Euler |1 - lam dt| と陰 Euler 1/(1 + lam dt)。選んだ刻みを点で示す。"""
    top = 2.5 * ex.stable_limit(lam)
    dts = [top * i / 100 for i in range(101)]
    return chart(
        [{'name': 'explicit Euler |1 - lam dt|', 'x': dts, 'y': [min(abs(ex.explicit_gain(lam, d)), 4.0) for d in dts], 'color': RED, 'dash': '7 4'},
         {'name': 'implicit Euler 1/(1 + lam dt)', 'x': dts, 'y': [ex.implicit_gain(lam, d) for d in dts], 'color': GREEN, 'dash': '2 3'},
         {'name': 'chosen dt (explicit)', 'x': [dt], 'y': [min(abs(ex.explicit_gain(lam, dt)), 4.0)], 'kind': 'scatter', 'color': BLUE}],
        title='Factor per step against the step size', desc='Factor per step of explicit and implicit Euler on der(x) = -lam x for the chosen lam, with the chosen step size marked.',
        x_label='step size dt (s)', y_label='factor per step (-)', x_min=0.0, x_max=top, y_min=0.0, y_max=4.0, hlines=((1.0, 'limit 1', '4 3', 0),))


def two_mode_row(dt):
    """固有値 -1 と -1000 の 2 つの貯めの系（ページの two_mode.csv）。返り値は {'diverged_at', 'explicit_error', 'implicit_error'}。"""
    late = fig_solvers.TWO_MODE_LATE
    diverged, explicit_error = ex.two_mode_run(dt, 'explicit', late=late)
    _, implicit_error = ex.two_mode_run(dt, 'implicit', late=late)
    return {'dt': dt, 'steps': round(ex.STOP / dt), 'diverged_at': diverged, 'explicit_error': explicit_error, 'implicit_error': implicit_error}


# --- 2. 次数（L1-4、L2-1） -----------------------------------------------------------------------------------------

ORDER_TABLES = {t.name: t for t in rk.TABLES}      # Euler, Heun, RK4, Dormand-Prince 5(4)
ORDER_DEFAULT = tuple(m.name for m in ex.METHODS)  # ページの order_slopes.csv の 3 方法


def order_rows(tables, dts):
    """[{dt, steps, err: {名: 最大誤差}, order: {名: 1 行上との傾き or None}}]。ex.order_table と同じ式（RC の階段応答、ex.max_error）を任意の表へ。"""
    rows, previous = [], None
    for dt in dts:
        errs = {t.name: ex.max_error(t, dt) for t in tables}
        rows.append({'dt': dt, 'steps': round(ex.STOP / dt), 'err': errs,
                     'order': {n: (None if previous is None else math.log2(previous[n] / e)) for n, e in errs.items()}})
        previous = errs
    return rows


def order_chart(rows, tables):
    colors = (RED, AMBER, GREEN, BLUE)
    series = [{'name': t.name, 'x': [math.log10(r['dt']) for r in rows], 'y': [math.log10(max(r['err'][t.name], 1e-17)) for r in rows],
               'color': colors[i % 4], 'dash': ('', '7 4', '2 3', '9 3 2 3')[i % 4]} for i, t in enumerate(tables)]
    return chart(series, title='Largest error against the step size (log10 scale)',
                 desc='RC step response over 5 s. log10 of the largest error against log10 of the step size; the slope is the order.',
                 x_label='log10 of step size dt (s)', y_label='log10 of largest error (V)')


# --- 3. 刻み制御（L1-6、L2-2） -------------------------------------------------------------------------------------

RTOLS = (1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8, 1e-9)
STIFF_LAMBDAS = fig_solvers.STIFFNESS_LAMBDAS      # (5, 20, 100, 500)


def atol_for(rtol):
    """ページの 3 組（1e-3/1e-6、1e-6/1e-9、1e-9/1e-12）はそのまま、ほかは atol = 1e-3 * rtol。"""
    return dict(ad.TOLERANCES).get(rtol, float(f'{rtol * 1e-3:.6g}'))


def adaptive_run(rtol, lam=ad.LAMBDA):
    return ad.summary(rtol, atol_for(rtol), lam=lam)


def step_chart_svg(run):
    """採用した刻み（線）と棄却した試み（点）。横軸は歩の始めの時刻。"""
    ok = [a for a in run['attempts'] if a['accepted']]
    bad = [a for a in run['attempts'] if not a['accepted']]
    series = [{'name': 'accepted h', 'x': [a['t'] for a in ok], 'y': [a['h'] for a in ok], 'color': BLUE}]
    if bad:
        series.append({'name': 'rejected h', 'x': [a['t'] for a in bad], 'y': [a['h'] for a in bad], 'kind': 'scatter', 'color': RED})
    return chart(series, title='Step sizes of adaptive Dormand-Prince 5(4)', desc='Accepted step size (line) and rejected attempts (points) against the start time of the step.',
                 x_label='time t (s)', y_label='step size h (s)', y_min=0.0)


def fixed_vs_adaptive(lam, rtol):
    return ct.compare(lam, rtol)


# --- 4. 安定領域（L2-3） -------------------------------------------------------------------------------------------

STABILITY_TABLES = {t.name: t for t in rk.TABLES + rk.IMPLICIT[:2]}      # Euler, Heun, RK4, Dormand-Prince 5(4), Backward Euler, Trapezoid
STEPPER_STEPS = fig_solvers.STEPPER_STEPS


def stability_point(table, z):
    """z = lam dt（複素）での |R(z)| と、安定か。"""
    r = st.amplification(table, z)
    return r, r <= 1.0 + 1e-12


@functools.lru_cache(maxsize=None)
def boundary_points(name):
    """左半平面側の安定領域の境界（陽的な方法だけ。ページの図と同じ角度の範囲）。陰的な方法は領域が左半平面を覆うので空。"""
    table = STABILITY_TABLES[name]
    if name in {t.name for t in rk.IMPLICIT}:
        return ()
    return tuple(st.boundary(table, degrees=range(88, 273, 2)))


def region_chart(name, z):
    pts = boundary_points(name)
    series = []
    if pts:
        series.append({'name': name, 'x': [p[0] for p in pts], 'y': [p[1] for p in pts], 'color': BLUE})
    if -4.0 <= z.real <= 0.5 and -4.0 <= z.imag <= 4.0:
        series.append({'name': 'your z = lam dt', 'x': [z.real], 'y': [z.imag], 'kind': 'scatter', 'color': RED})
    if not series:
        return None
    return chart(series, title='Stability region boundary in the complex z plane', desc='Boundary of |R(z)| <= 1 and the chosen point z = lam dt.',
                 x_label='Re z (-)', y_label='Im z (-)', x_min=-4.0, x_max=0.5, y_min=-4.0, y_max=4.0, width=640, height=560)


def real_axis_limits(name):
    """実軸と虚軸の限界（stability_limits.csv の 2 列。hi = 10）。"""
    table = STABILITY_TABLES[name]
    return st.real_limit(table, hi=10.0), st.imaginary_limit(table, hi=10.0)


def stepper_growth(name, lam, dt):
    """陽的な方法を 200 歩進めたときの |x|（der(x) = lam*x、lam < 0）と |R(z)|^200。"""
    table = STABILITY_TABLES[name]
    return st.fixed_step_growth(table, lam, dt, STEPPER_STEPS), st.amplification(table, complex(lam * dt, 0.0)) ** STEPPER_STEPS


# --- 5. 不連続（L1-7、L3-6、L3-9） ---------------------------------------------------------------------------------

THERMOSTAT_STEPS = (1.0, 2.0, 5.0, 10.0)      # 検出の格子の刻み s。L3-6 の記録は 1 s と 10 s


def heater_row(steps):
    """切替のある暖房（y = 0.5 で切る）を RK4 の固定刻みで。ジャンプが刻みの中に落ちる場合と、イベントの位置を探す場合の最大誤差。"""
    return {'steps': steps, 'dt': evt.T_END / steps, 'jump': evt.heater_fixed(steps, False), 'located': evt.heater_fixed(steps, True)}


def ball_row(dt):
    (e_naive, n_naive), (e_located, n_located) = evt.ball_fixed(dt, False), evt.ball_fixed(dt, True)
    return {'dt': dt, 'naive': e_naive, 'n_naive': n_naive, 'located': e_located, 'n_located': n_located}


def thermostat_switches(h):
    """10 章のサーモスタット（RoomControl、86400 s）の切替を、刻み h の格子の終わりで条件を見て探す。1 歩の中は厳密解。
    返り値は {'found': 見つけた時刻の並び, 'exact': 厳密な切替時刻の並び, 'delay': 遅れの並び（個数が合わないときは空）}。"""
    temp, heater, found = room.T0, True, []
    for i in range(round(room.STOP / h)):
        tss = room.steady(room.QMAX if heater else 0.0)
        temp = tss + (temp - tss) * math.exp(-h / room.TAU)
        t = (i + 1) * h
        if heater and temp > room.SETPOINT + room.BAND:
            heater = False
            found.append(t)
        elif not heater and temp < room.SETPOINT - room.BAND:
            heater = True
            found.append(t)
    exact = [seg[2] for seg in room.segments()[:-1]]
    delay = [a - b for a, b in zip(found, exact)] if len(found) == len(exact) else []
    return {'found': found, 'exact': exact, 'delay': delay}


def delay_chart(delay):
    return chart([{'name': 'delay of detection', 'x': list(range(1, len(delay) + 1)), 'y': delay, 'color': RED}],
                 title='Delay of the detected switch time', desc='Detected minus exact switch time against the switch number, for the chosen grid step.',
                 x_label='switch number (-)', y_label='delay (s)', y_min=0.0)


# --- 6. 連成（L3-7） -----------------------------------------------------------------------------------------------

COSIM_LABEL = {'jacobi-hold': 'Jacobi 型・保持', 'gs-hold': 'Gauss-Seidel 型・保持', 'jacobi-linear': 'Jacobi 型・1 次外挿',
               'gs-linear': 'Gauss-Seidel 型・外挿と補間', 'jacobi-euler': 'Jacobi 型・部品は Euler 1 回', 'gs-euler': 'Gauss-Seidel 型・部品は Euler 1 回'}


def cosim_error(scheme, h):
    """通信点の最大誤差 K。"""
    return cosim.run_explicit(scheme, round(cosim.T_END / h))


def cosim_implicit(mode, h):
    """反復（陰的な連成）の (最大誤差 K, 1 刻みの平均反復回数, 最大反復回数)。"""
    return cosim.run_implicit(mode, h)


def cosim_stability(scheme, ratio, h):
    """一歩の写像の spectral radius と lam*H（C2/C1 = ratio）。radius < 1 なら発散しない。"""
    c1 = cosim.C1
    c2 = ratio * c1
    return cosim.spectral_radius(cosim.step_matrix(scheme, h, c1, c2)), cosim.lam(c1, c2) * h


def cosim_chart(h):
    rows, _ = cosim.explicit_table()
    series = [{'name': s, 'x': [math.log10(r[0]) for r in rows], 'y': [math.log10(r[2][s]) for r in rows], 'color': c, 'dash': d}
              for s, c, d in zip(cosim.SCHEMES, (RED, AMBER, GREEN, BLUE), ('', '7 4', '2 3', '9 3 2 3'))]
    shown = [r for r in rows if r[0] == h]
    if shown:
        series.append({'name': 'chosen H (jacobi-hold)', 'x': [math.log10(h)], 'y': [math.log10(shown[0][2]['jacobi-hold'])], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title='Largest error against the communication step (log10 scale)',
                 desc='Chapter 25 two-part thermal system. log10 of the largest error at the communication points against log10 of the communication step H.',
                 x_label='log10 of H (s)', y_label='log10 of largest error (K)')
