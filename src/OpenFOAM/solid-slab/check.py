#!/usr/bin/env python3
"""solid-slab を OpenFOAM で解いた結果（最後の時刻の T）を解析解と、独立した 1 次元の有限体積モデルと比べる（S011）。

使い方: python3 check.py <ケースのフォルダ>
- 最後の時刻が 100 s なら過渡: 解析解（級数）との差 < 0.2 K、1 次元モデルとの差 < 0.01 K
- それより後なら定常とみなし、直線の解析解 T = 310 − 10 x との差 < 0.01 K
物性・格子・境界は README.md と同じ（k 200、ρ 2700、c 900、20 セル、x=0 で 310 K、x=1 で 300 K）。
"""
import math
import re
import sys
from pathlib import Path

K, RHO, CP, N = 200.0, 2700.0, 900.0, 20
ALPHA = K / (RHO * CP)
T_HOT, T_COLD = 310.0, 300.0


def read_t(case):
    times = sorted((p for p in Path(case).iterdir() if p.is_dir() and re.fullmatch(r'[0-9.eE+-]+', p.name) and float(p.name) > 0),
                   key=lambda p: float(p.name))
    last = times[-1]
    text = (last / 'T').read_text()
    m = re.search(r'internalField\s+nonuniform\s+List<scalar>\s+(\d+)\s*\((.*?)\)', text, re.S)
    if not m or int(m.group(1)) != N:
        raise ValueError(f'{last}/T: expected nonuniform List<scalar> of {N}')
    return float(last.name), [float(v) for v in m.group(2).split()]


def exact(x, t):
    return T_HOT - 10 * x - sum(20 / (n * math.pi) * math.sin(n * math.pi * x) * math.exp(-ALPHA * (n * math.pi) ** 2 * t)
                                for n in range(1, 4000))


def fv_1d(t_end, dt):
    """陰的オイラー、中心差分、固定値の面は半セルの距離（fvSchemes の Euler と Gauss linear corrected に対応）。"""
    r = ALPHA * dt * N ** 2  # α Δt / Δx²
    temp = [T_COLD] * N
    for _ in range(round(t_end / dt)):
        a = [-r if i else 0.0 for i in range(N)]
        c = [-r if i < N - 1 else 0.0 for i in range(N)]
        b = [1 + (2 * r if i == 0 else r) + (2 * r if i == N - 1 else r) for i in range(N)]
        d = [temp[i] + (2 * r * T_HOT if i == 0 else 0) + (2 * r * T_COLD if i == N - 1 else 0) for i in range(N)]
        for i in range(1, N):
            m = a[i] / b[i - 1]
            b[i] -= m * c[i - 1]
            d[i] -= m * d[i - 1]
        temp[-1] = d[-1] / b[-1]
        for i in range(N - 2, -1, -1):
            temp[i] = (d[i] - c[i] * temp[i + 1]) / b[i]
    return temp


def main(case):
    t, foam = read_t(case)
    xs = [(i + 0.5) / N for i in range(N)]
    if t == 100:
        analytic = max(abs(f - exact(x, t)) for f, x in zip(foam, xs))
        model = max(abs(f - m) for f, m in zip(foam, fv_1d(100, 1.0)))
        print(f't={t:g} s max|T-analytic|={analytic:.4g} K max|T-fv1d|={model:.3g} K')
        return 0 if analytic < 0.2 and model < 0.01 else 1
    steady = max(abs(f - (T_HOT - 10 * x)) for f, x in zip(foam, xs))
    print(f't={t:g} s max|T-(310-10x)|={steady:.3g} K')
    return 0 if steady < 0.01 else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
