#!/usr/bin/env python3
"""S290 audit (L1-7, L2-11, L3-3): independent calculations, written without src/Python/language/data_io.py and ext.py (standard library only).

* `mat_matrices(path)`: a MATv4 reader of my own.  It walks the file by the five int32 of each header and keeps, for every matrix, the stored rows, the
  stored columns, the storage type and the numbers in file order.  Nothing is transposed here: what the guide calls "transposed" is decided by the dimensions
  and the contents in `mat_variables`, which does not look at the guide's words but at the stored shapes (see the audit note).
* `mat_variables(path)`: name -> (values over the time rows) read through dataInfo (table 0 time, 1 data_1, 2 data_2, negative index = negated alias).
* `room_piecewise(...)`: the exact solution of C dT/dt = Q(t) + G (Tout(t) - T) when Tout and Q are piecewise linear in time (L2-11), solved
  interval by interval with the closed form AND by a classical Runge-Kutta integration (the two must agree).
* `extrapolate(...)`: what the four extrapolations do outside the table, by the definition (not by reading omc).
Writes nothing when imported; run as a script it prints the numbers that the audit note quotes.
"""
import math
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

_STORE = {0: ('d', 8), 1: ('f', 4), 2: ('i', 4), 3: ('h', 2), 4: ('H', 2), 5: ('B', 1)}


