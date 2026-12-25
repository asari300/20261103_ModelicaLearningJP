#!/usr/bin/env python3
"""手元の omc で Buildings のチラー・冷却塔・氷蓄熱と、自作の小さな熱源プラントを実行し、結果の表を data/hvac-plant-omc/ に書き直す（S238、hvac L3-9・L3-8）。

使い方（リポジトリ直下）: python3 src/Modelica/hvac-experiments/plant/refresh_hvac_plant.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_hvac_plant.py）は書いた CSV から作り、omc を要らない
- 実行の前に idle CPU 40 % 以上・利用可能メモリ 3000 MB 以上・ほかの omc が居ないことを待つ（60 秒おき、最大 15 回。満たさなければ実行しない）
- omc は ulimit -v 6 GB と timeout（翻訳 20 分・実行 20 分）の下で動かす。上限に当たったら止めて「未実行（資源）」と記録する
- 一時フォルダで buildModel し、終わったら消す
- 実行するモデル: PlantExperiments.mo（Buildings 12.1.2、Modelica 4.1.0）
  ChillerEIRSweep・ChillerCarnotSweep（時間 0..1 の直線の掃引。定常の体積なので各時刻が 1 つの運転点）、TowerYork・TowerMerkel・TowerFixed（同様）、
  IceCycle（24 時間）、Plant（48 時間。2 日目の積算を使う）
"""
import csv
import datetime
import json
import re
import resource
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'data/hvac-plant-omc'
MO = ROOT / 'src/Modelica/hvac-experiments/plant/PlantExperiments.mo'
PE = 'PlantExperiments.'
AS_LIMIT = 6 * 1024 ** 3          # ulimit -v
TIMEOUT = 1200                    # seconds, build and run each

