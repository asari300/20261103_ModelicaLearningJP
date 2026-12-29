#!/usr/bin/env python3
"""S265: copy the `LANG-DIAG|` lines of the 18 `events` models from the CI log of run 52464546783 (omc 1.27.2) into
data/language-ci-1272/diag_run52464546783.csv (columns: model, line, text; the same form as the files of the earlier runs in that folder).

Usage: extract_ci_1272.py <file with the LANG-DIAG| lines of the openmodelica job> [<output csv>]
The CI log is kept for 90 days only; this csv is the committed copy.  Standard library only.  The rules are those of
data/language-diag-audit-2026-12/extract_ci_1272.py (S262; read, not changed), with one more filter: only the 18 models of the `events` share are copied
(a label with modifications, e.g. `ThermoWhen(Tlow=4,Thigh=5)`, counts as its model).

- `Error -` is written back to `Error:` (the notebook prints `Error -` so that the browser check does not count it as an exception).
- per model label: the first block (from the `omc OpenModelica 1.27.2` line to the first `--- ` heading); the `columns:` line of a later block of the same label is added
  when the first block has none;
- the build path of the development omc in a position (`[/var/...:writable]`) is written as `[<OMC-SRC>:writable]`, as in data/language-diag/;
- a clang command line is not copied; a line of more than 320 characters is cut at 320 and ends with ` ...`;
- a line with a login name, a host name or a runner path is a stop (the script exits non-zero).
"""
import csv
import re
import sys

CUT = 320
FORBIDDEN = re.compile(r'/home/|/runner|runner@|@users\.noreply|/Users/|/var/lib/jenkins')
EVENTS_MODELS = ('ThermoWhen', 'ThermoIfPre', 'ThermoCount', 'ThermoReinit', 'ThermoNoInit', 'ThermoStartOn', 'BrokenTwoWhens', 'BrokenDerInWhen', 'BrokenNoEventWhen', 'BrokenLoop',
                 'RampIf', 'RampMinMax', 'RampNoEvent', 'RampSmooth0', 'RampSmoothStep', 'StepTimeIf', 'StepTimeNoEvent', 'StepTimeSmooth')


def blocks(path):
    order, by_label, cur = [], {}, {}
    for raw in open(path, encoding='utf-8'):
        parts = raw.rstrip('\n').split('|', 2)
        if len(parts) < 3 or parts[0] != 'LANG-DIAG' or parts[1].split('(')[0] not in EVENTS_MODELS:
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


def main():
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else 'data/language-ci-1272/diag_run52464546783.csv'
    order, by_label = blocks(src)
    rows = []
    for label in order:
        out = []
        for n, text in enumerate(by_label[label][0], 1):
            if text.startswith('--- '):
                break
            out.append((n, text))
        if not any(t.startswith('columns:') for _, t in out):
            for blk in by_label[label][1:]:
                cols = [t for t in blk if t.startswith('columns:')]
                if cols:
                    out = [out[0], (2, cols[0])] + [(n + 1, t) for n, t in out[1:]]
                    break
        for n, text in out:
            if text.startswith('clang '):
                continue
            t = re.sub(r"\[/(?:var|opt|usr)/[^\]\n]*?:writable\]", "[<OMC-SRC>:writable]", text.replace("Error - ", "Error: "))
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
    main()
