#!/usr/bin/env python3
"""Chapter 25: a toy two-part co-simulation master, stdlib only.

Part A is the room of chapter 10 (C1 = 1e6 J/K, the loss conductance G = 100 W/K).  Part B is a wall mass
(C2 = 4e6 J/K, an assumed value for this toy).  A and B are joined by G, so the only exchanged values are the
two temperatures:

    A:  C1 dT1/dt = G (u_A - T1)     u_A = T2   (read from B)
    B:  C2 dT2/dt = G (u_B - T2)     u_B = T1   (read from A)

Each part integrates exactly while its input is held for one communication step H, so the only error is the
coupling.  The master is either Jacobi (both use the values at the start of the step) or Gauss-Seidel
(one part runs first, the other uses its new value; both orders are run).  The exact solution is known:
d = T1 - T2 decays with lam = G (1/C1 + 1/C2), and C1 T1 + C2 T2 is constant.

The algebraic loop is a snapshot, not a time integration: A returns the heat flow q = G (T1 - Ts), B returns
the surface temperature Ts = T2 + Rs q, and each output depends on the other's input at the same time.

This is a Python calculation by this module.  No FMU, preCICE or OpenFOAM is run here.
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'controls'))
import fig_controls_step as ctl  # noqa: E402  (the plant of chapters 28 and 33)
import fig_room_control as room  # noqa: E402  (the RoomControl of chapter 10)

TOPIC = 'cosim-step'
CHAPTERS = ('book/chapters/25-cosimulation.md', 'book/exercises/25-cosimulation.md')
# copied from CI records; the strings must appear in the record file
RECORDED = (
    ('297.316667', 'src/Python/precice/README.md', 'S010'),
    ('5.68e-14', 'doc/reports/STATUS.md', 'run 42457940336'),
    ('5.68e-14', 'doc/reports/STATUS.md', 'run 42461793763'),
    ('308.944657', 'doc/reports/STATUS.md', 'run 42463173336'),
    ('2000', 'doc/reports/STATUS.md', 'run 42463173336'),
)

C1 = 1.0e6             # room heat capacity [J/K], chapter 10
C2 = 4.0e6             # wall mass [J/K], assumed for this toy
G = 100.0              # coupling conductance [W/K], the loss conductance of chapter 10
T1_0 = 17.0            # room [degC], chapter 28
T2_0 = 5.0             # wall, at the outside temperature of chapter 28 [degC]
T_END = 16000.0        # s, two time constants
H_LIST = (8000.0, 4000.0, 2000.0, 1000.0, 500.0, 250.0)
H_SHOWN = 1000.0
H_UNSTABLE = 20000.0
RS = (0.005, 0.02)     # surface resistance [K/W]: G*Rs = 0.5 and 2
OMEGA = 0.25           # under-relaxation of the loop
ITERATIONS = 10
TOL = 1.0e-3
LAM = G * (1.0 / C1 + 1.0 / C2)


def exact(t):
    mean = (C1 * T1_0 + C2 * T2_0) / (C1 + C2)
    d = (T1_0 - T2_0) * math.exp(-LAM * t)
    return mean + C2 / (C1 + C2) * d, mean - C1 / (C1 + C2) * d


def hold(t_self, u, c, h):
    """Exact solution of c dT/dt = G (u - T) over h with u held."""
    return u + (t_self - u) * math.exp(-G * h / c)


def step(a, b, h, mode):
    if mode == 'jacobi':
        return hold(a, b, C1, h), hold(b, a, C2, h)
    if mode == 'gs_ab':   # A first with the old T2, then B with the new T1
        a = hold(a, b, C1, h)
        return a, hold(b, a, C2, h)
    if mode == 'gs_ba':   # B first with the old T1, then A with the new T2
        b = hold(b, a, C2, h)
        return hold(a, b, C1, h), b
    raise ValueError(mode)


def run(h, mode):
    """Return (max error over the communication points [K], final T1 error [K], energy drift [J])."""
    n = round(T_END / h)
    if abs(n * h - T_END) > 1e-9:
        raise AssertionError('H must divide the horizon')
    a, b = T1_0, T2_0
    worst = 0.0
    for k in range(1, n + 1):
        a, b = step(a, b, h, mode)
        ea, eb = exact(k * h)
        worst = max(worst, abs(a - ea), abs(b - eb))
    return worst, a - exact(T_END)[0], C1 * (a - T1_0) + C2 * (b - T2_0)


def factors(h):
    """Per-step factor of d = T1 - T2: Jacobi with exact parts, Gauss-Seidel, Jacobi with one Euler step per part, true."""
    a1, a2 = G * h / C1, G * h / C2
    return {'jacobi': math.exp(-a1) + math.exp(-a2) - 1.0, 'gs': math.exp(-a1 - a2),
            'euler': 1.0 - LAM * h, 'true': math.exp(-LAM * h)}


def one_step_ratio(h, mode):
    a, b = step(T1_0, T2_0, h, mode)
    return (a - b) / (T1_0 - T2_0)


def euler_ratio(h):
    a = T1_0 + G * h / C1 * (T2_0 - T1_0)
    b = T2_0 + G * h / C2 * (T1_0 - T2_0)
    return (a - b) / (T1_0 - T2_0)


def loop_solution(rs):
    q = G * (T1_0 - T2_0) / (1.0 + G * rs)
    return q, T2_0 + rs * q


def loop_iterate(rs, omega, n):
    """q_{k+1} = (1 - omega) q_k + omega G (T1 - Ts_k), Ts_k = T2 + Rs q_k, from q_0 = 0; return [q_0 .. q_n]."""
    q = [0.0]
    for _ in range(n):
        ts = T2_0 + rs * q[-1]
        q.append((1.0 - omega) * q[-1] + omega * G * (T1_0 - ts))
    return q


def first_below(rs, omega):
    """Iterations until |q_k - q*| / q* < TOL, or None if the error grows."""
    qs, _ = loop_solution(rs)
    q = 0.0
    for k in range(1, 200):
        q = (1.0 - omega) * q + omega * G * (T1_0 - (T2_0 + rs * q))
        err = abs(q - qs) / qs
        if err < TOL:
            return k
        if err > 1e6:
            return None
    return None


def build(out):
    out = Path(out)
    # the plant is the one of chapters 10, 28 and 33
    if not (C1 == room.C == ctl.C and G == room.G == ctl.G and T1_0 == ctl.T0 and T2_0 == ctl.TOUT):
        raise AssertionError('the constants differ from chapters 10 and 28')

    # exact solution: conservation of C1 T1 + C2 T2, and the decay of the difference
    e0 = exact(0.0)
    if abs(e0[0] - T1_0) > 1e-12 or abs(e0[1] - T2_0) > 1e-12:
        raise AssertionError('exact(0) is not the initial state')
    for t in (0.0, 3000.0, T_END):
        a, b = exact(t)
        if abs(C1 * a + C2 * b - (C1 * T1_0 + C2 * T2_0)) > 1e-6:
            raise AssertionError('energy is not conserved by the exact solution')
    # the exact solution satisfies C1 dT1/dt = G (T2 - T1) (central difference)
    t, dt = 5000.0, 1e-3
    da = (exact(t + dt)[0] - exact(t - dt)[0]) / (2 * dt)
    if abs(C1 * da - G * (exact(t)[1] - exact(t)[0])) > 1e-4:
        raise AssertionError('exact solution does not solve the ODE')

    # error against H, first order
    rows = []
    for h in H_LIST:
        res = {m: run(h, m) for m in ('jacobi', 'gs_ab', 'gs_ba')}
        rows.append((h, res))
    for (h1, r1), (h2, r2) in zip(rows[:-1], rows[1:]):
        for m in r1:
            ratio = r2[m][0] / r1[m][0]
            if h1 <= 4000.0 and not 0.48 < ratio < 0.54:
                raise AssertionError(f'{m}: halving H changed the error by {ratio:.3f}, not about 0.5')
    shown = dict(rows)[H_SHOWN]
    half = dict(rows)[H_SHOWN / 2]
    if not (shown['gs_ab'][1] < 0 < shown['gs_ba'][1]):
        raise AssertionError('swapping the order should change the sign of the final error')
    with (out / 'cosim_error.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('H_s', 'steps', 'jacobi_max_K', 'gs_ab_max_K', 'gs_ba_max_K',
                    'jacobi_final_T1_K', 'gs_ab_final_T1_K', 'gs_ba_final_T1_K',
                    'jacobi_energy_J', 'gs_ab_energy_J', 'gs_ba_energy_J'))
        for h, r in rows:
            w.writerow((f'{h:.0f}', round(T_END / h), *(f'{r[m][0]:.5f}' for m in r), *(f'{r[m][1]:.5f}' for m in r),
                        *(f'{r[m][2]:.0f}' for m in r)))
    svgplot.line_chart(
        out / 'cosim_error.svg',
        [{'name': 'Jacobi', 'x': [h for h, _ in rows], 'y': [r['jacobi'][0] for _, r in rows]},
         {'name': 'Gauss-Seidel A first', 'x': [h for h, _ in rows], 'y': [r['gs_ab'][0] for _, r in rows]},
         {'name': 'Gauss-Seidel B first', 'x': [h for h, _ in rows], 'y': [r['gs_ba'][0] for _, r in rows]}],
        title='Master error against communication step H (toy, exact parts)',
        desc='Largest temperature error over the communication points of a room and a wall mass coupled by 100 W/K, 0 to 16000 s, against the communication step H. All three masters, Jacobi and Gauss-Seidel in both orders, give an error that is proportional to H: halving H halves the error.',
        x_label='communication step H (s)', y_label='largest error (K)', x_min=0.0, y_min=0.0)

    # per-step factor of the difference, and the explicit Euler limit
    for h in (500.0, 4000.0, 16000.0):
        f = factors(h)
        for key, mode in (('jacobi', 'jacobi'), ('gs', 'gs_ab'), ('gs', 'gs_ba')):
            if abs(one_step_ratio(h, mode) - f[key]) > 1e-12:
                raise AssertionError(f'one-step factor of {mode} differs from the formula at H = {h}')
        if abs(euler_ratio(h) - f['euler']) > 1e-12:
            raise AssertionError('Euler factor differs')
    h_limit = 2.0 / LAM
    if abs(factors(h_limit)['euler'] + 1.0) > 1e-12 or abs(euler_ratio(h_limit) + 1.0) > 1e-12:
        raise AssertionError('the Euler limit is not 2/lam')
    grid = [500.0 * i for i in range(0, 49)]
    fac = [factors(h) for h in grid]
    if any(abs(x['jacobi']) >= 1.0 for x in fac[1:]):
        raise AssertionError('the exact-part Jacobi factor must stay inside (-1, 1)')
    with (out / 'cosim_factor.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('H_s', 'true', 'gauss_seidel', 'jacobi_exact_parts', 'jacobi_euler_parts'))
        for h, x in zip(grid, fac):
            w.writerow((f'{h:.0f}', f'{x["true"]:.5f}', f'{x["gs"]:.5f}', f'{x["jacobi"]:.5f}', f'{x["euler"]:.5f}'))
    svgplot.line_chart(
        out / 'cosim_factor.svg',
        [{'name': 'true and Gauss-Seidel', 'x': grid, 'y': [x['true'] for x in fac]},
         {'name': 'Jacobi, exact parts', 'x': grid, 'y': [x['jacobi'] for x in fac]},
         {'name': 'Jacobi, Euler parts', 'x': grid, 'y': [x['euler'] for x in fac]}],
        title='Per-step factor of T1 - T2 against H (toy)',
        desc='Factor by which the temperature difference is multiplied in one communication step, 0 to 24000 s. The true factor and the Gauss-Seidel factor are the same curve. Jacobi with exact parts keeps falling, to minus 0.13 at 16000 s and minus 0.36 at 24000 s, and never reaches minus 1. Jacobi with one explicit Euler step per part falls below minus 1 beyond 16000 s, where the difference grows at every step. Dashed lines mark 1 and minus 1.',
        x_label='communication step H (s)', y_label='factor per step', x_min=0.0, x_max=24000.0, y_min=-2.0, y_max=1.0,
        hlines=((1.0, 'factor 1', '4 3', 12), (-1.0, 'factor -1', '4 3', -4)))

    # algebraic loop
    loops = {}
    for rs in RS:
        qs, ts = loop_solution(rs)
        rho = G * rs
        # the fixed point is the series conductance 1 / (1/G + Rs)
        if abs(qs - (T1_0 - T2_0) / (1.0 / G + rs)) > 1e-9 or abs(qs - G * (T1_0 - ts)) > 1e-9:
            raise AssertionError('loop solution differs from the series conductance')
        plain = loop_iterate(rs, 1.0, ITERATIONS)
        # the error is multiplied by -rho every iteration
        for k in range(ITERATIONS):
            if abs((plain[k + 1] - qs) + rho * (plain[k] - qs)) > 1e-9 * max(1.0, abs(plain[k] - qs)):
                raise AssertionError('the loop error is not multiplied by -rho')
        loops[rs] = {'q': qs, 'ts': ts, 'rho': rho, 'plain': plain, 'k': first_below(rs, 1.0)}
    relaxed = loop_iterate(RS[1], OMEGA, ITERATIONS)
    k_relaxed = first_below(RS[1], OMEGA)
    if not (loops[RS[0]]['k'] and loops[RS[1]]['k'] is None and k_relaxed):
        raise AssertionError('expected: converges at G Rs = 0.5, diverges at 2, converges with relaxation')
    qs2 = loops[RS[1]]['q']
    qs1 = loops[RS[0]]['q']

    def logerr(seq, qs):
        return [math.log10(max(abs(v - qs) / qs, 1e-12)) for v in seq]
    ks = list(range(ITERATIONS + 1))
    with (out / 'algebraic_loop.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('iteration', 'q_rho0.5_W', 'q_rho2_W', 'q_rho2_relaxed_W'))
        for k in ks:
            w.writerow((k, f'{loops[RS[0]]["plain"][k]:.2f}', f'{loops[RS[1]]["plain"][k]:.2f}', f'{relaxed[k]:.2f}'))
    svgplot.line_chart(
        out / 'algebraic_loop.svg',
        [{'name': 'G Rs = 0.5', 'x': ks, 'y': logerr(loops[RS[0]]['plain'], qs1)},
         {'name': 'G Rs = 2', 'x': ks, 'y': logerr(loops[RS[1]]['plain'], qs2)},
         {'name': 'G Rs = 2, relaxed 0.25', 'x': ks, 'y': logerr(relaxed, qs2)}],
        title='Fixed-point iteration of an algebraic loop (toy)',
        desc='Common logarithm of the relative error of the heat flow q against the iteration number, starting from zero. At G Rs = 0.5 the error is halved every iteration. At G Rs = 2 it doubles every iteration and the iteration diverges. At G Rs = 2 with an under-relaxation factor of 0.25 the error is multiplied by 0.25 every iteration.',
        x_label='iteration k', y_label='log10 of relative error', y_min=-4.0, y_max=4.0,
        hlines=((math.log10(TOL), 'tolerance 1e-3', '4 3', 12),))

    # equal capacities: the Jacobi exchange moves the same heat both ways, so C T1 + C T2 is conserved
    a, b = 19.0, 3.0
    for h in (250.0, 4000.0):
        na, nb = hold(a, b, C1, h), hold(b, a, C1, h)
        if abs((na + nb) - (a + b)) > 1e-12:
            raise AssertionError('equal-capacity Jacobi should conserve energy')
    # G Rs = 1: the plain iteration neither converges nor diverges
    mid = loop_iterate(0.01, 1.0, 4)
    q_mid = loop_solution(0.01)[0]
    if [round(v) for v in mid] != [0, 1200, 0, 1200, 0] or round(q_mid) != 600:
        raise AssertionError('G Rs = 1 should alternate between 0 and 1200 W around 600 W')
    if abs(loop_iterate(0.01, 0.5, 1)[1] - q_mid) > 1e-9:
        raise AssertionError('omega = 1/(1 + G Rs) should converge in one iteration')
    ratio_2000 = dict(rows)[2000.0]['jacobi'][0] / dict(rows)[1000.0]['jacobi'][0]

    f_h = factors(H_SHOWN)
    return {
        'amp10': f'{abs(1.0 - LAM * H_UNSTABLE) ** 10:.1f}', 'q_mid': f'{q_mid:.0f}',
        'j_2000': f'{dict(rows)[2000.0]["jacobi"][0]:.3f}', 'ratio_j': f'{1.0 / ratio_2000:.2f}',
        'lam': f'{LAM * 1e4:.2f}e-4', 'tau': f'{1.0 / LAM:.0f}', 'h_limit': f'{h_limit:.0f}', 'h_unstable': f'{H_UNSTABLE:.0f}',
        'f_unstable': f'{1.0 - LAM * H_UNSTABLE:.2f}',
        'mean': f'{(C1 * T1_0 + C2 * T2_0) / (C1 + C2):.1f}',
        't1_end': f'{exact(T_END)[0]:.3f}', 't2_end': f'{exact(T_END)[1]:.3f}',
        'h_shown': f'{H_SHOWN:.0f}', 'steps_shown': f'{round(T_END / H_SHOWN)}',
        'j_max': f'{shown["jacobi"][0]:.3f}', 'ab_max': f'{shown["gs_ab"][0]:.3f}', 'ba_max': f'{shown["gs_ba"][0]:.3f}',
        'j_half': f'{half["jacobi"][0]:.3f}', 'ab_half': f'{half["gs_ab"][0]:.3f}', 'ba_half': f'{half["gs_ba"][0]:.3f}',
        'ab_final': f'{shown["gs_ab"][1]:+.3f}', 'ba_final': f'{shown["gs_ba"][1]:+.3f}',
        'j_energy': f'{shown["jacobi"][2] / 1000.0:.0f}', 'ab_energy': f'{shown["gs_ab"][2] / 1000.0:.0f}',
        'ba_energy': f'{shown["gs_ba"][2] / 1000.0:.0f}', 'j_energy_half': f'{half["jacobi"][2] / 1000.0:.0f}',
        'f_j': f'{f_h["jacobi"]:.4f}', 'f_gs': f'{f_h["gs"]:.4f}', 'f_true': f'{f_h["true"]:.4f}',
        'f_j16': f'{factors(16000.0)["jacobi"]:.3f}',
        'q1': f'{qs1:.0f}', 'ts1': f'{loops[RS[0]]["ts"]:.0f}', 'q2': f'{qs2:.0f}', 'ts2': f'{loops[RS[1]]["ts"]:.0f}',
        'rho1': f'{loops[RS[0]]["rho"]:.1f}', 'rho2': f'{loops[RS[1]]["rho"]:.0f}',
        'k1': str(loops[RS[0]]['k']), 'k_relaxed': str(k_relaxed),
        'q2_k5': f'{loops[RS[1]]["plain"][5]:.0f}', 'g_series': f'{1.0 / (1.0 / G + RS[0]):.1f}',
        'omega_max': f'{2.0 / (1.0 + loops[RS[1]]["rho"]):.2f}',
    }


def CLAIMS(values):
    v = values
    return [v[k] for k in (
        'lam', 'tau', 'h_limit', 'h_unstable', 'f_unstable', 'mean', 't1_end', 'j_max', 'ab_max', 'ba_max', 'j_half',
        'ab_half', 'ba_half', 'ab_final', 'ba_final', 'j_energy', 'f_j', 'f_gs', 'f_true', 'q1', 'ts1', 'q2', 'ts2',
        'k1', 'k_relaxed', 'q2_k5', 'omega_max', 'amp10', 'q_mid', 'j_2000', 'g_series', 'ratio_j')]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
