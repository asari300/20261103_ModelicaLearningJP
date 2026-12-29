#!/usr/bin/env python3
"""Reading diagnostics and singular systems (language L1-5 and L2-8, S256): the exact things that the omc models of src/Modelica/language-experiments/diag/ are checked against.

Standard library only.  Two kinds of exact things:

  * the exact solutions of the small room models (one room with a heater: T(t) = T_inf + (T0 - T_inf) exp(-G t / C); the steady two-room model with two thermostats)
  * the structure of a set of equations: which unknowns appear in which equation (the incidence), and the size of a maximum matching of equations to unknowns
    (an equation is matched to an unknown it can solve for; two equations cannot share an unknown).  This is what decides, exactly, whether the system can be
    solved structurally: equations - matching = equations that cannot be solved for any unknown (over-determined part),
    unknowns - matching = unknowns that no equation can determine (under-determined part).  omc's "too few / too many" numbers are the differences of the
    counts; a model with equal counts but a matching smaller than the count is structurally singular.
"""
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / 'src/Modelica/language-experiments/diag'

# Grow1 and the models derived from it (C J/K, G W/K, Q W, outside 0 degC)
C, G, Q, T_OUT = 2e5, 50.0, 500.0, 0.0
STOP, INTERVAL, TOLERANCE = 20000.0, 200.0, 1e-10


def room_exact(t, t0=0.0):
    """T(t) of C dT/dt = Q + G (T_out - T) starting at t0."""
    t_inf = T_OUT + Q / G
    return t_inf + (t0 - t_inf) * math.exp(-G * t / C)


def time_to_reach(level, t0=0.0):
    """The time at which the room reaches `level` (between t0 and Q/G)."""
    t_inf = T_OUT + Q / G
    return -C / G * math.log((t_inf - level) / (t_inf - t0))


def assert_row_before(level, interval=INTERVAL):
    """The last output time (a multiple of the interval) before the room reaches `level`: the result of BrokenAssert cannot go beyond the first multiple at or after this."""
    return math.floor(time_to_reach(level) / interval) * interval


# SingFixed: steady state of two rooms held at Tset by heaters
G_AB, G_AO, G_BO, T_SET = 30.0, 20.0, 25.0, 20.0


def sing_exact():
    """{QA, QB, TA, TB} of SingFixed.  Both rooms are at T_SET, so the heat between them is 0 and each heater covers the loss to the outside."""
    return {'TA': T_SET, 'TB': T_SET, 'QA': G_AO * (T_SET - T_OUT), 'QB': G_BO * (T_SET - T_OUT)}


# ConnOk: a wall of conductance 40 W/K between 20 degC and 0 degC
CONN_G, CONN_LEFT, CONN_RIGHT = 40.0, 20.0, 0.0


def conn_exact():
    q = CONN_G * (CONN_LEFT - CONN_RIGHT)
    return {'wall.a.Q': q, 'wall.b.Q': -q, 'left.p.Q': -q, 'right.p.Q': q, 'wall.a.T': CONN_LEFT, 'wall.b.T': CONN_RIGHT}


# --- incidence and matching -------------------------------------------------------------------------------------------------

IDENT = re.compile(r'[A-Za-z_]\w*')


def declared_unknowns(text):
    """Names declared as `Real NAME` without parameter / constant (state, algebraic)."""
    names = []
    for line in text.splitlines():
        m = re.match(r'\s*Real\s+([A-Za-z_]\w*)', line)
        if m:
            names.append(m.group(1))
    return names


def equations_of(text):
    """The equations (without comments and without assert) of the `equation` section of a model file, as strings."""
    body = text.split('\nequation\n', 1)[1].split('annotation', 1)[0]
    body = re.sub(r'//[^\n]*', '', body)
    out = []
    for part in body.split(';'):
        part = ' '.join(part.split())
        if part and not part.startswith('assert'):
            out.append(part)
    return out


def incidence_of(model):
    """([equation text], [[unknowns in equation i]], [unknown]) read from the .mo file; der(x) is the unknown x."""
    text = (MODELS / f'{model}.mo').read_text(encoding='utf-8')
    unknowns = declared_unknowns(text)
    eqs = equations_of(text)
    return eqs, [[u for u in unknowns if u in set(IDENT.findall(e))] for e in eqs], unknowns


# ConnDoubleFix and the other connect models: the equations that omc counts (the flattened model), written by hand.  The potential equations of a set of three are the star
# that omc writes (wall.b.T = right.p.T and wall.b.T = right2.p.T; S262: a chain right.T = right2.T gave 3 candidates for the surplus equation, the flattened model 4).
# Unknowns: <instance>.p.T / .Q (left, right, right2), wall.a.T / .Q, wall.b.T / .Q.  Parameters (T0, G) are not unknowns.
CONN_UNKNOWNS = ['left.T', 'left.Q', 'right.T', 'right.Q', 'wa.T', 'wa.Q', 'wb.T', 'wb.Q']
COMMON = [('left.T = T0', ['left.T']), ('wa.Q + wb.Q = 0', ['wa.Q', 'wb.Q']), ('wa.Q = G (wa.T - wb.T)', ['wa.Q', 'wa.T', 'wb.T']),
          ('connect left, wa: potential', ['left.T', 'wa.T']), ('connect left, wa: flow sum', ['left.Q', 'wa.Q'])]
