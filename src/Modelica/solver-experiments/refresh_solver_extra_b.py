#!/usr/bin/env python3
"""Records two things on the local machine for the S159 pages and writes data/solver-extra-b/{omc_stiff.csv,parallel_measured.json,provenance.json}.

Usage (repository root): python3 src/Modelica/solver-experiments/refresh_solver_extra_b.py
- omc_stiff.csv (L2-11): the heat chain of StiffExperiments.mo simulated by OpenModelica 1.27.2 with several solvers (tolerance 1e-6, 50 output intervals);
  the counts are those of -lv=LOG_STATS.  Wall times are not stored.
- parallel_measured.json (L3-11): ONE wall-time measurement of an ensemble (16 independent runs of the heat chain by RK4) with 1, 2 and 4 processes of
  multiprocessing (best of 3).  The times depend on the machine and are a record, not a result: no test compares them with a number.
- Only this script calls omc and measures time.  The tests and the figure module read the files.  Check the CPU (idle >= 40 %, available memory >= 1500 MB)
  before running; at most 4 processes are started.
"""
import csv
import datetime
import json
import multiprocessing
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/solver-extra-b'
MODEL_FILE = ROOT / 'src/Modelica/solver-experiments/StiffExperiments.mo'
sys.path.insert(0, str(ROOT / 'src/Python/solvers'))
CASES = (('dassl', ''), ('cvode', ''), ('gbode', 'impl_euler'), ('gbode', 'sdirk2'), ('gbode', 'esdirk4'), ('gbode', 'radauIIA2'), ('gbode', 'radauIIA3'))
COLUMNS = ('solver', 'gbm', 'steps', 'f_calls', 'jacobian_evals', 'error_test_failures', 'u5_end')
ENSEMBLE, WORKERS = 16, (1, 2, 4)


def omc_runs():
    if not shutil.which('omc'):
        raise SystemExit('omc is not installed')
    version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / 'b.mos').write_text(f'loadFile("{MODEL_FILE}"); getErrorString();\ncd("{folder}");\n'
                                      'buildModel(StiffExperiments.Chain, stopTime=0.5, numberOfIntervals=50, tolerance=1e-6, outputFormat="csv"); getErrorString();\n', encoding='utf-8')
        subprocess.run(['omc', str(folder / 'b.mos')], cwd=folder, capture_output=True, text=True, timeout=1800)
        exe = folder / 'StiffExperiments.Chain'
        if not exe.is_file():
            raise SystemExit('build failed')
        for solver, gbm in CASES:
            result = folder / 'r.csv'
            result.unlink(missing_ok=True)
            cmd = [str(exe), f'-s={solver}'] + ([f'-gbm={gbm}'] if gbm else []) + ['-lv=LOG_STATS', f'-r={result}', '-outputFormat=csv']
            done = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, timeout=300)
            text = done.stdout + done.stderr
            if 'The simulation finished successfully' not in text:
                raise SystemExit(f'run failed: {cmd}\n{text[-800:]}')
            block = text[text.index(f'solver: {solver}'):]
            pick = lambda pat: int(re.search(r'(\d+) ' + pat, block).group(1))
            last = list(csv.DictReader(result.open()))[-1]
            rows.append({'solver': solver, 'gbm': gbm, 'steps': pick('steps taken'), 'f_calls': pick('calls of functionODE'), 'jacobian_evals': pick('evaluations of jacobian'),
                         'error_test_failures': pick('error test failures'), 'u5_end': f"{float(last['u[5]']):.9g}"})
            print(rows[-1])
    return version, rows


def one_run(kappa):
    import stiff_rri
    return stiff_rri.rk4_reference(kappa=kappa, h=1e-4)[4]


def parallel_runs():
    kappas = [20.0 + 5 * i for i in range(ENSEMBLE)]
    out = {}
    for p in WORKERS:
        best = None
        for _ in range(3):
            t0 = time.perf_counter()
            if p == 1:
                res = [one_run(k) for k in kappas]
            else:
                with multiprocessing.Pool(p) as pool:
                    res = pool.map(one_run, kappas)
            dt = time.perf_counter() - t0
            best = dt if best is None else min(best, dt)
        out[str(p)] = round(best, 3)
        print('processes', p, 'best of 3', out[str(p)], 's', res[0])
    return out


def main():
    version, rows = omc_runs()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'omc_stiff.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLUMNS)
        w.writerows([r[c] for c in COLUMNS] for r in rows)
    times = parallel_runs()
    (OUT / 'parallel_measured.json').write_text(json.dumps({
        'what': f'{ENSEMBLE} independent RK4 runs of the heat chain (n=10, h=1e-4, t_end=0.5, kappa 20..95), best of 3, wall time in seconds, by number of processes',
        'seconds': times, 'speedup': {k: round(times['1'] / v, 2) for k, v in times.items()},
        'python': platform.python_version(), 'cpu_count': os.cpu_count(), 'date': datetime.date.today().isoformat(),
        'note': 'a record of one machine, not a result: nothing compares these numbers'}, indent=2) + '\n', encoding='utf-8')
    (OUT / 'provenance.json').write_text(json.dumps({
        'omc': version, 'date': datetime.date.today().isoformat(), 'command': 'python3 src/Modelica/solver-experiments/refresh_solver_extra_b.py',
        'models': 'src/Modelica/solver-experiments/StiffExperiments.mo', 'flags': '-s=<solver> -gbm=<method> -lv=LOG_STATS, tolerance 1e-6',
        'timing': 'omc wall times are not stored; parallel_measured.json is a one-time wall-time record'}, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    sys.exit(main())
