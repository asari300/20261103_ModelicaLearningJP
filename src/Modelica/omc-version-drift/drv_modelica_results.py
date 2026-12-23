"""Scratch driver (S196): refresh_modelica_results.main() in the work copy, with
 - the CI check non-fatal (its problems are printed), and
 - the checkModel counts read from the 1.28 message ("globally balanced with N equation(s) and variable(s)").
Same omc commands as the original (r.mos_text). The omc log is kept in o_rmr/omc.log."""
import csv
import json
import re
import shutil
import subprocess
import sys
import datetime
from pathlib import Path

SP = Path(sys.argv[1])  # 作業用のコピーの根
sys.path.insert(0, str(SP / 'src/Modelica'))
import verify_results
import refresh_modelica_results as r

work = Path(sys.argv[2])  # omc の一時フォルダ（空にして使う）
shutil.rmtree(work, ignore_errors=True)
work.mkdir()
version = subprocess.run(['omc', '--version'], capture_output=True, text=True, check=True).stdout.strip()
mos = work / 'run.mos'
mos.write_text(r.mos_text(str(work)), encoding='utf-8')
done = subprocess.run(['omc', str(mos)], cwd=work, capture_output=True, text=True, timeout=1800)
log = done.stdout + done.stderr
(work / 'omc.log').write_text(log, encoding='utf-8')
problems = verify_results.check(log, str(work))
print('CI-CHECK PROBLEMS:', problems)
old = re.findall(r'Class ModelicaLearningJP\.(\w+) has (\d+) equation\(s\) and (\d+) variable\(s\)', log)
new = re.findall(r'Check of ModelicaLearningJP\.(\w+) completed successfully\.\s+The model is globally balanced with (\d+) equation\(s\) and variable\(s\)', log)
print('old-format matches', len(old), 'new-format matches', len(new))
counts = {m: (int(a), int(a)) for m, a in new}
r.OUT.mkdir(parents=True, exist_ok=True)
for model, _, columns in r.MODELS:
    with (work / f'{model}_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    with (r.OUT / f'{model}.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([x[c] for c in columns] for x in rows)
with (r.OUT / 'counts.csv').open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(('model', 'equations', 'variables'))
    w.writerows((m, *counts[m]) for m, _, _ in r.MODELS)
(r.OUT / 'provenance.json').write_text(json.dumps({'omc': version, 'msl': r.MSL, 'date': datetime.date.today().isoformat()}, indent=2) + '\n')
print('done', version)
