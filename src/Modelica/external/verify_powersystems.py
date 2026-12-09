#!/usr/bin/env python3
"""PowerSystems.Examples.Introductory.Units（PowerSystems v2.0.0、OpenModelica 1.27.2）の 0.1 s の結果を、回路として言えることで確かめる（S111）。

使い方: python3 verify_powersystems.py <omc のログ> <結果のフォルダ（Units_res.csv がある）>
モデル: 三相の電圧源 408 V（50 Hz）が抵抗負荷 20 ohm につながる回路を 2 つ。上は SI（V_nom = 400 V、S_nom = 10 kVA）、下は同じ回路を pu（1.02 pu と 1.25 pu）で入力する。
基準は回路の式（オームの法則、P = V^2/R）から決めた。値は手元の試し運転（2026-12-09）を見てから、式で説明できる幅に置いた（閾値は下の定数。通らなければ緩めずに原因を調べる）:
1. checkModel が成功し、式の数と変数の数が等しい。シミュレーションが 0.1 s まで進む。
2. 有効電力 P = V^2/R = 408^2/20 = 8323.2 W と、電流 I = V/R = 20.4 A（SI の計測器）。ライブラリ自身の説明にも 8323.2 W がある。
3. 抵抗なので無効電力は 0、力率は 1。
4. pu と SI は同じ回路: P_pu * S_nom = P_SI、I_pu * I_base = I_SI（I_base = S_nom/V_nom = 25 A）、V_pu * V_nom = V_SI。
5. 瞬時値: 電流は電圧に比例（i = v/R）。電圧のベクトルは 50 Hz で回る（v1 = 408 cos(2 pi 50 t)、|v2| = 408 |sin(2 pi 50 t)|）。
"""
import csv
import math
import re
import sys
from pathlib import Path

V, R, V_NOM, S_NOM, F = 408.0, 20.0, 400.0, 10e3, 50.0
T_STOP = 0.1
REL = 1e-9                          # 代数方程式だけなので、丸めだけを許す
V_TOL = 1e-3                        # V（dassl の許容誤差 1e-6 に対する余裕。回転は解析式）
S = 'meter_SI.'
NEEDED = (['time'] + [S + n for n in ('p[1]', 'p[2]', 'v[1]', 'v[2]', 'i[1]', 'i[2]', 'v_norm', 'i_norm', 'cos_phi')]
          + ['meter_pu.' + n for n in ('p[1]', 'v_norm', 'i_norm', 'cos_phi')])


def load(folder):
    with (Path(folder) / 'Units_res.csv').open(newline='') as f:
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
    t = data['time']
    info['final_time'] = t[-1]
    if abs(t[-1] - T_STOP) > 1e-9:
        problems.append(f'simulation stopped at {t[-1]} s, not {T_STOP} s')
    p_expect, i_expect = V ** 2 / R, V / R
    i_base = S_NOM / V_NOM
    p_si, p_pu = data[S + 'p[1]'], data['meter_pu.p[1]']
    info['P_expected_W'], info['P_min_W'], info['P_max_W'] = p_expect, min(p_si), max(p_si)
    info['I_expected_A'], info['I_norm_min_A'], info['I_norm_max_A'] = i_expect, min(data[S + 'i_norm']), max(data[S + 'i_norm'])
    if max(rel(p, p_expect) for p in p_si) > REL:
        problems.append(f'active power {min(p_si)}-{max(p_si)} W, expected V^2/R = {p_expect} W')
    if max(rel(i, i_expect) for i in data[S + 'i_norm']) > REL:
        problems.append(f'current norm is not V/R = {i_expect} A')
    if max(abs(q) for q in data[S + 'p[2]']) > REL * p_expect:
        problems.append('reactive power is not zero for a resistive load')
    if min(data[S + 'cos_phi']) < 1 - REL or min(data['meter_pu.cos_phi']) < 1 - REL:
        problems.append('power factor is not 1')
    if max(rel(a * S_NOM, b) for a, b in zip(p_pu, p_si)) > REL:
        problems.append('P_pu * S_nom differs from P_SI')
    if max(rel(a * i_base, b) for a, b in zip(data['meter_pu.i_norm'], data[S + 'i_norm'])) > REL:
        problems.append('I_pu * I_base differs from I_SI')
    if max(rel(a * V_NOM, b) for a, b in zip(data['meter_pu.v_norm'], data[S + 'v_norm'])) > REL:
        problems.append('V_pu * V_nom differs from V_SI')
    v1, v2, i1, i2 = (data[S + k] for k in ('v[1]', 'v[2]', 'i[1]', 'i[2]'))
    if max(max(abs(a - b * R) for a, b in zip(v1, i1)), max(abs(a - b * R) for a, b in zip(v2, i2))) > V_TOL:
        problems.append('current is not proportional to voltage (i = v/R)')
    w = 2 * math.pi * F
    err1 = max(abs(a - V * math.cos(w * x)) for a, x in zip(v1, t))
    err2 = max(abs(abs(a) - V * abs(math.sin(w * x))) for a, x in zip(v2, t))
    info['rotation_error_V'] = max(err1, err2)
    if max(err1, err2) > V_TOL:
        problems.append(f'voltage vector does not rotate at {F} Hz (max error {max(err1, err2):.3g} V)')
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
