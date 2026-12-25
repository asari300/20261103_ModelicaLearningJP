#!/usr/bin/env python3
"""手元の omc でポンプの例を実行し、結果の表を data/hvac-pumpfan-omc/ に書き直す（S218、hvac L3-2）。

使い方（リポジトリ直下）: python3 src/Modelica/hvac-experiments/pumpfan/refresh_hvac_pumpfan.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_hvac_pumpfan.py）は書いた CSV から作り、omc を要らない
- 実行の前に idle CPU 40 % 以上・利用可能メモリ 2000 MB 以上を待つ（60 秒おき、最大 15 回。満たさなければ実行しない）
- モデルは一時フォルダで buildModel し、実行体を -override で何度も動かす。ビルド物は終わったら消す
- 実行する例: 自作の PumpFanExperiments.PumpPipe・PumpPipePar（MSL 4.1.0）、Modelica.Fluid.Examples.PumpingSystem（MSL 4.1.0）、
  Buildings.Fluid.Movers.Examples.PumpsParallel（Buildings 12.1.2）
"""
import csv
import datetime
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'data/hvac-pumpfan-omc'
MO = ROOT / 'src/Modelica/hvac-experiments/pumpfan/PumpFanExperiments/package.mo'
MSL, BUILDINGS = '4.1.0', '12.1.2'
SPEEDS = (1200, 1080, 960, 840, 720, 600)
HEIGHTS = (0, 5)
PIPE_VARS = ('pump.V_flow', 'pump.m_flow', 'pump.head', 'pump.dp_pump', 'pump.W_total', 'pump.rho', 'pump.eta', 'pump.N')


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
        if idle >= 40.0 and avail >= 2000:
            return
        print(f'{name}: waiting (idle {idle:.0f} %, available {avail} MB), attempt {attempt + 1}/15', flush=True)
        time.sleep(60)
    raise SystemExit(f'{name}: not run (CPU / memory)')


def run(cmd, cwd):
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=1800)
    return done.returncode, done.stdout + done.stderr


def build(tmp, loads, classes):
    lines = [f'loadModel(Modelica, {{"{MSL}"}}); getErrorString();']
    if any(c.startswith('Buildings') for c, _ in classes):
        lines.append(f'loadModel(Buildings, {{"{BUILDINGS}"}}); getErrorString();')
    lines += [f'loadFile("{p}"); getErrorString();' for p in loads]
    lines.append(f'cd("{tmp}");')
    lines += [f'buildModel({c}, stopTime={stop}, outputFormat="csv"); getErrorString();' for c, stop in classes]
    mos = Path(tmp) / 'build.mos'
    mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    rc, log = run(['omc', str(mos)], tmp)
    for c, _ in classes:
        if not (Path(tmp) / c).is_file():
            raise SystemExit(f'build failed: {c}\n{log[-2000:]}')


def run_exe(tmp, cls, flags, tag):
    result = Path(tmp) / f'{tag}.csv'
    result.unlink(missing_ok=True)
    rc, log = run([str(Path(tmp) / cls), *flags, f'-r={result}', '-outputFormat=csv'], tmp)
    if rc != 0 or not result.is_file():
        raise SystemExit(f'run failed: {cls} {flags}\n{log[-2000:]}')
    with result.open(newline='') as f:
        return list(csv.DictReader(f)), log


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([r[c] for c in columns] for r in rows)


def g(x):
    return f'{float(x):.9g}'


def short_messages(tag, log):
    """警告・assertion の要点（1 行）だけを残す。"""
    out = []
    for m in re.finditer(r'\|\s+\|\s+\|\s+\(\((.*?)\), (.*?)\) --> "(.*?)"', log):
        out.append(f'{tag}: {m.group(3)[:160]}')
    for m in re.finditer(r'The initialization finished successfully with (\d+) homotopy steps', log):
        out.append(f'{tag}: initialization finished successfully with {m.group(1)} homotopy steps')
    return out


