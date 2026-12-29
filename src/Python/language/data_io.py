"""Result files and time tables (language data, L1-7 and L2-11, S280).  Standard library only (no numpy, scipy or matplotlib).

Two halves:

- L1-7, `read_matv4` and `read_mat_result`: a reader of the MATv4 result file (`outputFormat = "mat"`, the default of omc) that gives the same
  {'time': [...], column: [...]} shape as `omc_run.read_csv_result`, so the two files of one run can be compared row by row and column by column.
  The layout (Aclass, name, description, dataInfo, data_1, data_2) is the one of the OpenModelica User's Guide, "The MATv4 Result File Format"; what the reader
  accepts is what was observed in files written by omc 1.28.0-dev.beta.2 (little endian, `binTrans`): anything else raises ValueError instead of being guessed.
- L2-11, the exact solution of the room that reads a time table (`room_exact`, `table_u`), and writers of the two table file formats of the
  Modelica Standard Library (`table_text`, `table_csv`).
"""
import math
import struct
from pathlib import Path

# MATv4: the digit P of the type word is the storage type of the numbers, T = 1 means a character matrix
_PTYPE = {0: ('d', 8), 1: ('f', 4), 2: ('i', 4), 3: ('h', 2), 4: ('H', 2), 5: ('B', 1)}


def read_matv4(source):
    """Every matrix of a MATv4 file -> {name: {'rows': r, 'cols': c, 'text': bool, 'values': [r*c numbers, column-major]}}.

    `source` is a path or the bytes of the file.  A matrix is a header of five little-endian int32 (type, rows, cols, imag, namelen), the name (with its final NUL),
    and rows*cols numbers.  type = 1000 M + 100 O + 10 P + T: M = 0 is little endian, P is the storage type (0 double ... 5 uint8), T = 1 is text.
    """
    data = source if isinstance(source, (bytes, bytearray)) else Path(source).read_bytes()
    out, pos = {}, 0
    while pos < len(data):
        if pos + 20 > len(data):
            raise ValueError('MATv4: truncated header')
        mopt, rows, cols, imag, namelen = struct.unpack_from('<5i', data, pos)
        m, p, t = mopt // 1000, (mopt // 10) % 10, mopt % 10
        if m != 0 or p not in _PTYPE or t not in (0, 1) or imag != 0 or min(rows, cols, namelen) < 0:
            raise ValueError(f'MATv4: a matrix this reader does not read (type {mopt}, {rows} x {cols}, imag {imag})')
        pos += 20
        name = data[pos:pos + namelen].rstrip(b'\0').decode('ascii')
        pos += namelen
        fmt, size = _PTYPE[p]
        n = rows * cols
        if pos + n * size > len(data):
            raise ValueError(f'MATv4: matrix {name} is longer than the file')
        try:
            values = list(struct.unpack_from(f'<{n}{fmt}', data, pos))
        except struct.error as e:
            raise ValueError(f'MATv4: {e}') from None
        out[name] = {'rows': rows, 'cols': cols, 'text': t == 1, 'values': values}
        pos += n * size
    return out


def columns(matrix):
    r = matrix['rows']
    return [matrix['values'][j * r:(j + 1) * r] for j in range(matrix['cols'])]


def strings(matrix):
    """A character matrix that omc stores transposed (one column per string, NUL padded) -> list of str."""
    return [bytes(col).decode('latin-1').rstrip('\0 ') for col in columns(matrix)]


def mat_layout(source):
    """The parts of a result file, read the way the page describes them (`binTrans`).

    {'aclass': [4 strings], 'names': [...], 'descriptions': [...], 'info': [(table, index, interpolation, extrapolation) per name],
     'data_1': (rows, cols, rows of values), 'data_2': (rows, cols, rows of values)}.  `name`, `description` and `dataInfo` are stored transposed
    (one column per variable); `data_1` and `data_2` are stored with one row per variable (data_2 row 1 is the time).
    """
    m = read_matv4(source)
    for key in ('Aclass', 'name', 'description', 'dataInfo', 'data_1', 'data_2'):
        if key not in m:
            raise ValueError(f'MATv4 result: no matrix {key}')
    a = m['Aclass']
    aclass = [bytes(a['values'][i::a['rows']]).decode('latin-1').rstrip('\0 ') for i in range(a['rows'])]
    if aclass[0] != 'Atrajectory' or aclass[3] != 'binTrans':
        raise ValueError(f'MATv4 result: Aclass is {aclass}, this reader reads only Atrajectory / binTrans')
    names, descriptions = strings(m['name']), strings(m['description'])
    info = [tuple(col) for col in columns(m['dataInfo'])]
    if m['dataInfo']['rows'] != 4 or not (len(names) == len(descriptions) == len(info)):
        raise ValueError('MATv4 result: name, description and dataInfo do not describe the same variables')

    def rows_of(mat):
        r = mat['rows']
        return r, mat['cols'], [[mat['values'][i + r * j] for j in range(mat['cols'])] for i in range(r)]
    return {'aclass': aclass, 'names': names, 'descriptions': descriptions, 'info': info, 'data_1': rows_of(m['data_1']), 'data_2': rows_of(m['data_2'])}


