"""S200 の再計算の記録を data/chapter-bodies-2026-12-fix-audit/ に書く。標準ライブラリだけ。実行: .venv/bin/python src/Python/figures/chapter_bodies_fix_audit_records.py

S197〜S199 の直しを、別の書き方（別の関数・別の種・少し違う条件）で確かめ直した計算。章の数字を作る関数（`cosim`・`extended.mpc`・`hvac_capstone`）は呼ばず、式から書き直している。
"""
import csv
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/controls'))
from extended import PID  # noqa: E402

OUT = ROOT / 'data/chapter-bodies-2026-12-fix-audit'


def write(name, header, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


# ---- 25 章: Jacobi 型（部分が厳密）の 1 刻みの係数 e^-a1 + e^-a2 - 1 と、陽 Euler の部分の係数。C1 = 1e6、C2 = 4e6、G = 100
def cosim_rows():
    c1, c2, g = 1.0e6, 4.0e6, 100.0
    rows = []
    for h in (1000, 8000, 16000, 20000, 24000, 200000, 2000000):
        a1, a2 = g * h / c1, g * h / c2
        # 刻みを実際に回した値（T1 = 30、T2 = -10。差 40 の比）
        n1 = -10.0 + 40.0 * math.exp(-a1)
        n2 = 30.0 - 40.0 * math.exp(-a2)
        sim = (n1 - n2) / 40.0
        rows.append((h, f'{sim:.6f}', f'{math.exp(-a1) + math.exp(-a2) - 1:.6f}', f'{(1 - a1) * (1 - a2):.6f}', f'{1 - g * (1 / c1 + 1 / c2) * h:.6f}'))
    return rows


# ---- 28 章: 独立の 1 ステップ MPC（次の温度が目標に近い方。同点は 0）。24 h、初期 17 °C、後半 12 h の振れの半幅
def mpc_half_spread(dt, tout):
    q, c, gl = 3000.0, 1.0e6, 100.0
    n = int(24 * 3600 / dt)
    temp, us, ts = 17.0, [], []
    for _ in range(n):
        off = temp + dt / c * (-gl * (temp - tout))
        on = off + dt / c * q
        u = 1 if abs(on - 20.0) < abs(off - 20.0) else 0
        us.append(u)
        ts.append(temp)
        temp = on if u else off
    sw = sum(1 for i in range(1, n) if us[i] != us[i - 1])
    late = ts[n // 2:]
    return sw, n, (max(late) - min(late)) / 2


def mpc_rows():
    rows = []
    for dt in (10.0, 60.0):
        for tout in (5.0, 5.5, 6.0, 7.0, 0.0, 19.0):
            sw, n, half = mpc_half_spread(dt, tout)
            rows.append((int(dt), tout, f'{dt * 3000.0 / 2e6:.4f}', f'{half:.4f}', sw, n, f'{sw / n:.3f}'))
    return rows


# ---- 32 章 / 36 数値例 6: 1R1C の厳密更新と自作の PID（条件つき積分）。Kp、Ki、dt を変えて止まる温度を見る
def closed_loop(kp, ki, dt):
    tau, integ, temp, u, e = 100.0, 0.0, 291.15, 0.0, 0.0
    for _ in range(int(3600 / dt)):
        e = 295.15 - temp
        cand = integ + e * dt
        raw = kp * e + ki * cand
        if 0.0 <= raw <= 1.0 or (raw > 1.0 and e < 0) or (raw < 0.0 and e > 0):
            integ = cand
        u = max(0.0, min(1.0, kp * e + ki * integ))
        teq = 283.15 + 100.0 * u / 10.0
        temp = teq + (temp - teq) * math.exp(-dt / tau)
    return temp, 100.0 * u, e


def closed_loop_rows():
    rows = []
    for kp, ki, dt in ((0.2, 5e-4, 10.0), (0.2, 2.5e-4, 10.0), (0.2, 5e-4, 5.0), (0.5, 5e-4, 10.0)):
        temp, p, e = closed_loop(kp, ki, dt)
        rows.append((kp, ki, dt, f'{temp:.6f}', f'{p:.4f}', f'{293.15 - temp:.6f}', f'{10.0 * ki * e * dt:.6f}'))
    return rows


# ---- 36 章: R の掃引（自作の 1 室。章と同じ設定だが関数は呼ばない）
DT, CAP, COP, QMAX, SP = 0.25, 3.0, 3.0, 6.0, 21.0


def room(ctrl, res):
    temp, on = 19.0, False
    pid = PID(2.0, 0.4, 0.1, out_max=QMAX)
    e_kwh = d_kh = 0.0
    for n in range(96):
        t = n * DT
        out = 5 + 4 * math.sin(2 * math.pi * (t - 8) / 24)
        qi = 0.3 + (0.7 if 8 <= t < 18 else 0.0)
        loss = (out - temp) / res
        if ctrl == 'pid':
            q = pid.step(SP, temp, DT)
        elif ctrl == 'hysteresis':
            if temp < 20.5:
                on = True
            elif temp > 21.5:
                on = False
            q = QMAX if on else 0.0
        else:
            k = DT / CAP
            free = temp + k * (loss + qi)
            q = max(0.0, min(QMAX, k * (SP - free) / (k * k + 0.002)))
        e_kwh += q * DT / COP
        d_kh += abs(SP - temp) * DT
        temp += DT * (loss + qi + q) / CAP
    return e_kwh, d_kh


def sweep_rows():
    rows = []
    for res in (1.0, 1.5, 2.0, 2.1, 2.2, 2.3, 2.4, 2.5, 3.0, 4.0, 5.0, 5.5, 6.0, 8.0, 10.0, 12.0):
        for c in ('pid', 'hysteresis', 'mpc'):
            e, d = room(c, res)
            rows.append((res, c, f'{e:.3f}', f'{d:.3f}'))
    return rows


# ---- 33 章: 窓の限界（乱数で実際に雑音を引いた二乗平均誤差）と感度の 95 % の幅（別の種 10 通り）
def window_rows():
    c, g, tout, q = 1.0e6, 100.0, 5.0, 1500.0
    tau = c / g
    rnd = random.Random(2024)
    rows = []
    for half in (0.2, 0.1, 0.05, 0.02):
        best = None
        for w in range(150, 9001, 150):
            d_true = (q / g) * (1 - math.exp(-w / tau))
            errs = []
            for _ in range(4000):
                d = d_true + rnd.uniform(-half, half) - rnd.uniform(-half, half)
                errs.append(d / (q * w) * c - 1.0)
            rms = math.sqrt(sum(x * x for x in errs) / len(errs))
            if best is None or rms < best[0]:
                best = (rms, w)
        rows.append((half, best[1], f'{best[0] * 100:.2f}'))
    return rows


def interval_rows():
    rows = []
    for seed in range(100, 110):
        r = random.Random(seed)
        xs = sorted((2.0 + r.uniform(-0.2, 0.2)) / (2.0 * (1.0 + r.uniform(-0.02, 0.02))) for _ in range(20000))
        r = random.Random(seed)
        ys = sorted((2.0 + r.uniform(-0.2, 0.2)) / 2.0 for _ in range(20000))
        rows.append((seed, f'{xs[500]:.4f}', f'{xs[19499]:.4f}', f'{ys[500]:.4f}', f'{ys[19499]:.4f}', f'{xs[0]:.4f}', f'{xs[-1]:.4f}'))
    return rows


if __name__ == '__main__':
    write('cosim_closed_form.csv', ['H_s', 'jacobi_exact_simulated', 'jacobi_exact_closed_form', 'gauss_seidel_euler_closed_form', 'jacobi_euler_1_minus_lam_H'], cosim_rows())
    write('mpc_swing_other_outdoor.csv', ['step_s', 'outdoor_c', 'bound_k', 'observed_half_spread_k', 'switches_24h', 'steps_24h', 'switch_ratio'], mpc_rows())
    write('closed_loop_stop.csv', ['kp', 'ki', 'step_s', 'final_k', 'final_power_w', 'shortfall_to_293_15_k', 'max_shortfall_10_ki_e_dt_k'], closed_loop_rows())
    write('r_sweep_fine.csv', ['resistance_k_per_kw', 'controller', 'electric_kwh', 'deviation_kh'], sweep_rows())
    write('window_limit_mc.csv', ['noise_half_width_k', 'best_window_s', 'min_rms_error_percent'], window_rows())
    write('gain_interval_seeds.csv', ['seed', 'low_both', 'high_both', 'low_temp_only', 'high_temp_only', 'min_both', 'max_both'], interval_rows())
    print('done')
