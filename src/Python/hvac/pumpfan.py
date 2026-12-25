"""Pump and fan curves, operating points, affinity laws and power (hvac deep dive L1-4, L2-3, L3-2; S218).

Standard library only.  SI inside (m, m3/s, Pa, W); heads in m, flows in L/s only when a function says so.
The pump curve is the three-point quadratic of Modelica.Fluid.Machines.BaseClasses.PumpCharacteristics.quadraticFlow
(MSL 4.1.0, Fluid/Machines.mo), including its linear extrapolation outside the three flows.  The similarity law is the
one in PartialPump of the same file: head = (N/N0)^2 * H0(V * N0/N).  The pipe is the 10 m, 50 mm pipe of chapter 09
(same Darcy-Weisbach and Colebrook as src/Python/figures/fig_pipe_flow.py).
"""
import math

G = 9.80665          # m/s2, Modelica.Constants.g_n (the default of Modelica.Fluid.System)
RHO = 995.586        # kg/m3, Modelica.Media.Water.ConstantPropertyLiquidWater (chapter 09)
MU = 1.0e-3          # Pa s
PIPE_D, PIPE_L, PIPE_EPS = 0.05, 10.0, 2.5e-5   # chapter 09
PUMP = ((0.0, 20.0), (0.010, 14.0), (0.020, 0.0))   # (V m3/s, H m), three points of the nominal curve
ETA_CONST = 0.8      # PartialPump default efficiencyCharacteristic: constantEfficiency(0.8)
ETA_MAX, V_BEP = 0.80, 0.012   # efficiency curve of L2-3: eta(V0) = ETA_MAX * x * (2 - x), x = V0 / V_BEP
RHO_AIR = 1.2        # kg/m3, assumed round value for the fan examples


def solve3(a, b):
    """Solve a 3x3 linear system by Gaussian elimination with partial pivoting."""
    m = [list(row) + [bi] for row, bi in zip(a, b)]
    for i in range(3):
        p = max(range(i, 3), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, 3):
            f = m[r][i] / m[i][i]
            m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    x = [0.0] * 3
    for i in (2, 1, 0):
        x[i] = (m[i][3] - sum(m[i][j] * x[j] for j in range(i + 1, 3))) / m[i][i]
    return x


def head_curve(points=PUMP):
    """head(V) in m for V in m3/s: quadratic through three points, linear extrapolation outside (MSL quadraticFlow)."""
    vs = [p[0] for p in points]
    hs = [p[1] for p in points]
    c = solve3([[1.0, v, v * v] for v in vs], hs)
    vmin, vmax = min(vs), max(vs)

    def head(v):
        if v < vmin:
            return max(hs) + (v - vmin) * (c[1] + 2 * c[2] * vmin)
        if v > vmax:
            return min(hs) + (v - vmax) * (c[1] + 2 * c[2] * vmax)
        return c[0] + v * (c[1] + v * c[2])
    head.coefficients = c
    return head


H0 = head_curve()


def friction(re):
    if re < 2300.0:
        return 64.0 / re
    f = 0.02
    for _ in range(60):
        f = (-2.0 * math.log10(PIPE_EPS / (3.7 * PIPE_D) + 2.51 / (re * math.sqrt(f)))) ** -2
    return f


def pipe_dp(m_flow):
    """Pressure drop (Pa) of the chapter 09 pipe at mass flow m_flow (kg/s, >= 0)."""
    area = math.pi * PIPE_D ** 2 / 4.0
    v = m_flow / (RHO * area)
    re = max(RHO * v * PIPE_D / MU, 1e-9)
    return friction(re) * PIPE_L / PIPE_D * RHO * v * v / 2.0


def sys_pipe(hs=0.0):
    """System curve dp(V): the chapter 09 pipe plus a static head hs (m)."""
    return lambda v: RHO * G * hs + pipe_dp(RHO * v)


def sys_quad(hs, k):
    """System curve dp(V) = rho g (hs + k V^2) with hs in m and k in m/(m3/s)^2."""
    return lambda v: RHO * G * (hs + k * v * v)


def design_system(static_fraction, v_design, pump=H0):
    """Quadratic system that crosses the full-speed pump curve at v_design; static_fraction of that head is static."""
    h = pump(v_design)
    return sys_quad(static_fraction * h, (1.0 - static_fraction) * h / v_design ** 2), static_fraction * h


def throttled(system, kv):
    """The same system with a valve in series: extra dp = kv * m_flow^2 (kv in Pa/(kg/s)^2)."""
    return lambda v: system(v) + kv * (RHO * v) ** 2


def pump_dp(v, r=1.0, n_par=1, n_ser=1, pump=H0, rho=RHO):
    """Pressure rise (Pa) of n_ser pumps in series, each of n_par pumps in parallel, at speed ratio r = N/N0."""
    if r <= 0.0:
        return 0.0
    return n_ser * rho * G * r * r * pump(v / (n_par * r) if v >= 0 else v / (n_par * r))


def eta_at(v0, kind='const'):
    """Efficiency at the equivalent (nominal-speed) flow v0 per pump."""
    if kind == 'const':
        return ETA_CONST
    x = v0 / V_BEP
    return ETA_MAX * x * (2.0 - x)


def shaft_power(v, dp, r, n_par=1, kind='const'):
    """Total shaft power (W) = dp * V / eta(V0), V0 = V / (n_par r) (similar points share one efficiency)."""
    if kind == 'const':
        return dp * v / ETA_CONST
    x = v / (n_par * r * V_BEP)
    return dp * n_par * r * V_BEP / (ETA_MAX * (2.0 - x))


