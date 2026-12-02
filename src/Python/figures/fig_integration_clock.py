#!/usr/bin/env python3
"""Chapter 32: simulation time, wall-clock time and the age of a signal in the C thermal FMU closed loop.

Nothing is rewritten.  The record data/thermal-native/thermal_closed_loop.csv (read only, 360 rows of
10 s) is read back, the PID of src/Python/controls/extended.py is replayed against the recorded
temperatures, and the pacing function learning.wait_until is run against a fake clock.  The FMU is not run.

Two synthetic pacing cases (assumed costs, not measurements) show how a late step turns into signal age:
    stall: every step costs 0 s of wall-clock time except step 20 (t = 200 s), which costs 25 s
    slow : every step costs 12 s of wall-clock time for 10 s of simulation time
"""
import csv
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/controls'))
from extended import PID  # noqa: E402
from learning import wait_until  # noqa: E402

TOPIC = 'integration-clock'
CHAPTERS = ('book/chapters/32-integration.md', 'book/exercises/32-integration.md')
RECORDED = (
    ('293.051902', 'doc/reports/thermal-closed-loop-validation.md', '2026-11-06'),
    ('354647.194924', 'doc/reports/thermal-closed-loop-validation.md', '2026-11-06'),
    ('99.954053', 'doc/reports/thermal-closed-loop-validation.md', '2026-11-06'),
    ('0.0239', 'doc/reports/STATUS.md', 'run 42460560782'),
    ('0.0127', 'doc/reports/STATUS.md', 'run 42460560782'),
    ('FMU=18.0 C output=1.0 mock_plant=19.0 C', 'doc/reports/controls-cfd-validation.md', '2026-11'),
)

CSV = ROOT / 'data/thermal-native/thermal_closed_loop.csv'
DT = 10.0                      # s, step of the record
KP, KI = 0.2, 0.0005           # thermal_closed_loop.simulate_loop: PID(0.2, 0.0005)
TARGET_K, TENV_K = 295.15, 283.15
AGE_LIMIT = 10.0               # s, PID.step accepts 0 <= age <= 10
STALL_STEP, STALL_COST = 20, 25.0   # assumed
SLOW_COST = 12.0                    # assumed
STEPS_SHOWN = 61               # 0 to 600 s
PLOT_W, PLOT_X0 = 520.0, 40.0  # the SVG of the record: x = 40 + t/3600*520, y = 250 - (T-280)*5
PLOT_Y_PER_K = 5.0


def pace(costs):
    """Run learning.wait_until against a fake monotonic clock; return [(sim_s, lag_s, wall_s at start of work)]."""
    now = [0.0]
    rows = []
    for k, cost in enumerate(costs):
        lag = wait_until(0.0, k * DT, lambda: now[0], lambda s: now.__setitem__(0, now[0] + s))
        rows.append((k * DT, lag, now[0]))
        now[0] += cost
    return rows


