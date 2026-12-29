#!/usr/bin/env python3
"""S269: copy the `LANG-DIAG|` lines of the 25 L2-2 models from the CI log of run 52475830341 (omc 1.27.2) into
data/language-ci-1272/diag_run52475830341.csv (columns: model, line, text; the same form as the other files in that folder).

Usage: extract_ci_1272_l22.py <file with the LANG-DIAG| lines of the openmodelica job> <output csv>
The rules are those of data/language-diag-audit-2026-12/extract_ci_1272.py (S262; imported, not changed); only the list of models differs.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'data/language-diag-audit-2026-12'))
import extract_ci_1272 as ex  # noqa: E402

L22_MODELS = tuple(sorted(p.stem for p in Path(__file__).parent.glob('*.mo') if p.stem.startswith(('Fn', 'BrokenFn', 'WarnFn'))))

if __name__ == '__main__':
    ex.DIAG_MODELS = L22_MODELS
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    ex.main()
