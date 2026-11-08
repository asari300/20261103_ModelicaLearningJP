#!/usr/bin/env python3
"""Buildings.Examples.SimpleHouse（Buildings v12.1.0、OpenModelica 1.27.2）の 1 日の結果を、物理として言えることで確かめる（S025）。

使い方: python3 verify_buildings.py <omc のログ> <結果のフォルダ（SimpleHouse_res.csv がある）>
基準は結果を見る前に、モデルの構造から決めた（閾値は下の定数。通らなければ緩めずに原因を調べる）:
1. checkModel が成功し、結果の CSV がある。
2. 室温（senTemZonAir.T）は 15〜25 ℃ に収まる。壁の熱容量が 5e7 J/K と大きく、初期は 20 ℃、暖房のヒステリシスは 20〜22 ℃ なので、
   1 日では大きくは動かない。zon.T と同じ値。
3. 外気温（weaBus.TDryBul）が Chicago の 1 月 1 日として妥当（−35〜+10 ℃）で、1 日の間に 1 K 以上動く（気象ファイルが読めている）。
4. 暖房（heaWat.u は 0 か 1）: 室温が上の閾値（22 ℃）を MARGIN 以上超えているときは止まり、下の閾値（20 ℃）を MARGIN 以上下回っているときは動く。
   放熱器が部屋に出した熱は負にならない。**符号の約束**: Buildings の放熱器の Q_flow は「出した熱の符号を反転」したもの
   （暖房中は rad.Q_flow = −700 W = −Q_flow_nominal）。最初の CI の run（42465933711）で、基準を決めたときの私の想定（Q_flow が正）が
   逆だと分かり、出した熱 = −rad.Q_flow に直した。直したのは符号の解釈だけで、閾値は変えていない。
5. ダンパ vavDam.y は 0.25（yMin）〜 1。
6. 壁の熱容量のエネルギー収支: C ΔT_wall = ∫ walCap.port.Q_flow dt と、各部品の熱流（conRes・walRes・win と、放射分 −rad.QRad_flow）の和 ∫ が、
   出力の間隔（60 s）の台形則の誤差の範囲（流れた量の 2 %）で一致する。
7. 放熱器が出した熱 −∫ rad.Q_flow dt と、水の加熱器が入れた熱 ∫ heaWat.Q_flow dt が 10 % 以内で一致する（水の回路の蓄熱は小さい）。
"""
import csv
import sys
from pathlib import Path

C_WALL = 10 * 100 * 0.05 * 1000 * 1000   # J/K（SimpleHouse の walCap.C）
MARGIN = 0.3                              # K
T_ZONE = (288.15, 298.15)
T_OUT = (238.15, 283.15)
BALANCE_TOL = 0.02
HEATER_TOL = 0.10
NEEDED = ['time', 'senTemZonAir.T', 'zon.T', 'walCap.T', 'walCap.port.Q_flow', 'weaBus.TDryBul', 'heaWat.u', 'heaWat.Q_flow',
          'rad.Q_flow', 'rad.QRad_flow', 'rad.QCon_flow', 'vavDam.y', 'win.Q_flow', 'walRes.Q_flow', 'conRes.Q_flow']


def load(folder):
    with (Path(folder) / 'SimpleHouse_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    missing = [k for k in NEEDED if k not in rows[0]]
    if missing:
        raise KeyError(f'missing columns: {missing}; have {list(rows[0])[:40]}')
    return {k: [float(r[k]) for r in rows] for k in NEEDED}


def integral(t, y):
    return sum(0.5 * (y[i] + y[i + 1]) * (t[i + 1] - t[i]) for i in range(len(t) - 1))


def check(log_text, data):
    problems, info = [], {}
    if log_text.count('completed successfully') < 1:
        problems.append('checkModel did not complete successfully')
    t = data['time']
    tz = data['senTemZonAir.T']
    info['zone_T_C'] = (min(tz) - 273.15, max(tz) - 273.15)
    if not (T_ZONE[0] <= min(tz) and max(tz) <= T_ZONE[1]):
        problems.append(f'zone temperature {info["zone_T_C"]} C outside 15-25 C')
    if max(abs(a - b) for a, b in zip(tz, data['zon.T'])) > 1e-6:
        problems.append('senTemZonAir.T differs from zon.T')
    to = data['weaBus.TDryBul']
    info['outdoor_T_C'] = (min(to) - 273.15, max(to) - 273.15)
    if not (T_OUT[0] <= min(to) and max(to) <= T_OUT[1]) or max(to) - min(to) < 1.0:
        problems.append(f'outdoor temperature {info["outdoor_T_C"]} C not a plausible Chicago January day')
    hu = data['heaWat.u']
    on_hot = [i for i, (u, T) in enumerate(zip(hu, tz)) if u > 0.5 and T > 295.15 + MARGIN]
    off_cold = [i for i, (u, T) in enumerate(zip(hu, tz)) if u < 0.5 and T < 293.15 - MARGIN]
    info['heater_on_fraction'] = sum(1 for u in hu if u > 0.5) / len(hu)
    info['heater_switches'] = sum(1 for a, b in zip(hu, hu[1:]) if (a > 0.5) != (b > 0.5))
    if any(u not in (0.0, 1.0) for u in hu) or on_hot or off_cold:
        problems.append(f'heater state inconsistent with the hysteresis: on above 22 C at {len(on_hot)} samples, off below 20 C at {len(off_cold)} samples')
    delivered = [-q for q in data['rad.Q_flow']]   # 部屋へ出した熱（W）。Q_flow は符号が反対
    if min(delivered) < -1.0:
        problems.append(f'radiator delivers negative heat ({min(delivered):.3g} W)')
    if not (0.25 - 1e-9 <= min(data['vavDam.y']) and max(data['vavDam.y']) <= 1 + 1e-9):
        problems.append('damper position outside 0.25-1')
    port = data['walCap.port.Q_flow']
    stored = C_WALL * (data['walCap.T'][-1] - data['walCap.T'][0])
    via_port = integral(t, port)
    parts = [a + b + c + d for a, b, c, d in zip(data['conRes.Q_flow'], data['walRes.Q_flow'], data['win.Q_flow'], [-q for q in data['rad.QRad_flow']])]
    via_parts = integral(t, parts)
    scale = integral(t, [abs(x) for x in port]) or 1.0
    info['wall_stored_J'], info['wall_via_port_J'], info['wall_via_parts_J'] = stored, via_port, via_parts
    if abs(stored - via_port) > BALANCE_TOL * scale:
        problems.append(f'wall energy: C dT = {stored:.4g} J but integral of walCap.port.Q_flow = {via_port:.4g} J (scale {scale:.3g})')
    if abs(via_parts - via_port) > BALANCE_TOL * scale:
        problems.append(f'wall energy: sum of component flows {via_parts:.4g} J vs port {via_port:.4g} J (scale {scale:.3g})')
    e_rad, e_heater = integral(t, delivered), integral(t, data['heaWat.Q_flow'])
    info['radiator_J'], info['heater_J'] = e_rad, e_heater
    if e_heater and abs(e_rad - e_heater) > HEATER_TOL * abs(e_heater):
        problems.append(f'radiator heat {e_rad:.4g} J vs heater input {e_heater:.4g} J differ by more than {HEATER_TOL:.0%}')
    return problems, info


def main(log_path, folder):
    data = load(folder)
    problems, info = check(Path(log_path).read_text(), data)
    for k, v in info.items():
        print(f'{k}: {v}')
    for p in problems:
        print('FAIL:', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
