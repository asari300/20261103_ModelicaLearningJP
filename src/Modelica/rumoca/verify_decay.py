#!/usr/bin/env python3
"""Rumoca（v0.10.4 の CLI）で Decay.mo を解いた結果を解析解と比べる（S025）。

使い方: python3 verify_decay.py <rumoca sim が書いた CSV> [<rumoca compile --emit solve-json の出力>]
基準は結果を見る前に決めた:
1. CSV に time と x の列があり、t = 0 で x = 1（fixed=true の初期値）。
2. すべての行で |x − exp(−k t)| < 1e-4（k は Decay.mo の 0.1。既定の許容差で）。
3. x は単調に減り、正のまま。
4. solve IR（JSON）が状態 1 つ、パラメータ 1 つ（`der(x) = -k*x` の構造）。
"""
import csv
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOL = 1e-4


def k_from_model():
    return float(re.search(r'parameter Real k\([^)]*\)\s*=\s*([0-9.eE+-]+)', (HERE / 'Decay.mo').read_text()).group(1))


def check(csv_path, ir_path=None):
    problems, info = [], {}
    k = k_from_model()
    with Path(csv_path).open(newline='') as f:
        rows = list(csv.DictReader(f))
    header = list(rows[0])
    info['columns'] = header
    time_col = next((c for c in header if c.lower() in ('time', 't')), None)
    x_col = next((c for c in header if c == 'x'), None)
    if time_col is None or x_col is None:
        return [f'CSV has no time/x columns: {header}'], info
    t = [float(r[time_col]) for r in rows]
    x = [float(r[x_col]) for r in rows]
    info['points'], info['t_end'] = len(t), t[-1]
    if t[0] != 0.0 or abs(x[0] - 1.0) > 1e-12:
        problems.append(f'initial point is t={t[0]}, x={x[0]} (expected 0, 1)')
    err = max(abs(xi - math.exp(-k * ti)) for ti, xi in zip(t, x))
    info['max_error'] = err
    if err >= TOL:
        problems.append(f'max |x - exp(-k t)| = {err:.3g} >= {TOL}')
    if not all(b <= a for a, b in zip(x, x[1:])) or min(x) <= 0:
        problems.append('x is not monotonically decreasing and positive')
    if ir_path:
        ir = json.loads(Path(ir_path).read_text())
        layout = ir.get('solve_layout', {})
        info['states'], info['parameters'] = layout.get('state_scalar_count'), layout.get('parameter_count')
        if (info['states'], info['parameters']) != (1, 1):
            problems.append(f'solve IR has {info["states"]} states and {info["parameters"]} parameters, expected 1 and 1')
    return problems, info


def main(*argv):
    problems, info = check(*argv[:2])
    for k, v in info.items():
        print(f'{k}: {v}')
    for p in problems:
        print('FAIL:', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
