#!/usr/bin/env python3
"""S267 audit: the numbers of the pages L2-3 and L2-4, computed again without src/Python/language/names.py (standard library only).

A. Lookup.  The scopes of the models of NameLab.mo are written out by hand (what each class declares, inherits and imports) and the simple-name lookup of
   spec 5.3.1 is run on them: per scope, 1. declared and inherited elements, 2. qualified imports, 3. unqualified imports (an error when two match),
   then the next enclosing scope; the lookup stops after an encapsulated scope.  Imports are not inherited.  The value found is compared with the value
   that omc gave in the last row of the state I<variable> (der(Iy) = y over the 1 s run), from omc_recheck.json (a new run of the audit).
B. Rooms.  T(t) = Tout (1 - exp(-k G t / C)) is written with expm1; the largest error over EVERY row of the new omc run, and over the 102 rows of
   data/language-names/inner_profile.csv, is compared with inner.csv of the writer.
C. The room of the page's final values (9.93262053, 19.8652411, 9.17915001, 14.8989308, 9.81684361), and the time constants.

Run: .venv/bin/python data/language-names-audit-2026-12/indep_numbers.py  (writes indep_numbers.csv next to it; exits 1 when something does not agree).
"""
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

# --- A. name lookup on hand-written scopes ---------------------------------------------------------------------------------------------------------------
# scope = dict(declared={name: value}, qimports={name: value}, uimports=[{name: value}], encapsulated=bool)


def scope(declared=None, qimports=None, uimports=(), encapsulated=False):
    return dict(declared=declared or {}, qimports=qimports or {}, uimports=list(uimports), encapsulated=encapsulated)


LIB1 = {'v': 10, 'w': 11}
LIB2 = {'v': 20, 'w': 21}
NAMELAB = scope({'v': 1})
EXAMPLES = scope()


def lookup(name, chain):
    for sc in chain:
        if name in sc['declared']:
            return sc['declared'][name]
        if name in sc['qimports']:
            return sc['qimports'][name]
        hits = [imp[name] for imp in sc['uimports'] if name in imp]
        if len(hits) > 1:
            raise LookupError(f'{name} found in several unqualified imports')
        if hits:
            return hits[0]
        if sc['encapsulated']:
            raise LookupError(f'{name} not found (encapsulated)')
    raise LookupError(f'{name} not found')


def global_lookup(path):
    """.NameLab.v : the first name is looked up at the top level (also from an encapsulated class), the rest among the declared elements."""
    top = {'NameLab': {'v': 1, 'Lib1': LIB1, 'Lib2': LIB2}}
    cur = top
    for p in path:
        cur = cur[p]
    return cur


CASES = {   # model -> {variable: value that the lookup gives}.  The chain starts at the model.
    'NameLab.Examples.FromEnclosing': {'y': lookup('v', [scope(), EXAMPLES, NAMELAB])},
    'NameLab.Examples.FromLocal': {'y': lookup('v', [scope({'v': 2}), EXAMPLES, NAMELAB])},
    'NameLab.Examples.FromInherited': {'y': lookup('v', [scope({'v': 3}), EXAMPLES, NAMELAB])},       # v comes in through extends NameLab.Parent
    'NameLab.Examples.ImportQualified': {'y': lookup('v', [scope(qimports={'v': 10}), EXAMPLES, NAMELAB])},
    'NameLab.Examples.ImportRenamed': {'y': lookup('L', [scope(qimports={'L': LIB2}), EXAMPLES, NAMELAB])['v']},
    'NameLab.Examples.ImportUnqualified': {'y': lookup('v', [scope(uimports=[LIB1]), EXAMPLES, NAMELAB])},
    'NameLab.Examples.ImportMulti': {'y': lookup('v', [scope(qimports={'v': 20, 'w': 21}), EXAMPLES, NAMELAB]) + lookup('w', [scope(qimports={'v': 20, 'w': 21}), EXAMPLES, NAMELAB])},
    'NameLab.Examples.QualifiedBeatsUnqualified': {'y': lookup('v', [scope(qimports={'v': 20}, uimports=[LIB1]), EXAMPLES, NAMELAB]),
                                                   'z': lookup('w', [scope(qimports={'v': 20}, uimports=[LIB1]), EXAMPLES, NAMELAB])},
    'NameLab.Examples.LocalBeatsUnqualified': {'y': lookup('v', [scope({'v': 2}, uimports=[LIB1]), EXAMPLES, NAMELAB])},
    # the parent reads v through its own qualified import (10); the child does not inherit the import, so its v is the one of NameLab
    'NameLab.Examples.ImportNotInherited': {'yp': lookup('v', [scope(qimports={'v': 10}), NAMELAB]), 'yc': lookup('v', [scope(), EXAMPLES, NAMELAB])},
    'NameLab.Examples.LeadingDot': {'y': global_lookup(['NameLab', 'Lib1', 'v']), 'z': lookup('Lib1', [scope({'Lib1': 5}), EXAMPLES, NAMELAB])},
    'NameLab.Sealed.WithImport': {'y': lookup('v', [scope(qimports={'v': 1}), scope(encapsulated=True), NAMELAB])},
    'NameLab.Sealed.WithDot': {'y': global_lookup(['NameLab', 'v'])},
    'ImportClash.Use': {'y': lookup('v', [scope({'v': 2}, qimports={'v': 10})])},      # declared before qualified imports in the order of 5.3.1 (omc accepts the clash)
}

