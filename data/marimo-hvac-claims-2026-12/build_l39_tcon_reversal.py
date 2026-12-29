#!/usr/bin/env python3
"""S251（B-3 の監査）: 凝縮器の入口水温を上げたとき ElectricEIR の COP が範囲の中（12.78〜26.67 ℃）で上がる流量の割合を、冷水の出口温度ごとに記録する。

ページ L3-9 の「冷却水が冷たいほど COP が良い」が、範囲の中でも逆になる流量の範囲（0.15〜0.65）は、冷水の出口 8.89 ℃ の条件つきの値。
出口を変えると範囲が動く。src/Python/hvac/plant.py の関数だけを使う（omc・ネットワークは呼ばない）。

定義は data/hvac-bodies-audit-2026-12-h9/build_h9_records.py の tcon_rise と同じ: 1401 点の格子で、直前の点より COP が 1e-12 を超えて上がる点が 1 つでもあれば「逆転」。
- coarse_0.05: 流量 0.05〜1.0（0.05 刻み）。出口 7.22・8.89・10.0・12.78 ℃
- fine_0.01:   流量 0.01〜1.0（0.01 刻み）。出口 7.22・8.89・12.78 ℃
nan_points は、チラーがその流量を運べない（COP が nan になる）格子の点の数。

使い方: .venv/bin/python data/marimo-hvac-claims-2026-12/build_l39_tcon_reversal.py
"""
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'src/Python/hvac'))
import plant as PL      # noqa: E402

M0 = PL.EIR['m_eva_nom']
T_LO, T_HI, N = 12.78, 26.67, 1400


def row(grid, t_set, f):
    best, t_min, prev, rises, nans = 1e9, None, None, False, 0
    for i in range(N + 1):
        t = T_LO + i * (T_HI - T_LO) / N
        c = PL.eir_point(t, t_set, f * M0)['COP']
        if math.isnan(c):
            nans += 1
        else:
            if c < best:
                best, t_min = c, t
            if prev is not None and c > prev + 1e-12:
                rises = True
        prev = c
    end = PL.eir_point(T_HI, t_set, f * M0)['COP']
    return [grid, t_set, round(f, 2), rises, '' if t_min is None else round(t_min, 3), '' if t_min is None else round(best, 6), round(end, 6), nans]


def main():
    rows = []
    for t_set in (7.22, 8.89, 10.0, 12.78):
        rows += [row('coarse_0.05', t_set, k / 20) for k in range(1, 21)]
    for t_set in (7.22, 8.89, 12.78):
        rows += [row('fine_0.01', t_set, k / 100) for k in range(1, 101)]
    with open(HERE / 'l39_tcon_reversal.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['grid', 't_set_c', 'flow_fraction', 'reversal', 't_of_minimum_c', 'cop_minimum', 'cop_at_26.67', 'nan_points'])
        w.writerows(rows)


if __name__ == '__main__':
    main()
