"""Polynomial response surface of the chapter 36 room fitted to the 16 Latin hypercube points of L1-1 (S133), stdlib only.

The function is the 24-hour electricity of the one-step MPC (doe.energy_at) in the unit square of the two variables:
u0 = (R - 2)/4 for R in 2..6 K/kW and u1 = (cap - 3)/5 for the heater limit in 3..8 kW.  The normal equations are solved with
identify.solve (the elimination of L1-3).  Nothing is random here except the L1-1 design (seed 127).
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe  # noqa: E402
import identify as idf  # noqa: E402

DEGREES = (1, 2, 3, 4)
EXTRAPOLATION_R = (1.0, 1.5, 2.0, 4.0, 6.0, 7.0, 8.0)
EXTRAPOLATION_CAP = 6.0


def terms(degree):
    """Exponents (i, j) of u0^i u1^j with i + j <= degree: (degree + 1)(degree + 2) / 2 terms."""
    return [(i, d - i) for d in range(degree + 1) for i in range(d + 1)]


def row(u, degree):
    return [u[0] ** i * u[1] ** j for i, j in terms(degree)]


def fit(points, values, degree):
    """Least squares coefficients from the normal equations (A^T A) c = A^T y."""
    a = [row(u, degree) for u in points]
    n = len(a[0])
    return idf.solve([[sum(r[p] * r[q] for r in a) for q in range(n)] for p in range(n)],
                     [sum(r[p] * y for r, y in zip(a, values)) for p in range(n)])


def predict(coef, u, degree):
    return sum(c * v for c, v in zip(coef, row(u, degree)))


def rms(errors):
    return math.sqrt(sum(e * e for e in errors) / len(errors))


def unit(resistance, heater_limit):
    return ((resistance - doe.R_RANGE[0]) / (doe.R_RANGE[1] - doe.R_RANGE[0]),
            (heater_limit - doe.CAP_RANGE[0]) / (doe.CAP_RANGE[1] - doe.CAP_RANGE[0]))


def samples(n=16, seed=doe.SEED):
    pts = doe.latin_hypercube(n, 2, random.Random(seed))
    return pts, [doe.energy_at(u) for u in pts]


def validation(m=30):
    """The 30 x 30 midpoint grid of the unit square (900 runs): the reference of L1-1 reused as validation points."""
    pts = doe.midpoint_grid(m)
    return pts, [doe.energy_at(u) for u in pts]


def study(degrees=DEGREES, n=16, m=30):
    """Per degree: number of coefficients, training RMS, RMS and largest error on the validation grid, leave-one-out RMS."""
    pts, ys = samples(n)
    vpts, vys = validation(m)
    rows = []
    for degree in degrees:
        coef = fit(pts, ys, degree)
        train = [predict(coef, u, degree) - y for u, y in zip(pts, ys)]
        valid = [predict(coef, u, degree) - y for u, y in zip(vpts, vys)]
        loo = []
        for k in range(len(pts)):
            c = fit(pts[:k] + pts[k + 1:], ys[:k] + ys[k + 1:], degree)
            loo.append(predict(c, pts[k], degree) - ys[k])
        rows.append({'degree': degree, 'coefficients': len(coef), 'train': rms(train), 'valid': rms(valid),
                     'valid_max': max(abs(e) for e in valid), 'loo': rms(loo)})
    return rows, (min(vys), max(vys))


def extrapolation(degree=2, heater_limit=EXTRAPOLATION_CAP, resistances=EXTRAPOLATION_R):
    """True and predicted energy of the fitted surface along R at one heater limit, inside (R in 2..6) and outside the samples."""
    pts, ys = samples()
    coef = fit(pts, ys, degree)
    out = []
    for r in resistances:
        true = doe.run_room(r, cap=heater_limit)['energy']
        out.append({'r': r, 'true': true, 'pred': predict(coef, unit(r, heater_limit), degree)})
    return out


if __name__ == '__main__':
    rows, span = study()
    for r in rows:
        print(r)
    print(span)
    for r in extrapolation():
        print(r)
