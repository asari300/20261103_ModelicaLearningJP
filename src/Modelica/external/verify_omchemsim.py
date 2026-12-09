#!/usr/bin/env python3
"""Simulator.Examples.Heater.HeaterSimulation（OMChemSim、OpenModelica 1.27.2）の結果を、化学プロセスとして言えることで確かめる（S117）。

使い方: python3 verify_omchemsim.py <omc のログ> <結果のフォルダ（Heater_res.csv がある）>
モデル: メタノール・エタノール・水（モル分率 0.33・0.33・0.34）の液 100 mol/s（320 K、202650 Pa）を、ヒーター（Eff = 1、圧力損失 101325 Pa）で Q = 2e6 W 加熱する。熱力学は Raoult の法則。出口は気液の 2 相になる。
基準は物質収支・エネルギー収支・気液平衡の式と、水の飽和蒸気圧の独立な参照（IAPWS-IF97 の領域 4。下の psat_water）から決めた。
閾値は下の定数で、手元の試し運転（2026-12-10）を見てから、式で説明できる幅に置いた（通らなければ緩めずに原因を調べる）:
1. checkModel が成功し、式の数と変数の数が等しい。シミュレーションが成功する。
2. 物質収支: 入口と出口のモル流量は 100 mol/s。成分ごとのモル流量は 33・33・34 mol/s のまま。気相と液相のモル流量の和は全体に、成分ごとでも一致（相対 1e-9）。
3. 質量流量は Σ（成分のモル流量 × モル質量）。モル質量は文献値（メタノール 32.04、エタノール 46.07、水 18.015 g/mol）で、相対 1e-3。
4. エネルギー収支: F (H_out - H_in) = Q = 2e6 W（相対 1e-9）。混合物の H は、相ごとの H の流量重み付き平均に一致（相対 1e-6）。
5. 圧力は入口 - 圧力損失 = 101325 Pa。入口は過冷却の液（相が液だけで、P が泡点圧より高い）、出口は 2 相（露点圧 < P < 泡点圧、気相割合は 0 と 1 の間）。温度は上がる。
6. 気液平衡: 気相の組成 y_c = K_c x_c（成分ごと、相対 1e-6）。成分ごとの物質収支 z_c = (1 - V) x_c + V y_c（V は気相のモル分率。1e-6）。Raoult の法則なので K_c P は成分の飽和蒸気圧で、水の K P は出口の温度での IF97 の飽和蒸気圧と PSAT_TOL 以内。
   水の飽和蒸気圧は純水の式どうしの比較で、DIPPR 形式の相関と IF97 の差は小さい。観測した差は 4.4e-4（0.044 %）、基準 PSAT_TOL は 1 %。
"""
import csv
import math
import re
import sys
from pathlib import Path

F, Q = 100.0, 2e6
Z = (0.33, 0.33, 0.34)
MW = (32.04, 46.07, 18.015)         # g/mol（メタノール、エタノール、水）
P_IN, P_DEL, T_IN = 202650.0, 101325.0, 320.0
BAL_TOL = 1e-9
MW_TOL = 1e-3
EQ_TOL = 1e-6
PSAT_TOL = 0.01
C = (1, 2, 3)
NEEDED = (['time', 'B1.Q'] + [f'S{s}.{v}' for s in (1, 2) for v in ('P', 'T', 'Pbubl', 'xvap', 'F_p[1]', 'Fm_p[1]', 'H_p[1]')]
          + ['S2.Pdew', 'S2.F_p[2]', 'S2.F_p[3]', 'S2.H_p[2]', 'S2.H_p[3]']
          + [f'S1.F_pc[1,{c}]' for c in C] + [f'S2.F_pc[{p},{c}]' for p in (1, 2, 3) for c in C]
          + [f'S2.x_pc[{p},{c}]' for p in (1, 2, 3) for c in C] + [f'S2.K_c[{c}]' for c in C])

# IAPWS-IF97 の式 (30)（領域 4 の飽和圧力）。検算の値は IF97 の表 35（300 K: 0.353658941e-2 MPa、500 K: 0.263889776e1 MPa、600 K: 0.123443146e2 MPa）
_N = (0.11670521452767e4, -0.72421316703206e6, -0.17073846940092e2, 0.12020824702470e5, -0.32325550322333e7,
      0.14915108613530e2, -0.48232657361591e4, 0.40511340542057e6, -0.23855557567849, 0.65017534844798e3)


def psat_water(T):
    """水の飽和圧力（Pa）。T は K（273.15〜647.096 K）。"""
    th = T + _N[8] / (T - _N[9])
    a, b, c = th * th + _N[0] * th + _N[1], _N[2] * th * th + _N[3] * th + _N[4], _N[5] * th * th + _N[6] * th + _N[7]
    return (2 * c / (-b + math.sqrt(b * b - 4 * a * c))) ** 4 * 1e6


