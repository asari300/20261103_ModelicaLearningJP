#!/usr/bin/env python3
"""手元の omc で、壁のモデルを大きさ・書き方・method・許容・結果ファイル・C の最適化を替えて動かし、段ごとの時間を data/language-performance/runs.csv に足す（S291、language L2-13）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/tools/refresh_performance.py <グループ> [--probe]
  グループ: write（WallWritten.mo を作り直す。omc は動かさない）、size、form、method、format、cflags、profile、cpu
  --probe: 結果を runs.csv に足さず、omc が印字した文字列をそのまま data/cache/s291/ に書く（書式を見るため。omc の実行には数える）
- 時間を測る実行の前に、静かな機械かを見る: idle 70 % 以上・load average 2 以下・空き 3000 MB 以上・omc も validate_all も（このリポジトリの）node も動いていない。
  満たさなければ 60 秒待って見直し（最大 20 回）、それでも満たさなければ「負荷あり」と書いて実行する（行の load_state）
- 1 回の実行は omc_run.run_language_model（cflags の実行だけ query_language_model）。同じ設定を rep = 1..3 と繰り返す。行は runs.csv に 1 回ごと追記する（試験は読むだけで omc を呼ばない）
- 時間は版・機械・ほかの負荷で変わる。値を試験で照合するのは、版に依らない関係だけ
"""
import csv
import datetime
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import omc_run as O  # noqa: E402
import performance as P  # noqa: E402

OUT = ROOT / 'data/language-performance'
CACHE = ROOT / 'data/cache/s291'
RUNS = OUT / 'runs.csv'
COLUMNS = ['seq', 'group', 'model', 'share', 'N', 'method', 'tolerance', 'intervals', 'format', 'flags', 'cflags', 'rep', 'load_state', 'idle', 'load1', 'avail_mb', 'omc',
           *P.TIMES, 'exe_total', 'solver_s', 'steps', 'f_calls', 'jac_evals', 'jac_time', 'error_test_failures', 'rows', 'result_bytes', 'equations', 'variables', 'ok']
STOP = 7200
STATS = '-lv=LOG_STATS'
INTERVALS = 120
TOL = 1e-10
REPEATS = 3
LATER = 'ida'          # the second method (probed on the version that is run; the group `method` says which)


def state():
    """The numbers the quiet condition looks at (S291's brief): idle %, load average (1 min), available MB, and whether omc, the core run or this repository's node run."""
    top = subprocess.run(['top', '-bn1'], capture_output=True, text=True).stdout.splitlines()[2]
    idle = float(re.search(r'([0-9.]+) id', top).group(1))
    load = float(Path('/proc/loadavg').read_text().split()[0])
    avail = int(subprocess.run(['free', '-m'], capture_output=True, text=True).stdout.splitlines()[1].split()[6])
    busy = {name: subprocess.run(['pgrep', *flag, pat], capture_output=True).returncode == 0
            for name, flag, pat in (('omc', ['-x'], 'omc'), ('core', ['-f'], 'validate_all'), ('node', ['-f'], 'ModelicaLearningJP.*node'))}
    return {'idle': idle, 'load': load, 'avail': avail, 'busy': [k for k, v in busy.items() if v]}


def quiet(s):
    return s['idle'] >= 70 and s['load'] <= 2 and s['avail'] >= 3000 and not s['busy']


PROBING = "--probe" in sys.argv
GAVE_UP = []          # once 20 looks (60 s apart) found no quiet machine, the later runs of this process do not wait again: they are written as 負荷あり (or 静か, if they happen to be quiet)


def wait_for_quiet(label):
    s = state()
    for attempt in range(0 if (GAVE_UP or PROBING) else 20):
        if quiet(s):
            return s, '静か'
        print(f'{label}: waiting {s}, attempt {attempt + 1}/20', flush=True)
        time.sleep(60)
        s = state()
    if not quiet(s):
        GAVE_UP.append(label)
    return s, '静か' if quiet(s) else '負荷あり'


def next_seq():
    if not RUNS.is_file():
        return 1
    with RUNS.open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    return max([int(r['seq']) for r in rows] + [0]) + 1