CONN_EQS = {
    'ConnOk': COMMON + [('right.T = T0', ['right.T']), ('connect wb, right: potential', ['wb.T', 'right.T']), ('connect wb, right: flow sum', ['wb.Q', 'right.Q'])],
    'ConnForgot': COMMON + [('right.T = T0', ['right.T']), ('right.Q = 0 (not connected)', ['right.Q']), ('wb.Q = 0 (not connected)', ['wb.Q'])],
    'ConnDoubleFix': COMMON + [('right.T = T0', ['right.T']), ('right2.T = T0', ['right2.T']), ('connect wb, right, right2: potential 1', ['wb.T', 'right.T']),
                               ('connect wb, right, right2: potential 2', ['wb.T', 'right2.T']), ('connect wb, right, right2: flow sum', ['wb.Q', 'right.Q', 'right2.Q'])],
}


def conn_incidence(model):
    eqs = CONN_EQS[model]
    unknowns = list(CONN_UNKNOWNS)
    if model == 'ConnDoubleFix':
        unknowns += ['right2.T', 'right2.Q']
    return [e for e, _ in eqs], [v for _, v in eqs], unknowns


def max_matching(incidence):
    """Size of a maximum matching of equations (rows) to unknowns (augmenting paths).  Returns (size, {equation index: unknown})."""
    owner = {}

    def augment(i, seen):
        for u in incidence[i]:
            if u in seen:
                continue
            seen.add(u)
            if u not in owner or augment(owner[u], seen):
                owner[u] = i
                return True
        return False

    size = sum(1 for i in range(len(incidence)) if augment(i, set()))
    return size, {i: u for u, i in owner.items()}


def candidates(incidence, unknowns):
    """(unknowns, equations) that some maximum matching leaves unmatched.  A maximum matching is not unique, so the *one* unknown that omc names is only one of these;
    they are the whole under-determined part (unknowns) and the whole over-determined part (equations).  Dropping an unknown / an equation and still reaching the
    same matching size means that it can be the one left over."""
    size, _ = max_matching(incidence)
    free = [u for u in unknowns if max_matching([[x for x in row if x != u] for row in incidence])[0] == size]
    extra = [i for i in range(len(incidence)) if max_matching(incidence[:i] + incidence[i + 1:])[0] == size]
    return free, extra


def structure(model):
    """What the exact structure says: equations, unknowns, matching size, the unknowns that can be the undetermined ones, the equations that can be the surplus ones."""
    eqs, inc, unknowns = conn_incidence(model) if model in CONN_EQS else incidence_of(model)
    size = max_matching(inc)[0]
    free, extra = candidates(inc, unknowns)
    solvable = size == len(eqs) == len(unknowns)
    return {'equations': len(eqs), 'unknowns': len(unknowns), 'matching': size, 'solvable': solvable,
            'free_unknowns': [] if solvable else free, 'surplus_equations': [] if solvable else [eqs[i] for i in extra]}


def omc_diff(model):
    """omc's wording as a number: unknowns - equations (1: one equation too few; -1: one too many; 0: the counts agree)."""
    s = structure(model)
    return s['unknowns'] - s['equations']


def code_lines(model):
    """Lines of the model that a reader has to read: not blank, not a // comment, not `within`, not the annotation block (it ends the model)."""
    text = (MODELS / f'{model}.mo').read_text(encoding='utf-8')
    text = text.split('  annotation(', 1)[0] + 'end ' + model + ';\n'
    return sum(1 for line in text.splitlines() if line.strip() and not line.strip().startswith(('//', 'within')))


def appears_in(model):
    """{unknown: number of equations of the model that contain it}."""
    eqs, inc, unknowns = incidence_of(model)
    return {u: sum(1 for row in inc if u in row) for u in unknowns}


def suspect(model):
    """The unknown to look at first: it appears in the fewest equations; among equal ones, the one whose der(...) is not in the equations (it cannot be a state)."""
    text = (MODELS / f'{model}.mo').read_text(encoding='utf-8')
    counts = appears_in(model)
    low = min(counts.values())
    tied = [u for u, n in counts.items() if n == low]
    no_der = [u for u in tied if f'der({u})' not in text.split('\nequation\n', 1)[1]]
    return no_der[0] if len(no_der) == 1 else (tied[0] if len(tied) == 1 else None)
