#!/usr/bin/env python3
"""RoomControl: one-room thermostat over one day, stdlib only.

The Modelica model in src/Modelica/ModelicaLearningJP/package.mo integrates
C*der(T)=G*(TOut-T)+Q with a discrete heater.  This module integrates the same
equation exactly between events, so the figure does not depend on a solver.
"""
import csv
import math
from pathlib import Path

import svgplot

TOPIC = 'room-control'
CHAPTERS = ('book/chapters/10-building-thermal.md', 'book/exercises/10.md')
RECORDED = (
    ('127', 'doc/reports/STATUS.md', 'S012'),
    ('292.650', 'doc/reports/STATUS.md', 'S012'),
    ('293.650', 'doc/reports/STATUS.md', 'S012'),
)

C = 1.0e6
G = 100.0
TOUT = 278.15
QMAX = 3000.0
SETPOINT = 293.15
BAND = 0.5
T0 = 290.15
STOP = 86400.0
DT = 10.0
TAU = C / G


def steady(q):
    return TOUT + q / G


def segments():
    """Return (t0, T0, t1, T1, heater) with heater on [t0, t1)."""
    t = 0.0
    temp = T0
    heater = temp < SETPOINT
    result = []
    while t < STOP - 1e-9:
        q = QMAX if heater else 0.0
        target = SETPOINT + BAND if heater else SETPOINT - BAND
        tss = steady(q)
        if abs(tss - target) < 1e-9:
            result.append((t, temp, STOP, temp, heater))
            break
        dt = TAU * math.log((tss - temp) / (tss - target))
        if t + dt >= STOP:
            end = tss + (temp - tss) * math.exp(-(STOP - t) / TAU)
            result.append((t, temp, STOP, end, heater))
            break
        result.append((t, temp, t + dt, target, heater))
        t, temp = t + dt, target
        heater = not heater
    return result


def at(segs, t):
    for seg in segs:
        if seg[0] <= t < seg[2] or (seg[2] == STOP and abs(t - STOP) < 1e-9):
            t0, temp0, _, _, heater = seg
            q = QMAX if heater else 0.0
            tss = steady(q)
            return tss + (temp0 - tss) * math.exp(-(t - t0) / TAU), heater
    raise ValueError(f'no segment for t={t}')


def build(out):
    out = Path(out)
    segs = segments()
    times = [i * DT for i in range(int(round(STOP / DT)) + 1)]
    rows = []
    for t in times:
        temp, heater = at(segs, t)
        rows.append((f'{t:.0f}', f'{temp:.3f}', '1' if heater else '0'))
    with (out / 'room_control.csv').open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(('time_s', 'temperature_k', 'heater'))
        writer.writerows(rows)

    low = SETPOINT - BAND
    high = SETPOINT + BAND
    hlines = ((low, 'band low', '', 12), (SETPOINT, '', '4 3', 0), (high, 'band high', '', -14))
    window = [t for t in times if t <= 14400]
    temp4 = [at(segs, t)[0] for t in window]
    svgplot.line_chart(
        out / 'room_control.svg',
        [{'name': 'room T', 'x': window, 'y': temp4}],
        title='RoomControl: room temperature, first 4 h',
        desc='Room temperature with a 292.65 to 293.65 K thermostat band; the heater starts on.',
        x_label='time (s)', y_label='temperature (K)',
        y_min=288.0, y_max=295.0, hlines=hlines)
    svgplot.step_chart(
        out / 'heater_state.svg',
        [{'name': 'heater', 'x': window, 'y': [1.0 if at(segs, t)[1] else 0.0 for t in window]}],
        title='RoomControl: heater state, first 4 h',
        desc='Heater on and off intervals from the thermostat with a 0.5 K band.',
        x_label='time (s)', y_label='heater (-)',
        y_min=-0.1, y_max=1.1)
    svgplot.line_chart(
        out / 'room_control_day.svg',
        [{'name': 'room T', 'x': times, 'y': [at(segs, t)[0] for t in times]}],
        title='RoomControl: room temperature over 24 h',
        desc='The same thermostat over 86400 s; the cycles repeat inside the 292.65 to 293.65 K band.',
        x_label='time (s)', y_label='temperature (K)',
        y_min=288.0, y_max=295.0, hlines=hlines)

    after = [at(segs, t)[0] for t in times if t >= 10000.0]
    on_seconds = sum(min(seg[2], STOP) - seg[0] for seg in segs if seg[4])
    values = {
        'time_constant_s': f'{TAU:.0f}',
        'steady_on_k': f'{steady(QMAX):.2f}',
        'steady_off_k': f'{steady(0.0):.2f}',
        'first_off_s': f'{segs[0][2]:.2f}',
        'half_period_s': f'{segs[1][2] - segs[1][0]:.2f}',
        'switches': str(len(segs) - 1),
        'band_low': f'{low:.3f}',
        'band_high': f'{high:.3f}',
        'min_after_10000': f'{min(after):.3f}',
        'max_after_10000': f'{max(after):.3f}',
        'energy_kwh': f'{QMAX * on_seconds / 3.6e6:.1f}',
    }
    return values


def CLAIMS(values):
    return [values['time_constant_s'], values['steady_on_k'], values['steady_off_k'],
            values['first_off_s'], values['half_period_s'], values['switches'],
            values['band_low'], values['band_high'], values['min_after_10000'],
            values['max_after_10000'], values['energy_kwh']]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
