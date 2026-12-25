#!/usr/bin/env python3
"""HVAC deep dive, loads (L1-9 heat load calculation, L2-17 peak load and equipment capacity), S228.

The computations are in src/Python/hvac/loads.py (standard library only; it reads envelope.py, solar.py, vent.py, psychro.py and heatpump.py, which reads the
R134a tables of data/hvac-refcycle-omc/).  This module writes data/hvac-loads/ (CSV and SVG) and says which numbers the two pages must contain.  Nothing here calls
omc, FMPy or the network.  Every outdoor condition, gain, schedule and capacity is an assumption or a synthetic series, not data of a real building.

    python3 src/Python/figures/fig_hvac_loads.py --rows    # print the table rows that the pages contain verbatim
"""
import csv
import json
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import heatpump as hp  # noqa: E402
import loads as L  # noqa: E402

TOPIC = 'hvac-loads'
PAGES = {'l1-9': 'book/deep-dive/hvac/l1-9-heat-load.md', 'l2-17': 'book/deep-dive/hvac/l2-17-peak-load-sizing.md'}
CHAPTERS = tuple(PAGES.values())
T0 = L.T0
SEEDS = (1, 2, 3)
SPREAD_SEEDS = tuple(range(1, 21))
EXC = (0.004, 0.01, 0.025, 0.05)
MARGINS = (1.0, 1.1, 1.25, 1.5)
KS = (1.0, 1.25, 1.5, 2.0)
WARM_C = (6.0e6, 12.0e6, 24.0e6)
WARM_H = (1, 2, 4, 8)
CLIMATE_LABEL = {'cold-dry': '寒く乾いた', 'mild-humid': '温和で湿った'}
AZ = (('西', 90.0), ('東', -90.0), ('南', 0.0), ('北', 180.0))


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def cells(row):
    return '| ' + ' | '.join(str(c) for c in row) + ' |'


def f0(v):
    return f'{v:.0f}'


def f1(v):
    return f'{v:.1f}'


def f2(v):
    return f'{v:.2f}'


def f3(v):
    return f'{v:.3f}'


def pct(v):
    return f'{v * 100:+.1f}'


# ---- L1-9 -------------------------------------------------------------------------------------------------------------------------

