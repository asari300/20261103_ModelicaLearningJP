#!/usr/bin/env python3
"""HVAC deep dive, ventilation and multi-room (S223): L2-15 ventilation, infiltration and CO2, L2-16 heat and air moving between rooms.

Standard library only; the only random numbers are seeded generators (random.Random(seed)).  SI units inside (K, W, m, s, Pa); the CO2
concentration is in ppm by volume and a CO2 generation is in m3/s of CO2.  Humid-air quantities come from psychro.py (L1-1), layer
resistances from envelope.py (L1-6); both are only read.  No omc is called.

Every room is one well-mixed volume (one temperature, one concentration).  An air flow is a volume flow; the air density is taken as
constant in the balances (the error is the ratio of absolute temperatures, about 2 % for 6 K), except where a function says otherwise.
"""
import math
import random

import envelope as ev
import psychro

G0 = 9.80665
G_PERSON = 0.005e-3          # m3/s of CO2 per seated adult: an ASSUMPTION of the pages (see L2-15), not a value from a standard
C_OUT = 420.0                # ppm: an assumption for outdoor air (order of magnitude of the value quoted on the CO2 page of the sources)


# --- L2-15: ventilation rate and load ---------------------------------------------------------------------------

def flow_from_ach(n_per_h, volume):
    """Volume flow (m3/s) of a space of `volume` m3 at n air changes per hour."""
    return n_per_h * volume / 3600.0


def vol_heat_capacity(t_k, x=0.0):
    """J/(m3 K): (c_pa + x c_pv) per kg of dry air times the dry-air density 1/v of the moist air."""
    return (psychro.CP_A + x * psychro.CP_V) / psychro.specific_volume(t_k, x)


def vent_loads(q_v, t_out_c, phi_out, t_in_c, phi_in, p=psychro.P_ATM):
    """Load of a ventilation flow q_v (m3/s at the OUTDOOR state) on a room kept at (t_in_c, phi_in), W; positive = load the plant removes.

    sensible = m (c_pa + x_o c_pv)(T_o - T_i);  latent = m (x_o - x_i)(h_fg0 + c_pv T_i)  (the split of L1-2).  m = dry-air mass flow."""
    t_o, t_i = t_out_c + psychro.T0, t_in_c + psychro.T0
    x_o, x_i = psychro.x_from_phi(t_o, phi_out, p), psychro.x_from_phi(t_i, phi_in, p)
    m = q_v / psychro.specific_volume(t_o, x_o, p)
    sensible = m * (psychro.CP_A + x_o * psychro.CP_V) * (t_o - t_i)
    latent = m * (x_o - x_i) * (psychro.H_FG0 + psychro.CP_V * t_in_c)
    dh = m * (psychro.enthalpy(t_o, x_o) - psychro.enthalpy(t_i, x_i))
    return {'x_o': x_o, 'x_i': x_i, 'm': m, 'sensible': sensible, 'latent': latent, 'total': sensible + latent, 'dh': dh}


def total_load_crossing(phi_out, t_in_c=26.0, phi_in=0.5, lo=-10.0, hi=26.0):
    """Outdoor temperature (degC) at which the TOTAL (sensible + latent) load of ventilation is zero for outdoor humidity phi_out,
    by bisection on [lo, hi].  Below it, outdoor air carries less enthalpy than the room.  None if the load has no sign change."""
    def total(t):
        return vent_loads(1.0, t, phi_out, t_in_c, phi_in)['total']
    if total(lo) * total(hi) > 0:
        return None
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if total(mid) * total(hi) > 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def envelope_g():
    """The G of L1-6 (W/K): 90 m2 wall (insulation inside), 40 m2 roof, 8 m2 single glass.  Read from envelope.py."""
    wall = ev.u_value(ev.wall('inside'))
    roof = ev.u_value([ev.layer('concrete', 0.15), ev.layer('insulation', 0.10), ev.layer('gypsum', 0.0125)])
    window = ev.u_value([ev.layer('glass', 0.006)])
    return ev.envelope_g([(90.0, wall), (40.0, roof), (8.0, window)])


# --- L2-15: CO2 balance of one room -------------------------------------------------------------------------------

def co2_steady(q_v, gen, c_out=C_OUT):
    """ppm: C_out + gen / q_v (gen in m3/s of CO2, q_v in m3/s)."""
    return c_out + gen / q_v * 1e6


