#!/usr/bin/env python3
"""HVAC deep dive, envelope (S220): L1-6 wall heat transmission, L2-12 1-D conduction (finite differences, RC split), L2-13 convection and radiation.

Standard library only; no random numbers except a seeded generator in power_iteration.  SI units inside (K, W, m, s); a wall is
a list of layers from the outdoor side to the room side, per m2 of wall.  Material values are those of Buildings 12.1.2
Buildings.HeatTransfer.Data.Solids (Concrete, InsulationBoard, GypsumBoard, Glass); surface resistances 0.04 and 0.13 m2 K/W are the
values of the worked example in the Wikipedia article on thermal transmittance.  No omc is called.
"""
import cmath
import math
import random

_K, _H, _C = 1.380649e-23, 6.62607015e-34, 299792458.0     # exact SI values, MSL 4.1.0 Modelica.Constants
SIGMA = 2 * math.pi ** 5 * _K ** 4 / (15 * _H ** 3 * _C ** 2)

RSE, RSI = 0.04, 0.13
MATERIALS = {   # k (W/(m K)), density (kg/m3), specific heat (J/(kg K)): Buildings 12.1.2 Data/Solids.mo
    'concrete': (1.4, 2240.0, 840.0),
    'insulation': (0.03, 40.0, 1200.0),
    'gypsum': (0.16, 800.0, 1090.0),
    'glass': (1.0, 2500.0, 700.0)}


def layer(name, d):
    k, rho, c = MATERIALS[name]
    return {'name': name, 'd': d, 'k': k, 'rho': rho, 'c': c}


def wall(order, d_ins=0.05, d_conc=0.15, d_gyp=0.0125):
    """order: 'inside' (insulation on the room side of the concrete) or 'outside'.  Outdoor side first."""
    conc, ins, gyp = layer('concrete', d_conc), layer('insulation', d_ins), layer('gypsum', d_gyp)
    return [conc, ins, gyp] if order == 'inside' else [ins, conc, gyp]


# --- L1-6 ---------------------------------------------------------------------------------------------------

def r_layer(lay):
    return lay['d'] / lay['k']


def r_total(layers, rsi=RSI, rse=RSE):
    return rse + sum(r_layer(lay) for lay in layers) + rsi


def u_value(layers, rsi=RSI, rse=RSE):
    return 1.0 / r_total(layers, rsi, rse)


def profile(layers, t_out, t_in, rsi=RSI, rse=RSE):
    """Steady temperatures: outdoor air, outer surface, interface 1..n-1, inner surface, room air (K)."""
    q = (t_in - t_out) / r_total(layers, rsi, rse)
    t, out = t_out, [t_out]
    for r in [rse] + [r_layer(lay) for lay in layers] + [rsi]:
        t += q * r
        out.append(t)
    return out


def areal_capacity(layers):
    return sum(lay['rho'] * lay['c'] * lay['d'] for lay in layers)


def envelope_g(parts):
    """parts: [(area m2, U W/(m2 K))] -> G in W/K (envelope only, no ventilation)."""
    return sum(a * u for a, u in parts)


# --- L2-12: explicit finite differences ----------------------------------------------------------------------------

def explicit_step(v, fo, bi):
    """One explicit step of a slab with nodes 0..n.  Node 0 is the surface with a film (Biot number bi = h dx / k, ambient 0),
    node n is adiabatic (mirror).  Interior: T + Fo (T- - 2T + T+)."""
    n = len(v) - 1
    w = [0.0] * (n + 1)
    w[0] = v[0] + 2 * fo * (v[1] - v[0]) - 2 * fo * bi * v[0]
    for j in range(1, n):
        w[j] = v[j] + fo * (v[j - 1] - 2 * v[j] + v[j + 1])
    w[n] = v[n] + 2 * fo * (v[n - 1] - v[n])
    return w


def explicit_run(n, fo, bi, steps, eps=1e-8):
    """Start from T = 1 plus a saw-tooth of size eps (stands in for round-off).  Return max |T| after `steps` steps."""
    v = [1.0 + eps * (-1) ** j for j in range(n + 1)]
    for _ in range(steps):
        v = explicit_step(v, fo, bi)
    return max(abs(x) for x in v)


