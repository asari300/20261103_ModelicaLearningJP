"""Nominal values and the regularization of zero flow (hvac deep dive L2-6, L2-7; S232).

Standard library only, SI inside (Pa, kg/s).  The regularization functions are written from the sources of Modelica Standard Library 4.1.0
(Modelica/Fluid/Utilities.mo: regRoot, regSquare, regRoot2, regSquare2, regStep, evaluatePoly3_derivativeAtZero) and of Buildings 12.1.2
(Buildings/Fluid/BaseClasses/FlowModels/basicFlowFunction_dp.mo and basicFlowFunction_m_flow.mo).  Agreement with the omc evaluation of the
library functions (data/hvac-nominal-omc/) is therefore a check of the transcription, not an independent verification of the formulas.
"""
import math

# ---- Buildings: PressureDrop and the two flow functions --------------------------------------------------------------

DELTA_M = 0.3           # Buildings.Fluid.FixedResistances.PressureDrop.deltaM, default in 12.1.2
M_SMALL_FRACTION = 1e-4  # Buildings.Fluid.BaseClasses.PartialResistance: final m_flow_small = 1e-4*abs(m_flow_nominal)


def bld_k(m_nom, dp_nom):
    """Flow coefficient k = m_flow_nominal / sqrt(dp_nominal), (kg m)^(1/2)."""
    return m_nom / math.sqrt(dp_nom)


def bld_m_turbulent(m_nom, delta_m=DELTA_M):
    return delta_m * m_nom


def bld_dp_turbulent(m_nom, dp_nom, delta_m=DELTA_M):
    """dp_turbulent = (m_flow_turbulent / k)^2 = delta_m^2 * dp_nominal."""
    return (bld_m_turbulent(m_nom, delta_m) / bld_k(m_nom, dp_nom)) ** 2


def bld_flow_dp(dp, k, m_t):
    """basicFlowFunction_dp: m_flow from dp; sign(dp) k sqrt|dp| outside |dp| <= dp_t, a C2 polynomial inside."""
    dp_t = (m_t / k) ** 2
    if abs(dp) > dp_t:
        return math.copysign(k * math.sqrt(abs(dp)), dp)
    x = dp / dp_t
    x2 = x * x
    return (1.40625 + (0.15625 * x2 - 0.5625) * x2) * m_t * x


def bld_dp_flow(m, k, m_t):
    """basicFlowFunction_m_flow: dp from m_flow; sign(m) (m/k)^2 outside |m| <= m_t, a C2 polynomial inside."""
    dp_t = (m_t / k) ** 2
    if abs(m) > m_t:
        return math.copysign((m / k) ** 2, m)
    x = m / m_t
    x2 = x * x
    return (0.375 + (0.75 - 0.125 * x2) * x2) * dp_t * x


def bld_slope_at_zero(m_nom, dp_nom, delta_m=DELTA_M):
    """d m_flow / d dp at dp = 0 of basicFlowFunction_dp: 1.40625 m_t / dp_t  (kg/s/Pa)."""
    return 1.40625 * bld_m_turbulent(m_nom, delta_m) / bld_dp_turbulent(m_nom, dp_nom, delta_m)


def bld_flow_slope(dp, k, m_t):
    """Derivative of bld_flow_dp with respect to dp (finite everywhere)."""
    dp_t = (m_t / k) ** 2
    if abs(dp) > dp_t:
        return k / (2.0 * math.sqrt(abs(dp)))
    x = dp / dp_t
    x2 = x * x
    return (m_t / dp_t) * (1.40625 + (0.78125 * x2 - 1.6875) * x2)


def flow_from_m_form(dp, m_nom, dp_nom, delta_m=DELTA_M):
    """The flow that dp = basicFlowFunction_m_flow(m) gives (bisection).  Where the two polynomials are not exact inverses it differs from flow_at."""
    k, m_t = bld_k(m_nom, dp_nom), bld_m_turbulent(m_nom, delta_m)
    lo, hi = 0.0, 4.0 * m_nom
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if bld_dp_flow(mid, k, m_t) < abs(dp):
            lo = mid
        else:
            hi = mid
    return math.copysign(0.5 * (lo + hi), dp)


def flow_at(dp, m_nom, dp_nom, delta_m=DELTA_M):
    """Mass flow rate (kg/s) of a PressureDrop with the given nominal values at pressure difference dp (Pa)."""
    return bld_flow_dp(dp, bld_k(m_nom, dp_nom), bld_m_turbulent(m_nom, delta_m))


def sqrt_law(dp, m_nom, dp_nom):
    """The unregularized m = sign(dp) k sqrt|dp|."""
    return math.copysign(bld_k(m_nom, dp_nom) * math.sqrt(abs(dp)), dp)


# ---- Modelica.Fluid.Utilities ----------------------------------------------------------------------------------------

def reg_root(x, delta=0.01):
    """regRoot: x / (x^2 + delta^2)^(1/4)."""
    return x / (x * x + delta * delta) ** 0.25


def reg_square(x, delta=0.01):
    """regSquare: x sqrt(x^2 + delta^2)."""
    return x * math.sqrt(x * x + delta * delta)


