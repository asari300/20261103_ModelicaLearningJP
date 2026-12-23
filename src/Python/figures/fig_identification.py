#!/usr/bin/env python3
"""Gain estimation, 1R1C identification, sensitivity and balance residual, stdlib only.

The plant is the RoomControl room of chapter 10 (C = 1e6 J/K, G = 100 W/K, 5 degC outside),
heated with 1500 W (u = 0.5 of chapter 28) from the outside temperature.  The "measurements"
are synthetic: the exact step response plus uniform noise of +-0.2 K drawn from
random.Random(SEED).random(), whose sequence Python guarantees for an integer seed.

estimate_gain comes from src/Python/controls/learning.py (read only).  The 1R1C fit is a
closed-form least squares in (Tinf, B) for a given tau and a golden-section search over tau.
"""
import csv
import math
import random
import statistics
import sys
from pathlib import Path

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'controls'))
from learning import estimate_gain  # noqa: E402

import fig_controls_step as ctl  # noqa: E402  (chapter 28: same plant)
import fig_room_control as room  # noqa: E402  (chapter 10: the Modelica RoomControl)

TOPIC = 'identification'
CHAPTERS = ('book/chapters/33-validation.md', 'book/exercises/33-validation.md')

C = 1.0e6              # heat capacity [J/K]
G = 100.0              # loss conductance [W/K]
TOUT = 5.0             # outside air [degC]
Q = 0.5 * room.QMAX    # heater power of the step test, u = 0.5 [W]
SAMPLE = 600.0         # sampling interval [s]
STOP = 21600.0         # test length [s]
HALF = 0.2             # half width of the uniform noise [K]
SEED = 33              # chapter number; the other runs use SEED + 1 ... + 4
REPS = 1000            # Monte Carlo repetitions
TAU_RANGE = (1000.0, 100000.0)
GAIN_P_REL = 0.02      # power uncertainty of example 1 (relative half width)
WINDOWS = tuple(range(300, 9001, 300))      # estimate_gain windows [s]
WINDOWS_SHOWN = (300, 600, 1800, 3600, 7200)
SENS_TIMES = (600.0, 3600.0, 10000.0, 21600.0, 43200.0)
FD_STEPS = (1e-1, 1e-2, 1e-3, 1e-4)        # relative steps of the finite difference table
BALANCE_STEPS = (3600, 1800, 600, 300)     # sampling intervals of the balance table [s]
G_WRONG = (1.01, 1.10)                     # wrong G for the balance residual


def plant_check():
    """The plant is that of chapters 10 and 28, not a copy that can drift."""
    if not (C == room.C == ctl.C and G == room.G == ctl.G and ctl.TOUT == TOUT
            and abs(room.TOUT - 273.15 - TOUT) < 1e-9 and 0.5 * ctl.QMAX == Q):
        raise AssertionError('the plant differs from fig_room_control or fig_controls_step')


def response(t, c=C, g=G):
    """T(t) for C*dT/dt = g*(TOUT - T) + Q from T(0) = TOUT."""
    return TOUT + Q / g * (1.0 - math.exp(-t * g / c))


def noise(rng):
    return (2.0 * rng.random() - 1.0) * HALF


def sample_times():
    return [SAMPLE * k for k in range(int(round(STOP / SAMPLE)) + 1)]


def measure(rng):
    return [response(t) + noise(rng) for t in sample_times()]


def fit_1r1c(ts, y):
    """Least squares for y = Tinf + B*exp(-t/tau): closed form in (Tinf, B), golden section in tau."""
    n = len(ts)

    def linear(tau):
        e = [math.exp(-t / tau) for t in ts]
        se, see = sum(e), sum(x * x for x in e)
        sy, sey = sum(y), sum(a * b for a, b in zip(e, y))
        det = n * see - se * se
        tinf = (see * sy - se * sey) / det
        b = (n * sey - se * sy) / det
        return sum((v - tinf - b * x) ** 2 for v, x in zip(y, e)), tinf, b

    lo, hi = TAU_RANGE
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    a, b_ = hi - phi * (hi - lo), lo + phi * (hi - lo)
    fa, fb = linear(a)[0], linear(b_)[0]
    for _ in range(80):
        if fa < fb:
            hi, b_, fb = b_, a, fa
            a = hi - phi * (hi - lo)
            fa = linear(a)[0]
        else:
            lo, a, fa = a, b_, fb
            b_ = lo + phi * (hi - lo)
            fb = linear(b_)[0]
    tau = (lo + hi) / 2.0
    sse, tinf, b = linear(tau)
    g = Q / (tinf - TOUT)
    return {'tau': tau, 'tinf': tinf, 'b': b, 'sse': sse, 'g': g, 'c': tau * g,
            'rms': math.sqrt(sse / (n - 3))}


