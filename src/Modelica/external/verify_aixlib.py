#!/usr/bin/env python3
"""AixLib.ThermalZones.ReducedOrder.Examples.SimpleRoomOneElement（AixLib v3.0.1、OpenModelica 1.27.2）の 1 年の結果を、物理として言えることで確かめる（S107）。

使い方: python3 verify_aixlib.py <omc のログ> <結果のフォルダ（SimpleRoomOneElement_res.csv がある）>
モデル: 外壁を 1 つの RC 要素（CExt = 5259932.23 J/K、nExt = 1）にした 1 室（空気 52.5 m3）。冷暖房も換気も無い。San Francisco の TMY3 の気象で、
外気側は等価外気温、内部発熱は表（人の放射 80 W・対流 80 W、機器の対流 200 W を毎日 7 時から 17 時）。
基準は13 章の式と部屋の構造から決めた。値は手元の試し運転（OpenModelica 1.27.2、2026-12-03）を見てから、式で説明できる幅に置いた（閾値は下の定数。通らなければ緩めずに原因を調べる）:
1. checkModel が成功し、式の数と変数の数が等しい。シミュレーションが 1 年（3.1536e7 s）の最後まで進む。
2. 気象ファイルが読めている: 外気温（weaBus.TDryBul）の年平均が 12〜16 ℃、最低 -10 ℃以上、最高 40 ℃以下、年較差 20 K 以上。
3. 内部発熱の積分は表から決まる: 放射 80 W × 36000 s × 365 日 = 1.0512e9 J、対流 (80 + 200) W × 36000 s × 365 日 = 3.6792e9 J（0.1 % 以内）。
4. 壁の熱容量の収支: CExt * (T の終わり - 初め) = ∫ thermCapExt.port.Q_flow dt。空気の収支: dU = ∫ volAir.heatPort.Q_flow dt（空気の容量が状態として効いている）。
   どちらも、流れた量 ∫|Q| dt の 0.1 % 以内（出力の間隔 900 s の台形則）。
5. 部屋全体の収支: 壁と空気の蓄熱の変化 = ∫（外壁ポート + 窓ポート + 対流内部発熱 + 放射内部発熱 + 日射（対流・放射）の流入）dt。同じく 0.1 % 以内。
6. 冷暖房が無く発熱と日射が正なので、1 年では熱は外へ出ていくだけ: 外壁ポートと窓ポートの流入の積分は負（外へ出る）。
7. 年平均の室温は年平均の外気温より高い。室温は 0〜100 ℃に収まる（この例は日射を遮らず冷房も無いので夏は高い。実建物の性能ではない）。
"""
import csv
import re
import sys
from pathlib import Path

C_WALL = 5259932.23                 # J/K、SimpleRoomOneElement の CExt[1]
T_STOP = 3.1536e7
DAYS, GAIN_SECONDS = 365, 36000.0   # 表の 25200 s から 61200 s
GAINS_RAD, GAINS_CONV = 80.0 * GAIN_SECONDS * DAYS, (80.0 + 200.0) * GAIN_SECONDS * DAYS
GAIN_TOL = 1e-3
BALANCE_TOL = 1e-3
P = 'thermalZoneOneElement.'
PORTS = ['extWall', 'window', 'intGainsConv', 'intGainsRad', 'convHeatSol', 'radHeatSol[1]', 'radHeatSol[2]']
NEEDED = (['time', 'weaBus.TDryBul', P + 'TAir', P + 'extWallRC.thermCapExt[1].T', P + 'extWallRC.thermCapExt[1].port.Q_flow',
           P + 'volAir.U', P + 'volAir.heatPort.Q_flow'] + [P + k + '.Q_flow' for k in PORTS])


