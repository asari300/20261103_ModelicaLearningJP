#!/usr/bin/env python3
"""solid-slab を OpenFOAM で解いた結果（最後の時刻の T）を解析解と、独立した 1 次元の有限体積モデルと比べる（S011）。

使い方: python3 check.py <ケースのフォルダ>
- 最後の時刻が 100 s なら過渡: 解析解（級数）との差 < 0.2 K、1 次元モデルとの差 < 0.01 K
- それより後なら定常とみなし、直線の解析解 T = 310 − 10 x との差 < 0.01 K
物性・格子・境界は README.md と同じ（k 200、ρ 2700、c 900、既定は 20 セル、x=0 で 310 K、x=1 で 300 K）。
セル数は第 2 引数で変えられる（S015 の収束の確認用）。1 次元モデルの刻みは system/controlDict の deltaT から読む。
"""
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Python' / 'openfoam'))
from field_adapter import number  # noqa: E402  nan・inf を読む所で止める（S033）

K, RHO, CP, N = 200.0, 2700.0, 900.0, 20
ALPHA = K / (RHO * CP)
T_HOT, T_COLD = 310.0, 300.0


def delta_t(case):
    try:
        text = (Path(case) / 'system/controlDict').read_text()
    except FileNotFoundError:
        return 1.0  # 教材のケースの既定
    m = re.search(r'^\s*deltaT\s+([0-9.eE+-]+)\s*;', text, re.M)
    return float(m.group(1)) if m else 1.0


def read_t(case, n=N):
    times = sorted((p for p in Path(case).iterdir() if p.is_dir() and re.fullmatch(r'[0-9.eE+-]+', p.name) and float(p.name) > 0),
                   key=lambda p: float(p.name))
    last = times[-1]
    text = (last / 'T').read_text()
    m = re.search(r'internalField\s+nonuniform\s+List<scalar>\s+(\d+)\s*\((.*?)\)', text, re.S)
    if not m or int(m.group(1)) != n:
        raise ValueError(f'{last}/T: expected nonuniform List<scalar> of {n}')
    return float(last.name), [number(v) for v in m.group(2).split()]


def exact(x, t):
    return T_HOT - 10 * x - sum(20 / (n * math.pi) * math.sin(n * math.pi * x) * math.exp(-ALPHA * (n * math.pi) ** 2 * t)
                                for n in range(1, 4000))


def fv_step(temp, dt, t_hot=T_HOT, t_cold=T_COLD):
    """陰的オイラー 1 ステップ、中心差分、固定値の面は半セルの距離（fvSchemes の Euler と Gauss linear corrected に対応）。"""
    n = len(temp)
    r = ALPHA * dt * n ** 2  # α Δt / Δx²
    a = [-r if i else 0.0 for i in range(n)]
    c = [-r if i < n - 1 else 0.0 for i in range(n)]
    b = [1 + (2 * r if i == 0 else r) + (2 * r if i == n - 1 else r) for i in range(n)]
    d = [temp[i] + (2 * r * t_hot if i == 0 else 0) + (2 * r * t_cold if i == n - 1 else 0) for i in range(n)]
    for i in range(1, n):
        m = a[i] / b[i - 1]
        b[i] -= m * c[i - 1]
        d[i] -= m * d[i - 1]
    out = [0.0] * n
    out[-1] = d[-1] / b[-1]
    for i in range(n - 2, -1, -1):
        out[i] = (d[i] - c[i] * out[i + 1]) / b[i]
    return out


def fv_1d(t_end, dt, n=N):
    temp = [T_COLD] * n
    for _ in range(round(t_end / dt)):
        temp = fv_step(temp, dt)
    return temp


def main(case, cells=N):
    t, foam = read_t(case, cells)
    xs = [(i + 0.5) / cells for i in range(cells)]
    if t == 100:
        analytic = max(abs(f - exact(x, t)) for f, x in zip(foam, xs))
        model = max(abs(f - m) for f, m in zip(foam, fv_1d(100, delta_t(case), cells)))
        print(f't={t:g} s max|T-analytic|={analytic:.4g} K max|T-fv1d|={model:.3g} K')
        return 0 if analytic < 0.2 and model < 0.01 else 1  # 0.2 K は 20 セル・刻み 1 s の離散化誤差（約 0.11 K）の余裕
    steady = max(abs(f - (T_HOT - 10 * x)) for f, x in zip(foam, xs))
    print(f't={t:g} s max|T-(310-10x)|={steady:.3g} K')
    return 0 if steady < 0.01 else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else N))