def co2_at(t, c0, q_v, volume, gen, c_out=C_OUT):
    """V dC/dt = gen + q_v (C_out - C):  C(t) = C_ss + (C0 - C_ss) exp(-t q_v / V), t in s."""
    return co2_steady(q_v, gen, c_out) + (c0 - co2_steady(q_v, gen, c_out)) * math.exp(-t * q_v / volume)


def co2_time_to(target, c0, q_v, volume, gen, c_out=C_OUT):
    """Seconds until C reaches `target` ppm from c0 (None if the steady value never gets there)."""
    css = co2_steady(q_v, gen, c_out)
    if (target - css) * (c0 - css) <= 0 or abs(target - css) >= abs(c0 - css):
        return None
    return -volume / q_v * math.log((target - css) / (c0 - css))


def rk4(f, x0, dt, steps):
    """Fourth-order Runge-Kutta for dx/dt = f(x) (autonomous); x is a list.  Returns the final state."""
    x = list(x0)
    for _ in range(steps):
        k1 = f(x)
        k2 = f([a + 0.5 * dt * k for a, k in zip(x, k1)])
        k3 = f([a + 0.5 * dt * k for a, k in zip(x, k2)])
        k4 = f([a + dt * k for a, k in zip(x, k3)])
        x = [a + dt / 6.0 * (p + 2 * q + 2 * r + s) for a, p, q, r, s in zip(x, k1, k2, k3, k4)]
    return x


# --- L2-15: the decay method ----------------------------------------------------------------------------------------

def synth_decay(n_true, c0, c_out, window_h, dt_min, sigma, seed):
    """Synthetic record of a decay with an unknown-to-the-estimator rate n_true (1/h): C = C_out + (C0 - C_out) exp(-n t) + noise.
    Gaussian noise of standard deviation sigma ppm from random.Random(seed); samples every dt_min minutes over window_h hours."""
    rnd = random.Random(seed)
    k = int(round(window_h * 60.0 / dt_min))
    ts = [i * dt_min / 60.0 for i in range(k + 1)]
    return ts, [c_out + (c0 - c_out) * math.exp(-n_true * t) + rnd.gauss(0.0, sigma) for t in ts]


def fit_log(ts, cs, c_out_assumed, floor=0.0):
    """Slope of ln(C - c_out_assumed) against t by least squares (the 2-parameter method).  Points with C - c_out_assumed <= floor are
    dropped (the logarithm needs a positive argument).  Returns n (1/h) or None if fewer than 3 points remain."""
    pts = [(t, math.log(c - c_out_assumed)) for t, c in zip(ts, cs) if c - c_out_assumed > max(floor, 0.0)]
    if len(pts) < 3:
        return None
    m = len(pts)
    st, sy = sum(p[0] for p in pts), sum(p[1] for p in pts)
    stt, sty = sum(p[0] ** 2 for p in pts), sum(p[0] * p[1] for p in pts)
    den = m * stt - st * st
    return -(m * sty - st * sy) / den if den > 0 else None


def _lin2(ts, cs, n):
    """Least squares of C = a + b exp(-n t); returns (sse, a, b)."""
    e = [math.exp(-n * t) for t in ts]
    m, se, see = len(ts), sum(e), sum(x * x for x in e)
    sc, sec = sum(cs), sum(x * c for x, c in zip(e, cs))
    den = m * see - se * se
    b = (m * sec - se * sc) / den
    a = (sc - b * se) / m
    return sum((c - a - b * x) ** 2 for c, x in zip(cs, e)), a, b


def fit_3param(ts, cs, lo=0.01, hi=20.0, iters=50):
    """Least squares of C = a + b exp(-n t) in all three parameters (the baseline a is free): golden-section search for n (1/h) on a
    log scale, the linear part solved exactly.  Returns (n, a)."""
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    a_, b_ = math.log(lo), math.log(hi)
    c_, d_ = b_ - phi * (b_ - a_), a_ + phi * (b_ - a_)
    fc, fd = _lin2(ts, cs, math.exp(c_))[0], _lin2(ts, cs, math.exp(d_))[0]
    for _ in range(iters):
        if fc < fd:
            b_, d_, fd = d_, c_, fc
            c_ = b_ - phi * (b_ - a_)
            fc = _lin2(ts, cs, math.exp(c_))[0]
        else:
            a_, c_, fc = c_, d_, fd
            d_ = a_ + phi * (b_ - a_)
            fd = _lin2(ts, cs, math.exp(d_))[0]
    n = math.exp(0.5 * (a_ + b_))
    return n, _lin2(ts, cs, n)[1]