def mat_matrices(path):
    """Every matrix of a level-4 MAT file in file order: [(name, rows, cols, store_digit, is_text, values_in_file_order)]."""
    raw = Path(path).read_bytes()
    pos, out = 0, []
    while pos < len(raw):
        mopt, rows, cols, imag, namlen = struct.unpack_from('<5i', raw, pos)
        assert mopt // 1000 == 0 and (mopt // 100) % 10 == 0 and imag == 0, mopt   # little endian, no imaginary part
        digit, text = (mopt // 10) % 10, mopt % 10
        assert text in (0, 1)
        pos += 20
        name = raw[pos:pos + namlen].split(b'\0')[0].decode()
        pos += namlen
        code, size = _STORE[digit]
        vals = struct.unpack_from('<%d%s' % (rows * cols, code), raw, pos)
        pos += rows * cols * size
        out.append((name, rows, cols, digit, bool(text), vals))
    assert pos == len(raw)
    return out


def _by_name(mats):
    return {m[0]: m for m in mats}


def stored_rows(m):
    """The rows of a stored (column-major) matrix as lists."""
    _, r, c, _, _, v = m
    return [[v[i + r * j] for j in range(c)] for i in range(r)]


def stored_cols(m):
    _, r, c, _, _, v = m
    return [list(v[j * r:(j + 1) * r]) for j in range(c)]


def text_of(vals):
    return bytes(int(x) for x in vals).split(b'\0')[0].decode().rstrip(' ')


def mat_parts(path):
    """The six matrices, shapes as stored."""
    mats = _by_name(mat_matrices(path))
    assert list(_by_name(mat_matrices(path))) == ['Aclass', 'name', 'description', 'dataInfo', 'data_1', 'data_2']
    return mats


def mat_variables(path):
    """name -> {'table': int, 'index': int, 'values': list, 'description': str, 'interp': int, 'extrap': int} for every variable.

    The orientation is not taken from the guide's sentence: name, description and dataInfo are read one COLUMN per variable (stored 11 x 14 for 14 names,
    stored 4 x 14 for 14 entries of four numbers); data_1 and data_2 are read one ROW per variable (stored 7 x 2 and 4 x 22).  `check_orientation` verifies it.
    """
    mats = mat_parts(path)
    names = [text_of(c) for c in stored_cols(mats['name'])]
    descs = [text_of(c) for c in stored_cols(mats['description'])]
    info = stored_cols(mats['dataInfo'])
    d1, d2 = stored_rows(mats['data_1']), stored_rows(mats['data_2'])
    assert len(names) == len(descs) == len(info)
    n2 = len(d2[0])
    out = {}
    for nm, ds, (tab, idx, interp, extrap) in zip(names, descs, info):
        sign = -1.0 if idx < 0 else 1.0
        if tab == 0:
            vals = list(d2[0])
        elif tab == 1:
            vals = [sign * d1[abs(idx) - 1][0]] * n2
        elif tab == 2:
            vals = [sign * x for x in d2[abs(idx) - 1]]
        else:
            raise ValueError(tab)
        out[nm] = {'table': tab, 'index': idx, 'values': vals, 'description': ds, 'interp': interp, 'extrap': extrap}
    return out


def check_orientation(path):
    """The shapes and contents that decide the orientation.  Returns a dict of facts (all asserted)."""
    mats = mat_parts(path)
    A, N, D, I, d1, d2 = (mats[k] for k in ('Aclass', 'name', 'description', 'dataInfo', 'data_1', 'data_2'))
    nvar = I[2]            # stored columns of dataInfo
    facts = {'Aclass': (A[1], A[2]), 'name': (N[1], N[2]), 'description': (D[1], D[2]), 'dataInfo': (I[1], I[2]), 'data_1': (d1[1], d1[2]), 'data_2': (d2[1], d2[2])}
    # 1. Aclass is read ROW by row (4 strings): the first stored row is the word Atrajectory
    rows = [text_of(r) for r in stored_rows(A)]
    assert rows[0] == 'Atrajectory' and rows[3] == 'binTrans', rows
    # 2. name / description / dataInfo: the number of variables is the stored COLUMN count, the stored rows are the longest name / 4 numbers
    assert N[2] == D[2] == I[2] == nvar and I[1] == 4
    names = [text_of(c) for c in stored_cols(N)]
    assert names[0] == 'time' and 'T' in names                      # one column is one whole name; the ROW reading gives pieces such as 't', 'T', 'd'...
    pieces = [text_of(r) for r in stored_rows(N)]
    assert 'time' not in pieces
    # 3. data_2: stored rows = 1 + number of states/outputs..., stored columns = number of time samples; row 0 is the time (non-decreasing)
    t = stored_rows(d2)[0]
    assert all(b >= a for a, b in zip(t, t[1:])) and t[0] == 0.0
    # 4. data_1: stored rows = number of parameter rows, 2 columns (start, stop)
    assert d1[2] in (1, 2)
    facts['n_variables'] = nvar
    facts['n_times'] = d2[2]
    return facts


def mat_csv_columns(path):
    """The columns a csv of the same run would hold (time, then the data_2 variables and aliases; parameters are not in a csv)."""
    return {k: v for k, v in mat_variables(path).items() if v['table'] != 1}


# ---------- L2-11: the exact room that reads a time table ----------
# The room is C dT/dt = Q(t) + G (Tout(t) - T), K = G / C.  With u = Tout + Q / G it is dT/dt = K (u - T).  CombiTimeTable gives Tout and Q by the rules of its
# documentation (MSL 4.1.0, Blocks/Sources.mo, the text of the block): linear segments, constant segments, extrapolation (1 hold, 2 the line through the
# last two points, 3 periodic), startTime / shiftTime, and the output `offset` (0) before startTime.  `tab_eval` is written from those sentences.
C, G = 200000.0, 50.0
K = G / C
TABLE = [(0, 10, 0), (1, 4, 600), (2, 8, 600), (3, 8, 0), (4, 0, 0), (5, 6, 300)]


def tab_eval(rows, col, t, smooth='linear', extra='last2', shift=0.0, scale=3600.0, side='right'):
    """Value of column `col` (1 = the second entry of a row) of a table at time t (s).  Two rows with the same time are a jump: `side` picks the value after
    ('right') or before ('left') it.  Before `shift` the output is the offset 0."""
    xs = [shift + r[0] * scale for r in rows]
    ys = [r[col] for r in rows]
    n = len(xs)
    if t < shift or (t == shift and shift > 0 and side == 'left'):
        return 0.0
    if t > xs[-1] or t < xs[0] or (extra == 'periodic' and t == xs[-1] and side == 'right'):
        if extra == 'periodic':
            period = xs[-1] - xs[0]
            tt = (t - xs[0]) % period
            if tt == 0 and side == 'left' and t > xs[0]:
                tt = period                          # the left limit at the end of a period is the last row
            return tab_eval(rows, col, xs[0] + tt, smooth, 'hold', shift, scale, side)
        if extra == 'hold':
            return ys[-1] if t > xs[-1] else ys[0]
        if extra == 'last2':            # linear through the last two (first two) points, for linear AND constant segments (the block documentation)
            if t > xs[-1]:
                j = max(i for i in range(n - 1) if xs[i] < xs[-1])
                return ys[-1] + (ys[-1] - ys[j]) / (xs[-1] - xs[j]) * (t - xs[-1])
            j = min(i for i in range(1, n) if xs[i] > xs[0])
            return ys[0] + (ys[j] - ys[0]) / (xs[j] - xs[0]) * (t - xs[0])
        raise ValueError(extra)
    if smooth == 'constant':
        cand = [i for i in range(n) if xs[i] <= t] if side == 'right' else [i for i in range(n) if xs[i] < t] or [0]
        return ys[cand[-1]]
    for i in range(n - 1):                   # linear segments
        if xs[i] < xs[i + 1] and xs[i] <= t <= xs[i + 1]:
            if t == xs[i] and side == 'left' and i > 0 and xs[i - 1] == xs[i]:
                return ys[i - 1]
            if t == xs[i + 1] and side == 'right' and i + 2 < n and xs[i + 2] == xs[i + 1]:
                return ys[i + 2]
            return ys[i] + (ys[i + 1] - ys[i]) * (t - xs[i]) / (xs[i + 1] - xs[i])
    return ys[-1]


def u_segments(rows, stop, smooth='linear', extra='last2', shift=0.0, scale=3600.0):
    """Pieces (ta, tb, ua, ub) on which u = Tout + Q/G is a straight line, from 0 to `stop`.  The break points are 0, shift, the rows (and their repeats for
    'periodic'), the end of the table and `stop`; inside a piece both ends are read from the inside of the piece (a value just after ta, just before tb)."""
    xs = [shift + r[0] * scale for r in rows]
    pts = {0.0, float(stop), float(shift), *xs}
    if extra == 'periodic':
        period, k = xs[-1] - xs[0], 1
        while xs[0] + k * period < stop:
            pts |= {x + k * period for x in xs}
            k += 1
    pts = sorted(p for p in pts if 0.0 <= p <= stop)
    ev = lambda t, side: tab_eval(rows, 1, t, smooth, extra, shift, scale, side) + tab_eval(rows, 2, t, smooth, extra, shift, scale, side) / G   # noqa: E731
    return [(a, b, ev(a, 'right'), ev(b, 'left')) for a, b in zip(pts, pts[1:])]


def advance(T, ua, s, dt):
    """The exact solution of T' = K (u - T) after dt when u = ua + s * (time since the start of the piece)."""
    return ua + s * dt - s / K + (T - ua + s / K) * math.exp(-K * dt)


def room_at(segs, times, T0=10.0):
    """T at `times` (sorted or not) by chaining the pieces with the exponential formula; T is continuous where u jumps."""
    Tb, pos = [T0], []
    for (a, b, ua, ub) in segs:
        Tb.append(advance(Tb[-1], ua, (ub - ua) / (b - a), b - a))
    out = []
    for t in times:
        j = max(i for i, sg in enumerate(segs) if sg[0] <= t) if t < segs[-1][1] else len(segs) - 1
        a, b, ua, ub = segs[j]
        out.append(advance(Tb[j], ua, (ub - ua) / (b - a), t - a))
    return out


def room_rk4(segs, times, T0=10.0, h=2.0):
    """The second route: classical Runge-Kutta, step <= h, integrated piece by piece with u as the straight line of the piece (no exponential formula)."""
    marks = {}
    T = T0
    for (a, b, ua, ub) in segs:
        s = (ub - ua) / (b - a)
        n = max(1, int(math.ceil((b - a) / h)))
        dt = (b - a) / n
        f = lambda tt, y: K * (ua + s * (tt - a) - y)      # noqa: E731
        t = a
        marks[a] = T
        for _ in range(n):
            k1 = f(t, T)
            k2 = f(t + dt / 2, T + dt / 2 * k1)
            k3 = f(t + dt / 2, T + dt / 2 * k2)
            k4 = f(t + dt, T + dt * k3)
            T += dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            t += dt
        marks[b] = T
    return [marks[t] for t in times if t in marks]       # only the break points (the other times are the business of room_at)


def read_csv_result(path):
    """A csv written by omc -> {column: [floats]} (the header is the quoted names)."""
    import csv
    with open(path, newline='', encoding='utf-8') as f:
        rd = csv.reader(f)
        head = next(rd)
        cols = {h: [] for h in head}
        for row in rd:
            for h, v in zip(head, row):
                cols[h].append(float(v))
    return cols


# ---------- L1-7: the exact room of ResultRoom and the exact thermostat of ThermoWhen ----------
TAU = C / G              # 4000 s


def result_room_exact(t):
    return 10.0 * -math.expm1(-t / TAU)


def thermo_switch_times(t_end=20000.0, t_low=3.0, t_high=6.0, q_over_g=10.0):
    """The room starts at 0 degC with the heater on.  On: T -> 10 with time constant TAU; off: T -> 0.  Returns the list of (time, new_state, T)
    at which T crosses the high threshold going up (heater off) or the low threshold going down (heater on); the first crossing of the low
    threshold on the way up is not a switch.  Closed form: ln of the ratio of distances to the target."""
    out, t, T, on = [], 0.0, 0.0, True
    while True:
        target = q_over_g if on else 0.0
        thr = t_high if on else t_low
        # T(t') = target + (T - target) exp(-(t'-t)/TAU) = thr
        dt = -TAU * math.log((thr - target) / (T - target))
        t += dt
        if t > t_end:
            return out
        T, on = thr, not on
        out.append((t, on, T))


def thermo_exact(t, switches=None):
    sw = switches if switches is not None else thermo_switch_times()
    t0, T0, on = 0.0, 0.0, True
    for (ts, state, Ts) in sw:
        if ts > t:
            break
        t0, T0, on = ts, Ts, state
    target = 10.0 if on else 0.0
    return target + (T0 - target) * math.exp(-(t - t0) / TAU)


# ---------- L2-11: what a wrong node time does to T (for the check of the rows near a jump) ----------
def constant_room_shifted(delta, stop=18000.0, rows=TABLE, scale=3600.0):
    """T of the room for ConstantSegments when every jump takes effect `delta` seconds late (negative: early), as a list of pieces for `room_at`."""
    xs = [r[0] * scale for r in rows]
    u = [r[1] + r[2] / G for r in rows]
    pts = [0.0] + [x + delta for x in xs[1:-1]] + [xs[-1] + delta if xs[-1] + delta < stop else stop] + ([stop] if xs[-1] + delta < stop else [])
    vals = u[:len(pts) - 1]
    return [(a, b, v, v) for a, b, v in zip(pts, pts[1:], vals)]


def worst_T_shift(delta, stop=18000.0):
    """max |T(delta) - T(0)| over the whole run for the table room with ConstantSegments, jumps `delta` s late."""
    base = room_at(constant_room_shifted(0.0, stop), [float(t) for t in range(0, int(stop) + 1, 100)])
    late = room_at(constant_room_shifted(delta, stop), [float(t) for t in range(0, int(stop) + 1, 100)])
    return max(abs(a - b) for a, b in zip(base, late))
