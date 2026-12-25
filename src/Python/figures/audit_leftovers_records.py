"""S214 の再計算の記録を data/audit-leftovers-2026-12/ に書く。標準ライブラリと既存の src/Python/optimization の関数だけ（omc・ネットワークは呼ばない）。

実行: .venv/bin/python src/Python/figures/audit_leftovers_records.py   （1 秒ほど）

最適化 L1-14 の「MPC が動的計画法に届かない理由の一部は、MPC の目的が J と違うため」を支える実験。
S207 は同じ数字をスクラッチパッドで出したが、リポジトリに記録が無かった。ここで既存の関数（multifid.step_model・table・
dynamic_programming・run_policy と mpcday の定数）から計算し直して残す。

実験: L1-14 の 1 時間刻みの部屋（24 時刻、断熱 R = 3、開始 19 度）で、毎時、J の 1 時間ぶんの費用
  30 円/kWh × q / COP + 3 × (設定 - T)^2
を N 時間ぶん足した値を、暖房 q の連続の 0〜6 kW で最小にし（厳密な部屋のモデル、重み 1 つ無し）、最初の q だけ使う。
N = 1 は、最初の q が将来の費用に効かないので q = 0 になる（費用だけを見て暖めない）。
"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
import mpcday  # noqa: E402
import multifid  # noqa: E402

OUT = ROOT / 'data/audit-leftovers-2026-12'
HV = multifid.hv
HORIZONS = (1, 2, 4, 8, 24)


def plan(temperature, hour, n, resistance):
    """J の費用を n 時間ぶん足した目的で最初の暖房 q を返す（箱制約つき座標降下。目的は q の 2 次なので 1 次元は厳密）。"""
    m = min(n, multifid.HOURS - hour)
    a = 1.0 - 1.0 / (resistance * HV.CAPACITY)
    free = []
    for k in range(m):
        h = hour + k
        outdoor = 5 + 4 * math.sin(2 * math.pi * (h - 8) / 24)
        internal = 0.3 + (0.7 if 8 <= h < 18 else 0.0)
        free.append((outdoor / resistance + internal) / HV.CAPACITY)
    q = [0.0] * m
    for _ in range(20000):
        moved = 0.0
        for k in range(m):
            x = [temperature]
            for j in range(m):
                x.append(a * x[-1] + free[j] + q[j] / HV.CAPACITY)
            slope = mpcday.PRICE / HV.COP
            curve = 0.0
            for j in range(k + 1, m):    # 費用に入るのは x_1 ... x_(m-1)。x_0 は今の温度で動かせない
                s = a ** (j - k - 1) / HV.CAPACITY
                slope -= 2 * mpcday.LAMBDA * (HV.SETPOINT - x[j]) * s
                curve += 2 * mpcday.LAMBDA * s * s
            if curve > 0:
                new = max(0.0, min(HV.MAX_HEAT, q[k] - slope / curve))
            else:
                new = 0.0 if slope > 0 else HV.MAX_HEAT
            moved = max(moved, abs(new - q[k]))
            q[k] = new
        if moved < 1e-10:
            break
    return q[0]


def mpc_j_day(n, resistance=3.0, start=19.0):
    """J を合わせた N 時間先読み MPC の 1 日の J（円）。"""
    t, total = start, 0.0
    for h in range(multifid.HOURS):
        t, c = multifid.step_model(h, t, plan(t, h, n, resistance), resistance)
        total += c
    return total


def dp_policy_j(resistance=3.0):
    """ページの動的計画法（0.25 K の 41 区間、0・2・4・6 kW の表の方策）の 1 日の J（円）。"""
    return multifid.run_policy(multifid.dynamic_programming(multifid.table(resistance)), resistance)


def write(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def main():
    rows = [(f'matched_mpc_n{n}', n, f'{mpc_j_day(n):.4f}') for n in HORIZONS]
    rows.append(('dp_table_policy', '', f'{dp_policy_j():.4f}'))
    rows.append(('one_step_mpc_w0.002', 1, f'{multifid.run_mpc(3.0):.4f}'))
    write('mpc_j_matched.csv', ('policy', 'hours_ahead', 'J_yen'), rows)
    print(*rows, sep='\n')


if __name__ == '__main__':
    main()
