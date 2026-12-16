#!/usr/bin/env python3
"""Experiments of L2-12 (S159): what forward sensitivity equations add to an integrator, standard library only.

E1  Logistic growth y' = p y (1 - y), y(0) = 0.01, p = 1 on [0, 15].  The sensitivity s = dy/dp obeys s' = p (1 - 2y) s + y (1 - y), s(0) = 0; exact y = 1/(1 + 99 exp(-pt)),
    s = t y (1 - y).  Adaptive Dormand-Prince 5(4) (the constants of adaptive.py, error norm = RMS of err / (atol + max(|y|, |y_new|) rtol)) with the error test on y only,
    or on y and s (the idea of "errconS" in CVODES).
E2  Backward Euler with a fixed step on the nonlinear heat chain of L2-5 (n = 10, c = 200, kappa = 50, t in [0, 0.5], 20 steps) with np parameters q_j (a heat source
    on node j).  The sensitivities S_j = dy/dq_j of the discrete scheme: (I - h J(y_new)) S_new = S_old + h e_j, one factorization per step and one solve per parameter.
    Compared with finite differences of the same scheme (np + 1 forward runs, 2 np central runs).  Cost is counted in the ops of L2-5; no wall time is measured.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import implicit as im  # noqa: E402
import rk  # noqa: E402

# --- E1 -------------------------------------------------------------------------------------------------------------------
P_LOG, Y0_LOG, T_LOG, H0 = 1.0, 0.01, 15.0, 0.1
TOLERANCES = ((1e-3, 1e-6), (1e-5, 1e-8))                 # (rtol, atol)
SAFETY, MIN_F, MAX_F, EXP = 0.9, 0.2, 10.0, -0.2
_T = rk.DOPRI5
_A, _B, _BH = ([[float(v) for v in r] for r in _T.a], [float(v) for v in _T.b], [float(v) for v in _T.b_hat])


def log_f(z, p=P_LOG):
    y, s = z
    return [p * y * (1 - y), p * (1 - 2 * y) * s + y * (1 - y)]


def log_exact(t, p=P_LOG, y0=Y0_LOG):
    y = 1 / (1 + (1 / y0 - 1) * math.exp(-p * t))
    return y, t * y * (1 - y)


def adaptive(mask, rtol, atol):
    """Dormand-Prince on (y, s), the error test on the components listed in mask.  Returns dict steps, rejected, evaluations,
    max_y and max_s (largest error of y and s over the accepted nodes)."""
    t, z, h = 0.0, [Y0_LOG, 0.0], H0
    count = [0]

    def f(zz):
        count[0] += 1
        return log_f(zz)

    k1 = f(z)
    steps = rej = 0
    max_y = max_s = 0.0
    after_reject = False
    while t < T_LOG - 1e-12:
        h = min(h, T_LOG - t)
        k = [k1]
        for i in range(1, 7):
            k.append(f([z[c] + h * sum(_A[i][j] * k[j][c] for j in range(i)) for c in range(2)]))
        z5 = [z[c] + h * sum(_B[i] * k[i][c] for i in range(7)) for c in range(2)]
        z4 = [z[c] + h * sum(_BH[i] * k[i][c] for i in range(7)) for c in range(2)]
        norm = math.sqrt(sum((abs(z5[c] - z4[c]) / (atol + max(abs(z[c]), abs(z5[c])) * rtol)) ** 2 for c in mask) / len(mask))
        if norm < 1.0:
            fac = MAX_F if norm == 0 else min(MAX_F, SAFETY * norm ** EXP)
            if after_reject:
                fac = min(1.0, fac)
            t, z, k1, after_reject = t + h, z5, k[6], False
            steps += 1
            ey, es = log_exact(t)
            max_y, max_s = max(max_y, abs(z[0] - ey)), max(max_s, abs(z[1] - es))
        else:
            fac = max(MIN_F, SAFETY * norm ** EXP)
            after_reject = True
            rej += 1
        h *= fac
    return {'steps': steps, 'rejected': rej, 'evaluations': count[0], 'max_y': max_y, 'max_s': max_s}


def error_table():
    """Rows (rtol, error test on, result dict)."""
    return [(rt, label, adaptive(mask, rt, at)) for rt, at in TOLERANCES for label, mask in (('y だけ', (0,)), ('y と s', (0, 1)))]


# --- E2 -------------------------------------------------------------------------------------------------------------------
N, C, KAPPA, T_END, STEPS = 10, 200.0, 50.0, 0.5, 20
NPS = (1, 2, 5, 10)
TOL = 1e-13


def be_run(q, count=None):
    """Backward Euler (full Newton, fresh tridiagonal Jacobian each iteration) for u' = chain_f(u) + q.  Returns (u, ops, list of (J at the converged step end) if count)."""
    h, u, ops = T_END / STEPS, [0.0] * N, 0
    jacs = []
    for _ in range(STEPS):
        y = list(u)
        for _it in range(60):
            fy = [a + b for a, b in zip(im.chain_f(y, C, KAPPA), q)]
            ops += 3 * N
            res = [yi - ui - h * fi for yi, ui, fi in zip(y, u, fy)]
            if max(abs(v) for v in res) < TOL:
                break
            lo, di, up = im.chain_jac_bands(y, C, KAPPA)
            m, d, o1 = im.tri_factor([-h * x for x in lo], [1.0 - h * x for x in di], [-h * x for x in up])
            dy, o2 = im.tri_solve(m, d, [-h * x for x in up], res)
            ops += o1 + o2
            y = [yi - di_ for yi, di_ in zip(y, dy)]
        else:
            raise RuntimeError('Newton did not converge')
        u = y
        if count is not None:
            jacs.append(im.chain_jac_bands(u, C, KAPPA))
    return u, ops, jacs


def sensitivities(nparam):
    """Forward sensitivities of the discrete scheme to q_1..q_np.  Returns (S[j] vectors at the end, extra ops added to one run)."""
    h = T_END / STEPS
    u, ops0, jacs = be_run([0.0] * N, count=True)
    s = [[0.0] * N for _ in range(nparam)]
    extra = 0
    for lo, di, up in jacs:
        m, d, o = im.tri_factor([-h * x for x in lo], [1.0 - h * x for x in di], [-h * x for x in up])
        extra += o
        for j in range(nparam):
            rhs = list(s[j])
            rhs[j] += h
            s[j], o2 = im.tri_solve(m, d, [-h * x for x in up], rhs)
            extra += o2
    return s, ops0, extra


def fd_sensitivities(nparam, eps=1e-6):
    """Central differences of the same scheme.  Returns (S, ops of the 2 np runs)."""
    out, ops = [], 0
    for j in range(nparam):
        qp, qm = [0.0] * N, [0.0] * N
        qp[j], qm[j] = eps, -eps
        up, o1, _ = be_run(qp)
        um, o2, _ = be_run(qm)
        out.append([(a - b) / (2 * eps) for a, b in zip(up, um)])
        ops += o1 + o2
    return out, ops


def cost_table():
    """Rows (np, ops of the run, sensitivity ops (run + extra), forward-difference ops ((np+1) runs), central-difference ops, largest |S - S_fd|)."""
    rows = []
    for npar in NPS:
        s, ops0, extra = sensitivities(npar)
        fd, ops_c = fd_sensitivities(npar)
        diff = max(abs(a - b) for sj, fj in zip(s, fd) for a, b in zip(sj, fj))
        rows.append((npar, ops0, ops0 + extra, (npar + 1) * ops0, ops_c, diff))
    return rows
