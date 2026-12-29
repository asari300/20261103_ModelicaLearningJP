#!/usr/bin/env python3
"""S290 audit, omc run B (L3-3): ONE omc process simulates the three probe models in ext/ (ExtAuditA, ExtAuditB, ExtAuditSilent) with csv output.

usage: omc_probes_b.py <work folder inside the repository>.  Leaves <work>/b.log (omc output with the messages of each simulate), <work>/<model>_res.csv and the files omc generated
(`<model>_functions.h` and `<model>_includes.h` are what the audit reads about the prototypes).
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODELS = {'ExtAuditA': (20000, 20), 'ExtAuditB': (20, 4), 'ExtAuditSilent': (20, 20)}


def build_mos(work):
    L = [f'cd("{work}");']
    for m in MODELS:
        L.append(f'loadFile("{HERE}/ext/{m}.mo");')
    L.append('getErrorString();')
    for m, (stop, n) in MODELS.items():
        L += [f'print("@@CASE {m} " + checkModel({m}) + "\\n");', 'print("@@CHECKERR " + getErrorString() + "\\n");',
              f'r_{m} := simulate({m}, startTime=0, stopTime={stop}, numberOfIntervals={n}, tolerance=1e-10, method="dassl", outputFormat="csv", fileNamePrefix="{m}", simflags="-lv=LOG_STATS");',
              f'print("@@SIM {m} " + r_{m}.resultFile + "\\n@@MESSAGES\\n" + r_{m}.messages + "\\n@@END\\n");', 'print("@@SIMERR " + getErrorString() + "\\n");']
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    work = Path(sys.argv[1]).resolve()
    assert str(work).startswith(str(ROOT)), 'the work folder must be inside the repository'
    work.mkdir(parents=True, exist_ok=True)
    ver = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    (work / 'b.mos').write_text(build_mos(work), encoding='utf-8')
    with (work / 'b.log').open('w', encoding='utf-8') as log:
        log.write(f'omc {ver}\n')
        log.flush()
        subprocess.run(['omc', 'b.mos'], cwd=work, stdout=log, stderr=subprocess.STDOUT, check=False, timeout=900)
    print('done', ver)