def percentile(sorted_values, q):
    """Linear-interpolated percentile (q in 0..1) of a sorted list."""
    pos = q * (len(sorted_values) - 1)
    i = int(math.floor(pos))
    j = min(i + 1, len(sorted_values) - 1)
    return sorted_values[i] + (pos - i) * (sorted_values[j] - sorted_values[i])


def decay_trials(method, n_true, c0, c_out, window_h, dt_min, sigma, seeds, c_out_assumed=None, floor_sigma=0.0):
    """Relative error (n_est / n_true - 1) of an estimator over `seeds` seeds (seeds 1..seeds).  Returns (median, p5, p95, failed).
    method: 'log' (needs c_out_assumed) or 'free' (3-parameter)."""
    errs, failed = [], 0
    for s in range(1, seeds + 1):
        ts, cs = synth_decay(n_true, c0, c_out, window_h, dt_min, sigma, s)
        if method == 'log':
            n = fit_log(ts, cs, c_out_assumed, floor_sigma * sigma)
        else:
            n = fit_3param(ts, cs)[0]
        if n is None or not math.isfinite(n):
            failed += 1
            continue
        errs.append(n / n_true - 1.0)
    errs.sort()
    if not errs:
        return None, None, None, failed
    return percentile(errs, 0.5), percentile(errs, 0.05), percentile(errs, 0.95), failed


def steady_inverse_error(delta_c, dc_out_error):
    """Relative error of N = gen / (V (C_ss - C_out)) when C_out is wrong by dc_out_error ppm and the true rise is delta_c ppm."""
    return delta_c / (delta_c - dc_out_error) - 1.0


# --- L2-15: infiltration (power law and stack) ---------------------------------------------------------------------

def stack_dp(h, t_in, t_out, p=psychro.P_ATM):
    """Pressure difference (Pa) between inside and outside air columns of height h (m): g h p / R (1/T_out - 1/T_in), ideal gas."""
    return G0 * h * p / psychro.R_A * (1.0 / t_out - 1.0 / t_in)


def leak_coefficient(n50, volume, n_exp, n_leaks=2):
    """C of Q = C dp^n (m3/s, Pa) for each of n_leaks equal leaks so that the whole envelope passes n50 volumes per hour at 50 Pa."""
    return n50 * volume / 3600.0 / (n_leaks * 50.0 ** n_exp)


def one_zone_stack(c_low, c_up, h, t_in, t_out, n_exp, p=psychro.P_ATM):
    """Single zone with a low leak (height 0) and a high leak (height h), no wind.  Warm inside: mass balance rho_o C_low (-dp0)^n =
    rho_i C_up (dp0 + (rho_o - rho_i) g h)^n for the inside-minus-outside pressure dp0 at floor level, by bisection.
    Cold inside the flow reverses (in at the high leak, out at the low leak): rho_i C_low dp0^n = rho_o C_up (-(dp0 + top))^n.
    No temperature difference: no flow, the neutral plane is the limit of a vanishing difference.
    Returns (q_in m3/s at outdoor density, neutral-plane height m, dp0)."""
    rho_o, rho_i = p / (psychro.R_A * t_out), p / (psychro.R_A * t_in)
    top = (rho_o - rho_i) * G0 * h
    if top == 0.0:
        r = (c_up / c_low) ** (1.0 / n_exp)
        return 0.0, h * r / (1.0 + r), 0.0
    if top < 0.0:
        lo, hi = 0.0, -top       # residual(lo) < 0 (the low leak passes nothing), residual(hi) > 0 (the high leak passes nothing), increasing in dp0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if rho_i * c_low * mid ** n_exp - rho_o * c_up * (-top - mid) ** n_exp < 0:
                lo = mid
            else:
                hi = mid
        dp0 = 0.5 * (lo + hi)
        return c_up * (-(dp0 + top)) ** n_exp, -dp0 / ((rho_o - rho_i) * G0), dp0

    def residual(dp0):
        return rho_o * c_low * (-dp0) ** n_exp - rho_i * c_up * (dp0 + top) ** n_exp

    lo, hi = -top, 0.0           # residual(lo) > 0 (no pressure on the low leak is taken as dp0 -> -top: top leak sees 0), residual(hi) < 0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if residual(mid) > 0:
            lo = mid
        else:
            hi = mid
    dp0 = 0.5 * (lo + hi)
    return c_low * (-dp0) ** n_exp, -dp0 / ((rho_o - rho_i) * G0), dp0


# --- L2-16: two rooms ----------------------------------------------------------------------------------------------

