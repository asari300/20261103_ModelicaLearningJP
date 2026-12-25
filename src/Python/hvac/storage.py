#!/usr/bin/env python3
"""Stratified thermal storage tank for the HVAC deep dive (L2-11 stratification, L3-5 library components), S230.

Standard library only.  A vertical tank is cut into n layers (index 0 = top).  Water has constant properties (the values of Buildings.Media.Water, which
extends Modelica.Media.Water.ConstantPropertyLiquidWater: rho 995.586 kg/m3, cp 4184 J/(kg K), lambda 0.598 W/(m K)).  Each layer is one fully mixed volume.

The balance of layer i (temperature T_i, heat capacity C = rho cp V / n) is

    C dT_i/dt = advection (first-order upwind, i.e. the layers in series) + conduction between layers + loss through the insulation + buoyancy

  * advection: |m| cp (T_upstream - T_i); the flow is down (mdot > 0, in at the top) or up (mdot < 0, in at the bottom)
  * conduction: G_f (T_{i-1} - T_i) + G_f (T_{i+1} - T_i) with G_f = A lambda / h_seg
  * loss: the layers have the conductances of Buildings.Fluid.Storage.BaseClasses.PartialStratified (side: 2 pi k_ins h_seg / ln((r + d)/r) to the ambient,
    top and bottom: A k_ins / d_ins attached to the end layers)
  * buoyancy: Buildings' model, heat flow k max(T_{i+1} - T_i, 0)^2 from layer i+1 to the layer above, k = C / tau; or an instant average of neighbours;
    or a large conductivity on inverted pairs

The 'enhanced' option adds the heat that the third-order upwind (QUICK) scheme of Buildings.Fluid.Storage.BaseClasses.ThirdOrderStratifier adds, with
under-relaxation alpha = 0.5.  Everything here is a model on an assumed tank (1 m3, 1.5 m, 0.1 m of insulation with 0.04 W/(m K)); nothing is measured.
"""
import math

T0 = 273.15
RHO = 995.586
CP = 4184.0
LAM = 0.598
ALPHA_W = LAM / (RHO * CP)          # thermal diffusivity of the water, m2/s
VOL = 1.0
HEIGHT = 1.5
D_INS = 0.1
K_INS = 0.04
T_AMB = 293.15
AREA = VOL / HEIGHT
RADIUS = math.sqrt(AREA / math.pi)
QUICK_ALPHA = 0.5
# AixLib.Fluid.Storage.BaseClasses.HeatTransferLambdaEff (v3.0.1): effective conductivity of an inverted pair, constants of that file
LAM_AIXLIB = 0.64
BETA_AIXLIB = 350e-6
KAPPA_AIXLIB = 0.41
RHO_AIXLIB = 1000.0
CP_AIXLIB = 4180.0


def c2k(t):
    return t + T0


def conductances(n, vol=VOL, height=HEIGHT, d_ins=D_INS, k_ins=K_INS):
    """Heat capacity of a layer (J/K), conductance between layers, to the ambient from one layer's side, and through the top or the bottom (W/K)."""
    h_seg = height / n
    area = vol / height
    r = math.sqrt(area / math.pi)
    return {'C': RHO * CP * vol / n, 'h': h_seg, 'A': area, 'gf': area * LAM / h_seg, 'gw': 2.0 * math.pi * k_ins * h_seg / math.log((r + d_ins) / r), 'gtb': area * k_ins / d_ins}


def lam_eff_viskanta(d_t, h):
    """Effective conductivity (W/(m K)) of AixLib's HeatTransferLambdaEff for a temperature inversion d_t (K) between layers of height h (m):
    lambda^2 = (g beta dT / h) (2/3 rho cp kappa h^2)^2.  Zero if d_t <= 0."""
    if d_t <= 0.0:
        return 0.0
    return math.sqrt(9.81 * BETA_AIXLIB * d_t / h) * (2.0 / 3.0) * RHO_AIXLIB * CP_AIXLIB * KAPPA_AIXLIB * h * h


