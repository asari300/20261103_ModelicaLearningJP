#!/usr/bin/env python3
"""手元の omc 1.27.2 で初期化の小さなモデルを動かし、data/solver-extra-a/omc_init.csv と provenance.json を書き直す（S156、L1-9）。

S164: Heater の非線形系を LOG_NLS・LOG_NLS_V つきで動かし、最初のソルバー・反復回数・Hybrd への切替を omc_init_nls.csv に書く（L1-9 の「ホモトピーなしで解けた」理由の確認）。

使い方（リポジトリ直下）: python3 src/Modelica/solver-experiments/refresh_solver_extra_a.py
- omc を呼ぶのはこのスクリプトだけ。試験と図のモジュール（fig_solver_extra_a.py）は書いた CSV を読むだけで、omc を要らない
- モデルは InitExperiments.mo。作業用のビルド物は一時フォルダに置き、コミットしない
- 実行時間は CSV に入れない。初期化の成否と、時刻 0 の値と、omc の警告・エラーの種類を入れる
"""
import csv
import datetime
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/solver-extra-a'
MODEL_FILE = ROOT / 'src/Modelica/solver-experiments/InitExperiments.mo'
MODELS = ('Steady', 'NoInit', 'Over', 'Under', 'Heater', 'Dae')
HEATER_STARTS = ('-30', '0', '30')
HEATER_FLAGS = ('', '-nls=newton', '-nls=hybrid', '-nls=homotopy')
NLS_COLUMNS = ('flags', 'override', 'first_solver', 'iterations', 'function_evaluations', 'fell_back_to_hybrd', 'initialized')
COLUMNS = ('model', 'flags', 'override', 'build_warnings', 'initialized', 'init_message', 'time0')
WARNINGS = (('not fully specified', 'not_fully_specified'), ('over specified', 'over_specified'),
            ('not evaluable parameters/start values', 'not_evaluable_start'))


def omc(mos, cwd):
    done = subprocess.run(['omc', str(mos)], cwd=cwd, capture_output=True, text=True, timeout=1800)
    return done.stdout + done.stderr


def main():
    if not shutil.which('omc'):
        raise SystemExit('omc is not installed')
    version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    rows, nls_rows = [], []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        lines = [f'loadFile("{MODEL_FILE}"); getErrorString();', f'cd("{folder}");']
        marks = []
        for m in MODELS:
            lines.append(f'"BEGIN {m}";')
            lines.append(f'buildModel(InitExperiments.{m}, stopTime=1, numberOfIntervals=10, outputFormat="csv"); getErrorString();')
        (folder / 'build.mos').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        log = omc(folder / 'build.mos', folder)
        parts = re.split(r'"BEGIN (\w+)"', log)
        warnings = {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}
        for m in MODELS:
            if not (folder / f'InitExperiments.{m}').is_file():
                raise SystemExit(f'build failed: {m}\n{log[-1500:]}')
        cases = [(m, [], '') for m in ('Steady', 'NoInit', 'Over', 'Under', 'Dae')]
        cases += [('Heater', [f] if f else [], f'T0={t}') for f in HEATER_FLAGS for t in HEATER_STARTS]
        for model, flags, override in cases:
            result = folder / 'r.csv'
            result.unlink(missing_ok=True)
            cmd = [str(folder / f'InitExperiments.{model}'), *flags, '-r=' + str(result), '-outputFormat=csv', '-lv=LOG_INIT']
            if override:
                cmd.append(f'-override={override}')
            done = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, timeout=300)
            text = done.stdout + done.stderr
            data = list(csv.DictReader(result.open())) if result.is_file() else []
            ok = bool(data) and 'The simulation finished successfully' in text
            if 'inconsistent due to the following equation' in text:
                message = 'inconsistent'
            elif 'without homotopy method' in text:
                message = 'without_homotopy'
            elif 'with homotopy' in text:
                message = 'with_homotopy'
            else:
                message = 'other'
            t0 = ';'.join(f'{k}={float(v):.6g}' for k, v in data[0].items() if k != 'time') if data else ''
            warns = ';'.join(label for pat, label in WARNINGS if pat in warnings[model])
            rows.append({'model': model, 'flags': ' '.join(flags), 'override': override, 'build_warnings': warns,
                         'initialized': 'yes' if ok else 'no', 'init_message': message, 'time0': t0})
            print(model, flags, override, warns, ok, message, t0)
            if model == 'Heater':
                done = subprocess.run([*cmd[:-1], '-lv=LOG_INIT,LOG_NLS,LOG_NLS_V', cmd[-1]], cwd=folder, capture_output=True, text=True, timeout=300)
                text = done.stdout + done.stderr
                first = re.search(r'Start solving Non-Linear System \d+ \(size \d+\) at time 0 with (.+?) Solver', text)
                iters = re.search(r'number of iterations\s*:\s*(\d+)', text)
                evals = re.search(r'number of function evaluations\s*:\s*(\d+)', text)
                nls_rows.append({'flags': ' '.join(flags), 'override': override, 'first_solver': first.group(1) if first else '',
                                 'iterations': iters.group(1) if iters else '', 'function_evaluations': evals.group(1) if evals else '',
                                 'fell_back_to_hybrd': 'yes' if 'with Hybrd Solver' in text and first and first.group(1) != 'Hybrd' else 'no',
                                 'initialized': 'yes' if 'The simulation finished successfully' in text else 'no'})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'omc_init_nls.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(NLS_COLUMNS)
        w.writerows([r[c] for c in NLS_COLUMNS] for r in nls_rows)
    with (OUT / 'omc_init.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLUMNS)
        w.writerows([r[c] for c in COLUMNS] for r in rows)
    (OUT / 'provenance.json').write_text(json.dumps({
        'omc': version, 'date': datetime.date.today().isoformat(), 'command': 'python3 src/Modelica/solver-experiments/refresh_solver_extra_a.py',
        'models': 'src/Modelica/solver-experiments/InitExperiments.mo', 'flags': '-lv=LOG_INIT (omc_init_nls.csv: LOG_INIT,LOG_NLS,LOG_NLS_V), and -nls= / -override= as in the csv',
        'timing': 'wall times are not stored'}, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    sys.exit(main())
