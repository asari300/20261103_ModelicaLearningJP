#!/usr/bin/env python3
"""S288: copy the `LANG-DIAG|` lines of the 7 L3-3 models (ExtLoss, ExtLossH, ExtInterp, ExtObject and the three BrokenExt*) from the CI log of run 52575472434 (omc 1.27.2)
into data/language-ci-1272/diag_run52575472434.csv (columns: model, line, text; the same form as the other files in that folder).

Usage: extract_ci_1272_ext.py <file with the LANG-DIAG| lines of the openmodelica job> <output csv>
The rules are those of data/language-diag-audit-2026-12/extract_ci_1272.py (S262; imported, not changed); only the list of models differs.
The ExtObject block also has the `LOG_STDOUT` lines that the C code printed (`ext_tab_new`, `ext_tab_free`): they are inside the first block, so they are copied.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'data/language-diag-audit-2026-12'))
import extract_ci_1272 as ex  # noqa: E402

EXT_MODELS = tuple(sorted(p.stem for p in Path(__file__).parent.glob('*.mo')))

if __name__ == '__main__':
    ex.DIAG_MODELS = EXT_MODELS
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    ex.main()
