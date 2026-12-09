#!/usr/bin/env python3
"""VirtualFCS.Examples.ElectrochemicalComponents.CycleBatteryCell（VirtualFCS v3.0.1、OpenModelica 1.27.2）の 2 時間の結果を、電池として言えることで確かめる（S117）。

使い方: python3 verify_virtualfcs.py <omc のログ> <結果のフォルダ（CycleBatteryCell_res.csv がある）>
モデル: Li-ion セル 1 個（容量 2.6 Ah、質量 0.08 kg、比熱 1000 J/(kg K)、冷却面積 0.00143 m2、初期 SOC 0）に、対称なパルス電流 +2.6 A を 3600 s、-2.6 A を 3600 s 流す。
  熱は対流（Gc = 7.8 * 10^0.78 * 面積）と放射（Gr = 0.95 * 面積）で 298.15 K の周囲へ逃げる。
基準は電気量の保存（クーロン計数）とセルの熱収支（10 章の m cp dT/dt = Q）から決めた。
閾値は下の定数で、手元の試し運転（2026-12-10）を見てから、理由が言える幅に置いた（通らなければ緩めずに原因を調べる）:
1. checkModel が成功し、式の数と変数の数が等しい。シミュレーションが 7200 s まで進む。
2. 電気量の保存: SOC(t) - SOC(0) = (端子電流の積分) / (容量 2.6 Ah = 9360 C)。電流は出力の端子電流 pin_p.i を台形則で積分する。
   最後の 7200 s の行は、パルスが切り替わる瞬間の電流（-0.44 A。直前は -2.6 A）が入るので比べない。観測した差は 5.3e-6 以下、基準 SOC_TOL = 1e-4（9360 C の 1e-4 は約 0.9 C）。
3. 1 周期の充放電: 3600 s で SOC がほぼ 1（充電した電気量 2.6 A * 3600 s = 9360 C = 容量）、7200 s で ほぼ 0（SOC_END_TOL 以内）。
4. セルと BMS（電池管理）の 2 つの SOC は同じ。SOC は 0 と 1 の間。
5. 熱収支: m cp (T_end - T_0) = ∫(発熱 - 対流 - 放射) dt。台形則で積分し、積分した熱量との差が ENERGY_TOL 以内（観測 5.8e-5）。基準 1e-2 は、10 s の間隔で発熱が脈動の切り替えに追従しきれない分の余裕。
6. 熱の法則: 対流は Gc (T - 298.15)、放射は Gr sigma (T^4 - 298.15^4)（sigma = 5.670374419e-8 W/(m2 K4)。MSL の定数）。式どおりなので LAW_TOL の相対で一致。
"""
import csv
import re
import sys
from pathlib import Path

CAP_C = 2.6 * 3600                  # 容量 2.6 Ah を C に
SOC0 = 0.0
M_CP = 0.08 * 1000.0                # J/K
AREA = 0.00143
GC = 7.8 * 10 ** 0.78 * AREA        # W/K
GR = 0.95 * AREA
SIGMA = 5.670374419e-8              # Modelica.Constants.sigma
T_AMB = 298.15
T_STOP = 7200.0
SOC_TOL = 1e-4
SOC_END_TOL = 2e-3
ENERGY_TOL = 1e-2
LAW_TOL = 1e-9
L = 'liIonCell.'
NEEDED = ['time', L + 'pin_p.i', L + 'pin_p.v', L + 'chargeCounter.SOC', 'BMS.chargeCounter.SOC', L + 'heatCapacitor.T',
          L + 'heatSource.Q_flow', 'convection.Q_flow', 'bodyRadiation.Q_flow']


