#!/usr/bin/env python3
"""S242 の監査（記号 h9）の記録を作る。src/Python/hvac/plant.py の関数と data/hvac-plant-omc/ の記録だけを使う（omc・ネットワークは呼ばない）。

使い方: .venv/bin/python data/hvac-bodies-audit-2026-12-h9/build_h9_records.py
書き出す CSV（この表と同じ場所）:
- eir_nominal.csv        定格点の COP 5.859 と 5.89 の差の内訳（曲線の値）
- carnot_low_load.csv    カルノー形が低負荷で良く見える理由の対照（アプローチ一定、冷却水の温度上昇一定）
- tcon_rise.csv          凝縮器入口を上げたときの COP が範囲の中（12.78〜26.67 ℃）で上がる流量の割合
- sens_evap.csv          蒸発器出口を 1 K 上げたときの COP の符号が変わる理由（曲線ごとの比）
- merkel_straight.csv    Merkel の積分の差の原因（飽和線の直線近似）の対照
- plant_pump_heat.csv    Python のプラントが omc より 0.8 % 小さい原因（冷水ポンプの熱）と、設定温度の対照
- cube_law.csv           変流量のポンプ動力の指数
- staging_margin.csv     台数制御の余裕
- pump_density.csv       ポンプ動力 1183 W と 1188 W の差（密度）
- plant_cop.csv          プラント COP の分子の定義ごとの値
- evap_bound.csv         蒸発損失の上限
"""
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import plant as PL      # noqa: E402
import psychro as PS    # noqa: E402

OMC = ROOT / 'data/hvac-plant-omc'
T0 = 273.15
CP = PL.CP_W
R = PL.EIR
M0 = R['m_eva_nom']
UA_FWAT = 0.1082 + 1.667 - 0.7713      # cWatFra of the default UAMerkel record at FRWat = 1


def g(x, n=7):
    return f'{x:.{n}g}'


