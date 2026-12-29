#!/usr/bin/env python3
"""S259 audit: independent recomputation of the L1-1 / L1-2 / L2-1 numbers.

Does not import src/Python/language/arrays.py.  The N-cell ODE is integrated with classical RK4 (not the eigen-solution of arrays.py);
the continuum solution is the series of the heat equation written from its own derivation.  Standard library only.
Output: data/language-arrays-audit-2026-12/indep_wall.csv (one row per quantity).
"""
import csv
import math
import os

L, K, RHO, CP = 0.2, 1.4, 2240.0, 840.0
ALPHA = K / (RHO * CP)


def rk4_wall(n, t_end, dt, t_from, interval):
    """Cell-centred scheme (half-cell conductance 2G at both ends): T(left face) = 1, T(right face) = 0, T(0) = 0.
    Returns {t: [T1..Tn]} for the rows t_from, t_from + interval, ... <= t_end (sampled on the RK4 grid, interval a multiple of dt)."""
    dx = L / n
    a = ALPHA / dx ** 2          # C = rho cp dx, G = k / dx  ->  G / C = alpha / dx^2

    def f(T):
        d = [0.0] * n
        for i in range(n):
            left = 2 * a * (1.0 - T[i]) if i == 0 else a * (T[i - 1] - T[i])
            right = 2 * a * (0.0 - T[i]) if i == n - 1 else a * (T[i + 1] - T[i])
            d[i] = left + right
        return d

    T = [0.0] * n
    rows = {}
    steps = int(round(t_end / dt))
    every = int(round(interval / dt))
    first = int(round(t_from / dt))
    for s in range(steps + 1):
        if s >= first and (s - first) % every == 0:
            rows[s * dt] = list(T)
        if s == steps:
            break
        k1 = f(T)
        k2 = f([x + 0.5 * dt * y for x, y in zip(T, k1)])
        k3 = f([x + 0.5 * dt * y for x, y in zip(T, k2)])
        k4 = f([x + dt * y for x, y in zip(T, k3)])
        T = [x + dt / 6.0 * (p + 2 * q + 2 * r + s_) for x, p, q, r, s_ in zip(T, k1, k2, k3, k4)]
    return rows


def continuum(x, t):
    # u = T - (1 - x/L) satisfies u_t = alpha u_xx, u(0) = u(L) = 0, u(x, 0) = -(1 - x/L); sine coefficients of -(1 - x/L) are -2/(m pi)
    u = 0.0
    for m in range(1, 2001):
        u += -2.0 / (m * math.pi) * math.sin(m * math.pi * x / L) * math.exp(-ALPHA * (m * math.pi / L) ** 2 * t)
    return (1.0 - x / L) + u


def main():
    rows_out = []
    errs = {}
    argmax_t = {}
    stop_only = {}
    for n in (2, 4, 8, 16, 32):
        dt = 0.5
        rows = rk4_wall(n, 7200.0, dt, 3600.0, 60.0)
        worst, wt = 0.0, None
        for t, cells in rows.items():
            e = max(abs(c - continuum((i + 0.5) * L / n, t)) for i, c in enumerate(cells))
            if e > worst:
                worst, wt = e, t
        errs[n] = worst
        argmax_t[n] = wt
        last = rows[7200.0]
        stop_only[n] = max(abs(c - continuum((i + 0.5) * L / n, 7200.0)) for i, c in enumerate(last))
        rows_out.append((f'space_max_3600_7200_N{n}', worst, f'{len(rows)} rows, argmax t = {wt}'))
        rows_out.append((f'space_at_7200_N{n}', stop_only[n], ''))
    for n in (4, 8, 16, 32):
        rows_out.append((f'order_{n // 2}_to_{n}', math.log2(errs[n // 2] / errs[n]), ''))
    for n in (4, 8, 16):
        rows_out.append((f'order_at_7200_{n}_to_{2 * n}', math.log2(stop_only[n] / stop_only[2 * n]), ''))
    # layers
    layers = {'Concrete': (1.4, 2240.0, 840.0), 'Brick': (0.8, 1800.0, 840.0), 'Wood': (0.12, 500.0, 1600.0)}
    for name, (k, rho, c) in layers.items():
        tau = rho * c * 0.1 * 0.1 / k
        rows_out.append((f'tau_{name}', tau, ''))
    tw = 500 * 1600 * 0.01 / 0.12
    rows_out.append(('wood_T_at_36000', 1 - math.exp(-36000 / tw), ''))
    rows_out.append(('wood_t_to_0.9_s', -tw * math.log(0.1), f'{-tw * math.log(0.1) / 3600:.2f} h'))
    rows_out.append(('wood_over_concrete_tau', tw / 13440.0, ''))
    # CondLoad
    for gain in (False, True):
        tss = 10 + (500 / 50 if gain else 0)
        rows_out.append((f'cond_T_10000_gain{gain}', tss * (1 - math.exp(-10000 * 50 / 1e5)), ''))
    rows_out.append(('cond_t90', -2000 * math.log(0.1), ''))
    # single cell, N = 1: C = rho cp L, G = k/L, C dT/dt = 2G (1 - T) + 2G (0 - T)
    C1, G1 = RHO * CP * L, K / L
    rows_out.append(('single_cell_tau', C1 / (4 * G1), ''))
    # exercise L1-1-1
    dx = L / 6
    rows_out.append(('ex1_dx_mm', dx * 1000, ''))
    rows_out.append(('ex1_G', K / dx, ''))
    rows_out.append(('ex1_C', RHO * CP * dx, ''))
    os.makedirs(os.path.dirname(os.path.abspath(__file__)), exist_ok=True)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'indep_wall.csv')
    with open(out, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['quantity', 'value', 'note'])
        for q, v, note in rows_out:
            w.writerow([q, f'{v:.6e}' if isinstance(v, float) else v, note])
    for q, v, note in rows_out:
        print(q, v, note)


if __name__ == '__main__':
    main()
