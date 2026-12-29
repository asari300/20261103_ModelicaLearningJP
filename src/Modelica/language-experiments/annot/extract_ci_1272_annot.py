#!/usr/bin/env python3
"""S273: copy the `LANG-DIAG|` lines of the annot models (and the `<model>+override` lines) from the CI log of run 52495073518 (omc 1.27.2) into
data/language-ci-1272/diag_run52495073518.csv (columns: model, line, text; the same form as the other files in that folder).

Usage: extract_ci_1272_annot.py <file with the LANG-DIAG| lines of the openmodelica job> <output csv>
The rules are those of data/language-diag-audit-2026-12/extract_ci_1272.py (S262; its constants and filters are imported, not changed), with two differences:
the notebook writes what happened after each run (`defaults:`, `HideResult:`, `-ignoreHideResult:`, `T max error`, `unit warning:`) as lines of the block of that run, and a model is
run with several arguments, so ALL blocks of a label are copied in order (each up to its first `--- ` heading), except a block that is identical to an earlier one of the same label
(the notebook runs the same room twice). The line number counts on through the label.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'data/language-diag-audit-2026-12'))
import extract_ci_1272 as ex  # noqa: E402

MODELS = tuple(sorted(p.stem for p in Path(__file__).parent.glob('*.mo')))
LABELS = MODELS + ('AnnotPlain+override', 'AnnotEval+override')


def blocks(path):
    order, by_label, cur = [], {}, {}
    for raw in open(path, encoding='utf-8'):
        parts = raw.rstrip('\n').split('|', 2)
        if len(parts) < 3 or parts[0] != 'LANG-DIAG' or parts[1] not in LABELS:
            continue
        label, text = parts[1], parts[2]
        if text.startswith('omc OpenModelica') or label not in cur:
            cur[label] = []
            if label not in by_label:
                order.append(label)
                by_label[label] = []
            by_label[label].append(cur[label])
        cur[label].append(text)
    return order, by_label


def main():
    order, by_label = blocks(sys.argv[1])
    rows = []
    for label in order:
        seen, n = [], 0
        for blk in by_label[label]:
            out = []
            for text in blk:
                if text.startswith('--- '):
                    break
                out.append(text)
            if out in seen:
                continue
            seen.append(out)
            for text in out:
                if text.startswith('clang '):
                    continue
                t = re.sub(r"\[/(?:var|opt|usr)/[^\]\n]*?:writable\]", "[<OMC-SRC>:writable]", text.replace("Error - ", "Error: "))
                if len(t) > ex.CUT:
                    t = t[:ex.CUT] + ' ...'
                if ex.FORBIDDEN.search(t):
                    sys.exit(f'forbidden text in {label}: {t[:80]}')
                n += 1
                rows.append((label, n, t))
    with open(sys.argv[2], 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['model', 'line', 'text'])
        w.writerows(rows)
    print(len(order), 'labels,', len(rows), 'rows ->', sys.argv[2])


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main()
