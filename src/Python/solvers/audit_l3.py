#!/usr/bin/env python3
"""Control experiments of the independent audit of the fixes of the solver deep dive L3 bodies (S209, standard library only).

S205 fixed 23 sentences; this module re-checks the ones that rest on a number with another formulation (tests/test_deep_dive_l3_fix_audit.py).

- settle_rows / steady_rho: L3-10, what "stable" means at the edge of the fixed-step chain.  fixed_rt.py calls a run stable when it does not exceed 1e6
  within t = 1; here every run goes to t = 30 and is compared with the steady state (RK4 with dt 0.005), so a bounded oscillation or a spurious fixed
  point is told apart from a run that settles.  The largest eigenvalue of the Jacobian at the steady state gives the limit 2/rho (Euler), 2.7853/rho (RK4).
- jacobi_linear_*: L3-7, the stability limit of the Jacobi coupling with exact parts and linear extrapolation, from the characteristic polynomial of
  the one-step map (own derivation, Durand-Kerner roots) instead of cosim.py's spectral radius.
- staircase_rows: L3-1, f evaluations at the same largest error read as "fewest f among the runs whose error is at most the target" instead of the
  log-log interpolation of S205.
- fd_floor_rows: L3-3 (mechanism only, no omc): the central difference of a tolerance-controlled DOPRI5 run (adaptive.py) for five tolerances.
Records go to data/deep-dive-l3-fix-audit-2026-12/ (`python3 src/Python/solvers/audit_l3.py`).
"""
import cmath
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import adaptive  # noqa: E402
import implicit as im  # noqa: E402

OUT = ROOT / 'data/deep-dive-l3-fix-audit-2026-12'
N, KAPPA = 20, 50.0
C = im.coupling(N)
RK4_REAL_LIMIT = 2.7853
F_OPS = 3 * N


def _f(u):
    return im.chain_f(u, C, KAPPA)


def _euler(u, h):
    return [x + h * k for x, k in zip(u, _f(u))]


def _rk4(u, h):
    k1 = _f(u)
    k2 = _f([x + h / 2 * k for x, k in zip(u, k1)])
    k3 = _f([x + h / 2 * k for x, k in zip(u, k2)])
    k4 = _f([x + h * k for x, k in zip(u, k3)])
    return [x + h / 6 * (a + 2 * b + 2 * d + e) for x, a, b, d, e in zip(u, k1, k2, k3, k4)]


STEP = {'euler': (_euler, F_OPS), 'rk4': (_rk4, 4 * F_OPS)}


def steady():
    """The steady state of the chain (RK4, dt 0.005 is inside its stability limit, run to t = 20)."""
    u = [0.0] * N
    for _ in range(4000):
        u = _rk4(u, 0.005)
    assert max(abs(x) for x in _f(u)) < 1e-9
    return u


def steady_rho(u):
    """Largest |eigenvalue| of the Jacobian at u (symmetric tridiagonal, power iteration)."""
    lo, di, up = im.chain_jac_bands(u, C, KAPPA)
    v = [1.0] * N
    nrm = 0.0
    for _ in range(5000):
        w = [di[i] * v[i] + (lo[i] * v[i - 1] if i > 0 else 0.0) + (up[i] * v[i + 1] if i + 1 < N else 0.0) for i in range(N)]
        nrm = math.sqrt(sum(x * x for x in w))
        v = [x / nrm for x in w]
    return nrm


def run_to(method, steps_per_s, horizon, blow=1e6):
    """(blown, error at t = 1 against the steady state's own history is not used; returns u at t = 1, u at the end, the last step's change)."""
    step, _ = STEP[method]
    h = 1.0 / steps_per_s
    u, u1, prev = [0.0] * N, None, [0.0] * N
    for k in range(1, round(horizon * steps_per_s) + 1):
        prev, u = u, step(u, h)
        if max(abs(x) for x in u) > blow or any(x != x for x in u):
            return True, None, None, None
        if k == steps_per_s:
            u1 = u
    return False, u1, u, max(abs(a - b) for a, b in zip(u, prev))


def reference_at_1():
    u = [0.0] * N
    for _ in range(2000):                                   # RK4 dt 0.0005, t = 1, the page's reference
        u = _rk4(u, 0.0005)
    return u


