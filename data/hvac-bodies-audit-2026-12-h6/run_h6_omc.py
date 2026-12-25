#!/usr/bin/env python3
"""S236 (hvac sixth pages audit, symbol h6): the omc controls behind the audit.  The local omc is 1.28.0-dev.beta.2 (the book and CI pin 1.27.2; not run there).

Usage (repository root): python3 data/hvac-bodies-audit-2026-12-h6/run_h6_omc.py
Writes next to this script: omc_libs.txt (which MSL is loaded), omc_controls.csv, storage_tolerance.csv.  tests/test_hvac_bodies_h6.py only reads them.
Only one omc process at a time on the machine; waits for idle CPU >= 40 % and available memory >= 3000 MB (60 s steps, at most 15).
"""
import csv
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import storage as S  # noqa: E402

NOM = ROOT / 'src/Modelica/hvac-experiments/nominal/NominalExperiments.mo'
STO = ROOT / 'src/Modelica/hvac-experiments/storage/StorageExperiments.mo'
CTL = HERE / 'H6Ctl.mo'


def idle_and_memory():
    def read():
        f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
        return f[3] + f[4], sum(f)
    i0, t0 = read()
    time.sleep(1.0)
    i1, t1 = read()
    avail = next(int(line.split()[1]) // 1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
    return 100.0 * (i1 - i0) / max(1, t1 - t0), avail


def guard():
    for attempt in range(15):
        idle, avail = idle_and_memory()
        busy = subprocess.run(['pgrep', '-x', 'omc'], capture_output=True).returncode == 0
        if idle >= 40.0 and avail >= 3000 and not busy:
            return
        print(f'waiting (idle {idle:.0f} %, available {avail} MB), attempt {attempt + 1}/15', flush=True)
        time.sleep(60)
    raise SystemExit('not run (CPU / memory)')


def run(cmd, cwd):
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=1800)
    return done.returncode, done.stdout + done.stderr


def mos(tmp, name, lines):
    p = Path(tmp) / name
    p.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return run(['omc', str(p)], tmp)[1]


def header(tmp, modelica):
    return [f'loadModel(Modelica, {{"{modelica}"}}); getErrorString();', 'loadModel(Buildings, {"12.1.2"}); getErrorString();',
            f'loadFile("{NOM}"); getErrorString();', f'loadFile("{STO}"); getErrorString();', f'loadFile("{CTL}"); getErrorString();', f'cd("{tmp}");']


def read_csv(path):
    with Path(path).open(newline='') as f:
        return list(csv.DictReader(f))


def last_row(path):
    return read_csv(path)[-1]


