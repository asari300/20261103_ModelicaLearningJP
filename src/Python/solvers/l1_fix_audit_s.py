#!/usr/bin/env python3
"""S207: 掘り下げ資料 solvers の L1 ページに S201 が入れた直しを、別の実装・別の条件で確かめた記録。標準ライブラリだけ。omc は呼ばない。

使い方（リポジトリ直下）: python3 src/Python/solvers/l1_fix_audit_s.py
結果は data/deep-dive-l1-fix-audit-2026-12/ の CSV に書く（S201 の data/deep-dive-bodies-2026-12-s1/ は上書きしない）。

C  L1-10: ティック付きの試行の数と連続の試行の数を、走る長さ・rtol・Ts を変えて比べる（書き手の clocked.adaptive_run を別の条件で）
W  L1-4:  目標の誤差ごとの最小の f 評価回数。歩数を 1 から数え上げる（ページの表のような「半分ずつの刻み」ではない）
A  L1-6:  スカラーの Dormand–Prince 5(4)（この監査の自前の実装）で、atol の大きさと終わりの相対誤差
"""
import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clocked as ck  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/deep-dive-l1-fix-audit-2026-12'

# ---- スカラーの DP45（係数は Dormand–Prince の表。rk.py とは別に書いた） ----
_C = [0, 1 / 5, 3 / 10, 4 / 5, 8 / 9, 1, 1]
_A = [[], [1 / 5], [3 / 40, 9 / 40], [44 / 45, -56 / 15, 32 / 9], [19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729],
      [9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656], [35 / 384, 0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84]]
_B5 = [35 / 384, 0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84, 0]
_B4 = [5179 / 57600, 0, 7571 / 16695, 393 / 640, -92097 / 339200, 187 / 2100, 1 / 40]


def dp45(f, y0, t_end, rtol, atol, h0=0.01):
    """可変刻み DP45。(終わりの y, 試行の数) を返す。"""
    t, y, h, attempts, rejected = 0.0, y0, h0, 0, False
    k1 = f(t, y)
    while t < t_end - 1e-12:
        use = min(h, t_end - t)
        k = [k1]
        for i in range(1, 7):
            k.append(f(t + _C[i] * use, y + use * sum(_A[i][j] * k[j] for j in range(i))))
        new = y + use * sum(_B5[i] * k[i] for i in range(7))
        err = abs(use * sum((_B5[i] - _B4[i]) * k[i] for i in range(7)))
        norm = err / (atol + rtol * max(abs(y), abs(new)))
        attempts += 1
        if norm <= 1.0:
            factor = 10.0 if norm == 0 else min(10.0, 0.9 * norm ** (-0.2))
            if rejected:
                factor = min(1.0, factor)
            t, y, rejected = t + use, new, False
            h = max(h, use * factor) if use < h else use * factor
            k1 = k[6]
        else:
            h = use * max(0.2, 0.9 * norm ** (-0.2))
            rejected = True
    return y, attempts


def decay_error(lam, t_end, rtol, atol):
    y, attempts = dp45(lambda t, v: lam * v, 1.0, t_end, rtol, atol)
    exact = math.exp(lam * t_end)
    return abs(y - exact) / abs(exact), attempts


# ---- C: ティックと連続 ----
CLOCK_CASES = ((20.0, 1e-6), (40.0, 1e-6), (20.0, 1e-8), (20.0, 1e-10), (40.0, 1e-4))


def clock_rows():
    rows = []
    for t_end, rtol in CLOCK_CASES:
        cont = ck.adaptive_run(None, rtol=rtol, t_end=t_end)['steps']
        for ts in (1.0, 0.5):
            held = ck.adaptive_run(ts, rtol=rtol, t_end=t_end)['steps']
            rows.append({'t_end_s': t_end, 'rtol': rtol, 'ts_s': ts, 'continuous': cont, 'held': held, 'held_fewer': held < cont})
    return rows


def clock_per_block(rtol=1e-6, ts=1.0, blocks=8):
    """5 s ごとの試行の数（t_end を 5 s ずつ延ばした累計の差。連続は ts None）。"""
    out = []
    for name, tick in (('continuous', None), ('held', ts)):
        prev, counts = 0, []
        for b in range(1, blocks + 1):
            total = ck.adaptive_run(tick, rtol=rtol, t_end=5.0 * b)['steps']
            counts.append(total - prev)
            prev = total
        out.append({'controller': name, 'rtol': rtol, 'counts_per_5s': ' '.join(map(str, counts))})
    return out


# ---- W: L1-4 の評価回数（歩数を自由に選ぶ） ----
def _euler(f, y, t, h):
    return y + h * f(t, y)


def _heun(f, y, t, h):
    a = f(t, y)
    return y + h / 2 * (a + f(t + h, y + h * a))


def _rk4(f, y, t, h):
    a = f(t, y)
    b = f(t + h / 2, y + h / 2 * a)
    c = f(t + h / 2, y + h / 2 * b)
    return y + h / 6 * (a + 2 * b + 2 * c + f(t + h, y + h * c))


METHODS = (('Euler', _euler, 1), ('Heun', _heun, 2), ('RK4', _rk4, 4))
RC = (lambda t, v: 1.0 - v, 0.0, 5.0, lambda t: 1.0 - math.exp(-t))        # 05 章と L1-4 の RC


def max_error(step, n):
    f, y, horizon, exact = RC
    h, worst, t = horizon / n, 0.0, 0.0
    for _ in range(n):
        y = step(f, y, t, h)
        t += h
        worst = max(worst, abs(y - exact(t)))
    return worst


def min_evaluations(step, stages, target, n_max=4000):
    for n in range(1, n_max):
        if max_error(step, n) <= target:
            return n * stages, n
    return None, None


def work_rows(targets=(0.3, 0.1, 0.03, 0.01, 1e-3)):
    rows = []
    for target in targets:
        row = {'target_V': target}
        for name, step, stages in METHODS:
            evals, n = min_evaluations(step, stages, target)
            row[name + '_evals'], row[name + '_steps'] = evals, n
        rows.append(row)
    return rows


# ---- A: atol の効き方 ----
def atol_rows(lam=-1.0, t_end=20.0, rtol=1e-6):
    y_end = math.exp(lam * t_end)
    rows = []
    for ratio in (1e6, 1e3, 10.0, 1.0, 0.1, 0.0):
        atol = ratio * rtol * y_end
        err, attempts = decay_error(lam, t_end, rtol, atol)
        rows.append({'atol_over_rtol_y_end': ratio, 'atol': atol, 'atol_over_y_end': atol / y_end, 'err_over_rtol': err / rtol, 'attempts': attempts})
    return rows


def growth_rows(rtol=1e-6):
    rows = []
    for lam in (-1.0, -3.0, 1.0):
        for t_end in (5.0, 10.0, 20.0, 40.0, 80.0):
            err, attempts = decay_error(lam, t_end, rtol, 0.0)
            rows.append({'lambda': lam, 't_end_s': t_end, 'err_over_rtol': err / rtol, 'attempts': attempts})
    return rows


def write_csv(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()})


def main():
    write_csv('clock_reversal.csv', clock_rows())
    write_csv('clock_per_block.csv', clock_per_block() + clock_per_block(rtol=1e-8))
    write_csv('work_free_n.csv', work_rows())
    write_csv('atol_criterion.csv', atol_rows())
    write_csv('growth_with_length.csv', growth_rows())


if __name__ == '__main__':
    main()
