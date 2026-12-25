#!/usr/bin/env python3
"""S240 (h8): independent recomputations for the audit of hvac L3-10 and L3-11 (ground heat exchanger, collector, radiator, PV, battery).

Standard library and src/Python/hvac/renewables.py only; no omc, no network.  It reads the omc records of S237 (data/hvac-renewables-omc/) and writes the CSV files in
this folder.  Nothing here is a model of Buildings: the finite line source, the cylindrical source (radial finite volumes) and the exponential integral by
quadrature are written from the mathematics, not copied from the library source.
"""
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import renewables as RN  # noqa: E402

OMC = ROOT / 'data/hvac-renewables-omc'
DAY = 86400.0
K, RHO_C, RB, H, D = 2.5, 1800.0 * 1200.0, 0.075, 100.0, 1.0       # soil, borehole radius, length, buried depth of the experiments
Q = 30.0                                                           # W/m, 3000 W in 100 m


def omc_rows(name, col='dT_wall_K'):
    with (OMC / name).open(newline='') as f:
        return [(float(r['time_s']), float(r[col])) for r in csv.DictReader(f)]


def e1_quadrature(x):
    """E1(x) = integral of exp(-exp(s)) over s from ln x to ln 60 (Simpson); independent of the series / continued fraction of renewables.e1."""
    a, b, n = math.log(x), math.log(60.0), 20000
    h = (b - a) / n
    s = math.exp(-math.exp(a)) + math.exp(-math.exp(b))
    for i in range(1, n):
        s += (4 if i % 2 else 2) * math.exp(-math.exp(a + i * h))
    return s * h / 3


def fls_g(t, alpha, r=RB, n=2000):
    """g-function 2 pi k dT / q' of a finite line source of length H buried D below the surface (image source above the surface), the temperature
    averaged over the length of the line at the distance r.  Double integral of the point-source kernel reduced to one dimension by the triangular
    weight, with u = r sinh(s) so that the kernel is smooth: g = (1 / 2H) (real - image)."""
    c = 1.0 / (2.0 * math.sqrt(alpha * t))

    def integ(f, lo, hi):
        h = (hi - lo) / n
        s = f(lo) + f(hi)
        for i in range(1, n):
            s += (4 if i % 2 else 2) * f(lo + i * h)
        return s * h / 3
    real = 2.0 * integ(lambda s: (H - r * math.sinh(s)) * math.erfc(c * r * math.cosh(s)), 0.0, math.asinh(H / r))
    s0, s1, s2 = math.asinh(2 * D / r), math.asinh((2 * D + H) / r), math.asinh((2 * D + 2 * H) / r)
    img = (integ(lambda s: (r * math.sinh(s) - 2 * D) * math.erfc(c * r * math.cosh(s)), s0, s1)
           + integ(lambda s: (2 * D + 2 * H - r * math.sinh(s)) * math.erfc(c * r * math.cosh(s)), s1, s2))
    return (real - img) / (2.0 * H)