CHI_COLS = {
    'ChillerEIRSweep': ('time', 'chi.TConEnt', 'chi.TEvaLvg', 'chi.m2_flow', 'chi.Q2_flow', 'chi.P', 'chi.COP', 'chi.PLR1', 'chi.PLR2', 'chi.CR', 'chi.capFunT', 'chi.EIRFunT', 'chi.EIRFunPLR', 'chi.TConLvg'),
    'ChillerCarnotSweep': ('time', 'chi.m2_flow', 'chi.QEva_flow', 'chi.QCon_flow', 'chi.P', 'chi.COP', 'chi.yPL', 'chi.TConAct', 'chi.TEvaAct', 'souCon.T_in'),
}
TOW_COLS = ('time', 'wb.y', 'yFan.y', 'mWat.y', 'TIn.y', 'tow.TLvg', 'tow.Q_flow')
# (tag, model, overrides). Sweeps are sampled every 5th of 100 intervals
SWEEPS = (
    ('chi_eir_tcon_f10', 'ChillerEIRSweep', 'TConA=12.78,TConB=26.67,fA=1,fB=1'),
    ('chi_eir_tcon_f05', 'ChillerEIRSweep', 'TConA=12.78,TConB=26.67,fA=0.5,fB=0.5'),
    ('chi_eir_tcon_f04_ext', 'ChillerEIRSweep', 'TConA=14,TConB=32,fA=0.4,fB=0.4'),
    ('chi_eir_teva', 'ChillerEIRSweep', 'TConA=24,TConB=24,TSetA=7.22,TSetB=12.78,fA=1,fB=1'),
    ('chi_eir_plr', 'ChillerEIRSweep', 'TConA=26.67,TConB=26.67,fA=1,fB=0.05'),
    ('chi_car_tcon_f10', 'ChillerCarnotSweep', 'TConA=12.78,TConB=26.67,fA=1,fB=1'),
    ('chi_car_tcon_f05', 'ChillerCarnotSweep', 'TConA=12.78,TConB=26.67,fA=0.5,fB=0.5'),
    ('chi_car_tcon_f04_ext', 'ChillerCarnotSweep', 'TConA=14,TConB=32,fA=0.4,fB=0.4'),
    ('chi_car_teva', 'ChillerCarnotSweep', 'TConA=24,TConB=24,TSetA=7.22,TSetB=12.78,fA=1,fB=1'),
    ('chi_car_teva_ice', 'ChillerCarnotSweep', 'TConA=24,TConB=24,TSetA=-5,TSetB=9,fA=0.5,fB=0.5'),
    ('chi_car_plr', 'ChillerCarnotSweep', 'TConA=26.67,TConB=26.67,fA=1,fB=0.05'),
    ('tow_york_wb', 'TowerYork', 'wbA=5,wbB=26'),
    ('tow_york_wb_y05', 'TowerYork', 'wbA=5,wbB=26,yA=0.5,yB=0.5'),
    ('tow_york_y', 'TowerYork', 'wbA=18,wbB=18,yA=0,yB=1'),
    ('tow_york_fw', 'TowerYork', 'wbA=18,wbB=18,fwA=0.75,fwB=1.25'),
    ('tow_york_tin', 'TowerYork', 'wbA=18,wbB=18,TinA=19,TinB=40'),
    ('tow_merkel_wb', 'TowerMerkel', 'wbA=5,wbB=26,cDifWB1=0'),
    ('tow_merkel_wb_default', 'TowerMerkel', 'wbA=5,wbB=26'),
    ('tow_merkel_tin', 'TowerMerkel', 'wbA=18,wbB=18,TinA=19,TinB=40,cDifWB1=0'),
    ('tow_merkel_y', 'TowerMerkel', 'wbA=18,wbB=18,yA=0,yB=1,TinA=33.52,TinB=33.52,cDifWB1=0'),
    ('tow_fixed_wb', 'TowerFixed', 'wbA=5,wbB=26'),
)
PLANT_CASES = (
    ('base', ''),
    ('tcon18', 'TConSet=18'), ('tcon20', 'TConSet=20'), ('tcon23', 'TConSet=23'), ('tcon24', 'TConSet=24'), ('tcon25', 'TConSet=25'), ('tcon26', 'TConSet=26'),
    ('tcon27', 'TConSet=27'), ('tcon28', 'TConSet=28'), ('tcon30', 'TConSet=30'), ('tcon32', 'TConSet=32'),
    ('tchw722', 'TSetChw=7.22'), ('tchw8', 'TSetChw=8'), ('tchw10', 'TSetChw=10'), ('tchw115', 'TSetChw=11.5'), ('tchw1278', 'TSetChw=12.78'),
    ('varchw', ''), ('varchw_tcon26', 'TConSet=26'),
)
PLANT_COLS = ('time', 'tab.y[1]', 'tab.y[2]', 'chi.P', 'chi.QEva_flow', 'chi.COP', 'chi.PLR1', 'chi.TConEnt', 'chi.TEvaLvg', 'conFan.y', 'tow.PFan', 'pumChw.P', 'pumCw.P', 'pumChw.m_flow', 'tow.TLvg')
ICE_COLS = ('time', 'TIn.y', 'tan.T', 'tan.SOC', 'tan.Q_flow', 'tan.mIce')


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
        print(f'{name}: waiting (idle {idle:.0f} %, available {avail} MB), attempt {attempt + 1}/15', flush=True)
        time.sleep(60)
    raise SystemExit(f'{name}: not run (CPU / memory)')


def limit():
    resource.setrlimit(resource.RLIMIT_AS, (AS_LIMIT, AS_LIMIT))


def run(cmd, cwd):
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT, preexec_fn=limit)
    except subprocess.TimeoutExpired:
        raise SystemExit(f'not run (resource: timeout {TIMEOUT} s): {cmd[0]}')
    return done.returncode, done.stdout + done.stderr