def laplacian_apply(v, bi):
    n = len(v) - 1
    w = [0.0] * (n + 1)
    w[0] = (2 + 2 * bi) * v[0] - 2 * v[1]
    for j in range(1, n):
        w[j] = -v[j - 1] + 2 * v[j] - v[j + 1]
    w[n] = -2 * v[n - 1] + 2 * v[n]
    return w


def power_iteration(apply, size, iters=4000, seed=1):
    """Largest eigenvalue (real, positive) of a matrix given by apply(v).  Seeded start vector."""
    rnd = random.Random(seed)
    v = [rnd.random() + 0.5 for _ in range(size)]
    lam = 0.0
    for _ in range(iters):
        w = apply(v)
        norm = math.sqrt(sum(x * x for x in w))
        lam = norm / math.sqrt(sum(x * x for x in v))
        v = [x / norm for x in w]
    return lam


def critical_fo(n, bi):
    """Largest Fo for which the explicit update keeps |eigenvalue| <= 1: A = I - Fo L, so Fo <= 2 / lambda_max(L)."""
    return 2.0 / power_iteration(lambda v: laplacian_apply(v, bi), n + 1)


def max_dt(alpha, dx, bi):
    return critical_fo(20, bi) * dx * dx / alpha


# --- L2-12: layered wall, RC network (cell-centred finite volume, as Buildings SingleLayer with no state at the surfaces) ---------

def cells(layers, m, rsi=RSI, rse=RSE):
    """m cells per layer.  Returns (C list J/(m2 K), R list between nodes, r_out, r_in) in m2 K/W."""
    caps, cell_r = [], []
    for lay in layers:
        dx = lay['d'] / m
        caps += [lay['rho'] * lay['c'] * dx] * m
        cell_r += [dx / lay['k']] * m
    rs = [0.5 * (cell_r[i] + cell_r[i + 1]) for i in range(len(cell_r) - 1)]
    return caps, rs, rse + 0.5 * cell_r[0], rsi + 0.5 * cell_r[-1]


def _tridiag_solve(lower, diag, upper, rhs):
    n = len(diag)
    c, d = [0j] * n, [0j] * n
    c[0], d[0] = upper[0] / diag[0], rhs[0] / diag[0]
    for i in range(1, n):
        den = diag[i] - lower[i] * c[i - 1]
        c[i] = upper[i] / den if i < n - 1 else 0
        d[i] = (rhs[i] - lower[i] * d[i - 1]) / den
    x = [0j] * n
    x[-1] = d[-1]
    for i in range(n - 2, -1, -1):
        x[i] = d[i] - c[i] * x[i + 1]
    return x


def _conductances(caps, rs, r_out, r_in):
    return [1.0 / r_out] + [1.0 / r for r in rs] + [1.0 / r_in]


def rc_response(layers, m, omega, rsi=RSI, rse=RSE):
    """Periodic steady state of the RC network for outdoor air cos(wt) and room air fixed at 0.
    Returns complex amplitudes (heat flux into the room, heat flux from outdoors into the wall) per K of outdoor amplitude, W/(m2 K)."""
    caps, rs, r_out, r_in = cells(layers, m, rsi, rse)
    g = _conductances(caps, rs, r_out, r_in)
    n = len(caps)
    diag = [1j * omega * caps[j] + g[j] + g[j + 1] for j in range(n)]
    lower = [0j] + [-g[j] for j in range(1, n)]
    upper = [-g[j + 1] for j in range(n - 1)] + [0j]
    rhs = [g[0]] + [0j] * (n - 1)
    th = _tridiag_solve(lower, diag, upper, rhs)
    return g[n] * th[-1], g[0] * (1.0 - th[0])