def main():
    guard('omc')
    OUT.mkdir(parents=True, exist_ok=True)
    omc_version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix='hvac_pumpfan_'))
    messages = []
    try:
        # 1. PumpPipe / PumpPipePar
        build(tmp, [MO], [('PumpFanExperiments.PumpPipe', 1), ('PumpFanExperiments.PumpPipePar', 1)])
        rows = []
        cases = [('PumpFanExperiments.PumpPipe', 1, n, h) for h in HEIGHTS for n in SPEEDS]
        cases += [('PumpFanExperiments.PumpPipePar', 2, 1200, h) for h in HEIGHTS]
        for cls, n_par, n, h in cases:
            data, log = run_exe(tmp, cls, [f'-override=N={n},height={h}'], f'pp_{n_par}_{n}_{h}')
            last = data[-1]
            rows.append({'model': cls.split('.')[-1], 'nPar': n_par, 'N_rpm': n, 'height_m': h,
                         **{v.split('.')[-1]: g(last[v]) for v in PIPE_VARS if v != 'pump.N'}})
            messages += short_messages(f'{cls.split(".")[-1]} N={n} height={h}', log)
        write_csv('pump_pipe.csv', ['model', 'nPar', 'N_rpm', 'height_m', 'V_flow', 'm_flow', 'head', 'dp_pump', 'W_total', 'rho', 'eta'], rows)
        # 2. PumpsParallel and PumpingSystem
        build(tmp, [], [('Buildings.Fluid.Movers.Examples.PumpsParallel', 300), ('Modelica.Fluid.Examples.PumpingSystem', 2000)])
        data, log = run_exe(tmp, 'Buildings.Fluid.Movers.Examples.PumpsParallel', [], 'pumps_parallel')
        messages += short_messages('PumpsParallel', log)
        prow = []
        for label, t in (('both pumps at y=1', 100.0), ('pump 1 stopped (y=0)', 300.0)):
            r = min(data, key=lambda r: abs(float(r['time']) - t))
            prow.append({'state': label, 'time_s': g(r['time']), 'm_flow_1': g(r['floMac1.m_flow']), 'm_flow_2': g(r['floMac2.m_flow']),
                         'm_flow_total': g(r['dpIn.m_flow']), 'dp_1': g(r['floMac1.dpMachine']), 'dp_2': g(r['floMac2.dpMachine']),
                         'V_flow_1': g(r['floMac1.VMachine_flow']), 'P_1': g(r['floMac1.P']), 'P_2': g(r['floMac2.P'])})
        write_csv('pumps_parallel.csv', list(prow[0]), prow)
        data, log = run_exe(tmp, 'Modelica.Fluid.Examples.PumpingSystem', [], 'pumping_system')
        messages += short_messages('PumpingSystem', log)
        on = [r for r in data if float(r['pumps.V_flow']) > 1e-3]
        srow = [{'time_s': g(r['time']), 'V_flow': g(r['pumps.V_flow']), 'N_rpm': g(r['pumps.N']), 'head_m': g(r['pumps.head']),
                 'W_total': g(r['pumps.W_total']), 'rho': g(r['pumps.rho'])} for r in on[::7]]
        write_csv('pumping_system.csv', list(srow[0]), srow)
        total = {'samples': len(data), 'samples_pump_on': len(on)}
        (OUT / 'messages.txt').write_text('\n'.join(sorted(set(messages))) + '\n', encoding='utf-8')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    prov = {
        'omc': omc_version, 'msl': MSL, 'buildings': BUILDINGS, 'date': datetime.date.today().isoformat(),
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin)',
        'command': 'python3 src/Modelica/hvac-experiments/pumpfan/refresh_hvac_pumpfan.py',
        'models': {'pump_pipe': 'PumpFanExperiments.PumpPipe, PumpPipePar (src/Modelica/hvac-experiments/pumpfan/PumpFanExperiments/package.mo)',
                   'pumping_system': 'Modelica.Fluid.Examples.PumpingSystem, stopTime 2000, every 7th sample with V_flow > 1e-3 m3/s',
                   'pumps_parallel': 'Buildings.Fluid.Movers.Examples.PumpsParallel, stopTime 300, rows at t = 100 s and t = 300 s'},
        'pumping_system_samples': total,
        'timing': 'wall times are not stored (they change from run to run)',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT, total)


if __name__ == '__main__':
    main()
