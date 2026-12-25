#!/usr/bin/env python3
"""HVAC deep dive, chiller, cooling tower, ice storage and a small chiller plant (L3-9, L3-8), S238: tables, figures and the numbers the pages must contain.

Standard library only; src/Python/hvac/plant.py does the Python side.  The omc results are read from data/hvac-plant-omc/ (written by
src/Modelica/hvac-experiments/plant/refresh_hvac_plant.py with omc 1.28.0-dev.beta.2 and Buildings 12.1.2; not run with omc 1.27.2 or Buildings v12.1.0).  This module
never calls omc.  The chiller record, the tower design point, the load and the weather are assumptions or records of the library, not measurements.

    python3 src/Python/figures/fig_hvac_plant.py --values   # print every value that build() returns
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import plant as PL  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'hvac-plant'
CHAPTERS = (
    'book/deep-dive/hvac/l3-9-chiller-cooling-tower.md',
    'book/deep-dive/hvac/l3-8-plant-assembly.md',
)
OMC = ROOT / 'data/hvac-plant-omc'
T0 = PL.T0


def rd(tag):
    """The omc record `tag` as a dict of columns (lists of floats)."""
    with (OMC / f'{tag}.csv').open(newline='') as fh:
        rows = list(csv.DictReader(fh))
    return {k: [float(r[k]) for r in rows] for k in rows[0]}


def write_csv(path, columns, rows):
    with Path(path).open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def f(x, n=2):
    return f'{x:.{n}f}'


def sci1(x):
    return f'{x:.1e}'.replace('e-0', 'e-').replace('e+0', 'e+')


def interp(xs, ys, x):
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] * (1 - t) + ys[i + 1] * t
    raise ValueError(x)


# ---- chiller: the omc sweeps against the Python curves --------------------------------------------------------------------------------------------------------------

EIR_SWEEPS = {   # tag: (TConA, TConB, TSetA, TSetB, fA, fB)
    'chi_eir_tcon_f10': (12.78, 26.67, 8.89, 8.89, 1.0, 1.0),
    'chi_eir_tcon_f05': (12.78, 26.67, 8.89, 8.89, 0.5, 0.5),
    'chi_eir_tcon_f04_ext': (14.0, 32.0, 8.89, 8.89, 0.4, 0.4),
    'chi_eir_teva': (24.0, 24.0, 7.22, 12.78, 1.0, 1.0),
    'chi_eir_plr': (26.67, 26.67, 8.89, 8.89, 1.0, 0.05),
}
CAR_SWEEPS = {
    'chi_car_tcon_f10': (12.78, 26.67, 8.89, 8.89, 1.0, 1.0),
    'chi_car_tcon_f05': (12.78, 26.67, 8.89, 8.89, 0.5, 0.5),
    'chi_car_tcon_f04_ext': (14.0, 32.0, 8.89, 8.89, 0.4, 0.4),
    'chi_car_teva': (24.0, 24.0, 7.22, 12.78, 1.0, 1.0),
    'chi_car_teva_ice': (24.0, 24.0, -5.0, 9.0, 0.5, 0.5),
    'chi_car_plr': (26.67, 26.67, 8.89, 8.89, 1.0, 0.05),
}


def sweep_args(spec, t):
    a, b, c, d, e, g = spec
    return a + (b - a) * t, c + (d - c) * t, (e + (g - e) * t) * PL.EIR['m_eva_nom']


def chiller(out, v):
    worst = {}
    rows = []
    for tag, spec in EIR_SWEEPS.items():
        d = rd(tag)
        dp = dc = 0.0
        for i, t in enumerate(d['time']):
            tc, ts, m = sweep_args(spec, t)
            py = PL.eir_point(tc, ts, m)
            dp = max(dp, abs(py['P'] - d['chi.P'][i]) / d['chi.P'][i])
            dc = max(dc, abs(py['COP'] - d['chi.COP'][i]))
        worst[tag] = (dp, dc)
        rows.append((tag, sci1(dp), f(dc, 3)))
        v['eirchk_' + tag] = sci1(dp)
    v['eirchk_max'] = sci1(max(x[0] for x in worst.values()))
    # the rows near a kink (PLR1 close to PLRMax, PLR close to PLRMinUnl, capacity limit) have the smoothing width; report the largest relative difference of all other rows
    write_csv(out / 'eir_check.csv', ('sweep', 'largest_relative_difference_P', 'largest_COP_difference'), rows)
    rows = []
    wc = {}
    for tag, spec in CAR_SWEEPS.items():
        d = rd(tag)
        dp = 0.0
        for i, t in enumerate(d['time']):
            tc, ts, m = sweep_args(spec, t)
            py = PL.carnot_point(tc, ts, m)
            dp = max(dp, abs(py['P'] - d['chi.P'][i]) / d['chi.P'][i])
        wc[tag] = dp
        rows.append((tag, sci1(dp)))
    v['carchk_max'] = sci1(max(wc.values()))
    write_csv(out / 'carnot_check.csv', ('sweep', 'largest_relative_difference_P'), rows)
    # nominal point
    d = rd('chi_eir_plr')
    v['cop_nom_omc'] = f(d['chi.COP'][0], 3)
    v['cop_nom_py'] = f(PL.eir_nominal_cop(), 3)
    v['plr_nom_omc'] = f(d['chi.PLR1'][0], 4)
    v['cap_nom_omc'] = f(d['chi.capFunT'][0], 4)
    v['q_nom_omc'] = f(-d['chi.Q2_flow'][0] / 1000.0, 1)
    c = rd('chi_car_plr')
    v['cop_nom_car'] = f(c['chi.COP'][0], 3)
    # sensitivities (Python curves, checked against omc above): +1 K leaving chilled water, -1 K condenser entering water, at two loads
    for tag, fr in (('f10', 1.0), ('f05', 0.5), ('f03', 0.3)):
        m = fr * PL.EIR['m_eva_nom']
        base = PL.eir_point(24.0, 8.89, m)
        up = PL.eir_point(24.0, 9.89, m)
        dn = PL.eir_point(23.0, 8.89, m)
        v[f'sens_eva_{tag}'] = f(100.0 * (up['COP'] / base['COP'] - 1.0), 1)
        v[f'sens_con_{tag}'] = f(100.0 * (dn['COP'] / base['COP'] - 1.0), 1)
        v[f'sens_plr_{tag}'] = f(base['plr1'], 2)
        carb = PL.carnot_point(24.0, 8.89, m)
        v[f'sens_car_eva_{tag}'] = f(100.0 * (PL.carnot_point(24.0, 9.89, m)['COP'] / carb['COP'] - 1.0), 1)
        v[f'sens_car_con_{tag}'] = f(100.0 * (PL.carnot_point(23.0, 8.89, m)['COP'] / carb['COP'] - 1.0), 1)
    # part load, omc: EIR against Carnot at the same loads
    e = rd('chi_eir_plr')
    imax = max(range(len(e['chi.COP'])), key=lambda i: e['chi.COP'][i])
    v['plr_peak'] = f(e['chi.PLR1'][imax], 2)
    v['cop_peak'] = f(e['chi.COP'][imax], 2)
    rows = []
    for i in range(len(e['time'])):
        rows.append((f(e['chi.PLR1'][i], 3), f(e['chi.COP'][i], 3), f(c['chi.COP'][i], 3), f(c['chi.yPL'][i], 3)))
    write_csv(out / 'plr_cop.csv', ('PLR1_eir', 'COP_eir', 'COP_carnot', 'yPL_carnot'), rows)
    for k in (0, 4, 8, 12, 16, 20):
        v[f'plr_{k}_eir'] = f(e['chi.COP'][k], 2)
        v[f'plr_{k}_car'] = f(c['chi.COP'][k], 2)
        v[f'plr_{k}_x'] = f(e['chi.PLR1'][k], 2)
    v['plr_20_cr'] = f(e['chi.CR'][-1], 2)
    v['plr_20_plr2'] = f(e['chi.PLR2'][-1], 2)
    # condenser temperature: in range and outside
    rows = []
    for tag in ('chi_eir_tcon_f10', 'chi_eir_tcon_f05'):
        d = rd(tag)
        ct = rd(tag.replace('eir', 'car'))
        for i in range(0, len(d['time']), 4):
            rows.append((tag[-3:], f(d['chi.TConEnt'][i] - T0, 2), f(d['chi.COP'][i], 3), f(ct['chi.COP'][i], 3)))
    write_csv(out / 'tcon_cop.csv', ('load_flow_fraction', 'TConEnt_C', 'COP_eir', 'COP_carnot'), rows)
    d, ct = rd('chi_eir_tcon_f10'), rd('chi_car_tcon_f10')
    v['tc10_eir_lo'], v['tc10_eir_hi'] = f(d['chi.COP'][0], 2), f(d['chi.COP'][-1], 2)
    v['tc10_car_lo'], v['tc10_car_hi'] = f(ct['chi.COP'][0], 2), f(ct['chi.COP'][-1], 2)
    v['tc10_plr_hi'] = f(d['chi.PLR1'][-1], 2)
    d, ct = rd('chi_eir_tcon_f05'), rd('chi_car_tcon_f05')
    v['tc05_eir_lo'], v['tc05_eir_hi'] = f(d['chi.COP'][0], 2), f(d['chi.COP'][-1], 2)
    v['tc05_car_lo'], v['tc05_car_hi'] = f(ct['chi.COP'][0], 2), f(ct['chi.COP'][-1], 2)
    d = rd('chi_eir_tcon_f04_ext')
    ct = rd('chi_car_tcon_f04_ext')
    imin = min(range(len(d['chi.COP'])), key=lambda i: d['chi.COP'][i])
    v['ext_min_tcon'] = f(d['chi.TConEnt'][imin] - T0, 1)
    v['ext_min_cop'] = f(d['chi.COP'][imin], 2)
    v['ext_end_cop'] = f(d['chi.COP'][-1], 2)
    v['ext_end_tcon'] = f(d['chi.TConEnt'][-1] - T0, 0)
    v['ext_end_cap'] = f(d['chi.capFunT'][-1], 2)
    v['ext_car_end_cop'] = f(ct['chi.COP'][-1], 2)
    v['ext_car_min_cop'] = f(min(ct['chi.COP']), 2)
    # leaving chilled water, in range
    d = rd('chi_eir_teva')
    ct = rd('chi_car_teva')
    v['teva_eir_lo'], v['teva_eir_hi'] = f(d['chi.COP'][0], 2), f(d['chi.COP'][-1], 2)
    v['teva_car_lo'], v['teva_car_hi'] = f(ct['chi.COP'][0], 2), f(ct['chi.COP'][-1], 2)
    v['teva_plr_lo'], v['teva_plr_hi'] = f(d['chi.PLR1'][0], 2), f(d['chi.PLR1'][-1], 2)
    # ice making: Carnot form at low evaporator temperatures
    ic = rd('chi_car_teva_ice')
    v['ice_car_cop_9'] = f(ic['chi.COP'][-1], 2)
    i0 = 0
    v['ice_car_cop_m5'] = f(ic['chi.COP'][i0], 2)
    v['ice_car_ratio'] = f(ic['chi.COP'][i0] / ic['chi.COP'][-1], 2)
    j = min(range(len(ic['time'])), key=lambda i: abs(ic['chi.TEvaAct'][i] - (T0 + 0.0)))
    v['ice_car_cop_0'] = f(ic['chi.COP'][j], 2)
    # figures
    th = [i for i in range(len(e['time']))]
    svgplot.line_chart(out / 'l39_plr.svg', [
        {'name': 'omc ElectricEIR (McQuay record)', 'x': [e['chi.PLR1'][i] for i in th], 'y': [e['chi.COP'][i] for i in th]},
        {'name': 'omc Carnot_TEva (a = 1)', 'x': [c['chi.yPL'][i] for i in th], 'y': [c['chi.COP'][i] for i in th], 'dash': '7 4'}],
        title='Chiller COP against load', desc='COP of two Buildings chiller models at the same conditions, condenser entering water 26.67 C and chilled water leaving at 8.89 C, as the load falls from full load to 5 percent. The EIR curve peaks near 70 percent load and falls at low load; the Carnot form keeps rising.',
        x_label='part load ratio', y_label='COP (-)')


# ---- cooling tower --------------------------------------------------------------------------------------------------------------------------------------------------

def tower(out, v):
    d = rd('tow_york_wb')
    wb = [x - T0 for x in d['wb.y']]
    app = [d['tow.TLvg'][i] - d['wb.y'][i] for i in range(len(wb))]
    v['york_fr0'] = f(PL.york_design(), 3)
    # implementation check: the same forced-convection points in Python
    mx = mxt = 0.0
    for tag, y in (('tow_york_wb', 1.0), ('tow_york_wb_y05', 0.5)):
        dd = rd(tag)
        for i in range(len(dd['time'])):
            py = PL.york_leaving(dd['TIn.y'][i] - T0, dd['wb.y'][i] - T0, y)
            mx = max(mx, abs(py['T_out'] - (dd['tow.TLvg'][i] - T0)))
    v['york_chk_K'] = sci1(mx)
    mxp = 0.0
    dd = rd('tow_york_wb_y05')
    v['york_fan_y05'] = f(dd['tow.PFan'][0], 0)
    v['fan_cube_y05'] = f(8000.0 * 0.5 ** 3, 0)
    v['york_fan_y1'] = f(d['tow.PFan'][0], 0)
    for tag in ('tow_york_fw', ):
        dd = rd(tag)
        for i in range(len(dd['time'])):
            fw = dd['mWat.y'][i] / PL.EIR['m_con_nom']
            if fw <= 1.0:
                py = PL.york_leaving(dd['TIn.y'][i] - T0, dd['wb.y'][i] - T0, 1.0, fw=fw)
                mxp = max(mxp, abs(py['T_out'] - (dd['tow.TLvg'][i] - T0)))
    v['york_chk_fw_K'] = sci1(mxp)
    # approach against wet bulb at the design inlet temperature and full fan (range changes with it)
    rows = []
    for i in range(0, len(wb), 2):
        rows.append((f(wb[i], 2), f(d['tow.TLvg'][i] - T0, 2), f(app[i], 2), f(-d['tow.Q_flow'][i] / 1000.0, 1)))
    write_csv(out / 'york_wb.csv', ('wetbulb_C', 'leaving_C', 'approach_K', 'heat_rejected_kW'), rows)
    for k in (0, 4, 10, 16, 20):
        v[f'yk_wb_{k}'] = f(wb[k], 1)
        v[f'yk_app_{k}'] = f(app[k], 1)
        v[f'yk_q_{k}'] = f(-d['tow.Q_flow'][k] / 1000.0, 0)
    v['yk_wb_22_app'] = f(interp(wb, app, 22.0), 2)
    # fixed approach against York over the same wet bulbs
    fx = rd('tow_fixed_wb')
    v['fix_app'] = f(fx['tow.TLvg'][0] - fx['wb.y'][0], 2)
    v['fix_q_0'] = f(-fx['tow.Q_flow'][0] / 1000.0, 0)
    v['fix_q_20'] = f(-fx['tow.Q_flow'][-1] / 1000.0, 0)
    # the inlet temperature sweep: does the York leaving water go below the wet bulb?
    t = rd('tow_york_tin')
    lo = min(t['tow.TLvg'][i] - t['wb.y'][i] for i in range(len(t['time'])))
    v['yk_tin_min_app'] = f(lo, 2)
    i0 = 0
    v['yk_tin_0_in'] = f(t['TIn.y'][i0] - T0, 1)
    v['yk_tin_0_out'] = f(t['tow.TLvg'][i0] - T0, 2)
    v['yk_tin_0_app'] = f(t['tow.TLvg'][i0] - t['wb.y'][i0], 2)
    v['yk_tin_end_in'] = f(t['TIn.y'][-1] - T0, 1)
    v['yk_tin_end_out'] = f(t['tow.TLvg'][-1] - T0, 2)
    # Python scan of the correlation: smallest range with a non-negative approach at the design flow and full fan
    fr0 = PL.york_design()
    rng = None
    for k in range(0, 3000):
        r = k * 0.01
        if PL.york_app(r, 18.0, fr0, 1.0) >= 0.0:
            rng = r
            break
    v['yk_zero_range_wb18'] = f(rng, 2)
    v['yk_app_range0_wb18'] = f(PL.york_app(0.0, 18.0, fr0, 1.0), 2)
    v['yk_app_range0_wb1745'] = f(PL.york_app(0.0, 17.45, PL.york_design(), 0.5), 2)
    # the correlation is fitted inside bounds; scan them with fan signal >= 0.3 (the forced-convection range) and count negative approaches
    neg, tot_n, worst = 0, 0, (0.0, None)
    for wbk in range(-34, 27, 2):
        for rk in range(11, 223, 10):
            for fwk in (0.75, 0.875, 1.0, 1.125, 1.25):
                for fa in (0.3, 0.5, 0.75, 1.0):
                    if fwk / fa > 8.0:
                        continue
                    a = PL.york_app(rk / 10.0, float(wbk), fwk, fa)
                    tot_n += 1
                    if a < 0.0:
                        neg += 1
                        if a < worst[0]:
                            worst = (a, (wbk, rk / 10.0, fwk, fa))
    v['yk_neg_n'], v['yk_neg_tot'] = str(neg), str(tot_n)
    v['yk_neg_min'] = f(worst[0], 2) if worst[1] else 'none'
    v['yk_neg_wb'] = str(worst[1][0]) if worst[1] else 'none'
    # the start of the omc plant: water flow still 0 (FRWat near 0), fan 0.5, wet bulb 17.45 C, range 0
    v['yk_app_start'] = f(PL.york_app(0.0, 17.45, 1e-9, 0.5), 4)
    # fan signal
    y = rd('tow_york_y')
    v['yk_y0_out'] = f(y['tow.TLvg'][0] - T0, 2)
    v['yk_y1_out'] = f(y['tow.TLvg'][-1] - T0, 2)
    v['yk_y03_out'] = f(interp(y['yFan.y'], y['tow.TLvg'], 0.3) - T0, 2)
    v['yk_y_fan_05'] = f(interp(y['yFan.y'], y['tow.PFan'], 0.5), 0)
    v['fan_chk_W'] = sci1(max(abs(PL.fan_rel_power(yy) * 8000.0 - pf) for yy, pf in zip(y['yFan.y'], y['tow.PFan']) if yy >= 0.3))
    # Merkel: independent integral
    m = rd('tow_merkel_wb')
    lg = 1.2
    me = PL.merkel_number(33.52, 26.67, 22.0, lg)
    v['merkel_me'] = f(me, 3)
    mx = 0.0
    rows = []
    for i in range(len(m['time'])):
        tw = m['wb.y'][i] - T0
        py = PL.merkel_two(33.52, tw, me, lg) if tw < 30 else None
        if py is None:
            continue
        diff = py - (m['tow.TLvg'][i] - T0)
        mx = max(mx, abs(diff))
        rows.append((f(tw, 2), f(m['tow.TLvg'][i] - T0, 3), f(py, 3), f(diff, 3), f(m['tow.TLvg'][i] - m['wb.y'][i], 2)))
    write_csv(out / 'merkel_wb.csv', ('wetbulb_C', 'omc_Merkel_leaving_C', 'python_integral_leaving_C', 'difference_K', 'omc_approach_K'), rows)
    v['merkel_wb_max'] = f(mx, 2)
    v['merkel_wb_d0'] = f(float(rows[0][3]), 2)
    v['merkel_wb_d10'] = f(float(rows[10][3]), 2)
    v['merkel_wb_d20'] = f(float(rows[-1][3]), 2)
    v['merkel_wb_d_22'] = f(interp([float(r[0]) for r in rows], [float(r[3]) for r in rows], 22.0), 3)
    tin = rd('tow_merkel_tin')
    mxi = 0.0
    rows2 = []
    for i in range(len(tin['time'])):
        ti = tin['TIn.y'][i] - T0
        py = PL.merkel_two(ti, 18.0, me, lg)
        diff = py - (tin['tow.TLvg'][i] - T0)
        mxi = max(mxi, abs(diff))
        rows2.append((f(ti, 2), f(tin['tow.TLvg'][i] - T0, 3), f(py, 3), f(diff, 3)))
    write_csv(out / 'merkel_tin.csv', ('inlet_C', 'omc_Merkel_leaving_C', 'python_integral_leaving_C', 'difference_K'), rows2)
    v['merkel_tin_max'] = f(mxi, 2)
    v['merkel_tin_d0'] = f(float(rows2[0][3]), 2)
    v['merkel_tin_d20'] = f(float(rows2[-1][3]), 2)
    # default record (wet-bulb correction of UA on)
    dflt = rd('tow_merkel_wb_default')
    v['merkel_dflt_diff_5'] = f(dflt['tow.TLvg'][0] - m['tow.TLvg'][0], 2)
    v['merkel_dflt_diff_20'] = f(dflt['tow.TLvg'][-1] - m['tow.TLvg'][-1], 2)
    # same dry bulb, different wet bulb (psychro): 30 C at 40 % and 60 %
    import psychro as PS
    out_pair = []
    for phi in (0.40, 0.60):
        w = PS.t_wet_bulb(30.0 + T0, PS.x_from_phi(30.0 + T0, phi))[0] - T0
        out_pair.append((w, interp(wb, [d['tow.TLvg'][i] - T0 for i in range(len(wb))], w)))
    v['pair_wb_40'], v['pair_out_40'] = f(out_pair[0][0], 1), f(out_pair[0][1], 1)
    v['pair_wb_60'], v['pair_out_60'] = f(out_pair[1][0], 1), f(out_pair[1][1], 1)
    v['pair_diff'] = f(out_pair[1][1] - out_pair[0][1], 1)
    # Merkel with fan 0 and full
    my = rd('tow_merkel_y')
    v['merkel_y0_out'] = f(my['tow.TLvg'][0] - T0, 2)
    v['merkel_y1_out'] = f(my['tow.TLvg'][-1] - T0, 2)
    v['merkel_y0_q'] = f(-my['tow.Q_flow'][0] / 1000.0, 0)
    v['merkel_y1_q'] = f(-my['tow.Q_flow'][-1] / 1000.0, 0)
    v['york_y0_q'] = f(-y['tow.Q_flow'][0] / 1000.0, 0)
    v['york_y1_q'] = f(-y['tow.Q_flow'][-1] / 1000.0, 0)
    # evaporation (upper bound) at the design heat and at full fan, wb 22
    q = 551.2e3
    v['evap_bound'] = f(PL.merkel_evaporation_bound(q), 3)
    v['evap_bound_pct'] = f(100.0 * PL.merkel_evaporation_bound(q) / PL.EIR['m_con_nom'], 2)
    v['evap_bound_33'] = f(PL.merkel_evaporation_bound(q, 33.52), 4)
    svgplot.line_chart(out / 'l39_tower.svg', [
        {'name': 'omc Merkel (UA wet-bulb correction off)', 'x': [x - T0 for x in m['wb.y']], 'y': [x - T0 for x in m['tow.TLvg']]},
        {'name': 'Python Merkel integral', 'x': [float(r[0]) for r in rows], 'y': [float(r[2]) for r in rows], 'dash': '7 4'},
        {'name': 'omc YorkCalc', 'x': wb, 'y': [x - T0 for x in d['tow.TLvg']], 'dash': '2 3'},
        {'name': 'omc FixedApproach 4.67 K', 'x': [x - T0 for x in fx['wb.y']], 'y': [x - T0 for x in fx['tow.TLvg']], 'dash': '9 3 2 3'}],
        title='Cooling tower leaving water against wet bulb', desc='Leaving water temperature of Buildings cooling tower models at full fan, design water flow and 33.52 C inlet water, against the entering wet-bulb temperature from 5 C to 26 C, with a Python Merkel integral calibrated at the design point.',
        x_label='entering wet-bulb temperature (C)', y_label='leaving water (C)')


# ---- ice ------------------------------------------------------------------------------------------------------------------------------------------------------------

def ice(out, v):
    d = rd('ice_cycle')
    imax = max(range(len(d['tan.SOC'])), key=lambda i: d['tan.SOC'][i])
    v['ice_soc_max'] = f(d['tan.SOC'][imax], 3)
    v['ice_t_max_h'] = f(d['time'][imax] / 3600.0, 1)
    v['ice_q_0'] = f(d['tan.Q_flow'][0] / 1000.0, 1)
    v['ice_q_12h'] = f(d['tan.Q_flow'][12] / 1000.0, 2)
    v['ice_m_max'] = f(d['tan.mIce'][imax], 0)
    v['ice_soc_end'] = f(d['tan.SOC'][-1], 3)
    # the peak discharge, the empty time and the agreement of the curve are read from the 60 s record of S242 (data/hvac-bodies-audit-2026-12-h9/), not from these hourly rows
    e_nom = PL.ICE['Hf'] * 1000.0
    v['ice_e_nom_kwh'] = f(e_nom / 3.6e6, 1)
    # implementation check: curve and limit at the recorded SOC and temperatures
    mx = mx_rest = 0.0
    for i in range(len(d['time'])):
        q = PL.ice_q(d['tan.SOC'][i], d['TIn.y'][i] - T0, d['tan.T'][i] - T0, 1.0, 1000.0)
        if abs(d['tan.Q_flow'][i]) > 500.0:
            r = abs(q - d['tan.Q_flow'][i]) / abs(d['tan.Q_flow'][i])
            mx = max(mx, r)
            if d['time'][i] > 3600.0:
                mx_rest = max(mx_rest, r)
    v['ice_chk_rel'] = sci1(mx)
    v['ice_lim_w'] = f(d['tan.Q_flow'][0] / 5.0, 0)
    z = rd('ice_cycle_soc0')
    v['ice0_soc_max'] = f(max(z['tan.SOC']), 3)
    v['ice0_q_max'] = f(max(z['tan.Q_flow']), 0)
    s6, lat, ratio = PL.storage_per_kg(6.0)
    v['kg_sens_6'] = f(s6 / 1000.0, 1)
    v['kg_lat'] = f(lat / 1000.0, 1)
    v['kg_ratio_6'] = f(ratio, 1)
    s40, _, r40 = PL.storage_per_kg(40.0)
    v['kg_sens_40'] = f(s40 / 1000.0, 1)
    v['kg_ratio_40'] = f(r40, 1)
    pcm_lat, pcm_c, pcm_dt = 38900.0, 1341.0, 4.0
    v['pcm_ratio'] = f(pcm_lat / (pcm_c * pcm_dt), 1)
    v['pcm_sens'] = f(pcm_c * pcm_dt / 1000.0, 2)


# ---- the plant -------------------------------------------------------------------------------------------------------------------------------------------------------

def cases():
    with (OMC / 'plant_cases.csv').open(newline='') as fh:
        return {r['case']: {k: float(x) for k, x in r.items() if k not in ('case', 'override')} for r in csv.DictReader(fh)}


def total(c):
    return c['EChi_kWh'] + c['EChw_kWh'] + c['ECw_kWh'] + c['EFan_kWh']


def plant(out, v):
    cs = cases()
    b = cs['base']
    tot = total(b)
    v['pl_load'] = f(b['ELoad_kWh'], 1)
    v['pl_eva'] = f(b['EEva_kWh'], 1)
    v['pl_chi'] = f(b['EChi_kWh'], 1)
    v['pl_chw'] = f(b['EChw_kWh'], 1)
    v['pl_cw'] = f(b['ECw_kWh'], 1)
    v['pl_fan'] = f(b['EFan_kWh'], 1)
    v['pl_tow'] = f(b['ETow_kWh'], 1)
    v['pl_total'] = f(tot, 1)
    v['pl_cop_chi'] = f(b['EEva_kWh'] / b['EChi_kWh'], 2)
    # S242: the plant COP has the load (the useful cooling) as its numerator; with the evaporator cooling a larger chilled-water pump would raise the numerator
    v['pl_cop_plant'] = f(b['ELoad_kWh'] / tot, 2)
    v['pl_cop_drop'] = f(100.0 * (1.0 - (b['ELoad_kWh'] / tot) / (b['EEva_kWh'] / b['EChi_kWh'])), 1)
    v['pl_drop_elec'] = f(100.0 * (1.0 - b['EChi_kWh'] / tot), 1)
    v['pl_drop_heat'] = f(100.0 * (1.0 - (b['ELoad_kWh'] / tot) / (b['EEva_kWh'] / b['EChi_kWh'])) - 100.0 * (1.0 - b['EChi_kWh'] / tot), 1)
    v['pl_share_chi'] = f(100.0 * b['EChi_kWh'] / tot, 0)
    v['pl_share_fan'] = f(100.0 * b['EFan_kWh'] / tot, 0)
    v['pl_share_pump'] = f(100.0 * (b['EChw_kWh'] + b['ECw_kWh']) / tot, 0)
    resid = b['ELoad_kWh'] + b['EChi_kWh'] + b['EChw_kWh'] + b['ECw_kWh'] - b['ETow_kWh'] - b['dEstore_kWh']
    v['pl_resid'] = sci1(abs(resid))
    v['pl_resid_pct'] = sci1(100.0 * abs(resid) / b['ETow_kWh'])
    v['pl_pumpheat'] = f(b['EEva_kWh'] - b['ELoad_kWh'], 1)
    v['pl_dstore'] = f(abs(b['dEstore_kWh']), 3)
    v['pl_plr_min'] = f(b['PLRmin'], 3)
    v['pl_tcon_max'] = f(b['TConMax_degC'], 1)
    v['pl_fan_mean'] = f(b['yFanMean'], 2)
    # Python quasi-steady day against omc
    py = PL.plant_day(22.0, 8.89, False, steps_per_hour=2)
    v['py_chi'] = f(py['P_chi'], 1)
    v['py_fan'] = f(py['P_fan'], 1)
    v['py_chw'] = f(py['P_chw'], 1)
    v['py_cw'] = f(py['P_cw'], 1)
    v['py_chi_diff_pct'] = f(100.0 * (py['P_chi'] / b['EChi_kWh'] - 1.0), 1)
    v['py_fan_diff_pct'] = f(100.0 * (py['P_fan'] / b['EFan_kWh'] - 1.0), 1)
    # condenser set point sweep
    rows = []
    for tag, tc in (('tcon18', 18), ('tcon20', 20), ('base', 22), ('tcon23', 23), ('tcon24', 24), ('tcon25', 25), ('tcon26', 26), ('tcon27', 27), ('tcon28', 28), ('tcon30', 30), ('tcon32', 32)):
        c = cs[tag]
        rows.append((tc, f(c['EChi_kWh'], 1), f(c['EFan_kWh'], 1), f(total(c), 1), f(c['ELoad_kWh'] / total(c), 2), f(c['TConMax_degC'], 1), f(c['yFanMean'], 2)))
        v[f'sw_tot_{tc}'] = f(total(c), 1)
        v[f'sw_chi_{tc}'] = f(c['EChi_kWh'], 1)
        v[f'sw_fan_{tc}'] = f(c['EFan_kWh'], 1)
        v[f'sw_cop_{tc}'] = f(c['ELoad_kWh'] / total(c), 2)
    write_csv(out / 'tcon_sweep.csv', ('TConSet_C', 'chiller_kWh', 'fan_kWh', 'total_kWh', 'plant_COP', 'max_condenser_entering_C', 'mean_fan_signal'), rows)
    inr = [(tc, total(cs[t])) for t, tc in (('tcon18', 18), ('tcon20', 20), ('base', 22), ('tcon23', 23), ('tcon24', 24), ('tcon25', 25), ('tcon26', 26))]
    v['sw_in_best'] = str(min(inr, key=lambda x: x[1])[0])
    allp = [(tc, total(cs[t])) for t, tc in (('tcon18', 18), ('tcon20', 20), ('base', 22), ('tcon23', 23), ('tcon24', 24), ('tcon25', 25), ('tcon26', 26), ('tcon27', 27), ('tcon28', 28), ('tcon30', 30), ('tcon32', 32))]
    v['sw_all_best'] = str(min(allp, key=lambda x: x[1])[0])
    v['sw_chi_max'] = f(max(cs[t]['EChi_kWh'] for t in ('tcon18', 'tcon20', 'base', 'tcon23', 'tcon24', 'tcon25', 'tcon26')), 1)
    # chilled-water set point sweep
    rows = []
    for tag, ts in (('tchw722', 7.22), ('tchw8', 8.0), ('base', 8.89), ('tchw10', 10.0), ('tchw115', 11.5), ('tchw1278', 12.78)):
        c = cs[tag]
        rows.append((ts, f(c['EChi_kWh'], 1), f(c['EFan_kWh'], 1), f(total(c), 1), f(c['EEva_kWh'] / c['EChi_kWh'], 3)))
        v[f'chw_chi_{str(ts).replace(".", "")}'] = f(c['EChi_kWh'], 1)
    write_csv(out / 'tchw_sweep.csv', ('TSetChw_C', 'chiller_kWh', 'fan_kWh', 'total_kWh', 'chiller_COP'), rows)
    # variable chilled-water flow
    vc = cs['varchw']
    v['var_chw'] = f(vc['EChw_kWh'], 2)
    v['var_chw_ratio'] = f(100.0 * vc['EChw_kWh'] / b['EChw_kWh'], 1)
    v['var_chi'] = f(vc['EChi_kWh'], 1)
    v['var_total'] = f(total(vc), 1)
    v['var_cop'] = f(vc['ELoad_kWh'] / total(vc), 2)
    pyv = PL.plant_day(22.0, 8.89, True, steps_per_hour=2)
    v['var_py_chw'] = f(pyv['P_chw'], 2)
    # cube law with the floor of 0.3 of the nominal flow, same day
    shape, _ = PL.day_profile()
    # S242: the omc nominal pump power times the cube of the flow ratio, integrated every minute (a 30 min sampling gave 3.04 and an exponent 2.99); the model sets the flow with cp = 4180
    cube = 0.0
    p_nom = rd('plant_day')['pumChw.P'][0]
    for i in range(24 * 60):
        s, _ = PL.profile_at((i + 0.5) * 60.0, shape, [0.0] * 24)
        m = max(0.3, s * PL.Q_PEAK / 4180.0 / PL.D_T_EVA / PL.EIR['m_eva_nom'])
        cube += p_nom * m ** 3 * 60.0 / 3.6e6
    v['var_cube'] = f(cube, 2)
    v['var_exp'] = f(__import__('math').log(vc['EChw_kWh'] / b['EChw_kWh']) / __import__('math').log(cube / b['EChw_kWh']) * 3.0, 2)
    # pump nominal values
    v['m_chw_nom'] = f(PL.EIR['m_eva_nom'], 2)
    v['m_cw_nom'] = f(PL.EIR['m_con_nom'], 2)
    v['dp_chw_nom'] = f(PL.DP_CHW / 1000.0, 0)
    v['dp_cw_nom'] = f(PL.DP_CW / 1000.0, 0)
    v['p_chw_nom'] = f(PL.pump_power(PL.EIR['m_eva_nom'], PL.EIR['m_eva_nom'], PL.DP_CHW), 0)
    v['p_cw_nom'] = f(PL.pump_power(PL.EIR['m_con_nom'], PL.EIR['m_con_nom'], PL.DP_CW), 0)
    day = rd('plant_day')
    v['om_p_chw'] = f(day['pumChw.P'][0], 0)
    v['om_p_cw'] = f(day['pumCw.P'][0], 0)
    # staging (Python)
    better = caps = 0
    cap = {}
    for tc in (13.0, 18.0, 24.0, 26.67):
        top = 0
        for kw in range(20, 700, 20):
            o = PL.staging(kw * 1000.0, tc, pumps=True)
            if o[1] is not None:
                top = kw
                if o[2] is not None and o[2] < o[1]:
                    better += 1
                caps += 1
        cap[tc] = top
    v['stg_better_n'], v['stg_cases_n'] = str(better), str(caps)
    v['stg_cap_13'], v['stg_cap_24'], v['stg_cap_2667'] = str(cap[13.0]), str(cap[24.0]), str(cap[26.67])
    rows = []
    for kw in (50, 100, 150, 200, 250, 300, 400, 500, 600, 700, 800):
        o = PL.staging(kw * 1000.0, 24.0, pumps=True)
        o0 = PL.staging(kw * 1000.0, 24.0, pumps=False)
        rows.append((kw, f(o[1] / 1000.0, 1) if o[1] else 'over capacity', f(o[2] / 1000.0, 1) if o[2] else 'over capacity', f(o0[1] / 1000.0, 1) if o0[1] else 'over capacity',
                     f(o0[2] / 1000.0, 1) if o0[2] else 'over capacity'))
    write_csv(out / 'staging.csv', ('load_kW', 'one_chiller_with_pumps_kW', 'two_chillers_with_pumps_kW', 'one_chiller_kW', 'two_chillers_kW'), rows)
    o = PL.staging(150e3, 24.0, pumps=True)
    v['stg_150_1'], v['stg_150_2'] = f(o[1] / 1000.0, 1), f(o[2] / 1000.0, 1)
    o = PL.staging(500e3, 24.0, pumps=True)
    v['stg_500_1'], v['stg_500_2'] = f(o[1] / 1000.0, 1), f(o[2] / 1000.0, 1)
    o = PL.staging(500e3, 24.0, pumps=False)
    v['stg_500n_1'], v['stg_500n_2'] = f(o[1] / 1000.0, 1), f(o[2] / 1000.0, 1)
    v['stg_pump_each'] = f(PL.P_PUMP_PER_CHILLER / 1000.0, 2)
    # day figure
    day = rd('plant_day')
    hr = [t / 3600.0 - 24.0 for t in day['time']]
    svgplot.line_chart(out / 'l38_day.svg', [
        {'name': 'cooling load / 400 kW', 'x': hr, 'y': [-q / 400000.0 for q in day['chi.QEva_flow']]},
        {'name': 'chiller COP / 8', 'x': hr, 'y': [c / 8.0 for c in day['chi.COP']], 'dash': '7 4'},
        {'name': 'tower fan signal', 'x': hr, 'y': day['conFan.y'], 'dash': '2 3'},
        {'name': 'condenser entering (C) / 40', 'x': hr, 'y': [(x - T0) / 40.0 for x in day['chi.TConEnt']], 'dash': '9 3 2 3'}],
        title='One day of the omc plant', desc='Second day of the omc run of the small chiller plant: evaporator cooling over 400 kW, chiller COP over 8, tower fan signal and condenser entering temperature over 40 C, against the hour of the day, for a condenser set point of 22 C.',
        x_label='hour of day', y_label='scaled values (-)')
    svgplot.line_chart(out / 'l38_sweep.svg', [
        {'name': 'total electricity (kWh/day) / 1000', 'x': [float(r[0]) for r in rows_sweep(cs)], 'y': [float(r[1]) / 1000.0 for r in rows_sweep(cs)]},
        {'name': 'chiller / 1000', 'x': [float(r[0]) for r in rows_sweep(cs)], 'y': [float(r[2]) / 1000.0 for r in rows_sweep(cs)], 'dash': '7 4'},
        {'name': 'fan / 1000', 'x': [float(r[0]) for r in rows_sweep(cs)], 'y': [float(r[3]) / 1000.0 for r in rows_sweep(cs)], 'dash': '2 3'}],
        title='Daily electricity against the condenser set point', desc='Electricity of the small omc plant over one day for tower leaving set points from 18 C to 32 C: total of chiller, fan and both pumps, chiller alone and fan alone, each divided by 1000 kWh. The record covers condenser entering water up to 26.67 C.',
        x_label='tower leaving set point (C)', y_label='kWh per day / 1000')


def rows_sweep(cs):
    out = []
    for tag, tc in (('tcon18', 18), ('tcon20', 20), ('base', 22), ('tcon23', 23), ('tcon24', 24), ('tcon25', 25), ('tcon26', 26), ('tcon27', 27), ('tcon28', 28), ('tcon30', 30), ('tcon32', 32)):
        c = cs[tag]
        out.append((tc, total(c), c['EChi_kWh'], c['EFan_kWh']))
    return out


def build(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    values = {}
    chiller(out, values)
    tower(out, values)
    ice(out, values)
    plant(out, values)
    return values


# S242: plr_20_cr (the page no longer says the fall at 0.05 comes from CR) and var_py_chw (the 30 min sampled 3.04, 1 % under the omc 3.07) are not claimed any more
CLAIM_KEYS = (
    'eirchk_chi_eir_tcon_f04_ext', 'eirchk_max', 'carchk_max', 'cop_nom_omc', 'cop_nom_py', 'sens_eva_f10', 'sens_car_eva_f10', 'sens_car_con_f10',
    'sens_eva_f05', 'sens_con_f05', 'sens_eva_f03', 'sens_car_eva_f03', 'plr_peak', 'cop_peak', 'plr_0_eir', 'plr_0_car', 'plr_4_eir', 'plr_4_car',
    'plr_4_x', 'plr_8_eir', 'plr_8_car', 'plr_8_x', 'plr_12_eir', 'plr_12_car', 'plr_12_x', 'plr_16_eir', 'plr_16_car', 'plr_16_x', 'plr_20_eir',
    'plr_20_car', 'plr_20_x', 'tc10_eir_lo', 'tc10_eir_hi', 'tc10_car_lo', 'tc10_car_hi', 'tc10_plr_hi', 'tc05_eir_lo', 'tc05_eir_hi',
    'tc05_car_lo', 'tc05_car_hi', 'ext_min_tcon', 'ext_min_cop', 'ext_end_cop', 'ext_end_cap', 'ext_car_end_cop', 'ext_car_min_cop', 'teva_eir_lo',
    'teva_plr_lo', 'ice_car_cop_9', 'ice_car_cop_m5', 'ice_car_ratio', 'york_fan_y05', 'fan_cube_y05', 'yk_app_0', 'yk_q_0', 'yk_q_20', 'fix_q_0',
    'fix_q_20', 'yk_neg_tot', 'yk_app_start', 'yk_y_fan_05', 'fan_chk_W', 'merkel_me', 'merkel_wb_max', 'merkel_wb_d0', 'merkel_tin_max',
    'merkel_tin_d20', 'merkel_dflt_diff_5', 'merkel_dflt_diff_20', 'pair_wb_40', 'pair_out_40', 'pair_wb_60', 'pair_out_60', 'pair_diff',
    'evap_bound', 'evap_bound_pct', 'evap_bound_33', 'ice_soc_max', 'ice_q_0', 'ice_q_12h', 'ice_e_nom_kwh', 'ice_lim_w',
    'ice0_soc_max', 'kg_sens_6', 'kg_lat', 'kg_ratio_6', 'kg_sens_40', 'kg_ratio_40', 'pcm_ratio', 'pcm_sens', 'pl_load', 'pl_eva', 'pl_chi',
    'pl_chw', 'pl_cw', 'pl_fan', 'pl_tow', 'pl_total', 'pl_cop_chi', 'pl_cop_plant', 'pl_cop_drop', 'pl_drop_elec', 'pl_drop_heat', 'pl_share_chi', 'pl_share_fan', 'pl_share_pump',
    'pl_resid', 'pl_pumpheat', 'pl_plr_min', 'pl_tcon_max', 'py_chi', 'py_fan', 'py_chw', 'py_cw', 'py_chi_diff_pct', 'py_fan_diff_pct', 'sw_tot_18',
    'sw_chi_18', 'sw_fan_18', 'sw_cop_18', 'sw_tot_22', 'sw_chi_22', 'sw_fan_22', 'sw_cop_22', 'sw_chi_23', 'sw_tot_24', 'sw_chi_24', 'sw_fan_24',
    'sw_cop_24', 'sw_tot_26', 'sw_chi_26', 'sw_fan_26', 'sw_cop_26', 'sw_tot_28', 'sw_chi_28', 'sw_fan_28', 'sw_cop_28', 'sw_tot_30', 'sw_chi_30',
    'sw_fan_30', 'sw_cop_30', 'sw_tot_32', 'sw_chi_32', 'sw_fan_32', 'sw_cop_32', 'sw_chi_max', 'chw_chi_722', 'chw_chi_80', 'chw_chi_889',
    'chw_chi_100', 'chw_chi_115', 'chw_chi_1278', 'var_chw', 'var_chw_ratio', 'var_total', 'var_cop', 'var_cube', 'var_exp',
    'm_chw_nom', 'm_cw_nom', 'dp_chw_nom', 'dp_cw_nom', 'p_chw_nom', 'p_cw_nom', 'om_p_chw', 'om_p_cw', 'stg_cases_n', 'stg_cap_13', 'stg_cap_24',
    'stg_cap_2667', 'stg_pump_each',
)


def CLAIMS(values):
    return [values[k].lstrip('-') for k in CLAIM_KEYS]


if __name__ == '__main__':
    if '--values' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for key, val in build(tmp).items():
                print(key, val)
    else:
        svgplot.main(build, TOPIC)