def equivalent_conductance(n, d_t, model, tau=1.0, keff=1000.0):
    """Conductance (W/K) that the inversion model puts between two layers whose temperature differs by d_t (K, lower layer warmer):
    'buildings' k dT with k = C/tau, 'aixlib' (lambda_eff + 0.64) A/h, 'keff' keff x the conduction of the water."""
    c = conductances(n)
    if model == 'buildings':
        return c['C'] / tau * d_t
    if model == 'aixlib':
        return (lam_eff_viskanta(d_t, c['h']) + LAM_AIXLIB) * c['A'] / c['h']
    return c['gf'] * keff


def total_loss_conductance(n=10, **kw):
    """Whole-tank loss conductance (W/K) of the layers above: n side pieces plus the top and the bottom."""
    c = conductances(n, **kw)
    return n * c['gw'] + 2.0 * c['gtb']


def quick_faces(h, mdot, n):
    """Face temperatures: first-order upwind (tu) and Buildings' third-order (tq) values; h = [inlet at the top, layers 0..n-1, inlet at the bottom]."""
    fwd = mdot > 0
    tu = [h[j] if fwd else h[j + 1] for j in range(n + 1)]
    tq = list(tu)
    for j in range(2, n - 1):
        if fwd:
            tq[j] = 0.5 * (h[j] + h[j + 1]) - 0.125 * (h[j - 1] + h[j + 1] - 2.0 * h[j])
        else:
            tq[j] = 0.5 * (h[j] + h[j + 1]) - 0.125 * (h[j + 2] + h[j] - 2.0 * h[j + 1])
    return tu, tq


def derivs(T, n, mdot, t_in, loss=True, cond=1.0, tau=None, enhanced=False, keff=None, visk=False, t_amb=T_AMB, geom=None):
    """dT/dt of every layer.  cond multiplies the conduction (0 switches it off); tau (s) switches Buildings' buoyancy on; keff multiplies the conductance
    of pairs that are inverted (lower layer warmer); enhanced adds the third-order correction."""
    c = geom or conductances(n)
    d = [0.0] * n
    a = abs(mdot) * CP
    if mdot > 0:
        for i in range(n):
            d[i] += a * ((t_in if i == 0 else T[i - 1]) - T[i])
    elif mdot < 0:
        for i in range(n):
            d[i] += a * ((t_in if i == n - 1 else T[i + 1]) - T[i])
    if enhanced and mdot != 0.0:
        h = [t_in if mdot > 0 else T[0]] + list(T) + [t_in if mdot < 0 else T[-1]]
        tu, tq = quick_faces(h, mdot, n)
        for i in range(n):
            d[i] -= QUICK_ALPHA * CP * mdot * ((tq[i + 1] - tq[i]) - (tu[i + 1] - tu[i]))
    for i in range(n - 1):
        g = c['gf'] * cond
        if visk:
            g = (lam_eff_viskanta(T[i + 1] - T[i], c['h']) + LAM_AIXLIB) * c['A'] / c['h']
        elif keff and T[i + 1] > T[i]:
            g = c['gf'] * keff
        q = g * (T[i + 1] - T[i])
        d[i] += q
        d[i + 1] -= q
    if loss:
        for i in range(n):
            d[i] += c['gw'] * (t_amb - T[i])
        d[0] += c['gtb'] * (t_amb - T[0])
        d[n - 1] += c['gtb'] * (t_amb - T[n - 1])
    if tau:
        k = c['C'] / tau
        for i in range(n - 1):
            dt_ = T[i + 1] - T[i]
            if dt_ > 0.0:
                q = k * dt_ * dt_
                d[i] += q
                d[i + 1] -= q
    return [x / c['C'] for x in d]


def rate_bound(T, n, mdot, loss, cond, tau, enhanced, keff, c, visk=False):
    """Upper bound (1/s) of the size of the eigenvalues of the right-hand side, used to choose a stable step of the Runge-Kutta method."""
    b = 2.0 * abs(mdot) * CP * (3.0 if enhanced else 1.0) + 4.0 * c['gf'] * max(cond, keff or 0.0) + (2.0 * c['gw'] + 2.0 * c['gtb'] if loss else 0.0)
    inv = max([T[i + 1] - T[i] for i in range(n - 1)] + [0.0])
    if tau:
        b += 4.0 * c['C'] / tau * inv
    if visk:
        b += 4.0 * (lam_eff_viskanta(inv, c['h']) + LAM_AIXLIB) * c['A'] / c['h']
    return b / c['C']


