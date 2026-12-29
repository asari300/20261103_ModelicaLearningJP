#!/usr/bin/env python3
"""S281 audit (L1-4, L2-5, L3-4): the exact things of the annot models, written without src/Python/language/annot.py (standard library only).

Different from the writer's way on purpose:
  * the room (L1-4): the closed form with expm1, and a second route, a classical Runge-Kutta integration of the ODE with a small step (they must agree);
  * the Euler error of the flag room: the closed form of the explicit Euler map, T_n = (Q/G) (1 - (1 - h G / C)^n), over ALL the rows (n = 0..100),
    not the writer's loop; also the same error found by iterating the map;
  * the unit room (L2-5): Runge-Kutta again, for the right set point (295.15 K), the number 22 read as kelvin, and the bad equation (a K added to a W);
  * the documents (L3-4): the strings of the .mo files are read by a scanner of my own, and the position of the syntax error of BrokenDoc is found from the line itself.
Writes indep_numbers.csv (quantity, value, how) when run as a script; omc_probes.py imports the functions to measure the omc results over all rows.
"""
import csv
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MO = ROOT / 'src/Modelica/language-experiments/annot'

# L1-4 room: C dT/dt = Q - G (T - Tout)
C, G, TOUT, Q = 2e5, 50.0, 0.0, 500.0
STOP, INTERVALS = 20000.0, 100
H = STOP / INTERVALS          # the step of the Euler flag: the output interval of the experiment annotation, 200 s
# L2-5 room: C dT/dt = Kp (Tset - T) + G (Tout - T)
UC, UG, KP, UTOUT, UT0 = 2e5, 50.0, 1000.0, 273.15, 273.15
USTOP = 2000.0


def room(t, q=Q):
    return (TOUT + q / G) * -math.expm1(-G * t / C)


def room_rk4(t_end, q=Q, h=0.5):
    """Classical Runge-Kutta, step h, of dT/dt = (q - G (T - Tout)) / C from T = 0."""
    f = lambda y: (q - G * (y - TOUT)) / C      # noqa: E731
    y, n = 0.0, int(round(t_end / h))
    for _ in range(n):
        k1 = f(y)
        k2 = f(y + h / 2 * k1)
        k3 = f(y + h / 2 * k2)
        k4 = f(y + h * k3)
        y += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return y


def euler_closed(n, q=Q, h=H):
    return (TOUT + q / G) * (1.0 - (1.0 - h * G / C) ** n)


def euler_iterated(n, q=Q, h=H):
    y = 0.0
    for _ in range(n):
        y += h * (q - G * (y - TOUT)) / C
    return y


def euler_errors(h=H, n=INTERVALS):
    """|T_euler - T_exact| at the n + 1 grid points 0, h, ..., n h."""
    return [abs(euler_closed(k, h=h) - room(k * h)) for k in range(n + 1)]


def unit_rhs(y, tset, extra=0.0):
    return (KP * (tset - y) + extra + UG * (UTOUT - y)) / UC


def unit_rk4(t_end, tset, extra=0.0, h=0.05):
    y, n = UT0, int(round(t_end / h))
    for _ in range(n):
        k1 = unit_rhs(y, tset, extra)
        k2 = unit_rhs(y + h / 2 * k1, tset, extra)
        k3 = unit_rhs(y + h / 2 * k2, tset, extra)
        k4 = unit_rhs(y + h * k3, tset, extra)
        y += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return y


def unit_closed(t, tset, extra=0.0):
    inf = (KP * tset + extra + UG * UTOUT) / (KP + UG)
    return inf + (UT0 - inf) * math.exp(-t * (KP + UG) / UC)


def unit_q(t, tset):
    return KP * (tset - unit_closed(t, tset))


# the documents
def string_after(text, key):
    """The Modelica string literal that follows `key = "` in text (a backslash escapes the next character)."""
    i = text.index(key) + len(key)
    assert text[i] == '"', key
    out, i = [], i + 1
    while text[i] != '"':
        if text[i] == '\\':
            i += 1
        out.append(text[i])
        i += 1
    return ''.join(out)


