#!/usr/bin/env python3
"""S279: copy the `LANG-DIAG|` lines of the 8 L3-1 models and of FnHoldExt and FnRecordCopy (L2-2) from the CI log of run 52516679096 (omc 1.27.2) into
data/language-ci-1272/diag_run52516679096.csv (columns: model, line, text; the same form as the other files in that folder).

Usage: extract_ci_1272_sm.py <file with the LANG-DIAG| lines of the openmodelica job> <output csv>
The rules are those of data/language-diag-audit-2026-12/extract_ci_1272.py (S262; imported, not changed); only the list of models differs.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'data/language-diag-audit-2026-12'))
import extract_ci_1272 as ex  # noqa: E402

MODELS = ('FnHoldExt', 'FnRecordCopy', 'SmWhen', 'SmStateGraph', 'SmSpec', 'SmSpec(dt=10)',
          'BrokenSmNoRoot', 'BrokenSmNoInitial', 'BrokenSmSamePriority', 'BrokenSmNoInitialState', 'BrokenSmNoClock')

if __name__ == '__main__':
    ex.DIAG_MODELS = MODELS
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    ex.main()
