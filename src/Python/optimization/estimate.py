"""State estimation on the 1R1C room of L1-3: Kalman filter, moving horizon estimation and an extended Kalman filter (S160), stdlib only.

Plant (L1-3 / chapter 33): C = 1e6 J/K, G = 100 W/K, outside 5 degC, heater 1500 W, 37 samples of 600 s, uniform measurement noise +-0.2 K.
The part the model does not know: an unmeasured heat gain d [W] (sun, people) that is 0 until sample STEP_AT and STEP_W afterwards.
State x = (T, d), d a random walk with standard deviation sd_d per sample; the measurement is T + noise.  Exact discretisation of the first order lag.
Random numbers: random.Random(seed).random() only.
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402

ident = idf.ident
DT = ident.SAMPLE
N_SAMPLES = len(ident.sample_times())            # 37
A = math.exp(-ident.G * DT / ident.C)
B = (1.0 - A) / ident.G                           # K per W over one sample
STEP_AT, STEP_W = 18, 400.0                       # the heat gain d: 0 for the first 3 h, then 400 W
SIGMA_V = idf.SIGMA                               # standard deviation of the measurement noise [K]
SIGMA_T = 0.02                                    # process noise of T per sample [K] (model error that keeps the covariance positive)
SD_D = 15.0                                       # process noise of d per sample [W], the default
PRIOR = ((ident.TOUT + 2.0, 2.0 ** 2), (0.0, 300.0 ** 2))   # (T mean, T variance), (d mean, d variance): the initial guess is 2 K off
SEED0 = 160000


def true_d(j):
    return STEP_W if j >= STEP_AT else 0.0


def truth(seed):
    """(y, T, d) over the 37 samples: T(0) = outside temperature, d as above, uniform noise on y."""
    rng = random.Random(seed)
    t, temps, ys, ds = ident.TOUT, [], [], []
    for j in range(N_SAMPLES):
        temps.append(t)
        ds.append(true_d(j))
        ys.append(t + ident.noise(rng))
        t = ident.TOUT + A * (t - ident.TOUT) + B * (ident.Q + true_d(j))
    return ys, temps, ds


def predict_mean(x):
    return [ident.TOUT + A * (x[0] - ident.TOUT) + B * (ident.Q + x[1]), x[1]]


def predict_cov(p, sd_d, sd_t=SIGMA_T):
    # F = [[A, B], [0, 1]]; P' = F P F^T + diag(sd_t^2, sd_d^2)
    fp = [[A * p[0][0] + B * p[1][0], A * p[0][1] + B * p[1][1]], [p[1][0], p[1][1]]]
    return [[fp[0][0] * A + fp[0][1] * B + sd_t ** 2, fp[0][1]], [fp[1][0] * A + fp[1][1] * B, fp[1][1] + sd_d ** 2]]


def kalman(ys, sd_d=SD_D, prior=PRIOR):
    """Kalman filter with the model above.  Returns per sample: the filtered (x, P) and the predicted (prior) (x, P) that the sample started from."""
    x = [prior[0][0], prior[1][0]]
    p = [[prior[0][1], 0.0], [0.0, prior[1][1]]]
    filtered, predicted = [], []
    for j, y in enumerate(ys):
        predicted.append((list(x), [row[:] for row in p]))
        s = p[0][0] + SIGMA_V ** 2
        k = [p[0][0] / s, p[1][0] / s]
        innovation = y - x[0]
        x = [x[0] + k[0] * innovation, x[1] + k[1] * innovation]
        p = [[(1 - k[0]) * p[0][0], (1 - k[0]) * p[0][1]], [p[1][0] - k[1] * p[0][0], p[1][1] - k[1] * p[0][1]]]
        p[0][1] = p[1][0] = 0.5 * (p[0][1] + p[1][0])
        filtered.append((list(x), [row[:] for row in p]))
        x = predict_mean(x)
        p = predict_cov(p, sd_d)
    return filtered, predicted


def open_loop(ys):
    """The model without feedback and without d, from the same wrong initial temperature."""
    t, out = PRIOR[0][0], []
    for _ in ys:
        out.append(t)
        t = ident.TOUT + A * (t - ident.TOUT) + B * ident.Q
    return out


# --- moving horizon estimation (linear: a weighted least squares over the window) ---------------------------------------------

def inverse2(p):
    det = p[0][0] * p[1][1] - p[0][1] * p[1][0]
    return [[p[1][1] / det, -p[0][1] / det], [-p[1][0] / det, p[0][0] / det]]


def mhe(ys, k, n, kf=None, arrival=True, sd_d=SD_D):
    """Estimate of x_k from the window of samples k-n .. k as one weighted least squares over the states x_(k-n) .. x_k.
    Residuals: measurement (y_j - T_j) / sigma_v, dynamics (x_(j+1) - f(x_j)) / (sd_t, sd_d), and the arrival cost: the prior of x_(k-n) is the Kalman predicted
    (x, P) from the data before the window (arrival=True), or a weak prior (T +-10 K, d +-1000 W) around it (arrival=False).  Returns (T, d) at sample k."""
    first = max(0, k - n)
    m = k - first + 1
    size = 2 * m
    kf = kf or kalman(ys, sd_d)
    pred_x, pred_p = kf[1][first]
    if not arrival:
        pred_p = [[10.0 ** 2, 0.0], [0.0, 1000.0 ** 2]]
    h = [[0.0] * size for _ in range(size)]
    g = [0.0] * size

    def add(coefs, rhs, weight):                     # weight * (sum coef_i u_i - rhs)^2
        for a, ca in coefs:
            g[a] += weight * ca * rhs
            for b, cb in coefs:
                h[a][b] += weight * ca * cb
    pinv = inverse2(pred_p)
    # arrival cost (u0 - x)^T P^-1 (u0 - x): expand through the two coordinates
    for a in range(2):
        for b in range(2):
            h[a][b] += pinv[a][b]
        g[a] += sum(pinv[a][b] * pred_x[b] for b in range(2))
    for i in range(m):
        add([(2 * i, 1.0)], ys[first + i], 1.0 / SIGMA_V ** 2)
    for i in range(m - 1):
        c = ident.TOUT * (1 - A) + B * ident.Q
        add([(2 * i + 2, 1.0), (2 * i, -A), (2 * i + 1, -B)], c, 1.0 / SIGMA_T ** 2)
        add([(2 * i + 3, 1.0), (2 * i + 1, -1.0)], 0.0, 1.0 / sd_d ** 2 if sd_d > 0 else 1e12)
    u = idf.solve(h, g)
    return u[-2], u[-1]


# --- extended Kalman filter for a state and a parameter ------------------------------------------------------------------------

def ekf_g(ys, g0=60.0, sd_lng=0.5, sd_lng_step=0.0):
    """EKF for x = (T, ln G) with the heater power known and d = 0 (C known).  The step is T' = Tout + e (T - Tout) + (1 - e) Q / G with e = exp(-G dt / C),
    linearised at the current estimate (analytic partial derivatives).  Returns the final (G estimate, standard deviation of ln G as the filter states it)
    and the estimates of G after each sample."""
    t, lg = ident.TOUT, math.log(g0)
    p = [[1e-6, 0.0], [0.0, sd_lng ** 2]]
    trace = []
    for j, y in enumerate(ys):
        s = p[0][0] + SIGMA_V ** 2
        k = [p[0][0] / s, p[1][0] / s]
        innovation = y - t
        t, lg = t + k[0] * innovation, lg + k[1] * innovation
        p = [[(1 - k[0]) * p[0][0], (1 - k[0]) * p[0][1]], [p[1][0] - k[1] * p[0][0], p[1][1] - k[1] * p[0][1]]]
        p[0][1] = p[1][0] = 0.5 * (p[0][1] + p[1][0])
        trace.append(math.exp(lg))
        g = math.exp(lg)
        e = math.exp(-g * DT / ident.C)
        dedlg = -g * DT / ident.C * e                      # d e / d ln G
        gain = (1 - e) * ident.Q / g                       # (1 - e) Q / G
        dgdlg = ident.Q * (dedlg * -1.0 / g - (1 - e) / g) # d gain / d ln G
        # exact partial derivatives of T' = Tout + e (T - Tout) + gain: dT'/dT = e, dT'/dlnG = dedlg (T - Tout) + dgdlg
        f = [[e, dedlg * (t - ident.TOUT) + dgdlg], [0.0, 1.0]]
        t = ident.TOUT + e * (t - ident.TOUT) + gain
        fp = [[f[0][0] * p[0][0] + f[0][1] * p[1][0], f[0][0] * p[0][1] + f[0][1] * p[1][1]], [p[1][0], p[1][1]]]
        p = [[fp[0][0] * f[0][0] + fp[0][1] * f[0][1] + SIGMA_T ** 2, fp[0][1]], [fp[1][0] * f[0][0] + fp[1][1] * f[0][1], fp[1][1] + sd_lng_step ** 2]]
        p[0][1] = p[1][0] = 0.5 * (p[0][1] + p[1][0])
    return trace[-1], math.sqrt(p[1][1]), trace


def batch_g(ys, start=60.0, tol=1e-12, max_iter=60):
    """Gauss-Newton for G alone (C known) on the whole record: the batch counterpart of ekf_g.  Returns G."""
    ts = ident.sample_times()
    lg = math.log(start)
    for _ in range(max_iter):
        g = math.exp(lg)
        res = [v - ident.response(t, ident.C, g) for t, v in zip(ts, ys)]
        # dT/d ln G by a central difference of the closed form
        h = 1e-6
        jac = [(ident.response(t, ident.C, g * math.exp(h)) - ident.response(t, ident.C, g * math.exp(-h))) / (2 * h) for t in ts]
        step = sum(a * b for a, b in zip(jac, res)) / sum(a * a for a in jac)
        scale = 1.0
        base = sum(r * r for r in res)
        while scale > 1e-8 and sum((v - ident.response(t, ident.C, math.exp(lg + scale * step))) ** 2 for t, v in zip(ts, ys)) > base:
            scale /= 2.0
        lg += scale * step
        if abs(scale * step) < tol:
            break
    return math.exp(lg)


def rms(values):
    return math.sqrt(sum(v * v for v in values) / len(values))


def spread(values):
    return statistics.median(values), min(values), max(values)