# the models that must NOT resolve (spec 5.3.1 and 13.2.2)
MUST_FAIL = {
    'BrokenNotFound': lambda: lookup('vv', [scope(), scope({'v': 1})]),
    'BrokenAmbiguous (v read)': lambda: lookup('v', [scope(uimports=[{'v': 10}, {'v': 20}])]),
    'BrokenEncapsulated': lambda: lookup('v', [scope(), scope(encapsulated=True), scope({'v': 1})]),
}


def part_a(rows, problems):
    run = json.loads((HERE / 'omc_recheck.json').read_text(encoding='utf-8'))['models']
    for model, want in CASES.items():
        last = run[model]['last_row']
        for var, w in want.items():
            got = last['I' + var]
            rows.append(['lookup', model, var, w, got, abs(got - w)])
            if abs(got - w) > 1e-9:
                problems.append(f'{model} {var}: lookup {w}, omc {got}')
    for name, f in MUST_FAIL.items():
        try:
            f()
        except LookupError as e:
            rows.append(['lookup-error', name, '', str(e), '', 0])
        else:
            problems.append(f'{name} should not resolve')


# --- B. rooms -------------------------------------------------------------------------------------------------------------------------------------------

C, G = 1e5, 50.0


def exact(t, tout, g=G, k=1.0):
    return -tout * math.expm1(-k * g * t / C)


ROOMS = {   # model -> [(column, Tout, g, k)]
    'InnerLab.Nested': [('roomA.T', 10, G, 1), ('annex.room.T', 20, G, 1)],
    'InnerLab.InnerOuterBare': [('zone.room.T', 0, G, 1)],
    'InnerLab.InnerOuterOffset': [('zone.room.T', 15, G, 1)],
    'InnerLab.InnerStructural': [('room.T', 10, G, 1)],
    'InnerLab.SubtypeInner': [('room.T', 10, G, 1)],
    'InnerLab.Redeclared': [('roomA.T', 10, G, 1), ('roomB.T', 10, G, 0.5)],
    'InnerLab.DeclModifier': [('room.T', 10, G, 0.5)],
    'InnerLab.ConstrModifier': [('room.T', 10, 80.0, 0.5)],
    'InnerLab.EachWall': [('rooms[1].T', 10, G, 0.5), ('rooms[2].T', 10, G, 0.5)],
    'NoInner.Use': [('room.T', 0, G, 1)],
}


def part_b(rows, problems):
    run = json.loads((HERE / 'omc_recheck.json').read_text(encoding='utf-8'))['models']
    writer = {(r['model'], r['column']): r for r in csv.DictReader((ROOT / 'data/language-names/inner.csv').open(encoding='utf-8'))}
    for model, cols in ROOMS.items():
        t = run[model]['time']
        for col, tout, g, k in cols:
            err = max(abs(v - exact(ti, tout, g, k)) for ti, v in zip(t, run[model]['T'][col]))
            fin = run[model]['T'][col][-1]
            w = writer[(model, col)]
            rows.append(['room', model, col, f'{exact(t[-1], tout, g, k):.9g}', f'{fin:.9g}', f'{err:.4g}', f'writer {float(w["max_error_all_rows"]):.4g}', f'rows {len(t)}'])
            if err > 1e-8:
                problems.append(f'{model} {col}: max error {err}')
            if abs(float(w['max_error_all_rows']) - err) > 1e-9:
                problems.append(f'{model} {col}: writer max error {w["max_error_all_rows"]} vs {err}')
    # the profile of the record: every one of its rows (the figure and the page quote it)
    prof = list(csv.DictReader((ROOT / 'data/language-names/inner_profile.csv').open(encoding='utf-8')))
    for col, tout, k in (('roomA', 10, 1.0), ('annex_room', 20, 1.0), ('roomB_insulated', 10, 0.5)):
        err = max(abs(float(r[col]) - exact(float(r['time_s']), tout, G, k)) for r in prof)
        rows.append(['profile', col, f'{len(prof)} rows', '', '', f'{err:.4g}'])
        if err > 1e-7:      # the profile has 9 significant figures (values near 20 are rounded to 1e-7)
            problems.append(f'profile {col}: {err}')


def part_c(rows, problems):
    # final values quoted on the page
    for label, want, got in (('roomA', 9.93262053, exact(1e4, 10)), ('annex.room', 19.8652411, exact(1e4, 20)), ('roomB', 9.17915001, exact(1e4, 10, G, 0.5)),
                             ('ZoneOffset', 14.8989308, exact(1e4, 15)), ('ConstrModifier', 9.81684361, exact(1e4, 10, 80.0, 0.5))):
        rows.append(['page-final', label, '', want, f'{got:.9g}', f'{abs(got - want):.2g}'])
        if abs(got - want) > 6e-9 * abs(want):      # the page quotes 9 significant figures
            problems.append(f'{label}: page {want}, exact {got}')
    rows.append(['tau', 'default wall', '', 'C/(G)', C / G, ''])
    rows.append(['tau', 'Insulated', '', 'C/(0.5 G)', C / (0.5 * G), ''])
    rows.append(['tau', 'ConstrModifier', '', 'C/(0.5*80)', C / (0.5 * 80), ''])


def main():
    rows, problems = [], []
    part_a(rows, problems)
    part_b(rows, problems)
    part_c(rows, problems)
    with (HERE / 'indep_numbers.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['kind', 'model', 'what', 'independent', 'omc', 'difference', 'note', 'note2'])
        w.writerows([r + [''] * (8 - len(r)) for r in rows])
    print(f'{len(rows)} rows, problems: {len(problems)}')
    for p in problems:
        print('  ', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