def read_mat_result(source, parameters=True):
    """A MATv4 result file -> {'time': [...], name: [...]} (every list has one value per row of data_2; a parameter repeats its one value).

    dataInfo(i, 1) is 0 for the time, 1 for a row of data_1 (parameters; the first column is the value at the start time) and 2 for a row of data_2 (a variable of
    the simulation).  dataInfo(i, 2) is the 1-based row, and a negative number means the variable is the negative of that row (a negated alias).
    """
    lay = mat_layout(source)
    _, ntimes, rows2 = lay['data_2']
    _, ncol1, rows1 = lay['data_1']
    out = {}
    for name, (table, index, _interp, _extrap) in zip(lay['names'], lay['info']):
        sign = -1.0 if index < 0 else 1.0
        if table == 0:
            out['time'] = list(rows2[0])
        elif table == 2:
            out[name] = [sign * v for v in rows2[abs(index) - 1]]
        elif table == 1:
            if parameters:
                out[name] = [sign * rows1[abs(index) - 1][0]] * ntimes
        else:
            raise ValueError(f'MATv4 result: dataInfo table {table} for {name}')
    if 'time' not in out:
        raise ValueError('MATv4 result: no time variable')
    return out


def compare_columns(a, b, columns=None, relative=False):
    """Largest |a - b| in every column the two results share (rows must be the same count) -> {column: max difference}.

    `columns` limits the comparison; a result that lacks one of them raises KeyError.  `relative=True` divides each difference by max(1, |a|)
    (a csv writes 16 digits, so a time of 20000 s differs from the mat value by 4e-12 in absolute terms and 2e-16 in relative terms)."""
    if len(a['time']) != len(b['time']):
        raise ValueError(f"results of different lengths: {len(a['time'])} and {len(b['time'])}")
    names = columns if columns is not None else [c for c in a if c in b]
    scale = (lambda x: max(1.0, abs(x))) if relative else (lambda x: 1.0)
    return {c: max(abs(x - y) / scale(x) for x, y in zip(a[c], b[c])) for c in names}


def repeated_times(result):
    """The times that appear in more than one row of a result, with their row numbers (0-based): {time: [rows]}.  An event writes the time twice (before and after)."""
    rows = {}
    for i, t in enumerate(result['time']):
        rows.setdefault(t, []).append(i)
    return {t: r for t, r in rows.items() if len(r) > 1}


# --- L2-11: a room that reads a time table -----------------------------------------------------------------------------------------------

C, G = 2e5, 50.0           # J/K, W/K: the room of L1-3 and L2-2, time constant 4000 s
K = G / C                  # 1/s
# the table of TableRoom: hour, outside temperature (degC), heater power (W).  A synthetic table of this textbook
TABLE = ((0, 10, 0), (1, 4, 600), (2, 8, 600), (3, 8, 0), (4, 0, 0), (5, 6, 300))
SCALE, STOP = 3600.0, 18000.0


