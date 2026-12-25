#!/usr/bin/env python3
"""手元の omc で Buildings の蓄熱槽（Stratified・StratifiedEnhanced）を実行し、結果の表を data/hvac-storage-omc/ に書き直す（S230、hvac L2-11・L3-5）。

使い方（リポジトリ直下）: python3 src/Modelica/hvac-experiments/storage/refresh_hvac_storage.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_hvac_storage.py）は書いた CSV から作り、omc を要らない
- 実行の前に idle CPU 40 % 以上・利用可能メモリ 2000 MB 以上・ほかの omc が居ないことを待つ（60 秒おき、最大 15 回。満たさなければ実行しない）
- 一時フォルダで buildModel し、終わったら消す
- 実行する例: 自作の StorageExperiments（Buildings 12.1.2。Modelica は 4.1.0。Buildings 12.1.2 の uses が 4.1.0 で、getVersion の答えを provenance.json に書く。S236）
  放熱（Case10・Case20・Case40・Enh10・Enh20。60 度の槽の下に 20 度の水を 0.25 kg/s、5400 s）、待機（Case10、流量 0、86400 s）、
  逆転（Case20、下半分が 60 度・上半分が 20 度、流量 0、7200 s、tau = 1 s と 60 s）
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
OUT = ROOT / 'data/hvac-storage-omc'
MO = ROOT / 'src/Modelica/hvac-experiments/storage/StorageExperiments.mo'
SE = 'StorageExperiments.'
FILTER = r'time|tan\.vol\[.*\]\.T|tan\.Ql_flow'
# (tag, class, number of layers, stopTime, number of intervals, sample every k-th row, runtime overrides)
CASES = (
    ('discharge_10', 'Case10', 10, 5400, 540, 10, ''),
    ('discharge_20', 'Case20', 20, 5400, 540, 10, ''),
    ('discharge_40', 'Case40', 40, 5400, 540, 10, ''),
    ('enhanced_10', 'Enh10', 10, 5400, 540, 10, ''),
    ('enhanced_20', 'Enh20', 20, 5400, 540, 10, ''),
    ('standby_10', 'Case10', 10, 86400, 144, 6, 'm_flow=0'),
    ('inversion_tau1', 'Case20', 20, 7200, 720, 60, 'm_flow=0,TTop=293.15,TBot=333.15,nTop=10,tauB=1'),
    ('inversion_tau60', 'Case20', 20, 7200, 720, 60, 'm_flow=0,TTop=293.15,TBot=333.15,nTop=10,tauB=60'),
)


def idle_and_memory():
    def read():
        f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
        return f[3] + f[4], sum(f)
    i0, t0 = read()
    time.sleep(1.0)
    i1, t1 = read()
    avail = next(int(line.split()[1]) // 1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
    return 100.0 * (i1 - i0) / max(1, t1 - t0), avail


def guard(name):
    for attempt in range(15):
        idle, avail = idle_and_memory()
        busy = subprocess.run(['pgrep', '-x', 'omc'], capture_output=True).returncode == 0   # one omc process on the machine at a time
        if idle >= 40.0 and avail >= 2000 and not busy:
            return
        print(f'{name}: waiting (idle {idle:.0f} %, available {avail} MB), attempt {attempt + 1}/15', flush=True)
        time.sleep(60)
    raise SystemExit(f'{name}: not run (CPU / memory)')


def run(cmd, cwd):
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=1800)
    return done.returncode, done.stdout + done.stderr


def build(tmp, cls, stop, intervals):
    mos = Path(tmp) / 'build.mos'
    mos.write_text('\n'.join([
        'loadModel(Modelica, {"4.1.0"}); getErrorString();',
        'loadModel(Buildings, {"12.1.2"}); getErrorString();',
        'getVersion(Modelica);',
        f'loadFile("{MO}"); getErrorString();',
        f'cd("{tmp}");',
        f'buildModel({SE}{cls}, stopTime={stop}, numberOfIntervals={intervals}, tolerance=1e-8, outputFormat="csv"); getErrorString();',
    ]) + '\n', encoding='utf-8')
    rc, log = run(['omc', str(mos)], tmp)
    if not (Path(tmp) / (SE + cls)).is_file():
        raise SystemExit(f'build failed: {cls}\n{log[-2000:]}')
    return log


def g(x):
    return f'{float(x):.10g}'


def main():
    guard('omc')
    OUT.mkdir(parents=True, exist_ok=True)
    omc_version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix='hvac_storage_'))
    notes = []
    try:
        for tag, cls, n, stop, intervals, every, override in CASES:
            work = tmp / tag
            work.mkdir()
            blog = build(work, cls, stop, intervals)
            versions = re.findall(r'^"([0-9][^"]*)"$', blog, re.M)
            msl = versions[0] if versions else 'see the build log'
            result = work / 'result.csv'
            cmd = [str(work / (SE + cls)), f'-r={result}', '-outputFormat=csv', f'-variableFilter={FILTER}', '-lv=LOG_STATS']
            if override:
                cmd.append(f'-override={override}')
            rc, log = run(cmd, work)
            if rc != 0 or not result.is_file():
                raise SystemExit(f'run failed: {tag}\n{log[-2000:]}')
            with result.open(newline='') as f:
                rows = list(csv.DictReader(f))
            grid = {}
            for r in rows:
                grid.setdefault(round(float(r['time']), 6), r)
            times = sorted(grid)
            step = stop / intervals
            keep = [t for t in times if abs(t / (step * every) - round(t / (step * every))) < 1e-9]
            with (OUT / f'{tag}.csv').open('w', newline='') as f:
                w = csv.writer(f, lineterminator='\n')
                w.writerow(['time_s', 'Ql_flow_W'] + [f'T{i + 1}_K' for i in range(n)])
                for t in keep:
                    r = grid[t]
                    w.writerow([f'{t:g}', g(r['tan.Ql_flow'])] + [g(r[f'tan.vol[{i + 1}].T']) for i in range(n)])
            ok = 'The simulation finished successfully' in log
            found = re.search(r'solver: (\w+)', log)
            solver = found.group(1) if found else 'unknown'
            notes.append(f'{tag}: {SE}{cls} nSeg {n}, stopTime {stop}, {len(rows)} raw rows, {len(keep)} kept, overrides "{override}", finished {ok}')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    prov = {
        'omc': omc_version, 'buildings': '12.1.2', 'modelica': f'{msl} (getVersion(Modelica) after loadModel(Modelica, 4.1.0) and loadModel(Buildings, 12.1.2); the Buildings 12.1.2 package declares uses(Modelica(version="4.1.0")))', 'date': datetime.date.today().isoformat(),
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin) and Buildings v12.1.0 (the version CI pins)',
        'command': 'python3 src/Modelica/hvac-experiments/storage/refresh_hvac_storage.py',
        'model': 'src/Modelica/hvac-experiments/storage/StorageExperiments.mo (tank 1 m3, 1.5 m, insulation 0.1 m of 0.04 W/(m K), ambient 20 degC, Buildings.Media.Water)',
        'solver': f'omc default ({solver}; the LOG_STATS line of the last run), tolerance 1e-8, output interval of the stopTime / number of intervals in the notes',
        'cases': notes,
        'timing': 'wall times are not stored (they change from run to run)',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
