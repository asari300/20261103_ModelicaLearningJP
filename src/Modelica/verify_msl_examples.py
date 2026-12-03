#!/usr/bin/env python3
"""MSL 4.1.0 の Examples 3 つ（src/Modelica/msl-examples.mos の結果）を、物理で照合する（S108）。

使い方: python3 verify_msl_examples.py <omc のログ> <結果のフォルダ>
- ログに checkModel の成功が 3 件あり、式と変数の数が本文（07 章）の数と同じ
- TwoMasses: 熱容量 x 温度の和が一定、温度は時定数 0.75 s の解析解、単調で 2 つの温度が交わらない
- Oscillator: 共鳴で押した質点の変位が、減衰なし・ありの解析解と合い、減衰つきの方が小さい。ダンパの損失は 0 以上
- Resistor: 損失電力 = v*i = 熱の出（導体も環境も同じ）、熱ポートの温度 = 環境 + P/G、抵抗は温度係数どおり、ピーク電力は 2 次式の解
"""
import csv
import math
import re
import sys
from pathlib import Path

COUNTS = {'Modelica.Thermal.HeatTransfer.Examples.TwoMasses': 20,
          'Modelica.Mechanics.Translational.Examples.Oscillator': 50,
          'Modelica.Electrical.Analog.Examples.Resistor': 28}


