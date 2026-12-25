"""空調・熱の掘り下げ資料のノートブック（dd_hvac_*.py）が共有する部品（S241）。marimo を import しない。

- 計算は src/Python/hvac/ の関数を呼ぶだけ。ここにあるのは、呼び出しの束ね・表の行・SVG の組み立て・CSV との照合。算法は書き写さない。
- 表示の道具（chart・csv_rows・fmt・色）は `_dd_solver.py` のものを使う。
- `compare_*` は、ページの既定の値で計算し直した結果を data/hvac-*/ の CSV と照合して (比べた件数, 一致しなかった行の名前) を返す。
  ノートが「ページの数字との照合」の節で呼び、core の tests/test_marimo_dd_hvac.py も同じ関数を assert する。
- CSV の書き方は 2 通り。生の浮動小数（repr）の CSV は相対 1e-9 で比べ、丸めて書いた CSV（psychro・pumpfan）は、ページの表と同じ書式の文字列で比べる。
- 物性は、湿り空気は psychro.py の式、R134a は data/hvac-refcycle-omc/ の表（omc の記録。ここでは読むだけで omc は動かさない）。
"""
import functools
import math
import sys

import _common as common
from _dd_solver import AMBER, BLUE, GREEN, RED, chart, csv_rows, fmt, pick  # noqa: F401

ROOT = common.ROOT
if str(ROOT / 'src/Python/hvac') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src/Python/hvac'))

import envelope as ev  # noqa: E402
import fig_hvac_envelope as fev  # noqa: E402  (ページの CSV を作るモジュール。定数と構造の一覧)
import fig_hvac_hx as fhx  # noqa: E402
import fig_hvac_psychro as fpsy  # noqa: E402
import fig_hvac_pumpfan as fpf  # noqa: E402
import fig_hvac_refcycle as frc  # noqa: E402
import fig_hvac_solar as fsl  # noqa: E402
import fig_hvac_vent as fvt  # noqa: E402
import hx  # noqa: E402
import psychro as P  # noqa: E402
import pumpfan as pf  # noqa: E402
import refcycle as rc  # noqa: E402
import solar as S  # noqa: E402
import vent  # noqa: E402

GREY = '#6b7785'
T0 = P.T0


def near(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(b))


def _flt(s):
    return None if s == '' else float(s)


def _tally(items):
    """[(名前, 一致したか)] → (件数, 一致しなかった名前の並び)。"""
    return len(items), [name for name, ok in items if not ok]


# --- 1. 湿り空気（L1-1・L1-2・L2-1・L3-1） -----------------------------------------------------------------------------

P_ATM = P.P_ATM


def state_row(t_c, phi, p=P_ATM):
    """乾球 t_c ℃・相対湿度 phi（0〜1）・全圧 p Pa の状態量。x は kg/kg(DA)、X は湿り空気 1 kg あたり、h は J/kg(DA)。"""
    T = t_c + T0
    x = P.x_from_phi(T, phi, p)
    tw, evals = P.t_wet_bulb(T, x, p)
    return {'t': t_c, 'phi': phi, 'p': p, 'p_ws': P.p_ws(T), 'x': x, 'X': P.X_from_x(x), 'h': P.enthalpy(T, x), 'dew': P.t_dew(x, p) - T0,
            'wb': tw - T0, 'wb_evals': evals, 'v': P.specific_volume(T, x, p), 'rho': P.density_moist(T, x, p)}


def coil_row(t_c, phi, adp_c, beta, p=P_ATM):
    """冷却コイル。入口 (t_c, phi)、装置露点 adp_c ℃、接触率 beta。熱量は kJ/kg(DA)。凝縮水が持ち去る分と、コイルの負荷を足す。"""
    T1 = t_c + T0
    x1 = P.x_from_phi(T1, phi, p)
    r = P.cool_dehumidify(T1, x1, adp_c + T0, beta, p)
    return {**r, 'T1': T1, 'x1': x1, 'x_adp': P.x_sat(adp_c + T0, p), 't2': r['T2'] - T0, 'dew_in': P.t_dew(x1, p) - T0,
            'coil_load': r['q_s'] + r['q_l'] - r['q_cond']}


def phi_after_cooling(t0_c, phi0, t_c, p=P_ATM):
    """t0_c ℃・phi0 の空気を、絶対湿度を変えずに t_c ℃ まで冷やしたときの相対湿度（0〜1。1 を超えるなら、その手前で結露している）。"""
    return P.phi_from_x(t_c + T0, P.x_from_phi(t0_c + T0, phi0, p), p)


def p_ws_at(t_c):
    """基準の飽和水蒸気圧（Pa）。t_c は ℃。"""
    return P.p_ws(t_c + T0)


def pressure_at(z):
    """標高 z m の気圧（ISA、Pa）。"""
    return P.pressure_at_altitude(z)


def formula_row(name, t_c):
    """近似式 name の、t_c ℃ での相対誤差（%）と、0 ℃ から max(t_c, 5) ℃ までの最大の相対誤差（%）とその温度、露点を逆算したときの誤差（K）。"""
    worst = P.max_rel_error(P.APPROX[name], 0.0, max(t_c, 5.0))
    return {'p_ws': p_ws_at(t_c), 'err': approx_error_pct(name, t_c), 'hi': max(t_c, 5.0), 'worst': worst[0] * 100.0, 'worst_at': worst[1], 'dew_err': P.dew_error_k(P.APPROX[name], t_c)}


def mix_row(t_out_c, phi_out, share_out, t_room_c, phi_room):
    """外気と室内空気の断熱混合（乾き空気の流量比 share_out : 1 - share_out）。"""
    xo, xr = P.x_from_phi(t_out_c + T0, phi_out), P.x_from_phi(t_room_c + T0, phi_room)
    T, x, fog = P.mix(share_out, t_out_c + T0, xo, 1.0 - share_out, t_room_c + T0, xr)
    return {'t': T - T0, 'x': x, 'x_sat': P.x_sat(T), 'fog': fog}


APPROX_NAMES = tuple(P.APPROX)


def approx_error_pct(name, t_c):
    return P.rel_error(P.APPROX[name], t_c) * 100.0


def approx_range_pct(name, lo, hi):
    return P.max_rel_error(P.APPROX[name], lo, hi)[0] * 100.0


def altitude_row(z, t_c=26.0, phi=0.5):
    p = P.pressure_at_altitude(z)
    T = t_c + T0
    x0, x = P.x_from_phi(T, phi), P.x_from_phi(T, phi, p)
    return {'z': z, 'p': p, 'x': x, 'x_change_pct': (x / x0 - 1.0) * 100.0, 'h': P.enthalpy(T, x), 'phi_same_x': P.phi_from_x(T, x0, p)}