def simulate(n, T_start, mdot, t_in, t_end, out_dt=10.0, dt_max=2.0, mix_average=False, **opt):
    """Fourth-order Runge-Kutta with a step of 0.1 / rate_bound (at most dt_max, 2 s), ending exactly on the multiples of out_dt.
    Returns the times and the temperatures (K) of all layers at those times.  mix_average=True also averages every inverted pair after each step."""
    c = opt.get('geom') or conductances(n)
    opt['geom'] = c
    keys = ('loss', 'cond', 'tau', 'enhanced', 'keff', 'visk')
    kw = {k: opt[k] for k in keys if k in opt}
    full = dict(kw, geom=c)
    T = list(T_start)
    times, rows = [0.0], [list(T)]
    t = 0.0
    nout = int(round(t_end / out_dt))
    for k in range(1, nout + 1):
        target = k * out_dt
        while t < target - 1e-9:
            lam = rate_bound(T, n, mdot, kw.get('loss', True), kw.get('cond', 1.0), kw.get('tau'), kw.get('enhanced', False), kw.get('keff'), c, kw.get('visk', False))
            dt = min(dt_max, 0.1 / lam if lam > 0 else dt_max, target - t)
            k1 = derivs(T, n, mdot, t_in, **full)
            k2 = derivs([x + 0.5 * dt * y for x, y in zip(T, k1)], n, mdot, t_in, **full)
            k3 = derivs([x + 0.5 * dt * y for x, y in zip(T, k2)], n, mdot, t_in, **full)
            k4 = derivs([x + dt * y for x, y in zip(T, k3)], n, mdot, t_in, **full)
            T = [x + dt / 6.0 * (a + 2 * b + 2 * cc + d) for x, a, b, cc, d in zip(T, k1, k2, k3, k4)]
            if mix_average:
                T = convective_adjustment(T)
            t += dt
        times.append(target)
        rows.append(list(T))
    return times, rows


def convective_adjustment(T):
    """Replace every inverted neighbour pair (lower layer warmer) by its mean, until no inversion is left.  Every pass keeps the sum of T."""
    T = list(T)
    for _ in range(10000):
        changed = False
        for i in range(len(T) - 1):
            if T[i + 1] > T[i] + 1e-12:
                m = 0.5 * (T[i] + T[i + 1])
                T[i] = T[i + 1] = m
                changed = True
        if not changed:
            break
    return T


def sort_profile(T):
    """Swap model of an overturn: the warmest layers rise to the top (a plume that does not mix).  Keeps the multiset of temperatures."""
    return sorted(T, reverse=True)


def max_inversion(T):
    return max([T[i + 1] - T[i] for i in range(len(T) - 1)] + [0.0])


# ---- discharge of a hot tank with cold water ---------------------------------------------------------------------------------------------------------

def chain_outlet(n, theta):
    """Outlet temperature, as a fraction of (T_hot - T_cold), of n fully mixed volumes in series (upwind advection only) that start at T_hot and are
    flushed with cold water; theta = drawn volume / tank volume.  It is the probability that a Poisson variable of mean n theta is below n."""
    x = n * theta
    if x == 0.0:
        return 1.0
    return sum(math.exp(-x + k * math.log(x) - math.lgamma(k + 1)) for k in range(n))


def usable_theta(n, frac, lo=0.0, hi=2.0):
    """Drawn volume (fraction of the tank) when the outlet of the chain has fallen to frac of the temperature difference."""
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if chain_outlet(n, mid) > frac:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def usable_heat_ratio(n, frac, steps=4000):
    """Heat above the threshold that the chain delivers until the outlet reaches the threshold, divided by what a piston flow (n -> infinity) delivers."""
    th = usable_theta(n, frac)
    h = th / steps
    s = 0.5 * ((chain_outlet(n, 0.0) - frac) + (chain_outlet(n, th) - frac))
    for k in range(1, steps):
        s += chain_outlet(n, k * h) - frac
    return s * h / (1.0 - frac)


def crossing(times, values, level):
    """First time at which values falls below level (linear interpolation).  None if it never does."""
    for k in range(1, len(values)):
        if values[k - 1] > level >= values[k]:
            return times[k - 1] + (times[k] - times[k - 1]) * (values[k - 1] - level) / (values[k - 1] - values[k])
    return None


