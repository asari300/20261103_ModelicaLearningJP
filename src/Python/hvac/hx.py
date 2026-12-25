#!/usr/bin/env python3
"""HVAC deep dive, heat exchanger (S217): L1-3 design equations (UA, LMTD, epsilon) and L2-2 epsilon-NTU, part load, discretization.

Standard library only; no random numbers.  SI units inside (K, W, W/K, kg/s).  Counter flow and parallel flow, two streams,
constant specific heats, constant UA unless a function says otherwise.  The "coil" functions repeat the relations that
Buildings 12.1.2 uses in Buildings.Fluid.HeatExchangers.DryCoilEffectivenessNTU (HADryCoil.mo: hA ~ (m_flow/m_flow_nominal)^n,
n = 0.85 water side and 0.8 air side, r_nominal = 2/3), so that omc results can be compared (data/hvac-hx-omc/).
"""
import math

CP_WATER = 4184.0      # Modelica.Media.Water.ConstantPropertyLiquidWater cp_const (MSL 4.1.0)
CP_AIR = 1005.45       # Modelica.Media.Air.SimpleAir cp_const (MSL 4.1.0)
N_WATER, N_AIR, R_NOMINAL = 0.85, 0.8, 2.0 / 3.0   # Buildings 12.1.2 HADryCoil / DryCoilEffectivenessNTU defaults


# --- effectiveness ---------------------------------------------------------------------------------------------

def eps_counter(ntu, cr):
    """Counter flow.  cr = Cmin/Cmax in [0, 1].  Written with expm1 so that cr -> 1 has no 0/0."""
    if ntu < 0 or not 0.0 <= cr <= 1.0:
        raise ValueError('ntu >= 0 and 0 <= cr <= 1')
    if cr == 1.0:
        return ntu / (1.0 + ntu)
    a = ntu * (1.0 - cr)
    return -math.expm1(-a) / ((1.0 - cr) - cr * math.expm1(-a))


def eps_counter_naive(ntu, cr):
    """The textbook form, (1-exp(-a)) / (1 - cr*exp(-a)), with no care for cr -> 1."""
    a = ntu * (1.0 - cr)
    return (1.0 - math.exp(-a)) / (1.0 - cr * math.exp(-a))


def eps_parallel(ntu, cr):
    return -math.expm1(-ntu * (1.0 + cr)) / (1.0 + cr)


def eps_single_stream(ntu):
    """cr = 0 (one side condenses or evaporates, or has a huge capacity rate): the flow arrangement no longer matters."""
    return -math.expm1(-ntu)


def eps(flow, ntu, cr):
    return {'counter': eps_counter, 'parallel': eps_parallel}[flow](ntu, cr)


def ntu_counter(eps_value, cr, lo=0.0, hi=200.0):
    """Inverse of eps_counter by bisection (eps is increasing in NTU).  eps_value must be below the limit eps(NTU->inf)."""
    if not 0.0 < eps_value < 1.0:
        raise ValueError('eps must be in (0, 1)')
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if eps_counter(mid, cr) < eps_value:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# --- one exchanger, given UA -----------------------------------------------------------------------------------

def exchanger(flow, ua, c_hot, c_cold, t_hot_in, t_cold_in):
    """Heat exchanged and outlet temperatures from epsilon-NTU.  c_hot may be math.inf (hot side at a fixed temperature)."""
    cmin, cmax = min(c_hot, c_cold), max(c_hot, c_cold)
    cr = 0.0 if math.isinf(cmax) else cmin / cmax
    ntu = ua / cmin
    e = eps(flow, ntu, cr)
    q = e * cmin * (t_hot_in - t_cold_in)
    t_hot_out = t_hot_in - (0.0 if math.isinf(c_hot) else q / c_hot)
    t_cold_out = t_cold_in + q / c_cold
    return {'cmin': cmin, 'cr': cr, 'ntu': ntu, 'eps': e, 'q': q, 't_hot_out': t_hot_out, 't_cold_out': t_cold_out}


def end_differences(flow, t_hot_in, t_cold_in, t_hot_out, t_cold_out):
    """Temperature difference at the two ends (end 1 = where the hot stream enters)."""
    if flow == 'counter':
        return t_hot_in - t_cold_out, t_hot_out - t_cold_in
    return t_hot_in - t_cold_in, t_hot_out - t_cold_out


# --- log-mean temperature difference ---------------------------------------------------------------------------

