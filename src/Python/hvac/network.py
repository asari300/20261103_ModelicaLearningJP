"""Pipe networks, control valves and the pressure reference of a closed loop (hvac deep dive L2-4, L2-5, L3-3; S226).

Standard library only; random numbers only from random.Random(seed).  SI inside (Pa, m3/s, kg/s, m), except the Hardy Cross
network (kPa and L/s, written there).  Pipes and the pump curve are those of src/Python/hvac/pumpfan.py (chapter 09 pipe;
the 3-point pump curve of L1-4).  The coil of L2-5 is the coil of hx.py (L2-2).  The valve equations are those of
Modelica.Fluid.Valves.ValveIncompressible (MSL 4.1.0, Fluid/Valves.mo) and of its ValveCharacteristics.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hx  # noqa: E402
import pumpfan as pf  # noqa: E402

ROUGH_MSL = 0.27       # Modelica.Fluid Pipes.BaseClasses.WallFriction.Detailed: Colebrook roughness term 0.27 * Delta
ROUGH_37 = 1.0 / 3.7   # the textbook (and pumpfan.py) value


def colebrook(re, rel_rough, rough_coeff=ROUGH_MSL):
    """Darcy friction factor: 64/Re below 2300, Colebrook above (fixed-point iteration)."""
    if re < 2300.0:
        return 64.0 / re
    f = 0.02
    for _ in range(80):
        g = (-2.0 * math.log10(rough_coeff * rel_rough + 2.51 / (re * math.sqrt(f)))) ** -2
        if abs(g - f) < 1e-15:
            return g
        f = g
    return f


def pipe_dp(m, length, diameter=0.05, eps=2.5e-5, rough_coeff=ROUGH_MSL):
    """Pressure drop (Pa) of a straight pipe at mass flow m (kg/s, >= 0); water of chapter 09 (pumpfan.RHO, pumpfan.MU)."""
    if m <= 0.0:
        return 0.0
    area = math.pi * diameter ** 2 / 4.0
    v = m / (pf.RHO * area)
    re = pf.RHO * v * diameter / pf.MU
    return colebrook(re, eps / diameter, rough_coeff) * length / diameter * pf.RHO * v * v / 2.0


def regroot(x, delta):
    """Modelica.Fluid.Utilities.regRoot: x / (x^2 + delta^2)^(1/4), odd, ~ sqrt(x) for x >> delta."""
    return x / (x * x + delta * delta) ** 0.25


# ---- valve: m = rc(opening) * m_nom * sqrt(dp / dp_nom) --------------------------------------------------------------

def rc_linear(x):
    return x


def rc_quadratic(x):
    return x * x


def rc_equal(x, rangeability=20.0, delta=0.01):
    """MSL ValveCharacteristics.equalPercentage: R^(x-1) above delta, linear to 0 below it."""
    return rangeability ** (x - 1.0) if x > delta else x / delta * rangeability ** (delta - 1.0)


def valve_dp(m, opening, m_nom, dp_nom, rc=rc_linear):
    """Pressure drop (Pa) of an ideal incompressible valve at mass flow m (kg/s) and opening (0..1)."""
    k = rc(opening)
    if k <= 0.0:
        return float('inf')
    return dp_nom * (m / (k * m_nom)) ** 2


def bisect(fn, lo, hi, steps=50):
    flo = fn(lo)
    for _ in range(steps):
        mid = (lo + hi) / 2.0
        fm = fn(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2.0


# ---- L2-4: parallel branches -----------------------------------------------------------------------------------------

LENGTHS = (10.0, 20.0, 40.0)      # m, three 50 mm pipes in parallel (like the 10 m pipe of chapter 09)
VALVE = {'m_nom': 6.0, 'dp_nom': 20000.0}   # the valve in branch 1: 20 kPa at 6 kg/s, full open


def branch_dp(m, i, opening=1.0, valve=None, rough_coeff=ROUGH_MSL, r_const=None):
    """Pressure drop of branch i (0, 1, 2) at mass flow m.  Only branch 0 has the valve.  r_const: use dp = r_const m^2 for the pipe."""
    pipe = r_const[i] * m * m if r_const else pipe_dp(m, LENGTHS[i], rough_coeff=rough_coeff)
    if i == 0 and valve is not None:
        return pipe + valve_dp(m, opening, valve['m_nom'], valve['dp_nom'])
    return pipe


def branch_flow(dp, i, opening=1.0, valve=None, rough_coeff=ROUGH_MSL, r_const=None):
    """Mass flow (kg/s) of branch i at a given pressure difference dp (Pa)."""
    if i == 0 and valve is not None and opening <= 0.0:
        return 0.0
    return bisect(lambda m: branch_dp(m, i, opening, valve, rough_coeff, r_const) - dp, 0.0, 200.0)


def flows_at(dp, opening=1.0, valve=VALVE, **kw):
    return [branch_flow(dp, i, opening, valve, **kw) for i in range(3)]


def solve_source(source, opening=1.0, valve=VALVE, dp_set=100000.0, speed=1.0, **kw):
    """Branch flows (kg/s) of the three parallel branches on a pressure source.

    source 'pressure': a boundary that holds dp_set (Pa) across the branches.  source 'pump': the pump curve of L1-4 at the speed
    ratio `speed` (rho g H0 scaled by the similarity law).  Returns (flows, dp)."""
    if source == 'pressure':
        return flows_at(dp_set, opening, valve, **kw), dp_set

    def gap(dp):
        total = sum(flows_at(dp, opening, valve, **kw))
        return pf.pump_dp(total / pf.RHO, speed) - dp

    dp = bisect(gap, 0.0, pf.RHO * pf.G * 20.0 * speed ** 2 + 1.0)
    return flows_at(dp, opening, valve, **kw), dp


def main_pipe_source(opening=1.0, valve=VALVE, dp_set=140000.0, main_length=10.0, **kw):
    """Pressure source dp_set behind a common main pipe (main_length m, 50 mm) that feeds the three branches."""
    def gap(dp_header):
        total = sum(flows_at(dp_header, opening, valve, **kw))
        return dp_set - pipe_dp(total, main_length) - dp_header

    dp_header = bisect(gap, 0.0, dp_set)
    return flows_at(dp_header, opening, valve, **kw), dp_header


def ideal_split(r_values):
    """Flow fractions of parallel branches with dp = R m^2 on a common dp: proportional to 1/sqrt(R)."""
    w = [1.0 / math.sqrt(r) for r in r_values]
    return [x / sum(w) for x in w]


def design_resistances(source='pump', **kw):
    """R_i (Pa/(kg/s)^2) of the three pipes, fixed at the full-open operating point of the source (dp = R m^2 there)."""
    flows, dp = solve_source(source, 1.0, None, **kw)
    return [pipe_dp(m, LENGTHS[i]) / (m * m) for i, m in enumerate(flows)]


def speed_to_hold(dp_hold, opening, valve=VALVE):
    """Speed ratio of the pump such that the header pressure difference is dp_hold while branch 0 is throttled to `opening`."""
    def gap(r):
        return solve_source('pump', opening, valve, speed=r)[1] - dp_hold
    return bisect(gap, 0.3, 1.2, steps=30)


# ---- L2-4: Hardy Cross on a looped network ------------------------------------------------------------------------------
# Units here: Q in L/s, R in kPa/(L/s)^2, so dp [kPa] = R Q |Q|.  Pipes are (from, to) with the positive flow direction from -> to.

NODES = 'ABCDEF'
PIPES = (('A', 'B', 0.12), ('B', 'C', 0.30), ('C', 'F', 0.25), ('A', 'D', 0.15), ('D', 'E', 0.20), ('E', 'F', 0.10), ('B', 'E', 0.40))
INFLOW = {'A': 30.0}
DEMAND = {'C': 8.0, 'D': 5.0, 'E': 7.0, 'F': 10.0}      # L/s, sum 30
TREE = (0, 1, 2, 3, 4)                                   # spanning tree: the pipes that are not chords
CHORDS = (5, 6)
# loops as signed pipe lists: +1 when the loop runs in the pipe's positive direction
LOOP_I = {0: 1, 6: 1, 4: -1, 3: -1}          # A -> B -> E -> D -> A
LOOP_II = {1: 1, 2: 1, 5: -1, 6: -1}         # B -> C -> F -> E -> B
LOOP_OUTER = {0: 1, 1: 1, 2: 1, 5: -1, 4: -1, 3: -1}   # A -> B -> C -> F -> E -> D -> A (= I + II, the chord B-E cancels)
BASES = {'two small loops': (LOOP_I, LOOP_II), 'small loop and outer loop': (LOOP_I, LOOP_OUTER)}


def gauss(a, b):
    """Solve a x = b (list of lists, partial pivoting)."""
    n = len(b)
    m = [list(row) + [bi] for row, bi in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def net_supply(node):
    return INFLOW.get(node, 0.0) - DEMAND.get(node, 0.0)     # external inflow minus external outflow = pipe outflow minus pipe inflow


def initial_flows(q_chords):
    """Flows that satisfy continuity: the chord flows are free, the tree pipes follow from the node balances."""
    chord = dict(zip(CHORDS, q_chords))
    rows, rhs = [], []
    for node in NODES[1:]:
        row = [0.0] * len(TREE)
        r = net_supply(node)
        for k, idx in enumerate(TREE):
            a, b, _ = PIPES[idx]
            row[k] += (1.0 if a == node else 0.0) - (1.0 if b == node else 0.0)    # + out of the node, - into it
        for idx, q in chord.items():
            a, b, _ = PIPES[idx]
            r -= q * ((1.0 if a == node else 0.0) - (1.0 if b == node else 0.0))
        rows.append(row)
        rhs.append(r)
    tree = gauss(rows, rhs)
    q = [0.0] * len(PIPES)
    for k, idx in enumerate(TREE):
        q[idx] = tree[k]
    for idx, v in chord.items():
        q[idx] = v
    return q


def continuity_error(q):
    worst = 0.0
    for node in NODES:
        out = sum((q[i] if a == node else 0.0) - (q[i] if b == node else 0.0) for i, (a, b, _) in enumerate(PIPES))
        worst = max(worst, abs(out - net_supply(node)))
    return worst


def loop_head(q, loop):
    """sum of signed pressure drops (kPa) around the loop."""
    return sum(s * PIPES[i][2] * q[i] * abs(q[i]) for i, s in loop.items())


def loop_slope(q, loop):
    return sum(2.0 * PIPES[i][2] * abs(q[i]) for i in loop)


def hardy_cross(q0, loops, mode="sequential", tol=1e-9, limit=500, record=None, gain=1.0):
    """Hardy Cross iterations.  Each loop: dQ = - sum(R Q|Q|) / (2 sum(R|Q|)), added to every pipe of the loop with its sign.
    'sequential' updates the flows after each loop (Gauss-Seidel); 'simultaneous' uses the flows of the last sweep for all loops.
    Returns (flows, sweeps).  `record` (a list) receives max |dQ| of each sweep."""
    q = list(q0)
    for sweep in range(1, limit + 1):
        base = list(q)
        worst = 0.0
        for loop in loops:
            src = q if mode == 'sequential' else base
            dq = -gain * loop_head(src, loop) / loop_slope(src, loop)
            worst = max(worst, abs(dq))
            for i, s in loop.items():
                q[i] += s * dq
        if record is not None:
            record.append(worst)
        if worst < tol:
            return q, sweep
    return q, None


def jacobian(q, loops):
    """J[k][l] = d(loop head k)/d(loop flow l) = sum over the pipes shared by loops k and l of s_k s_l 2 R |Q|."""
    return [[sum(lp[i] * lq[i] * 2.0 * PIPES[i][2] * abs(q[i]) for i in lp if i in lq) for lq in loops] for lp in loops]


def gauss_seidel_factor(q, loops):
    """For two loops: the factor by which the error of the Gauss-Seidel iteration shrinks per sweep, J12 J21 / (J11 J22);
    the Jacobi iteration shrinks by its square root.  Hardy Cross is this iteration on the Jacobian at the solution."""
    j = jacobian(q, loops)
    return j[0][1] * j[1][0] / (j[0][0] * j[1][1])


def branch_friction(m, i):
    """Darcy friction factor of branch i's pipe at mass flow m (kg/s)."""
    d = 0.05
    re = pf.RHO * (m / (pf.RHO * math.pi * d * d / 4.0)) * d / pf.MU
    return colebrook(re, 2.5e-5 / d)


