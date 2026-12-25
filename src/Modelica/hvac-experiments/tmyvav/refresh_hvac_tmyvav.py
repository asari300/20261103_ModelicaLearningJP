#!/usr/bin/env python3
"""手元の omc でレーダーの ReaderTMY3 と、小さな空調機の系統を実行し、結果の表を data/hvac-tmyvav-omc/ に書き直す（S235、hvac L3-6・L3-7）。

使い方（リポジトリ直下）: python3 src/Modelica/hvac-experiments/tmyvav/refresh_hvac_tmyvav.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_hvac_tmyvav.py）は書いた CSV から作り、omc を要らない
- 実行の前に idle CPU 40 % 以上・利用可能メモリ 3000 MB 以上を待つ（60 秒おき、最大 15 回。満たさなければ実行しない）。omc が 1 つでも動いていれば待つ
- omc には仮想メモリの上限 6 GB と timeout を掛ける。上限に当たったら、その段を「未実行（資源）」と記録して続ける
- 一時フォルダで buildModel し、実行体を -override で何度も動かす。ビルド物と合成の気象ファイルは終わったら消す（リポジトリには置かない）
- 合成の .mos（src/Python/hvac/tmyvav.py が作る）は一時フォルダにだけ書く。第三者の気象ファイル（Buildings に同梱のもの）は読むだけで、写さない。値の時系列は残さず、要約の数字だけを書く
- Buildings 12.1.2 と MSL 4.1.0 を版を指定して読み込む（CI の Buildings は v12.1.0）
"""
import csv
import datetime
import hashlib
import json
import math
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import tmyvav as tv  # noqa: E402

OUT = ROOT / 'data/hvac-tmyvav-omc'
MO = ROOT / 'src/Modelica/hvac-experiments/tmyvav/TmyVavExperiments.mo'
NE = 'TmyVavExperiments.'
DEN_URI = 'modelica://Buildings/Resources/weatherdata/USA_CO_Denver.Intl.AP.725650_TMY3.mos'
LIB_FILE = Path.home() / '.openmodelica/libraries/Buildings 12.1.2/Resources/weatherdata/USA_CO_Denver.Intl.AP.725650_TMY3.mos'
VMEM_LIMIT = 6 * 1024 ** 3      # virtual memory limit of every omc and simulation process
BUILD_TIMEOUT = 1200            # seconds for one omc script (translation and compilation)
RUN_TIMEOUT = 1200              # seconds for one simulation run
SAMPLE_DAYS = (79, 171, 354)    # zero-based days of the year stored at 10 minute steps (21 March, 21 June, 21 December)
INIT = {}                       # class name -> set of initialization messages


def limits():
    resource.setrlimit(resource.RLIMIT_AS, (VMEM_LIMIT, VMEM_LIMIT))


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


def run(cmd, cwd, timeout):
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, preexec_fn=limits)
    return done.returncode, done.stdout + done.stderr


def clean(text):
    """Drop paths, the user's home and the temporary folder from a message."""
    text = re.sub(r'/[^\s\]"]*/(\.openmodelica/libraries/)', r'\1', text)
    text = re.sub(r'(\.openmodelica/libraries/)[^\s]*?/([A-Za-z]+ [0-9.]+[^/]*)/', r'\1\2/', text)
    text = re.sub(r'\[[^\]\n]*\.mo:[0-9:\-]+:writable\]\s*', '', text)
    text = re.sub(r'/tmp/[^\s"\]]*/', '', text)
    text = re.sub(r'/[^\s"\]]*hvac-experiments/tmyvav/', '', text)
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
            'jacobian_evals': num(r'(\d+) evaluations of jacobian'), 'state_events': num(r'(\d+) state events'), 'time_events': num(r'(\d+) time events')}


