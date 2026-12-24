#!/usr/bin/env python3
"""S207: 掘り下げ資料 optimization の L1 ページに S202 が入れた直しを、別の条件で確かめた記録。標準ライブラリだけ。omc は呼ばない。

使い方（リポジトリ直下）: python3 src/Python/optimization/l1_fix_audit_o.py
結果は data/deep-dive-l1-fix-audit-2026-12/ の CSV に書く（S202 の data/deep-dive-bodies-2026-12-o1/ は上書きしない）。

P  L1-1:  cos(2π m u) の平均を 4×4 の中点格子と 16 点の LHS で。周期が格子の間隔と合うとき格子は厳密、合わないと LHS より悪い
H  L1-5:  fd-BFGS の反復を、許容誤差と h を細かく変えて数える（ページは h = 1e-4 と 1e-6 の端だけ 12 反復と書いた）
W  L1-7:  罰則法の超過を、重み w を連続に取って（黄金分割）μ ごとに測る。格子の細かさ別の結果も
D  L1-13: ダービン・ワトソン d と r1 の関係（d − 2(1 − r1) の平均）と、境界を揃えたときの警告の割合
S  L1-12: BFGS の失敗 3 点と、素のガウス・ニュートン法がそこで成功すること（49 通り）
"""
import csv
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe  # noqa: E402
import gradient as gr  # noqa: E402
import horizon as hz  # noqa: E402
import pareto as pa  # noqa: E402
import startstop as ss  # noqa: E402
import validate as va  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/deep-dive-l1-fix-audit-2026-12'


def periodic_rows(seeds=200):
    rows = []
    for m in (1.0, 2.0, 3.0, 3.3, 4.0, 6.0, 8.0):
        f = lambda u, m=m: math.cos(2 * math.pi * m * u[0])
        true = 0.0 if m == int(m) else math.sin(2 * math.pi * m) / (2 * math.pi * m)
        grid = abs(sum(f(u) for u in doe.midpoint_grid(4)) / 16.0 - true)
        errs = [sum(f(u) for u in doe.latin_hypercube(16, 2, random.Random(5000 + k))) / 16.0 - true for k in range(seeds)]
        rows.append({'m': m, 'grid_abs_error': grid, 'lhs_rmse': math.sqrt(sum(e * e for e in errs) / seeds)})
    return rows


H_VALUES = (1e-4, 3e-5, 1e-5, 3e-6, 1e-6, 1e-7, 1e-8)


def fd_rows():
    ts, y = gr.data()
    rows = []
    for tol in (None, 1e-3, 1e-5):
        for h in H_VALUES:
            r = gr.fd_bfgs(ts, y, tol, h)
            rows.append({'tolerance': 'closed' if tol is None else tol, 'h': h, 'iterations': r['iterations']})
    return rows


def _cost_dev(w):
    r = hz.run_gradient(1, pa.R_ROOM, w)
    return pa.cap.PRICE * r['energy'], r['dev']


def _golden(obj, lo, hi, steps=60):
    phi = (math.sqrt(5) - 1) / 2
    c1, c2 = hi - phi * (hi - lo), lo + phi * (hi - lo)
    f1, f2 = obj(c1), obj(c2)
    for _ in range(steps):
        if f1 < f2:
            hi, c2, f2 = c2, c1, f1
            c1 = hi - phi * (hi - lo)
            f1 = obj(c1)
        else:
            lo, c1, f1 = c1, c2, f2
            c2 = lo + phi * (hi - lo)
            f2 = obj(c2)
    return (lo + hi) / 2


def penalty_rows(mus=(0.3, 3.0, 10.0, 100.0, 1000.0)):
    rows = []
    for mu in mus:
        value = lambda w: (lambda c, d: c + mu * max(0.0, d - pa.LIMIT) ** 2)(*_cost_dev(w))
        w = math.exp(_golden(lambda lw: value(math.exp(lw)), math.log(0.01), math.log(1.0)))
        row = {'mu': mu, 'continuous_w': w, 'continuous_excess': max(0.0, _cost_dev(w)[1] - pa.LIMIT)}
        for name, n, w_lo, w_hi in (('grid61_0.05_0.2', 61, 0.05, 0.2), ('grid61_0.01_1', 61, 0.01, 1.0)):
            best = min(((value(ww), ww) for ww in (w_lo * (w_hi / w_lo) ** (i / (n - 1)) for i in range(n))))
            row[name + '_excess'] = max(0.0, _cost_dev(best[1])[1] - pa.LIMIT)
        rows.append(row)
    return rows


def dw_rows():
    rows = []
    for lag in (300.0, 600.0):
        sample = []
        for seed0 in (va.SEED0, 90000):
            sample += va.study(lag, seed0=seed0)['rows']
        n = len(sample)
        offset = [r['dw'] - 2 * (1 - r['r1']) for r in sample]
        rate = lambda pred: sum(1 for r in sample if pred(r)) / n
        rows.append({
            'lag_s': lag, 'n': n, 'dw_minus_2_1_minus_r1_mean': statistics.fmean(offset),
            'dw_below_1.5': rate(lambda r: r['dw'] < 1.5), 'r1_above_0.25': rate(lambda r: r['r1'] > 0.25),
            'r1_above_0.21': rate(lambda r: r['r1'] > 0.21),
            'agree_r1_0.25': rate(lambda r: (r['r1'] > 0.25) == (r['dw'] < 1.5)),
            'agree_r1_0.21': rate(lambda r: (r['r1'] > 0.21) == (r['dw'] < 1.5))})
    return rows


def start_rows():
    ts, y = gr.data()
    res = ss.start_study(ts, y)
    return [{'method': m, 'failed_starts_G_C': ' '.join(f'({g:g},{c:g})' for g, c in sorted(v['fail']))} for m, v in res.items()]


def write_csv(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()})


def main():
    write_csv('periodic_grid.csv', periodic_rows())
    write_csv('fd_bfgs_h_sweep.csv', fd_rows())
    write_csv('penalty_continuous.csv', penalty_rows())
    write_csv('dw_vs_r1.csv', dw_rows())
    write_csv('start_failures.csv', start_rows())


if __name__ == '__main__':
    main()