def solve_linear(a, b):
    """Gaussian elimination with partial pivoting for a small dense system a x = b (lists)."""
    n = len(b)
    m = [list(row) + [bb] for row, bb in zip(a, b)]
    for i in range(n):
        piv = max(range(i, n), key=lambda r: abs(m[r][i]))
        if abs(m[piv][i]) < 1e-300:
            raise ValueError('singular matrix')
        m[i], m[piv] = m[piv], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            for c in range(i, n + 1):
                m[r][c] -= f * m[i][c]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def two_room_matrix(c1, c2, g1o, g2o, g12, rho_cp_q=0.0, direction=1):
    """A of dθ/dt = A θ + (Q1/C1, Q2/C2) with θ_i = T_i - T_out.  g12: wall conductance between the rooms (W/K, symmetric).
    rho_cp_q: heat capacity flow (W/K) of outdoor air that passes through both rooms; direction +1 = outdoor -> room 1 -> room 2 -> outdoor,
    -1 = outdoor -> room 2 -> room 1 -> outdoor."""
    a = [[-(g1o + g12) / c1, g12 / c1], [g12 / c2, -(g2o + g12) / c2]]
    if direction >= 0:
        a[0][0] -= rho_cp_q / c1
        a[1][0] += rho_cp_q / c2
        a[1][1] -= rho_cp_q / c2
    else:
        a[1][1] -= rho_cp_q / c2
        a[0][1] += rho_cp_q / c1
        a[0][0] -= rho_cp_q / c1
    return a


def eig2(a):
    """Eigenvalues (real) of a 2x2 matrix with a[0][1] a[1][0] >= 0 (so the discriminant is never negative), larger first."""
    tr, det = a[0][0] + a[1][1], a[0][0] * a[1][1] - a[0][1] * a[1][0]
    disc = tr * tr / 4.0 - det
    if disc < 0:
        raise ValueError('complex eigenvalues')
    r = math.sqrt(disc)
    return tr / 2.0 + r, tr / 2.0 - r


def scan_two_room_bounds(n, seed, n_monotone=2000):
    """Random search for a counterexample of four statements about the two time constants of two rooms joined by G12 (no air flow):
    long >= (C1 + C2)/(G1o + G2o);  long <= max(C1/G1o, C2/G2o);  short <= min(C1/G1o, C2/G2o);  both decrease when G12 grows
    (checked on the first n_monotone samples over 40 values of G12 from 0.1 to 1e4 W/K).
    Samples: C 1e5..1e7 J/K, G 1..1000 W/K, G12 0.1..1e4 W/K, log-uniform; random.Random(seed).  Returns the four counts of violations."""
    rnd = random.Random(seed)
    out = {'long_below_lumped': 0, 'long_above_max': 0, 'short_above_min': 0, 'not_monotone': 0}
    for k in range(n):
        c1, c2 = 10 ** rnd.uniform(5, 7), 10 ** rnd.uniform(5, 7)
        g1, g2 = 10 ** rnd.uniform(0, 3), 10 ** rnd.uniform(0, 3)
        g12 = 10 ** rnd.uniform(-1, 4)
        l1, l2 = eig2(two_room_matrix(c1, c2, g1, g2, g12))
        t_long, t_short = -1.0 / l1, -1.0 / l2
        if t_long < (c1 + c2) / (g1 + g2) * (1 - 1e-12):
            out['long_below_lumped'] += 1
        if t_long > max(c1 / g1, c2 / g2) * (1 + 1e-12):
            out['long_above_max'] += 1
        if t_short > min(c1 / g1, c2 / g2) * (1 + 1e-12):
            out['short_above_min'] += 1
        if k < n_monotone:
            prev = None
            for j in range(40):
                m1, m2 = eig2(two_room_matrix(c1, c2, g1, g2, 10 ** (-1 + 0.125 * j)))
                cur = (-1.0 / m1, -1.0 / m2)
                if prev and (cur[0] > prev[0] * (1 + 1e-12) or cur[1] > prev[1] * (1 + 1e-12)):
                    out['not_monotone'] += 1
                    break
                prev = cur
    return out


def expm2(a, t):
    """exp(A t) of a 2x2 matrix with distinct real eigenvalues (Sylvester's formula)."""
    l1, l2 = eig2(a)
    e1, e2 = math.exp(l1 * t), math.exp(l2 * t)
    if l1 == l2:
        raise ValueError('equal eigenvalues')
    out = [[0.0, 0.0], [0.0, 0.0]]
    for i in range(2):
        for j in range(2):
            d = 1.0 if i == j else 0.0
            out[i][j] = (e1 * (a[i][j] - l2 * d) - e2 * (a[i][j] - l1 * d)) / (l1 - l2)
    return out