def lmtd_naive(d1, d2):
    """(d1 - d2) / ln(d1 / d2): fails or loses digits when d1 is close to d2."""
    return (d1 - d2) / math.log(d1 / d2)


def lmtd(d1, d2):
    """Same quantity written with log1p; the limit d1 = d2 gives d1."""
    if d1 <= 0 or d2 <= 0:
        raise ValueError('both end differences must be positive')
    x = (d2 - d1) / d1
    if x == 0.0:
        return d1
    return d1 * x / math.log1p(x)


def lmtd_reference(d1, d2):
    """50-digit reference with decimal (standard library)."""
    from decimal import Decimal, getcontext
    getcontext().prec = 50
    a, b = Decimal(d1), Decimal(d2)
    if a == b:
        return float(a)
    return float((a - b) / (a / b).ln())


def amtd(d1, d2):
    return 0.5 * (d1 + d2)


def q_from_lmtd(flow, ua, c_hot, c_cold, t_hot_in, t_cold_in, tol=1e-12):
    """UA, flow rates and inlets known, outlets unknown: bisection on the heat duty Q of  f(Q) = UA*LMTD(Q) - Q = 0.
    Returns (Q, number of bisection steps)."""
    qmax = min(c_hot, c_cold) * (t_hot_in - t_cold_in)

    def f(q):
        t_hot_out = t_hot_in - (0.0 if math.isinf(c_hot) else q / c_hot)
        d1, d2 = end_differences(flow, t_hot_in, t_cold_in, t_hot_out, t_cold_in + q / c_cold)
        return ua * lmtd(d1, d2) - q

    lo, hi = 0.0, qmax * (1.0 - 1e-15)
    steps = 0
    while hi - lo > tol * qmax:
        mid = 0.5 * (lo + hi)
        try:
            positive = f(mid) > 0
        except ValueError:
            positive = False
        if positive:
            lo = mid
        else:
            hi = mid
        steps += 1
    return 0.5 * (lo + hi), steps


def q_fixed_point(flow, ua, c_hot, c_cold, t_hot_in, t_cold_in, tol=1e-9, limit=200):
    """Q <- UA*LMTD(Q), starting at half of Qmax.  Returns (Q or None, steps, why it stopped)."""
    qmax = min(c_hot, c_cold) * (t_hot_in - t_cold_in)
    q = 0.5 * qmax
    for step in range(1, limit + 1):
        t_hot_out = t_hot_in - (0.0 if math.isinf(c_hot) else q / c_hot)
        d1, d2 = end_differences(flow, t_hot_in, t_cold_in, t_hot_out, t_cold_in + q / c_cold)
        if d1 <= 0 or d2 <= 0:
            return None, step, 'end difference <= 0'
        q_next = ua * lmtd(d1, d2)
        if abs(q_next - q) < tol * qmax:
            return q_next, step, 'converged'
        q = q_next
    return None, limit, 'not converged'


# --- N-cell model ----------------------------------------------------------------------------------------------

def discretized_q(flow, n_cells, ua, c_hot, c_cold, t_hot_in, t_cold_in):
    """Heat duty of an exchanger cut into N well-mixed cells in each stream (upwind), UA/N per cell, steady state.
    Parallel flow marches along the cells.  Counter flow is solved by shooting on the cold outlet temperature (linear).
    The duty is read on the cold side, so that c_hot = math.inf (hot side at a fixed temperature) loses no digits."""
    g = ua / n_cells
    hot_fixed = math.isinf(c_hot)

    def hot_cell(t_h_prev, t_c):
        return t_hot_in if hot_fixed else (c_hot * t_h_prev + g * t_c) / (c_hot + g)

    if flow == 'counter':
        def march(t_c_guess):
            t_h_prev, t_c = t_hot_in, t_c_guess     # cold temperature of cell 1 (its outlet)
            for _ in range(n_cells):
                t_h = hot_cell(t_h_prev, t_c)
                t_c = t_c - g * (t_h - t_c) / c_cold        # cold side of the cell: C_c (t_c_cell - t_c_upstream) = g (t_h - t_c_cell)
                t_h_prev = t_h
            return t_c                                       # cold temperature entering cell N from outside

        e0, e1 = march(0.0), march(1.0)
        t_cold_out = (t_cold_in - e0) / (e1 - e0)           # entering cold temperature must equal t_cold_in
    else:
        t_h_prev, t_c_prev = t_hot_in, t_cold_in
        for _ in range(n_cells):
            # cell: hot  C_h (t_h_prev - t_h) = g (t_h - t_c);  cold  C_c (t_c - t_c_prev) = g (t_h - t_c)
            if hot_fixed:
                t_h = t_hot_in
                t_c = (c_cold * t_c_prev + g * t_h) / (c_cold + g)
            else:
                a11, a12, b1 = c_hot + g, -g, c_hot * t_h_prev
                a21, a22, b2 = -g, c_cold + g, c_cold * t_c_prev
                det = a11 * a22 - a12 * a21
                t_h = (b1 * a22 - a12 * b2) / det
                t_c = (a11 * b2 - a21 * b1) / det
            t_h_prev, t_c_prev = t_h, t_c
        t_cold_out = t_c_prev
    return c_cold * (t_cold_out - t_cold_in)