def first_settled(method, star, start):
    """The fewest steps per second from `start` up (the runs below `start` blow up) for which the run to t = 30 ends within 1e-3 of the steady state."""
    for s in range(start, start + 60):
        blown, _, uend, _ = run_to(method, s, 30.0)
        if not blown and max(abs(a - b) for a, b in zip(uend, star)) < 1e-3:
            return s
    raise AssertionError(method)


def settle_rows(star, ref1):
    rows = []
    for method, counts in (('euler', range(88, 98)), ('rk4', range(63, 71))):
        for s in counts:
            blown, u1, uend, last = run_to(method, s, 30.0)
            ops = s * STEP[method][1]
            if blown:
                rows.append((method, s, f'{1 / s:.5f}', ops, 'yes', '', '', '', 'no'))
                continue
            e1 = max(abs(a - b) for a, b in zip(u1, ref1))
            es = max(abs(a - b) for a, b in zip(uend, star))
            rows.append((method, s, f'{1 / s:.5f}', ops, 'no', f'{e1:.4g}', f'{last:.3g}', f'{es:.4g}', 'yes' if es < 1e-3 else 'no'))
    return rows


# --- L3-7: Jacobi coupling, exact parts, linear extrapolation --------------------------------------------------------------------

def _one_step(x, k1, k2, e1, e2):
    t1, t2, p1, p2 = x
    n1 = t2 + (1 - k1) * (t2 - p2) + (t1 - t2 + k1 * (t2 - p2)) * e1
    n2 = t1 + (1 - k2) * (t1 - p1) + (t2 - t1 + k2 * (t1 - p1)) * e2
    return [n1, n2, t1, t2]


def _matrix(lam_h, ratio):
    """One-step map on (T1, T2, T1 one step earlier, T2 one step earlier); C1 = 1, G = 1, C2 = ratio, lam H = lam_h."""
    h = lam_h / (1 + 1 / ratio)
    k1, k2 = 1.0 / h, ratio / h
    e1, e2 = math.exp(-h), math.exp(-h / ratio)
    cols = [_one_step([1.0 if i == j else 0.0 for j in range(4)], k1, k2, e1, e2) for i in range(4)]
    return [[cols[j][i] for j in range(4)] for i in range(4)]


def _charpoly(m):
    n = len(m)
    c, mk = [1.0], [[0.0] * n for _ in range(n)]
    for k in range(1, n + 1):
        mk = [[sum(m[i][l] * mk[l][j] for l in range(n)) + (c[k - 1] if i == j else 0.0) for j in range(n)] for i in range(n)]
        c.append(-sum(sum(m[i][l] * mk[l][i] for l in range(n)) for i in range(n)) / k)
    return c


def _roots(c):
    n = len(c) - 1
    z = [0.9 * cmath.exp(2j * math.pi * k / n) + 0.1 for k in range(n)]
    for _ in range(200):
        z = [z[i] - sum(c[k] * z[i] ** (n - k) for k in range(n + 1)) / math.prod(z[i] - z[j] for j in range(n) if j != i) for i in range(n)]
    return z


def jacobi_linear_rho(lam_h, ratio):
    """Largest |root| apart from the root nearest 1 (the constant mode) of the characteristic polynomial of the one-step map."""
    z = sorted(_roots(_charpoly(_matrix(lam_h, ratio))), key=lambda w: abs(w - 1))
    return max(abs(w) for w in z[1:])


def jacobi_linear_edge(ratio, xmax=40.0, dx=0.02):
    x = dx
    while x < xmax:
        if jacobi_linear_rho(x, ratio) >= 1 + 1e-7:
            return round(x, 4)
        x += dx
    return None


def order_rows(schemes=('gs-hold', 'gs-linear'), counts=(4, 8, 16, 32)):
    """L3-7: the Gauss-Seidel coupling with the part of the larger capacity first against the page's order (smaller first), max error over the communication points."""
    import cosim

    def run(scheme, n, big_first):
        h = cosim.T_END / n
        c1, c2, a0, b0 = (cosim.C2, cosim.C1, cosim.T2_0, cosim.T1_0) if big_first else (cosim.C1, cosim.C2, cosim.T1_0, cosim.T2_0)
        state, worst = (a0, b0, a0, b0), 0.0
        for k in range(1, n + 1):
            state = cosim.explicit_step(scheme, state, h, c1=c1, c2=c2, first=(k == 1))
            e1, e2 = cosim.exact(k * h)
            ea, eb = (e2, e1) if big_first else (e1, e2)
            worst = max(worst, abs(state[0] - ea), abs(state[1] - eb))
        return worst
    out = []
    for scheme in schemes:
        for n in counts:
            small, big = run(scheme, n, False), run(scheme, n, True)
            out.append((scheme, n, f'{small:.5g}', f'{big:.5g}', f'{big / small:.3f}'))
    return out