def reg_step(x, y1, y2, x_small=1e-5):
    """regStep: y1 for x > x_small, y2 for x < -x_small, a cubic in between."""
    if x > x_small:
        return y1
    if x < -x_small:
        return y2
    if x_small > 0:
        return (x / x_small) * ((x / x_small) ** 2 - 3) * (y2 - y1) / 4 + (y1 + y2) / 2
    return (y1 + y2) / 2


def poly3_at_zero(x, x1, y1, y1d, y0d):
    """evaluatePoly3_derivativeAtZero: the cubic through the origin and (x1, y1) with slopes y0d at 0 and y1d at x1."""
    a1 = x1 * y0d
    a2 = 3 * y1 - x1 * y1d - 2 * a1
    a3 = y1 - a2 - a1
    xx = x / x1
    return xx * (a1 + xx * (a2 + xx * a3))


def _reg_root2_utility(x, x1, k1, k2, use_yd0, yd0):
    sqrt_k1 = math.sqrt(k1) if k1 > 0 else 0.0
    sqrt_k2 = math.sqrt(k2) if k2 > 0 else 0.0
    if k2 > 0:
        x2 = -x1 * (k2 / k1)
    elif k1 > 0:
        x2 = -x1
    else:
        return 0.0
    if x <= x2:
        return -sqrt_k2 * math.sqrt(abs(x))
    y1 = sqrt_k1 * math.sqrt(x1)
    y2 = -sqrt_k2 * math.sqrt(abs(x2))
    y1d = sqrt_k1 / math.sqrt(x1) / 2
    y2d = sqrt_k2 / math.sqrt(abs(x2)) / 2
    if use_yd0:
        y0d = yd0
    else:
        w = x2 / x1
        y0d = ((3 * y2 - x2 * y2d) / w - (3 * y1 - x1 * y1d) * w) / (2 * x1 * (1 - w))
    w1 = sqrt_k1 * math.sqrt(8.75 / x1)
    w2 = sqrt_k2 * math.sqrt(8.75 / abs(x2))
    y0d = min(y0d, 0.9 * min(w1, w2))
    if x >= 0:
        return y1 * poly3_at_zero(x / x1, 1, 1, y1d * x1 / y1, y0d * x1 / y1)
    return y1 * poly3_at_zero(x / x1, x2 / x1, y2 / y1, y2d * x1 / y1, y0d * x1 / y1)


def reg_root2(x, x_small=0.01, k1=1.0, k2=1.0, use_yd0=False, yd0=1.0):
    """regRoot2: sqrt(k1 x) for x >= x_small, -sqrt(k2 |x|) for x <= -x_small, two cubics in between (C1)."""
    if x >= x_small:
        return (math.sqrt(k1) if k1 > 0 else 0.0) * math.sqrt(x)
    if x <= -x_small:
        return -(math.sqrt(k2) if k2 > 0 else 0.0) * math.sqrt(abs(x))
    if k1 >= k2:
        return _reg_root2_utility(x, x_small, k1, k2, use_yd0, yd0)
    return -_reg_root2_utility(-x, x_small, k2, k1, use_yd0, yd0)


def _reg_square2_utility(x, x1, k1, k2, use_yd0, yd0):
    x2 = -x1
    if x <= x2:
        return -k2 * x * x
    y1 = k1 * x1 ** 2
    y2 = -k2 * x2 ** 2
    y1d = k1 * 2 * x1
    y2d = -k2 * 2 * x2
    if use_yd0:
        y0d = yd0
    else:
        w = x2 / x1
        y0d = ((3 * y2 - x2 * y2d) / w - (3 * y1 - x1 * y1d) * w) / (2 * x1 * (1 - w))
    w1 = math.sqrt(5) * k1 * x1
    w2 = math.sqrt(5) * k2 * abs(x2)
    ww = 0.9 * (w1 if w1 < w2 else w2)
    if ww < y0d:
        y0d = ww
    if x >= 0:
        return poly3_at_zero(x, x1, y1, y1d, y0d)
    return poly3_at_zero(x, x2, y2, y2d, y0d)


def reg_square2(x, x_small=0.01, k1=1.0, k2=1.0, use_yd0=False, yd0=1.0):
    """regSquare2: k1 x^2 for x >= x_small, -k2 x^2 for x <= -x_small, two cubics in between (C1)."""
    if x >= x_small:
        return k1 * x * x
    if x <= -x_small:
        return -k2 * x * x
    if k1 >= k2:
        return _reg_square2_utility(x, x_small, k1, k2, use_yd0, yd0)
    return -_reg_square2_utility(-x, x_small, k2, k1, use_yd0, yd0)


# ---- the size of the regularization error ----------------------------------------------------------------------------