def doc_strings(model_file, cls_marker=None):
    """(info, revisions) of the first Documentation annotation after cls_marker (or of the file's first one)."""
    text = (MO / f'{model_file}.mo').read_text(encoding='utf-8')
    start = text.index(cls_marker) if cls_marker else 0
    text = text[start:]
    info = string_after(text, 'info = ')
    rev = string_after(text, 'revisions = ') if re.search(r'revisions = "', text[:text.index('Documentation(') + 4000] if 'Documentation(' in text else text) else ''
    return info, rev


def count_tag(html, tag):
    return len(re.findall(rf'<{tag}[ >]', html))


def broken_doc_position():
    """(line, column) of the first character after the string that the unescaped quotation mark closes: 1-based, like omc."""
    text = (MO / 'BrokenDoc.mo').read_text(encoding='utf-8')
    for ln, line in enumerate(text.splitlines(), 1):
        if 'Documentation(info' in line:
            k = line.index('info = "') + len('info = "')       # first character of the string
            close = line.index('"', k)                           # the first quotation mark inside: it ends the string
            return ln, close + 2, line[close + 1]                # 1-based column of the next character, and that character


def rows():
    r = []
    r.append(('room exact T(5000 s)', room(5000.0), 'expm1 closed form'))
    r.append(('room exact T(20000 s)', room(20000.0), 'expm1 closed form'))
    r.append(('room exact T(20000 s), Q = 1000', room(20000.0, 1000.0), 'expm1 closed form'))
    r.append(('room T(20000 s) by RK4 (h = 0.5 s)', room_rk4(20000.0), 'integration'))
    r.append(('room Qloss(20000 s)', G * (room(20000.0) - TOUT), 'G (T - Tout)'))
    ee = euler_errors()
    r.append(('Euler (h = 200 s) max |T - exact| over the 101 grid points', max(ee), 'closed form of the Euler map'))
    r.append(('Euler: the grid point of that maximum (t, s)', ee.index(max(ee)) * H, 'argmax'))
    r.append(('Euler: closed form minus the iterated map at n = 100', abs(euler_closed(100) - euler_iterated(100)), 'consistency'))
    r.append(('Euler Qloss max |G (T - Tout) - exact| (grid points)', max(G * abs(euler_closed(k) - room(k * H)) for k in range(INTERVALS + 1)), 'G times the T error'))
    for name, tset in (('right set point 295.15 K', 295.15), ('22 read as kelvin', 22.0)):
        r.append((f'unit room Tinf, {name}', (KP * tset + UG * UTOUT) / (KP + UG), 'closed form'))
        r.append((f'unit room T(2000 s), {name}', unit_closed(USTOP, tset), 'closed form'))
        r.append((f'unit room T(2000 s) by RK4, {name}', unit_rk4(USTOP, tset), 'integration (h = 0.05 s)'))
        r.append((f'unit room Q(2000 s), {name}', unit_q(USTOP, tset), 'Kp (Tset - T)'))
    r.append(('unit room tau (s)', UC / (KP + UG), 'C / (Kp + G)'))
    r.append(('difference of the two T(2000 s)', unit_closed(USTOP, 295.15) - unit_closed(USTOP, 22.0), 'right minus wrong'))
    r.append(('bad equation Q = Kp (Tset - T) + Tset: T(2000 s)', unit_closed(USTOP, 295.15, extra=295.15), 'the K added as if it were W'))
    r.append(('bad equation T(2000 s) by RK4', unit_rk4(USTOP, 295.15, extra=295.15), 'integration'))
    info, rev = doc_strings('DocRoom')
    r.append(('DocRoom info characters', len(info), 'own scanner of the .mo'))
    r.append(('DocRoom revisions characters', len(rev), 'own scanner of the .mo'))
    for tag in ('h4', 'p', 'ul', 'li', 'a', 'code', 'b'):
        r.append((f'DocRoom info <{tag}>', count_tag(info, tag), 'regex'))
    ln, col, ch = broken_doc_position()
    r.append(('BrokenDoc syntax error line', ln, 'the line with Documentation(info'))
    r.append(('BrokenDoc syntax error column (first char after the string)', col, 'quote that ends the string + 1'))
    return r


def main():
    with (HERE / 'indep_numbers.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['quantity', 'value', 'how'])
        for q, v, how in rows():
            w.writerow([q, f'{v:.10g}' if isinstance(v, float) else v, how])


if __name__ == '__main__':
    main()