def rows_l19():
    t = L.summer_outdoor()
    room = L.room_day(t, L.T_COOL)
    room0 = L.room_day(t, L.T_COOL, c_mass=0.0)
    summer_rows, summer_csv = [], []
    for h in (6, 9, 12, 15, 16, 17, 18):
        r = room
        gains = r['gain_s'][h]
        summer_rows.append((f'{h}', f1(t[h]), f0(r['cond'][h]), f0(r['vent_s'][h]), f0(r['solar'][h]), f0(r['internal'][h]), f0(gains), f0(r['load_s'][h]), f0(r['load_l'][h]), f0(r['load'][h])))
        summer_csv.append((h, t[h], r['cond'][h], r['vent_s'][h], r['solar'][h], r['internal'][h], gains, r['load_s'][h], r['load_l'][h], r['load'][h]))
    tw = L.winter_outdoor()
    wint = L.room_day(tw, L.T_HEAT, month=1, day=15, x_out=None)
    winter_rows, winter_csv = [], []
    for h in (3, 8, 12, 15, 20):
        winter_rows.append((f'{h}', f1(tw[h]), f0(wint['cond'][h]), f0(wint['vent_s'][h]), f0(wint['solar'][h]), f0(wint['internal'][h]), f0(wint['load_s'][h])))
        winter_csv.append((h, tw[h], wint['cond'][h], wint['vent_s'][h], wint['solar'][h], wint['internal'][h], wint['load_s'][h]))
    t_design = min(tw)
    design = L.heating_design(t_design)
    lag_rows, lag_csv = [], []
    for name, az, cm, um in (('西', 90.0, 0.0, L.UA_MASS), ('西', 90.0, L.C_MASS, 2 * L.UA_MASS), ('西', 90.0, L.C_MASS, L.UA_MASS), ('西', 90.0, L.C_MASS, L.UA_MASS / 2),
                             ('西', 90.0, 4 * L.C_MASS, L.UA_MASS), ('東', -90.0, 0.0, L.UA_MASS), ('東', -90.0, L.C_MASS, L.UA_MASS)):
        g, ld = L.window_lag(az, cm, um)
        pg, hg = L.peak(g)
        pl, hl = L.peak(ld)
        tau = cm / um / 3600.0 if cm else 0.0
        lag_rows.append((name, f1(cm / 1e6), f0(um), f2(tau), f0(pg), f'{hg}', f0(pl), f'{hl}', f2(pl / pg)))
        lag_csv.append((name, cm, um, tau, pg, hg, pl, hl, pl / pg))
    az_rows, az_csv = [], []
    for name, az in AZ:
        r = L.room_day(t, L.T_COOL, azimuth=az)
        r0 = L.room_day(t, L.T_COOL, azimuth=az, c_mass=0.0)
        pt, ht = L.peak(r['load'])
        p0, h0 = L.peak(r0['load'])
        az_rows.append((name, f0(pt), f'{ht}', f1(pt / L.FLOOR), f0(p0), f'{h0}', pct(pt / p0 - 1)))
        az_csv.append((name, pt, ht, pt / L.FLOOR, p0, h0, pt / p0 - 1))
    # does the mass always lower the peak of the sensible load?  azimuth x radiant share x C x UA
    n_up, n_all, worst = 0, 0, None
    # -180 and 180 degrees are the same window (north): the grid starts at -165 so that every direction is counted once (S234)
    for az in range(-165, 181, 15):
        for f in (0.0, 0.3, 0.7, 1.0):
            for cm in (1e6, 3e6, 6e6, 12e6, 24e6):
                for um in (240.0, 480.0, 960.0):
                    a = max(L.room_day(t, L.T_COOL, azimuth=float(az), c_mass=0.0, f_sol=f)['load_s'])
                    b = max(L.room_day(t, L.T_COOL, azimuth=float(az), c_mass=cm, ua_mass=um, f_sol=f)['load_s'])
                    n_all += 1
                    if b > a + 1e-9:
                        n_up += 1
                        if worst is None or b / a > worst[0]:
                            worst = (b / a, az, f, cm, um)
    return {'summer': summer_rows, 'winter': winter_rows, 'lag': lag_rows, 'az': az_rows, 'summer_csv': summer_csv, 'winter_csv': winter_csv, 'lag_csv': lag_csv, 'az_csv': az_csv,
            'room': room, 'room0': room0, 'wint': wint, 't': t, 'tw': tw, 'design': design, 't_design': t_design, 'scan': (n_up, n_all, worst)}


def extra_l19(l19):
    room, wint = l19['room'], l19['wint']
    parts = L.envelope_parts()
    peak_s, h_s = L.peak(room['load_s'])
    peak_t, h_t = L.peak(room['load'])
    peak_g, h_g = L.peak(room['gain_s'])
    peak0, h0 = L.peak(l19['room0']['load_s'])
    day_load, day_gain = sum(room['load_s']), sum(room['gain_s'])
    w_min, h_wmin = min(wint['load_s']), wint['load_s'].index(min(wint['load_s']))
    return {'parts': parts, 'g': L.g_envelope(), 'gv1': L.g_vent(1.0, l19['t_design']), 'gv02': L.g_vent(0.2, l19['t_design']), 'peak_s': (peak_s, h_s), 'peak_t': (peak_t, h_t),
            'peak_g': (peak_g, h_g), 'peak0': (peak0, h0), 'day': (day_load, day_gain), 'w_min': (w_min, h_wmin), 'w_max': max(wint['load_s']),
            'night': (L.g_envelope() + L.g_vent(L.N_INF, l19['t_design'])) * (L.T_HEAT - l19['t_design']), 'tau': L.C_MASS / L.UA_MASS / 3600.0, 'wint_over': l19['design'] / -w_min,
            'lat_share': room['load_l'][h_t] / room['load'][h_t], 'shr': room['load_s'][h_t] / room['load'][h_t], 'sol_part': L.window_gain(7, 23, 90.0)[h_t], 'mass3': wint['mass'][3]}


# ---- L2-17 ------------------------------------------------------------------------------------------------------------------------

