#!/usr/bin/env python3
"""Chemical.Examples.HeatingOfWater（Chemical v2.0.0、OpenModelica 1.27.2）の 1 s の結果を、物理として言えることで確かめる（S111）。

使い方: python3 verify_chemical.py <omc のログ> <結果のフォルダ（HeatingOfWater_res.csv がある）>
モデル: 溶液（水 1 kg、反応なし）に FixedHeatFlow で 4180 W を入れ、1 s 走らせる。ライブラリ自身の説明は「溶液を 1 度温める」。
基準は 10 章の熱収支（m cp dT/dt = Q）から決めた。値は手元の試し運転（2026-12-09）を見てから、式で説明できる幅に置いた（閾値は下の定数。通らなければ緩めずに原因を調べる）:
1. checkModel が成功し、式の数と変数の数が等しい。シミュレーションが 1 s まで進む。
2. 質量保存: 反応が無いので溶液の質量は 1 kg のまま（相対 1e-9）。
3. 熱流は 4180 W で一定（固定の熱源）。
4. 熱力学の第 1 法則: m cp (T_end - T_0) = Q t。暗黙の cp = Q t / (m dT) が、MSL の水の比熱 4184 J/(kg K) の 0.5 % 以内（水の比熱は 25 ℃付近で温度にほとんど依らない）。
5. 温度は 1 s の間に一様に上がる: T(0.5 s) - T_0 は dT の半分に 1e-4 K 以内で一致し、温度は下がらない。
6. 初期温度はモデルの周囲温度 298.15 K。
ログの assertion 警告（t = 0 の SelfClustering_K と X の範囲）は結果に出すだけで、判定に使わない（初期化の途中値で、シミュレーションは成功する）。
"""
import csv
import re
import sys
from pathlib import Path

M, Q, T_STOP, T0 = 1.0, 4180.0, 1.0, 298.15
CP_MSL = 4184.0                     # MSL の ConstantPropertyLiquidWater の cp_const
CP_TOL = 0.005
HALF_TOL = 1e-4                     # K
MASS_TOL = 1e-9
NEEDED = ['time', 'solution.solution.T', 'solution.mass', 'solution.heatPort.Q_flow']


def load(folder):
    with (Path(folder) / 'HeatingOfWater_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    missing = [k for k in NEEDED if k not in rows[0]]
    if missing:
        raise KeyError(f'missing columns: {missing}; have {list(rows[0])[:40]}')
    return {k: [float(r[k]) for r in rows] for k in NEEDED}


def check(log_text, data):
    problems, info = [], {}
    m = re.search(r'has (\d+) equation\(s\) and (\d+) variable\(s\)', log_text)
    if 'completed successfully' not in log_text or not m or m.group(1) != m.group(2):
        problems.append('checkModel did not complete successfully with equal equation and variable counts')
    else:
        info['equations_variables'] = (int(m.group(1)), int(m.group(2)))
    info['assertion_warnings_at_t0'] = log_text.count('assertion has been violated')
    t, temp = data['time'], data['solution.solution.T']
    info['final_time'] = t[-1]
    if abs(t[-1] - T_STOP) > 1e-9:
        problems.append(f'simulation stopped at {t[-1]} s, not {T_STOP} s')
    if abs(temp[0] - T0) > 1e-9:
        problems.append(f'initial temperature {temp[0]} K, expected {T0} K')
    drift = max(abs(x - M) for x in data['solution.mass']) / M
    info['mass_drift_relative'] = drift
    if drift > MASS_TOL:
        problems.append(f'solution mass drifts by {drift:.3g} (relative) without any reaction')
    if any(abs(q - Q) > 1e-9 for q in data['solution.heatPort.Q_flow']):
        problems.append(f'heat flow is not constant at {Q} W')
    d_t = temp[-1] - temp[0]
    cp = Q * (t[-1] - t[0]) / (M * d_t) if d_t > 0 else float('nan')
    info['delta_T_K'], info['implied_cp_J_per_kg_K'] = d_t, cp
    if not abs(cp - CP_MSL) <= CP_TOL * CP_MSL:
        problems.append(f'implied cp = Q t / (m dT) = {cp:.1f} J/(kg K) is not within {CP_TOL:.1%} of {CP_MSL} J/(kg K)')
    mid = min(range(len(t)), key=lambda i: abs(t[i] - T_STOP / 2))
    info['half_time_error_K'] = abs((temp[mid] - temp[0]) - d_t * (t[mid] - t[0]) / (t[-1] - t[0]))
    if info['half_time_error_K'] > HALF_TOL:
        problems.append(f'temperature rise is not uniform in time: midpoint error {info["half_time_error_K"]:.3g} K')
    if any(b < a - 1e-9 for a, b in zip(temp, temp[1:])):
        problems.append('temperature decreases while heat is added')
    return problems, info


def main(log_path, folder):
    problems, info = check(Path(log_path).read_text(), load(folder))
    for k, v in info.items():
        print(f'{k}: {v}')
    for p in problems:
        print('FAIL:', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