def append(row):
    OUT.mkdir(parents=True, exist_ok=True)
    new = not RUNS.is_file()
    with RUNS.open('a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator='\n')
        if new:
            w.writeheader()
        w.writerow(row)


def g(x):
    return '' if x is None else f'{x:.6g}'


def record(group, model, share, n, method, tol, intervals, fmt, flags, cflags, rep, probe, st, load_state, out, raw_stdout, raw_msgs):
    times = P.parse_times(raw_stdout)
    stats = P.parse_stats(raw_msgs + '\n' + raw_stdout)
    res = out.get('result')
    chk = out['check']
    row = {'seq': next_seq(), 'group': group, 'model': model, 'share': share, 'N': n, 'method': method, 'tolerance': f'{tol:g}', 'intervals': intervals, 'format': fmt, 'flags': flags,
           'cflags': cflags, 'rep': rep, 'load_state': load_state, 'idle': f"{st['idle']:.1f}", 'load1': f"{st['load']:.2f}", 'avail_mb': st['avail'], 'omc': out['omc'],
           **{k: g(v) for k, v in times.items()}, 'exe_total': g(stats['exe_total']), 'solver_s': g(stats['solver_s']), 'jac_time': g(stats['jac_time']), 'steps': stats['steps'] if stats['steps'] is not None else '', 'f_calls': stats['f_calls'] if stats['f_calls'] is not None else '',
           'jac_evals': stats['jac_evals'] if stats['jac_evals'] is not None else '', 'error_test_failures': stats['error_test_failures'] if stats['error_test_failures'] is not None else '',
           'rows': len(res['time']) if res else '', 'result_bytes': len(out['result_bytes']) if out.get('result_bytes') else '',
           'equations': chk['equations'] if chk['equations'] is not None else '', 'variables': chk['variables'] if chk['variables'] is not None else '', 'ok': int(out['ok'])}
    if probe:
        (CACHE / f'probe_{group}_{model}_{n}.txt').write_text('\n'.join(['== stdout ==', out['omc_stdout'], '== sim_messages ==', out['sim_messages'], '== row ==', json.dumps(row, ensure_ascii=False)]), encoding='utf-8')
    else:
        append(row)
    return row


def run_one(group, model, share, n, *, mods=True, method='dassl', tol=TOL, intervals=INTERVALS, fmt='csv', flags=STATS, rep=1, probe=False):
    st, load_state = wait_for_quiet(f'{group} {model} N={n}')
    mods = f'N={n}' if mods else ''
    t0 = time.time()
    out = O.run_language_model(share, model, mods=mods, stop_time=STOP, tolerance=tol, intervals=intervals, method=method, flags=flags, output_format=fmt, result_bytes=True)
    wall = time.time() - t0
    row = record(group, model, share, n, method, tol, intervals, fmt, flags, '', rep, probe, st, load_state, out, out['omc_stdout'], out['sim_messages'])
    if '-cpu' in flags and out['result'] and not probe:
        # -cpu puts the cpu time into the result file as a column named $cpuTime (simulation-flags page).  Keep what the column looks like, not the 200 temperatures
        res = out['result']
        cols = [c for c in res if c.startswith('$')]
        (OUT / 'cpu.json').write_text(json.dumps({'columns_with_dollar': cols, 'columns': len(res), 'rows': len(res['time']),
                                                   **({'cpuTime_first': res[cols[0]][0], 'cpuTime_last': res[cols[0]][-1], 'time_last': res['time'][-1]} if cols else {})}, indent=2) + '\n', encoding='utf-8')
    print(f"{group} {model} N={n} {method} tol={tol:g} int={intervals} {fmt} rep={rep}: ok={row['ok']} total={row['timeTotal']} sim={row['timeSimulation']} steps={row['steps']} wall={wall:.1f}s state={load_state}", flush=True)
    return row


def run_cflags(n, cflags, rep, probe=False):
    """C のコンパイルの旗。run_language_model は simulate の cflags を渡せないので、query_language_model に simulate の文を書く（omc_run.py は変えない）"""
    st, load_state = wait_for_quiet(f'cflags {cflags!r} rep {rep}')
    cf = f', cflags="{cflags}"' if cflags is not None else ''
    stmts = [f'loadString("model W = WallDirect(N={n});")', 'getCFlags()',
             f'simulate(W, stopTime={STOP}, tolerance={TOL:g}, numberOfIntervals={INTERVALS}, method="dassl", simflags="{STATS}", outputFormat="csv", fileNamePrefix="run"{cf})']
    t0 = time.time()
    out = O.query_language_model('arrays', 'WallDirect', stmts)
    wall = time.time() - t0
    text = out['outputs'][2]
    times = P.parse_times(text)
    stats = P.parse_stats(text)
    row = {'seq': next_seq(), 'group': 'cflags', 'model': 'WallDirect', 'share': 'arrays', 'N': n, 'method': 'dassl', 'tolerance': f'{TOL:g}', 'intervals': INTERVALS, 'format': 'csv',
           'flags': STATS, 'cflags': cflags if cflags is not None else '(omc の既定)', 'rep': rep, 'load_state': load_state, 'idle': f"{st['idle']:.1f}", 'load1': f"{st['load']:.2f}",
           'avail_mb': st['avail'], 'omc': out['omc'], **{k: g(v) for k, v in times.items()}, 'exe_total': g(stats['exe_total']), 'solver_s': g(stats['solver_s']), 'jac_time': g(stats['jac_time']), 'steps': stats['steps'] or '', 'f_calls': stats['f_calls'] or '', 'jac_evals': stats['jac_evals'] or '',
           'error_test_failures': stats['error_test_failures'] if stats['error_test_failures'] is not None else '', 'rows': '', 'result_bytes': '', 'equations': '', 'variables': '', 'ok': int(times['timeTotal'] is not None)}
    if probe:
        (CACHE / f'probe_cflags_{n}.txt').write_text('\n'.join(['== outputs =='] + out['outputs'] + ['== row ==', json.dumps(row, ensure_ascii=False)]), encoding='utf-8')
    else:
        append(row)
    print(f"cflags {cflags!r} rep={rep}: getCFlags={out['outputs'][1]!r} total={row['timeTotal']} compile={row['timeCompile']} sim={row['timeSimulation']} wall={wall:.1f}s state={load_state}", flush=True)
    return row


def run_profile_files(n=50, probe=False):
    """プロファイラの出力の中身。WallLoop（非線形の表面の釣り合いが 1 つ）を --profiling=blocks+html で動かし、できたファイルを data/language-performance/profile/ に写す。
    run_language_model は作業フォルダのファイルを返さないので、query_language_model に simulate の文を書く（omc_run.py は変えない）"""
    st, load_state = wait_for_quiet('profile files')
    stmts = ['setCommandLineOptions("--profiling=blocks+html")', f'loadString("model W = WallLoop(N={n});")',
             f'simulate(W, stopTime={STOP}, tolerance={TOL:g}, numberOfIntervals={INTERVALS}, method="dassl", simflags="{STATS}", outputFormat="csv", fileNamePrefix="run")']
    names = ('run_prof.json', 'run_prof.html', 'run_prof.xml')
    out = O.query_language_model('tools', 'WallLoop', stmts, files=names)
    text = out['outputs'][2]
    times = P.parse_times(text)
    stats = P.parse_stats(text)
    dest = OUT / 'profile'
    if not probe:
        dest.mkdir(parents=True, exist_ok=True)
    for name in names:
        body = out['files'][name]
        print(name, None if body is None else len(body))
        if body is not None and not probe:
            (dest / name).write_text(O.scrub(body), encoding='utf-8')
    (CACHE / 'probe_profile_files.txt').write_text('\n'.join(out['outputs']), encoding='utf-8')
    row = {'seq': next_seq(), 'group': 'profile_files', 'model': 'WallLoop', 'share': 'tools', 'N': n, 'method': 'dassl', 'tolerance': f'{TOL:g}', 'intervals': INTERVALS, 'format': 'csv',
           'flags': STATS + ' --profiling=blocks+html', 'cflags': '', 'rep': 1, 'load_state': load_state, 'idle': f"{st['idle']:.1f}", 'load1': f"{st['load']:.2f}", 'avail_mb': st['avail'],
           'omc': out['omc'], **{k: g(v) for k, v in times.items()}, 'exe_total': g(stats['exe_total']), 'solver_s': g(stats['solver_s']), 'jac_time': g(stats['jac_time']), 'steps': stats['steps'] or '',
           'f_calls': stats['f_calls'] or '', 'jac_evals': stats['jac_evals'] or '', 'error_test_failures': stats['error_test_failures'] if stats['error_test_failures'] is not None else '',
           'rows': '', 'result_bytes': '', 'equations': '', 'variables': '', 'ok': int(times['timeTotal'] is not None)}
    if not probe:
        append(row)
    print('profile files', row['timeTotal'], row['steps'])


def write_provenance():
    """provenance.json: how the record was made.  The counts come from runs.csv; the unrecorded omc calls (the help texts and the three probes that fixed the way to call omc) are written by hand."""
    with RUNS.open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    cpu = next((l.split(':', 1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')), '')
    unrecorded = {'probe of the -cpu run (format of what omc prints)': 1, 'probe of the cflags runs (-O0 and the default)': 2}
    short = {'omc --help=topics, debug, profiling, cflags (not a topic), omc': 5, 'omc --version by hand': 1}
    (OUT / 'provenance.json').write_text(json.dumps({
        'omc': sorted({r['omc'] for r in rows}), 'msl': O.MSL, 'date': datetime.date.today().isoformat(), 'cpu': cpu,
        'command': 'python3 src/Modelica/language-experiments/tools/refresh_performance.py <group>   (write, size, form, formfor, method, format, cflags, profile, profile_files, cpu)',
        'models': 'arrays/WallDirect.mo, arrays/WallSlice.mo (as they are), tools/WallWritten.mo (generated by performance.written_wall), tools/WallLoop.mo',
        'runs': len(rows), 'runs_by_group': {g: sum(r['group'] == g for r in rows) for g in sorted({r['group'] for r in rows})},
        'omc_calls': {'model runs recorded in runs.csv': len(rows), **unrecorded, 'model runs in all': len(rows) + sum(unrecorded.values()), **short,
                      'all, counting the short calls too': len(rows) + sum(unrecorded.values()) + sum(short.values())},
        'note_version_calls': 'each run_language_model or query_language_model also starts omc once more with --version (omc_run.omc_version); these short calls are not counted above',
        'load_state': {k: sum(r['load_state'] == k for r in rows) for k in sorted({r['load_state'] for r in rows})},
        'quiet_condition': 'idle >= 70 %, load average (1 min) <= 2, available memory >= 3000 MB, no omc, no validate_all.py and no node of this repository running; checked before every run (state() in refresh_performance.py)',
        'quiet_range': {'idle_min': min(float(r['idle']) for r in rows), 'load1_max': max(float(r['load1']) for r in rows), 'avail_mb_min': min(int(r['avail_mb']) for r in rows)},
        'repeats': 'size and form: 3 repeats; cflags: 2; method, format, cpu, profile, profile_files: 1 (the budget of 40 omc calls)',
        'times': 'seconds of wall clock, read from the SimulationResult record that simulate prints; they change with the version, the machine and the other load. Tests check relations only (sum of stages <= total, counts, monotone steps), never a time',
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). Nothing in this record was run on it',
        'profile': 'profile/run_prof.json and run_prof.xml are what omc 1.28.0-dev.beta.2 wrote for WallLoop N = 50 with --profiling=blocks+html; the html (it needs thumbnail SVGs omc also writes) is not kept; paths in the xml are replaced by <REPO>',
    }, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def main(argv):
    group = argv[1]
    probe = '--probe' in argv
    CACHE.mkdir(parents=True, exist_ok=True)
    if group == 'provenance':
        write_provenance()
        return
    if group == 'write':
        (HERE / 'WallWritten.mo').write_text(P.written_wall(), encoding='utf-8')
        return
    if group == 'size':
        for n in (10, 50, 200, 800):
            for rep in range(1, 1 + (1 if probe else REPEATS)):
                run_one('size', 'WallDirect', 'arrays', n, rep=rep, probe=probe)
    elif group == 'form':
        for model, share in (('WallSlice', 'arrays'), ('WallWritten', 'tools')):
            for rep in range(1, 1 + (1 if probe else REPEATS)):
                run_one('form', model, share, P.WALL_N, mods=model == 'WallSlice', rep=rep, probe=probe)
    elif group == 'formfor':
        # the `for` form again, in the same stretch of time as WallSlice and WallWritten (the first N = 200 runs of the size group came earlier, and omc's compile time drifted by about 10 % between the two stretches)
        for rep in range(1, 1 + (1 if probe else REPEATS)):
            run_one('form', 'WallDirect', 'arrays', P.WALL_N, rep=rep, probe=probe)
    elif group == 'method':
        for method, tol in ((LATER, TOL), ('dassl', 1e-6), (LATER, 1e-6)):
            run_one('method', 'WallDirect', 'arrays', P.WALL_N, method=method, tol=tol, probe=probe)
    elif group == 'format':
        for fmt, intervals in (('mat', INTERVALS), ('csv', 6000), ('mat', 6000)):
            run_one('format', 'WallDirect', 'arrays', P.WALL_N, fmt=fmt, intervals=intervals, probe=probe)
    elif group == 'cflags':
        for cflags in ('-O0', None):
            for rep in range(1, 1 + (1 if probe else 2)):
                run_cflags(P.WALL_N, cflags, rep, probe)
    elif group == 'profile':
        st, load_state = wait_for_quiet('profile')
        out = O.run_language_model('arrays', 'WallDirect', mods=f'N={P.WALL_N}', stop_time=STOP, tolerance=TOL, intervals=INTERVALS, method='dassl', flags=STATS, options='--profiling=blocks', result_bytes=True)
        r = record('profile', 'WallDirect', 'arrays', P.WALL_N, 'dassl', TOL, INTERVALS, 'csv', STATS + ' --profiling=blocks', '', 1, probe, st, load_state, out, out['omc_stdout'], out['sim_messages'])
        print('profile', r['timeTotal'], r['timeSimulation'], out['sim_messages'][-300:])
    elif group == 'profile_files':
        run_profile_files(probe=probe)
    elif group == 'cpu':
        run_one('cpu', 'WallDirect', 'arrays', P.WALL_N, flags=STATS + ' -cpu', probe=probe)
    else:
        raise SystemExit(f'unknown group {group}')


if __name__ == '__main__':
    main(sys.argv)