def newton_loops(q0, loops, tol=1e-9, limit=100, record=None):
    """Newton's method on all loop equations together: J dQ = -f with J[k][l] = sum over shared pipes 2 R |Q| s_k s_l."""
    q = list(q0)
    for it in range(1, limit + 1):
        f = [loop_head(q, lp) for lp in loops]
        jac = [[sum(lp[i] * lq[i] * 2.0 * PIPES[i][2] * abs(q[i]) for i in lp if i in lq) for lq in loops] for lp in loops]
        dq = gauss(jac, [-x for x in f])
        for k, lp in enumerate(loops):
            for i, s in lp.items():
                q[i] += s * dq[k]
        worst = max(abs(x) for x in dq)
        if record is not None:
            record.append(worst)
        if worst < tol:
            return q, it
    return q, None


def reference_solution():
    q0 = initial_flows((0.0, 0.0))
    q, _ = newton_loops(q0, BASES['two small loops'], tol=1e-13)
    return q


def pressure_from(q, start='A'):
    """Node pressure relative to `start` (kPa), along the spanning tree.  Only differences exist: add a reference to get absolute values."""
    p = {start: 0.0}
    pending = list(TREE)
    while pending:
        for idx in list(pending):
            a, b, r = PIPES[idx]
            drop = r * q[idx] * abs(q[idx])
            if a in p and b not in p:
                p[b] = p[a] - drop
            elif b in p and a not in p:
                p[a] = p[b] + drop
            else:
                continue
            pending.remove(idx)
    return p


