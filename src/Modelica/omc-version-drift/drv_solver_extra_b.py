"""Scratch driver (S196): only the omc part of refresh_solver_extra_b.py (omc_runs -> omc_stiff.csv). The wall-time measurement
of multiprocessing (parallel_runs) is not an omc result and is not re-run."""
import csv
import sys
from pathlib import Path

HERE = Path(sys.argv[1])  # 作業用のコピーの根（src/ と data/ をコピーした所）
sys.path.insert(0, str(HERE / 'src/Modelica/solver-experiments'))
import refresh_solver_extra_b as b  # noqa: E402

version, rows = b.omc_runs()
b.OUT.mkdir(parents=True, exist_ok=True)
with (b.OUT / 'omc_stiff.csv').open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(b.COLUMNS)
    w.writerows([r[c] for c in b.COLUMNS] for r in rows)
print('wrote', b.OUT / 'omc_stiff.csv', version)
