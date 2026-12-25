#!/usr/bin/env python3
"""手元の omc で Buildings の地中熱・太陽熱集熱器・放熱器・太陽光発電・蓄電池を実行し、結果の表を data/hvac-renewables-omc/ に書き直す（S237、hvac L3-10・L3-11）。

使い方（リポジトリ直下）: python3 src/Modelica/hvac-experiments/renewables/refresh_hvac_renewables.py [radiator collector battery pv ground borehole]
- 引数なしは全部。段を指定すると、その段の CSV だけ書き直す（provenance.json は、書いた段の記録を足して更新する）
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_hvac_renewables.py）は書いた CSV から作り、omc を要らない
- 実行の前に idle CPU 40 % 以上・利用可能メモリ 3000 MB 以上・ほかの omc が居ないことを待つ（60 秒おき、最大 15 回。満たさなければ実行しない）
- 資源: 子プロセス（omc とシミュレーション）の仮想メモリを 6 GB（RLIMIT_AS）、翻訳と実行をそれぞれ 20 分（timeout）に制限する。上限に当たったら
  やり直さず「未実行（資源）」として止まる
- 一時フォルダで buildModel し、終わったら消す（地中熱の g 関数の一時ファイル tmp/ もこの中。ホームやライブラリのフォルダには書かれない）
- 実行する例: 自作の RenewablesExperiments（Buildings 12.1.2。Buildings が使う Modelica 4.1.0 を読み込む）
"""
import csv
import datetime
import json
import math
import os
import re
import resource
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(os.environ['HVAC_OUT']) if os.environ.get('HVAC_OUT') else ROOT / 'data/hvac-renewables-omc'      # HVAC_OUT, HVAC_TOL: a different folder and tolerance for the sensitivity check
TOL = os.environ.get('HVAC_TOL', '1e-8')
SOLVERS = set()        # the solver named in the experiment settings of every executable that was run
MO = ROOT / 'src/Modelica/hvac-experiments/renewables/RenewablesExperiments.mo'
RE = 'RenewablesExperiments.'
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
LIMIT_AS = 6 * 1024 ** 3
TIMEOUT = 1200
MESSAGES = {}          # (stage, line) -> count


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
        if idle >= 40.0 and avail >= 3000 and not busy:
            return
        print(f'{name}: waiting (idle {idle:.0f} %, available {avail} MB, omc running {busy}), attempt {attempt + 1}/15', flush=True)
        time.sleep(60)
    raise SystemExit(f'{name}: not run (CPU / memory)')


def limit():
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT_AS, LIMIT_AS))


def run(cmd, cwd, what):
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT, preexec_fn=limit)
    except subprocess.TimeoutExpired:
        raise SystemExit(f'{what}: not run (resource: timeout {TIMEOUT} s)')
    return done.returncode, done.stdout + done.stderr


def scrub(text, tmp):
    return text.replace(str(tmp), '<tmp>').replace(str(ROOT), '<repo>').replace(str(Path.home()), '<home>')


def build(tmp, cls, stop, step):
    mos = Path(tmp) / 'build.mos'
    mos.write_text('\n'.join([
        'loadModel(Modelica, {"4.1.0"}); getErrorString();',
        'loadModel(Buildings, {"12.1.2"}); getErrorString();',
        f'loadFile("{MO}"); getErrorString();',
        f'cd("{tmp}");',
        f'buildModel({RE}{cls}, stopTime={stop}, numberOfIntervals={int(round(stop / step))}, tolerance={TOL}, outputFormat="csv"); getErrorString();',
    ]) + '\n', encoding='utf-8')
    rc, log = run(['omc', str(mos)], tmp, f'build {cls}')
    if not (Path(tmp) / (RE + cls)).is_file():
        if 'memory' in log.lower() or rc in (-9, -11, 137):
            raise SystemExit(f'build {cls}: not run (resource: memory limit {LIMIT_AS // 1024 ** 2} MB)\n{scrub(log[-1500:], tmp)}')
        raise SystemExit(f'build failed: {cls}\n{scrub(log[-2500:], tmp)}')
    note(cls, 'build', log, tmp)
    return log


def note(stage, kind, log, tmp):
    for line in scrub(log, tmp).splitlines():
        s = line.strip()
        if re.search(r'warning|error|assert', s, re.I) and 'Simulation' not in s:
            MESSAGES[(stage, kind, s[:300])] = MESSAGES.get((stage, kind, s[:300]), 0) + 1