def load(folder):
    with (Path(folder) / 'Heater_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    missing = [k for k in NEEDED if k not in rows[0]]
    if missing:
        raise KeyError(f'missing columns: {missing}; have {list(rows[0])[:40]}')
    return {k: [float(r[k]) for r in rows] for k in NEEDED}


def rel(a, b):
    return abs(a - b) / abs(b)


def check(log_text, data):
    problems, info = [], {}
    m = re.search(r'has (\d+) equation\(s\) and (\d+) variable\(s\)', log_text)
    if 'completed successfully' not in log_text or not m or m.group(1) != m.group(2):
        problems.append('checkModel did not complete successfully with equal equation and variable counts')
    else:
        info['equations_variables'] = (int(m.group(1)), int(m.group(2)))
    if 'The simulation finished successfully' not in log_text:
        problems.append('simulation did not finish successfully')
    if any(max(v) != min(v) for k, v in data.items() if k != 'time'):
        problems.append('a steady-state flowsheet changes with time')
    d = {k: v[-1] for k, v in data.items()}
    # 2. 物質収支
    if rel(d['S1.F_p[1]'], F) > BAL_TOL or rel(d['S2.F_p[1]'], F) > BAL_TOL:
        problems.append(f'molar flow in {d["S1.F_p[1]"]} / out {d["S2.F_p[1]"]} mol/s, expected {F}')
    for c, z in zip(C, Z):
        for name in (f'S1.F_pc[1,{c}]', f'S2.F_pc[1,{c}]'):
            if rel(d[name], F * z) > BAL_TOL:
                problems.append(f'{name} = {d[name]} mol/s, expected {F * z}')
        split = d[f'S2.F_pc[2,{c}]'] + d[f'S2.F_pc[3,{c}]']
        if rel(split, F * z) > BAL_TOL:
            problems.append(f'component {c}: liquid + vapour = {split} mol/s, expected {F * z}')
    phases = d['S2.F_p[2]'] + d['S2.F_p[3]']
    info['liquid_vapour_sum_mol_per_s'] = phases
    if rel(phases, F) > BAL_TOL:
        problems.append(f'liquid + vapour = {phases} mol/s, expected {F}')
    # 3. 質量流量
    mass = sum(F * z * mw for z, mw in zip(Z, MW))
    info['mass_flow_expected_g_per_s'], info['mass_flow_model_g_per_s'] = mass, d['S2.Fm_p[1]']
    if rel(d['S1.Fm_p[1]'], mass) > MW_TOL or rel(d['S2.Fm_p[1]'], mass) > MW_TOL:
        problems.append(f'mass flow {d["S1.Fm_p[1]"]} / {d["S2.Fm_p[1]"]} g/s, expected {mass:.1f} from the molar masses')
    # 4. エネルギー収支
    q_model = F * (d['S2.H_p[1]'] - d['S1.H_p[1]'])
    info['Q_from_enthalpies_W'] = q_model
    if rel(q_model, Q) > BAL_TOL or rel(d['B1.Q'], Q) > BAL_TOL:
        problems.append(f'F (H_out - H_in) = {q_model} W, expected Q = {Q} W')
    v = d['S2.xvap']
    h_phases = (1 - v) * d['S2.H_p[2]'] + v * d['S2.H_p[3]']
    info['H_mixture_vs_phase_average_relative'] = rel(h_phases, d['S2.H_p[1]'])
    if rel(h_phases, d['S2.H_p[1]']) > EQ_TOL:
        problems.append(f'mixture enthalpy {d["S2.H_p[1]"]} J/mol differs from the phase average {h_phases} J/mol')
    # 5. 圧力と相
    if rel(d['S2.P'], P_IN - P_DEL) > BAL_TOL:
        problems.append(f'outlet pressure {d["S2.P"]} Pa, expected {P_IN - P_DEL}')
    if not (d['S1.xvap'] == 0 and d['S1.P'] > d['S1.Pbubl']):
        problems.append('the feed is not a subcooled liquid')
    info['T_in_K'], info['T_out_K'], info['vapour_fraction'] = d['S1.T'], d['S2.T'], v
    info['P_dew_Pa'], info['P_bubble_Pa'] = d['S2.Pdew'], d['S2.Pbubl']
    if not (d['S2.Pdew'] < d['S2.P'] < d['S2.Pbubl'] and 0 < v < 1 and d['S2.T'] > T_IN):
        problems.append('the outlet is not a heated two-phase mixture (Pdew < P < Pbubble, 0 < V < 1)')
    # 6. 気液平衡
    for c, z in zip(C, Z):
        x, y, k = d[f'S2.x_pc[2,{c}]'], d[f'S2.x_pc[3,{c}]'], d[f'S2.K_c[{c}]']
        if rel(y, k * x) > EQ_TOL:
            problems.append(f'component {c}: y = {y} differs from K x = {k * x}')
        if abs((1 - v) * x + v * y - z) > EQ_TOL:
            problems.append(f'component {c}: (1 - V) x + V y = {(1 - v) * x + v * y}, expected z = {z}')
    p_water = d['S2.K_c[3]'] * d['S2.P']
    p_if97 = psat_water(d['S2.T'])
    info['water_K_times_P_Pa'], info['water_psat_IF97_Pa'], info['water_psat_relative_difference'] = p_water, p_if97, rel(p_water, p_if97)
    if rel(p_water, p_if97) > PSAT_TOL:
        problems.append(f'water K P = {p_water:.0f} Pa differs from the IF97 saturation pressure {p_if97:.0f} Pa at {d["S2.T"]:.2f} K')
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
