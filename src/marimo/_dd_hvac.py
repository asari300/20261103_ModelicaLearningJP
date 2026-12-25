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
import statistics
import sys

import _common as common
from _dd_solver import AMBER, BLUE, GREEN, RED, chart, csv_rows, fmt, pick  # noqa: F401

ROOT = common.ROOT
if str(ROOT / 'src/Python/hvac') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src/Python/hvac'))

import comfort as cf  # noqa: E402
import envelope as ev  # noqa: E402
import fig_hvac_comfort as fcf  # noqa: E402
import fig_hvac_envelope as fev  # noqa: E402  (ページの CSV を作るモジュール。定数と構造の一覧)
import fig_hvac_heatpump as fhp  # noqa: E402
import fig_hvac_hx as fhx  # noqa: E402
import fig_hvac_loads as fld  # noqa: E402
import fig_hvac_network as fnw  # noqa: E402
import fig_hvac_nominal as fnm  # noqa: E402
import fig_hvac_psychro as fpsy  # noqa: E402
import fig_hvac_pumpfan as fpf  # noqa: E402
import fig_hvac_refcycle as frc  # noqa: E402
import fig_hvac_solar as fsl  # noqa: E402
import fig_hvac_storage as fst  # noqa: E402
import fig_hvac_vent as fvt  # noqa: E402
import heatpump as hp  # noqa: E402
import hx  # noqa: E402
import loads as ld  # noqa: E402
import network as nw  # noqa: E402
import nominal as nm  # noqa: E402
import psychro as P  # noqa: E402
import pumpfan as pf  # noqa: E402
import refcycle as rc  # noqa: E402
import solar as S  # noqa: E402
import storage as st  # noqa: E402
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


# --- 8. ヒートポンプ（L2-9・L2-10。S244） ------------------------------------------------------------------------------
# 冷媒の状態は data/hvac-refcycle-omc/ の表（omc の記録、読むだけ）。圧縮機・熱交換器の温度差・気候・部分負荷の振る舞いは、ページの仮定。

HP_TW_RATED = fhp.TW
HP_CLIMATES = tuple(hp.CLIMATES)
HP_DEFROST = fhp.DEFROST_D


def _hp_vsw():
    return hp.sized_vsw()


def hp_row(toa_c, tw_c=35.0, eta=hp.ETA, dte=hp.DT_E):
    """暖房の 1 点。外気 toa_c ℃・送水 tw_c ℃。圧縮機はページのもの（定格 7 ℃・送水 35 ℃で 6 kW、η = 0.7 で寸法を決めた押しのけ量）で固定。
    能力・COP の比は、同じ送水温度・同じ η・同じ温度差で、外気だけが 7 ℃のときに対する比（送水 35 ℃ならページの定格点）。"""
    pt = hp.heating_point(hp.c2k(toa_c), hp.c2k(tw_c), eta, dte)
    ref = hp.heating_point(hp.c2k(7.0), hp.c2k(tw_c), eta, dte)
    vsw = _hp_vsw()
    d, dr = hp.duty(pt, vsw), hp.duty(ref, vsw)
    return {**pt, 'te': pt['Te'] - T0, 'tc': pt['Tc'] - T0, 'q_kw': d['Q_h'] / 1000.0, 'p_kw': d['P'] / 1000.0, 'cap_ratio': d['Q_h'] / dr['Q_h'], 'cop_ratio': pt['cop_h'] / ref['cop_h'],
            'no_lam': pt['d1'] * pt['q_c'] / (ref['d1'] * ref['q_c']), 'ratio_carnot': pt['cop_h'] / pt['carnot_h'], 'rated_cop': ref['cop_h']}


def cool_row(toa_c):
    """冷房（固定の蒸発 5 ℃、凝縮は外気 + 10 K）の 1 点。能力の比は外気 35 ℃に対する。"""
    pt = hp.cooling_point(hp.c2k(toa_c))
    ref = hp.cooling_point(hp.c2k(35.0))
    return {**pt, 'tc': pt['Tc'] - T0, 'ratio_carnot': pt['cop_c'] / pt['carnot_c'], 'cap_ratio': pt['lam'] * pt['q_e'] / (ref['lam'] * ref['q_e'])}


def hp_chart(tw_c, eta, dte, toa_marker):
    """外気温 -10〜15 ℃の COP と能力（7 ℃に対する比）。選んだ外気温を点で示す。"""
    xs = [float(t) for t in range(-10, 16)]
    rows = [hp_row(t, tw_c, eta, dte) for t in xs]
    m = hp_row(toa_marker, tw_c, eta, dte)
    series = [{'name': 'COP (heating)', 'x': xs, 'y': [r['cop_ratio'] for r in rows], 'color': RED},
              {'name': 'capacity', 'x': xs, 'y': [r['cap_ratio'] for r in rows], 'color': BLUE, 'dash': '7 4'},
              {'name': 'chosen outdoor temperature (COP)', 'x': [toa_marker], 'y': [m['cop_ratio']], 'kind': 'scatter', 'color': '#000000'},
              {'name': 'chosen outdoor temperature (capacity)', 'x': [toa_marker], 'y': [m['cap_ratio']], 'kind': 'scatter', 'color': GREY}]
    return chart(series, title='Heating COP and capacity against the outdoor temperature, relative to 7 degC', desc='Heating COP and heating capacity of the R134a cycle with an assumed compressor, as ratios to the values at 7 degC outdoor, and the chosen point.',
                 x_label='outdoor temperature (degC)', y_label='ratio to 7 degC', x_min=-10, x_max=15, y_min=0)


def fixed_row(eta, q_kw=6.0, cop_fixed=3.0):
    """ページの 1 日（36 章の外気温）で、同じ熱量を作るときの電力量。固定 COP と、各時刻のサイクルの COP と、定格点の固定 COP。"""
    r = hp.fixed_vs_variable(hp.capstone_day(), q_kw, HP_TW_RATED, cop_fixed, eta)
    e_rated = r['heat'] / r['rated_cop']
    return {**r, 'e_rated': e_rated, 'variable_vs_rated': r['variable'] / e_rated - 1.0}


def cold_row(toa_c, eta=0.35):
    """定格点の COP で固定した見積りに対する、外気 toa_c ℃での不足（η = 0.35、暖房 6 kW を出す電力）。"""
    rated = hp.heating_point(hp.c2k(7.0), HP_TW_RATED, eta)['cop_h']
    pt = hp.heating_point(hp.c2k(toa_c), HP_TW_RATED, eta)
    return {'cop': pt['cop_h'], 'kw_variable': 6.0 / pt['cop_h'], 'kw_fixed': 6.0 / rated, 'extra': rated / pt['cop_h'] - 1.0}


def dte_row(toa_c):
    """蒸発器の温度差 5 K と 10 K の暖房 COP と、その変化。"""
    a, b = hp.heating_point(hp.c2k(toa_c), HP_TW_RATED, hp.ETA, 5.0)['cop_h'], hp.heating_point(hp.c2k(toa_c), HP_TW_RATED, hp.ETA, 10.0)['cop_h']
    return {'a': a, 'b': b, 'change': b / a - 1.0}


def part_row(r, aux=0.0, t_cyc=20.0, tau=1.0):
    """外気 7 ℃・送水 35 ℃で、インバータの回転数比 r・補機の割合 aux のときの負荷率・COP と、同じ負荷率の発停（周期 t_cyc 分、立ち上がりの時定数 tau 分）の COP。"""
    vsw = _hp_vsw()
    full = hp.inverter(1.0, hp.c2k(7.0), HP_TW_RATED, vsw)
    i = hp.inverter(r, hp.c2k(7.0), HP_TW_RATED, vsw, aux=aux)
    return {**i, 'cop_onoff': full['cop_full'] * hp.plf_onoff(i['plr'], t_cyc, tau), 'cop_full': full['cop_full'], 'te_c': i['Te'] - T0, 'tc_c': i['Tc'] - T0,
            'inv_ratio': i['cop'] / full['cop_full'], 'onoff_ratio': hp.plf_onoff(i['plr'], t_cyc, tau)}


