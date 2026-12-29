"""Linearization, poles and transfer functions (language L1-6 and L2-10, S275): the exact things that the omc models of src/Modelica/language-experiments/analysis/ are checked against.

Standard library only (no numpy, scipy or python-control).  Everything is a plain list of lists or a list of coefficients, highest power first.

The room: C dT/dt = Qmax u - G T (T is the room temperature minus the outside temperature, u is the heater 0..1 of Qmax), C = 1e6 J/K, G = 100 W/K, Qmax = 3000 W (the room of chapter 28).
- `LinRoom1`: one state T, input u, output y = T.  A = -G/C, B = Qmax/C, C = 1, D = 0.
- `LinRoom2`: two rooms; omc orders the states by name (Tbedroom, Tliving), not by declaration.
- `LinLoopP`, `LinLoopPI`, `LinLoopPID`: the room closed by a controller written out as equations; input r (set point), output y = T; states (T), (T, xI), (T, xI, xf).
- `LinRad`: the radiation room of language diag L2-9 with a heater input; its A depends on the temperature at which omc linearizes.
omc linearizes numerically by default (finite differences, an element is off by up to ~1e-5 of its size), and exactly with --generateSymbolicLinearization.
"""
import bisect
import cmath
import math
import re
from collections import namedtuple
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / 'src/Modelica/language-experiments/analysis'

# the room and its controller (chapter 28)
C, G, QMAX = 1e6, 100.0, 3000.0
KP, KI, KD, TF = 0.2, 2e-4, 100.0, 100.0
# two rooms
C1, C2, G1, G2, GW = 1e6, 5e5, 100.0, 60.0, 200.0
# radiation room (language diag L2-9, InitNonlin)
RC, GR, GC, TOUT = 2e5, 1e-7, 0.5, 290.0
U_RAD = 100.0
STOP, INTERVAL, TOLERANCE = 20000.0, 200.0, 1e-10
DUMP_FLAG = '--linearizationDumpLanguage=modelica'      # linearize が linearized_model.mo を書く形（1.27 の手引きは、この旗の既定を none と書く）


# --- small matrix and polynomial helpers ------------------------------------------------------------------------------------

def matmul(a, b):
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def trace(a):
    return sum(a[i][i] for i in range(len(a)))


def identity(n):
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def max_abs_diff(a, b):
    """Largest |a - b| over the elements of two matrices (or vectors, lists of numbers)."""
    fa = [x for row in a for x in (row if isinstance(row, list) else [row])]
    fb = [x for row in b for x in (row if isinstance(row, list) else [row])]
    if len(fa) != len(fb):
        raise ValueError('matrices of different sizes')
    return max((abs(x - y) for x, y in zip(fa, fb)), default=0.0)