def load(folder, model):
    with (Path(folder) / f'{model}_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    return {k: [float(r[k]) for r in rows] for k in rows[0]}


def worst(problems, label, err, tol, unit):
    print(f'{label}: max diff = {err:.3g} {unit} (許容 {tol:g})')
    if not err <= tol:
        problems.append(f'{label} off by {err:.3g} {unit}')


def check_two_masses(folder, problems):
    d = load(folder, 'TwoMasses')
    c, g, t1, t2 = 15.0, 10.0, 373.15, 273.15           # TwoMasses.mo の宣言
    final, tau = (t1 + t2) / 2, 1 / (g * (2 / c))     # C が等しいので平均、時定数 C/(2G)
    energy = max(abs(c * a + c * b - c * (t1 + t2)) for a, b in zip(d['mass1.T'], d['mass2.T']))
    worst(problems, 'TwoMasses: 熱容量 x 温度の和の変化', energy, 1e-6, 'J')
    err = max(max(abs(a - (final + (t1 - final) * math.exp(-t / tau))), abs(b - (final + (t2 - final) * math.exp(-t / tau))))
              for t, a, b in zip(d['time'], d['mass1.T'], d['mass2.T']))
    worst(problems, 'TwoMasses: 解析解との差', err, 5e-3, 'K')
    pairs = list(zip(d['mass1.T'], d['mass1.T'][1:], d['mass2.T'], d['mass2.T'][1:]))
    mono = all(a1 <= a0 + 1e-9 and b1 >= b0 - 1e-9 for a0, a1, b0, b1 in pairs)
    ordered = all(a >= b - 1e-9 for a, b in zip(d['mass1.T'], d['mass2.T'])) and min(d['mass2.T']) >= t2 - 1e-9 and max(d['mass1.T']) <= t1 + 1e-9
    print(f'TwoMasses: 単調 {mono}、交わらず初期値の範囲内 {ordered}')
    if not (mono and ordered):
        problems.append('TwoMasses temperatures are not monotone or cross')


def check_oscillator(folder, problems):
    d = load(folder, 'Oscillator')
    m, c, damp = 1.0, 1e4, 10.0                          # Oscillator.mo の宣言（力の振幅 1 N、f=15.9155 Hz は共鳴）
    w = math.sqrt(c / m)
    sigma = damp / (2 * m)
    wd = math.sqrt(w * w - sigma * sigma)
    free = lambda t: -t * math.cos(w * t) / (2 * m * w) + math.sin(w * t) / (2 * m * w * w)
    forced = lambda t: -math.cos(w * t) / (damp * w) + math.exp(-sigma * t) * (math.cos(wd * t) / (damp * w) + sigma / wd * math.sin(wd * t) / (damp * w))
    x1, x2 = [s + 0.5 for s in d['mass1.s']], [s + 0.5 for s in d['mass2.s']]     # つり合いの位置は s=-0.5
    worst(problems, 'Oscillator: 減衰なし mass1 の解析解との差', max(abs(x - free(t)) for t, x in zip(d['time'], x1)), 5e-5, 'm')
    worst(problems, 'Oscillator: 減衰つき mass2 の解析解との差', max(abs(x - forced(t)) for t, x in zip(d['time'], x2)), 5e-5, 'm')
    a1, a2 = max(map(abs, x1)), max(map(abs, x2))
    print(f'Oscillator: 最大振幅 減衰なし {a1:.3g} m、減衰つき {a2:.3g} m、ダンパの損失の最小 {min(d["damper1.lossPower"]):.3g} W')
    if not a2 < a1:
        problems.append('Oscillator damped amplitude is not smaller than undamped')
    if min(d['damper1.lossPower']) < -1e-9:
        problems.append('Oscillator damper loss power is negative')


def check_resistor(folder, problems):
    d = load(folder, 'Resistor')
    r0, alpha, t_ref, g, t_env = 100.0, 1e-3, 293.15, 50.0, 293.15      # Resistor.mo の宣言（20 degC = 293.15 K）
    p = d['resistor.LossPower']
    worst(problems, 'Resistor: 損失電力と v*i の差', max(abs(a - v * i) for a, v, i in zip(p, d['resistor.v'], d['resistor.i'])), 1e-6, 'W')
    worst(problems, 'Resistor: 導体を通る熱と損失電力の差', max(abs(a - b) for a, b in zip(p, d['thermalConductor.Q_flow'])), 1e-6, 'W')
    worst(problems, 'Resistor: 環境へ出る熱と損失電力の差', max(abs(a - b) for a, b in zip(p, d['fixedTemperature.port.Q_flow'])), 1e-6, 'W')
    worst(problems, 'Resistor: 熱ポートの温度と 293.15 + P/G の差', max(abs(t - (t_env + a / g)) for t, a in zip(d['resistor.T_heatPort'], p)), 1e-6, 'K')
    worst(problems, 'Resistor: 抵抗と R0(1+alpha dT) の差', max(abs(r - r0 * (1 + alpha * (t - t_ref))) for r, t in zip(d['resistor.R_actual'], d['resistor.T_heatPort'])), 1e-6, 'ohm')
    # 電圧のピーク 220 V で P = V^2/R、R = R0 (1 + alpha P/G)。整理すると k P^2 + P - V^2/R0 = 0（k = alpha/G）
    k, v2 = alpha / g, 220.0 ** 2 / r0
    peak = (-1 + math.sqrt(1 + 4 * k * v2)) / (2 * k)
    worst(problems, f'Resistor: ピーク電力と解 {peak:.4f} W の差', abs(max(p) - peak), 0.1, 'W')


def check(log_text, folder):
    """問題の一覧を返す（空なら合格）。"""
    problems = []
    ok = log_text.count('completed successfully')
    if ok < len(COUNTS):
        problems.append(f'checkModel succeeded {ok}/{len(COUNTS)}')
    for name, n in COUNTS.items():
        m = re.search(re.escape(name) + r' has (\d+) equation\(s\) and (\d+) variable\(s\)', log_text)
        got = (int(m.group(1)), int(m.group(2))) if m else None
        print(f'{name.rsplit(".", 1)[1]}: 式と変数 {got}')
        if got != (n, n):
            problems.append(f'{name} has {got} equations and variables, expected ({n}, {n})')
    check_two_masses(folder, problems)
    check_oscillator(folder, problems)
    check_resistor(folder, problems)
    return problems


def main(log_path, folder):
    problems = check(Path(log_path).read_text(), folder)
    for p in problems:
        print('FAIL:', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
