"""Check of the ROS2 coefficients of L2-11 against the table of a published implementation (S172), standard library only.

stiff_rri.ros2_step uses the form of Verwer et al. (gamma = 1 + 1/sqrt 2): (I - gamma h J) k1 = f(y), (I - gamma h J) k2 = f(y + h k1) - 2 k1,
y + 3/2 h k1 + 1/2 h k2.  The constants below are copied by hand from ROS2RodasTableau in OrdinaryDiffEq.jl
(lib/OrdinaryDiffEqRosenbrockTableaus/src/rosenbrock_tableaus.jl, lines 622 to 630, commit 325eb20e), which is written in the transformed form
(I/(gamma h) - J) u_i = f(y + sum_j A_ij u_j) + sum_j C_ij / h u_j, y_new = y + sum b_i u_i.  The two forms agree when A21 = 1/gamma,
C21 = -2/gamma, b = (3/(2 gamma), 1/(2 gamma)); ros2_rodas_step runs the Julia constants as they are, so the comparison does not use the conversion.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stiff_rri as sr  # noqa: E402

GAMMA_J = 1.7071067811865475
A21_J = 0.585786437626905
C21_J = -1.17157287525381
B_J = (0.8786796564403574, 0.2928932188134525)


def ros2_rodas_step(f, jac, y, h):
    """One step in the Rodas form with the constants above (no cost counting)."""
    n = len(y)
    cost = sr.Cost()
    fac = sr.lu_factor([[(1.0 if r == q else 0.0) / (GAMMA_J * h) - jac(y)[r][q] for q in range(n)] for r in range(n)], cost)
    u1 = sr.lu_solve(fac, f(y), cost)
    y2 = [y[i] + A21_J * u1[i] for i in range(n)]
    rhs = [a + C21_J / h * b for a, b in zip(f(y2), u1)]
    u2 = sr.lu_solve(fac, rhs, cost)
    return [y[i] + B_J[0] * u1[i] + B_J[1] * u2[i] for i in range(n)]


def stability(z):
    """R(z) of ros2_step on y' = lambda y with h lambda = z (h = 1)."""
    return sr.ros2_step(lambda v: [z * v[0]], lambda v: [[z]], [1.0], 1.0, sr.Cost())[0][0]


def coefficient_rows():
    """(name, Julia value, value from the form of Verwer et al.) for gamma, A21, C21, b1, b2."""
    g = sr.GAMMA
    return [('gamma', GAMMA_J, g), ('A21', A21_J, 1 / g), ('C21', C21_J, -2 / g), ('b1', B_J[0], 1.5 / g), ('b2', B_J[1], 0.5 / g)]


def one_step_difference(problems):
    """Largest |y_rodas - y_verwer| after one step for each (label, f, jac, y0, h)."""
    out = []
    for label, f, jac, y0, h in problems:
        a = ros2_rodas_step(f, jac, y0, h)
        b = sr.ros2_step(f, jac, y0, h, sr.Cost())[0]
        out.append((label, max(abs(p - q) for p, q in zip(a, b))))
    return out


def vdp_problem(mu=5.0):
    f = lambda v: [v[1], mu * (1 - v[0] ** 2) * v[1] - v[0]]
    jac = lambda v: [[0.0, 1.0], [-2 * mu * v[0] * v[1] - 1, mu * (1 - v[0] ** 2)]]
    return f, jac


def order_slope(steps=(20, 40, 80, 160)):
    """Observed order on y' = -y^2, y(0) = 1 (exact 1/(1 + t)) with the Julia-constant step, t = 2: log2 of the error ratios."""
    f, jac = (lambda v: [-v[0] ** 2]), (lambda v: [[-2 * v[0]]])
    errs = []
    for n in steps:
        y, h = [1.0], 2.0 / n
        for _ in range(n):
            y = ros2_rodas_step(f, jac, y, h)
        errs.append(abs(y[0] - 1 / 3.0))
    return errs, [math.log2(a / b) for a, b in zip(errs, errs[1:])]


def stability_rows():
    """R(z) at z = -1e6, and (R(z) - exp(z)) / z^3 at small z (a bounded value means order 2), and max |R(iy)| over y in [0, 1e4]."""
    zs = (-0.02, -0.01, -0.005)
    local = [(z, (stability(z) - math.exp(z)) / z ** 3) for z in zs]
    imag = max(abs(complex(sr.ros2_step(lambda v: [1j * y * v[0]], lambda v: [[1j * y]], [1.0 + 0j], 1.0, sr.Cost())[0][0])) for y in (0.1, 1, 10, 100, 1e4))
    return stability(-1e6), local, imag