def part_chart(aux, t_cyc, tau, r_marker):
    rs = [0.1 + 0.05 * k for k in range(19)]
    rows = [part_row(r, aux, t_cyc, tau) for r in rs]
    m = part_row(r_marker, aux, t_cyc, tau)
    series = [{'name': 'inverter', 'x': [x['plr'] for x in rows], 'y': [x['inv_ratio'] for x in rows], 'color': BLUE},
              {'name': 'on/off with start-up loss', 'x': [x['plr'] for x in rows], 'y': [x['onoff_ratio'] for x in rows], 'color': RED, 'dash': '7 4'},
              {'name': 'chosen speed (inverter)', 'x': [m['plr']], 'y': [m['inv_ratio']], 'kind': 'scatter', 'color': '#000000'}]
    return chart(series, title='COP at part load relative to full load (outdoor 7 degC, water 35 degC)', desc='Heating COP divided by the full-load COP against the load ratio, for the inverter and for on/off control, and the chosen speed.',
                 x_label='load ratio (heat / heat at full speed)', y_label='COP / COP at full load', x_min=0, x_max=1, y_min=0)


@functools.lru_cache(maxsize=4)
def hp_climate(name):
    return hp.climate(name)


@functools.lru_cache(maxsize=64)
def hp_season(name, cd=0.0, defrost='none', d_const=0.1, cap=None):
    """1 暖房期（8760 時間）。cap は 7 ℃・35 ℃の定格容量 kW（None はページの 6 kW）。補助熱源つき。結果の辞書は読むだけ（キャッシュ）。"""
    return hp.season(hp_climate(name), q_cap_design=cap, cd=cd, defrost=defrost, d_const=d_const)


def season_row(name, cd=0.25, defrost='none', d_const=0.1, cap=None):
    s = hp_season(name, cd, defrost, d_const, cap)
    return {**s, 'backup_share': s['q_bk'] / s['q'], 'order_ok': s['scop'] < s['cop_at_mean'] < s['mean_cop'], 'frost_share': s['frost_hours'] / s['hours']}


def frost_grid():
    """着霜の有無。(相対湿度, 外気温) → (自分の式, EnergyPlus の式)。"""
    return {(rh, t): (hp.frost(hp.c2k(t), rh), hp.defrost_ep(hp.c2k(t), rh)[0] > 0.0) for rh in fhp.FROST_RH for t in fhp.FROST_TOA}