def sample_initial(seed, spread=15.0):
    rng = random.Random(seed)
    return initial_flows((rng.uniform(-spread, spread), rng.uniform(-spread, spread)))


# ---- L2-5: valve authority and the installed characteristic ----------------------------------------------------------------

def installed_fraction(f, beta):
    """Flow fraction (of the full-open flow) of a valve with relative flow coefficient f in series with a fixed resistance at fixed total dp.

    beta = valve share of the total pressure drop at full open.  q = 1 / sqrt(beta / f^2 + 1 - beta)."""
    if f <= 0.0:
        return 0.0
    return 1.0 / math.sqrt(beta / (f * f) + 1.0 - beta)


def installed_rangeability(rangeability, beta):
    """q(x -> 0) reciprocal for an ideal equal-percentage valve with rc(0) = 1/rangeability."""
    return math.sqrt(beta * rangeability ** 2 + 1.0 - beta)


def coil_curve(x, beta, rc, z, m_air=None, eps_nom=0.6, flow_dependent=True):
    """Heat duty fraction (to the duty at x = 1) of the L2-2 coil with water flow set by a valve of authority beta and characteristic rc.

    z = C_air / C_water at nominal (the air side is the smaller capacity rate for z < 1)."""
    m_w = 0.25
    m_a = z * m_w * hx.CP_WATER / hx.CP_AIR
    nom = hx.coil_nominal(eps_nom, 353.15, 283.15, m_w, m_a)
    q_full = hx.coil_duty(nom, 1.0, 353.15, 283.15, flow_dependent)[0]
    f_w = installed_fraction(rc(x), beta)
    return hx.coil_duty(nom, f_w, 353.15, 283.15, flow_dependent)[0] / q_full, f_w