def main():
    guard()
    tmp = Path(tempfile.mkdtemp(prefix='hvac_h6_'))
    controls = []
    try:
        # 1. which MSL is loaded: the storage refresh script asks for 4.0.0 first, the nominal one for 4.1.0
        libs = []
        for asked in ('4.0.0', '4.1.0'):
            out = mos(tmp, f'libs{asked}.mos', [f'loadModel(Modelica, {{"{asked}"}}); getErrorString();', 'loadModel(Buildings, {"12.1.2"}); getErrorString();',
                                                 'getVersion(Modelica);', 'getVersion(Buildings);', 'getLoadedLibraries();'])
            names = re.findall(r'\{"([A-Za-z]+)", "[^"]*/libraries/([^"/]*)"\}', out)
            versions = re.findall(r'^"([0-9][^"]*)"$', out, re.M)
            libs.append(f'asked Modelica {asked} before Buildings 12.1.2: getVersion(Modelica) = {versions[0]}, getVersion(Buildings) = {versions[1]}; loaded: '
                        + ', '.join(f'{a} [{b}]' for a, b in names))
        (HERE / 'omc_libs.txt').write_text('\n'.join(libs) + '\n', encoding='utf-8')
        # 2. build the controls
        build = header(tmp, '4.1.0')
        for cls in ('InvTest', 'NoInvTest', 'FarSmall', 'FarBig', 'FarHuge', 'MixS60'):
            build.append(f'buildModel(H6Ctl.{cls}, stopTime=1, numberOfIntervals=500, outputFormat="csv"); getErrorString();')
        build += ['setCommandLineOptions("--flowThreshold=1e-3"); getErrorString();',
                  'buildModel(H6Ctl.MixS60Th3, stopTime=1, numberOfIntervals=500, outputFormat="csv"); getErrorString();',
                  'setCommandLineOptions("--flowThreshold=1e-7"); getErrorString();',
                  'buildModel(StorageExperiments.Case20, stopTime=5400, numberOfIntervals=540, tolerance=1e-8, outputFormat="csv"); getErrorString();']
        for cls in ('ZeroFlowBld', 'FarFromNominal', 'BldSweep', 'BareBld', 'NominalAttribute1', 'MixingNearZero', 'ZeroFlowMsl'):
            build.append(f'buildModel(NominalExperiments.{cls}, stopTime=1, numberOfIntervals=2, outputFormat="csv"); getErrorString();')
        blog = mos(tmp, 'build.mos', build)
        # alias warning: the log has one getErrorString answer after each buildModel; the last 7 are the alias-attribution builds
        answers = re.split(r'^\{"[^"]*", "[^"]*"\}\n', blog, flags=re.M)[1:]
        order = ('ZeroFlowBld', 'FarFromNominal', 'BldSweep', 'BareBld', 'NominalAttribute1', 'MixingNearZero', 'ZeroFlowMsl')
        for cls, ans in zip(order, answers[-7:]):
            controls.append({'control': 'alias_warning', 'setting': cls, 'value': int('alias variables with redundant start' in ans), 'note': 'buildModel prints the warning (1) or not (0)'})
        # 3. the inverse annotation
        for cls in ('InvTest', 'NoInvTest'):
            rc, log = run([str(tmp / f'H6Ctl.{cls}'), f'-r={tmp}/{cls}.csv', '-outputFormat=csv'], tmp)
            controls.append({'control': 'inverse_annotation', 'setting': cls, 'value': f'{float(last_row(tmp / (cls + ".csv"))["x"]):.10g}',
                             'note': 'x with y = 5; annotated inverse g(5) = 1.6667, numerical solution of y = 2 x = 2.5'})
        # 4. a heater far below its nominal flow
        for cls, mnom in (('FarFromNominal', 1), ('FarSmall', 0.01), ('FarBig', 100), ('FarHuge', 1e5)):
            exe = tmp / (f'NominalExperiments.{cls}' if cls == 'FarFromNominal' else f'H6Ctl.{cls}')
            rc, log = run([str(exe), '-override=mFlow=0.001', f'-r={tmp}/{cls}.csv', '-outputFormat=csv'], tmp)
            m = re.search(r'temperature difference ([0-9.]+) K > dTMax', log)
            tout = float(last_row(tmp / f'{cls}.csv')['sen.T']) - 273.15 if not m else ''
            controls.append({'control': 'far_from_nominal', 'setting': f'm_flow_nominal={mnom:g}, m_flow=0.001', 'value': f'rc={rc}; ' + (f'stopped at {m.group(1)} K' if m else f'T_out={tout:.2f} C'),
                             'note': 'HeaterCooler_u 1000 W, steady energy balance; the dTMax check uses max(m_flow_small/1e3, |m_flow|), m_flow_small = 1e-4 m_flow_nominal'})
        # 5. the floor of the stream mixing with another sink temperature
        for cls, thr in (('MixS60', 'default'), ('MixS60Th3', '1e-3')):
            rc, log = run([str(tmp / f'H6Ctl.{cls}'), f'-r={tmp}/{cls}.csv', '-outputFormat=csv'], tmp)
            rows = read_csv(tmp / f'{cls}.csv')
            controls.append({'control': 'mixing_floor_sink60', 'setting': f'--flowThreshold {thr}', 'value': f'{float(rows[-1]["sen.T"]) - 273.15:.2f}',
                             'note': 'reading at m_hot = 1e-8 kg/s; sink 60 C; equal weights give (50 + 60)/2 = 55; with the sink at 20 C the page has 35 = (50 + 20)/2'})
        # 6. the storage run of 20 layers at tighter tolerances
        tol_rows = []
        n = 20
        pt, pr = S.simulate(n, [S.c2k(60.0)] * n, -0.25, S.c2k(20.0), 5400.0, out_dt=10.0, tau=1.0)
        exe = tmp / 'StorageExperiments.Case20'
        for solver, tol in (('cvode', '1e-8'), ('cvode', '1e-11'), ('dassl', '1e-11')):
            out = tmp / f'st_{solver}_{tol}.csv'
            run([str(exe), f'-s={solver}', f'-tolerance={tol}', f'-r={out}', '-outputFormat=csv', '-variableFilter=time|tan\\.vol\\[.*\\]\\.T'], tmp)
            grid = {}
            for r in read_csv(out):
                grid.setdefault(round(float(r['time']), 6), r)
            worst = 0.0
            for k, t in enumerate(pt):
                r = grid.get(round(t, 6))
                if r:
                    worst = max(worst, max(abs(float(r[f'tan.vol[{i + 1}].T']) - pr[k][i]) for i in range(n)))
            tol_rows.append({'solver': solver, 'tolerance': tol, 'max_diff_to_python_K': f'{worst:.3e}'})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with (HERE / 'omc_controls.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, ['control', 'setting', 'value', 'note'], lineterminator='\n')
        w.writeheader()
        w.writerows(controls)
    with (HERE / 'storage_tolerance.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, ['solver', 'tolerance', 'max_diff_to_python_K'], lineterminator='\n')
        w.writeheader()
        w.writerows(tol_rows)
    print('written', HERE)


if __name__ == '__main__':
    main()
