#!/usr/bin/env python3
"""手元の Rumoca（v0.10.4 の CLI）で `--solver` と許容誤差と出力間隔を切り替えて実行し、結果の表を data/solver-rumoca/ に書き直す（S135、L3-4）。

使い方（リポジトリ直下）: python3 src/Modelica/solver-experiments/refresh_solver_rumoca.py --rumoca <rumoca の実行ファイル>
- 実行ファイルの SHA-256 が CI の `rumoca` ジョブの固定値（v0.10.4）と違えば止まる。新しい版は入れない・試さない
- Rumoca を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_solver_rumoca.py）は書いた CSV から作り、Rumoca を要らない
- 標準ライブラリだけで動く。作業用の出力とキャッシュは一時フォルダに置き、コミットしない
- 実行時間は回ごとに変わる。CSV の wall_s は 2 桁に丸めた目安で、ページの数値の根拠にはしない（桁と大小だけ見る）
"""
import argparse
import csv
import datetime
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import fig_room_control as room  # noqa: E402

OUT = ROOT / 'data/solver-rumoca'
PINNED_SHA256 = '1b99d867b62240955feb980af1ef0aa5cf35f8b0901e248b533f57f4879b216b'   # .github/workflows/ci.yml の RUMOCA_SHA256
PINNED_VERSION = 'rumoca 0.10.4'
TIMEOUT = 400
SOLVERS = ('auto', 'bdf', 'rk-like', 'velimplicit')
TOLERANCES = ('1e-3', '1e-4', '1e-5', '1e-6', '1e-7', '1e-8', '1e-9', '1e-10')

PKG = ROOT / 'src/Modelica/ModelicaLearningJP/package.mo'
SOLVER_EXP = ROOT / 'src/Modelica/solver-experiments/SolverExperiments.mo'
RUMOCA_EXP = ROOT / 'src/Modelica/solver-experiments/RumocaExperiments.mo'
DECAY = ROOT / 'src/Modelica/rumoca/Decay.mo'

# 名前 -> (ファイル, モデル, 終了時刻, 出力間隔)
MODELS = {
    'Decay': (DECAY, 'Decay', 10.0, 0.1),
    'RC': (PKG, 'ModelicaLearningJP.RC', 5.0, 0.01),
    'Stiff2': (SOLVER_EXP, 'SolverExperiments.Stiff2', 5.0, 0.01),
    'RoomControl': (PKG, 'ModelicaLearningJP.RoomControl', 86400.0, 60.0),
}

COLUMNS = {
    'runs.csv': ('model', 'solver', 'dt', 'completed', 'rows', 'max_error', 'same_as_bdf', 'same_as_rk_like', 'switches', 'switch_time_error_s', 'wall_s', 'note'),
    'tolerance.csv': ('model', 'solver', 'how', 'tolerance', 'completed', 'max_error'),
    'dt.csv': ('model', 'solver', 'dt', 'rows', 'max_error', 'value_at_1s'),
    'events.csv': ('model', 'solver', 'completed', 'rows', 'switches', 'first_event_time_error_s', 'max_switch_time_error_s', 'last_value', 'note'),
    'vdp.csv': ('solver', 'completed', 'rows', 'x_end', 'y_end', 'wall_s', 'note'),
    'dae.csv': ('model', 'solver', 'completed', 'rows', 'columns', 'max_error', 'constraint_residual', 'integrated_by_solve', 'note'),
    'flags.csv': ('case', 'args', 'exit_code', 'rows', 'note'),
}


def run_rumoca(rumoca, cache, mo, model, args, out_csv):
    """1 回実行する。(終了コード, 標準エラーと標準出力, 行の辞書のリスト, 秒) を返す。"""
    out_csv.unlink(missing_ok=True)
    cmd = [str(rumoca), '--cache-dir', str(cache), 'sim', str(mo), '--model', model, *args, '-o', str(out_csv)]
    t0 = time.perf_counter()
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
        rc, text = done.returncode, done.stdout + done.stderr
    except subprocess.TimeoutExpired:
        rc, text = -1, 'timeout'
    wall = time.perf_counter() - t0
    rows = []
    if rc == 0 and out_csv.is_file():
        with out_csv.open(newline='') as f:
            rows = list(csv.DictReader(f))
    return rc, text, rows, wall