def table_y(rows, t, mode='linear', extrapolation='last2', side='right', time_scale=SCALE, shift=0.0):
    """The output of CombiTimeTable at time t for one column: rows are (time, value) pairs; the time of a row is shift + time * time_scale.

    mode 'linear' (LinearSegments) or 'constant' (ConstantSegments, the value of a row holds until the next row); extrapolation 'hold' (HoldLastPoint),
    'last2' (LastTwoPoints: the line through the last two rows after the table, also for ConstantSegments; before the table a constant for ConstantSegments, not checked against omc) or 'periodic' (Periodic).
    Two rows with one time are a jump: at that time side = 'left' is the value before it and 'right' the value after it.  Before `shift` the output is 0 (the offset).
    """
    ts = [shift + r[0] * time_scale for r in rows]
    vs = [r[1] for r in rows]
    if any(b < a for a, b in zip(ts, ts[1:])):
        raise ValueError('table times must not decrease')
    if t < shift or (t == shift and shift > 0.0 and side == 'left'):
        return 0.0
    if extrapolation == 'periodic' and ts[-1] > ts[0]:
        period = ts[-1] - ts[0]
        k = math.floor((t - ts[0]) / period)
        t = t - k * period
        if t == ts[0] and k > 0 and side == 'left':      # the end of the previous period
            t = ts[-1]
    n = len(ts)
    if t < ts[0]:
        if extrapolation == 'hold' or mode == 'constant':
            return vs[0]
        j = next(i for i in range(1, n) if ts[i] > ts[0])
        return vs[0] + (vs[j] - vs[0]) * (t - ts[0]) / (ts[j] - ts[0])
    if t > ts[-1]:
        if extrapolation == 'hold':      # S290: ConstantSegments with LastTwoPoints is the line through the last two rows too (MSL text; omc 1.28: 24 / 1200 at 28800 s)
            return vs[-1]
        j = max(i for i in range(n - 1) if ts[i] < ts[-1])
        return vs[-1] + (vs[-1] - vs[j]) * (t - ts[-1]) / (ts[-1] - ts[j])
    if side == 'right':
        i = max(i for i in range(n) if ts[i] <= t)
        if i == n - 1:
            return vs[-1]
        if mode == 'constant':
            return vs[i]
        return vs[i] + (vs[i + 1] - vs[i]) * (t - ts[i]) / (ts[i + 1] - ts[i])
    cand = [i for i in range(n) if ts[i] < t]
    if not cand:
        return vs[0]
    i = cand[-1]
    return vs[i] if mode == 'constant' else vs[i] + (vs[i + 1] - vs[i]) * (t - ts[i]) / (ts[i + 1] - ts[i])


# S284: the rows written near a node of the table.  A version that finds the time of a jump by root finding (a state event) may write a row a little before or after
# the node with the value of the other side (1.27.2: 4 state events, 0 time events; the first CI run failed with the size of the jump).  The check takes, for a row within
# NODE_TOL seconds of a node where the column jumps, the value of either side of the node; every other row is compared with the table as before.
NODE_TOL = 1e-3


def y_error_strict(rows, result, column, **kw):
    """Largest |y - table_y| over every row, a row accepts either side only at its own time (the check before S284: it failed on 1.27.2 for a jump)."""
    worst = 0.0
    for t, y in zip(result['time'], result[column]):
        worst = max(worst, min(abs(y - table_y(rows, t, side=side, **kw)) for side in ('left', 'right')))
    return worst


def y_check(rows, result, column, node_tol=NODE_TOL, **kw):
    """(largest |y - table|, number of rows judged by the node rule, number of nodes where the column jumps) over every row of `result`.

    A row within `node_tol` of a node where the column jumps may carry either side of the node (the other rows: the table at their own time, either side as for a jump).
    """
    times = result['time']
    t_end = max(times)
    nodes = u_breakpoints(rows, t_end, **{k: kw[k] for k in ('mode', 'extrapolation', 'time_scale', 'shift') if k in kw})
    jumps = [(b, table_y(rows, b, side='left', **kw), table_y(rows, b, side='right', **kw)) for b in nodes]
    jumps = [j for j in jumps if j[1] != j[2]]
    worst, near = 0.0, 0
    for t, y in zip(times, result[column]):
        allowed = [table_y(rows, t, side=side, **kw) for side in ('left', 'right')]
        for b, lv, rv in jumps:
            if abs(t - b) <= node_tol:
                allowed += [lv, rv]
                near += 1
                break
        worst = max(worst, min(abs(y - a) for a in allowed))
    return worst, near, len(jumps)


def y_error(rows, result, column, **kw):
    """Largest |y - table| over every row of `result` (see y_check for the rows near a jump)."""
    return y_check(rows, result, column, **kw)[0]


def sum_rows(rows):
    """(time, Tout + Q / G) rows of a 3-column table: the input of the room T' = K (u - T) (the interpolation of a sum is the sum of the interpolations)."""
    return [(r[0], r[1] + r[2] / G) for r in rows]


def u_breakpoints(rows, t_end, mode='linear', extrapolation='last2', time_scale=SCALE, shift=0.0):
    """The times at which the table output changes its formula, in [0, t_end]: the rows (shifted), 0, shift, and the period repeats; sorted, without repeats."""
    ts = [shift + r[0] * time_scale for r in rows]
    pts = {0.0, t_end, shift, *ts}
    if extrapolation == 'periodic' and ts[-1] > ts[0]:
        period = ts[-1] - ts[0]
        k = 1
        while ts[0] + k * period < t_end:
            pts |= {t + k * period for t in ts}
            k += 1
    return sorted(p for p in pts if 0.0 <= p <= t_end)


