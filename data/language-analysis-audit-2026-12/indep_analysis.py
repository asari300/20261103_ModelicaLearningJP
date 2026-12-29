#!/usr/bin/env python3
"""S289: independent numbers for the `analysis` pages L1-6, L2-10 and L2-12.  Standard library only.  It does not import src/Python/language/analysis.py.

What is different from the writer's module:
- the model parameters are read from the .mo files with an own scanner (exact fractions of the decimal text), the matrices are built from the equations of each model written as
  coefficient dictionaries, with the states ordered by name (that is what omc did; the audit probe checks it)
- the characteristic polynomial is the sum of principal minors (not the Faddeev-LeVerrier recursion), the numerator of H(s) is found by exact rational interpolation of
  H(s) D(s) at n + 1 points (Gaussian elimination in fractions), the roots come from the quadratic formula and the trigonometric / Cardano formula (not Durand-Kerner)
- the step response is the matrix exponential of [[A, B], [0, 0]] by scaling and squaring (not the partial fractions); the partial-fraction formula of the page is checked against it
- the radiation room is integrated by RK4 with a step of 1 s (the writer uses 5 s)
- the comparison of two results is a direct scan over the rows (no bisect, no groups table), one function for 'both', 'ref' and 'new'
"""
import csv
import math
import re
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / 'src/Modelica/language-experiments/analysis'
DATA = ROOT / 'data/language-analysis'


# ---- the models: parameters scanned from the .mo text -------------------------------------------------------------------

def scan_params(model, overrides=None):
    text = (MODELS / f'{model}.mo').read_text(encoding='utf-8')
    out = {}
    for m in re.finditer(r'parameter Real (\w+) = ([-+0-9.eE]+) "', text):
        out[m.group(1)] = F(m.group(2))
    out.update({k: F(v) for k, v in (overrides or {}).items()})
    return out


def scan_experiment(model):
    text = (MODELS / f'{model}.mo').read_text(encoding='utf-8')
    m = re.search(r'experiment\(StartTime = ([-\d.e]+), StopTime = ([-\d.e]+), Tolerance = ([-\d.e]+), Interval = ([-\d.e]+)\)', text)
    return {'start': float(m.group(1)), 'stop': float(m.group(2)), 'tol': float(m.group(3)), 'interval': float(m.group(4))}


def assemble(dx, y, inputs, order=None):
    """dx: {state: {name: coefficient}} where a name is a state or an input.  y: {state-or-input: coefficient} of the one output.  States ordered by name unless `order` is given."""
    states = list(order) if order else sorted(dx)
    a = [[dx[s].get(t, F(0)) for t in states] for s in states]
    b = [[dx[s].get(u, F(0)) for u in inputs] for s in states]
    c = [[y.get(t, F(0)) for t in states]]
    d = [[y.get(u, F(0)) for u in inputs]]
    return {'states': states, 'A': a, 'B': b, 'C': c, 'D': d}


def room1(p=None):
    p = p or scan_params('LinRoom1')
    # C dT/dt = Qmax u - G T
    return assemble({'T': {'T': -p['G'] / p['C'], 'u': p['Qmax'] / p['C']}}, {'T': F(1)}, ['u'])


def room2(p=None, order=None):
    p = p or scan_params('LinRoom2')
    # C1 dTl = Qmax u - G1 Tl - Gw (Tl - Tb);  C2 dTb = -G2 Tb + Gw (Tl - Tb);  y = Tb
    dx = {'Tliving': {'Tliving': -(p['G1'] + p['Gw']) / p['C1'], 'Tbedroom': p['Gw'] / p['C1'], 'u': p['Qmax'] / p['C1']},
          'Tbedroom': {'Tliving': p['Gw'] / p['C2'], 'Tbedroom': -(p['G2'] + p['Gw']) / p['C2']}}
    return assemble(dx, {'Tbedroom': F(1)}, ['u'], order)