# --- temperature profile along the exchanger (analytic) --------------------------------------------------------

def profile(flow, ua, c_hot, c_cold, t_hot_in, t_cold_in, points=41):
    """Hot and cold temperature at the position s in [0, 1] of the heat transfer area (s = 0 where the hot stream enters)."""
    res = exchanger(flow, ua, c_hot, c_cold, t_hot_in, t_cold_in)
    q = res['q']
    out = []
    for i in range(points):
        s = i / (points - 1)
        # parallel: Th(s) = Thi - Q_s / Ch with Q_s the heat transferred up to s;  closed form from the ODEs
        if flow == 'parallel':
            k = ua * (1.0 / c_hot + 1.0 / c_cold)
            d0 = t_hot_in - t_cold_in
            d = d0 * math.exp(-k * s)
            qs = (d0 - d) / (1.0 / c_hot + 1.0 / c_cold)
        else:
            # counter: the cold stream runs from s = 1 to s = 0.  With Qs the heat passed over [0, s]:
            # Th(s) = Thi - Qs/Ch, Tc(s) = Tco - Qs/Cc, d = Th - Tc obeys d' = -k d with k = UA (1/Ch - 1/Cc)
            k = ua * (1.0 / c_hot - 1.0 / c_cold)
            d0 = t_hot_in - res['t_cold_out']
            d = d0 * math.exp(-k * s)
            dinv = 1.0 / c_cold - 1.0 / c_hot
            qs = (d - d0) / dinv if abs(dinv) > 1e-15 else q * s
        th = t_hot_in - qs / c_hot
        tc = (t_cold_in + qs / c_cold) if flow == 'parallel' else (res['t_cold_out'] - qs / c_cold)
        out.append((s, th, tc))
    return out


# --- air-water coil with flow-dependent UA (the relations of Buildings 12.1.2 DryCoilEffectivenessNTU) -------------

def coil_nominal(eps_nom, t_water_in, t_air_in, m_water, m_air, r=R_NOMINAL):
    """UA and the two hA at the nominal point for a counter flow coil.  Returns dict."""
    c_w, c_a = m_water * CP_WATER, m_air * CP_AIR
    cmin, cmax = min(c_w, c_a), max(c_w, c_a)
    ntu = ntu_counter(eps_nom, cmin / cmax)
    ua = ntu * cmin
    ha_w = ua * (r + 1.0) / r
    return {'c_w': c_w, 'c_a': c_a, 'z': cmin / cmax, 'ntu': ntu, 'ua': ua, 'ha_w': ha_w, 'ha_a': r * ha_w,
            'q_nom': eps_nom * cmin * (t_water_in - t_air_in)}


def coil_ua(nom, f_water, f_air=1.0, flow_dependent=True):
    if not flow_dependent:
        return nom['ua']
    return 1.0 / (1.0 / (nom['ha_w'] * f_water ** N_WATER) + 1.0 / (nom['ha_a'] * f_air ** N_AIR))


def coil_duty(nom, f_water, t_water_in, t_air_in, flow_dependent=True, f_air=1.0):
    """Heat from the water to the air (W), effectiveness, UA at a water flow fraction f_water of nominal."""
    ua = coil_ua(nom, f_water, f_air, flow_dependent)
    res = exchanger('counter', ua, nom['c_w'] * f_water, nom['c_a'] * f_air, t_water_in, t_air_in)
    return res['q'], res['eps'], ua, res


if __name__ == '__main__':
    r = exchanger('counter', 2500.0, 2090.0, 1672.0, 353.15, 293.15)
    print(r)
