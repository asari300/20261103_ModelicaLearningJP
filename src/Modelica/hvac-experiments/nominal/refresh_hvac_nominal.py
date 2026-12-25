#!/usr/bin/env python3
"""手元の omc で公称値と正則化の例を実行し、結果の表を data/hvac-nominal-omc/ に書き直す（S232、hvac L2-6・L2-7）。

使い方（リポジトリ直下）: python3 src/Modelica/hvac-experiments/nominal/refresh_hvac_nominal.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_hvac_nominal.py）は書いた CSV から作り、omc を要らない
- 実行の前に idle CPU 40 % 以上・利用可能メモリ 2000 MB 以上を待つ（60 秒おき、最大 15 回。満たさなければ実行しない）。omc が 1 つでも動いていれば待つ
- 一時フォルダで buildModel し、実行体を -override で何度も動かす。ビルド物は終わったら消す
- 構造のパラメータ（Evaluate = true の deltaM・dp_nominal・allowFlowReversal など）は実行時に上書きできないので、
  loadString で派生クラスを作って別にビルドする（このスクリプトの VARIANTS）
- Buildings 12.1.2 と MSL 4.1.0 を版を指定して読み込む（CI の Buildings は v12.1.0）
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
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
OUT = ROOT / 'data/hvac-nominal-omc'
MO = ROOT / 'src/Modelica/hvac-experiments/nominal/NominalExperiments.mo'
NE = 'NominalExperiments.'
THIN = 10           # every 10th of the 501 rows of a sweep is stored
INIT = {}           # class name -> set of initialization messages

# (new class name, base class, modifiers, stopTime, numberOfIntervals)
VARIANTS = [
    ('SwD01', 'BldSweep', 'deltaM = 0.1', 1, 500),
    ('SwD001', 'BldSweep', 'deltaM = 0.01', 1, 500),
    ('SwP6', 'BldSweep', 'dpNom = 1e6', 1, 500),
    ('SwP2', 'BldSweep', 'dpNom = 100', 1, 500),
    ('ZfD01', 'ZeroFlowBld', 'deltaM = 0.1', 60, 500),
    ('ZfD003', 'ZeroFlowBld', 'deltaM = 0.03', 60, 500),
    ('ZfD001', 'ZeroFlowBld', 'deltaM = 0.01', 60, 500),
    ('ZfD0001', 'ZeroFlowBld', 'deltaM = 0.001', 60, 500),
    ('MixTh3', 'MixingNearZero', '', 1, 500),
    ('MixTh10', 'MixingNearZero', '', 1, 500),
    ('MixTh7', 'MixingNearZero', '', 1, 500),
]
FLAGS = {'MixTh3': '--flowThreshold=1e-3', 'MixTh10': '--flowThreshold=1e-10', 'MixTh7': '--flowThreshold=1e-7'}   # set just before the build of the class; built last
PLAIN = [('BldSweep', 1, 500), ('BldSweepFromDp', 1, 500), ('OrificeClassic', 1, 500), ('OrificeEpsRe', 1, 500), ('FunctionProbe', 1, 500),
         ('ZeroFlowBld', 60, 500), ('ZeroFlowBldNoRev', 60, 500), ('ZeroFlowMsl', 60, 500), ('ZeroFlowMslNoRev', 60, 500),
         ('BareBld', 60, 500), ('BareBldNoRev', 60, 500), ('FarFromNominal', 1, 500), ('MixingNearZero', 1, 500),
         ('NominalAttribute1', 60, 200), ('NominalAttributeRight', 60, 200), ('NominalAttributeBig', 60, 200)]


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


def clean(text):
    """Drop paths and the user's home from a message."""
    text = re.sub(r'/[^\s\]"]*/(\.openmodelica/libraries/)', r'\1', text)
    text = re.sub(r'(\.openmodelica/libraries/)[^\s]*?/([A-Za-z]+ [0-9.]+[^/]*)/', r'\1\2/', text)
    text = re.sub(r'\[[^\]\n]*\.mo:[0-9:\-]+:writable\]\s*', '', text)
    return text