def chs_g(t_list, k=K, n_nodes=700, ratio=1.004, r_max=40.0):
    """g-function of a hollow cylindrical source of radius RB in an infinite medium (no heat capacity inside), by implicit-Euler radial finite volumes on a
    logarithmic grid with geometrically growing time steps.  Returns {t: 2 pi k T_wall / q'} for the times in t_list."""
    rho_c = RHO_C
    h = math.log(r_max / RB) / n_nodes
    r = [RB * math.exp(i * h) for i in range(n_nodes + 1)]
    rm = [None] + [math.sqrt(r[i - 1] * r[i]) for i in range(1, n_nodes + 1)]
    cond = [2 * math.pi * k / math.log(r[i + 1] / r[i]) for i in range(n_nodes)]
    cap = []
    for i in range(n_nodes + 1):
        lo = r[0] if i == 0 else rm[i]
        hi = rm[i + 1] if i < n_nodes else r[n_nodes]
        cap.append(rho_c * math.pi * (hi * hi - lo * lo))
    temp = [0.0] * (n_nodes + 1)
    out, t, dt, j = {}, 0.0, 1e-2, 0
    times = sorted(t_list)
    while j < len(times):
        step = min(dt, times[j] - t)
        lower = [0.0] * (n_nodes + 1)
        diag = [0.0] * (n_nodes + 1)
        upper = [0.0] * (n_nodes + 1)
        rhs = [0.0] * (n_nodes + 1)
        for i in range(n_nodes):
            diag[i] = cap[i] / step + cond[i] + (cond[i - 1] if i > 0 else 0.0)
            upper[i] = -cond[i]
            lower[i] = -cond[i - 1] if i > 0 else 0.0
            rhs[i] = cap[i] / step * temp[i] + (1.0 if i == 0 else 0.0)
        diag[n_nodes] = 1.0
        for i in range(1, n_nodes + 1):
            w = lower[i] / diag[i - 1]
            diag[i] -= w * upper[i - 1]
            rhs[i] -= w * rhs[i - 1]
        temp[n_nodes] = rhs[n_nodes] / diag[n_nodes]
        for i in range(n_nodes - 1, -1, -1):
            temp[i] = (rhs[i] - upper[i] * temp[i + 1]) / diag[i]
        t += step
        if abs(t - times[j]) < 1e-9:
            out[times[j]] = 2 * math.pi * k * temp[0]
            j += 1
        else:
            dt *= ratio
    return out


def interp(t, table):
    for (t0, a), (t1, b) in zip(table, table[1:]):
        if t0 <= t <= t1:
            return a + (b - a) * (t - t0) / (t1 - t0)
    raise ValueError(t)


def ground_rows():
    """omc and the independent line sources against the infinite line source (percent of the rise at 30 W/m)."""
    long25, long50, short = omc_rows('g1_k25.csv'), omc_rows('g1_k50.csv'), omc_rows('g1_short.csv')
    rows = []
    for k_soil, table, days in ((2.5, long25, (360, 1080, 3600, 3650)), (5.0, long50, (3600, 3650))):
        alpha = k_soil / RHO_C
        for d in days:
            t = d * DAY
            omc = next(v for tt, v in table if tt == t)
            ils = RN.rise_constant(t, Q, k=k_soil)
            fls = Q / (2 * math.pi * k_soil) * fls_g(t, alpha)
            rows.append({'k_W_mK': k_soil, 'days': d, 't_over_ts': t / RN.t_b(k_soil), 'omc_K': omc, 'ils_K': ils, 'fls_K': fls,
                         'omc_vs_ils_percent': 100 * (omc / ils - 1), 'fls_vs_ils_percent': 100 * (fls / ils - 1)})
    del short
    return rows


R_LIN = 0.0005 * H              # radius the library uses for the same-borehole line sources (gFunction.mo, rLin)
TAIL = 2.0 / (math.pi * 100.0)  # 2 pi times the integral of 1 / (pi u)^2 beyond u = 100: what cylindricalHeatSource.mo leaves out (it integrates u from 1e-12 to 100)


def short_rows(t_min=100.0, t_max=3600.0):
    """The rows of the omc g table between t_min and t_max (all inside the short-time region, 1 s to 1 h): the table value, the cylindrical source by radial finite volumes,
    the infinite line source at the radius of the borehole, and the library formula g = FLS(rLin) + CHS - ILS(rLin) with the part of the CHS integral beyond u = 100 left out."""
    g_tab = [(float(r['time_s']), float(r['g'])) for r in csv.DictReader((OMC / 'gfun_g1_k25.csv').open())]
    times = [t for t, _ in g_tab if t_min <= t <= t_max]
    chs = chs_g(times)
    alpha = K / RHO_C
    rows = []
    for t in times:
        fls_lin = fls_g(t, alpha, r=R_LIN, n=1000) if t >= R_LIN ** 2 / (25.0 * alpha) else 0.0
        pred = fls_lin + chs[t] - TAIL - RN.g_ils(t, r=R_LIN)
        g_omc = interp(t, g_tab)
        rows.append({'time_s': t, 'g_omc_table': g_omc, 'g_chs_finite_volume': chs[t], 'g_ils_at_rb': RN.g_ils(t), 'g_library_formula': pred,
                     'omc_vs_formula_percent': 100 * (g_omc / pred - 1), 'omc_vs_ils_percent': 100 * (g_omc / RN.g_ils(t) - 1), 'chs_vs_ils_percent': 100 * (chs[t] / RN.g_ils(t) - 1)})
    return rows


