#!/usr/bin/env python3
"""Controls on one plant: P / PID, anti-windup, on-off and one-step MPC, stdlib only.

The plant is the RoomControl room of chapter 10 (C = 1e6 J/K, G = 100 W/K, 5 degC outside,
3000 W at full power), written in degC because extended.PID accepts -50 .. 100 only.
The controllers are not rewritten here: PID, Thermostat and mpc come from
src/Python/controls/extended.py (read only).  The one exception is PlainPID, the same PID
without the integral gate, which exists only to show windup.  build() checks that it agrees
with extended.PID while the output is not saturated.

Plant (forward Euler, step DT):  C*dT/dt = G*(TOUT - T) + QMAX*u,  u in [0, 1].
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'controls'))
from extended import PID, Thermostat, mpc  # noqa: E402

import fig_room_control as room  # noqa: E402  (same plant: the Modelica RoomControl of chapter 10)

TOPIC = 'controls-step'
CHAPTERS = ('book/chapters/28-controls.md', 'book/exercises/28-controls.md')
RECORDED = (
    ('127', 'doc/reports/STATUS.md', 'S012'),
)

C = 1.0e6              # heat capacity [J/K]
G = 100.0              # loss conductance [W/K]
TOUT = 5.0             # outside air [degC]
QMAX = 3000.0          # heater power at u = 1 [W]
R = 20.0               # target [degC]
T0 = 17.0              # initial room temperature [degC]
DT = 10.0              # control and plant step [s]
STOP = 86400.0         # comparison horizon [s]
STEP_STOP = 14400.0    # step response horizon [s]
RECORD = 60.0          # recording interval of the CSV and the plot [s]
BAND = 0.5             # thermostat half width [K]
KP = 0.2               # P gain [1/K]
KI = 2.0e-4            # I gain [1/(K s)]
COLD_STOP = 43200.0    # windup run horizon [s]
SETTLE_K = 0.1         # settling band [K]
COP_FIXED = 3.0        # src/Python/examples/hvac_capstone.py (read only)
BANDS = (0.25, 0.5, 1.0, 2.0)          # thermostat half widths for the table [K]
MPC_DTS = (10.0, 60.0)                 # prediction and sampling intervals for the MPC table [s]
EX_KP = 0.5                            # exercise 1: P gain [1/K]
KPS = (0.1, 0.2, 0.5, 1.0)             # P gains for the offset table [1/K]
DTS = (1.0, 10.0, 60.0)                # sampling intervals for the thermostat [s]
PROBES = (19.0, 19.9, 19.99, 20.0, 20.1, 21.0)   # room temperatures for the MPC choice table [degC]


def plant_check():
    """The plant is the one of chapter 10 (fig_room_control), not a copy that can drift."""
    same = (C == room.C and G == room.G and QMAX == room.QMAX
            and abs(TOUT + 273.15 - room.TOUT) < 1e-9 and abs(R + 273.15 - room.SETPOINT) < 1e-9
            and abs(T0 + 273.15 - room.T0) < 1e-9)
    if not same:
        raise AssertionError('the plant differs from fig_room_control')


class PlainPID:
    """extended.PID without the integral gate (no anti-windup).  Teaching only; no safety checks."""

    def __init__(self, kp, ki, kd=0.0, out_max=1.0):
        self.kp, self.ki, self.kd, self.out_max = kp, ki, kd, out_max
        self.integral, self.previous = 0.0, None

    def step(self, setpoint, measured, dt):
        error = setpoint - measured
        derivative = 0.0 if self.previous is None else (error - self.previous) / dt
        self.integral += error * dt
        self.previous = error
        raw = self.kp * error + self.ki * self.integral + self.kd * derivative
        return max(0.0, min(self.out_max, raw))


def simulate(control, t0, stop, dt=None):
    """Return [(t, T, u)] with u the input applied during [t, t + dt)."""
    dt = DT if dt is None else dt
    temp, rows = t0, []
    for k in range(int(round(stop / dt))):
        u = control(temp, dt)
        rows.append((k * dt, temp, u))
        temp += dt * (G * (TOUT - temp) + QMAX * u) / C
    return rows


def pid_control(kp, ki, kd=0.0, plain=False):
    pid = (PlainPID if plain else PID)(kp, ki, kd)
    return lambda temp, dt: pid.step(R, temp, dt)


def thermostat_control(band=None):
    band = BAND if band is None else band
    stat = Thermostat(R - band, R + band)
    return lambda temp, dt: float(stat.step(temp))


def mpc_control():
    return lambda temp, dt: float(mpc(temp, R, QMAX / C, G * (temp - TOUT) / C, dt))


def metrics(rows, dt=None, stop=None):
    dt = DT if dt is None else dt
    stop = rows[-1][0] + dt if stop is None else stop
    on = [u > 0 for _, _, u in rows]
    peak = max(t for _, t, _ in rows)
    late = [abs(R - t) for tm, t, _ in rows if tm >= stop / 2]
    reach = next((tm for tm, t, _ in rows if t >= R), None)
    outside = [tm for tm, t, _ in rows if abs(t - R) > SETTLE_K]
    return {
        'iae_kh': sum(abs(R - t) for _, t, _ in rows) * dt / 3600.0,
        'heat_kwh': sum(u for _, _, u in rows) * QMAX * dt / 3.6e6,
        'on_count': sum(1 for i, v in enumerate(on) if v and (i == 0 or not on[i - 1])),
        'switches': sum(1 for i in range(1, len(on)) if on[i] != on[i - 1]),
        'peak': peak, 'overshoot': max(0.0, peak - R), 'reach_s': reach,
        'settle_s': (outside[-1] + dt) if outside else 0.0,
        'late_dev': max(late), 'final': rows[-1][1], 'final_u': rows[-1][2],
        'full_power_s': sum(dt for _, _, u in rows if u >= 1.0),
    }


def p_offset(kp):
    """Steady offset of P control with an unsaturated output: (r - Tout)/(1 + Kp*Qmax/G)."""
    return (R - TOUT) / (1.0 + kp * QMAX / G)


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def every(rows, interval, dt=None):
    dt = DT if dt is None else dt
    step = int(round(interval / dt))
    return rows[::step]


def build(out):
    out = Path(out)
    plant_check()
    tau = C / G
    gain = QMAX / G                       # K of steady rise per unit input
    k_loop = KP * QMAX / G                # loop gain of P control (dimensionless)

    # the plain PID is the extended one until the output saturates
    quiet_a = simulate(pid_control(KP, KI), 19.0, 7200.0)
    quiet_b = simulate(pid_control(KP, KI, plain=True), 19.0, 7200.0)
    if any(abs(a[2] - b[2]) > 1e-12 or a[2] >= 1.0 for a, b in zip(quiet_a, quiet_b)):
        raise AssertionError('PlainPID differs from extended.PID without saturation')

    # 1. step response from 17 degC to 20 degC
    runs = {
        'P': simulate(pid_control(KP, 0.0), T0, STEP_STOP),
        'PI': simulate(pid_control(KP, KI), T0, STEP_STOP),
        'thermostat': simulate(thermostat_control(), T0, STEP_STOP),
        'MPC': simulate(mpc_control(), T0, STEP_STOP),
    }
    thinned = {k: every(v, RECORD) for k, v in runs.items()}
    write_csv(out / 'step_response.csv',
              ('time_s', 't_p_c', 't_pi_c', 't_thermostat_c', 't_mpc_c', 'u_p', 'u_pi', 'u_thermostat', 'u_mpc'),
              [(f'{thinned["P"][i][0]:.0f}',
                *(f'{thinned[k][i][1]:.3f}' for k in runs),
                *(f'{thinned[k][i][2]:.3f}' for k in runs)) for i in range(len(thinned['P']))])
    xs = [r[0] for r in thinned['P']]
    svgplot.line_chart(
        out / 'step_response.svg',
        [{'name': 'P kp=0.2', 'x': xs, 'y': [r[1] for r in thinned['P']]},
         {'name': 'PI kp=0.2 ki=2e-4', 'x': xs, 'y': [r[1] for r in thinned['PI']]},
         {'name': 'thermostat +-0.5 K', 'x': xs, 'y': [r[1] for r in thinned['thermostat']]},
         {'name': 'one-step MPC', 'x': xs, 'y': [r[1] for r in thinned['MPC']]}],
        title='Step response of four controllers on one plant, 4 h',
        desc='Room temperature from 17 to a 20 degC target. P control stops at 17.86 degC; PI overshoots to 20.63 degC and settles; the thermostat cycles inside 19.5 to 20.5; the one-step MPC holds 20 degC.',
        x_label='time (s)', y_label='room temperature (degC)',
        y_min=16.0, y_max=21.5, hlines=((R, 'target', '4 3', 0),))

    p_stats = metrics(runs['P'], stop=STEP_STOP)
    pi_stats = metrics(runs['PI'], stop=STEP_STOP)
    tau_cl = tau / (1.0 + k_loop)
    p_at_tau = next(t for tm, t, _ in runs['P'] if tm >= tau_cl)
    p_final = R - p_offset(KP)
    wn = math.sqrt(gain * KI / tau)
    zeta = (1.0 + gain * KP) / (2.0 * tau * wn)
    os2 = math.exp(-math.pi * zeta / math.sqrt(1.0 - zeta * zeta)) * 100.0 if zeta < 1.0 else 0.0

    # 2. P offset against the closed form
    offset_rows = []
    for kp in KPS:
        res = simulate(pid_control(kp, 0.0), T0, 86400.0)
        offset_rows.append((kp, p_offset(kp), R - res[-1][1], kp * p_offset(kp)))
    write_csv(out / 'p_offset.csv', ('kp_per_k', 'offset_formula_k', 'offset_simulated_k', 'u_final'),
              [(f'{a:.1f}', f'{b:.3f}', f'{c:.3f}', f'{d:.3f}') for a, b, c, d in offset_rows])

    # 3. windup: a cold start saturates the output for a long time
    cold = {
        'stops': simulate(pid_control(KP, KI), TOUT, COLD_STOP),
        'keeps': simulate(pid_control(KP, KI, plain=True), TOUT, COLD_STOP),
    }
    cold_thin = {k: every(v, RECORD) for k, v in cold.items()}
    write_csv(out / 'windup.csv', ('time_s', 't_gated_c', 't_plain_c', 'u_gated', 'u_plain'),
              [(f'{cold_thin["stops"][i][0]:.0f}', f'{cold_thin["stops"][i][1]:.3f}', f'{cold_thin["keeps"][i][1]:.3f}',
                f'{cold_thin["stops"][i][2]:.3f}', f'{cold_thin["keeps"][i][2]:.3f}') for i in range(len(cold_thin['stops']))])
    cx = [r[0] for r in cold_thin['stops']]
    svgplot.line_chart(
        out / 'windup.svg',
        [{'name': 'extended.PID (integral gated)', 'x': cx, 'y': [r[1] for r in cold_thin['stops']]},
         {'name': 'plain PID (integral kept)', 'x': cx, 'y': [r[1] for r in cold_thin['keeps']]}],
        title='Cold start with and without the integral gate, 12 h',
        desc='Room temperature from 5 to a 20 degC target with the same PI gains. The gated PID overshoots about 0.8 degC; the PID that keeps integrating overshoots about 8 degC and takes hours longer to settle.',
        x_label='time (s)', y_label='room temperature (degC)',
        y_min=0.0, y_max=30.0, hlines=((R, 'target', '4 3', 0),))
    gated = metrics(cold['stops'], stop=COLD_STOP)
    plain = metrics(cold['keeps'], stop=COLD_STOP)
    plain_pid = PlainPID(KP, KI)
    sat_i = None
    temp = TOUT
    for k in range(int(round(COLD_STOP / DT))):
        u = plain_pid.step(R, temp, DT)
        if temp >= R and sat_i is None:
            sat_i = plain_pid.ki * plain_pid.integral
        temp += DT * (G * (TOUT - temp) + QMAX * u) / C

    # 4. thermostat: width and sampling interval against the number of switches
    band_rows = []
    for band in BANDS:
        res = simulate(thermostat_control(band), T0, STOP)
        m = metrics(res, stop=STOP)
        band_rows.append((band, m['switches'], m['peak'] - R, m['heat_kwh']))
    write_csv(out / 'thermostat_band.csv', ('half_width_k', 'switches_24h', 'peak_above_target_k', 'heat_kwh'),
              [(f'{a:.2f}', str(b), f'{c:.3f}', f'{d:.2f}') for a, b, c, d in band_rows])
    dt_rows = []
    for dt in DTS:
        m = metrics(simulate(thermostat_control(), T0, STOP, dt), dt, STOP)
        dt_rows.append((dt, m['switches']))
    write_csv(out / 'thermostat_dt.csv', ('sampling_s', 'switches_24h'), [(f'{a:.0f}', str(b)) for a, b in dt_rows])
    exact_switches = len(room.segments()) - 1

    # 5. one-step MPC: what it compares
    probe_rows = []
    for temp in PROBES:
        loss = G * (temp - TOUT) / C
        off = temp + DT * (0.0 - loss)
        on = temp + DT * (QMAX / C - loss)
        probe_rows.append((temp, off, on, mpc(temp, R, QMAX / C, loss, DT)))
    write_csv(out / 'mpc_choice.csv', ('temperature_c', 'next_if_off_c', 'next_if_on_c', 'choice'),
              [(f'{a:.2f}', f'{b:.3f}', f'{c:.3f}', str(d)) for a, b, c, d in probe_rows])
    mpc_half = DT * QMAX / C / 2.0

    # 6. the same plant, start and target for all four, 24 h
    comp = {
        'P': simulate(pid_control(KP, 0.0), T0, STOP),
        'PI': simulate(pid_control(KP, KI), T0, STOP),
        'thermostat': simulate(thermostat_control(), T0, STOP),
        'MPC': simulate(mpc_control(), T0, STOP),
    }
    cm = {k: metrics(v, stop=STOP) for k, v in comp.items()}
    write_csv(out / 'comparison.csv',
              ('controller', 'iae_kh', 'heat_kwh', 'electric_kwh_cop3', 'on_count', 'switches', 'max_abs_dev_last12h_k'),
              [(k, f'{m["iae_kh"]:.2f}', f'{m["heat_kwh"]:.2f}', f'{m["heat_kwh"] / COP_FIXED:.2f}',
                str(m['on_count']), str(m['switches']), f'{m["late_dev"]:.3f}') for k, m in cm.items()])

    mpc_rows = []
    for dt in MPC_DTS:
        m = metrics(simulate(mpc_control(), T0, STOP, dt), dt, STOP)
        mpc_rows.append((dt, dt * QMAX / C / 2.0, m['switches']))
    write_csv(out / 'mpc_dt.csv', ('step_s', 'effective_half_width_k', 'switches_24h'),
              [(f'{a:.0f}', f'{b:.3f}', str(c)) for a, b, c in mpc_rows])

    values = {
        'tau_s': f'{tau:.0f}', 'gain_k': f'{gain:.0f}', 'k_loop': f'{k_loop:.0f}',
        'q_need_w': f'{G * (R - TOUT):.0f}', 'u_need': f'{G * (R - TOUT) / QMAX:.1f}',
        'offset': f'{p_offset(KP):.3f}', 'offset_sim': f'{R - p_stats["final"]:.3f}',
        'p_final': f'{p_final:.2f}', 'p_u': f'{KP * p_offset(KP):.3f}',
        'tau_cl': f'{tau_cl:.1f}', 'p_at_tau': f'{p_at_tau:.2f}',
        'p_at_tau_formula': f'{T0 + (p_final - T0) * (1 - math.exp(-1)):.2f}',
        'offsets': {f'{kp:.1f}': (f'{f:.3f}', f'{s:.3f}') for kp, f, s, _ in offset_rows},
        'wn': f'{wn * 1e4:.2f}e-4', 'zeta': f'{zeta:.2f}', 'os2': f'{os2:.0f}',
        'pi_peak': f'{pi_stats["peak"]:.2f}', 'pi_over': f'{pi_stats["overshoot"]:.2f}',
        'pi_over_pct': f'{pi_stats["overshoot"] / (R - T0) * 100:.0f}',
        'pi_reach': f'{pi_stats["reach_s"]:.0f}', 'pi_settle': f'{pi_stats["settle_s"]:.0f}',
        'pi_final_u': f'{pi_stats["final_u"]:.2f}',
        'th_peak': f'{metrics(runs["thermostat"], stop=STEP_STOP)["peak"]:.2f}',
        'cold_gated_peak': f'{gated["peak"]:.2f}', 'cold_gated_over': f'{gated["overshoot"]:.2f}',
        'cold_plain_peak': f'{plain["peak"]:.2f}', 'cold_plain_over': f'{plain["overshoot"]:.2f}',
        'cold_gated_settle': f'{gated["settle_s"]:.0f}', 'cold_plain_settle': f'{plain["settle_s"]:.0f}',
        'cold_gated_full': f'{gated["full_power_s"]:.0f}', 'cold_plain_full': f'{plain["full_power_s"]:.0f}',
        'plain_i_term': f'{sat_i:.1f}',
        'bands': {f'{b:.2f}': (str(n), f'{p:.2f}') for b, n, p, _ in band_rows},
        'dts': {f'{d:.0f}': str(n) for d, n in dt_rows},
        'exact_switches': str(exact_switches),
        'mpc_half': f'{mpc_half:.3f}',
        'mpc_dt': f'{DT:.0f}',
        'probes': [(f'{a:.2f}', f'{b:.3f}', f'{c:.3f}', str(d)) for a, b, c, d in probe_rows],
        'cm': {k: {'iae': f'{m["iae_kh"]:.2f}', 'heat': f'{m["heat_kwh"]:.2f}', 'elec': f'{m["heat_kwh"] / COP_FIXED:.2f}',
                   'on': str(m['on_count']), 'sw': str(m['switches']), 'late': f'{m["late_dev"]:.3f}'} for k, m in cm.items()},
        'mpc_dts': {f'{d:.0f}': (f'{h:.3f}', str(n)) for d, h, n in mpc_rows},
        'ex_u0': f'{runs["PI"][0][2]:.3f}', 'ex_t1': f'{runs["PI"][1][1]:.3f}',
        'ex1_offset': f'{p_offset(EX_KP):.3f}', 'ex1_u': f'{EX_KP * p_offset(EX_KP):.3f}',
        'ex1_t': f'{R - p_offset(EX_KP):.2f}',
        'mpc_reach': f'{metrics(runs["MPC"], stop=STEP_STOP)["reach_s"]:.0f}',
        'diff_heat': f'{max(cm[k]["heat_kwh"] for k in ("PI", "thermostat", "MPC")) - min(cm[k]["heat_kwh"] for k in ("PI", "thermostat", "MPC")):.2f}',
        'p_less': f'{cm["PI"]["heat_kwh"] - cm["P"]["heat_kwh"]:.2f}',
        'steady_heat_kwh': f'{G * (R - TOUT) * STOP / 3.6e6:.1f}',
    }
    return values


def CLAIMS(values):
    v = values
    cm = v['cm']
    table = [cm[k][f] for k in ('P', 'PI', 'thermostat', 'MPC') for f in ('iae', 'heat', 'elec', 'late')]
    table += [cm['thermostat']['on'], cm['MPC']['on'], cm['thermostat']['sw'], cm['MPC']['sw']]
    simple = ('tau_s', 'gain_k', 'offset', 'p_final', 'p_u', 'tau_cl', 'p_at_tau', 'wn', 'zeta', 'os2',
              'pi_peak', 'pi_over', 'pi_over_pct', 'pi_reach', 'pi_settle', 'pi_final_u',
              'cold_gated_peak', 'cold_gated_over', 'cold_plain_peak', 'cold_plain_over',
              'cold_gated_settle', 'cold_plain_settle', 'cold_gated_full', 'cold_plain_full', 'plain_i_term',
              'exact_switches', 'mpc_half', 'mpc_reach', 'diff_heat', 'p_less', 'steady_heat_kwh',
              'ex_u0', 'ex_t1', 'ex1_offset', 'ex1_u', 'ex1_t')
    claims = [v[k] for k in simple] + table
    claims += [x for pair in v['offsets'].values() for x in pair[:1]]
    claims += [n for n, _ in v['bands'].values()]
    claims += list(v['dts'].values())
    claims += [x for h, n in v['mpc_dts'].values() for x in (h, n)]
    claims += [x for probe in v['probes'][2:4] for x in probe[1:3]]
    return claims


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