def sensitivities(t, c=C, g=G):
    """Scaled sensitivities p*dT/dp [K] from the closed form; x = t*g/c."""
    x = t * g / c
    e = math.exp(-x)
    return -Q / g * (1.0 - e - x * e), -Q / g * x * e


def fd_scaled(t, name, h, central=True):
    """Finite difference of T(t) with respect to ln(p) (= p*dT/dp), relative step h."""
    def temp(k):
        return response(t, C * k, G) if name == 'c' else response(t, C, G * k)
    if central:
        return (temp(1.0 + h) - temp(1.0 - h)) / (2.0 * h)
    return (temp(1.0 + h) - temp(1.0)) / h


def trapezoid(ts, y):
    return sum((ts[i + 1] - ts[i]) * (y[i] + y[i + 1]) / 2.0 for i in range(len(ts) - 1))


def balance_residual(ts, y, g=G, c=C):
    """Storage change - boundary heat - generated heat [J]; boundary heat = integral of g*(TOUT - T)."""
    stored = c * (y[-1] - y[0])
    boundary = -g * trapezoid(ts, [v - TOUT for v in y])
    return stored - boundary - Q * (ts[-1] - ts[0])


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def percentile(sorted_values, p):
    return sorted_values[int(round(p * (len(sorted_values) - 1)))]