def loop(kind, overrides=None):
    """The closed loop: e = r - T, u = Kp e + Ki xI + Kd (e - xf) / Tf, der(xI) = e, Tf der(xf) = e - xf, C der(T) = Qmax u - G T."""
    p = scan_params({'P': 'LinLoopP', 'PI': 'LinLoopPI', 'PID': 'LinLoopPID'}[kind], overrides)
    g, b = p['G'] / p['C'], p['Qmax'] / p['C']
    kp, ki = p['Kp'], p.get('Ki', F(0))
    kd, tf = p.get('Kd', F(0)), p.get('Tf', F(1))
    if kind == 'P':
        return assemble({'T': {'T': -g - b * kp, 'r': b * kp}}, {'T': F(1)}, ['r'])
    if kind == 'PI':
        return assemble({'T': {'T': -g - b * kp, 'xI': b * ki, 'r': b * kp}, 'xI': {'T': F(-1), 'r': F(1)}}, {'T': F(1)}, ['r'])
    dx = {'T': {'T': -g - b * (kp + kd / tf), 'xI': b * ki, 'xf': -b * kd / tf, 'r': b * (kp + kd / tf)},
          'xI': {'T': F(-1), 'r': F(1)},
          'xf': {'T': -1 / tf, 'xf': -1 / tf, 'r': 1 / tf}}
    return assemble(dx, {'T': F(1)}, ['r'])


# ---- exact polynomial algebra ---------------------------------------------------------------------------------------------

def det(m):
    n = len(m)
    if n == 1:
        return m[0][0]
    return sum((-1) ** j * m[0][j] * det([row[:j] + row[j + 1:] for row in m[1:]]) for j in range(n))


def char_poly(a):
    """det(sI - A) for n <= 3 as [1, c1, c2, ...] (highest power first), by the sums of the principal minors: s^n - E1 s^(n-1) + E2 s^(n-2) - ..."""
    n = len(a)
    out = [F(1)]
    for k in range(1, n + 1):
        ek = F(0)
        for sub in combinations(range(n), k):
            ek += det([[a[i][j] for j in sub] for i in sub])
        out.append((-1) ** k * ek)
    return out


def solve(m, rhs):
    """Gaussian elimination in fractions; m is square, rhs a vector."""
    n = len(m)
    aug = [list(m[i]) + [rhs[i]] for i in range(n)]
    for col in range(n):
        piv = next(r for r in range(col, n) if aug[r][col] != 0)
        aug[col], aug[piv] = aug[piv], aug[col]
        aug[col] = [x / aug[col][col] for x in aug[col]]
        for r in range(n):
            if r != col and aug[r][col] != 0:
                f = aug[r][col]
                aug[r] = [x - f * y for x, y in zip(aug[r], aug[col])]
    return [aug[i][n] for i in range(n)]


def h_at(ss, s):
    """C (sI - A)^-1 B + D at a rational s (SISO)."""
    n = len(ss['A'])
    m = [[(s if i == j else F(0)) - ss['A'][i][j] for j in range(n)] for i in range(n)]
    x = solve(m, [row[0] for row in ss['B']])
    return sum(ss['C'][0][i] * x[i] for i in range(n)) + ss['D'][0][0]


def poly_eval(p, s):
    v = 0
    for c in p:
        v = v * s + c
    return v


def interpolate(points):
    """Coefficients (highest power first) of the polynomial of degree len(points) - 1 through the (x, y) points, exact: the Vandermonde system by `solve`."""
    n = len(points)
    vander = [[x ** (n - 1 - j) for j in range(n)] for x, _ in points]
    return solve(vander, [y for _, y in points])


def transfer(ss):
    """(numerator, denominator), both monic-denominator polynomials, highest power first, the numerator of length n + 1 with leading zeros kept."""
    n = len(ss['A'])
    den = char_poly(ss['A'])
    pts = [(F(k), h_at(ss, F(k)) * poly_eval(den, F(k))) for k in range(1, n + 2)]
    num = interpolate(pts)
    num = [F(0)] * (n + 1 - len(num)) + num
    return num, den


# ---- roots ----------------------------------------------------------------------------------------------------------------