def scale_rows():
    """The g tables of k = 5.0 and of k = 2.5 at twice the time: the same function of alpha t."""
    g25 = [(float(r['time_s']), float(r['g'])) for r in csv.DictReader((OMC / 'gfun_g1_k25.csv').open())]
    g50 = [(float(r['time_s']), float(r['g'])) for r in csv.DictReader((OMC / 'gfun_g1_k50.csv').open())]
    rows = []
    for t in (1e6, 1e7, 1e8, 3.1e8):
        a, b = interp(t, g50), interp(2 * t, g25)
        rows.append({'time_s': t, 'g_k50': a, 'g_k25_at_2t': b, 'relative_difference_percent': 100 * (a / b - 1)})
    return rows


def pair_rows():
    """Two boreholes at 3600 days (the table row): omc total wall rise, the infinite line source total, the finite line source total (self + neighbour)."""
    t = 3600 * DAY
    alpha = K / RHO_C
    one = next(v for tt, v in omc_rows('g1_k25.csv') if tt == t)
    self_fls = Q / (2 * math.pi * K) * fls_g(t, alpha)
    rows = []
    for tag, sp in (('g2_b6.csv', 6.0), ('g2_b3.csv', 3.0)):
        omc = next(v for tt, v in omc_rows(tag) if tt == t)
        ils_total = RN.rise_constant(t, Q, spacing=sp, n_bor=2)
        fls_total = self_fls + Q / (2 * math.pi * K) * fls_g(t, alpha, r=sp)
        rows.append({'spacing_m': sp, 'omc_total_K': omc, 'ils_total_K': ils_total, 'fls_total_K': fls_total, 'omc_vs_ils_total_percent': 100 * (omc / ils_total - 1),
                     'omc_vs_fls_total_percent': 100 * (omc / fls_total - 1), 'omc_increment_K': omc - one, 'ils_increment_K': ils_total - RN.rise_constant(t, Q),
                     'omc_vs_ils_increment_percent': 100 * ((omc - one) / (ils_total - RN.rise_constant(t, Q)) - 1)})
    return rows


def year_rows():
    """The yearly cycle (500 W mean, 3000 W amplitude): the 365-day window mean of the 10-day samples and of a least-squares fit a + b t + c sin + d cos; the
    largest difference to the infinite-line-source superposition over all 366 rows and over every 36th row (what the page quoted before the audit)."""
    yr = omc_rows('g1_year.csv')
    w = 2 * math.pi / (365 * DAY)
    rows = []
    for k in range(1, 11):
        t0 = (k - 1) * 365 * DAY
        pts = [(t, d) for t, d in yr if t0 < t <= k * 365 * DAY]
        a = [[0.0] * 4 for _ in range(4)]
        b = [0.0] * 4
        for t, d in pts:
            v = [1.0, (t - t0 - 182.5 * DAY) / (365 * DAY), math.sin(w * t), math.cos(w * t)]
            for i in range(4):
                b[i] += v[i] * d
                for j in range(4):
                    a[i][j] += v[i] * v[j]
        c = solve(a, b)
        rows.append({'year': k, 'samples': len(pts), 'raw_mean_K': sum(d for _, d in pts) / len(pts), 'fitted_mean_K': c[0], 'peak_to_peak_K': 2 * math.hypot(c[2], c[3])})
    return rows


