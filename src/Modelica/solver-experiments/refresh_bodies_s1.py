#!/usr/bin/env python3
"""手元の omc で L1-9 の「初期条件は多いほど安全」の対照を動かし、data/deep-dive-bodies-2026-12-s1/omc_over.csv に書く（S201）。

使い方（リポジトリ直下）: python3 src/Modelica/solver-experiments/refresh_bodies_s1.py
- omc を呼ぶのはこのスクリプトだけ。試験は書いた CSV を読むだけ。作業物は一時フォルダに置き、終わったら消す
- 版は CSV の列に書く。教材と CI の 1.27.2 ではなく、手元の版（1.28.0-dev.beta.2）の記録
"""
import csv
import json
import re
import subprocess
import sys
import tempfile
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/deep-dive-bodies-2026-12-s1'
MODELS = ('Over', 'OverConsistent', 'OverTwice')


def main():
    version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        lines = [f'loadFile("{OUT / "OverCheck.mo"}"); getErrorString();', f'cd("{folder}");']
        for m in MODELS:
            lines += [f'"BEGIN {m}";', f'buildModel(OverCheck.{m}, stopTime=1, numberOfIntervals=10, outputFormat="csv"); getErrorString();']
        (folder / 'b.mos').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        log = subprocess.run(['omc', str(folder / 'b.mos')], cwd=folder, capture_output=True, text=True, timeout=1800)
        parts = re.split(r'"BEGIN (\w+)"', log.stdout + log.stderr)
        warn = {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}
        rows = []
        for m in MODELS:
            result = folder / 'r.csv'
            result.unlink(missing_ok=True)
            done = subprocess.run([str(folder / f'OverCheck.{m}'), '-r=' + str(result), '-outputFormat=csv', '-lv=LOG_INIT'],
                                  cwd=folder, capture_output=True, text=True, timeout=300)
            text = done.stdout + done.stderr
            data = list(csv.DictReader(result.open())) if result.is_file() else []
            ok = bool(data) and 'The simulation finished successfully' in text
            rows.append({'model': m, 'omc': version,
                         'over_specified_warning': 'yes' if 'over specified' in warn[m] else 'no',
                         'initialized': 'yes' if ok else 'no',
                         'inconsistent_message': 'yes' if 'inconsistent due to the following equation' in text else 'no',
                         'y_at_0': f'{float(data[0]["y"]):.6g}' if data else ''})
            print(rows[-1])
    OUT.mkdir(parents=True, exist_ok=True)
    cols = ('model', 'omc', 'over_specified_warning', 'initialized', 'inconsistent_message', 'y_at_0')
    with (OUT / 'omc_over.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(cols)
        w.writerows([r[c] for c in cols] for r in rows)


if __name__ == '__main__':
    sys.exit(main())
