#!/usr/bin/env python3
"""手元の omc で教材の 8 つの model を実行し、結果の CSV を data/modelica-results/ に書き直す（S112）。

使い方（リポジトリ直下）: python3 src/Modelica/refresh_modelica_results.py
- omc を呼ぶのはこのスクリプトだけ。図（src/Python/figures/fig_modelica_results.py）はここで書いた CSV から作り、omc を要らない
- 条件は src/Modelica/verify.mos と同じ（MSL 4.1.0、checkModel と simulate、出力は 500 区間の csv）
- 先に verify_results.check（CI の照合）を同じ結果に当て、落ちたら何も書かない
- 書くもの: <Model>.csv（時刻と図に使う列だけ。omc の文字列のまま）、counts.csv（checkModel の式と変数の数）、provenance.json（omc の版・MSL の版・実行日）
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src/Modelica'))
import verify_results  # noqa: E402

OUT = ROOT / 'data/modelica-results'
MSL = '4.1.0'
# (model, stopTime [s], 書き出す列)。stopTime は verify.mos と同じ
MODELS = (
    ('RC', 5, ('time', 'v')),
    ('SpringMass', 20, ('time', 'x', 'v')),
    ('HeatCapacity', 600, ('time', 'T')),
    ('RoomControl', 86400, ('time', 'T', 'heater')),
    ('FluidCircuit', 10, ('time', 'pipe.port_a.m_flow')),
    ('RCComponents', 5, ('time', 'capacitor.v')),
    ('SpringMassComponents', 20, ('time', 'mass.s')),
    ('HeatCapacityComponents', 600, ('time', 'capacity.T')),
)


def mos_text(folder):
    package = ROOT / 'src/Modelica/ModelicaLearningJP/package.mo'
    lines = [f'loadModel(Modelica, {{"{MSL}"}}); getErrorString();',
             f'loadFile("{package}"); getErrorString();',
             f'cd("{folder}");']
    lines += [f'checkModel(ModelicaLearningJP.{m}); getErrorString();' for m, _, _ in MODELS]
    lines += [f'simulate(ModelicaLearningJP.{m}, stopTime={t}, outputFormat="csv", fileNamePrefix="{m}"); getErrorString();'
              for m, t, _ in MODELS]
    return '\n'.join(lines) + '\n'


def main():
    omc = shutil.which('omc')
    if omc is None:
        print('omc not found', file=sys.stderr)
        return 1
    version = subprocess.run([omc, '--version'], capture_output=True, text=True, check=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        mos = Path(tmp) / 'run.mos'
        mos.write_text(mos_text(tmp), encoding='utf-8')
        done = subprocess.run([omc, str(mos)], cwd=tmp, capture_output=True, text=True, timeout=1800)
        log = done.stdout + done.stderr
        problems = verify_results.check(log, tmp)
        if problems or done.returncode != 0:
            print('FAIL:', *problems, sep='\n  ', file=sys.stderr)
            return 1
        counts = {m: (int(a), int(b)) for m, a, b in re.findall(
            r'Class ModelicaLearningJP\.(\w+) has (\d+) equation\(s\) and (\d+) variable\(s\)', log)}
        OUT.mkdir(parents=True, exist_ok=True)
        for model, _, columns in MODELS:
            with (Path(tmp) / f'{model}_res.csv').open(newline='') as f:
                rows = list(csv.DictReader(f))
            with (OUT / f'{model}.csv').open('w', newline='') as f:
                w = csv.writer(f, lineterminator='\n')
                w.writerow(columns)
                w.writerows([r[c] for c in columns] for r in rows)
        with (OUT / 'counts.csv').open('w', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(('model', 'equations', 'variables'))
            w.writerows((m, *counts[m]) for m, _, _ in MODELS)
        (OUT / 'provenance.json').write_text(json.dumps(
            {'omc': version, 'msl': MSL, 'date': datetime.date.today().isoformat(),
             'models': {m: {'stop_time_s': t, 'columns': list(c)} for m, t, c in MODELS}},
            indent=2) + '\n', encoding='utf-8')
    print(f'wrote {len(MODELS)} model CSVs, counts.csv and provenance.json to data/modelica-results ({version}, MSL {MSL})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