def build(out):
    out = Path(out)
    plant_check()
    tau = C / G
    ts = sample_times()
    values = {'tau_s': f'{tau:.0f}', 'q_w': f'{Q:.0f}', 'tinf_true': f'{TOUT + Q / G:.0f}',
              'samples': str(len(ts)), 'sigma': f'{HALF / math.sqrt(3.0):.3f}'}

    # 1. gain estimation and error propagation (the example of the old chapter: 20 -> 22 degC, 2 s, 1 W)
    g0 = estimate_gain(20.0, 22.0, 2.0, 1.0)
    g_lo = estimate_gain(20.0, 20.0 + 1.8, 2.0, 1.0)
    g_hi = estimate_gain(20.0, 20.0 + 2.2, 2.0, 1.0)
    p_lo = estimate_gain(20.0, 20.0 + 1.8, 2.0, 1.0 + GAIN_P_REL)
    p_hi = estimate_gain(20.0, 20.0 + 2.2, 2.0, 1.0 - GAIN_P_REL)
    u_dt = HALF / math.sqrt(3.0) / 2.0
    u_p = GAIN_P_REL / math.sqrt(3.0)
    u_rel = math.hypot(u_dt, u_p)
    rng = random.Random(SEED + 1)
    mc = []
    for _ in range(REPS):
        dt_k = 2.0 + noise(rng)
        power = 1.0 + GAIN_P_REL * (2.0 * rng.random() - 1.0)
        mc.append(estimate_gain(20.0, 20.0 + dt_k, 2.0, power))
    mc_sorted = sorted(mc)
    write_csv(out / 'gain_propagation.csv', ('case', 'g_low', 'g_high', 'note'), [
        ('dT +-0.2 K', f'{g_lo:.3f}', f'{g_hi:.3f}', 'worst case'),
        ('dT +-0.2 K, P +-2 %', f'{p_lo:.3f}', f'{p_hi:.3f}', 'worst case corners'),
        ('Monte Carlo 2.5 / 97.5 %', f'{percentile(mc_sorted, 0.025):.3f}', f'{percentile(mc_sorted, 0.975):.3f}', f'{REPS} runs'),
        ('standard uncertainty', f'{u_rel:.4f}', f'{statistics.stdev(mc):.4f}', 'quadrature, Monte Carlo'),
    ])
    values.update({
        'g0': f'{g0:.0f}', 'g_lo': f'{g_lo:.1f}', 'g_hi': f'{g_hi:.1f}',
        'rel_dt': f'{HALF / 2.0 * 100:.0f}', 'rel_sum': f'{(HALF / 2.0 + GAIN_P_REL) * 100:.0f}',
        'lin_lo': f'{1 - HALF / 2.0 - GAIN_P_REL:.2f}', 'lin_hi': f'{1 + HALF / 2.0 + GAIN_P_REL:.2f}',
        'p_lo': f'{p_lo:.3f}', 'p_hi': f'{p_hi:.3f}',
        'u_dt_pct': f'{u_dt * 100:.2f}', 'u_p_pct': f'{u_p * 100:.2f}', 'u_g': f'{u_rel:.4f}',
        'mc_std': f'{statistics.stdev(mc):.4f}', 'mc_mean': f'{statistics.mean(mc):.3f}',
        'mc_lo': f'{percentile(mc_sorted, 0.025):.3f}', 'mc_hi': f'{percentile(mc_sorted, 0.975):.3f}',
        'mc_min': f'{mc_sorted[0]:.3f}', 'mc_max': f'{mc_sorted[-1]:.3f}',
    })

    # 2. estimate_gain on the room: g = 1/C when losses are neglected; window against bias and noise
    g_true = 1.0 / C
    rng = random.Random(SEED + 2)
    rows, curves = [], {'w': [], 'bias': [], 'noise': [], 'rmse': []}
    for w in WINDOWS:
        exact = estimate_gain(response(0.0), response(float(w)), float(w), Q)
        bias = (exact / g_true - 1.0) * 100.0
        s = w / tau
        formula = ((1.0 - math.exp(-s)) / s - 1.0) * 100.0
        if abs(bias - formula) > 1e-9:
            raise AssertionError('window bias differs from (1 - exp(-s))/s - 1')
        est = [estimate_gain(response(0.0) + noise(rng), response(float(w)) + noise(rng), float(w), Q) for _ in range(REPS)]
        spread = statistics.stdev(est) / g_true * 100.0
        rmse = math.hypot(bias, spread)
        rows.append((w, bias, spread, rmse, response(float(w)) - response(0.0), 1.0 / exact))
        curves['w'].append(float(w))
        curves['bias'].append(abs(bias))
        curves['noise'].append(spread)
        curves['rmse'].append(rmse)
    write_csv(out / 'gain_window.csv', ('window_s', 'bias_pct', 'noise_std_pct', 'rmse_pct', 'delta_t_k', 'c_estimate_j_per_k'),
              [(f'{w:.0f}', f'{b:.2f}', f'{n:.2f}', f'{r:.2f}', f'{d:.3f}', f'{c:.0f}') for w, b, n, r, d, c in rows])
    svgplot.line_chart(
        out / 'window.svg',
        [{'name': 'bias (abs)', 'x': curves['w'], 'y': curves['bias']},
         {'name': 'noise (std)', 'x': curves['w'], 'y': curves['noise']},
         {'name': 'total (rms)', 'x': curves['w'], 'y': curves['rmse']}],
        title='Gain estimate 1/C: window length against bias and noise',
        desc='Relative error of estimate_gain on the 1R1C room against the window length. The bias from neglected losses grows with the window; the noise falls. The total has a minimum.',
        x_label='window (s)', y_label='relative error (%)', y_min=0.0, y_max=40.0)
    best = min(rows, key=lambda r: r[3])
    shown = {w: (b, n, r, d, c) for w, b, n, r, d, c in rows if w in WINDOWS_SHOWN}
    values.update({
        'c_true': f'{C:.0f}',
        'window': {str(w): {'bias': f'{b:.1f}', 'noise': f'{n:.1f}', 'rmse': f'{r:.1f}', 'dt': f'{d:.2f}', 'c': f'{c:.0f}'}
                   for w, (b, n, r, d, c) in shown.items()},
        'best_window': f'{best[0]:.0f}', 'best_rmse': f'{best[3]:.1f}',
    })

    # 3. 1R1C identification on the synthetic data
    ideal = fit_1r1c(ts, [response(t) for t in ts])
    if abs(ideal['g'] / G - 1) > 1e-6 or abs(ideal['c'] / C - 1) > 1e-6 or ideal['sse'] > 1e-12:
        raise AssertionError('the fit does not recover the parameters from noise-free data')
    rng = random.Random(SEED)
    y = measure(rng)
    f = fit_1r1c(ts, y)
    fine = [float(t) for t in range(0, int(STOP) + 1, 100)]
    write_csv(out / 'fit.csv', ('time_s', 'measured_c', 'true_c', 'fit_c', 'residual_k'),
              [(f'{t:.0f}', f'{v:.3f}', f'{response(t):.3f}', f'{f["tinf"] + f["b"] * math.exp(-t / f["tau"]):.3f}',
                f'{v - f["tinf"] - f["b"] * math.exp(-t / f["tau"]):.3f}') for t, v in zip(ts, y)])
    fit_curve = [f['tinf'] + f['b'] * math.exp(-t / f['tau']) for t in fine]
    svgplot.line_chart(
        out / 'fit.svg',
        [{'name': 'measured (synthetic)', 'x': ts, 'y': y, 'kind': 'scatter', 'color': '#2a9d8f'},
         {'name': 'true response', 'x': fine, 'y': [response(t) for t in fine], 'color': '#1f6fb2'},
         {'name': 'least squares fit', 'x': fine, 'y': fit_curve, 'color': '#c1121f', 'dash': '7 4'}],
        title='1R1C step test: synthetic data and least squares fit',
        desc='Room temperature after a 1500 W heater step from 5 degC, sampled every 600 s with uniform noise of +-0.2 K, the exact response and the fitted exponential. The curves are close.',
        x_label='time (s)', y_label='temperature (degC)', y_min=4.0, y_max=21.0)
    resid = [v - f['tinf'] - f['b'] * math.exp(-t / f['tau']) for t, v in zip(ts, y)]
    svgplot.line_chart(
        out / 'residual.svg',
        [{'name': 'residual of the fit', 'x': ts, 'y': resid, 'kind': 'scatter', 'color': '#c1121f'}],
        title='1R1C fit: residual of the measurement minus the fit',
        desc='Residuals of the 37 synthetic samples about the fit; they scatter within about +-0.2 K without a trend.',
        x_label='time (s)', y_label='residual (K)', y_min=-1.5 * HALF, y_max=1.5 * HALF,
        hlines=((0.0, '', '', 0), (HALF, f'+{HALF:g} K', '4 3', -4), (-HALF, f'-{HALF:g} K', '4 3', 12)))
    rng = random.Random(SEED + 3)
    runs = []
    for _ in range(REPS):
        r = fit_1r1c(ts, measure(rng))
        runs.append((r['g'], r['c'], r['tau'], r['tinf']))
    stats = {}
    for i, name in enumerate(('g', 'c', 'tau', 'tinf')):
        col = [r[i] for r in runs]
        stats[name] = (statistics.mean(col), statistics.stdev(col), min(col), max(col))
    write_csv(out / 'fit_monte_carlo.csv', ('parameter', 'true', 'single_fit', 'mc_mean', 'mc_std', 'mc_min', 'mc_max'),
              [('G [W/K]', f'{G:.1f}', f'{f["g"]:.2f}', f'{stats["g"][0]:.2f}', f'{stats["g"][1]:.2f}', f'{stats["g"][2]:.2f}', f'{stats["g"][3]:.2f}'),
               ('C [J/K]', f'{C:.0f}', f'{f["c"]:.0f}', f'{stats["c"][0]:.0f}', f'{stats["c"][1]:.0f}', f'{stats["c"][2]:.0f}', f'{stats["c"][3]:.0f}'),
               ('tau [s]', f'{tau:.0f}', f'{f["tau"]:.0f}', f'{stats["tau"][0]:.0f}', f'{stats["tau"][1]:.0f}', f'{stats["tau"][2]:.0f}', f'{stats["tau"][3]:.0f}'),
               ('Tinf [degC]', f'{TOUT + Q / G:.2f}', f'{f["tinf"]:.2f}', f'{stats["tinf"][0]:.2f}', f'{stats["tinf"][1]:.3f}', f'{stats["tinf"][2]:.2f}', f'{stats["tinf"][3]:.2f}')])
    rounded_g = Q / (round(f['tinf'], 2) - TOUT)    # G from the rounded T_inf printed in the chapter
    values.update({
        'fit_g':f'{f["g"]:.2f}', 'fit_c': f'{f["c"]:.0f}', 'fit_tau': f'{f["tau"]:.0f}', 'fit_tinf': f'{f["tinf"]:.2f}',
        'fit_g_err': f'{(f["g"] / G - 1) * 100:.2f}', 'fit_c_err': f'{(f["c"] / C - 1) * 100:.2f}',
        'fit_tau_err': f'{(f["tau"] / tau - 1) * 100:.2f}',
        'fit_rms': f'{f["rms"]:.3f}', 'fit_sse': f'{f["sse"]:.3f}', 'fit_b': f'{f["b"]:.2f}',
        'resid_max': f'{max(abs(r) for r in resid):.3f}',
        'g_rounded': f'{rounded_g:.2f}', 'c_rounded': f'{rounded_g * round(f["tau"]):.0f}',
        'mc_g': (f'{stats["g"][0]:.2f}', f'{stats["g"][1]:.2f}', f'{stats["g"][1] / G * 100:.2f}'),
        'mc_c': (f'{stats["c"][0]:.0f}', f'{stats["c"][1]:.0f}', f'{stats["c"][1] / C * 100:.2f}'),
        'mc_tau': (f'{stats["tau"][0]:.0f}', f'{stats["tau"][1]:.0f}', f'{stats["tau"][1] / tau * 100:.2f}'),
        'mc_tinf': (f'{stats["tinf"][0]:.2f}', f'{stats["tinf"][1]:.3f}'),
    })

    # 4. sensitivity: closed form against a central finite difference
    worst = 0.0
    sens_rows = []
    for t in SENS_TIMES:
        sg, sc = sensitivities(t)
        for name, exact in (('g', sg), ('c', sc)):
            worst = max(worst, abs(fd_scaled(t, name, 1e-4) - exact) / abs(exact))
        if abs(sg + sc + (response(t) - TOUT)) > 1e-9:
            raise AssertionError('S_G + S_C must equal -(T - Tout)')
        sens_rows.append((t, response(t), sg, sc))
    if worst > 1e-6:
        raise AssertionError(f'finite difference differs from the closed form by {worst}')
    write_csv(out / 'sensitivity.csv', ('time_s', 'temperature_c', 's_g_k', 's_c_k', 'fd_rel_diff_max'),
              [(f'{t:.0f}', f'{T:.3f}', f'{a:.3f}', f'{b:.3f}', f'{worst:.1e}') for t, T, a, b in sens_rows])
    grid = [float(t) for t in range(0, 43201, 200)]
    svgplot.line_chart(
        out / 'sensitivity.svg',
        [{'name': 'S_G = G dT/dG', 'x': grid, 'y': [sensitivities(t)[0] for t in grid]},
         {'name': 'S_C = C dT/dC', 'x': grid, 'y': [sensitivities(t)[1] for t in grid]},
         {'name': 'S_G + S_C = -(T - Tout)', 'x': grid, 'y': [-(response(t) - TOUT) for t in grid]}],
        title='Scaled sensitivities of the room temperature to G and C',
        desc='Change of the room temperature in kelvin for a 100 percent change of G or C. C matters only during the transient; G keeps its effect at steady state, where it equals minus Q over G.',
        x_label='time (s)', y_label='sensitivity (K)', y_min=-16.0, y_max=1.0)
    t_fd = tau
    exact_g = sensitivities(t_fd)[0]
    fd_rows = []
    for h in FD_STEPS:
        fd_rows.append((h, abs(fd_scaled(t_fd, 'g', h, central=False) - exact_g) / abs(exact_g),
                        abs(fd_scaled(t_fd, 'g', h) - exact_g) / abs(exact_g)))
    tiny_c = abs(fd_scaled(t_fd, 'g', 1e-12) - exact_g) / abs(exact_g)
    if not tiny_c > fd_rows[-1][2]:
        raise AssertionError('rounding error should dominate at a relative step of 1e-12')
    write_csv(out / 'fd_step.csv', ('relative_step', 'forward_rel_error', 'central_rel_error'),
              [(f'{h:.0e}', f'{a:.2e}', f'{b:.2e}') for h, a, b in fd_rows] + [('1e-12', '', f'{tiny_c:.2e}')])
    sg_a, sc_a = sens_rows[2][2], sens_rows[2][3]
    values.update({
        'sens': {f'{t:.0f}': (f'{T:.2f}', f'{a:.2f}', f'{b:.2f}') for t, T, a, b in sens_rows},
        'sens_ss': f'{-Q / G:.0f}', 'sens_peak_c': f'{-Q / G / math.e:.2f}',
        'sens_g_tau': f'{sg_a:.2f}', 'sens_c_tau': f'{sc_a:.2f}',
        'fd': {f'{h:g}': (f'{a:.1e}', f'{b:.1e}') for h, a, b in fd_rows},
        'effect_10': f'{abs(sg_a) * 0.1:.2f}',
        'drop_g10': f'{response(t_fd) - response(t_fd, C, G * 1.1):.2f}',
    })

    # 5. conservation residual
    exact_int = (Q / G) * (STOP - tau * (1.0 - math.exp(-STOP / tau)))
    stored = C * (response(STOP) - TOUT)
    r_exact = stored + G * exact_int - Q * STOP
    if abs(r_exact) > 1e-3:
        raise AssertionError('the closed form must satisfy the balance')
    bal_rows = []
    for w in BALANCE_STEPS:
        grid_w = [float(t) for t in range(0, int(STOP) + 1, w)]
        r = balance_residual(grid_w, [response(t) for t in grid_w])
        bal_rows.append((f'exact data, trapezoid {w} s', r))
    rng = random.Random(SEED + 4)
    noisy_r = []
    for _ in range(REPS):
        noisy_r.append(balance_residual(ts, measure(rng)))
    sigma_r = statistics.stdev(noisy_r)
    # one data set (the one of the fit) against four parameter sets
    cases = [('measured, true C and G', balance_residual(ts, y)),
             ('measured, fitted C and G', balance_residual(ts, y, f['g'], f['c']))]
    for k in G_WRONG:
        cases.append((f'measured, G x {k:.2f}', balance_residual(ts, y, G * k)))
    cases.append(('measured, losses neglected (G = 0)', balance_residual(ts, y, 0.0)))
    write_csv(out / 'balance.csv', ('case', 'residual_j', 'percent_of_stored'),
              [(n, f'{r:.0f}', f'{r / stored * 100:.2f}') for n, r in bal_rows + cases] +
              [('noise std of the residual (Monte Carlo)', f'{sigma_r:.0f}', f'{sigma_r / stored * 100:.2f}')])
    loss = G * exact_int
    values.update({
        'stored_mj': f'{stored / 1e6:.2f}', 'gen_mj': f'{Q * STOP / 1e6:.1f}', 'loss_mj': f'{loss / 1e6:.2f}',
        'loss_pct': f'{loss / (Q * STOP) * 100:.0f}',
        'bal_trap': {str(w): (f'{abs(r) / 1e3:.1f}', f'{abs(r) / stored * 100:.2f}') for w, (_, r) in zip(BALANCE_STEPS, bal_rows)},
        'sigma_r_kj': f'{sigma_r / 1e3:.0f}',
        'bal_cases': {n: (f'{r / 1e3:.0f}', f'{r / stored * 100:.1f}') for n, r in cases},
        'bal_g101_sigma': f'{abs(cases[2][1] - cases[0][1]) / sigma_r:.1f}', 'bal_g110_sigma': f'{abs(cases[3][1] - cases[0][1]) / sigma_r:.0f}',   # the shift from the residual at the true G; the residual itself holds the noise
    })
    return values


