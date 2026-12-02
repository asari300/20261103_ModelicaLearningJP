#!/usr/bin/env python3
"""Chapter 36: the capstone room, its discrete balance, a sweep of the thermal resistance R,
an objective function J and the closed loop of the C thermal FMU, stdlib only.

Nothing is rewritten.  The room and the three controllers are src/Python/examples/hvac_capstone.py
(simulate(controller, resistance), read only); this module calls it, checks the numbers against
data/hvac/ and data/thermal-native/ (read only) and adds what the chapter needs:

    C dT/dt = (Tout - T)/R + Qint + Qheat          [kW], C [kWh/K], R [K/kW], t [h]
    T_next  = T + dt*((Tout - T)/R + Qint + Qheat)/C        (forward Euler, dt = 0.25 h)
    r       = C*(T_next - T) - dt*((Tout - T)/R + Qint + Qheat)   [kWh]

The residual is zero by construction up to rounding: it finds sign and unit mistakes, not model errors.
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/examples'))
import hvac_capstone as hv  # noqa: E402

TOPIC = 'capstone-sweep'
CHAPTERS = ('book/chapters/36-integrated-hvac.md', 'book/exercises/36-integrated-hvac.md')
RECORDED = (
    ('46.57', 'doc/reports/STATUS.md', 'S028'),
    ('354647.194924', 'doc/reports/thermal-closed-loop-validation.md', '2026-11-06'),
    ('293.051902', 'doc/reports/thermal-closed-loop-validation.md', '2026-11-06'),
)

METHODS = ('pid', 'hysteresis', 'mpc')
LABELS = {'pid': 'PID', 'hysteresis': 'hysteresis 20.5/21.5', 'mpc': 'one-step MPC'}
RS = (1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0)   # thermal resistance sweep [K/kW]
CHART_RS = (2.0, 2.5, 3.0, 4.0, 5.0, 6.0)       # below R = 2 all three saturate: not drawn in the trade-off chart
PRICE = 30.0                                    # assumed price [yen/kWh], an example and not a tariff
LAMBDAS = (0.0, 1.0, 3.0, 10.0)                 # weight of the squared deviation [yen/(K^2 h)]
MPC_WEIGHT = 0.002                              # kW^-2 K^2, the penalty inside hvac_capstone.simulate
FMU_C, FMU_G, FMU_TENV, FMU_DT = 1000.0, 10.0, 283.15, 10.0   # the C thermal FMU of the closed-loop record
FMU_CSV = ROOT / 'data/thermal-native/thermal_closed_loop.csv'
HVAC_SUMMARY = ROOT / 'data/hvac/hvac_summary.csv'
HVAC_SWEEP = ROOT / 'data/hvac/sweep.csv'


def outdoor(time):
    return 5 + 4 * math.sin(2 * math.pi * (time - 8) / 24)


def internal(time):
    return 0.3 + (0.7 if 8 <= time < 18 else 0.0)


def need(time):
    """Heat [kW] that holds the set point in a steady state: (set - Tout)/R - Qint."""
    return (hv.SETPOINT - outdoor(time)) / hv.R - internal(time)


def run(controller, resistance):
    """Energy [kWh], sum |e| dt [K h], sum e^2 dt [K^2 h], saturated steps, lowest and highest temperature."""
    rows = hv.simulate(controller, resistance)
    dt = hv.DT
    return {
        'energy': sum(r['electric_kwh'] for r in rows),
        'dev': sum(r['deviation_kh'] for r in rows),
        'sq': sum((hv.SETPOINT - r['temperature_c']) ** 2 * dt for r in rows),
        'sat': sum(1 for r in rows if r['heat_kw'] >= hv.MAX_HEAT - 1e-12),
        'tmin': min(r['temperature_c'] for r in rows),
        'tmax': max(r['temperature_c'] for r in rows),
        'residual': max(abs(r['residual_kwh']) for r in rows),
        'rows': rows,
    }


def objective(result, lam):
    return PRICE * result['energy'] + lam * result['sq']


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def check_constants():
    same = (hv.DT == 0.25 and hv.CAPACITY == 3.0 and hv.R == 2.0 and hv.COP == 3.0
            and hv.MAX_HEAT == 6.0 and hv.SETPOINT == 21.0)
    if not same:
        raise AssertionError('hvac_capstone constants differ from the chapter')


def build(out):
    out = Path(out)
    check_constants()
    base = {m: run(m, hv.R) for m in METHODS}

    # 1. the recorded data/hvac files are the same numbers (read only)
    summary = {r['controller']: r for r in read_csv(HVAC_SUMMARY)}
    for m in METHODS:
        if abs(float(summary[m]['energy_kwh']) - base[m]['energy']) > 1e-9 or abs(float(summary[m]['deviation_kh']) - base[m]['dev']) > 1e-9:
            raise AssertionError(f'data/hvac/hvac_summary.csv differs from simulate for {m}')
    sweep = {float(r['resistance_k_per_kw']): r for r in read_csv(HVAC_SWEEP)}
    for rv in (1.0, 2.0, 3.0):
        if abs(float(sweep[rv]['energy_kwh']) - run('mpc', rv)['energy']) > 1e-9:
            raise AssertionError('data/hvac/sweep.csv differs from simulate')

    # 2. one step by hand (PID, t = 0)
    row0 = base['pid']['rows'][0]
    tout0, loss0, q_int0 = outdoor(0.0), (outdoor(0.0) - 19.0) / hv.R, internal(0.0)
    heat0 = 2.0 * (hv.SETPOINT - 19.0) + 0.4 * ((hv.SETPOINT - 19.0) * hv.DT)   # kp*e + ki*integral
    net0 = loss0 + q_int0 + heat0
    t1 = 19.0 + hv.DT * net0 / hv.CAPACITY
    if abs(heat0 - row0['heat_kw']) > 1e-12 or abs(t1 - row0['next_temperature_c']) > 1e-12:
        raise AssertionError('the hand calculation of step 0 differs from simulate')
    stored0 = hv.CAPACITY * (t1 - 19.0)

    # 3. capacity: the set point is out of reach when the steady need exceeds the maximum
    times = [n * hv.DT for n in range(96)]
    needs = [need(t) for t in times]
    over = sum(1 for q in needs if q > hv.MAX_HEAT)
    t_peak = times[needs.index(max(needs))]
    t_low = times[needs.index(min(needs))]
    mean_need = (hv.SETPOINT - sum(outdoor(t) for t in times) / 96) / hv.R - sum(internal(t) for t in times) / 96
    tau = hv.R * hv.CAPACITY
    write_csv(out / 'capacity.csv', ('time_h', 'outdoor_c', 'internal_kw', 'need_kw', 'max_kw'),
              [(f'{t:.2f}', f'{outdoor(t):.3f}', f'{internal(t):.1f}', f'{q:.3f}', f'{hv.MAX_HEAT:.1f}') for t, q in zip(times, needs)])
    svgplot.line_chart(
        out / 'capacity.svg',
        [{'name': 'heat needed at 21 C (kW)', 'x': times, 'y': needs},
         {'name': 'maximum 6 kW', 'x': [0.0, 24.0], 'y': [hv.MAX_HEAT, hv.MAX_HEAT]}],
        title='Heat needed to hold 21 C and the 6 kW limit, one day',
        desc='The steady heat that holds the set point is 9.70 kW at 2 h, falls to 5.00 kW at 14 h and stays above the 6 kW limit for 64 of 96 steps, so the set point cannot be held all day.',
        x_label='time (h)', y_label='heat (kW)', y_min=0.0, y_max=12.0)

    # 4. the one-step MPC: closed form of min (T_next - set)^2 + w q^2, checked by neighbours
    gain = hv.DT / hv.CAPACITY
    k_mpc = gain / (gain * gain + MPC_WEIGHT)
    free_error_full = hv.MAX_HEAT / k_mpc
    mpc_rows = base['mpc']['rows']
    pick = next(r for r in mpc_rows if 0.0 < r['heat_kw'] < hv.MAX_HEAT - 1e-9)
    free = pick['temperature_c'] + hv.DT * ((pick['outdoor_c'] - pick['temperature_c']) / hv.R + pick['internal_kw']) / hv.CAPACITY

    def cost(q):
        return (free + gain * q - hv.SETPOINT) ** 2 + MPC_WEIGHT * q * q

    q_star = pick['heat_kw']
    if not (cost(q_star) < cost(q_star - 0.01) and cost(q_star) < cost(q_star + 0.01)):
        raise AssertionError('the MPC heat is not the minimum of the cost')
    if abs(q_star - k_mpc * (hv.SETPOINT - free)) > 1e-9:
        raise AssertionError('the MPC closed form differs from simulate')

    # 5. the sweep of R
    sweep_rows, results = [], {}
    for rv in RS:
        for m in METHODS:
            res = run(m, rv)
            results[(rv, m)] = res
            sweep_rows.append((f'{rv:.1f}', m, f'{res["energy"]:.3f}', f'{res["dev"]:.2f}', f'{res["sq"]:.2f}',
                               str(res['sat']), f'{res["tmin"]:.2f}', f'{res["tmax"]:.2f}'))
    write_csv(out / 'r_sweep.csv',
              ('resistance_k_per_kw', 'controller', 'electric_kwh', 'deviation_kh', 'sq_deviation_k2h',
               'saturated_steps', 'min_temperature_c', 'max_temperature_c'), sweep_rows)
    svgplot.line_chart(
        out / 'tradeoff.svg',
        [{'name': LABELS[m], 'x': [results[(rv, m)]['energy'] for rv in CHART_RS],
          'y': [results[(rv, m)]['dev'] for rv in CHART_RS]} for m in METHODS],
        title='Electricity and deviation for R = 2 to 6 K/kW',
        desc='Each curve joins the points R = 2, 2.5, 3, 4, 5 and 6 K/kW of one controller. A larger R lowers both the electricity and the deviation. At R = 3 the PID uses the least electricity, the one-step MPC has the smallest deviation.',
        x_label='electricity for 24 h (kWh)', y_label='sum of |T - 21| dt (K h)', y_min=0.0, y_max=70.0)
    svgplot.line_chart(
        out / 'sweep_r.svg',
        [{'name': LABELS[m], 'x': list(RS), 'y': [results[(rv, m)]['energy'] for rv in RS]} for m in METHODS],
        title='Electricity for 24 h against thermal resistance R',
        desc='Up to R = 1.5 K/kW all three controllers sit near the 48 kWh limit of 6 kW all day. From R = 2 the electricity falls with R and the PID needs the least.',
        x_label='thermal resistance R (K/kW)', y_label='electricity for 24 h (kWh)', y_min=0.0, y_max=55.0)
    sat_all = {rv: max(results[(rv, m)]['sat'] for m in METHODS) for rv in RS}
    limit_kwh = 96 * hv.DT * hv.MAX_HEAT / hv.COP

    # 6. the objective J = p*E + lambda*S2 at R = 2
    obj_rows, best = [], {}
    for lam in LAMBDAS:
        js = {m: objective(base[m], lam) for m in METHODS}
        best[lam] = min(js, key=js.get)
        obj_rows.append((f'{lam:.0f}', *(f'{js[m]:.1f}' for m in METHODS), best[lam]))
    write_csv(out / 'objective.csv', ('lambda_yen_per_k2h', 'j_pid_yen', 'j_hysteresis_yen', 'j_mpc_yen', 'best'), obj_rows)

    def break_even(a, b):
        """lambda at which J(a) = J(b), for a with the lower energy and the larger sq deviation."""
        return PRICE * (base[b]['energy'] - base[a]['energy']) / (base[a]['sq'] - base[b]['sq'])

    # 7. the closed loop of the C thermal FMU (read only record): exact update against Euler
    fmu = read_csv(FMU_CSV)
    t0, q0, t1_fmu = float(fmu[0]['temperature_K']), float(fmu[0]['power_W']), float(fmu[0]['next_temperature_K'])
    tau_fmu = FMU_C / FMU_G
    a = 1.0 - math.exp(-FMU_DT / tau_fmu)
    exact = t0 + (FMU_TENV + q0 / FMU_G - t0) * a
    if abs(exact - t1_fmu) > 1e-9:
        raise AssertionError('the exact update differs from the FMU record')
    euler = t0 + FMU_DT * (FMU_G * (FMU_TENV - t0) + q0) / FMU_C
    energy_fmu = sum(float(r['power_W']) for r in fmu) * FMU_DT
    t_end = float(fmu[-1]['next_temperature_K'])
    stored = FMU_C * (t_end - float(fmu[0]['temperature_K']))
    loss_trap = sum(FMU_G * ((float(r['temperature_K']) - FMU_TENV) + (float(r['next_temperature_K']) - FMU_TENV)) / 2 * FMU_DT for r in fmu)
    fmu_residual = stored + loss_trap - energy_fmu
    steady_cap = FMU_TENV + 100.0 / FMU_G
    if abs(t_end - float(fmu[-1]['temperature_K'])) > 1e-6:
        raise AssertionError('the FMU record has not settled')

    cm = {m: {'energy': f'{base[m]["energy"]:.2f}', 'dev': f'{base[m]["dev"]:.2f}', 'sq': f'{base[m]["sq"]:.2f}',
              'sat': str(base[m]['sat']), 'tmin': f'{base[m]["tmin"]:.2f}', 'tmax': f'{base[m]["tmax"]:.2f}'} for m in METHODS}
    values = {
        'tau_h': f'{tau:.0f}', 'dt_tau': f'{hv.DT / tau:.4f}', 'euler_gap': f'{(hv.DT / tau - (1 - math.exp(-hv.DT / tau))) / (hv.DT / tau) * 100:.1f}',
        'tout0': f'{tout0:.3f}', 'loss0': f'{loss0:.3f}', 'heat0': f'{heat0:.1f}', 'net0': f'{net0:.3f}',
        'dt0': f'{t1 - 19.0:.4f}', 't1': f'{t1:.4f}', 'stored0': f'{stored0:.3f}', 'elec0': f'{row0["electric_kwh"]:.2f}',
        'need_peak': f'{max(needs):.2f}', 't_peak': f'{t_peak:.0f}', 'need_low': f'{min(needs):.2f}', 't_low': f'{t_low:.0f}',
        'need_mean': f'{mean_need:.2f}', 'over': str(over), 'over_h': f'{over * hv.DT:.0f}', 'limit_kwh': f'{limit_kwh:.0f}',
        'cm': cm,
        'residual': f'{max(base[m]["residual"] for m in METHODS):.1e}',
        'sweep': {f'{rv:.1f}': {m: (f'{results[(rv, m)]["energy"]:.2f}', f'{results[(rv, m)]["dev"]:.2f}') for m in METHODS} for rv in RS},
        'mpc_sweep': {f'{rv:.0f}': f'{results[(rv, "mpc")]["energy"]:.3f}' for rv in (1.0, 2.0, 3.0)},
        'sat_r1': str(sat_all[1.0]), 'sat_r15': str(sat_all[1.5]),
        'k_mpc': f'{k_mpc:.2f}', 'free_error_full': f'{free_error_full:.2f}', 'gain': f'{gain:.4f}',
        'mpc_pick_t': f'{pick["time_h"]:.2f}', 'mpc_pick_q': f'{q_star:.2f}', 'mpc_pick_free': f'{free:.3f}',
        'price': f'{PRICE:.0f}',
        'j': {f'{lam:.0f}': {m: f'{objective(base[m], lam):.1f}' for m in METHODS} for lam in LAMBDAS},
        'best': {f'{lam:.0f}': best[lam] for lam in LAMBDAS},
        'lam_pid_hys': f'{break_even("pid", "hysteresis"):.2f}', 'lam_pid_mpc': f'{break_even("pid", "mpc"):.2f}',
        'lam_mpc_hys': f'{break_even("mpc", "hysteresis"):.2f}',
        'fmu_t_end': f'{t_end:.6f}', 'fmu_energy': f'{energy_fmu:.6f}', 'fmu_steps': str(len(fmu)),
        'fmu_exact': f'{exact:.6f}', 'fmu_euler': f'{euler:.6f}', 'fmu_dt_tau': f'{FMU_DT / tau_fmu:.1f}',
        'fmu_a': f'{a:.6f}', 'fmu_inc_exact': f'{exact - t0:.6f}', 'fmu_inc_euler': f'{euler - t0:.6f}',
        'fmu_cap': f'{steady_cap:.2f}', 'fmu_gap': f'{295.15 - t_end:.3f}', 'fmu_stored': f'{stored:.0f}',
        'ex_dt_off': f'{hv.DT * ((9.0 - 21.0) / hv.R + 1.0) / hv.CAPACITY:.4f}',
        'ex_tout_min': f'{hv.SETPOINT - hv.R * (hv.MAX_HEAT + 0.3):.1f}',
        'ex_r_min': f'{(hv.SETPOINT - outdoor(2.0)) / (hv.MAX_HEAT + 0.3):.2f}',
        'fmu_residual': f'{fmu_residual:.0f}', 'fmu_residual_pct': f'{fmu_residual / stored * 100:.2f}',
        'fmu_loss': f'{loss_trap:.0f}',
    }
    return values


def CLAIMS(values):
    v = values
    cm = v['cm']
    claims = [v[k] for k in (
        'tau_h', 'dt_tau', 'euler_gap', 'tout0', 'loss0', 'net0', 'dt0', 't1', 'stored0', 'elec0',
        'need_peak', 'need_low', 'need_mean', 'over', 'limit_kwh', 'residual', 'sat_r1', 'sat_r15',
        'k_mpc', 'free_error_full', 'gain', 'mpc_pick_q', 'price', 'lam_pid_hys', 'lam_pid_mpc', 'lam_mpc_hys',
        'fmu_t_end', 'fmu_energy', 'fmu_exact', 'fmu_euler', 'fmu_dt_tau', 'fmu_inc_exact', 'fmu_inc_euler',
        'fmu_cap', 'fmu_gap', 'fmu_stored', 'fmu_residual', 'fmu_residual_pct', 'ex_dt_off', 'ex_tout_min', 'ex_r_min')]
    for m in METHODS:
        claims += [cm[m]['energy'], cm[m]['dev'], cm[m]['sq'], cm[m]['tmin'], cm[m]['sat']]
    for rv in ('1.0', '2.0', '3.0', '4.0', '6.0'):
        for m in METHODS:
            claims += list(v['sweep'][rv][m])
        # S095: 36 章の R の表を 1 行ずつ（37.32 のように別の場所にもある数字で、表の取り違えを隠さない）
        claims.append(f'| {rv} | ' + ' | '.join(' | '.join(v['sweep'][rv][m]) for m in METHODS) + ' |')
    claims += list(v['mpc_sweep'].values())
    for lam in v['j']:
        claims += list(v['j'][lam].values())
    return claims


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
