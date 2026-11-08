#!/usr/bin/env python3
"""Explicit Euler and analytic first-order RC response; time in seconds."""
import argparse
import csv
import math
from pathlib import Path


def simulate(dt=0.02, stop=5.0):
    if dt <= 0 or stop <= 0:
        raise ValueError('dt and stop must be positive')
    value = 0.0
    rows = []
    for i in range(round(stop / dt) + 1):
        t = i * dt
        rows.append((t, value, 1 - math.exp(-t)))
        value += dt * (1 - value)
    return rows


def compare_spring_and_heat(dt=0.002):
    """Euler against exact damped spring and thermal responses from package.mo."""
    x, velocity, temperature = 1.0, 0.0, 283.15
    spring_error = heat_error = 0.0
    omega = math.sqrt(1.0 - 0.05**2)
    for i in range(round(600 / dt) + 1):
        t = i * dt
        if t <= 20:
            exact_x = math.exp(-0.05*t) * (math.cos(omega*t) + 0.05/omega*math.sin(omega*t))
            spring_error = max(spring_error, abs(x-exact_x))
            x, velocity = x + dt*velocity, velocity + dt*(-x-0.1*velocity)
        exact_t = 293.15 - 10*math.exp(-t/100)
        heat_error = max(heat_error, abs(temperature-exact_t))
        temperature += dt*(293.15-temperature)/100
    return {'spring': spring_error, 'heat': heat_error}


def energy_balance_errors(dt=0.01):
    """Maximum integrated energy-balance residuals for the examples, in J."""
    if dt <= 0:
        raise ValueError('dt must be positive')
    x, velocity, temperature = 1.0, 0.0, 283.15
    loss, heat_in = 0.0, 0.0
    spring_error = heat_error = 0.0
    for _ in range(round(20 / dt)):
        loss += 0.1 * velocity**2 * dt
        heat_in += 10 * (293.15 - temperature) * dt
        x, velocity = x + dt * velocity, velocity + dt * (-x - 0.1 * velocity)
        temperature += dt * (293.15 - temperature) / 100
        spring_error = max(spring_error, abs(0.5*(x*x + velocity*velocity) + loss - 0.5))
        heat_error = max(heat_error, abs(1000*(temperature - 283.15) - heat_in))
    return {'spring': spring_error, 'heat': heat_error}


DEFAULT_OUTPUT = Path(__file__).resolve().parents[3] / 'data/basics'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rows = simulate()
    with (args.output / 'basics.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['time_s', 'rc_numeric', 'rc_exact'])
        writer.writerows(rows)
    def points(column):
        return ' '.join(f'{40+t*100:.2f},{220-v*180:.2f}' for t, *values in rows for v in [values[column]])
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 250"><title>RC response: blue Euler, red exact</title><rect width="560" height="250" fill="white"/><path d="M40 20V220H540" fill="none" stroke="black"/><polyline points="{points(0)}" fill="none" stroke="blue"/><polyline points="{points(1)}" fill="none" stroke="red"/><text x="45" y="17">RC: Euler (blue), exact (red); time 0–5 s</text></svg>'
    (args.output / 'basics.svg').write_text(svg, encoding='utf-8')
    print(f"rows={len(rows)} max_error={max(abs(a-b) for _,a,b in rows):.6g} output={args.output}")


if __name__ == '__main__':
    main()
