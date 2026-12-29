#!/usr/bin/env python3
"""S285: copy the node lines of the time-table check from the CI log of run 52555870175 (omc 1.27.2, success) into data/language-ci-1272/diag_run52555870175.csv
(columns: model, line, text; the same form as the other files in that folder).

Usage: extract_ci_1272_nodes.py <log of `gh run view 52555870175 --log`> <output csv>
Copied: the lines `LANG-DIAG|TableRoom(...)|node ...` (6 lines, constant interpolation) and `LANG-DIAG|TableRoom(...)|rows judged by the node rule: ...` (4 lines), of the job
`openmodelica`, in log order.  The time stamp and the job name are not copied.
"""
import csv
import re
import sys

KEEP = re.compile(r'^LANG-DIAG\|(TableRoom\([a-z_0-9]+\))\|((?:node \d+ |rows judged by the node rule).*)$')
FORBIDDEN = re.compile(r'/home/|/runner|runner@|@users\.noreply|/Users/')


def main():
    rows, n = [], {}
    for raw in open(sys.argv[1], encoding='utf-8'):
        parts = raw.rstrip('\n').split('\t', 2)
        if len(parts) != 3 or parts[0] != 'openmodelica':
            continue
        m = KEEP.match(re.sub(r'^\S+Z ', '', parts[2]))
        if not m:
            continue
        if FORBIDDEN.search(m.group(2)):
            sys.exit('forbidden text: ' + m.group(2)[:80])
        n[m.group(1)] = n.get(m.group(1), 0) + 1
        rows.append((m.group(1), n[m.group(1)], m.group(2)))
    with open(sys.argv[2], 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['model', 'line', 'text'])
        w.writerows(rows)
    print(len(rows), 'lines')


main()