def build(tmp, models):
    mos = Path(tmp) / 'build.mos'
    lines = ['loadModel(Modelica, {"4.1.0"}); getErrorString();', 'loadModel(Buildings, {"12.1.2"}); getErrorString();', 'getVersion(Modelica);',
             f'loadFile("{MO}"); getErrorString();', f'cd("{tmp}");']
    for name, stop, n in models:
        lines.append(f'buildModel({PE}{name}, stopTime={stop}, numberOfIntervals={n}, tolerance=1e-8, outputFormat="csv"); getErrorString();')
    mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    rc, log = run(['omc', str(mos)], tmp)
    for name, _, _ in models:
        if not (Path(tmp) / (PE + name)).is_file():
            raise SystemExit(f'build failed (or not run: resource): {name}\n{log[-2500:]}')
    return log


def g(x):
    return f'{float(x):.10g}'


def read_result(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, cols, rows, names=None):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(names or cols)
        for r in rows:
            w.writerow([g(r[c]) for c in cols])


def sim(tmp, model, tag, override='', tol_stats=True):
    result = Path(tmp) / f'{tag}.csv'
    cmd = [str(Path(tmp) / (PE + model)), f'-r={result}', '-outputFormat=csv', '-lv=LOG_STATS,LOG_ASSERT']
    if override:
        cmd.append(f'-override={override}')
    rc, log = run(cmd, tmp)
    if rc != 0 or not result.is_file():
        raise SystemExit(f'run failed: {tag}\n{log[-2000:]}')
    return read_result(result), log


