"""S199（c）の再計算の記録を data/chapter-bodies-2026-12-c/ に書く。標準ライブラリと既存の src/Python の関数だけ。実行: .venv/bin/python src/Python/figures/chapter_bodies_c_records.py"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for sub in ('src/Python/figures', 'src/Python/controls', 'src/Python/examples'):
    sys.path.insert(0, str(ROOT / sub))
import extended  # noqa: E402
import fig_cosim_step as cosim  # noqa: E402
import fig_identification as ident  # noqa: E402
import hvac_capstone as hvac  # noqa: E402

OUT = ROOT / 'data/chapter-bodies-2026-12-c'
OUT.mkdir(exist_ok=True)


def write(name, header, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


# 25 章: 1 刻みの係数（Jacobi 型で部分が厳密、Jacobi 型で部分が陽 Euler、Gauss-Seidel 型で部分が陽 Euler）
rows = []
for h in (4000, 8000, 12000, 16000, 20000, 24000):
    a1, a2 = cosim.G * h / cosim.C1, cosim.G * h / cosim.C2
    jac_exact = cosim.factors(float(h))['jacobi']
    jac_euler = cosim.euler_ratio(float(h))
    t1, t2 = 17.0, 5.0
    n1 = t1 + a1 * (t2 - t1)
    n2 = t2 + a2 * (n1 - t2)
    gs_euler = (n1 - n2) / (t1 - t2)
    rows.append((h, f'{jac_exact:.6f}', f'{jac_euler:.6f}', f'{gs_euler:.6f}'))
write('cosim_factor_tail.csv', ['H_s', 'jacobi_exact_parts', 'jacobi_explicit_euler_parts', 'gauss_seidel_explicit_euler_parts'], rows)


# 28 章: 1 ステップ MPC の振れの半幅と切替の割合（外気温ごと、dt = 10 s と 60 s、24 h、後半 12 h の最小と最大）
def mpc_run(dt, tout, stop=86400.0):
    temp, out = 17.0, []
    for k in range(int(round(stop / dt))):
        u = float(extended.mpc(temp, 20.0, 3000.0 / 1e6, 100.0 * (temp - tout) / 1e6, dt))
        out.append((k * dt, temp, u))
        temp += dt * (100.0 * (tout - temp) + 3000.0 * u) / 1e6
    return out


rows = []
for dt in (10.0, 60.0):
    for tout in (0.0, 5.0, 10.0, 15.0, 19.0):
        r = mpc_run(dt, tout)
        late = [T for t, T, u in r if t >= 43200.0]
        on = [u > 0 for _, _, u in r]
        sw = sum(1 for i in range(1, len(on)) if on[i] != on[i - 1])
        rows.append((int(dt), tout, f'{dt * 3000.0 / 2e6:.4f}', f'{(max(late) - min(late)) / 2:.4f}', sw, len(r), f'{sw / len(r):.3f}'))
write('mpc_swing_by_outdoor.csv', ['step_s', 'outdoor_c', 'bound_k', 'observed_half_spread_k', 'switches_24h', 'steps_24h', 'switch_ratio'], rows)

# 33 章: 損失を無視する窓の方式の最小の合計誤差（偏りと雑音の二乗和の平方根）。雑音の半幅ごと
tau = ident.C / ident.G
rows = []
for half in (0.2, 0.1, 0.05, 0.02):
    best = None
    for w in range(100, 9001, 50):
        s = w / tau
        bias = ((1 - math.exp(-s)) / s - 1) * 100
        noise = math.sqrt(2) * (half / math.sqrt(3)) / (ident.Q * w / ident.C) * 100
        tot = math.hypot(bias, noise)
        if best is None or tot < best[0]:
            best = (tot, w)
    rows.append((half, best[1], f'{best[0]:.2f}'))
write('window_limit_by_noise.csv', ['noise_half_width_k', 'best_window_s', 'min_total_error_percent'], rows)

# 36 章: R の掃引を広げた逸脱（kh）。R = 2〜6 は既存の data/capstone-sweep/r_sweep.csv と同じ関数
rows = []
for res in (2.0, 2.5, 3.0, 4.0, 6.0, 8.0, 12.0):
    for c in ('pid', 'hysteresis', 'mpc'):
        sim = hvac.simulate(c, res)
        rows.append((res, c, f"{sum(r['electric_kwh'] for r in sim):.3f}", f"{sum(r['deviation_kh'] for r in sim):.3f}"))
write('r_sweep_wide.csv', ['resistance_k_per_kw', 'controller', 'electric_kwh', 'deviation_kh'], rows)
print('done')
