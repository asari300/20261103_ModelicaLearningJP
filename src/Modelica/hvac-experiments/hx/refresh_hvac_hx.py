#!/usr/bin/env python3
"""Run HxPartLoad.Hx (Buildings.Fluid.HeatExchangers.DryCoilEffectivenessNTU at part load) in the local omc and write
data/hvac-hx-omc/ (part_load.csv, provenance.json, omc_messages.txt)  (S217, hvac deep dive L2-2).

    .venv/bin/python src/Modelica/hvac-experiments/hx/refresh_hvac_hx.py

- Standard library only.  The omc run happens in a temporary folder that is removed at the end.  One omc process.
- Waits for idle CPU >= 40 % and MemAvailable >= 2000 MB (up to 15 x 60 s) and stops ("not run (CPU / memory)") otherwise.
- The figure module (src/Python/figures/fig_hvac_hx.py) only reads the CSV; it never calls omc.
- Which omc and which Buildings is written into provenance.json.  The local omc may differ from the CI one (1.27.2).
"""
import csv
import datetime
import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'data/hvac-hx-omc'
MODEL = Path(__file__).resolve().parent / 'HxPartLoad.mo.txt'
CASES = ('a_dep', 'a_const', 'b_dep', 'b_const')
FIELDS = ('Q_w', 'eps', 'UA', 'm_w')
STEP, STOP = 50, 900


def idle_and_available():
    def read():
        f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
        return f[3] + f[4], sum(f)
    i0, t0 = read()
    time.sleep(1.0)
    i1, t1 = read()
    mem = next(int(l.split()[1]) // 1024 for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:'))
    return 100.0 * (i1 - i0) / max(1, t1 - t0), mem


def guard():
    for attempt in range(15):
        idle, mem = idle_and_available()
        if idle >= 40.0 and mem >= 2000:
            return idle, mem
        print(f'waiting (idle {idle:.0f} %, available {mem} MB), attempt {attempt + 1}/15', flush=True)
        time.sleep(60)
    raise SystemExit('not run (CPU / memory)')


def main():
    omc = shutil.which('omc')
    if not omc:
        raise SystemExit('omc not found')
    version = subprocess.run([omc, '--version'], capture_output=True, text=True).stdout.strip()
    guard()
    with tempfile.TemporaryDirectory(prefix='hvachx-') as tmp:
        folder = Path(tmp)
        shutil.copyfile(MODEL, folder / 'HxPartLoad.mo')
        flt = '|'.join(f'{c}[.]({"|".join(FIELDS)})' for c in CASES)
        mos = folder / 'run.mos'
        mos.write_text('\n'.join([
            'loadModel(Modelica, {"4.1.0"}); getErrorString();',
            'loadModel(Buildings, {"12.1.2"}); getErrorString();',
            'loadFile("HxPartLoad.mo"); getErrorString();',
            f'simulate(HxPartLoad.Hx, stopTime={STOP}, numberOfIntervals={STOP // STEP}, tolerance=1e-6, outputFormat="csv", variableFilter="^({flt})$"); getErrorString();',
            'getVersion(Buildings);', 'getVersion(Modelica);', '']), encoding='utf-8')
        done = subprocess.run([omc, str(mos)], cwd=folder, capture_output=True, text=True, timeout=1800)
        log = done.stdout + done.stderr
        result = folder / 'HxPartLoad.Hx_res.csv'
        if not result.is_file():
            raise SystemExit('no result file\n' + log[-3000:])
        with result.open(newline='') as f:
            rows = []
            for r in csv.DictReader(f):
                if not rows or r['time'] != rows[-1]['time']:     # the ramp ends at 900 s: omc writes that time twice
                    rows.append(r)
    versions = re.findall(r'^"([0-9][^"]*)"$', log, re.M)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'part_load.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('case', 't_s', 'm_w_kg_per_s', 'q_w', 'eps', 'ua_w_per_k'))
        for case in CASES:
            for r in rows:
                w.writerow((case, f'{float(r["time"]):g}', repr(float(r[f'{case}.m_w'])), repr(float(r[f'{case}.Q_w'])),
                            repr(float(r[f'{case}.eps'])), repr(float(r[f'{case}.UA']))))
    messages = [re.sub(r'^\[[^\]]*\] ', '', l) for l in log.splitlines() if 'Warning' in l or 'Error' in l or 'Notification' in l]
    (OUT / 'omc_messages.txt').write_text('\n'.join(messages) + '\n', encoding='utf-8')
    prov = {
        'date': datetime.date.today().isoformat(), 'omc': version, 'buildings': versions[0] if versions else 'see log',
        'modelica': versions[1] if len(versions) > 1 else 'see log', 'model': 'src/Modelica/hvac-experiments/hx/HxPartLoad.mo.txt (HxPartLoad.Hx)',
        'command': '.venv/bin/python src/Modelica/hvac-experiments/hx/refresh_hvac_hx.py',
        'settings': f'stopTime={STOP}, numberOfIntervals={STOP // STEP}, tolerance=1e-6, default solver, one omc process',
        'rows': len(rows), 'not_run_in': 'omc 1.27.2 (the CI version)', 'where': 'local machine, not CI'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(prov, indent=2))
    print(f'omc messages: {len(messages)}')


if __name__ == '__main__':
    main()