def clean(text, *paths):
    """標準エラーの 1 行目の要点。実行環境のパスを入れない。"""
    text = re.sub(r'\x1b\[[0-9;]*m', '', text)
    lines = [re.sub(r'^[\s│]+', '', l) for l in text.splitlines() if l.strip(' \t│')]
    idx = next((i for i, l in enumerate(lines) if re.search(r'\[EX\d+\]', l)), None)
    if idx is None:
        idx = next((i for i, l in enumerate(lines) if re.search(r'error|failed|too small|timeout', l, re.I)), 0)
    pick = lines[idx] if lines else ''
    if idx is not None and idx + 1 < len(lines) and re.search(r'EX\d+', pick) and not lines[idx + 1].startswith('['):
        pick += ' ' + lines[idx + 1]
    for p in paths:
        pick = pick.replace(str(p), '<path>')
    return re.sub(r'/(?:home|tmp|Users)/\S*', '<path>', pick).strip()[:130]


def fnum(x):
    return f'{x:.4g}'


def stop_ok(rows, t_end):
    return [r for r in rows if float(r['time']) <= t_end + 1e-9]


def exact_error(name, rows, t_end):
    worst = 0.0
    segs = room.segments() if name == 'RoomControl' else None
    for r in stop_ok(rows, t_end):
        t = float(r['time'])
        if name == 'Decay':
            diffs = [float(r['x']) - math.exp(-0.1 * t)]
        elif name == 'RC':
            diffs = [float(r['v']) - (1 - math.exp(-t))]
        elif name == 'Stiff2':
            diffs = [float(r['a']) - math.exp(-t), float(r['b']) - 1000 / 999 * (math.exp(-t) - math.exp(-1000 * t))]
        else:
            diffs = [float(r['T']) - room.at(segs, min(t, t_end))[0]]
        if not all(math.isfinite(d) for d in diffs):
            return math.inf
        worst = max(worst, max(abs(d) for d in diffs))
    return worst


def switch_times(rows, column):
    """離散変数の列が変わる行の時刻（出力に現れるイベントの行）。"""
    out = []
    for a, b in zip(rows, rows[1:]):
        if a[column] != b[column]:
            out.append(float(b['time']))
    return out


def exact_hysteresis(t0_value, tau, on_ss, off_ss, hi, lo, start_on, t_end):
    """ヒステリシスつきの 1 状態系の、厳密な切替時刻。"""
    t, temp, on, times = 0.0, t0_value, start_on, []
    while True:
        ss = on_ss if on else off_ss
        target = hi if on else lo
        if abs(ss - target) < 1e-12 or (ss - target) * (ss - temp) <= 0:
            return times
        t += tau * math.log((ss - temp) / (ss - target))
        if t >= t_end:
            return times
        times.append(t)
        temp, on = target, not on


def match_error(found, exact):
    """見つけた切替時刻と厳密な切替時刻を順に突き合わせた最大の差。個数が違えば inf。"""
    if len(found) != len(exact):
        return math.inf
    return max((abs(a - b) for a, b in zip(found, exact)), default=0.0)


def same(a, b):
    return 'yes' if a is not None and b is not None and a == b else 'no'


def write_csv(name, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLUMNS[name])
        w.writerows([r.get(c, '') for c in COLUMNS[name]] for r in rows)


def part_runs(rumoca, cache, work):
    rows = []
    for name, (mo, model, t_end, dt) in MODELS.items():
        outputs = {}
        recs = {}
        for solver in SOLVERS:
            csv_path = work / f'{name}_{solver}.csv'
            rc, text, data, wall = run_rumoca(rumoca, cache, mo, model, ['--t-end', f'{t_end:g}', '--dt', f'{dt:g}', '--solver', solver], csv_path)
            ok = rc == 0 and len(data) > 0
            outputs[solver] = csv_path.read_bytes() if ok else None
            err = exact_error(name, data, t_end) if ok else None
            rec = {'model': name, 'solver': solver, 'dt': f'{dt:g}', 'completed': 'yes' if ok else 'no', 'rows': len(data) if ok else '',
                   'max_error': ('inf' if err is not None and not math.isfinite(err) else fnum(err)) if ok else '',
                   'wall_s': f'{wall:.2g}', 'note': '' if ok else clean(text, ROOT, work)}
            if ok and name == 'RoomControl':
                found = switch_times(data, 'heater')
                # 出力にはイベントの直前と直後の 2 行が並ぶ。厳密な切替時刻と最も近い行を取る
                exact = [seg[2] for seg in room.segments()[:-1]]
                rec['switches'] = len(found) if len(found) == len(exact) else f'{len(found)}（厳密 {len(exact)}）'
                rec['switch_time_error_s'] = fnum(match_error(found, exact))
            recs[solver] = rec
            rows.append(rec)
            print(f'runs {name} {solver}: completed={rec["completed"]} rows={rec["rows"]} err={rec["max_error"]} {rec["note"]}')
        for solver in SOLVERS:
            recs[solver]['same_as_bdf'] = same(outputs[solver], outputs['bdf'])
            recs[solver]['same_as_rk_like'] = same(outputs[solver], outputs['rk-like'])
    write_csv('runs.csv', rows)