def room_exact(rows, times, mode='linear', extrapolation='last2', T0=10.0, t_end=STOP, time_scale=SCALE, shift=0.0):
    """T at `times` of C dT/dt = Q + G (Tout - T) when (Tout, Q) are the two columns of `rows` read by CombiTimeTable (mode, extrapolation as in `table_y`).

    Between two breakpoints u = Tout + Q/G is a straight line u0 + s (t - ta) (a constant for ConstantSegments), and T' = K (u - T) has the solution
    T = u - s/K + (T(ta) - u0 + s/K) exp(-K (t - ta)).  T is continuous at a jump of u, so the pieces are chained.
    """
    u_rows = sum_rows(rows)
    kw = dict(mode=mode, extrapolation=extrapolation, time_scale=time_scale, shift=shift)
    bps = u_breakpoints(rows, t_end, **kw)
    Tb = [T0]                      # T at every breakpoint
    pieces = []
    for a, b in zip(bps, bps[1:]):
        u0, u1 = table_y(u_rows, a, side='right', **kw), table_y(u_rows, b, side='left', **kw)
        pieces.append((a, b, u0, (u1 - u0) / (b - a)))
        Tb.append(_advance(Tb[-1], u0, (u1 - u0) / (b - a), b - a))
    out = []
    for t in times:
        j = max(i for i in range(len(pieces)) if pieces[i][0] <= t) if t < bps[-1] else len(pieces) - 1
        a, b, u0, s = pieces[j]
        out.append(_advance(Tb[j], u0, s, t - a))
    return out


def _advance(T, u0, s, dt):
    """T after dt in a piece where u = u0 + s * (time since the piece started) and T was T at its start."""
    return u0 + s * dt - s / K + (T - u0 + s / K) * math.exp(-K * dt)


# the runs of TableRoom (the refresh script and the notebook use the same list): key -> (modifications, stop time in s, arguments of `room_exact` or None, input files)
BT = 'Modelica.Blocks.Types.'
JUMP_ROWS = [[0, 10, 0], [1, 4, 0], [1, 4, 600], [3, 8, 600], [3, 8, 0], [5, 6, 0]]


def table_mods(rows):
    """The modification `table=[...]` of TableRoom for rows of numbers."""
    return 'table=[' + ';'.join(','.join(f'{v:.9g}' for v in r) for r in rows) + ']'


TABLE_RUNS = {
    'linear': ('', 18000, {}, ()),
    'constant': (f'smoothness={BT}Smoothness.ConstantSegments', 18000, {'mode': 'constant'}, ()),
    'smooth': (f'smoothness={BT}Smoothness.ContinuousDerivative', 18000, None, ()),
    'hold': (f'extrapolation={BT}Extrapolation.HoldLastPoint', 28800, {'extrapolation': 'hold'}, ()),
    'last2': ('', 28800, {}, ()),
    'periodic': (f'extrapolation={BT}Extrapolation.Periodic', 28800, {'extrapolation': 'periodic'}, ()),
    'shift': ('startTime=7200', 28800, {'shift': 7200.0}, ()),
    'jump': (table_mods(JUMP_ROWS), 18000, {'rows': JUMP_ROWS}, ()),
    'noevents': (f'timeEvents={BT}TimeEvents.NoTimeEvents', 18000, {}, ()),
    'file_txt': ('tableOnFile=true,tableName="tab",fileName="tout_q.txt"', 18000, {}, ('tout_q.txt',)),
    'file_csv': ('tableOnFile=true,fileName="tout_q.csv",nHeaderLines=1', 18000, {}, ('tout_q.csv',)),
}
TABLE_BROKEN = {
    'nonmonotone': ('table=[0,10,0;2,4,600;1,8,600;3,8,0;4,0,0;5,6,300]', 18000),
    'column_range': ('columns={2,5}', 18000),
    'missing_file': ('tableOnFile=true,tableName="tab",fileName="nofile.txt"', 18000),
    'no_extrapolation': (f'extrapolation={BT}Extrapolation.NoExtrapolation', 28800),
    'smooth_duplicate': (f'smoothness={BT}Smoothness.ContinuousDerivative,table=[0,10,0;1,4,600;1,4,600;3,8,0;4,0,0;5,6,300]', 18000),
}


def exact_error(key, result):
    """Largest |T - exact| over every row of the result of TABLE_RUNS[key] (None for a key without an exact solution)."""
    _mods, stop, kw, _inputs = TABLE_RUNS[key]
    if kw is None:
        return None
    kw = dict(kw)
    rows = kw.pop('rows', TABLE)
    ex = room_exact(rows, result['time'], T0=10.0, t_end=stop, **kw)
    return max(abs(a - b) for a, b in zip(ex, result['T']))


