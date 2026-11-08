#!/usr/bin/env python3
"""solid-slab の 100 s の結果を、格子と刻みを変えた複製どうしで比べ、収束の次数を確かめる（S015）。

使い方:
  python3 convergence.py --spatial CASE_N20 CASE_N40 CASE_N80 [--temporal CASE_dt1 CASE_dt0.5 CASE_dt0.25 ...]

- 空間（刻みは小さく固定、セル数 2 倍ずつ）: 解析解との最大誤差の比 e(N)/e(2N) が 2 次の 4 に近いこと（3.7〜4.3）。
- 時間（セル数は固定、刻み 1/2 ずつ）: 陰的オイラー（1 次）。隣り合う刻みの解の最大差 d(Δt)/d(Δt/2) が 2 に近いこと（1.9〜2.1）。
  解析解との誤差は空間の誤差を含んで比が 2 にならないため、解どうしの差（自己収束）で見る。
セル数は T ファイルの要素数、刻みは system/controlDict の deltaT から読む。全部の複製の最後の時刻が 100 s であること。
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402

SPATIAL_RANGE = (3.7, 4.3)
TEMPORAL_RANGE = (1.9, 2.1)


def ratio(a, b):
    return a / b if b else float('inf')


def load(case):
    case = Path(case)
    # セル数は T の要素数から数える（check.read_t は個数を引数で受けるので、まず数える）
    last = sorted((p for p in case.iterdir() if p.is_dir() and p.name.replace('.', '').isdigit() and float(p.name) > 0), key=lambda p: float(p.name))[-1]
    n = int(re.search(r'internalField\s+nonuniform\s+List<scalar>\s+(\d+)', (last / 'T').read_text()).group(1))
    t, values = check.read_t(case, n)
    if t != 100:
        raise ValueError(f'{case}: last time is {t:g} s, expected 100 s')
    return n, check.delta_t(case), values


def spatial(cases):
    rows = []
    for case in cases:
        n, dt, values = load(case)
        err = max(abs(v - check.exact((i + 0.5) / n, 100.0)) for i, v in enumerate(values))
        rows.append((n, dt, err))
    ratios = [ratio(rows[i][2], rows[i + 1][2]) for i in range(len(rows) - 1)]
    ok = all(rows[i + 1][0] == 2 * rows[i][0] for i in range(len(rows) - 1)) and all(SPATIAL_RANGE[0] <= r <= SPATIAL_RANGE[1] for r in ratios)
    for n, dt, err in rows:
        print(f'spatial N={n} dt={dt:g}: max|T-analytic|={err:.5g} K')
    print('spatial ratios e(N)/e(2N): ' + ', '.join(f'{r:.3f}' for r in ratios) + f' (expected {SPATIAL_RANGE[0]}-{SPATIAL_RANGE[1]}, 2nd order -> 4)')
    return ok


def temporal(cases):
    runs = [load(case) for case in cases]
    ok = len({n for n, _, _ in runs}) == 1 and all(abs(runs[i][1] / runs[i + 1][1] - 2) < 1e-9 for i in range(len(runs) - 1))
    diffs = [max(abs(a - b) for a, b in zip(runs[i][2], runs[i + 1][2])) for i in range(len(runs) - 1)]
    ratios = [ratio(diffs[i], diffs[i + 1]) for i in range(len(diffs) - 1)]
    for i, d in enumerate(diffs):
        print(f'temporal N={runs[0][0]} dt {runs[i][1]:g} -> {runs[i + 1][1]:g}: max|T_dt - T_dt/2|={d:.5g} K')
    print('temporal ratios d(dt)/d(dt/2): ' + ', '.join(f'{r:.3f}' for r in ratios) + f' (expected {TEMPORAL_RANGE[0]}-{TEMPORAL_RANGE[1]}, 1st order -> 2)')
    return ok and all(TEMPORAL_RANGE[0] <= r <= TEMPORAL_RANGE[1] for r in ratios)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--spatial', nargs='+', default=[], metavar='CASE')
    parser.add_argument('--temporal', nargs='+', default=[], metavar='CASE')
    args = parser.parse_args(argv)
    if len(args.spatial) < 3 and len(args.temporal) < 3:
        parser.error('give at least 3 cases for --spatial or --temporal')
    results = []
    if args.spatial:
        results.append(spatial(args.spatial))
    if args.temporal:
        results.append(temporal(args.temporal))
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