def exact_response(layers, omega, rsi=RSI, rse=RSE):
    """Same quantities from the exact periodic solution of the layered slab (2x2 transfer matrices, complex)."""
    def mul(a, b):
        return [[a[0][0] * b[0][0] + a[0][1] * b[1][0], a[0][0] * b[0][1] + a[0][1] * b[1][1]],
                [a[1][0] * b[0][0] + a[1][1] * b[1][0], a[1][0] * b[0][1] + a[1][1] * b[1][1]]]
    mat = [[1, -rse], [0, 1]]
    for lay in layers:
        if omega == 0:
            a = [[1, -lay['d'] / lay['k']], [0, 1]]
        else:
            gam = (1 + 1j) * math.sqrt(omega * lay['rho'] * lay['c'] / (2 * lay['k']))
            x = gam * lay['d']
            a = [[cmath.cosh(x), -cmath.sinh(x) / (lay['k'] * gam)], [-lay['k'] * gam * cmath.sinh(x), cmath.cosh(x)]]
        mat = mul(a, mat)
    mat = mul([[1, -rsi], [0, 1]], mat)
    q_out = -mat[0][0] / mat[0][1]
    return mat[1][0] + mat[1][1] * q_out, q_out


def decrement(q, u):
    """|q| / U: amplitude of the heat flux into the room relative to the steady value U (per K of outdoor amplitude)."""
    return abs(q) / u


def lag_hours(q, omega):
    return ((-cmath.phase(q)) % (2 * math.pi)) / omega / 3600.0


def lag_hours_continued(response, period, longest=2000 * 3600.0, ratio=1.02):
    """-arg(q)/omega in hours with the phase not folded into one period: the period is shortened from `longest` to `period` in steps of
    `ratio` and the phase is kept within pi of the previous one (the phase is only defined up to 2 pi, which at a period of 1 h is a whole hour).
    response(omega) -> complex q.  Equals lag_hours when the lag is shorter than the period (24 h, 168 h)."""
    periods = [period]
    while periods[-1] < longest:
        periods.append(periods[-1] * ratio)
    prev = None
    for p in reversed(periods):
        ph = -cmath.phase(response(2 * math.pi / p))
        ph = ph % (2 * math.pi) if prev is None else ph + 2 * math.pi * round((prev - ph) / (2 * math.pi))
        prev = ph
    return prev * period / (2 * math.pi) / 3600.0


def time_domain_response(layers, m, period, days, dt, rsi=RSI, rse=RSE):
    """Crank-Nicolson time stepping of the same RC network from T = 0, outdoor air cos(wt).  Projects the last period of the
    heat flux into the room on cos and sin; returns the complex amplitude (same convention as rc_response)."""
    omega = 2 * math.pi / period
    caps, rs, r_out, r_in = cells(layers, m, rsi, rse)
    g = _conductances(caps, rs, r_out, r_in)
    n = len(caps)
    diag_k = [g[j] + g[j + 1] for j in range(n)]
    lower = [0j] + [-0.5 * g[j] for j in range(1, n)]
    upper = [-0.5 * g[j + 1] for j in range(n - 1)] + [0j]
    diag = [caps[j] / dt + 0.5 * diag_k[j] for j in range(n)]
    th = [0.0] * n
    steps = int(round(days * period / dt))
    per = int(round(period / dt))
    a_sum = b_sum = 0.0
    for s in range(steps):
        t0, t1 = s * dt, (s + 1) * dt
        u_mid = 0.5 * (math.cos(omega * t0) + math.cos(omega * t1))
        rhs = [(caps[j] / dt - 0.5 * diag_k[j]) * th[j]
               + (0.5 * g[j] * th[j - 1] if j > 0 else 0.0) + (0.5 * g[j + 1] * th[j + 1] if j < n - 1 else 0.0)
               + (g[0] * u_mid if j == 0 else 0.0) for j in range(n)]
        th = [z.real for z in _tridiag_solve(lower, diag, upper, rhs)]
        if s >= steps - per:
            q = g[n] * th[-1]
            a_sum += q * math.cos(omega * t1)
            b_sum += q * math.sin(omega * t1)
    return complex(2 * a_sum / per, -2 * b_sum / per)      # q = a cos + b sin = Re((a - ib) e^{iwt})