def write(name, header, rows):
    with open(HERE / name, 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def omc(name):
    with open(OMC / f'{name}.csv', newline='') as f:
        rows = list(csv.DictReader(f))
    return {k: [float(r[k]) for r in rows] for k in rows[0]}


def cases():
    with open(OMC / 'plant_cases.csv', newline='') as f:
        return {r['case']: {k: float(v) for k, v in r.items() if k not in ('case', 'override')} for r in csv.DictReader(f)}


# ---- chiller ------------------------------------------------------------------------------------------------------------------------------------------------------
def eir_nominal():
    bq = PL.biquadratic
    cap = bq(R['capFunT'], R['TEvaLvg_nom_c'], R['TConEnt_nom_c'])
    eirt = bq(R['EIRFunT'], R['TEvaLvg_nom_c'], R['TConEnt_nom_c'])
    eirp1 = sum(R['EIRFunPLR'])
    pt = PL.eir_point(R['TConEnt_nom_c'], R['TEvaLvg_nom_c'], M0)
    return [('capFunT_at_8.89_26.67', g(cap)), ('EIRFunT_at_8.89_26.67', g(eirt)), ('EIRFunPLR_at_PLR_1', g(eirp1)),
            ('COP_if_PLR_were_1', g(R['COP_nom'] / (eirt * eirp1))), ('COP_if_only_EIRFunT_is_not_1', g(R['COP_nom'] / eirt)),
            ('python_PLR1_at_the_rated_flow', g(pt['plr1'])), ('python_EIRFunPLR_at_that_PLR', g(pt['eirp'])), ('python_COP', g(pt['COP']))]


def carnot_variant(f, scale_app=True, scale_con=True):
    """Carnot_TEva steady state with the approach and the condenser water rise optionally frozen at their full-load values."""
    c = PL.CARNOT
    eta, q_con_nom = PL.carnot_eta(c)
    q_eva = -f * M0 * CP * PL.D_T_EVA
    y = q_eva / c['Q_eva_nom']
    p = -q_eva / 5.0
    for _ in range(400):
        q_con = -q_eva + p
        dtw = q_con / (c['m_con'] * CP) if scale_con else q_con_nom / (c['m_con'] * CP)
        t_con = 26.67 + T0 + dtw + (q_con / q_con_nom if scale_app else 1.0) * PL.T_APP
        t_eva = 8.89 + T0 - (y if scale_app else 1.0) * PL.T_APP
        cop = eta * t_eva / max(t_con - t_eva, 1.0)
        pn = -q_eva / cop
        if abs(pn - p) < 1e-9:
            break
        p = pn
    return -q_eva / p, t_con - t_eva


def carnot_low_load():
    rows = []
    for f in (1.0, 0.81, 0.62, 0.43, 0.24, 0.05):
        full, lift = carnot_variant(f)
        rows.append((f, g(full), g(lift), g(carnot_variant(f, scale_app=False)[0]), g(carnot_variant(f, scale_con=False)[0])))
    return rows


def tcon_rise():
    rows = []
    for k in range(1, 21):
        f = k / 20
        best, t_min, prev, rises = 1e9, None, None, False
        for i in range(1401):
            t = 12.78 + i * (26.67 - 12.78) / 1400
            c = PL.eir_point(t, 8.89, f * M0)['COP']
            if c < best:
                best, t_min = c, t
            if prev is not None and c > prev + 1e-12:
                rises = True
            prev = c
        rows.append((g(f, 3), rises, g(t_min, 5), g(best), g(PL.eir_point(26.67, 8.89, f * M0)['COP'])))
    for f in (0.64, 0.66, 0.09):
        rises = any(PL.eir_point(12.78 + (i + 1) * 13.89 / 1400, 8.89, f * M0)['COP'] > PL.eir_point(12.78 + i * 13.89 / 1400, 8.89, f * M0)['COP'] + 1e-12 for i in range(1400))
        rows.append((g(f, 3), rises, '', '', ''))
    return rows


def tcon_cap_rows():
    rows = []
    for t in (20.0, 23.0, 26.67):
        p = PL.eir_point(t, 8.89, 0.4 * M0)
        rows.append((t, g(p['cap']), g(p['plr1']), g(p['eirt']), g(p['eirp']), g(p['COP'])))
    return rows


def sens_evap():
    rows = []
    for f in (1.0, 0.5, 0.3):
        a, b = PL.eir_point(24.0, 8.89, f * M0), PL.eir_point(24.0, 9.89, f * M0)
        rows.append((f, g(a['plr1']), g(b['cap'] / a['cap']), g(b['plr1'] / a['plr1']), g(b['eirt'] / a['eirt']), g(b['eirp'] / a['eirp']), g(b['COP'] / a['COP'])))
    return rows


# ---- cooling tower: the straight-line saturation enthalpy -----------------------------------------------------------------------------------------------------
def hms(t):
    """Saturated moist air enthalpy per kg of moist air."""
    x = PS.x_sat(t + T0)
    return PS.enthalpy(t + T0, x) / (1 + x)


def air_out_t(h_target, t_wb):
    lo, hi = t_wb, t_wb + 60
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if hms(mid) < h_target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def me_integral(t_in, t_out, t_wb, hs, lg, n=200):
    hai = hms(t_wb)
    h = (t_in - t_out) / n
    f = lambda t: CP / (hs(t) - (hai + lg * CP * (t - t_out)))
    s = f(t_out) + f(t_in)
    for i in range(1, n):
        s += (4 if i % 2 else 2) * f(t_out + i * h)
    return s * h / 3


def me_straight(t_in, t_out, t_wb, lg=1.2):
    """Merkel integral per kg of moist air with the saturation enthalpy replaced by the chord between the entering wet bulb and the air leaving state (the equivalent heat capacity of the Buildings model)."""
    tao = air_out_t(hms(t_wb) + lg * CP * (t_in - t_out), t_wb)
    cpe = (hms(tao) - hms(t_wb)) / max(tao - t_wb, 0.01)
    return me_integral(t_in, t_out, t_wb, lambda t: hms(t_wb) + cpe * (t - t_wb), lg)


def solve_t_out(me_fun, me_target, t_in, t_wb):
    lo, hi = t_wb + 1e-6, t_in - 1e-6
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        if me_fun(t_in, mid, t_wb) > me_target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def merkel_straight():
    d = omc('tow_merkel_wb')
    wb = [x - T0 for x in d['wb.y']]
    out = [x - T0 for x in d['tow.TLvg']]
    me_page = PL.merkel_number(33.52, 26.67, 22.0, 1.2)
    me_d = me_straight(33.52, 26.67, 22.0)
    rows = []
    for w, o in zip(wb, out):
        page = PL.merkel_two(33.52, w, me_page, 1.2)
        line = solve_t_out(me_straight, me_d * UA_FWAT, 33.52, w)
        line1 = solve_t_out(me_straight, me_d, 33.52, w)
        rows.append((g(w, 4), g(o, 6), g(page - o, 4), g(line - o, 4), g(line1 - o, 4)))
    # the curved saturation line with the air counted per kg of moist air, at the two ends only (the bisection is not monotone in between)
    me_c = me_integral(33.52, 26.67, 22.0, hms, 1.2)
    curved5 = solve_t_out(lambda a, b, c: me_integral(a, b, c, hms, 1.2), me_c, 33.52, wb[0]) - out[0]
    rows.append(('curved_moist_air_basis_at_wet_bulb_5', '', '', g(curved5, 4), ''))
    return rows


# ---- plant -----------------------------------------------------------------------------------------------------------------------------------------------------------
SHAPE, WB = PL.day_profile()
HEAT_CHW = 1188.101423      # W, the omc chilled-water pump power at nominal flow (its electricity goes into the water)


def plant_hour(shape_v, wb_c, t_con_set_c, rec, heat=0.0, m_chw=None):
    q_load = shape_v * PL.Q_PEAK + heat
    m_chw = m_chw or rec['m_eva_nom']
    m_cw = rec['m_con_nom']
    d_t_load = q_load / (m_chw * CP)

    def tower(y):
        t_in = t_con_set_c + 6.85
        for _ in range(15):
            tw = PL.york_leaving(t_in, wb_c, y)
            ch = PL.eir_point(tw['T_out'], 8.89, m_chw, d_t=d_t_load, rec=rec)
            new = tw['T_out'] + (-ch['Q_eva'] + ch['P']) / (m_cw * CP)
            if abs(new - t_in) < 1e-6:
                break
            t_in = new
        return tw['T_out'], ch, tw

    t_hi, ch_hi, tw_hi = tower(1.0)
    t_lo, ch_lo, tw_lo = tower(0.3)
    if t_con_set_c <= t_hi:
        ch, tw = ch_hi, tw_hi
    elif t_con_set_c >= t_lo:
        ch, tw = ch_lo, tw_lo
    else:
        lo, hi = 0.3, 1.0
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if tower(mid)[0] > t_con_set_c:
                lo = mid
            else:
                hi = mid
        ch, tw = tower(0.5 * (lo + hi))[1:]
    return ch['P'], tw['P_fan']


def plant_day(t_con_set, rec, steps=4, pump_heat=True, var=False):
    n, dt = 24 * steps, 3600.0 / steps
    p_chi = p_fan = heat_kwh = 0.0
    for i in range(n):
        s, w = PL.profile_at((i + 0.5) * dt, SHAPE, WB)
        m = max(0.3 * rec['m_eva_nom'], s * PL.Q_PEAK / 4180.0 / 10.89) if var else rec['m_eva_nom']
        heat = HEAT_CHW * (m / rec['m_eva_nom']) ** 3 if pump_heat else 0.0
        p, f = plant_hour(s, w, t_con_set, rec, heat=heat, m_chw=m)
        p_chi += p * dt / 3.6e6
        p_fan += f * dt / 3.6e6
        heat_kwh += heat * dt / 3.6e6
    return p_chi, p_fan, heat_kwh


def plant_pump_heat():
    rows = []
    for steps in (2, 4, 12):
        for heat in (False, True):
            p, f, h = plant_day(22.0, R, steps, heat)
            rows.append(('fixed_flow', steps, heat, g(p, 6), g(f, 6), g(h, 5)))
    for heat in (False, True):
        p, f, h = plant_day(22.0, R, 4, heat, var=True)
        rows.append(('variable_flow', 4, heat, g(p, 6), g(f, 6), g(h, 5)))
    return rows


def plant_counterfactual():
    bq = PL.biquadratic
    cap_nom = bq(R['capFunT'], 8.89, 26.67)
    eirt_nom = bq(R['EIRFunT'], 8.89, 26.67)
    recs = (('record', R), ('capFunT_frozen', dict(R, capFunT=(cap_nom, 0, 0, 0, 0, 0))), ('EIRFunT_frozen', dict(R, EIRFunT=(eirt_nom, 0, 0, 0, 0, 0))))
    rows = []
    for name, rec in recs:
        for t in (18, 22, 24, 26):
            rows.append((name, t, g(plant_day(float(t), rec, 4)[0], 6)))
    return rows


def cube_law():
    tab = SHAPE

    def fr(s):
        return max(0.3, s * 377000.0 / 4180.0 / 10.89 / M0)

    def energy(n, steps):
        e, N = 0.0, 24 * steps
        for i in range(N):
            s, _ = PL.profile_at((i + 0.5) * 3600.0 / steps, tab, [0.0] * 24)
            e += fr(s) ** n * 3600.0 / steps
        return e / 3600.0 * HEAT_CHW / 1000.0

    steps = 60
    floor = sum(1 for i in range(24 * steps) if PL.profile_at((i + 0.5) * 3600.0 / steps, tab, [0.0] * 24)[0] * 377000.0 / 4180.0 / 10.89 / M0 < 0.3) / (24 * steps)
    omc_e = cases()['varchw']['EChw_kWh']
    lo, hi = 2.0, 3.5
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if energy(mid, steps) > omc_e:
            lo = mid
        else:
            hi = mid
    return [('cube_law_fine_steps_kWh', g(energy(3.0, steps), 6)), ('cube_law_2_steps_per_hour_kWh', g(energy(3.0, 2), 6)), ('omc_variable_flow_pump_kWh', g(omc_e, 6)),
            ('exponent_that_reproduces_omc_with_fine_steps', g(0.5 * (lo + hi), 5)), ('fraction_of_day_at_the_30_percent_floor', g(floor, 4))]


def staging_margin():
    rows = []
    for tc in (13.0, 18.0, 24.0, 26.67):
        wins = ties = carried = 0
        best = (9e9, 0)
        for kw in range(5, 700):
            o = PL.staging(kw * 1000.0, tc, pumps=True)
            if o[1] is None:
                continue
            carried += 1
            if o[2] is not None:
                if o[2] < o[1]:
                    wins += 1
                if o[2] / o[1] < best[0]:
                    best = (o[2] / o[1], kw)
        cops = []
        for p in (1.0, 0.76, 0.5):
            cops.append((p, PL.eir_point(tc, 8.89, p * M0)['COP'], PL.eir_point(tc, 8.89, p / 2 * M0)['COP']))
        rows.append((tc, carried, wins, g(best[0], 5), best[1], g(cops[0][1], 6), g(cops[0][2], 6), g(cops[1][1], 6), g(cops[1][2], 6)))
    return rows


def pump_density():
    day = omc('plant_day')
    rho = 995.586
    return [('omc_chw_W', g(day['pumChw.P'][0], 7)), ('omc_cw_W', g(day['pumCw.P'][0], 7)),
            ('rho_995.586_eta_0.49_chw_W', g(10.35 / rho * PL.DP_CHW / 0.49, 7)), ('rho_995.586_eta_0.49_cw_W', g(19.24 / rho * PL.DP_CW / 0.49, 7)),
            ('rho_1000_eta_0.49_chw_W', g(PL.pump_power(M0, M0, PL.DP_CHW), 7)), ('rho_1000_eta_0.49_cw_W', g(PL.pump_power(R['m_con_nom'], R['m_con_nom'], PL.DP_CW), 7)),
            ('rated_flow_from_the_capacity_kg_s', g(471.2e3 / (CP * 10.89), 6)), ('eta_hyd_times_eta_mot', g(0.7 * 0.7, 3))]


def plant_cop():
    c = cases()
    b = c['base']
    tot = lambda k: c[k]['EChi_kWh'] + c[k]['EChw_kWh'] + c[k]['ECw_kWh'] + c[k]['EFan_kWh']
    rows = [('chiller_COP_evaporator_over_chiller', g(b['EEva_kWh'] / b['EChi_kWh'], 6)), ('chiller_COP_load_over_chiller', g(b['ELoad_kWh'] / b['EChi_kWh'], 6)),
            ('plant_COP_load_over_total', g(b['ELoad_kWh'] / tot('base'), 6)), ('plant_COP_evaporator_over_total', g(b['EEva_kWh'] / tot('base'), 6)),
            ('drop_load_basis_vs_chiller_percent', g(100 * (1 - (b['ELoad_kWh'] / tot('base')) / (b['EEva_kWh'] / b['EChi_kWh'])), 5)),
            ('drop_same_numerator_percent', g(100 * (1 - b['EChi_kWh'] / tot('base')), 5)),
            ('variable_flow_plant_COP_load_over_total', g(c['varchw']['ELoad_kWh'] / tot('varchw'), 6)),
            ('variable_flow_plant_COP_evaporator_over_total', g(c['varchw']['EEva_kWh'] / tot('varchw'), 6)),
            ('variable_flow_total_kWh', g(tot('varchw'), 6)), ('base_total_kWh', g(tot('base'), 6)), ('variable_flow_chiller_kWh', g(c['varchw']['EChi_kWh'], 6))]
    for k in ('tcon18', 'base', 'tcon24', 'tcon26', 'tcon28', 'tcon30', 'tcon32'):
        rows.append((f'sweep_{k}_plant_COP_load_over_total', g(c[k]['ELoad_kWh'] / tot(k), 6)))
    return rows


def evap_bound():
    q = 551.2e3      # the design heat of the tower at wet bulb 22 (the figure module uses the same value)
    return [(t, g(PL.P.H_FG0 + (PL.P.CP_V - PL.P.CP_W) * t, 8), g(q / (PL.P.H_FG0 + (PL.P.CP_V - PL.P.CP_W) * t), 5)) for t in (30.0, 33.52)]


def main():
    write('eir_nominal.csv', ('quantity', 'value'), eir_nominal())
    write('carnot_low_load.csv', ('flow_fraction', 'COP_model', 'lift_K', 'COP_approach_frozen', 'COP_condenser_water_rise_frozen'), carnot_low_load())
    write('tcon_rise.csv', ('flow_fraction', 'COP_rises_inside_12.78_26.67', 'T_of_minimum_C', 'COP_minimum', 'COP_at_26.67'), tcon_rise())
    write('tcon_f04_curves.csv', ('TConEnt_C', 'capFunT', 'PLR1', 'EIRFunT', 'EIRFunPLR', 'COP'), tcon_cap_rows())
    write('sens_evap.csv', ('flow_fraction', 'PLR1_before', 'capFunT_ratio', 'PLR1_ratio', 'EIRFunT_ratio', 'EIRFunPLR_ratio', 'COP_ratio'), sens_evap())
    write('merkel_straight.csv', ('wet_bulb_C', 'omc_Merkel_C', 'diff_python_integral_K', 'diff_straight_line_with_UA_factor_K', 'diff_straight_line_without_UA_factor_K'), merkel_straight())
    write('plant_pump_heat.csv', ('flow', 'steps_per_hour', 'pump_heat_in_the_load', 'chiller_kWh', 'fan_kWh', 'pump_heat_kWh'), plant_pump_heat())
    write('plant_counterfactual.csv', ('curves', 'TConSet_C', 'chiller_kWh'), plant_counterfactual())
    write('cube_law.csv', ('quantity', 'value'), cube_law())
    write('staging_margin.csv', ('TCon_C', 'loads_carried_by_one_chiller_1kW_grid', 'two_chillers_win', 'closest_ratio_two_over_one', 'at_kW', 'COP_at_1', 'COP_at_half_of_1', 'COP_at_0.76', 'COP_at_half_of_0.76'), staging_margin())
    write('pump_density.csv', ('quantity', 'value'), pump_density())
    write('plant_cop.csv', ('quantity', 'value'), plant_cop())
    write('evap_bound.csv', ('TWat_C', 'h_fg_J_per_kg', 'bound_kg_s'), evap_bound())
    print('written', HERE)


if __name__ == '__main__':
    main()
