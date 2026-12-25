#!/usr/bin/env python3
"""手元の omc で Modelica.Media.Air.MoistAir（MSL 4.1.0）の関数を実行し、結果の表を data/hvac-psychro-omc/ に書き直す（S216、L3-1）。

使い方（リポジトリ直下、omc が PATH にあること）: .venv/bin/python src/Modelica/hvac-experiments/psychro/refresh_psychro_omc.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_hvac_psychro.py）は書いた CSV を読むだけで、omc を呼ばない
- モデルは一時フォルダで simulate し、書き終えたら一時フォルダを消す。コミットするのは data/hvac-psychro-omc/ の CSV・messages.txt・provenance.json
- omc の版と MSL の版は omc に尋ねて provenance.json に書く（教材と CI の固定は 1.27.2。手元はそれより新しい開発版のことがある）
"""
import csv
import datetime
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / 'src/Modelica/hvac-experiments/psychro/PsychroProbe.mo'
OUT = ROOT / 'data/hvac-psychro-omc'
MODELS = ('SweepT', 'SweepPhi', 'SweepP', 'BasePoint', 'WrongX')


def omc_text(omc, mos, cwd):
    done = subprocess.run([omc, str(mos)], cwd=cwd, capture_output=True, text=True, timeout=1200)
    return done.stdout + done.stderr


def read_result(path):
    with Path(path).open(newline='') as f:
        rows = list(csv.reader(f))
    names = rows[0]
    return names, [[float(v) for v in r] for r in rows[1:]]


def main():
    omc = shutil.which('omc')
    if not omc:
        raise SystemExit('omc is not on the PATH')
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix='psychro-omc-'))
    try:
        lines = ['loadModel(Modelica, {"4.1.0"}); getErrorString();', f'loadFile("{SRC}"); getErrorString();', f'cd("{tmp}");',
                 'print("OMC_VERSION " + getVersion() + "\\n");', 'print("MSL_VERSION " + getVersion(Modelica) + "\\n");']
        for m in MODELS:
            lines.append(f'print("--- {m}\\n"); res := simulate(PsychroProbe.{m}, outputFormat="csv", fileNamePrefix="{m}"); print(res.resultFile + "\\n"); print(getErrorString());')
        mos = tmp / 'run.mos'
        mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        log = omc_text(omc, mos, tmp)
        (OUT / 'messages.txt').write_text(log, encoding='utf-8')
        version = next(l.split(' ', 1)[1] for l in log.splitlines() if l.startswith('OMC_VERSION '))
        msl = next(l.split(' ', 1)[1] for l in log.splitlines() if l.startswith('MSL_VERSION '))
        for m in MODELS:
            path = tmp / f'{m}_res.csv'
            if not path.is_file():
                raise SystemExit(f'no result for {m}\n{log[-3000:]}')
            names, rows = read_result(path)
            with (OUT / f'{m}.csv').open('w', newline='') as f:
                w = csv.writer(f, lineterminator='\n')
                w.writerow(names)
                for r in rows:
                    w.writerow([f'{v:.12g}' for v in r])
        prov = {'omc': version, 'msl': msl, 'date': datetime.date.today().isoformat(), 'command': '.venv/bin/python src/Modelica/hvac-experiments/psychro/refresh_psychro_omc.py',
                'models': {m: f'PsychroProbe.{m}' for m in MODELS}, 'ci_version_not_run': '1.27.2 (not run)', 'note': 'local run, not CI'}
        (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print(json.dumps(prov, indent=2, ensure_ascii=False))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