def rows_l217():
    years = {s: L.year_temps(s) for s in SEEDS}
    spread = [L.year_temps(s)[0] for s in SPREAD_SEEDS]
    temp_rows, temp_csv = [], []
    for p in EXC:
        vals = [L.exceed_temp(x, p) for x in spread]
        t1 = L.exceed_temp(years[1][0], p)
        temp_rows.append((f'{p * 100:g}', f1(t1), f1(min(vals)), f1(max(vals))))
        temp_csv.append((p, t1, min(vals), max(vals), sum(vals) / len(vals)))
    annual = {s: L.annual_cooling(s) for s in SEEDS}
    short_rows, short_csv = [], []
    for p in EXC:
        cells_ = []
        csv_ = [p]
        for s in SEEDS:
            loads, temps = annual[s]
            td = L.exceed_temp(temps, p)
            cap = L.design_day_peak(td)
            n, occ = L.shortage_hours(loads, cap)
            cells_.append((td, cap, n, occ))
            csv_.extend((td, cap, n))
        td1, cap1, n1, occ = cells_[0]
        short_rows.append((f'{p * 100:g}', f1(td1), f0(cap1), f'{n1}', f'{cells_[1][2]}', f'{cells_[2][2]}'))
        short_csv.append(tuple(csv_))
    loads1, temps1 = annual[1]
    td1 = L.exceed_temp(temps1, 0.01)
    cap1 = L.design_day_peak(td1)
    occ_loads = [x for i, x in enumerate(loads1) if L.OCC[i % 24]]
    margin_rows, margin_csv = [], []
    cool_loads = [x for x in occ_loads if x > 0.0]
    for m in MARGINS:
        cap = cap1 * m
        n, occ = L.shortage_hours(loads1, cap)
        mean_lf = sum(cool_loads) / len(cool_loads) / cap
        below = sum(1 for x in cool_loads if x < 0.3 * cap) / len(cool_loads)
        margin_rows.append((f'{m:g}', f0(cap), f'{n}', f2(mean_lf), f1(below * 100)))
        margin_csv.append((m, cap, n, mean_lf, below, len(cool_loads)))
    t = L.summer_outdoor()
    rooms = {n: L.room_day(t, L.T_COOL, azimuth=az) for n, az in AZ}
    rooms0 = {n: L.room_day(t, L.T_COOL, azimuth=az, c_mass=0.0) for n, az in AZ}
    big = {n: L.room_day(t, L.T_COOL, azimuth=az, light_equip=3.0) for n, az in AZ}
    sim_rows, sim_csv = [], []
    for label, pair, src in (('東と西（熱容量あり）', ('東', '西'), rooms), ('東と西（熱容量 0）', ('東', '西'), rooms0), ('東と西（照明・機器 3 倍）', ('東', '西'), big),
                             ('南と北', ('南', '北'), rooms), ('西と西', ('西', '西'), rooms)):
        pk, sp, ratio = L.simultaneity([src[pair[0]]['load'], src[pair[1]]['load']])
        sim_rows.append((label, f0(sp), f0(pk), f3(ratio)))
        sim_csv.append((label, sp, pk, ratio))
    over_rows, over_csv, over_raw = [], [], {}
    for name in hp.CLIMATES:
        cl = hp.climate(name)
        temps = [T - T0 for T, _ in cl]
        td = L.below_temp(temps, 0.01)
        base = {}
        for k in KS:
            rated, qd = L.rated_for_design(td, k)
            s0 = hp.season(cl, q_cap_design=rated, cd=0.0)
            s1 = hp.season(cl, q_cap_design=rated, cd=0.25)
            hist = L.plr_histogram(cl, rated)
            e1 = s1['q'] / s1['scop']
            base.setdefault(1.0, e1)
            over_rows.append((CLIMATE_LABEL[name], f'{k:g}', f1(rated), f1(s1['q_bk'] / s1['q'] * 100), f2(s0['scop']), f2(s1['scop']), f0(e1), pct(e1 / base[1.0] - 1), f1(hist[0] * 100)))
            over_csv.append((name, k, rated, qd, td, s1['q_bk'] / s1['q'], s0['scop'], s1['scop'], e1, e1 / base[1.0] - 1, hist[0], sum(hist[:2])))
            over_raw[(name, k)] = {'rated': rated, 'qd': qd, 'td': td, 's0': s0, 's1': s1, 'hist': hist}
    warm_rows, warm_csv = [], []
    gn = L.g_envelope() + L.g_vent(L.N_INF)
    gd = L.g_envelope() + L.g_vent(L.N_OCC)
    steady = gd * (L.T_HEAT - 0.0)
    for hw in WARM_H:
        row, csv_ = [f'{hw}'], [hw]
        for c in WARM_C:
            q, ts = L.warmup_power(0.0, L.T_HEAT, 14 - hw, hw, gn, c)
            row.append(f'{q / 1000:.1f}（{q / steady:.1f} 倍）')
            csv_.extend((q, q / steady))
        e = L.intermittent_energy(0.0, L.T_HEAT, hw, gn, gd, WARM_C[1])
        row.append(f1((1 - e['e_int'] / e['e_cont']) * 100))
        csv_.append(1 - e['e_int'] / e['e_cont'])
        warm_rows.append(tuple(row))
        warm_csv.append(tuple(csv_))
    return {'temps': temp_rows, 'short': short_rows, 'margin': margin_rows, 'sim': sim_rows, 'over': over_rows, 'warm': warm_rows, 'temps_csv': temp_csv, 'short_csv': short_csv,
            'margin_csv': margin_csv, 'sim_csv': sim_csv, 'over_csv': over_csv, 'warm_csv': warm_csv, 'over_raw': over_raw, 'annual': annual, 'steady': steady, 'gn': gn, 'gd': gd,
            'rooms': rooms, 'rooms0': rooms0, 'td1': td1, 'cap1': cap1}


