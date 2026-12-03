#!/usr/bin/env python3
"""IBPSA.Fluid.FixedResistances.Examples.PlugFlowPipe（IBPSA の commit 7d578c0、OpenModelica 1.27.2）の 1000 s の結果を、物理として言えることで確かめる（S107）。

使い方: python3 verify_ibpsa.py <omc のログ> <結果のフォルダ（PlugFlowPipe_res.csv がある）>
モデル: 長さ 100 m・内径 0.1 m の配管、水（密度 995.586 kg/m3・比熱 4184 J/(kg K)、MSL の ConstantPropertyLiquidWater）、質量流量 3 kg/s、
入口の水温が t = 100 s に 50 ℃ から 70 ℃ へ階段で上がる。周囲は 10 ℃。pipNoMix は配管壁の熱容量と出口の混合体積が無い（plug flow だけ）、pip は両方ある。
基準は11・12 章の式から決めた。値は手元の試し運転（OpenModelica 1.27.2、2026-12-03）を見てから、式で説明できる幅に置いた（閾値は下の定数。通らなければ緩めずに原因を調べる）:
1. checkModel が成功し、式の数と変数の数が等しい。シミュレーションが最後の時刻（1000 s）まで進む。
2. 最大値の原理: どのセンサの水温も、周囲の 283.15 K 以上、入口の最高 343.15 K 以下に収まる。
3. 入口は t = 100 s で階段を打つ（前は 323.15 K、後は 343.15 K）。
4. 輸送遅れ: pipNoMix の出口が 333.15 K（階段の中ほど）を超える時刻は 100 + tau、tau = rho * A * L / m_flow（11 章の式）に 2 s 以内で一致する。
   それより前に、出口は初期の水温（323.15 K）を超えない。
5. 単調性: 階段のあとの出口の水温は下がらない（pipNoMix・pip とも）。
6. 壁の熱容量と混合体積は立ち上がりを遅らせる: pip の出口が 333.15 K を超える時刻は、pipNoMix より遅い。
7. 終わりの定常に近い状態のエネルギー収支: m_flow * cp * (入口 - 出口) と、周囲へ失う熱 -pip.QEnv_flow が 5 % 以内で一致する（QEnv_flow は周囲から入る向きで、損失は負）。
"""
import csv
import math
import re
import sys
from pathlib import Path

RHO, CP = 995.586, 4184.0           # MSL の Modelica.Media.Water.ConstantPropertyLiquidWater の d_const・cp_const
DH, LENGTH, M_FLOW = 0.1, 100.0, 3.0
T_STEP, T_STOP = 100.0, 1000.0
T_LO, T_HI, T_AMB, T_MID = 323.15, 343.15, 283.15, 333.15
DELAY_TOL = 2.0                     # s（出力の間隔は 1 s）
NOISE = 1e-3                        # K（dassl の許容誤差 1e-6 に対する余裕）
BALANCE_TOL = 0.05
NEEDED = ['time', 'senTemIn.T', 'senTemOut.T', 'senTemInNoMix.T', 'senTemOutNoMix.T', 'pip.QEnv_flow']


def load(folder):
    with (Path(folder) / 'PlugFlowPipe_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    missing = [k for k in NEEDED if k not in rows[0]]
    if missing:
        raise KeyError(f'missing columns: {missing}; have {list(rows[0])[:40]}')
    return {k: [float(r[k]) for r in rows] for k in NEEDED}


def crossing(t, y, level):
    return next((a for a, b in zip(t, y) if b > level), None)


def check(log_text, data):
    problems, info = [], {}
    m = re.search(r'has (\d+) equation\(s\) and (\d+) variable\(s\)', log_text)
    if 'completed successfully' not in log_text or not m or m.group(1) != m.group(2):
        problems.append('checkModel did not complete successfully with equal equation and variable counts')
    else:
        info['equations_variables'] = (int(m.group(1)), int(m.group(2)))
    t = data['time']
    info['final_time'] = t[-1]
    if abs(t[-1] - T_STOP) > 1e-9:
        problems.append(f'simulation stopped at {t[-1]} s, not {T_STOP} s')
    temps = [data[k] for k in ('senTemIn.T', 'senTemOut.T', 'senTemInNoMix.T', 'senTemOutNoMix.T')]
    lo, hi = min(min(y) for y in temps), max(max(y) for y in temps)
    info['temperature_range_K'] = (lo, hi)
    if lo < T_AMB - NOISE or hi > T_HI + NOISE:
        problems.append(f'water temperature {lo:.3f}-{hi:.3f} K outside the range spanned by ambient ({T_AMB} K) and the inlet maximum ({T_HI} K)')
    for k in ('senTemIn.T', 'senTemInNoMix.T'):
        y = data[k]
        if any(abs(b - T_LO) > NOISE for a, b in zip(t, y) if a < T_STEP) or any(abs(b - T_HI) > NOISE for a, b in zip(t, y) if a > T_STEP + 1):
            problems.append(f'{k} is not a step from {T_LO} K to {T_HI} K at t = {T_STEP} s')
    tau = RHO * math.pi * DH ** 2 / 4 * LENGTH / M_FLOW
    expected = T_STEP + tau
    t_nomix = crossing(t, data['senTemOutNoMix.T'], T_MID)
    t_mix = crossing(t, data['senTemOut.T'], T_MID)
    info['tau_s'], info['arrival_expected_s'], info['arrival_noMix_s'], info['arrival_mix_s'] = tau, expected, t_nomix, t_mix
    if t_nomix is None or abs(t_nomix - expected) > DELAY_TOL:
        problems.append(f'plug-flow front crosses {T_MID} K at {t_nomix} s, expected {expected:.2f} s (tau = rho A L / m_flow = {tau:.2f} s)')
    early = [b for a, b in zip(t, data['senTemOutNoMix.T']) if a < expected - DELAY_TOL and b > T_LO + NOISE]
    if early:
        problems.append(f'outlet rose before the front could arrive ({len(early)} samples above {T_LO} K)')
    for k in ('senTemOutNoMix.T', 'senTemOut.T'):
        y = [b for a, b in zip(t, data[k]) if a >= T_STEP]
        if any(b < a - NOISE for a, b in zip(y, y[1:])):
            problems.append(f'{k} decreases after the inlet step')
    if t_mix is None or t_nomix is None or t_mix <= t_nomix:
        problems.append(f'the pipe with wall capacity and outlet mixing ({t_mix} s) does not lag the plug-flow-only pipe ({t_nomix} s)')
    dT = data['senTemIn.T'][-1] - data['senTemOut.T'][-1]
    carried, lost = M_FLOW * CP * dT, -data['pip.QEnv_flow'][-1]
    info['final_carried_W'], info['final_loss_W'] = carried, lost
    if carried <= 0 or lost <= 0 or abs(carried - lost) > BALANCE_TOL * carried:
        problems.append(f'energy balance at the end: m cp dT = {carried:.4g} W vs loss to ambient {lost:.4g} W')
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