def psy_chart(t_c, phi, p=P_ATM, extra=(), title='Humidity ratio against dry-bulb temperature'):
    """温度（0〜40 ℃）と絶対湿度の平面。飽和線、選んだ φ の線、状態の点、露点。extra は追加の系列。"""
    ts = [float(t) for t in range(0, 41)]
    x = P.x_from_phi(t_c + T0, phi, p)
    td = P.t_dew(x, p) - T0
    series = [{'name': 'saturation', 'x': ts, 'y': [P.x_from_phi(t + T0, 1.0, p) * 1000 for t in ts], 'color': BLUE},
              {'name': f'phi {phi * 100:.0f} %', 'x': ts, 'y': [P.x_from_phi(t + T0, phi, p) * 1000 for t in ts], 'color': GREEN, 'dash': '7 4'},
              {'name': 'cooling at constant x', 'x': [t_c, td], 'y': [x * 1000, x * 1000], 'color': RED, 'dash': '2 3'},
              {'name': 'state and dew point', 'x': [t_c, td], 'y': [x * 1000, x * 1000], 'color': RED, 'kind': 'scatter'}, *extra]
    return chart(series, title=title, desc='Lines of saturation and of the chosen relative humidity, the chosen state and its dew point on the temperature and humidity ratio plane.',
                 x_label='dry-bulb temperature (degC)', y_label='humidity ratio x (g per kg of dry air)', x_min=0, x_max=40, y_min=0)


def coil_extra(c, adp_c):
    """冷却コイルの線（入口から装置露点へ）と出口の点。psy_chart の extra に渡す。"""
    return [{'name': 'coil line to ADP', 'x': [c['T1'] - T0, adp_c], 'y': [c['x1'] * 1000, c['x_adp'] * 1000], 'color': AMBER},
            {'name': 'coil outlet', 'x': [c['t2']], 'y': [c['x2'] * 1000], 'color': AMBER, 'kind': 'scatter'}]


def compare_states():
    cols = (('p_ws_pa', lambda r: f"{r['p_ws']:.0f}"), ('x_g_per_kg', lambda r: f"{r['x'] * 1000:.2f}"), ('h_kj_per_kg_da', lambda r: f"{r['h'] / 1000:.2f}"),
            ('dew_degc', lambda r: f"{r['dew']:.2f}"), ('wetbulb_degc', lambda r: f"{r['wb']:.2f}"), ('v_m3_per_kg_da', lambda r: f"{r['v']:.4f}"),
            ('rho_kg_per_m3', lambda r: f"{r['rho']:.3f}"))
    items = []
    for c in csv_rows('hvac-psychro/states.csv'):
        r = state_row(float(c['t_degc']), float(c['phi_pct']) / 100.0)
        items += [(f"{c['t_degc']}/{c['phi_pct']} {col}", f(r) == c[col]) for col, f in cols]
    return _tally(items)


def compare_coil():
    items = []
    for c in csv_rows('hvac-psychro/coil.csv'):
        r = coil_row(32.0, 0.6, float(c['adp_degc']), 0.9)
        want = {'outlet_t_degc': f"{r['t2']:.2f}", 'outlet_x_g_per_kg': f"{r['x2'] * 1000:.2f}", 'outlet_phi_pct': f"{r['phi2'] * 100:.1f}",
                'q_sensible_kj_per_kg_da': f"{r['q_s'] / 1000:.2f}", 'q_latent_kj_per_kg_da': f"{r['q_l'] / 1000:.2f}", 'shr': f"{r['shr']:.3f}"}
        items += [(f"adp {c['adp_degc']} {k}", c[k] == v) for k, v in want.items()]
    return _tally(items)


def compare_approx():
    items = []
    for c in csv_rows('hvac-psychro/approx_errors.csv'):
        t = float(c['t_degc'])
        items.append((f'{t:g} p_ws', f'{P.p_ws(t + T0):.1f}' == c['p_ws_pa']))
        items += [(f'{t:g} {n}', f'{approx_error_pct(n, t):.2f}' == c[f'{n}_pct']) for n in APPROX_NAMES]
    for c in csv_rows('hvac-psychro/approx_range.csv'):
        lo, hi = (float(s) for s in c['range_degc'].split('〜'))
        items += [(f"{c['range_degc']} {n}", f'{approx_range_pct(n, lo, hi):.2f}' == c[f'{n}_max_pct']) for n in APPROX_NAMES]
    return _tally(items)


def compare_altitude():
    items = []
    for c in csv_rows('hvac-psychro/altitude.csv'):
        r = altitude_row(float(c['altitude_m']))
        want = {'p_kpa': f"{r['p'] / 1000:.2f}", 'x_g_per_kg_at_50pct': f"{r['x'] * 1000:.2f}", 'x_change_pct': f"{r['x_change_pct']:.1f}",
                'h_kj_per_kg_da': f"{r['h'] / 1000:.2f}", 'phi_pct_if_x_unchanged': f"{r['phi_same_x'] * 100:.1f}"}
        items += [(f"{c['altitude_m']} m {k}", c[k] == v) for k, v in want.items()]
    return _tally(items)


def wetbulb_evals(tol_k):
    """26 ℃・50 % の湿球温度を許容 tol_k K で求める評価回数（二分法、割線法）。"""
    T = 26.0 + T0
    x = P.x_from_phi(T, 0.5)
    return P.t_wet_bulb(T, x, tol=tol_k, method='bisection')[1], P.t_wet_bulb(T, x, tol=tol_k, method='secant')[1]


def compare_wetbulb():
    return _tally([(c['tolerance_k'], wetbulb_evals(float(c['tolerance_k'])) == (int(c['bisection_evaluations']), int(c['secant_evaluations'])))
                   for c in csv_rows('hvac-psychro/wetbulb_iterations.csv')])


# --- 2. 熱交換器（L1-3・L2-2） ---------------------------------------------------------------------------------------

UA_OPTIONS = fhx.UA_SWEEP
CELL_OPTIONS = fhx.CELLS
FRACTIONS = fhx.FRACTIONS
R_OPTIONS = fhx.R_SCAN


def exchanger_row(flow, ua, c_hot, c_cold, t_hi=fhx.T_HI, t_ci=fhx.T_CI):
    """ε-NTU の熱量・出口温度に、両端の温度差・対数平均（作れないときは None）・算術平均を足す。c_hot は math.inf でもよい。"""
    r = hx.exchanger(flow, ua, c_hot, c_cold, t_hi, t_ci)
    d1, d2 = hx.end_differences(flow, t_hi, t_ci, r['t_hot_out'], r['t_cold_out'])
    ok = d1 > 0.0 and d2 > 0.0      # UA が大きすぎると、丸めで端の差が 0 以下になり、対数平均が作れない（None）
    lm = hx.lmtd(d1, d2) if ok else None
    return {**r, 'd1': d1, 'd2': d2, 'lmtd': lm, 'amtd': hx.amtd(d1, d2), 'q_lmtd': None if lm is None else ua * lm}


def exchanger_flows(flow, ua, m_hot, m_cold, fixed_hot=False):
    """質量流量（kg/s、水、cp はページの 4180 J/(kg K)）から作った熱容量流量で exchanger_row。fixed_hot なら高温側は一定の温度（Cr = 0）。"""
    return exchanger_row(flow, ua, math.inf if fixed_hot else m_hot * fhx.CP, m_cold * fhx.CP)