def CLAIMS(values):
    v = values
    simple = ('tau_s', 'q_w', 'samples', 'sigma', 'g_lo', 'g_hi', 'rel_dt', 'rel_sum', 'lin_lo', 'lin_hi',
              'p_lo', 'p_hi', 'u_dt_pct', 'u_p_pct', 'u_g', 'mc_std', 'mc_lo', 'mc_hi',
              'best_window', 'best_rmse',
              'fit_g', 'fit_c', 'fit_tau', 'fit_tinf', 'fit_g_err', 'fit_c_err', 'fit_tau_err', 'fit_rms',
              'sens_ss', 'sens_peak_c', 'sens_g_tau', 'sens_c_tau', 'effect_10', 'drop_g10',
              'resid_max', 'g_rounded', 'c_rounded',
              'stored_mj', 'gen_mj', 'loss_mj', 'loss_pct', 'sigma_r_kj', 'bal_g101_sigma', 'bal_g110_sigma')
    claims = [v[k] for k in simple]
    for row in v['window'].values():
        claims += [row['bias'], row['noise'], row['rmse'], row['c'], row['dt']]
    claims += [x for key in ('mc_g', 'mc_c', 'mc_tau') for x in v[key][1:]]
    claims += [x for row in v['sens'].values() for x in row]
    claims += [x for row in v['fd'].values() for x in row]
    claims += [x for row in v['bal_trap'].values() for x in row]
    claims += [x for row in v['bal_cases'].values() for x in row]
    return claims


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
