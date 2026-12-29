#!/usr/bin/env python3
"""S278: copy the `LANG-DIAG|` lines of the Init* models (and of the three flag runs) of the CI log of run 52511427736 (omc 1.27.2) into
data/language-ci-1272/diag_run52511427736.csv (columns: model, line, text; the form of the other files in that folder).

Usage: extract_ci_1272_init.py <log of the run saved by `gh run view 52511427736 --log`> [<output csv>]
The CI log is kept for 90 days only; the csv is the committed copy.  Standard library only.

- only lines of the `openmodelica` job; `Error - ` is written back to `Error: ` (the notebook prints `Error -`).
- the notebook runs every omc cell twice in that run (the indentation scan of S277 did not exist yet), so only the first pass is copied
  (the lines before the second `InitFew(TW(fixed=true))|omc OpenModelica` block).
- a model block runs from its `omc OpenModelica` line to the line before the first `--- omc stdout` heading, so the `--- simulate messages ---` part is kept;
  a label that has more than one block gets `#2`, `#3` (the runs with a flag, which the notebook labels `few -d=initialization` and so on, follow the block).
- the lines of the lower-case labels (`few`, `over_start10`, `nl_neg`, and the three flag runs) are copied as they are.
- a line of more than 320 characters is cut; a line with a login name, a host name or a runner path stops the script.
"""
import csv
import re
import sys

CUT = 320
FORBIDDEN = re.compile(r'/home/|/runner|runner@|@users\.noreply|/Users/|/var/lib/jenkins')
PLAIN = ('few', 'over_start10', 'nl_neg', 'few -d=initialization', 'few -lv=LOG_INIT', 'nl_none -lv=LOG_NLS')      # the labels the notebook prints for the values and the flag runs


def lang_lines(path):
    out = []
    for raw in open(path, encoding='utf-8'):
        parts = raw.rstrip('\n').split('\t', 2)
        if len(parts) < 3 or parts[0] != 'openmodelica':
            continue
        m = re.match(r'\S+Z (LANG-DIAG\|.*)$', parts[2])
        if m:
            out.append(m.group(1).replace('Error - ', 'Error: '))
    return out


def main():
    lines = lang_lines(sys.argv[1])
    dst = sys.argv[2] if len(sys.argv) > 2 else 'data/language-ci-1272/diag_run52511427736.csv'
    marker = 'LANG-DIAG|InitFew(TW(fixed=true))|omc OpenModelica 1.27.2'
    first = lines.index(marker)
    second = lines.index(marker, first + 1)
    pass1 = lines[first:second]
    rows, seen_blocks, cur, closed = [], {}, None, True
    for ln in pass1:
        _, label, text = ln.split('|', 2)
        is_model = label.startswith('Init')
        if not is_model and label not in PLAIN:
            continue
        if is_model and text.startswith('omc OpenModelica'):
            seen_blocks[label] = seen_blocks.get(label, 0) + 1
            cur = label if seen_blocks[label] == 1 else f'{label}#{seen_blocks[label]}'
            closed, n = False, 0
        if is_model:
            if closed or text.startswith('--- omc stdout'):
                closed = True
                continue
            n += 1
            use, k = cur, n
        else:
            use, k = label, None
        t = text if len(text) <= CUT else text[:CUT] + ' ...'
        if FORBIDDEN.search(t):
            sys.exit(f'forbidden text in {use}: {t[:80]}')
        rows.append([use, k, t])
    counter = {}
    for r in rows:
        if r[1] is None:
            counter[r[0]] = counter.get(r[0], 0) + 1
            r[1] = counter[r[0]]
    with open(dst, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['model', 'line', 'text'])
        w.writerows(rows)
    print(len({r[0] for r in rows}), 'labels,', len(rows), 'rows ->', dst)


if __name__ == '__main__':
    main()
