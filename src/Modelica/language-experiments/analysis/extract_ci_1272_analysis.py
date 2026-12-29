#!/usr/bin/env python3
"""S283: copy the `LANG-DIAG|` lines of the 7 analysis models (L1-6, L2-10) from the CI log of run 52532929014 (omc 1.27.2) into
data/language-ci-1272/diag_run52532929014.csv (columns: model, line, text; the same form as the other files in that folder).

Usage: extract_ci_1272_analysis.py <file with the LANG-DIAG| lines of the openmodelica job> <output csv>
Standard library only.  Unlike the earlier copies, every line of a label is copied (not only the first block): the notebook runs each model once (S277), so no line repeats, and the
`linearize:` lines come after the check lines of the same label.  The labels are the ones the notebook prints: `LinRoom1`, `LinRad(T0=350)@20000`, `LinLoopPID symbolic`.
- `Error -` is written back to `Error:` (there is none in this run); a clang command line is not copied; a line over 320 characters is cut at 320 and ends with ` ...`.
- a line with a login name, a host name or a runner path is a stop (the script exits non-zero).
"""
import csv
import re
import sys

CUT = 320
FORBIDDEN = re.compile(r'/home/|/runner|runner@|@users\.noreply|/Users/|/var/lib/jenkins')


def main(src, dst):
    order, by_label = [], {}
    for raw in open(src, encoding='utf-8'):
        parts = raw.rstrip('\n').split('|', 2)
        if len(parts) < 3 or parts[0] != 'LANG-DIAG' or not parts[1].startswith('Lin'):
            continue
        if parts[1] not in by_label:
            order.append(parts[1])
            by_label[parts[1]] = []
        by_label[parts[1]].append(parts[2])
    rows = []
    for label in order:
        n = 0
        for text in by_label[label]:
            if text.startswith('clang '):
                continue
            n += 1
            t = text.replace('Error - ', 'Error: ')
            if len(t) > CUT:
                t = t[:CUT] + ' ...'
            if FORBIDDEN.search(t):
                sys.exit(f'forbidden text in {label}: {t[:80]}')
            rows.append((label, n, t))
    with open(dst, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['model', 'line', 'text'])
        w.writerows(rows)
    print(len(order), 'labels,', len(rows), 'rows ->', dst)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
