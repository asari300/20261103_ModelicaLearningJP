#!/usr/bin/env python3
"""S239 (hvac seventh pages audit, symbol h7): the omc controls behind the audit.  The local omc is 1.28.0-dev.beta.2 (the book and CI pin 1.27.2; not run there).

Usage (repository root): python3 data/hvac-bodies-audit-2026-12-h7/run_h7_omc.py
Writes next to this script: assert_interval.csv, fan_power_controls.csv, checkmodel_warnings.csv, omc_libs.txt.  tests/test_hvac_bodies_h7.py only reads them.
1. WeaPlain on the 3 day synthetic file built with three output intervals: the time of the first assert.
2. VavPi with the fan written out as Buildings.Fluid.Movers.SpeedControlled_y with the Preconfigured settings (pressure curve from the nominal pair, EulerNumber
   hydraulic efficiency), motor efficiency GenericCurve (what Preconfigured sets) and NotProvided (constant 0.7): PI holding 100 Pa against the speed saturated at 1.
3. checkModel of Buildings.Examples.VAVReheat.ASHRAE2006: the kinds and files of the warnings.
Only one omc process at a time on the machine; waits for idle CPU >= 40 % and available memory >= 3000 MB (60 s steps, at most 15).
Every omc process runs with a virtual memory limit of 6 GB and a timeout.
"""
import collections
import csv
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import tmyvav as tv  # noqa: E402

MO_PATH = ROOT / 'src/Modelica/hvac-experiments/tmyvav/TmyVavExperiments.mo'
MO = MO_PATH.read_text(encoding='utf-8')
LIM = 6 * 1024 ** 3
FAN_OLD = ('replaceable Buildings.Fluid.Movers.Preconfigured.SpeedControlled_y fan(redeclare package Medium = Medium, m_flow_nominal = 2*mBr, '
           'dp_nominal = dpCoil + dpMain + dpDam + dpBr, use_riseTime = false, y_start = 1, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState) "fan";')
VARIANTS = {'Gen': 'GenericCurve', 'Const': 'NotProvided'}
INTERVALS = (96, 192, 288)       # numberOfIntervals of the 4 day run: 3600, 1800, 1200 s


def limits():
    resource.setrlimit(resource.RLIMIT_AS, (LIM, LIM))


def guard():
    for k in range(15):
        f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
        i0, t0 = f[3] + f[4], sum(f)
        time.sleep(1.0)
        f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
        idle = 100.0 * (f[3] + f[4] - i0) / max(1, sum(f) - t0)
        avail = next(int(x.split()[1]) // 1024 for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
        busy = subprocess.run(['pgrep', '-x', 'omc'], capture_output=True).returncode == 0
        if idle >= 40.0 and avail >= 3000 and not busy:
            return
        print('waiting', k, idle, avail, busy, flush=True)
        time.sleep(60)
    raise SystemExit('not run (CPU / memory / omc busy)')


def run(cmd, cwd, timeout):
    d = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, preexec_fn=limits)
    return d.returncode, d.stdout + d.stderr


def fan_new(met):
    return ('Buildings.Fluid.Movers.SpeedControlled_y fan(redeclare package Medium = Medium, per(pressure(V_flow = 2*mBr/1.2*{0, 1, 2}, '
            'dp = (dpCoil + dpMain + dpDam + dpBr)*{1.12, 1, 0}), powerOrEfficiencyIsHydraulic = true, '
            'etaHydMet = Buildings.Fluid.Movers.BaseClasses.Types.HydraulicEfficiencyMethod.EulerNumber, '
            f'etaMotMet = Buildings.Fluid.Movers.BaseClasses.Types.MotorEfficiencyMethod.{met}), '
            'inputType = Buildings.Fluid.Types.InputType.Continuous, init = Modelica.Blocks.Types.Init.InitialOutput, '
            'use_riseTime = false, y_start = 1, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState) "fan";')


def last_row(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))[-1]