def extra_l217(l217):
    rooms = l217['rooms']
    sens = L.simultaneity([rooms['東']['load_s'], rooms['西']['load_s']])
    peak_hours = {n: L.peak(r['load'])[1] for n, r in rooms.items()}
    raw = l217['over_raw']
    mh = {k: raw[('mild-humid', k)] for k in KS}
    return {'sens_ratio': sens[2], 'peak_hours': peak_hours, 'rated_ratio': {k: raw[('cold-dry', k)]['rated'] / raw[('cold-dry', k)]['qd'] for k in KS},
            'plr_mean': {k: raw[('cold-dry', k)]['s0']['plr_sum'] / raw[('cold-dry', k)]['s0']['plr_n'] for k in KS}, 'td': {n: raw[(n, 1.0)]['td'] for n in hp.CLIMATES},
            'qd': {n: raw[(n, 1.0)]['qd'] for n in hp.CLIMATES}, 'bal': {k: mh[k]['s1']['bal_hours'] for k in KS},
            'steady': l217['steady'], 'occupied': 3650,
            'save': {c / 1e6: 1 - L.intermittent_energy(0.0, L.T_HEAT, 1, l217['gn'], l217['gd'], c)['e_int'] / L.intermittent_energy(0.0, L.T_HEAT, 1, l217['gn'], l217['gd'], c)['e_cont'] for c in WARM_C}}


# ---- figures ------------------------------------------------------------------------------------------------------------------------

def figure_day(out, l19):
    xs = [h + 0.5 for h in range(24)]
    room, room0 = l19['room'], l19['room0']
    g, ld = L.window_lag(90.0, L.C_MASS, L.UA_MASS)
    series = [{'name': 'window solar heat gain (west)', 'x': xs, 'y': [v / 1000 for v in g], 'color': '#c1121f'},
              {'name': 'cooling load from the window alone', 'x': xs, 'y': [v / 1000 for v in ld], 'color': '#1f6fb2', 'dash': '7 4'},
              {'name': 'sensible load of the room (with mass)', 'x': xs, 'y': [v / 1000 for v in room['load_s']], 'color': '#2a9d8f'},
              {'name': 'sensible load (zero heat capacity)', 'x': xs, 'y': [v / 1000 for v in room0['load_s']], 'color': '#8a5a44', 'dash': '2 3'}]
    pg, hg = L.peak(g)
    pl, hl = L.peak(ld)
    svgplot.line_chart(out / 'day.svg', series, title='Summer design day of the synthetic room: heat gain and cooling load (west window, clear sky)',
                       desc=f'Hourly mean of the solar heat gain through the 8 square metre west window (peak {pg / 1000:.2f} kW in the hour starting at {hg} h), the cooling load that comes from the window alone when part of the gain first warms the room surfaces (peak {pl / 1000:.2f} kW in the hour starting at {hl} h), and the sensible load of the whole room with and without the heat capacity of the surfaces (peaks {max(room["load_s"]) / 1000:.2f} and {max(room0["load_s"]) / 1000:.2f} kW). Synthetic outdoor conditions and assumed gains.',
                       x_label='clock time (h)', y_label='kW', x_min=0, x_max=24, y_min=0)


