#!/usr/bin/env python3
"""Write data/language-regress/ again (S287).  Run it after merging main: the counts grow when other pages add notebooks and checks.

    python3 src/Python/language/refresh_regress.py                       # the records counted in this repository (omc is not run)
    python3 src/Python/language/refresh_regress.py <OpenModelica library folder>   # also buildings.csv, library_lines.csv, provenance.json (local copies of Buildings 12.1.2 and Modelica 4.1.0)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import regress  # noqa: E402

if __name__ == '__main__':
    regress.refresh(library_root=sys.argv[1] if len(sys.argv) > 1 else None)
