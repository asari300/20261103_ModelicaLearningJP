#!/usr/bin/env python3
"""S278 audit (L2-9, L3-2): the exact things of the five Init* models, written without src/Python/language/diag.py (standard library only).

Different from the writer's way on purpose:
  * InitFew: x(t_k) = x_inf + E^k (x0 - x_inf) with E = expm(A * 200), the matrix exponential by scaling and squaring of a Taylor series (the writer uses the eigen-decomposition).
  * the roots of InitNonlin: Newton's method in `decimal` with 40 digits from both sides of the maximum of f (the writer uses bisection in floats).
  * the room and the heater: closed forms with expm1.
Writes indep_numbers.csv (quantity, value) when run as a script; omc_probes.py imports the functions to measure the omc results over all rows.
"""
import csv
import math
from decimal import Decimal, getcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent
getcontext().prec = 40

# InitFew
CA, CW, GAW, GWO, TOUT_F, Q_F = 2e5, 1e6, 100.0, 30.0, 0.0, 500.0
STEP = 200.0
# Grow1-like room (InitOver, InitStart): C dT/dt = Q + G (Tout - T)
C, G, TOUT, Q = 2e5, 50.0, 0.0, 500.0
# InitAlg
KP, TSET = 100.0, 20.0
# InitNonlin
GR, GC, TOUT_N, Q_N = Decimal('1e-7'), Decimal('0.5'), Decimal(290), Decimal(100)


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(2)) for j in range(2)] for i in range(2)]


def expm2(m, t):
    """exp(m t) of a 2 x 2 matrix: scale until the norm is below 0.5, sum the Taylor series to 30 terms, square back."""
    n = max(abs(x) for row in m for x in row) * t
    s = max(0, math.ceil(math.log2(max(n, 1e-300) / 0.5))) if n > 0.5 else 0
    a = [[x * t / 2 ** s for x in row] for row in m]
    out, term = [[1.0, 0.0], [0.0, 1.0]], [[1.0, 0.0], [0.0, 1.0]]
    for k in range(1, 31):
        term = [[x / k for x in row] for row in _mul(term, a)]
        out = [[out[i][j] + term[i][j] for j in range(2)] for i in range(2)]
    for _ in range(s):
        out = _mul(out, out)
    return out


def few_matrix():
    a = [[-GAW / CA, GAW / CA], [GAW / CW, -(GAW + GWO) / CW]]
    b = [Q_F / CA, GWO * TOUT_F / CW]
    return a, b


def few_steady():
    """x_inf of dx/dt = A x + b: solve A x = -b by Cramer's rule."""
    a, b = few_matrix()
    d = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    return [(-b[0] * a[1][1] + b[1] * a[0][1]) / d, (-a[0][0] * b[1] + a[1][0] * b[0]) / d]


def few_series(n_rows, x0=(3.0, 8.0)):
    """(TA, TW) at t = 0, 200, ... for n_rows points, by repeated multiplication with expm(A * 200)."""
    a, _ = few_matrix()
    e = expm2(a, STEP)
    xs = few_steady()
    d = [x0[0] - xs[0], x0[1] - xs[1]]
    out = []
    for _ in range(n_rows):
        out.append((xs[0] + d[0], xs[1] + d[1]))
        d = [e[0][0] * d[0] + e[0][1] * d[1], e[1][0] * d[0] + e[1][1] * d[1]]
    return out


def few_at(t, x0=(3.0, 8.0)):
    """(TA, TW) at any time t: x_inf + expm(A t) (x0 - x_inf).  The result file of omc has 102 rows for 100 intervals, so the rows are not on a uniform grid; use the time column."""
    a, _ = few_matrix()
    e = expm2(a, t)
    xs = few_steady()
    d = [x0[0] - xs[0], x0[1] - xs[1]]
    return xs[0] + e[0][0] * d[0] + e[0][1] * d[1], xs[1] + e[1][0] * d[0] + e[1][1] * d[1]