def roots_real_poly(p):
    """Roots of a real polynomial of degree 1, 2 or 3 (floats): linear, quadratic formula, trigonometric / Cardano."""
    p = [float(x) for x in p]
    while p and p[0] == 0:
        p = p[1:]
    n = len(p) - 1
    if n == 1:
        return [complex(-p[1] / p[0])]
    if n == 2:
        a, b, c = p
        disc = b * b - 4 * a * c
        sq = math.sqrt(disc) if disc >= 0 else complex(0, math.sqrt(-disc))
        return sorted([complex((-b - sq) / (2 * a)), complex((-b + sq) / (2 * a))], key=lambda z: (round(z.real, 15), z.imag))
    if n == 3:
        a, b, c, d = p
        b, c, d = b / a, c / a, d / a
        # depressed cubic t^3 + P t + Q with s = t - b/3
        pp = c - b * b / 3
        qq = 2 * b ** 3 / 27 - b * c / 3 + d
        disc = (qq / 2) ** 2 + (pp / 3) ** 3
        shift = -b / 3
        if disc > 0:
            sq = math.sqrt(disc)
            u = math.copysign(abs(-qq / 2 + sq) ** (1 / 3), -qq / 2 + sq)
            v = math.copysign(abs(-qq / 2 - sq) ** (1 / 3), -qq / 2 - sq)
            t1 = u + v
            re = -t1 / 2
            im = (u - v) * math.sqrt(3) / 2
            zs = [complex(t1 + shift), complex(re + shift, im), complex(re + shift, -im)]
        else:
            r = 2 * math.sqrt(-pp / 3)
            phi = math.acos(max(-1.0, min(1.0, 3 * qq / (pp * r)))) / 3
            zs = [complex(r * math.cos(phi - 2 * math.pi * k / 3) + shift) for k in range(3)]
        for _ in range(3):                                    # polish by Newton on the real polynomial
            zs = [z - (z ** 3 + b * z ** 2 + c * z + d) / (3 * z ** 2 + 2 * b * z + c) for z in zs]
        return sorted(zs, key=lambda z: (round(z.real, 15), z.imag))
    raise ValueError('degree 1 to 3 only')


# ---- the step response by the matrix exponential --------------------------------------------------------------------------

def expm(m, terms=40):
    n = len(m)
    norm = max(sum(abs(x) for x in row) for row in m)
    sq = 0
    while norm > 0.5:
        norm /= 2
        sq += 1
    scale = 2 ** sq
    ms = [[x / scale for x in row] for row in m]
    result = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    term = [row[:] for row in result]
    for k in range(1, terms):
        term = [[sum(term[i][l] * ms[l][j] for l in range(n)) / k for j in range(n)] for i in range(n)]
        result = [[result[i][j] + term[i][j] for j in range(n)] for i in range(n)]
    for _ in range(sq):
        result = [[sum(result[i][l] * result[l][j] for l in range(n)) for j in range(n)] for i in range(n)]
    return result


def step_output(ss, t, gain=1.0):
    """y(t) for u = gain (constant) from rest: exp(t [[A, B], [0, 0]]) applied to (0, gain)."""
    n = len(ss['A'])
    big = [[float(ss['A'][i][j]) * t for j in range(n)] + [float(ss['B'][i][0]) * t] for i in range(n)] + [[0.0] * (n + 1)]
    e = expm(big)
    x = [e[i][n] * gain for i in range(n)]
    return sum(float(ss['C'][0][i]) * x[i] for i in range(n)) + float(ss['D'][0][0]) * gain


def partial_fractions(num, den, t, gain=1.0):
    """The page's formula y(t) = H(0) + sum N(p) / (p D'(p)) exp(p t) with the roots of this module."""
    ps = roots_real_poly(den)
    n = len(den) - 1
    dd = [float(c) * (n - i) for i, c in enumerate(den[:-1])]
    nu, de = [float(c) for c in num], [float(c) for c in den]
    h0 = poly_eval(nu, 0.0) / poly_eval(de, 0.0)
    total = h0
    for p in ps:
        total += (poly_eval(nu, p) / (p * poly_eval(dd, p))) * complex(math.exp(p.real * t) * math.cos(p.imag * t), math.exp(p.real * t) * math.sin(p.imag * t))
    return gain * total.real


# ---- the radiation room ---------------------------------------------------------------------------------------------------

RAD = {'C': 2e5, 'Gr': 1e-7, 'Gc': 0.5, 'Tout': 290.0, 'u': 100.0}


def rad_slope(t):
    """d/dT of the right-hand side of C dT/dt = u - Gr (T^4 - Tout^4) - Gc (T - Tout), divided by C."""
    return -(4 * RAD['Gr'] * t ** 3 + RAD['Gc']) / RAD['C']


def rad_trajectory(t0, times, dt=1.0):
    def f(x):
        return (RAD['u'] - RAD['Gr'] * (x ** 4 - RAD['Tout'] ** 4) - RAD['Gc'] * (x - RAD['Tout'])) / RAD['C']
    x, now, out = t0, 0.0, []
    for target in times:
        for _ in range(int(round((target - now) / dt))):
            k1 = f(x)
            k2 = f(x + dt / 2 * k1)
            k3 = f(x + dt / 2 * k2)
            k4 = f(x + dt * k3)
            x += dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        now = target
        out.append(x)
    return out


