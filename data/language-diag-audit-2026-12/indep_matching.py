#!/usr/bin/env python3
"""S262 audit: the incidence tables and the maximum matchings of the diag pages, made again from the FLATTENED models (instantiateModel of omc 1.28.0-dev.beta.2,
flatten_omc_1.28.txt), not from the .mo files and not with diag.py, and counted by exhaustive search (no augmenting path).

Two readings of der():
  A  der(x) is the unknown x (what diag.py does; every variable is one unknown)
  B  a variable that appears in der() is a state: it is known, and der(x) is the unknown (what the omc message "which needs to solve for TA" for der(TA) shows)
For each model: equations, unknowns, size of a maximum matching, the unknowns that SOME maximum matching leaves unmatched, the equations that some maximum matching leaves unmatched.
Writes indep_matching.csv.  Standard library only.
"""
import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = ['Grow3', 'ReduceFull', 'ReduceHalf', 'ReduceMin', 'ReduceCut', 'SingFixed', 'SingFew', 'SingMany', 'SingSquare', 'ConnOk', 'ConnForgot', 'ConnDoubleFix']
NAME = re.compile(r'[A-Za-z_][A-Za-z_0-9.]*')


def flattened():
    text = (HERE / 'flatten_omc_1.28.txt').read_text(encoding='utf-8')
    out = {}
    for m in re.finditer(r'"@@FLAT (\w+)@@"\n"(.*?)\n"\n', text, re.S):
        out[m.group(1)] = m.group(2).replace('\\"', '"')
    return out


def parse(body):
    unknowns, params, eqs = [], set(), []
    section = 'decl'
    for line in body.splitlines()[1:]:
        s = line.strip()
        if s == 'equation':
            section = 'eq'
        elif s.startswith('end '):
            break
        elif section == 'decl':
            m = re.match(r'(parameter\s+)?(?:flow\s+)?Real\s+([A-Za-z_][\w.]*)', s)
            if m:
                (params if m.group(1) else set()).add(m.group(2)) if m.group(1) else unknowns.append(m.group(2))
        elif s.endswith(';'):
            eqs.append(s[:-1])
    return unknowns, params, eqs


def incidence(unknowns, eqs, reading):
    states = {m.group(1) for e in eqs for m in re.finditer(r'der\(([A-Za-z_][\w.]*)\)', e)} if reading == 'B' else set()
    names = [u for u in unknowns if u not in states] + [f'der({u})' for u in sorted(states)]
    rows = []
    for e in eqs:
        used = set()
        for m in re.finditer(r'der\(([A-Za-z_][\w.]*)\)', e):
            used.add(m.group(1) if reading == 'A' else f'der({m.group(1)})')
        rest = re.sub(r'der\([A-Za-z_][\w.]*\)', ' ', e)
        used |= {n for n in NAME.findall(rest) if n in unknowns and n not in states}
        rows.append(sorted(used & set(names)))
    return names, rows


def all_maximum_matchings(rows):
    """Every maximum matching as (matched unknowns, unmatched equation indices) by exhaustive search."""
    best, found = [-1], []

    def go(i, taken, matched, free_eq):
        if i == len(rows):
            n = len(matched)
            if n > best[0]:
                best[0], found[:] = n, []
            if n == best[0]:
                found.append((frozenset(taken), tuple(free_eq)))
            return
        for u in rows[i]:
            if u not in taken:
                go(i + 1, taken | {u}, matched + [u], free_eq)
        go(i + 1, taken, matched, free_eq + [i])

    go(0, frozenset(), [], [])
    return best[0], found


def main():
    flat = flattened()
    rows_out = []
    for m in MODELS:
        unknowns, params, eqs = parse(flat[m])
        for reading in ('A', 'B'):
            names, rows = incidence(unknowns, eqs, reading)
            size, found = all_maximum_matchings(rows)
            free_unknowns = sorted({u for u in names if any(u not in taken for taken, _ in found)})
            free_eqs = sorted({i + 1 for _, fe in found for i in fe})
            rows_out.append([m, reading, len(eqs), len(names), size, ' '.join(free_unknowns), ' '.join(f'E{i}' for i in free_eqs), len(found)])
            print(m, reading, 'eqs', len(eqs), 'unknowns', len(names), 'matching', size, 'free unknowns', free_unknowns, 'free eqs', free_eqs, 'matchings', len(found))
    with (HERE / 'indep_matching.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['model', 'reading', 'equations', 'unknowns', 'matching', 'unmatched_unknown_candidates', 'unmatched_equation_candidates', 'maximum_matchings'])
        w.writerows(rows_out)


if __name__ == '__main__':
    main()
