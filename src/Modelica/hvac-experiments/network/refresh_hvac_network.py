#!/usr/bin/env python3
"""手元の omc で配管網・弁・閉回路の例を実行し、結果の表を data/hvac-network-omc/ に書き直す（S226、hvac L2-4・L2-5・L3-3）。

使い方（リポジトリ直下）: python3 src/Modelica/hvac-experiments/network/refresh_hvac_network.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_hvac_network.py）は書いた CSV から作り、omc を要らない
- 実行の前に idle CPU 40 % 以上・利用可能メモリ 2000 MB 以上を待つ（60 秒おき、最大 15 回。満たさなければ実行しない）
- 一時フォルダで buildModel し、実行体を -override で何度も動かす。ビルド物は終わったら消す
- 実行する例: 自作の NetworkExperiments（BranchesPressure・BranchesPump・ValveSeries・LoopOneReference・LoopOneReferenceOutlet・
  LoopTwoReferences・WaterState。MSL 4.1.0）、基準の無い閉回路 LoopNoReference と同じ節点に 2 つの基準 LoopTwoReferencesSameNode
  （どちらも組み立てで失敗する。メッセージを記録する）、Modelica.Fluid.Examples.IncompressibleFluidNetwork と HeatingSystem（MSL 4.1.0）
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
OUT = ROOT / 'data/hvac-network-omc'
MO = ROOT / 'src/Modelica/hvac-experiments/network/NetworkExperiments.mo'
MSL = '4.1.0'
NE = 'NetworkExperiments.'
OPENINGS = (1.0, 0.5, 0.25, 0.1)
SERIES_X = (0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 1.0)
SERIES_LEN = (10, 40)
TEMPS_C = tuple(range(5, 100, 5))
PIPE_NAMES = ('pipe1', 'pipe2', 'pipe3', 'pipe4', 'pipe5', 'pipe6', 'pipe7', 'pipe8', 'pipe9', 'pipe10', 'pipe11')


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


def build(tmp, loads, classes, must_succeed=True):
    """buildModel for each class; returns {class: error text or ''}."""
    lines = [f'loadModel(Modelica, {{"{MSL}"}}); getErrorString();']
    lines += [f'loadFile("{p}"); getErrorString();' for p in loads]
    lines.append(f'cd("{tmp}");')
    lines += [f'buildModel({c}, stopTime={stop}, outputFormat="csv"); getErrorString();' for c, stop in classes]
    mos = Path(tmp) / 'build.mos'
    mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    rc, log = run(['omc', str(mos)], tmp)
    errors = {}
    for c, _ in classes:
        ok = (Path(tmp) / c).is_file()
        errors[c] = '' if ok else 'not built'
        if not ok and must_succeed:
            raise SystemExit(f'build failed: {c}\n{log[-2000:]}')
    return errors, log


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
    out = []
    for m in re.finditer(r'\|\s+\|\s+\|\s+\(\((.*?)\), (.*?)\) --> "(.*?)"', log):
        out.append(f'{tag}: {m.group(3)[:160]}')
    for m in re.finditer(r'The initialization finished successfully with (\d+) homotopy steps', log):
        out.append(f'{tag}: initialization finished successfully with {m.group(1)} homotopy steps')
    return out


def build_errors(log, cls):
    """The 'Error:' lines of the build log of one class, without paths."""
    out = []
    for line in log.splitlines():
        if line.startswith('Error:'):
            out.append(f'{cls}: {line[:200]}')
    return sorted(set(out))


def main():
    guard('omc')
    OUT.mkdir(parents=True, exist_ok=True)
    omc_version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix='hvac_network_'))
    messages = []
    try:
        ok = [(NE + n, 1) for n in ('BranchesPressure', 'BranchesPump', 'ValveSeries', 'LoopOneReference', 'LoopOneReferenceOutlet', 'LoopTwoReferences', 'WaterState')]
        build(tmp, [MO], ok)
        # 1. parallel branches
        rows = []
        for cls in ('BranchesPressure', 'BranchesPump'):
            for x in OPENINGS:
                data, log = run_exe(tmp, NE + cls, [f'-override=x={x}'], f'{cls}_{x}')
                last = data[-1]
                row = {'model': cls, 'x': g(x), 'm_flow_1': g(last['pipe1.port_a.m_flow']), 'm_flow_2': g(last['pipe2.port_a.m_flow']),
                       'm_flow_3': g(last['pipe3.port_a.m_flow']), 'valve_dp': g(last['valve.dp'])}
                row['pump_dp'] = g(last['pump.dp_pump']) if cls == 'BranchesPump' else ''
                rows.append(row)
                messages += short_messages(f'{cls} x={x}', log)
        write_csv('branches.csv', ['model', 'x', 'm_flow_1', 'm_flow_2', 'm_flow_3', 'valve_dp', 'pump_dp'], rows)
        # 2. valve in series with a pipe
        rows = []
        for ln in SERIES_LEN:
            for x in SERIES_X:
                data, log = run_exe(tmp, NE + 'ValveSeries', [f'-override=x={x},len={ln}'], f'vs_{ln}_{x}')
                last = data[-1]
                rows.append({'len': ln, 'x': g(x), 'm_flow': g(last['valve.m_flow']), 'valve_dp': g(last['valve.dp'])})
                messages += short_messages(f'ValveSeries len={ln} x={x}', log)
        write_csv('valve_series.csv', ['len', 'x', 'm_flow', 'valve_dp'], rows)
        # 3. closed loops with a reference
        rows = []
        cases = [('LoopOneReference', 'pRef=100000'), ('LoopOneReference', 'pRef=300000'), ('LoopOneReferenceOutlet', 'pRef=100000'),
                 ('LoopTwoReferences', 'p1=100000,p2=100000'), ('LoopTwoReferences', 'p1=100000,p2=191300')]
        for cls, ov in cases:
            data, log = run_exe(tmp, NE + cls, [f'-override={ov}'], f'{cls}_{ov}')
            last = data[-1]
            row = {'model': cls, 'override': ov.replace(',', ' '), 'V_flow': g(last['pump.V_flow']), 'dp_pump': g(last['pump.dp_pump']),
                   'p_pump_in': g(last['pump.port_a.p']), 'p_pump_out': g(last['pump.port_b.p']),
                   'm_flow_ref1': '', 'm_flow_ref2': ''}
            if cls == 'LoopOneReference' or cls == 'LoopOneReferenceOutlet':
                row['m_flow_ref1'] = g(last['ref.ports[1].m_flow'])
            else:
                row['m_flow_ref1'], row['m_flow_ref2'] = g(last['ref1.ports[1].m_flow']), g(last['ref2.ports[1].m_flow'])
            rows.append(row)
            messages += short_messages(f'{cls} {ov}', log)
        write_csv('loops.csv', ['model', 'override', 'V_flow', 'dp_pump', 'p_pump_in', 'p_pump_out', 'm_flow_ref1', 'm_flow_ref2'], rows)
        # 4. water
        rows = []
        for tc in TEMPS_C:
            data, log = run_exe(tmp, NE + 'WaterState', [f'-override=T={tc + 273.15}'], f'water_{tc}')
            last = data[-1]
            rows.append({'T_C': tc, 'p': 300000, 'density': g(last['d']), 'p_sat': g(last['pSat'])})
        write_csv('water.csv', ['T_C', 'p', 'density', 'p_sat'], rows)
        # 5. the loops that cannot be built
        fail = {}
        for cls in ('LoopNoReference', 'LoopTwoReferencesSameNode'):
            _, log = build(tmp, [MO], [(NE + cls, 1)], must_succeed=False)
            fail[cls] = build_errors(log, cls)
            messages += fail[cls] if fail[cls] else [f'{cls}: built without an error']
        # 6. MSL examples
        build(tmp, [], [('Modelica.Fluid.Examples.IncompressibleFluidNetwork', 200), ('Modelica.Fluid.Examples.HeatingSystem', 6000)])
        data, log = run_exe(tmp, 'Modelica.Fluid.Examples.IncompressibleFluidNetwork', [], 'ifn')
        messages += short_messages('IncompressibleFluidNetwork', log)
        rows = []
        for t in (40, 90, 140, 190):
            r = min(data, key=lambda r: abs(float(r['time']) - t))
            row = {'time_s': g(r['time'])}
            row.update({n: g(r[f'{n}.port_a.m_flow']) for n in PIPE_NAMES})
            row.update({'valve1': g(r['valve1.m_flow']), 'valve2': g(r['valve2.m_flow']), 'valve3': g(r['valve3.m_flow'])})
            rows.append(row)
        write_csv('fluid_network.csv', ['time_s', *PIPE_NAMES, 'valve1', 'valve2', 'valve3'], rows)
        data, log = run_exe(tmp, 'Modelica.Fluid.Examples.HeatingSystem', [], 'hs')
        messages += short_messages('HeatingSystem', log)
        rows = []
        for r in data[::50] + [data[-1]]:
            rows.append({'time_s': g(r['time']), 'level_m': g(r['tank.level']), 'tank_T_K': g(r['tank.medium.T']), 'tank_density': g(r['tank.medium.d']),
                         'tank_mass': g(r['tank.m']), 'tank_p': g(r['tank.medium.p']), 'port_p': g(r['tank.ports[1].p']), 'T_forward': g(r['T_forward']),
                         'm_flow': g(r['m_flow'])})
        write_csv('heating_system.csv', ['time_s', 'level_m', 'tank_T_K', 'tank_density', 'tank_mass', 'tank_p', 'port_p', 'T_forward', 'm_flow'], rows)
        samples = {'incompressible_fluid_network': None, 'heating_system': len(data)}
        (OUT / 'messages.txt').write_text('\n'.join(sorted(set(messages))) + '\n', encoding='utf-8')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    prov = {
        'omc': omc_version, 'msl': MSL, 'date': datetime.date.today().isoformat(),
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin)',
        'command': 'python3 src/Modelica/hvac-experiments/network/refresh_hvac_network.py',
        'models': {'branches': 'NetworkExperiments.BranchesPressure, BranchesPump (src/Modelica/hvac-experiments/network/NetworkExperiments.mo), valve opening x = 1, 0.5, 0.25, 0.1',
                   'valve_series': 'NetworkExperiments.ValveSeries, pipe 10 m and 40 m, dpSet 100000 Pa, x = 0.05 ... 1',
                   'loops': 'NetworkExperiments.LoopOneReference, LoopOneReferenceOutlet, LoopTwoReferences',
                   'cannot_build': 'NetworkExperiments.LoopNoReference, LoopTwoReferencesSameNode (the build fails; the messages are in messages.txt)',
                   'water': 'NetworkExperiments.WaterState (Modelica.Media.Water.StandardWater, IF97), p = 300000 Pa, 5 ... 95 degC every 5 K',
                   'fluid_network': 'Modelica.Fluid.Examples.IncompressibleFluidNetwork, stopTime 200, rows at t = 40, 90, 140, 190 s',
                   'heating_system': 'Modelica.Fluid.Examples.HeatingSystem, stopTime 6000, every 50th sample and the last'},
        'heating_system_samples': samples['heating_system'],
        'timing': 'wall times are not stored (they change from run to run)',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