def semi_infinite_amplitude(alpha, omega, x):
    """Periodic temperature wave in a semi-infinite solid: amplitude ratio exp(-x/delta) and lag x/delta (rad), delta = sqrt(2 alpha / omega)."""
    delta = math.sqrt(2 * alpha / omega)
    return math.exp(-x / delta), x / delta


# --- L2-13 --------------------------------------------------------------------------------------------------

def h_rad_exact(eps, ts, tr):
    """Net radiation from a small grey surface (emissivity eps) at ts to a large enclosure at tr, divided by (ts - tr)."""
    return eps * SIGMA * (ts + tr) * (ts * ts + tr * tr)


def h_rad_lin(eps, tm):
    return 4.0 * eps * SIGMA * tm ** 3


def eff_emissivity_two_surfaces(e1, e2, a1_over_a2):
    """Enclosure of two grey surfaces, F12 = 1.  Parallel plates: a1_over_a2 = 1.  Small convex body in a large enclosure: -> 0 gives e1."""
    return 1.0 / (1.0 / e1 + a1_over_a2 * (1.0 / e2 - 1.0))


def radiosity_net_flux(e1, e2, a1, a2, t1, t2):
    """Heat flow from surface 1 to surface 2 (W) by solving the radiosity equations of a two-surface enclosure (F12 = 1, F21 = a1/a2, F22 = 1 - a1/a2)."""
    eb1, eb2 = SIGMA * t1 ** 4, SIGMA * t2 ** 4
    f21 = a1 / a2
    # J1 = e1 eb1 + (1-e1) J2 ;  J2 = e2 eb2 + (1-e2) (f21 J1 + (1-f21) J2)
    a11, a12, b1 = 1.0, -(1 - e1), e1 * eb1
    a21, a22, b2 = -(1 - e2) * f21, 1.0 - (1 - e2) * (1 - f21), e2 * eb2
    det = a11 * a22 - a12 * a21
    j1 = (b1 * a22 - a12 * b2) / det
    j2 = (a11 * b2 - a21 * b1) / det
    return a1 * (j1 - j2)       # F12 = 1: radiative flow from 1 to 2 is A1 (J1 - J2)


def h_nat_wall(dt):
    """Buildings 12.1.2 HeatFlux.wall: q = 1.3 |dT|^(4/3) sign(dT), h = 1.3 |dT|^(1/3)."""
    return 1.3 * abs(dt) ** (1.0 / 3.0)


def h_forced_ext(v, area, w=1.0, r=1.52):
    """Buildings 12.1.2 Exterior (Sparrow-Ramsey-Mass form used in EnergyPlus 6.0): 2.537 W R sqrt(4 v / sqrt(A))."""
    return 2.537 * w * r * 2.0 / area ** 0.25 * math.sqrt(v)


def inner_surface(r_rest, t_in, t_out, eps, mode, hc_fixed=3.0):
    """Steady inner surface of a wall whose resistance from outdoor air to the inner surface is r_rest.  Room surroundings at the room air temperature.
    mode: 'standard' (1/RSI), 'fixed' (hc_fixed + exact radiation), 'natural' (1.3 |dT|^(1/3) + exact radiation).  Returns (t_si, h, U)."""
    if mode == 'standard':
        h = 1.0 / RSI
        u = 1.0 / (r_rest + RSI)
        return t_in - u * (t_in - t_out) * RSI, h, u
    ts = t_in - 0.1 * (t_in - t_out)
    for _ in range(200):
        hc = hc_fixed if mode == 'fixed' else h_nat_wall(t_in - ts)
        h = hc + h_rad_exact(eps, ts, t_in)
        u = 1.0 / (r_rest + 1.0 / h)
        ts_new = t_in - u * (t_in - t_out) / h
        if abs(ts_new - ts) < 1e-12:
            ts = ts_new
            break
        ts = ts_new
    return ts, h, u


def operative_temperature(t_air, t_mr, hc, hr):
    return (hc * t_air + hr * t_mr) / (hc + hr)