def figure_over(out, l217):
    raw = l217['over_raw']
    series = []
    for name, color in (('cold-dry', '#1f6fb2'), ('mild-humid', '#c1121f')):
        for cd, dash in ((0.25, ''), (0.0, '7 4')):
            e0 = None
            ys = []
            for k in KS:
                s = raw[(name, k)]['s1' if cd else 's0']
                e = s['q'] / s['scop']
                e0 = e0 or e
                ys.append((e / e0 - 1) * 100)
            item = {'name': f'{name}, Cd {cd:g}', 'x': list(KS), 'y': ys, 'color': color}
            if dash:
                item['dash'] = dash
            series.append(item)
    svgplot.line_chart(out / 'oversize.svg', series, title='Electricity of a heating season against the capacity factor k (k = 1: the capacity at the design temperature equals the design load)',
                       desc='Change of the electric energy of a heating season (heat pump of L2-9 with a backup heater, two synthetic climates) when the capacity at the 1 percent design outdoor temperature is k times the design load, for k from 1 to 2, relative to k = 1. Solid lines: on/off part-load factor with Cd 0.25; dashed lines: the COP does not depend on the load factor.',
                       x_label='capacity factor k', y_label='change of electric energy (percent)', x_min=1, x_max=2)


def figure_warm(out, l217):
    gn, gd = l217['gn'], l217['gd']
    series = []
    for c, color, dash in zip(WARM_C, ('#1f6fb2', '#c1121f', '#2a9d8f'), ('', '7 4', '2 3')):
        hs = [1.0 + 0.5 * k for k in range(15)]
        ys = [L.warmup_power(0.0, L.T_HEAT, 14 - h, h, gn, c)[0] / 1000 for h in hs]
        s = {'name': f'C = {c / 1e6:g} MJ/K', 'x': hs, 'y': ys, 'color': color}
        if dash:
            s['dash'] = dash
        series.append(s)
    svgplot.line_chart(out / 'warm.svg', series, title='Heating power needed to bring the building back to 20 degC after the night, against the warm-up time (outdoor 0 degC)',
                       desc='Constant heating power of the one-node building (envelope 100.8 W/K plus infiltration 0.2 air changes per hour, outdoor 0 degC) that returns it to 20 degC after a warm-up of the given length, when the heating was off from 18 h, for three building heat capacities. The power for 1 h is several times the steady value of about 2.9 kW.',
                       x_label='warm-up time (h)', y_label='heating power (kW)', x_min=1, x_max=8, y_min=0)


# ---- build ----------------------------------------------------------------------------------------------------------------------------