def load(folder):
    with (Path(folder) / 'CycleBatteryCell_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    missing = [k for k in NEEDED if k not in rows[0]]
    if missing:
        raise KeyError(f'missing columns: {missing}; have {list(rows[0])[:40]}')
    return {k: [float(r[k]) for r in rows] for k in NEEDED}


def cumtrapz(t, y):
    s, out = 0.0, [0.0]
    for k in range(1, len(t)):
        s += 0.5 * (y[k] + y[k - 1]) * (t[k] - t[k - 1])
        out.append(s)
    return out


def check(log_text, data):
    problems, info = [], {}
    m = re.search(r'has (\d+) equation\(s\) and (\d+) variable\(s\)', log_text)
    if 'completed successfully' not in log_text or not m or m.group(1) != m.group(2):
        problems.append('checkModel did not complete successfully with equal equation and variable counts')
    else:
        info['equations_variables'] = (int(m.group(1)), int(m.group(2)))
    if 'The simulation finished successfully' not in log_text:
        problems.append('simulation did not finish successfully')
    t = data['time']
    info['final_time'] = t[-1]
    if abs(t[-1] - T_STOP) > 1e-9:
        problems.append(f'simulation stopped at {t[-1]} s, not {T_STOP} s')
    soc, i = data[L + 'chargeCounter.SOC'], data[L + 'pin_p.i']
    charge = cumtrapz(t, i)
    dev = max(abs(soc[k] - (soc[0] + charge[k] / CAP_C)) for k in range(len(t)) if t[k] < T_STOP)
    info['soc_start'], info['soc_max'], info['soc_end'], info['soc_vs_coulomb_counting_max_abs_difference'] = soc[0], max(soc), soc[-1], dev
    if abs(soc[0] - SOC0) > 1e-5:
        problems.append(f'initial SOC {soc[0]}, expected {SOC0}')
    if dev > SOC_TOL:
        problems.append(f'SOC differs from the integrated current by {dev:.3g} (tolerance {SOC_TOL})')
    peak = max(range(len(t)), key=lambda k: soc[k])
    info['soc_peak_time_s'] = t[peak]
    if abs(t[peak] - T_STOP / 2) > 20 or max(soc) < 1 - SOC_END_TOL:
        problems.append(f'the cell is not fully charged at {T_STOP / 2} s: peak SOC {max(soc):.4f} at {t[peak]} s')
    if soc[-1] > SOC_END_TOL:
        problems.append(f'SOC after the symmetric cycle is {soc[-1]}, expected about 0')
    if max(abs(a - b) for a, b in zip(soc, data['BMS.chargeCounter.SOC'])) > 1e-9 or min(soc) < 0 or max(soc) > 1:
        problems.append('the cell and BMS state of charge differ, or SOC leaves [0, 1]')
    # 熱収支
    temp, q_gen, q_conv, q_rad = data[L + 'heatCapacitor.T'], data[L + 'heatSource.Q_flow'], data['convection.Q_flow'], data['bodyRadiation.Q_flow']
    e_gen, e_conv, e_rad = cumtrapz(t, q_gen)[-1], cumtrapz(t, q_conv)[-1], cumtrapz(t, q_rad)[-1]
    stored, net = M_CP * (temp[-1] - temp[0]), e_gen - e_conv - e_rad
    info.update({'heat_generated_J': e_gen, 'heat_convection_J': e_conv, 'heat_radiation_J': e_rad, 'stored_m_cp_dT_J': stored,
                 'energy_balance_relative_difference': abs(stored - net) / e_gen, 'T_start_K': temp[0], 'T_end_K': temp[-1], 'T_max_K': max(temp)})
    if abs(stored - net) > ENERGY_TOL * e_gen:
        problems.append(f'thermal balance: m cp dT = {stored:.1f} J, integrated net heat = {net:.1f} J')
    # 熱の法則
    q_max = max(q_conv)
    if max(abs(q - GC * (T - T_AMB)) for q, T in zip(q_conv, temp)) > LAW_TOL * q_max:
        problems.append('convection heat flow is not Gc (T - T_amb)')
    if max(abs(q - GR * SIGMA * (T ** 4 - T_AMB ** 4)) for q, T in zip(q_rad, temp)) > LAW_TOL * q_max:
        problems.append('radiation heat flow is not Gr sigma (T^4 - T_amb^4)')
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
