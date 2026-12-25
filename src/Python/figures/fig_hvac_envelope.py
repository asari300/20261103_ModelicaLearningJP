#!/usr/bin/env python3
"""HVAC deep dive, envelope (S220): L1-6 wall heat transmission, L2-12 conduction in a layered wall, L2-13 convection and radiation.

Standard library only; src/Python/hvac/envelope.py does the physics.  No omc is used for these pages.  build() writes data/hvac-envelope/
(CSV, SVG, README.md) and returns the table rows that the pages contain verbatim.

    python3 src/Python/figures/fig_hvac_envelope.py --rows      # print the table rows of the pages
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

TOPIC = 'hvac-envelope'
CHAPTERS = ('book/deep-dive/hvac/l1-6-wall-heat-transmission.md', 'book/deep-dive/hvac/l2-12-wall-finite-difference.md',
            'book/deep-dive/hvac/l2-13-convection-radiation.md')

T_IN, T_OUT = 293.15, 273.15
PERIODS = (3600.0, 86400.0, 604800.0)
CELLS = (1, 2, 4, 8, 16, 32, 64)
EPS_WALL = 0.9
T_REF = 293.15


def c(t):
    return t - 273.15


def g(x, digits=4):
    return f'{x:.{digits}g}'


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


# --- constructions --------------------------------------------------------------------------------------------

def constructions():
    return {'wall': ev.wall('inside'), 'roof': [ev.layer('concrete', 0.15), ev.layer('insulation', 0.10), ev.layer('gypsum', 0.0125)],
            'window': [ev.layer('glass', 0.006)], 'bare': [ev.layer('concrete', 0.15), ev.layer('gypsum', 0.0125)]}


# --- L1-6 -----------------------------------------------------------------------------------------------------

def l16():
    cons = constructions()
    out = {}
    wall_in, wall_out = ev.wall('inside'), ev.wall('outside')
    out['r_layers'] = [(lay['name'], lay['d'], lay['k'], ev.r_layer(lay)) for lay in wall_in]
    out['r_total'], out['u'] = ev.r_total(wall_in), ev.u_value(wall_in)
    out['u_outside'] = ev.u_value(wall_out)
    out['profile'] = {k: ev.profile(w, T_OUT, T_IN) for k, w in (('inside', wall_in), ('outside', wall_out))}
    out['dew'] = psychro.t_dew(psychro.x_from_phi(T_IN, 0.5))
    out['thickness'] = []
    u0 = ev.u_value(cons['bare'])
    for d in (0.0, 0.025, 0.05, 0.1, 0.2):
        lay = cons['bare'] if d == 0 else ev.wall('inside', d_ins=d)
        out['thickness'].append({'d': d, 'u': ev.u_value(lay), 'ratio': ev.u_value(lay) / u0})
    parts = [('wall', 90.0), ('roof', 40.0), ('window', 8.0)]
    out['parts'] = [(n, a, ev.u_value(cons[n])) for n, a in parts]
    out['g'] = ev.envelope_g([(a, u) for _, a, u in out['parts']])
    out['window_surface'] = ev.profile(cons['window'], T_OUT, T_IN)[-2]
    wiki = [{'d': 0.10, 'k': 0.77}, {'d': 0.05, 'k': 0.04}, {'d': 0.10, 'k': 1.13}]
    out['wiki'] = (ev.r_total(wiki), ev.u_value(wiki))
    out['capacity'] = ev.areal_capacity(wall_in)
    return out


# --- L2-12 ----------------------------------------------------------------------------------------------------

def explicit_rows():
    rows = []
    for bi, fo in ((0.0, 0.4), (0.0, 0.5), (0.0, 0.52), (2.0, 0.2), (2.0, 0.3), (2.0, 0.4)):
        lam = ev.power_iteration(lambda v, b=bi: ev.laplacian_apply(v, b), 21)
        rows.append({'bi': bi, 'fo': fo, 'factor': abs(1 - fo * lam), 'max_t': ev.explicit_run(20, fo, bi, 300)})
    return rows


def critical_rows():
    return [{'bi': bi, 'crit': ev.critical_fo(20, bi), 'half': 1 / (2 * (1 + bi)), 'one': 1 / (1 + bi)} for bi in (0.0, 0.5, 1.0, 2.0, 5.0)]


def dt_rows():
    rows = []
    for name, dx in (('concrete', 0.010), ('insulation', 0.005), ('gypsum', 0.0025)):
        k, rho, cp = ev.MATERIALS[name]
        alpha = k / (rho * cp)
        bi = dx / k / ev.RSI
        fo = ev.critical_fo(20, bi)
        rows.append({'name': name, 'dx': dx, 'alpha': alpha, 'bi': bi, 'fo': fo, 'dt': fo * dx * dx / alpha})
    return rows


def convergence(period, order='inside'):
    om = 2 * math.pi / period
    w = ev.wall(order)
    u = ev.u_value(w)
    qx, _ = ev.exact_response(w, om)
    lag_x = ev.lag_hours_continued(lambda o: ev.exact_response(w, o)[0], period)    # S224: the phase is continued from long periods, not folded into one period
    rows, prev = [], None
    for m in CELLS:
        q, _ = ev.rc_response(w, m, om)
        lag = ev.lag_hours_continued(lambda o, m=m: ev.rc_response(w, m, o)[0], period)
        e_dec, e_lag = abs(q) / abs(qx) - 1.0, (lag - lag_x) * 60.0
        row = {'m': m, 'dec': ev.decrement(q, u), 'lag': lag, 'e_dec': e_dec, 'e_lag': e_lag,
               'o_dec': math.log2(abs(prev[0]) / abs(e_dec)) if prev else None, 'o_lag': math.log2(abs(prev[1]) / abs(e_lag)) if prev else None}
        prev = (e_dec, e_lag)
        rows.append(row)
    return {'exact_dec': ev.decrement(qx, u), 'exact_lag': lag_x, 'rows': rows}


def position_rows():
    rows = []
    for period in PERIODS:
        om = 2 * math.pi / period
        row = {'period': period}
        for order in ('inside', 'outside'):
            w = ev.wall(order)
            q, _ = ev.exact_response(w, om)
            row[order] = (ev.decrement(q, ev.u_value(w)), ev.lag_hours_continued(lambda o, w=w: ev.exact_response(w, o)[0], period))
        rows.append(row)
    return rows


def time_domain_rows():
    rows = []
    for period, dt in ((86400.0, 600.0), (3600.0, 10.0)):
        om = 2 * math.pi / period
        w = ev.wall('inside')
        for m in (1, 3):
            td = ev.time_domain_response(w, m, period, 40, dt)
            fr, _ = ev.rc_response(w, m, om)
            rows.append({'period': period, 'm': m, 'dt': dt, 'rel': abs(td - fr) / abs(fr)})
    return rows


def thick_slab():
    """2 m concrete slab, surface resistances ~0: |q_in| = 2 k |gamma| exp(-L/delta) for the far side held at the room air temperature."""
    om = 2 * math.pi / 86400.0
    k, rho, cp = ev.MATERIALS['concrete']
    alpha = k / (rho * cp)
    delta = math.sqrt(2 * alpha / om)
    q, _ = ev.exact_response([ev.layer('concrete', 2.0)], om, rsi=1e-9, rse=1e-9)
    approx = 2 * k * math.sqrt(2) / delta * math.exp(-2.0 / delta)
    return {'delta': delta, 'q': abs(q), 'approx': approx, 'ratio_x': math.exp(-0.15 / delta), 'lag_x': 0.15 / delta / om / 3600.0}


# --- L2-13 ----------------------------------------------------------------------------------------------------

def rad_rows():
    rows = []
    for dt in (1.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0):
        ts = T_REF + dt
        ex = ev.h_rad_exact(EPS_WALL, ts, T_REF)
        lin_m = ev.h_rad_lin(EPS_WALL, 0.5 * (ts + T_REF))
        lin_r = ev.h_rad_lin(EPS_WALL, T_REF)
        rows.append({'dt': dt, 'exact': ex, 'lin_m': lin_m, 'err_m': lin_m / ex - 1.0, 'err_r': lin_r / ex - 1.0})
    return rows


def emissivity_rows():
    rows = []
    for e1, e2, ar in ((0.9, 0.9, 1.0), (0.9, 0.05, 1.0), (0.9, 0.9, 0.01), (0.9, 0.2, 0.01)):
        eff = ev.eff_emissivity_two_surfaces(e1, e2, ar)
        q = ev.radiosity_net_flux(e1, e2, ar, 1.0, 303.15, 293.15)
        rows.append({'e1': e1, 'e2': e2, 'ar': ar, 'eff': eff, 'solve': q / (ar * ev.SIGMA * (303.15 ** 4 - 293.15 ** 4))})
    return rows


def conv_rows():
    nat = [{'dt': d, 'h': ev.h_nat_wall(d)} for d in (0.5, 1.0, 2.0, 5.0, 10.0, 20.0)]
    forced = [{'v': v, 'h': ev.h_forced_ext(v, 10.0)} for v in (0.5, 1.0, 3.0, 5.0, 10.0)]
    return nat, forced


def surface_rows():
    cons = constructions()
    rows = []
    for key, label, eps in (('wall', 'wall', 0.9), ('bare', 'bare', 0.9), ('window', 'window', 0.9), ('window', 'window_lowe', 0.1)):
        rr = ev.r_total(cons[key]) - ev.RSI
        row = {'label': label, 'eps': eps}
        for mode in ('standard', 'fixed', 'natural'):
            ts, h, u = ev.inner_surface(rr, T_IN, T_OUT, eps, mode)
            row[mode] = (c(ts), h, u)
        rows.append(row)
    return rows


def outer_rows():
    cons = constructions()
    rows = []
    hr = ev.h_rad_lin(0.9, T_OUT)
    for v in (0.5, 3.0, 10.0):
        ho = ev.h_forced_ext(v, 10.0) + ev.h_nat_wall(1.0) + hr
        row = {'v': v, 'ho': ho, 'rse': 1.0 / ho}
        for key in ('wall', 'window'):
            row[key] = ev.u_value(cons[key], rse=1.0 / ho)
        rows.append(row)
    ref = {key: ev.u_value(cons[key]) for key in ('wall', 'window')}
    return rows, ref, hr


def operative_rows():
    cons = constructions()
    hr = ev.h_rad_lin(0.9, T_REF)
    rows = []
    for key in ('wall', 'bare'):
        rr = ev.r_total(cons[key]) - ev.RSI
        ts, _, _ = ev.inner_surface(rr, T_IN, T_OUT, 0.9, 'standard')
        mrt = 0.75 * T_IN + 0.25 * ts
        rows.append({'key': key, 'ts': ts, 'mrt': mrt, 'to': ev.operative_temperature(T_IN, mrt, 3.0, hr)})
    return rows, hr


def data():
    return {'l16': l16(), 'explicit': explicit_rows(), 'critical': critical_rows(), 'dt': dt_rows(), 'conv24': convergence(86400.0), 'conv1': convergence(3600.0),
            'position': position_rows(), 'td': time_domain_rows(), 'thick': thick_slab(), 'rad': rad_rows(), 'emis': emissivity_rows(), 'surface': surface_rows(),
            'outer': outer_rows(), 'operative': operative_rows(), 'conv': conv_rows()}


# --- table rows of the pages ----------------------------------------------------------------------------------

JA = {'concrete': 'コンクリート', 'insulation': '断熱材', 'gypsum': '石膏ボード'}


def rows_l16(d):
    s, rows = d['l16'], {}
    rows['layers'] = [f"| {JA[n]} | {g(dd * 1000, 4)} | {g(k, 3)} | {g(r, 4)} |" for n, dd, k, r in s['r_layers']]
    rows['layers'] += [f"| 合計（表面の 0.04 と 0.13 を含む） | | | {g(s['r_total'], 4)} |"]
    p = s['profile']
    labels = ('外気', '外側の表面', '境界 1', '境界 2', '室内側の表面', '室内空気')
    rows['profile'] = [f"| {lab} | {g(c(a), 4)} | {g(c(b), 4)} |" for lab, a, b in zip(labels, p['inside'], p['outside'])]
    rows['thickness'] = [f"| {g(r['d'] * 1000, 4)} | {g(r['u'], 4)} | {g(r['ratio'], 3)} |" for r in s['thickness']]
    rows['parts'] = [f"| {JA2[n]} | {g(a, 3)} | {g(u, 4)} | {g(a * u, 4)} |" for n, a, u in s['parts']] + [f"| 合計 | | | {g(s['g'], 4)} |"]
    return rows


JA2 = {'wall': '外壁（内断熱）', 'roof': '屋根', 'window': '窓（単板ガラス 6 mm）'}


def rows_l212(d):
    rows = {}
    rows['explicit'] = [f"| {g(r['bi'], 2)} | {g(r['fo'], 2)} | {g(r['factor'], 4)} | {g(r['max_t'], 3)} |" for r in d['explicit']]
    rows['critical'] = [f"| {g(r['bi'], 2)} | {g(r['crit'], 4)} | {g(r['half'], 3)} | {g(r['one'], 3)} |" for r in d['critical']]
    rows['dt'] = [f"| {JA[r['name']]} | {g(r['dx'] * 1000, 3)} | {g(r['alpha'] * 1e7, 3)} | {g(r['bi'], 3)} | {g(r['fo'], 3)} | {g(r['dt'], 3)} |" for r in d['dt']]
    for key in ('conv24', 'conv1'):
        lines = []
        for r in d[key]['rows']:
            od = '（基準なし）' if r['o_dec'] is None else g(r['o_dec'], 3)
            ol = '（基準なし）' if r['o_lag'] is None else g(r['o_lag'], 3)
            lines.append(f"| {r['m']} | {3 * r['m']} | {g(r['dec'], 4)} | {g(r['lag'], 4)} | {g(100 * r['e_dec'], 3)} | {od} | {g(r['e_lag'], 3)} | {ol} |")
        lines.append(f"| 解析解 | | {g(d[key]['exact_dec'], 4)} | {g(d[key]['exact_lag'], 4)} | | | | |")
        rows[key] = lines
    rows['position'] = []
    for r in d['position']:
        i, o = r['inside'], r['outside']
        rows['position'].append(f"| {g(r['period'] / 3600, 4)} | {g(i[0], 4)} | {g(i[1], 4)} | {g(o[0], 4)} | {g(o[1], 4)} |")
    return rows


def rows_l213(d):
    rows = {}
    rows['rad'] = [f"| {g(r['dt'], 3)} | {g(r['exact'], 4)} | {g(r['lin_m'], 4)} | {g(100 * r['err_m'], 2)} | {g(100 * r['err_r'], 2)} |" for r in d['rad']]
    rows['emis'] = [f"| {g(r['e1'], 2)} | {g(r['e2'], 2)} | {g(r['ar'], 2)} | {g(r['eff'], 4)} | {g(r['solve'], 4)} |" for r in d['emis']]
    nat, forced = d['conv']
    rows['nat'] = [f"| {g(r['dt'], 3)} | {g(r['h'], 3)} |" for r in nat]
    rows['forced'] = [f"| {g(r['v'], 3)} | {g(r['h'], 3)} |" for r in forced]
    labels = {'wall': '外壁（内断熱）', 'bare': 'コンクリートと石膏ボードだけ', 'window': '単板ガラス（ε = 0.9）', 'window_lowe': '単板ガラス（ε = 0.1、仮定）'}
    rows['surface'] = []
    for r in d['surface']:
        s, f, n = r['standard'], r['fixed'], r['natural']
        rows['surface'].append(f"| {labels[r['label']]} | {g(s[2], 4)} | {g(f[2], 4)} | {g(n[2], 4)} | {g(s[0], 4)} | {g(n[0], 4)} | {g(n[1], 3)} |")
    outer, ref, _ = d['outer']
    rows['outer'] = [f"| {g(r['v'], 3)} | {g(r['ho'], 3)} | {g(r['rse'], 3)} | {g(r['wall'], 4)} | {g(r['window'], 4)} |" for r in outer]
    ops, _ = d['operative']
    lab2 = {'wall': '断熱した外壁', 'bare': '断熱なしの外壁'}
    rows['operative'] = [f"| {lab2[r['key']]} | {g(c(r['ts']), 4)} | {g(c(r['mrt']), 4)} | {g(c(r['to']), 4)} |" for r in ops]
    return rows


def sci(x, digits):
    return format(x, f'.{digits}e').replace('e+0', 'e').replace('e-0', 'e-')


def prose_tokens(d):
    """Numbers that the prose of the pages quotes (the tables are the rows above)."""
    s, cons = d['l16'], constructions()
    u_w, u_win = ev.u_value(cons['wall']), ev.u_value(cons['window'])
    r_ins = ev.r_layer(ev.layer('insulation', 0.05))
    lam_d = [1.0 / ev.r_layer(lay) for lay in cons['wall']]
    thick = {round(r['d'], 3): r['u'] for r in s['thickness']}
    td = max(r['rel'] for r in d['td'])
    th = d['thick']
    om1 = 2 * math.pi / 3600.0
    k, rho, cp = ev.MATERIALS['concrete']
    delta1 = math.sqrt(2 * (k / (rho * cp)) / om1)
    surf = {r['label']: r for r in d['surface']}
    ops = {r['key']: r for r in d['operative'][0]}
    outer = d['outer'][0]
    area = 90 + 40 + 8
    return {
        'l16': [g(c(s['dew']), 3), g(c(s['window_surface']), 3), g(s['wiki'][0], 4), g(s['wiki'][1], 4), sci(s['capacity'], 2), sci(s['capacity'] * 90, 1),
                f"{round(s['capacity'] * 90 / 1e6)} 倍", f'{round(u_win / u_w)} 倍', f'{g(100 * 8 / area, 2)} %', f"{round(100 * 8 * u_win / s['g'])} %",
                g(s['r_total'] - r_ins, 3), g(thick[0.1] / thick[0.05], 3), g(sum(lam_d), 4), f'{round(sum(lam_d) / u_w)} 倍', g(1 / 0.006, 3),
                f'{round((1 / 0.006) / u_win)} 倍', f'{round(100 * 0.17 / (0.006 + 0.17))} %'],
        'l212': [sci(td, 1), sci(th['q'], 3), sci(th['approx'], 3), g(th['delta'], 3), f'{g(100 * delta1, 2)} cm',
                 f"{g(d['conv1']['rows'][0]['dec'] / d['conv1']['exact_dec'], 2)} 倍", f"{g(100 * d['conv1']['exact_dec'], 1)} %"],
        'l213': [sci(ev.SIGMA, 6), g((3 / 1.3) ** 3, 3) + ' K', g(T_IN - (surf['wall']['natural'][0] + 273.15), 3) + ' K', sci(4 * 0.9 * ev.SIGMA * 20 ** 3, 2),
                 g(1 / (0.006 + 0.04 + 1 / 3.0), 3), g(T_IN - ops['bare']['to'], 2) + ' K', g(ev.h_rad_lin(0.9, T_REF), 4), g(d['outer'][2], 4),
                 f"{round(100 * (1 - surf['window_lowe']['natural'][2] / surf['window']['natural'][2]))} %",      # S224: same (natural) treatment on both sides
                 f"{g(100 * (1 - d['emis'][3]['eff'] / 0.9), 2)} %"],
    }


def all_rows(d):
    return {**rows_l16(d), **rows_l212(d), **rows_l213(d), **{f'prose_{k}': v for k, v in prose_tokens(d).items()}}


# --- figures --------------------------------------------------------------------------------------------------

def figures(out, d):
    p = d['l16']['profile']
    wall_in, wall_out = ev.wall('inside'), ev.wall('outside')
    xs = []
    for w in (wall_in, wall_out):
        acc, pos = ev.RSE, [0.0, ev.RSE]
        for lay in w:
            acc += ev.r_layer(lay)
            pos.append(acc)
        pos.append(acc + ev.RSI)
        xs.append(pos)
    svgplot.line_chart(out / 'l16_profile.svg', [
        {'name': 'insulation inside', 'x': xs[0], 'y': [c(t) for t in p['inside']], 'color': '#c1121f', 'dash': ''},
        {'name': 'insulation outside', 'x': xs[1], 'y': [c(t) for t in p['outside']], 'color': '#1f6fb2', 'dash': '7 4'}],
        title='Steady temperature through the wall', desc='Temperature against the cumulative thermal resistance from the outdoor air, for insulation on the room side (solid) and on the outdoor side (dashed) of the concrete; the horizontal line is the dew point of 20 C, 50 percent air.',
        x_label='cumulative resistance from outdoor air (m2 K/W)', y_label='temperature (C)', hlines=[(c(d['l16']['dew']), 'dew point', '2 3')])
    ms = [math.log2(r['m']) for r in d['conv24']['rows']]
    svgplot.line_chart(out / 'l212_convergence.svg', [
        {'name': 'period 24 h', 'x': ms, 'y': [math.log10(abs(r['e_dec'])) for r in d['conv24']['rows']]},
        {'name': 'period 1 h', 'x': ms, 'y': [math.log10(abs(r['e_dec'])) for r in d['conv1']['rows']], 'color': '#c1121f', 'dash': '7 4'}],
        title='Error of the RC amplitude against cells per layer', desc='log10 of the relative error of the heat flux amplitude into the room against log2 of the number of cells per layer, periods 24 h and 1 h.',
        x_label='log2 of cells per layer m', y_label='log10 of relative error')
    ps = [3.4 + 0.1 * i for i in range(0, 26)]      # log10 of the period in s: 0.7 h to 220 h (S224: the range was 3 s to 53 min, where the exact solution overflows)
    inside, outside = [], []
    for lp in ps:
        om = 2 * math.pi / (10 ** lp)
        for order, store in (('inside', inside), ('outside', outside)):
            w = ev.wall(order)
            q, _ = ev.exact_response(w, om)
            store.append(ev.decrement(q, ev.u_value(w)))
    svgplot.line_chart(out / 'l212_position.svg', [
        {'name': 'insulation inside', 'x': ps, 'y': inside, 'color': '#c1121f', 'dash': ''},
        {'name': 'insulation outside', 'x': ps, 'y': outside, 'color': '#1f6fb2', 'dash': '7 4'}],
        title='Heat flux amplitude relative to U against the period', desc='Amplitude of the heat flux into the room divided by the steady value, for a periodic outdoor temperature, against log10 of the period in seconds; insulation inside (solid) and outside (dashed).',
        x_label='log10 of period (s)', y_label='amplitude / steady value', y_min=0.0, y_max=1.1)
    dts = [1.0 * k for k in range(1, 201)]
    svgplot.line_chart(out / 'l213_radiation.svg', [
        {'name': 'linear at mean T', 'x': dts, 'y': [100 * (ev.h_rad_lin(0.9, T_REF + t / 2) / ev.h_rad_exact(0.9, T_REF + t, T_REF) - 1) for t in dts]},
        {'name': 'linear at room T', 'x': dts, 'y': [100 * (ev.h_rad_lin(0.9, T_REF) / ev.h_rad_exact(0.9, T_REF + t, T_REF) - 1) for t in dts], 'color': '#c1121f', 'dash': '7 4'}],
        title='Error of the linearized radiation coefficient', desc='Relative error in percent of 4 eps sigma T^3 against the exact coefficient eps sigma (Ts+Tr)(Ts^2+Tr^2), for T taken as the mean of the two surface temperatures (solid) or as the room temperature (dashed), against the temperature difference.',
        x_label='surface minus room temperature (K)', y_label='error of h_r (%)')
    dts2 = [0.25 * k for k in range(1, 81)]
    svgplot.line_chart(out / 'l213_natural.svg', [
        {'name': 'natural convection 1.3 dT^(1/3)', 'x': dts2, 'y': [ev.h_nat_wall(t) for t in dts2]}],
        title='Natural convection coefficient on a wall', desc='Convection coefficient h = 1.3 |dT|^(1/3) of Buildings 12.1.2 against the wall to air temperature difference; the dashed line is the fixed value 3 W/(m2 K).',
        x_label='wall minus air temperature (K)', y_label='h (W/(m2 K))', hlines=[(3.0, 'fixed value 3', '2 3')], y_min=0.0)


def check(d):
    """Things the pages say; build() raises when one is false."""
    errors = []
    s = d['l16']
    if abs(s['u'] - s['u_outside']) > 1e-15:
        errors.append('U must not depend on the order of the layers')
    if not (abs(s['wiki'][0] - 1.64) < 0.01 and abs(s['wiki'][1] - 0.61) < 0.005):
        errors.append('Wikipedia example')
    if not (s['profile']['inside'][2] < s['dew'] < s['profile']['outside'][2]):
        errors.append('interface temperatures against the dew point')
    for key in ('conv24', 'conv1'):
        for r in d[key]['rows'][-2:]:
            if not 1.9 < r['o_dec'] < 2.1 or not 1.9 < r['o_lag'] < 2.1:
                errors.append(f'{key}: order of convergence')
    for r in d['td']:
        if r['rel'] > 2e-3:
            errors.append(f'time domain vs frequency domain: {r}')
    for r in d['emis']:
        if abs(r['eff'] - r['solve']) > 1e-12:
            errors.append('effective emissivity against radiosity')
    return errors


def build(out):
    out = Path(out)
    d = data()
    errors = check(d)
    if errors:
        raise AssertionError('; '.join(errors))
    figures(out, d)
    s = d['l16']
    write_csv(out / 'l16_layers.csv', ('layer', 'thickness_m', 'k_w_per_m_k', 'r_m2k_per_w'), [(JA_EN[n], repr(dd), repr(k), repr(r)) for n, dd, k, r in s['r_layers']])
    write_csv(out / 'l16_profile.csv', ('position', 'insulation_inside_k', 'insulation_outside_k'),
              [(lab, repr(a), repr(b)) for lab, a, b in zip(('outdoor_air', 'outer_surface', 'interface_1', 'interface_2', 'inner_surface', 'room_air'), s['profile']['inside'], s['profile']['outside'])])
    write_csv(out / 'l16_thickness.csv', ('insulation_m', 'u_w_per_m2k', 'ratio_to_no_insulation'), [(r['d'], repr(r['u']), repr(r['ratio'])) for r in s['thickness']])
    write_csv(out / 'l16_envelope_g.csv', ('part', 'area_m2', 'u_w_per_m2k', 'ua_w_per_k'), [(n, a, repr(u), repr(a * u)) for n, a, u in s['parts']])
    write_csv(out / 'l212_explicit.csv', ('biot', 'fourier', 'step_factor', 'max_t_after_300_steps'), [(r['bi'], r['fo'], repr(r['factor']), repr(r['max_t'])) for r in d['explicit']])
    write_csv(out / 'l212_critical_fo.csv', ('biot', 'critical_fo_measured', 'bound_half', 'bound_one'), [(r['bi'], repr(r['crit']), repr(r['half']), repr(r['one'])) for r in d['critical']])
    for key, name in (('conv24', 'l212_convergence_24h.csv'), ('conv1', 'l212_convergence_1h.csv')):
        write_csv(out / name, ('cells_per_layer', 'decrement', 'lag_h', 'rel_err_decrement', 'order_decrement', 'lag_err_min', 'order_lag'),
                  [(r['m'], repr(r['dec']), repr(r['lag']), repr(r['e_dec']), '' if r['o_dec'] is None else repr(r['o_dec']), repr(r['e_lag']), '' if r['o_lag'] is None else repr(r['o_lag'])) for r in d[key]['rows']])
    write_csv(out / 'l212_position.csv', ('period_s', 'decrement_inside', 'lag_h_inside', 'decrement_outside', 'lag_h_outside'),
              [(r['period'], repr(r['inside'][0]), repr(r['inside'][1]), repr(r['outside'][0]), repr(r['outside'][1])) for r in d['position']])
    write_csv(out / 'l213_radiation.csv', ('delta_t_k', 'h_exact', 'h_linear_mean_t', 'rel_err_mean_t', 'rel_err_room_t'), [(r['dt'], repr(r['exact']), repr(r['lin_m']), repr(r['err_m']), repr(r['err_r'])) for r in d['rad']])
    write_csv(out / 'l213_surface.csv', ('construction', 'eps', 'u_standard', 'u_fixed_hc3', 'u_natural', 'tsi_standard_c', 'tsi_natural_c', 'h_natural'),
              [(r['label'], r['eps'], repr(r['standard'][2]), repr(r['fixed'][2]), repr(r['natural'][2]), repr(r['standard'][0]), repr(r['natural'][0]), repr(r['natural'][1])) for r in d['surface']])
    (out / 'README.md').write_text('\n'.join([
        '# data/hvac-envelope', '',
        'Envelope experiments of the hvac deep dive (L1-6, L2-12, L2-13), standard library only (src/Python/hvac/envelope.py), written by src/Python/figures/fig_hvac_envelope.py.', '',
        '- No omc run: the pages compute with Python only; material values are from Buildings 12.1.2 Data/Solids.mo, surface resistances from a worked example (see the pages).',
        '- build() stops when U depends on the layer order, the Wikipedia example is not reproduced, an interface temperature leaves its side of the dew point, the RC order leaves 1.9-2.1, '
        'the time-domain run differs from the frequency-domain run by more than 2e-3, or the closed form of the effective emissivity differs from the radiosity solution.', ''
    ]), encoding='utf-8')
    return {'rows': all_rows(d), 'data': d}


JA_EN = {'concrete': 'concrete', 'insulation': 'insulation', 'gypsum': 'gypsum'}


def CLAIMS(values):
    return [line for lines in values['rows'].values() for line in lines]


if __name__ == '__main__':
    if '--rows' in sys.argv:
        dd = data()
        for name, lines in all_rows(dd).items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
        t = dd['thick']
        print('thick', t)
        print('td', dd['td'])
        print('l16', {k: v for k, v in dd['l16'].items() if k in ('dew', 'u', 'g', 'window_surface', 'wiki', 'capacity')})
        print('operative hr', dd['operative'][1], 'outer hr', dd['outer'][2], dd['outer'][1])
    else:
        (ROOT / 'data' / TOPIC).mkdir(parents=True, exist_ok=True)
        build(ROOT / 'data' / TOPIC)
