#!/usr/bin/env python3
"""Optimization deep dive, level 2 (S138): L2-1 least squares (normal equations, QR, SVD, Tikhonov) and L2-2 constrained optimization
(KKT, penalty, augmented Lagrangian, SQP, log barrier).

The computations are in src/Python/optimization/lsq.py and kkt.py (standard library only).  The matrices are those of L1-10 (the response
surface of the chapter 36 room) and L1-3 (the Jacobian of the chapter 33 room); the room of L2-2 is the one of L3-4 (data/optimization-om/ is read,
never written).  This module writes data/optimization-l2/ (CSV and SVG; a folder of its own because
fig_optimization.py owns data/optimization/ and build_figures.py --check treats extra files there as stale) and says which numbers the two pages must contain.  It takes a few seconds.

    python3 src/Python/figures/fig_optimization_l2.py --rows      # print the table rows of the pages
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
import kkt  # noqa: E402
import lsq  # noqa: E402

TOPIC = 'optimization-l2'
CHAPTERS = ('book/deep-dive/optimization/l2-1-least-squares-qr-svd.md', 'book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md')
OM = ROOT / 'data/optimization-om'
MUS_PENALTY = (1.0, 10.0, 100.0, 1000.0, 10000.0)
MUS_BARRIER = (1.0, 0.1, 0.01, 0.001, 0.0001, 0.00001, 0.000001)
MUS_ROOM = (1.0, 0.1, 0.01, 0.001, 0.0001, 0.00001, 0.000001, 0.0000001)
EPS_SENS = (0.1, 0.01, 0.001, 0.0001)
CAP = 6.0
DELTA_CAP = 0.01
EDGE = 1e-3                         # a barrier solution within this of a bound is taken as active


def sci(x, digits=1):
    return f'{x:.{digits}e}'


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


# --- L2-1 -------------------------------------------------------------------------------------------------------------

def lsq_part(out):
    poly = lsq.polynomial_study()
    write_csv(out / 'lsq_poly.csv', ('design', 'degree', 'coefficients', 'cond_a', 'cond_ata', 'err_normal', 'err_qr', 'err_svd'),
              [(r['design'], r['degree'], r['coefficients'], sci(r['cond'], 2), sci(r['cond'] ** 2, 2), sci(r['normal'], 2), sci(r['qr'], 2), sci(r['svd'], 2)) for r in poly])
    row = lambda r: f"| {r['degree']} | {r['coefficients']} | {sci(r['cond'])} | {sci(r['cond'] ** 2)} | {sci(r['normal'])} | {sci(r['qr'])} | {sci(r['svd'])} |"
    lhs_rows = [row(r) for r in poly if r['design'] == 'lhs16']
    grid_rows = [row(r) for r in poly if r['design'] == 'grid100']
    grid = [r for r in poly if r['design'] == 'grid100']
    svgplot.line_chart(
        out / 'lsq_error.svg',
        [{'name': 'normal equations', 'x': [r['degree'] for r in grid], 'y': [math.log10(max(r['normal'], 1e-18)) for r in grid], 'color': '#c1121f', 'dash': '7 4'},
         {'name': 'Householder QR', 'x': [r['degree'] for r in grid], 'y': [math.log10(max(r['qr'], 1e-18)) for r in grid], 'color': '#1f6fb2'},
         {'name': 'SVD (Jacobi)', 'x': [r['degree'] for r in grid], 'y': [math.log10(max(r['svd'], 1e-18)) for r in grid], 'color': '#2a9d4b', 'dash': '2 3'}],
        title='Relative error of the polynomial coefficients against the polynomial degree',
        desc='log10 of the relative error of the fitted coefficients against a 90 digit reference, for the total degree 1 to 9 polynomial fitted to the 24 hour electricity of the room at the 100 points of a 10 by 10 grid. At degree 9 the normal equations keep about 3 digits and QR and SVD about 9.',
        x_label='polynomial degree', y_label='log10 of relative error')
    win = lsq.window_study()
    write_csv(out / 'lsq_window.csv', ('window_s', 'points', 'sigma_1', 'sigma_2', 'cond', 'weak_ln_g', 'weak_ln_c', 'normal_vs_qr'),
              [(r['window'], r['points'], f"{r['s1']:.4f}", f"{r['s2']:.4f}", f"{r['cond']:.2f}", f"{r['weak_g']:.4f}", f"{r['weak_c']:.4f}", sci(r['normal_vs_qr'], 1)) for r in win])
    win_rows = [f"| {r['window']} | {r['points']} | {r['s1']:.2f} | {r['s2']:.2f} | {r['cond']:.1f} | ({r['weak_g']:.2f}, {r['weak_c']:+.2f}) |" for r in win]
    rank = lsq.rank_study()
    s = rank['s']
    write_csv(out / 'lsq_rank.csv', ('method', 'lambda', 'x_q', 'x_g', 'x_c', 'null_component', 'linear_residual', 'sane'),
              [(r['method'], f"{r['lam']:g}", *(((f'{v:.6f}' for v in r['x'])) if r['method'] in ('svd_truncated', 'tikhonov') else ('', '', '')),
                f"{r['null']:.2e}" if r['method'] == 'tikhonov' else '', f"{r['linres']:.4f}" if r['method'] in ('svd_truncated', 'tikhonov') else '', int(r['ok']))
               for r in rank['rows']])
    by = {(r['method'], r['lam']): r for r in rank['rows']}
    step_rows = [f"| 特異値分解（σ3 を 0 とみなす） | {', '.join(f'{v:+.4f}' for v in by[('svd_truncated', 0.0)]['x'])} | 0 | {by[('svd_truncated', 0.0)]['linres']:.4f} |"]
    for lam in lsq.STEP_LAMBDAS:
        r = by[('tikhonov', lam)]
        step_rows.append(f"| ティホノフ λ = {lam:g} | {', '.join(f'{v:+.4f}' for v in r['x'])} | {abs(r['null']):.0e} | {r['linres']:.4f} |")
    ridge = lsq.ridge_study()
    write_csv(out / 'lsq_ridge.csv', ('degree', 'lambda', 'train_rms_kwh', 'validation_rms_kwh', 'coefficient_norm'),
              [(r['degree'], f"{r['lam']:g}", f"{r['train']:.4f}", f"{r['valid']:.4f}", f"{r['norm']:.2f}") for r in ridge])
    ridge_rows = [f"| {r['degree']} 次 | {r['lam']:g} | {r['train']:.3f} | {r['valid']:.3f} | {r['norm']:.1f} |" for r in ridge]
    return {'lsq_lhs_rows': lhs_rows, 'lsq_grid_rows': grid_rows, 'lsq_win_rows': win_rows, 'lsq_step_rows': step_rows, 'lsq_ridge_rows': ridge_rows,
            'lsq_s1': f'{s[0]:.2f}', 'lsq_s2': f'{s[1]:.2f}', 'lsq_s3': sci(s[2], 1), 'lsq_null': f'{rank["null"][0]:.3f}',
            'lsq_normal_sane': str(by[('normal', 0.0)]['ok']), 'lsq_qr_sane': str(by[('qr', 0.0)]['ok']),
            'lsq_normal_vs_qr_max': sci(max(r['normal_vs_qr'] for r in win), 0), 'lsq_weak_sd': f"{lsq.idf.SIGMA / win[0]['s2']:.2f}"}


# --- L2-2 -------------------------------------------------------------------------------------------------------------

def problem_part(out):
    x, lam, fv = kkt.reference()
    sens = []
    for eps in EPS_SENS:
        dq = kkt.sensitivity(eps)
        sens.append((eps, dq))
    write_csv(out / 'kkt_reference.csv', ('item', 'value'),
              [('x', f'{x[0]:.8f}'), ('y', f'{x[1]:.8f}'), ('lambda', f'{lam:.8f}'), ('f', f'{fv:.8f}'), ('g', sci(kkt.g(x), 1)),
               ('unconstrained_x', '2'), ('unconstrained_y', '1')] + [(f'df_deps_{e:g}', f'{d:.8f}') for e, d in sens])
    sens_rows = [f'| {e:g} | {d:.6f} | {-lam:.6f} | {sci(abs(d + lam), 1)} |' for e, d in sens]
    pen = kkt.penalty_path(MUS_PENALTY)
    write_csv(out / 'kkt_penalty.csv', ('mu', 'x', 'y', 'violation', 'f', 'lambda_estimate', 'cond_hessian', 'newton_steps'),
              [(f"{r['mu']:g}", f"{r['x'][0]:.6f}", f"{r['x'][1]:.6f}", sci(r['violation'], 3), f"{r['f']:.6f}", f"{r['lam_est']:.6f}", f"{r['cond']:.1f}", r['steps']) for r in pen])
    pen_rows = [f"| {r['mu']:g} | {sci(r['violation'])} | {r['f']:.4f} | {r['lam_est']:.4f} | {r['cond']:.0f} | {r['steps']} |" for r in pen]
    al = kkt.augmented_lagrangian()
    write_csv(out / 'kkt_auglag.csv', ('k', 'x', 'y', 'violation', 'lambda', 'newton_steps'),
              [(r['k'], f"{r['x'][0]:.6f}", f"{r['x'][1]:.6f}", sci(r['violation'], 3), f"{r['lam']:.6f}", r['steps']) for r in al])
    al_rows = [f"| {r['k']} | {sci(r['violation'])} | {r['lam']:.5f} | {r['steps']} |" for r in al[:6]]
    sq = kkt.sqp()
    write_csv(out / 'kkt_sqp.csv', ('k', 'x', 'y', 'lambda', 'kkt_residual'),
              [(r['k'], f"{r['x'][0]:.8f}", f"{r['x'][1]:.8f}", f"{r['lam']:.8f}", sci(r['kkt'], 2)) for r in sq])
    sq_rows = [f"| {r['k']} | {r['x'][0]:.6f} | {r['x'][1]:.6f} | {r['lam']:.6f} | {sci(r['kkt'])} |" for r in sq[:6]]
    bar = kkt.barrier_path(MUS_BARRIER)
    write_csv(out / 'kkt_barrier.csv', ('mu', 'x', 'y', 'g', 'f', 'gap', 'lambda_estimate', 'newton_steps'),
              [(f"{r['mu']:g}", f"{r['x'][0]:.6f}", f"{r['x'][1]:.6f}", sci(r['g'], 3), f"{r['f']:.6f}", sci(r['gap'], 3), f"{r['lam_est']:.6f}", r['steps']) for r in bar])
    bar_rows = [f"| {r['mu']:g} | {sci(r['g'])} | {sci(r['gap'])} | {r['lam_est']:.4f} | {r['steps']} |" for r in bar]
    svgplot.line_chart(
        out / 'kkt_barrier.svg',
        [{'name': 'log barrier: f - f*', 'x': [-math.log10(r['mu']) for r in bar], 'y': [math.log10(r['gap']) for r in bar], 'color': '#1f6fb2'},
         {'name': 'penalty: violation g', 'x': [math.log10(r['mu']) for r in pen], 'y': [math.log10(r['violation']) for r in pen], 'color': '#c1121f', 'dash': '7 4'}],
        title='Distance from the constrained solution of the 2 variable problem as the method parameter tightens',
        desc='log10 of the gap f - f* of the log barrier method against log10 of 1/mu for mu = 1 down to 1e-6, and log10 of the violation of the quadratic penalty method against log10 of mu for mu = 1 up to 1e4. The barrier gap falls by one decade per decade of mu, from the feasible side; the penalty violation falls by one decade per decade of mu, from the infeasible side.',
        x_label='tightening: log10 of 1/mu (barrier), log10 of mu (penalty)', y_label='log10 of gap or violation')
    return {'kkt_x': f'{x[0]:.4f}', 'kkt_y': f'{x[1]:.4f}', 'kkt_lam': f'{lam:.4f}', 'kkt_f': f'{fv:.4f}', 'kkt_sens_rows': sens_rows, 'kkt_pen_rows': pen_rows,
            'kkt_al_rows': al_rows, 'kkt_sqp_rows': sq_rows, 'kkt_bar_rows': bar_rows, 'kkt_sqp_final': sci(sq[-1]['kkt'], 0),
            'kkt_pen_steps_max': str(max(r['steps'] for r in pen)), 'kkt_bar_steps_max': str(max(r['steps'] for r in bar)),
            'kkt_bar_ratio': f"{bar[-1]['gap'] / bar[-1]['mu']:.2f}"}


def room_part(out):
    room = kkt.Room()
    q, rows, total = kkt.room_barrier(room, CAP, MUS_ROOM)
    write_csv(out / 'kkt_room_barrier.csv', ('mu', 'newton_steps', 'cost', 'distance_to_bound', 'max_multiplier_estimate'),
              [(f"{r['mu']:g}", r['steps'], f"{r['cost']:.6f}", sci(r['dist'], 2), f"{r['lam_max']:.4f}") for r in rows])
    room_rows = [f"| {r['mu']:g} | {r['steps']} | {r['cost']:.4f} | {sci(r['dist'])} | {r['lam_max']:.4f} |" for r in rows]
    up = [k for k in range(room.n) if q[k] > CAP - EDGE]
    low = [k for k in range(room.n) if q[k] < EDGE]
    qk, nu_up, nu_low, jk = kkt.room_kkt(room, CAP, up, low)
    free = [k for k in range(room.n) if k not in up and k not in low]
    gradient = room.gradient(qk)
    # KKT check: stationarity on the free set, signs of the multipliers, feasibility of the free set
    stationarity = max(abs(gradient[k]) for k in free)
    holds = all(v >= 0.0 for v in nu_up.values()) and all(0.0 < qk[k] < CAP for k in free)
    est = sum(rows[-1]['mu'] / (CAP - q[k]) for k in up)
    sums = {}
    for cap in (CAP - DELTA_CAP, CAP, CAP + DELTA_CAP):
        qq, nu, _, jj = kkt.room_kkt(room, cap, up, low)
        ok = all(v >= 0.0 for v in nu.values()) and all(0.0 < qq[k] < cap for k in free)
        sums[cap] = (jj, ok)
    dj = (sums[CAP + DELTA_CAP][0] - sums[CAP - DELTA_CAP][0]) / (2.0 * DELTA_CAP)
    nu_sum = sum(nu_up.values())
    write_csv(out / 'kkt_room_multipliers.csv', ('k', 'time_h', 'q_barrier', 'q_kkt', 'nu_upper'),
              [(k + 1, f'{(k + 1) * room.dt:.2f}', f'{q[k]:.6f}', f'{qk[k]:.6f}', f'{nu_up[k]:.6f}' if k in nu_up else '0') for k in range(room.n)])
    svgplot.line_chart(
        out / 'kkt_room_nu.svg',
        [{'name': 'multiplier of q <= 6', 'x': [(k + 1) * room.dt for k in up], 'y': [nu_up[k] for k in up], 'color': '#1f6fb2'}],
        title='Lagrange multipliers of the heater limit q <= 6 kW in the first hours of the room problem',
        desc=f'The multiplier of the upper bound of each of the {len(up)} intervals where the heater is at its limit of 6 kW, against the time of the interval from 0.25 h to 8 h. All are positive.',
        x_label='time (h)', y_label='multiplier (cost per kW)')
    omc = {r['case'] + ',' + r['np']: r for r in read_csv(OM / 'opt_runs.csv')}['room_mayer,1']
    omq = read_csv(OM / 'opt_room_q.csv')
    omc_active = sum(1 for r in omq if float(r['q_omc_np1']) > CAP - EDGE)
    omc_max = max(float(r['q_omc_np1']) for r in omq)
    write_csv(out / 'kkt_room_summary.csv', ('item', 'value'),
              [('cap_kw', f'{CAP:g}'), ('active_upper', len(up)), ('active_lower', len(low)), ('last_active_time_h', f'{(up[-1] + 1) * room.dt:.2f}'),
               ('cost_kkt', f'{jk:.8f}'), ('cost_barrier_last', f"{rows[-1]['cost']:.8f}"), ('newton_steps_total', total),
               ('nu_min', f'{min(nu_up.values()):.6f}'), ('nu_max', f'{max(nu_up.values()):.6f}'), ('nu_sum', f'{nu_sum:.6f}'),
               ('barrier_multiplier_sum', f'{est:.6f}'), ('dJ_dcap_central', f'{dj:.6f}'), ('stationarity_free', sci(stationarity, 2)),
               ('ipopt_iterations', omc['iterations']), ('ipopt_objective', omc['ipopt_objective']), ('omc_active', omc_active), ('omc_q_max', f'{omc_max:.7f}')])
    return {'room_rows': room_rows, 'room_active': str(len(up)), 'room_last': f'{(up[-1] + 1) * room.dt:.2f}', 'room_free': str(len(free)), 'room_low': str(len(low)),
            'room_cost': f'{jk:.5f}', 'room_cost_barrier': f"{rows[-1]['cost']:.5f}", 'room_steps': str(total), 'room_nu_min': f'{min(nu_up.values()):.4f}',
            'room_nu_max': f'{max(nu_up.values()):.4f}', 'room_nu_sum': f'{nu_sum:.4f}', 'room_est_sum': f'{est:.4f}', 'room_dj': f'{-dj:.4f}',
            'room_holds': str(holds), 'room_sets_ok': str(all(ok for _, ok in sums.values())), 'room_stationarity': sci(stationarity, 0),
            'ipopt_iterations': omc['iterations'], 'ipopt_objective': f"{float(omc['ipopt_objective']):.4f}", 'omc_active': str(omc_active),
            'omc_q_max': f'{omc_max:.7f}', 'room_gap_ratio': f"{(rows[3]['cost'] - jk) / rows[3]['mu']:.1f}"}


def build(out):
    out = Path(out)
    values = {}
    for part in (lsq_part, problem_part, room_part):
        values.update(part(out))
    (out / 'README.md').write_text('\n'.join([
        '# data/optimization-l2', '',
        'Results of the L2 pages of the optimization deep dive (L2-1 least squares, L2-2 KKT, SQP and interior point), standard library Python only, no random numbers.', '',
        '- How: `python3 src/Python/figures/fig_optimization_l2.py` (a few seconds). Code: src/Python/optimization/lsq.py and kkt.py.',
        '- lsq_poly.csv: the polynomial response surface of L1-10 on its 16 points (lhs16) and on a 10 x 10 grid (grid100); errors are against a 90 digit decimal reference.',
        '- lsq_rank.csv keeps no numbers for the normal equations and QR on the rank deficient matrix: they are decided by rounding and change with the platform. Only whether the result is sane is stored.',
        '- kkt_room_*.csv: the room of L3-4 (data/optimization-om/, read only) solved by a log barrier and by one KKT solve.', ''
    ]), encoding='utf-8')
    return values


def CLAIMS(values):
    v = values
    claims = v['lsq_lhs_rows'] + v['lsq_grid_rows'] + v['lsq_win_rows'] + v['lsq_step_rows'] + v['lsq_ridge_rows']
    claims += [v['lsq_s1'], v['lsq_s2'], v['lsq_s3'], v['lsq_null'], v['lsq_weak_sd']]
    claims += [v['kkt_x'], v['kkt_y'], v['kkt_lam'], v['kkt_f']] + v['kkt_sens_rows'] + v['kkt_pen_rows'] + v['kkt_al_rows'] + v['kkt_sqp_rows'] + v['kkt_bar_rows']
    claims += v['room_rows'] + [v['room_active'], v['room_last'], v['room_free'], v['room_cost'], v['room_steps'], v['room_nu_min'], v['room_nu_max'],
                                v['room_nu_sum'], v['room_est_sum'], v['room_dj'], v['ipopt_iterations'], v['ipopt_objective'], v['omc_active'], v['omc_q_max']]
    seen = []
    for c in claims:
        if c not in seen:
            seen.append(c)
    return seen


if __name__ == '__main__':
    if '--rows' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for name, value in build(Path(tmp)).items():
                print(f'## {name}')
                print('\n'.join(value) if isinstance(value, list) else value)
    else:
        svgplot.main(build, TOPIC)