def assertions(log):
    """Assertion messages of a run, without paths, one line each (first 4)."""
    out = []
    for m in re.finditer(r'The following assertion has been violated (?:during initialization )?at time ([0-9.]+)\n((?:\|[^\n]*\n)+)', log):
        body = ' '.join(l.split('|')[-1].strip() for l in m.group(2).splitlines())
        out.append(re.sub(r'\s+', ' ', clean(f't={m.group(1)}: {body}'))[:520])
    for m in re.finditer(r'LOG_ASSERT\s+\| error\s+\| ([^\n]*)', log):
        out.append('error: ' + clean(m.group(1)))
    seen = []
    for o in out:
        if o not in seen:
            seen.append(o)
    return seen[:4]


def exe(tmp, name):
    return str(Path(tmp) / name)


def run_exe(tmp, name, flags, tag, check=True):
    result = Path(tmp) / f'{tag}.csv'
    result.unlink(missing_ok=True)
    rc, log = run([exe(tmp, name), *flags, f'-r={result}', '-outputFormat=csv', '-lv', 'LOG_STATS'], tmp, RUN_TIMEOUT)
    m = re.search(r'The initialization finished successfully( with \d+ homotopy steps| without homotopy method)', log)
    if m:
        INIT.setdefault(name, set()).add('initialization finished successfully' + m.group(1))
    data = read_result(result) if result.is_file() else []
    if check and (rc != 0 or not data):
        raise SystemExit(f'run failed: {name} {flags}\n{log[-2000:]}')
    return rc, data, log


def at(data, t, tol=1e-6):
    """The rows of a result at time t (events can write a time twice; the last one is the settled value)."""
    rows = [r for r in data if abs(float(r['time']) - t) <= tol]
    return rows[-1] if rows else None