def y_errors(key, result):
    """(largest |Tout - table|, largest |Q - table|) over every row for TABLE_RUNS[key]; None for a key without an exact solution."""
    _mods, _stop, kw, _inputs = TABLE_RUNS[key]
    if kw is None:
        return None
    kw = dict(kw)
    rows = kw.pop('rows', TABLE)
    mode, ex = kw.get('mode', 'linear'), kw.get('extrapolation', 'last2')
    extra = {k: kw[k] for k in ('shift',) if k in kw}
    return (y_error([(r[0], r[1]) for r in rows], result, 'Tout', mode=mode, extrapolation=ex, **extra),
            y_error([(r[0], r[2]) for r in rows], result, 'Q', mode=mode, extrapolation=ex, **extra))


def y_checks(key, result):
    """{column: (largest difference, rows judged by the node rule, nodes that jump)} for Tout and Q of TABLE_RUNS[key] (None for a key without an exact solution)."""
    _mods, _stop, kw, _inputs = TABLE_RUNS[key]
    if kw is None:
        return None
    kw = dict(kw)
    rows = kw.pop('rows', TABLE)
    mode, ex = kw.get('mode', 'linear'), kw.get('extrapolation', 'last2')
    extra = {k: kw[k] for k in ('shift',) if k in kw}
    return {c: y_check([(r[0], r[i]) for r in rows], result, c, mode=mode, extrapolation=ex, **extra) for c, i in (('Tout', 1), ('Q', 2)) if c in result}


def node_lines(key, result, node_tol=NODE_TOL):
    """One line per node of the table of TABLE_RUNS[key]: the rows at the node (the time of the node itself) and within node_tol of it, with the offset of their time
    and the values of Tout and Q in the order written, and the last row before and the first row after (outside node_tol).  Written to LANG-DIAG so that the next run on
    another version shows the order of the rows at a jump."""
    _mods, stop, kw, _inputs = TABLE_RUNS[key]
    kw = dict(kw or {})
    rows = kw.pop('rows', TABLE)
    t_end = max(result['time'])
    nodes = u_breakpoints(rows, t_end, mode=kw.get('mode', 'linear'), extrapolation=kw.get('extrapolation', 'last2'), shift=kw.get('shift', 0.0))
    cols = [c for c in ('Tout', 'Q') if c in result]
    times = result['time']

    def vals(i):
        return ' '.join(f'{c}={result[c][i]:.9g}' for c in cols)
    out = []
    for k, b in enumerate(nodes):
        near = [i for i, t in enumerate(times) if abs(t - b) <= node_tol]
        exact = sum(1 for i in near if times[i] == b)
        before = [i for i, t in enumerate(times) if t < b - node_tol]
        after = [i for i, t in enumerate(times) if t > b + node_tol]
        rows_txt = '; '.join(f'{times[i] - b:+.3e} s: {vals(i)}' for i in near) or 'none'
        bef = f't={times[before[-1]]:.10g} {vals(before[-1])}' if before else 'none'
        aft = f't={times[after[0]]:.10g} {vals(after[0])}' if after else 'none'
        out.append(f'node {b:.10g} ({k + 1}/{len(nodes)}): exact {exact}, rows within {node_tol:g} s {len(near)}: {rows_txt}; before {bef}; after {aft}')
    return out


def result_room_exact(t):
    """T of ResultRoom (L1-7): C dT/dt = Q - G (T - Tout) from 0 degC with C = 2e5, G = 50, Q = 500, Tout = 0."""
    return (500.0 / G) * (1.0 - math.exp(-K * t))


# --- the two file formats of the MSL table (CombiTimeTable with tableOnFile = true) ------------------------------------------------------

def table_text(name, rows):
    """The text format ('#1' first line, then `double name(rows,cols)` and the numbers row by row)."""
    cols = len(rows[0])
    body = '\n'.join('  ' + '  '.join(repr(float(v)) for v in row) for row in rows)
    return f'#1\ndouble {name}({len(rows)},{cols})   # a synthetic table of this textbook\n{body}\n'


def table_csv(rows, header='time,Tout', delimiter=','):
    """The CSV format (one header line to skip, `nHeaderLines = 1`; the numbers use the delimiter)."""
    return header.replace(',', delimiter) + '\n' + '\n'.join(delimiter.join(repr(float(v)) for v in row) for row in rows) + '\n'
