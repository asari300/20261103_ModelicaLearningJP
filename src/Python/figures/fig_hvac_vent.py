#!/usr/bin/env python3
"""HVAC deep dive, ventilation and multi-room (S223): L2-15 ventilation, infiltration and CO2, L2-16 heat and air moving between rooms.

Standard library only; src/Python/hvac/vent.py does the physics.  No omc is used for these pages.  build() writes data/hvac-vent/
(CSV, SVG, README.md) and returns the table rows that the pages contain verbatim.

    python3 src/Python/figures/fig_hvac_vent.py --rows      # print the table rows of the pages
"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import envelope as ev  # noqa: E402
import psychro  # noqa: E402
import svgplot  # noqa: E402
import vent  # noqa: E402

TOPIC = 'hvac-vent'
CHAPTERS = ('book/deep-dive/hvac/l2-15-ventilation-co2.md', 'book/deep-dive/hvac/l2-16-multizone.md')

VOLUME = 120.0                       # m3: 40 m2 floor, 3 m high (the floor and the height are assumptions; L1-6 gives the envelope areas)
ACH_LIST = (0.2, 0.5, 1.0, 2.0, 5.0)
PEOPLE = 2
GEN = PEOPLE * vent.G_PERSON
C0 = 1200.0                          # ppm at the start of a decay record
SIGMA, DT_MIN, SEEDS = 20.0, 5.0, 200
C_OUT_WRONG = 480.0
FLOOR_SIGMA = 3.0
# two rooms (L2-16): room 1 as in chapter 10 (C = 1e6 J/K), room 2 larger and better insulated; G12 from a light partition built with L1-6 functions
C1, C2, G1O, G2O = 1.0e6, 1.5e6, 60.0, 30.0
PART_AREA, PART_GAP = 15.0, 0.18
HEATER = 1000.0
Q_FLOW = 0.02                        # m3/s of outdoor air passing through both rooms (72 m3/h)
V1 = V2 = 60.0


def g(x, digits=4):
    return f'{x:.{digits}g}'


def pct(x, digits=3):
    return f'{100 * x:.{digits}g}'


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def partition_g12():
    r_gyp = ev.r_layer(ev.layer('gypsum', 0.0125))
    u = 1.0 / (2 * ev.RSI + 2 * r_gyp + PART_GAP)
    return u, PART_AREA * u


# --- L2-15 -----------------------------------------------------------------------------------------------------

def loads_rows():
    g_env = vent.envelope_g()
    rows = []
    for n in ACH_LIST:
        q = vent.flow_from_ach(n, VOLUME)
        gv = vent.vol_heat_capacity(273.15, 0.0) * q
        rows.append({'n': n, 'q_h': q * 3600, 'gv': gv, 'share': gv / (g_env + gv), 'winter': gv * 20.0})
    return g_env, rows


def summer_rows():
    out = []
    for n in (0.5, 2.0):
        l = vent.vent_loads(vent.flow_from_ach(n, VOLUME), 32.0, 0.6, 26.0, 0.5)
        out.append({'n': n, **l})
    return out


def reversal_rows():
    rows = []
    for t in (22.0, 24.0, 26.0, 28.0):
        l = vent.vent_loads(vent.flow_from_ach(1.0, VOLUME), t, 0.9, 26.0, 0.5)
        rows.append({'t': t, **l})
    return rows


def co2_rows():
    rows = []
    for n in (0.3, 0.5, 1.0, 2.0):
        q = vent.flow_from_ach(n, VOLUME)
        t1000 = vent.co2_time_to(1000.0, 420.0, q, VOLUME, GEN)
        rows.append({'n': n, 'css': vent.co2_steady(q, GEN), 'tau': 1.0 / n, 't1000': None if t1000 is None else t1000 / 3600.0,
                     'c1': vent.co2_at(3600.0, 420.0, q, VOLUME, GEN), 'c8': vent.co2_at(8 * 3600.0, 420.0, q, VOLUME, GEN)})
    return rows


def per_person():
    q = vent.G_PERSON / ((1000.0 - 420.0) * 1e-6)
    kg_day_lps = 1.0 / 0.04401 * 8.314462618 * 293.15 / 101325.0 * 1000.0 / 86400.0
    return {'q_ls': q * 1000.0, 'q_m3h': q * 3600.0, 'kg_day_lps': kg_day_lps}


DECAY_CASES = ((0.5, (1.0, 4.0, 8.0)), (2.0, (1.0, 2.0, 4.0)))


def decay_rows():
    rows = []
    for n_true, windows in DECAY_CASES:
        for w in windows:
            cell = {}
            cell['log'] = vent.decay_trials('log', n_true, C0, vent.C_OUT, w, DT_MIN, SIGMA, SEEDS, vent.C_OUT, 0.0)
            cell['wrong'] = vent.decay_trials('log', n_true, C0, vent.C_OUT, w, DT_MIN, SIGMA, SEEDS, C_OUT_WRONG, 0.0)
            cell['floor'] = vent.decay_trials('log', n_true, C0, vent.C_OUT, w, DT_MIN, SIGMA, SEEDS, vent.C_OUT, FLOOR_SIGMA)
            cell['free'] = vent.decay_trials('free', n_true, C0, vent.C_OUT, w, DT_MIN, SIGMA, SEEDS)
            rows.append({'n': n_true, 'w': w, **cell})
    return rows


def decay_sweep():
    ws = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)
    out = {'w': ws}
    for key, args in (('log', ('log', vent.C_OUT, 0.0)), ('floor', ('log', vent.C_OUT, FLOOR_SIGMA)), ('free', ('free', None, 0.0))):
        out[key] = [vent.decay_trials(args[0], 2.0, C0, vent.C_OUT, w, DT_MIN, SIGMA, SEEDS, args[1], args[2])[0] for w in ws]
    return out


def inverse_rows():
    rows = []
    for n in (0.5, 1.0, 2.0, 4.0):
        dc = GEN / vent.flow_from_ach(n, VOLUME) * 1e6
        rows.append({'n': n, 'dc': dc, 'minus': vent.steady_inverse_error(dc, -50.0), 'plus': vent.steady_inverse_error(dc, 50.0)})
    return rows


def infiltration():
    t_in, t_out = 293.15, 273.15
    dp = vent.stack_dp(3.0, t_in, t_out)
    wiki = 0.0342 * 101325.0 * 3.0 * (1.0 / t_out - 1.0 / t_in)
    exp_rows = []
    for nexp in (0.5, 0.65, 1.0):
        c = vent.leak_coefficient(5.0, VOLUME, nexp)
        q, zn, dp0 = vent.one_zone_stack(c, c, 3.0, t_in, t_out, nexp)
        exp_rows.append({'n': nexp, 'c': c, 'ach': q * 3600 / VOLUME, 'ratio': 5.0 / (q * 3600 / VOLUME), 'zn': zn})
    c = vent.leak_coefficient(5.0, VOLUME, 0.65)
    dt_rows = []
    for dt in (5.0, 10.0, 20.0, 30.0):
        q, _, _ = vent.one_zone_stack(c, c, 3.0, 273.15 + dt, 273.15, 0.65)
        dt_rows.append({'dt': dt, 'dp': vent.stack_dp(3.0, 273.15 + dt, 273.15), 'ach': q * 3600 / VOLUME})
    zn_low = vent.one_zone_stack(3 * c, c, 3.0, t_in, t_out, 0.65)[1]
    zn_up = vent.one_zone_stack(c, 3 * c, 3.0, t_in, t_out, 0.65)[1]
    return {'dp': dp, 'wiki': wiki, 'exp': exp_rows, 'dt': dt_rows, 'zn_low': zn_low, 'zn_up': zn_up, 'zn_eq': exp_rows[1]['zn'], 'wind': 0.5 * 1.2 * 5.0 ** 2 * 0.8}


# --- L2-16 -----------------------------------------------------------------------------------------------------

G12_LIST = (0.0, 5.0, None, 100.0, 400.0, 10000.0)      # None = the partition of L2-16 (G12 computed from L1-6 functions)


def eig_rows():
    rows = []
    for g12 in (partition_g12()[1] if x is None else x for x in G12_LIST):
        l1, l2 = vent.eig2(vent.two_room_matrix(C1, C2, G1O, G2O, g12))
        rows.append({'g12': g12, 'tau_long': -1.0 / l1 / 3600.0, 'tau_short': -1.0 / l2 / 3600.0})
    limits = {'t1': C1 / G1O / 3600.0, 't2': C2 / G2O / 3600.0, 'lumped': (C1 + C2) / (G1O + G2O) / 3600.0,
              'fast': C1 * C2 / (C1 + C2) / G12_LIST[-1] / 3600.0}
    return rows, limits


def step_rows(g12):
    a = vent.two_room_matrix(C1, C2, G1O, G2O, g12)
    b = [HEATER / C1, 0.0]
    cl, gl = C1 + C2, G1O + G2O
    rows = []
    for t_h in (0.25, 1.0, 4.0, 24.0):
        x, xss = vent.affine_response(a, b, [0.0, 0.0], t_h * 3600.0)
        rows.append({'t': t_h, 't1': x[0], 't2': x[1], 'lumped': HEATER / gl * (1 - math.exp(-t_h * 3600.0 * gl / cl))})
    return rows, xss, HEATER / gl


def rk4_check(g12):
    a = vent.two_room_matrix(C1, C2, G1O, G2O, g12)
    b = [HEATER / C1, 0.0]

    def f(x):
        return [sum(a[i][j] * x[j] for j in range(2)) + b[i] for i in range(2)]
    num = vent.rk4(f, [0.0, 0.0], 5.0, int(4 * 3600 / 5))
    ex, _ = vent.affine_response(a, b, [0.0, 0.0], 4 * 3600.0)
    return max(abs(p - q) for p, q in zip(num, ex))


def flow_rows(g12):
    rcq = Q_FLOW * vent.vol_heat_capacity(273.15, 0.0)
    rows = []
    for where, b in (('室 1', [-HEATER / C1, 0.0]), ('室 2', [0.0, -HEATER / C2])):
        for direction in (1, -1):
            a = vent.two_room_matrix(C1, C2, G1O, G2O, g12, rcq, direction)
            x = vent.solve_linear(a, b)
            l1, l2 = vent.eig2(a)
            rows.append({'heater': where, 'dir': direction, 't1': x[0], 't2': x[1], 'tau_long': -1 / l1 / 3600.0, 'tau_short': -1 / l2 / 3600.0})
    a0 = vent.two_room_matrix(C1, C2, G1O, G2O, g12)
    none = vent.solve_linear(a0, [-HEATER / C1, 0.0])
    return rcq, rows, none


def co2_series_rows():
    q = vent.flow_from_ach(0.5, VOLUME)
    rows = []
    a = vent.co2_series_matrix(V1, V2, q)
    for src in (1, 2):
        g1, g2 = (GEN, 0.0) if src == 1 else (0.0, GEN)
        x = vent.solve_linear(a, [-g1 / V1 * 1e6, -g2 / V2 * 1e6])
        rows.append({'src': src, 'c1': x[0], 'c2': x[1], 'lumped': GEN / q * 1e6})
    ex = []
    for q12 in (0.0, 0.002, 0.01, 0.05, 0.5):
        a = vent.co2_exchange_matrix(V1, V2, q / 2, q / 2, q12)
        x = vent.solve_linear(a, [-GEN / V1 * 1e6, 0.0])
        l1, l2 = vent.eig2(a)
        ex.append({'q12': q12, 'c1': x[0], 'c2': x[1], 'tau_long': -1 / l1 / 3600.0, 'tau_short': -1 / l2 / 3600.0})
    return rows, ex


NET_CASES = (('排気 100 m³/h を室 2 に', (0.0, 0.0), (0.0, 100.0)), ('排気 100 m³/h を室 1 に', (0.0, 0.0), (100.0, 0.0)),
             ('給気 100 を室 1、排気 100 を室 2', (100.0, 0.0), (0.0, 100.0)), ('給気 100 を室 2、排気 100 を室 1', (0.0, 100.0), (100.0, 0.0)))


def network_rows():
    cl = vent.leak_coefficient(5.0, V1, 0.65, 1)
    rows = []
    for name, s, e in NET_CASES:
        s_, e_ = tuple(v / 3600.0 for v in s), tuple(v / 3600.0 for v in e)
        net = vent.two_room_network(s_, e_, cl, cl, 0.05)
        c = vent.co2_network_steady(net, s_, e_, GEN, 0.0)
        q_out = sum(e_)
        rows.append({'name': name, 'p1': net['p1'], 'p2': net['p2'], 'door': net['q_door'] * 3600.0, 'leak1': net['q_leak1'] * 3600.0,
                     'leak2': net['q_leak2'] * 3600.0, 'c1': c[0], 'c2': c[1], 'lumped': vent.co2_steady(q_out, GEN), 'it': net['iterations'], 'net': net})
    return rows


def data():
    g_env, loads = loads_rows()
    eig, limits = eig_rows()
    u_part, g12 = partition_g12()
    rcq, flow, none = flow_rows(g12)
    series, exchange = co2_series_rows()
    steps, xss, lumped_ss = step_rows(g12)
    return {'g_env': g_env, 'loads': loads, 'summer': summer_rows(), 'reversal': reversal_rows(), 'co2': co2_rows(), 'per_person': per_person(),
            'decay': decay_rows(), 'sweep': decay_sweep(), 'inverse': inverse_rows(), 'infil': infiltration(),
            'u_part': u_part, 'g12': g12, 'eig': eig, 'limits': limits, 'steps': steps, 'xss': xss, 'lumped_ss': lumped_ss, 'rk4': rk4_check(g12),
            'rcq': rcq, 'flow': flow, 'flow_none': none, 'series': series, 'exchange': exchange, 'network': network_rows(),
            'cross90': vent.total_load_crossing(0.9), 'cross70': vent.total_load_crossing(0.7), 'scan': vent.scan_two_room_bounds(20000, 7)}


# --- table rows of the pages ----------------------------------------------------------------------------------

def cell(r):
    med, lo, hi, failed = r
    return f'{100 * med:+.1f} % ({100 * lo:+.0f} 〜 {100 * hi:+.0f})'


def rows_l215(d):
    rows = {}
    rows['loads'] = [f"| {g(r['n'], 2)} | {g(r['q_h'], 3)} | {g(r['gv'], 3)} | {g(100 * r['share'], 3)} | {g(r['winter'], 3)} |" for r in d['loads']]
    rows['summer'] = [f"| {g(r['n'], 2)} | {g(r['sensible'], 4)} | {g(r['latent'], 4)} | {g(r['total'], 4)} |" for r in d['summer']]
    rows['reversal'] = [f"| {g(r['t'], 3)} | {g(r['sensible'] + 0.0, 4)} | {g(r['latent'], 4)} | {g(r['total'], 4)} |" for r in d['reversal']]
    rows['co2'] = [f"| {g(r['n'], 2)} | {g(r['css'], 4)} | {g(r['tau'], 3)} | {'届かない' if r['t1000'] is None else g(r['t1000'], 3)} | {g(r['c1'], 4)} | {g(r['c8'], 4)} |" for r in d['co2']]
    rows['decay'] = [f"| {g(r['n'], 2)} | {g(r['w'], 2)} | {cell(r['log'])} | {cell(r['wrong'])} | {cell(r['floor'])} | {cell(r['free'])} |" for r in d['decay']]
    rows['inverse'] = [f"| {g(r['n'], 2)} | {g(r['dc'], 4)} | {pct(r['minus'], 3)} | {pct(r['plus'], 3)} |" for r in d['inverse']]
    i = d['infil']
    rows['infil_exp'] = [f"| {g(r['n'], 3)} | {g(r['c'], 3)} | {g(r['ach'], 3)} | {g(r['ratio'], 3)} |" for r in i['exp']]
    rows['infil_dt'] = [f"| {g(r['dt'], 3)} | {g(r['dp'], 3)} | {g(r['ach'], 3)} |" for r in i['dt']]
    return rows


def rows_l216(d):
    rows = {}
    rows['eig'] = [f"| {g(round(r['g12'], 2), 6)} | {g(r['tau_long'], 4)} | {g(r['tau_short'], 4)} |" for r in d['eig']]
    rows['steps'] = [f"| {g(r['t'], 3)} | {g(r['t1'], 4)} | {g(r['t2'], 4)} | {g(r['lumped'], 4)} |" for r in d['steps']]
    rows['steps'].append(f"| 定常 | {g(d['xss'][0], 4)} | {g(d['xss'][1], 4)} | {g(d['lumped_ss'], 4)} |")
    lab = {1: '室外 → 室 1 → 室 2 → 室外', -1: '室外 → 室 2 → 室 1 → 室外'}
    rows['flow'] = [f"| {r['heater']} | {lab[r['dir']]} | {g(r['t1'], 4)} | {g(r['t2'], 4)} | {g(r['tau_long'], 4)} | {g(r['tau_short'], 4)} |" for r in d['flow']]
    rows['series'] = [f"| 室 {r['src']} | {g(r['c1'], 4)} | {g(r['c2'], 4)} | {g(r['lumped'], 4)} |" for r in d['series']]
    rows['exchange'] = [f"| {g(r['q12'] * 3600, 4)} | {g(r['c1'] + 0.0, 4)} | {g(abs(r['c2']) if abs(r['c2']) < 1e-9 else r['c2'], 4)} | {g(r['tau_short'], 3)} |" for r in d['exchange']]
    rows['network'] = [f"| {r['name']} | {g(r['p1'], 3)} | {g(r['p2'], 3)} | {g(r['door'], 3)} | {g(r['c1'], 4)} | {g(r['c2'], 4)} |" for r in d['network']]
    return rows


def row_of(rows, **kw):
    return [r for r in rows if all(r[k] == v for k, v in kw.items())][0]


def prose_tokens(d):
    """Numbers that the prose of the pages quotes (the tables are the rows above)."""
    i, pp = d['infil'], d['per_person']
    summer = d['summer'][0]
    co2 = {r['n']: r for r in d['co2']}
    rev = {r['t']: r for r in d['reversal']}
    dec = lambda n, w, k: row_of(d['decay'], n=n, w=w)[k][0]       # median of an estimator
    lo_hi = lambda n, w, k: row_of(d['decay'], n=n, w=w)[k]
    sig_t = math.log((C0 - vent.C_OUT) / SIGMA) / 2.0              # hours until the signal of N = 2 equals the noise
    q05 = vent.flow_from_ach(0.5, VOLUME)
    four = vent.co2_steady(q05, 2 * GEN)
    exp = {r['n']: r for r in i['exp']}
    net = {r['name']: r for r in d['network']}
    st = {r['t']: r for r in d['steps']}
    fl = {(r['heater'], r['dir']): r for r in d['flow']}
    eg = d['eig']
    mid = eg[2]
    sgn = lambda x, digits=0: f'{x:+.{digits}f}'
    l215 = [g(d['g_env'], 4), g(vent.vol_heat_capacity(293.15, 0.0) / 3600.0, 3), g(vent.vol_heat_capacity(273.15, 0.0) / 3600.0, 3),
            g(summer['latent'] / summer['sensible'], 3), g(100 * summer['latent'] / summer['total'], 3),
            sgn(rev[22.0]['sensible']), sgn(rev[22.0]['latent']), sgn(rev[22.0]['total']), g(d['cross90'], 4), g(d['cross70'], 4),
            g(pp['kg_day_lps'], 2), g(co2[0.5]['t1000'], 2), g(co2[0.3]['t1000'], 3), g(co2[1.0]['css'], 3),
            g(GEN / VOLUME * 3600 * 1e6, 3), g(co2[0.5]['c1'], 4), g(co2[0.5]['c1'] - 420.0, 3), g(pp['q_ls'], 3), f"{pp['q_m3h']:.1f}", g(four, 4), g(co2[0.5]['css'], 4),
            sgn(100 * dec(2.0, 4.0, 'log'), 1), g(sig_t, 3), sgn(100 * dec(2.0, 4.0, 'floor'), 1), sgn(100 * dec(2.0, 4.0, 'free'), 1),
            sgn(100 * dec(0.5, 8.0, 'log'), 1), sgn(100 * dec(0.5, 8.0, 'floor'), 1),
            sgn(100 * dec(0.5, 1.0, 'wrong'), 0), sgn(100 * dec(0.5, 8.0, 'wrong'), 0),
            sgn(100 * lo_hi(0.5, 1.0, 'free')[1], 0), sgn(100 * lo_hi(0.5, 1.0, 'free')[2], 0),
            g(i['dp'], 4), g(i['wiki'], 4), g(vent.G0 / psychro.R_A, 4), g(i['zn_eq'], 3), g(i['zn_low'], 2), g(i['zn_up'], 3),
            g(exp[0.5]['ach'] / exp[1.0]['ach'], 2), g(i['wind'], 2), g(i['dp'], 2),
            g(exp[0.5]['ratio'], 3), g(exp[1.0]['ratio'], 3)]
    l216 = [g(d['u_part'], 4), g(d['g12'], 4), g(d['limits']['t2'], 4), g(d['limits']['t1'], 3), g(d['limits']['lumped'], 4), g(d['limits']['fast'], 3),
            g(mid['tau_long'], 4), g(mid['tau_short'], 4), g(st[1.0]['t1'] / st[1.0]['lumped'], 3), g(st[1.0]['lumped'] / st[1.0]['t2'], 2),
            g(d['xss'][0], 4), g(d['xss'][1], 4), g(d['lumped_ss'], 4), g(d['rk4'], 2), f"{d['rcq']:.1f}",
            g(fl[('室 1', 1)]['tau_long'], 4), g(fl[('室 1', 1)]['tau_short'], 4), g(fl[('室 1', 1)]['t2'], 4), g(fl[('室 1', -1)]['t2'], 4), g(d['flow_none'][1], 4),
            g(net['排気 100 m³/h を室 2 に']['door'], 3), g(net['排気 100 m³/h を室 2 に']['c1'], 4), g(net['排気 100 m³/h を室 1 に']['door'], 3),
            g(net['排気 100 m³/h を室 1 に']['c1'], 3), g(net['排気 100 m³/h を室 2 に']['lumped'], 3),
            g(d['network'][0]['leak1'], 3)]
    return {'l215': l215, 'l216': l216}


def all_rows(d):
    return {**rows_l215(d), **rows_l216(d), **{f'prose_{k}': v for k, v in prose_tokens(d).items()}}


# --- figures ---------------------------------------------------------------------------------------------------

def figures(out, d):
    ts = [0.25 * k for k in range(0, 49)]
    series = []
    colors = ('#1f6fb2', '#c1121f', '#2a9d8f', '#8d6e00')
    for n, color in zip((0.3, 0.5, 1.0, 2.0), colors):
        q = vent.flow_from_ach(n, VOLUME)
        series.append({'name': f'N = {n} /h', 'x': ts, 'y': [vent.co2_at(t * 3600, 420.0, q, VOLUME, GEN) for t in ts], 'color': color, 'dash': ''})
    svgplot.line_chart(out / 'l215_co2.svg', series, title='CO2 of one room with two people', desc='CO2 concentration in ppm against time in hours after two people enter a 120 cubic metre room that starts at 420 ppm, for four air change rates; the horizontal line is 1000 ppm.',
                       x_label='time (h)', y_label='CO2 (ppm)', hlines=[(1000.0, '1000 ppm', '2 3')])
    sw = d['sweep']
    svgplot.line_chart(out / 'l215_decay.svg', [
        {'name': 'log fit, true outdoor value', 'x': list(sw['w']), 'y': [100 * v for v in sw['log']], 'color': '#c1121f', 'dash': ''},
        {'name': 'log fit, points below 3 sigma dropped', 'x': list(sw['w']), 'y': [100 * v for v in sw['floor']], 'color': '#1f6fb2', 'dash': '7 4'},
        {'name': 'three-parameter fit', 'x': list(sw['w']), 'y': [100 * v for v in sw['free']], 'color': '#2a9d8f', 'dash': '2 3'}],
        title='Median error of the decay method against the record length', desc='Median relative error in percent of the estimated air change rate over 200 seeded noisy records (true rate 2 per hour, noise 20 ppm, one sample per 5 minutes) against the length of the record in hours, for three estimators.',
        x_label='record length (h)', y_label='median error of N (%)')
    gs = [10 ** (-1 + 0.25 * k) for k in range(0, 21)]
    longs, shorts = [], []
    for g12 in gs:
        l1, l2 = vent.eig2(vent.two_room_matrix(C1, C2, G1O, G2O, g12))
        longs.append(-1 / l1 / 3600.0)
        shorts.append(-1 / l2 / 3600.0)
    lg = [math.log10(x) for x in gs]
    svgplot.line_chart(out / 'l216_tau.svg', [
        {'name': 'longer time constant', 'x': lg, 'y': longs, 'color': '#c1121f', 'dash': ''},
        {'name': 'shorter time constant', 'x': lg, 'y': shorts, 'color': '#1f6fb2', 'dash': '7 4'}],
        title='Time constants of two rooms against the partition conductance', desc='The two time constants in hours of two rooms joined by a conductance, against log10 of that conductance in W per K; the horizontal line is the time constant of the two rooms taken as one.',
        x_label='log10 of the partition conductance G12 (W/K)', y_label='time constant (h)', hlines=[(d['limits']['lumped'], 'one room', '2 3')], y_min=0.0)
    a = vent.two_room_matrix(C1, C2, G1O, G2O, d['g12'])
    b = [HEATER / C1, 0.0]
    hs = [0.5 * k for k in range(0, 97)]
    t1, t2, lump = [], [], []
    cl, gl = C1 + C2, G1O + G2O
    for h in hs:
        x, _ = vent.affine_response(a, b, [0.0, 0.0], h * 3600)
        t1.append(x[0])
        t2.append(x[1])
        lump.append(HEATER / gl * (1 - math.exp(-h * 3600 * gl / cl)))
    svgplot.line_chart(out / 'l216_step.svg', [
        {'name': 'room 1 (heated)', 'x': hs, 'y': t1, 'color': '#c1121f', 'dash': ''},
        {'name': 'room 2', 'x': hs, 'y': t2, 'color': '#1f6fb2', 'dash': ''},
        {'name': 'both rooms as one', 'x': hs, 'y': lump, 'color': '#555555', 'dash': '7 4'}],
        title='Heating one of two rooms', desc='Temperature rise in kelvin of two rooms against time in hours when 1 kW heats room 1 only, and the rise of the same two rooms taken as one room with the summed capacity and conductance.',
        x_label='time (h)', y_label='temperature rise (K)', y_min=0.0)


def check(d):
    errors = []
    if abs(d['infil']['dp'] / d['infil']['wiki'] - 1) > 2e-3:
        errors.append('stack pressure against the formula of the source')
    for r in d['summer'] + d['reversal']:
        if abs(r['total'] - r['dh']) > 1e-9 * max(1.0, abs(r['dh'])):
            errors.append('sensible + latent differs from the enthalpy difference')
    if d['rk4'] > 1e-6:
        errors.append('RK4 against the exact two-room response')
    for r in d['network']:
        if r['it'] > 20:
            errors.append('network iterations')
        net = r['net']
    return errors


def build(out):
    out = Path(out)
    d = data()
    errors = check(d)
    if errors:
        raise AssertionError('; '.join(errors))
    figures(out, d)
    write_csv(out / 'l215_loads.csv', ('ach_per_h', 'flow_m3_per_h', 'g_vent_w_per_k', 'share_of_total_g', 'winter_load_w_20k'),
              [(r['n'], repr(r['q_h']), repr(r['gv']), repr(r['share']), repr(r['winter'])) for r in d['loads']])
    write_csv(out / 'l215_co2.csv', ('ach_per_h', 'css_ppm', 'tau_h', 'time_to_1000ppm_h', 'c_1h_ppm', 'c_8h_ppm'),
              [(r['n'], repr(r['css']), repr(r['tau']), '' if r['t1000'] is None else repr(r['t1000']), repr(r['c1']), repr(r['c8'])) for r in d['co2']])
    write_csv(out / 'l215_decay.csv', ('n_true_per_h', 'window_h', 'method', 'median_err', 'p5_err', 'p95_err', 'failed'),
              [(r['n'], r['w'], m, repr(r[m][0]), repr(r[m][1]), repr(r[m][2]), r[m][3]) for r in d['decay'] for m in ('log', 'wrong', 'floor', 'free')])
    write_csv(out / 'l215_infiltration.csv', ('exponent', 'c_m3_per_s_pa_n', 'ach_natural_dT20', 'ach50_over_natural'),
              [(r['n'], repr(r['c']), repr(r['ach']), repr(r['ratio'])) for r in d['infil']['exp']])
    write_csv(out / 'l216_eigen.csv', ('g12_w_per_k', 'tau_long_h', 'tau_short_h'), [(r['g12'], repr(r['tau_long']), repr(r['tau_short'])) for r in d['eig']])
    write_csv(out / 'l216_flow.csv', ('heater', 'direction', 't1_k', 't2_k', 'tau_long_h', 'tau_short_h'),
              [(r['heater'], r['dir'], repr(r['t1']), repr(r['t2']), repr(r['tau_long']), repr(r['tau_short'])) for r in d['flow']])
    write_csv(out / 'l216_network.csv', ('case', 'p1_pa', 'p2_pa', 'door_m3_per_h', 'leak1_m3_per_h', 'leak2_m3_per_h', 'c1_ppm', 'c2_ppm', 'c_one_room_ppm'),
              [(r['name'], repr(r['p1']), repr(r['p2']), repr(r['door']), repr(r['leak1']), repr(r['leak2']), repr(r['c1']), repr(r['c2']), repr(r['lumped'])) for r in d['network']])
    (out / 'README.md').write_text('\n'.join([
        '# data/hvac-vent', '',
        'Ventilation and multi-room experiments of the hvac deep dive (L2-15, L2-16), standard library only (src/Python/hvac/vent.py), written by src/Python/figures/fig_hvac_vent.py.', '',
        '- No omc run.  The CO2 generation per person (0.005 L/s), the outdoor value (420 ppm), the leak exponents and coefficients, the door coefficient and the partition are assumptions of the pages.',
        '- The decay-method records are synthetic (seeded Gaussian noise, seeds 1-200); nothing is measured.',
        '- build() stops when the stack pressure differs from the formula of the source by more than 0.2 %, when sensible + latent differs from the enthalpy difference, '
        'when RK4 differs from the exact two-room response by more than 1e-6 K, or when the network iteration needs more than 20 steps.', ''
    ]), encoding='utf-8')
    return {'rows': all_rows(d), 'data': d}


def CLAIMS(values):
    return [line for lines in values['rows'].values() for line in lines]


if __name__ == '__main__':
    if '--rows' in sys.argv:
        dd = data()
        for name, lines in all_rows(dd).items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
        print('per_person', dd['per_person'])
        print('flow_none', dd['flow_none'], 'rcq', dd['rcq'])
        print('infil', dd['infil'])
        print('sweep', dd['sweep'])
        print('limits', dd['limits'], 'xss', dd['xss'], dd['lumped_ss'])
        print('summer', dd['summer'])
        print('loads g_env', dd['g_env'])
        print('network', [(r['name'], r['leak1'], r['leak2'], r['lumped']) for r in dd['network']])
    else:
        (ROOT / 'data' / TOPIC).mkdir(parents=True, exist_ok=True)
        build(ROOT / 'data' / TOPIC)
