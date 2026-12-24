"""S203 の再計算の記録を data/deep-dive-bodies-2026-12-s2/ に書く。標準ライブラリと既存の src/Python/solvers の関数だけ（omc・ネットワークは呼ばない）。

実行: .venv/bin/python src/Python/figures/deep_dive_bodies_s2_records.py（1 分ほど）

ソルバーの掘り下げ資料 L2 の 12 ページの本文の説明を、書き手と別の書き方（別の問題・別の許容誤差・間の点）で確かめ直した計算。
"""
import csv
import math
import sys
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/solvers'))
import adaptive as ad  # noqa: E402
import dense_out as do  # noqa: E402
import implicit as im  # noqa: E402
import multistep as ms  # noqa: E402
import rk  # noqa: E402
import sens_solver as ss  # noqa: E402
import sparse_krylov as sk  # noqa: E402
import stiff_rri as sr  # noqa: E402

OUT = ROOT / 'data/deep-dive-bodies-2026-12-s2'


def write(name, header, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def g(x):
    return f'{x:.6g}'


# ---- L2-1: 2 次の族の順位は問題で変わる。DP の係数を 1 つずつずらしたときの次数
def family2_rows():
    probs = {
        "x'=-x^3": (lambda t, y: -y ** 3, 1.0, lambda t: 1 / math.sqrt(1 + 2 * t)),
        "x'=cos t": (lambda t, y: math.cos(t), 0.0, math.sin),
        "x'=-x+sin t": (lambda t, y: -y + math.sin(t), 0.0, lambda t: 0.5 * (math.sin(t) - math.cos(t) + math.exp(-t))),
    }
    rows = []
    for name, (f, y0, ex) in probs.items():
        for dt in (0.5, 0.25, 0.125, 0.0625, 0.03125, 0.015625):
            errs = [max(abs(y - ex(t)) for t, y in rk.integrate(tb, f, y0, 5.0, dt)) for tb in rk.FAMILY2]
            rows.append((name, dt, g(errs[0]), g(errs[1]), g(errs[2]), g(errs[0] / errs[1])))
    return rows


def dp_perturb_rows():
    d = rk.DOPRI5
    rows = []
    for i in range(d.stages):
        for j in range(i):
            a = [list(r) for r in d.a]
            a[i][j] += F(1, 1000)
            rows.append((f'a{i + 1}{j + 1}', rk.order_of(rk.Table('x', d.c, a, d.b, d.b_hat), max_order=6)))
    for i in range(d.stages):
        b = list(d.b)
        b[i] += F(1, 1000)
        rows.append((f'b{i + 1}', rk.order_of(rk.Table('x', d.c, d.a, b), max_order=6)))
    return rows


# ---- L2-2: 試行 9 → 10 と、刻みの頭打ちの許容誤差による違い
def trial10_rows():
    f, _ = ad.problem(5.0)
    att, _ = ad.integrate(f, 0.0, 5.0, 1e-3, 1e-6, 0.5)
    a9, a10 = att[8], att[9]

    def norm_at(a, h):
        y5, y4, _ = ad.dopri_step(f, a['t'], a['y'], h, f(a['t'], a['y']))
        return abs(y5 - y4) / (1e-6 + max(abs(a['y']), abs(y5)) * 1e-3)

    return [('norm_trial9', g(a9['norm'])), ('h_trial9', g(a9['h'])), ('h_trial10', g(a10['h'])), ('growth', g(a10['h'] / a9['h'])),
            ('norm_trial10', g(a10['norm'])), ('norm_if_only_h5_scaling', g(a9['norm'] * (a10['h'] / a9['h']) ** 5)),
            ('norm_at_trial10_start_with_h9', g(norm_at(a10, a9['h']))), ('position_factor', g(norm_at(a10, a9['h']) / a9['norm']))]


def plateau_rows():
    rows = []
    for rtol, atol in ((1e-3, 1e-6), (1e-6, 1e-9), (1e-9, 1e-12)):
        for lam in (5, 20, 100, 500, 2000):
            h, n = ad.late_step(lam, rtol, atol)
            rows.append((rtol, lam, g(h), g(lam * h), n))
    return rows


# ---- L2-4: 起動で次数を上げながら進める。y''(0) = 0 の問題では約 3 次
def ramp_rows():
    def run(k, dt, lam, gf, exact, ramp):
        steps = round(5.0 / dt)
        ys = [exact(0.0)] + ([exact(i * dt) for i in range(1, k)] if not ramp else [])
        for n in range(len(ys) - 1, steps):
            order = min(n + 1, k) if ramp else k
            a, b = ms.bdf(order)
            a, b = [float(x) for x in a], float(b)
            rest = sum(a[i] * ys[n + 1 - i] for i in range(1, order + 1))
            ys.append((b * dt * gf((n + 1) * dt) - rest) / (a[0] + b * dt * lam))
        return max(abs(y - exact(i * dt)) for i, y in enumerate(ys))

    lam = 0.1
    probs = {"y'=1-y": (1.0, lambda t: 1.0, lambda t: 1 - math.exp(-t)),
             "y'=cos t": (0.0, math.cos, math.sin),
             "y'=-0.1y+cos t": (lam, math.cos, lambda t: (lam * math.cos(t) + math.sin(t)) / (1 + lam * lam) - lam / (1 + lam * lam) * math.exp(-lam * t))}
    rows = []
    for name, (lm, gf, ex) in probs.items():
        for k in (2, 3, 4, 6):
            e = [run(k, dt, lm, gf, ex, True) for dt in (1 / 32, 1 / 64)]
            rows.append((name, k, g(e[0]), g(e[1]), g(math.log2(e[0] / e[1]))))
    return rows


# ---- L2-5: RK4 の刻みを決めているもの、許容誤差による費用の入れ替わり、近似ヤコビアンの簡易 Newton
def rk4_stability_rows():
    rows = []
    for n in (20, 100):
        lam = abs(im.eigenvalue_range(n)[1])
        for steps in im.STEP_LIST:
            if (n == 20 and 20 <= steps <= 60) or (n == 100 and 600 <= steps <= 1000):
                err, _ = im.rk4_run(n, steps, 0.5)
                rows.append((n, steps, g(lam * 0.5 / steps), '' if err is None else g(err), g(lam), g(2.7853 / lam)))
    return rows


def tolerance_cost_rows():
    rows = []
    for n, targets in ((20, (1e-3, 1e-5, 1e-7, 1e-9)), (100, (1e-3, 1e-5))):
        for target in targets:
            s, e, ev = im.cheapest_explicit(n, 0.5, target)
            rows.append((n, target, 'RK4', s, g(e), 3 * n * ev, 3 * n * ev))
            st, r = im.cheapest_implicit(n, 0.5, target, 'bdf2', True)
            f_ops = 3 * n * r['f_evals']
            dense = r['factorizations'] * im.dense_factor_ops(n) + r['solves'] * im.dense_solve_ops(n) + f_ops
            rows.append((n, target, 'BDF2', st, g(r['error']), dense, r['ops'] + f_ops))
    return rows


def simplified_newton_rows():
    n, kappa = 20, 50.0
    c = im.coupling(n)
    u0 = [1.0 - (i + 1) / (n + 1) for i in range(n)]
    f = lambda y: im.chain_f(y, c, kappa)
    rows = []
    for h in (0.05, 0.2):
        for label, state, kj in (('J at the start (page)', u0, kappa), ('J without the cubic term', u0, 0.0)):
            lo, di, up = im.chain_jac_bands(state, c, kj)
            lo, di, up = [-h * x for x in lo], [1.0 - h * x for x in di], [-h * x for x in up]
            m, d, _ = im.tri_factor(lo, di, up)
            y, res, status = list(u0), [], 'no-convergence'
            for it in range(200):
                gg = [yi - ui - h * fi for yi, ui, fi in zip(y, u0, f(y))]
                r = max(abs(x) for x in gg)
                res.append(r)
                if r < 1e-12:
                    status = 'converged'
                    break
                if r > 1e12:
                    status = 'diverged'
                    break
                dy, _ = im.tri_solve(m, d, up, gg)
                y = [a - b for a, b in zip(y, dy)]
            rows.append((label, h, status, len(res) - 1, g(res[-1])))
    return rows


# ---- L2-9: 出力点の数と「止める」費用（間の点）
def output_scan_rows():
    rows = []
    for n in (50, 100, 150, 200, 250, 300, 400, 500, 1000):
        outs = [do.OUT_END * (i + 1) / n for i in range(n)]
        rows.append((n, do.integrate_outputs(outs, 'stop')['evaluations'], do.integrate_outputs(outs, 'dense')['evaluations']))
    return rows


# ---- L2-10: GMRES の反復の回数。s と格子の間の点
def gmres_scan_rows():
    def it(m, s):
        rows = sk.grid(m, s)
        b = sk.rhs(m * m)
        fac = sk.ilu0(rows)
        return sk.gmres(rows, b)[0], sk.gmres(rows, b, lambda v: sk.ilu_apply(fac, v))[0]

    out = []
    for m in (10, 20, 25, 30, 40):
        a, b = it(m, 10.0)
        out.append(('grid_s10', m, a, b))
    for m in (10, 20, 30):
        a, b = it(m, 0.1)
        out.append(('grid_s0.1', m, a, b))
    return out


# ---- L2-11: ROS2 の誤差と λ
def ros2_lambda_rows():
    rows = []
    for lam in (-1e2, -1e3, -1e4, -1e5, -1e6, -1e7):
        rows.append((lam, *[g(sr.pr_error(m, lam, 5)) for m in sr.METHODS]))
    return rows


# ---- L2-12: 誤差の判定に感度を入れる効果の許容誤差による変化
def sens_scan_rows():
    rows = []
    for rtol in (1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8):
        a = ss.adaptive((0,), rtol, rtol * 1e-3)
        b = ss.adaptive((0, 1), rtol, rtol * 1e-3)
        rows.append((rtol, a['steps'], g(a['max_y']), g(a['max_s']), b['steps'], g(b['max_y']), g(b['max_s'])))
    return rows


def main():
    write('l21_family2_other_problems.csv', ('problem', 'dt', 'midpoint', 'heun', 'ralston', 'midpoint_over_heun'), family2_rows())
    write('l21_dp_single_perturbation.csv', ('coefficient_plus_1_over_1000', 'order_of_5th_order_answer'), dp_perturb_rows())
    write('l22_trial10.csv', ('quantity', 'value'), trial10_rows())
    write('l22_plateau_rtol.csv', ('rtol', 'lambda', 'median_step_after_1s', 'lambda_times_step', 'accepted_steps'), plateau_rows())
    write('l24_ramp_start.csv', ('problem', 'k', 'max_error_dt_1_32', 'max_error_dt_1_64', 'observed_order'), ramp_rows())
    write('l25_rk4_stability.csv', ('n', 'steps', 'lambda_times_dt', 'rk4_max_error_blank_if_blown_up', 'lambda_max', 'stable_dt_2.7853_over_lambda'), rk4_stability_rows())
    write('l25_tolerance_cost.csv', ('n', 'target_error', 'method', 'steps', 'max_error', 'ops_dense', 'ops_tridiagonal'), tolerance_cost_rows())
    write('l25_simplified_newton.csv', ('jacobian', 'h', 'status', 'iterations', 'last_residual'), simplified_newton_rows())
    write('l29_output_scan.csv', ('outputs', 'stop_f_evals', 'dense_f_evals'), output_scan_rows())
    write('l210_gmres_scan.csv', ('case', 'm', 'iterations_none', 'iterations_ilu0'), gmres_scan_rows())
    write('l211_ros2_lambda.csv', ('lambda', 'backward_euler', 'ros2', 'radau2', 'radau3'), ros2_lambda_rows())
    write('l212_sensitivity_rtol_scan.csv', ('rtol', 'steps_y_only', 'max_error_y_y_only', 'max_error_s_y_only', 'steps_y_and_s', 'max_error_y_y_and_s', 'max_error_s_y_and_s'), sens_scan_rows())


if __name__ == '__main__':
    main()