def linearity_gap(beta, rc, z, grid=None, flow_dependent=True):
    """max |duty fraction - opening| over the openings of the grid (0.05 ... 1)."""
    grid = grid or [0.05 * k for k in range(1, 21)]
    worst = (0.0, 0.0)
    for x in grid:
        d = coil_curve(x, beta, rc, z, flow_dependent=flow_dependent)[0]
        if abs(d - x) > worst[0]:
            worst = (abs(d - x), x)
    return worst


def kv_to_cv_ratio():
    """Cv (US, USG/min at 1 psi) per Kv (m3/h at 1 bar), both for water of 1000 kg/m3: 1 Kv = 1.156 Cv from the definitions."""
    usg = 3.785411784e-3      # m3, exactly
    psi = 6894.757293168      # Pa
    q_kv = 1.0 / 3600.0       # m3/s at 1 bar for Kv = 1
    q_cv = usg / 60.0         # m3/s at 1 psi for Cv = 1
    # Q = K sqrt(dp): Kv: q_kv / sqrt(1e5); Cv: q_cv / sqrt(psi)
    return (q_kv / math.sqrt(1e5)) / (q_cv / math.sqrt(psi))


def av_from_kv(kv=1.0, rho=1000.0):
    """Av (m2) of m = Av sqrt(rho dp) for Kv = 1 (m3/h at 1 bar)."""
    return kv / 3600.0 / math.sqrt(1e5 / rho)


def av_from_cv(cv=1.0, rho=1000.0):
    """Av (m2) for Cv = 1 (USG/min at 1 psi), water of rho (the Cv definition uses water, ~62.4 lb/ft3 = 999.5 kg/m3)."""
    return cv * 3.785411784e-3 / 60.0 / math.sqrt(6894.757293168 / rho)


# ---- L3-3: pressure reference, expansion, natural circulation -----------------------------------------------------------------

def volume_ratio(rho_ref, rho):
    """Volume of a fixed mass relative to the reference state: rho_ref / rho."""
    return rho_ref / rho


def expansion_percent(rho_cold, rho_hot):
    return (rho_cold / rho_hot - 1.0) * 100.0


def natural_drive(rho_return, rho_supply, height):
    """Pressure (Pa) that drives natural circulation: g H (rho_return - rho_supply), supply riser of height H (m)."""
    return pf.G * height * (rho_return - rho_supply)


def npsh_available(p_inlet, p_vapour, rho, v=0.0, loss=0.0):
    """NPSH available (m of liquid): (p_inlet - p_vapour - loss) / (rho g) + v^2 / (2 g); absolute pressures in Pa."""
    return (p_inlet - p_vapour - loss) / (rho * pf.G) + v * v / (2.0 * pf.G)