def poly_mul(a, b):
    out = [0.0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def poly_add(a, b):
    n = max(len(a), len(b))
    a, b = [0.0] * (n - len(a)) + list(a), [0.0] * (n - len(b)) + list(b)
    return [x + y for x, y in zip(a, b)]


def poly_scale(a, k):
    return [k * x for x in a]


def poly_eval(p, s):
    v = 0
    for c in p:
        v = v * s + c
    return v


def poly_deriv(p):
    n = len(p) - 1
    return [c * (n - i) for i, c in enumerate(p[:-1])]


def char_poly(a):
    """Coefficients of det(sI - A), highest power first, by the Faddeev-LeVerrier recursion.  Also returns M_1..M_n with (sI - A)^-1 = sum M_k s^(n-k) / det(sI - A)."""
    n = len(a)
    c = [1.0]
    ms = []
    m = [[0.0] * n for _ in range(n)]
    for k in range(1, n + 1):
        am = matmul(a, m)
        m = [[am[i][j] + (c[-1] if i == j else 0.0) for j in range(n)] for i in range(n)]
        ms.append(m)
        c.append(-trace(matmul(a, m)) / k)
    return c, ms


def transfer_function(a, b, c, d):
    """SISO C (sI - A)^-1 B + D = num / den.  Returns (num, den), highest power first, both of length n + 1 (leading zeros kept)."""
    n = len(a)
    if len(b[0]) != 1 or len(c) != 1:
        raise ValueError('single input and single output only')
    den, ms = char_poly(a)
    num = [0.0] * (n + 1)
    # sum_k (C M_k B) s^(n-k) + D den
    for k, m in enumerate(ms, start=1):
        cmb = matmul(matmul(c, m), b)[0][0]
        num[k] += cmb
    num = [num[i] + d[0][0] * den[i] for i in range(n + 1)]
    return num, den


def roots(p):
    """Complex roots of a polynomial (highest power first) by Durand-Kerner, after scaling s = w z so that the coefficients are of one size.  Sorted by real part, then imaginary part."""
    p = list(p)
    while p and p[0] == 0:
        p = p[1:]
    n = len(p) - 1
    if n < 1:
        return []
    w = abs(p[-1] / p[0]) ** (1.0 / n) if p[-1] != 0 else 1.0
    z = [c * w ** (n - i) for i, c in enumerate(p)]
    z = [x / z[0] for x in z]          # monic in z
    guess = [(0.4 + 0.9j) ** k for k in range(n)]
    for _ in range(500):
        new = []
        for i, zi in enumerate(guess):
            den = 1
            for j, zj in enumerate(guess):
                if j != i:
                    den *= zi - zj
            new.append(zi - poly_eval(z, zi) / den)
        shift = max(abs(x - y) for x, y in zip(new, guess))
        guess = new
        if shift < 1e-15:
            break
    out = [g * w for g in guess]
    out = [complex(r.real, 0.0) if abs(r.imag) < 1e-12 * max(abs(r), 1e-300) else r for r in out]
    return sorted(out, key=lambda r: (round(r.real, 12), r.imag))


def eigenvalues(a):
    return roots(char_poly(a)[0])


def step_response(num, den, times, gain=1.0):
    """Output of H(s) = num/den for a step of height `gain` at t = 0 from rest: H(0) + sum N(p) / (p D'(p)) exp(p t) over the poles p (all distinct, none zero)."""
    ps = roots(den)
    dd = poly_deriv(den)
    h0 = poly_eval(num, 0) / poly_eval(den, 0)
    terms = [(poly_eval(num, p) / (p * poly_eval(dd, p)), p) for p in ps]
    return [gain * (h0 + sum(r * cmath.exp(p * t) for r, p in terms).real) for t in times]


def simulate_rk4(a, b, c, x0, u, t_end, dt):
    """Plain RK4 of x' = A x + B u (u a constant vector) and y = C x.  Returns (times, [y at each time]) for a single output.  A check of the step response, not what the pages use."""
    n = len(a)
    x = list(x0)

    def f(v):
        return [sum(a[i][j] * v[j] for j in range(n)) + sum(b[i][k] * u[k] for k in range(len(u))) for i in range(n)]
    ts, ys = [0.0], [sum(c[0][j] * x[j] for j in range(n))]
    steps = int(round(t_end / dt))
    for s in range(steps):
        k1 = f(x)
        k2 = f([x[i] + dt / 2 * k1[i] for i in range(n)])
        k3 = f([x[i] + dt / 2 * k2[i] for i in range(n)])
        k4 = f([x[i] + dt * k3[i] for i in range(n)])
        x = [x[i] + dt / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(n)]
        ts.append((s + 1) * dt)
        ys.append(sum(c[0][j] * x[j] for j in range(n)))
    return ts, ys


# --- hand matrices (what linearize must give) -------------------------------------------------------------------------------

def room1_hand():
    return {'A': [[-G / C]], 'B': [[QMAX / C]], 'C': [[1.0]], 'D': [[0.0]], 'states': ['T']}


def room2_hand():
    """The states in the order omc gave them: Tbedroom, Tliving (sorted by name)."""
    return {'A': [[-(G2 + GW) / C2, GW / C2], [GW / C1, -(G1 + GW) / C1]], 'B': [[0.0], [QMAX / C1]], 'C': [[1.0, 0.0]], 'D': [[0.0]], 'states': ['Tbedroom', 'Tliving']}


def loop_hand(kind, kp=KP, ki=KI, kd=KD, tf=TF):
    """The closed loop 'P' (state T), 'PI' (T, xI) or 'PID' (T, xI, xf).  Input r, output T."""
    g, b = G / C, QMAX / C
    if kind == 'P':
        return {'A': [[-(g + b * kp)]], 'B': [[b * kp]], 'C': [[1.0]], 'D': [[0.0]], 'states': ['T']}
    if kind == 'PI':
        return {'A': [[-(g + b * kp), b * ki], [-1.0, 0.0]], 'B': [[b * kp], [1.0]], 'C': [[1.0, 0.0]], 'D': [[0.0]], 'states': ['T', 'xI']}
    if kind == 'PID':
        return {'A': [[-(g + b * (kp + kd / tf)), b * ki, -b * kd / tf], [-1.0, 0.0, 0.0], [-1.0 / tf, 0.0, -1.0 / tf]],
                'B': [[b * (kp + kd / tf)], [1.0], [1.0 / tf]], 'C': [[1.0, 0.0, 0.0]], 'D': [[0.0]], 'states': ['T', 'xI', 'xf']}
    raise ValueError(kind)


def loop_poly(kind, kp=KP, ki=KI, kd=KD, tf=TF):
    """Numerator and characteristic polynomial (monic) of T/r from the block diagram (plant b/(s+g), controller Kp + Ki/s + Kd s/(Tf s + 1)), highest power first.  Independent of the state-space matrices."""
    g, b = G / C, QMAX / C
    if kind == 'P':
        return [b * kp], [1.0, g + b * kp]
    if kind == 'PI':
        num = [b * kp, b * ki]                                   # b (Kp s + Ki)
        return num, poly_add(poly_mul([1.0, 0.0], [1.0, g]), num)  # s (s + g) + b (Kp s + Ki)
    if kind == 'PID':
        k_num = [kp * tf + kd, kp + ki * tf, ki]                 # Kp s (Tf s + 1) + Ki (Tf s + 1) + Kd s^2 = the numerator of the controller over s (Tf s + 1)
        num = poly_scale(k_num, b)
        den = poly_add(poly_mul(poly_mul([1.0, 0.0], [1.0, g]), [tf, 1.0]), num)
        return poly_scale(num, 1.0 / den[0]), poly_scale(den, 1.0 / den[0])          # monic, like char_poly
    raise ValueError(kind)


def room2_poly():
    """s^2 + p1 s + p0 of the two rooms, from the trace and the determinant written out."""
    p1 = (G1 + GW) / C1 + (G2 + GW) / C2
    p0 = ((G1 + GW) * (G2 + GW) - GW * GW) / (C1 * C2)
    return [1.0, p1, p0]


def room1_exact(t, u=0.5):
    """T of LinRoom1 with a constant heater u, from rest."""
    return QMAX * u / G * (1.0 - math.exp(-G * t / C))


# --- the radiation room ----------------------------------------------------------------------------------------------------

def rad_a(temp):
    """df/dT of C dT/dt = u - Gr (T^4 - Tout^4) - Gc (T - Tout), divided by C."""
    return -(4.0 * GR * temp ** 3 + GC) / RC


RAD_B = 1.0 / RC


def rad_t(t, t0, u=U_RAD, dt=5.0):
    """T(t) of LinRad by RK4 with a small fixed step (the page's reference; the error is far below the omc tolerance)."""
    def f(x):
        return (u - GR * (x ** 4 - TOUT ** 4) - GC * (x - TOUT)) / RC
    x = t0
    steps = int(round(t / dt))
    for _ in range(steps):
        k1 = f(x)
        k2 = f(x + dt / 2 * k1)
        k3 = f(x + dt / 2 * k2)
        k4 = f(x + dt * k3)
        x += dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return x


def rad_series(times, t0, u=U_RAD, dt=5.0):
    """T at each of `times` (increasing, multiples of dt), by one RK4 integration."""
    def f(x):
        return (u - GR * (x ** 4 - TOUT ** 4) - GC * (x - TOUT)) / RC
    x, t, out = t0, 0.0, []
    for target in times:
        for _ in range(int(round((target - t) / dt))):
            k1 = f(x)
            k2 = f(x + dt / 2 * k1)
            k3 = f(x + dt / 2 * k2)
            k4 = f(x + dt * k3)
            x += dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t = target
        out.append(x)
    return out


def step_of(ss, times, gain=1.0):
    """Step response (height `gain`, from rest) of a SISO state-space dict with A, B, C, D, by the transfer function."""
    num, den = transfer_function(ss['A'], ss['B'], ss['C'], ss['D'])
    return step_response(num, den, times, gain)


# --- reading what omc wrote ------------------------------------------------------------------------------------------------

def _numbers(text):
    return [float(x) for x in re.findall(r'[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?', text)]


def parse_linearized(text):
    """The text of omc's linearized_model.mo -> {'n','m','p','x0','u0','A','B','C','D','states','inputs','outputs'}.  Matrices are lists of lists (zeros(n, m) becomes n empty rows)."""
    def integer(name):
        return int(re.search(rf'parameter Integer {name} = (\d+)', text).group(1))
    n, m, p = integer('n'), integer('m'), integer('p')

    def matrix(name, rows, cols):
        mm = re.search(rf'parameter Real {name}\[[^\]]*\]\s*=\s*(\[[^;]*?\]|zeros\([^)]*\))\s*;|parameter Real {name}\[[^\]]*\]\s*=\s*(\[.*?\])\s*;', text, re.S)
        body = (mm.group(1) or mm.group(2)) if mm else ''
        if body.startswith('zeros') or rows == 0 or cols == 0:
            return [[0.0] * cols for _ in range(rows)]
        flat = _numbers(body)
        if len(flat) != rows * cols:
            raise ValueError(f'{name}: {len(flat)} numbers for {rows} x {cols}')
        return [flat[i * cols:(i + 1) * cols] for i in range(rows)]

    def vector(name, size):
        mm = re.search(rf'parameter Real {name}\[[^\]]*\]\s*=\s*(\{{[^}}]*\}}|zeros\([^)]*\))', text)
        return [] if size == 0 or mm is None or mm.group(1).startswith('zeros') else _numbers(mm.group(1))

    def names(prefix):
        found = re.findall(rf"Real '{prefix}_([^']+)' = {prefix[0]}\[(\d+)\];", text)
        return [nm for nm, _ in sorted(found, key=lambda t: int(t[1]))]
    return {'n': n, 'm': m, 'p': p, 'x0': vector('x0', n), 'u0': vector('u0', m), 'A': matrix('A', n, n), 'B': matrix('B', n, m), 'C': matrix('C', p, n), 'D': matrix('D', p, m),
            'states': names('x'), 'inputs': names('u'), 'outputs': names('y')}


def column_error(result, column, expected):
    """Largest |result[column] - expected(t)| over every row of an omc result."""
    return max(abs(v - expected(t)) for t, v in zip(result['time'], result[column]))


# --- comparing two results (L2-12, S283) ------------------------------------------------------------------------------------
# A result is {'time': [...], column: [...]} (omc_run.read_csv_result, data_io.read_mat_result).  Its time axis can differ from another run's (another number of intervals, event rows
# added, the end time written twice).  `compare_results` reads one result as a piecewise linear curve and measures the largest difference over EVERY row of both results.
# A time that appears in more than one row (an event writes it before and after) is a jump: the first row of the group is the value from the left, the last row the value from the right.

Diff = namedtuple('Diff', 'max time ref new')                       # the largest difference of one column, the time of the row, the two values there
Comparison = namedtuple('Comparison', 'diff rows_ref rows_new compared outside')       # diff: {column: Diff}; compared: points measured; outside: points the other result does not cover


def _groups(times, time_tol):
    """The group number of every row.  Rows with one time (or, with `time_tol`, within `time_tol` of the first row of the group) are one group: an event writes its time more than once."""
    gid, start, prev = [], None, None
    for t in times:
        if prev is not None and t < prev:
            raise ValueError(f'time decreases at {t} (after {prev})')
        if start is None or t - start > time_tol:
            start = t
            gid.append(gid[-1] + 1 if gid else 0)
        else:
            gid.append(gid[-1])
        prev = t
    return gid


def curve(res, col, hold=False, time_tol=0.0):
    """f(t, side='right') -> the value of `col` at t, or None outside the time range of `res`.  Between two groups of rows it is linear (`hold=True`: the value of the earlier group is held,
    for a column that only steps, like a Boolean).  At a group of several rows, side 'left' is the first row and 'right' the last.  A t within `time_tol` of a group is that group."""
    gid = _groups(res['time'], time_tol)
    if not gid:
        raise ValueError('an empty result')
    ts, left, right = [], [], []
    for g, t, v in zip(gid, res['time'], res[col]):
        if g == len(ts):
            ts.append(t)
            left.append(v)
            right.append(v)
        else:
            right[-1] = v

    def f(t, side='right'):
        if t < ts[0] - time_tol or t > ts[-1] + time_tol:
            return None
        i = bisect.bisect_left(ts, t - time_tol)
        if i < len(ts) and abs(ts[i] - t) <= time_tol:
            return left[i] if side == 'left' else right[i]
        if i == 0 or i == len(ts):                                     # within time_tol of the end of the range but not of a node
            return None
        a, b = right[i - 1], left[i]
        return a if hold else a + (b - a) * (t - ts[i - 1]) / (ts[i] - ts[i - 1])
    return f


def _row_sides(times, same_time, time_tol):
    """The side ('left' or 'right') of each row when its value is looked up in the other result.  'sides': the first row of a group is 'left', every other row 'right'; 'left' / 'right': always that side."""
    if same_time in ('left', 'right'):
        return [same_time] * len(times)
    if same_time != 'sides':
        raise ValueError(f'same_time must be sides, left or right, not {same_time!r}')
    gid = _groups(times, time_tol)
    return ['left' if (i == 0 or gid[i - 1] != g) and i + 1 < len(gid) and gid[i + 1] == g else 'right' for i, g in enumerate(gid)]


def compare_results(ref, new, columns, *, at='both', same_time='sides', time_tol=0.0, hold=(), scale=None):
    """The largest difference between two results over every row, per column -> Comparison.

    at='ref': the rows of `ref`, each against `new` read as a curve; 'new': the rows of `new` against `ref`; 'both': both (the rows that only one result has are measured too).
    same_time: a group of rows with one time is a jump; 'sides' pairs the left value (first row) with the left value of the other result and the right with the right; 'left' or 'right' always uses that side.
    time_tol: rows within this many seconds of the first row of a group belong to it (the same event is written 1e-10 s apart by two runs); 0 means exactly equal times.
    hold: columns read as steps (the value of the earlier group is held) instead of linear.  scale: None for the absolute difference, a number or {column: number} to divide by a nominal value,
    or 'point' to divide by |ref| at the same point (a point where ref is 0 gives inf unless the values agree).
    A row outside the time range of the other result is not measured and is counted in `outside`.  A column missing from either result raises KeyError that names the columns it has."""
    if at not in ('both', 'ref', 'new'):
        raise ValueError(f'at must be both, ref or new, not {at!r}')
    for name, res in (('ref', ref), ('new', new)):
        missing = [c for c in ['time', *columns] if c not in res]
        if missing:
            raise KeyError(f'{name} has no column {missing} (it has {list(res)})')
        short = [c for c in ['time', *columns] if len(res[c]) != len(res['time'])]
        if short:          # S289: this was an IndexError for the result that is walked and a silent cut for the other one
            raise ValueError(f'{name}: the column {short} has not as many values as time ({len(res["time"])})')
    cr = {c: curve(ref, c, c in hold, time_tol) for c in columns}
    cn = {c: curve(new, c, c in hold, time_tol) for c in columns}
    best = {c: Diff(0.0, None, None, None) for c in columns}
    compared = outside = 0
    plan = ([(ref, cn, False)] if at in ('ref', 'both') else []) + ([(new, cr, True)] if at in ('new', 'both') else [])
    for own, other, swapped in plan:
        for i, (t, side) in enumerate(zip(own['time'], _row_sides(own['time'], same_time, time_tol))):
            for c in columns:
                theirs = other[c](t, side)
                if theirs is None:
                    outside += 1
                    continue
                a, b = (theirs, own[c][i]) if swapped else (own[c][i], theirs)          # a: ref, b: new
                d = abs(a - b)
                if d != d:          # S289: nan > best is false, so a NaN used to count as no difference.  The same NaN (or the same infinity) on both sides is none; a NaN against a number is infinite
                    d = 0.0 if (a != a and b != b) or a == b else math.inf
                s = scale.get(c) if isinstance(scale, dict) else scale
                if s == 'point':
                    d = 0.0 if d == 0 else (d / abs(a) if a else math.inf)
                elif s:
                    d /= s
                if d != d:
                    d = math.inf
                compared += 1
                if d > best[c].max:
                    best[c] = Diff(d, t, a, b)
    return Comparison(best, len(ref['time']), len(new['time']), compared, outside)


def jump_times(res, col, tol=0.0, time_tol=0.0):
    """The times at which `col` jumps: the first and the last row of a group of rows with one time (within `time_tol`) differ by more than `tol`.  The time is that of the first row of the group."""
    gid = _groups(res['time'], time_tol)
    first, last, when = {}, {}, {}
    for g, t, v in zip(gid, res['time'], res[col]):
        first.setdefault(g, v)
        when.setdefault(g, t)
        last[g] = v
    return [when[g] for g in first if abs(first[g] - last[g]) > tol]


def jump_time_errors(ref, new, col, time_tol=0.0):
    """The jumps of `col` in two results paired in order -> [|t_new - t_ref|, ...].  Raises ValueError when the numbers of jumps differ (that is a finding, not a number)."""
    a, b = jump_times(ref, col, 0.0, time_tol), jump_times(new, col, 0.0, time_tol)
    if len(a) != len(b):
        raise ValueError(f'{len(a)} jumps in ref and {len(b)} in new')
    return [abs(x - y) for x, y in zip(a, b)]