def simulate(work, cls, override, stop, step, names, tag, keep_log=False):
    """Run the built executable of cls in work with overrides, return the rows (first row of every distinct time) as dicts."""
    result = work / f'{tag}.res.csv'
    xml = work / f'{RE}{cls}_init.xml'            # the experiment settings are read from here (-override does not know stopTime and stepSize)
    text = xml.read_text(encoding='utf-8')
    found = re.search(r'solver\s*=\s*"([^"]*)"', text)
    SOLVERS.add(found.group(1) if found else 'not named in the settings')
    text = re.sub(r'stopTime(\s*)=(\s*)"[^"]*"', lambda m: f'stopTime{m.group(1)}={m.group(2)}"{stop}"', text, count=1)
    text = re.sub(r'stepSize(\s*)=(\s*)"[^"]*"', lambda m: f'stepSize{m.group(1)}={m.group(2)}"{step}"', text, count=1)
    xml.write_text(text, encoding='utf-8')
    cmd = [str(work / (RE + cls)), f'-r={result}', '-outputFormat=csv', f'-variableFilter=time|{names}']
    if override:
        cmd.append(f'-override={override}')
    if os.environ.get('HVAC_LV'):
        cmd.append('-lv=' + os.environ['HVAC_LV'])          # e.g. LOG_SOLVER: which integrator "auto" picks
    rc, log = run(cmd, work, f'run {tag}')
    if rc != 0 or not result.is_file():
        raise SystemExit(f'run failed: {tag} (return code {rc})\n{scrub(log[-2500:], work)}')
    note(tag, 'run', log, work)
    if keep_log:
        lines = [ln.rstrip() for ln in scrub(log, work).splitlines() if ln.strip()]
        (OUT / f'log_{tag}.txt').write_text('\n'.join(lines[:60]) + ('\n... (%d more lines)\n' % (len(lines) - 60) if len(lines) > 60 else '\n'), encoding='utf-8')
    with result.open(newline='') as f:
        rows = list(csv.DictReader(f))
    grid = {}
    for r in rows:
        grid.setdefault(round(float(r['time']), 6), r)
    if abs(max(grid) - stop) > 1e-6 * max(1.0, stop):
        raise SystemExit(f'run {tag}: the last time is {max(grid)}, not the stop time {stop}')
    return grid, len(rows), 'The simulation finished successfully' in log


def g(x):
    return f'{float(x):.10g}'


