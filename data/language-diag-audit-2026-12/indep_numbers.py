#!/usr/bin/env python3
"""S262 audit: the exact quantities of the diag pages, computed again without src/Python/language/diag.py.

The room C dT/dt = Q + G (Tout - T) is solved with expm1 (diag.py writes T_inf + (T0 - T_inf) exp(...)); the steady two-room and the wall problems are solved
as linear systems with Fractions (Gaussian elimination written here).  The rows of omc (omc_recheck.json, local omc 1.28.0-dev.beta.2) are compared with them on EVERY row.
Writes indep_numbers.csv (quantity,value).  Standard library only.
"""
import csv
import json
import math
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
C, G, TOUT, Q = 2e5, 50.0, 0.0, 500.0


def room(t, t0):
    """T(t) = Tinf + (t0 - Tinf) e^{-t/tau}, written with expm1: Tinf = Q/G + Tout."""
    tinf, tau = Q / G + TOUT, C / G
    return t0 * math.exp(-t / tau) + tinf * -math.expm1(-t / tau)


def solve(a, b):
    """Gaussian elimination with Fractions; returns x with a x = b."""
    n = len(b)
    m = [[Fraction(v) for v in row] + [Fraction(bi)] for row, bi in zip(a, b)]
    for c in range(n):
        p = next(r for r in range(c, n) if m[r][c] != 0)
        m[c], m[p] = m[p], m[c]
        m[c] = [v / m[c][c] for v in m[c]]
        for r in range(n):
            if r != c and m[r][c] != 0:
                m[r] = [x - m[r][c] * y for x, y in zip(m[r], m[c])]
    return [m[i][n] for i in range(n)]


def main():
    rec = json.loads((HERE / 'omc_recheck.json').read_text(encoding='utf-8'))['models']
    out = []
    g1 = rec['Grow1']
    out.append(('Grow1 rows', len(g1['time'])))
    out.append(('Grow1 distinct times', len(set(g1['time']))))
    out.append(('Grow1 max |omc - exact| over all rows', max(abs(v - room(t, 0.0)) for t, v in zip(g1['time'], g1['T']))))
    ws = rec['WarnStart']
    out.append(('WarnStart first T', ws['T'][0]))
    out.append(('WarnStart max |omc - exact(T0=3)| over all rows', max(abs(v - room(t, 3.0)) for t, v in zip(ws['time'], ws['T']))))
    out.append(('WarnStart max |omc - exact(T0=0)| over all rows', max(abs(v - room(t, 0.0)) for t, v in zip(ws['time'], ws['T']))))
    ba = rec['BrokenAssert']
    out.append(('BrokenAssert rows', len(ba['time'])))
    out.append(('BrokenAssert last time', ba['time'][-1]))
    out.append(('BrokenAssert last T', ba['T'][-1]))
    out.append(('BrokenAssert max |omc - exact| over its rows', max(abs(v - room(t, 0.0)) for t, v in zip(ba['time'], ba['T']))))
    tau = C / G
    t5 = -tau * math.log(1 - 5 / (Q / G))          # T = 10 (1 - e^{-t/tau}) = 5
    out.append(('time to reach 5 (s)', t5))
    out.append(('tau (s)', tau))
    out.append(('exact T at 2600', room(2600.0, 0.0)))
    out.append(('exact T at 2800', room(2800.0, 0.0)))
    # SingFixed: unknowns [TA, TB, QA, QB]; rows E1..E4.  GAB, GAo, GBo, Tout, Tset
    gab, gao, gbo, tset = 30, 20, 25, 20
    a = [[gab + gao, -gab, -1, 0], [-gab, gab + gbo, 0, -1], [1, 0, 0, 0], [0, 1, 0, 0]]
    # 0 = QA + GAB (TB - TA) + GAo (Tout - TA)  ->  (GAB + GAo) TA - GAB TB - QA = GAo Tout
    b = [gao * 0, gbo * 0, tset, tset]
    x = solve(a, b)
    for name, v in zip(('TA', 'TB', 'QA', 'QB'), x):
        out.append((f'SingFixed {name}', float(v)))
    s = rec['SingFixed']['last_row']
    out.append(('SingFixed max |omc - exact|', max(abs(s[k] - float(v)) for k, v in zip(('TA', 'TB', 'QA', 'QB'), x))))
    # ConnOk: wall G = 40 between 20 and 0 -> unknowns [Qa], Qa = G (Ta - Tb)
    qa = Fraction(40) * (20 - 0)
    out.append(('ConnOk wall.a.Q', float(qa)))
    co = rec['ConnOk']['last_row']
    out.append(('ConnOk max |omc - exact| of the four heat flows', max(abs(co['wall.a.Q'] - float(qa)), abs(co['wall.b.Q'] + float(qa)), abs(co['left.p.Q'] + float(qa)), abs(co['right.p.Q'] - float(qa)))))
    cf = rec['ConnForgot']['last_row']
    out.append(('ConnForgot wall.a.Q', cf['wall.a.Q']))
    out.append(('ConnForgot wall.b.T', cf['wall.b.T']))
    with (HERE / 'indep_numbers.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['quantity', 'value'])
        w.writerows(out)
    for k, v in out:
        print(k, v)


if __name__ == '__main__':
    main()
