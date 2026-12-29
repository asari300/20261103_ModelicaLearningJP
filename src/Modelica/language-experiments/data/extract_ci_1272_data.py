#!/usr/bin/env python3
"""S284: copy the `LANG-DIAG|` lines of the data notebook (L1-7, L2-11) from the CI log of run 52545461330 (omc 1.27.2) into
data/language-ci-1272/diag_run52545461330.csv (columns: model, line, text; the same form as the other files in that folder).

Usage: extract_ci_1272_data.py <file with the LANG-DIAG| lines of the openmodelica job> <output csv>
(the lines of the job `openmodelica` that start with `LANG-DIAG|`, saved in the cache folder; the log is not committed.)
Rules: the notebook of this run ran its omc cells once.  The span is from the first `ResultRoom` line to the last line of a `TableRoom` label that follows it (the label
`ThermoWhen` is also used by the events notebook, whose lines lie outside the span); the lines of the labels ResultRoom, ThermoWhen and TableRoom in the span are copied in order;
`Error -` goes back to `Error:`; the time of the log line and the job name are not copied; a text longer than 320 characters is cut; the numbers `time...` of a
SimulationResult record are left out.
"""
import csv
import re
import sys

CUT = 320
FORBIDDEN = re.compile(r'/home/|/runner|runner@|@users\.noreply|/Users/|/var/lib/jenkins')
SKIP = re.compile(r'^(    time\w* = |record SimulationResult|end SimulationResult;|clang )')


def lines(path):
    out = []
    for raw in open(path, encoding='utf-8'):
        parts = raw.rstrip('\n').split('|', 2)
        if len(parts) == 3 and parts[0] == 'LANG-DIAG':
            out.append((parts[1], parts[2]))
    return out


def span(rows):
    first = next(i for i, (lab, _t) in enumerate(rows) if lab.startswith('ResultRoom'))
    last = max(i for i, (lab, _t) in enumerate(rows) if lab.startswith('TableRoom') and i > first)
    return rows[first:last + 1]


def main():
    rows, n = [], {}
    for label, text in span(lines(sys.argv[1])):
        if not label.startswith(('ResultRoom', 'ThermoWhen', 'TableRoom')) or SKIP.match(text):
            continue
        text = text.replace('Error - ', 'Error: ')
        if len(text) > CUT:
            text = text[:CUT] + ' ...'
        if FORBIDDEN.search(text):
            sys.exit(f'forbidden text in {label}: {text[:80]}')
        n[label] = n.get(label, 0) + 1
        rows.append((label, n[label], text))
    with open(sys.argv[2], 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['model', 'line', 'text'])
        w.writerows(rows)
    print(len(n), 'labels,', len(rows), 'rows ->', sys.argv[2])


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main()