def main():
    guard('omc')
    OUT.mkdir(parents=True, exist_ok=True)
    omc_version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix='hvac_tmyvav_'))
    messages = []
    try:
        # 0. the synthetic weather files: the full year goes to the temporary folder only
        rows_syn = tv.synthetic_rows()
        table = tv.table_rows(rows_syn)
        full_text = tv.mos_text(table)
        short_text = tv.mos_text(tv.short_table(table, 3))
        (tmp / 'syn_year.mos').write_text(full_text, encoding='utf-8')
        (tmp / 'syn_3d.mos').write_text(short_text, encoding='utf-8')
        # 1. translate and build
        lines = ['loadModel(Modelica, {"4.1.0"}); getErrorString();', 'loadModel(Buildings, {"12.1.2"}); getErrorString();',
                 f'loadFile("{MO}"); getErrorString();', 'getVersion(Buildings);', 'getVersion(Modelica);', f'cd("{tmp}");']
        derived = [
            ('WeaDen', f'WeaYear(filNam=Modelica.Utilities.Files.loadResource(\\"{DEN_URI}\\"))'),
            ('WeaDenSky', f'WeaSkyHor(filNam=Modelica.Utilities.Files.loadResource(\\"{DEN_URI}\\"))'),
            ('WeaDenLong', f'WeaYear(filNam=Modelica.Utilities.Files.loadResource(\\"{DEN_URI}\\"))'),
            ('WeaSyn', f'WeaSynth(filNam=\\"{tmp}/syn_year.mos\\")'),
            ('WeaShort', f'WeaPlain(filNam=\\"{tmp}/syn_3d.mos\\")'),
            ('VavSweep', 'VavFixed(sweep=true)'),
        ]
        for new, base in derived:
            lines.append(f'loadString("model {new} = {NE}{base};"); getErrorString();')
        builds = [('WeaDen', 31536000, 8760), ('WeaDenSky', 31536000, 8760), ('WeaDenLong', 31536000 + 172800, 8760 + 48), ('WeaSyn', 31536000, 52560),
                  ('WeaShort', 345600, 96), ('VavSweep', 1, 100), (NE + 'DamperOnly', 1, 100), (NE + 'VavFixed', 600, 100), (NE + 'VavPi', 200, 100),
                  (NE + 'LoopRef', 10, 10), (NE + 'LoopNoRef', 10, 10)]
        for cls, stop, n in builds:
            lines.append(f'buildModel({cls}, stopTime={stop}, numberOfIntervals={n}, outputFormat="csv"); getErrorString();')
        (tmp / 'build.mos').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        rc, blog = run(['omc', str(tmp / 'build.mos')], tmp, BUILD_TIMEOUT)
        versions = re.findall(r'^"([0-9][^"]*)"$', blog, re.M)
        for m in re.finditer(r'^"(Warning:[^\n]*)', blog, re.M):
            messages.append('build: ' + clean(m.group(1))[:260])
        loop_noref_error = ''
        for cls, _, _ in builds:
            if not (tmp / cls).is_file():
                if cls == NE + 'LoopNoRef':
                    errs = re.findall(r'^"?(Error: Internal error[^\n]*)', blog, re.M)
                    loop_noref_error = ' / '.join(clean(e)[:200] for e in errs[:3])
                    messages.append('build LoopNoRef: ' + loop_noref_error)
                else:
                    raise SystemExit(f'build failed: {cls}\n{blog[-3000:]}')
        # 2. Denver (the Buildings weather file, read through its modelica:// URI; only summaries are stored)
        lib_tab = tv.parse_mos(LIB_FILE.read_text(encoding='utf-8'))
        _, den, log = run_exe(tmp, 'WeaDen', [], 'den')
        den_stats = stats(log)
        grid = {}
        for r in den:
            t = float(r['time'])
            if abs(t / 3600.0 - round(t / 3600.0)) < 1e-9:
                grid[round(t)] = r
        hours = sorted(grid)
        tk = [float(grid[t]['TDryBul']) - 273.15 for t in hours if t <= 31532400]
        last = den[-1]
        period = 31536000.0
        lib_t, lib_g, lib_d, lib_f = (tv.column(lib_tab, 2), tv.column(lib_tab, 9), tv.column(lib_tab, 10), tv.column(lib_tab, 11))
        dstat = [
            ('dry-bulb temperature mean', 'degC', float(last['eTem']) / period - 273.15, sum(lib_t) / len(lib_t)),
            ('dry-bulb temperature maximum (hourly grid)', 'degC', max(tk), max(lib_t)),
            ('dry-bulb temperature minimum (hourly grid)', 'degC', min(tk), min(lib_t)),
            ('global horizontal irradiation of a year', 'kWh/m2', float(last['eGlo']) / 3.6e6, sum(lib_g) / 1000.0),
            ('direct normal irradiation of a year', 'kWh/m2', float(last['eDir']) / 3.6e6, sum(lib_d) / 1000.0),
            ('diffuse horizontal irradiation of a year', 'kWh/m2', float(last['eDif']) / 3.6e6, sum(lib_f) / 1000.0),
        ]
        write_csv('den_year.csv', ['quantity', 'unit', 'omc', 'file'], [{'quantity': a, 'unit': b, 'omc': g(c), 'file': g(d)} for a, b, c, d in dstat])
        # sky temperature of the two options, and the Python copy of the formula
        _, dsky, log2 = run_exe(tmp, 'WeaDenSky', [], 'densky')
        g2 = {}
        for r in dsky:
            t = float(r['time'])
            if abs(t / 3600.0 - round(t / 3600.0)) < 1e-9:
                g2[round(t)] = r
        lib_ir = tv.column(lib_tab, 8)
        times = tv.column(lib_tab, 1)
        sky_rows = []
        d1 = max(abs(float(grid[t]['TBlaSky']) - tv.bld_sky_temperature(float(grid[t]['TDryBul']), float(grid[t]['TDewPoi']), float(grid[t]['nOpa']))) for t in hours if t <= 31532400)
        d2s = {}
        for shift in (0.0, 1800.0):
            d2s[shift] = max(abs(float(g2[t]['TBlaSky']) - tv.sky_from_ir(tv.interp_linear(times, lib_ir, t + shift))) for t in sorted(g2) if 3600 <= t <= 31532400 - 3600)
        for opt, gr in (('TemperaturesAndSkyCover', grid), ('HorizontalRadiation', g2)):
            vals = [float(gr[t]['TBlaSky']) - 273.15 for t in sorted(gr) if t <= 31532400]
            sky_rows.append({'option': opt, 'mean_degC': g(sum(vals) / len(vals)), 'min_degC': g(min(vals)), 'max_degC': g(max(vals)),
                             'python_copy_max_diff_K': g(d1) if opt == 'TemperaturesAndSkyCover' else '',
                             'python_ir_no_shift_max_diff_K': g(d2s[0.0]) if opt == 'HorizontalRadiation' else '',
                             'python_ir_shift_1800_max_diff_K': g(d2s[1800.0]) if opt == 'HorizontalRadiation' else ''})
        write_csv('den_sky.csv', ['option', 'mean_degC', 'min_degC', 'max_degC', 'python_copy_max_diff_K', 'python_ir_no_shift_max_diff_K', 'python_ir_shift_1800_max_diff_K'], sky_rows)
        # a run of 367 days: the weather repeats every 365 days
        _, long_, _ = run_exe(tmp, 'WeaDenLong', [], 'denlong')
        gl = {}
        for r in long_:
            t = float(r['time'])
            if abs(t / 3600.0 - round(t / 3600.0)) < 1e-9:
                gl[round(t)] = r
        wrap = max(abs(float(gl[t + 31536000]['TDryBul']) - float(gl[t]['TDryBul'])) for t in range(0, 48 * 3600, 3600))
        wrap_g = max(abs(float(gl[t + 31536000]['HGloHor']) - float(gl[t]['HGloHor'])) for t in range(0, 48 * 3600, 3600))
        write_csv('den_wrap.csv', ['quantity', 'value'], [{'quantity': 'max |T(t + 365 d) - T(t)|, first 48 h (K)', 'value': g(wrap)},
                                                             {'quantity': 'max |H(t + 365 d) - H(t)|, first 48 h (W/m2)', 'value': g(wrap_g)}])
        # 3. the synthetic year
        _, syn, log3 = run_exe(tmp, 'WeaSyn', [], 'syn')
        syn_stat = stats(log3)
        gs = {}
        for r in syn:
            t = float(r['time'])
            if abs(t / 600.0 - round(t / 600.0)) < 1e-9:
                gs[round(t)] = r
        last_row_t = 8759 * 3600
        truth = tv.Truth()
        acc = {'reader': [], 'akiNo': [], 'linSh': [], 'linNo': []}
        d_py = {'lin_T': 0.0, 'lin_G': 0.0, 'reader_vs_max0': 0.0, 'T_vs_akiNo': 0.0, 'alt_py': 0.0, 'dec_py': 0.0, 'solTim_py': 0.0}
        d_ref = {'alt_bld': 0.0, 'alt_ref_dec': 0.0, 'alt_ref_eot': 0.0, 'alt_both': 0.0}
        neg = 0
        min_aki = 0.0
        for t in sorted(gs):
            r = gs[t]
            G = float(r['HGloHor'])
            ak, ln = float(r['akiSh.y[2]']), float(r['linSh.y[2]'])
            alt_o = float(r['solAlt'])
            if t <= last_row_t:
                tr = truth.ghi(float(t))
                acc['reader'].append(G - tr)
                acc['akiNo'].append(float(r['akiNo.y[2]']) - tr)
                acc['linSh'].append(ln - tr)
                acc['linNo'].append(float(r['linNo.y[2]']) - tr)
                d_py['lin_T'] = max(d_py['lin_T'], abs(float(r['linNo.y[1]']) - tv.read_at(table, 2, float(t))))
                d_py['lin_G'] = max(d_py['lin_G'], abs(ln - tv.read_at(table, 9, float(t), 1800.0)))
                d_py['reader_vs_max0'] = max(d_py['reader_vs_max0'], abs(G - max(0.0, ak)))
                d_py['T_vs_akiNo'] = max(d_py['T_vs_akiNo'], abs(float(r['TDryBul']) - 273.15 - float(r['akiNo.y[1]'])))
                if ak < 0:
                    neg += 1
                    min_aki = min(min_aki, ak)
            d_py['alt_py'] = max(d_py['alt_py'], abs(alt_o - tv.bld_altitude(float(t))))
            d_py['dec_py'] = max(d_py['dec_py'], abs(float(r['solDec']) - tv.bld_declination(float(t))))
            d_py['solTim_py'] = max(d_py['solTim_py'], abs(float(r['solTim']) - tv.bld_solar_time(float(t), tv.LON, tv.TZ)))
            ref = tv.ref_altitude(float(t))
            dec_b, eot_b = tv.bld_declination(float(t)), tv.bld_equation_of_time(float(t))
            dec_r, eot_r = tv.ref_declination(float(t)), tv.ref_eot_seconds(float(t))
            d_ref['alt_bld'] = max(d_ref['alt_bld'], abs(alt_o - ref))
            d_ref['alt_ref_dec'] = max(d_ref['alt_ref_dec'], abs(tv.altitude_from(dec_r, eot_b, float(t)) - ref))
            d_ref['alt_ref_eot'] = max(d_ref['alt_ref_eot'], abs(tv.altitude_from(dec_b, eot_r, float(t)) - ref))
            d_ref['alt_both'] = max(d_ref['alt_both'], abs(tv.altitude_from(dec_r, eot_r, float(t)) - ref))
        srows = []
        for key, vals in acc.items():
            srows.append({'key': f'{key}_vs_truth_rms', 'value': g(math.sqrt(sum(x * x for x in vals) / len(vals))), 'unit': 'W/m2', 'n': len(vals)})
            srows.append({'key': f'{key}_vs_truth_max', 'value': g(max(abs(x) for x in vals)), 'unit': 'W/m2', 'n': len(vals)})
        for k, v in d_py.items():
            srows.append({'key': f'py_{k}', 'value': g(v), 'unit': 'rad' if k in ('alt_py', 'dec_py') else ('s' if k == 'solTim_py' else 'W/m2 or K'), 'n': len(gs)})
        for k, v in d_ref.items():
            srows.append({'key': f'ref_{k}_max_deg', 'value': g(math.degrees(v)), 'unit': 'deg', 'n': len(gs)})
        srows.append({'key': 'akiSh_negative_points', 'value': neg, 'unit': 'count', 'n': len(acc['reader'])})
        srows.append({'key': 'akiSh_minimum', 'value': g(min_aki), 'unit': 'W/m2', 'n': len(acc['reader'])})
        write_csv('syn_stats.csv', ['key', 'value', 'unit', 'n'], srows)
        # samples of three days at 10 minute steps
        samples = []
        for day in SAMPLE_DAYS:
            for t in range(day * 86400, (day + 1) * 86400, 600):
                r = gs[t]
                samples.append({'time': t, 'TDryBul_degC': g(float(r['TDryBul']) - 273.15), 'HGloHor': g(r['HGloHor']), 'linSh_G': g(r['linSh.y[2]']),
                                'akiNo_G': g(r['akiNo.y[2]']), 'akiSh_G': g(r['akiSh.y[2]']), 'linNo_G': g(r['linNo.y[2]']), 'solAlt_deg': g(math.degrees(float(r['solAlt']))),
                                'solTim_s': g(r['solTim']), 'solDec_deg': g(math.degrees(float(r['solDec'])))})
        write_csv('syn_samples.csv', ['time', 'TDryBul_degC', 'HGloHor', 'linSh_G', 'akiNo_G', 'akiSh_G', 'linNo_G', 'solAlt_deg', 'solTim_s', 'solDec_deg'], samples)
        # the end of the table: the hour after the last row
        tail = [{'time': t, 'TDryBul_degC': g(float(gs[t]['TDryBul']) - 273.15), 'linNo_T': g(gs[t]['linNo.y[1]'])} for t in (31532400, 31533000, 31534200, 31535400)]
        write_csv('syn_tail.csv', ['time', 'TDryBul_degC', 'linNo_T'], tail)
        # a file shorter than the simulation
        rc_s, short, log4 = run_exe(tmp, 'WeaShort', [], 'short', check=False)
        short_msgs = assertions(log4)
        messages += ['short synthetic file: ' + m for m in short_msgs]
        write_csv('syn_short.csv', ['rc', 'rows', 'last_time', 'first_message'],
                  [{'rc': rc_s, 'rows': len(short), 'last_time': g(short[-1]['time']) if short else '', 'first_message': short_msgs[0] if short_msgs else ''}])
        write_csv('syn_file.csv', ['quantity', 'value'], [{'quantity': 'rows', 'value': len(table)}, {'quantity': 'bytes', 'value': len(full_text.encode())},
                                                           {'quantity': 'sha256', 'value': hashlib.sha256(full_text.encode()).hexdigest()}])
        # 4. the air side
        # 4a. the damper alone
        _, dam, _ = run_exe(tmp, NE + 'DamperOnly', [], 'dam')
        write_csv('damper.csv', ['y', 'm_flow', 'kDam'], [{'y': g(1 - float(r['time'])), 'm_flow': g(r['m_flow']), 'kDam': g(r['kDam'])} for r in dam[::5]])
        # 4b. fixed speed, damper 2 closing
        cols = ['m1', 'm2', 'mFan', 'pNode', 'dpFan', 'PFan', 'VFan']
        _, sw, logs = run_exe(tmp, 'VavSweep', [], 'sweep')
        write_csv('sweep.csv', ['time', *cols], [{'time': g(r['time']), **{c: g(r[c]) for c in cols}} for r in sw[::5]])
        sweep_stats = stats(logs)
        # 4c. held duct pressure
        _, pi, logp = run_exe(tmp, NE + 'VavPi', [], 'pi')
        write_csv('pi.csv', ['time', *cols, 'ySpeed'], [{'time': g(r['time']), **{c: g(r[c]) for c in cols}, 'ySpeed': g(r['ySpeed'])} for r in pi[::2]])
        pi_stats = stats(logp)
        # 4d. sensible heat: steady rooms
        heat_cases = [('no heat gain', ''), ('2 kW and 1 kW', 'q1=2000,q2=1000'), ('2 kW and 1 kW, damper 2 at 0.4', 'q1=2000,q2=1000,y2=0.4')]
        rows = []
        for label, ov in heat_cases:
            _, d, lg = run_exe(tmp, NE + 'VavFixed', [f'-override={ov}'] if ov else [], 'heat_' + re.sub(r'\W+', '_', label))
            r = d[-1]
            rows.append({'case': label, 'time': g(r['time']), 'm1': g(r['m1']), 'm2': g(r['m2']), 'T1': g(r['T1']), 'T2': g(r['T2']), 'QCoil': g(r['QCoil']),
                         'PFan': g(r['PFan']), 'cpRoom': g(r['cpRoom']), 'cpSup': g(r['cpSup'])})
            messages += [f'heat {label}: ' + a for a in assertions(lg)]
        write_csv('heat.csv', ['case', 'time', 'm1', 'm2', 'T1', 'T2', 'QCoil', 'PFan', 'cpRoom', 'cpSup'], rows)
        # 4e. the nominal mass flow of the dampers
        rows = []
        for f in (0.5, 1.0, 2.0):
            _, d, lg = run_exe(tmp, NE + 'VavFixed', [f'-override=fDam={f}'], f'fdam_{f}')
            r = d[-1]
            rows.append({'fDam': g(f), **{c: g(r[c]) for c in cols}})
        write_csv('fdam.csv', ['fDam', *cols], rows)
        # 4f. closed loop with and without a pressure boundary
        rc_l, loop, lg = run_exe(tmp, NE + 'LoopRef', [], 'loopref', check=False)
        lr = loop[-1] if loop else None
        write_csv('loops.csv', ['case', 'built', 'm_flow', 'pRoom', 'message'],
                  [{'case': 'one pressure boundary', 'built': 1, 'm_flow': g(lr['m']) if lr else '', 'pRoom': g(lr['pRoom']) if lr else '', 'message': ''},
                   {'case': 'no pressure boundary', 'built': 0 if loop_noref_error else 1, 'm_flow': '', 'pRoom': '', 'message': loop_noref_error}])
        # 5. checkModel of the large example, under the same limits
        (tmp / 'chk.mos').write_text('loadModel(Modelica, {"4.1.0"}); getErrorString();\nloadModel(Buildings, {"12.1.2"}); getErrorString();\n'
                                     'checkModel(Buildings.Examples.VAVReheat.ASHRAE2006); getErrorString();\n', encoding='utf-8')
        guard('omc checkModel')
        done = subprocess.run(['/usr/bin/time', '-f', 'MAXRSS_KB=%M', 'omc', str(tmp / 'chk.mos')], cwd=tmp, capture_output=True, text=True, timeout=BUILD_TIMEOUT, preexec_fn=limits)
        clog = done.stdout + done.stderr
        rss = re.search(r'MAXRSS_KB=(\d+)', clog)
        m_ok = re.search(r'Check of ([\w.]+) completed successfully with (\d+) warning\(s\)\.\s+The model is globally balanced with (\d+) equation\(s\) and variable\(s\)\.\s+(\d+) of these are trivial', clog)
        warn_files = sorted(set(re.findall(r'\[[^\]\n]*?/((?:ThermalZones|HeatTransfer|Fluid|Examples)[A-Za-z/]*?\w+\.mo):\d+', clog)))
        write_csv('vavreheat.csv', ['quantity', 'value'], [
            {'quantity': 'class', 'value': m_ok.group(1) if m_ok else 'ASHRAE2006'},
            {'quantity': 'result', 'value': 'completed successfully' if m_ok else 'not completed: ' + clean(clog[-300:]).replace('\n', ' ')},
            {'quantity': 'warnings', 'value': m_ok.group(2) if m_ok else ''},
            {'quantity': 'equations (variables)', 'value': m_ok.group(3) if m_ok else ''},
            {'quantity': 'trivial equations', 'value': m_ok.group(4) if m_ok else ''},
            {'quantity': 'peak resident memory (MB)', 'value': int(rss.group(1)) // 1024 if rss else ''},
            {'quantity': 'files named by the warnings', 'value': ' '.join(warn_files)},
            {'quantity': 'virtual memory limit (GB)', 'value': VMEM_LIMIT // 1024 ** 3}])
        # 6. statistics and messages
        stat_rows = [{'run': 'Denver year (integrators)', **den_stats}, {'run': 'synthetic year (no states)', **syn_stat},
                     {'run': 'fixed speed sweep (no states)', **sweep_stats}, {'run': 'held pressure (PI)', **pi_stats}]
        write_csv('stats.csv', ['run', 'solver', 'steps', 'error_test_failures', 'jacobian_evals', 'state_events', 'time_events'], stat_rows)
        messages += [f'{name}: {msg}' for name, s in sorted(INIT.items()) for msg in sorted(s)]
        (OUT / 'messages.txt').write_text('\n'.join(sorted(set(messages))) + '\n', encoding='utf-8')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    prov = {
        'omc': omc_version, 'buildings': versions[0] if versions else 'see messages', 'msl': versions[1] if len(versions) > 1 else 'see messages',
        'date': datetime.date.today().isoformat(),
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin); Buildings v12.1.0 (the version CI uses)',
        'command': 'python3 src/Modelica/hvac-experiments/tmyvav/refresh_hvac_tmyvav.py',
        'models': 'src/Modelica/hvac-experiments/tmyvav/TmyVavExperiments.mo; derived classes (file names, sweep) are made with loadString in the script',
        'weather': 'Denver: the file of Buildings 12.1.2 read through its modelica:// URI, only summaries are stored; synthetic: made by src/Python/hvac/tmyvav.py in the temporary folder, only the sha256 and the samples are stored',
        'resources': 'every omc and simulation process ran with a virtual memory limit of 6 GB and a timeout; wall times are not stored',
        'default_solver_of_this_omc': 'cvode for models with states, euler for models without; the solver of each run is written in stats.csv',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