def op_point(system, r=1.0, n_par=1, n_ser=1, kind='const', pump=H0, rho=RHO):
    """Intersection of the pump curve and the system curve by 60 bisections on V in [0, 0.1] m3/s (resolution 1e-19)."""
    def gap(v):
        return pump_dp(v, r, n_par, n_ser, pump, rho) - system(v)
    if gap(0.0) <= 0.0:
        # no flow: the pump is assumed to have a non-return valve (a pump without one running backwards was not run in omc)
        return {'V': 0.0, 'dp': system(0.0), 'head': system(0.0) / (rho * G) / n_ser, 'P': 0.0, 'r': r}
    lo, hi = 0.0, 0.1
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if gap(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    v = (lo + hi) / 2.0
    dp = system(v)
    return {'V': v, 'dp': dp, 'head': dp / (rho * G) / n_ser, 'P': shaft_power(v, dp, r, n_par, kind), 'r': r}


def bisect(fn, lo, hi, steps=60):
    """Root of fn on [lo, hi] (fn(lo) and fn(hi) of opposite signs)."""
    flo = fn(lo)
    for _ in range(steps):
        mid = (lo + hi) / 2.0
        fm = fn(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2.0


def speed_for_flow(system, v_target, kind='const', n_par=1):
    """Speed ratio r at which the pump delivers v_target through system (None when the pump cannot)."""
    if op_point(system, 1.0, n_par)['V'] < v_target:
        return None
    r = bisect(lambda r: op_point(system, r, n_par)['V'] - v_target, 1e-3, 1.0)
    return r


def throttle_for_flow(system, v_target, kind='const'):
    """Valve coefficient kv at full speed such that the pump delivers v_target (None when it cannot)."""
    if op_point(system, 1.0)['V'] < v_target:
        return None
    return bisect(lambda kv: op_point(throttled(system, kv), 1.0)['V'] - v_target, 0.0, 1e8)


def part_load(static_fraction, v_design, flow_fraction, kind='const'):
    """Shaft power at flow_fraction * v_design by speed control and by throttling, and the design-point power."""
    system, hs = design_system(static_fraction, v_design)
    full = op_point(system, 1.0, kind=kind)
    vt = flow_fraction * v_design
    r = speed_for_flow(system, vt)
    kv = throttle_for_flow(system, vt)
    sp = op_point(system, r, kind=kind) if r is not None else None
    th = op_point(throttled(system, kv), 1.0, kind=kind) if kv is not None else None
    return {'full': full, 'speed': sp, 'throttle': th, 'r': r, 'kv': kv, 'hs': hs}


def cutoff_speed(system, pump=H0):
    """Smallest speed ratio with a positive flow: r^2 * H0(0) * rho g = system(0)."""
    return math.sqrt(system(0.0) / (RHO * G * pump(0.0)))


def local_exponent(x1, y1, x2, y2):
    return math.log(y2 / y1) / math.log(x2 / x1)


# ---- Buildings.Fluid.Movers.Examples.PumpsParallel (Buildings 12.1.2) -------------------------------------------

def buildings_parallel(rho, pump1_on=True, dp_shut=8000.0, v_max=0.001, k_branch=8000.0, k_common=2000.0):
    """Mass flow (kg/s) of the pumps of PumpsParallel: (m1, m2, total).

    Pump curve at y = 1: dp = dp_shut * (1 - V / v_max), V = m / rho (rho = the medium's default density).  Each branch has
    two resistances of 1000 Pa at 0.5 kg/s (k_branch = 2 * 4000 Pa/(kg/s)^2), the common part two of 1000 Pa at 1 kg/s
    (k_common = 2 * 1000).  A pump stopped at y = 0 gives no pressure rise (Buildings' pressure() has dp ~ r_N^2 -> 0), so
    its branch is a plain resistance: k_branch * m1^2 = k_common * M^2 gives |m1| = c M with c = sqrt(k_common / k_branch)
    = 1/2 (reverse flow), and M = m2 - |m1|.
    """
    c = math.sqrt(k_common / k_branch)

    def gap(m2):
        total = 2.0 * m2 if pump1_on else m2 / (1.0 + c)
        return dp_shut * (1.0 - m2 / (rho * v_max)) - k_branch * m2 * m2 - k_common * total * total
    m2 = bisect(gap, 0.0, 5.0)
    if pump1_on:
        return m2, m2, 2.0 * m2
    total = m2 / (1.0 + c)
    return -c * total, m2, total


# ---- fans -----------------------------------------------------------------------------------------------------

FAN = ((0.0, 500.0), (1.0, 400.0), (2.0, 0.0))   # (V m3/s, static pressure rise Pa) at RHO_AIR (nominal curve)


def fan_curve(points=FAN):
    return head_curve(points)


FAN_PS = fan_curve()


def fan_dp(v, rho=RHO_AIR, r=1.0):
    """Static pressure rise (Pa) of the fan at density rho (kg/m3) and speed ratio r: scales with rho and r^2."""
    return (rho / RHO_AIR) * r * r * FAN_PS(v / r)


def fan_op(duct_k, fixed_pa=0.0, rho=RHO_AIR, r=1.0):
    """Operating point of the fan on a duct with dp = fixed_pa + duct_k * rho * V^2 (duct_k in 1/m4)."""
    def gap(v):
        return fan_dp(v, rho, r) - fixed_pa - duct_k * rho * v * v
    if gap(0.0) <= 0.0:
        return {'V': 0.0, 'dp': fixed_pa}
    v = bisect(gap, 0.0, 5.0)
    return {'V': v, 'dp': fixed_pa + duct_k * rho * v * v}


def dynamic_pressure(v_flow, area, rho=RHO_AIR):
    """Velocity pressure rho v^2 / 2 (Pa) of a flow v_flow (m3/s) through area (m2)."""
    return rho * (v_flow / area) ** 2 / 2.0