def usable_from_run(times, tops, mdot, t_thr):
    """Drawn volume (fraction of the tank) until the outlet temperature falls below t_thr, and the heat above t_thr (fraction of the piston-flow value)."""
    tc = crossing(times, tops, t_thr)
    if tc is None:
        return None, None
    q = 0.0
    for k in range(1, len(times)):
        if times[k - 1] >= tc:
            break
        t1 = min(times[k], tc)
        f0 = tops[k - 1] - t_thr
        f1 = (tops[k - 1] + (tops[k] - tops[k - 1]) * (t1 - times[k - 1]) / (times[k] - times[k - 1])) - t_thr
        q += 0.5 * (f0 + f1) * (t1 - times[k - 1])
    return abs(mdot) * tc / (RHO * VOL), q * abs(mdot) * CP


def numerical_diffusivity(mdot, n):
    """Diffusivity (m2/s) that first-order upwind adds to a temperature profile: u dx / 2 (modified equation).  u = |m| / (rho A), dx = height / n."""
    return 0.5 * abs(mdot) / (RHO * AREA) * HEIGHT / n


# ---- time step of the explicit Euler method ----------------------------------------------------------------------------------------------------------

def euler_growth(n, mdot, dt, steps=3000, cond=1.0):
    """Explicit Euler on an isothermal tank (adiabatic) with a 1e-8 K sawtooth.  Returns the largest absolute deviation after steps (K)."""
    c = conductances(n)
    T = [1e-8 * (1 if i % 2 else -1) for i in range(n)]
    for _ in range(steps):
        d = derivs(T, n, mdot, 0.0, loss=False, cond=cond, geom=c)
        T = [x + dt * y for x, y in zip(T, d)]
        if max(abs(x) for x in T) > 1e12:
            return float('inf')
    return max(abs(x) for x in T)


def euler_limit(n, mdot, cond=1.0, lo=1e-3, hi=1e5):
    """Largest step (s) for which the sawtooth does not grow (bisection on the growth after 3000 steps; the bracket is geometric)."""
    for _ in range(40):
        mid = math.sqrt(lo * hi)
        if euler_growth(n, mdot, mid, cond=cond) < 1e-6:
            lo = mid
        else:
            hi = mid
    return lo


def advection_limit(n, mdot):
    """Courant number 1: the water of one layer leaves in rho V / (n |m|) seconds."""
    return RHO * VOL / (n * abs(mdot))


def conduction_limit(n):
    """Fo = alpha dt / dx^2 = 1/2 for the conduction between layers."""
    dx = HEIGHT / n
    return 0.5 * dx * dx / ALPHA_W


def euler_overshoot(n, mdot, factor, t_hot=333.15, t_in=293.15):
    """Explicit Euler on the upwind chain (no conduction, no loss) with a step of factor x (rho V / (n |m|)), that is, the Courant number is factor.
    The tank starts at t_hot and cold water enters.  Returns (lowest temperature of any layer - t_in, highest - t_hot) over the run, in K;
    nonzero values mean the run left the range between the inlet and the start temperature; (-inf, inf) means it blew up."""
    dt = factor * advection_limit(n, mdot)
    steps = int(math.ceil(1.5 * n / factor)) + 20
    T = [t_hot] * n
    lo, hi = 0.0, 0.0
    a = abs(mdot) / (RHO * VOL / n)
    for _ in range(steps):
        T = [x + dt * a * ((t_in if i == n - 1 else T[i + 1]) - x) for i, x in enumerate(T)]
        lo = min(lo, min(T) - t_in)
        hi = max(hi, max(T) - t_hot)
        if max(abs(x) for x in T) > 1e12:
            return float('-inf'), float('inf')
    return lo, hi


def crossover_n(mdot):
    """Number of layers at which the Courant limit rho V / (n |m|) of the explicit Euler method equals the conduction limit 0.5 (H/n)^2 / alpha."""
    return 0.5 * HEIGHT * HEIGHT * abs(mdot) / (ALPHA_W * RHO * VOL)


def standby_lumped(t_start, t_end, t_amb=T_AMB, n=10):
    """Fully mixed tank with the whole-tank loss conductance: temperature after t_end seconds."""
    g = total_loss_conductance(n)
    return t_amb + (t_start - t_amb) * math.exp(-g * t_end / (RHO * CP * VOL))
