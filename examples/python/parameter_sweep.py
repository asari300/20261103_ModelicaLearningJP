#!/usr/bin/env python3
"""Sweep thermal resistance; retain invalid cases as explicit CSV errors."""
import csv
from pathlib import Path
import sys
from hvac_capstone import simulate


def main(output):
    results = []
    for resistance in (1.0, 2.0, 3.0, -1.0):
        try:
            rows = simulate('mpc', resistance)
            results.append({'resistance_k_per_kw': resistance, 'status': 'ok',
                            'energy_kwh': sum(row['electric_kwh'] for row in rows), 'error': ''})
        except ValueError as exc:
            results.append({'resistance_k_per_kw': resistance, 'status': 'error',
                            'energy_kwh': '', 'error': str(exc)})
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(f'Wrote {len(results)} cases to {output}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python3 parameter_sweep.py OUTPUT_CSV')
    main(Path(sys.argv[1]))