def eps_limit(flow, cr):
    """NTU を十分大きくしたときの有効度（NTU = 1000）。"""
    return hx.eps(flow, 1000.0, cr)


def eps_chart(flow, cr_list, ntu_marker=None, marker_cr=None):
    ntus = [0.05 * i for i in range(0, 121)]
    colors = (RED, AMBER, GREEN, BLUE)
    series = [{'name': f'Cr {cr:g}', 'x': ntus, 'y': [hx.eps(flow, n, cr) for n in ntus], 'color': colors[i % 4], 'dash': ('', '7 4', '2 3', '9 3 2 3')[i % 4]}
              for i, cr in enumerate(cr_list)]
    if ntu_marker is not None:
        series.append({'name': 'chosen NTU', 'x': [ntu_marker], 'y': [hx.eps(flow, ntu_marker, marker_cr)], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title=f'Effectiveness against NTU ({flow} flow)', desc='Effectiveness of the chosen flow arrangement against NTU for several capacity ratios and the chosen point.',
                 x_label='NTU (-)', y_label='effectiveness (-)', x_min=0, x_max=6, y_min=0, y_max=1.0)


def coil_part_load(air, f, r=hx.R_NOMINAL):
    """ページの空気側・水側の組（air は 'a' か 'b'）と水流量の比 f。UA が水流量に従うときと、一定のときの熱量（W）と有効度。"""
    nom = hx.coil_nominal(fhx.EPS_NOM, fhx.T_W, fhx.T_A, fhx.M_W, fhx.AIR[air], r=r)
    q1 = hx.coil_duty(nom, 1.0, fhx.T_W, fhx.T_A, True)[0]
    qv, ev_, uav, _ = hx.coil_duty(nom, f, fhx.T_W, fhx.T_A, True)
    qc, ec, _, _ = hx.coil_duty(nom, f, fhx.T_W, fhx.T_A, False)
    return {'q_var': qv, 'q_const': qc, 'frac_var': qv / q1, 'frac_const': qc / q1, 'eps_var': ev_, 'eps_const': ec, 'ua_var': uav, 'q1': q1}


def part_load_chart(air, r=hx.R_NOMINAL, f_marker=None):
    fs = [0.05 * i for i in range(1, 21)]
    rows = [coil_part_load(air, f, r) for f in fs]
    series = [{'name': 'UA constant', 'x': fs, 'y': [x['frac_const'] for x in rows], 'color': BLUE, 'dash': '7 4'},
              {'name': 'UA follows the flows', 'x': fs, 'y': [x['frac_var'] for x in rows], 'color': RED},
              {'name': 'water flow fraction (reference)', 'x': fs, 'y': fs, 'color': GREY, 'dash': '2 3'}]
    if f_marker is not None:
        series.append({'name': 'chosen flow', 'x': [f_marker], 'y': [coil_part_load(air, f_marker, r)['frac_var']], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title='Heat duty against the water flow of an air coil', desc='Heat duty divided by the nominal duty against the water flow fraction, with UA constant and with UA following the flows.',
                 x_label='water flow / nominal (-)', y_label='duty / nominal duty (-)', x_min=0, x_max=1.0, y_min=0, y_max=1.05)


def cells_row(n):
    """N 個のセルに切った熱交換器の熱量と、解析解（ε-NTU）に対する相対誤差（向流・並流）。"""
    out = {}
    for flow in ('counter', 'parallel'):
        ref = hx.exchanger(flow, fhx.UA, fhx.C_H, fhx.C_C, fhx.T_HI, fhx.T_CI)['q']
        q = hx.discretized_q(flow, n, fhx.UA, fhx.C_H, fhx.C_C, fhx.T_HI, fhx.T_CI)
        out[flow] = {'q': q, 'err': (q - ref) / ref}
    return out


def compare_main():
    items = []
    for c in csv_rows('hvac-hx/l13_main.csv'):
        r = exchanger_row(c['flow'], fhx.UA, fhx.C_H, fhx.C_C)
        want = {'eps': r['eps'], 'q_w': r['q'], 't_hot_out_k': r['t_hot_out'], 't_cold_out_k': r['t_cold_out'], 'd1_k': r['d1'], 'd2_k': r['d2'], 'lmtd_k': r['lmtd'], 'amtd_k': r['amtd']}
        items += [(f"{c['flow']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    return _tally(items)


def compare_ua_sweep():
    items = []
    for c in csv_rows('hvac-hx/l13_ua_sweep.csv'):
        ua = float(c['ua_w_per_k'])
        qc = exchanger_row('counter', ua, fhx.C_H, fhx.C_C)['q']
        qp = exchanger_row('parallel', ua, fhx.C_H, fhx.C_C)['q']
        want = {'q_counter_w': qc, 'q_parallel_w': qp, 'ratio': qc / qp, 'q_cr0_counter_w': exchanger_row('counter', ua, math.inf, fhx.C_C)['q'],
                'q_cr0_parallel_w': exchanger_row('parallel', ua, math.inf, fhx.C_C)['q']}
        items += [(f'UA {ua:g} {k}', near(float(c[k]), v)) for k, v in want.items()]
    return _tally(items)


def compare_eps_ntu():
    items = []
    for c in csv_rows('hvac-hx/l22_eps_ntu.csv'):
        ntu = float(c['ntu'])
        for col in c:
            if col != 'ntu':
                flow, cr = col.split('_cr')
                items.append((f'{ntu:g} {col}', near(float(c[col]), hx.eps(flow, ntu, float(cr)))))
    return _tally(items)


def compare_part_load():
    items = []
    for c in csv_rows('hvac-hx/l22_part_load.csv'):
        r = coil_part_load(c['air'], float(c['water_flow_fraction']))
        want = {'q_ua_const_w': r['q_const'], 'q_ua_follows_w': r['q_var'], 'fraction_const': r['frac_const'], 'fraction_follows': r['frac_var'],
                'eps_const': r['eps_const'], 'eps_follows': r['eps_var'], 'ua_follows_w_per_k': r['ua_var']}
        items += [(f"{c['air']} {c['water_flow_fraction']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-hx/l22_water_share.csv'):
        r = coil_part_load('a', 0.5, float(c['r_nominal']))
        items += [(f"R {c['r_nominal']} const", near(float(c['fraction_const_at_half']), r['frac_const'])),
                  (f"R {c['r_nominal']} follows", near(float(c['fraction_follows_at_half']), r['frac_var']))]
    return _tally(items)


def compare_cells():
    items = []
    for c in csv_rows('hvac-hx/l22_cells.csv'):
        r = cells_row(int(c['n_cells']))
        items += [(f"N {c['n_cells']} counter", near(float(c['q_counter_w']), r['counter']['q'])), (f"N {c['n_cells']} parallel", near(float(c['q_parallel_w']), r['parallel']['q'])),
                  (f"N {c['n_cells']} err", near(float(c['err_counter']), r['counter']['err']) and near(float(c['err_parallel']), r['parallel']['err']))]
    return _tally(items)


# --- 3. ポンプ・ファン（L1-4・L2-3・L3-2） ---------------------------------------------------------------------------

CONFIGS = {'single': (1, 1), '2 parallel': (2, 1), '2 series': (1, 2)}
V_DESIGN = fpf.V_DESIGN


def head_m(dp):
    return dp / (pf.RHO * pf.G)


def pump_point(hs, r=1.0, config='single', kind='const'):
    n_par, n_ser = CONFIGS[config]
    o = pf.op_point(pf.sys_pipe(hs), r, n_par, n_ser, kind)
    base_v = pf.op_point(pf.sys_pipe(hs))['V']
    return {**o, 'v_l_s': o['V'] * 1000.0, 'ratio': o['V'] / base_v}


def pump_chart(hs, r, config):
    n_par, n_ser = CONFIGS[config]
    vs = [0.0005 * i for i in range(0, 45)]
    o = pump_point(hs, r, config)
    series = [{'name': 'pump curve (full speed, one pump)', 'x': [v * 1000 for v in vs], 'y': [pf.H0(v) for v in vs], 'color': GREY, 'dash': '2 3'},
              {'name': 'pump curve (chosen)', 'x': [v * 1000 for v in vs], 'y': [pf.pump_dp(v, r, n_par, n_ser) / (pf.RHO * pf.G) for v in vs], 'color': BLUE},
              {'name': 'system: pipe + static head', 'x': [v * 1000 for v in vs], 'y': [head_m(pf.sys_pipe(hs)(v)) for v in vs], 'color': RED, 'dash': '7 4'},
              {'name': 'operating point', 'x': [o['v_l_s']], 'y': [head_m(o['dp'])], 'kind': 'scatter', 'color': '#000000'}]
    return chart(series, title='Pump curve and system curve', desc='Head against flow of the pump curve at full speed and at the chosen speed and arrangement, the system curve, and the operating point.',
                 x_label='flow (L/s)', y_label='head (m)', x_min=0, y_min=0)


def affinity_row(static_fraction, r):
    """静揚程の割合 static_fraction（設計点の揚程のうち）の系統で、回転数 r のときの流量比・動力比（全速に対して）。r³ と、遮断の回転数。"""
    system, _ = pf.design_system(static_fraction, V_DESIGN)
    base = pf.op_point(system, 1.0)
    o = pf.op_point(system, r)
    return {'v_ratio': o['V'] / base['V'], 'p_ratio': o['P'] / base['P'], 'cube': r ** 3, 'cutoff': pf.cutoff_speed(system)}


def part_load_row(kind, static_fraction, flow_fraction):
    pl = pf.part_load(static_fraction, V_DESIGN, flow_fraction, kind)
    full = pl['full']['P']
    return {'r': pl['r'], 'speed': pl['speed']['P'] / full, 'throttle': pl['throttle']['P'] / full, 'cube': flow_fraction ** 3}


def fan_row(rho, fixed_pa):
    k = 300.0 / (pf.RHO_AIR * 1.0)
    return pf.fan_op(k, fixed_pa, rho)


def compare_operating_point():
    pipe0, pipe5 = pf.sys_pipe(0.0), pf.sys_pipe(5.0)
    items = []
    for i, c in enumerate(csv_rows('hvac-pumpfan/operating_point.csv')):
        v = 0.0005 * i
        items.append((c['flow_l_s'], (f'{v * 1000:.1f}', f'{pf.H0(v):.3f}', f'{head_m(pipe0(v)):.3f}', f'{head_m(pipe5(v)):.3f}')
                      == (c['flow_l_s'], c['pump_head_m'], c['system_head_m_hs0'], c['system_head_m_hs5'])))
    for c in csv_rows('hvac-pumpfan/parallel_series.csv'):
        o = pump_point(float(c['static_head_m']), 1.0, c['configuration'])
        items.append((f"hs {c['static_head_m']} {c['configuration']}", (f"{o['v_l_s']:.2f}", f"{o['head']:.2f}", f"{o['ratio']:.3f}")
                      == (c['flow_l_s'], c['pump_head_m'], c['flow_ratio_to_single'])))
    return _tally(items)


def compare_affinity():
    items = []
    for c in csv_rows('hvac-pumpfan/affinity.csv'):
        r = float(c['speed_ratio'])
        if c['static_fraction'] == 'pipe':
            pipe = pf.sys_pipe(0.0)
            base, o = pf.op_point(pipe), pf.op_point(pipe, r)
            got = (o['V'] / base['V'], o['P'] / base['P'], r ** 3)
        else:
            a = affinity_row(float(c['static_fraction']), r)
            got = (a['v_ratio'], a['p_ratio'], a['cube'])
        items.append((f"{c['static_fraction']} r {c['speed_ratio']}", tuple(f'{x:.4f}' for x in got) == (c['flow_ratio'], c['power_ratio'], c['speed_ratio_cubed'])))
    return _tally(items)


def compare_part_load_pump():
    items = []
    for c in csv_rows('hvac-pumpfan/part_load.csv'):
        r = part_load_row(c['efficiency'], float(c['static_fraction']), float(c['flow_fraction']))
        items.append((f"{c['efficiency']} {c['static_fraction']} {c['flow_fraction']}",
                      (f"{r['r']:.3f}", f"{r['speed']:.4f}", f"{r['throttle']:.4f}", f"{r['cube']:.4f}")
                      == (c['speed_ratio'], c['speed_control_power_ratio'], c['throttle_power_ratio'], c['flow_fraction_cubed'])))
    return _tally(items)


def compare_fan():
    items = []
    for c in csv_rows('hvac-pumpfan/fan_density.csv'):
        o = fan_row(float(c['density_kg_m3']), float(c['fixed_pa']))
        items.append((f"{c['density_kg_m3']} {c['fixed_pa']}", (f"{o['V']:.4f}", f"{o['dp']:.2f}") == (c['flow_m3_s'], c['static_pressure_pa'])))
    return _tally(items)


# --- 4. 壁体と熱伝達（L1-6・L2-12・L2-13） -----------------------------------------------------------------------------

CELLS_PER_LAYER = fev.CELLS
PERIODS = fev.PERIODS
CONSTRUCTIONS = fev.constructions()


def wall_row(order, d_ins, d_conc=0.15, d_gyp=0.0125, t_out=fev.T_OUT, t_in=fev.T_IN):
    """3 層の壁（屋外側から）の熱抵抗・熱貫流率・単位面積の熱容量・定常の温度の並び（K）。order は 'inside'（断熱が室内側）か 'outside'。"""
    layers = ev.wall(order, d_ins, d_conc, d_gyp)
    return {'layers': layers, 'r': [ev.r_layer(x) for x in layers], 'r_total': ev.r_total(layers), 'u': ev.u_value(layers), 'capacity': ev.areal_capacity(layers),
            'profile': ev.profile(layers, t_out, t_in), 'dew': P.t_dew(P.x_from_phi(t_in, 0.5))}


WALL_POINTS = ('outdoor air', 'outer surface', 'interface 1', 'interface 2', 'inner surface', 'room air')


def profile_chart(row_in, row_out):
    xs = list(range(len(WALL_POINTS)))
    series = [{'name': 'insulation on the room side', 'x': xs, 'y': [t - T0 for t in row_in['profile']], 'color': RED},
              {'name': 'insulation on the outdoor side', 'x': xs, 'y': [t - T0 for t in row_out['profile']], 'color': BLUE, 'dash': '7 4'},
              {'name': 'dew point of the room air', 'x': [0, 5], 'y': [row_in['dew'] - T0] * 2, 'color': GREY, 'dash': '2 3'}]
    return chart(series, title='Steady temperatures through the wall (0 = outdoor air, 5 = room air)',
                 desc='Temperatures at outdoor air, outer surface, two interfaces, inner surface and room air for the two layer orders, and the dew point of the room air.',
                 x_label='position (0 outdoor air ... 5 room air)', y_label='temperature (degC)')


def dynamic_row(order, period, m, d_ins=0.05):
    """厚さ d_ins の断熱をもつ壁の、周期 period の変動に対する減衰率（|q|/U）と遅れ（時間）。解析解（2×2 の伝達行列）と、各層 m セルの RC 近似。"""
    om = 2 * math.pi / period
    w = ev.wall(order, d_ins)
    u = ev.u_value(w)
    qx = ev.exact_response(w, om)[0]
    lag_x = ev.lag_hours_continued(lambda o: ev.exact_response(w, o)[0], period)
    q = ev.rc_response(w, m, om)[0]
    lag = ev.lag_hours_continued(lambda o: ev.rc_response(w, m, o)[0], period)
    return {'dec_exact': ev.decrement(qx, u), 'lag_exact': lag_x, 'dec': ev.decrement(q, u), 'lag': lag, 'e_dec': abs(q) / abs(qx) - 1.0, 'e_lag_min': (lag - lag_x) * 60.0}


def radiation_row(dt, eps=fev.EPS_WALL, t_ref=fev.T_REF):
    """室温 t_ref の室内に、dt K 高い表面（放射率 eps）。厳密な放射の熱伝達率と、平均温度・室温で線形化した値と、その相対誤差。"""
    ts = t_ref + dt
    exact = ev.h_rad_exact(eps, ts, t_ref)
    lin_m, lin_r = ev.h_rad_lin(eps, 0.5 * (ts + t_ref)), ev.h_rad_lin(eps, t_ref)
    return {'exact': exact, 'lin_m': lin_m, 'lin_r': lin_r, 'err_m': lin_m / exact - 1.0, 'err_r': lin_r / exact - 1.0}


def surface_row(key, eps, t_in=fev.T_IN, t_out=fev.T_OUT):
    """構造 key（wall・bare・window）の内表面の温度（℃）・総合の熱伝達率・U を、3 つの置き方（標準 1/Rsi・対流 3 W/(m²K) 固定・自然対流）で。"""
    rr = ev.r_total(CONSTRUCTIONS[key]) - ev.RSI
    out = {}
    for mode in ('standard', 'fixed', 'natural'):
        ts, h, u = ev.inner_surface(rr, t_in, t_out, eps, mode)
        out[mode] = {'t_si': ts - T0, 'h': h, 'u': u}
    return out


def compare_wall_static():
    items = []
    wall_in, wall_out = wall_row('inside', 0.05), wall_row('outside', 0.05)
    for c, lay, r in zip(csv_rows('hvac-envelope/l16_layers.csv'), wall_in['layers'], wall_in['r']):
        items += [(f"{c['layer']} d", near(float(c['thickness_m']), lay['d'])), (f"{c['layer']} k", near(float(c['k_w_per_m_k']), lay['k'])), (f"{c['layer']} r", near(float(c['r_m2k_per_w']), r))]
    bare_u = ev.u_value(CONSTRUCTIONS['bare'])
    for c in csv_rows('hvac-envelope/l16_thickness.csv'):
        d = float(c['insulation_m'])
        u = wall_row('inside', d)['u']
        items += [(f'{d:g} u', near(float(c['u_w_per_m2k']), u)), (f'{d:g} ratio', near(float(c['ratio_to_no_insulation']), u / bare_u))]
    for c, a, b in zip(csv_rows('hvac-envelope/l16_profile.csv'), wall_in['profile'], wall_out['profile']):
        items += [(f"{c['position']} inside", near(float(c['insulation_inside_k']), a)), (f"{c['position']} outside", near(float(c['insulation_outside_k']), b))]
    for c in csv_rows('hvac-envelope/l16_envelope_g.csv'):
        u = ev.u_value(CONSTRUCTIONS[c['part']])
        items += [(f"{c['part']} u", near(float(c['u_w_per_m2k']), u)), (f"{c['part']} ua", near(float(c['ua_w_per_k']), float(c['area_m2']) * u))]
    return _tally(items)


def compare_position():
    items = []
    for c in csv_rows('hvac-envelope/l212_position.csv'):
        p = float(c['period_s'])
        for order in ('inside', 'outside'):
            r = dynamic_row(order, p, 1)
            items += [(f'{p:g} {order} dec', near(float(c[f'decrement_{order}']), r['dec_exact'])), (f'{p:g} {order} lag', near(float(c[f'lag_h_{order}']), r['lag_exact']))]
    return _tally(items)


def compare_convergence():
    items = []
    for c in csv_rows('hvac-envelope/l212_convergence_24h.csv'):
        r = dynamic_row('inside', 86400.0, int(c['cells_per_layer']))
        items += [(f"m {c['cells_per_layer']} dec", near(float(c['decrement']), r['dec'])), (f"m {c['cells_per_layer']} lag", near(float(c['lag_h']), r['lag'])),
                  (f"m {c['cells_per_layer']} err", near(float(c['rel_err_decrement']), r['e_dec']))]
    return _tally(items)


def compare_radiation():
    items = []
    for c in csv_rows('hvac-envelope/l213_radiation.csv'):
        r = radiation_row(float(c['delta_t_k']))
        items += [(f"dT {c['delta_t_k']} {col}", near(float(c[col]), r[key])) for col, key in (('h_exact', 'exact'), ('h_linear_mean_t', 'lin_m'), ('rel_err_mean_t', 'err_m'), ('rel_err_room_t', 'err_r'))]
    return _tally(items)


def compare_surface():
    items = []
    keys = {'wall': 'wall', 'bare': 'bare', 'window': 'window', 'window_lowe': 'window'}
    for c in csv_rows('hvac-envelope/l213_surface.csv'):
        r = surface_row(keys[c['construction']], float(c['eps']))
        want = {'u_standard': r['standard']['u'], 'u_fixed_hc3': r['fixed']['u'], 'u_natural': r['natural']['u'], 'tsi_standard_c': r['standard']['t_si'],
                'tsi_natural_c': r['natural']['t_si'], 'h_natural': r['natural']['h']}
        items += [(f"{c['construction']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    return _tally(items)


# --- 5. 冷凍サイクル（L1-5・L2-8・L3-4） -----------------------------------------------------------------------------

CASES = rc.cases()
TE_BASE, TC_BASE = frc.TE, frc.TC
TE_LIST = tuple(sorted({round(r['Te'] - T0, 2) for r in rc.group(CASES, 1)}))
TC_LIST = tuple(sorted({round(r['Tc'] - T0, 2) for r in rc.group(CASES, 2)}))
ETA_LIST = tuple(sorted({r['eta'] for r in rc.group(CASES, 3)}))
DT_LIST = frc.DTS


def cycle_row(c, h2s='h2s'):
    """表の 1 行 c（omc の記録）から、熱量・仕事・COP・カルノー COP・その比。熱量は J/kg、温度は ℃。"""
    b = rc.balance(c, h2s)
    cc, ch = rc.carnot_cool(c['Te'], c['Tc']), rc.carnot_heat(c['Te'], c['Tc'])
    return {**b, 'carnot_c': cc, 'carnot_h': ch, 'ratio_c': b['cop_c'] / cc, 'ratio_h': b['cop_h'] / ch, 'te': c['Te'] - T0, 'tc': c['Tc'] - T0, 'pe': c['pe'], 'pc': c['pc'],
            't1': c['T1'] - T0, 't2': c['T2'] - T0, 't3': c['T3'] - T0, 'h1': c['h1'], 'h3': c['h3'], 'h4': c['h4'], 'x4': c['x4'], 'd1': c['d1']}


def pick_case(g, **where):
    return rc.one(CASES, g, **{k: (v + T0 if k in ('Te', 'Tc') else v) for k, v in where.items()})


def waterfall(eta):
    """Te = 0 ℃・Tc = 40 ℃ で、カルノー COP → 膨張弁を膨張機に替えた理想サイクル → 理想サイクル（η = 1）→ 圧縮機効率 η の実サイクルの冷却 COP。"""
    base = rc.one(CASES, 0)
    cx = rc.expander_cop(base, base['Te'], base['Tc'])[0]
    return {'carnot': rc.carnot_cool(base['Te'], base['Tc']), 'expander': cx, 'ideal': rc.balance(base)['cop_c'], 'real': rc.balance(rc.one(CASES, 3, eta=eta))['cop_c']}


def superheat_row(d_k, eta=1.0):
    """蒸発器の中の過熱 d_k K（Te = 0 ℃・Tc = 40 ℃）。吸込配管で受けた過熱を冷却に数えない場合の COP も。"""
    sh0 = rc.one(CASES, 4, Te=frc.TE, Tc=frc.TC, dTsh=0.0, eta=eta)
    c = rc.one(CASES, 4, Te=frc.TE, Tc=frc.TC, dTsh=d_k, eta=eta)
    b0, b = rc.balance(sh0), rc.balance(c)
    useless = rc.useless_superheat_cop(sh0, c)
    return {'q_e': b['q_e'], 'cop': b['cop_c'], 'cop_change': b['cop_c'] / b0['cop_c'] - 1.0, 'vol': b['vol'], 'vol_change': b['vol'] / b0['vol'] - 1.0, 't2': c['T2'] - T0,
            'useless': useless, 'useless_change': useless / b0['cop_c'] - 1.0}


def subcool_row(d_k, eta=1.0):
    s0 = rc.one(CASES, 5, Te=frc.TE, Tc=frc.TC, dTsc=0.0, eta=eta)
    c = rc.one(CASES, 5, Te=frc.TE, Tc=frc.TC, dTsc=d_k, eta=eta)
    b0, b = rc.balance(s0), rc.balance(c)
    return {'x4': c['x4'], 'q_e': b['q_e'], 'cop': b['cop_c'], 'cop_change': b['cop_c'] / b0['cop_c'] - 1.0, 'cop_h': b['cop_h'], 'cop_h_change': b['cop_h'] / b0['cop_h'] - 1.0}


def isentropic_row(te_c):
    """MSL の isentropicEnthalpy を使った COP と、エントロピーの二分法の COP（表の Te の行、Tc = 40 ℃）。"""
    c = pick_case(1, Te=te_c)
    good, bad = rc.balance(c), rc.balance(c, 'h2s_msl')
    return {'ds_msl': c['ds_msl'], 'dh': (c['h2s_msl'] - c['h2s']) / 1000.0, 'cop_msl': bad['cop_c'], 'cop_bis': good['cop_c'], 'over': bad['cop_c'] / good['cop_c'] - 1.0}


def sweep_chart(rows_by, key, x_label, x_name):
    xs = [r[x_name] for r in rows_by]
    series = [{'name': 'ideal cycle', 'x': xs, 'y': [r['cop_c'] for r in rows_by], 'color': RED}, {'name': 'Carnot', 'x': xs, 'y': [r['carnot_c'] for r in rows_by], 'color': BLUE, 'dash': '7 4'}]
    return chart(series, title='Cooling COP against ' + key, desc='Cooling COP of the R134a cycle from the omc table and of the Carnot cycle for the same two temperatures.',
                 x_label=x_label, y_label='cooling COP (-)', y_min=0)


def compare_cop_sweeps():
    items = []
    for name, g, key, col, cols in (('cop_te.csv', 1, 'Te', 'te_degc', ('pe_kpa', 'cop_cool', 'carnot_cool', 'ratio', 'cop_heat', 'carnot_heat')),
                                    ('cop_tc.csv', 2, 'Tc', 'tc_degc', ('pc_kpa', 'cop_cool', 'carnot_cool', 'ratio', 'cop_heat', 'carnot_heat'))):
        for c in csv_rows('hvac-refcycle/' + name):
            r = cycle_row(pick_case(g, **{key: float(c[col])}))
            p = r['pe'] if g == 1 else r['pc']
            want = (p / 1000, r['cop_c'], r['carnot_c'], r['ratio_c'], r['cop_h'], r['carnot_h'])
            items += [(f'{name} {c[col]} {k}', near(float(c[k]), v)) for k, v in zip(cols, want)]
    return _tally(items)


def compare_eta_and_losses():
    items = []
    for c in csv_rows('hvac-refcycle/eta.csv'):
        r = cycle_row(rc.one(CASES, 3, eta=float(c['eta'])))
        want = {'cop_cool': r['cop_c'], 'cop_heat': r['cop_h'], 't2_degc': r['t2'], 'work_kj_per_kg': r['w'] / 1000, 'cop_cool_over_eta': r['cop_c'] / float(c['eta'])}
        items += [(f"eta {c['eta']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-refcycle/superheat.csv'):
        r = superheat_row(float(c['superheat_k']))
        want = {'q_evap_kj_per_kg': r['q_e'] / 1000, 'cop_cool': r['cop'], 'cop_change': r['cop_change'], 'vol_capacity_kj_per_m3': r['vol'] / 1000, 'vol_change': r['vol_change'],
                't2_degc': r['t2'], 'cop_cool_suction_line': r['useless'], 'suction_line_change': r['useless_change']}
        items += [(f"sh {c['superheat_k']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-refcycle/subcool.csv'):
        r = subcool_row(float(c['subcooling_k']))
        want = {'quality_after_valve': r['x4'], 'q_evap_kj_per_kg': r['q_e'] / 1000, 'cop_cool': r['cop'], 'cop_cool_change': r['cop_change'], 'cop_heat': r['cop_h'], 'cop_heat_change': r['cop_h_change']}
        items += [(f"sc {c['subcooling_k']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-refcycle/expander.csv'):
        base = next(r for r in CASES if r['g'] in (0, 1, 2) and near(r['Te'], float(c['te_degc']) + T0, 1e-6) and near(r['Tc'], float(c['tc_degc']) + T0, 1e-6))
        cx = rc.expander_cop(base, base['Te'], base['Tc'])[0]
        ideal, carnot = rc.balance(base)['cop_c'], rc.carnot_cool(base['Te'], base['Tc'])
        want = {'cop_cool_ideal': ideal, 'cop_cool_with_expander': cx, 'cop_cool_carnot': carnot, 'gap_closed': (cx - ideal) / (carnot - ideal)}
        items += [(f"exp {c['te_degc']}/{c['tc_degc']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    return _tally(items)


def compare_isentropic():
    items = []
    for c in csv_rows('hvac-refcycle/isentropic.csv'):
        r = isentropic_row(float(c['te_degc']))
        got = (f"{r['ds_msl']:.2f}", f"{r['dh']:.2f}", f"{r['cop_msl']:.3f}", f"{r['cop_bis']:.3f}", f"{r['over'] * 100:+.1f}")
        items.append((c['te_degc'], got == (c['ds_msl_j_per_kgk'], c['h2s_error_kj_per_kg'], c['cop_msl'], c['cop_bisection'], c['cop_error'])))
    return _tally(items)


# --- 6. 換気（L2-15・L2-16） -----------------------------------------------------------------------------------------

VOLUME, PEOPLE = fvt.VOLUME, fvt.PEOPLE
ACH_LIST = fvt.ACH_LIST


def co2_row(ach, people=PEOPLE, volume=VOLUME, c0=420.0):
    """換気回数 ach /h・在室 people 人・容積 volume m³ の CO2（ppm）。定常値、1000 ppm に着くまでの時間（h。着かないなら None）、1 h 後・8 h 後。"""
    q = vent.flow_from_ach(ach, volume)
    gen = people * vent.G_PERSON
    t1000 = vent.co2_time_to(1000.0, c0, q, volume, gen)
    return {'q_m3_h': q * 3600.0, 'css': vent.co2_steady(q, gen), 'tau': 1.0 / ach, 't1000': None if t1000 is None else t1000 / 3600.0,
            'c1': vent.co2_at(3600.0, c0, q, volume, gen), 'c8': vent.co2_at(8 * 3600.0, c0, q, volume, gen)}


def co2_chart(ach, people, volume, hours=12):
    q, gen = vent.flow_from_ach(ach, volume), people * vent.G_PERSON
    ts = [0.25 * i for i in range(0, hours * 4 + 1)]
    css = vent.co2_steady(q, gen)
    series = [{'name': 'CO2', 'x': ts, 'y': [vent.co2_at(t * 3600.0, 420.0, q, volume, gen) for t in ts], 'color': RED},
              {'name': 'steady value', 'x': [0.0, float(hours)], 'y': [css, css], 'color': BLUE, 'dash': '7 4'},
              {'name': '1000 ppm', 'x': [0.0, float(hours)], 'y': [1000.0, 1000.0], 'color': GREY, 'dash': '2 3'}]
    return chart(series, title='CO2 of one room after the occupants arrive', desc='CO2 concentration against time from the outdoor value, the steady value and the 1000 ppm line.',
                 x_label='time (h)', y_label='CO2 (ppm)', x_min=0, x_max=float(hours), y_min=0)


def ventilation_load_row(ach, volume=VOLUME):
    """換気の熱損失係数（W/K、0 ℃・乾き空気）と、外皮の G に対する割合。"""
    g_env = vent.envelope_g()
    gv = vent.vol_heat_capacity(273.15, 0.0) * vent.flow_from_ach(ach, volume)
    return {'g_env': g_env, 'q_m3_h': vent.flow_from_ach(ach, volume) * 3600.0, 'gv': gv, 'share': gv / (g_env + gv), 'winter': gv * 20.0}


def stack_row(n50, n_exp, dt_k, height, low_over_up=1.0, volume=VOLUME):
    """1 室の煙突効果（風なし）。n50 は 50 Pa での換気回数、n_exp は漏れの指数、dt_k は室内外の温度差、height は上下の漏れの高さの差、low_over_up は下の漏れ ÷ 上の漏れ。"""
    c = vent.leak_coefficient(n50, volume, n_exp)
    q, zn, dp0 = vent.one_zone_stack(c * low_over_up, c, height, 273.15 + dt_k, 273.15, n_exp)
    return {'c': c, 'ach': q * 3600.0 / volume, 'zn': zn, 'dp0': dp0, 'dp_stack': vent.stack_dp(height, 273.15 + dt_k, 273.15), 'ratio': n50 / (q * 3600.0 / volume)}


def two_room_row(g12):
    """壁の熱コンダクタンス g12 W/K でつながった 2 室（ページの C・G）の、長い時定数と短い時定数（h）。"""
    l1, l2 = vent.eig2(vent.two_room_matrix(fvt.C1, fvt.C2, fvt.G1O, fvt.G2O, g12))
    return {'tau_long': -1.0 / l1 / 3600.0, 'tau_short': -1.0 / l2 / 3600.0}


G12_OPTIONS = tuple(fvt.partition_g12()[1] if x is None else x for x in fvt.G12_LIST)


def compare_co2_and_loads():
    items = []
    for c in csv_rows('hvac-vent/l215_co2.csv'):
        r = co2_row(float(c['ach_per_h']))
        want = {'css_ppm': r['css'], 'tau_h': r['tau'], 'c_1h_ppm': r['c1'], 'c_8h_ppm': r['c8']}
        items += [(f"ach {c['ach_per_h']} {k}", near(float(c[k]), v)) for k, v in want.items()]
        items.append((f"ach {c['ach_per_h']} t1000", (r['t1000'] is None and c['time_to_1000ppm_h'] == '') or (r['t1000'] is not None and c['time_to_1000ppm_h'] != '' and near(float(c['time_to_1000ppm_h']), r['t1000']))))
    for c in csv_rows('hvac-vent/l215_loads.csv'):
        r = ventilation_load_row(float(c['ach_per_h']))
        want = {'flow_m3_per_h': r['q_m3_h'], 'g_vent_w_per_k': r['gv'], 'share_of_total_g': r['share'], 'winter_load_w_20k': r['winter']}
        items += [(f"load {c['ach_per_h']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    return _tally(items)


def compare_stack_and_rooms():
    items = []
    for c in csv_rows('hvac-vent/l215_infiltration.csv'):
        r = stack_row(5.0, float(c['exponent']), 20.0, 3.0)
        want = {'c_m3_per_s_pa_n': r['c'], 'ach_natural_dT20': r['ach'], 'ach50_over_natural': r['ratio']}
        items += [(f"n {c['exponent']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-vent/l216_eigen.csv'):
        r = two_room_row(float(c['g12_w_per_k']))
        items += [(f"g12 {c['g12_w_per_k']} long", near(float(c['tau_long_h']), r['tau_long'])), (f"g12 {c['g12_w_per_k']} short", near(float(c['tau_short_h']), r['tau_short']))]
    return _tally(items)


# --- 7. 日射と窓（L1-7・L1-8・L2-14） --------------------------------------------------------------------------------

LAT, LON, TZ, YEAR = fsl.LAT, fsl.LON, fsl.TZ, fsl.YEAR
SURFACES = fsl.SURFACES
DATES = fsl.DATES
MONTH_DAYS = fsl.MONTH_DAYS
BEAM_1000 = lambda alt: 1000.0   # noqa: E731  ページの「幾何だけ」（法線面日射量 1000 W/m² 一定）


def sun_day(lat, lon, month, day):
    """その日の赤緯（度）・均時差（分）・日長（h）・南中高度（度）。時刻は地方平均正午（ページの day_dec_eot）。"""
    dec, eot = S.day_dec_eot(YEAR, month, day, lon)
    return {'dec': dec, 'eot': eot, 'length': S.day_length(lat, dec), 'alt_noon': S.altitude_azimuth(lat, dec, 0.0)[0]}


def surface_day(lat, lon, month, day, tilt, az, step_min=1.0):
    """面（傾き tilt 度、方位 az 度。南 0・西 +90・東 -90・北 180）の、南中の入射角の余弦・日の当たる時間（h）・1 日の直達（法線面 1000 W/m² 一定、Wh/m²）。"""
    dec = S.day_dec_eot(YEAR, month, day, lon)[0]
    return {'cos_noon': S.cos_incidence(S.sun_vector(lat, dec, 0.0), tilt, az), 'hours': S.sunlit_hours(lat, dec, tilt, az, step_min),
            'wh': S.daily_integral(lat, dec, tilt, az, BEAM_1000, step_min)}


def altitude_curve(lat, lon, month, day):
    """標準時 5〜19 時の太陽高度（度）。(時刻の並び, 高度の並び) の昼間の部分だけ。"""
    hs = [5.0 + 0.25 * i for i in range(0, 57)]
    alts = [S.sun_at(lat, lon, TZ, YEAR, month, day, h)['alt'] for h in hs]
    return [h for h, a in zip(hs, alts) if a > 0.0], [a for a in alts if a > 0.0]


def sun_chart(lat, lon, month, day):
    hs, alts = altitude_curve(lat, lon, month, day)
    return chart([{'name': 'altitude', 'x': hs, 'y': alts, 'color': RED}], title='Solar altitude through the day', desc='Altitude of the sun against standard clock time for the chosen place and date.',
                 x_label='standard time (h)', y_label='altitude (deg)', x_min=5, x_max=19, y_min=0)


def pane_row(theta):
    tau, rho, alpha = S.pane(float(theta))
    return {'tau': tau, 'rho': rho, 'alpha': alpha, 'shgc': S.shgc_angle(float(theta)), 'iam': tau / S.pane(0.0)[0], 'ashrae': S.iam_ashrae(float(theta))}


def pane_chart(theta):
    ths = [float(t) for t in range(0, 90, 2)]
    rows = [pane_row(t) for t in ths]
    series = [{'name': 'tau', 'x': ths, 'y': [r['tau'] for r in rows], 'color': BLUE}, {'name': 'rho', 'x': ths, 'y': [r['rho'] for r in rows], 'color': AMBER, 'dash': '7 4'},
              {'name': 'alpha', 'x': ths, 'y': [r['alpha'] for r in rows], 'color': GREEN, 'dash': '2 3'}, {'name': 'SHGC', 'x': ths, 'y': [r['shgc'] for r in rows], 'color': RED},
              {'name': 'chosen angle (SHGC)', 'x': [float(theta)], 'y': [pane_row(theta)['shgc']], 'kind': 'scatter', 'color': '#000000'}]
    return chart(series, title='Single pane against the incidence angle', desc='Transmittance, reflectance, absorptance and solar heat gain coefficient of a 6 mm single pane against the incidence angle.',
                 x_label='incidence angle (deg)', y_label='fraction (-)', x_min=0, x_max=90, y_min=0, y_max=1.0)


def overhang_row(lat, lon, month, day, hour, wall_az, depth, gap, height):
    """庇（出 depth m、窓の上端から gap m 上、窓の高さ height m）が、標準時 hour 時の窓に日を当てる割合。太陽が地平線の下なら None。"""
    s = S.sun_at(lat, lon, TZ, YEAR, month, day, hour)
    if s['alt'] <= 0.0:
        return None
    prof = S.profile_angle(s['alt'], s['az'], wall_az)
    return {'alt': s['alt'], 'az': s['az'], 'profile': prof, 'sunlit': S.sunlit_fraction(prof, depth, gap, height)}


def compare_surfaces():
    items = []
    names = {n: (t, a) for n, t, a in SURFACES}
    months = {n: (m, d) for n, m, d in DATES}
    for c in csv_rows('hvac-solar/l17_surfaces.csv'):
        tilt, az = names[c['surface']]
        m, d = months[c['date']]
        r = surface_day(LAT, LON, m, d, tilt, az)
        items += [(f"{c['surface']} {c['date']} {col}", near(float(c[col]), r[key])) for col, key in (('cos_noon', 'cos_noon'), ('sunlit_hours', 'hours'), ('geometry_wh_m2', 'wh'))]
    return _tally(items)


@functools.lru_cache(maxsize=1)
def _latitude_curve():
    return {int(float(c['lat_deg'])): c for c in csv_rows('hvac-solar/l17_latitude.csv')}


def wall_by_latitude(lat, synthetic=False):
    """緯度 lat の鉛直の南壁の、夏至・冬至の 1 日の直達（Wh/m²）。geometry は 1000 W/m² 一定、synthetic は晴天の合成の減衰つき。2 分刻み。"""
    dec_s, dec_w = S.day_dec_eot(YEAR, 6, 21, LON)[0], S.day_dec_eot(YEAR, 12, 21, LON)[0]
    beam = S.dni_clear if synthetic else BEAM_1000
    return S.daily_integral(lat, dec_s, 90, 0, beam, 2.0), S.daily_integral(lat, dec_w, 90, 0, beam, 2.0)


def compare_latitude():
    items = []
    for lat, c in _latitude_curve().items():
        ss, sw = wall_by_latitude(lat, True)
        gs, gw = wall_by_latitude(lat, False)
        items += [(f'lat {lat} {k}', near(float(c[k]), v)) for k, v in (('summer_synthetic_wh_m2', ss), ('winter_synthetic_wh_m2', sw), ('summer_geometry_wh_m2', gs), ('winter_geometry_wh_m2', gw))]
    return _tally(items)


def compare_pane():
    items = []
    for c in csv_rows('hvac-solar/l214_pane.csv'):
        r = pane_row(float(c['angle_deg']))
        items += [(f"{c['angle_deg']} {col}", near(float(c[col]), r[key])) for col, key in (('tau', 'tau'), ('rho', 'rho'), ('alpha', 'alpha'), ('shgc', 'shgc'), ('tau_ratio', 'iam'), ('ashrae_b005', 'ashrae'))]
    return _tally(items)