def build(out):
    out = Path(out)
    l19, l217 = rows_l19(), rows_l217()
    e19, e217 = extra_l19(l19), extra_l217(l217)
    write_csv(out / 'l19_summer.csv', ('hour', 't_out_degc', 'conduction_w', 'vent_sensible_w', 'solar_w', 'internal_w', 'sensible_gain_w', 'sensible_load_w', 'latent_load_w', 'total_load_w'), l19['summer_csv'])
    write_csv(out / 'l19_winter.csv', ('hour', 't_out_degc', 'conduction_w', 'vent_sensible_w', 'solar_w', 'internal_w', 'sensible_load_w'), l19['winter_csv'])
    write_csv(out / 'l19_lag.csv', ('window', 'c_mass_j_per_k', 'ua_mass_w_per_k', 'tau_h', 'gain_peak_w', 'gain_peak_hour', 'load_peak_w', 'load_peak_hour', 'ratio'), l19['lag_csv'])
    write_csv(out / 'l19_orient.csv', ('window', 'total_peak_w', 'peak_hour', 'w_per_m2', 'total_peak_zero_capacity_w', 'peak_hour_zero_capacity', 'change'), l19['az_csv'])
    write_csv(out / 'l217_temps.csv', ('exceed_share', 'seed1_degc', 'min_20_seeds', 'max_20_seeds', 'mean_20_seeds'), l217['temps_csv'])
    write_csv(out / 'l217_short.csv', ('exceed_share', 's1_design_degc', 's1_capacity_w', 's1_short_hours', 's2_design_degc', 's2_capacity_w', 's2_short_hours', 's3_design_degc', 's3_capacity_w', 's3_short_hours'), l217['short_csv'])
    write_csv(out / 'l217_margin.csv', ('margin', 'capacity_w', 'short_hours', 'mean_load_factor', 'share_below_0_3', 'cooling_hours'), l217['margin_csv'])
    write_csv(out / 'l217_simultaneity.csv', ('rooms', 'sum_of_peaks_w', 'peak_of_sum_w', 'ratio'), l217['sim_csv'])
    write_csv(out / 'l217_oversize.csv', ('climate', 'k', 'rated_kw', 'design_load_kw', 'design_degc', 'backup_share', 'scop_cd0', 'scop_cd025', 'electricity_kwh_cd025', 'change', 'share_plr_below_0_2', 'share_plr_below_0_4'), l217['over_csv'])
    write_csv(out / 'l217_warmup.csv', ('warm_hours', 'q_c6_w', 'ratio_c6', 'q_c12_w', 'ratio_c12', 'q_c24_w', 'ratio_c24', 'saving_c12'), l217['warm_csv'])
    figure_day(out, l19)
    figure_over(out, l217)
    figure_warm(out, l217)
    prov = json.loads((ROOT / 'data/hvac-refcycle-omc/provenance.json').read_text(encoding='utf-8'))
    (out / 'README.md').write_text('\n'.join([
        '# data/hvac-loads', '',
        'Heat load calculation and equipment capacity for the HVAC deep dive (L1-9 and L2-17).', '',
        '- Python (standard library only): src/Python/hvac/loads.py, written by src/Python/figures/fig_hvac_loads.py.',
        f'- The heat pump of L2-17 is the one of heatpump.py (R134a tables of data/hvac-refcycle-omc/, MSL {prov["msl"]}, omc {prov["omc"]}, local run, not CI).',
        '- Every outdoor condition, internal gain, schedule, heat capacity and equipment capacity is an ASSUMPTION or a SYNTHETIC series (no weather file, no measured data, no value of a standard).', ''
    ]), encoding='utf-8')
    return {'l19': l19, 'l217': l217, 'e19': e19, 'e217': e217}


# ---- what the pages contain ------------------------------------------------------------------------------------------------------------

def all_rows(values=None):
    l19, l217 = (values['l19'], values['l217']) if values else (rows_l19(), rows_l217())
    return {'l1-9 summer': [cells(r) for r in l19['summer']], 'l1-9 winter': [cells(r) for r in l19['winter']], 'l1-9 lag': [cells(r) for r in l19['lag']],
            'l1-9 az': [cells(r) for r in l19['az']],
            'l2-17 temps': [cells(r) for r in l217['temps']], 'l2-17 short': [cells(r) for r in l217['short']], 'l2-17 margin': [cells(r) for r in l217['margin']],
            'l2-17 sim': [cells(r) for r in l217['sim']], 'l2-17 over': [cells(r) for r in l217['over']], 'l2-17 warm': [cells(r) for r in l217['warm']]}