def g(x):
    return f'{float(x):.9g}'


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([r[c] for c in columns] for r in rows)


def read_result(path):
    with Path(path).open(newline='') as f:
        return list(csv.DictReader(f))


def stats(log):
    def num(pattern):
        m = re.search(pattern, log)
        return int(m.group(1)) if m else ''
    solver = re.search(r'solver: (\w+)', log)
    return {'solver': solver.group(1) if solver else '', 'steps': num(r'(\d+) steps taken'), 'error_test_failures': num(r'(\d+) error test failures'),
            'convergence_failures': num(r'(\d+) convergence test failures'), 'jacobian_evals': num(r'(\d+) evaluations of jacobian'),
            'state_events': num(r'(\d+) state events'), 'time_events': num(r'(\d+) time events')}


def assertions(log):
    """Assertion messages of a run, without paths, one line each (first 6)."""
    out = []
    for m in re.finditer(r'The following assertion has been violated (?:during initialization )?at time ([0-9.]+)\n((?:\|[^\n]*\n)+)', log):
        body = ' '.join(l.split('|')[-1].strip() for l in m.group(2).splitlines())
        body = re.sub(r'\s+', ' ', clean(body))
        out.append(f't={m.group(1)}: {body}'[:420])
    for m in re.finditer(r'LOG_ASSERT\s+\| error\s+\| ([^\n]*)', log):
        if clean(m.group(1)).strip():
            out.append(f'error: {clean(m.group(1))}')
    seen = []
    for o in out:
        if o not in seen:
            seen.append(o)
    return seen[:6]


def build_all(tmp):
    lines = ['loadModel(Modelica, {"4.1.0"}); getErrorString();', 'loadModel(Buildings, {"12.1.2"}); getErrorString();',
             f'loadFile("{MO}"); getErrorString();', 'getVersion(Buildings);', 'getVersion(Modelica);', f'cd("{tmp}");']
    for new, base, mods, stop, n in VARIANTS:
        lines.append(f'loadString("model {new} = {NE}{base}({mods});"); getErrorString();')
    builds = [(NE + c, c, stop, n) for c, stop, n in PLAIN] + [(new, new, stop, n) for new, _, _, stop, n in VARIANTS]
    for cls, name, stop, n in builds:
        if name in FLAGS:
            lines.append(f'setCommandLineOptions("{FLAGS[name]}"); getErrorString();')
        lines.append(f'buildModel({cls}, stopTime={stop}, numberOfIntervals={n}, outputFormat="csv"); getErrorString();')
    mos = Path(tmp) / 'build.mos'
    mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    rc, log = run(['omc', str(mos)], tmp)
    return log, builds


def exe(tmp, name):
    p = Path(tmp) / (NE + name if (Path(tmp) / (NE + name)).is_file() else name)
    return str(p)


def run_exe(tmp, name, flags, tag, check=True):
    result = Path(tmp) / f'{tag}.csv'
    result.unlink(missing_ok=True)
    rc, log = run([exe(tmp, name), *flags, f'-r={result}', '-outputFormat=csv', '-lv', 'LOG_STATS'], tmp)
    m = re.search(r'The initialization finished successfully( with \d+ homotopy steps| without homotopy method)', log)
    if m:
        INIT.setdefault(name, set()).add('initialization finished successfully' + m.group(1))
    data = read_result(result) if result.is_file() else []
    if check and (rc != 0 or not data):
        raise SystemExit(f'run failed: {name} {flags}\n{log[-2000:]}')
    return rc, data, log