def load(folder):
    with (Path(folder) / 'SimpleRoomOneElement_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    for k in rows[0]:                         # variableFilter を通すと、別名の組の一方の名前だけが残る
        if k == P + 'volAir.dynBal.U':
            rows = [{**r, P + 'volAir.U': r[k]} for r in rows]
    missing = [k for k in NEEDED if k not in rows[0]]
    if missing:
        raise KeyError(f'missing columns: {missing}; have {list(rows[0])[:40]}')
    return {k: [float(r[k]) for r in rows] for k in NEEDED}


def integral(t, y):
    return sum(0.5 * (y[i] + y[i + 1]) * (t[i + 1] - t[i]) for i in range(len(t) - 1))


def check(log_text, data):
    problems, info = [], {}
    m = re.search(r'has (\d+) equation\(s\) and (\d+) variable\(s\)', log_text)
    if 'completed successfully' not in log_text or not m or m.group(1) != m.group(2):
        problems.append('checkModel did not complete successfully with equal equation and variable counts')
    else:
        info['equations_variables'] = (int(m.group(1)), int(m.group(2)))
    t = data['time']
    info['final_time'] = t[-1]
    if abs(t[-1] - T_STOP) > 1e-6:
        problems.append(f'simulation stopped at {t[-1]} s, not {T_STOP} s')
    span = t[-1] - t[0]
    to, tz = data['weaBus.TDryBul'], data[P + 'TAir']
    mean_o, mean_z = integral(t, to) / span, integral(t, tz) / span
    info['outdoor_T_C'] = (min(to) - 273.15, mean_o - 273.15, max(to) - 273.15)
    info['zone_T_C'] = (min(tz) - 273.15, mean_z - 273.15, max(tz) - 273.15)
    if not (285.15 <= mean_o <= 289.15 and min(to) >= 263.15 and max(to) <= 313.15 and max(to) - min(to) >= 20.0):
        problems.append(f'outdoor temperature (min, mean, max) {info["outdoor_T_C"]} C is not a plausible San Francisco year')
    rad, conv = integral(t, data[P + 'intGainsRad.Q_flow']), integral(t, data[P + 'intGainsConv.Q_flow'])
    info['gains_rad_J'], info['gains_conv_J'] = rad, conv
    if abs(rad - GAINS_RAD) > GAIN_TOL * GAINS_RAD or abs(conv - GAINS_CONV) > GAIN_TOL * GAINS_CONV:
        problems.append(f'internal gains {rad:.6g} / {conv:.6g} J, expected {GAINS_RAD:.6g} / {GAINS_CONV:.6g} J from the table')

    def balance(name, stored, flow):
        e, scale = integral(t, flow), integral(t, [abs(x) for x in flow])
        info[name] = (stored, e)
        if abs(stored - e) > BALANCE_TOL * scale + 1.0:      # 1 J は丸めの床（流れが 0 のときの比較のため）
            problems.append(f'{name}: stored {stored:.6g} J vs integral {e:.6g} J (flow scale {scale:.3g} J)')

    tw, u = data[P + 'extWallRC.thermCapExt[1].T'], data[P + 'volAir.U']
    d_wall, d_air = C_WALL * (tw[-1] - tw[0]), u[-1] - u[0]
    balance('wall_energy_J', d_wall, data[P + 'extWallRC.thermCapExt[1].port.Q_flow'])
    balance('air_energy_J', d_air, data[P + 'volAir.heatPort.Q_flow'])
    inflow = [sum(v) for v in zip(*(data[P + k + '.Q_flow'] for k in PORTS))]
    balance('zone_energy_J', d_wall + d_air, inflow)
    out = {k: integral(t, data[P + k + '.Q_flow']) for k in ('extWall', 'window')}
    info['through_ports_J'] = out
    if not all(v < 0 for v in out.values()):
        problems.append(f'net heat does not leave through the exterior wall and window: {out}')
    if not mean_z > mean_o:
        problems.append(f'annual mean zone temperature {mean_z - 273.15:.2f} C is not above outdoor {mean_o - 273.15:.2f} C')
    if min(tz) < 273.15 or max(tz) > 373.15:
        problems.append(f'zone temperature {info["zone_T_C"]} C outside 0-100 C')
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