def facts(l19, l217, e19, e217):
    """Numbers that the pages write in a sentence (name -> the string the page contains)."""
    parts = e19['parts']
    n_up, n_all, worst = l19['scan']
    raw = l217['over_raw']
    cd1, cd2 = raw[('cold-dry', 1.0)], raw[('cold-dry', 2.0)]
    mh1, mh2 = raw[('mild-humid', 1.0)], raw[('mild-humid', 2.0)]
    return {
        'l1-9': {'g_wall': f1(parts['wall']), 'g_roof': f1(parts['roof']), 'g_window': f1(parts['window']), 'g': f1(e19['g']), 'gv1': f1(e19['gv1']),
                 'design': f0(l19['design']), 'w_min': f0(-e19['w_min'][0]), 'ratio': f2(e19['wint_over']), 'w_max': f0(e19['w_max']), 'night': f0(e19['night']),
                 'mass3': f0(e19['mass3']), 'vent_diff': f0(l19['design'] - e19['night']), 'diff_all': f0(l19['design'] + e19['w_min'][0]), 'peak_s': f0(e19['peak_s'][0]), 'peak0': f0(e19['peak0'][0]), 'change': pct(e19['peak_s'][0] / e19['peak0'][0] - 1),
                 'day': f0(e19['day'][0]), 'lat_share': f1(e19['lat_share'] * 100), 'shr': f2(e19['shr']), 'n_up': f'{n_up}', 'n_all': f'{n_all}',
                 'worst': pct(worst[0] - 1), 'peak_t': f0(e19['peak_t'][0]), 'peak_t_m2': f1(e19['peak_t'][0] / L.FLOOR)},
        'l2-17': {'td1': f1(l217['td1']), 'cap1': f0(l217['cap1']), 'rated_ratio': f2(e217['rated_ratio'][1.0]), 'qd_cold': f2(e217['qd']['cold-dry']), 'td_cold': f1(e217['td']['cold-dry']),
                  'rated_cold': f1(cd1['rated']), 'plr_mean': f2(e217['plr_mean'][1.0]), 'steady': f0(e217['steady']), 'save6': f1(e217['save'][6.0] * 100), 'save12': f1(e217['save'][12.0] * 100), 'save24': f1(e217['save'][24.0] * 100),
                  'bal_cold': f0(cd1['s1']['bal_hours']), 'bal_mild': f0(mh1['s1']['bal_hours']), 'cold_up': pct(cd2['s1']['q'] / cd2['s1']['scop'] / (cd1['s1']['q'] / cd1['s1']['scop']) - 1),
                  'mild_up': pct(mh2['s1']['q'] / mh2['s1']['scop'] / (mh1['s1']['q'] / mh1['s1']['scop']) - 1),
                  'cold_cd0': pct(cd2['s0']['q'] / cd2['s0']['scop'] / (cd1['s0']['q'] / cd1['s0']['scop']) - 1), 'mild_cd0': pct(mh2['s0']['q'] / mh2['s0']['scop'] / (mh1['s0']['q'] / mh1['s0']['scop']) - 1)},
    }


def inline_values(l19, l217, e19, e217):
    f = facts(l19, l217, e19, e217)
    return {k: list(dict.fromkeys(v.values())) for k, v in f.items()}


def inline(values):
    return inline_values(values['l19'], values['l217'], values['e19'], values['e217'])


def CLAIMS(values):
    claims = [line for lines in all_rows(values).values() for line in lines]
    for page_claims in inline(values).values():
        claims.extend(page_claims)
    return claims


def page_claims(values):
    rows = all_rows(values)
    by_page = {'l1-9': ['l1-9 summer', 'l1-9 winter', 'l1-9 lag', 'l1-9 az'], 'l2-17': ['l2-17 temps', 'l2-17 short', 'l2-17 margin', 'l2-17 sim', 'l2-17 over', 'l2-17 warm']}
    nums = inline(values)
    return {k: [line for name in names for line in rows[name]] + nums[k] for k, names in by_page.items()}


if __name__ == '__main__':
    if '--rows' in sys.argv:
        l19, l217 = rows_l19(), rows_l217()
        v = {'l19': l19, 'l217': l217, 'e19': extra_l19(l19), 'e217': extra_l217(l217)}
        for name, lines in all_rows(v).items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
        import pprint
        pprint.pprint(facts(l19, l217, v['e19'], v['e217']))
        pprint.pprint({'e19': v['e19'], 'e217': v['e217'], 'scan': l19['scan'], 'design': l19['design'], 't_design': l19['t_design'], 'td1': l217['td1'], 'cap1': l217['cap1']})
    else:
        target = ROOT / 'data' / TOPIC
        target.mkdir(parents=True, exist_ok=True)
        build(target)
