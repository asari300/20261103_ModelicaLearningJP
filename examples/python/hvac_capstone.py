#!/usr/bin/env python3
"""Deterministic 1R1C heating comparison; no external dependencies or FMU."""
import csv
import math
from pathlib import Path
import sys

DT = 0.25  # h
CAPACITY = 3.0  # kWh/K
R = 2.0  # K/kW
COP = 3.0
MAX_HEAT = 6.0  # kW thermal
SETPOINT = 21.0  # degC


def simulate(controller, resistance=R):
    if not math.isfinite(resistance) or resistance <= 0:
        raise ValueError('resistance must be finite and positive')
    temperature, integral, previous_error, on = 19.0, 0.0, 0.0, False
    rows = []
    for n in range(96):
        time = n * DT
        outdoor = 5 + 4 * math.sin(2 * math.pi * (time - 8) / 24)
        internal = 0.3 + (0.7 if 8 <= time < 18 else 0.0)
        loss = (outdoor - temperature) / resistance
        error = SETPOINT - temperature
        if controller == 'pid':
            candidate = integral + error * DT
            raw = 2.0 * error + 0.4 * candidate + 0.1 * (error - previous_error) / DT
            heat = max(0.0, min(MAX_HEAT, raw))
            if 0 < raw < MAX_HEAT or (raw >= MAX_HEAT and error < 0) or (raw <= 0 and error > 0):
                integral = candidate
            previous_error = error
        elif controller == 'hysteresis':
            if temperature < 20.5:
                on = True
            elif temperature > 21.5:
                on = False
            heat = MAX_HEAT if on else 0.0
        elif controller == 'mpc':
            # One-step quadratic: (T_next - setpoint)^2 + 0.002*q^2.
            free = temperature + DT * (loss + internal) / CAPACITY
            gain = DT / CAPACITY
            heat = max(0.0, min(MAX_HEAT, gain * (SETPOINT - free) / (gain * gain + 0.002)))
        else:
            raise ValueError('unknown controller')
        next_temperature = temperature + DT * (loss + internal + heat) / CAPACITY
        stored = CAPACITY * (next_temperature - temperature)
        residual = stored - DT * (loss + internal + heat)
        rows.append({'controller': controller, 'time_h': time, 'outdoor_c': outdoor,
                     'internal_kw': internal, 'temperature_c': temperature,
                     'next_temperature_c': next_temperature, 'heat_kw': heat,
                     'electric_kwh': heat * DT / COP, 'deviation_kh': abs(error) * DT,
                     'residual_kwh': residual})
        temperature = next_temperature
    return rows


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    all_rows, summary = [], []
    colors = {'pid': '#b91c1c', 'hysteresis': '#1d4ed8', 'mpc': '#15803d'}
    paths = []
    for controller, color in colors.items():
        rows = simulate(controller)
        all_rows.extend(rows)
        summary.append({'controller': controller, 'energy_kwh': sum(r['electric_kwh'] for r in rows),
                        'deviation_kh': sum(r['deviation_kh'] for r in rows),
                        'max_abs_residual_kwh': max(abs(r['residual_kwh']) for r in rows)})
        points = ' '.join(f"{50 + 700 * r['time_h'] / 24:.2f},{250 - 10 * (r['temperature_c'] - 15):.2f}" for r in rows)
        paths.append(f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{points}"/><text x="{80 + 180 * len(paths)}" y="30" fill="{color}">{controller}</text>')
    write_csv(output / 'hvac_timeseries.csv', all_rows)
    write_csv(output / 'hvac_summary.csv', summary)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="300" viewBox="0 0 800 300"><rect width="800" height="300" fill="white"/><path d="M50 50V250H750" fill="none" stroke="black"/><text x="5" y="55">35 C</text><text x="5" y="250">15 C</text><text x="50" y="280">0 h</text><text x="700" y="280">24 h</text>' + ''.join(paths) + '</svg>\n'
    (output / 'hvac_temperature.svg').write_text(svg, encoding='utf-8')
    print(f'Wrote {len(all_rows)} rows to {output}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python3 hvac_capstone.py OUTPUT_DIRECTORY')
    main(Path(sys.argv[1]))