def compare_hp_cycle():
    items = []
    for c in csv_rows('hvac-heatpump/toa.csv'):
        r = hp_row(float(c['toa_degc']))
        want = {'te_degc': r['te'], 'cop_heat': r['cop_h'], 'cop_cool': r['cop_c'], 'ratio_carnot': r['ratio_carnot'], 'lambda_v': r['lam'], 'q_heat_kw': r['q_kw'], 'p_kw': r['p_kw']}
        items += [(f"toa {c['toa_degc']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-heatpump/cap.csv'):
        r = hp_row(float(c['toa_degc']))
        want = {'rho_kg_m3': r['d1'], 'lambda_v': r['lam'], 'q_c_kj_per_kg': r['q_c'] / 1000.0, 'capacity_ratio': r['cap_ratio'], 'capacity_ratio_lambda_1': r['no_lam'], 'cop_ratio': r['cop_ratio']}
        items += [(f"cap {c['toa_degc']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-heatpump/cool.csv'):
        r = cool_row(float(c['toa_degc']))
        want = {'tc_degc': r['tc'], 'cop_cool': r['cop_c'], 'ratio_carnot': r['ratio_carnot'], 'lambda_v': r['lam'], 'capacity_ratio': r['cap_ratio']}
        items += [(f"cool {c['toa_degc']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-heatpump/dte.csv'):
        r = dte_row(float(c['toa_degc']))
        items += [(f"dte {c['toa_degc']} {k}", near(float(c[col]), r[k])) for col, k in (('cop_dte5', 'a'), ('cop_dte10', 'b'), ('change', 'change'))]
    return _tally(items)


def compare_hp_day_and_part():
    items = []
    for c in csv_rows('hvac-heatpump/fixed.csv'):
        r = fixed_row(float(c['eta']))
        want = {'cop_rated': r['rated_cop'], 'kwh_fixed_3': r['fixed'], 'kwh_fixed_rated': r['e_rated'], 'kwh_variable': r['variable'], 'variable_vs_rated': r['variable_vs_rated'],
                'cop_min': r['cop_min'], 'cop_max': r['cop_max']}
        items += [(f"eta {c['eta']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-heatpump/cold.csv'):
        r = cold_row(float(c['toa_degc']))
        items += [(f"cold {c['toa_degc']} {col}", near(float(c[col]), r[k])) for col, k in (('cop_heat', 'cop'), ('kw_variable', 'kw_variable'), ('kw_fixed_rated', 'kw_fixed'), ('extra', 'extra'))]
    for c in csv_rows('hvac-heatpump/part.csv'):
        r0, r5 = part_row(float(c['speed']), 0.0), part_row(float(c['speed']), 0.05)
        want = {'plr': r0['plr'], 'cop_onoff': r0['cop_onoff'], 'cop_inverter': r0['cop'], 'cop_inverter_aux5': r5['cop'], 'te_degc': r0['te_c'], 'tc_degc': r0['tc_c']}
        items += [(f"speed {c['speed']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    return _tally(items)


def compare_hp_season():
    items = []
    names = {'cold-dry': 'cold-dry', 'mild-humid': 'mild-humid'}
    for c in csv_rows('hvac-heatpump/climate.csv'):
        n = names[c['climate']]
        cl = hp_climate(n)
        ts = [t - T0 for t, _ in cl]
        ideal, dc, ep = season_row(n, 0.0, 'none', cap=100.0), season_row(n, 0.25, 'const', 0.1), season_row(n, 0.25, 'ep')
        want = {'mean_degc': sum(ts) / len(ts), 'min_degc': min(ts), 'mean_heating_hours_degc': ideal['mean_toa'] - T0, 'heating_hours': ideal['hours'], 'heat_kwh': ideal['q'],
                'frost_hours_const': dc['frost_hours'], 'frost_hours_ep': ep['frost_hours']}
        items += [(f"{n} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-heatpump/three.csv'):
        ideal = season_row(c['climate'], 0.0, 'none', cap=100.0)
        want = {'scop_ideal': ideal['scop'], 'cop_at_mean_toa': ideal['cop_at_mean'], 'q_weighted_mean_cop': ideal['q_weighted_cop'], 'mean_cop': ideal['mean_cop']}
        items += [(f"three {c['climate']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-heatpump/fall.csv'):
        n = c['climate']
        ideal, cap = season_row(n, 0.0, 'none', cap=100.0), season_row(n, 0.0, 'none')
        want = {'scop_ideal': ideal['scop'], 'scop_capacity_limit': cap['scop'], 'backup_share': cap['backup_share'], 'scop_onoff': season_row(n, 0.25)['scop'],
                'scop_defrost_10': season_row(n, 0.25, 'const', 0.1)['scop'], 'scop_defrost_ep': season_row(n, 0.25, 'ep')['scop']}
        items += [(f"fall {n} {k}", near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-heatpump/defrost.csv'):
        n = c['climate']
        base = season_row(n, 0.25)
        s = season_row(n, 0.25, 'ep') if c['d'] == 'ep' else (season_row(n, 0.25, 'const', float(c['d'])) if float(c['d']) > 0 else base)
        items += [(f"defrost {n} {c['d']} {k}", near(float(c[k]), v)) for k, v in (('scop', s['scop']), ('change', s['scop'] / base['scop'] - 1.0), ('frost_hours', s['frost_hours']))]
    grid = frost_grid()
    for c in csv_rows('hvac-heatpump/frost.csv'):
        rh = float(c['rh'])
        for t in fhp.FROST_TOA:
            own, ep = grid[(rh, t)]
            want = ('yes' if own else 'no') + '/' + ('yes' if ep else 'no')
            items.append((f"frost {rh:g} {t:g}", c[f'toa_{t:g}_own_ep'] == want))
    return _tally(items)


# --- 9. 配管網と弁（L2-4・L2-5・L3-3。S244） ---------------------------------------------------------------------------

NW_SOURCES = ('pressure', 'pump', 'main')
NW_OPENINGS = fnw.OPENINGS
NW_DP_SET = fnw.DP_SET
NW_RANGEABILITY = fnw.RANGEABILITY
NW_CHARS = {'linear': nw.rc_linear, 'equal percentage': fnw.eq}
NW_BASES = tuple(nw.BASES)
NW_METHODS = ('sequential', 'simultaneous', 'newton')


def _nw_flows(source, x):
    if source == 'main':
        return nw.main_pipe_source(x)
    return nw.solve_source(source, x, nw.VALVE, NW_DP_SET)


def branch_row(source, x):
    """3 つの並列の枝（長さ 10・20・40 m の 50 mm の管。枝 1 に弁）の流量 kg/s。source は 'pressure'（圧力差 42.4 kPa を保つ境界）・'pump'（ポンプ曲線）・'main'（共通の配管の先の圧力源）。
    gain は全開に対する各枝の流量の変化、valve_share は枝 1 の圧力降下のうち弁が受け持つ割合（ここでの弁権限）。"""
    fl, dh = _nw_flows(source, x)
    base = _nw_flows(source, 1.0)[0]
    vdp = nw.valve_dp(fl[0], x, nw.VALVE['m_nom'], nw.VALVE['dp_nom'])
    return {'flows': fl, 'total': sum(fl), 'dp': dh, 'base': base, 'gain': [m / b - 1.0 for m, b in zip(fl, base)], 'valve_dp': vdp, 'valve_share': vdp / (vdp + nw.pipe_dp(fl[0], nw.LENGTHS[0]))}


def branch_chart(source, x_marker):
    xs = [0.1 + 0.05 * k for k in range(19)]
    rows = [_nw_flows(source, x)[0] for x in xs]
    m = _nw_flows(source, x_marker)[0]
    cols = (RED, BLUE, GREEN)
    series = [{'name': f'branch {i + 1}', 'x': xs, 'y': [r[i] for r in rows], 'color': cols[i], 'dash': ('', '7 4', '2 3')[i]} for i in range(3)]
    series.append({'name': 'chosen opening (branch 1)', 'x': [x_marker], 'y': [m[0]], 'kind': 'scatter', 'color': '#000000'})
    return chart(series, title=f'Branch flows against the opening of the valve in branch 1 ({source} source)', desc='Mass flow of the three parallel branches against the opening of the valve in branch 1, and the chosen opening.',
                 x_label='valve opening (-)', y_label='mass flow (kg/s)', x_min=0.1, x_max=1.0, y_min=0)


def installed_pair(beta, x, char='equal percentage'):
    """相対流量係数 rc(x) の弁を、弁権限 beta（全開で弁が受け持つ圧力降下の割合）で取り付けたときの、全開に対する流量の割合。"""
    return nw.installed_fraction(NW_CHARS[char](x), beta)


def coil_duty(beta, x, z, char='equal percentage'):
    """そのコイル（L2-2、空気側の熱容量流量 ÷ 水側 = z）の熱量の割合（全開に対する）と、水の流量の割合。"""
    return nw.coil_curve(x, beta, NW_CHARS[char], z)


def valve_chart(beta, z, char, x_marker):
    xs = [0.05 * k for k in range(1, 21)]
    series = [{'name': 'straight line', 'x': xs, 'y': xs, 'color': GREY, 'dash': '2 3'},
              {'name': 'installed flow', 'x': xs, 'y': [installed_pair(beta, x, char) for x in xs], 'color': BLUE, 'dash': '7 4'},
              {'name': 'coil duty', 'x': xs, 'y': [coil_duty(beta, x, z, char)[0] for x in xs], 'color': RED},
              {'name': 'chosen opening (coil duty)', 'x': [x_marker], 'y': [coil_duty(beta, x_marker, z, char)[0]], 'kind': 'scatter', 'color': '#000000'}]
    return chart(series, title='Installed flow and coil duty against the valve opening', desc='Flow and coil duty, relative to the fully open values, against the opening of the valve for the chosen characteristic, authority and capacity ratio, and the chosen opening.',
                 x_label='valve opening (-)', y_label='fraction of the full-open value (-)', x_min=0, x_max=1.0, y_min=0)


def hardy_row(basis, method, gain=1.0, chords=(0.0, 0.0)):
    """閉じた輪のある網（節点 6、管 7、需要 30 L/s）の反復。basis は輪の取り方、method は 'sequential'・'simultaneous'（Hardy Cross の更新の順）・'newton'。
    chords は弦の管の初期流量 L/s。record は反復ごとの最大の補正 L/s。sweeps は収束までの回数（収束しなければ None）。"""
    loops = nw.BASES[basis]
    q0 = nw.initial_flows(chords)
    rec = []
    if method == 'newton':
        q, n = nw.newton_loops(q0, loops, record=rec)
    else:
        q, n = nw.hardy_cross(q0, loops, method, record=rec, gain=gain)
    return {'q': q, 'sweeps': n, 'record': rec, 'q0': q0, 'gs': nw.gauss_seidel_factor(nw.reference_solution(), loops), 'continuity': nw.continuity_error(q)}


def hardy_chart(rows):
    """rows は {名前: record}。最大の補正の常用対数。"""
    cols = (RED, BLUE, GREEN, AMBER)
    series = [{'name': name, 'x': list(range(1, len(rec) + 1)), 'y': [math.log10(max(x, 1e-300)) for x in rec], 'color': cols[i % 4], 'dash': ('', '7 4', '2 3', '9 3 2 3')[i % 4]} for i, (name, rec) in enumerate(rows.items())]
    return chart(series, title='Size of the largest flow correction per sweep', desc='Common logarithm of the largest flow correction in L/s against the sweep number for the chosen method.',
                 x_label='sweep', y_label='log10 of the largest correction (L/s)')


def compare_nw_throttle():
    items = []
    for c in csv_rows('hvac-network/throttle.csv'):
        x = float(c['valve_opening'])
        r = branch_row(c['source'], x)
        want = {'m_flow_1': f"{r['flows'][0]:.4f}", 'm_flow_2': f"{r['flows'][1]:.4f}", 'm_flow_3': f"{r['flows'][2]:.4f}", 'total': f"{r['total']:.4f}", 'header_dp_kpa': f"{r['dp'] / 1000:.2f}"}
        items += [(f"{c['source']} {c['valve_opening']} {k}", c[k] == v) for k, v in want.items()]
    for c in csv_rows('hvac-network/branches_comparison.csv'):
        r = branch_row('pressure' if c['model'] == 'BranchesPressure' else 'pump', float(c['valve_opening']))
        items += [(f"{c['model']} {c['valve_opening']} python_{i + 1}", c[f'python_{i + 1}'] == f"{r['flows'][i]:.4f}") for i in range(3)]
    r_const = nw.design_resistances('pump')
    for c in csv_rows('hvac-network/r_constant.csv'):
        x = float(c['valve_opening'])
        a = nw.solve_source('pump', x)[0]
        b = nw.solve_source('pump', x, r_const=r_const)[0]
        d = [(bb / aa - 1.0) * 100.0 for aa, bb in zip(a, b)]
        for i in range(3):
            items += [(f"rconst {x:g} colebrook_{i + 1}", c[f'colebrook_{i + 1}'] == f'{a[i]:.4f}'), (f"rconst {x:g} r_const_{i + 1}", c[f'r_const_{i + 1}'] == f'{b[i]:.4f}'),
                      (f"rconst {x:g} diff_{i + 1}", c[f'diff_pct_{i + 1}'] == f'{d[i]:.3f}')]
    return _tally(items)


def compare_nw_valve():
    items = []
    for c in csv_rows('hvac-network/installed.csv'):
        beta, x = float(c['authority']), float(c['opening'])
        items += [(f"installed {beta:g} {x:g} linear", c['linear_valve_flow_fraction'] == f"{installed_pair(beta, x, 'linear'):.4f}"),
                  (f"installed {beta:g} {x:g} equal", c['equal_percentage_flow_fraction'] == f"{installed_pair(beta, x):.4f}")]
    for c in csv_rows('hvac-network/coil_linearity.csv'):
        z, beta = float(c['capacity_ratio_z']), float(c['authority'])
        ge, gl = nw.linearity_gap(beta, fnw.eq, z), nw.linearity_gap(beta, nw.rc_linear, z)
        want = {'equal_pct_max_gap': f'{ge[0]:.3f}', 'at_opening': f'{ge[1]:.2f}', 'linear_max_gap': f'{gl[0]:.3f}', 'at_opening_linear': f'{gl[1]:.2f}'}
        items += [(f"coil {z:g} {beta:g} {k}", c[k] == v) for k, v in want.items()]
    return _tally(items)


def _hardy_traces():
    q0 = nw.initial_flows((0.0, 0.0))
    out = {}
    for name, loops in nw.BASES.items():
        for mode in ('sequential', 'simultaneous'):
            rec = []
            nw.hardy_cross(q0, loops, mode, record=rec)
            out[f'{name}|{mode}'] = rec
        rec = []
        nw.newton_loops(q0, loops, record=rec)
        out[f'{name}|newton'] = rec
    return out


def compare_nw_hardy():
    items = []
    traces = _hardy_traces()
    rows = csv_rows('hvac-network/hardy_cross_trace.csv')
    items.append(('sweeps', len(rows) == max(len(r) for r in traces.values())))
    for c in rows:
        k = int(c['sweep']) - 1
        for key, rec in traces.items():
            items.append((f"trace {c['sweep']} {key}", c[key] == (f'{rec[k]:.3e}' if k < len(rec) else '')))
    for c in csv_rows('hvac-network/hardy_cross_seeds.csv'):
        counts = []
        for seed in range(1, 31):
            q = nw.sample_initial(seed, 15.0)
            loops = nw.BASES[c['loops']]
            counts.append(nw.newton_loops(q, loops)[1] if c['method'] == 'newton' else nw.hardy_cross(q, loops, c['method'])[1])
        items += [(f"seeds {c['loops']} {c['method']} min", c['min'] == str(min(counts))), (f"seeds {c['loops']} {c['method']} median", c['median'] == f'{statistics.median(counts):.1f}'),
                  (f"seeds {c['loops']} {c['method']} max", c['max'] == str(max(counts)))]
    return _tally(items)


# --- 10. 公称値と正則化（L2-6・L2-7。S244） ----------------------------------------------------------------------------

NM_DESCRIPTIONS = fnm.DESCRIPTIONS
NM_WIDTHS = fnm.NEWTON_WIDTHS
NM_P0 = fnm.NEWTON_P0
NM_FUNCS = {
    'regRoot': lambda x: nm.reg_root(x, 0.01), 'regSquare': lambda x: nm.reg_square(x, 0.01), 'regRoot2Sym': lambda x: nm.reg_root2(x, 0.01, 1, 1),
    'regRoot2Asym': lambda x: nm.reg_root2(x, 0.01, 1, 3), 'regSquare2Sym': lambda x: nm.reg_square2(x, 0.01, 1, 1), 'regSquare2Asym': lambda x: nm.reg_square2(x, 0.01, 1, 3),
    'regRoot2Yd0': lambda x: nm.reg_root2(x, 0.01, 1, 1, True, 5), 'regStep': lambda x: nm.reg_step(x, 1, 3, 0.005), 'bldDp': lambda x: nm.bld_flow_dp(x, 1, 0.1),
    'bldM': lambda x: nm.bld_dp_flow(x, 1, 0.1),
}


def _sci1(x):
    return f'{x:.1e}'.replace('e-0', 'e-').replace('e+0', 'e+')


def nm_row(dp, m_nom, dp_nom, delta_m):
    """PressureDrop の 1 点。k = m_nom / sqrt(dp_nom)。正則化した流量と、平方根則 k sqrt(dp) と、その比。dp_t と m_t は正則化の領域の端。"""
    true = nm.sqrt_law(dp, m_nom, dp_nom)
    flow = nm.flow_at(dp, m_nom, dp_nom, delta_m)
    gap, at = nm.reg_gap_max(delta_m, m_nom, dp_nom)
    return {'k': nm.bld_k(m_nom, dp_nom), 'flow': flow, 'true': true, 'ratio': flow / true, 'dp_t': nm.bld_dp_turbulent(m_nom, dp_nom, delta_m), 'm_t': nm.bld_m_turbulent(m_nom, delta_m),
            'slope0': nm.bld_slope_at_zero(m_nom, dp_nom, delta_m), 'gap': gap, 'gap_at': at}


def nm_chart(m_nom, dp_nom, delta_m, dp_marker):
    """流量 ÷ 平方根則を、差圧の常用対数に対して。同じ k の 3 通りの書き方（ページの表）も重ねる。"""
    lds = [-1.0 + 0.2 * i for i in range(36)]
    pts = [10.0 ** v for v in lds]
    series = [{'name': 'chosen nominal values', 'x': lds, 'y': [nm_row(dp, m_nom, dp_nom, delta_m)['ratio'] for dp in pts], 'color': RED},
              {'name': 'chosen point', 'x': [math.log10(dp_marker)], 'y': [nm_row(dp_marker, m_nom, dp_nom, delta_m)['ratio']], 'kind': 'scatter', 'color': '#000000'}]
    return chart(series, title='Flow of a PressureDrop divided by the square-root law', desc='Flow of the regularized resistance divided by k times the square root of the pressure difference against the common logarithm of the pressure difference in Pa, and the chosen point.',
                 x_label='log10 of pressure difference (Pa)', y_label='flow / (k sqrt(dp))', x_min=-1, x_max=6, y_min=0, y_max=1.1)


def newton_case(p0, width):
    """2 つの同じ抵抗（k = 0.01）の間の節点の圧力を、初期値 p0 Pa から Newton 法で。width は deltaM（None は正則化なし）。60 回で収束しなければ iterations は None。path は最初の 13 点。"""
    flow = nm.raw_flow(0.01) if width is None else nm.bld_flow(1.0, 1e4, width)
    path, ok = nm.newton_node(p0, 0.0, 0.0, flow)
    return {'iterations': (len(path) - 1) if ok else None, 'path': path[:13], 'dp_t': None if width is None else nm.bld_dp_turbulent(1.0, 1e4, width)}


def newton_chart(p0, width):
    c = newton_case(p0, width)
    xs = list(range(len(c['path'])))
    return chart([{'name': 'node pressure', 'x': xs, 'y': c['path'], 'color': RED}, {'name': 'zero', 'x': [0, xs[-1]], 'y': [0.0, 0.0], 'color': GREY, 'dash': '2 3'}],
                 title='Newton iterates of the node pressure', desc='Node pressure in Pa at each Newton iteration for a node between two identical resistances whose boundary pressures are equal.', x_label='iteration', y_label='node pressure (Pa)')


def newton_count(width, p0_list=NM_P0):
    """この幅で収束した初期値の数（p0_list のうち）。"""
    return sum(newton_case(p0, width)['iterations'] is not None for p0 in p0_list)


def _nm_record(name):
    return csv_rows('hvac-nominal-omc/' + name)


@functools.lru_cache(maxsize=1)
def nm_attr_rows():
    """属性 nominal の実験（omc の記録 data/hvac-nominal-omc/ を読む）。厳密解は慣性のある流れの解析解（nominal.inertia_flow）。(nominal, setting) → 刻み数・誤差テストの失敗・最大誤差・許容の何倍か。"""
    stats = {(r['nominal'], r['setting']): r for r in _nm_record('nominal_stats.csv')}
    ser = _nm_record('nominal_series.csv')
    exact = [nm.inertia_flow(float(r['time_s'])) for r in ser]
    out = {}
    for key in ser[0]:
        if key == 'time_s':
            continue
        nom, setting = key.split('|')
        err = max(abs(float(r[key]) - e) for r, e in zip(ser, exact))
        tol = 1e-9 if '1e-9' in setting else 1e-6
        nomval = {'nominal=1': 1.0, 'nominal=1e-3': 1e-3, 'nominal=1e3': 1e3}[nom]
        out[(nom, setting)] = {'steps': stats[(nom, setting)]['steps'], 'fails': stats[(nom, setting)]['error_test_failures'], 'err': err, 'ratio': err / (tol * nomval), 'tol': tol, 'nominal': nomval}
    return out


def compare_nm_scale():
    items = []
    for c in csv_rows('hvac-nominal/scale_descriptions.csv'):
        dp = float(c['dp_pa'])
        items.append((f'dp {dp:g} true', c['true_k_sqrt_dp'] == f"{nm.sqrt_law(dp, 1.0, 1e4):.3g}"))
        items += [(f'dp {dp:g} {label}', c[label] == f'{nm.flow_at(dp, m, d, dm):.3g}') for label, m, d, dm, _ in NM_DESCRIPTIONS]
    for c in csv_rows('hvac-nominal/regularization_gap.csv'):
        gap, at = nm.reg_gap_max(float(c['deltaM']))
        items += [(f"deltaM {c['deltaM']} gap", c['max_flow_gap_percent_of_m_nominal'] == f'{gap * 100:.3f}'), (f"deltaM {c['deltaM']} at", c['at_dp_percent_of_dp_nominal'] == f'{at * 100:.4f}')]
    return _tally(items)


def compare_nm_newton_and_record():
    items = []
    for c in csv_rows('hvac-nominal/newton_iterations.csv'):
        p0 = float(c['p0_pa'])
        for col, width in [('raw', None)] + [(f'deltaM_{w:g}', w) for w in NM_WIDTHS]:
            it = newton_case(p0, width)['iterations']
            items.append((f'p0 {p0:g} {col}', c[col] == ('none' if it is None else str(it))))
    for c in csv_rows('hvac-nominal/functions_check.csv'):
        rows = _nm_record('functions.csv')
        worst = max(abs(NM_FUNCS[c['function']](float(r['x'])) - float(r[c['function']])) for r in rows)
        items.append((f"function {c['function']}", c['max_abs_difference_python_vs_omc'] == _sci1(worst)))
    tab = {}
    for r in _nm_record('mixing.csv'):
        tab.setdefault(r['label'], {})[float(r['time'])] = (float(r['m_hot']), float(r['T']))
    for t, c in zip(fnm.MIX_TIMES, csv_rows('hvac-nominal/mixing_bias.csv')):
        k = min(tab['default'], key=lambda x: abs(x - t))
        items.append((f'mixing {t:g} m_hot', c['m_hot_kg_s'] == f'{tab["default"][k][0]:.2g}'))
        items += [(f'mixing {t:g} {col}', c[col] == f'{tab[lab][k][1] - 273.15:.2f}') for col, lab in (('T_default_C', 'default'), ('T_flowThreshold_1e-3_C', 'th1e-3'), ('T_flowThreshold_1e-10_C', 'th1e-10'))]
    for c in csv_rows('hvac-nominal/nominal_attr_errors.csv'):
        r = nm_attr_rows()[(c['nominal'], c['setting'])]
        items += [(f"attr {c['nominal']} {c['setting']} steps", c['steps'] == r['steps']), (f"attr {c['nominal']} {c['setting']} fails", c['error_test_failures'] == r['fails']),
                  (f"attr {c['nominal']} {c['setting']} err", c['max_abs_error_kg_per_s'] == _sci1(r['err'])), (f"attr {c['nominal']} {c['setting']} ratio", c['error_over_tolerance_times_nominal'] == f"{r['ratio']:.2f}")]
    return _tally(items)


# --- 11. 成層蓄熱槽（L2-11・L3-5。S244） -------------------------------------------------------------------------------
# 数値拡散・層の数・時間刻みは、層を直列につないだ式（閉じた形）と、層ごとの熱収支の積分（storage.simulate）で見る。

ST_NS = fst.NS
ST_T_HOT, ST_T_COLD = fst.T_HOT, fst.T_COLD
ST_PHYSICS = ('advection only', 'with conduction, loss and buoyancy')
ST_FLOW = fst.MDOT


@functools.lru_cache(maxsize=64)
def chain_row(n, thr_c=50.0):
    """n 個の完全混合の層を直列につないだ槽（60 ℃で満たし、20 ℃の水で押し出す）の、出口が thr_c ℃に下がるまでに取り出せる量（槽の体積に対する割合）と、
    piston flow（層が無限に多い）に対する、threshold より上の熱量の割合。"""
    frac = (thr_c - 20.0) / (60.0 - 20.0)
    th = st.usable_theta(n, frac)
    return {'theta': th, 'shortfall': 1.0 - th, 'heat_ratio': st.usable_heat_ratio(n, frac, steps=2000), 'frac': frac}


def outlet_chart(n, thr_c):
    th = [0.01 * k for k in range(0, 121)]
    series = [{'name': f'{n} layers', 'x': th, 'y': [20.0 + 40.0 * st.chain_outlet(n, x) for x in th], 'color': RED},
              {'name': '1 layer (fully mixed)', 'x': th, 'y': [20.0 + 40.0 * st.chain_outlet(1, x) for x in th], 'color': BLUE, 'dash': '7 4'},
              {'name': 'piston flow', 'x': th, 'y': [60.0 if x < 1.0 else 20.0 for x in th], 'color': GREY, 'dash': '2 3'},
              {'name': 'threshold', 'x': [0.0, 1.2], 'y': [thr_c, thr_c], 'color': AMBER, 'dash': '9 3 2 3'}]
    return chart(series, title='Outlet temperature of a tank flushed with cold water', desc='Outlet temperature of a hot tank against the drawn volume as a fraction of the tank volume for the chosen number of layers, one layer, piston flow, and the chosen threshold.',
                 x_label='drawn volume / tank volume (-)', y_label='outlet temperature (degC)', x_min=0, x_max=1.2)


def diffusion_row(n, mdot=ST_FLOW):
    """一次風上差分が足す拡散率 D = u dx / 2（modified equation）。水の温度拡散率との比。"""
    d = st.numerical_diffusivity(mdot, n)
    return {'dx_cm': st.HEIGHT / n * 100.0, 'd': d, 'ratio': d / st.ALPHA_W, 'u': mdot / (st.RHO * st.AREA)}


@functools.lru_cache(maxsize=64)
def tank_run(n, mdot, t_s, physics=ST_PHYSICS[0]):
    """60 ℃の槽（n 層）に、下から 20 ℃の水を mdot kg/s で t_s 秒入れたときの、層の温度（℃、上から）。物理は 'advection only'（移流だけ）か、伝導・損失・浮力つき。"""
    kw = {'loss': False, 'cond': 0.0} if physics == ST_PHYSICS[0] else {'tau': 1.0}
    times, rows = st.simulate(n, [ST_T_HOT] * n, -mdot, ST_T_COLD, t_s, out_dt=t_s / 20.0, **kw)
    last = [x - st.T0 for x in rows[-1]]
    return {'layers': last, 'outlet': [r[0] - st.T0 for r in rows], 'times': times, 'drawn': mdot * t_s / (st.RHO * st.VOL), 'mean': sum(last) / n, 'inversion': st.max_inversion(rows[-1])}


def tank_chart(run, n):
    ys = [st.HEIGHT * (1.0 - (i + 0.5) / n) for i in range(n)]
    series = [{'name': 'initial', 'x': [60.0] * n, 'y': ys, 'color': GREY, 'dash': '2 3'}, {'name': 'after the draw', 'x': run['layers'], 'y': ys, 'color': RED}]
    return chart(series, title='Layer temperatures', desc='Temperature of each layer of the tank, plotted against the height of the layer centre, at the start and after the chosen time.',
                 x_label='temperature (degC)', y_label='height of the layer centre (m)', x_min=15, x_max=65, y_min=0)


def euler_row(n, factor, mdot=ST_FLOW):
    """移流だけの槽（60 ℃、20 ℃の水が入る）を、刻み = factor × (層の水が入れ替わる時間) の陽 Euler で解いたときの、範囲（入口の温度〜初期温度）からはみ出した量 K。"""
    lo, hi = st.euler_overshoot(n, mdot, factor)
    return {'dt': st.advection_limit(n, mdot) * factor, 'lo': lo, 'hi': hi, 'courant_limit': st.advection_limit(n, mdot), 'conduction_limit': st.conduction_limit(n), 'crossover': st.crossover_n(mdot)}


def inversion_row(dt_k, n=20):
    """上下の層の温度が逆転した差 dt_k K のとき、3 つのモデルが 2 層の間に置く熱コンダクタンス W/K。"""
    return {m: st.equivalent_conductance(n, dt_k, m) for m in ('buildings', 'aixlib', 'keff')}


def compare_st_chain():
    items = []
    prev = None
    for c in csv_rows('hvac-storage/chain_convergence.csv'):
        n = int(c['N'])
        r = chain_row(n)
        order = math.log2(prev[1] / r['shortfall']) if prev and n == 2 * prev[0] else None
        prev = (n, r['shortfall'])
        items += [(f'N {n} usable_volume', c['usable_volume'] == fst.f(r['theta'], 4)), (f'N {n} shortfall', c['shortfall'] == fst.f(r['shortfall'], 4)),
                  (f'N {n} order', c['order'] == (fst.f(order, 3) if order else '')), (f'N {n} heat_ratio', c['heat_ratio'] == fst.f(r['heat_ratio'], 4))]
    for c in csv_rows('hvac-storage/diffusion.csv'):
        r = diffusion_row(int(c['N']))
        items += [(f"N {c['N']} dx", c['dx_cm'] == fst.f(r['dx_cm'], 2)), (f"N {c['N']} D", c['D_num_m2_s'] == fst.sci(r['d'])), (f"N {c['N']} D/alpha", c['D_num_over_alpha'] == fst.f(r['ratio'], 1))]
    return _tally(items)


def compare_st_euler():
    items = []
    for c in csv_rows('hvac-storage/euler_courant.csv'):
        r = euler_row(int(c['N']), float(c['courant']))
        items += [(f"N {c['N']} {c['courant']} dt", c['dt_s'] == fst.f(r['dt'], 1)), (f"N {c['N']} {c['courant']} lowest", c['lowest_minus_inlet_K'] == (fst.sci1(r['lo']) if r['lo'] else '0')),
                  (f"N {c['N']} {c['courant']} highest", c['highest_minus_start_K'] == (fst.sci1(r['hi']) if r['hi'] else '0'))]
    for c in csv_rows('hvac-storage/euler_conduction.csv'):
        r = euler_row(int(c['N']), 1.0)
        items += [(f"N {c['N']} courant limit", c['courant_limit_s'] == fst.f(r['courant_limit'], 1)), (f"N {c['N']} Fo limit", c['Fo_half_limit_s'] == fst.f(r['conduction_limit'], 0))]
    for c in csv_rows('hvac-storage/inversion_conductance.csv'):
        g = inversion_row(float(c['dT_K']))
        items += [(f"dT {c['dT_K']} {col}", c[col] == fst.f(g[m], 0)) for col, m in (('Buildings_tau1_W_K', 'buildings'), ('AixLib_W_K', 'aixlib'), ('keff1000_W_K', 'keff'))]
    return _tally(items)


# --- 12. 熱負荷（L1-9・L2-17。S244） ----------------------------------------------------------------------------------
# 室（床 40 m²・高さ 3 m・外皮の G は L1-6）・外気・内部発熱・熱容量は、ページの仮定か合成の値。実在の建物・規格の値ではない。

LD_AZ = dict(fld.AZ)
LD_AZ_ORDER = tuple(LD_AZ)
LD_SIM = {'東と西（熱容量あり）': (('東', '西'), 'mass'), '東と西（熱容量 0）': (('東', '西'), 'zero'), '東と西（照明・機器 3 倍）': (('東', '西'), 'big'), '南と北': (('南', '北'), 'mass'), '西と西': (('西', '西'), 'mass')}


@functools.lru_cache(maxsize=64)
def room_day(az, c_mass=ld.C_MASS, ua_mass=ld.UA_MASS, f_sol=ld.F_RAD['solar'], tmax=33.0, people=ld.PEOPLE, light_equip=1.0, cloud=1.0, set_c=ld.T_COOL, vent_n=ld.N_OCC):
    """夏の設計日（7 月 23 日、合成の外気: 最高 tmax・平均 tmax - 4 K、15 時に最高）の室の 24 時間。窓は西・東・南・北（方位 az は南から西へ度）。vent_n は在室中の換気回数 回/h
    （不在は 0.2）。戻りは W の並びと、最大の顕熱負荷・全負荷・熱取得と、その時刻。"""
    t = ld.summer_outdoor(tmax, tmax - 4.0)
    vn = [vent_n if ld.OCC[h] else ld.N_INF for h in range(24)]
    r = ld.room_day(t, set_c, 7, 23, az, cloud, c_mass, ua_mass, True, f_sol, people=people, light_equip=light_equip, vent_n=vn)
    return {**r, 't': t, 'peak_s': ld.peak(r['load_s']), 'peak': ld.peak(r['load']), 'peak_gain': ld.peak(r['gain_s']), 'peak_solar': ld.peak(r['solar'])}


def room_chart(r):
    xs = [h + 0.5 for h in range(24)]
    series = [{'name': 'sensible heat gain', 'x': xs, 'y': [v / 1000.0 for v in r['gain_s']], 'color': RED},
              {'name': 'sensible load', 'x': xs, 'y': [v / 1000.0 for v in r['load_s']], 'color': BLUE, 'dash': '7 4'},
              {'name': 'total load (with latent)', 'x': xs, 'y': [v / 1000.0 for v in r['load']], 'color': GREEN, 'dash': '2 3'},
              {'name': 'window solar gain', 'x': xs, 'y': [v / 1000.0 for v in r['solar']], 'color': AMBER, 'dash': '9 3 2 3'}]
    return chart(series, title='Heat gain and cooling load of the synthetic room over a summer design day', desc='Hourly mean sensible heat gain, sensible load, total load and window solar gain in kW against the clock time of the synthetic room.',
                 x_label='clock time (h)', y_label='kW', x_min=0, x_max=24)


def window_pair(az, c_mass, ua_mass, f_sol=ld.F_RAD['solar']):
    """窓だけの熱取得（W、24 時間）と、熱容量を通した冷房負荷。最大と時刻。"""
    g, l = ld.window_lag(LD_AZ[az] if isinstance(az, str) else az, c_mass, ua_mass, f_sol=f_sol)
    return {'gain': g, 'load': l, 'peak_gain': ld.peak(g), 'peak_load': ld.peak(l), 'ratio': ld.peak(l)[0] / ld.peak(g)[0]}


def window_chart(w):
    xs = [h + 0.5 for h in range(24)]
    series = [{'name': 'window solar gain', 'x': xs, 'y': [v / 1000.0 for v in w['gain']], 'color': AMBER}, {'name': 'cooling load through the mass', 'x': xs, 'y': [v / 1000.0 for v in w['load']], 'color': BLUE, 'dash': '7 4'}]
    return chart(series, title='Window heat gain and cooling load', desc='Hourly solar heat gain of the window alone and the cooling load it causes after the mass node, in kW against the clock time.',
                 x_label='clock time (h)', y_label='kW', x_min=0, x_max=24)


@functools.lru_cache(maxsize=1)
def winter_day():
    """冬の日（1 月 15 日、合成の外気）の、時刻ごとの暖房負荷（W、正が暖房）。最大とその時刻（0〜23）、その日の最低外気温。"""
    tw = ld.winter_outdoor()
    r = ld.room_day(tw, ld.T_HEAT, month=1, day=15, x_out=None)
    heat = [-v for v in r['load_s']]
    top = max(heat)
    return {'heat': heat, 't_out': tw, 'peak_w': top, 'peak_hour': heat.index(top), 't_min': min(tw)}


def heating_row(t_design, n=ld.N_OCC):
    """暖房の設計負荷（定常、日射・内部発熱なし）と、外皮・換気の G。"""
    return {'load': ld.heating_design(t_design, n), 'g_env': ld.g_envelope(), 'g_vent': ld.g_vent(n, t_design)}


def warm_row(hours_warm, c=12.0e6, t_out=0.0):
    """夜に暖房を止めた建物（1 節点、熱容量 c J/K）を、hours_warm 時間で 20 ℃へ戻す一定の出力 W と、定常の出力に対する倍率。間欠の 1 日の熱量の節約（連続に対して）。"""
    gn, gd = ld.g_envelope() + ld.g_vent(ld.N_INF), ld.g_envelope() + ld.g_vent(ld.N_OCC)
    q, ts = ld.warmup_power(t_out, ld.T_HEAT, 14 - hours_warm, hours_warm, gn, c)
    e = ld.intermittent_energy(t_out, ld.T_HEAT, hours_warm, gn, gd, c)
    steady = gd * (ld.T_HEAT - t_out)
    return {'q': q, 'steady': steady, 'ratio': q / steady, 't_start': ts, 'saving': 1.0 - e['e_int'] / e['e_cont'], 'e_int': e['e_int'], 'e_cont': e['e_cont']}


def sim_row(pair, mode='mass'):
    """2 室の合計の最大・各室の最大の合計・その比（使用率）。mode は 'mass'（熱容量あり）・'zero'（熱容量 0）・'big'（照明・機器 3 倍）。"""
    kw = {'zero': {'c_mass': 0.0}, 'big': {'light_equip': 3.0}}.get(mode, {})
    t = ld.summer_outdoor()
    rooms = [ld.room_day(t, ld.T_COOL, azimuth=LD_AZ[n], **kw)['load'] for n in pair]
    pk, sp, ratio = ld.simultaneity(rooms)
    return {'peak_of_sum': pk, 'sum_of_peaks': sp, 'ratio': ratio}


def compare_ld_day():
    items = []
    t = ld.summer_outdoor()
    room = ld.room_day(t, ld.T_COOL)
    for c in csv_rows('hvac-loads/l19_summer.csv'):
        h = int(c['hour'])
        want = {'t_out_degc': t[h], 'conduction_w': room['cond'][h], 'vent_sensible_w': room['vent_s'][h], 'solar_w': room['solar'][h], 'internal_w': room['internal'][h],
                'sensible_gain_w': room['gain_s'][h], 'sensible_load_w': room['load_s'][h], 'latent_load_w': room['load_l'][h], 'total_load_w': room['load'][h]}
        items += [(f'summer {h} {k}', near(float(c[k]), v)) for k, v in want.items()]
    tw = ld.winter_outdoor()
    wint = ld.room_day(tw, ld.T_HEAT, month=1, day=15, x_out=None)
    for c in csv_rows('hvac-loads/l19_winter.csv'):
        h = int(c['hour'])
        want = {'t_out_degc': tw[h], 'conduction_w': wint['cond'][h], 'vent_sensible_w': wint['vent_s'][h], 'solar_w': wint['solar'][h], 'internal_w': wint['internal'][h], 'sensible_load_w': wint['load_s'][h]}
        items += [(f'winter {h} {k}', near(float(c[k]), v)) for k, v in want.items()]
    for i, c in enumerate(csv_rows('hvac-loads/l19_lag.csv')):
        cm, um = float(c['c_mass_j_per_k']), float(c['ua_mass_w_per_k'])
        w = window_pair(c['window'], cm, um)
        want = {'tau_h': cm / um / 3600.0 if cm else 0.0, 'gain_peak_w': w['peak_gain'][0], 'gain_peak_hour': w['peak_gain'][1], 'load_peak_w': w['peak_load'][0], 'load_peak_hour': w['peak_load'][1], 'ratio': w['ratio']}
        items += [(f'lag {i} {k}', near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-loads/l19_orient.csv'):
        az = LD_AZ[c['window']]
        r, r0 = ld.room_day(t, ld.T_COOL, azimuth=az), ld.room_day(t, ld.T_COOL, azimuth=az, c_mass=0.0)
        pt, ht = ld.peak(r['load'])
        p0, h0 = ld.peak(r0['load'])
        want = {'total_peak_w': pt, 'peak_hour': ht, 'w_per_m2': pt / ld.FLOOR, 'total_peak_zero_capacity_w': p0, 'peak_hour_zero_capacity': h0, 'change': pt / p0 - 1.0}
        items += [(f"orient {c['window']} {k}", near(float(c[k]), v)) for k, v in want.items()]
    return _tally(items)


def compare_ld_sizing():
    items = []
    for c in csv_rows('hvac-loads/l217_simultaneity.csv'):
        pair, mode = LD_SIM[c['rooms']]
        r = sim_row(pair, mode)
        items += [(f"sim {c['rooms']} {k}", near(float(c[col]), r[key])) for col, key, k in (('sum_of_peaks_w', 'sum_of_peaks', 'sum'), ('peak_of_sum_w', 'peak_of_sum', 'peak'), ('ratio', 'ratio', 'ratio'))]
    for c in csv_rows('hvac-loads/l217_warmup.csv'):
        hw = int(c['warm_hours'])
        for tag, cap in (('c6', 6.0e6), ('c12', 12.0e6), ('c24', 24.0e6)):
            r = warm_row(hw, cap)
            items += [(f'warm {hw} q_{tag}', near(float(c[f'q_{tag}_w']), r['q'])), (f'warm {hw} ratio_{tag}', near(float(c[f'ratio_{tag}']), r['ratio']))]
        items.append((f'warm {hw} saving', near(float(c['saving_c12']), warm_row(hw, 12.0e6)['saving'])))
    return _tally(items)


# --- 13. 温熱快適（L2-18。S244） ---------------------------------------------------------------------------------------
# PMV・PPD は、有料の規格（ISO 7730・ASHRAE 55）を読んでいないのでページも再現しない（comfort.py の冒頭）。ここにも置かない。

CF_WINDOWS = {'single glazing (6 mm)': 'single', 'assumed window (U 2.0)': 'u2'}
CF_DISTANCES = fcf.DISTANCES


def person_row(distance, window='single', width=4.0, t_air_c=22.0, t_out_c=0.0, hc=cf.T_PERSON_HC):
    """窓のある壁から distance m の人（小さな球）の、平均放射温度・作用温度（℃）。形態係数の重みと面積の重みの 2 通り。hc は体の対流熱伝達率 W/(m² K)。
    作用温度は、ページの hc（既定 3）以外では、重みを hc / (hc + h_r) に取って自分で出す。"""
    r = cf.person_case(distance, window, width, t_air_c, t_out_c)
    w = cf.air_weight(hc)
    ta = t_air_c
    return {**r, 'top_view_hc': w * ta + (1.0 - w) * r['mrt_view'] if hc != cf.T_PERSON_HC else r['top_view'], 'top_area_hc': w * ta + (1.0 - w) * r['mrt_area'] if hc != cf.T_PERSON_HC else r['top_area'],
            'air_for_20': cf.air_for_operative(distance, 20.0, window, width, t_out_c), 'air_weight': w, 'cross': cf.crossing_distance(width), 'drop_view': t_air_c - r['top_view']}


def person_chart(window, width, t_air_c, t_out_c, d_marker):
    ds = [0.5 * k for k in range(1, 10)]
    rows = [cf.person_case(d, window, width, t_air_c, t_out_c) for d in ds]
    m = cf.person_case(d_marker, window, width, t_air_c, t_out_c)
    series = [{'name': 'operative (view factors)', 'x': ds, 'y': [r['top_view'] for r in rows], 'color': RED}, {'name': 'operative (area weights)', 'x': ds, 'y': [r['top_area'] for r in rows], 'color': BLUE, 'dash': '7 4'},
              {'name': 'air temperature', 'x': [0.5, 4.5], 'y': [t_air_c, t_air_c], 'color': GREY, 'dash': '2 3'}, {'name': 'chosen distance', 'x': [d_marker], 'y': [m['top_view']], 'kind': 'scatter', 'color': '#000000'}]
    return chart(series, title='Operative temperature of a person against the distance from the window wall', desc='Operative temperature of a person by view factors and by area weights, and the air temperature, against the distance from the window wall, and the chosen distance.',
                 x_label='distance from the window wall (m)', y_label='temperature (degC)', x_min=0.5, x_max=4.5)


def weight_row(hc, t_air_c=22.0, t_mr_c=18.0):
    """作用温度の空気の重み hc / (hc + h_r)（h_r は 20 ℃・放射率 0.9 の線形化）と、作用温度。単純平均は重みが 0.5 のとき。"""
    w = cf.air_weight(hc)
    return {'h_r': cf.h_r(), 'w': w, 'top': cf.operative(t_air_c + cf.T0, t_mr_c + cf.T0, hc) - cf.T0, 'simple': 0.5 * (t_air_c + t_mr_c)}


def speed_row(v):
    """風速 v m/s の二次資料の式 sqrt(10 v) / (1 + sqrt(10 v)) の重みと、それが含意する対流熱伝達率（気温 22 ℃・放射温度 18 ℃の作用温度）。"""
    w = cf.air_weight_velocity(v)
    return {'w': w, 'hc': cf.h_c_from_velocity(v), 'top': 18.0 + 4.0 * w}


def heat_row(n_ach, f_rad=1.0, t_op_c=20.0, t_out_c=0.0):
    """作用温度 t_op_c を作る暖房の出力 W。空気を暖める（f_rad = 0）場合と、面を暖める（放射の割合 f_rad）場合。q_change は面の暖房の増減。"""
    a, b = cf.two_node(t_op_c, t_out_c, 0.0, n_ach), cf.two_node(t_op_c, t_out_c, f_rad, n_ach)
    return {'g_vent': cf.g_vent(n_ach), 'air': a, 'surface': b, 'q_change': b['q'] / a['q'] - 1.0}


def compare_cf_person():
    items = []
    for c in csv_rows('hvac-comfort/distance.csv'):
        d = float(c['distance_m'])
        s, u = cf.person_case(d, 'single'), cf.person_case(d, 'u2')
        want = {'f_window': s['f_window'], 'area_share': s['a_window'], 't_window_single_c': s['t_window'], 'mrt_view_single_c': s['mrt_view'], 'mrt_view_t4_single_c': s['mrt_view4'],
                'mrt_area_single_c': s['mrt_area'], 'top_view_single_c': s['top_view'], 'top_area_single_c': s['top_area'], 't_window_u2_c': u['t_window'], 'mrt_view_u2_c': u['mrt_view'],
                'top_view_u2_c': u['top_view'], 'top_area_u2_c': u['top_area']}
        items += [(f'd {d:g} {k}', near(float(c[k]), v)) for k, v in want.items()]
    for c in csv_rows('hvac-comfort/width.csv'):
        wd = float(c['window_width_m'])
        items.append((f'width {wd:g} area', near(float(c['window_area_m2']), cf.areas(wd)['window'])))
        for d, vcol, acol in ((1.0, 'top_view_d1_c', 'top_area_d1_c'), (4.0, 'top_view_d4_c', 'top_area_d4_c')):
            s = cf.person_case(d, 'single', wd)
            items += [(f'width {wd:g} {vcol}', near(float(c[vcol]), s['top_view'])), (f'width {wd:g} {acol}', near(float(c[acol]), s['top_area']))]
    return _tally(items)


def compare_cf_weight_and_heat():
    items = []
    for c in csv_rows('hvac-comfort/weight.csv'):
        hc = float(c['hc_w_m2k'])
        r = weight_row(hc)
        items += [(f'hc {hc:g} w', near(float(c['air_weight']), r['w'])), (f'hc {hc:g} top', near(float(c['top_c']), r['top'])), (f'hc {hc:g} minus_simple', near(float(c['minus_simple_mean_k']), r['top'] - 20.0))]
    for c in csv_rows('hvac-comfort/speed.csv'):
        v = float(c['speed_m_s'])
        r = speed_row(v)
        items += [(f'v {v:g} w', near(float(c['air_weight']), r['w'])), (f'v {v:g} hc', near(float(c['implied_hc_w_m2k']), r['hc'])), (f'v {v:g} top', near(float(c['top_c']), r['top']))]
    for c in csv_rows('hvac-comfort/heating.csv'):
        n = float(c['air_changes_per_h'])
        r = heat_row(n)
        a, b = r['air'], r['surface']
        want = {'g_vent_w_k': r['g_vent'], 'air_heating_t_air_c': a['t_air'], 'air_heating_t_surface_c': a['t_surface'], 'air_heating_q_w': a['q'], 'air_heating_q_vent_w': a['q_vent'], 'air_heating_q_env_w': a['q_env'],
                'surface_heating_t_air_c': b['t_air'], 'surface_heating_t_surface_c': b['t_surface'], 'surface_heating_q_w': b['q'], 'surface_heating_q_vent_w': b['q_vent'], 'surface_heating_q_env_w': b['q_env'], 'q_change': r['q_change']}
        items += [(f'n {n:g} {k}', near(float(c[k]), v)) for k, v in want.items()]
    return _tally(items)