def few_derivatives(ta, tw):
    return (Q_F + GAW * (tw - ta)) / CA, (GAW * (ta - tw) + GWO * (TOUT_F - tw)) / CW


def room(t, t0):
    """T(t) of C dT/dt = Q + G (Tout - T) from T(0) = t0: T_inf + (t0 - T_inf) exp(-G t / C), written with expm1."""
    t_inf = TOUT + Q / G
    return t0 + (t_inf - t0) * -math.expm1(-G * t / C)


def heater(t):
    """(T, Qh) of InitAlg from T(0) = 0, Qh = Kp (Tset - T): dT/dt = (Kp Tset + G Tout - (Kp + G) T) / C."""
    t_inf = (KP * TSET + G * TOUT) / (KP + G)
    temp = t_inf * -math.expm1(-(KP + G) * t / C)
    return temp, KP * (TSET - temp)


def f_nl(t, q=Q_N):
    t = Decimal(t)
    return q - GR * (t ** 4 - TOUT_N ** 4) - GC * (t - TOUT_N)


def fprime_nl(t):
    t = Decimal(t)
    return -4 * GR * t ** 3 - GC


def t_star():
    """The maximum of f: f'(T) = 0, T = -(Gc / (4 Gr))^(1/3), by Newton in decimal."""
    x = Decimal(-100)
    for _ in range(60):
        x = x - fprime_nl(x) / (-12 * GR * x ** 2)
    return x


def f_max(q=Q_N):
    return f_nl(t_star(), q)


def q_critical():
    """The heater power at which the maximum of f is exactly 0 (below it the initial equation der(T) = 0 has no real solution)."""
    return Q_N - f_max(Q_N)


def roots_nl(q=Q_N):
    """Both real roots by Newton in decimal: from far left and from far right (f is concave, so Newton from outside converges monotonically).  [] if the maximum is below 0."""
    if f_max(q) < 0:
        return []
    out = []
    for x in (Decimal(-1000), Decimal(1000)):
        for _ in range(200):
            x = x - f_nl(x, q) / fprime_nl(x)
        out.append(x)
    return [float(r) for r in out]


def write_csv():
    rows = [('few_steady_TA', few_steady()[0]), ('few_steady_TW', few_steady()[1]), ('few_row100_TA', few_series(101)[100][0]), ('few_row100_TW', few_series(101)[100][1]),
            ('few_der_TA_first', few_derivatives(3.0, 8.0)[0]), ('few_der_TW_first', few_derivatives(3.0, 8.0)[1]),
            ('few_der_TW_first_if_TW_is_free_and_der_TW_is_0', 0.0), ('few_TW_if_der_TW_is_0_and_TA_is_3', GAW * 3.0 / (GAW + GWO)),
            ('room_steady', TOUT + Q / G), ('room_T_row100_from_0', room(20000.0, 0.0)), ('room_T_row50_from_0', room(10000.0, 0.0)),
            ('heater_T_row100', heater(20000.0)[0]), ('heater_Qh_row100', heater(20000.0)[1]), ('heater_Qh_t0_if_T0_is_0', KP * TSET), ('heater_der_T_t0', (KP * TSET + G * TOUT) / C),
            ('heater_T_if_Qh0_is_0', TSET), ('heater_der_T_if_Qh0_is_0', G * (TOUT - TSET) / C),
            ('nl_root_negative', roots_nl()[0]), ('nl_root_positive', roots_nl()[1]), ('nl_t_star', float(t_star())), ('nl_f_max_Q100', float(f_max())), ('nl_f_max_Q-1000', float(f_max(Decimal(-1000)))),
            ('nl_q_critical', float(q_critical())), ('nl_roots_Q-890_low', roots_nl(Decimal(-890))[0]), ('nl_roots_Q-890_high', roots_nl(Decimal(-890))[1])]
    with (HERE / 'indep_numbers.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['quantity', 'value'])
        for k, v in rows:
            w.writerow([k, f'{v:.12g}'])
    return rows


if __name__ == '__main__':
    for k, v in write_csv():
        print(f'{k}: {v:.12g}')