def part_tolerance(rumoca, cache, work):
    rows = []
    for name in ('RC', 'Stiff2'):
        mo, model, t_end, dt = MODELS[name]
        for solver in ('bdf', 'rk-like'):
            cases = [('default', '')] + [('--rtol --atol', t) for t in TOLERANCES]
            if name == 'Stiff2' and solver == 'bdf':
                cases += [('--rtol only', '1e-8'), ('--atol only', '1e-8')]
            for how, tol in cases:
                flags = {'default': [], '--rtol --atol': ['--rtol', tol, '--atol', tol], '--rtol only': ['--rtol', tol], '--atol only': ['--atol', tol]}[how]
                rc, text, data, _ = run_rumoca(rumoca, cache, mo, model, ['--t-end', f'{t_end:g}', '--dt', f'{dt:g}', '--solver', solver, *flags], work / 't.csv')
                ok = rc == 0 and len(data) > 0
                rows.append({'model': name, 'solver': solver, 'how': how, 'tolerance': tol or '(1e-6)', 'completed': 'yes' if ok else 'no',
                             'max_error': fnum(exact_error(name, data, t_end)) if ok else ''})
    # experiment 注釈の Tolerance と Solver と StopTime が、直接の実行で効くか。Stiff2 の注釈を書き換えた写しで見る
    text = SOLVER_EXP.read_text(encoding='utf-8')
    assert 'annotation(experiment(StopTime=5));' in text
    for how, ann, solver_flag in (('experiment(Tolerance=1e-8)', 'experiment(StopTime=5, Tolerance=1e-8)', 'bdf'),
                                   ('experiment(Tolerance=1e-8)', 'experiment(StopTime=5, Tolerance=1e-8)', 'rk-like')):
        path = work / 'Ann.mo'
        path.write_text(text.replace('experiment(StopTime=5)', ann), encoding='utf-8')
        rc, out, data, _ = run_rumoca(rumoca, cache, path, 'SolverExperiments.Stiff2', ['--t-end', '5', '--dt', '0.01', '--solver', solver_flag], work / 't.csv')
        ok = rc == 0 and len(data) > 0
        rows.append({'model': 'Stiff2', 'solver': solver_flag, 'how': how, 'tolerance': '1e-8', 'completed': 'yes' if ok else 'no',
                     'max_error': fnum(exact_error('Stiff2', data, 5.0)) if ok else ''})
    write_csv('tolerance.csv', rows)


def part_flags(rumoca, cache, work):
    """旗の値と experiment 注釈の効き方。"""
    rows = []
    mo, model = SOLVER_EXP, 'SolverExperiments.Stiff2'
    base = ['--t-end', '5', '--dt', '0.01']
    for case, args in (('solver euler', ['--solver', 'euler']), ('solver dopri5', ['--solver', 'dopri5']), ('solver BDF', ['--solver', 'BDF']),
                       ('solver velimplicit', ['--solver', 'velimplicit']), ('dt 0', ['--dt', '0', '--t-end', '5']), ('rtol 0', ['--rtol', '0'] + base)):
        a = args if case in ('dt 0', 'rtol 0') else base + args
        rc, text, data, _ = run_rumoca(rumoca, cache, mo, model, a, work / 't.csv')
        rows.append({'case': case, 'args': ' '.join(args), 'exit_code': rc, 'rows': len(data) if rc == 0 else '', 'note': '' if rc == 0 else clean(text, ROOT, work)})
    # 注釈: StopTime（--t-end なし）、Solver
    src = SOLVER_EXP.read_text(encoding='utf-8')
    for case, ann, args in (('annotation StopTime=5, no --t-end', 'experiment(StopTime=5)', ['--dt', '0.01']),
                            ('annotation Solver=rk-like, no --solver', 'experiment(StopTime=5, Solver="rk-like")', ['--t-end', '5', '--dt', '0.01'])):
        path = work / 'Ann.mo'
        path.write_text(src.replace('experiment(StopTime=5)', ann), encoding='utf-8')
        rc, text, data, _ = run_rumoca(rumoca, cache, path, model, args, work / 'ann.csv')
        note = ''
        if rc == 0 and 'Solver' in ann:
            ref = {}
            for s in ('bdf', 'rk-like'):
                run_rumoca(rumoca, cache, mo, model, base + ['--solver', s], work / f'ref_{s}.csv')
                ref[s] = (work / f'ref_{s}.csv').read_bytes()
            got = (work / 'ann.csv').read_bytes()
            note = 'output equals --solver rk-like' if got == ref['rk-like'] else ('output equals --solver bdf' if got == ref['bdf'] else 'output equals neither')
        elif rc == 0:
            note = f'last time {data[-1]["time"]}'
        rows.append({'case': case, 'args': ' '.join(args), 'exit_code': rc, 'rows': len(data) if rc == 0 else '', 'note': note or clean(text, ROOT, work)})
    write_csv('flags.csv', rows)