def main():
    guard('omc')
    OUT.mkdir(parents=True, exist_ok=True)
    omc_version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix='hvac_nominal_'))
    messages = []
    try:
        blog, builds = build_all(tmp)
        versions = re.findall(r'^"([0-9][^"]*)"$', blog, re.M)
        for cls, name, _, _ in builds:
            if not (tmp / cls).is_file():
                raise SystemExit(f'build failed: {cls}\n{blog[-3000:]}')
        for m in re.finditer(r'^"(Warning:[^\n]*)', blog, re.M):
            messages.append('build: ' + clean(m.group(1))[:260])
        # 1. Buildings PressureDrop under a pressure sweep
        sweeps = [  # (case, class, overrides, deltaM, fromDp, mNom, dpNom, sweep)
            ('m0.1', 'BldSweep', 'mNom=0.1', 0.3, 0, 0.1, 10000, 1), ('m1', 'BldSweep', '', 0.3, 0, 1.0, 10000, 1),
            ('m10', 'BldSweep', 'mNom=10', 0.3, 0, 10.0, 10000, 1),
            ('k_p6', 'SwP6', 'mNom=10,dpMax=1e7', 0.3, 0, 10.0, 1e6, 1), ('k_p2', 'SwP2', 'mNom=0.1,dpMax=1000', 0.3, 0, 0.1, 100.0, 1),
            ('d0.1', 'SwD01', '', 0.1, 0, 1.0, 10000, 1), ('d0.01', 'SwD001', '', 0.01, 0, 1.0, 10000, 1),
            ('fromdp', 'BldSweepFromDp', '', 0.3, 1, 1.0, 10000, 1),
            ('lin_m', 'BldSweep', 'sweep=2,dpMax=2000', 0.3, 0, 1.0, 10000, 2), ('lin_dp', 'BldSweepFromDp', 'sweep=2,dpMax=2000', 0.3, 1, 1.0, 10000, 2)]
        rows = []
        for case, cls, ov, dm, fd, mnom, dpnom, sw in sweeps:
            _, data, log = run_exe(tmp, cls, [f'-override={ov}'] if ov else [], f'sw_{case}')
            for r in data[::THIN]:
                rows.append({'case': case, 'mNom': g(mnom), 'dpNom': g(dpnom), 'deltaM': g(dm), 'fromDp': fd, 'sweep': sw, 'dp': g(r['res.dp']), 'm_flow': g(r['res.m_flow'])})
            messages += [f'{case}: ' + a for a in assertions(log)]
        write_csv('sweep.csv', ['case', 'mNom', 'dpNom', 'deltaM', 'fromDp', 'sweep', 'dp', 'm_flow'], rows)
        # 2. MSL orifice, classic and use_eps_Re
        rows = []
        for case, cls, ov, mnom, dpnom in (('classic_small', 'OrificeClassic', '', 0.5, 5.0), ('eps_small', 'OrificeEpsRe', '', 0.5, 5.0),
                                           ('classic_large', 'OrificeClassic', 'mNom=1,dpNom=10000,dpMax=100000', 1.0, 10000.0),
                                           ('eps_large', 'OrificeEpsRe', 'mNom=1,dpNom=10000,dpMax=100000', 1.0, 10000.0)):
            _, data, log = run_exe(tmp, cls, [f'-override={ov}'] if ov else [], f'or_{case}')
            for r in data[::THIN]:
                rows.append({'case': case, 'mNom': g(mnom), 'dpNom': g(dpnom), 'dp': g(r['orifice.dp']), 'm_flow': g(r['orifice.m_flow'])})
            messages += [f'{case}: ' + a for a in assertions(log)]
        write_csv('orifice.csv', ['case', 'mNom', 'dpNom', 'dp', 'm_flow'], rows)
        # 3. the library functions on a fixed grid
        _, data, log = run_exe(tmp, 'FunctionProbe', [], 'fp')
        first = data[0]
        names = ('regRoot', 'regSquare', 'regRoot2Sym', 'regRoot2Asym', 'regSquare2Sym', 'regSquare2Asym', 'regRoot2Yd0', 'regStep', 'bldDp', 'bldM')
        xs = [-1, -0.3, -0.1, -0.03, -0.01, -0.0075, -0.005, -0.003, -0.001, 0, 0.001, 0.003, 0.005, 0.0075, 0.01, 0.03, 0.1, 0.3, 1]
        rows = [{'x': g(x), **{n: g(first[f'{n}[{i}]']) for n in names}} for i, x in enumerate(xs, 1)]
        write_csv('functions.csv', ['x', *names], rows)
        # 4. flow through zero: statistics and the series of the default case
        zf = [('bld_d0.3', 'ZeroFlowBld', 'vol.T', 'res1.m_flow'), ('bld_d0.1', 'ZfD01', 'vol.T', 'res1.m_flow'), ('bld_d0.03', 'ZfD003', 'vol.T', 'res1.m_flow'),
              ('bld_d0.01', 'ZfD001', 'vol.T', 'res1.m_flow'), ('bld_d0.001', 'ZfD0001', 'vol.T', 'res1.m_flow'), ('msl', 'ZeroFlowMsl', 'vol.medium.T', 'orifice1.m_flow'),
              ('bld_amp500', 'ZeroFlowBld', 'vol.T', 'res1.m_flow')]
        stat_rows = []
        series = {}
        for label, cls, tcol, mcol in zf:
            ov = '-override=amp=500' if label == 'bld_amp500' else None
            rc, data, log = run_exe(tmp, cls, [ov] if ov else [], f'zf_{label}')
            ms = [float(r[mcol]) for r in data]
            ts = [float(r[tcol]) for r in data]
            row = {'label': label, 'class': cls, 'rc': rc, **stats(log), 'm_min': g(min(ms)), 'm_max': g(max(ms)), 'T_min': g(min(ts)), 'T_max': g(max(ts)), 'T_end': g(ts[-1])}
            stat_rows.append(row)
            series[label] = [(g(r['time']), g(r[mcol]), g(r[tcol])) for r in data[::4]]
            messages += [f'{label}: ' + a for a in assertions(log)]
        write_csv('zero_flow_stats.csv', ['label', 'class', 'rc', 'solver', 'steps', 'error_test_failures', 'convergence_failures', 'jacobian_evals',
                                          'state_events', 'time_events', 'm_min', 'm_max', 'T_min', 'T_max', 'T_end'], stat_rows)
        rows = []
        for label in ('bld_d0.3', 'msl'):
            for t, m, tt in series[label]:
                rows.append({'label': label, 't': t, 'm_flow': m, 'T': tt})
        write_csv('zero_flow_series.csv', ['label', 't', 'm_flow', 'T'], rows)
        # 5. allowFlowReversal = false
        rows = []
        for label, cls, mcol, tcol in (('bare_rev', 'BareBld', 'res.m_flow', 'sen.T'), ('bare_norev', 'BareBldNoRev', 'res.m_flow', 'sen.T'),
                                       ('vol_bld_norev', 'ZeroFlowBldNoRev', 'res1.m_flow', 'vol.T'), ('vol_msl_norev', 'ZeroFlowMslNoRev', 'orifice1.m_flow', 'vol.medium.T')):
            rc, data, log = run_exe(tmp, cls, [], f'rev_{label}', check=False)
            ms = [float(r[mcol]) for r in data] if data else []
            idx = ms.index(min(ms)) if ms else None
            last = data[-1] if data else None
            msgs = assertions(log)
            rows.append({'label': label, 'rc': rc, 'rows': len(data), 'last_time': g(last['time']) if last else '', 'm_min': g(min(ms)) if ms else '',
                         'T_at_m_min': g(data[idx][tcol]) if ms else '', 'T_end': g(last[tcol]) if last else '', 'first_message': msgs[0] if msgs else '',
                         'terminated_by_assertion': int('simulation terminated' in log or any(m.startswith('error:') for m in msgs))})
            messages += [f'{label}: ' + a for a in msgs]
        write_csv('reverse.csv', ['label', 'rc', 'rows', 'last_time', 'm_min', 'T_at_m_min', 'T_end', 'terminated_by_assertion', 'first_message'], rows)
        # 6. an actual flow far below the nominal one
        rows = []
        for m in (1e-3, 1e-2, 1e-1):
            rc, data, log = run_exe(tmp, 'FarFromNominal', [f'-override=mFlow={m}'], f'fn_{m}', check=False)
            msgs = assertions(log)
            rows.append({'m_flow': g(m), 'rc': rc, 'T_out': g(data[-1]['sen.T']) if data else '', 'first_message': msgs[0] if msgs else ''})
            messages += [f'FarFromNominal m_flow={m}: ' + a for a in msgs]
        write_csv('far_from_nominal.csv', ['m_flow', 'rc', 'T_out', 'first_message'], rows)
        # 7. stream mixing near zero flow, omc flag --flowThreshold
        rows = []
        for label, cls in (('default', 'MixingNearZero'), ('th1e-7', 'MixTh7'), ('th1e-3', 'MixTh3'), ('th1e-10', 'MixTh10')):
            _, data, log = run_exe(tmp, cls, [], f'mix_{label}')
            for r in data[::THIN]:
                rows.append({'label': label, 'time': g(r['time']), 'm_hot': g(r['mHot.y']), 'T': g(r['sen.T'])})
        write_csv('mixing.csv', ['label', 'time', 'm_hot', 'T'], rows)
        # 8. the attribute nominal
        cases = [('nominal=1', 'NominalAttribute1'), ('nominal=1e-3', 'NominalAttributeRight'), ('nominal=1e3', 'NominalAttributeBig')]
        settings = [('default', ['-tolerance=1e-6']), ('dassl', ['-s=dassl', '-tolerance=1e-6']), ('default_tol1e-9', ['-tolerance=1e-9'])]
        stat_rows = []
        cols = {}
        times = None
        for cname, cls in cases:
            for sname, flags in settings:
                rc, data, log = run_exe(tmp, cls, flags, f'na_{cls}_{sname}')
                times = [g(r['time']) for r in data]
                cols[f'{cname}|{sname}'] = [g(r['m']) for r in data]
                stat_rows.append({'nominal': cname, 'setting': sname, **stats(log)})
                messages += [f'nominal {cname} {sname}: ' + a for a in assertions(log)]
        write_csv('nominal_stats.csv', ['nominal', 'setting', 'solver', 'steps', 'error_test_failures', 'convergence_failures', 'jacobian_evals', 'state_events', 'time_events'], stat_rows)
        keys = list(cols)
        with (OUT / 'nominal_series.csv').open('w', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(['time_s', *keys])
            for i, t in enumerate(times):
                w.writerow([t, *[cols[k][i] for k in keys]])
        messages += [f'{name}: {msg}' for name, s in sorted(INIT.items()) for msg in sorted(s)]
        (OUT / 'messages.txt').write_text('\n'.join(sorted(set(messages))) + '\n', encoding='utf-8')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    prov = {
        'omc': omc_version, 'buildings': versions[0] if versions else 'see messages', 'msl': versions[1] if len(versions) > 1 else 'see messages',
        'date': datetime.date.today().isoformat(),
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin); Buildings v12.1.0 (the version CI uses)',
        'command': 'python3 src/Modelica/hvac-experiments/nominal/refresh_hvac_nominal.py',
        'models': 'src/Modelica/hvac-experiments/nominal/NominalExperiments.mo; derived classes (deltaM, dp_nominal) are made with loadString in the script',
        'default_solver_of_this_omc': 'cvode for models with states (euler for the models without states); the solver is written in stats columns',
        'timing': 'wall times are not stored (they change from run to run)',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