def affine_response(a, b, x0, t):
    """x(t) of dx/dt = A x + b from x0, exact for a 2x2 A: x_ss + exp(At)(x0 - x_ss), x_ss = -A^-1 b."""
    xss = solve_linear(a, [-v for v in b])
    e = expm2(a, t)
    d = [x0[0] - xss[0], x0[1] - xss[1]]
    return [xss[i] + e[i][0] * d[0] + e[i][1] * d[1] for i in range(2)], xss


def co2_series_matrix(v1, v2, q):
    """c_i = C_i - C_out; flow q from outdoors through room 1 and room 2 and out: dc/dt = A c + (G1/V1, G2/V2)."""
    return [[-q / v1, 0.0], [q / v2, -q / v2]]


def co2_exchange_matrix(v1, v2, q1, q2, q12):
    """Each room has its own outdoor-air flow (q1, q2) and a two-way exchange q12 (m3/s each way) through an opening."""
    return [[-(q1 + q12) / v1, q12 / v1], [q12 / v2, -(q2 + q12) / v2]]


# --- L2-16: pressure and flow of a two-room network ----------------------------------------------------------------

def power_flow(c, dp, n, dp_small=1e-3):
    """Signed flow c sign(dp) |dp|^n (m3/s); below |dp| < dp_small it is linear with the same value at dp_small (finite slope at zero,
    as the regularisation of Buildings' power-law models does; the form here is the page's own)."""
    if abs(dp) >= dp_small:
        return c * math.copysign(abs(dp) ** n, dp)
    return c * dp_small ** (n - 1.0) * dp


def power_slope(c, dp, n, dp_small=1e-3):
    return c * n * abs(dp) ** (n - 1.0) if abs(dp) >= dp_small else c * dp_small ** (n - 1.0)




def two_room_network(supply, exhaust, c1, c2, cd, n_leak=0.65, n_door=0.5, tol=1e-12):
    """Pressures (Pa, relative to outdoors) P1, P2 of two rooms joined by a door (coefficient cd, exponent n_door), each with a leak to
    the outdoors (c1, c2, exponent n_leak).  supply = (s1, s2) and exhaust = (e1, e2) are fan flows in m3/s into and out of each room.
    Volume balance of each room by Newton's method with the analytic Jacobian.  Returns a dict with the pressures and the signed flows
    (leak flows positive = out of the room; door flow positive = from room 1 to room 2) and the iteration count."""
    s1, s2 = supply
    e1, e2 = exhaust
    p1, p2 = 0.0, 0.0
    for it in range(1, 101):
        f1 = s1 - e1 - power_flow(c1, p1, n_leak) - power_flow(cd, p1 - p2, n_door)
        f2 = s2 - e2 + power_flow(cd, p1 - p2, n_door) - power_flow(c2, p2, n_leak)
        d1, d2, dd = power_slope(c1, p1, n_leak), power_slope(c2, p2, n_leak), power_slope(cd, p1 - p2, n_door)
        s_a, s_b = solve_linear([[-d1 - dd, dd], [dd, -d2 - dd]], [-f1, -f2])
        p1, p2 = p1 + s_a, p2 + s_b
        if max(abs(s_a), abs(s_b)) < tol:
            break
    return {'p1': p1, 'p2': p2, 'q_leak1': power_flow(c1, p1, n_leak), 'q_leak2': power_flow(c2, p2, n_leak),
            'q_door': power_flow(cd, p1 - p2, n_door), 'iterations': it}


def co2_network_steady(net, supply, exhaust, gen1, gen2, c_out=C_OUT):
    """Steady CO2 (ppm) of the two rooms for the flows of two_room_network, with upwind transport: air that enters a room brings the
    concentration of where it comes from (outdoors for a fan and for a leak that flows in, the other room for the door); air that
    leaves takes the room's own concentration.  gen1, gen2: m3/s of CO2."""
    s1, s2 = supply
    e1, e2 = exhaust
    ql1, ql2, qd = net['q_leak1'], net['q_leak2'], net['q_door']
    a = [[e1 + max(ql1, 0.0) + max(qd, 0.0), -max(-qd, 0.0)], [-max(qd, 0.0), e2 + max(ql2, 0.0) + max(-qd, 0.0)]]
    b = [gen1 * 1e6 + (s1 + max(-ql1, 0.0)) * c_out, gen2 * 1e6 + (s2 + max(-ql2, 0.0)) * c_out]
    return solve_linear(a, b)