def part_dt(rumoca, cache, work):
    rows = []
    for name in ('Stiff2', 'Decay'):
        mo, model, t_end, _ = MODELS[name]
        for solver in ('bdf', 'rk-like', 'velimplicit'):
            for dt in ('0.1', '0.01', '0.001', None):
                args = ['--t-end', f'{t_end:g}', '--solver', solver] + (['--dt', dt] if dt else [])
                rc, text, data, _ = run_rumoca(rumoca, cache, mo, model, args, work / 't.csv')
                ok = rc == 0 and len(data) > 0
                at1 = next((r for r in data if abs(float(r['time']) - 1.0) < 1e-9), None) if ok else None
                col = 'a' if name == 'Stiff2' else 'x'
                rows.append({'model': name, 'solver': solver, 'dt': dt or '(none)', 'rows': len(data) if ok else '',
                             'max_error': fnum(exact_error(name, data, t_end)) if ok else '',
                             'value_at_1s': at1[col] if at1 else ''})
    write_csv('dt.csv', rows)


def part_events(rumoca, cache, work):
    rows = []
    # Ball: 最初の衝突
    g, v0, x0 = 9.81, 1.0, 10.0
    t_hit = (v0 + math.sqrt(v0 * v0 + 2 * g * x0)) / g
    for solver in ('auto', 'bdf', 'rk-like'):
        rc, text, data, _ = run_rumoca(rumoca, cache, RUMOCA_EXP, 'RumocaExperiments.Ball', ['--t-end', '3.5', '--dt', '0.1', '--solver', solver], work / 't.csv')
        ok = rc == 0 and len(data) > 0
        err = ''
        if ok:
            post = next((float(r['time']) for r in data if float(r['time']) > 1.0 and float(r['v']) > 0), None)
            err = fnum(abs(post - t_hit)) if post is not None else 'no event row'
        rows.append({'model': 'Ball', 'solver': solver, 'completed': 'yes' if ok else 'no', 'rows': len(data) if ok else '', 'switches': '',
                     'first_event_time_error_s': err, 'max_switch_time_error_s': '', 'last_value': data[-1]['x'] if ok else '', 'note': '' if ok else clean(text, ROOT, work)})
    # Thermostat（公式文書の例）
    exact = exact_hysteresis(15.0, 600.0, 35.0, 5.0, 22.0, 20.0, True, 7200.0)
    for solver in ('auto', 'bdf', 'rk-like'):
        rc, text, data, _ = run_rumoca(rumoca, cache, RUMOCA_EXP, 'RumocaExperiments.Thermostat', ['--t-end', '7200', '--dt', '60', '--solver', solver], work / 't.csv')
        ok = rc == 0 and len(data) > 0
        found = switch_times(data, 'on') if ok else []
        rows.append({'model': 'Thermostat', 'solver': solver, 'completed': 'yes' if ok else 'no', 'rows': len(data) if ok else '',
                     'switches': f'{len(found)}（厳密 {len(exact)}）' if ok else '',
                     'first_event_time_error_s': fnum(abs(found[0] - exact[0])) if ok and found else '',
                     'max_switch_time_error_s': fnum(match_error(found, exact)) if ok else '',
                     'last_value': data[-1]['T'] if ok else '', 'note': '' if ok else clean(text, ROOT, work)})
    write_csv('events.csv', rows)