# --- L3-1: work at the same largest error, staircase reading -----------------------------------------------------------------------

def staircase_rows(model='Stiff2', targets=(1e-4, 1e-5, 1e-6, 1e-7, 1e-8)):
    with (ROOT / 'data/solver-om/tolerance.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    out = []
    for target in targets:
        best = {}
        for m in ('dassl', 'gbode', 'cvode'):
            fs = [int(r['f_calls']) for r in rows if r['model'] == model and r['method'] == m and float(r['max_error']) <= target]
            best[m] = min(fs) if fs else None
        out.append((model, f'{target:g}', best['dassl'], best['gbode'], best['cvode'], f"{best['gbode'] / best['dassl']:.2f}", f"{best['cvode'] / best['dassl']:.2f}"))
    return out


# --- L3-3 (mechanism only): the floor of a central difference of an adaptively integrated solution ---------------------------------

C0, G0, TOUT, Q, T0, TEND = 1e6, 100.0, 5.0, 1500.0, 5.0, 1e4
FD_HS = (1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8)
FD_TOLS = (1e-4, 1e-6, 1e-8, 1e-10, 1e-12)


def _temp(g, tol):
    att, _ = adaptive.integrate(lambda t, y: (g * (TOUT - y) + Q) / C0, T0, TEND, tol, tol, 100.0)
    return [a for a in att if a['accepted']][-1]['y5']


def _exact_t(g):
    tinf = TOUT + Q / g
    return tinf + (T0 - tinf) * math.exp(-g * TEND / C0)


def fd_floor_rows():
    s_g = G0 * (_exact_t(G0 * (1 + 1e-7)) - _exact_t(G0 * (1 - 1e-7))) / (2 * G0 * 1e-7)
    return [(f'{tol:g}', f'{h:g}', f'{abs((_temp(G0 * (1 + h), tol) - _temp(G0 * (1 - h), tol)) / (2 * h) - s_g) / abs(s_g):.3g}') for tol in FD_TOLS for h in FD_HS]


def _write(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def write_order():
    _write('gs_order_accuracy.csv', ('scheme', 'communication_steps', 'max_error_small_part_first', 'max_error_large_part_first', 'ratio_large_over_small'), order_rows())


def write_all():
    write_order()
    star = steady()
    rho = steady_rho(star)
    _write('steady_rho.csv', ('quantity', 'value'),
           [('rho_jacobian_at_steady_state', f'{rho:.4f}'), ('euler_limit_dt', f'{2 / rho:.5f}'), ('euler_limit_steps', f'{rho / 2:.3f}'),
            ('rk4_limit_dt', f'{RK4_REAL_LIMIT / rho:.5f}'), ('rk4_limit_steps', f'{rho / RK4_REAL_LIMIT:.3f}')])
    _write('settle_edge.csv', ('method', 'steps', 'dt_s', 'ops', 'blown_up', 'max_error_at_1s', 'last_step_change_at_30s', 'max_diff_to_steady_at_30s', 'settled'),
           settle_rows(star, reference_at_1()))
    _write('jacobi_linear_limits.csv', ('C2_over_C1', 'lam_H_limit_or_none_up_to_40'),
           [(r, '' if (x := jacobi_linear_edge(r)) is None else x) for r in (1, 1.5, 2, 3, 4, 6, 8, 12, 16, 25, 36, 50, 60, 64, 75, 80, 90, 100, 150, 200, 400)])
    _write('work_staircase.csv', ('model', 'max_error_target', 'f_dassl', 'f_gbode', 'f_cvode', 'gbode_over_dassl', 'cvode_over_dassl'), staircase_rows())
    _write('fd_floor_dopri.csv', ('tolerance', 'h', 'rel_error_G'), fd_floor_rows())
    print('wrote', OUT)


if __name__ == '__main__':
    write_order() if sys.argv[1:] == ['order'] else write_all()
