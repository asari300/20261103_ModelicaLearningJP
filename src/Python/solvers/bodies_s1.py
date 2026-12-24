#!/usr/bin/env python3
"""S201: 掘り下げ資料 solvers の L1 ページの本文の説明を確かめた対照実験。標準ライブラリだけ。omc は呼ばない（omc は refresh_bodies_s1.py）。

使い方（リポジトリ直下）: python3 src/Python/solvers/bodies_s1.py
結果は data/deep-dive-bodies-2026-12-s1/ の CSV に書く。試験 tests/test_deep_dive_bodies_s1.py が CSV を読み、速い関数は計算し直す。

W  L1-4: 目標の誤差ごとの f の評価回数（Euler・Heun・RK4。ページの刻みのリスト 0.5 から半分ずつ）
D  L1-6: y' = -y（減衰）と y' = y（増加）の、走る長さに対する終わりの相対誤差（rtol だけを効かせる atol 極小）。atol を 0 にした実行を含む
K  L1-10: ティック付きの可変刻み DP45 の試行の数を、制御器のゲインと Ts を変えて比べる。5 s ごとの区間の試行の数
E  L1-11: Euler–Maruyama の強収束の傾き。乗法雑音（ページの例の型）と加法雑音（雑音の係数が定数）
B  L1-11: 線の方法の後退 Euler の最大誤差を、時間の歩数 10 と 100 で比べる
"""
import csv
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import beyond_ode as bo  # noqa: E402
import clocked as ck  # noqa: E402
import control as ct  # noqa: E402
import experiments as ex  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/deep-dive-bodies-2026-12-s1'
TARGETS = (0.1, 0.03, 0.01, 1e-3)
RUNS = (5.0, 10.0, 20.0, 40.0, 80.0)
ATOLS = (1e-6, 1e-9, 1e-12, 1e-15, 0.0)
KPS = (1.0, 4.0)
TICKS = (None, 1.0, 0.5, 0.25, 0.1)
EM_LEVELS = (4, 8, 16, 32, 64)
EM_FINE, EM_PATHS, EM_SEEDS = 1024, 200, 10
EM_MU, EM_SIGMA = -1.0, 0.5


def work_by_target():
    rows = []
    for target in TARGETS:
        for m in ex.METHODS:
            dt, evals = ex.evaluations_for(m, target)
            rows.append({'target_V': target, 'method': m.name, 'dt_s': dt, 'f_evaluations': evals})
    return rows


def decay_growth():
    rows = []
    for run in RUNS:
        steps_d, _, _, rel_d = ct.decay(0.0, 1e-6, run)
        steps_g, _, rel_g = ct.growth(1e-6, run)
        rows.append({'run_s': run, 'decay_steps': steps_d, 'decay_rel_over_rtol': rel_d / 1e-6,
                     'growth_steps': steps_g, 'growth_rel_over_rtol': rel_g})
    return rows


def atol_scan():
    rows = []
    for atol in ATOLS:
        steps, y, exact, rel = ct.decay(atol)
        rows.append({'atol': atol, 'steps': steps, 'y_end': y, 'exact': exact, 'rel_error': rel, 'rel_over_rtol': rel / 1e-6})
    return rows


def clock_steps():
    rows = []
    for kp in KPS:
        for ts in TICKS:
            r = ck.adaptive_run(ts, kp=kp)
            blocks, prev = [], 0
            for end in (5.0, 10.0, 15.0, 20.0):
                n = ck.adaptive_run(ts, t_end=end, kp=kp)['steps']
                blocks.append(n - prev)
                prev = n
            rows.append({'kp': kp, 'Ts_s': 'continuous' if ts is None else ts, 'attempts': r['steps'], 'evaluations': r['evaluations'],
                         'attempts_per_5s': ' '.join(map(str, blocks)),
                         'loop_eigenvalue_modulus': round(math.sqrt(kp), 3) if ts is None else 1.0,
                         'spectral_radius': '' if ts is None else round(ck.radius(ts, kp), 4)})
    return rows


def em_slopes(additive, seeds=EM_SEEDS, paths=EM_PATHS, fine=EM_FINE, levels=EM_LEVELS):
    """Per seed: strong errors mean |X_T - X^h_T| at `levels` and the log2 slopes.  Same Brownian increments for all levels (the finest sums).
    Exact: multiplicative dX = mu X dt + sigma X dW -> exp((mu - sigma^2/2) T + sigma W_T); additive dX = mu X dt + sigma dW -> e^{mu T} + sigma * int e^{mu (T-s)} dW
    (the integral by midpoint weights on the finest grid; its error is far below the errors of the levels)."""
    T = 1.0
    out = []
    for seed in range(seeds):
        rng = random.Random(20261300 + seed)
        dt = T / fine
        err = {n: 0.0 for n in levels}
        for _ in range(paths):
            dw = [math.sqrt(dt) * z for z in bo.normals(rng, fine)]
            if additive:
                exact = math.exp(EM_MU * T) + EM_SIGMA * sum(math.exp(EM_MU * (T - (j + 0.5) * dt)) * dw[j] for j in range(fine))
            else:
                exact = math.exp((EM_MU - EM_SIGMA ** 2 / 2) * T + EM_SIGMA * sum(dw))
            for n in levels:
                k, h, x = fine // n, T / n, 1.0
                for i in range(n):
                    s = sum(dw[i * k:(i + 1) * k])
                    x += EM_MU * x * h + (EM_SIGMA * s if additive else EM_SIGMA * x * s)
                err[n] += abs(exact - x)
        errs = {n: e / paths for n, e in err.items()}
        out.append((errs, [math.log2(errs[a] / errs[b]) for a, b in zip(levels, levels[1:])]))
    return out


def em_rows():
    rows = []
    for additive in (False, True):
        res = em_slopes(additive)
        for j, (a, b) in enumerate(zip(EM_LEVELS, EM_LEVELS[1:])):
            s = [r[1][j] for r in res]
            rows.append({'noise': 'additive' if additive else 'multiplicative', 'N_from': a, 'N_to': b, 'seeds': len(s), 'paths': EM_PATHS,
                         'slope_mean': sum(s) / len(s), 'slope_min': min(s), 'slope_max': max(s)})
    return rows


def backward_euler_steps():
    rows = []
    for m in (10, 20, 40):
        e10, _ = bo.backward_euler_heat(m, 10, bo.T_HEAT)
        e100, _ = bo.backward_euler_heat(m, 100, bo.T_HEAT)
        rows.append({'m': m, 'be_error_10_steps': e10, 'be_error_100_steps': e100, 'ratio': e10 / e100})
    return rows


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()})


def main():
    write('work_by_target.csv', work_by_target())
    write('decay_growth.csv', decay_growth())
    write('atol_scan.csv', atol_scan())
    write('clock_steps.csv', clock_steps())
    write('em_additive.csv', em_rows())
    write('be_time_steps.csv', backward_euler_steps())


if __name__ == '__main__':
    sys.exit(main())