def main():
    guard('omc')
    OUT.mkdir(parents=True, exist_ok=True)
    omc_version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix='hvac_plant_'))
    notes, messages, solvers = [], set(), {}
    try:
        models = [('ChillerEIRSweep', 1, 100), ('ChillerCarnotSweep', 1, 100), ('TowerYork', 1, 100), ('TowerMerkel', 1, 100), ('TowerFixed', 1, 100), ('IceCycle', 86400, 288), ('Plant', 172800, 576), ('PlantVarChw', 172800, 576)]
        blog = build(tmp, models)
        versions = re.findall(r'^"([0-9][^"]*)"$', blog, re.M)
        msl = versions[0] if versions else 'see the build log'
        for line in blog.splitlines():
            if line.startswith('Warning') or line.startswith('"Warning') or line.startswith('Error'):
                messages.add('build: ' + line.strip('"')[:400])
        for tag, model, override in SWEEPS:
            rows, log = sim(tmp, model, tag, override)
            cols = CHI_COLS[model] if model in CHI_COLS else TOW_COLS + (('tow.PFan',) if model != 'TowerFixed' else ())
            write_csv(OUT / f'{tag}.csv', cols, rows[::5])
            found = re.search(r'solver: (\w+)', log)
            solvers.setdefault(model, found.group(1) if found else 'unknown')
            for line in log.splitlines():
                if 'violated' in line or 'Variable violating' in line or 'LOG_ASSERT' in line:
                    messages.add(f'{tag}: ' + line.strip(' |')[:300])
            notes.append(f'{tag}: {PE}{model} overrides "{override}", {len(rows)} rows, {len(rows[::5])} kept, finished {"The simulation finished successfully" in log}')
        rows, log = sim(tmp, 'IceCycle', 'ice')
        write_csv(OUT / 'ice_cycle.csv', ICE_COLS, rows[::12])
        notes.append(f'ice: {PE}IceCycle 86400 s, {len(rows)} rows, hourly kept, finished {"The simulation finished successfully" in log}')
        found = re.search(r'solver: (\w+)', log)
        solvers['IceCycle'] = found.group(1) if found else 'unknown'
        for line in log.splitlines():
            if 'Variable violating' in line:
                messages.add('ice: ' + line.strip(' |')[:300])
        rows0, log0 = sim(tmp, 'IceCycle', 'ice0', 'SOC_start=0')
        write_csv(OUT / 'ice_cycle_soc0.csv', ICE_COLS, rows0[::24])
        notes.append(f'ice0: {PE}IceCycle with SOC_start=0, {len(rows0)} rows, every 24th kept, finished {"The simulation finished successfully" in log0}')
        sums = []
        for tag, override in PLANT_CASES:
            rows, log = sim(tmp, 'PlantVarChw' if tag.startswith('varchw') else 'Plant', 'plant_' + tag, override)
            if tag == 'base':
                day2 = [r for r in rows if 86400 - 1e-6 <= float(r['time']) <= 172800 + 1e-6]
                write_csv(OUT / 'plant_day.csv', PLANT_COLS, day2[::12])
                write_csv(OUT / 'plant_day_first.csv', PLANT_COLS, [r for r in rows if float(r['time']) <= 86400 + 1e-6][::12])
                found = re.search(r'solver: (\w+)', log)
                solvers['Plant'] = found.group(1) if found else 'unknown'
                notes.append(f'plant: base 172800 s, {len(rows)} rows, {log.count("state events")} state-events line(s)')
                for line in log.splitlines():
                    if 'Variable violating' in line:
                        messages.add('plant: ' + line.strip(' |')[:300])
            i0 = min(range(len(rows)), key=lambda i: abs(float(rows[i]['time']) - 86400))
            a, b = rows[i0], rows[-1]
            d = {k: (float(b[k]) - float(a[k])) / 3.6e6 for k in ('ELoad', 'EEva', 'EChi', 'EChw', 'ECw', 'EFan', 'ETow', 'Estore')}
            d['TConMax'] = max(float(r['chi.TConEnt']) for r in rows[i0:]) - 273.15
            d['yMean'] = sum(float(r['conFan.y']) for r in rows[i0:]) / len(rows[i0:])
            d['PLRmin'] = min(float(r['chi.PLR1']) for r in rows[i0:])
            sums.append({'case': tag, 'override': override.replace(',', ';'), **d})
        names = ['case', 'override', 'ELoad_kWh', 'EEva_kWh', 'EChi_kWh', 'EChw_kWh', 'ECw_kWh', 'EFan_kWh', 'ETow_kWh', 'dEstore_kWh', 'TConMax_degC', 'yFanMean', 'PLRmin']
        with (OUT / 'plant_cases.csv').open('w', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(names)
            for s in sums:
                w.writerow([s['case'], s['override']] + [g(s[k]) for k in ('ELoad', 'EEva', 'EChi', 'EChw', 'ECw', 'EFan', 'ETow', 'Estore', 'TConMax', 'yMean', 'PLRmin')])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    text = '\n'.join(sorted(messages)) + '\n'
    text = re.sub(r'\[[^\]\n]*/libraries/', '[<omc library folder>/', text)    # the user's home path is not recorded
    (OUT / 'messages.txt').write_text(text, encoding='utf-8')
    prov = {
        'omc': omc_version, 'buildings': '12.1.2', 'modelica': f'{msl} (getVersion(Modelica) after loadModel(Modelica, 4.1.0) and loadModel(Buildings, 12.1.2); the Buildings 12.1.2 package declares uses(Modelica(version="4.1.0")))',
        'date': datetime.date.today().isoformat(),
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin) and Buildings v12.1.0 (the version CI pins)',
        'command': 'python3 src/Modelica/hvac-experiments/plant/refresh_hvac_plant.py',
        'model': 'src/Modelica/hvac-experiments/plant/PlantExperiments.mo',
        'solver': f'omc default per model, the "solver:" line of the LOG_STATS output of the first run of each model: {solvers}; tolerance 1e-8 (sweeps), 1e-6 (IceCycle, Plant); output interval = stopTime / number of intervals',
        'limits': 'ulimit -v 6 GB and a timeout of 1200 s on every omc and simulation process; at least 3000 MB available and no other omc before the run',
        'cases': notes,
        'timing': 'wall times are not stored (they change from run to run)',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
