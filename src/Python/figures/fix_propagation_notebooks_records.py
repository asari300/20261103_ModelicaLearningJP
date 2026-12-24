"""S211 の再計算の記録を data/fix-propagation-notebooks-2026-12/ に書く。標準ライブラリと既存の src/Python の関数だけ（omc・ネットワークは呼ばない）。

実行: .venv/bin/python src/Python/figures/fix_propagation_notebooks_records.py [節 ...]   （全部で 1 分ほど）
節: room euler aixlib cosim init order mpc capstone

2026-12-23・24 の本文の直し（章 36・掘り下げ 77 ページ）が、ノートと図解に古い言い方のまま残っていないかの監査で、
「ノート・図解の側が間違っているか」を、ページの文ではなく計算で先に決めるための記録。
"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'src/Python/solvers'))
import cosim  # noqa: E402
import fig_controls_step as controls  # noqa: E402
import fig_room_control as room  # noqa: E402
import init_cons  # noqa: E402

OUT = ROOT / 'data/fix-propagation-notebooks-2026-12'


def write(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def section_room():
    """ch10 のノート: 暖房と停止の長さ。segments()[1] は停止の区間で、半周期とは限らない。"""
    saved = (room.QMAX, room.TOUT)
    rows = []
    try:
        for qmax, tout in ((3000.0, 278.15), (2000.0, 278.15), (4000.0, 278.15), (3000.0, 270.15)):
            room.QMAX, room.TOUT = qmax, tout
            segs = room.segments()
            on = segs[2][2] - segs[2][0]
            off = segs[1][2] - segs[1][0]
            rows.append((f'{qmax:g}', f'{tout:g}', f'{on:.2f}', f'{off:.2f}', f'{on - off:.2f}'))
    finally:
        room.QMAX, room.TOUT = saved
    write('room_on_off.csv', ('qmax_w', 'tout_k', 'on_s', 'off_s', 'on_minus_off_s'), rows)


def section_euler():
    """ch05 のノート: 局所誤差の単純な和 5/dt × dt²/2 と、実際の最大誤差 dt/(2e)。"""
    rows = []
    for dt in (0.02, 0.01):
        n = int(round(5.0 / dt))
        v, worst = 0.0, 0.0
        for k in range(n):
            v += dt * (1.0 - v)
            worst = max(worst, abs((1.0 - math.exp(-(k + 1) * dt)) - v))
        simple_sum = (5.0 / dt) * dt * dt / 2.0
        rows.append((f'{dt:g}', f'{worst:.6f}', f'{dt / (2 * math.e):.6f}', f'{simple_sum:.4f}', f'{simple_sum / worst:.1f}'))
    write('euler_error_sum.csv', ('dt_s', 'max_error_v', 'dt_over_2e', 'simple_sum_5_over_dt_times_dt2_over_2', 'sum_over_max'), rows)


def jacobi_eigenvalues(a, sweeps=60):
    """対称行列の固有値（巡回 Jacobi 法）。"""
    n = len(a)
    a = [row[:] for row in a]
    for _ in range(sweeps):
        off = sum(a[i][j] ** 2 for i in range(n) for j in range(n) if i != j)
        if off < 1e-24:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(a[p][q]) < 1e-300:
                    continue
                theta = (a[q][q] - a[p][p]) / (2.0 * a[p][q])
                t = (1.0 if theta >= 0 else -1.0) / (abs(theta) + math.sqrt(theta * theta + 1.0))
                c = 1.0 / math.sqrt(t * t + 1.0)
                s = t * c
                for k in range(n):
                    akp, akq = a[k][p], a[k][q]
                    a[k][p], a[k][q] = c * akp - s * akq, s * akp + c * akq
                for k in range(n):
                    apk, aqk = a[p][k], a[q][k]
                    a[p][k], a[q][k] = c * apk - s * aqk, s * apk + c * aqk
    return sorted(a[i][i] for i in range(n))


def chain_time_constants(caps, conds, g_out):
    """直列の RC 鎖（外気 - g0 - c1 - g1 - c2 ... - cn、最後の節点は g_out で外気へ）の時定数 [s]。conds[k] は節点 k と k+1 の間（k = 0 は外気と節点 0）。"""
    n = len(caps)
    k = [[0.0] * n for _ in range(n)]
    for i in range(n):
        left = conds[i]
        right = conds[i + 1] if i + 1 < n else g_out
        k[i][i] += left + right
        if i + 1 < n:
            k[i][i + 1] -= conds[i + 1]
            k[i + 1][i] -= conds[i + 1]
    m = [[k[i][j] / math.sqrt(caps[i] * caps[j]) for j in range(n)] for i in range(n)]
    return sorted((1.0 / lam for lam in jacobi_eigenvalues(m)), reverse=True)


def section_aixlib():
    """ch13 のノート: 壁 3 つの蓄熱で状態 3 つ、空気の容量を足すと 4 つ。"""
    walls = [2.0e6, 2.5e6, 1.5e6]
    air = 3.0e5
    g = [200.0, 150.0, 180.0, 160.0]
    with_air = chain_time_constants(walls + [air], g[:3] + [g[3]], 40.0)
    wall_only = chain_time_constants(walls, g[:3], g[3])
    write('aixlib_states.csv', ('model', 'states', 'time_constants_s'),
          [('walls only', len(wall_only), ' '.join(f'{t:.1f}' for t in wall_only)),
           ('walls plus air capacity', len(with_air), ' '.join(f'{t:.1f}' for t in with_air))])


def section_cosim():
    """dd_solver_cosim: 部品が Euler の連成の限界 λH。Jacobi 型は比によらず 2、Gauss-Seidel 型は比で動く。"""
    rows = []
    for ratio in (1.0, 2.0, 4.0, 10.0):
        rows.append((f'{ratio:g}', f"{cosim.stability_limit('jacobi-euler', ratio):.3f}", f"{cosim.stability_limit('gs-euler', ratio):.3f}"))
    write('cosim_euler_limits.csv', ('c2_over_c1', 'jacobi_euler_limit', 'gs_euler_limit'), rows)


def section_init():
    """dd_solver_init: 1 歩目の陽 Euler の誤差は h と z0 のずれの積（刻みを縮めると h に比例して縮む）。"""
    rows = []
    for z0 in (0.0, 0.5, 1.0):
        errors = []
        for h in (0.02, 0.01, 0.005):
            explicit, _ = init_cons.first_step(h, z0)
            errors.append(abs(explicit - init_cons.exact_x(h)))
        rows.append((f'{z0:g}', *(f'{e:.3e}' for e in errors), f'{errors[0] / errors[1]:.2f}', f'{errors[1] / errors[2]:.2f}'))
    write('init_first_step.csv', ('z0', 'error_h0.02', 'error_h0.01', 'error_h0.005', 'ratio_0.02_to_0.01', 'ratio_0.01_to_0.005'), rows)


def section_order():
    """dd_solver_order: 目標の厳しさと評価回数（S193 の記録を読むだけ）。"""
    src = ROOT / 'data/deep-dive-bodies-2026-12-s1/work_by_target.csv'
    with src.open(encoding='utf-8') as f:
        data = list(csv.DictReader(f))
    rows = []
    for target in sorted({r['target_V'] for r in data}, key=float, reverse=True):
        cost = {r['method']: int(r['f_evaluations']) for r in data if r['target_V'] == target}
        rows.append((target, cost['Euler'], cost['Heun'], cost['RK4'], 'yes' if cost['RK4'] < cost['Euler'] else 'no'))
    write('order_work_by_target.csv', ('target_V', 'euler', 'heun', 'rk4', 'rk4_cheapest'), rows)


def section_mpc():
    """ch28 の図解: 1 ステップ MPC の振れの半幅。実効の半幅 dt*Qmax/(2C) は上限で、実測は半分。"""
    rows = []
    for dt in (10.0, 60.0):
        sim = controls.simulate(controls.mpc_control(), controls.T0, 86400.0, dt)
        late = [abs(controls.R - t) for tm, t, _ in sim if tm >= 43200.0]
        rows.append((f'{dt:g}', f'{dt * controls.QMAX / (2 * controls.C):.4f}', f'{max(late):.4f}'))
    write('mpc_halfwidth.csv', ('dt_s', 'bound_dt_qmax_over_2c_k', 'measured_late_deviation_k'), rows)


def section_capstone():
    """ch36 の図解: R = 2 K/kW の 3 方式の電力量（記録の CSV を読む）。"""
    src = ROOT / 'data/hvac/hvac_summary.csv'
    with src.open(encoding='utf-8') as f:
        data = list(csv.DictReader(f))
    write('capstone_energy_r2.csv', ('controller', 'energy_kwh'), [(r['controller'], r['energy_kwh']) for r in data])


SECTIONS = {'room': section_room, 'euler': section_euler, 'aixlib': section_aixlib, 'cosim': section_cosim,
            'init': section_init, 'order': section_order, 'mpc': section_mpc, 'capstone': section_capstone}

if __name__ == '__main__':
    for name in (sys.argv[1:] or SECTIONS):
        SECTIONS[name]()
        print('done', name)