def write_csv(name, columns, rows):
    with (HERE / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def main():
    assert FAN_OLD in MO
    guard()
    tmp = Path(tempfile.mkdtemp(prefix='h7_omc_'))
    try:
        table = tv.table_rows(tv.synthetic_rows())
        (tmp / 'syn_3d.mos').write_text(tv.mos_text(tv.short_table(table, 3)), encoding='utf-8')
        for tag, met in VARIANTS.items():
            (tmp / f'TmyCtl{tag}.mo').write_text(MO.replace('TmyVavExperiments', 'TmyCtl' + tag).replace(FAN_OLD, fan_new(met)), encoding='utf-8')
        lines = ['loadModel(Modelica, {"4.1.0"}); getErrorString();', 'loadModel(Buildings, {"12.1.2"}); getErrorString();', 'getVersion(Buildings);', 'getVersion(Modelica);',
                 f'cd("{tmp}");', f'loadFile("{MO_PATH}"); getErrorString();']
        for n in INTERVALS:
            lines.append(f'loadString("model WeaShort{n} = TmyVavExperiments.WeaPlain(filNam=\\"{tmp}/syn_3d.mos\\");"); getErrorString();')
            lines.append(f'buildModel(WeaShort{n}, stopTime=345600, numberOfIntervals={n}, outputFormat="csv"); getErrorString();')
        for tag in VARIANTS:
            lines.append(f'loadFile("{tmp}/TmyCtl{tag}.mo"); getErrorString();')
            lines.append(f'buildModel(TmyCtl{tag}.VavPi, stopTime=200, numberOfIntervals=100, outputFormat="csv"); getErrorString();')
        (tmp / 'build.mos').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        omc_version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
        rc, blog = run(['omc', str(tmp / 'build.mos')], tmp, 1500)
        versions = re.findall(r'^"([0-9][^"]*)"$', blog, re.M)
        (HERE / 'omc_libs.txt').write_text(f'omc {omc_version}; getVersion(Buildings) = {versions[0] if versions else "?"}, getVersion(Modelica) = {versions[1] if len(versions) > 1 else "?"}\n',
                                           encoding='utf-8')
        rows = []
        for n in INTERVALS:
            exe = tmp / f'WeaShort{n}'
            if not exe.is_file():
                rows.append([345600 // n, 'not built'])
                continue
            _, log = run([str(exe), '-r=' + str(tmp / 'ws.csv'), '-outputFormat=csv'], tmp, 600)
            tt = re.findall(r'simulation time (\d+) exceeds', log)
            rows.append([345600 // n, tt[0] if tt else 'no assertion'])
        write_csv('assert_interval.csv', ['output_interval_s', 'first_assertion_at_s'], rows)
        rows = []
        for tag, met in VARIANTS.items():
            exe = tmp / f'TmyCtl{tag}.VavPi'
            if not exe.is_file():
                rows.append([met, 'not built', '', '', '', '', ''])
                continue
            for lab, ov in (('PI holds 100 Pa', []), ('speed 1 (set point out of reach)', ['-override=pSet=1000000'])):
                res = tmp / f'{tag}_{len(ov)}.csv'
                run([str(exe), *ov, '-r=' + str(res), '-outputFormat=csv'], tmp, 600)
                r = last_row(res)
                rows.append([met, lab, f'{float(r["ySpeed"]):.5f}', f'{float(r["PFan"]):.4f}', f'{float(r["VFan"]):.5f}', f'{-float(r["dpFan"]):.4f}', f'{float(r["mFan"]):.5f}'])
        write_csv('fan_power_controls.csv', ['motor_efficiency_method', 'run', 'speed', 'P_electric_W', 'V_m3_s', 'dp_Pa', 'm_flow_kg_s'], rows)
        # checkModel of the large example
        (tmp / 'chk.mos').write_text('loadModel(Modelica, {"4.1.0"}); getErrorString();\nloadModel(Buildings, {"12.1.2"}); getErrorString();\n'
                                     'checkModel(Buildings.Examples.VAVReheat.ASHRAE2006); getErrorString();\n', encoding='utf-8')
        guard()
        d = subprocess.run(['/usr/bin/time', '-f', 'MAXRSS_KB=%M', 'omc', str(tmp / 'chk.mos')], cwd=tmp, capture_output=True, text=True, timeout=1500, preexec_fn=limits)
        log = d.stdout + d.stderr
        ok = re.search(r'Check of ([\w.]+) completed successfully with (\d+) warning\(s\)', log)
        files = collections.Counter(m.group(1) for m in re.finditer(r'/((?:ThermalZones|HeatTransfer|Fluid|Examples)/[A-Za-z/]*?\w+\.mo):\d+[^\n]*?Warning: The following equation is INCONSISTENT', log))
        rows = [['warnings', ok.group(2) if ok else 'not completed'], ['INCONSISTENT due to specified unit information', log.count('INCONSISTENT')],
                ['The units of following sub-expressions need to be equal', log.count('units of following sub-expressions need to be equal')]]
        rows += [[f'INCONSISTENT equations in {name}', n] for name, n in sorted(files.items())]
        write_csv('checkmodel_warnings.csv', ['quantity', 'value'], rows)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('written', HERE)


if __name__ == '__main__':
    main()