def build(out):
    out = Path(out)
    with CSV.open(newline='') as f:
        rec = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    n = len(rec)
    # simulation time moves by doStep only: 10 s each, every row starts where the previous one ended
    if n != 360 or any(abs(rec[i]['time_s'] - i * DT) > 1e-9 for i in range(n)):
        raise AssertionError('the record is not 360 rows of 10 s')
    if any(rec[i + 1]['temperature_K'] != rec[i]['next_temperature_K'] for i in range(n - 1)):
        raise AssertionError('a row does not start from the end of the previous row')
    t_end = rec[-1]['next_temperature_K']
    if abs(t_end - rec[-1]['temperature_K']) > 1e-6:
        raise AssertionError('the record has not settled')

    # the controller alone, replayed against the recorded temperatures (no FMU)
    pid = PID(KP, KI)
    replay = max(abs(100 * pid.step(TARGET_K - 273.15, r['temperature_K'] - 273.15, DT, age=0) - r['power_W']) for r in rec)
    if replay > 1e-9:
        raise AssertionError('the PID replay differs from the record')
    first = rec[0]
    p_first = 100 * PID(KP, KI).step(TARGET_K - 273.15, first['temperature_K'] - 273.15, DT, age=0)
    if abs(p_first - first['power_W']) > 1e-9:
        raise AssertionError('the first command differs from the record')
    p_age10 = 100 * PID(KP, KI).step(TARGET_K - 273.15, first['temperature_K'] - 273.15, DT, age=10)
    p_age11 = 100 * PID(KP, KI).step(TARGET_K - 273.15, first['temperature_K'] - 273.15, DT, age=11)
    p_kelvin = 100 * PID(KP, KI).step(TARGET_K, first['temperature_K'], DT, age=0)   # K passed where degC is expected

    # pacing against a fake clock
    stall = pace([STALL_COST if k == STALL_STEP else 0.0 for k in range(STEPS_SHOWN)])
    slow = pace([SLOW_COST] * STEPS_SHOWN)
    full = pace([0.0] * n)
    first_late = next(k for k, r in enumerate(slow) if r[1] > AGE_LIMIT)
    lags = [r[1] for r in stall[STALL_STEP + 1:STALL_STEP + 4]]
    with (out / 'clock_lag.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('sim_time_s', 'stall_lag_s', 'slow_lag_s'))
        for a, b in zip(stall, slow):
            w.writerow((f'{a[0]:.0f}', f'{a[1]:.0f}', f'{b[1]:.0f}'))
    svgplot.line_chart(
        out / 'clock_lag.svg',
        [{'name': 'one 25 s stall at 200 s', 'x': [r[0] for r in stall], 'y': [r[1] for r in stall]},
         {'name': '12 s of work per 10 s step', 'x': [r[0] for r in slow], 'y': [r[1] for r in slow]}],
        title='Lag behind a real-time schedule (synthetic costs)',
        desc='Lag of a paced loop against the wall-clock schedule, 0 to 600 s of simulation time. A single 25 s stall leaves a lag of 15 s and then 5 s before it is caught up. Work that takes 12 s per 10 s step falls further behind by 2 s every step. The dashed line is the 10 s age limit of the PID.',
        x_label='simulation time (s)', y_label='lag (s)', y_min=0.0, y_max=130.0,
        hlines=((AGE_LIMIT, 'age limit 10 s', '4 3', 0),))

    # how the SVG of the record draws the same rows
    x_last = PLOT_X0 + rec[-1]['time_s'] / 3600.0 * PLOT_W
    x_end = PLOT_X0 + 3600.0 / 3600.0 * PLOT_W
    return {
        'rows': str(n), 'dt': f'{DT:.0f}', 'span': f'{n * DT:.0f}', 'last_start': f'{rec[-1]["time_s"]:.0f}',
        'p_first': f'{p_first:.1f}', 'p_age10': f'{p_age10:.1f}', 'p_age11': f'{p_age11:.1f}', 'p_kelvin': f'{p_kelvin:.1f}',
        'p_second': f'{rec[1]["power_W"]:.2f}', 'p_last': f'{rec[-1]["power_W"]:.2f}', 'replay': f'{replay:.0e}',
        't_start': f'{first["temperature_K"]:.2f}', 't_end': f'{t_end:.6f}', 'rise': f'{t_end - first["temperature_K"]:.6f}',
        'rise_px': f'{(t_end - first["temperature_K"]) * PLOT_Y_PER_K:.2f}',
        'step_px': f'{DT / 3600.0 * PLOT_W:.2f}', 'x_last': f'{x_last:.2f}', 'x_end': f'{x_end:.0f}',
        'paced_last': f'{full[-1][2]:.0f}',
        'stall_lags': [f'{v:.0f}' for v in lags], 'stall_cost': f'{STALL_COST:.0f}', 'slow_cost': f'{SLOW_COST:.0f}',
        'slow_first_late_s': f'{slow[first_late][0]:.0f}', 'slow_first_late_lag': f'{slow[first_late][1]:.0f}',
        'slow_end': f'{slow[-1][0]:.0f}', 'slow_end_lag': f'{slow[-1][1]:.0f}',
        'slow_total_h': f'{n * SLOW_COST / 3600.0:.1f}', 'age_limit': f'{AGE_LIMIT:.0f}',
    }


def CLAIMS(values):
    v = values
    return [v[k] for k in (
        'rows', 'span', 'last_start', 'p_first', 'p_second', 'replay', 'p_age11', 'p_kelvin', 'p_last', 't_end', 'rise_px', 'step_px',
        'x_last', 'paced_last', 'stall_cost', 'slow_cost', 'slow_first_late_s', 'slow_first_late_lag',
        'slow_end', 'slow_end_lag', 'slow_total_h', 'age_limit')] + v['stall_lags']


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
