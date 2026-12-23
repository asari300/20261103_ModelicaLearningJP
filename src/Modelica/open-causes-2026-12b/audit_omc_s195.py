#!/usr/bin/env python3
"""手元の omc で、S194 の `-ls` の結論（モデルの代数方程式の線形系にだけ働く）を別の ODE ソルバーと対照で確かめ直す（S195）。

使い方（リポジトリ直下）: .venv/bin/python src/Modelica/open-causes-2026-12b/audit_omc_s195.py
- S194 の refresh_open_causes_2026_12b.py の build・run をそのまま使い、結果は data/open-causes-2026-12b-audit/ls_other_solvers.csv と gbm_default.csv に書く
- 対照: `-idaLS=spgmr` は ODE ソルバー自身の線形解法を変える旗。これで歩数が変わるのに `-ls` では変わらなければ、`-ls` は ODE のヤコビアンの解法に届いていない
- omc は 1 つずつ順に動かす。作業用のビルド物は一時フォルダに置き、終わりに消す
"""
import csv
import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/open-causes-2026-12b-audit'
spec = importlib.util.spec_from_file_location('refresh', Path(__file__).resolve().parent / 'refresh_open_causes_2026_12b.py')
refresh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(refresh)

COLS = {'OpenCauses.LinLoop': ('x',), 'OpenCauses.ChainOde': ('u[1]', 'u[100]', 'u[200]')}
FLAGS = (('-ls=lapack',), ('-ls=totalpivot',), ('-ls=lis', '-lssMinSize=10'), ('-idaLS=klu',), ('-idaLS=dense',), ('-idaLS=spgmr',))


def write(name, columns, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([r.get(c, '') for c in columns] for r in rows)


def stats(log):
    return (refresh.stat(log, r'(\d+) steps taken'), refresh.stat(log, r'(\d+) calls of functionODE'), refresh.stat(log, r'(\d+) evaluations of jacobian'))


def main():
    version = refresh.omc_version()
    rows, gbm = [], []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        models = list(COLS)
        refresh.build(folder, models + ['OpenCauses.LotkaVolterra'], {**{m: 1.0 for m in models}, 'OpenCauses.LotkaVolterra': 20.0}, intervals=50, tolerance=1e-8)
        for model in models:
            for solver in ('ida', 'cvode'):
                _, log, ref = refresh.run(folder, model, [f'-s={solver}'], 'ref')
                for flags in FLAGS:
                    ok, log, res = refresh.run(folder, model, [f'-s={solver}', *flags], 'r')
                    s = stats(log)
                    rows.append({'omc': version, 'model': model, 'solver': solver, 'flags': ' '.join(flags), 'completed': 'yes' if ok else 'no', 'steps': s[0], 'f_calls': s[1], 'jac_calls': s[2],
                                 'max_diff_from_default': f'{refresh.max_diff(res, ref, COLS[model]):.3e}' if ok else ''})
                    print(rows[-1], flush=True)
        for flags in (['-s=gbode'], ['-s=gbode', '-gbm=esdirk4'], ['-s=gbode', '-gbm=radauIIA3']):
            ok, log, _ = refresh.run(folder, 'OpenCauses.LotkaVolterra', flags, 'g', lv='LOG_SOLVER,LOG_STATS')
            names = sorted(set(re.findall(r'(?i)(esdirk4|radauIIA3)', log)))
            s = stats(log)
            gbm.append({'omc': version, 'flags': ' '.join(flags), 'completed': 'yes' if ok else 'no', 'method_names_in_solver_log': ' '.join(names), 'steps': s[0], 'f_calls': s[1]})
            print(gbm[-1], flush=True)
        done = subprocess.run([str(folder / 'OpenCauses.ChainOde'), '-help'], capture_output=True, text=True, cwd=folder)
        gbm.append({'omc': version, 'flags': '-help (is -jacobianThreads listed?)', 'completed': 'yes', 'method_names_in_solver_log': 'listed' if 'jacobianThreads' in done.stdout + done.stderr else 'not listed'})
    write('ls_other_solvers.csv', ('omc', 'model', 'solver', 'flags', 'completed', 'steps', 'f_calls', 'jac_calls', 'max_diff_from_default'), rows)
    write('gbm_default.csv', ('omc', 'flags', 'completed', 'method_names_in_solver_log', 'steps', 'f_calls'), gbm)
    return 0


if __name__ == '__main__':
    sys.exit(main())
