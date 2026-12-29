#!/usr/bin/env python3
"""S259: copy the lines that the pages quote from the `LANG-DIAG|` lines of the CI log of run 52441958705 (omc 1.27.2) into
data/language-ci-1272/diag_run52441958705.csv (columns: model, line, text; the same form as the file of the earlier run in that folder).

Usage: extract_ci_1272.py <file with the LANG-DIAG| lines of the openmodelica job> [<output csv>]
The CI log is kept for 90 days only; this csv is the committed copy.  Standard library only.

Rules (the same as for the earlier run's copy, data/language-ci-1272/provenance.md):
- `Error -` is written back to `Error:` (the notebook prints `Error -` so that the browser check does not count it as an exception).
- per model label: the first block (from the `omc OpenModelica 1.27.2` line to the first `--- ` heading); the `columns:` line of any later block of the same label is added
  when the first block has none (a block of a check-only run has no result and so no columns line);
- a clang command line (it starts with `clang`) is not copied; the `Error: Error building simulator. Build log:` line is cut after `Build log:`; of the compiler output only the
  lines with `error:`, `errors generated`, the quoted source line and the caret line, and `make:` are kept;
- a line of more than 220 characters is cut at 220 and ends with ` ...`;
- a line with a login name, a host name or a runner path is a stop (the script exits non-zero).
"""
import csv
import re
import sys

CUT = 220
FORBIDDEN = re.compile(r'/home/|/runner|runner@|@users\.noreply|/Users/')


def blocks(path):
    order, by_label, cur = [], {}, {}
    for raw in open(path, encoding='utf-8'):
        parts = raw.rstrip('\n').split('|', 2)
        if len(parts) < 3 or parts[0] != 'LANG-DIAG':
            continue
        label, text = parts[1], parts[2]
        if text.startswith('omc OpenModelica'):
            cur[label] = []
            if label not in by_label:
                order.append(label)
                by_label[label] = []
            by_label[label].append(cur[label])
        if label in cur:
            cur[label].append(text)
    return order, by_label


def keep(text, in_build):
    if text.startswith('clang '):
        return None
    if text.startswith('Error - Error building simulator. Build log:'):
        return 'Error: Error building simulator. Build log:'
    if in_build:
        if not re.search(r'error:|note:|errors generated|^make:|^\s+\d+ \||^\s+\| ', text):
            return None
    return text.replace('Error - ', 'Error: ')


def main():
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else 'data/language-ci-1272/diag_run52441958705.csv'
    order, by_label = blocks(src)
    rows = []
    for label in order:
        first = by_label[label][0]
        out = []
        for n, text in enumerate(first, 1):
            if text.startswith('--- '):
                break
            out.append((n, text))
        have_cols = any(t.startswith('columns:') for _, t in out)
        if not have_cols:
            for blk in by_label[label][1:]:
                cols = [t for t in blk if t.startswith('columns:')]
                if cols:
                    out = [out[0], (2, cols[0])] + [(n + 1, t) for n, t in out[1:]]
                    break
        in_build = False
        for n, text in out:
            if text.startswith('Error - Error building simulator'):
                in_build = True
            t = keep(text, in_build and not text.startswith('Error - Error building simulator'))
            if t is None:
                continue
            if len(t) > CUT:
                t = t[:CUT] + ' ...'
            if FORBIDDEN.search(t):
                sys.exit(f'forbidden text in {label}: {t[:80]}')
            rows.append((label, n, t))
    with open(dst, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['model', 'line', 'text'])
        w.writerows(rows)
    print(len(order), 'models,', len(rows), 'rows ->', dst)


if __name__ == '__main__':
    main()