def write(path, header, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def last(grid):
    return grid[max(grid)]


def read_mat4(path):
    """Read the first matrix of a Level 4 MAT file (what Modelica.Utilities.Streams.writeRealMatrix writes), as a list of rows."""
    b = Path(path).read_bytes()
    typ, mr, nc, imag, namlen = struct.unpack('<5i', b[:20])
    assert typ % 10 == 0 and (typ // 10) % 10 == 0 and imag == 0, f'unsupported MAT type {typ}'
    data = struct.unpack(f'<{mr * nc}d', b[20 + namlen:20 + namlen + 8 * mr * nc])
    cols = [data[j * mr:(j + 1) * mr] for j in range(nc)]
    return [list(r) for r in zip(*cols)]


# ---------------------------------------------------------------------------------------------------------------------------------------------------

def stage_radiator(tmp, prov):
    cases = [('r5_75_100', 'Radiator', 348.15, 1.0), ('r5_75_050', 'Radiator', 348.15, 0.5), ('r5_75_025', 'Radiator', 348.15, 0.25),
             ('r5_75_010', 'Radiator', 348.15, 0.1), ('r5_55_100', 'Radiator', 328.15, 1.0), ('r5_55_050', 'Radiator', 328.15, 0.5),
             ('r5_45_100', 'Radiator', 318.15, 1.0), ('r5_35_100', 'Radiator', 308.15, 1.0), ('r5_35_300', 'Radiator', 308.15, 3.0),
             ('r20_75_100', 'Radiator20', 348.15, 1.0), ('r20_75_050', 'Radiator20', 348.15, 0.5), ('r20_75_010', 'Radiator20', 348.15, 0.1),
             ('r20_55_100', 'Radiator20', 328.15, 1.0), ('r20_35_100', 'Radiator20', 308.15, 1.0)]
    rows = []
    for cls in ('Radiator', 'Radiator20'):
        work = tmp / cls
        work.mkdir()
        guard(cls)
        build(work, cls, 10, 1)
        for tag, c, tin, fl in cases:
            if c != cls:
                continue
            guard(tag)
            grid, n, ok = simulate(work, cls, f'TIn={tin},flowRel={fl}', 10, 1, 'QRoom|QCon|QRad|TOutC|mNom', tag)
            r = last(grid)
            rows.append((tag, 5 if cls == 'Radiator' else 20, tin, fl, g(r['mNom']), g(r['QRoom']), g(r['QCon']), g(r['QRad']), g(r['TOutC'])))
            prov['cases'].append(f'{tag}: {RE}{cls} TIn {tin} K, flowRel {fl}, stopTime 10 s, finished {ok}')
    write(OUT / 'radiator.csv', ('case', 'nEle', 'TIn_K', 'flow_over_nominal', 'm_nominal_kg_s', 'QRoom_W', 'QCon_W', 'QRad_W', 'TOut_C'), rows)


def stage_collector(tmp, prov):
    base = {'HDirNor': 700, 'HDifHor': 100, 'hSol': 12, 'TIn': 313.15, 'm_flow': 0.1}
    cases = []
    for tin in (293.15, 313.15, 333.15, 353.15, 363.15):
        cases.append((f'tin_{int(tin)}', 'Collector', dict(base, TIn=tin)))
    for m in (0.1, 0.05, 0.02, 0.01):
        cases.append((f'flow_{int(m * 1000):03d}', 'Collector', dict(base, TIn=333.15, m_flow=m)))
    for h in (12, 11, 10, 9, 8, 7):
        cases.append((f'hsol_{h:02d}', 'Collector', dict(base, hSol=h)))
    cases.append(('seg10_tin_353', 'Collector10', dict(base, TIn=353.15, m_flow=0.01)))
    cases.append(('seg3_tin_353_f010', 'Collector', dict(base, TIn=353.15, m_flow=0.01)))
    rows = []
    for cls in ('Collector', 'Collector10'):
        work = tmp / cls
        work.mkdir()
        guard(cls)
        build(work, cls, 3600, 600)
        for tag, c, p in cases:
            if c != cls:
                continue
            guard(tag)
            ov = ','.join(f'{k}={v}' for k, v in p.items())
            grid, n, ok = simulate(work, cls, ov, 3600, 600, 'incDeg|HDirTil|HSkyDifTil|HDifTil|QGain|QLoss|QUse|TOutC|TSegLastC', tag)
            r = last(grid)
            rows.append((tag, 3 if cls == 'Collector' else 10, p['HDirNor'], p['HDifHor'], p['hSol'], p['TIn'], p['m_flow'], g(r['incDeg']), g(r['HDirTil']),
                         g(r['HSkyDifTil']), g(r['HDifTil']), g(r['QGain']), g(r['QLoss']), g(r['QUse']), g(r['TOutC']), g(r['TSegLastC'])))
            prov['cases'].append(f'{tag}: {RE}{cls} {ov}, steady energy balance, stopTime 3600 s, finished {ok}')
    write(OUT / 'collector.csv', ('case', 'nSeg', 'HDirNor_W_m2', 'HDifHor_W_m2', 'solar_time_h', 'TIn_K', 'm_flow_kg_s', 'inc_deg', 'HDirTil_W_m2', 'HSkyDifTil_W_m2', 'HDifTil_W_m2',
                                  'QGain_W', 'QLoss_W', 'QUse_W', 'TOut_C', 'TLastVolume_C'), rows)
    # stagnation: dynamic, no flow, 40 h
    work = tmp / 'CollectorDyn'
    work.mkdir()
    guard('CollectorDyn')
    build(work, 'CollectorDyn', 144000, 3600)
    srows = []
    for tag, hdir, hdif in (('stag_300', 300, 50), ('stag_900', 900, 100)):
        guard(tag)
        ov = f'HDirNor={hdir},HDifHor={hdif},m_flow=0,hSol=12,TIn=293.15'
        grid, n, ok = simulate(work, 'CollectorDyn', ov, 144000, 3600, 'incDeg|HDirTil|HSkyDifTil|HDifTil|QGain|QLoss|TOutC|TSegLastC', tag, keep_log=True)
        for t in sorted(grid):
            if abs(t / 3600 - round(t / 3600)) < 1e-9 and round(t / 3600) % 4 == 0:
                r = grid[t]
                srows.append((tag, f'{t:g}', g(r['TOutC']), g(r['TSegLastC']), g(r['QGain']), g(r['QLoss'])))
        r = last(grid)
        prov['cases'].append(f'{tag}: {RE}CollectorDyn {ov}, dynamic from 20 degC, stopTime 144000 s, finished {ok}; HDirTil {g(r["HDirTil"])} HSkyDifTil {g(r["HSkyDifTil"])} HDifTil {g(r["HDifTil"])} W/m2, inc {g(r["incDeg"])} deg')
    write(OUT / 'stagnation.csv', ('case', 'time_s', 'TOutSensor_C', 'TLastVolume_C', 'QGain_W', 'QLoss_W'), srows)


def stage_battery(tmp, prov):
    work = tmp / 'BatteryCycle'
    work.mkdir()
    guard('BatteryCycle')
    build(work, 'BatteryCycle', 43200, 60)
    cases = [('bat_in', 'SOC0=0.1,tCha=10800'), ('bat_over', 'SOC0=0.1,tCha=28800'), ('bat_under', 'SOC0=0.1,tCha=3600'), ('bat_full_start', 'SOC0=1.2,tCha=3600')]
    for tag, ov in cases:
        guard(tag)
        grid, n, ok = simulate(work, 'BatteryCycle', ov, 43200, 60, 'SOC|PBat|PSen', tag, keep_log=True)
        rows = []
        for t in sorted(grid):
            if abs(t / 300 - round(t / 300)) < 1e-9:
                r = grid[t]
                rows.append((f'{t:g}', g(r['PBat']), g(r['PSen']), g(r['SOC'])))
        write(OUT / f'{tag}.csv', ('time_s', 'PBat_W', 'PSen_W', 'SOC'), rows)
        prov['cases'].append(f'{tag}: {RE}BatteryCycle {ov}, stopTime 43200 s, {n} raw rows, {len(rows)} kept, finished {ok}')


def stage_pv(tmp, prov):
    import renewables as RN
    work = tmp / 'PvBattery'
    work.mkdir()
    table = RN.pv_table_text()
    (work / 'pv_input.txt').write_text(table, encoding='utf-8')
    (OUT / 'pv_input.txt').write_text(table, encoding='utf-8')
    guard('PvBattery')
    build(work, 'PvBattery', 86400, 900)
    guard('pv_day')
    grid, n, ok = simulate(work, 'PvBattery', '', 86400, 900, 'G|PPv|PLoad|PBat|SOC|PSen', 'pv_day')
    rows = []
    for t in sorted(grid):
        if abs(t / 900 - round(t / 900)) < 1e-9:
            r = grid[t]
            rows.append((f'{t:g}', g(r['G']), g(r['PPv']), g(r['PLoad']), g(r['PBat']), g(r['PSen']), g(r['SOC'])))
    write(OUT / 'pv_day.csv', ('time_s', 'G_W_m2', 'PPv_W', 'PLoad_W', 'PBat_W', 'PSen_W', 'SOC'), rows)
    prov['cases'].append(f'pv_day: {RE}PvBattery with data/hvac-renewables-omc/pv_input.txt, stopTime 86400 s, {n} raw rows, {len(rows)} kept, finished {ok}')


GROUND_TIMES_SHORT = [300 * k for k in range(1, 13)] + [3600 * k for k in (2, 3, 4, 6, 8, 12, 18, 24, 36, 48, 72, 96, 120, 168, 240, 336, 480, 600, 720)]
GROUND_SOIL = {'g1_k25': (1, 2.5), 'g1_k50': (1, 5.0), 'g2_b6': (2, 2.5), 'g2_b3': (2, 2.5)}       # (boreholes, conductivity) of the runs whose g-function table is written
DAY = 86400
TEN_YEARS = 10 * 365 * DAY
# (class, tag, -override, stop time, output step)
GROUND_RUNS = (
    ('Ground1a300', 'g1_short', '', 30 * DAY, 300),
    ('Ground1', 'g1_k25', '', TEN_YEARS, DAY),
    ('Ground1', 'g1_year', 'QMean=500,QAmp=3000', TEN_YEARS, DAY),
    ('Ground1', 'g1_override', 'kSoi=5.0,tLoaAgg=300', TEN_YEARS, DAY),       # kSoi and tLoaAgg are evaluated parameters: this is an attempt that must change nothing
    ('Ground1k50', 'g1_k50', '', TEN_YEARS, DAY),
    ('Ground2', 'g2_b6', '', TEN_YEARS, DAY),
    ('Ground2b3', 'g2_b3', '', TEN_YEARS, DAY),
)


def stage_ground(tmp, prov):
    built = {}
    for cls, tag, ov, stop, step in GROUND_RUNS:
        if cls not in built:
            work = tmp / cls
            work.mkdir()
            guard(cls)
            build(work, cls, stop, step)
            built[cls] = work
        work = built[cls]
        guard(tag)
        grid, n, ok = simulate(work, cls, ov, stop, step, 'dTBor', tag)
        if tag == 'g1_short':
            rows = [(f'{t:g}', g(grid[t]['dTBor'])) for t in GROUND_TIMES_SHORT if t in grid]
            write(OUT / f'{tag}.csv', ('time_s', 'dT_wall_K'), rows)
        else:
            rows = [(f'{t:g}', g(grid[t]['dTBor'])) for t in sorted(grid) if abs(t / (10 * DAY) - round(t / (10 * DAY))) < 1e-9]
            write(OUT / f'{tag}.csv', ('time_s', 'dT_wall_K'), rows)
        prov['cases'].append(f'{tag}: {RE}{cls} override "{ov}", stopTime {stop} s, {n} raw rows, {len(rows)} kept, finished {ok}')
        if tag in GROUND_SOIL:
            mats = sorted((work / 'tmp/temperatureResponseMatrix').glob('*.mat'))
            if len(mats) != 1:
                raise SystemExit(f'{tag}: expected one g-function file, found {len(mats)}')
            nb, k = GROUND_SOIL[tag]
            mat = read_mat4(mats[0])
            write(OUT / f'gfun_{tag}.csv', ('time_s', 'g'), [(g(t), g(v * 2 * math.pi * 100.0 * nb * k)) for t, v in mat])
            prov['cases'].append(f'{tag}: g-function table of the library, {len(mat)} rows (TStep x 2 pi H nBor k)')


def stage_borehole(tmp, prov):
    work = tmp / 'BoreholeLoop'
    work.mkdir()
    guard('BoreholeLoop')
    build(work, 'BoreholeLoop', 2592000, 3600)
    guard('borehole')
    grid, n, ok = simulate(work, 'BoreholeLoop', '', 2592000, 3600, 'TInC|TOutC|TWallC|QWall', 'borehole')
    rows = []
    for t in sorted(grid):
        h = t / 3600
        if abs(h - round(h)) < 1e-9 and (h <= 48 or round(h) % 6 == 0):
            r = grid[t]
            rows.append((f'{t:g}', g(r['TInC']), g(r['TOutC']), g(r['TWallC']), g(r['QWall'])))
    write(OUT / 'borehole.csv', ('time_s', 'TIn_C', 'TOut_C', 'TWall_C', 'QWall_W'), rows)
    prov['cases'].append(f'borehole: {RE}BoreholeLoop 3000 W, 0.3 kg/s, tLoaAgg 300 s, stopTime 30 d, {n} raw rows, {len(rows)} kept, finished {ok}')


STAGES = {'radiator': stage_radiator, 'collector': stage_collector, 'battery': stage_battery, 'pv': stage_pv, 'ground': stage_ground, 'borehole': stage_borehole}


def main():
    want = sys.argv[1:] or list(STAGES)
    OUT.mkdir(parents=True, exist_ok=True)
    omc_version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix='hvac_renewables_'))
    prov = {'cases': []}
    try:
        for name in want:
            STAGES[name](tmp, prov)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss // 1024
    path = OUT / 'provenance.json'
    old = json.loads(path.read_text()) if path.exists() else {}
    cases = [c for c in old.get('cases', []) if c.split(':')[0] not in {x.split(':')[0] for x in prov['cases']}] + prov['cases']
    msgs = old.get('messages', {})
    grouped = {}
    for (stage, kind, line), cnt in MESSAGES.items():
        entry = grouped.setdefault((kind, line), [0, []])
        entry[0] += cnt
        entry[1].append(stage)
    for (kind, line), (cnt, stages) in grouped.items():
        msgs[f'{kind}: {line}'] = f'{cnt} time(s); runs: {", ".join(sorted(set(stages))[:4])}' + (' ...' if len(set(stages)) > 4 else '')
    new = {
        'omc': omc_version, 'buildings': '12.1.2', 'modelica': '4.1.0 (the version Buildings 12.1.2 declares in uses, loaded explicitly)',
        'date': datetime.date.today().isoformat(),
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin) and Buildings v12.1.0 (the version CI pins)',
        'command': 'python3 src/Modelica/hvac-experiments/renewables/refresh_hvac_renewables.py',
        'model': 'src/Modelica/hvac-experiments/renewables/RenewablesExperiments.mo',
        'solver': f'the solver named in the experiment settings of each executable (<model>_init.xml): {sorted(SOLVERS)}; buildModel tolerance {TOL} for every case. With HVAC_LV=LOG_SOLVER the run says "-s=auto chooses solver method cvode, the default ODE solver." (checked on the battery runs)',
        'resources': f'child processes limited to {LIMIT_AS // 1024 ** 3} GB of address space (RLIMIT_AS) and {TIMEOUT} s per build or run; peak resident memory of the largest child in the last invocation: {peak} MB',
        'cases': cases,
        'messages': msgs,
        'timing': 'wall times are not stored (they change from run to run)',
    }
    path.write_text(json.dumps(new, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
