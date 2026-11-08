#!/usr/bin/env python3
"""OpenModelica の結果（src/Modelica/verify.mos が出す CSV と FMU）を解析解・方程式版と比べる（S012）。

使い方: python3 verify_results.py <omc のログ> <結果のフォルダ>
- ログに checkModel の成功が 8 件あること
- RC・SpringMass・HeatCapacity は解析解、部品版（MSL）は方程式版と比べる
- RoomControl はヒステリシスの帯、FluidCircuit は source から sink への正の流量
- ThermalPlant.fmu（Modelica から生成）があれば FMPy で動かし、1 次遅れの解析解と比べる
"""
import csv
import math
import sys
from pathlib import Path

OMEGA = math.sqrt(1 - 0.05 ** 2)
ANALYTIC = {
    ('RC', 'v'): lambda t: 1 - math.exp(-t),
    ('SpringMass', 'x'): lambda t: math.exp(-0.05 * t) * (math.cos(OMEGA * t) + 0.05 / OMEGA * math.sin(OMEGA * t)),
    ('HeatCapacity', 'T'): lambda t: 293.15 - 10 * math.exp(-t / 100),
}
TOL = {'RC': 1e-4, 'SpringMass': 1e-3, 'HeatCapacity': 1e-3}
PAIRS = [('RCComponents', 'capacitor.v', 'RC', 'v', 1e-4),
         ('SpringMassComponents', 'mass.s', 'SpringMass', 'x', 1e-3),
         ('HeatCapacityComponents', 'capacity.T', 'HeatCapacity', 'T', 1e-3)]


def load(folder, model):
    with (Path(folder) / f'{model}_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    return {k: [float(r[k]) for r in rows] for k in rows[0]}


def check(log_text, folder):
    """問題の一覧を返す（空なら合格）。各比較の最大差を表示する。"""
    problems = []
    ok = log_text.count('completed successfully')
    if ok < 8:
        problems.append(f'checkModel succeeded {ok}/8')
    for (model, var), f in ANALYTIC.items():
        data = load(folder, model)
        err = max(abs(v - f(t)) for t, v in zip(data['time'], data[var]))
        print(f'{model}.{var}: max|analytic diff| = {err:.3g}')
        if err > TOL[model]:
            problems.append(f'{model}.{var} off by {err:.3g}')
    for comp, cvar, eq, evar, tol in PAIRS:
        a, b = load(folder, comp), load(folder, eq)
        # 出力の時刻は同じ等間隔（stopTime と 500 区間）。イベントで点が増えた場合に備えて長さをそろえる
        n = min(len(a['time']), len(b['time']))
        err = max(abs(x - y) for x, y in zip(a[cvar][:n], b[evar][:n]))
        same_time = max(abs(x - y) for x, y in zip(a['time'][:n], b['time'][:n]))
        print(f'{comp}.{cvar} vs {eq}.{evar}: max diff = {err:.3g} (time grid diff {same_time:.3g})')
        if err > tol or same_time > 1e-9:
            problems.append(f'{comp} differs from {eq} by {err:.3g}')
    room = load(folder, 'RoomControl')
    late = [T for t, T in zip(room['time'], room['T']) if t >= 10000]
    switches = sum(1 for a, b in zip(room['heater'], room['heater'][1:]) if a != b)
    print(f'RoomControl: T after 10000 s in [{min(late):.3f}, {max(late):.3f}] K, heater switches {switches}')
    if not (292.6 <= min(late) and max(late) <= 293.7 and switches >= 2):
        problems.append('RoomControl outside the hysteresis band or not switching')
    fluid = load(folder, 'FluidCircuit')
    flow = min(fluid['pipe.port_a.m_flow'])
    print(f'FluidCircuit: min pipe.port_a.m_flow = {flow:.4g} kg/s')
    if flow <= 0:
        problems.append('FluidCircuit flow is not from source to sink')
    return problems


def check_fmu(path):
    from fmpy import simulate_fmu  # FMI の任意群の依存（requirements-fmi.txt）
    inputs = __import__('numpy').array([(0.0, 293.15, 500.0), (600.0, 293.15, 500.0)],
                                       dtype=[('time', float), ('TEnv', float), ('Q', float)])
    result = simulate_fmu(str(path), stop_time=600, output_interval=10, input=inputs, output=['T'])
    t_eq = 293.15 + 500 / 10
    err = max(abs(T - (t_eq + (293.15 - t_eq) * math.exp(-t * 10 / 1000))) for t, T in zip(result['time'], result['T']))
    print(f'ThermalPlant.fmu (OpenModelica): max|analytic diff| = {err:.3g} K over {len(result)} points')
    return [] if err < 1e-2 else [f'ThermalPlant.fmu off by {err:.3g} K']


def main(log_path, folder):
    problems = check(Path(log_path).read_text(), folder)
    fmu = Path(folder) / 'ThermalPlant.fmu'
    problems += check_fmu(fmu) if fmu.is_file() else ['ThermalPlant.fmu was not generated']
    for p in problems:
        print('FAIL:', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