def reg_gap_max(delta_m=DELTA_M, m_nom=1.0, dp_nom=1.0, points=20000):
    """Largest |m_reg - m_true| over |dp| <= dp_t of PressureDrop, as a fraction of m_nom, and the dp / dp_nominal where it occurs."""
    k = bld_k(m_nom, dp_nom)
    m_t = bld_m_turbulent(m_nom, delta_m)
    dp_t = (m_t / k) ** 2
    best = (0.0, 0.0)
    for i in range(1, points + 1):
        dp = dp_t * i / points
        gap = abs(bld_flow_dp(dp, k, m_t) - k * math.sqrt(dp)) / m_nom
        if gap > best[0]:
            best = (gap, dp / dp_nom)
    return best


def dp_excess_at_flow(frac, delta_m=DELTA_M):
    """dp of basicFlowFunction_m_flow at m = frac * m_nominal, divided by the quadratic (m/k)^2 (1.0 outside the region)."""
    k = 1.0
    m_nom = 1.0
    m = frac * m_nom
    return bld_dp_flow(m, k, bld_m_turbulent(m_nom, delta_m)) / (m / k) ** 2


# ---- Newton's method on a node between two resistances ---------------------------------------------------------------

def node_residual(p, a, b, flow_in, flow_out):
    """Mass balance of a node at pressure p between boundary a (through flow_in) and boundary b (through flow_out)."""
    return flow_in(a - p) - flow_out(p - b)


def raw_flow(k):
    """m = k sign(dp) sqrt|dp| (no regularization) and its slope."""
    def f(dp):
        return math.copysign(k * math.sqrt(abs(dp)), dp)

    def df(dp):
        return math.inf if dp == 0 else k / (2.0 * math.sqrt(abs(dp)))
    return f, df


def bld_flow(m_nom, dp_nom, delta_m=DELTA_M):
    k = bld_k(m_nom, dp_nom)
    m_t = bld_m_turbulent(m_nom, delta_m)
    return (lambda dp: bld_flow_dp(dp, k, m_t)), (lambda dp: bld_flow_slope(dp, k, m_t))


def newton_node(p0, a, b, flow, tol=1e-9, limit=60):
    """Newton iteration on the node pressure with identical resistances (flow, slope) on both sides.

    Returns (p trajectory, converged).  Converged: |dm| <= tol * flow scale is not used; the stop is |p step| <= tol (Pa) and |f| <= 1e-12 kg/s.
    """
    f, df = flow
    p = p0
    path = [p]
    for _ in range(limit):
        r = f(a - p) - f(p - b)
        slope = -(df(a - p) + df(p - b))        # d r / d p
        if not math.isfinite(slope) or slope == 0.0:
            return path, abs(r) <= 1e-12
        step = -r / slope
        p += step
        path.append(p)
        if abs(step) <= tol and abs(f(a - p) - f(p - b)) <= 1e-12:
            return path, True
    return path, False


def newton_iterations(p0, a, b, flow, **kw):
    path, ok = newton_node(p0, a, b, flow, **kw)
    return (len(path) - 1) if ok else None


# ---- a flow with inertia: exact solution for the nominal-attribute experiment -----------------------------------------

def inertia_flow(t, dp1=100.0, dp2=400.0, t_step=30.0, r=1e8, inertia=4e4):
    """L dm/dt = dp - R m|m| from m(0) = 0 with dp = dp1 for t < t_step and dp2 afterwards: m = m_inf tanh(R m_inf t / L) in each phase."""
    def phase(dp, t0, m0, tt):
        m_inf = math.sqrt(dp / r)
        base = math.atanh(m0 / m_inf) if m0 != 0 else 0.0
        return m_inf * math.tanh(r * m_inf * (tt - t0) / inertia + base)
    if t < t_step:
        return phase(dp1, 0.0, 0.0, t)
    m0 = phase(dp1, 0.0, 0.0, t_step)
    return phase(dp2, t_step, m0, t)


# ---- MSL Modelica.Fluid orifice: the two ways to choose the regularization width ---------------------------------------

def orifice_dp_small(m_nom, dp_nom, use_eps_re, system_dp_small=1.0, eps_m_flow=1e-4, diameter=0.05, eta=1e-3):
    """Pressure width of regRoot2 in SimpleGenericOrifice (from_dp = true) for the default system of MSL 4.1.0.

    Classic (use_eps_Re = false): dp_turbulent = system.dp_small = 1 Pa, whatever the nominal values.
    use_eps_Re = true: dp_small = dp_nominal/m_flow_nominal*m_flow_small; m_flow_turbulent = max(m_flow_small, pi/8 D (eta_a+eta_b) 10000);
    dp_turbulent = max(dp_small, dp_nominal (m_flow_turbulent/m_flow_nominal)^2)   (zeta_nominal is built from the nominal point).
    """
    if not use_eps_re:
        return system_dp_small
    m_small = eps_m_flow * m_nom
    dp_small = dp_nom / m_nom * m_small
    m_turb = max(m_small, math.pi / 8.0 * diameter * (2.0 * eta) * 10000.0)
    return max(dp_small, dp_nom * (m_turb / m_nom) ** 2)


def orifice_flow(dp, m_nom, dp_nom, use_eps_re, **kw):
    k1 = m_nom ** 2 / dp_nom
    return reg_root2(dp, orifice_dp_small(m_nom, dp_nom, use_eps_re, **kw), k1, k1)
