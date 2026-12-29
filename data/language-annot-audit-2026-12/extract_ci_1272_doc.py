#!/usr/bin/env python3
"""S281: copy the `LANG-DIAG|` lines of the Documentation models (L3-4) from the CI log of run 52521479302 (omc 1.27.2) into
data/language-ci-1272/diag_run52521479302.csv (columns: model, line, text; the same form as the other files in that folder).

Usage: extract_ci_1272_doc.py <file with the LANG-DIAG| lines of the openmodelica job> <output csv>
(`gh run view 52521479302 --log` saved in the cache folder, then the lines of the job `openmodelica` that start with `LANG-DIAG|`; the log is not committed.)
Rules: the lines of one label, in order, from the first line of the label to its last (the notebook of this run ran its omc cells once, so no line is doubled);
`Error -` goes back to `Error:`; the time of the log line and the job name are not copied; the labels are DOC_LABELS; of `AnnotPlain` only the lines that begin with
`Documentation`, `tags:` or `class comment:` (the rest of its lines belong to L1-4); the numbers `time...` of the SimulationResult record of BrokenDoc are left out.
"""
import csv
import re
import sys

CUT = 320
FORBIDDEN = re.compile(r'/home/|/runner|runner@|@users\.noreply|/Users/|/var/lib/jenkins')
DOC_LABELS = ('DocRoom', 'DocPkg.Room', 'BrokenDoc', 'DocPkg', 'DocPkg.UsersGuide', 'DocPkg.UsersGuide.Overview', 'DocPkg.UsersGuide.ReleaseNotes', 'DocPkg.Nope')
PLAIN_OK = ('Documentation', 'tags:', 'class comment:')
SKIP = re.compile(r'^(    time\w* = |record SimulationResult|end SimulationResult;|clang )')


def collect(path):
    by = {}
    for raw in open(path, encoding='utf-8'):
        parts = raw.rstrip('\n').split('|', 2)
        if len(parts) < 3 or parts[0] != 'LANG-DIAG':
            continue
        label, text = parts[1], parts[2]
        if label == 'AnnotPlain':
            if not text.startswith(PLAIN_OK):
                continue
            label = 'AnnotPlain(doc)'
        elif label not in DOC_LABELS:
            continue
        if SKIP.match(text):
            continue
        text = text.replace('Error - ', 'Error: ')
        if len(text) > CUT:
            text = text[:CUT] + ' ...'
        if FORBIDDEN.search(text):
            sys.exit(f'forbidden text in {label}: {text[:80]}')
        by.setdefault(label, []).append(text)
    return by


def main():
    by = collect(sys.argv[1])
    rows = [(label, n, text) for label in (*DOC_LABELS, 'AnnotPlain(doc)') for n, text in enumerate(by.get(label, []), 1)]
    with open(sys.argv[2], 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['model', 'line', 'text'])
        w.writerows(rows)
    print(len(by), 'labels,', len(rows), 'rows ->', sys.argv[2])


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main()