def part_vdp(rumoca, cache, work):
    rows = []
    for solver in ('auto', 'bdf', 'rk-like', 'velimplicit'):
        rc, text, data, wall = run_rumoca(rumoca, cache, RUMOCA_EXP, 'RumocaExperiments.VanDerPolStiff', ['--t-end', '3000', '--dt', '10', '--solver', solver], work / 't.csv')
        ok = rc == 0 and len(data) > 0
        rows.append({'solver': solver, 'completed': 'yes' if ok else 'no', 'rows': len(data) if ok else '', 'x_end': data[-1]['x'] if ok else '',
                     'y_end': data[-1]['y'] if ok else '', 'wall_s': f'{wall:.2g}', 'note': '' if ok else clean(text, ROOT, work)})
        print(f'vdp {solver}: completed={ok} wall={wall:.2g}')
    write_csv('vdp.csv', rows)


def part_dae(rumoca, cache, work):
    rows = []
    cases = (('Dae1', 'RumocaExperiments.Dae1', '5', '0.1'), ('Dae2', 'RumocaExperiments.Dae2', '5', '0.1'), ('Pendulum', 'RumocaExperiments.Pendulum', '10', '0.01'))
    for name, model, t_end, dt in cases:
        rc, text, _, _ = run_rumoca(rumoca, cache, RUMOCA_EXP, model, ['--inspect', 'structure'], work / 'i.csv')
        m = re.search(r'Solve lowering integrates: ([^\n]+)', text)
        integrated = m.group(1).strip() if m else ''
        for solver in ('auto', 'bdf', 'rk-like'):
            rc, text, data, _ = run_rumoca(rumoca, cache, RUMOCA_EXP, model, ['--t-end', t_end, '--dt', dt, '--solver', solver], work / 't.csv')
            ok = rc == 0 and len(data) > 0
            err, resid = '', ''
            if ok:
                if name == 'Dae1':
                    err = max(abs(float(r['x']) - (1.08 * math.exp(-float(r['time']) / 2) + 0.04 * math.sin(float(r['time'])) - 0.08 * math.cos(float(r['time'])))) for r in data)
                elif name == 'Dae2':
                    err = max(max(abs(float(r['v1']) - (1 - math.exp(-float(r['time']) / 2))), abs(float(r['v2']) - (1 - math.exp(-float(r['time']) / 2)))) for r in data)
                    resid = max(abs(float(r['v1']) - float(r['v2'])) for r in data)
                else:
                    resid = max(abs(float(r['x']) ** 2 + float(r['y']) ** 2 - 1.0) for r in data)
            rows.append({'model': name, 'solver': solver, 'completed': 'yes' if ok else 'no', 'rows': len(data) if ok else '',
                         'columns': len(data[0]) - 1 if ok else '', 'max_error': fnum(err) if err != '' else '',
                         'constraint_residual': fnum(resid) if resid != '' else '', 'integrated_by_solve': integrated,
                         'note': '' if ok else clean(text, ROOT, work)})
    write_csv('dae.csv', rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rumoca', required=True, help='path to the rumoca v0.10.4 executable (not downloaded by this script)')
    args = ap.parse_args()
    rumoca = Path(args.rumoca).resolve()
    sha = hashlib.sha256(rumoca.read_bytes()).hexdigest()
    version = subprocess.run([str(rumoca), '--version'], capture_output=True, text=True, check=True).stdout.strip()
    if sha != PINNED_SHA256 or version != PINNED_VERSION:
        print(f'refusing: {version} sha256 {sha} is not the pinned {PINNED_VERSION} {PINNED_SHA256}', file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        cache = work / 'cache'
        part_runs(rumoca, cache, work)
        part_tolerance(rumoca, cache, work)
        part_flags(rumoca, cache, work)
        part_dt(rumoca, cache, work)
        part_events(rumoca, cache, work)
        part_vdp(rumoca, cache, work)
        part_dae(rumoca, cache, work)
    prov = {'rumoca': version, 'sha256': sha, 'platform': 'linux x86_64 (release binary rumoca-linux-x86_64)', 'date': datetime.date.today().isoformat(),
            'command': 'python3 src/Modelica/solver-experiments/refresh_solver_rumoca.py --rumoca <path>',
            'models': {k: {'file': str(v[0].relative_to(ROOT)), 'class': v[1], 'stop_time_s': v[2], 'output_interval_s': v[3]} for k, v in MODELS.items()},
            'defaults': {'rtol': 1e-6, 'atol': 1e-6, 'source': 'crates/rumoca-solver/src/solver.rs (v0.10.4), confirmed by the --rtol/--atol runs'},
            'timing': 'wall_s is rounded to 2 digits and varies from run to run; the pages do not use it as a number'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'wrote data/solver-rumoca ({version})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