def year_maxdiff():
    yr = omc_rows('g1_year.csv')
    diffs = []
    for t, d in yr:
        if t > 0:
            ils = RN.rise_series(t, lambda tau: (500.0 + 3000.0 * math.sin(2 * math.pi * tau / RN.YEAR)) / 100.0, step=5 * DAY)
            diffs.append(abs(d - ils))
    return {'all_rows': max(diffs), 'every_36th_row': max(diffs[35::36]), 'rows': len(diffs)}


def solve(a, b):
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            for c in range(i, n + 1):
                m[r][c] -= f * m[i][c]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (m[i][n] - sum(m[i][c] * x[c] for c in range(i + 1, n))) / m[i][i]
    return x


def borehole_rows():
    """BoreholeLoop: the apparent resistance divided by the 30 W/m put into the fluid (what L3-10 quotes) and the resistance divided by the heat that crosses the wall."""
    with (OMC / 'borehole.csv').open(newline='') as f:
        by = {float(r['time_s']): r for r in csv.DictReader(f)}
    rows = []
    for t in (3600.0, 72000.0, 432000.0):
        r = by[t]
        tf = 0.5 * (float(r['TIn_C']) + float(r['TOut_C']))
        dt = tf - float(r['TWall_C'])
        q_wall = -float(r['QWall_W']) / H
        rows.append({'time_s': t, 'fluid_minus_wall_K': dt, 'wall_heat_W_per_m': q_wall, 'r_apparent_over_30_W_per_m': dt / Q, 'r_over_wall_heat': dt / q_wall})
    return rows


def smooth_heaviside(x, delta):
    dx = 0.5 * x / delta
    xp = dx * dx
    return max(0.0, min(1.0, 0.5 + dx * (1.875 + xp * (-5 + 6 * xp))))


def cap_rows():
    """EN12975SolarGain: the gain factor of a segment at a fluid temperature, medium T_max = 130 degC: TMedMax = T_max - 1 K, smoothHeaviside(TMedMax - T, 1 K)."""
    return [{'T_fluid_C': t, 'gain_factor': (1.0 if t < 128.0 else smooth_heaviside(129.0 - t, 1.0))} for t in (127.0, 128.0, 128.5, 128.98, 129.0, 129.5, 130.0)]


def stagnation_rows():
    """The temperature sensor at zero flow reads the mean of the two neighbouring temperatures (the inlet side, 20 degC, and the last volume)."""
    with (OMC / 'stagnation.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    out = []
    for case in ('stag_300', 'stag_900'):
        r = [x for x in rows if x['case'] == case][-1]
        out.append({'case': case, 'sensor_C': float(r['TOutSensor_C']), 'last_volume_C': float(r['TLastVolume_C']), 'mean_of_20_and_last_volume_C': 0.5 * (20.0 + float(r['TLastVolume_C']))})
    return out


def iam_rows():
    import solar as SO
    rows = []
    for th in range(0, 91):
        rec = RN.iam_library(float(th))
        pane = SO.pane(float(th))[0] / SO.pane(0.0)[0]
        rows.append({'incidence_deg': th, 'record_iam': rec, 'single_pane_tau_over_tau0': pane})
    return rows


def write(name, rows):
    with (HERE / name).open('w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == '__main__':
    write('ground_independent.csv', ground_rows())
    write('ground_short.csv', short_rows())
    write('ground_scale.csv', scale_rows())
    write('ground_pair.csv', pair_rows())
    write('year_cycle.csv', year_rows())
    write('year_maxdiff.csv', [year_maxdiff()])
    write('borehole_resistance.csv', borehole_rows())
    write('gain_cap.csv', cap_rows())
    write('stagnation_sensor.csv', stagnation_rows())
    write('iam_vs_pane.csv', iam_rows())
    print('written', HERE)