# ---- the comparison of two results, scanned directly ------------------------------------------------------------------------

def read_rows(key):
    res = {'time': [], 'T': [], 'heater': []}
    with (DATA / 'compare_rows.csv').open(newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['key'] == key:
                for c in res:
                    res[c].append(float(r[c]))
    return res


def groups_of(times, tol):
    """[(first_index, last_index)] of the runs of rows whose time is within `tol` of the FIRST row of the run."""
    out = []
    i = 0
    while i < len(times):
        j = i
        while j + 1 < len(times) and times[j + 1] - times[i] <= tol:
            j += 1
        out.append((i, j))
        i = j + 1
    return out


def value_at(times, vals, tol, t, side):
    """The value of the piecewise-linear curve of (times, vals) at t.  At a group of rows, 'left' is its first row and 'right' its last row.  None outside the time range."""
    gs = groups_of(times, tol)
    first_t, last_t = times[gs[0][0]], times[gs[-1][0]]
    if t < first_t - tol or t > last_t + tol:
        return None
    for (i, j) in gs:
        if abs(times[i] - t) <= tol:
            return vals[i] if side == 'left' else vals[j]
    before = max((g for g in gs if times[g[0]] < t), key=lambda g: times[g[0]])
    after = min((g for g in gs if times[g[0]] > t), key=lambda g: times[g[0]])
    t0, v0 = times[before[0]], vals[before[1]]
    t1, v1 = times[after[0]], vals[after[0]]
    return v0 + (v1 - v0) * (t - t0) / (t1 - t0)


def row_sides(times, tol, same='sides'):
    if same in ('left', 'right'):
        return [same] * len(times)
    sides = ['right'] * len(times)
    for (i, j) in groups_of(times, tol):
        if j > i:
            sides[i] = 'left'
    return sides


def max_difference(ref, new, col, at='both', same='sides', tol=0.0):
    """(largest |difference|, time of the row) over every row; rows outside the other result's time range are skipped (and counted)."""
    best, when, skipped, measured = 0.0, None, 0, 0
    parts = []
    if at in ('ref', 'both'):
        parts.append((ref, new, False))
    if at in ('new', 'both'):
        parts.append((new, ref, True))
    for own, other, swapped in parts:
        sides = row_sides(own['time'], tol, same)
        for k, t in enumerate(own['time']):
            v = value_at(other['time'], other[col], tol, t, sides[k])
            if v is None:
                skipped += 1
                continue
            measured += 1
            d = abs(own[col][k] - v)
            if d > best:
                best, when = d, t
    return best, when, measured, skipped


def switch_times(res, col='heater'):
    """The time of the first row of every group of rows with equal time whose first and last values of `col` differ."""
    out = []
    for (i, j) in groups_of(res['time'], 0.0):
        if res[col][i] != res[col][j]:
            out.append(res['time'][i])
    return out


# ---- exact solution of the thermostat room (ThermoWhen): own derivation ---------------------------------------------------

THERMO = {'C': 2e5, 'G': 50.0, 'Tout': 0.0, 'Q': 500.0, 'Tlow': 3.0, 'Thigh': 6.0}


def thermo_exact(times):
    """T(t) of ThermoWhen: the heater starts on (T < Tlow at 0), switches off above Thigh, on below Tlow.  Switching times are solved in closed form for each leg."""
    C, G, Q, lo, hi = THERMO['C'], THERMO['G'], THERMO['Q'], THERMO['Tlow'], THERMO['Thigh']
    tau = C / G
    legs = []                      # (start time, T at start, heater on)
    t, T, on = 0.0, 0.0, True
    legs.append((t, T, on))
    while True:
        target = hi if on else lo
        eq = (Q / G) if on else 0.0
        if (on and eq <= hi) or (not on and eq >= lo):
            break
        dt = -tau * math.log((target - eq) / (T - eq))
        t, T, on = t + dt, target, not on
        if t > max(times) + 1:
            break
        legs.append((t, T, on))
    out = []
    for q in times:
        leg = [lg for lg in legs if lg[0] <= q][-1]
        eq = (Q / G) if leg[2] else 0.0
        out.append(eq + (leg[1] - eq) * math.exp(-(q - leg[0]) / tau))
    return out, legs


# ---- the table of numbers (python indep_analysis.py writes indep_analysis.csv) ---------------------------------------------

def numbers():
    rows = []

    def add(name, value, how):
        rows.append((name, value, how))

    models = {'LinRoom1': room1(), 'LinRoom2': room2(), 'LinLoopP': loop('P'), 'LinLoopPI': loop('PI'), 'LinLoopPID': loop('PID')}
    gains = {'LinRoom1': 0.5, 'LinRoom2': 0.5}
    for name, ss in models.items():
        num, den = transfer(ss)
        add(f'{name} states (omc order = by name)', ' '.join(ss['states']), 'sorted names')
        add(f'{name} denominator', ' '.join(f'{float(c):.6g}' for c in den), 'sum of principal minors, exact fractions')
        add(f'{name} numerator', ' '.join(f'{float(c):.6g}' for c in num), 'interpolation of H(s) D(s) at n + 1 rational points')
        add(f'{name} H(0)', f'{float(num[-1] / den[-1]):.6g}', 'N(0) / D(0)')
        add(f'{name} poles', ' '.join(f'{z.real:.6g}{z.imag:+.6g}j' for z in roots_real_poly(den)), 'quadratic / Cardano')
        add(f'{name} y(20000)', f'{step_output(models[name], 20000.0, gains.get(name, 1.0)):.9g}', 'matrix exponential')
    for kind in ('LinLoopPI', 'LinLoopPID'):
        peak = max((step_output(models[kind], 20.0 * k), 20.0 * k) for k in range(1001))
        add(f'{kind} peak of the step on the 20 s grid (K, s)', f'{peak[0]:.6g} {peak[1]:g}', 'matrix exponential')
    p = scan_params('LinLoopPI')
    g, b = p['G'] / p['C'], p['Qmax'] / p['C']
    wn = math.sqrt(float(b * p['Ki']))
    add('PI natural angular frequency wn (rad/s)', f'{wn:.6g}', 'sqrt(b Ki)')
    for kp in ('0.05', '0.2', '0.5', '1.0'):
        for kind in ('P', 'PI'):
            ss = loop(kind, {'Kp': kp})
            den = char_poly(ss['A'])
            poles = roots_real_poly(den)
            add(f'{kind} Kp={kp} poles', ' '.join(f'{z.real:.5g}{z.imag:+.5g}j' for z in poles), 'quadratic formula')
            if kind == 'PI':
                add(f'PI Kp={kp} damping ratio', f'{float((g + b * F(kp)) / 2) / wn:.5g}', '(g + b Kp) / (2 wn)')
            else:
                num = transfer(ss)[0]
                add(f'P Kp={kp} H(0)', f'{float(num[-1] / den[-1]):.5g}', 'N(0) / D(0)')
    for rad_t0 in (300.0, 320.0, 350.0):
        add(f'radiation slope A at T={rad_t0:g}', f'{rad_slope(rad_t0):.6g}', '-(4 Gr T^3 + Gc) / C')
    t_end = rad_trajectory(350.0, [20000.0])[0]
    add('radiation T(20000 s) from 350 K (K)', f'{t_end:.7g}', 'RK4, h = 1 s')
    add('radiation slope A at that T', f'{rad_slope(t_end):.6g}', '-(4 Gr T^3 + Gc) / C')
    ref, coarse, tol6 = read_rows('ref'), read_rows('coarse'), read_rows('tol6')
    for at in ('ref', 'new', 'both'):
        d = max_difference(ref, coarse, 'T', at=at)
        add(f'ref vs coarse, T, at={at} (K, s)', f'{d[0]:.4g} {d[1]:.6g}', 'own scan')
    add('ref vs coarse, heater, both, exact times', f'{max_difference(ref, coarse, "heater")[0]:g}', 'own scan')
    add('ref vs coarse, heater, both, tol 1e-6', f'{max_difference(ref, coarse, "heater", tol=1e-6)[0]:g}', 'own scan')
    add('ref vs tol6, T (K)', f'{max_difference(ref, tol6, "T", tol=1e-6)[0]:.4g}', 'own scan')
    add('exact switching times (s)', ' '.join(f'{leg[0]:.3f}' for leg in thermo_exact([20000.0])[1][1:]), 'closed form per leg')
    return rows


def main():
    out = Path(__file__).resolve().parent / 'indep_analysis.csv'
    with out.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['quantity', 'value', 'how'])
        w.writerows(numbers())
    print('written', out.name)


if __name__ == '__main__':
    main()
